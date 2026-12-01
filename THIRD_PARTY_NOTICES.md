# Third-Party Notices

GrabIt is licensed under the GNU General Public License v3.0 or later ([LICENSE](LICENSE)) and uses or integrates with the third-party software listed below.

## Runtime Python Dependencies

| Component | License | Upstream | Notes |
| --- | --- | --- | --- |
| **yt-dlp** | Unlicense | https://github.com/yt-dlp/yt-dlp | Media metadata extraction and download engine. |
| **customtkinter** | MIT | https://github.com/TomSchimansky/CustomTkinter (docs: https://customtkinter.tomschimansky.com) | Desktop UI toolkit built on Tkinter. |
| **Pillow** | HPND | https://github.com/python-pillow/Pillow (homepage: https://python-pillow.org) | Thumbnail loading, resizing, and icon handling. |
| **packaging** | Apache-2.0 OR BSD-2-Clause | https://github.com/pypa/packaging (docs: https://packaging.pypa.io/) | Version parsing and comparison for update checks. |

## Build & Packaging Tooling

| Component | License | Upstream | Notes |
| --- | --- | --- | --- |
| **PyInstaller** | GPL-2.0-or-later with bootloader exception | https://github.com/pyinstaller/pyinstaller (homepage: https://pyinstaller.org/) | Used via `GrabIt.spec` to package frozen desktop binaries. |

## External & Optional Native Tools

| Component | License | Upstream | Distribution status |
| --- | --- | --- | --- |
| **FFmpeg** (`ffmpeg` / `ffprobe`) | LGPL or GPL (depending on build configuration) | https://ffmpeg.org/ | **Not distributed in the default build.** By default, GrabIt expects FFmpeg and FFprobe on the user's `PATH`. Bundling native executables in `ffmpeg/` creates a bundled build subject to the selected FFmpeg build's license and corresponding source-offer obligations. |
| **Node.js** (`node`) *(if bundled)* | MIT | https://nodejs.org/ | Optional JavaScript runtime for yt-dlp EJS extraction. Not included in a clean checkout; only bundled if placed in `runtime/` before packaging with `GrabIt.spec`. |
