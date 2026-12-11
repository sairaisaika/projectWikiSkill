# Entry-style uptake on a large project, 2026-12-11

Question: on a large project where an agent without an entry cue reads a lot, does a five-line `AGENTS.md` that
points at the route index change what it does and what it costs?

## Setup

A read-only copy of a large private TypeScript project (about 3,800 tracked files under its main source directory, an
existing wiki of 26 chapters plus top-level pages, already in use by its own agents). The project itself was not changed; its name
and contents stay out of this repository. Two copies at one commit, both with:

- the project's own entry files removed (every `AGENTS.md` and `CLAUDE.md`, and its `.claude` settings with their
  pre-edit hook), so the only cue is what each arm adds;
- a manifest of 234 routes derived from the project's wiki by `wiki.py adopt --write`, and its built index.

| Arm | Difference |
|---|---|
| description | Nothing more. The installed project-wiki skill's description is the only cue. |
| agents | A five-line `AGENTS.md` (and a `CLAUDE.md` that includes it): ask `find`, `query` or `context` before reading widely, then verify in the cited source. It calls a copy of the helper kept outside the project tree. |

Sessions ran on the Ubuntu work machine with Claude Code 2.1.339 and the project-wiki plugin at the content of
`5725dd5`, with the user's other plugins installed. Tools, prompt suffix and transcript scoring are those of
[`evals/entry_style_trial.py`](../entry_style_trial.py), with `--questions FILE`. On that machine the allowed-tool
list does not stop other shell commands, so they are counted separately as `other_shell`.

## Questions and scoring

Eight questions in the project's own language, each asking what to change to add one thing (a colour family, a
personal-arrangement category, an appointment action, a notification deep link, an exported-calendar field, a booking
rule, a schedule entry button, a calendar footprint). The expected answer is a set of places, between one and six,
taken from the project's own change-surface table for its calendar and, for the colour family, from the real commit
that last added one; each place was checked against the source at the copied commit. A place may be named in any of
several spellings. Recall is the share of places an answer names; an answer is correct when it names all of them.
The question file is kept outside this repository.

## Selection pilot

The description arm answered all eight once on each model first; these 16 runs are not part of the results.

| Model | Correct | Recall | Read, Grep, Glob per question | Other shell commands per question | Used the wiki |
|---|---|---|---|---|---|
| Sonnet | 8 of 8 | 1.00 | 4.0 | 3.6 | 6 of 8 |
| Haiku | 7 of 8 | 0.96 | 7.6 | 1.9 | 0 of 8 |

Haiku's one miss named a different, plausible write check than the table's. Every question was kept.

## Results

Three runs per question, arm and model: 96 sessions, none unfinished.

| Model | Arm | Used the wiki | Correct | Recall | Read, Grep, Glob per run | Plus other shell commands | Files opened | Tokens per run | Reported cost per run |
|---|---|---|---|---|---|---|---|---|---|
| Sonnet | description | 16 of 24 | 23 of 24 | 0.97 | 4.0 | 8.3 | 1.2 | 554,867 | $0.332 |
| Sonnet | agents | 24 of 24 | 23 of 24 | 0.96 | 3.0 | 7.9 | 1.0 | 498,111 | $0.324 |
| Haiku | description | 0 of 24 | 24 of 24 | 1.00 | 9.8 | 10.2 | 2.1 | 466,889 | $0.020 |
| Haiku | agents | 24 of 24 | 23 of 24 | 0.96 | 1.0 | 4.6 | 0.1 | 367,575 | $0.015 |

Comparing the same question and run number across the two arms, the agents arm used fewer tokens in 16 of 24 pairs on
Sonnet and 18 of 24 on Haiku. On Haiku every one of the eight questions averaged fewer tokens and fewer lookups with
`AGENTS.md`; the largest difference was the booking-rule question (17.0 lookups and 865k tokens against 6.0 and
582k).

The three runs scored wrong (Sonnet description once, Sonnet agents once, Haiku agents once) all ended with a progress
line ("organising the list now") or a remark about a background command as the session's last message, which is the
only message the scorer reads. None named a wrong place.

## What this shows and does not show

- On this project the skill's description alone already brought Sonnet to the wiki in 16 of 24 runs; on the small
  repository the same day it did so in 9 of 30. Haiku never used it without `AGENTS.md`, and always did with it.
- With `AGENTS.md`, Haiku made fewer than half the lookups (10.2 to 4.6 including shell commands, 9.8 to 1.0 reads),
  opened almost no file directly, and spent 21% fewer tokens and a quarter less reported cost, at the same recall.
- With `AGENTS.md`, Sonnet spent 10% fewer tokens; lookups fell slightly (8.3 to 7.9) and reported cost by 2%.
- No arm named a wrong place in 96 runs or in the pilot apart from the one borderline answer. The project's source
  files carry comments listing what to change, written while its wiki was kept, so "guess the wrong place" did not
  occur here either.
- One project, eight questions on two areas, three runs per cell, correctness by fixed spellings, sub-agents
  disallowed. The manifest was derived and unreviewed. Reported Haiku costs are as the sessions reported them.
