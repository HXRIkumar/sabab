"""Turn recorded results into the files the pages read. Every number on a page comes from here, none is typed by hand.

    python -m evals.snapshot sealed
"""

import datetime as dt
import json
import sys
from pathlib import Path

from sabab import kit, llm
from sabab.read import check_claim, claim
from sabab.trial import nps
from sabab.work import Data, judge_week
from sabab.world import bank

ROOT = Path(__file__).resolve().parents[1]
GROUP = {"salary": "salary customers", "business": "business customers", "student": "students", "premium": "premium customers", "ar": "Arabic speakers", "hi": "Hindi speakers", "en": "English speakers",
         "credit": "credit card holders", "debit": "debit card holders", "none": "customers without a card", "Android": "Android users", "iPhone": "iPhone users"}
OWNERS = [("chat|menu", "Contact centre"), ("app|password|face", "App team"), ("message|alert", "Messaging team"), ("card deliver|courier|online payments|tap-to-pay|fraud", "Cards team"), ("machine", "Cash machine team"),
          ("transfer|salar|payment", "Payments team"), ("refund|point|fee|loan", "Products and fees"), ("branch|letter|chequebook|banker", "Branch network"), ("", "Operations")]


SHOWN = {"Ramadan opening hours": "Branch opening hours"}  # these made-up weeks are not in Ramadan, so the page names the topic, not the season


def group(v):
    return GROUP.get(v, f"people in {v}" if v in bank.CITIES else f"customers on {v}")


def owner(change):
    import re

    return next(o for k, o in OWNERS if re.search(k, change.lower()))


def said(line):
    """The part of a customer's line that carries the matter, without the hello. Still the customer's own words."""
    import re

    parts = [x.strip() for x in re.split(r"(?<=[.?!।؟])\s+", line) if x.strip()]
    return max(parts, key=len) if len(parts) > 1 else line


def day(d):
    return f"{dt.date.fromisoformat(str(d)):%-d %B}"


def main():
    name = sys.argv[1]
    folder = ROOT / "data" / name
    data = Data(folder)
    reader, topics = kit.tools("recorded", data)
    readings = {c: reader.read(x) for c, x in data.calls.items()}
    heard = {}  # calls with real audio use the seconds the system heard, not the estimate
    if (folder / "heard.json").exists():
        heard = json.loads((folder / ("heard-live.json" if "--live" in sys.argv else "heard.json")).read_text())
        heard.update(json.loads((folder / "heard-page.json").read_text()))  # the calls a visitor can play, see evals/page.py
    ask = llm.Saved(folder / "said.jsonl", llm.OpenAI(0.05) if "--live" in sys.argv else llm.Local() if "--model" in sys.argv else None)
    conf = json.loads((folder / "story.json").read_text()) if (folder / "story.json").exists() else {}
    people, truth = data.by_id, bank.read_truth(folder)["calls"]
    after = {s["call"]: s["score"] for s in data.surveys if s["via"] == "call"}
    titles = {}

    def lines_of(f, topic, w):
        ids = [c["id"] for c in data.calls.values() if c["week"] == w and f["groups"].get(c["id"]) == topic]
        texts = list(dict.fromkeys(data.calls[i]["turns"][readings[i]["problem"]["turn"]]["text"] for i in ids))
        return sorted(texts, key=lambda t: (not t.isascii(), len(t)))[:6]

    def title(f, s, w):
        key = (w, s["topic"])
        if key not in titles:
            own = said(s["name"])
            clear = own.isascii() and len(own.split()) >= 4 and s["verdict"] == "cause"  # a customer's own sentence beats a model's name
            name = f"“{own}”" if clear else llm.title(ask, lines_of(f, s["topic"], w)) or f"“{said(s['name'])}”"
            titles[key] = SHOWN.get(name, name)
        return titles[key]

    def why(s, f, w):
        rest = f"Their score: {s['avg']} of 10." if s.get("avg") is not None else ""
        return {"loud": f"{s['calls']} calls, and they were fine. {rest}", "always": f"Always hurts, but not more than usual. {s['calls']} calls, usually {round(s['usual'])}.", "place": "It rose, but the score of these people did not fall.",
                "same": "The same problem in other words.", "small": f"{s['calls']} calls, usually {round(s['usual'])}. Nothing new."}[s["why"]]

    def voiced(cid, turn=None, kind="problem"):
        """A claim about a call with a recording, at the second the system heard."""
        h = heard.get(cid)
        if not h or "reading" not in h:
            return None
        call, r = h["call"], h["reading"]
        t = r["problem"]["turn"] if kind == "problem" else turn
        c = claim(call, t, kind)
        assert check_claim(c, {cid: call}) is None
        p = people[data.calls[cid]["customer"]]
        return dict(call=cid, at=c["at"], until=c["until"], quote=c["quote"], lang=h["call"]["lang"], bars=h["bars"], seconds=h["seconds"], label=f"{p['name'].split()[0]}, {day(data.calls[cid]['date'])}")

    weeks, story_f = [], None
    for w in data.weeks[bank.LEAD :]:
        f = judge_week(data, readings, w, topics)
        cs = [c for c in data.calls.values() if c["week"] == w]
        f["groups"] = topics.assign({c["id"]: c["turns"][readings[c["id"]]["problem"]["turn"]]["text"] for c in data.calls.values() if w - 6 <= c["week"] <= w}).of
        for s in f["suspects"]:
            v = [after[c["id"]] for c in cs if f["groups"].get(c["id"]) == s["topic"] and c["id"] in after]
            s["avg"] = round(sum(v) / len(v), 1) if len(v) >= 4 else None
        sc = f["score"]
        free = [dict(name=title(f, s, w), why=why(s, f, w), count=f"{s['calls']} calls") for s in f["suspects"] if s["verdict"] == "innocent"][:4]
        row = dict(week=w, n=w - bank.LEAD + 1, date=str(bank.START + dt.timedelta(weeks=w)), score=sc["now"], usual=sc["usual"], verdict=f["verdict"], calls=len(cs), free=free)
        if f["verdict"] == "cause":
            s, p, ch = f["cause"], f["cause"]["place"], f["change"]
            who, n = group(p["value"]), len(f["proof"])  # all calls about it, also those that say it in other words
            told = [after[c] for c in f["proof"] if c in after]
            row.update(title=title(f, s, w), text=(f"{ch['text']}, {day(ch['day'])}. " if ch else "The bank's own list of changes shows nothing that fits. Somebody has to ask. ") + f"{who[0].upper() + who[1:]} feel it.",
                       tests=[dict(big=f"{n} calls", text=f"about it. Usually {round(s['usual']) or 'none'}."), dict(big=f"{sum(told) / max(1, len(told)):.1f} of 10", text="is what these callers gave afterwards."),
                              dict(big=f"{round(-p['fall'])} points", text=f"is how far {who} fell. Everyone else stayed about the same."), dict(big=f"{round(f['size']['without'])}", text=f"would be the score without it, not {round(sc['now'])}."),
                              dict(big=day(ch["day"]) if ch else "Unknown", text="is when the bank changed something there." if ch else "is what changed. It is not on the list.")],
                       change=ch and ch["text"], callers=len(f["callers"]), place=p["value"])
            v = next((x for x in (voiced(c) for c in f["proof"]) if x), None)
            row["voice"] = v
        else:
            row["text"] = (f"The score says {round(sc['now'])}, usually it is {round(sc['usual'])}. " + ("The survey reached more people from groups that always score lower. Compare the same mix of people, and it is " + str(round(sc["fair"])) + "."
                           if f.get("reason") == "mix" else "No topic rose and hurt at the same time, and no group of customers fell. A dip this size happens by chance.")) if f["verdict"] == "quiet" else "Something rose and hurt, but it doesn't fit any group whose score fell. A person should look."
        weeks.append(row)
        if w == conf.get("week"):
            story_f = f
    # promises, as they stand on the last day. "kept" comes from the bank's (made-up) list of finished work.
    now = bank.START + dt.timedelta(weeks=weeks[-1]["week"], days=6)
    led = []
    for cid, r in readings.items():
        c = data.calls[cid]
        if c["week"] < bank.LEAD or dt.date.fromisoformat(c["date"]) > now:
            continue
        kept = {p["turn"]: p["kept"] for p in truth[cid]["promises"]}
        led += [dict(call=c, turn=p["turn"], due=p["due"], kept=kept.get(p["turn"], True)) for p in r["promises"] if p["due"]]
    late = [p for p in led if not p["kept"] and dt.date.fromisoformat(p["due"]) <= now]
    soon = [p for p in led if not p["kept"] and dt.date.fromisoformat(p["due"]) == now + dt.timedelta(days=1)]
    nxt = []
    for lang in ("en", "ar", "hi"):
        for p in [p for p in soon if p["call"]["lang"] == lang][:1]:
            c = p["call"]
            nxt.append(dict(quote=c["turns"][p["turn"]]["text"], lang=lang, agent=c["agent"], customer=people[c["customer"]]["name"], said=day(c["date"]), due="due " + day(p["due"])))
    out = ROOT / "web/data"
    promises = dict(all=len(led), kept=sum(p["kept"] for p in led), broken=len(late), tomorrow=len(soon), next=nxt)
    (out / "bank.json").write_text(json.dumps(dict(bank=name, calls=sum(w["calls"] for w in weeks), weeks=weeks, promises=promises, story=conf.get("week", weeks[0]["week"])), ensure_ascii=False))
    if story_f:
        story(conf, story_f, weeks, data, voiced, readings, people, out, lambda s: why(s, story_f, conf["week"]), ask, after)
    print("weeks", [(w["n"], w["verdict"], w.get("title")) for w in weeks])
    print("promises", {k: v for k, v in promises.items() if k != "next"})


def story(conf, f, weeks, data, voiced, readings, people, out, why, ask, after):
    w = next(x for x in weeks if x["week"] == conf["week"])
    s, sc, p = f["cause"], f["score"], f["cause"]["place"]
    names = conf["names"]
    sus = []
    for x in f["suspects"]:
        key = next((k for k, words in conf["match"].items() if any(m in (x["name"]).lower() for m in words)), None)
        if x is s:
            sus.append(dict(id="cause", name=names["cause"], verdict="cause", hint=conf["hints"]["cause"], count=f"{len(f['proof'])} calls", free="", why=conf["guilty"].format(calls=len(f["proof"]), usual=round(x["usual"]) or "none")))
        elif key and key not in [y["id"] for y in sus]:
            sus.append(dict(id=key, name=names[key], verdict="innocent", hint=conf["hints"][key], count=f"{x['calls']} calls", free=conf["free"][key], why=why(x)))
    t = f["teams"][0]
    if t["other"] is not None:
        usual_team = max(x["other"] for x in f["teams"])
        sus.append(dict(id="team", name=f"The {t['team'].lower()}", verdict="innocent", hint=f"Their callers gave the lowest marks, {t['all']} of 10", count="", free=f"It wasn't the {t['team'].lower()}.",
                        why=f"They got most of the calls about it. On all other calls they get {t['other']} of 10. The best team gets {usual_team}."))
    order = {"innocent": 0, "cause": 1}
    sus = sorted([x for x in sus if x["count"]], key=lambda x: -int(x["count"].split()[0]))[:4] + [x for x in sus if not x["count"]]
    if not any(x["verdict"] == "cause" for x in sus):
        raise SystemExit("the cause must be among the suspects")
    del order
    who = voiced(conf["person"])
    pr = people[data.calls[conf["person"]]["customer"]]
    who.update(name=pr["name"], first=pr["name"].split()[0])
    voices = []
    for v in conf["voices"]:
        x = voiced(v["call"])
        x["en"] = v.get("en")
        voices.append(x)
    ch = f["change"]
    steps = llm.draft(ask, dict(problem=w["title"], change=ch["text"], group=group(p["value"]))) or conf["steps"]
    ctx = dict(now=round(sc["now"]), usual=round(sc["usual"]), callers=len(f["callers"]), first=who["first"], change=ch["text"], day=day(ch["day"]), without=round(f["size"]["without"]), calls=w["calls"])
    (out / "story.json").write_text(json.dumps(dict(
        person=who, week=dict(n=w["week"], calls=w["calls"], usual=sc["usual"], now=sc["now"]), series=[dict(week=k, score=round(nps([q["score"] for q in data.surveys if q["week"] == k and q["via"] == "survey"]), 1)) for k in range(conf["week"] + 1)],
        words={k: v.format(**ctx) for k, v in conf["words"].items()}, suspects=sus, tests=w["tests"], voices=voices,
        fix=dict(owner=owner(ch["text"]), steps=steps, waiting=f"{len(f['callers'])} customers who called about it, {who['first']} is one of them."), callback=conf["callback"]), ensure_ascii=False))
    print("story", who["first"], [x["name"] for x in sus], "steps", steps)


if __name__ == "__main__":
    main()
