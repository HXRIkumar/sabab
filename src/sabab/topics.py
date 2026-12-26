"""Grouping what customers say into problems, across Arabic, English and Hinglish. No list of topics is given.

Three small steps make a 118 MB model good enough:
1. Take away each language's own average, so an Arabic and an English line about the same thing come close.
2. Shrink the directions in which lines about ONE problem differ anyway (learned on the dev bank, used on new problems).
3. Join groups from the bottom up until the next join would be too far.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

SHAPE = Path(__file__).with_name("topics.npz")
JOIN = 0.20  # how alike two groups must be to be one problem. Tuned on the dev bank.


def script(text: str) -> str:
    return "ar" if re.search(r"[\u0600-\u06ff]", text) else "hi" if re.search(r"[\u0900-\u097f]", text) else "en"


def plain(text: str) -> str:
    return re.sub(r"\d+", "8", text)


def join_groups(S: np.ndarray, n: np.ndarray, stop: float) -> np.ndarray:
    """Average-link grouping on a similarity matrix, each line weighted by the number of calls (its square root)."""
    k = len(S)
    S, w = S.astype(np.float64).copy(), np.sqrt(n.astype(np.float64))
    np.fill_diagonal(S, -9)
    of, alive = np.arange(k), np.ones(k, bool)
    while True:
        i, j = divmod(int(S.argmax()), k)
        if S[i, j] < stop:
            return of
        i, j = min(i, j), max(i, j)
        S[i] = (S[i] * w[i] + S[j] * w[j]) / (w[i] + w[j])
        S[:, i] = S[i]
        S[i, i] = -9
        S[j], S[:, j] = -9, -9
        w[i] += w[j]
        alive[j] = False
        of[of == j] = i


class Groups:
    def __init__(self, of, lines, vec, sayings, change_vec):
        self.of, self._lines, self._vec, self._sayings, self._change = of, lines, vec, sayings, change_vec

    def name(self, topic) -> str:
        """The clearest line a customer said: the one closest to the middle of the group, English if there is one."""
        return self._sayings[topic]

    def similar(self, topic, text: str) -> float:
        return float(self._vec[topic] @ self._change(text))


class Topics:
    def __init__(self, embed, shape: Path = SHAPE, join: float = JOIN):
        self.embed, self.join = embed, join
        z = np.load(shape)
        self.mean, self.A = {k: z[k] for k in ("en", "ar", "hi")}, z["A"]
        self.memo = {}

    def turn(self, texts: list[str]) -> np.ndarray:
        new = [t for t in dict.fromkeys(texts) if t not in self.memo]
        if new:
            for t, v in zip(new, self.embed(new)):
                x = (v - self.mean[script(t)]) @ self.A
                self.memo[t] = x / np.linalg.norm(x)
        return np.stack([self.memo[t] for t in texts])

    def assign(self, lines: dict[str, str]) -> Groups:
        count = Counter(plain(t) for t in lines.values())
        uniq = sorted(count)
        V = self.turn(uniq)
        g = join_groups(V @ V.T, np.array([count[u] for u in uniq]), self.join)
        at = {u: int(k) for u, k in zip(uniq, g)}
        members = defaultdict(list)
        for i, u in enumerate(uniq):
            members[at[u]].append(i)
        vec, say = {}, {}
        for k, idx in members.items():
            m = (V[idx] * np.sqrt([count[uniq[i]] for i in idx])[:, None]).sum(0)
            vec[k] = m / np.linalg.norm(m)
            en = [i for i in idx if script(uniq[i]) == "en"] or idx
            say[k] = uniq[max(en, key=lambda i: (V[i] @ vec[k]) - 0.002 * abs(len(uniq[i]) - 60))]
        return Groups({c: at[plain(t)] for c, t in lines.items()}, lines, vec, say, lambda t: self.turn([t])[0])
