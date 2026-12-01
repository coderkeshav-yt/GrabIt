"""App-level queue persistence wiring, tested without starting Tk."""

import unittest
from pathlib import Path
from unittest.mock import patch

import main
from jobs import Job


class FakeStatus:
    def __init__(self):
        self.text = ""

    def configure(self, **options):
        self.text = options.get("text", self.text)


def app_stub(jobs):
    app = object.__new__(main.GrabItApp)
    app.jobs = jobs
    app.queue_status = FakeStatus()
    app.queue_save_error = ""
    app.busy = False
    return app


class QueuePersistenceWiringTests(unittest.TestCase):
    def test_save_jobs_writes_current_queue_and_clears_old_error(self):
        target = Path("jobs.json")
        app = app_stub([Job("https://example.com/a", "First", Path("dl"), "720p")])
        app.queue_save_error = "previous failure"

        with (
            patch.object(main, "get_jobs_path", return_value=target),
            patch.object(main, "save_jobs") as save,
        ):
            self.assertTrue(app._save_jobs())

        save.assert_called_once_with(target, app.jobs)
        self.assertEqual(app.queue_save_error, "")

    def test_save_jobs_shows_write_error_without_raising(self):
        app = app_stub([])

        with (
            patch.object(main, "get_jobs_path", return_value=Path("jobs.json")),
            patch.object(main, "save_jobs", side_effect=OSError("disk full")),
        ):
            self.assertFalse(app._save_jobs())

        self.assertIn("Queue could not be saved", app.queue_save_error)
        self.assertIn("disk full", app.queue_status.text)

    def test_close_keeps_app_open_when_save_fails_and_user_declines(self):
        app = app_stub([])

        with (
            patch.object(main, "get_jobs_path", return_value=Path("jobs.json")),
            patch.object(main, "save_jobs", side_effect=OSError("disk full")),
            patch.object(main.messagebox, "askyesno", return_value=False),
            patch.object(app, "destroy") as destroy,
        ):
            app._on_close()

        destroy.assert_not_called()

    def test_close_destroys_after_successful_save(self):
        app = app_stub([])

        with (
            patch.object(main, "get_jobs_path", return_value=Path("jobs.json")),
            patch.object(main, "save_jobs") as save,
            patch.object(app, "destroy") as destroy,
        ):
            app._on_close()

        save.assert_called_once_with(Path("jobs.json"), app.jobs)
        destroy.assert_called_once()

    def test_move_job_reorders_waiting_and_saves_only_when_moved(self):
        first = Job("https://example.com/1", "First", Path("dl"), "720p")
        second = Job("https://example.com/2", "Second", Path("dl"), "720p")
        app = app_stub([first, second])
        app.queue_paused = False
        app.nav = {}
        app.pages = {"Queue": type("Page", (), {"winfo_ismapped": staticmethod(lambda: False)})()}

        with (
            patch.object(main, "get_jobs_path", return_value=Path("jobs.json")),
            patch.object(main, "save_jobs") as save,
        ):
            app._move_job(1, -1)
            self.assertEqual(app.jobs, [second, first])
            self.assertEqual(save.call_count, 1)

            app._move_job(0, -1)
            self.assertEqual(app.jobs, [second, first])
            self.assertEqual(save.call_count, 1)

    def test_start_download_rejects_invalid_url_without_queuing(self):
        app = app_stub([])
        app.url = type("Var", (), {"get": staticmethod(lambda: "not a url")})()
        app.url_entry = type("Entry", (), {"focus_set": staticmethod(lambda: None)})()
        app.status_label = FakeStatus()
        app.status_detail = FakeStatus()

        app._start_download()

        self.assertEqual(app.status_label.text, "Please paste a valid video link.")
        self.assertEqual(app.jobs, [])
