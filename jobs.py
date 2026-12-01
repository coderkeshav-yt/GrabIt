# SPDX-License-Identifier: GPL-3.0-or-later
"""A download or local conversion tracked by the desktop queue."""

from __future__ import annotations

import json
import math
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event
from typing import Any

# States that are safe to restore exactly as written.
_PERSISTED_STATES = frozenset({"Waiting", "Complete", "Failed", "Cancelled"})
# A job caught mid-flight is not running after a restart.
_INTERRUPTED_STATES = frozenset(
    {"Starting", "Downloading", "Converting", "Pausing", "Cancelling"}
)


@dataclass(eq=False)
class Job:
    source: str
    title: str
    folder: Path
    quality: str
    format_id: str | None = None
    index: int | None = None
    overwrite: bool = False
    convert: bool = False
    local: bool = False
    state: str = "Waiting"
    message: str = ""
    progress: float = 0.0
    pause_requested: bool = False
    cancelled: Event = field(default_factory=Event, repr=False)


def _text(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Saved job is missing a valid {key!r}.")
    return value


def _optional_text(data: dict[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Saved job has an invalid {key!r}.")
    return value or None


def _folder(data: dict[str, Any]) -> Path:
    value = data.get("folder")
    if not isinstance(value, (str, Path)) or not str(value).strip():
        raise ValueError("Saved job is missing a valid 'folder'.")
    return Path(value)


def _index(data: dict[str, Any]) -> int | None:
    value = data.get("index")
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Saved job has an invalid 'index'.")
    return value


def _flag(data: dict[str, Any], key: str) -> bool:
    return data.get(key) is True


def _progress(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    if not math.isfinite(number):
        return 0.0
    return min(100.0, max(0.0, number))


def to_dict(job: Job) -> dict[str, Any]:
    """Return a JSON-serializable representation of *job*.

    The cancellation event and the transient pause request are deliberately
    omitted: neither can be serialized, and both are meaningless after a
    restart.
    """
    return {
        "source": job.source,
        "title": job.title,
        "folder": str(job.folder),
        "quality": job.quality,
        "format_id": job.format_id,
        "index": job.index,
        "overwrite": bool(job.overwrite),
        "convert": bool(job.convert),
        "local": bool(job.local),
        "state": job.state,
        "message": job.message,
        "progress": float(job.progress),
    }


def from_dict(data: dict[str, Any]) -> Job:
    """Rebuild a :class:`Job` from persisted data.

    Raises ``ValueError`` for malformed entries so callers can skip them
    individually instead of losing the whole queue.
    """
    if not isinstance(data, dict):
        raise ValueError("Saved job is not an object.")

    state = data.get("state")
    if state not in _PERSISTED_STATES:
        # Includes _INTERRUPTED_STATES and anything unrecognized.
        state = "Waiting"
        progress = 0.0
    else:
        progress = _progress(data.get("progress"))

    message = data.get("message")
    return Job(
        source=_text(data, "source"),
        title=_text(data, "title"),
        folder=_folder(data),
        quality=_text(data, "quality"),
        format_id=_optional_text(data, "format_id"),
        index=_index(data),
        overwrite=_flag(data, "overwrite"),
        convert=_flag(data, "convert"),
        local=_flag(data, "local"),
        state=state,
        message=message if isinstance(message, str) else "",
        progress=progress,
    )


def _resolve_path(path: Path | str | None) -> Path:
    if path is not None:
        return Path(path)
    # Imported lazily so this module stays standard-library-only on import.
    from utils import get_jobs_path

    return get_jobs_path()


def load_jobs(path: Path | str | None = None) -> list[Job]:
    """Load the saved queue, skipping unreadable or malformed entries."""
    source = _resolve_path(path)
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return []
    if not isinstance(raw, list):
        return []

    restored: list[Job] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        try:
            restored.append(from_dict(entry))
        except ValueError:
            continue
    return restored


def save_jobs(
    path: Path | str | list[Job] | None = None,
    items: list[Job] | None = None,
) -> None:
    """Write *items* atomically, creating parent directories as needed.

    ``save_jobs(jobs)`` is accepted as a convenience. Errors propagate so the
    caller can tell the user the queue was not saved.
    """
    if items is None and isinstance(path, (list, tuple)):
        path, items = None, list(path)
    target = _resolve_path(path)
    payload = [to_dict(job) for job in items or []]

    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def move_waiting(jobs: list[Job], index: int, delta: int) -> int:
    """Move one waiting job by one waiting slot and return its new index.

    Jobs in any other state keep their positions, so moving past an active or
    failed row swaps the two adjacent waiting jobs instead of reordering the
    whole queue. The sign of *delta* selects the direction.
    """
    if (
        not isinstance(index, int)
        or isinstance(index, bool)
        or not 0 <= index < len(jobs)
        or not isinstance(delta, int)
        or isinstance(delta, bool)
        or delta == 0
        or jobs[index].state != "Waiting"
    ):
        return index

    waiting = [position for position, job in enumerate(jobs) if job.state == "Waiting"]
    try:
        current = waiting.index(index)
    except ValueError:
        return index

    target_position = max(0, min(len(waiting) - 1, current + (1 if delta > 0 else -1)))
    if target_position == current:
        return index

    target = waiting[target_position]
    jobs[index], jobs[target] = jobs[target], jobs[index]
    return target
