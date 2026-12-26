"""The worker. Takes one job at a time and can be killed at any point.

    read     25 calls -> readings (which lines matter)
    judge    one week -> a finding, and a case if there is a cause
    task     an approved fix goes to the team in the bank
    watch    after the fix: line up a call back for everyone who called about it
    call     one call back, sentence by sentence
    settle   all answers are in: close the case, or open it again
    promise  the day before a promise is due: is it done? If not, remind the person who made it
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from sabab.callback import Callback, may_call, next_opening
from sabab.store import LostLease, Store
from sabab.trial import Bank
from sabab.world import bank

BATCH = 25
ZONE = dt.timezone(dt.timedelta(hours=4))  # Dubai
ENOUGH_NO = 0.2  # if more than this share says "no", the fix did not work


class Data:
    """The calls and customers of one bank, read once per process."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.people, self.surveys = bank.read(folder, "people"), bank.read(folder, "surveys")
        self.changes = bank.read(folder, "changes")
        self.calls = {c["id"]: c for c in bank.read(folder, "calls")}
        self.by_id = {p["id"]: p for p in self.people}
        self.weeks = sorted({c["week"] for c in self.calls.values()})


def fill(store: Store, data: Data, weeks=None):
    """Put the calls on the queue. Safe to run again."""
    with store.tx() as db:
        for w in weeks or data.weeks:
            ids = [c["id"] for c in data.calls.values() if c["week"] == w]
            db.execute("INSERT OR IGNORE INTO meta VALUES(?,?)", (f"calls:{w}", str(len(ids))))
            for i in range(0, len(ids), BATCH):
                store.put(db, f"read:{w:02d}:{i // BATCH:03d}", "read", dict(week=w, calls=ids[i : i + BATCH]), prio=5)


def post(url: str, key: str, kind: str, body: dict) -> dict:
    req = urllib.request.Request(url, json.dumps(dict(key=key, kind=kind, body=body), ensure_ascii=False).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


class Worker:
    def __init__(self, store: Store, data: Data, reader, topics, bank_url: str, speed: float = 0):
        self.store, self.data, self.reader, self.topics, self.url, self.speed = store, data, reader, topics, bank_url, speed

    def step(self, kinds=None) -> bool:
        job = self.store.take(kinds)
        if not job:
            return False
        try:
            getattr(self, "do_" + job["kind"])(job)
        except LostLease:
            pass  # somebody else finished it
        except Exception as e:  # noqa: BLE001 the queue decides if it is tried again
            self.store.fail(job, f"{type(e).__name__}: {e}")
        return True

    # ---- hearing and judging ------------------------------------------------------------------------------

    def do_read(self, job):
        w, out, promises = job["body"]["week"], [], []
        for cid in job["body"]["calls"]:
            r = self.reader.read(self.data.calls[cid])
            out.append((cid, w, json.dumps(r, ensure_ascii=False)))
            promises += [(cid, p) for p in r["promises"]]
            if self.speed:
                time.sleep(self.speed)
        with self.store.finish(job) as db:
            db.executemany("INSERT OR IGNORE INTO readings VALUES(?,?,?)", out)
            for cid, p in promises:  # wake up in the morning of the day before it is due
                eve = dt.datetime.combine(dt.date.fromisoformat(p["due"]) - dt.timedelta(days=1), dt.time(9), ZONE)
                self.store.put(db, f"promise:{cid}:{p['turn']}", "promise", dict(call=cid, turn=p["turn"], due=p["due"], agent=self.data.calls[cid]["agent"]), prio=7, ready_at=eve.timestamp())
            want = int(db.execute("SELECT value FROM meta WHERE key=?", (f"calls:{w}",)).fetchone()[0])
            have = db.execute("SELECT COUNT(*) FROM readings WHERE week=?", (w,)).fetchone()[0]
            if have == want:  # the last batch of this week starts the trial, in the same transaction
                self.store.put(db, f"heard:{w:02d}", "heard", dict(week=w), prio=4)

    def do_heard(self, job):
        """A week can be judged when it and every week before it is heard."""
        with self.store.finish(job) as db:
            heard = {r[0] for r in db.execute("SELECT json_extract(body,'$.week') FROM jobs WHERE kind='heard' AND (state='done' OR id=?)", (job["id"],))}
            for w in self.data.weeks:
                if w >= bank.LEAD and all(x in heard for x in self.data.weeks if x <= w):
                    self.store.put(db, f"judge:{w:02d}", "judge", dict(week=w), prio=3)

    def readings(self, upto: int):
        rows = self.store.db.execute("SELECT call, value FROM readings WHERE week<=? AND week>=? ORDER BY call", (upto, upto - 6)).fetchall()
        return {r["call"]: json.loads(r["value"]) for r in rows}

    def do_judge(self, job):
        w = job["body"]["week"]
        finding = judge_week(self.data, self.readings(w), w, self.topics)
        with self.store.finish(job) as db:
            db.execute("INSERT OR IGNORE INTO findings VALUES(?,?)", (w, json.dumps(finding, ensure_ascii=False)))
            if finding["verdict"] == "cause":
                cid = f"case-{w:02d}"
                db.execute("INSERT OR IGNORE INTO cases(id, week, state, value) VALUES(?,?,?,?)", (cid, w, "waiting", json.dumps(dict(round=1, title=finding["cause"]["name"], callers=finding["callers"]), ensure_ascii=False)))
                self.store.note(db, cid, "sabab", "found", dict(calls=finding["cause"]["calls"]))

    # ---- fixing ---------------------------------------------------------------------------------------------

    def do_task(self, job):
        b = job["body"]
        a = post(self.url, job["id"], "task", b)
        with self.store.finish(job) as db:
            move(db, b["case"], "approved", "fixed", works=a["works"])
            self.store.note(db, b["case"], "bank", "fixed", dict(round=b["round"]))
            self.store.put(db, f"watch:{b['case']}:{b['round']}", "watch", dict(case=b["case"], round=b["round"]), prio=2)

    def do_watch(self, job):
        c = self.store.case(job["body"]["case"])
        with self.store.finish(job) as db:
            for cust in c["callers"]:
                self.store.put(db, f"call:{c['id']}:{c['round']}:{cust}", "call", dict(case=c["id"], round=c["round"], customer=cust), prio=2)
            db.execute("INSERT OR IGNORE INTO meta VALUES(?,?)", (f"callbacks:{c['id']}:{c['round']}", str(len(c["callers"]))))
            move(db, c["id"], "fixed", "calling")
            self.store.note(db, c["id"], "sabab", "calling", dict(customers=len(c["callers"])))

    def do_call(self, job):
        """One phone call. Every sentence has its own key, so a new worker continues where the last one died."""
        now = dt.datetime.now(ZONE)
        if os.environ.get("SABAB_HOURS") != "off" and not may_call(now):  # nobody is called at night. The tests switch this off.
            return self.store.later(job, next_opening(now).timestamp())
        b = job["body"]
        c, p = self.store.case(b["case"]), self.data.by_id[b["customer"]]
        talk = Callback(p["name"], p["lang"], c["title"])
        line, n = talk.start(), 0
        while talk.outcome is None and n < 6:
            key = f"{job['id']}:{n}"
            reply = self.store.saved(key)
            if reply is None:
                a = post(self.url, key, "phone", dict(case=c["id"], round=b["round"], customer=b["customer"], lang=p["lang"], n=n, line=line, works=c.get("works", False)))
                reply = self.store.save(key, job["id"], a["reply"])
            if reply is None:
                talk.outcome = "no_answer"
                break
            line = talk.hear(reply)
            n += 1
        with self.store.finish(job) as db:
            db.execute("INSERT OR IGNORE INTO steps VALUES(?,?,?,?)", (f"answer:{b['case']}:{b['round']}:{b['customer']}", job["id"], json.dumps(dict(outcome=talk.outcome, log=talk.log), ensure_ascii=False), time.time()))
            want = int(db.execute("SELECT value FROM meta WHERE key=?", (f"callbacks:{b['case']}:{b['round']}",)).fetchone()[0])
            have = db.execute("SELECT COUNT(*) FROM steps WHERE key LIKE ?", (f"answer:{b['case']}:{b['round']}:%",)).fetchone()[0]
            if have == want:
                self.store.put(db, f"settle:{b['case']}:{b['round']}", "settle", dict(case=b["case"], round=b["round"]), prio=1)

    def do_settle(self, job):
        b = job["body"]
        rows = self.store.db.execute("SELECT key, value FROM steps WHERE key LIKE ?", (f"answer:{b['case']}:{b['round']}:%",)).fetchall()
        got = {r["key"].rsplit(":", 1)[1]: json.loads(r["value"])["outcome"] for r in rows}
        yes, no = [c for c, o in got.items() if o == "fixed"], [c for c, o in got.items() if o == "not_fixed"]
        people = [c for c, o in got.items() if o not in ("fixed",)]  # everyone without a clear yes stays open, with a person
        works = bool(yes) and len(no) / (len(yes) + len(no)) <= ENOUGH_NO
        with self.store.finish(job) as db:
            if works:
                move(db, b["case"], "calling", "closed", yes=len(yes), no=len(no), handed=people)
                self.store.note(db, b["case"], "customers", "closed", dict(yes=len(yes), no=len(no), handed=len(people)))
            else:
                move(db, b["case"], "calling", "reopened", yes=len(yes), no=len(no), handed=people)
                self.store.note(db, b["case"], "customers", "reopened", dict(yes=len(yes), no=len(no)))

    def do_promise(self, job):
        """Ask the bank's system if it is done. If not, it reminds the person who promised."""
        a = post(self.url, job["id"], "nudge", job["body"])
        with self.store.finish(job) as db:
            if not a["done"]:
                self.store.note(db, None, "sabab", "reminded", job["body"])


def move(db, case_id: str, old: str, new: str, **more):
    """A case only moves from the state we think it is in."""
    r = db.execute("SELECT state, value FROM cases WHERE id=?", (case_id,)).fetchone()
    if not r or r["state"] != old:
        raise ValueError(f"{case_id} is {r and r['state']}, not {old}")
    db.execute("UPDATE cases SET state=?, value=?, version=version+1 WHERE id=?", (new, json.dumps({**json.loads(r["value"]), **more}, ensure_ascii=False), case_id))


def approve(store: Store, case_id: str, version: int, who: str):
    """The only door to a fix. No worker calls this; it needs a person and the version they saw."""
    with store.tx() as db:
        r = db.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
        if not r:
            raise KeyError(case_id)
        if r["version"] != version or r["state"] not in ("waiting", "reopened"):
            raise ValueError("this case changed since you looked at it")
        if not who or who.lower() in ("sabab", "system", "worker"):
            raise PermissionError("a person has to approve")
        v = json.loads(r["value"])
        if r["state"] == "reopened":
            v["round"] += 1
            v["callers"] = v.get("handed") or v["callers"]
        db.execute("UPDATE cases SET state='approved', value=?, version=version+1 WHERE id=?", (json.dumps({**v, "approved_by": who}, ensure_ascii=False), case_id))
        store.note(db, case_id, who, "approved", dict(round=v["round"]))
        store.put(db, f"task:{case_id}:{v['round']}", "task", dict(case=case_id, week=r["week"], round=v["round"]), prio=1)


def judge_week(data: Data, readings: dict, week: int, topics) -> dict:
    calls = [c for c in data.calls.values() if week - 6 <= c["week"] <= week]
    groups = topics.assign({c["id"]: c["turns"][readings[c["id"]]["problem"]["turn"]]["text"] for c in calls if readings[c["id"]]["problem"]})
    rows = [dict(id=c["id"], week=c["week"], day=c["day"], customer=c["customer"], team=c["team"], topic=groups.of.get(c["id"]), angry=readings[c["id"]]["mood"] is not None) for c in calls]
    b = Bank(data.people, [s for s in data.surveys if week - 6 <= s["week"] <= week], data.changes, rows, bank.START)
    f = b.judge(week, similar=groups.similar, name=groups.name)
    if f["verdict"] == "cause":
        p = f["cause"]["place"]
        mine = [r for r in rows if r["week"] == week and r["topic"] in (f["cause"]["topic"], *f["cause"]["also"])]
        f["callers"] = sorted({r["customer"] for r in mine if data.by_id[r["customer"]][p["facet"]] == p["value"]})
        f["proof"] = [r["id"] for r in mine if data.by_id[r["customer"]][p["facet"]] == p["value"]]
    return f


def main():
    from sabab import kit

    db, folder, url = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    data = Data(folder)
    reader, topics = kit.tools(os.environ.get("SABAB_MODE", "recorded"), data)
    w = Worker(Store(db), data, reader, topics, url, float(os.environ.get("SABAB_SPEED", "0")))
    parent = int(os.environ.get("SABAB_PARENT") or os.getppid())  # told by the starter, who may be gone before we are ready
    while os.getppid() == parent:  # if whoever started this worker is gone, it goes too. Its job goes back to the queue.
        if not w.step():
            time.sleep(0.05)


if __name__ == "__main__":
    main()
