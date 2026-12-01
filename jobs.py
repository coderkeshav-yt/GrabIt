"""A download or local conversion tracked by the desktop queue."""

from dataclasses import dataclass, field
from pathlib import Path
from threading import Event


PENDING_STATES = frozenset(("Waiting", "Failed", "Cancelled"))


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

    def to_record(self):
        return {
            "source": self.source, "title": self.title, "folder": str(self.folder),
            "quality": self.quality, "format_id": self.format_id, "index": self.index,
            "overwrite": self.overwrite, "convert": self.convert, "local": self.local,
            "state": self.state if self.state in PENDING_STATES else "Waiting",
        }

    @classmethod
    def from_record(cls, record):
        fields = ("source", "title", "folder", "quality")
        if not isinstance(record, dict) or any(
            not isinstance(record.get(key), str) or not record[key].strip() for key in fields
        ):
            return None
        format_id = record.get("format_id")
        index = record.get("index")
        state = record.get("state")
        return cls(
            record["source"], record["title"], Path(record["folder"]), record["quality"],
            format_id=format_id if isinstance(format_id, str) else None,
            index=index if type(index) is int and index > 0 else None,
            overwrite=record.get("overwrite") is True,
            convert=record.get("convert") is True,
            local=record.get("local") is True,
            state=state if isinstance(state, str) and state in PENDING_STATES else "Waiting",
        )


def load_jobs(records):
    if not isinstance(records, list):
        return []
    return [job for record in records if (job := Job.from_record(record)) is not None]


def move_waiting(jobs, job, step):
    waiting = [index for index, item in enumerate(jobs) if item.state == "Waiting"]
    if job not in jobs or job.state != "Waiting":
        return False
    current = jobs.index(job)
    position = waiting.index(current) + step
    if not 0 <= position < len(waiting):
        return False
    target = waiting[position]
    jobs[current], jobs[target] = jobs[target], jobs[current]
    return True
