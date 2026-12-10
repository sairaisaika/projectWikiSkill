# Read-only retrieval cost on a large project, 2026-12-09

Question: for read-only lookup, including the reading needed to verify the answer, is going through the wiki
cheaper than working from the code alone, and is the answer as good?

> **Correction, later on 2026-12-09.** The "code" arm was not free of documentation. Only the wiki directory,
> the agent entry files and the hooks were removed; about 930 other Markdown files stayed, including a
> `CONTEXT.md` in 39 source directories, a list of single sources of truth and the technical-debt notes, and
> nearly every source file carries comments in the product's own language. A later trial on the same copy found
> that sessions in that arm opened those files routinely. In addition, the tool list did not stop shell
> commands on that host, so sessions also searched with `find`, `grep` and `cat`, which the "Read, Grep, Glob
> calls" column below does not count. Read every comparison with "code" below as "the project with all its other
> documentation, without its wiki". Tokens, tool output and cost count everything and are unaffected. The
> correctness and recall columns still hold for these questions and this scoring, but not as a measure of what an
> agent finds without documentation, and the questions excluded duplicated implementations. A replay
> on historical commits, where the baseline has no documentation at all, is recorded in the roadmap.

## Setup

A copy of a large private TypeScript project (several thousand source files, 248 wiki pages in its own shape;
the page and route counts are the ones already given in this repository's roadmap).
Nothing was written to the project itself, and its name, questions and answers are not in this repository.
Three copies, identical except for:

| Arm | Difference |
|---|---|
| code | The wiki directory, the agent entry files and the project's own hooks are removed. All other documentation stayed (see the correction above). |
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

Scoring is by case-sensitive substring of the session's final answer, with no tokenising:

- A point lookup, with or without dependent files, is **correct** when the answer contains the symbol and the
  defining file's path or its last two path segments.
- A flow is **complete** when at least four in five of its steps are present; a step is present when the answer
  contains its symbol, or its file's path or last two segments.
- **Recall** is the share of expected dependent files (by path or last two segments) or flow steps present.

A wrong location named beside the right one is not detected by this rule. The columns mean: **Read, Grep, Glob
calls** are tool uses with those names; **files opened with Read** are distinct paths passed to Read, so a file seen
only in Grep output is not counted; a **wiki call** is a shell command whose text contains `wiki.py`; **tool
output** is the length of every tool result as serialised JSON; **tokens** are input, output, cache-creation and
cache-read tokens the session reported, and **tokens without cache reads** leave the last of those out.
All ten defining files of the point lookups are sources in the derived manifest, four with the exact symbol.
Of the 54 flow steps, 38 are in files the manifest has as a source.

## Results

Point lookups, one run per question and arm:

| Model | Arm | Correct | Recall | Read, Grep, Glob calls | Files opened with Read | Tool output | Tokens | Tokens without cache reads | Cost | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet | code | 10 of 10 | 1.00 | 6.4 | 1.7 | 21,870 chars | 280,708 | 35,717 | $0.180 | 29.8 |
| Sonnet | pages | 10 of 10 | 1.00 | 5.9 | 1.4 | 24,299 chars | 283,322 | 37,137 | $0.186 | 30.4 |
| Sonnet | pws | 10 of 10 | 1.00 | 1.5 | 0.4 | 14,536 chars | 291,368 | 32,147 | $0.165 | 35.9 |
| Haiku | code | 10 of 10 | 0.94 | 8.4 | 3.3 | 48,603 chars | 370,264 | 53,028 | $0.015 | 19.9 |
| Haiku | pages | 10 of 10 | 0.94 | 8.4 | 3.1 | 44,242 chars | 339,361 | 50,765 | $0.014 | 19.7 |
| Haiku | pws | 10 of 10 | 0.94 | 3.1 | 1.0 | 46,023 chars | 427,534 | 54,022 | $0.016 | 28.8 |

Flows, two runs per question and arm with Sonnet (12 sessions per arm) and one with Haiku (6 per arm):

| Model | Arm | Complete | Recall | Read, Grep, Glob calls | Files opened with Read | Tool output | Tokens | Tokens without cache reads | Cost | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet | code | 12 of 12 | 0.98 | 8.8 | 3.4 | 75,840 chars | 514,511 | 58,684 | $0.312 | 49.1 |
| Sonnet | pages | 12 of 12 | 0.97 | 6.9 | 3.2 | 78,210 chars | 532,849 | 63,122 | $0.331 | 50.6 |
| Sonnet | pws | 12 of 12 | 0.96 | 0.5 | 0.4 | 58,195 chars | 448,991 | 47,878 | $0.256 | 50.1 |
| Haiku | code | 6 of 6 | 0.96 | 2.7 | 0.8 | 100,114 chars | 958,529 | 87,473 | $0.046 | 56.2 |
| Haiku | pages | 6 of 6 | 0.98 | 13.5 | 7.8 | 115,020 chars | 999,023 | 97,417 | $0.064 | 56.6 |
| Haiku | pws | 6 of 6 | 0.96 | 5.8 | 3.2 | 96,950 chars | 908,573 | 87,608 | $0.042 | 60.6 |

The pws arm also made `wiki.py` calls: 1.9 per point lookup with Sonnet and 1.8 with Haiku, 1.7 per flow with
Sonnet and 2.0 with Haiku. Timed separately on that manifest, three times each: `find` took 4.2 seconds,
`context --file` 4.3 to 4.4 seconds, and `query --limit 5 --json` 0.16 seconds with 41,791 bytes of output.
In the Sonnet flow runs, taking each question and
repetition as a pair, the pws arm used fewer tokens than the code arm in 9 of 12 pairs and cost less in 10 of 12.

## What this shows and what it does not

- **Point lookups: no saving.** Working from code alone, both models answered every question correctly with six
  to eight searches and two or three opened files in 20 to 30 seconds. An agent does not read a large project as
  a whole to answer such a question, so there is little to save. With the manifest the search calls and the files opened with Read
  fell to a quarter or a third, tool output was a third lower with Sonnet and 5 percent lower with Haiku, total tokens
  were 4 percent higher with Sonnet and 15 percent higher with Haiku, and the sessions were 6 to 9 seconds slower.
- **Flows across many files: a saving with Sonnet.** Total tokens were 13 percent lower than from code alone,
  tokens without cache reads 18 percent lower, cost 18 percent lower, tool output 23 percent lower, at the same
  duration. With Haiku the differences were 5 percent in tokens and 9 percent in cost on six questions, which
  one run per cell cannot separate from chance.
- **No difference in answer quality on these questions, which says little about development.** Every session
  met the rule above; recall was 0.94 to 1.00 and, for a given model and question type, within 0.02 between arms.
  The questions excluded the hard case by construction: every expected symbol was declared exactly once, and every
  expected dependent file was found by searching for that symbol. The failure the maintainer sees in practice is
  different: a feature implemented several times under different names (one feature done three ways across four
  pages), and a follow-up that builds its own copy of a part that already exists (a separate top bar beside the
  existing one and its companion components). An agent asked "where is X" is told what to look for; an agent asked
  "add X to this screen" has to think of looking at all. Neither case was in this trial, so the high accuracy here
  must not be read as accuracy in development. A follow-up trial with bare feature requests and real duplicates is
  recorded in the roadmap.
- **Pages without a route index and an entry cue showed no benefit on this sample.** In three of the four
  combinations of model and question type that arm cost more than code alone; with Haiku on point lookups it
  cost slightly less.
- **The saving is probably bounded by fixed context.** One separate session on the same host that only answered
  "ok" reported about $0.19, close to the cost of a whole point lookup. That is a single observation and its
  record is not kept here.
- **Bias in the questions.** The dependent files of the point lookups were defined by search, so search finds
  all of them by construction. The questions ask what code can answer. Nothing here tests what only a wiki holds:
  why a rule exists, what must not change, what is deployed.
- **The pws arm changes three things at once**: the manifest, its built index and the entry file. This trial
  cannot say how much each contributes; the entry-style trial showed separately that without a cue the wiki is
  mostly not used.
- **How the questions were made favours search.** They were written from code alone, so they are answerable
  from code; questions for which a wiki's own organisation matters most are under-represented.
- **The prompts were instrumented.** Each asked for file path and symbol and for verification first, which is
  not how every user asks.
- **Size.** One project, two models, 16 questions, one or two runs per cell, substring scoring. The pws arm's
  entry file asked for `query --json`, whose output is long; a shorter form was not tried, to avoid tuning the
  arm on the same questions.

The sessions' event streams and the questions are not kept in the repository.
