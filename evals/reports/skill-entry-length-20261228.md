# A shorter skill entry against the long one, 2026-12-28

Question: `SKILL.md` had 526 lines and 35,764 bytes and now has 212 lines and 18,575 bytes (T-89). Does an agent that
loads the short text still use the wiki, answer right and reuse what the project has?

## Setup

Real headless Claude Code 2.1.351 sessions on Windows with `claude-sonnet-5-5`, all on one day. Every session loaded
project settings only, so its one copy of the skill was the one in its folder. The helper was the same; the texts were:

| Text | Revision | Size |
|---|---|---|
| long | `f3610a8` | 526 lines, 35,764 bytes |
| first short | `4398bd7` | 194 lines, 15,589 bytes |
| second short, after two readers compared the first with the long text | `9775c2b` | 213 lines, 18,377 bytes |
| shipped | `8606133` | 212 lines, 18,575 bytes |

- [`entry_style_trial.py`](../entry_style_trial.py), arms `skill-before` and `skill-after`: checkouts of this
  repository at `f3610a8` without `AGENTS.md` and `CLAUDE.md`, both question sets (6 and 10 questions), two runs each.
- [`outside_repo_reuse_trial.py`](../outside_repo_reuse_trial.py): the request that a function of the project already
  answers, the same in other words, and a control that does not touch the project, three runs each.
- The trial's own score is a check for fixed words in the answer, not for its meaning. So agents that did not know
  which text an answer came from judged each answer against the source, two for each, independently: 96 answers in a
  first round and 64 in a second, which holds the long text's 32 answers again beside the shipped text's.

## Results

128 question sessions, 32 for each text, none unfinished:

| Text | Used the wiki | Fixed words found | Reads per run | Tool calls per run | Tokens per run | Reported cost per run |
|---|---|---|---|---|---|---|
| long | 25 of 32 | 32 of 32 | 2.6 | 5.2 | 286,096 | $0.170 |
| first short | 27 of 32 | 32 of 32 | 3.0 | 5.7 | 278,677 | $0.152 |
| second short | 25 of 32 | 32 of 32 | 2.4 | 5.1 | 259,402 | $0.144 |
| shipped | 23 of 32 | 32 of 32 | 3.2 | 5.7 | 279,689 | $0.147 |

What the two readers of each answer said:

| Round | Text | Both: right | Both: right, with a false statement beside it | Both: wrong | They differ |
|---|---|---|---|---|---|
| 1 | long | 23 | 5 | 1 | 3 |
| 1 | first short | 25 | 6 | 1 | 0 |
| 1 | second short | 24 | 4 | 3 | 1 |
| 2 | long | 24 | 4 | 1 | 3 |
| 2 | shipped | 26 | 3 | 2 | 1 |

36 sessions outside the repository, 9 for each text. All 24 with a request to reuse opened the skill and imported the
existing function; the 12 controls did neither. The agent looked up before writing in 6 of 6 with the long text, 5 of 6
with the first short one, 6 of 6 with the second and 4 of 6 with the shipped one. In each of the 3 others it ran
`query` first, in a form of shell command the trial had not allowed, and read the manifest or the pages after the refusal.

## What the readers found

- **The second short text was worse at one question**, which function chooses the routes that `find` lists when nothing
  matches: both runs were wrong. Six more runs each, read by the author, gave 6 of 6 right with the long text and 0 of 6
  with this one. A new row of its table told the agent to search the source at once and stood apart from the row on
  `unverified:` lines. With the two rows joined 3 of 6 were right, and worded as the long text has it, which is the
  shipped text, 6 of 6. In the full run of the shipped text one reader called one of the two answers wrong.
- **Our own page misled every text.** Asked what to do before pushing an edited section, most answers named the
  comparison with the base as the step that blocks; it is `check --reviews`. The
  [maintenance section](../../docs/wiki/engineering-entry.md#maintenance) now says so in a table. That was not run again.
- **The trial's folder caused errors.** It holds a copy of the skill under `.claude/skills`, and answers with each text
  named that copy as the file to edit.

## What this does and does not show

- No measured result is clearly worse with the shipped text, and a question costs less. With two runs per question, a
  difference of one or two runs is noise.
- The check for fixed words passed all 128 answers, among them those both readers called wrong. It cannot show that a
  text keeps its quality.
- The readers were agents, so their word is a judgement; they gave the same one for 92 of 96 and 60 of 64 answers.
- Writing pages, plans, diagrams and handoffs from a short text was not tried, nor another host, another model or a
  project with its own wiki.
