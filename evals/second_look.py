"""Can the bigger local model tell a promise from a hope? Tested on the school sentences, which it was never tuned on.

    python -m evals.second_look
"""

import json
import time
from pathlib import Path

from sabab import llm
from sabab.world import school

ROOT = Path(__file__).resolve().parents[1]


def main():
    ask = llm.Saved(ROOT / "run/second_look.jsonl", llm.Local())
    rows = [(s, True) for s in school.PROMISE] + [(s, False) for s in school.NOT_PROMISE]
    t0, tp, fp, fn, tn, bad = time.time(), 0, 0, 0, 0, []
    for s, want in rows:
        got = llm.is_promise(ask, s)
        tp += got and want
        fp += got and not want
        fn += (not got) and want
        tn += (not got) and not want
        if got != want:
            bad.append((want, s))
    out = dict(sentences=len(rows), precision=round(tp / max(1, tp + fp), 3), recall=round(tp / max(1, tp + fn), 3), seconds_each=round((time.time() - t0) / len(rows), 2), wrong=bad)
    (ROOT / "results/second-look.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print({k: v for k, v in out.items() if k != "wrong"})
    for b in bad[:20]:
        print(b)


if __name__ == "__main__":
    main()
