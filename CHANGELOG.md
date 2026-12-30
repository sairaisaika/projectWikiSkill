# Changelog

## Unreleased

- 0.2.43 is released: `beta` and `stable` carry it, and the GitHub Release `v0.2.43` holds its package and receipt. It reached the three working machines through `beta` and went through three test rounds there before `stable`; no round ran a session on macOS. The record, with what the rounds found and the upload that failed on the first attempt, is in `docs/wiki/plan-history/release-and-hosts.md`.
- `evals/lookup_budget_trial.py` measures one wiki lookup per requirement sentence on trees that carry a manifest (T-37): seconds for `query --brief` and `find` started as their own process, the seconds of each sentence's single lookup, the bytes of the `query --brief` text, and whether the answer names the function to reuse, only its file, or something else. It writes the case ids, the arm names given on the command line, the platform, the Python version, the reason word of a `find` that named no route, and numbers; no sentence, route id or path. On seven sentences from one project history, the median of `query --brief` stayed under 1 second up to 1306 routes (0.664 s on Ubuntu; 0.420 s at 233 routes on Windows) and no single `query --brief --json` lookup was above 1 second, while the median and the first run of `find` were above 1 second for all seven sentences on the 234-route and 233-route copies (slowest medians 1.235 s and 2.515 s). On the current code none of the five sentences that can be judged reached the function. Not measured: macOS, where the time of `find` goes, and the time a host needs to start a hook.
- Repository clean-up (R-26 to R-28). Every evaluation report is linked from its index and every single-line local link resolves; a test names the page and line when one does not (T-85). Finished plans, superseded states and the session log moved whole into `docs/wiki/plan-history`, so `PROJECT.md` and the plans in `docs/` have new addresses, and the status page says only what is released now (T-86). The front pages are cut from 1,043 to 361 words: one install command for Claude Code, two for Codex, then one question; the other ways to install are on the release channel page (T-87).
- `locate` called with `--file` alone, with only one of `--revision` and `--repository-url`, or with `--at` beside `--symbol` or `--needle` answers with a usage message and exit code 2 instead of a Python traceback (T-88).
- `check` lists private information in what a branch adds, by the visibility the manifest states for its repository (T-80). The manifest may hold `"repository": {"visibility": "public", "observed_at": "YYYY-MM-DD", "basis": "...", "allowed": [...]}` with `public`, `private` or `internal`; another visibility, a missing or malformed date, a date later than today or a missing basis makes the manifest invalid. `check` then reads each commit from the merge base of HEAD and `origin/HEAD` (or `--base REVISION`) to HEAD: the lines it adds, the paths of its new files and its message, and for a merge only lines added against every parent. `check --snapshot` reads every tracked file of HEAD instead. The output gains `private_information`: one entry per place with its kinds (`machine_path`, `session_link`, `secret`, `private_name`), commit, file and line, and never the text found; a file whose own name the rest of the output keeps back is given by its number among the commit's changed files, and every other string of the `check` output that holds such a text is replaced by one fixed text. Under a valid `private` statement only secret-looking strings are listed; no stated visibility or an observation more than 30 days old is checked as `unknown`, like `public`; `--visibility` only makes it stricter. An entry, a history that cannot be read whole or a names list that is there and cannot be read makes `ready` false and the exit code 1. Names come from a file outside the repository named by `PROJECT_WIKI_PRIVATE_NAMES`. A manifest without a `repository` block is not read this way unless `--base`, `--snapshot` or `--visibility` is given. A secret prefix with a letter, digit or `_` right before it is part of a longer word and not listed, unless that character ends a written escape, an address escape or a terminal's colour or erase code or is the letter of a flag; `/Users/` is read in that case only, so a web route such as `/users/42/orders` is no path. It is a supplement to the publication review of the hygiene guide, not a replacement. `check --base` used to be read as `--base-root`: write `--base-root` in full. `scripts/prepush.py` tells this repository's two checks with `--base` where to read from, `refs/remotes/origin/main` while HEAD holds commits it does not and otherwise the base revision, and says in one line when a check fails for private information; this repository's manifest states `public`. The helper's Git queries no longer follow a grafts file or the caller's `GIT_DIFF_OPTS`, `GIT_ATTR_SOURCE` or `GIT_REDIRECT_STDIN`, `GIT_REDIRECT_STDOUT` and `GIT_REDIRECT_STDERR`. An error of `check` keeps the same texts back: where the section is asked for or the manifest cannot be read, an error text that holds what would be listed is replaced by the fixed text and comes with `error_type` and `raised_at`, an error nobody foresaw ends in one JSON object with `error_code: unexpected_error` and exit code 1 instead of a traceback, and a refused argument of `check` is not repeated where it would be listed. Every string of the output is also read with each pair of backslashes as one and with the escapes undone that Python writes in a quoted value, and a line with the marker of a key block anywhere in it is kept back, so the output is held to more than the section lists. A file name that holds line feeds is read line by line. Text is composed (NFC) before names are looked for, which makes the Kelvin sign the letter K and, where such a letter exists, one letter of a letter and a combining mark after it; in the composed text only an ASCII letter, digit or `_` right beside a name keeps it from being listed, whatever case folding would make of another letter.
- `eval --ledger` reads usage records whose header says `data_class: private` where the manifest states the repository private, observed at most 30 days ago (T-81). Under `public`, `internal`, an older observation or no statement they are refused as before, and every other rule of the ledger is the same.
- The guide says where a new request or a finding goes in a plan with several tasks (T-82): two levels, the project and the task, three questions to ask before changing source, and three impacts (stay in the task, notify, return to the project) with the forms to write them in a column Impact of the feedback table. `check` does not judge that column yet; in this repository a test checks its wording, and every feedback row states its impact. In a [trial of one such request](evals/reports/new-request-20261229.md) sessions with and without the new section did the same.
- The code that reads plans, and what it shares with the rest, moved out of `wiki.py` into `project-wiki/scripts/pws/plan.py` and `pws/base.py` (T-90). Commands, answers and exit codes are the same; `evals/command_comparison.py` runs the same commands with two versions of the helper and lists every answer that differs. An installed skill now holds the `pws` folder, which `wiki.py` needs. `plugin_doctor.py` calls a package invalid that lacks a file of it.
- `SKILL.md`, which a host reads whole on every use, went from 526 lines and 35,764 bytes to 212 lines and 18,575 bytes (T-89). Every sentence and command of the long text is in `references/working-rules.md` or `references/helper-commands.md`, which `SKILL.md` links section by section. In a [trial with 188 sessions](evals/reports/skill-entry-length-20261228.md) readers who did not know the text called 24 of 32 answers right with the old one and 26 of 32 with the new one, which cost less per question.
- The last line of `scripts/prepush.py` gives the number of merges into `main` since the last three-step retrospective and says when one is due, at three; on a branch that adds a retrospective it says that, and where it cannot count it says so (T-92). It changes no step and no exit code.
- This repository's own check of its Python lists a file whose `__all__` is not written out once as a list or tuple of names, and fails; before, it passed over the unused top-level imports of such a file (T-93). No tracked file has an `__all__` today, and nothing packaged changes.
- `check` reads the structure agreement of a project, `.project-wiki/structure.json` (T-94): a few base rules, the areas its real folders stand for, and the exceptions a person agreed to. It lists what is wrong or missing there, such as a path or a name that is not there or an exception that is over, at most ten items with the total, and never changes `ready` or the exit code; without the file every command answers as before. This repository has one. See `references/structure-agreement.md`.
- `check --base-root` lists under `structure_agreement.additions` the files a change adds that lie in no area of the agreement, or not in a form the area gives for new files (T-95): one item for each new folder, or for each old folder new files were put into, with the number of files, three of them, and how many files and folders the base has beside them. It says nothing of whether they should be there and changes no exit code. Where Git is used its own list says which files are the project's; where it gives no whole answer the status is `incomplete`. A base file that is gone accounts first for the added file of its own name, and an empty one only for that; this holds for `unrouted_additions` too, where it was the first by path. `evals/additions_replay.py` says what this would have listed for each commit of a history: over 200 commits of one public project with 700 added files 29 items, of which two readers of one model, each alone, called 13 worth a look and 16 not. No added file it had not listed was moved to another folder later, but that project hardly moves files.
- `check --base-root` lists under `structure_agreement.references` the references a change newly writes from one area to another that the agreement does not allow (T-96): one item for each pair of areas with the rule, the number of lines and three of them, less what an exception allows that a person agreed to and that is not over. It reads Python imports and the relative addresses of JavaScript and TypeScript, counts the files it cannot read or that are in another language it knows as code, the lines of which it is not sure that they mean an area that may not be used, and the references the base has already, and changes no exit code. Held against 200 commits each of two public projects it listed 10 pairs of areas with 11 references, all of them real and new. On one of them, with 984 Python and script files, `check` took 2.7 s instead of 0.45 s; without a `may_use` no file is read for it.
- `check --base-root` lists under `structure_agreement.copies` the Python functions a change wrote although another folder has the same one, with the same name, parameters and body of at least three statements, unless `kept_apart` names the new place (T-99). It also lists functions kept apart that ask for a look at each other when the change altered only some of them. A function that moved, and copies that were there and were changed alike, are not listed. Held against 200 commits each of two public projects it listed 10 functions, all of them real copies. It counts the changed files in languages it does not compare and changes no exit code. On the project with 984 Python and script files `check` took 4.4 s instead of 2.7 s.
- `moves --plan FILE` lists what a move of files touches before it is made, and moves nothing (T-100): each old and new address, the imports and links that no longer lead to their file, other lines with an old address for a person to look at, and with `--target` the local branches not merged there that change one of the files. No part is cut off, and every list names what was not looked for: addresses put together at run time, users outside the project folder and branches only on a remote. When the folder that packages start from becomes another one, it names that folder, the settings and the number of imports instead of every import. Without a written gain it gives no list. In 43 moves made in copies of seven public projects, all 3,373 lines whose import or link broke were listed as to change, and 2 lines more, whose module was missing before the move too. It is described in `references/structure-agreement.md`.

## 0.2.43 — beta

- Prepared for the beta; written to `beta` only after the release read-back is checked, then tested in three rounds on the three working machines before `stable` is asked for. The entries below cover every change since 0.2.42.
- `check` lists what the rows of a plan lack beyond their shape (T-76). Every marked plan, and every page the manifest names under `plans`, gains `gaps`: an acceptance clause that is neither `WHEN … THEN …` nor `WHEN … THE … SHALL …`; a placeholder left in a cell (TBD, TBA or TODO in capitals, 待定 or 待补 with nothing going on after it, an ellipsis in a cell that holds nothing but ellipses and dots); a requirement or scenario no task names; a scenario that writes `when`, 假如 or 那么 more or less than once; a first-check revision that no commit in the history of the checked-out commit starts with, or that several start with; a failure not before its pass; and, in a marked plan, a scenario a task names that the plan at its failing revision lacked and no feedback row of that task adds. Text between 「 and 」 is an example and is not read. `unchecked` appears only when something was not looked at, and says what and why: no gap is listed while a marked plan holds lines outside the subset, revisions are looked up only in a checkout with its whole history, within 15 seconds for one run, and a named page is asked only of its table rows and its revisions. A scenario is said to have come late only where that is sure: the page marked one plan then and marks one now, that plan held the task and shares a requirement or scenario that says something with the plan of today, and every scenario it held stands in a row today word for word, under whatever number or requirement; otherwise `unchecked` says it was not compared. Git is started by its whole path from a folder of `PATH`, which on Windows names its drive, and so not from the folder `check` runs in unless `PATH` names it, and is given up on a second after its time; what was found before the 15 seconds ran out stays listed. A plan in which 800 tasks failed at one revision is read in 1.2 seconds, and one in which 150 tasks each record another revision in 10 seconds on Windows. `trace`, `ready` and the exit code are as before, and `adopt` starts no Git process for this. A column whose name is outside the subset, such as `**Scenarios**`, is now a column that is not read instead of an empty one, so its tasks are no longer said to lack what stands there, and a named page notes that header line; such a column traces no task by itself and counts for nothing beside one of the same kind whose name is read. A line of 40,000 `<` on a named page is read in under 5 seconds (35 seconds before). On copies of two downstream projects the 37 named plan pages get 0 gap lines; of the 184,601 table cells in all their Markdown files the placeholder rule lists 42, of which 33 hold something still to be written (the first form of the rule listed 307, most of them ranges written `a … b` and counts such as `3 todo`). `evals/plan_check_mutations.py` gains 194 mutations; all 735 are caught.
- `check` reads a plan's feedback table (T-74): the rows `F-n` of a table with a column headed Feedback or 反哺, each naming a task (`T-1`, or `Task 1` for a task written as a heading), what its check showed, and `none` or the requirements and scenarios that adds, tightens or loosens. Under `trace` it lists as `missing` a landed task with a trace that no row names, a row without a task of the plan, a finding or a decision, a requirement or scenario the plan lacks, and one loosened without the day the user agreed. It is reported only: `ready` and the exit code do not depend on it, but a plan whose landed tasks have a trace and no feedback row now shows one such line for each. On a page named under `plans`, a feedback row the reader leaves out is named in `notes`, also one inside a quote, list item or footnote but not one in HTML, and so is the table's header while a name in it, such as one in bold, is left unread. In any plan a column Task, Finding, Feedback or User whose name is left unread is neither read nor taken as empty, a table that names one of them twice is read no further, and no row is said to name a task, requirement or scenario in vain whose own line is left unread. An ID with a footnote mark after it, such as `T-2[^1]`, is now named in `notes` too, and `adopt` counts its table as a plan's; a heading `Task 1.2` is now the task `Task 1.2`, not `Task 1`, and `Task 1.2a` is named in `notes`, as `Task 1a` is. In any plan table a note in parentheses after a column's name may now hold parentheses itself. The guide (`references/page-status.md`) describes the table and its sample plan has one. `evals/plan_check_mutations.py` gains 110 mutations; all 541 are caught, and it now reports a mutation that gives no valid Python instead of counting it as caught.
- A line in a quote or list item that no table holds is no longer named as a `T-n` row, so a `|` in a link target there, as in `[manual](T-1|x)`, gives no note (T-79). `evals/plan_check_mutations.py` gains 5 mutations; all 431 are caught.
- A stage plan kept in the project's own wiki is read without a marker (T-70). The manifest may name such pages under `plans` (`[{"page": "specs/007-export/plan.md"}]`, each a project-relative Markdown page named once). `check` reads each whole, at its top level only, and never changes it: its tasks are the `T-n` rows of its plan tables and the top-level headings (written with `#` or underlined) that start with `Task N` or `任务 N`, as the Superpowers writing-plans skill writes them, and a top-level line written `**Label:** value` or `**Label**: value` in a task (`Scenarios`, `First check`, `Stage and gate`, `State`, or 场景, 先写的检查, 阶段和门, 状态) gives its trace. On a page written only in the ordinary forms the guide lists, `check` reads each task and task row GitHub shows at the top level, and no task, row or label it does not show there; any other form, such as HTML, footnotes or character references, is read and named on a best effort, so a task in one may be left out without a note. Nothing inside a quote, list item, footnote, HTML, comment, fence or indented code is read. HTML is not parsed further: each heading tag and each line of an HTML block showing an ID is named, even one GitHub does not show, such as a tag inside an attribute. `plan_sections.declared` lists each page with its number of tasks, its `trace` and `notes` naming each line left unread where GitHub may show a heading, task label or task row, each label written in another form or given twice, each task heading written with formatting, and each ID row in a table that is not a plan table; it never changes `ready` or the exit code. A test holds the reader against 1400 generated pages as GitHub renders them (`evals/native_plan_renderings.py` records them), and another against 2400 labels, headings and IDs written among random inline marks after text like a link reference definition, in HTML cells and headings or in labels, and nested steps (`evals/native_plan_inline.py`): on those it reads no task or label GitHub does not show, and names each task heading and task row it leaves out. `adopt` gains the checklist item `plans`, listing pages with `T-n` rows, also in a table inside a quote, list item or HTML, or with task headings, also formatted or inside those blocks, and a step to check off, that carry no plan marker and are not named; `adopt --write` names them. On a copy of a downstream project it named 12 plan pages, left out 3 pages of rulings kept per task, and `check` listed all 107 tasks as untraced with no notes, the same 107 task headings a line count outside code finds, without changing any page. `evals/plan_check_mutations.py` gains 301 mutations of the new reader, and all 426 are caught.
- The skill's description and text now cover work outside a repository on its files, assets or data: run `query` there before writing your own version (T-78). In a synthetic project, with two wordings of one request and three sessions each, no session asked the wiki before the change and all six did after it, and reused the registered function; three sessions on an unrelated task did not open the skill. `evals/outside_repo_reuse_trial.py` runs the comparison. One model and one project were measured.
- `context --file` adds a `NO SUCH FILE` line for a requested path that is not there, with up to three files of the same name (files Git tracks below a dot-directory such as `.github` included), and `adopt --file` marks it `no_such_file` with `same_name` (T-77). Before, a mistyped path and a file nobody registered got the same `UNREGISTERED`. The `FILE` lines, the exit code and `adopt`'s `state` are unchanged.
- The plan adds R-23: 15 acceptance criteria for the four SBTS steps, drawn from EARS, Spec Kit, Kiro, Cucumber and Canon TDD, each marked as read by a check or answered in review. When this was written `check` read none of the new ones: six defects put into the guide's sample plan were all passed without a word. T-76, above, now lists what it can read of them.
- This repository's development follows SBTS (R-22, T-73): Spec, BDD, TDD, SDD, in that order, as `AGENTS.md` now says. The roadmap gains a feedback table where each landed task with scenarios records whether what its check found changes a requirement or a scenario; a test fails while a decision is missing, names a row the plan lacks, or loosens one without the user's dated consent.
- `check` reports each task's trace (T-69): every plan in its report gains `trace` with the number of tasks that carry scenarios, a first check and a stage and gate, the tasks with none of them (`untraced`), and what is `missing` (a task with only some of the three or naming a scenario the plan lacks, a scenario naming no requirement of the plan or not in `Given … when … then …` form, a check without a name or with a placeholder such as TBD, a landed task without where its check failed and passed, a task not yet landed that records where its check passed, a stage without `current|next stage; gate:`, a trace column named twice, a scenario ID written twice). A cell outside the plan subset is reported once, among the plan's problems, not again as missing. It is reported only: `ready` and the exit code do not depend on it. `tests/test_plan_sections.py` (`TraceReport`) covers each case; `evals/plan_check_mutations.py` gains 25 mutations of the new reader, and all 125 are caught. Only what the guide asks is reported: a scenario's values may be words, any one-word name names a check, and a task not yet landed may record where its check failed.
- The plan-section guide (`references/page-status.md`) asks every task added or changed to trace to its work (T-68): a scenario table (`S-n`, the requirement it illustrates, one `Given … when … then …` case with real values) and three task columns: Scenarios, First check (the check by name, and once in source `` `name`: failed at <revision>, passed at <revision> ``) and Stage and gate (`current stage` or `next stage`, then `; gate:` and what must pass before merge). Rows written before a plan used the form may lack it until they change. A sample plan shows all of it, and `SKILL.md` names it in one sentence. At that step `check` did not read these columns, so existing plans passed unchanged (T-69, above, reports them); `tests/test_plan_sections.py` reads the sample and checks that it passes `check`, that every scenario carries values, and that every task names scenarios of the plan, its first check by name, a stage and a gate, with fail and pass revisions once in source. Rendered by GitHub, the sample is three tables and a Mermaid diagram that break no rule.
- The plan check's mutation list and its random comparison with GitHub's rendering are in the repository (T-66). `python -B evals/plan_check_mutations.py` applies each of the 100 mutations that ended the review of #97 to a copy of the checkout and fails if the plan tests miss one or one no longer applies; it runs none when the plan tests already fail on the copy without a mutation. All 100 are caught. `python -B evals/plan_render_comparison.py` renders 1,500 random plans (seed 1213) through GitHub and fails on any plan the check reads differently, or when its counts differ from `evals/plan-render-comparison.json` (422 read and the same, 0 different, 1,078 reported outside the subset). It reads the API's hourly limit first and skips with the reason when `gh` cannot reach GitHub or too few calls remain; when GitHub stops answering during the run it stops at once, says how many plans it compared and does not compare with the record, and it retries only answers that say "rate limit". A new test in `tests/test_plan_sections.py` gives a folder Windows' junction attribute on any system, so the mutation that drops the junction check is caught on Linux and macOS too. `tests/test_plan_check_tools.py` fails when a mutation no longer applies or the generator makes different plans. The `plan-sections` route gains the aliases mutation, mutations, rendering comparison, 计划检查的变异 and 渲染对照; no recorded answer moves.
- A question that writes "pre-push" with a hyphen now reaches the `wiki-helper` route through its alias `prepush`: in `rank`, ASCII letters or digits joined by a hyphen also read as one word, for whole ASCII aliases only, so no word "pre" or "push" is added to any route. The route also gains the aliases 推送前 and "before pushing". "where is the pre-push command that CI runs", the question the 0.2.42 test rounds asked, tied `edit-gate` and `version-status` and now selects `wiki-helper`, as do "what do I run before pushing" and 推送前要跑哪个命令 (`tests/test_prepush.py`). None of the 104 recorded answers in `evals/question-answers.json` moves. T-72 in the plan.
- 0.2.42 is released: `beta` and `stable` carry it, and the GitHub Release `v0.2.42` holds its package and receipt. It reached the three working machines through `beta` and passed three test rounds there before `stable`; the record is in `docs/wiki/plan-history/release-and-hosts.md`. The plan adds T-72: a question about the pre-push command finds no owning route.
## 0.2.42 — beta

- Prepared for the beta; written to `beta` only after the release read-back is checked. The user decided on 2026-12-13 that a beta is tested in three rounds on the three working machines before `stable` is asked for. The entries below cover every change since 0.2.41.
- `evals/question-answers.json` records the answer to every question in the three question sets, naming the tied routes. `tests/test_question_ranking.py` fails when an answer moves and the file was not recorded again, so a ranking or alias change shows each question it moves in the diff. On the manifest from the first commit of #105 the test names h16, g26 and g42; review had found two of them. The ninth three-step retrospective is in `docs/wiki/plan-history/reviews-and-retrospectives.md`.
- The plan adds R-21: every task in a project's plan can be traced to a requirement with WHEN…THEN acceptance, a scenario, the check written first with evidence that it failed before it passed, and the stage it joins with the gate before merge; `check` will only report what is missing. Tasks T-68 to T-71 cover the plan-section form, the report, reading stage plans in a project's own wiki, and a replay of three requirements that went off plan in a downstream project. The record is in `docs/wiki/plan-history/adoption-and-trials.md`.
- A question that names `prepush` or says 推送前检查 reaches the `wiki-helper` route, which gains those two aliases. "pre-push" written as two words still reaches `edit-gate`, whose title says "pre-edit": an alias with the word "pre" or "push" would also have pulled an unrelated question about push notifications and tied an edit-gate question.
- A manifest may set `"route_index": "live"` (the default stays `committed`). `build` then writes only `docs/wiki/route-index.md`, a view of the manifest that names each source by file and symbol or needle and never by line, and removes a left-over `route-index.json`. `find`, `context` and `query` compute positions from the current sources on every call and no longer refuse for an old index. `check` fails without writing while the view is missing, differs from the manifest or has a `route-index.json` beside it (`view_problems`). A changed cited source is found by `check --base-root` and by review receipts; in this mode `build` lists no carried-over rules. This repository uses the live mode; the fixture project keeps the committed index. Replaying the 47 merges between lines of work in this repository's history (`evals/index_merge_trial.py`), the committed index conflicted in 17 and the view in 1, where `routes.json` also conflicted; each of the 45 clean view merges that could be checked equals the view built from the merged manifest.
- `scripts/prepush.py` runs, in one command, what CI's check job runs: `build` (failing when that changed a committed file), `check --reviews`, the comparison with `origin/main` (listing routes it could not compare), the fixture project's `check` and `evaluate`, and both test suites. CI's check job now calls this script with the pull request's base revision, or for a push with the commit the push replaced, so a push is compared too. The working tree is compared even when HEAD is the base, and routes the base does not have are listed as not compared, also in the saved report and the pull request summary. In CI a base revision that cannot be fetched fails the job instead of skipping the comparison. It records no review receipt.
- A full question now reaches the route that owns it more often. In `rank`, a question word also meets a route word without one English ending ("builds" meets "build"; route words are taken as written), a word that few routes name counts up to twice as much as one that every route names, and common words count for nothing. A leader without a whole alias match must be ahead by more than half a point; otherwise the routes tie and `find` and `context` select none. When a whole alias matched the leader, only equal scores tie, as before; ranked routes carry `match_alias` to say which. On 42 questions written by another agent after the change was final, 27 of the 38 that have an owner now reach it instead of 25, 3 of the 4 unrelated ones still get no route, and 3 pick a wrong route, as before (`evals/question_ranking_trial.py`, `evals/full-questions*.json`). Two aliases were added to this repository's routes. T-67 in the plan.
- 0.2.41 is the first release: `beta` and `stable` carry it, and the GitHub Release `v0.2.41` holds its package and receipt. The READMEs now show how to install from a channel. The plan records the writes, the clean-host acceptance and what was not covered (T-5), and a ranking defect found during acceptance (T-67). The three working machines now follow `beta` (D-6, T-65).

## 0.2.41 — first beta

- Prepared for the first beta; published only after the owner confirms the release read-back. 0.2.40 was a candidate that reached no tag, release or channel ref, so the entries below cover every change since 0.2.39.
- The plan records the user's decisions of 2026-12-12: T-5 releases the first beta as 0.2.41 after the eighth retrospective, with the read-back commit, CI, package receipt and expected refs shown to the user before any channel write; T-19 keeps the native Wiki as the authority with the manifest following it until T-25 and T-20 report; T-43 opens evidence-derived task state as a report only, with no spec-driven commands and D-8 kept; T-53 measures recall for Python only; T-55 records a rename as the same relation as R-18's generations; T-56 nominates demotion after 3 release cycles without queries (6 weeks without a release rhythm); T-57 starts with Claude; T-58 turns a hint into a warning after two release cycles, at least 20 hints and under 20% false positives; T-61 reads session records with telemetry off, so its host telemetry experiment is dropped. The release handoff page now leads with the current steps: step 1 records that the layer-by-layer merge was abandoned, step 2 approves 0.2.41 from the read-back `main` commit with the user confirming before any write, and the old candidate evidence from steps 2 and 5 moves to a section marked as history.
- The eighth three-step retrospective is in `docs/wiki/plan-history/reviews-and-retrospectives.md`. Two tests come from it: `tests/test_tracked_text.py` fails when a tracked text file holds merge conflict markers, unless they sit between `conflict-example` and `/conflict-example` comment lines (it reads no file format, and skips with a note when Git is unavailable), and `ThisRepositoryPlan` in `tests/test_plan_sections.py` fails when the plan's milestone graph leaves out a task dependency or draws one the task table does not name; it reads the task table with the plan check's own reader and stops on a graph line it does not know. Both fail on `146e89e`, the commit a reviewer caught by hand. The engineering entry gains "Before the first review", on code that reads another tool's format. The plan adds T-66 and names T-28 as next.
- `docs/wiki/sdd-roadmap.md` is now a short spec-driven plan between plan markers, which `check` reads: principles, requirements R-1 to R-20 with acceptance, design with a component diagram, a change sequence and decisions, tasks T-1 to T-65 with a milestone graph, open decisions and an index of records. T-1 to T-25 keep the numbers of the former open items. The stage records moved to `docs/wiki/plan-history/` with headings and anchors kept; the only changes are rewritten links, account details of reviewer availability replaced with "unavailable", and a new record of the plan check's reviews.
- Plan sections follow the spec-driven shape: requirement rows (`R-n`) with acceptance criteria, design with at least one diagram, and task rows (`T-n`) that each name a requirement, with a state and, once deployed or verified, evidence ([page status, plans and retirement](project-wiki/references/page-status.md#plan-section-requirements-design-and-tasks-on-the-owning-page)). A plan between `<!-- pws:plan -->` and `<!-- /pws:plan -->` on a page a route cites is read by `check`, which reports `plan_sections` and is not ready while a marked plan lacks one of these. A heading named Plan, Roadmap, 计划, 规划 or 路线图 whose section has no marker is listed under `unmarked` and does not fail. Inside the markers the check reads a small subset of GitHub Markdown and reports any other form with its page line: blocks separated by blank lines; tables whose rows start and end with a pipe and hold the same number of cells; cells of plain text, code spans and inline links; flat lists; Mermaid blocks; and a picture on a line of its own, whose file must be in the repository. A task's requirements are read from its Requirements column. `tests/data/plan_github_renderings.json` records GitHub's rendering of 145 sample pages; on the blocks inside the subset the check reads the same tables GitHub shows. `tests/data/plan_github_verdicts.json` records 4,367 random plans whose rendering breaks a rule, all of which the check fails. The milestone graph is now part of every plan.
- `evals/entry_style_trial.py` takes `--questions FILE`, a JSON list kept outside this repository for a private project. A question there may list `groups`, the places an answer must name, each in several accepted spellings; `recall` is the share named and the answer is correct when all are. `other_shell` counts shell commands that are not the wiki helper; a shell command counts as wiki use only when it runs the helper with Python, directly or through a variable holding its path, and a run is finished when its transcript holds a result event anywhere. Rescoring the second round with these rules lowered three wiki-use counts. On a copy of a large TypeScript project with a derived manifest, eight "what must change" questions, 96 sessions: with a five-line `AGENTS.md` Haiku made 4.6 lookups instead of 10.2 and spent 21% fewer tokens, Sonnet 10% fewer, with recall 0.96 against 1.00 and 0.97; see [大项目上的入口实测](docs/wiki/plan-history/adoption-and-trials.md#大项目上的入口实测).
- `evals/entry_style_trial.py` takes `--set second` (ten questions whose answers are notice paths, rules, owning routes or tests), `--repeat N` (one transcript per run, `ARM__TASK__rK.jsonl`), `--arms` and, on `score`, `--set`; a run whose transcript already holds a result is not started again, a transcript from before repeats is read as run 1, and `score` adds correct runs per question and leaves an unfinished run out of the scores, naming it. Its planning and scoring are tested. Second round, 120 sessions on this repository: no wrong answer on either arm or model; with `AGENTS.md` Sonnet asked the wiki in 30 of 30 runs while reads went from 2.6 to 2.3 and reported cost rose by a tenth, and Haiku asked it in 17 of 30 while reads went from 4.9 to 3.3; see [入口方式的重测](docs/wiki/plan-history/adoption-and-trials.md#入口方式的重测).
- A `left_out` entry may name any file. In `adopt`, a citation that names only such a file is counted under `citations-bound.left_out` and in the summary instead of being listed, and `adopt --write` neither derives nor follows a whole-file source for it; a name that is not found there stays listed. An entry is unused only when it leaves no code out of `code-covered` and hides no citation, and the reason says which (`matches no file` replaces `matches no code file`). A citation whose name is not found is no longer listed when a route holds its file as a test, as it already was not when a route holds it as a source. This repository routes its own remaining files: new routes `term-bindings`, `skill-entry` and `evaluation-trials`; the thirteen tests no route listed now belong to one (ten to existing routes, three to the new ones); `scripts/pws-sync` and four data files are sources of existing routes; three `left_out` entries; see [本仓库自己的覆盖](docs/wiki/plan-history/adoption-and-trials.md#本仓库自己的覆盖).
- `adopt` binds a citation whose line names only a file: the citation is `whole_file`, and the route derived from its page gets a `whole_file` source after the declarations the page binds, within 150 sources; whole files without room are counted per page under `whole_file_omitted`. Following a page adds a whole file only when the route names that file in no way. A name that is not found never becomes the whole file. `page_counts.whole_file` and `draft.whole_file_sources` count them; `citations-bound` lists a path-only citation as `path_only_not_routed` until a route holds the file. A bare file name such as `settings.json` counts as a path when it resolves to exactly one file, and a followed route gets whole files only while it stays within 150 sources and does not already name the file as a source or a test. On copies of a large TypeScript project at one history point, 319 of the 952 path-only files that no route held got a route and an owner from `context --file`; the other 633 appear only on two index pages. Two of the 40 preceding merges would have made the index stale only because of the new sources.
- A route source may name a whole file: `"whole_file": true` with neither `symbol` nor `needle`. It has no line (`"line": null`; text prints `path (whole file)`), and its file must be readable UTF-8; a Python file need not parse. The index, the base comparison and review receipts treat it as the whole file, whitespace inside included. Any value but literal `true`, or a `symbol` or `needle` key beside it, is refused; a source with no selector and no flag is still refused. A reuse rule and a diagram call edge cannot name one, schema 1 refuses it, and `audit` counts such sources per route as `whole_file_locations`. Older helpers reject a manifest that uses one.
- `check --base-root` adds `unrouted_additions`: the code files a change added that no route names as a source or a test and no `left_out` entry names, up to ten with the total. A notice; `ready` and the exit code do not change. Test files are not listed, and a file that only moved is not new. On the last 20 merges of a Python project 16 listed nothing and the most was 20 files; on 40 merges of a large TypeScript project 27 listed nothing and the most was 5.
- `adopt --write --follow-pages` adds, to each route adopt derived that nobody has reviewed, a source for every declaration its page has come to cite. It removes nothing and changes no other field; a route that does not resolve with the additions is named under `not_followed` and left as it was while the others are written. The survey resolves the same candidates and reports under `follow` what a write adds when it succeeds (a write is still refused as a whole when a new draft route is rejected or scores below the manifest floor), and lists under `no_longer_bound` the derived sources their page no longer binds (the citation was removed, or the declaration it named changed). A boundary with words added counts as taken over. A cited path is recorded and compared in one spelling (`src/./a.py` is `src/a.py`). Without the option `adopt --write` still never alters an existing route. Replayed on two steps of a real project's history: 129 of 131 and 65 of 77 lagging routes were followed, adding 582 and 274 sources; the 2 and 12 others were named.
- The manifest can record code that is kept out of the wiki on purpose: root `left_out`, a list of `{"path", "reason"}` where a path is a file or a directory ending in `/`. `adopt` subtracts those files from `code-covered` unless a page or a route refers to them, and lists an entry that leaves nothing out. A malformed entry makes the manifest invalid. On a copy of a real project three directory entries took `code-covered` from 1,965 to 441 uncovered files of 3,855.
- When no route name matches a question, `find`, `query` and `context` now list up to three routes that share words with it, marked unverified, with the shared words and where they were found. They are read from the manifest alone and are places to look, not answers: `find` stays not determinable. On ten business questions against a real project's 213 routes, none of which matched before, a page that covers the topic was among the three candidates for five.
- In one `find`, `query` or `context` call, resolving routes now resolves a cited path once, scans a page for its anchors once and reads a source file once, however many routes cite them. A file is taken as it was when the call first read it; nothing is kept between calls or shared between threads. Diagram checks, review checks and reuse rules still read and scan on their own. On a manifest of 213 routes `find` went from 2.8 to 0.7 seconds and `context --file` from 2.6 to 0.7. `query --brief` answers with each route, its sections and the file and line of each source, keeping reuse lines and leaving out the route's rules, contract and checks; on four questions that matched, the answer was about a seventh of the full one.
- Fixes to `reuse_notices` from independent review by a second model after it was merged. Only regular files are read, so a named pipe with a source suffix can no longer hang `check`. A line that only looks like a declaration is no longer reported: a Python file with a candidate is parsed, and in JavaScript and TypeScript comments, strings and template text are blanked first. Because a slash that divides cannot be told from one that opens a regular expression without parsing, a script is read both ways, the comparison with the base tree is made under each reading on its own, and a notice is given when either gives it; a reading that cannot close a file reads it as it is, and JSX text is not recognised. An indented export and a first line behind a byte order mark are no longer missed. Each base file that stopped declaring a name accounts for one move only, a file with the same content first, so a copy added next to a move is the one named. Rules are looked up by pairs of words, so a word shared by many rule names no longer makes every declaration compare against all of them. The contract states what is read and what JSX text can hide.

- `check --base-root` adds `reuse_notices` when the manifest has a reuse rule: declarations added since the base tree whose name shares two words, one of them not generic, with the implementation a reuse rule names, in a file that does not use that implementation. Up to ten are listed with the total; it never changes `ready` or the exit code, and a moved declaration is not reported. Observed cause: a reuse rule helps only an agent that asks before adding; a change that adds a copy anyway was reported by nothing. On seven historical commits that wrote a second implementation it names the duplicate in two (those whose name was modelled on the original) and gives no notice on 200 other commits with one rule per case; with about a thousand rules it gave 71 notices on 12 of 200 commits, which were not checked one by one. Limits: names only, so a copy under an unrelated name is missed; the thresholds were chosen on the same seven commits; a file that mentions the original, even in a comment, gets no notice; noise grows with the number of reuse rules; every non-test source file of the current tree is read, and those of the base tree too when there is something to report. [Field contract](project-wiki/references/route-contract.md#a-notice-when-a-change-adds-something-alike).

- Reuse rules. A rule with `"reuse": true` names the one implementation of its route's capability; `query` lists up to three matching reuse rules first as `REUSE path:line Name — statement`, reviewed before derived, matched by shared words separately from route ranking; `context --file` labels them `REUSE RULE`. `adopt` gains a `single-sources` checklist item that lists the project's own statements naming the one implementation to use and the shared names with no route, and `--write --single-sources --accept NAME` records accepted ones as derived reuse rules. Observed cause: replaying seven real commits in which an agent wrote a second implementation of something that existed, agents re-implemented whenever nothing marked the original as the one to use, even after opening its file; one reuse rule plus a cue to query before adding turned 5 of 6 sessions into reuse, and on the clearest case both sessions that saw it as a `REUSE` line reused it. Limits: matching is by shared words; imported in bulk (about a thousand statements on that project) the right rule ranked ninth or not at all, so candidates are accepted by name; an implementation used on one page and never written down is found by nothing. [Field contract](project-wiki/references/route-contract.md#reuse-rules).

- `wiki.py adopt` surveys an existing wiki in its own shape and lists what the manifest form still lacks, each item with its next step. It needs no manifest. It binds what the pages already cite (`path » name`, `path::name`, or a path with a declaration named on the same line, bound only when the declaration is found exactly once), derives one candidate route per page, and with `--file PATH` limits the answer to the pages that cite a file and offers a skeleton route from the file's public declarations when no page mentions it. `--write` creates `docs/wiki/routes.json` or adds routes for pages and files that had none, and never changes an existing route. The missing-manifest answer of the other commands now names `adopt`. Observed cause: a project whose wiki predates the manifest got `helper_manifest_missing` and guidance not to create one, so none of the helper's navigation or checks reached it, and a project whose wiki barely cites code had no way to add the one route a task needs. On a copy of a large TypeScript project with 248 pages, the first version listed 2,835 cited paths as missing; after checking the filesystem for dot-directories, resolving shortened paths and leaving out paths into directories the project does not have, it lists 123, and keeps 2,574 paths into directories the project does not have in a separate lower-confidence list. Limits: a derived route has no rule and no review date; a citation that gives only a path is not bound; a needle is a line, so a rewritten declaring line stops resolving instead of being reported as changed; the manifest is reported, not rewritten, when a routed page changes later; no reading-cost saving has been measured. [Field contract](project-wiki/references/route-contract.md#routes-derived-by-adopt).

- `context --file PATH --history [N]` lists the last N changes (default 3, at most 10) to each requested file from Git history, with the pull request number and title where the commit carries them: GitHub merge commits, squash subjects ending in `(#N)`, or plain commits. Observed cause: from a file an agent is about to change, the helper gave the owning page and rules and nothing about which recent change touched the file or why. Read at query time with fixed read-only Git queries; nothing is stored, and without the flag `context` starts no process. First-parent by default, `--all-commits` for individual commits. Reverts are marked. Author-written titles and descriptions are labelled as unverified, stripped of control characters and capped. History is given for the first eight files of a request. A project without this helper's manifest gets the same data as `file_history` in its JSON answer. Limits: needs Git 2.45 or newer; a commit says what its author wrote, which can be thin or wrong; with `--all-commits` Git leaves out merges, so the pull request number shows only where a commit subject carries it.

- Milestone dependency graph guidance: say in the legend that a dotted arrow runs from the side that changes to the side that is rechecked and that arrows do not apply in reverse, name the subject in every label, give the reader the walk beside the graph, date each row, and try the graph on a fresh reader with one stated change. Observed cause: on this repository's own roadmap graph, readers given "M3's host entry changed" matched those words to the label on the dotted arrow from M1 into M3 and read it backwards in 4 of 5 runs; with the subject in the label and the direction in the legend, 15 of 15 were right. A reading note that followed only the arrows leaving the blocked row made two readers miss a recheck that parallel work points back into the waiting chain. Limit: one graph, language-model readers only, and one of them still misses solid dependencies on some runs; the guidance says so. [Reader trial](evals/reports/milestone-graph-reader-trial-20261209.md).

- A declared diagram can record a review receipt. A diagram with `source_ids` opts in with `"review": {}`; `wiki.py review ROUTE --diagram "page.md#anchor" --revision FULL_COMMIT` records the Mermaid blocks of its section and each cited source as they are in that commit, verified against Git like a rule receipt. `check --reviews` reports `diagram_reviews` and fails while one needs review, and `check --base-root` no longer lists a diagram whose receipt is current. Observed cause: when a cited function changed and the drawing still held, the only acknowledgement was an edit to the diagram's section, which invites an edit made only to pass the check. Prose around the drawing is not fingerprinted, so a wording fix keeps the receipt. `status`, `find` and `context` show a diagram receipt that needs review and stay open. `review` refuses a diagram without `source_ids` or with an unresolved `calls` edge. Limit: the receipt records that the command was run on that content, not that the drawing is correct. [Field contract](project-wiki/references/route-contract.md#review-receipt-on-a-diagram).

- `check --base-root <dir>` compares the current tree with a checkout of the base revision and fails on a rule or declared diagram whose own text is unchanged while a source it cites changed: Python symbols by their parsed definition (comments and formatting do not count), needles in Python files by their line, other needles by the whole file. Observed cause: a pull request commits the changed source together with the rebuilt index, so plain `check` is green and the stale-time notice has already disappeared; an independent audit also found a sequence diagram was not named when a cited function changed behavior with the call still present. A revised statement, a current review receipt, or an edited diagram section acknowledges an entry. Opt-in by flag, no stored state, and no Git for the comparison itself; receipts keep their existing Git verification. The base tree is read source by source, so an unrelated defect there does not hide a change. On this repository against its own main, the stale-time whole-file notice named 6 rules for this change and the comparison names 4: three through one changed function and one through the edited workflow file. See [the contract](project-wiki/references/route-contract.md#comparing-against-a-base-tree).

- Name the rule statements a rebuild carries over. While the index is stale, `find`, `context` and `check` list `rules_to_review`: rules whose statement is unchanged while a source they cite changed since the recorded index. `build` returns the same list for that rebuild, and a determinable `find` says how many of the route's rules have no recorded review. Observed cause: after a cited function changed its exhaustion limit, `build` reopened navigation and `find` printed the old rule as current while only the contract test failed; no fixture or repository rule had opted into review receipts. Whole-file hash comparison between the recorded and live index; no Git, no stored state, not a review. See [the contract](project-wiki/references/route-contract.md#rule-statements-carried-over-a-changed-source).

- Optional `calls: [{from, to}]` on a declared diagram binds one drawn arrow to source: the body of the `from` symbol's definition must call the `to` symbol by name, and the built index records the call site line. A call that moves into a helper or disappears becomes an unresolved edge: `check` exits 1 and names it, while `find` and `build` stay open and show it, so one stale arrow does not close navigation for the Wiki. Static Python name match only; no import, alias or dynamic dispatch resolution, and Mermaid text is not parsed. A callee name shared by another definition in the same files is refused as ambiguous. Diagrams without `calls` are unchanged. See [the declaration](project-wiki/references/diagram-framework.md#optional-call-edge-on-a-declared-diagram). Not measured: whether readers open fewer files.


- Prepare stable and beta candidate catalogs from one verified commit. Push and
  PR CI produces read-only candidate artifacts and checksums. Offline checks
  enforce matching catalogs, explicit beta approval before stable promotion,
  and immutable version identity. The read-only promotion planner uses both
  pinned catalog histories to find past version collisions and validate the
  exact beta approval for stable.
  [Operations and evidence](docs/wiki/release-channel-plan.md).

- Add an optional saved capture summary to the offline observer. It keeps every declared owner and labels the CLI's recorded freshness for detached review.
- Let the offline report include one explicitly selected review target from the capture's existing revision observations. Its label and resolved SHA travel with the HTML.

- Move the saved capture's revision and freshness to the top of the bounded summary so maintainers can assess the owner list and its currentness together.

- Add opt-in rule/section evidence review receipts that survive rebuilds, with current and immutable locators and an explicit `check --reviews` gate. See [pilot evidence](evals/reports/2026-11-22-section-review.md) and [the field contract](project-wiki/references/route-contract.md#opt-in-section-evidence-review).

- Producer/consumer views: trace who uses operational artifacts such as backups, snapshots and exports. Verify success at each consumer layer, including application-role access and representative reads. Give runbook steps stable consumer IDs with repo-relative path and anchor evidence. A restore drill can report all rows present while the application role still lacks access. Surfacing these endpoints in native change impact remains a proposed pilot.

- Optional `.project-wiki/terms.json` binds a glossary term to its implementation symbol, the surfaces that display it (JSON key path, object-literal key path in code dictionaries, or a unique line anchor; per-locale forms) and its owning wiki section. `prepare --files` lists file owners first, followed by bound terms and their other surfaces; `wiki.py terms` looks a term up by name or by file/key, `--check` reports structural drift (surface text no longer carries the declared form, missing symbol, file or Wiki owner anchor), and `--rename` previews everything that must change together. Observed cause (pilot project, 2026-11-29, #16): a plain-language copy pass needed to know which dictionary keys carried governed terms; file-first preparation listed a dozen owner pages but no terms, glossary bindings existed only as prose, and one sign-in feature had drifted to three names across 15 strings unnoticed. Read-only and optional: no declaration ⇒ unchanged output; malformed ⇒ fail closed. Structural only; not a forbidden-word scanner or a semantic proof. Not measured: whether workers consult it before renaming.

- Add [page status, plans and retirement](project-wiki/references/page-status.md): a derived per-page status line (completion, debt recovery, plan and retirement counts from the page's own records, never a typed score; "not assessed" is valid), a plan section kept on the owning page, and a retirement ledger for old implementations with checkable exit conditions. Plan rows name the retirement rows they release; the task entrance surfaces both before an edit. Removal remains an ordinary reviewed change.

- `workflow.py prepare` and `capture` may omit `--native-argv` when the checkout commits a reviewed `.project-wiki/native-router.json` (`argv`, `runtime_inputs`, optional `note`). Observed cause (pilot project, 2026-11-29): its instructions mandate the native router, and assembling the JSON prefix, runtime inputs, opt-in and output by hand cost more than running the native command, so a worker used that instead; the native output listed a file's three owner pages about 70 lines down, under other cards, while `prepare` put them on line 3. The declaration grants nothing: `--allow-native-execution` is still required, explicit `--native-argv` wins, the declaration is recorded as a runtime input (editing it makes saved captures stale), and unknown keys, empty lists or paths outside the checkout are refused. Capture schema unchanged. Not measured: whether workers now choose `prepare` on their own.

- `wiki.py audit --changed-file` now also suggests Wiki sections whose undeclared Mermaid names a changed file (literal path or file name, bounded, read-only), so drawings kept directly in native or legacy pages are reachable from a change review instead of answering only "no declared diagram". New field `diagram_review.undeclared_pages_skipped`; such rows have `route_id: null`. Declared `source_ids` stay the precise form; suggestions remain pending and unenforced.

- Add a read-only `wiki.py context` entry for tasks and proposed files, with current owner pages, declared rules, source hashes and lossless continuation. The local observation report consumes only explicit aggregate inputs and existing fixture evaluation counts, and distinguishes a rule awaiting review from an incorrect answer or a host approval pause. [Evidence](evals/reports/project-context-20261129.md)

- Feature completeness: reachability is a chain of gates. Name the page guard, the interface authorization and any people/session/seat limit on an actor's path, give each an outcome, and search every layer when an actor class is added later. Engineering depth: record whether an identity or role field is asserted by the sender or attested by the transport, name the enforcement point and the protected asset, follow the unprotected path, and state whether multi-writer state depends on cross-sender arrival order. Documentation only. See [one real task](evals/reports/trust-and-admission-20261127.md).

- Add a terminal CLI v0 to `wiki.py` without changing existing commands: `find` returns the authoritative owner route, sections and hashed source evidence only behind four gates (manifest, ready audit, non-stale committed index, one leading resolvable candidate) and otherwise fails closed with `no_wiki|invalid_wiki|stale_index|unknown|ambiguous|unresolved_source`; `status` exposes that gate; `eval` separates deterministic fixture reachability from witnessed cold discovery, eligible use, paired time savings and stale/no-wiki negative controls, which remain `not measured` unless an explicit local JSONL ledger of synthetic/public trials is supplied and validates whole (any missing, duplicate, mismatched or unexpected record/field rejects it with a line number). No telemetry, hooks, capture, server or network. See [synthetic evidence](evals/reports/terminal-cli-v0-20261122.md).

- Add a default-off, exact-main post-matrix release gate and offline `pws-sync --check`, reusing the canonical builder and doctor. No bootstrap, backfill, installation or automatic update. See [evidence and limits](evals/reports/release-sync-20261121.md).

- Separate design records to preserve (requirements, architecture, contracts, accepted decisions, canonical diagrams/design assets) from development resources (task plans, captures, drafts, prototypes, runs, handoffs, agent logs) inside the existing File placement owner: separate homes and retention, no task scratch as design authority, promotion only by distillation at closeout. Retention also protects uncited audit, recovery and held evidence; lifecycle guidance grants no deletion authority. See [synthetic evidence](evals/reports/design-development-separation-20261121.md).

- Public-repository hygiene sweep: withhold private pilot/consumer names, machine checkout paths, private revisions and a host session id from four evaluation reports (recorded results unchanged). The repository history was also rewritten and republished on 2026-11-21 so earlier commits no longer carry these identifiers; pre-reset commit and PR links no longer resolve. Document which consumer `.project-wiki/` files are shared policy and which are per-worker state to keep out of commits. No `.gitignore` change: the helpers write only caller-chosen paths.

- `wiki.py` and `workflow.py` exit 2 with the interpreter path, its version and a rerun hint on Python older than 3.10, instead of failing mid-command (for example `build` raised `write_text() got an unexpected keyword argument 'newline'` on macOS's Xcode Python 3.9). SKILL.md commands use `python3` and point out the macOS 3.9 default. CI adds macOS, and a lifecycle test no longer trips macOS's 1024-byte path limit.

- Route new/generated and local-only file questions to a project-owned Maintenance placement table, retaining Git rule authority, approved storage and ordinary-edit proportionality. See [synthetic Git and cold navigation evidence](evals/reports/file-placement-20261121.md).

- Connect incident observations to native technical contracts, producer/consumer sources and focused checks through existing owners; distinguish receipts, diagnostics and audit trails, and preserve unknown runtime/coverage. Add a routine-task skip cue without waiving project gates or triggered hygiene. See [synthetic and navigation evidence](evals/reports/log-contract-debugging-20261120.md).

- Clarify native Wiki task entrances, owner sections and direct cross-links, with a public-checkout fallback boundary for optional local conveniences. See [bounded route review](evals/reports/native-section-placement-20261121.md).

- Add destination visibility and publication-audience review to the existing hygiene checkpoints and Wiki boundary, including public/private AGENTS/PROJECT/PRODUCT scaffold templates; public/private/internal/unknown use verified metadata, with no relaxation for secrets or raw private data. See [synthetic evidence](evals/reports/repository-visibility-20261120.md).

- Route file creation, generated leftovers and staged review through repository hygiene: precise shared/repository-local ignore suggestions (linked worktrees share local excludes), ancestor-aware negation, canonical/private Wiki boundaries and independent retention protection. Add synthetic Git semantics and native-route tests; no automatic rules, staging, cleanup or hooks. See [evidence](evals/reports/repository-hygiene-20261120.md).

- Add a bounded, read-only apparent-size inventory helper and route project storage inventory, development closeout, pause and restart through a discoverable Maintenance entry. Return durable lessons, bounded evidence and open work to existing owners; distinguish resource inventory from cleanup authority. No new gate, schema or migration.

- Define project/section/page diagram authoring and native return dispositions; add opt-in route presence checks and bounded source-ID-based review suggestions to audit. Existing manifests remain compatible; no renderer, semantic enforcement or automatic redraw.

- Keep legacy large-stamp target-membership checks unchanged when page hashing is absent or disabled; the new stamp byte budget applies only to explicit opt-in.

- Optional edit-gate page hashes invalidate a time-fresh context stamp when a selected Wiki page changes or disappears. Selection and reads are bounded and Wiki-confined; legacy stamps and host support are unchanged. Offline negative controls and recovery pass; no automatic host triggering or efficiency gain is claimed.

## 0.2.39 — saved authored current section — saved current-section view (source candidate)

- `show --view current --path PAGE` reads the one saved authored nonhistorical current section, whatever its recognized label, or reports unknown/ambiguous with outline/page/history readers. Generated, fenced and history headings are excluded; existing views, JSON and capture shape are unchanged apart from one summary Expand hint.
- [Old-source controls and limits](evals/reports/current-view-20261117.md); no release, package or installation.

## 0.2.38 — line-boundary text parts

- Prefer complete content lines within the existing byte/line budgets, retaining exact cursor reconstruction and UTF-8-safe progress for one line that cannot fit.
- [Old-source controls and bounded replay](evals/reports/line-boundary-pages-20261116.md) distinguish cosmetic line breaks, oversized records, caller clipping and guided reading.

## 0.2.37 — default capture file text

- Compact complete default capture feature/impact text as well as packet lookups, retaining native satellites and provenance without inventing task permissions. JSON/capture bytes and bounded continuation remain unchanged.
- [Old-source control and same-input replay](evals/reports/capture-record-text-20261116.md) correct the previous explicit-JSON attribution and separate output measurements from adoption.

## 0.2.36 — qualified history boundaries

- Keep a same-level labelled history continuation inside an already explicit archive, so it cannot return obsolete claims to current body. Preserve standalone product subtitles, fenced code, original state-snapshot ownership, source Markdown and older snapshots.
- [Actual-source replay and guided-use limits](evals/reports/qualified-history-20261116.md) retain the first turn-limit failure, skipped file impacts and host output truncation separately from the parser fix.
- Exact PR/main matrices, a quiet Linux static installation and partial fresh guided use are recorded in the [installed/use follow-up](evals/reports/installed-036-observation-20261116.md); there is still no automatic updater or independent adoption claim.

## 0.2.35 — narrow saved-packet text (source candidate)

- Project complete feature/file context before the repeated task envelope, retaining access/currentness and captured peer identities. Exact existing readers expose the envelope and unchanged complete JSON. No new flags or gates.
- [Same-capture replay](evals/reports/narrow-packet-text-20261116.md) reduces four real lookups from six/seven parts to three. Cross-platform CI, installation and natural adoption remain separate.

## 0.2.34 — compact saved section inventory

- Put saved heading/status rows before repeated absolute open commands in text section outlines. The exact commands remain in bounded continuation; JSON, selectors and current/history boundaries are unchanged.
- Add a long-path first-viewport regression; platform/main adoption and installation remain separately verified.

## 0.2.33 (source candidate, 2026-11-13)

- Known-file preparation renders the selected files and every declared owner before broad query candidates. Query-only reading starts with matched cards. Candidate counts remain early; the complete inventory and exact continuation remain unchanged.
- Two first-viewport regressions reproduce owner/card starvation under a large candidate list. Replaying a real saved MCP task uses the same capture and summary data: old first view hides the file owner, new first view includes it, with two complete parts in both. This does not show token savings or natural cross-agent adoption.

## 0.2.32 (2026-11-11)

- CLI byte budgets reserve Windows text stdout CRLF expansion. A real Windows3.13 raw-byte probe observed4013 bytes despite3998 normalized bytes; the continuation regression now measures raw subprocess bytes instead of normalizing away line endings.

- PR58's first platform run failed on a longer Python3.13 runner path: repeating
  the continuation consumed a700-byte programmatic caller's entire budget.
  CLI readers explicitly opt into the early duplicate; programmatic defaults
  retain their original footer-only output and small-budget behavior. The
  deterministic long-path control is old-red/new-green, with no relaxed budget
  or removed continuation assertions. The failed run remains part of the evidence.

- CLI text parts (prepare, show, show-state, locator, section outline) are bounded to
  4000 UTF-8 bytes / 40 stdout lines and print the exact continuation on line 2
  (`NEXT PART:`) as well as at the end. A real continuation piped
  `prepare --files` into `head -45` and got `DISPLAY 0:4792 OF 6098 — PARTIAL` with no
  continuation or completion line. Programmatic defaults stay 6000/60; JSON stays complete.
  A caller clipping to fewer lines can still lose the command.

- `prepare` accepts a query without `--files`. Real guided tasks loaded the skill,
  ran the raw native query (the entry told them to) and cut its stdout with
  `head`/`tail -c`, then reran it with `--files`. The query-only request now runs the
  reviewed native command once through the existing capture checks, saves cards and
  omissions, prints them in bounded parts with an exact continuation, reuses an
  identical current request without native execution and keeps stale artifacts.
  Its index says file owners are unknown, not none. Selected feature cards are
  listed in every capture summary. A guided real task used query prepare and a file prepare plus one complete continuation; two earlier attempted edits were hook-rejected, so natural file-first use remains unproven. Linux global installation later advanced to0.2.32 after PR/main matrix CI; existing sessions are not force-refreshed.

## 0.2.31 observed-use update (2026-11-09)

The later real pilot Wiki-close requested all five saved index fragments, filtered continuation metadata, and used
preview/paged show-state/apply for seven Current sections across twelve existing
pages. A separate independent audit exercised the reader-only fallback but used
explicit task paths. Raw host overflow and partial body reading remain; these
guided observations do not establish natural adoption or efficiency. Payload,
version and installation are unchanged. [Measured scope](evals/reports/large-routing-delivery-20261109.md),
[current per-version status](docs/wiki/status.md#current-state).

### 0.2.31 candidate snapshot (before adoption)

SessionStart overflow now delivers routing first: when the compact index exceeds the unchanged 6 KiB budget, the hook delivers every saved file-to-owner edge, page identity, unknown per-file metadata and placement issue (`index_delivered: false`, `routing_delivered: true`) and names every other saved record by key path with the exact `--view index` reader argv. If routing itself cannot fit, it lists no file and supplies `reader.program` plus index/impact argv that continue through the existing `NEXT:` cursor. Delivered JSON is UTF-8 (measured in UTF-8 bytes) inside ASCII hook output. A real four-file review packet replayed from source: 7,418-byte index, 5,984-byte routing with all 21 edges; host delivery and agent use not yet observed.

## 0.2.30 candidate

Compact optional SessionStart routing delivery with all file-owner edges and source observations; explicitly deferred operational records and bounded host-local readers. Fixed6KiB budget, snapshot-only behavior and visible overflow remain. Global installation/adoption are separate.


> Reviewed: 2026-11-03 against 5056787

Version history, newest first. Current per-version status (CI, main, package,
installation, hooks, use) is one table in [docs/wiki/status.md](docs/wiki/status.md);
evidence lives in [evals/reports/](evals/reports/README.md). The fuller per-version
plan narrative stays in [docs/PLUGIN_PLAN.md](docs/wiki/plan-history/plugin-plan.md) and the session
log in [PROJECT.md » History](docs/wiki/plan-history/session-log.md#history); entries below point to them
instead of copying them.

The version entries from 0.2.19 down to 0.2.6 were moved from README.md on 2026-11-03
(spacing normalized); the former README section "Historical source and host observations"
became these version entries. The following notes describe their own revisions and host
scopes, not the current installation state of every reader.

## 0.2.29

`show --view page|history --path PAGE --section-index` lists a saved page's headings with exact `--section` open commands, without opening the page. Fenced history-snapshot headings stay out of the current outline; duplicate/empty headings are marked instead of given failing selectors; missing outline metadata stays unknown. Bounded continuation and default outputs are unchanged. PowerShell commands now also double typographic single quotes in paths/headings (Linux unit coverage plus one actual Windows PowerShell argument round-trip).

## 0.2.28

Capture `show --view index` now opens the bounded summary instead of rejecting an option advertised by the CLI. All owner records remain reachable through exact continuations; legacy packet indexes are unchanged. [Reproduction and boundaries](evals/reports/capture-index-alias-20261107.md).

## 0.2.27

Recognize dated current-state headings through the existing common projection and state rotation. Keep their dates visible as authored labels, archive replaced headings verbatim, and remove the old heading date from new state. Fenced/history/nondate headings and older saved projections retain their boundaries. Evidence and verification layers: [status](docs/wiki/status.md#current-state).

## 0.2.26

Captured page/history reads and state updates accept a saved Wiki key or its
repository-relative path, without probing new files. Both target the same saved
page; ambiguity is rejected. Missing keys now differ from captures without page
views. [Actual-task failure and replay](evals/reports/captured-page-path-20261107.md).

## 0.2.25

Identical current `prepare` calls now return a small saved-context locator instead
of repeating the file/owner index. First preparation and explicit summary/JSON
reading keep complete scope; locator continuations and snapshot-only remain bounded.
See [the measured task and counterexamples](evals/reports/reuse-locator-20261107.md).

## 0.2.24

- Add `apply-state --plan` to apply the exact reviewed state proposal without
  repeating body/verification arguments or regenerating the plan. Existing
  source-byte and target checks remain; receipts expose the exact command.
- Clarify the verification-line input shape; retain the existing combined apply.

## 0.2.23

- Keep state snapshots outside following generated blocks and preserve recognized
  generated openers when replacing current sections; verify native regeneration.
- Add a bounded, read-only `show-state` view of saved state proposals and diffs,
  with resumable byte/line cursors and explicit complete JSON export.
- Retain exact original page bytes in new preview artifacts and add a reader
  command to the existing compact receipt. Older plans stay readable as proposals;
  source checks and application semantics are unchanged.

## 0.2.22

Bounded capture text continuations (bytes and lines), current exact-request prepare
reuse, and explicit source-bound authored-state replacement with retained history.
Evidence and limits: [reading-flow report](evals/reports/reading-flow-20261107.md).
Current source/host/use status remains in [status](docs/wiki/status.md#current-state).

## 0.2.21 source candidate

Selected Wiki documents now enter prepared page/history views even without native
source-owner registration. Native ownership gaps remain unchanged; missing planned
pages are explicit. Exact verification-history headings are separated from current
body content. The compact index signals explicit history independently of legacy
note counts; missing selected-page errors identify the actual snapshot gap. [Regression and native replay evidence](evals/reports/selected-wiki-context-20261107.md).

## 0.2.20 source candidate

File-first native preparation without packet ceremony; complete compact indexes
with explicit display overflow; captured page/current/history reading; existing
selected-change observations; actionable missing-format diagnostics. Native
execution opt-in, scope validation and old packet APIs retained. No host update,
new hook, gate activation or adoption claim. See [current state](docs/wiki/status.md#current-state).

## Earlier source changes under 0.2.19

Payload changes after the pinned 68f9db4 copies, with no version bump: split-owner
handoff guidance (2026-10-30); rule-based routing, invariant tables and five-layer miss
classification (2026-10-31); the optional Claude pre-edit gate
`project-wiki/scripts/edit_gate.py` with `PreToolUse` in `hooks/claude.json`
(2026-11-02, see [maintenance.md » Pre-edit gate](project-wiki/references/maintenance.md#pre-edit-gate-host-delivery-of-wiki-first));
consumer matrices and probe validation (2026-11-02); pilot-project references
neutralized in the guides (2026-11-01); wiki-usage lessons (2026-11-03): generated
blocks inside authored pages (stable row keys, authored-text change predicates,
hunk-by-hunk merges and a post-merge authored-line guard, see
[maintenance.md » Generated blocks](project-wiki/references/maintenance.md#generated-blocks-inside-authored-pages)),
pre-edit gate boundaries (shell writes, stamp writers, waiver binding, shell-hook
pitfalls), acknowledgement, keyword and stamp-freshness rules, selector exactness,
and a designed-not-implemented state for design-first pages. Session log:
[PROJECT.md » History](docs/wiki/plan-history/session-log.md#history) (2026-10-30 to 2026-11-03).

## 0.2.19

0.2.19 is a source candidate for the evolution workflow, exercised in real
product and Wiki-maintenance tasks with independent rework retained. Skill-only
copies pinned to 68f9db4 now match all 19 source files on the selected Mac Codex
and Linux Claude hosts; the new Claude invocation advertised and natively loaded
the skill. The subsequent Mac catalog also advertises it and Root read the
installed entry. Correct adoption and lower rework/context cost remain separate checks. No plugin hooks, trust or access settings changed.
See the [plan](docs/wiki/plan-history/wiki-evolution-pipeline-plan.md) and
[evaluation](evals/reports/wiki-evolution-pipeline-20261029.md).

- Session log: [PROJECT.md » History](docs/wiki/plan-history/session-log.md#history) (2026-10-29 to 2026-10-31).

## 0.2.18

0.2.18 source candidate adds a private-safe item ordinal to selected-evidence
file refusals, preserving their existing prefix and refusal policy. The ordinal
follows the current checkpoint list, not always original CLI order; see
[selected evidence](project-wiki/references/collaboration-workflow.md#selected-evidence-files)
and the [bounded evaluation](evals/reports/evidence-selection-diagnostics-20261029.md).
At its initial checkpoint, installation/publication and independent real-task
adoption remained pending. The linked evaluation and this repository's PR #40 record the later scoped
mobile adoption and cross-platform CI. That change did not alter skill instructions,
hooks or host trust settings.

- Plan: [docs/EVIDENCE_SELECTION_DIAGNOSTICS_PLAN.md](docs/wiki/plan-history/evidence-selection-diagnostics-plan.md); session log: [PROJECT.md » History](docs/wiki/plan-history/session-log.md#history) (2026-10-29).

## 0.2.17

0.2.17 candidate lets doctor read an explicitly supplied Codex `hooks/list`
snapshot alongside matching installation inventory. It reports one working
directory's plugin SessionStart enabled/trust state and lexical source association;
it never grants trust or claims execution, context delivery or use. Received paths
and commands are not opened or executed. See the
[bounded design and acceptance plan](docs/wiki/plan-history/doctor-hook-observation-plan.md).
The [bounded replay](evals/reports/supplied-hook-observations-c179-20261025.md)
separates package/source checks from a supplied real host observation.
Source, package, installed host and actual lifecycle acceptance remain separate.

Normal source/main CI and one official Windows installation of 0.2.17 are now
verified. The installed doctor consumed a fresh host listing and reported the
selected SessionStart as enabled/trusted while leaving execution/delivery/use
unverified. Hook definitions and the delivery script were unchanged; no trust
settings or running scoped worker were modified. See the
[bounded host adoption return](evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption).

- Plan: [docs/PLUGIN_PLAN.md » 0.2.17](docs/wiki/plan-history/plugin-plan.md#0217-candidate-supplied-hook-listing-observations).

## 0.2.16

0.2.16 candidate adds an explicit coordinator `capture-return` command. It derives
every actual root/peer diff file through the same collector as final reconciliation,
then invokes the reviewed native router with explicit opt-in. Unplanned files,
missing peers and selected evidence remain visible to the original gates; source
or scope drift during capture refuses the operation without automatic retry.
Review, source/main adoption, host installation and product acceptance remain separate.
See [the bounded actual-return case](evals/reports/actual-return-capture-c134-20261024.md).

- Plan: [docs/PLUGIN_PLAN.md » 0.2.16](docs/wiki/plan-history/plugin-plan.md#0216-candidate-capture-the-complete-actual-return).

## 0.2.15

0.2.15 candidate shows the existing unchanged-return predicate at read-only
task creation and delegation. A dirty baseline now receives an early advisory;
final reconciliation, permissions and snapshot-only reader limits stay intact.
Source tests and package checks are separate from installation and host delivery.

- Evidence: [read-only baseline advice, C130](evals/reports/readonly-baseline-c130-20261024.md). PLUGIN_PLAN has no 0.2.15 section.

## 0.2.14

0.2.14 makes repeated capture `--files` groups accumulate instead of
silently replacing earlier paths. The native router receives the complete
normalized selection; permissions and semantic completion remain separate.
See [the retained CLI counterexample](evals/reports/repeated-file-groups-c126-20261024.md).
Source/main CI and one official Windows installation are verified. The actual
installed CLI preserves repeated and later-empty groups; the prior installed
copy loses them. At the recorded host cutoff, the new hook is **modified** and
awaits normal user review; installation does not imply trust or automatic context
delivery. The same report separates these observations from semantic use.

- Plan: [docs/PLUGIN_PLAN.md » 0.2.14](docs/wiki/plan-history/plugin-plan.md#0214-candidate-complete-explicit-file-groups) and [» installed CLI adoption](docs/wiki/plan-history/plugin-plan.md#repeated-file-groups-source-and-installed-cli-adoption-2026-10-24).

## 0.2.13

0.2.13 candidate exposes the saved Wiki path base in every reading view. A normal
trusted host delivery exercise succeeded, but its reader initially opened native
page keys at the checkout root instead of the Wiki root. The new metadata uses
the existing captured base, retains native keys and snapshot-only limits, and
does not add a new router. See [the bounded case and scope](evals/reports/wiki-path-basis-c122-20261024.md).

- Plan: [docs/PLUGIN_PLAN.md » 0.2.13](docs/wiki/plan-history/plugin-plan.md#0213-candidate-saved-wiki-path-basis).

## 0.2.12

0.2.12 candidate adapts the optional hook package container to the observed
Codex 0.160 loader: `--with-lifecycle-hooks` emits legacy host manifests, while
plain packages stay portable. One canonical identity/skill/workflow is retained.
The version-matched upstream loader explicitly skips portable AgentPlugin hooks;
the actual installed old/new-declaration probes both returned no hooks. See
[the evidence and remaining runtime acceptance](evals/reports/runtime-hook-layout-c120-20261024.md).
Normal source/main adoption and official Windows installation are now verified.
At that 0.2.12 checkpoint, the host discovered SessionStart as **untrusted**;
automatic execution and use are still awaiting normal review and their own
evidence. See [the bounded adoption return](evals/reports/runtime-hook-layout-c120-20261024.md#normal-adoption-and-actual-discovery).

- Plan: [docs/PLUGIN_PLAN.md » 0.2.12](docs/wiki/plan-history/plugin-plan.md#0212-candidate-observed-host-compatibility-container).

## 0.2.11

0.2.11 candidate declares optional Codex hooks explicitly in the portable root
manifest, with a named source-to-package projection and legacy receipt support.
This follows an actual 0.2.10 installation whose hook list was empty; source/package
checks are not runtime discovery. See the [observation and remaining acceptance](evals/reports/portable-hook-declaration-c119-20261024.md).

- Plan: [docs/PLUGIN_PLAN.md » 0.2.11](docs/wiki/plan-history/plugin-plan.md#0211-candidate-explicit-portable-hook-declaration).

## 0.2.10

0.2.10 candidate adds an **optional** internal lifecycle-delivery package profile:
`python scripts/package_plugin.py --with-lifecycle-hooks --output <new-directory>`.
Startup/resume/compaction can deliver an explicitly selected saved task through
the existing snapshot reader. The default package stays skill-only; no trust,
installation, native execution or completion policy is changed by packaging.
See [scope and host requirements](project-wiki/references/collaboration-workflow.md#optional-lifecycle-delivery).
Source tests, package closure and actual trusted host triggering remain separate.

- Plan: [docs/PLUGIN_PLAN.md » 0.2.10](docs/wiki/plan-history/plugin-plan.md#0210-candidate-optional-saved-task-lifecycle-delivery).

## 0.2.9

0.2.9 adds explicit `show --snapshot-only` for readers forbidden to invoke
Git. It renders the saved task records without live input checks and clearly
labels currentness as unchecked; default display, dispatch and return guards stay
in place. See [permission-separated reading](project-wiki/references/collaboration-workflow.md#reading-when-the-worker-cannot-invoke-git)
and the [bounded evaluation](evals/reports/snapshot-reading-c103-20261024.md).
Source/main adoption and one official Windows update to 0.2.9 are now recorded in
the [bounded adoption return](evals/reports/snapshot-reading-c103-20261024.md#normal-adoption-and-bounded-host-observation).
Installed doctor/helper use and a delivered skill-catalog entry were observed;
hooks, trust, automatic lifecycle and business acceptance remain separate. The
active scoped Claude worker remains 0.2.4.

The following README overview paragraphs were last revised at the 0.2.9 identity
and are kept here as written:

[内部协作插件计划](docs/wiki/plan-history/plugin-plan.md)：以现有 Skill/工具为唯一内核，补可复现打包、来源自检与宿主接线，再用真实工程验证开工、委派、收尾与接管。内部插件已在一台 Codex 主机通过官方 CLI 安装并核对缓存，Linux Claude 已做临时加载与真实任务试用；桌面自动生命周期、hooks 与完整跨宿主验收仍待，未公开发布到插件目录。根 `plugin.json` 是身份源，不能单凭它声称运行已验证。0.2.9源码已正常采用，一台 Windows 宿主已更新并实际调用；目录送达、主动读取、hooks 与自动接管分别核验；[换行来源机制](evals/reports/package-newline-provenance-20261022.md)保留原始输入指纹，区分规范文本来源一致与包文件字节完整；[有限宿主采用记录](evals/reports/host-adoption-v025-20261022.md)另证历史官方 Windows CLI 安装0.2.5及实际有限使用。既有 scoped 0.2.4 工程任务不由此自动升级。

[协作工作流](project-wiki/references/collaboration-workflow.md)提供原生任务 JSON 的快照、任务包、范围受限的委派和真实 diff 收尾；全部卫星、能力缺口、未展开候选与跨仓版本保留。脚本不派 agent、不自动执行页内检查，也不把结构闭环认证成业务完成。内部插件已有限采用，宿主生命周期与项目试用按计划分别验收。

协同仓库开工时，先核项目实际支持的来源选择参数。原生命令退出成功或印记有效，仍可能读了默认旧仓库；若原生报告提供来源身份，声明 peer 后使用[所选来源核对](project-wiki/references/collaboration-workflow.md#context-capture)，在派工前比较真实 root / HEAD。[C116 使用复盘](evals/reports/native-selection-invocation-c116-20261024.md)保留一次协调者误传环境变量的失败与已有核对能力的实际拒收；这是调用方法修正，没有新增插件或修改宿主。

- Plan: [docs/PLUGIN_PLAN.md » 0.2.9](docs/wiki/plan-history/plugin-plan.md#adopted029-saved-record-reading-under-command-restrictions).

## 0.2.8

0.2.8 adds optional checkpoint hash observations for explicitly selected
historical evidence files, including private files outside Git. The original
capture/delegate/return workflow refuses a changed or dropped selection; it does
not prevent writes, continuously monitor files or certify business completion.
See [selected evidence](project-wiki/references/collaboration-workflow.md#selected-evidence-files).
Source/package/host adoption remain separate. Its later bounded 0.2.8 host receipt
is distinguished from the historical 0.2.7 exercise below.

- Plan: [docs/PLUGIN_PLAN.md » 0.2.8](docs/wiki/plan-history/plugin-plan.md#historical028-candidate-explicit-preservation-observations-for-selected-evidence).

## 0.2.7

0.2.7 adds an optional comparison between the native router's reported
checkout identities and explicitly selected task peers. The
[C91 exercise](evals/reports/native-source-consistency-c91-20261023.md) preserves
the real mismatch and first policy-retention failure, then records the actual
CLI/full-suite/package checks, normal source/main adoption and one official
Windows update to 0.2.7. A real task started using the installed helper's bytes
with strict native-source comparison. Scoped 0.2.4 workers remain pinned;
automatic host lifecycle, physical reads and semantic adoption stay separate.

- Plan: [docs/PLUGIN_PLAN.md » 0.2.7](docs/wiki/plan-history/plugin-plan.md#adopted027-native-selected-source-identity-comparison-c91).

## 0.2.6

Historical 0.2.6 source was normally adopted and one Windows host was updated through the
official CLI, with installed bytes/source and inventory/version observations
checked separately. The new doctor only reads caller-captured host evidence;
installation/enabling does not establish hook execution or agent adoption.
Running scoped workers were not upgraded. See [actual host adoption](evals/reports/codex-inventory-doctor-c77-20261023.md#host-adoption-after-source-merge)
and [doctor observations](docs/wiki/plan-history/plugin-plan.md#codex-inventory-observations-026-candidate).

- Plan: [docs/PLUGIN_PLAN.md » 0.2.6](docs/wiki/plan-history/plugin-plan.md#codex-inventory-observations-026-candidate).

## 0.2.5 and earlier

README carried no separate entry for these versions. Pointers only:

- 0.2.5 newline provenance and host adoption: [docs/PLUGIN_PLAN.md » 0.2.6 section, historical checkpoints](docs/wiki/plan-history/plugin-plan.md#codex-inventory-observations-026-candidate),
  [package newline provenance](evals/reports/package-newline-provenance-20261022.md),
  [actual 0.2.5 host adoption](evals/reports/host-adoption-v025-20261022.md).
- 0.2.4 review-template return preparation: [docs/PLUGIN_PLAN.md » 0.2.6 section, 2026-10-22 review checkpoint](docs/wiki/plan-history/plugin-plan.md#codex-inventory-observations-026-candidate).
- 0.2.3 read-only task packets: [docs/PLUGIN_PLAN.md » read-only task packets](docs/wiki/plan-history/plugin-plan.md#read-only-task-packets-023-source-adopted-2026-10-22).
- 0.2.2 native return context: [docs/PLUGIN_PLAN.md » native return context](docs/wiki/plan-history/plugin-plan.md#native-return-context-candidate-v022).
- 0.1.0 to 0.2.1 internal plugin and native workflow: [internal plugin package](evals/reports/internal-plugin-package-20261021.md),
  [native workflow](evals/reports/native-workflow-20261021.md).
