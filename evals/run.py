"""Run the whole analysis on one bank and compare with the hidden truth.

    python -m evals.run dev round-1 [--recorded]
"""

import json
import sys
import time
from collections import Counter
from pathlib import Path

from sabab import kit
from sabab.read import check_claim, claim
from sabab.work import Data, judge_week
from sabab.world import bank

ROOT = Path(__file__).resolve().parents[1]


def measure(data, truth, readings, findings):
    calls, tc = data.calls, truth["calls"]
    judged = {w["week"] for w in truth["weeks"] if w["kind"] != "lead"}
    rows, checked, made_up = [], 0, 0
    for tw in truth["weeks"]:
        if tw["kind"] == "lead":
            continue
        f = findings[tw["week"]]
        row = dict(week=tw["week"], kind=tw["kind"], said=f["verdict"], score=f["score"])
        if tw["kind"] == "cause":
            row.update(hidden=tw["label"], change=tw["change"])
            mine = {c for c, t in tc.items() if t["topic"] == tw["cause"] and t["kind"] == "cause" and calls[c]["week"] == tw["week"]}
            if f["verdict"] == "cause":
                got, p = f["proof"], f["cause"]["place"]
                pure = sum(tc[c]["topic"] == tw["cause"] for c in got) / max(1, len(got))
                row.update(problem=pure >= 0.8, place=tw["who"] == {p["facet"]: p["value"]}, right_change=(f["change"]["id"] if f["change"] else None) == tw["change_id"],
                           pure=round(pure, 2), heard=round(len(mine & set(got)) / len(mine), 2), named=f["cause"]["name"], named_change=f["change"] and f["change"]["text"], size=f["size"])
            row["ok"] = bool(row.get("problem") and row.get("place") and row.get("right_change"))
        else:
            row["ok"] = f["verdict"] != "cause"
            row["reason"] = f.get("reason")
            if f["verdict"] == "cause":
                row["named"] = f["cause"]["name"]
        # every quote that this week could show as proof
        for cid in f.get("proof", []):
            r = readings[cid]
            for kind, turn in [("problem", r["problem"]["turn"]), ("mood", r["mood"] and r["mood"]["turn"])] + [("promise", p["turn"]) for p in r["promises"]]:
                c = claim(calls[cid], turn, kind) if turn is not None else None
                if c:
                    checked += 1
                    made_up += check_claim(c, calls) is not None
        rows.append(row)
    n = Counter()
    for cid, t in tc.items():
        if calls[cid]["week"] not in judged:
            continue
        r = readings[cid]
        n["promises"] += len(t["promises"])
        n["promises_right"] += sum(any(g["turn"] in p.get("turn_any", [p["turn"]]) and g["due"] == p["due"] for g in r["promises"]) for p in t["promises"])
        n["listed"] += len(r["promises"])
        n["listed_real"] += sum(any(g["turn"] in p.get("turn_any", [p["turn"]]) for p in t["promises"]) for g in r["promises"])
        n["calls"] += 1
        n["problem_right"] += r["problem"]["turn"] in t.get("problem_any", [t["problem"]])
        m = r["mood"] and r["mood"]["turn"]
        n["mood"] += t["mood"] is not None
        n["mood_right"] += t["mood"] is not None and m in t.get("mood_any", [t["mood"]])
        n["mood_listed"] += m is not None
    cause, quiet = [r for r in rows if r["kind"] == "cause"], [r for r in rows if r["kind"] != "cause"]
    total = dict(
        causes_found=sum(r["ok"] for r in cause), causes=len(cause), wrong_blame=sum(r["said"] == "cause" and not (r["problem"] and r["place"]) for r in cause),
        said_unsure=sum(r["said"] == "unsure" for r in rows), false_alarms=sum(not r["ok"] for r in quiet), quiet_weeks=len(quiet),
        quotes_checked=checked, quotes_made_up=made_up,
        promise_recall=round(n["promises_right"] / n["promises"], 4), promise_precision=round(n["listed_real"] / max(1, n["listed"]), 4), promises=n["promises"],
        problem_line=round(n["problem_right"] / n["calls"], 4), mood_recall=round(n["mood_right"] / n["mood"], 4), mood_precision=round(n["mood_right"] / max(1, n["mood_listed"]), 4), calls=n["calls"],
    )
    return total, rows


def main():
    name, label = sys.argv[1], sys.argv[2]
    data = Data(ROOT / "data" / name)
    reader, topics = kit.tools("recorded" if "--recorded" in sys.argv else "models", data)
    t0 = time.time()
    if hasattr(reader, "embed"):
        keep = ROOT / "run" / f"meanings-{name}.npz"
        reader.embed.keep(keep, load=True)
        known = len(reader.embed.seen)
        reader.embed([t["text"] for c in data.calls.values() for t in c["turns"]])
    readings = {c: reader.read(x) for c, x in data.calls.items()}
    t1 = time.time()
    if hasattr(reader, "embed") and len(reader.embed.seen) > known:
        reader.embed.keep(keep)
    findings = {w: judge_week(data, readings, w, topics) for w in data.weeks if w >= bank.LEAD}
    t2 = time.time()
    total, rows = measure(data, bank.read_truth(ROOT / "data" / name), readings, findings)
    total.update(read_seconds=round(t1 - t0, 1), meanings_from_disk=bool(hasattr(reader, "embed") and known), judge_seconds=round(t2 - t1, 1), bank=name, label=label)
    out = ROOT / "results" / f"{label}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(total=total, weeks=rows), ensure_ascii=False, indent=1))
    if "--recorded" not in sys.argv:
        topics.embed([x["text"] for x in data.changes])
        need = {t for c in data.calls.values() for t in [__import__("sabab.topics", fromlist=["plain"]).plain(c["turns"][readings[c["id"]]["problem"]["turn"]]["text"])]} | {x["text"] for x in data.changes}
        kit.record(data.folder, list(readings.values()), {t: topics.embed.seen[t] for t in need if t in topics.embed.seen})
    print(json.dumps(total, indent=1))
    for r in rows:
        if not r["ok"] or "-v" in sys.argv:
            print({k: v for k, v in r.items() if k != "score"})


if __name__ == "__main__":
    main()
