import json
import unittest
from pathlib import Path

from jobs import Job, load_jobs, move_waiting


class JobTests(unittest.TestCase):
    def job(self, number, **options):
        return Job(f"https://example.org/{number}", f"Video {number}", Path("Downloads"), "720p", **options)

    def test_active_job_reloads_as_waiting_with_original_options(self):
        job = self.job(1, format_id="137", index=3, overwrite=True, convert=True, state="Downloading")
        job.cancelled.set()
        restored, = load_jobs(json.loads(json.dumps([job.to_record()])))
        self.assertEqual(restored.to_record(), job.to_record())
        self.assertEqual(restored.state, "Waiting")
        self.assertFalse(restored.cancelled.is_set())

    def test_local_conversion_and_failed_state_survive_restart(self):
        job = Job("clip.mkv", "Clip", Path("Downloads"), "H.264 conversion", local=True, state="Failed")
        restored, = load_jobs([job.to_record()])
        self.assertTrue(restored.local)
        self.assertEqual(restored.state, "Failed")

    def test_ignore_malformed_records_without_losing_valid_jobs(self):
        valid = self.job(1).to_record()
        restored = load_jobs([None, {}, {**valid, "folder": False}, {**valid, "index": True, "state": []}])
        self.assertEqual(len(restored), 1)
        self.assertIsNone(restored[0].index)
        self.assertEqual(restored[0].state, "Waiting")

    def test_priority_moves_only_waiting_jobs(self):
        active, first, failed, second = self.job(0, state="Downloading"), self.job(1), self.job(2, state="Failed"), self.job(3)
        jobs = [active, first, failed, second]
        self.assertTrue(move_waiting(jobs, second, -1))
        self.assertEqual(jobs, [active, second, failed, first])
        self.assertFalse(move_waiting(jobs, second, -1))
        self.assertFalse(move_waiting(jobs, failed, 1))
        self.assertTrue(move_waiting(jobs, second, 1))
        self.assertEqual(jobs, [active, first, failed, second])
