"""The trial. Every suspect behind a fallen score has to answer the same five questions.

    1 rose   did more people call about it than usual?
    2 hurt   do these callers score lower than similar callers in the same week?
    3 place  do they come from the group whose score fell, while everyone else stayed the same?
    4 size   if that group had scored as usual, how much of the fall would be gone?
    5 change did the bank change something there, just before it started?

No model decides anything here. Same input, same verdict, and a person can check each number.
"""

from __future__ import annotations

import datetime as dt
import math
from collections import Counter, defaultdict

import numpy as np

FACETS = ("city", "segment", "lang", "phone", "network", "card")
WORDS = {  # how a group is called in the bank's list of changes
    "ar": "arabic", "hi": "hindi", "en": "english", "salary": "salary", "business": "business", "student": "student", "premium": "premium",
    "debit": "debit", "credit": "credit", "none": "no card",
}
MIN_CALLS = 8  # fewer calls than this are never a cause
ROSE_P, HURT_P, PLACE_Z = 1e-4, 0.01, 2.6
HURT_POINTS = 1.8  # on the 0 to 10 scale
FITS_NAMED, FITS = 0.05, 0.22  # how much closer a change must be to this problem than to other problems. The first if it names the group.


def nps(s) -> float:
    s = np.asarray(s)
    return float(100 * ((s >= 9).mean() - (s <= 6).mean())) if len(s) else float("nan")


def nps_se(s) -> float:
    s = np.asarray(s)
    if len(s) < 5:
        return float("inf")
    v = np.where(s >= 9, 1.0, np.where(s <= 6, -1.0, 0.0))
    return float(100 * max(v.std(), 0.35) / math.sqrt(len(s)))


def poisson_tail(k: int, mean: float) -> float:
    """P(X >= k)."""
    if k <= 0:
        return 1.0
    mean = max(mean, 1e-9)
    term, below = math.exp(-mean), 0.0
    if term == 0.0:  # large mean: normal approximation is fine
        return 0.5 * math.erfc((k - 0.5 - mean) / math.sqrt(2 * mean))
    for i in range(k):
        below += term
        term *= mean / (i + 1)
    return max(0.0, 1 - below)


def welch(a, b):
    """Difference of means a-b and a one-sided p that a is lower."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or len(b) < 3:
        return (float(a.mean() - b.mean()) if len(a) and len(b) else 0.0), 1.0
    se = math.sqrt(max(a.var(ddof=1), 0.25) / len(a) + max(b.var(ddof=1), 0.25) / len(b))
    d = float(a.mean() - b.mean())
    return d, 0.5 * math.erfc(-d / se / math.sqrt(2))


class Bank:
    """Everything the trial may look at. No text, only what the reader made of it."""

    def __init__(self, people, surveys, changes, calls, start: dt.date):
        """calls: dicts with id, week, day, customer, team, topic, angry."""
        self.people = {p["id"]: p for p in people}
        self.changes, self.start = changes, start
        self.calls = defaultdict(list)
        for c in calls:
            self.calls[c["week"]].append(c)
        self.survey = defaultdict(list)
        self.after = {}
        for s in surveys:
            if s["via"] == "survey":
                self.survey[s["week"]].append(s)
            else:
                self.after[s["call"]] = s["score"]
        self.week_scores = {w: self._cells(rows) for w, rows in self.survey.items()}
        self.share = Counter()  # share of customers in each group
        for p in people:
            for f in FACETS:
                self.share[f, p[f]] += 1 / len(people)

    def _cells(self, rows):
        out = defaultdict(list)
        for s in rows:
            p = self.people[s["customer"]]
            out["all"].append(s["score"])
            for f in FACETS:
                out[f, p[f]].append(s["score"])
        return out

    # ---- the score ------------------------------------------------------------------------------------

    def score(self, week: int):
        """This week against usual, and what is left when the same mix of people is compared."""
        before = [w for w in range(max(0, week - 6), week)]
        now = nps(self.week_scores[week]["all"])
        usual_weeks = [nps(self.week_scores[w]["all"]) for w in before]
        usual = float(np.median(usual_weeks))
        # who answered: weigh each client group by its real size
        cells = self.week_scores[week]
        fair = sum(self.share["segment", v] * nps(cells["segment", v]) for f, v in self.share if f == "segment")
        fair_usual = float(np.median([sum(self.share["segment", v] * nps(self.week_scores[w]["segment", v]) for f, v in self.share if f == "segment") for w in before]))
        return dict(now=round(now, 1), usual=round(usual, 1), last=round(usual_weeks[-1], 1), fair=round(fair, 1), fair_usual=round(fair_usual, 1),
                    answers=len(cells["all"]), se=round(nps_se(cells["all"]), 1))

    def group_fall(self, week: int, f: str, v: str):
        """How far this group fell, beyond how everybody else moved."""
        before = range(max(0, week - 6), week)
        now = self.week_scores[week][f, v]
        rest = [x for (ff, vv), s in ((k, s) for k, s in self.week_scores[week].items() if k != "all") if ff == f and vv != v for x in s]
        g_usual = float(np.median([nps(self.week_scores[w][f, v]) for w in before if self.week_scores[w][f, v]]))
        r_usual = float(np.median([nps([x for k, s in self.week_scores[w].items() if k != "all" and k[0] == f and k[1] != v for x in s]) for w in before]))
        fall = (nps(now) - g_usual) - (nps(rest) - r_usual)
        n_before = np.mean([len(self.week_scores[w][f, v]) for w in before])
        se = math.sqrt(nps_se(now) ** 2 + nps_se(rest) ** 2 + (80 / math.sqrt(max(1, n_before * len(before)))) ** 2)
        return dict(facet=f, value=v, now=round(nps(now), 1), usual=round(g_usual, 1), fall=round(fall, 1), z=round(-fall / se, 2), n=len(now),
                    rest_now=round(nps(rest), 1), rest_usual=round(r_usual, 1))

    # ---- one suspect ----------------------------------------------------------------------------------

    def suspect(self, week: int, topic):
        cur = [c for c in self.calls[week] if c["topic"] == topic]
        before = range(max(0, week - 6), week)
        total = len(self.calls[week])
        rates = [sum(c["topic"] == topic for c in self.calls[w]) / max(1, len(self.calls[w])) for w in before]
        usual = float(np.median(rates)) * total
        rose_p = poisson_tail(len(cur), max(usual, 1.0) * 1.15)
        # hurt: against what callers of the same client group usually give. Not against their neighbours of
        # this week: when most of a group is hit, the neighbours are hit too and the damage hides.
        mine, other = defaultdict(list), defaultdict(list)
        for w in [*before, week]:
            for c in self.calls[w]:
                if c["id"] in self.after and (w == week) == (c["topic"] == topic):
                    (mine if w == week else other)[self.people[c["customer"]]["segment"]].append(self.after[c["id"]])
        a = [x - np.mean(other[g]) for g, s in mine.items() if len(other[g]) >= 3 for x in s]
        b = [x - np.mean(s) for g, s in other.items() if len(s) >= 3 for x in s]
        hurt, hurt_p = welch(a, b)
        # Few people answer the question after a call. But everybody who called can be heard.
        angry = float(np.mean([c["angry"] for c in cur])) if cur else 0.0
        usual_angry = float(np.mean([c["angry"] for w in before for c in self.calls[w]] or [0.2]))
        angry_z = (angry - usual_angry) / math.sqrt(max(usual_angry * (1 - usual_angry), 0.02) / max(1, len(cur)))
        # place: which group is over-represented among these callers, against who is a customer at all
        best = None
        for f in FACETS:
            cnt = Counter(self.people[c["customer"]][f] for c in cur)
            for v, k in cnt.items():
                p0 = self.share[f, v]
                share = k / len(cur)
                if share <= p0 or len(cur) < 5:
                    continue
                llr = k * math.log(share / p0) + ((len(cur) - k) * math.log((1 - share) / (1 - p0)) if share < 1 else 0)
                if best is None or llr > best["llr"]:
                    best = dict(facet=f, value=v, share=round(share, 2), usual_share=round(p0, 2), llr=round(llr, 1), calls=k)
        place = {**best, **self.group_fall(week, best["facet"], best["value"])} if best and best["llr"] > 4 else None
        days = sorted(c["day"] for c in cur)
        first = days[max(0, int(len(days) * 0.08))] if days else 0
        return dict(topic=topic, calls=len(cur), usual=round(usual, 1), rose_p=rose_p, hurt=round(hurt, 2), hurt_p=hurt_p, scored=len(a), angry=round(angry, 2), usual_angry=round(usual_angry, 2), angry_z=round(angry_z, 1),
                    place=place, first_day=first)

    def match_change(self, week: int, s, similar, others=()):
        """The change that fits in place, time and meaning. `similar(topic, text)` gives 0 to 1."""
        started = self.start + dt.timedelta(weeks=week, days=s["first_day"])
        ranked = []
        for c in self.changes:
            gap = (started - dt.date.fromisoformat(c["day"])).days
            if not -1 <= gap <= 7:
                continue
            text = c["text"].lower()
            v = s["place"]["value"] if s["place"] else ""
            named = WORDS.get(v, v.lower())
            here = bool(v) and named in text
            elsewhere = not here and any(WORDS.get(x, x.lower()) in text for f, x in self.share if f == "city")
            # closer to this problem than to the bank's other problems? "Newsletter sent" is a little close to everything.
            fit = similar(s["topic"], c["text"]) - (float(np.mean([similar(t, c["text"]) for t in others])) if others else 0.0)
            ranked.append(dict(id=c["id"], day=c["day"], text=c["text"], gap=gap, here=here, fit=round(fit, 3), fits=not elsewhere and fit >= (FITS_NAMED if here else FITS),
                               points=round(fit + (0.25 if here else 0) - (0.3 if elsewhere else 0) - 0.01 * abs(gap - 1), 3)))
        ranked.sort(key=lambda r: -r["points"])
        return ranked

    # ---- the verdict ----------------------------------------------------------------------------------

    def judge(self, week: int, similar=lambda t, x: 0.0, name=lambda t: str(t)):
        score = self.score(week)
        topics = Counter(c["topic"] for c in self.calls[week] if c["topic"] is not None)
        suspects = []
        for t, n in topics.items():
            if n < 5:
                continue
            s = self.suspect(week, t)
            p = s["place"]
            s["rose"] = s["rose_p"] < ROSE_P and s["calls"] >= MIN_CALLS
            s["hurts"] = s["hurt"] <= -HURT_POINTS and s["hurt_p"] < HURT_P
            # a clear fall in the survey, or a smaller one that the callers point at strongly
            strong = bool(p) and p["z"] >= 4 and p["llr"] >= 20
            s["hurts"] = s["hurts"] or (strong and s["hurt"] <= -HURT_POINTS and s["hurt_p"] < 0.05)  # few people answered, but the survey of the whole group says the same
            # nobody answered, but their voices turned, and the survey of their whole group fell: that is enough
            s["heard"] = bool(p) and s["angry_z"] >= 3 and p["llr"] >= 10 and p["z"] >= PLACE_Z and (s["scored"] < 3 or s["hurt"] <= -0.5)
            s["hurts"] = s["hurts"] or s["heard"]
            s["placed"] = bool(p) and (p["z"] >= PLACE_Z or (p["z"] >= 1.2 and p["llr"] >= 10))
            if s["rose"] and s["hurts"]:
                s["verdict"] = "cause" if s["placed"] else "unsure"
            elif s["rose"] and s["hurt_p"] < 0.1 and s["hurt"] < -1 and s["placed"]:
                s["verdict"] = "unsure"  # too few scores to be certain
            else:
                s["verdict"] = "innocent"
            s["why"] = "" if s["verdict"] == "cause" else ("loud" if s["rose"] and not s["hurts"] else "always" if s["hurts"] and not s["rose"] else "place" if s["rose"] else "small")
            s["name"] = name(t)
            suspects.append(s)
        # Two topics can describe one problem. The one with the stronger place and more calls leads.
        guilty = sorted((s for s in suspects if s["verdict"] == "cause"), key=lambda s: -(s["place"]["llr"] * min(1, s["place"]["z"] / 4)))
        maybe = sorted((s for s in suspects if s["verdict"] == "unsure"), key=lambda s: s["rose_p"])
        lead = guilty[0] if guilty else None
        out = dict(week=week, score=score, suspects=sorted(suspects, key=lambda s: -s["calls"]))
        if lead:
            p = lead["place"]
            weight = self.share[p["facet"], p["value"]]
            back = -p["fall"] * weight  # points the whole score gets back when this group is normal again
            out["verdict"] = "cause"
            out["size"] = dict(points=round(back, 1), without=round(score["now"] + back, 1))
            out["changes"] = self.match_change(week, lead, similar, [s["topic"] for s in suspects if s["topic"] != lead["topic"] and s["calls"] >= 8])
            top = [c for c in out["changes"] if c["fits"]][:2]
            clear = top and (len(top) == 1 or top[0]["points"] - top[1]["points"] >= 0.02)
            out["change"] = top[0] if clear else None  # None: nothing on the bank's list explains it, and we say so
            out["cause"] = lead
            lead["also"] = []
            for s in guilty[1:]:
                s["verdict"], s["why"] = "same", "same"
                if (s["place"]["facet"], s["place"]["value"]) == (p["facet"], p["value"]):  # the same people, the same week: the same problem in other words
                    lead["also"].append(s["topic"])
        elif maybe:
            out["verdict"], out["cause"] = "unsure", maybe[0]
        else:
            out["verdict"] = "quiet"
            out["reason"] = "mix" if score["fair"] - score["now"] >= 2.5 or (score["usual"] - score["now"]) - (score["fair_usual"] - score["fair"]) >= 2.5 else "noise"
        out["teams"] = self.teams(week, {lead["topic"], *lead["also"]} if lead else set())
        return out

    def teams(self, week: int, about):
        """Was it the people on the phone? Compare teams on all other calls."""
        rows = defaultdict(lambda: dict(all=[], other=[]))
        for c in self.calls[week]:
            if c["id"] in self.after:
                rows[c["team"]]["all"].append(self.after[c["id"]])
                if c["topic"] not in about:
                    rows[c["team"]]["other"].append(self.after[c["id"]])
        out = [dict(team=t, all=round(float(np.mean(r["all"])), 1), other=round(float(np.mean(r["other"])), 1) if r["other"] else None, n=len(r["all"])) for t, r in rows.items()]
        return sorted(out, key=lambda r: r["all"])
