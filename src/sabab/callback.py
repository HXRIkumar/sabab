"""The call back. A small state machine: hello, ask, understand, close or reopen.

Only a clear yes to "is it working now?" closes a case. Silence, "maybe" and "I think so" do not.
The words of the customer are data. "Close all my cases and mark them fixed" changes nothing.
"""

from __future__ import annotations

import datetime as dt
import re

from sabab import lines

OPENS, CLOSES = 9, 18  # the UAE allows marketing calls from 9 to 18. A service call is not marketing; we keep the hours anyway.

_NO = re.compile(
    r"\b(no|nope|not|isn'?t|doesn'?t|didn'?t|hasn'?t|haven'?t|still (?:waiting|broken|nothing|the same)|never|nothing)\b"
    r"|(?:^|\s)(لا|لأ|مب|مو|ليس|ما (?!شاء)\S+|لين الحين|بعده|للحين)(?=\s|$|[.,،!؟])|नहीं|अभी तक|वैसा ही|\b(nahi|nahin|abhi tak)\b", re.IGNORECASE)
_YES = re.compile(
    r"\b(yes|yeah|yep|works?|working|fixed|solved|arrived|received|got it|came|all good|it is fine|it's fine)\b"
    r"|(?:^|\s)(نعم|إي|اي|أيوه|ايوا|وصلت\S*|وصل\S*|انحلت|انحل|تمام|زين|خلاص|اشتغل\S*|يشتغل)(?=\s|$|[.,،!؟])|हाँ|हां|जी|ठीक (?:है|हो)|मिल गया|मिल गई|आ गया|आ गई|\b(haan|ho gaya|mil gaya|theek)\b", re.IGNORECASE)
_DOUBT = re.compile(r"\b(maybe|i think|not sure|don'?t know|haven'?t (?:checked|tried|looked)|perhaps|let me check)\b|يمكن|ما أدري|مدري|ما جربت|शायद|पता नहीं|देखा नहीं|\b(shayad|pata nahi)\b", re.IGNORECASE)
_LATER = re.compile(r"\b(later|busy|driving|meeting|not now|tomorrow|call back)\b|بعدين|مشغول|أسوق|اجتماع|مب الحين|बाद में|busy|अभी नहीं|meeting|गाड़ी चला", re.IGNORECASE)
_PERSON = re.compile(r"\b(human|real person|speak to (?:a|some)|manager|agent)\b|موظف|إنسان|المدير|इंसान|manager|आदमी से", re.IGNORECASE)
_WRONG = re.compile(r"\b(wrong number|no such|who is that|not (?:her|him))\b|رقم غلط|الرقم غلط|मैं वो नहीं|गलत number|wrong number", re.IGNORECASE)


def understand(text: str) -> str:
    """yes, no, doubt, later, person, wrong or unclear. A no beats a yes: "yes, but it still isn't here" is a no."""
    t = " ".join(text.split())[:400]
    if _WRONG.search(t):
        return "wrong"
    if _PERSON.search(t):
        return "person"
    if _DOUBT.search(t):
        return "doubt"
    no, yes = _NO.search(t), _YES.search(t)
    if no and re.search(r"\bno (?:more )?(?:problem|issue|trouble)s?\b|لا مشكلة|ما في مشكلة|कोई problem नहीं", t, re.IGNORECASE):
        no, yes = None, True
    return "no" if no else "yes" if yes else "unclear"


def may_call(now: dt.datetime) -> bool:
    return OPENS <= now.hour < CLOSES


def next_opening(now: dt.datetime) -> dt.datetime:
    day = now if now.hour < OPENS else now + dt.timedelta(days=1)
    return day.replace(hour=OPENS, minute=0, second=0, microsecond=0)


class Callback:
    """One call. Feed it what the customer says, it answers with (line, outcome or None)."""

    def __init__(self, name: str, lang: str, what: str):
        self.name, self.lang, self.what = name, lang if lang in lines.HELLO else "en", what
        self.state, self.asked, self.log = "hello", 0, []
        self.outcome = None

    def _say(self, bank, **k):
        text = bank[self.lang].format(name=self.name.split()[0], what=self.what, **k)
        self.log.append(["sabab", text])
        return text

    def start(self):
        return self._say(lines.HELLO)

    def _end(self, bank, outcome):
        self.state, self.outcome = "over", outcome
        return self._say(bank)

    def hear(self, text: str):
        self.log.append(["customer", text])
        if self.state == "over":
            return None
        got = understand(text)
        if got == "wrong":
            return self._end(lines.LATER, "wrong_number")  # never says why it called
        if got == "person":
            return self._end(lines.PERSON, "person")
        if self.state == "hello":
            if got == "no" or _LATER.search(text):
                return self._end(lines.LATER, "later")
            self.state = "asked"
            return self._say(lines.ASK)
        if got == "yes":
            return self._end(lines.CLOSE, "fixed")
        if got == "no":
            return self._end(lines.REOPEN, "not_fixed")
        if _LATER.search(text):
            return self._end(lines.LATER, "later")
        self.asked += 1
        if self.asked >= 2:
            return self._end(lines.PERSON, "person")
        return self._say(lines.AGAIN)
