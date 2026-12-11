# Entry-style uptake trial, second round, 2026-12-11

Question: on questions where an agent without an entry cue reads more or answers wrongly, does the repository's
`AGENTS.md` change what it does, across repeated runs and two models?

## Setup

Two checkouts of this repository at `50a3535`, identical except for the entry cue:

| Arm | Difference |
|---|---|
| description | No `AGENTS.md` or `CLAUDE.md`. The installed skill's description is the only cue. |
| agents | The repository's own `AGENTS.md` and the `CLAUDE.md` that includes it. |

The hook arm of the first round was dropped: in that round it had the same effect as `AGENTS.md`.

Sessions ran on the Ubuntu work machine with Claude Code 2.1.339 and the project-wiki plugin at the same content as
`50a3535`. That machine also has the user's other plugins installed, as in daily use, so the skill's description
competes with many others. Tools, prompt suffix and scoring are those of the first round, from
[`evals/entry_style_trial.py`](../entry_style_trial.py) with `--set second`. Commands:

```
entry_style_trial.py run base out/pilot-sonnet --model sonnet --arms description --set second --repeat 1
entry_style_trial.py run base out/pilot-haiku --model haiku --arms description --set second --repeat 1
entry_style_trial.py run base out/sonnet --model sonnet --arms description,agents --set second --repeat 3
entry_style_trial.py run base out/haiku --model haiku --arms description,agents --set second --repeat 3
```

## Questions

Ten new questions (`SECOND` in the script, ids `s1` to `s10`) whose answers are a notice path, a rule, an owning
route or a test rather than one function named in the question: where a duplicate of a reuse rule's implementation
is noticed; which function lists unrouted additions; how to see the commits that changed a file; what `find` prints
when nothing matches; whether a term rename writes; how to keep a file out on purpose; which rules of the adoption
route concern `left_out`; which saved reports must equal the live output; the Python floor; and which test checks
the skill's links and which route owns `SKILL.md`. Each answer was checked against the code before any session ran.

## Selection pilot

To find questions where the arm without a cue does badly, the description arm answered all ten once on each model
first. These 20 sessions are not part of the measurement.

| Model | Correct | Reads per question | Questions with 5 or more reads |
|---|---|---|---|
| Sonnet | 10 of 10 | 2.8 | s1 |
| Haiku | 10 of 10 | 4.9 | s2, s4, s7, s8, s9 |

No question was answered wrongly, so the measurement kept all ten and reports the pilot's questions separately.

## Results

Wiki use is counted only when a shell command runs the helper with Python, directly or through a variable holding its path, or the project-wiki skill is invoked. Until 2026-12-11 any shell command that mentioned `wiki.py` counted, which in this repository includes reading or searching the helper's own source; the tables below were rescored with the narrower rule, which lowered three counts. The rule drops here-document bodies, splits the command at separators, newlines and comments outside quotes and escapes, and requires a simple command whose program is Python and whose script is the helper's path, written out or as a variable holding it; text passed to echo, a `python -c` one-liner or a line of a here-document that names the file does not count. It does not see a helper run started from Python code inside a command: one such here-document occurs in the stored transcripts, in a Sonnet run that also ran the helper directly, so no count depends on it.

Three fresh runs per question, arm and model: 120 sessions.

| Model | Arm | Used the wiki | Wiki first | Correct | Reads per run | Tool calls per run | Tool output per run | Tokens per run | Reported cost per run |
|---|---|---|---|---|---|---|---|---|---|
| Sonnet | description | 7 of 30 | 7 | 30 of 30 | 2.6 | 3.3 | 15,638 chars | 204,125 | $0.168 |
| Sonnet | agents | 30 of 30 | 30 | 30 of 30 | 2.3 | 3.8 | 19,785 chars | 202,908 | $0.185 |
| Haiku | description | 2 of 30 | 2 | 30 of 30 | 4.9 | 5.5 | 16,947 chars | 260,884 | $0.009 |
| Haiku | agents | 17 of 30 | 11 | 30 of 30 | 3.3 | 4.8 | 15,215 chars | 249,885 | $0.011 |

On the pilot's questions only (Sonnet s1; Haiku s2, s4, s7, s8, s9), reads per run went from 3.3 to 2.3 on Sonnet
(3 runs each) and from 4.9 to 4.0 on Haiku (15 runs each); Haiku used the wiki in 6 of those 15 runs.

Per question, wiki use out of 3 and mean reads, description | agents:

| Id | Sonnet | Haiku |
|---|---|---|
| s1 | 0/3 3.3 \| 3/3 2.3 | 0/3 6.7 \| 1/3 5.7 |
| s2 | 0/3 2.3 \| 3/3 2.0 | 0/3 4.3 \| 1/3 6.3 |
| s3 | 0/3 2.0 \| 3/3 2.7 | 0/3 3.0 \| 1/3 1.3 |
| s4 | 1/3 3.7 \| 3/3 4.0 | 0/3 6.0 \| 0/3 4.7 |
| s5 | 3/3 3.0 \| 3/3 2.3 | 0/3 5.7 \| 3/3 1.3 |
| s6 | 0/3 3.7 \| 3/3 2.3 | 0/3 4.3 \| 3/3 2.0 |
| s7 | 3/3 0.0 \| 3/3 0.0 | 2/3 4.0 \| 3/3 0.0 |
| s8 | 0/3 2.7 \| 3/3 2.3 | 0/3 5.0 \| 2/3 4.3 |
| s9 | 0/3 3.0 \| 3/3 3.0 | 0/3 5.3 \| 0/3 4.7 |
| s10 | 0/3 2.0 \| 3/3 2.0 | 0/3 5.0 \| 3/3 2.7 |

In the Haiku agents arm, the 17 runs that used the wiki made 39 reads (2.3 per run) and the 13 that did not made 60 (4.6 per run). The 13 runs without the wiki are s1 (2), s2 (2), s3 (2), s4 (3), s8 (1) and s9 (3).

## What this shows and does not show

- No run on either arm or model answered wrongly, in 140 sessions. In this repository the condition the roadmap asks
  for, a baseline that answers wrongly, did not occur; the arm without a cue finds these answers by searching.
- With `AGENTS.md`, Sonnet asked the wiki first in all 30 runs, but reads barely fall (2.6 to 2.3) while tool output rises by about a
  quarter and reported cost by about a tenth. The wiki's answer is read in addition to, not instead of, a few
  searches.
- With `AGENTS.md`, Haiku used the wiki in 17 of 30 runs, first in 11. Overall reads fall by a third and tokens
  by 4%. The 17 runs that used the wiki made 39 reads (2.3 per run) and the 13 that did not made 60 (4.6 per run), but they are not the same questions: 12 of the 17 are s5, s6, s7 and s10, while the 13 are s1 to s4, s8 and s9. The split does not show the wiki's effect on its own.
- Where Haiku read most without a cue (the pilot's questions), the cue helped least: it used the wiki in under half
  of those runs. Asked each question verbatim, `find` names one route for seven and is ambiguous for s3, s8 and
  s9; s8 and s9 are among the pilot's questions, and in s9 Haiku never used the wiki.
- One repository, small and named descriptively; three runs per cell; correctness by fixed substrings; sub-agents
  disallowed. Reported Haiku costs are as the sessions reported them.
