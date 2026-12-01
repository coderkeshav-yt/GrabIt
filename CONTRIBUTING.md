# Contributing to GrabIt

Thank you for helping improve GrabIt! GrabIt is licensed under the GNU General Public License v3.0 or later ([LICENSE](LICENSE)).

## Ways to Contribute

Every kind of contribution is welcome:

- **Bug reports:** reproducible steps, expected vs. actual behavior, OS, and Python version (redact any tokens or personal paths).
- **Documentation:** clarifying setup instructions, troubleshooting steps, and usage guides.
- **Translations:** UI wording improvements and localization work as multi-language support develops.
- **Testing on macOS and Linux:** verifying UI layout, browser cookie access, FFmpeg detection, and packaging on non-Windows platforms.
- **Code:** bug fixes, unit tests, and focused feature improvements.

---

## Development Setup

GrabIt requires **Python 3.11 or newer** with **Tk** (`tkinter`), **FFmpeg + FFprobe** (for stream merging and H.264 conversion), and a **JavaScript runtime** such as **Node.js** or **Deno** (for YouTube extraction via `yt-dlp`).

First, clone the repository:

```bash
git clone https://github.com/coderkeshav-yt/GrabIt.git
cd GrabIt
```

### Windows (PowerShell)

1. Create and activate/use a virtual environment with Python 3.11+:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
2. Install **FFmpeg and FFprobe** together in a directory on your `PATH`, or place `ffmpeg.exe` and `ffprobe.exe` in the repository's `ffmpeg/` folder.
3. Install **Node.js** (or Deno) and ensure it is on `PATH` for YouTube downloads.

### macOS

1. Ensure Python 3.11+ includes Tk support (for example, the official python.org installer or Homebrew `python-tk`):
   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install --upgrade pip
   .venv/bin/python -m pip install -r requirements.txt
   ```
2. Install **FFmpeg** and **Node.js**:
   ```bash
   brew install ffmpeg node
   ```

### Linux

1. Install Python 3.11+, the distribution's Tk package (for example `sudo apt install python3-tk` on Debian/Ubuntu or `sudo dnf install python3-tkinter` on Fedora), FFmpeg, and Node.js. A graphical session (`DISPLAY` or `WAYLAND_DISPLAY`) is needed to launch the UI.
2. Create the virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install --upgrade pip
   .venv/bin/python -m pip install -r requirements.txt
   ```

---

## Running GrabIt & Tests

### Run from source

- **Windows:**
  ```powershell
  .\.venv\Scripts\python.exe main.py
  ```
- **macOS / Linux:**
  ```bash
  .venv/bin/python main.py
  ```

### Run the automated test suite

The `unittest` suite uses a local HTTP server and mocks, so it runs without internet access:

- **Windows:**
  ```powershell
  .\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
  ```
- **macOS / Linux:**
  ```bash
  .venv/bin/python -B -m unittest discover -s tests -v
  ```

### Run the interactive smoke test

To test metadata extraction and downloading against a real URL of your choice:

- **Windows:** `.\.venv\Scripts\python.exe test_engine.py`
- **macOS / Linux:** `.venv/bin/python test_engine.py`

*(Optional build check: install `requirements-build.txt` and run `python -m PyInstaller --noconfirm GrabIt.spec`.)*

---

## Coding Standards

- **Style:** Follow **PEP 8** and match the surrounding file's formatting.
- **Type hints:** Add type annotations to all new functions, methods, and classes.
- **Dependencies:** Do **not** add new third-party dependencies without discussing them first in GitHub Discussions or an issue.
- **Keep the UI responsive:** Never perform blocking I/O, network requests, or `subprocess` calls on the Tk main thread. Run background work on worker threads and pass updates back to the UI thread via `queue` and `.after(...)`.

## Testing Requirements

- **Tests are required for all behavior changes** (bug fixes, new logic, persistence, or engine changes).
- In your pull request description, **explicitly name the test(s) that prove your fix or behavior change** (for example, `Tests: JobsPersistenceTests.test_load_jobs_returns_empty_when_missing_or_corrupt_json`).

---

## Commit & Pull Request Conventions

- **Conventional Commits:** Use `type(scope): summary` (for example, `fix(engine): handle empty playlist entries`, `feat(jobs): persist queue state`, `docs: clarify Linux Tk setup`).
- **One concern per PR:** Keep pull requests small and focused. Do not mix unrelated refactors with bug fixes or features.
- **UI changes:** Include before/after **screenshots** (or a short screen recording) in the PR description whenever layout, colors, dialogs, or user-visible flows change.

### Review Expectations & Response Times

- Maintainers aim to provide an initial response to issues and pull requests within **48 hours**.
- Smaller, well-tested PRs covering a single concern are reviewed and merged fastest.

---

## Developer Certificate of Origin (DCO)

GrabIt **does not require a Contributor License Agreement (CLA)**. Instead, contributors certify their right to submit code under the project's license via the **Developer Certificate of Origin (DCO)** by signing off every commit with `-s`:

```bash
git commit -s -m "fix(engine): preserve playlist index when format is missing"
```

This adds a `Signed-off-by: Your Name <you@example.com>` trailer to your commit message.

---

## Questions & Security Issues

- **Questions & ideas:** Ask in [GitHub Discussions](https://github.com/coderkeshav-yt/GrabIt/discussions) rather than opening a bug issue.
- **Security vulnerabilities:** **Do not** report security issues in public GitHub issues, discussions, or pull requests. Follow the private reporting process in [SECURITY.md](SECURITY.md), and never attach exported cookie files or PO tokens anywhere.
