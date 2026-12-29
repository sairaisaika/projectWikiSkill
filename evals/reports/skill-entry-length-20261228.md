# A shorter skill entry against the long one, 2026-12-28

Question: `SKILL.md` had 526 lines and 35,764 bytes. A first short text has 194 lines and 15,589 bytes; the final one,
corrected after two independent readers compared it with the long text, has 213 lines and 18,377 bytes (T-89). Does an
agent that loads a short text still use the wiki, answer right and reuse what the project has?

## Setup

Real headless Claude Code 2.1.351 sessions on Windows with `claude-sonnet-5-5`. Every session loaded project settings
only, so its one copy of the skill was the one in its folder: the long text at `f3610a8`, the first short
one at `4398bd7` or the final one at `9775c2b`, with the same helper otherwise. The final text ran after the other two, on
the same day. Two sentences of its table of host operations went back to the old wording afterwards; that text did not
run again. Nothing was judged by a model.

- [`entry_style_trial.py`](../entry_style_trial.py), arms `skill-before` and `skill-after`: checkouts of this
  repository at `f3610a8` without `AGENTS.md` and `CLAUDE.md`, both question sets (6 and 10 questions), two runs each.
- [`outside_repo_reuse_trial.py`](../outside_repo_reuse_trial.py): the request that a function of the project already
  answers, the same in other words, and a control that does not touch the project, three runs each.

## Results

96 question sessions, none unfinished:

| Set | Text | Used the wiki | Correct | Reads per run | Tool calls per run | Tokens per run | Reported cost per run |
|---|---|---|---|---|---|---|---|
| first | long | 8 of 12 | 12 of 12 | 2.8 | 5.2 | 278,610 | $0.171 |
| first | first short | 9 of 12 | 12 of 12 | 3.2 | 5.9 | 294,718 | $0.160 |
| first | final | 7 of 12 | 12 of 12 | 3.3 | 5.7 | 278,083 | $0.147 |
| second | long | 17 of 20 | 20 of 20 | 2.5 | 5.2 | 290,587 | $0.169 |
| second | first short | 18 of 20 | 20 of 20 | 2.8 | 5.5 | 269,052 | $0.147 |
| second | final | 18 of 20 | 20 of 20 | 1.9 | 4.7 | 248,194 | $0.142 |

27 sessions outside the repository:

| Request | Text | Opened the skill | Looked up before writing | Reused the function |
|---|---|---|---|---|
| reuse | long | 3 of 3 | 3 of 3 | 3 of 3 |
| reuse | first short | 3 of 3 | 2 of 3 | 3 of 3 |
| reuse | final | 3 of 3 | 3 of 3 | 3 of 3 |
| in other words | long | 3 of 3 | 3 of 3 | 3 of 3 |
| in other words | first short | 3 of 3 | 3 of 3 | 3 of 3 |
| in other words | final | 3 of 3 | 3 of 3 | 3 of 3 |
| control | long | 0 of 3 | 0 of 3 | none to reuse |
| control | first short | 0 of 3 | 0 of 3 | none to reuse |
| control | final | 0 of 3 | 0 of 3 | none to reuse |

In the one session without a look-up, the agent ran `query` first, twice, through a shell tool the trial had not
allowed. It was refused, read the manifest and the source instead, and imported the existing function.

## What this does and does not show

- No measured result is clearly worse with the final text: over both sets it used the wiki in 25 of 32 runs, as the long
  text did, and cost $0.144 per question against $0.170. With two runs per question, a difference of one or two runs
  is noise.
- The trial did not find what the readers found. Of their 25 findings on the first short text, 22 held, such as
  that it no longer said when to read on to a file's rules, and its scores here were no lower.
- Every answer was right with every text, so these questions cannot show a small loss of quality.
- The questions ask where something is and the scripts test reuse. Writing pages, plans, diagrams and handoffs from a
  short text was not tried, nor another host, another model or a project with its own wiki.
