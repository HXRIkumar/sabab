"""How well does the small reader do on wording it has never seen? Every sentence is tested by a reader that was not taught that sentence.

    python -m evals.unseen round-6

This is the number to trust on the dev bank. The normal rounds use sentences the reader was taught.
"""

import json
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from evals.teach_reader import data, lessons
from sabab.embed import Embedder
from sabab.read import ROLES

ROOT = Path(__file__).resolve().parents[1]


def main():
    e = Embedder()
    keep = ROOT / "run/meanings-teach.npz"
    e.keep(keep, load=True)
    X, y, g = data(e, every=6)
    Xs, ys = lessons(e)
    e.keep(keep)
    copies = 6
    gs = np.array([f"school-{i // copies}" for i in range(len(ys))])
    A, b, G = np.concatenate([X, Xs]), np.concatenate([y, ys]), np.concatenate([g, gs])
    school = np.arange(len(b)) >= len(y)
    out = {}
    for C in (0.5, 2.0):
        prob = np.zeros((len(b), 4))
        for tr, te in GroupKFold(6).split(A, b, G):
            m = LogisticRegression(C=C, max_iter=500, class_weight="balanced").fit(A[tr], b[tr])
            prob[te] = m.predict_proba(A[te])
        guess, res = prob.argmax(1), {}
        for k in (1, 2, 3):
            for name, part in (("bank", ~school), ("school", school)):
                tp = ((guess == k) & (b == k) & part).sum()
                res[f"{ROLES[k]} {name}"] = dict(precision=round(float(tp / max(1, ((guess == k) & part).sum())), 3), recall=round(float(tp / max(1, ((b == k) & part).sum())), 3))
        out[str(C)] = res
        if C == 2.0:  # where to put the bar for "this is a promise", with speech errors in half of the lines
            for bar in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
                yes = (prob[:, 3] >= bar) & school
                real = (b == 3) & school
                out[f"bar {bar}"] = dict(precision=round(float((yes & real).sum() / max(1, yes.sum())), 3), recall=round(float((yes & real).sum() / real.sum()), 3))
                print("bar", bar, out[f"bar {bar}"])
        print(C, {k: (v["precision"], v["recall"]) for k, v in res.items()}, flush=True)
    (ROOT / f"results/{sys.argv[1]}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
