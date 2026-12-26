"""Where does the trial break? Many made-up banks, no text: the topics are given, with some read wrong.

    python -m evals.stress 8 round-4

Each row turns one thing against it: fewer answers, smaller hits, more misreading.
"""

import json
import random
import sys
from pathlib import Path

from sabab.trial import Bank
from sabab.world import bank, words_dev

ROOT = Path(__file__).resolve().parents[1]


def one(seed, misread, calls=5000, hard=True, drop_answers=0.0):
    w, t = bank.build(words_dev, seed, calls_total=calls, hard=hard)
    r = random.Random(seed)
    names = sorted({x["topic"] for x in t["calls"].values()})
    rows = [dict(id=c["id"], week=c["week"], day=c["day"], customer=c["customer"], team=c["team"], angry=(t["calls"][c["id"]]["mood"] is not None) != (r.random() < misread / 2), topic=t["calls"][c["id"]]["topic"] if r.random() > misread else r.choice(names)) for c in w["calls"]]
    b = Bank(w["people"], [s for s in w["surveys"] if r.random() >= drop_answers], w["changes"], rows, bank.START)
    out = dict(found=0, unsure=0, missed=0, wrong=0, false_alarms=0, quiet=0, causes=0)
    bad = []
    for tw in t["weeks"][bank.LEAD :]:
        v = b.judge(tw["week"])
        if tw["kind"] != "cause":
            out["quiet"] += 1
            out["false_alarms"] += v["verdict"] == "cause"
            if v["verdict"] == "cause":
                bad.append((seed, tw["week"], "false alarm", v["cause"]["topic"]))
            continue
        out["causes"] += 1
        c = v.get("cause")
        right = v["verdict"] == "cause" and c["topic"] == tw["cause"] and {c["place"]["facet"]: c["place"]["value"]} == tw["who"]
        key = "found" if right else "wrong" if v["verdict"] == "cause" else "unsure" if v["verdict"] == "unsure" else "missed"
        out[key] += 1
        if not right:
            s = next((s for s in v["suspects"] if s["topic"] == tw["cause"]), {})
            bad.append((seed, tw["week"], tw["cause"], key, c and c["topic"], {k: s.get(k) for k in ("calls", "rose", "hurt", "hurt_p", "scored", "placed")}, (s.get("place") or {}).get("value"), (s.get("place") or {}).get("z")))
    return out, bad


def main():
    n, label = int(sys.argv[1]), sys.argv[2]
    rows = []
    for name, kw in {
        "hard bank": dict(misread=0.05), "one call in five misread": dict(misread=0.2), "half of the answers lost": dict(misread=0.05, drop_answers=0.5), "a quarter of the calls": dict(misread=0.05, calls=1250), "everything at once": dict(misread=0.2, drop_answers=0.5, calls=1250)}.items():
        tot, bad = {}, []
        for seed in range(500, 500 + n):
            o, b = one(seed, **kw)
            bad += b
            for k, v in o.items():
                tot[k] = tot.get(k, 0) + v
        rows.append(dict(case=name, banks=n, **tot, examples=[list(map(str, b)) for b in bad[:12]]))
        print(f"{name:28} found {tot['found']}/{tot['causes']}  not sure {tot['unsure']}  missed {tot['missed']}  wrong {tot['wrong']}  false alarms {tot['false_alarms']}/{tot['quiet']}", flush=True)
        for b in bad[: 5 if "-v" in sys.argv else 0]:
            print("    ", b)
    (ROOT / f"results/{label}.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
