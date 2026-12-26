"""The made-up bank. Customers, surveys, a list of changes, and calls, with the truth kept in a separate file.

Everything here is simulated. The analysis never reads truth.json; only the tests do.
"""

from __future__ import annotations

import datetime as dt
import gzip
import json
import random
import re
from pathlib import Path

LEAD = 4  # weeks without any hidden cause, so the system can learn what normal looks like
JUDGED = 16
QUIET = 4
CALLS = 5000  # in the judged weeks
ANSWERS = 1100  # survey answers a week
START = dt.date(2026, 6, 1)  # a Monday
CITIES = {"Dubai": 34, "Abu Dhabi": 24, "Sharjah": 15, "Al Ain": 9, "Ajman": 8, "Ras Al Khaimah": 6, "Fujairah": 4}
SEGMENTS = {"salary": 52, "business": 18, "student": 15, "premium": 15}
LANGS = {"en": 40, "ar": 36, "hi": 24}
MU = {"premium": 9.0, "salary": 8.6, "business": 8.5, "student": 8.0}  # how content each group normally is
TEAMS = ["Morning team", "Day team", "Evening team"]
AGENTS = {"Morning team": ["Huda", "Priya", "Sara", "Neha"], "Day team": ["Aisha", "Grace", "Reem", "Pooja"], "Evening team": ["Layla", "Anita", "Maya", "Dana"]}
NAMES = {
    "ar": ["Mariam Al Ali", "Khalid Hamdan", "Fatima Saeed", "Omar Nasser", "Noura Salem", "Yousef Darwish", "Hessa Rashid", "Tariq Mansour", "Salma Aziz", "Hamad Obaid"],
    "hi": ["Rohit Verma", "Sunita Nair", "Imran Sheikh", "Kavita Joshi", "Deepak Yadav", "Farah Khan", "Manoj Pillai", "Ritu Bansal", "Sanjay Kulkarni", "Meena Iyer"],
    "en": ["Grace Mendoza", "Daniel Okoye", "Emma Clarke", "Paul Santos", "Amina Yusuf", "James Porter", "Lucia Romano", "Peter Novak", "Joy Mutua", "Nadia Petrova"],
}
DUE = {  # words, and how many days ahead they mean. A weekday is worked out from the day of the call.
    "en": [("tomorrow", 1), ("today before six", 0), ("within 48 hours", 2), ("in three days", 3), ("by {wd}", "wd"), ("on {wd} morning", "wd"), ("within a week", 7)],
    "ar": [("بكرة", 1), ("اليوم قبل الساعة ست", 0), ("خلال 48 ساعة", 2), ("خلال ثلاث أيام", 3), ("يوم {wd}", "wd"), ("قبل {wd}", "wd"), ("خلال أسبوع", 7)],
    "hi": [("कल", 1), ("आज छह बजे से पहले", 0), ("48 घंटे में", 2), ("तीन दिन में", 3), ("{wd} तक", "wd"), ("{wd} को", "wd"), ("एक हफ्ते में", 7)],
}
WD = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "ar": ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"],
    "hi": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}
OTHER_CHANGES = [
    "Coffee machines replaced in the {city} branch", "New uniform for branch staff in {city}", "Email footer updated", "Backup copies moved to a new server",
    "Branch in {city} painted over the weekend", "Privacy notice updated on the website", "Training day for the {team}", "New chairs for the call centre",
    "Yearly check of the fire alarms in {city}", "New photo on the homepage", "Letter paper with the new address", "Parking rules changed at the {city} branch",
    "Card machines for shops in {city} got a routine update", "Job page moved to a new website", "Newsletter sent to {seg} clients", "Interest table for savings updated",
]


def pick(rng, weights: dict):
    return rng.choices(list(weights), list(weights.values()))[0]


def nps(scores) -> float:
    s = list(scores)
    return 100 * (sum(x >= 9 for x in s) - sum(x <= 6 for x in s)) / max(1, len(s))


def build(words, seed: int, calls_total: int = CALLS, hard: bool = False):
    """hard: smaller hits, fewer answers, speech errors, split lines, changes nobody wrote down, a trap in quiet weeks."""
    rng = random.Random(seed)
    extra_rng = random.Random(seed + 1)  # only used when hard, so the normal bank stays the same
    people = []
    for i in range(24000):
        lang = pick(rng, LANGS)
        people.append(dict(id=f"C{i:05d}", name=rng.choice(NAMES[lang]), lang=lang, city=pick(rng, CITIES), segment=pick(rng, SEGMENTS),
                           phone=rng.choice(["iPhone", "Android"]), network=rng.choices(["Network A", "Network B"], [70, 30])[0],
                           card=rng.choices(["debit", "credit", "none"], [55, 33, 12])[0]))
    causes = words.CAUSES[:]
    rng.shuffle(causes)
    kinds = ["cause"] * len(causes) + ["noise", "mix"] * (QUIET // 2)
    while True:  # a bank never starts or ends with a quiet week here, and quiet weeks don't touch
        rng.shuffle(kinds)
        q = [i for i, k in enumerate(kinds) if k != "cause"]
        if q[0] > 0 and q[-1] < len(kinds) - 1 and all(b - a > 1 for a, b in zip(q, q[1:])):
            break
    plan = [dict(week=w, kind="lead") for w in range(LEAD)]
    it = iter(causes)
    trails = words.TRAILS[:]
    loud = [True] * 7 + [False] * 5
    rng.shuffle(loud)
    loud_it = iter(loud)
    for i, k in enumerate(kinds):
        p = dict(week=LEAD + i, kind=k)
        if k == "cause":
            p["cause"] = next(it)
            p["trail"] = rng.choice(trails) if next(loud_it) else None
            p["team"] = rng.choice(TEAMS) if rng.random() < 0.5 else None  # this team happens to get most of the calls
            p["day0"] = rng.choice([0, 0, 1, 2])  # the change starts to hurt on this day of the week
        else:
            p["trail"] = rng.choice(trails)
        plan.append(p)

    surveys, calls, changes, truth_weeks, truth_calls = [], [], [], [], {}
    per_week = [round(calls_total / JUDGED)] * (LEAD + JUDGED)
    for i in range(calls_total - round(calls_total / JUDGED) * JUDGED):
        per_week[LEAD + i] += 1
    every = words.EVERYDAY
    weight = {e["id"]: rng.uniform(0.7, 1.3) for e in every}
    prev = None  # last week's cause leaves a small tail: some people call a few days later
    for p in plan:
        w, start = p["week"], START + dt.timedelta(weeks=p["week"])
        cause = p.get("cause")
        in_slice = [c for c in people if cause and all(c[k] == v for k, v in cause["who"].items())]
        share = len(in_slice) / len(people)
        rate = min(0.62, 0.085 / share) if cause else 0  # about 8% of all customers are hit
        force = 5.2
        if hard and cause:
            rate *= extra_rng.uniform(0.5, 1.0)
            force = extra_rng.uniform(3.4, 5.2)
            p["unlisted"] = extra_rng.random() < 0.25
        hit = {c["id"] for c in in_slice if rng.random() < rate}

        # the list of changes: the guilty one, one for the trail, and ordinary ones, some in the same place
        if cause:
            guilty_change = dict(id=f"X{len(changes):03d}", day=str(start + dt.timedelta(days=p["day0"] - rng.choice([0, 1, 2]))), text=cause["change"], _guilty=w)
            if not p.get("unlisted"):
                changes.append(guilty_change)
        if p.get("trail"):
            changes.append(dict(id=f"X{len(changes):03d}", day=str(start + dt.timedelta(days=rng.choice([-1, 0, 1]))), text=p["trail"]["change"]))
        for _ in range(rng.choice([3, 4, 5])):
            city = next(iter(cause["who"].values())) if cause and "city" in cause["who"] and rng.random() < 0.5 else pick(rng, CITIES)
            changes.append(dict(id=f"X{len(changes):03d}", day=str(start + dt.timedelta(days=rng.randrange(-2, 6))),
                                text=rng.choice(OTHER_CHANGES).format(city=city, team=rng.choice(TEAMS), seg=pick(rng, SEGMENTS))))

        def score(c, day, extra=0.0):
            mu = MU[c["segment"]] + extra
            if c["id"] in hit and day >= p["day0"]:
                mu -= force
            return max(0, min(10, round(rng.gauss(mu, 1.75))))

        # the weekly survey
        def sample():
            if p["kind"] == "mix":  # the survey happened to reach more of a group that always scores lower
                ws = [3.2 if c["segment"] == "student" else 0.35 if c["segment"] == "premium" else 1 for c in people]
                who = rng.choices(people, ws, k=ANSWERS)
            else:
                who = rng.sample(people, ANSWERS)
            out = []
            for c in who:
                d = rng.randrange(7)
                out.append(dict(customer=c["id"], week=w, day=d, score=score(c, d), via="survey"))
            return out

        rows = sample()
        if p["kind"] in ("noise", "mix"):  # a dip somebody would worry about
            usual = nps(x["score"] for x in surveys if x["via"] == "survey" and x["week"] < LEAD)
            for _ in range(400):
                if usual - 9 <= nps(x["score"] for x in rows) <= usual - 4:
                    break
                rows = sample()
        surveys += rows

        # the calls
        n = per_week[w]
        jobs = []
        if cause:
            part = rng.uniform(0.15, 0.24)
            jobs += [("cause", cause)] * round(n * (part * extra_rng.uniform(0.45, 1.0) if hard else part))
        if p.get("trail"):
            jobs += [("trail", p["trail"])] * round(n * rng.uniform(0.24, 0.32))
        if prev and prev.get("cause"):
            jobs += [("tail", prev["cause"])] * round(n * 0.02)
        if hard and p["kind"] in ("noise", "mix"):  # a sore everyday topic happens to be louder this week
            jobs += [("sore", next(e for e in every if e["id"] == "hold"))] * round(n * 0.12)
        while len(jobs) < n:
            e = rng.choices(every, [weight[x["id"]] for x in every])[0]
            jobs.append((e["kind"], e))
        rng.shuffle(jobs)
        hit_list = [c for c in people if c["id"] in hit]
        for kind, topic in jobs:
            if kind == "cause":
                c, day = rng.choice(hit_list), rng.randrange(p["day0"], 7)
            elif kind == "tail":
                c = rng.choice([x for x in people if all(x[k] == v for k, v in topic["who"].items())])
                day = rng.randrange(0, 4)
            else:
                c, day = rng.choice(people), rng.randrange(7)
            team = p["team"] if kind == "cause" and p.get("team") and rng.random() < 0.7 else rng.choice(TEAMS)
            cid = f"K{len(calls):05d}"
            call, tr = talk(words, rng, cid, c, w, start + dt.timedelta(days=day), day, team, kind, topic)
            calls.append(call)
            truth_calls[cid] = tr
            if hard:
                roughen(call, tr, extra_rng, words, every)
            if rng.random() < (0.2 if hard else 0.34):  # a third answers the question after the call
                extra = {"sore": -3.6, "calm": 0.25, "trail": 0.25, "tail": -3.0, "cause": 0.0}[kind]
                surveys.append(dict(customer=c["id"], week=w, day=day, score=score(c, day, extra), via="call", call=cid))
        truth_weeks.append(dict(week=w, kind=p["kind"], cause=cause and cause["id"], label=cause and cause["label"], who=cause and cause["who"],
                                change=cause and cause["change"], trail=p["trail"]["id"] if p.get("trail") else None, team=p.get("team"), hit=len(hit), **({"unlisted": p.get("unlisted", False)} if hard else {})))
        prev = p
    guilty = {}
    for x in changes:
        if "_guilty" in x:
            guilty[x.pop("_guilty")] = x["id"]
    for t in truth_weeks:
        t["change_id"] = guilty.get(t["week"])
    changes.sort(key=lambda x: (x["day"], x["id"]))
    return dict(people=people, surveys=surveys, changes=changes, calls=calls), dict(weeks=truth_weeks, calls=truth_calls)


def talk(words, rng, cid, c, week, date, day, team, kind, topic):
    """One call as turns. Times are estimated from the length; calls that become real audio get their real times."""
    lang = c["lang"] if topic.get(c["lang"]) else "en"
    if rng.random() < 0.06 and kind != "cause":
        lang = "en"
    fill = lambda s: s.format(n=rng.choice([3, 4, 5, 6, 8, 9, 11, 12, 14, 19]), amt=rng.choice([25, 40, 75, 120, 250, 300, 480, 600, 900]), agent=agent, d4=rng.randrange(1000, 9999),
                              due="{due}", due_cap="{due_cap}")
    agent = rng.choice(AGENTS[team])
    one = lambda bank: fill(rng.choice(bank[lang]))
    turns, truth = [], dict(topic=topic["id"], kind=kind, lang=lang, promises=[], mood=None)

    def say(who, text):
        turns.append([who, " ".join(text.split())])
        return len(turns) - 1

    unhappy = kind in ("cause", "sore", "tail")
    say("agent", one(words.GREET))
    core, opener = fill(rng.choice(topic[lang])), one(words.OPEN)
    if opener and rng.random() < 0.3:
        say("customer", opener)
        say("agent", one(words.VERIFY))
        say("customer", one(words.VERIFIED))
        say("agent", one(words.LOOK))
        truth["problem"] = say("customer", core + " " + one(words.TAIL))
        verified = True
    else:
        truth["problem"] = say("customer", " ".join([opener, core, one(words.TAIL)]))
        verified = False
    if not verified and rng.random() < 0.8:
        say("agent", one(words.VERIFY))
        say("customer", one(words.VERIFIED))
        say("agent", one(words.LOOK))
    if unhappy and rng.random() < 0.72:
        if turns[-1][0] == "customer":
            say("agent", one(words.LOOK))
        truth["mood"] = say("customer", one(words.MOOD))

    def due():
        text, days = rng.choice(DUE[lang])
        if days == "wd":
            k = rng.randrange(1, 6)
            return text.format(wd=WD[lang][(date.weekday() + k) % 7]), k
        return text, days

    def place(line):
        t, k = due()
        return line.replace("{due_cap}", t[:1].upper() + t[1:]).replace("{due}", t), k

    r = rng.random()
    if (unhappy and r < 0.6) or (not unhappy and r < 0.12):
        if rng.random() < 0.25:
            say("agent", place(one(words.NOT_PROMISE))[0])
            say("customer", one(words.UNSURE))
        line, k = place(one(words.PROMISE))
        t = say("agent", line)
        kept = rng.random() < (0.45 if kind == "cause" else 0.8)
        truth["promises"].append(dict(turn=t, due=str(date + dt.timedelta(days=k)), kept=kept))
        say("customer", one(words.UNSURE))
    elif unhappy:
        say("agent", place(one(words.NOT_PROMISE))[0])
        say("customer", one(words.UNSURE))
    else:
        say("agent", one(words.SOLVED))
        say("customer", one(words.THANKS))
    say("agent", one(words.BYE))
    t0, timed = 0.6, []
    for i, (who, text) in enumerate(turns):
        dur = 0.5 + len(text) * 0.066
        timed.append(dict(i=i, who=who, text=text, t0=round(t0, 2), t1=round(t0 + dur, 2)))
        t0 += dur + 0.45
    call = dict(id=cid, week=week, day=day, date=str(date), hour=rng.randrange(8, 21), customer=c["id"], lang=lang, team=team, agent=agent, turns=timed)
    return call, truth


FILLER = dict(en=["uh", "you know", "I mean", "so", "like"], ar=["يعني", "اه", "شوف", "بصراحة"], hi=["मतलब", "वो", "देखिए", "तो"])


def roughen(call, tr, rng, words, every):
    """What a speech service does to a call: lost words, wrong letters, no punctuation, one sentence cut in two."""
    lang = tr["lang"]

    def rough(text):
        out = []
        for word in text.split():
            r = rng.random()
            if r < 0.035 and not any(ch.isdigit() for ch in word):
                continue
            if r < 0.075 and len(word) > 4 and not any(ch.isdigit() for ch in word):
                k = rng.randrange(1, len(word) - 1)
                word = word[:k] + word[k + 1 :] if rng.random() < 0.5 else word[:k] + word[k + 1] + word[k] + word[k + 2 :]
            if r > 0.975:
                out.append(rng.choice(FILLER[lang]))
            out.append(word)
        t = " ".join(out) or text
        return re.sub(r"[.,؟?!،।]", "", t) if rng.random() < 0.5 else t

    new, at = [], {}
    problem = tr["problem"]
    for t in call["turns"]:
        text = t["text"]
        if t["i"] == problem and rng.random() < 0.18:  # they also mention something else, later in the same breath
            other = rng.choice([e for e in every if e["kind"] == "calm"])
            text += " " + re.sub(r"\{\w+\}", "5", rng.choice(other[lang]))
        text = rough(text)
        words_ = text.split()
        at[t["i"]] = len(new)
        if len(words_) > 9 and rng.random() < 0.15:  # the pause detector cuts the line
            k = rng.randrange(3, len(words_) - 3)
            mid = round(t["t0"] + (t["t1"] - t["t0"]) * k / len(words_), 2)
            new.append(dict(who=t["who"], text=" ".join(words_[:k]), t0=t["t0"], t1=mid))
            new.append(dict(who=t["who"], text=" ".join(words_[k:]), t0=mid, t1=t["t1"], cut=1))
        else:
            new.append(dict(who=t["who"], text=text, t0=t["t0"], t1=t["t1"]))
    cut = {i for i, t in enumerate(new) if t.pop("cut", 0)}
    call["turns"] = [dict(i=i, **t) for i, t in enumerate(new)]
    span = lambda i: [at[i]] + ([at[i] + 1] if at[i] + 1 in cut else [])  # either half is a right answer
    tr["problem_any"], tr["problem"] = span(tr["problem"]), at[tr["problem"]]
    if tr["mood"] is not None:
        tr["mood_any"], tr["mood"] = span(tr["mood"]), at[tr["mood"]]
    for p in tr["promises"]:
        p["turn_any"], p["turn"] = span(p["turn"]), at[p["turn"]]


def write(folder: Path, world, truth):
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("people", "surveys", "changes", "calls"):
        with gzip.GzipFile(folder / f"{name}.jsonl.gz", "wb", mtime=0) as f:
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in world[name]).encode())
    with gzip.GzipFile(folder / "truth.json.gz", "wb", mtime=0) as f:
        f.write(json.dumps(truth, ensure_ascii=False).encode())


def read(folder: Path, name: str):
    with gzip.open(folder / f"{name}.jsonl.gz", "rt") as f:
        return [json.loads(x) for x in f]


def read_truth(folder: Path):
    with gzip.open(folder / "truth.json.gz", "rt") as f:
        return json.load(f)


if __name__ == "__main__":
    from sabab.world import words_dev, words_sealed, words_second, words_third

    root = Path(__file__).resolve().parents[3] / "data"
    for name, words, seed, hard in (("dev", words_dev, 11, False), ("sealed", words_sealed, 2026, False), ("dev-hard", words_dev, 12, True), ("sealed-hard", words_sealed, 2027, True), ("second", words_second, 2028, False), ("third", words_third, 2029, False)):
        world, truth = build(words, seed, hard=hard)
        write(root / name, world, truth)
        print(name, {k: len(v) for k, v in world.items()})  # the sealed ones are never printed
