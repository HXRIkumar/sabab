# How Sabab is built

One sentence: when a score falls, Sabab listens to every call, finds the one reason, gets it fixed after a yes, and calls the customer back to make sure.

The bank in this repository is made up. So are its customers and calls.

## The parts

```mermaid
flowchart LR
  A[Recordings, two channels] --> E[Ears<br/>sound to lines with seconds]
  E --> Q[(Queue and store<br/>one SQLite file)]
  S[Survey answers] --> T
  L[List of changes] --> T
  Q --> R[Reader<br/>points at lines]
  R --> G[Grouping<br/>three languages, one problem]
  G --> T[Trial<br/>five questions]
  T --> C[Case]
  C --> P{A person says yes}
  P --> O[Task for the team that owns it]
  O --> K[Call back]
  K -->|her yes| X[Closed]
  K -->|her no| C
```

| Part | File | What it does | What it may see |
|---|---|---|---|
| Ears | `ears.py` | Cuts each channel at the pauses, writes down each piece | One piece of sound |
| Reader | `read.py`, `due.py` | Points at the line with the problem, the turn in mood, each promise | One call |
| Grouping | `topics.py` | Puts lines about the same problem together, across languages | Only the problem lines |
| Trial | `trial.py` | Statistics. Decides cause, innocent, not sure, or quiet week | No text at all |
| Names | `llm.py` | Short title and three steps for the fix | Six lines, or four facts |
| Work | `work.py`, `store.py` | Queue, saved steps, cases. The day before a promise is due, it asks the bank if it is done and reminds the person who made it | Ids |
| Call back | `callback.py`, `lines.py` | Hello, ask, understand, close or open again | One customer, one problem |

## The trial

The loudest topic is often innocent. So each suspect answers five questions, and all answers are numbers a person can check.

1. **Rose?** More calls about it than in the last six weeks (Poisson).
2. **Hurt?** These callers score lower than the same kind of client usually does (Welch). Not compared with this week's neighbours: when most of a group is hit, the neighbours are hit too, and the damage hides.
3. **Place?** The callers come from one group, and this group's survey score fell while everyone else's did not.
4. **Size?** What would the score be if this group had scored as usual?
5. **Change?** Something on the bank's list happened there, at that time, and is about this problem. If nothing fits, Sabab says "it is not on your list". It never picks the least bad one.

Not enough for a verdict means "not sure". Nothing rose and hurt means "quiet week, leave it".

## Why a quote can't be made up

The reader's output is a line number. Code copies the line from the stored call, with its second and a fingerprint. A second program that knows nothing about the reader checks every claim again. No line, no second: no claim.

In sound, the pauses are cut before any model hears a word. A misheard word can't move the second.

## What happens when a part dies

| It dies | What happens |
|---|---|
| A worker, in the middle of a job | Its lease runs out. Another worker takes the job. The result, the next jobs and the messages are written in one transaction, so there is no half result. |
| A worker that was only slow | It comes back with an old lease token. The store refuses its result. |
| A worker during a phone call | Each sentence has its own key. The next worker continues after the last saved answer, and doesn't ask twice. |
| The bank's system | The job waits and is tried again: 1 s, 2 s, 4 s, up to a minute. After too many tries it is set aside as dead, with the reason. A screen for these is not built yet. |
| The network, after the bank did the work but before we heard it | We ask again with the same key. The bank's side answers from memory and does nothing twice. |
| The language model | Titles fall back to the customer's own words. The verdict doesn't use a language model. |
| The database file | One file, write-ahead log. Copy it for a backup. After a power cut the last moment may be lost, and those jobs run again. |

`make kill` does this for real: random SIGKILLs on workers and on the bank's side, then a comparison with a run nobody disturbed.

## Where the data lives

- **Private mode is the normal mode.** Ears, reader, grouping and trial run on the bank's own machine. The analysis makes no outside call.
- Every model used here is open and small: 118 MB for meaning, 464 MB for hearing.
- The trial sees ids and groups, no names. With tokens instead of customer ids it works the same.
- A call back speaks from fixed lines. It doesn't say why it calls until the person agreed to talk.
- Not built yet: encryption at rest, roles for users, deleting by age. In a bank these come first.

## How it grows

| Calls a day | Change |
|---|---|
| up to about 50,000 | One machine, one file, more workers |
| up to about 1 million | Postgres instead of SQLite. The same tables and the same lease query with `SKIP LOCKED`. Ears on their own GPU machines. |
| more | One queue per client or country. The trial only needs counts per week and group, so it stays small. |

Hearing is the expensive part. Everything after it is cheap. The measured times are in [results/](../results).

These sizes are my estimate from the measured speed. I have not run a million calls.

## What the rules in the region mean for the design

- The UAE Consumer Protection Standards ask banks for root cause analysis on complaints and quick correction (8.2.1.3), an acknowledgement in 2 business days (8.1.3.6), and a final answer in 30 (8.1.3.7). A case here holds the cause, the evidence, who approved, and what the customer said.
- Saudi Arabia asks for personal data to stay in the Kingdom, with exemptions. That is why private mode comes first.
- Calls back only between 9 and 18, Dubai time. A call that comes up at night waits until nine. The UAE sets these hours for marketing calls. A service call isn't one. I keep them anyway.

I'm an engineer, not a lawyer. A bank's own team has to check this.

## What it does not do

- It has only seen a made-up bank. Real calls are messier.
- One main cause a week. Two at the same size in one week would show the stronger one first.
- It can't find a cause that nobody calls about.
- It needs a link between a call and a survey answer for some customers.
