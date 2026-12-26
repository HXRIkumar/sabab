"""Learn the shape for grouping on the DEV bank. Checked fairly: learn on half of the problems, test on the other half."""

import sys

import numpy as np

from sabab.embed import Embedder
from sabab.topics import SHAPE, join_groups, plain, script
from sabab.world import words_dev as W

EXTRA = dict(en=["Hello, can you hear me?", "Good morning.", "Please help me with it."], ar=["ألو، صباح الخير.", "ممكن تساعدني لو سمحت؟"], hi=["Hello, नमस्ते।", "Please मेरी मदद कीजिए।"])


def lines():
    out = []
    for c in W.CAUSES + W.TRAILS + W.EVERYDAY:
        for lang in ("en", "ar", "hi"):
            for s in c[lang]:
                s = plain(s.replace("{n}", "8").replace("{amt}", "8"))
                for a, b in (("", ""), (W.OPEN[lang][0] + " ", ""), (W.OPEN[lang][1] + " ", " " + W.TAIL[lang][3]), ("", " " + plain(W.TAIL[lang][2].replace("{n}", "8")))):
                    out.append((c["id"], lang, a + s + b))
    return out


def fit(V, T, L, keep):
    mean = {x: V[(L == x) & keep].mean(0) for x in ("en", "ar", "hi")}
    X = np.stack([v - mean[x] for v, x in zip(V, L)])
    Sw = np.zeros((V.shape[1],) * 2)
    for t in set(T[keep]):
        d = X[(T == t) & keep]
        d = d - d.mean(0)
        Sw += d.T @ d
    Sw /= keep.sum()
    return mean, X, Sw


def shape(Sw, r):
    val, vec = np.linalg.eigh(Sw + r * np.trace(Sw) / len(Sw) * np.eye(len(Sw)))
    return (vec / np.sqrt(val)) @ vec.T


def score(S, T, join):
    g = join_groups(S, np.ones(len(S)), join)
    same, truth = g[:, None] == g[None], T[:, None] == T[None]
    iu = np.triu_indices(len(T), 1)
    tp = (same & truth)[iu].sum()
    p, r = tp / max(1, same[iu].sum()), tp / truth[iu].sum()
    return 2 * p * r / max(1e-9, p + r), p, r


def main():
    E = Embedder()
    data = lines()
    T, L, X = np.array([d[0] for d in data]), np.array([d[1] for d in data]), [d[2] for d in data]
    V = E(X)
    names = sorted(set(T))
    rng = np.random.default_rng(3)
    best = {}
    for r in (0.05, 0.2, 0.5, 1, 3, 1000):
        for j in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4):
            got = []
            for _ in range(4):
                half = set(rng.permutation(names)[: len(names) // 2])
                keep = np.array([t in half for t in T])
                mean, C, Sw = fit(V, T, L, keep)
                Y = C[~keep] @ shape(Sw, r)
                Y /= np.linalg.norm(Y, axis=1, keepdims=True)
                got.append(score(Y @ Y.T, T[~keep], j))
            best[r, j] = np.mean(got, 0)
    for k, v in sorted(best.items(), key=lambda kv: -kv[1][0])[:6]:
        print("ridge, join", k, "F1 %.3f precision %.3f recall %.3f (problems never seen in training)" % tuple(v))
    print("without step 2:", ["%.3f" % x for x in max((v for k, v in best.items() if k[0] == 1000), key=lambda v: v[0])])
    r = max(best, key=lambda k: best[k][0])[0]
    mean, _, Sw = fit(V, T, L, np.ones(len(T), bool))
    np.savez_compressed(SHAPE, A=shape(Sw, r).astype(np.float32), **{k: v.astype(np.float32) for k, v in mean.items()})
    print("saved", SHAPE.name, SHAPE.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    main()
