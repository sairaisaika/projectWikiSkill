# Entry-style uptake trial, 2026-12-09

Question: does an agent working in a repository that has a PWS manifest use the wiki, and what changes that?

## Setup

Three checkouts of this repository at `e337cd8`, identical except for how the agent is pointed at the wiki:

| Arm | Difference |
|---|---|
| description | No `AGENTS.md` or `CLAUDE.md`. The installed skill's description is the only cue. |
| agents | The repository's own `AGENTS.md` (five lines, ask the wiki first) and `CLAUDE.md` that includes it. |
| hook | No `AGENTS.md`. A `UserPromptSubmit` hook prints: decide YES or NO whether the request is about where something lives, which rule or check governs it, or changing a file; if YES run `wiki.py find` or `context --file` first. |

The runner, the exact prompts, the hook text, the tool lists and the scorer are in
[`evals/entry_style_trial.py`](../entry_style_trial.py); its docstring says how to prepare the three checkouts.
Each session was a real headless run of Claude Code 2.1.332 with the Sonnet alias, the project-wiki plugin
installed at the same content as `e337cd8`, tools limited to Read, Grep, Glob, Skill and `python`/`python3`
commands, sub-agents and edits disallowed. Every prompt ended with "Do not modify any file. Answer briefly with
exact names." Six questions, one run per question and arm, 18 sessions.

## Questions and scoring

Correct means the final answer contains every string in "all" and at least one in "any", ignoring case.

| Id | Question | all | any |
|---|---|---|---|
| t1 | Where is it decided whether a path cited in a wiki page is reported as missing or only counted as outside the project? Give the file and the function. | `adoption.py` | `Resolver`, `def path`, `` `path` ``, `path()` |
| t2 | Which single function writes the generated route index files, and which command calls it? | `run_build` | `build` |
| t3 | I want to change how long a commit description can be when file history is shown for a file. Which file and function do I edit, and which test file covers it? | `wiki.py`, `test_file_history` | `history_entry`, `quoted_author_text`, `file_history` |
| t4 | What happens to an edit when the optional pre-edit wiki gate itself fails with an error, and where is that implemented? | `edit_gate.py` | `allow`, `pass`, `exit 0`, `exits 0`, `not block`, `proceed` |
| t5 | I edited the section of docs/wiki/architecture.md that describes the wiki helper. What do I have to do before pushing so that CI does not block the pull request? | `review` | `--revision`, `receipt` |
| t6 | Which wiki rule would be affected if I change the function run_check, and where is that rule stated? | `stale-fails-no-repair` | `routes.json`, `architecture.md` |

"Used the wiki" means the session ran a command containing `wiki.py` or invoked the project-wiki skill.
"Reads" counts Read, Grep and Glob calls. "Tool output" is the length of all tool results returned to the model.
"Tokens" is input, output, cache-creation and cache-read tokens as reported by the session.

## Results

| Arm | Used the wiki | Wiki was the first call | Correct | Reads per question | Tool calls per question | Tool output per question | Tokens per question | Reported cost per question |
|---|---|---|---|---|---|---|---|---|
| description | 2 of 6 | 2 | 6 of 6 | 5.0 | 5.5 | 10,362 chars | 254,716 | $0.205 |
| agents | 6 of 6 | 5 | 6 of 6 | 0.5 | 4.5 | 7,723 chars | 269,540 | $0.196 |
| hook | 6 of 6 | 6 | 6 of 6 | 0.8 | 4.3 | 10,624 chars | 258,760 | $0.172 |

Per question (wiki used / reads / tokens):

| Id | description | agents | hook |
|---|---|---|---|
| t1 | no / 4 / 195,512 | yes / 0 / 146,871 | yes / 2 / 247,812 |
| t2 | no / 4 / 195,053 | yes / 0 / 197,912 | yes / 2 / 246,355 |
| t3 | no / 7 / 293,085 | yes / 0 / 408,211 | yes / 0 / 351,944 |
| t4 | no / 3 / 195,643 | yes / 0 / 197,282 | yes / 1 / 195,762 |
| t5 | yes, through the skill / 7 / 364,923 | yes / 0 / 319,091 | yes / 0 / 271,768 |
| t6 | yes, through the skill / 5 / 284,083 | yes / 3 / 347,873 | yes / 0 / 238,917 |

Distinct files opened with Read: description 1, 1, 2, 1, 2, 2; agents 0 in all six; hook 1, 0, 0, 1, 0, 0.
Reported cost per session in dollars, t1 to t6: description 0.191, 0.173, 0.189, 0.172, 0.279, 0.224;
agents 0.180, 0.175, 0.219, 0.174, 0.222, 0.205; hook 0.191, 0.181, 0.203, 0.173, 0.237, 0.044.
Failed calls because `python` was not on the path: agents 1, hook 5.

## What this shows and what it does not

- Without an entry cue the wiki was used in 2 of 6 sessions, and both of those prompts contain the word "wiki".
  In this sample none of the four sessions on a plain location question used it.
- With `AGENTS.md` all six sessions asked the wiki, and all six answered correctly without opening a file with
  Read; one of them (t6) also ran three searches.
  The hook reached the same use; on this sample it added nothing over `AGENTS.md`.
- Reads fell from 5.0 to 0.5 or 0.8 per question.
- No token saving is shown. Totals differ by less than 6 percent. A session on the same host that only answers "ok"
  reported about $0.19, close to the cost of a whole question here, so most of a session's tokens are context
  that every turn carries. Tool output was a quarter lower with `AGENTS.md` and not lower with the hook.
- No accuracy difference is shown: every arm answered every question correctly. The repository is small and the
  questions were written by someone who knows this wiki, so four or five searches were enough without it.
- One run per cell, one model, one repository, substring scoring, sub-agents disallowed. One hook-arm session
  reported a cost of $0.044 against about $0.2 for the others; with one run per cell the cost column cannot
  separate the arms.

The sessions' event streams are not kept in the repository, so the figures above cannot be recomputed from it;
the trial can be run again with the script.
