"""The bank's own systems, simulated, in a separate process with a separate database.

It receives tasks, nudges and phone calls. Every request carries a key. It counts how often it was ASKED and how
often it ACTED, so a test can see if anything happened twice.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS acts(key TEXT PRIMARY KEY, kind TEXT, body TEXT, answer TEXT, asked INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS effects(n INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT, kind TEXT);
"""

REPLIES = {  # what simulated customers say. The first list answers "is now a good moment?"
    "hello": {"en": ["Yes, go ahead.", "Yeah, who is this? Okay, tell me.", "Sure."], "ar": ["إي تفضل.", "نعم، تفضلي.", "هلا، قولي."], "hi": ["हाँ, बोलिए।", "जी, बताइए।", "हाँ जी।"]},
    "yes": {"en": ["Yes, it works now, thank you!", "Yes! It came this morning.", "It's fixed, yes.", "All good now."], "ar": ["إي انحلت، مشكورين.", "نعم، كل شي تمام الحين.", "إي وصلت اليوم الصبح."], "hi": ["हाँ, अब ठीक है, thank you।", "जी, हो गया।", "हाँ, आज सुबह मिल गया।"]},
    "no": {"en": ["No, still nothing.", "No, it's the same as before.", "Honestly, it still doesn't work."], "ar": ["لا، لين الحين نفس الشي.", "لا والله، ما تغير شي.", "ما وصل شي لين الحين."], "hi": ["नहीं, अभी तक नहीं हुआ।", "नहीं, वैसा ही है।"]},
    "doubt": {"en": ["I don't know, I haven't checked.", "Maybe, I'm not sure."], "ar": ["ما أدري، ما جربت.", "يمكن."], "hi": ["पता नहीं, देखा नहीं अभी।"]},
}


def h(*parts) -> float:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


class Bankside:
    def __init__(self, path, bad_first_fix=()):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=30, isolation_level=None, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        self.lock, self.bad = threading.Lock(), set(bad_first_fix)

    def ask(self, key: str, kind: str, body: dict) -> dict:
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT answer FROM acts WHERE key=?", (key,)).fetchone()
            if row:
                self.db.execute("UPDATE acts SET asked=asked+1 WHERE key=?", (key,))
                self.db.execute("COMMIT")
                return {**json.loads(row[0]), "again": True}
            answer = self.act(kind, body)
            self.db.execute("INSERT INTO acts(key, kind, body, answer) VALUES(?,?,?,?)", (key, kind, json.dumps(body, ensure_ascii=False), json.dumps(answer, ensure_ascii=False)))
            self.db.execute("INSERT INTO effects(key, kind) VALUES(?,?)", (key, kind))
            self.db.execute("COMMIT")
            return answer

    def act(self, kind: str, b: dict) -> dict:
        if kind == "task":  # a person in the bank does the work. For some cases the first repair doesn't help.
            return dict(done=True, works=not (b["week"] in self.bad and b["round"] == 1))
        if kind == "nudge":
            return dict(done=h("done", b["call"], b["turn"]) < 0.6)
        if kind == "phone":  # one sentence to a customer, and what they answer
            c, lang = b["customer"], b["lang"]
            works = b["works"] and h("fix", c, b["case"]) > 0.05  # even a good repair misses a few people
            if b["n"] == 0:
                if h("away", c, b["case"], b["round"]) < 0.08:
                    return dict(reply=None)
                pool = REPLIES["hello"][lang]
            elif b["n"] == 1 and h("unsure", c, b["case"]) < 0.1:
                pool = REPLIES["doubt"][lang]
            else:
                pool = REPLIES["yes" if works else "no"][lang]
            return dict(reply=pool[int(h("r", c, b["n"], b["case"]) * 0.999 * len(pool))])
        return dict(ok=True)

    def counts(self):
        a = self.db.execute("SELECT COUNT(*), COALESCE(SUM(asked),0) FROM acts").fetchone()
        e = self.db.execute("SELECT COUNT(*), COUNT(DISTINCT key) FROM effects").fetchone()
        return dict(keys=a[0], asked=a[1], acted=e[0], acted_twice=e[0] - e[1])


def serve(path, port: int, bad=()):
    side = Bankside(path, bad)

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            m = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            out = json.dumps(side.ask(m["key"], m["kind"], m["body"]), ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def do_GET(self):
            out = json.dumps(side.counts()).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *a):
            pass

    server, parent = ThreadingHTTPServer(("127.0.0.1", port), H), int(os.environ.get("SABAB_PARENT") or os.getppid())

    def watch():
        while os.getppid() == parent:
            time.sleep(0.5)
        os._exit(0)  # nobody is left to talk to

    threading.Thread(target=watch, daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    serve(sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] else [])
