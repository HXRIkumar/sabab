"""The web server. Serves the page, the recorded results, and a live engine you can break on purpose."""

from __future__ import annotations

import asyncio
import json
import os
import signal
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from sabab.callback import _LATER, understand
from sabab.store import Store
from sabab.work import approve, fill

ROOT = Path(__file__).resolve().parents[2]
WEB, RUN = ROOT / "web", ROOT / "run"
PORT = int(os.environ.get("SABAB_PORT", "4100"))
BANK_PORT = PORT + 1


@asynccontextmanager
async def life(_app):
    yield
    engine.stop()


app = FastAPI(title="Sabab", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=life)


class Engine:
    """Real worker processes on a real queue. The kill button sends a real SIGKILL."""

    def __init__(self):
        self.workers: dict[int, subprocess.Popen] = {}
        self.bank = self.store = self.data = None
        self.kills, self.started, self.want = 0, None, 3

    def _data(self):
        if self.data is None:
            from sabab.work import Data

            self.data = Data(ROOT / "data" / os.environ.get("SABAB_BANK", "sealed"))
        return self.data

    def spawn(self):
        env = {**os.environ, "SABAB_MODE": "recorded", "SABAB_LEASE": "3", "SABAB_SPEED": "0.012", "SABAB_PARENT": str(os.getpid()), "PYTHONPATH": str(ROOT / "src")}
        p = subprocess.Popen([sys.executable, "-m", "sabab.work", str(self.path), str(self._data().folder), f"http://127.0.0.1:{BANK_PORT}"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.workers[p.pid] = p

    def start(self):
        self.stop()
        RUN.mkdir(exist_ok=True)
        tag = uuid.uuid4().hex[:8]
        for old in RUN.glob("live-*"):
            old.unlink(missing_ok=True)
        self.path, bank_db = RUN / f"live-{tag}.db", RUN / f"live-bank-{tag}.db"
        self.store = Store(self.path)
        fill(self.store, self._data())
        self.bank = subprocess.Popen([sys.executable, "-m", "sabab.bankside", str(bank_db), str(BANK_PORT)], env={**os.environ, "SABAB_PARENT": str(os.getpid()), "PYTHONPATH": str(ROOT / "src")}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.kills, self.started, self.ended = 0, time.time(), None
        for _ in range(self.want):
            self.spawn()

    def tend(self):
        """A dead worker is replaced. Its job comes back when the lease runs out."""
        if not self.started:
            return
        for pid, p in list(self.workers.items()):
            if p.poll() is not None:
                del self.workers[pid]
        if self.ended is not None:  # the job is done, so nobody has to stay
            for p in self.workers.values():
                p.kill()
                p.wait()
            self.workers.clear()
        else:
            while len(self.workers) < self.want:
                self.spawn()

    def kill(self):
        alive = [p for p in self.workers.values() if p.poll() is None]
        if not alive:
            return None
        p = min(alive, key=lambda p: p.pid)
        p.send_signal(signal.SIGKILL)
        p.wait()
        self.kills += 1
        return p.pid

    def stop(self):
        for p in [*self.workers.values(), *([self.bank] if self.bank else [])]:
            if p.poll() is None:
                p.kill()
                p.wait()
        self.workers, self.bank, self.started = {}, None, None

    def state(self):
        if not self.started:
            return dict(on=False)
        db = self.store.db
        total = len(self._data().calls)
        read = db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
        weeks = {r["week"]: json.loads(r["value"])["verdict"] for r in db.execute("SELECT * FROM findings")}
        leased = db.execute("SELECT COUNT(*) FROM jobs WHERE state='leased'").fetchone()[0]
        retried = db.execute("SELECT COUNT(*) FROM jobs WHERE tries>1").fetchone()[0]
        if len(weeks) == 16 and self.ended is None:
            self.ended = time.time()
        return dict(on=True, total=total, read=read, weeks=weeks, workers=[p.pid for p in self.workers.values() if p.poll() is None], leased=leased, retried=retried, kills=self.kills,
                    twice=read - db.execute("SELECT COUNT(DISTINCT call) FROM readings").fetchone()[0], seconds=round((self.ended or time.time()) - self.started, 1), done=self.ended is not None)


engine = Engine()


@app.get("/api/health")
def health():
    return dict(ok=True, live=True)


@app.post("/api/live/start")
def live_start():
    engine.start()
    return engine.state()


@app.post("/api/live/kill")
def live_kill():
    pid = engine.kill()
    if pid is None:
        raise HTTPException(409, "nothing is running")
    return dict(killed=pid)


@app.get("/api/live")
async def live(request: Request):
    async def stream():
        while not await request.is_disconnected():
            engine.tend()
            yield f"data: {json.dumps(engine.state())}\n\n"
            await asyncio.sleep(0.35)

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})


# ---- cases a person can decide on ---------------------------------------------------------------------------

_store: Store | None = None


def cases_store() -> Store:
    """A small database for the visitor, filled from the recorded findings."""
    global _store
    if _store is None:
        RUN.mkdir(exist_ok=True)
        _store = Store(RUN / "cases.db")
        rows = json.loads((WEB / "data/bank.json").read_text())["weeks"]
        with _store.tx() as db:
            for w in rows:
                if w["verdict"] == "cause":
                    db.execute("INSERT OR IGNORE INTO cases(id, week, state, value) VALUES(?,?,?,?)", (f"case-{w['week']:02d}", w["week"], "waiting", json.dumps(dict(round=1, title=w["title"], callers=[]), ensure_ascii=False)))
    return _store


class Yes(BaseModel):
    version: int
    who: str = Field(min_length=1, max_length=60)


@app.get("/api/cases")
def cases():
    return [{k: c[k] for k in ("id", "week", "state", "version", "title")} for c in cases_store().cases()]


@app.post("/api/cases/{case_id}/approve")
def say_yes(case_id: str, body: Yes):
    try:
        approve(cases_store(), case_id, body.version, body.who)
    except KeyError:
        raise HTTPException(404, "no such case") from None
    except PermissionError as e:
        raise HTTPException(403, str(e)) from None
    except ValueError as e:
        raise HTTPException(409, str(e)) from None
    return cases_store().case(case_id)


# ---- the call back, with the visitor as the customer --------------------------------------------------------

class Say(BaseModel):
    text: str = Field(min_length=1, max_length=400)


@app.post("/api/understand")
def heard(body: Say):
    """What a customer's own words mean on a call back. The words are data: they can only become one of these seven."""
    return dict(means="later" if _LATER.search(body.text) and understand(body.text) == "unclear" else understand(body.text))


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


for page in ("bank", "proof"):
    app.add_api_route(f"/{page}", (lambda p: lambda: FileResponse(WEB / f"{p}.html"))(page), include_in_schema=False)
app.mount("/", StaticFiles(directory=WEB), name="web")


def main():
    import uvicorn

    print(f"\n  Sabab is open:  http://localhost:{PORT}\n", flush=True)
    if sys.stdout.isatty():
        threading.Timer(1.2, webbrowser.open, [f"http://localhost:{PORT}"]).start()
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
