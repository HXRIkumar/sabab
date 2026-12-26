"""From sound: the system hears the recordings itself, reads what it heard, and points at a second. How far off is it?

    python -m evals.hearing sealed            hears with Whisper on this machine
    python -m evals.hearing sealed --again    only measures, from the saved transcripts
    python -m evals.hearing sealed --live     measures the transcripts that make live bought
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from sabab.read import check_claim, claim
from sabab.world import bank

ROOT = Path(__file__).resolve().parents[1]


def overlap(a, b):
    return min(a["t1"], b["t1"]) - max(a["t0"], b["t0"])


def words(s):
    import re

    return re.sub(r"[^\w\s]", "", s.lower()).split()


def errors(ref, hyp):
    d = np.arange(len(hyp) + 1)
    for i, r in enumerate(ref, 1):
        prev, d[0] = d.copy(), i
        for j, h in enumerate(hyp, 1):
            d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (r != h))
    return int(d[-1])


def measure(book, heard, calls, truth):
    off, kinds, wer, found, made_up, claims, speech = [], {}, {}, [0, 0, 0], 0, 0, 0.0
    for cid, h in heard.items():
        tr, times = truth[cid], book[cid]["turns"]
        call = {**h["call"], "id": cid}
        speech += h["seconds"]
        lang = tr["lang"]
        e, n = wer.get(lang, (0, 0))
        ref = [w for t in calls[cid]["turns"] for w in words(t["text"])]
        hyp = [w for t in sorted(h["call"]["turns"], key=lambda t: t["t0"]) for w in words(t["text"])]
        wer[lang] = (e + errors(ref, hyp), n + len(ref))
        r = h["reading"]
        want = [("problem", tr["problem"]), ("mood", tr["mood"])]
        got = dict(problem=r["problem"] and r["problem"]["turn"], mood=r["mood"] and r["mood"]["turn"])
        for kind, i in want:
            if i is None or got[kind] is None:
                continue
            c = claim(call, got[kind], kind)
            claims += 1
            made_up += check_claim(c, {cid: call}) is not None
            d = abs(c["at"] - times[i]["t0"])
            off.append(d)
            kinds.setdefault(kind, []).append(d)
        for p in tr["promises"]:
            found[0] += 1
            true = times[p["turn"]]
            best = [q for q in r["promises"] if overlap(call["turns"][q["turn"]], true) > 0]
            if best:
                c = claim(call, best[0]["turn"], "promise")
                claims += 1
                made_up += check_claim(c, {cid: call}) is not None
                found[1] += any(q["due"] == p["due"] for q in best)
                off.append(abs(c["at"] - true["t0"]))
                kinds.setdefault("promise", []).append(off[-1])
    q = lambda x, p: round(float(np.percentile(x, p)), 2)
    return dict(calls=len(heard), minutes=round(speech / 60, 1), languages={k: sum(t["lang"] == k for t in (truth[c] for c in heard)) for k in ("en", "ar", "hi")}, claims=claims, quotes_made_up=made_up,
                seconds_off_middle=q(off, 50), seconds_off_95=q(off, 95), within_1s=round(float(np.mean(np.array(off) <= 1)), 3), within_3s=round(float(np.mean(np.array(off) <= 3)), 3),
                by_kind={k: dict(n=len(v), middle=q(v, 50), p95=q(v, 95)) for k, v in kinds.items()}, promises=found[0], promises_right_day=found[1], hours_to_hear_one_hour=round(float(np.median([h['took'] / h['seconds'] for h in heard.values() if h.get('took')] or [0])), 2), words_wrong={k: round(e / n, 3) for k, (e, n) in wer.items()})


def main():
    name, live = sys.argv[1], "--live" in sys.argv
    folder = ROOT / "data" / name
    book = json.loads((folder / "audio_truth.json").read_text())
    path = folder / ("heard-live.json" if live else "heard.json")
    heard = json.loads(path.read_text()) if path.exists() else {}
    calls = {c["id"]: c for c in bank.read(folder, "calls")}
    if "--again" not in sys.argv:
        from sabab import kit
        from sabab.work import Data

        reader, _ = kit.tools("models", Data(folder))
        if not live:
            import time

            from sabab.ears import Ears

            ears, wav = Ears(), ROOT / "run/hear.wav"
            wav.parent.mkdir(exist_ok=True)
            for i, (cid, b) in enumerate(book.items()):
                if "--only" in sys.argv and cid not in sys.argv or cid in heard and heard[cid].get("voices") == b["voices"]:
                    continue
                t0 = time.time()
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(folder / f"two/{cid}.m4a"), "-ar", "16000", "-ac", "2", "-c:a", "pcm_s16le", str(wav)], check=True)
                h = ears.hear(wav)
                heard[cid] = dict(call=dict(id=cid, lang=h["lang"], turns=h["turns"]), seconds=b["seconds"], bars=b["bars"], voices=b["voices"], took=round(time.time() - t0, 1))
                if i % 10 == 0:
                    path.write_text(json.dumps(heard, ensure_ascii=False))
                    print(i, "of", len(book), flush=True)
        for cid, h in heard.items():
            h["call"].update(id=cid, date=calls[cid]["date"])
            h["reading"] = reader.read(h["call"])
        path.write_text(json.dumps(heard, ensure_ascii=False))
    out = measure(book, heard, calls, bank.read_truth(folder)["calls"])
    (ROOT / f"results/hearing-{name}{'-live' if live else ''}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
