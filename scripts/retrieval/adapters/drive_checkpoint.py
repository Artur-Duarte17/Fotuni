"""Keep committed Drive index batches on disk without storing originals."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

CHECKPOINT_FILE = ".drive-checkpoint.sqlite3"


class DriveCheckpoint:
    def __init__(self, output: Path, inventory: bytes, *, settings: tuple):
        self.path = output.resolve() / CHECKPOINT_FILE
        if self.path.resolve() != self.path:
            raise ValueError("O checkpoint do Drive precisa pertencer ao próprio índice.")
        self.signature = hashlib.sha256(
            inventory + json.dumps(settings).encode()
        ).hexdigest()
        self.saved = 0
        self.lengths: dict[str, int] = {}
        self.vector_count = 0

    def restore(self, groups: dict[str, list], vectors: list) -> dict:
        stats = {}
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS batches (signature TEXT, completed INTEGER, "
                "metadata TEXT, vectors BLOB, dimension INTEGER, "
                "PRIMARY KEY (signature, completed))"
            )
            db.execute("DELETE FROM batches WHERE signature != ?", (self.signature,))
            batches = db.execute(
                "SELECT completed, metadata, vectors, dimension FROM batches "
                "WHERE signature = ? ORDER BY completed", (self.signature,)
            )
            for self.saved, metadata, data, dimension in batches:
                batch = json.loads(metadata)
                for name, entries in batch["groups"].items():
                    groups[name].extend(entries)
                if dimension:
                    vectors.extend(np.frombuffer(data, dtype=np.float32).reshape(-1, dimension))
                stats = batch["stats"]
        self.lengths = {name: len(items) for name, items in groups.items()}
        self.vector_count = len(vectors)
        return stats

    def save(self, completed: int, groups: dict[str, list], vectors: list, *, stats: dict | None = None) -> None:
        if completed <= self.saved:
            return
        batch = np.asarray(vectors[self.vector_count:], dtype=np.float32)
        metadata = json.dumps({
            "groups": {name: items[self.lengths[name]:] for name, items in groups.items()},
            "stats": stats or {},
        }, ensure_ascii=False)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO batches VALUES (?, ?, ?, ?, ?)", (
                self.signature, completed, metadata, batch.tobytes(),
                batch.shape[1] if batch.ndim == 2 else 0,
            ))
        self.saved = completed
        self.lengths = {name: len(items) for name, items in groups.items()}
        self.vector_count = len(vectors)
