"""SQLite-backed history of test runs."""

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .fingerprint import fingerprint
from .model import Outcome, TestResult

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    run_key TEXT NOT NULL UNIQUE,
    commit_sha TEXT NOT NULL,
    branch TEXT NOT NULL DEFAULT '',
    environment TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS results (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    test_id TEXT NOT NULL,
    outcome TEXT NOT NULL,
    duration REAL NOT NULL,
    fingerprint TEXT NOT NULL DEFAULT '',
    message TEXT NOT NULL DEFAULT '',
    file TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS results_by_test ON results(test_id);
"""


@dataclass(frozen=True)
class Record:
    """One stored attempt of one test."""

    run_id: int
    commit: str
    test_id: str
    outcome: Outcome
    duration: float
    fingerprint: str
    message: str
    file: str
    environment: str = ""


class Store:
    def __init__(self, path: Path | str = ":memory:"):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        try:
            self.db.execute("PRAGMA foreign_keys = ON")
            self.db.executescript(SCHEMA)
        except sqlite3.DatabaseError:
            # Windows cannot delete or replace a file that is still open.
            self.db.close()
            raise

    def close(self) -> None:
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def add_run(
        self,
        run_key: str,
        commit: str,
        results: Iterable[TestResult],
        branch: str = "",
        environment: str = "",
    ) -> int:
        """Store a run and return the number of results written."""
        now = datetime.now(timezone.utc).isoformat()
        with self.db:
            run_id = self.db.execute(
                "INSERT INTO runs (run_key, commit_sha, branch, environment, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (run_key, commit, branch, environment, now),
            ).lastrowid
            rows = [
                (
                    run_id,
                    r.test_id,
                    r.outcome.value,
                    r.duration,
                    fingerprint(r.message) if r.outcome.is_failure else "",
                    r.message[:2000],
                    r.file,
                )
                for r in results
            ]
            self.db.executemany("INSERT INTO results VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        return len(rows)

    def records(self, branch: str | None = None) -> list[Record]:
        """Return stored attempts, oldest first."""
        query = (
            "SELECT runs.id, commit_sha, test_id, outcome, duration, fingerprint, message, file, environment "
            "FROM results JOIN runs ON runs.id = results.run_id"
        )
        args: tuple = ()
        if branch is not None:
            query += " WHERE branch = ?"
            args = (branch,)
        query += " ORDER BY runs.id, results.rowid"
        return [
            Record(row[0], row[1], row[2], Outcome(row[3]), *row[4:])
            for row in self.db.execute(query, args)
        ]

    def prune(self, keep: int) -> int:
        """Delete all but the newest `keep` runs. Returns the number removed."""
        if keep < 0:
            raise ValueError("keep must not be negative")
        with self.db:
            cursor = self.db.execute(
                "DELETE FROM runs WHERE id NOT IN (SELECT id FROM runs ORDER BY id DESC LIMIT ?)",
                (keep,),
            )
        return cursor.rowcount
