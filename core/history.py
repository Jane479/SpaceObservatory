from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from core.cleanup import CleanResult
from utils.i18n import tr


@dataclass(frozen=True)
class Totals:
    processed_bytes: int
    affinity: int

    @property
    def level(self) -> int:
        return 1 + self.affinity // 100


@dataclass(frozen=True)
class ReportCard:
    result: CleanResult
    affinity_gain: int
    total: Totals


class History:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(self._open()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY,
                    timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                    operation TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    processed INTEGER NOT NULL,
                    affinity INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS details (
                    event_id INTEGER NOT NULL REFERENCES events(id),
                    ok INTEGER NOT NULL,
                    line TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS event_details ON details(event_id);
            """)

    def _open(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    @staticmethod
    def _totals(db: sqlite3.Connection) -> Totals:
        return Totals(*db.execute(
            "SELECT COALESCE(SUM(processed), 0), COALESCE(SUM(affinity), 0) FROM events"
        ).fetchone())

    def totals(self) -> Totals:
        with closing(self._open()) as db:
            return self._totals(db)

    def record_cleanup(self, operation: str, result: CleanResult) -> ReportCard:
        gain = min(50, 5 + result.processed_bytes // (256 * 1024 ** 2)) if result.files else 0
        summary = tr("处理 {0:,} 项，{1:,} 项未处理", result.files, len(result.failures))
        with closing(self._open()) as db, db:
            event = db.execute(
                "INSERT INTO events(operation, summary, processed, affinity) VALUES (?, ?, ?, ?)",
                (operation, summary, result.processed_bytes, gain),
            ).lastrowid
            db.executemany("INSERT INTO details VALUES (?, 1, ?)", ((event, x) for x in result.items))
            db.executemany("INSERT INTO details VALUES (?, 0, ?)", ((event, x) for x in result.failures))
            return ReportCard(result, gain, self._totals(db))

    def record_event(self, operation: str, summary: str, details: str, ok: bool) -> None:
        with closing(self._open()) as db, db:
            event = db.execute(
                "INSERT INTO events(operation, summary, processed, affinity) VALUES (?, ?, 0, 0)",
                (operation, summary),
            ).lastrowid
            db.execute("INSERT INTO details VALUES (?, ?, ?)", (event, int(ok), details))

    def events(self) -> list[tuple[int, str, str, str, int]]:
        with closing(self._open()) as db:
            return db.execute("""
                SELECT id, datetime(timestamp, 'localtime'), operation, summary, processed
                FROM events ORDER BY id DESC
            """).fetchall()

    def details(self, event: int) -> list[tuple[bool, str]]:
        with closing(self._open()) as db:
            return db.execute("SELECT ok, line FROM details WHERE event_id = ?", (event,)).fetchall()
