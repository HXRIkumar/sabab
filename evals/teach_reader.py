"""Teach the small reader on the DEV bank and on the school sentences. Reports a fair score: lines it is tested on were never in training."""

import re
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import GroupKFold

from sabab.embed import Embedder
from sabab.read import ROLES, WEIGHTS, features
from sabab.world import bank, school

ROOT = Path(__file__).resolve().parents[1]


def data(embed, every=3):
    calls, truth = bank.read(ROOT / "data/dev", "calls")[::every], bank.read_truth(ROOT / "data/dev")["calls"]
    embed([t["text"] for c in calls for t in c["turns"]])
    X, y, g = [], [], []
    for c in calls:
        tr = truth[c["id"]]
        X.append(features(embed([t["text"] for t in c["turns"]]), c))
        for t in c["turns"]:
            y.append(1 if t["i"] == tr["problem"] else 2 if t["i"] == tr["mood"] else 3 if t["i"] in [p["turn"] for p in tr["promises"]] else 0)
            g.append(re.sub(r"\d+", "#", t["text"])[:34])
    return np.concatenate(X), np.array(y), np.array(g)


def lessons(embed, seed=0, copies=6):
    """School sentences dropped at random places of an imagined call."""
    rng = np.random.default_rng(seed)
    X, y = [], []
    for bankname, label, who in (("PROMISE", 3, "agent"), ("NOT_PROMISE", 0, "agent"), ("OTHER_AGENT", 0, "agent"), ("MOOD", 2, "customer"), ("PROBLEM", 1, "customer"), ("OTHER_CUSTOMER", 0, "customer")):
        sents = getattr(school, bankname)
        V = embed(sents)
        for s, v in zip(sents, V):
            for _ in range(copies):
                first = who == "customer" and (rng.random() < {1: 0.65, 2: 0.03, 0: 0.2}[label])
                second = who == "customer" and not first and rng.random() < 0.4
                pos = rng.uniform(0.1, 0.3) if first else rng.uniform(0.35, 0.95)
                c = who == "customer"
                X.append(np.concatenate([v * 4, [c, not c, pos, first, second, min(len(s), 160) / 160]]))
                y.append(label)
    return np.array(X, dtype=np.float32), np.array(y)


def main():
    embed = Embedder()
    X, y, g = data(embed)
    Xs, ys = lessons(embed)
    guess = np.zeros_like(y)
    for tr, te in GroupKFold(5).split(X, y, g):
        m = LogisticRegression(C=0.5, max_iter=600, class_weight="balanced").fit(np.concatenate([X[tr], Xs]), np.concatenate([y[tr], ys]))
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
    m = LogisticRegression(C=0.5, max_iter=600, class_weight="balanced").fit(np.concatenate([X, Xs]), np.concatenate([y, ys]))
    np.savez_compressed(WEIGHTS, W=m.coef_.T.astype(np.float32), b=m.intercept_.astype(np.float32))
    print("saved", WEIGHTS.name)


if __name__ == "__main__":
    main()
