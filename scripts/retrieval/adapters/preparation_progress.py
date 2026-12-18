"""Small, atomic progress snapshots shared by the UI and indexer processes."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

PROGRESS_FILE = ".preparation_progress.json"
LOG_FILE = ".preparation.log"


def record_drive_pause(message: str) -> None:
    print(message)
    output = os.environ.get("CIBIR_PROGRESS_DIR")
    if output:
        update_progress(Path(output), error=message)


def read_progress(output_dir: Path) -> dict:
    try:
        value = json.loads((output_dir / PROGRESS_FILE).read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def update_progress(output_dir: Path, **changes) -> dict:
    value = {**read_progress(output_dir), **changes, "updated_at": time.time()}
    path = output_dir / PROGRESS_FILE
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    for attempt in range(5):
        try:
            temporary.replace(path)
            break
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.01)
    return value


class IndexProgress:
    def __init__(self, stage: str, total: int):
        location = os.environ.get("CIBIR_PROGRESS_DIR")
        self.output_dir = Path(location) if location else None
        self.stage = stage
        self.total = total
        self.last_write = 0.0
        self.update(0, loading=True)

    def update(self, completed: int, *, loading: bool = False, force: bool = False) -> None:
        if self.output_dir is None:
            return
        now = time.monotonic()
        if not force and not loading and completed not in (0, self.total) and now - self.last_write < 0.5:
            return
        update_progress(self.output_dir, stage=f"{self.stage}_loading" if loading else self.stage,
                        **{f"{self.stage}_completed": completed, f"{self.stage}_total": self.total})
        self.last_write = now

    def track(self, paths, *, start=0, on_completed=None):
        self.update(start, force=True)
        for number, path in enumerate(paths, start=start + 1):
            yield path
            if on_completed is not None:
                on_completed(number)
            # A skipped/unreadable photo was still examined and counts as processed.
            self.update(number)
