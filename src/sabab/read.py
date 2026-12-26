"""Reading one call. A small model points at lines; code copies them.

    problem   the line where the customer says what is wrong
    mood      the line where the customer's mood turned
    promises  lines where the agent promised something, and by when

The model's output is a line number. The quote is copied from the stored call by code, so there is nothing to make up.
I tried a bigger model as a second look at promises. It was worse (results/second-look.json), so it is not here.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path

import numpy as np

from sabab.due import due

ROLES = ["other", "problem", "mood", "promise"]
WEIGHTS = Path(__file__).with_name("reader.npz")


# Small signals of language that meaning alone blurs. "I'll send it by Friday" and "it can come by Friday" mean nearly the same.
_WILL = re.compile(r"\b(?:i|we)(?:'ll| will| shall|'m going to| am going to|'re going to| are going to)\b|\b(?:you(?:'ll| will) (?:get|have|receive|hear))|\b(?:my|our) \w+(?: \w+)? (?:will|is going to|are going to)\b|\bI(?:'m| am) (?:making sure|arranging|taking care|sending|ordering|fixing|starting|putting|getting|booking)\b|\b(?:will|going to) (?:call|contact|ring|phone|reach|message|email|send|get back)\b"
                   r"|(?<!\S)(?:راح|سوف|رح)(?!\S)|(?<!\S)(?!بنك|بيت|بيان|سنة|سنوات|سنين|سيار|سياس)(?:بن|بي|بأ|سن|سي|سأ)\w{3,}|(?<!\S)ب(?:تصل|رسل|رد|خلص|كلم|تابع|شيك|خبر|كتب|حل|سوي|رجع|جهز|أكد)\w*|[ूु][ँं]ग[ीा]|ेंगे|ेग[ीा]|ूंग[ीा]|(?:कर|भेज|करवा|मँगवा) ?(?:रही|रहा|ती|ता) हूँ", re.IGNORECASE)
_HEDGE = re.compile(r"\b(?:if|may|might|could|can|usually|normally|often|most|maybe|perhaps|depends?|should|try|already|opens?|unfortunately|afraid|wish)\b|(?<!\S)(?:إذا|لو|عادة|ممكن|يمكن|تقدر|جرب|حاول|أغلب|يعتمد|للأسف|لازم)(?!\S)|अगर|शायद|आम तौर|सकत[ेा]|normally|ज़्यादातर|कोशिश|चाहें|try|depend|काश", re.IGNORECASE)
_CANT = re.compile(r"\b(?:can't|cannot|can not|don't have|nothing i can|not sure|unable)\b|(?<!\S)(?:ما أقدر|ما عندي|ما بيدي|مب أكيد|ما أدري)|नहीं (?:बता|कर|बोल|दे)|पक्का नहीं|पता नहीं|मेरे पास नहीं", re.IGNORECASE)

_DONE = re.compile(r"\b(?:done|all set|finished|just (?:did|changed|sent|fixed|closed|taken)|have (?:just |now )?(?:changed|updated|closed|sent|fixed|taken care)|from now on)\b|(?<!\S)(?:تم|خلاص|خلص\w*|انتهينا|توني|غيرته|عدلته)(?!\S)|हो गया|कर दिया|हो गई|अभी से", re.IGNORECASE)

_ASK = re.compile(r"[?؟]\s*$|^(?:would|do|did|have|has|is|are|was|were|can|could|shall) (?:you|it|that|somebody|anyone)\b|(?<!\S)(?:هل|تحب|تبي|جربت|متى)(?!\S)|^क्या |(?<!\S)क्या आप", re.I)
_PAST = re.compile(r"\b(?:was|were|had|supposed|last (?:week|month|time|year)|ago|used to|took|came|got|yesterday)\b|(?<!\S)(?:كان|كانت|كنا|المفروض|الماضي|الماضية|اللي فات|انحلت|وصلت|أمس)(?!\S)|चाहिए था|(?<!\S)(?:था|थे|थी|हुआ|हुई|पिछले|पिछली|चुका|चुकी)(?!\S)", re.I)


def signals(text: str) -> list[float]:
    return [2.0 * bool(p.search(text)) for p in (_WILL, _HEDGE, _CANT, _DONE, _ASK, _PAST)]


def features(vecs: np.ndarray, call) -> np.ndarray:
    """Meaning of the line, who said it, and where in the call it is."""
    n = len(call["turns"])
    rows = []
    seen_customer = 0
    for t, v in zip(call["turns"], vecs):
        cust = t["who"] == "customer"
        rows.append(np.concatenate([v * 4, [cust, not cust, t["i"] / max(1, n - 1), cust and seen_customer == 0, cust and seen_customer == 1, min(len(t["text"]), 160) / 160, *(signals(t["text"]) if not cust else [0] * 6)]]))
        seen_customer += cust
    return np.array(rows, dtype=np.float32)


class Reader:
    def __init__(self, embed):
        z = np.load(WEIGHTS)
        self.W, self.b, self.embed = z["W"], z["b"], embed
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
        date = dt.date.fromisoformat(call["date"])
        cust = [t["i"] for t in turns if t["who"] == "customer"]
        problem = max(cust, key=lambda i: p[i, 1]) if cust else None
        promises, mood = [], None
        for t in turns:
            i = t["i"]
            if t["who"] == "agent":
                sure = float(p[i, 3])
                if sure >= 0.7:  # chosen on sentences it was never taught (results/round-12-unseen.json)
                    d = due(t["text"], date)
                    if d is None:  # the pause detector may have cut the line: look at the other half
                        halves = [turns[j]["text"] for j in (i - 1, i + 1) if 0 <= j < len(turns) and turns[j]["who"] == "agent" and abs(max(t["t0"], turns[j]["t0"]) - min(t["t1"], turns[j]["t1"])) < 0.2]
                        d = next((x for h in (*[f"{t['text']} {h}" for h in halves[-1:]], *halves) if (x := due(h, date)) is not None), None)
                    if d is None:  # a promise without a day can't be watched, so it is not on the list
                        continue
                    promises.append(dict(turn=i, sure=round(sure, 2), due=str(date + dt.timedelta(days=d))))
            elif i != problem:
                sure = float(p[i, 2] / (p[i, 2] + p[i, 0] + 1e-9))  # the problem line is taken; the question left is: turn of mood, or nothing?
                if sure >= 0.7 and (mood is None or sure > mood["sure"]):
                    mood = dict(turn=i, sure=round(sure, 2))
        promises = [p for k, p in enumerate(promises) if not (k and p["turn"] == promises[k - 1]["turn"] + 1)]  # two halves of one line are one promise
        return dict(call=call["id"], problem=dict(turn=problem, sure=round(float(p[problem, 1]), 2)) if problem is not None else None, mood=mood, promises=promises)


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
