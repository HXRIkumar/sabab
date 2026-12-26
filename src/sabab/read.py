"""Reading one call. A small model points at lines; code copies them.

    problem   the line where the customer says what is wrong
    mood      the line where the customer's mood turned
    promises  lines where the agent promised something, and by when

The model's output is a line number. The quote is copied from the stored call by code, so there is nothing to make up.
Lines the small model is unsure about go to a bigger model on the same machine (llm.py), one line at a time.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import numpy as np

from sabab.due import due

ROLES = ["other", "problem", "mood", "promise"]
WEIGHTS = Path(__file__).with_name("reader.npz")
SURE = 0.80  # below this the bigger model is asked


def features(vecs: np.ndarray, call) -> np.ndarray:
    """Meaning of the line, who said it, and where in the call it is."""
    n = len(call["turns"])
    rows = []
    seen_customer = 0
    for t, v in zip(call["turns"], vecs):
        cust = t["who"] == "customer"
        rows.append(np.concatenate([v * 4, [cust, not cust, t["i"] / max(1, n - 1), cust and seen_customer == 0, cust and seen_customer == 1, min(len(t["text"]), 160) / 160]]))
        seen_customer += cust
    return np.array(rows, dtype=np.float32)


class Reader:
    def __init__(self, embed, ask=None):
        z = np.load(WEIGHTS)
        self.W, self.b, self.embed, self.ask = z["W"], z["b"], embed, ask
        self.version = hashlib.sha256(z["W"].tobytes()).hexdigest()[:8]

    def roles(self, call) -> np.ndarray:
        x = features(self.embed([t["text"] for t in call["turns"]]), call)
        z = x @ self.W + self.b
        for i, t in enumerate(call["turns"]):  # an agent has no mood here, a customer makes no promise
            z[i, [1, 2] if t["who"] == "agent" else [3]] = -50
        e = np.exp(z - z.max(1, keepdims=True))
        return e / e.sum(1, keepdims=True)

    def read(self, call) -> dict:
        """The reading of one call: line numbers, and how sure. No text is written here."""
        p, turns = self.roles(call), call["turns"]
        date, asked = dt.date.fromisoformat(call["date"]), 0
        cust = [t["i"] for t in turns if t["who"] == "customer"]
        problem = max(cust, key=lambda i: p[i, 1]) if cust else None
        promises, mood = [], None
        for t in turns:
            i = t["i"]
            if t["who"] == "agent":
                sure = float(p[i, 3])
                if 1 - SURE < sure < SURE and self.ask:
                    asked += 1
                    a = self.ask("promise", t["text"])
                    sure = {True: 0.9, False: 0.1}.get(a, sure)
                if sure >= 0.5:
                    d = due(t["text"], date)
                    if d is None:  # the pause detector may have cut the line: look at the other half
                        halves = [turns[j]["text"] for j in (i - 1, i + 1) if 0 <= j < len(turns) and turns[j]["who"] == "agent"]
                        d = next((x for h in (*[f"{t['text']} {h}" for h in halves[-1:]], *halves) if (x := due(h, date)) is not None), None)
                    if d is None and self.ask:
                        asked += 1
                        d = self.ask("due", t["text"])
                    promises.append(dict(turn=i, sure=round(sure, 2), due=str(date + dt.timedelta(days=d)) if isinstance(d, int) else None))
            elif i != problem:
                sure = float(p[i, 2])
                if 1 - SURE < sure < SURE and self.ask:
                    asked += 1
                    a = self.ask("mood", t["text"])
                    sure = {True: 0.9, False: 0.1}.get(a, sure)
                if sure >= 0.5 and (mood is None or sure > mood["sure"]):
                    mood = dict(turn=i, sure=round(sure, 2))
        promises = [p for k, p in enumerate(promises) if not (k and p["turn"] == promises[k - 1]["turn"] + 1)]  # two halves of one line are one promise
        return dict(call=call["id"], problem=dict(turn=problem, sure=round(float(p[problem, 1]), 2)) if problem is not None else None, mood=mood, promises=promises, asked=asked)


def claim(call, turn: int, kind: str) -> dict | None:
    """A claim with its proof. No line, no second: no claim."""
    if turn is None or not 0 <= turn < len(call["turns"]):
        return None
    t = call["turns"][turn]
    if t.get("t0") is None or not t["text"].strip():
        return None
    return dict(kind=kind, call=call["id"], turn=turn, who=t["who"], quote=t["text"], at=t["t0"], until=t["t1"], hash=hashlib.sha256(t["text"].encode()).hexdigest()[:12])


def check_claim(c: dict, calls: dict) -> str | None:
    """The second pair of eyes. Knows nothing about how the claim was made. Returns what is wrong, or None."""
    call = calls.get(c["call"])
    if not call:
        return "no such call"
    if not 0 <= c["turn"] < len(call["turns"]):
        return "no such line"
    t = call["turns"][c["turn"]]
    if t["text"] != c["quote"]:
        return "the words are different"
    if t["who"] != c["who"]:
        return "somebody else said it"
    if abs(t["t0"] - c["at"]) > 0.001:
        return "wrong second"
    return None


def dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True)
