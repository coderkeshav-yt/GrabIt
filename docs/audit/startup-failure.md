# Startup Failure Audit (`E:\EXE\GrabIt`)

**Date:** 2026-12-01  
**Git HEAD:** `deb42ba` (`Enhance playlist handling and format extraction in engine tests; add new test cases for playlist normalization and format filtering`)

## Summary

**No startup failure could be reproduced on the current checkout.** Running `.\.venv\Scripts\python.exe -c "import main"` exits cleanly with code `0` and produces no traceback.

The task prompt (matching `Plan.md` Step 0.1) expected an `ImportError` caused by `main.py` importing `load_jobs` and `move_waiting` from `jobs.py`. Inspection of the repository confirms that `main.py` does **not** import `load_jobs` or `move_waiting`, and neither symbol appears anywhere in the Python source or test files.

---

## 1. Reproduction Attempt & Command Output

### Import check
```powershell
.\.venv\Scripts\python.exe -c "import main"
```

**Observed output:**
```text
Command exited with code 0.
No output from the command.
```

*(There is no traceback to reproduce verbatim because the import succeeds without error.)*

### Additional runtime & module checks observed
- App instantiation (`GrabItApp`):
  ```powershell
  .\.venv\Scripts\python.exe -c "import main; app = main.GrabItApp(); app.update_idletasks(); app.destroy(); print('OK')"
  ```
  Exited with code `0`, printed `OK`.
- All local module imports:
  ```powershell
  .\.venv\Scripts\python.exe -c "import main, engine, updater, jobs, media_tools, utils, test_download, test_engine; print('ALL_IMPORT_OK')"
  ```
  Exited with code `0`, printed `ALL_IMPORT_OK`.
- Unit test suite (`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`):
  Ran 9 tests in 8.198s — `OK`.

---

## 2. Inspection of `main.py` Imports and `jobs.py`

### `main.py` local imports (`main.py:20-24`)
```python
import engine
import updater
from jobs import Job
from media_tools import convert_to_h264
from utils import get_downloads_folder, get_profile_path, open_local_path, resource_path
```

### `jobs.py` contents (`jobs.py:1-23`)
`jobs.py` defines a single dataclass:
- `Job` (`jobs.py:8-23`)

### Missing / non-existent symbols check
- Symbols imported by `main.py` from `jobs.py`: only `Job`, which **exists** (`jobs.py:9`).
- Symbols expected by `Plan.md` to be missing (`load_jobs`, `move_waiting`): **not imported** in `main.py` and **not defined** in `jobs.py`.
- All other symbols imported by `main.py` from local modules exist:
  - `engine`: module exists (`engine.py`)
  - `updater`: module exists (`updater.py`)
  - `convert_to_h264`: defined at `media_tools.py:13`
  - `get_downloads_folder`: defined at `utils.py:17`
  - `get_profile_path`: defined at `utils.py:42`
  - `open_local_path`: defined at `utils.py:52`
  - `resource_path`: defined at `utils.py:9`

---

## 3. Repository-Wide Local Import & Reference Audit

All `import` / `from ... import` statements and qualified local-module attribute accesses across `*.py` and `tests/*.py` were searched:

| File | Local import | References & resolution status |
| --- | --- | --- |
| `main.py:20` | `import engine` | Uses `engine.get_info`, `engine.get_playlist`, `engine._url`, `engine.download` — all exist in `engine.py`. |
| `main.py:21` | `import updater` | Uses `updater.VERSION`, `updater.RELEASES_URL`, `updater.YTDLP_URL`, `updater.check_updates` — all exist in `updater.py`. |
| `main.py:22` | `from jobs import Job` | Uses `Job(...)` and `Job` type annotations — exists at `jobs.py:9`. |
| `main.py:23` | `from media_tools import convert_to_h264` | Uses `convert_to_h264(...)` at `main.py:1008` — exists at `media_tools.py:13`. |
| `main.py:24` | `from utils import get_downloads_folder, get_profile_path, open_local_path, resource_path` | All four functions exist in `utils.py` (`lines 17, 42, 52, 9`). |
| `engine.py:17` | `import utils` | Uses `utils.resource_path`, `utils.get_downloads_folder`, and `getattr(utils, "ffmpeg_folder", None)` (guarded fallback at `engine.py:58-59`). |
| `engine.py:299` | `from media_tools import convert_to_h264` | Exists at `media_tools.py:13`. |
| `media_tools.py:10` | `import engine` | Uses `engine._ffmpeg_for_download`, `engine.TOOLS`, `engine.WINDOW_FLAGS` — all exist in `engine.py`. |
| `test_download.py:8` | `from utils import get_downloads_folder, resource_path` | Both exist in `utils.py`. |
| `test_engine.py:1-2` | `import engine`, `import utils` | Uses `engine.get_info`, `engine.get_direct_link`, `engine.download`, `utils.get_downloads_folder` — all exist. |
| `tests/test_engine.py:10` | `import engine` | Uses `engine.get_info`, `engine.get_direct_link`, `engine.get_playlist`, `engine.download`, `engine.cancel`, `engine._options`, `engine.TOOLS`, `engine._ffmpeg_for_download` — all exist. |

A repo-wide search across `*.py` and `tests/*.py` for `load_jobs`, `move_waiting`, `save_jobs`, and `get_jobs_path` returned **0 matches**.

---

## 4. Root Cause & Affected User Flow

### Root cause of the discrepancy
- `Plan.md` (untracked working document) states in its audit table and Step 0.1 that `main.py` imports `load_jobs` and `move_waiting` from `jobs.py` and crashes at startup with `ImportError`.
- In the actual codebase (`HEAD` at `deb42ba`), `main.py` never imports those names; `self.jobs` is simply initialized as an empty in-memory list (`self.jobs: list[Job] = []` at `main.py:170`).
- Therefore, **no `ImportError` startup crash exists** on the current codebase, while **queue persistence is indeed unimplemented**.

### Affected user flow
- **App startup:** Works normally; the window initializes without error.
- **Queue lifecycle across restarts:** Because `jobs.py` only defines the in-memory `Job` dataclass (including a non-JSON-serializable `threading.Event` field `cancelled`) and `main.py` only persists profile preferences and completed download history (`folder`, `format`, `history`, `appearance`, `cookie_file`, `cookie_browser`) in `profile.json` (`main.py:182-221`), any queued, waiting, paused, or failed jobs in `self.jobs` are discarded when the application exits.

---

## 5. Remediation Options & Trade-offs

Because there is no broken import to fix on `HEAD`, the two options correspond to whether queue persistence should be added or left out (while updating `Plan.md` to match reality):

### Option A: Implement queue persistence and reordering (`jobs.py` + `utils.py` + `main.py`)
Add serialization (`to_dict`, `from_dict`), atomic file storage (`load_jobs`, `save_jobs`), queue reordering (`move_waiting`), and a `get_jobs_path()` helper, then wire loading on startup (with `queue_paused = True` when restored jobs are non-empty) and saving on queue mutations/exit in `main.py`.

- **Pros:**
  - Queued, paused, and failed jobs survive app restarts, matching user expectations for a queue-based downloader.
  - Enables queue item reordering (`move_waiting`) and explicit persistence error handling.
  - Establishes a clear unit-tested persistence boundary (`tests/test_jobs.py`).
- **Cons:**
  - Larger change surface across `jobs.py`, `utils.py`, and `main.py` (multiple mutation sites: enqueue, remove, retry, clear, result completion, and close).
  - Must handle edge cases safely: converting transient active states (`Starting`, `Downloading`, `Converting`, `Pausing`, `Cancelling`) back to `Waiting` on load, excluding `threading.Event`, handling corrupt JSON without deleting user files, and avoiding auto-starting restored downloads unexpectedly.

### Option B: Keep `main.py` without queue persistence (update `Plan.md` / docs only)
Leave `jobs.py` as the 23-line `Job` dataclass and `main.py` with in-memory `self.jobs = []`, and update `Plan.md` (Rule 7: *"When a prompt conflicts with reality, stop and update the plan first"*) to remove the stale `ImportError` assumption.

- **Pros:**
  - Zero risk of introducing state-desynchronization, corrupt queue files, or shutdown race conditions in `main.py`.
  - Minimal code complexity; startup remains fast and stateless for the queue.
- **Cons:**
  - Users still lose their entire download/conversion queue whenever GrabIt closes or crashes.
  - Does not provide queue reordering (`move_waiting`) or crash-safe queue recovery.
