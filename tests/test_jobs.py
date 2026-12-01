import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

import jobs
from jobs import Job


class JobsPersistenceTests(unittest.TestCase):
    def test_job_round_trip_preserves_fields_and_paths_as_strings(self):
        folder = Path("downloads/playlists")
        original = Job(
            source="https://example.com/watch?v=123",
            title="Sample Video",
            folder=folder,
            quality="1080p",
            format_id="137",
            index=4,
            overwrite=True,
            convert=True,
            local=True,
            state="Complete",
            progress=100.0,
        )
        original.cancelled.set()

        payload = jobs.to_dict(original)
        self.assertIsInstance(payload, dict)
        self.assertIsInstance(payload["folder"], str)
        self.assertEqual(payload["folder"], str(folder))
        json.dumps(payload)

        restored = jobs.from_dict(payload)
        self.assertIsInstance(restored, Job)
        self.assertIsInstance(restored.folder, Path)
        self.assertEqual(restored.source, original.source)
        self.assertEqual(restored.title, original.title)
        self.assertEqual(restored.folder, original.folder)
        self.assertEqual(restored.quality, original.quality)
        self.assertEqual(restored.format_id, original.format_id)
        self.assertEqual(restored.index, original.index)
        self.assertEqual(restored.overwrite, original.overwrite)
        self.assertEqual(restored.convert, original.convert)
        self.assertEqual(restored.local, original.local)
        self.assertEqual(restored.state, original.state)
        self.assertEqual(restored.progress, original.progress)
        self.assertIsInstance(restored.cancelled, Event)
        self.assertFalse(restored.cancelled.is_set())

    def test_load_jobs_returns_empty_when_missing_or_corrupt_json(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            missing = root / "missing" / "jobs.json"
            self.assertEqual(jobs.load_jobs(missing), [])

            corrupt = root / "corrupt.json"
            corrupt.write_text("{not valid json", encoding="utf-8")
            self.assertEqual(jobs.load_jobs(corrupt), [])
            self.assertEqual(corrupt.read_text(encoding="utf-8"), "{not valid json")

    def test_save_jobs_creates_parents_writes_atomically_and_stores_string_paths(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "nested" / "config" / "jobs.json"
            items = [
                Job(
                    source="https://example.com/a",
                    title="First",
                    folder=Path(folder) / "out",
                    quality="720p",
                    state="Waiting",
                    progress=0.0,
                )
            ]

            with patch("os.replace", wraps=os.replace) as replace_mock:
                jobs.save_jobs(target, items)

            self.assertTrue(target.is_file())
            self.assertEqual(replace_mock.call_count, 1)
            src_arg, dst_arg = replace_mock.call_args.args
            self.assertEqual(Path(src_arg).parent, target.parent)
            self.assertEqual(Path(dst_arg), target)
            self.assertEqual([entry.name for entry in target.parent.iterdir()], ["jobs.json"])

            raw = json.loads(target.read_text(encoding="utf-8"))
            self.assertIsInstance(raw, list)
            self.assertIsInstance(raw[0]["folder"], str)
            self.assertEqual(raw[0]["folder"], str(Path(folder) / "out"))

            loaded = jobs.load_jobs(target)
            self.assertEqual(len(loaded), 1)
            self.assertIsInstance(loaded[0].folder, Path)
            self.assertEqual(loaded[0].folder, Path(folder) / "out")

    def test_save_jobs_preserves_existing_file_if_replace_fails(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "jobs.json"
            target.write_text('[{"source": "existing"}]', encoding="utf-8")
            item = Job("https://example.com/new", "New", Path(folder), "best")

            with patch("os.replace", side_effect=OSError("disk locked")):
                with self.assertRaises(OSError):
                    jobs.save_jobs(target, [item])

            self.assertEqual(target.read_text(encoding="utf-8"), '[{"source": "existing"}]')

    def test_move_waiting_moves_waiting_jobs_and_clamps_at_boundaries(self):
        done = Job("https://example.com/0", "Done", Path("dl"), "best", state="Complete", progress=100.0)
        w1 = Job("https://example.com/1", "Wait 1", Path("dl"), "best", state="Waiting")
        active = Job("https://example.com/2", "Active", Path("dl"), "best", state="Downloading", progress=40.0)
        w2 = Job("https://example.com/3", "Wait 2", Path("dl"), "best", state="Waiting")
        w3 = Job("https://example.com/4", "Wait 3", Path("dl"), "best", state="Waiting")
        failed = Job("https://example.com/5", "Failed", Path("dl"), "best", state="Failed")
        queue_list = [done, w1, active, w2, w3, failed]

        self.assertEqual(jobs.move_waiting(queue_list, 3, -1), 1)
        self.assertEqual(queue_list, [done, w2, active, w1, w3, failed])

        self.assertEqual(jobs.move_waiting(queue_list, 1, -5), 1)
        self.assertEqual(queue_list, [done, w2, active, w1, w3, failed])

        self.assertEqual(jobs.move_waiting(queue_list, 1, 1), 3)
        self.assertEqual(queue_list, [done, w1, active, w2, w3, failed])

        self.assertEqual(jobs.move_waiting(queue_list, 4, 10), 4)
        self.assertEqual(queue_list, [done, w1, active, w2, w3, failed])

    def test_interrupted_jobs_restore_as_waiting_with_zero_progress(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "jobs.json"
            items = [
                Job("https://example.com/1", "Starting", Path(folder), "best", state="Starting", progress=5.0),
                Job("https://example.com/2", "Downloading", Path(folder), "best", state="Downloading", progress=48.5),
                Job("https://example.com/3", "Converting", Path(folder), "best", state="Converting", progress=72.0),
                Job("https://example.com/4", "Pausing", Path(folder), "best", state="Pausing", progress=33.0),
                Job("https://example.com/5", "Cancelling", Path(folder), "best", state="Cancelling", progress=25.0),
                Job("https://example.com/6", "Waiting", Path(folder), "best", state="Waiting", progress=0.0),
                Job("https://example.com/7", "Complete", Path(folder), "best", state="Complete", progress=100.0),
            ]
            jobs.save_jobs(target, items)
            restored = jobs.load_jobs(target)

            self.assertEqual(len(restored), 7)
            for item in restored[:6]:
                self.assertEqual(item.state, "Waiting")
                self.assertEqual(item.progress, 0.0)
            self.assertEqual(restored[6].state, "Complete")
            self.assertEqual(restored[6].progress, 100.0)
