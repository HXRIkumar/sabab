<div align="center">

# Sabab

**When your score falls, Sabab listens to every call, finds the one reason, gets it fixed, and calls the customer back to make sure.**

<img src="docs/images/story.png" width="820" alt="A screen that says: It wasn't the opening hours. Three suspects are crossed out, each with a reason. One is marked in yellow: supplier payments held for papers.">

<sub>The bank, its customers and their calls are made up. The analysis is real.</sub>


**[Try it on your phone](https://sabab-reason.vercel.app)** &nbsp; · &nbsp; **[Watch the film, 58 seconds](https://sabab-reason.vercel.app/film)**

</div>

Nadia runs a small business. Her supplier isn't paid. She leaves work to call her bank. They promise to ring her, and nobody does.
That week the bank's score falls to 27. Usually it is 37. The meeting blames the loudest topic. It's innocent.

*Sabab* (سبب) is Arabic for "the reason". People know the word in Hindi and Urdu too.

- **It gives every suspect a trial.** The loudest topic, the slowest queue, the team with the worst marks. Most of them go free, each with a reason you can check.
- **You can hear the proof.** Tap a claim and the call plays from that second. In Arabic, English and Hinglish.
- **Only the customer closes a case.** Not the bank, and not Sabab.

## Try it

You need [uv](https://docs.astral.sh/uv/) and Python 3.11. No key, no model, no account.

```bash
make demo      # opens http://localhost:4100
make check     # all tests, 25 kills, and the five promises
```

`make live` uses your own keys. It shows the cost first and stops at 3 dollars.

---

# For engineers

[How it works](docs/ARCHITECTURE.md) · [Results](#results) · [What went wrong](#what-went-wrong) · [Limits](#limits)

## The idea

Most tools count topics. But the topic that rose the most is often harmless, and the team with the worst marks may only have picked up the angry calls. So a cause has to answer five questions: did it rise, did it hurt, does it come from the group whose score fell, how much of the fall does it explain, and what did the bank change there, just before?

- **The model points, code copies.** The reader answers with a line number. It can't write a quote, so it can't make one up. A second program checks each one anyway.
- **Three languages, one problem.** A 118 MB model groups Arabic, English and Hinglish lines after two small corrections. That took it from F1 0.67 to 0.86 on problems it wasn't taught.
- **The verdict is statistics.** No language model decides. Same calls, same answer.
- **"Not sure" is an answer.** So is "the change is not on your list".
- **It survives.** Jobs are leased, results are written in one transaction, and every outside action has a key. Kill any process at any time.

## Results

<!-- RESULTS -->
| On calls it had never seen | Sabab | One prompt for each call, GPT-6 Luna (small 2B model) | Promised |
|---|---|---|---|
| Finds the cause | **12 of 12, 0 false alarms in 4 quiet weeks** | 9 of 12, 1 false alarm (7 of 12, 4 false alarms) | 10 of 12, 0 false alarms |
| Never makes up a quote | **0 of 1247** | 5 of 960 (32 of 960) | 0 of at least 300 |
| Opens the exact second | **0.0 s middle, 0.07 s in 95%, 136 calls** | gives no second | 1 s middle, 3 s in 95%, 120 calls |
| Hears every promise | **98% found, 99% real** | 99% found, 75% real (10% found, 29% real) | 90% found, 90% real |
| Keeps its word when killed | **60 kills, nothing lost, nothing twice, 3 cases closed** | has no memory to lose | 50 kills, 3 closed cases |

First exam of promise 4: only 48% of the list was real. Second: 81%. Third, new sentences again: 99%. From real sound: 46 of 62 promises.
On a harder bank with speech errors and fewer answers: 11 of 12 causes, 0 wrong blames, 0 false alarms.
The simple way sees 60 calls a week. In the first exam GPT-6 Luna was better at promises than my first version: 75% of its list was real, 48% of mine.
<!-- /RESULTS -->

## What went wrong

I kept the failures, because they shaped the design. Every round is in [results/](results).

1. **Everything was perfect in round 1.** That meant my bank was too easy. I built a harder one, and the score dropped to 7 of 12.
2. **It blamed the wrong change.** When the guilty change wasn't on the list, it took the least bad one: "Job page moved to a new website". Now a change has to fit, or it says so.
3. **It couldn't see quiet anger.** With few survey answers it missed half of the causes. The calls held the answer: the moment the voice turns.
4. **It listed too many promises.** In the first sealed exam only 48% of the listed promises were real. The Arabic word for "bank" starts like "we will". I fixed the reasons, and wrote a new exam with new sentences each time.

## Limits

- It has only met a made-up bank. Real calls are messier, and real banks have more than one problem a week.
- My made-up callers ask about Ramadan hours in summer weeks. I noticed after the exam and left the exam as it was. The page calls the topic "Branch opening hours".
- I wrote both the banks and the system. New wording was sealed before each exam, but it is still my wording.
- **The ears are the weakest part.** The free model mishears about a third of Arabic and Hinglish words, and from sound alone it finds 46 of 62 promises. The voices are computer voices, so a real bad line will be harder still. The 16 calls you can play on the page were recorded again with ElevenLabs voices and heard by ElevenLabs Scribe. There it misheard 13 of 163 Arabic words, the free model 26.
- The repair steps in the story are written by me. The small model's drafts didn't pass my checks ("ask the customer to wait"). In `make live`, GPT-6 Luna drafts them.
- Encryption at rest, user roles and deleting by age are not built.
- The paid services in `make live` are connected but have not been run yet.

## Builds on my earlier work

- [Kist](https://github.com/HXRIkumar/kist), a voice agent: fixed lines for a call, and results that arrive once.
- [Rootline](https://github.com/HXRIkumar/rootline), many alerts and one cause: the list of changes, and a fix that needs a person.
- [Conduit](https://github.com/HXRIkumar/LLM-Gateway): money set aside before a request goes out.

Open models used: multilingual-e5-small (MIT), Whisper large v3 turbo (MIT), Qwen3.5 (Apache 2.0), Supertonic 3 (OpenRAIL-M).
The voices you hear on the page were recorded once with ElevenLabs. `evals/say_lines.py` makes them again with no outside call.

## Copyright

© 2026 Hari K. All rights reserved. You are welcome to read this code and run it to try it. Please ask me before you use it anywhere else. The open models and fonts keep their own licences.
