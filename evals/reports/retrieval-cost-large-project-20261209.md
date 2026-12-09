# Read-only retrieval cost on a large project, 2026-12-09

Question: for read-only lookup, including the reading needed to verify the answer, is going through the wiki
cheaper than working from the code alone, and is the answer as good?

## Setup

A copy of a large private TypeScript project (about 3,700 source files, 248 wiki pages in its own shape).
Nothing was written to the project itself, and its name, questions and answers are not in this repository.
Three copies, identical except for:

| Arm | Difference |
|---|---|
| code | The wiki directory, the agent entry files and the project's own hooks are removed. |
| pages | The wiki pages are present. No manifest, no entry file. |
| pws | The wiki pages, a manifest written by `wiki.py adopt --write` (223 derived routes, no rules), its built index, and a five-line `AGENTS.md` naming `find`, `query --limit 5 --json` and `context --file`. |

Sessions were real headless runs of Claude Code with tools limited to Read, Grep, Glob and `python`/`python3`
commands; skills, sub-agents and edits were disallowed. Every prompt ended by asking for file path and symbol
name, for the answer to be verified against source first, and for no file to be modified. The runner and scorer
are [`evals/retrieval_trial.py`](../retrieval_trial.py).

Questions were written by a separate agent that read only code, never documentation, and checked each answer with
search before the trial:

- **Point lookups, 10 questions.** Five ask where one behaviour is implemented. Five ask that and which files
  depend on it; for these the expected dependent files are the files that contain the symbol.
- **Flows, 6 questions.** Each asks for an end-to-end chain of nine steps across at least three directories,
  with some links that are not imports (a table, an RPC name, a path string, an event or configuration key).

A point lookup is correct when the answer names the defining file and the symbol. A flow is complete when four in
five of its steps are named by symbol or file. Recall is the share of expected dependent files or steps named.
All ten defining files of the point lookups are sources in the derived manifest, four with the exact symbol.
Of the 54 flow steps, 38 are in files the manifest has as a source.

## Results

Point lookups, one run per question and arm:

| Model | Arm | Correct | Recall | Read, Grep, Glob calls | Files opened | Tool output | Tokens | Tokens without cache reads | Cost | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet | code | 10 of 10 | 1.00 | 6.4 | 1.7 | 21,870 chars | 280,708 | 35,717 | $0.180 | 29.8 |
| Sonnet | pages | 10 of 10 | 1.00 | 5.9 | 1.4 | 24,299 chars | 283,322 | 37,137 | $0.186 | 30.4 |
| Sonnet | pws | 10 of 10 | 1.00 | 1.5 | 0.4 | 14,536 chars | 291,368 | 32,147 | $0.165 | 35.9 |
| Haiku | code | 10 of 10 | 0.94 | 8.4 | 3.3 | 48,603 chars | 370,264 | 53,028 | $0.015 | 19.9 |
| Haiku | pages | 10 of 10 | 0.94 | 8.4 | 3.1 | 44,242 chars | 339,361 | 50,765 | $0.014 | 19.7 |
| Haiku | pws | 10 of 10 | 0.94 | 3.1 | 1.0 | 46,023 chars | 427,534 | 54,022 | $0.016 | 28.8 |

Flows, two runs per question and arm with Sonnet (12 sessions per arm) and one with Haiku (6 per arm):

| Model | Arm | Complete | Recall | Read, Grep, Glob calls | Files opened | Tool output | Tokens | Tokens without cache reads | Cost | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet | code | 12 of 12 | 0.98 | 8.8 | 3.4 | 75,840 chars | 514,511 | 58,684 | $0.312 | 49.1 |
| Sonnet | pages | 12 of 12 | 0.97 | 6.9 | 3.2 | 78,210 chars | 532,849 | 63,122 | $0.331 | 50.6 |
| Sonnet | pws | 12 of 12 | 0.96 | 0.5 | 0.4 | 58,195 chars | 448,991 | 47,878 | $0.256 | 50.1 |
| Haiku | code | 6 of 6 | 0.96 | 2.7 | 0.8 | 100,114 chars | 958,529 | 87,473 | $0.046 | 56.2 |
| Haiku | pages | 6 of 6 | 0.98 | 13.5 | 7.8 | 115,020 chars | 999,023 | 97,417 | $0.064 | 56.6 |
| Haiku | pws | 6 of 6 | 0.96 | 5.8 | 3.2 | 96,950 chars | 908,573 | 87,608 | $0.042 | 60.6 |

The pws arm also made 1.7 to 2.0 `wiki.py` calls per question. In the Sonnet flow runs, taking each question and
repetition as a pair, the pws arm used fewer tokens than the code arm in 9 of 12 pairs and cost less in 10 of 12.

## What this shows and what it does not

- **Point lookups: no saving.** Working from code alone, both models answered every question correctly with six
  to eight searches and two or three opened files in 20 to 30 seconds. An agent does not read a large project as
  a whole to answer such a question, so there is little to save. With the manifest the calls and opened files
  fell to a quarter or a third, tool output was a third lower with Sonnet and 5 percent lower with Haiku, total tokens
  were 4 percent higher with Sonnet and 15 percent higher with Haiku, and the sessions were 6 to 9 seconds slower.
- **Flows across many files: a saving with Sonnet.** Total tokens were 13 percent lower than from code alone,
  tokens without cache reads 18 percent lower, cost 18 percent lower, tool output 23 percent lower, at the same
  duration. With Haiku the differences were 5 percent in tokens and 9 percent in cost on six questions, which
  one run per cell cannot separate from chance.
- **No difference in answer quality.** Every arm answered every question; recall was 0.94 to 1.00 and within
  0.02 between arms. No arm produced a wrong location, so the cost of guessing wrong and repairing it later did
  not occur and was not measured. That needs a task that edits code.
- **Pages without a route index and an entry cue did not help.** In three of the four combinations of model and
  question type that arm cost more than code alone.
- **The saving is bounded by fixed context.** A session that only answers "ok" reported about $0.19 on the same
  host, close to the cost of a whole point lookup; most tokens of a session are the context every turn carries.
- **Bias in the questions.** The dependent files of the point lookups were defined by search, so search finds
  all of them by construction. The questions ask what code can answer. Nothing here tests what only a wiki holds:
  why a rule exists, what must not change, what is deployed.
- **Size.** One project, two models, 16 questions, one or two runs per cell, substring scoring. The pws arm's
  entry file asked for `query --json`, whose output is long; a shorter form was not tried, to avoid tuning the
  arm on the same questions.

The sessions' event streams and the questions are not kept in the repository.
