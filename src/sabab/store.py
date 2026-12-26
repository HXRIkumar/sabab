"""One SQLite file: the queue, every finished step, the cases, and what must be sent out.

Rules that keep promises when a process dies:
- A job is leased, never taken. If its worker dies, the lease runs out and another worker gets it.
- A job's result, its next jobs and its outgoing messages are written in ONE transaction. All or nothing.
- A result has a unique key, so a job that runs twice still counts once.
- A worker that lost its lease cannot write: the commit checks the lease token.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

LEASE = float(os.environ.get("SABAB_LEASE", "20"))
MAX_TRIES = int(os.environ.get("SABAB_MAX_TRIES", "8"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, body TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'waiting',
  prio INTEGER NOT NULL DEFAULT 5, ready_at REAL NOT NULL DEFAULT 0, lease_until REAL NOT NULL DEFAULT 0, token TEXT,
  tries INTEGER NOT NULL DEFAULT 0, error TEXT, done_at REAL);
CREATE INDEX IF NOT EXISTS jobs_next ON jobs(state, prio, ready_at);
CREATE TABLE IF NOT EXISTS steps(key TEXT PRIMARY KEY, job TEXT NOT NULL, value TEXT NOT NULL, at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS readings(call TEXT PRIMARY KEY, week INTEGER NOT NULL, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS readings_week ON readings(week);
CREATE TABLE IF NOT EXISTS findings(week INTEGER PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cases(
  id TEXT PRIMARY KEY, week INTEGER NOT NULL, state TEXT NOT NULL, value TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS events(n INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, at REAL NOT NULL, who TEXT NOT NULL, what TEXT NOT NULL, detail TEXT);
CREATE TABLE IF NOT EXISTS outbox(
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, body TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'waiting', tries INTEGER NOT NULL DEFAULT 0,
  ready_at REAL NOT NULL DEFAULT 0, lease_until REAL NOT NULL DEFAULT 0, answer TEXT);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class LostLease(Exception):
    pass


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=30, isolation_level=None, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        for p in ("journal_mode=WAL", "synchronous=NORMAL", "busy_timeout=30000", "foreign_keys=ON"):
            self.db.execute(f"PRAGMA {p}")
        self.db.executescript(SCHEMA)

    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    # ---- queue ----------------------------------------------------------------------------------------

    @staticmethod
    def put(db, job_id: str, kind: str, body: dict, prio: int = 5, ready_at: float = 0):
        """The id says what the job is, so adding it twice adds it once."""
        db.execute("INSERT OR IGNORE INTO jobs(id, kind, body, prio, ready_at) VALUES(?,?,?,?,?)", (job_id, kind, json.dumps(body, ensure_ascii=False), prio, ready_at))

    def take(self, kinds=None, lease: float = LEASE):
        now, token = time.time(), uuid.uuid4().hex
        only = f"AND kind IN ({','.join('?' * len(kinds))})" if kinds else ""
        with self.tx() as db:
            row = db.execute(
                f"SELECT * FROM jobs WHERE ((state='waiting' AND ready_at<=?) OR (state='leased' AND lease_until<?)) {only} ORDER BY prio, ready_at, id LIMIT 1", (now, now, *(kinds or ()))
            ).fetchone()
            if not row:
                return None
            if row["tries"] >= MAX_TRIES:
                db.execute("UPDATE jobs SET state='dead', error=COALESCE(error,'gave up') WHERE id=?", (row["id"],))
                return None
            db.execute("UPDATE jobs SET state='leased', lease_until=?, token=?, tries=tries+1 WHERE id=?", (now + lease, token, row["id"]))
        return dict(id=row["id"], kind=row["kind"], body=json.loads(row["body"]), token=token, tries=row["tries"] + 1)

    @contextmanager
    def finish(self, job):
        """Write everything a job produced, together with the fact that it is done."""
        with self.tx() as db:
            row = db.execute("SELECT token, state FROM jobs WHERE id=?", (job["id"],)).fetchone()
            if row["token"] != job["token"] or row["state"] != "leased":
                raise LostLease(job["id"])
            yield db
            db.execute("UPDATE jobs SET state='done', done_at=?, error=NULL WHERE id=?", (time.time(), job["id"]))

    def fail(self, job, error: str):
        wait = min(60, 0.5 * 2 ** job["tries"])
        with self.tx() as db:
            db.execute("UPDATE jobs SET state='waiting', ready_at=?, error=? WHERE id=? AND token=?", (time.time() + wait, error[:500], job["id"], job["token"]))

    def later(self, job, at: float):
        """Not now. Goes back to the queue for a set time, and this doesn't count as a failed try."""
        with self.tx() as db:
            db.execute("UPDATE jobs SET state='waiting', ready_at=?, tries=tries-1 WHERE id=? AND token=?", (at, job["id"], job["token"]))

    def saved(self, key: str):
        r = self.db.execute("SELECT value FROM steps WHERE key=?", (key,)).fetchone()
        return json.loads(r["value"]) if r else None

    def save(self, key: str, job: str, value):
        """Keep the result of an expensive step inside a longer job, so a restart does not pay twice."""
        with self.tx() as db:
            db.execute("INSERT OR IGNORE INTO steps VALUES(?,?,?,?)", (key, job, json.dumps(value, ensure_ascii=False), time.time()))
        return value

    # ---- cases and messages -----------------------------------------------------------------------------

    @staticmethod
    def note(db, case_id, who, what, detail=None):
        db.execute("INSERT INTO events(case_id, at, who, what, detail) VALUES(?,?,?,?,?)", (case_id, time.time(), who, what, json.dumps(detail, ensure_ascii=False) if detail is not None else None))

    @staticmethod
    def send(db, msg_id: str, kind: str, body: dict):
        db.execute("INSERT OR IGNORE INTO outbox(id, kind, body) VALUES(?,?,?)", (msg_id, kind, json.dumps(body, ensure_ascii=False)))

    def case(self, case_id: str):
        r = self.db.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
        return dict(id=r["id"], week=r["week"], state=r["state"], version=r["version"], **json.loads(r["value"])) if r else None

    def cases(self):
        return [self.case(r["id"]) for r in self.db.execute("SELECT id FROM cases ORDER BY week")]

    def counts(self):
        out = {}
        for r in self.db.execute("SELECT kind, state, COUNT(*) n FROM jobs GROUP BY kind, state"):
            out.setdefault(r["kind"], {})[r["state"]] = r["n"]
        return out
