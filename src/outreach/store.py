"""SQLite event log of call attempts. Leads stay in the CSV; this is the history."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from .models import Attempt, Outcome

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY,
    lead_key TEXT NOT NULL,
    started_at TEXT NOT NULL,
    batch_id TEXT DEFAULT '',
    conversation_id TEXT DEFAULT '',
    outcome TEXT DEFAULT 'pending',
    interest_level INTEGER DEFAULT 0,
    duration_s INTEGER DEFAULT 0,
    data TEXT DEFAULT '{}',
    evaluation TEXT DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_attempts_lead ON attempts(lead_key);
"""


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def add(self, a: Attempt) -> int:
        cur = self.db.execute(
            "INSERT INTO attempts (lead_key, started_at, batch_id) VALUES (?, ?, ?)",
            (a.lead_key, a.started_at.isoformat(), a.batch_id),
        )
        self.db.commit()
        return cur.lastrowid

    def update(self, row_id: int, a: Attempt) -> None:
        self.db.execute(
            "UPDATE attempts SET conversation_id=?, outcome=?, interest_level=?, duration_s=?,"
            " data=?, evaluation=? WHERE id=?",
            (
                a.conversation_id,
                a.outcome.value,
                a.interest_level,
                a.duration_s,
                json.dumps(a.data),
                json.dumps(a.evaluation),
                row_id,
            ),
        )
        self.db.commit()

    def _rows(self, where: str = "1=1", args: tuple = ()) -> list[tuple[int, Attempt]]:
        rows = self.db.execute(f"SELECT * FROM attempts WHERE {where} ORDER BY id", args)
        return [(r["id"], _to_attempt(r)) for r in rows]

    def history(self, lead_key: str) -> list[Attempt]:
        return [a for _, a in self._rows("lead_key=?", (lead_key,))]

    def pending(self) -> list[tuple[int, Attempt]]:
        return self._rows("outcome='pending'")

    def all(self) -> list[Attempt]:
        return [a for _, a in self._rows()]

    def count_since(self, since: datetime) -> int:
        q = "SELECT COUNT(*) FROM attempts WHERE started_at >= ?"
        return self.db.execute(q, (since.astimezone(UTC).isoformat(),)).fetchone()[0]


def _to_attempt(r: sqlite3.Row) -> Attempt:
    return Attempt(
        lead_key=r["lead_key"],
        started_at=datetime.fromisoformat(r["started_at"]),
        batch_id=r["batch_id"],
        conversation_id=r["conversation_id"],
        outcome=Outcome(r["outcome"]),
        interest_level=r["interest_level"],
        duration_s=r["duration_s"],
        data=json.loads(r["data"]),
        evaluation=json.loads(r["evaluation"]),
    )
