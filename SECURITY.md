# Security Policy

## Supported Versions

During the `0.x` series, security fixes are provided **only for the latest minor release**.

| Version | Supported |
| --- | --- |
| Latest `0.x` minor release | Yes |
| Older `0.x` releases | No |

## Reporting a Vulnerability

**Do not report security vulnerabilities in public GitHub issues, discussions, or pull requests.**

Please report vulnerabilities privately through **GitHub Security Advisories**:

- Open a private draft advisory at: <https://github.com/coderkeshav-yt/GrabIt/security/advisories/new> (or navigate to **Security → Advisories → Report a vulnerability** in the repository).

> **Credential Warning:** Exported cookie files (e.g., Netscape `cookies.txt`) and Proof of Origin (PO) tokens are **account credentials**. Never attach cookie files, PO tokens, or unredacted dumps containing them to public issues, pull requests, or screenshots.

Please include in your report:

- Affected version / commit and operating system.
- A clear description of the issue and potential impact.
- Minimal reproduction steps or a proof-of-concept (with any personal credentials or sensitive paths redacted).

## Response Targets

We aim to follow these response timelines:

- **Acknowledgement:** within **72 hours**
- **Triage:** within **7 days**
- **Fix or mitigation plan:** within **30 days**

## Scope

Security reports are in scope for GrabIt code and official builds across:

- **Update integrity:** version checks, release verification, and update handling.
- **Cookie handling:** reading, copying, temporary storage, or exposure of browser/exported cookies and PO tokens.
- **Path traversal:** writing downloads, converted media, or queue/profile files outside intended destination directories.
- **Command injection via FFmpeg arguments:** unsafe argument construction or path/metadata handling passed to `ffmpeg` or `ffprobe`.
- **Dependency compromise:** vulnerabilities or supply-chain risks in bundled or pinned dependencies (`yt-dlp`, `customtkinter`, `Pillow`, `packaging`, `PyInstaller`, or optional bundled `FFmpeg`/`Node.js`).

## What Is Not a Vulnerability

The following behaviors are out of scope and are not treated as security vulnerabilities in GrabIt:

- **Site blocking:** upstream websites rate-limiting, throttling, geo-blocking, or returning HTTP 403/429 or anti-bot challenges.
- **DRM:** inability to download or decrypt DRM-protected or encrypted media streams.
- **Terms of Service (ToS) enforcement:** account warnings, restrictions, or bans imposed by third-party platforms under their Terms of Service.
