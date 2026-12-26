"""When is it due? Worked out by code from the words, never by a model. Returns days from the day of the call."""

from __future__ import annotations

import datetime as dt
import re

_WEEK = [
    r"monday|الا?ثنين|الإثنين|सोमवार|मंडे", r"tuesday|الثلاثا[ءۀ]?|मंगलवार|ट्यूज़?डे", r"wednesday|الأ?ربعا[ءۀ]?|बुधवार|वेडनेस ?डे|वेंसडे", r"thursday|الخميس|गुरुवार|थर्स ?डे",
    r"friday|الجمعة|जुम्मा|शुक्रवार|फ्राइडे", r"saturday|السبت|शनिवार|सैट ?डे|सैटरडे", r"sunday|ا?ل[أا]حد|रविवार|संडे",
]
_NUM = {
    "one": 1, "a": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "ten": 10,
    "يوم واحد": 1, "يومين": 2, "ثلاث": 3, "ثلاثة": 3, "أربع": 4, "أربعة": 4, "خمس": 5, "خمسة": 5, "أسبوعين": 14,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पाँच": 5, "पांच": 5, "छह": 6, "सात": 7,
}
_DIG = str.maketrans("٠١٢٣٤٥٦٧٨٩०१२३४५६७८९", "01234567890123456789")
_N = r"(\d+|" + "|".join(sorted(_NUM, key=len, reverse=True)) + ")"


def _n(s: str) -> int:
    return int(s) if s.isdigit() else _NUM[s]


_KNOWN = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "tomorrow", "today", "within", "hours", "three", "before", "week", "days", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد", "بكرة", "باجر", "اليوم", "خلال", "ساعة", "ثلاث", "أيام", "أسبوع", "قبل", "घंटे", "तीन", "हफ्ते"]


def _near(a: str, b: str) -> bool:
    """One letter lost, added, wrong or swapped with its neighbour."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 1 or len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]]
    a, b = sorted((a, b), key=len)
    i = next((i for i in range(len(a)) if a[i] != b[i]), len(a))
    return a[i:] == b[i + 1 :]


def repair(text: str) -> str:
    """Speech to text gets letters wrong. A word that is one letter away from a time word is that time word."""
    out = []
    for w in text.split():
        core = w.strip(".,،।؟?!").lower()
        fix = next((k for k in _KNOWN if core != k and (len(core) >= 4 or k == "days" and len(core) == 3) and _near(core, k)), None) if core not in _KNOWN else None
        out.append(fix or w)
    return " ".join(out)


def due(text: str, date: dt.date) -> int | None:
    d = _due(text, date)
    return d if d is not None else _due(repair(text), date)


def _due(text: str, date: dt.date) -> int | None:
    t = " " + text.lower().translate(_DIG) + " "
    if m := re.search(_N + r"\s*(?:hours?|hrs|ساع\w*|घंट\w*|घण्ट\w*)", t):
        h = _n(m[1])
        if h >= 12 or m[1].isdigit() and h > 9:
            return max(1, round(h / 24))
    if "يومين" in t:
        return 2
    if m := re.search(_N + r"\s*(?:working |business )?(?:days?\b|[أا]يام|يوم(?!\s*ال)|दिन)", t):
        return _n(m[1])
    if re.search(r"أسبوعين|two weeks|दो हफ़?्ते", t):
        return 14
    for i, names in enumerate(_WEEK):  # a weekday means the next one
        if re.search(rf"(?<!\w)(?:و|ب|ل)?(?:{names})(?!\w)", t):
            return (i - date.weekday()) % 7 or 7
    if re.search(r"tomorrow|بكر[ةه]|باجر|غد[اًا]?|بكرا|(?<!\S)कल(?!\S)", t):
        return 1
    if re.search(r"today|tonight|this afternoon|end of the day|اليوم|الليلة|आज|शाम तक", t):
        return 0
    if re.search(r"before (?:six|five|noon)|قبل الساعة|(?:छह|छः) बजे", t):  # "before six" with no day means today
        return 0
    if re.search(r"(?:a|one|the|this|within a|in a) week|[أا]سبوع|हफ़?्त", t):
        return 7
    return None
