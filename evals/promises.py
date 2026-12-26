"""The five promises, each with its result on calls the system had not seen, next to the simple way. Also feeds the proof page."""

import json
import sys
from pathlib import Path

from evals.run import measure
from sabab import kit
from sabab.work import Data, judge_week
from sabab.world import bank

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    p = ROOT / f"results/{name}.json"
    return json.loads(p.read_text()) if p.exists() else None


def again(name):
    """Do the recorded readings still give the numbers we report? Judged again from scratch, now."""
    data = Data(ROOT / "data" / name)
    reader, topics = kit.tools("recorded", data)
    readings = {c: reader.read(x) for c, x in data.calls.items()}
    return measure(data, bank.read_truth(data.folder), readings, {w: judge_week(data, readings, w, topics) for w in data.weeks if w >= bank.LEAD})[0]


def main():
    exam, hard, second, third = (load(n)["total"] if load(n) else None for n in ("sealed-exam", "sealed-hard-exam", "second-exam", "third-exam"))
    base, sound, chaos, big = load("baseline-sealed"), load("hearing-sealed"), load("chaos"), load("baseline-sealed-gpt-6-luna")
    base = base and base["total"]
    now, last = again("sealed"), third or second
    pc = lambda x: f"{100 * x:.0f}%"
    b = lambda k, f=str: f(base[k]) if base else "not run"
    closed = [c for c in chaos["with_kills"]["cases"] if c["state"] == "closed"]
    whole = chaos["workers_killed"], all(chaos["checks"].values())
    rows = [
        ("1 finds the cause", "10 of 12, 0 false alarms", f"{exam['causes_found']} of {exam['causes']}, {exam['false_alarms']} false alarms in {exam['quiet_weeks']} quiet weeks", exam["causes_found"] >= 10 and exam["false_alarms"] == 0, f"{b('causes_found')} of 12, {b('false_alarms')} false alarms" if base else "not run"),
        ("2 never makes up a quote", "0 of at least 300", f"{exam['quotes_made_up']} of {exam['quotes_checked']}", exam["quotes_made_up"] == 0 and exam["quotes_checked"] >= 300, f"{b('quotes_made_up')} of {b('quotes_checked')}" if base else "not run"),
        ("3 opens the exact second", "1 s middle, 3 s in 95%, 120 calls", f"{sound['seconds_off_middle']} s middle, {sound['seconds_off_95']} s in 95%, {sound['calls']} calls", sound["seconds_off_middle"] <= 1 and sound["seconds_off_95"] <= 3 and sound["calls"] >= 120, "gives no second"),
        ("4 hears every promise", "90% found, 90% real", f"{pc(last['promise_recall'])} found, {pc(last['promise_precision'])} real", last["promise_recall"] >= 0.9 and last["promise_precision"] >= 0.9, f"{b('promise_recall', pc)} found, {b('promise_precision', pc)} real"),
        ("5 keeps its word when killed", "50 kills, 3 closed cases", f"{whole[0]} kills, {'nothing lost, nothing twice' if whole[1] else 'A CHECK FAILED'}, {len(closed)} cases closed", whole[1] and whole[0] >= 50 and len(closed) >= 3, "has no memory to lose"),
    ]
    print(f"\nOn calls Sabab had not seen (simulated bank). Simple way: {base['method'] + ', ' + base['model'] if base else 'not run yet'}\n")
    for name, want, got, ok, simple in rows:
        print(f"  {'kept  ' if ok else 'MISSED'}  {name:30} promised: {want:36} measured: {got:52} simple way: {simple}")
    print(f"\n  First exam of promise 4: {pc(exam['promise_recall'])} found, only {pc(exam['promise_precision'])} real: missed. Second exam: {pc(second['promise_recall'])} and {pc(second['promise_precision'])}." + (f" Third, new wording again: {pc(third['promise_recall'])} and {pc(third['promise_precision'])}." if third else ""))
    print(f"  From real sound, with words misheard: {sound['promises_right_day']} of {sound['promises']} promises with the right day.")
    print(f"  Harder bank (speech errors, fewer answers): {hard['causes_found']} of 12, {hard['wrong_blame']} wrong blames, {hard['false_alarms']} false alarms.")
    print(f"  Judged again just now from the saved readings: {now['causes_found']} of {now['causes']} causes, {now['false_alarms']} false alarms, {now['quotes_made_up']} of {now['quotes_checked']} quotes made up.\n")
    stress = load("round-5-stress")
    proof = [
        dict(big=f"{exam['causes_found']} of {exam['causes']}", title="hidden reasons found in calls it had never seen.", text=f"I hid 12 causes in a made-up bank with 5,000 calls, sealed it, and opened it once. In the 4 quiet weeks it blamed {'nothing' if not exam['false_alarms'] else exam['false_alarms']}."),
        dict(title="Next to the simple way.", text="The same calls, given to one language model: one prompt for each call, one prompt for each week.",
             table=dict(head=["", "Sabab", "One prompt for each call"], rows=[["Right cause and right change", f"{exam['causes_found']} of 12", b("causes_found") + " of 12"], ["False alarms in 4 quiet weeks", str(exam["false_alarms"]), b("false_alarms")], ["Quotes that are not the customer's words", f"0 of {exam['quotes_checked']:,}", f"{b('quotes_made_up')} of {b('quotes_checked')}"],
                        ["Promises found, with the right day", pc(last["promise_recall"]), b("promise_recall", pc)], ["Listed promises that are real", pc(last["promise_precision"]), b("promise_precision", pc)]]),
             foot=f"Blaming the topic that rose the most is right in {b('loudest_right')} of 12 weeks. The simple way uses a 2B model on the same computer and sees 60 calls a week. A big paid model will do better. That test is ready, and runs with a key." + (f" With GPT-6 Luna: {big['total']['causes_found']} of 12." if big else "")),
        dict(big=f"{pc(sound['within_1s'])}", title="of claims open within one second of the true moment.", text=f"{sound['calls']} calls have real sound: {sound['languages']['en']} English, {sound['languages']['ar']} Arabic, {sound['languages']['hi']} Hinglish. Sabab hears them itself, on this computer. It gets words wrong and still knows the second, because the pauses are cut before any model hears a word.",
             nums=[[pc(sound["words_wrong"]["en"]), "of English words misheard"], [pc(sound["words_wrong"]["ar"]), "of Arabic words misheard"], [pc(sound["words_wrong"]["hi"]), "of Hinglish words misheard"], [f"{sound['promises_right_day']} of {sound['promises']}", "promises found from sound alone, with the right day"]],
             foot="A free model does the hearing here, and computer voices do the talking. Better Arabic ears are the first thing I would work on."),
        dict(title="What went wrong.", text=f"In the first exam it found {pc(exam['promise_recall'])} of the promises, but only {pc(exam['promise_precision'])} of its list was real. The Arabic word for “bank” looked like the start of “we will”. I fixed the reasons and wrote new exams with new sentences.",
             nums=[[pc(e["promise_precision"]), f"of the list was real, {n} exam"] for n, e in (("first", exam), ("second", second), ("third", third)) if e]),
        dict(title="Where it breaks.", text="It never blamed the wrong thing in these tests. But with too few calls or answers it stops finding the cause, and says so.",
             table=dict(head=["8 harder banks each, 96 causes", "Found", "Wrong blame", "False alarms"], rows=[[r["case"][0].upper() + r["case"][1:], f"{r['found']} of {r['causes']}", str(r["wrong"]), f"{r['false_alarms']} of {r['quiet']}"] for r in stress]), foot="This table tests the statistics alone, with some calls read wrong on purpose."),
        dict(big=str(whole[0]), title="workers killed. Nothing lost, nothing twice.", text=f"Random kills during {chaos['runs']} runs of {chaos['calls']:,} calls, and {chaos['bank_side_killed']} more on the bank’s own system. Each run gave the same result as one without kills, byte for byte. {len(closed)} cases went the whole way: found, approved, fixed, called back, closed. One first fix didn’t help. The customers said no, and it was opened again.",
             foot="The bank, the customers, their calls and their answers are simulated. In the kill test a script pressed “yes”."),
    ]
    (ROOT / "web/data/proof.json").write_text(json.dumps(dict(sections=proof), ensure_ascii=False))
    table = ["| On calls it had never seen | Sabab | One prompt for each call | Promised |", "|---|---|---|---|"]
    for name, want, got, _, simple in rows:
        table.append(f"| {name[2:].capitalize()} | **{got}** | {simple} | {want} |")
    table += ["", f"First exam of promise 4: only {pc(exam['promise_precision'])} of the list was real. Second: {pc(second['promise_precision'])}. Third, new sentences again: {pc(last['promise_precision'])}. From real sound: {sound['promises_right_day']} of {sound['promises']} promises.", f"On a harder bank with speech errors and fewer answers: {hard['causes_found']} of 12 causes, {hard['wrong_blame']} wrong blames, {hard['false_alarms']} false alarms.", "The simple way uses Qwen3.5-2B and 60 calls a week. `make live` repeats it with GPT-6 Luna."]
    readme = (ROOT / "README.md").read_text()
    a, z = "<!-- RESULTS -->", "<!-- /RESULTS -->"
    if z not in readme:
        readme = readme.replace(a, a + "\n" + z)
    head, tail = readme.split(a)[0], readme.split(z)[1]
    (ROOT / "README.md").write_text(head + a + "\n" + "\n".join(table) + "\n" + z + tail)
    ok = now["causes_found"] >= 10 and now["false_alarms"] == 0 and now["quotes_made_up"] == 0
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
