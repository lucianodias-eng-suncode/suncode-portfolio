"""SQLite-backed leases and hash-chained audit log (standard library only)."""

import hashlib
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS leases (
    resource   TEXT PRIMARY KEY,
    owner      TEXT NOT NULL,
    token      TEXT NOT NULL,
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    task_id  TEXT PRIMARY KEY,
    resource TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    seq       INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id   TEXT NOT NULL REFERENCES tasks(task_id),
    agent     TEXT NOT NULL,
    status    TEXT NOT NULL,
    detail    TEXT NOT NULL,
    created   REAL NOT NULL,
    prev_hash TEXT NOT NULL,
    hash      TEXT NOT NULL
);
"""

GENESIS = "0" * 64


class LeaseHeld(Exception):
    """Another worker holds an unexpired lease on the resource."""


def _digest(*fields) -> str:
    return hashlib.sha256(json.dumps(fields).encode("utf-8")).hexdigest()


class Store:
    """
    Coordinates processes that share one host and one database file.
    It is not a distributed lock: use a networked store for multiple hosts.
    """

    def __init__(self, path: str = "orchestrator.db"):
        self.path = path
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.executescript(SCHEMA)
        finally:
            db.close()

    @contextmanager
    def _tx(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            db.execute("BEGIN IMMEDIATE")  # one writer at a time: atomic check-and-set
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def acquire(self, resource: str, owner: str, ttl: float = 300) -> str:
        now, token = time.time(), uuid.uuid4().hex
        with self._tx() as db:
            db.execute("DELETE FROM leases WHERE resource = ? AND expires_at <= ?", (resource, now))
            row = db.execute("SELECT owner FROM leases WHERE resource = ?", (resource,)).fetchone()
            if row:
                raise LeaseHeld(f"'{resource}' is leased by '{row[0]}'")
            db.execute("INSERT INTO leases VALUES (?, ?, ?, ?)", (resource, owner, token, now + ttl))
        return token

    def holds(self, resource: str, token: str) -> bool:
        with self._tx() as db:
            row = db.execute(
                "SELECT 1 FROM leases WHERE resource = ? AND token = ? AND expires_at > ?",
                (resource, token, time.time()),
            ).fetchone()
        return row is not None

    def release(self, resource: str, token: str) -> bool:
        with self._tx() as db:
            cursor = db.execute("DELETE FROM leases WHERE resource = ? AND token = ?", (resource, token))
        return cursor.rowcount == 1

    def record(self, task_id: str, resource: str, agent: str, status: str, detail: str = "") -> None:
        created = time.time()
        with self._tx() as db:
            db.execute("INSERT OR IGNORE INTO tasks VALUES (?, ?)", (task_id, resource))
            last = db.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
            prev = last[0] if last else GENESIS
            digest = _digest(prev, task_id, agent, status, detail, created)
            db.execute(
                "INSERT INTO events (task_id, agent, status, detail, created, prev_hash, hash)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (task_id, agent, status, detail, created, prev, digest),
            )

    def verify_chain(self) -> bool:
        """Detects edited or removed rows. It cannot detect a truncated tail
        or a fully rewritten log: anchor the last hash externally for that."""
        prev = GENESIS
        with self._tx() as db:
            rows = db.execute(
                "SELECT task_id, agent, status, detail, created, prev_hash, hash FROM events ORDER BY seq"
            ).fetchall()
        for task_id, agent, status, detail, created, prev_hash, digest in rows:
            if prev_hash != prev or digest != _digest(prev, task_id, agent, status, detail, created):
                return False
            prev = digest
        return True

    def report(self) -> list:
        """Attempts per resource and agent."""
        with self._tx() as db:
            return db.execute(
                """
                SELECT t.resource, e.agent, COUNT(*) AS attempts,
                       SUM(e.status = 'SUCCESS') AS successes
                FROM events AS e
                JOIN tasks AS t ON t.task_id = e.task_id
                GROUP BY t.resource, e.agent
                ORDER BY t.resource, e.agent
                """
            ).fetchall()
