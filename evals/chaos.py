"""Kill workers at random while the whole job runs, then compare with a run nobody disturbed.

    python -m evals.chaos sealed 60          the whole bank, 60 kills
    python -m evals.chaos dev 25 --weeks 9   a shorter one for make check

Checks: every call read once, same findings byte for byte, every outside action done once, every case ends on customers' answers.
"""

import hashlib
import json
import os
import random
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from sabab.store import Store
from sabab.work import Data, approve, fill
from sabab.world import bank

ROOT = Path(__file__).resolve().parents[1]


def run(data, weeks, kills, port, seed=0, workers=4, mode="recorded", approve_first=3, only=None):
    rng = random.Random(seed)
    tmp = Path(tempfile.mkdtemp(prefix="sabab-", dir=ROOT / "run"))
    env = {**os.environ, "SABAB_MODE": mode, "SABAB_LEASE": "2.0", "SABAB_MAX_TRIES": "60", "SABAB_HOURS": "off", "SABAB_PARENT": str(os.getpid()), "SABAB_SPEED": "0.002" if kills else "0", "PYTHONPATH": str(ROOT / "src")}
    store = Store(tmp / "work.db")
    fill(store, data, weeks)
    weeks[-1]  # for one case the first repair will not help
    procs, killed, bank_kills, t0, approved = {}, 0, 0, time.time(), []

    def start_bank():
        return subprocess.Popen([sys.executable, "-m", "sabab.bankside", str(tmp / "bank.db"), str(port), ",".join(str(w) for w in bad)], env=env, stderr=subprocess.DEVNULL)

    judged = [w for w in weeks if w >= bank.LEAD]
    bad = [w for w in judged][1:2]
    side = start_bank()
    spawn = lambda: subprocess.Popen([sys.executable, "-m", "sabab.work", str(tmp / "work.db"), str(data.folder), f"http://127.0.0.1:{port}"], env=env, stderr=subprocess.DEVNULL)
    next_kill = time.time() + 2.5
    try:
        while True:
            for i in range(workers):
                if i not in procs or procs[i].poll() is not None:
                    procs[i] = spawn()
            if killed < kills and time.time() > next_kill:
                if rng.random() < 0.12:  # sometimes the bank's side dies too
                    side.send_signal(signal.SIGKILL), side.wait()
                    side = start_bank()
                    bank_kills += 1
                else:
                    p = procs[rng.randrange(workers)]
                    p.send_signal(signal.SIGKILL), p.wait()
                    killed += 1
                next_kill = time.time() + rng.uniform(0.15, 1.1)
            findings = store.db.execute("SELECT COUNT(*) FROM findings").fetchone()[0]
            for c in store.cases():  # a script stands in for the person who says yes
                if c["state"] in ("waiting", "reopened") and (c["id"] in only if only else len(approved) < approve_first or c["id"] in approved or c["week"] in bad):
                    approve(store, c["id"], c["version"], "test script")
                    if c["id"] not in approved:
                        approved.append(c["id"])
            open_jobs = store.db.execute("SELECT COUNT(*) FROM jobs WHERE state!='done'").fetchone()[0]
            moving = [c for c in store.cases() if c["id"] in approved and c["state"] != "closed"]
            if findings == len(judged) and not open_jobs and not moving:
                break
            if time.time() - t0 > 1500:
                raise TimeoutError(store.counts())
            time.sleep(0.05)
        effects = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}", timeout=5).read())
        rows = store.db.execute("SELECT call, value FROM readings ORDER BY call").fetchall()
        finds = store.db.execute("SELECT week, value FROM findings ORDER BY week").fetchall()
        cases = store.cases()
        return dict(
            seconds=round(time.time() - t0, 1), kills=killed, bank_kills=bank_kills, calls=len(rows), dead=store.db.execute("SELECT COUNT(*) FROM jobs WHERE state='dead'").fetchone()[0],
            retried=store.db.execute("SELECT COUNT(*) FROM jobs WHERE tries>1").fetchone()[0], effects=effects,
            readings=hashlib.sha256("".join(r["value"] for r in rows).encode()).hexdigest(), findings=hashlib.sha256("".join(r["value"] for r in finds).encode()).hexdigest(),
            reminded=store.db.execute("SELECT COUNT(*) FROM events WHERE what='reminded'").fetchone()[0], cases=[dict(id=c["id"], state=c["state"], rounds=c["round"], yes=c.get("yes"), no=c.get("no"), handed=len(c.get("handed", [])), called=len(c["callers"])) for c in cases if c["id"] in approved],
            events=[dict(case=e["case_id"], who=e["who"], what=e["what"]) for e in store.db.execute("SELECT * FROM events WHERE case_id IS NOT NULL ORDER BY n") if e["case_id"] in approved],
        ), killed
    finally:
        for p in [*procs.values(), side]:
            if p.poll() is None:
                p.kill()
                p.wait()


def main():
    name, kills = sys.argv[1], int(sys.argv[2])
    (ROOT / "run").mkdir(exist_ok=True)
    data = Data(ROOT / "data" / name)
    weeks = data.weeks[: int(sys.argv[sys.argv.index("--weeks") + 1])] if "--weeks" in sys.argv else data.weeks
    port = int(os.environ.get("SABAB_TEST_PORT", "4105"))
    calm, _ = run(data, weeks, 0, port)
    total, runs = 0, []
    while total < kills:  # the job is over before all kills are used up, so it runs again, and each run is checked
        r, k = run(data, weeks, kills - total, port, seed=len(runs) + 1, only=[c["id"] for c in calm["cases"]])  # the same cases get a yes, whatever order they are found in
        total += k
        runs.append(r)
        print(f"  run {len(runs)}: {k} workers killed, {r['bank_kills']} kills on the bank's side, {r['calls']} calls", flush=True)
    r = runs[-1]
    want = sum(c["week"] in weeks for c in data.calls.values())
    every = lambda test: all(test(r) for r in runs)
    checks = {
        "every call read, in every run": every(lambda r: r["calls"] == want), "no job given up": every(lambda r: r["dead"] == 0), "same readings as without kills, byte for byte": every(lambda r: r["readings"] == calm["readings"]),
        "same findings as without kills, byte for byte": every(lambda r: r["findings"] == calm["findings"]), "no outside action done twice": every(lambda r: r["effects"]["acted_twice"] == 0),
        "every reminder sent once": every(lambda r: r["reminded"] == calm["reminded"] > 0), "same outside actions as without kills": every(lambda r: r["effects"]["acted"] == calm["effects"]["acted"]), "at least 3 cases closed by customers": every(lambda r: sum(c["state"] == "closed" for c in r["cases"]) >= 3),
        "one bad fix was opened again": every(lambda r: any(c["rounds"] > 1 for c in r["cases"])),
    }
    asked, acted = sum(x["effects"]["asked"] for x in runs), sum(x["effects"]["acted"] for x in runs)
    out = dict(bank=name, workers_killed=total, bank_side_killed=sum(x["bank_kills"] for x in runs), runs=len(runs), calls=r["calls"], asked=asked, acted=acted, checks=checks, without_kills=calm, with_kills=runs[0], all_runs=[{k: v for k, v in x.items() if k != "events"} for x in runs])
    if "--save" in sys.argv:
        (ROOT / "results/chaos.json").write_text(json.dumps(out, indent=1))
    print(f"workers killed {total}, bank side killed {out['bank_side_killed']}, jobs picked up again {sum(x['retried'] for x in runs)}, asked {asked} times, acted {acted} times")
    for k, v in checks.items():
        print("  ok  " if v else "  FAIL", k)
    for c in r["cases"]:
        print("  ", c)
    sys.exit(not all(checks.values()))


if __name__ == "__main__":
    main()
