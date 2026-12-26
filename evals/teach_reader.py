"""Teach the small reader on the DEV bank and on the school sentences. Reports a fair score: lines it is tested on were never in training."""

import re
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import GroupKFold

from sabab.embed import Embedder
from sabab.read import ROLES, WEIGHTS, features, signals
from sabab.world import bank, school

ROOT = Path(__file__).resolve().parents[1]


def data(embed, every=3):
    """Lines of the dev bank, clean and with speech errors."""
    X, y, g = [], [], []
    for name in ("dev", "dev-hard"):
        calls, truth = bank.read(ROOT / "data" / name, "calls")[::every], bank.read_truth(ROOT / "data" / name)["calls"]
        embed([t["text"] for c in calls for t in c["turns"]])
        for c in calls:
            tr = truth[c["id"]]
            parts = {1: tr.get("problem_any", [tr["problem"]]), 2: tr.get("mood_any", [tr["mood"]]), 3: [i for p in tr["promises"] for i in p.get("turn_any", [p["turn"]])]}
            X.append(features(embed([t["text"] for t in c["turns"]]), c))
            for t in c["turns"]:
                y.append(next((k for k, v in parts.items() if t["i"] in v), 0))
                g.append(re.sub(r"\d+", "#", t["text"])[:34])
    return np.concatenate(X), np.array(y), np.array(g)


def slip(s, rng):
    """One speech error: a word lost or a letter wrong."""
    w = s.split()
    k = int(rng.integers(len(w)))
    if len(w) > 3 and rng.random() < 0.5:
        del w[k]
    elif len(w[k]) > 3:
        j = int(rng.integers(1, len(w[k]) - 1))
        w[k] = w[k][:j] + w[k][j + 1 :]
    out = " ".join(w)
    return re.sub(r"[.,?!،؟।]", "", out) if rng.random() < 0.5 else out


def lessons(embed, seed=0, copies=6):
    """School sentences dropped at random places of an imagined call."""
    rng = np.random.default_rng(seed)
    X, y = [], []
    for bankname, label, who in (("PROMISE", 3, "agent"), ("NOT_PROMISE", 0, "agent"), ("OTHER_AGENT", 0, "agent"), ("MOOD", 2, "customer"), ("PROBLEM", 1, "customer"), ("OTHER_CUSTOMER", 0, "customer")):
        sents = getattr(school, bankname)
        said = [[s] * (copies // 2) + [slip(s, rng) for _ in range(copies - copies // 2)] for s in sents]
        embed([s for row in said for s in row])
        for row in said:
            for s, v in zip(row, embed(row)):
                first = who == "customer" and (rng.random() < {1: 0.65, 2: 0.03, 0: 0.2}[label])
                second = who == "customer" and not first and rng.random() < 0.4
                pos = rng.uniform(0.1, 0.3) if first else rng.uniform(0.35, 0.95)
                c = who == "customer"
                X.append(np.concatenate([v * 4, [c, not c, pos, first, second, min(len(s), 160) / 160, *([0, 0, 0, 0] if c else signals(s))]]))
                y.append(label)
    return np.array(X, dtype=np.float32), np.array(y)


def main():
    embed = Embedder()
    X, y, g = data(embed)
    Xs, ys = lessons(embed)
    guess = np.zeros_like(y)
    for tr, te in GroupKFold(5).split(X, y, g):
        m = LogisticRegression(C=2.0, max_iter=600, class_weight="balanced").fit(np.concatenate([X[tr], Xs]), np.concatenate([y[tr], ys]))
        guess[te] = m.predict(X[te])
    p, r, f, n = precision_recall_fscore_support(y, guess, labels=[1, 2, 3], zero_division=0)
    for k, role in enumerate(ROLES[1:]):
        print(f"{role:8} precision {p[k]:.3f} recall {r[k]:.3f} n {n[k]}")
    wrong = {}
    for i in np.where(guess != y)[0]:
        wrong.setdefault((ROLES[y[i]], ROLES[guess[i]], g[i]), 0)
        wrong[ROLES[y[i]], ROLES[guess[i]], g[i]] += 1
    for k, v in sorted(wrong.items(), key=lambda kv: -kv[1])[: int(sys.argv[1]) if len(sys.argv) > 1 else 14]:
        print(v, *k, sep=" | ")
    m = LogisticRegression(C=2.0, max_iter=600, class_weight="balanced").fit(np.concatenate([X, Xs]), np.concatenate([y, ys]))
    np.savez_compressed(WEIGHTS, W=m.coef_.T.astype(np.float32), b=m.intercept_.astype(np.float32))
    print("saved", WEIGHTS.name)


if __name__ == "__main__":
    main()
