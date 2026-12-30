# Engineering entry

> Reviewed: 2026-11-20 against 6639e41 for Maintenance/diagnostic entry; other sections retain their prior scope

This repository ships **project-wiki**, an agent skill plus an optional host plugin.
The skill teaches an agent to keep a project's wiki source-backed: route a task to its
owning pages, expand every satellite a file change touches, and reconcile the actual
diff against the wiki before handing work back. Its executable part is a set of
dependency-free Python 3.10+ scripts: `wiki.py` queries and audits a schema 1 or 2 route
manifest and builds/checks a schema 2 index, `workflow.py` captures a consumer project's native wiki context into
revision-bound JSON packets and reconciles returns, `lifecycle.py` and `edit_gate.py`
are optional host hooks, and `scripts/package_plugin.py` plus `scripts/plugin_doctor.py`
build and inspect the plugin package. This wiki covers maintaining the skill itself. It
is not the user method; that ships in [SKILL.md](../../project-wiki/SKILL.md).

## Start from your question

Run `python project-wiki/scripts/wiki.py query --root . "<question>"` first. Use the
table when you already know the area.

| If you need to know… | Route id | Page |
|---|---|---|
| How routes.json is validated, queried, indexed, checked or evaluated | `wiki-helper` | [architecture.md#wiki-helper](architecture.md#wiki-helper) |
| How an existing wiki in its own shape is surveyed and turned into routes | `existing-wiki-adoption` | [architecture.md#existing-wiki-adoption](architecture.md#existing-wiki-adoption) |
| What the read-only storage inventory scans, skips and reports | `storage-inventory` | [architecture.md#storage_inventorypy-summary](architecture.md#storage_inventorypy-summary) |
| What is still open, what went wrong before, and how a release is handed over | `project-record` | [sdd-roadmap.md#3-任务](sdd-roadmap.md#3-任务) |
| How native wiki context becomes a `native-wiki-capture` | `workflow-capture` | [architecture.md#workflow-capture](architecture.md#workflow-capture) |
| How a task packet is started, scoped, made read-only or delegated | `workflow-delegate` | [architecture.md#workflow-delegate](architecture.md#workflow-delegate) |
| What `show` renders, and what `--snapshot-only` skips | `task-views` | [architecture.md#task-views](architecture.md#task-views) |
| How the coordinator recaptures the complete actual return | `capture-return` | [architecture.md#capture-return](architecture.md#capture-return) |
| What `review-template` and `finish` accept or reject | `finish-reconciliation` | [architecture.md#finish-reconciliation](architecture.md#finish-reconciliation) |
| How a saved packet reaches a session at SessionStart | `lifecycle-delivery` | [hooks-and-gates.md#lifecycle-delivery](hooks-and-gates.md#lifecycle-delivery) |
| When the optional pre-edit gate blocks an edit | `edit-gate` | [hooks-and-gates.md#edit-gate](hooks-and-gates.md#edit-gate) |
| What a package contains, and what the hook layouts are | `packaging` | [architecture.md#packaging](architecture.md#packaging) |
| What the doctor verifies, and which host evidence it reads | `doctor` | [architecture.md#doctor](architecture.md#doctor) |
| How stable and beta are prepared, upgraded and verified | `packaging` / `doctor` | [Release channels](release-channel-plan.md) |
| How main releases are gated, or how to compare a local package without installing | `packaging` / `doctor` | [Release gate and offline comparison](architecture.md#release-gate-and-offline-comparison) |
| Which JSON kind each command reads or writes | — | [architecture.md#packet-kinds](architecture.md#packet-kinds) |
| Which path basis a field uses | — | [architecture.md#path-kinds](architecture.md#path-kinds) |
| What the skill owns and what the consumer project owns | — | [architecture.md#ownership-boundary](architecture.md#ownership-boundary) |
| What each host hook file declares | — | [architecture.md#host-manifests](architecture.md#host-manifests) |
| Where design records and development files belong | `repository-hygiene` | [File placement](#file-placement) |
| What source, CI and actual installed versions are verified | `version-status` | [status.md#current-state](status.md#current-state) |
| Which test guards a behavior, and which gaps are untested | — | [invariants.md](invariants.md) |
| Which failure classes recur and who fixed them | — | [known-failures.md](known-failures.md) |
| The generated route index (do not edit by hand) | — | [route-index.md](route-index.md) |

For product direction, proposed requirements, and phased acceptance, see the
[SDD roadmap](sdd-roadmap.md).

## Maintenance

Before pushing, run `python scripts/prepush.py`: it runs what CI's check job runs, and CI
calls the same script. Two of its steps ask for a rule to be read again:

| You changed | The step that fails | What it takes |
|---|---|---|
| A source cited by a rule or declared diagram that has no review receipt | the base comparison, `wiki.py check --root . --base-root <base tree>` | Compare the rule with the source and its tests, then revise it in the same pull request or record a receipt |
| The section, a cited source, a test or the statement of a rule that has a receipt | `wiki.py check --root . --reviews` | Compare, revise the rule if it is wrong, then record a new receipt; a revised statement alone is not enough |

The script compares against `origin/main` and, when the branch was pushed before, against that last push too (CI passes
the pull request's base revision, or for a push the commit it replaced); the list is in the job summary. To record a receipt, add
`"review": {"section": "<one of the route's docs with an anchor>"}` to the rule (or `"review": {}` to a diagram)
if it has none, commit, run
`python project-wiki/scripts/wiki.py review --root . ROUTE RULE --revision <that commit>`,
run `build`, and commit the receipt. Receipts are verified against the commit they
name, so merge with a merge commit, not a squash. A stale receipt also closes `find` for that route.

Both checks also
read the commits of the branch for private information, because this repository's manifest states `public`: an
added line, a new path or a commit message with a machine path, a private session link or a secret-looking
string fails the step with one line that counts each kind; the commit, file and line of each entry are in
`private_information` of the report (`python scripts/prepush.py --report FILE` saves the one of the base
comparison). For an example that must stay, add its exact string to
`repository.allowed` in `docs/wiki/routes.json`; observe the visibility again and renew `observed_at` within 30
days, after which the check goes on as `unknown` with a note. Details:
[comparing against a base tree](../../project-wiki/references/route-contract.md#comparing-against-a-base-tree).

For incident symptoms and technical contract changes, use the shipped
[evidence-to-contract path](../../project-wiki/references/engineering-depth.md#debug-from-evidence-to-a-technical-contract);
its acceptance case is the [offline fixture owner](../../evals/fixture-project/docs/wiki/interfaces.md#diagnostic-evidence).

For file creation, generated leftovers and staged review use
[repository hygiene](../../project-wiki/references/repository-hygiene.md).
Canonical project maps, stable decisions, maintenance/acceptance entrances and
sanitized evidence/examples follow the tracked homes below. Machine absolute paths,
local preferences, drafts, caches, private records, credentials, user data and raw
logs are local-only/private; sensitive material stays in an approved location,
which may be outside the clone. Follow the same
[visibility review](../../project-wiki/references/repository-hygiene.md#visibility-and-publication-scope)
for actual destinations and wider PR/artifact/release audiences. Ignore does not grant retention or cleanup authority.

| Repository configuration | Verified source / boundary (2026-11-20) |
|---|---|
| Visibility / publication destination | `sairaisaika/projectWikiSkill` is public; verified repository metadata and connected account `sairaisaika` on 2026-11-20. This task targets that repository; future targets and publication surfaces require their own review. |
| Shared ignore | [`.gitignore`](../../.gitignore); no rule change in this task |
| CI | [check.yml](../../.github/workflows/check.yml); configured Ubuntu/Windows/macOS × Python 3.10/3.13, not proof of required checks |
| PR template / CODEOWNERS | Missing in the checked root, `.github/` and `docs/` locations |
| Default branch | `main`, verified from repository metadata; local branch is not authority |
| Required checks, branch protection, release gates | Remote enforcement unverified; workflow alone is insufficient. Follow existing owner authorization; this task does not release. |
| Personal excludes | Git-resolved local configuration; do not publish machine paths or personal rules |

Start with [read-only storage inventory](../../project-wiki/references/maintenance.md#inventory-storage-without-cleaning-it)
when usage grows unexpectedly or a selected maintenance review is due.
Use the shipped [closeout sweep](../../project-wiki/references/maintenance.md#closeout-and-maintenance-sweeps)
at closeout, handoff, pause or resume. Return stable facts to the owner routes above.
Record execution evidence in [reports](../../evals/reports/README.md), open work in
[the plan](sdd-roadmap.md#3-任务) or [known failures](known-failures.md), and use
the [existing checks](#per-change-surface-convention). Optional packet finish only
applies to packet work.

### Before the first review

Code that reads another tool's format (shell words, GitHub Markdown) has needed ten or more
review rounds each time it was written by reading the format's rules. Before the first review:

1. Run every example through the real tool: `bash` for shell, the GitHub Markdown API
   (`gh api -X POST markdown -f mode=gfm -F text=@file`) for Markdown. Send test text from a file,
   so escapes reach the tool as written.
2. Read a stated subset of the format, and report everything outside it instead of interpreting it.
   When one class of misreading comes back a second time, add a check that reports the case
   rather than another rule that reads it.
3. Record the tool's output for the examples as a test fixture, then compare a few thousand
   random inputs against the tool, and change the code under test one mutation at a time until every
   change makes a test fail.

For a script that deletes or pushes, have someone who did not write it run it in temporary repositories before the first
review, and first ask whether Git or the host already has a command for it.

Tests that pass here can fail on a Python or system you do not have: CI runs 3.10 and 3.13 on three systems. A run is
often red only because a macOS job got no runner, so do not go by its colour. Once the Ubuntu and Windows jobs of a
push are done, and before you push again or send it for review, list the jobs in which a step failed:

```sh
gh run view RUN --json jobs -q '.jobs[] | select(any(.steps[]; .conclusion == "failure")) | .name'
```

Read criterion D-3 of [the plan](sdd-roadmap.md#验收标准) yourself before each review: list every place where the change
or its plan departs from an accepted requirement or acceptance, and send it only when the owner has answered each one.
#128 was sent three times with such a place still open, and D-3 failed each time.

The plan check keeps both in the repository. After changing the plan reader in `pws/plan.py`, run
`python -B evals/plan_check_mutations.py`: it applies each of 735 recorded mutations to a copy of
the checkout and fails if the plan tests miss one, one no longer applies or gives no valid Python, or the plan tests already
fail on the copy without any mutation. Then run
`python -B evals/plan_render_comparison.py`: it renders 1,500 random plans through GitHub, fails on any
plan the check reads differently from GitHub's rendering, and compares its counts with
[`evals/plan-render-comparison.json`](../../evals/plan-render-comparison.json). It needs 1,500 API
calls, reads the hourly limit first and skips with the reason when `gh` cannot reach GitHub, before or
during the run, or too few calls remain; it retries only answers that say "rate limit"; `--cache FILE` keeps the renderings for the next run.
[`tests/test_plan_check_tools.py`](../../tests/test_plan_check_tools.py) fails when a mutation
no longer applies or the generator makes different plans.

To delete merged remote branches, work in a fresh, full clone and keep the list outside the repository: it is what
restores a branch (`git push origin COMMIT:refs/heads/NAME`). Git refuses a branch that no longer has the listed commit
and goes on with the others. The list does not show squash-merged branches, nor that an open pull request uses a branch.
Before the loop, run `git ls-remote --symref origin 'refs/heads/*'`: a line that starts with `ref:` names a branch that
is only another name of the branch it points at. LIST shows it like any other, and deleting it deletes that branch, `main`
included, so take it out. Two forms were not tried: a branch whose name differs from `main` only in case, on a disk
that ignores case, and a name that is not UTF-8.

```sh
git fetch --prune origin
git for-each-ref --merged refs/remotes/origin/main --format='%(refname:lstrip=3) %(objectname)' refs/remotes/origin |
  grep -vE '^(HEAD|main|beta|stable) ' > LIST
# after the owner has read LIST
while read -r name commit || [ -n "$name" ]; do
  git push --no-follow-tags --force-with-lease="refs/heads/$name:$commit" origin ":refs/heads/$name" < /dev/null
done < LIST
```

After merging a base branch into a pull request, list every conflicted file with
`git diff --name-only --diff-filter=U` and read the merge output whole.
[`tests/test_tracked_text.py`](../../tests/test_tracked_text.py) fails on a committed conflict
marker, and `tests/test_plan_sections.py` fails when the plan's milestone graph leaves out a
dependency its task table names.

A check that cannot do part of its work fails, or prints what it did not compare. Give each such
path a test, and take no shortcut when two inputs are equal or one is empty: four of the six review
findings on the pre-push command were a skipped comparison that still passed.

A change to the ranking or to an alias moves questions besides the one it aims at.
`tests/test_question_ranking.py` fails when any answer in the three question sets differs from
[`evals/question-answers.json`](../../evals/question-answers.json). Record the file again only on
purpose, and read its diff: it names each moved question, and which routes each tie holds.

Write each proposed task's acceptance as a condition someone can decide, with a number or an
observed result. Write steps that differ per machine as one row per machine and action, filled
from the commands actually run.

Trace each task you add to [the plan](sdd-roadmap.md) or change there as the plan-section guide shows:
the scenarios it must make true, the check written first, and the stage and gate. Name the check before
writing code, and once the task is in source record where that check failed and where it passed.
`tests/test_plan_sections.py` fails on a row with only some of the three, on a scenario without values,
on a check without a name, on a landed row without both revisions, and on an untraced row that is not in
[`tests/data/untraced-plan-rows.json`](../../tests/data/untraced-plan-rows.json). That file holds the rows written
before the form, each with a digest of its outcome and requirements, so a new task or a changed one has to be
traced; record it again only to drop a row that became traced. Before the first review, write for each new assertion one
edit to the code or text under test that should break it, apply each to a copy, and list the edits
and their results in the pull request: all seven edits the reviewer wrote against the first T-68 test
passed it. In the pull request, also put each new sentence that says the helper or a machine does
something beside the test or command output that shows it.

### Before sending a fix after review

Of the 279 commits in the ten pull requests the
[eleventh retrospective](plan-history/reviews-and-retrospectives.md#第十一次三步回顾) covers, 71 have a title
that starts with "Fix after", and in six of those pull requests a later round found a problem that a fix had brought in.
Treat a fix as a new change:

1. Run the version before the fix and the version after it on the same inputs (this repository's plan,
   the guide's sample plan, and copies of other projects where you have them) and read every line that
   differs. A fix should change only the results its finding names.
2. When a finding names one row, one form or one rule, find every other of its kind before fixing: the
   second review of #124 named two scenario rows, and a re-read of all 88 scenarios of the task found fifteen more.
   For a rule added to a plan, check it against the other rules and scenarios of the same commit:
   does it state a result, and does it contradict one of them.
3. When a round's findings lie in lines an earlier fix wrote, or are one more case of a kind already
   found, add no rule for the case. Enumerate the forms, or compare generated inputs with the real tool,
   and settle the rule on that; where it cannot be settled, report the form as outside the subset (step 2
   under [Before the first review](#before-the-first-review)). At round 5 without a pass, return to the
   project level as [the plan](sdd-roadmap.md) says.
4. When a pull request is merged, count those merged since the last retrospective. At three, write the
   retrospective before starting the next task, and list for the owner the packaged changes `main` holds
   that the last beta lacks. When a beta is released stays the owner's decision. The last line of
   `python scripts/prepush.py` gives the count and says when a retrospective is due, or that the branch adds one;
   it blocks nothing.

### Verify the exact merge preview after a base change

A stacked PR can keep the same head and file tree while its GitHub merge
preview changes. After an authorized base change, record the head, the
new base commit, and the two parents and tree of `refs/pull/<number>/merge`.
Check that CI ran against the new preview SHA. For this repository, use
the `pws-channel-candidates-<sha>` artifact and its `source_commit` to
identify the run's actual checkout. A pull-request run can list the
authored head in its metadata, so match the archived evidence to the
preview itself.

The current workflow uses GitHub's default pull-request activity types.
A base edit alone may leave CI running only on the older preview. If no
run covers the new SHA, an authorized reopen of the unmerged PR can
trigger the existing checks. Keep the branch, head and selected base
intact. Reopening can generate another preview, and its run may check
an earlier commit. Compare the run's archived source with the latest
preview. If no run verifies it, confirm the publication guard is off
before pushing an authorized verification branch pinned to that
preview. Re-read the PR preview after the artifact passes. Record the
result as push-event evidence for that exact SHA and apply any
PR-event check requirements separately. Reverify when the head or
preview changes. Rerunning an older run keeps its original event SHA.
[Pull-request events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)
· [Rerunning workflows](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs)

### File placement

| Purpose | Existing location or disposition | Owner | Retention and boundary |
|---|---|---|---|
| Design record to preserve | [`docs/wiki/`](#where-knowledge-lives), in its existing fact/contract section | Native module or contract owner | Version in place; move superseded facts into dated history. Return durable conclusions by distillation, not by importing drafts or logs. |
| Open development work and next action | [`sdd-roadmap.md`](sdd-roadmap.md#3-任务), sanitized task status only | Task owner | Pending work and follow-up, not current design authority. |
| Finished plan, superseded status, session log | [`docs/wiki/plan-history/`](plan-history/README.md) | Task owner | Moved whole once the work is done; only link targets change. Nothing finished stays in the root, in `docs/` or on a page about now. |
| Retained publishable development evidence | [`evals/reports/`](../../evals/reports/README.md), sanitized and approved for public visibility | Task/evidence owner | Bind to exact revision, method and limits. Independent audit, rollback/restore, compliance/retention holds and other approved evidence are protected even when not cited. |
| Raw evidence, working drafts, disposable output and personal scratch | No approved universal in-clone location. Use an approved scoped private location if one exists; otherwise stop and resolve with the owner. | Task and data owner | Retention applies before any cleanup. Ignored, old, duplicate or unreferenced is not permission to publish, move or delete. Do not publish raw logs, private paths or credentials. |

Use existing source/config/fixture ownership for required inputs; this table does
not create a storage location, update ignore rules or grant cleanup authority.

## Where knowledge lives

Each fact has one home. Other surfaces link to that home and do not restate it.

| Surface | Holds | Audience | Do not put here |
|---|---|---|---|
| [project-wiki/SKILL.md](../../project-wiki/SKILL.md) and [project-wiki/references/](../../project-wiki/references/) | The shipped user method: how to build, route, maintain and evolve a project wiki, and how to drive the workflow CLI | Agents in consumer projects (this is packaged) | Maintainer internals, version narrative, evidence |
| `docs/wiki/` (this wiki) | Current engineering facts about the skill itself: modules, CLIs, packet kinds, path kinds, hooks, ownership; the invariant → test index; known failure classes | Maintainers of this repo | User method; history narrative; raw dated evidence (summarize in one row and link the report) |
| [docs/wiki/status.md](status.md) | What is released and checked now: one short table with links to evidence | Anyone asking "is X verified?" | Caveat paragraphs (link the report) |
| [evals/reports/](../../evals/reports/README.md) | Dated evidence: trials, host observations, adoption reviews | Anyone checking a claim | Current-state instructions |
| [CHANGELOG.md](../../CHANGELOG.md) | Version history: what changed, when, with links to reports | Release readers | Current state |
| [docs/wiki/sdd-roadmap.md](sdd-roadmap.md) | The plan: requirements, scenarios, tasks and what is still open | Anyone starting or resuming work | Finished records ([plan-history](plan-history/README.md)), version history |

`README.md` is a current-state introduction: what the tool is, how to install it, the
commands, and links; it carries no version number or status.
Version narrative belongs in CHANGELOG.md.

## Per-change surface convention

A change touches at most these surfaces:

1. **Code**: the module that implements the behavior.
2. **Route manifest**: if a routed source, symbol, needle or test changed, update
   `docs/wiki/routes.json`, then run `python project-wiki/scripts/wiki.py build --root .` and
   commit the regenerated `route-index.md`. This repository sets `"route_index": "live"`: the
   view names sources by symbol or needle, not by line, so a line shift changes no generated
   file and `route-index.json` is not committed.
3. **Test**: the guarding test file under `tests/` (table below), red before green.
4. **CHANGELOG.md**: one entry, with a link to a report if new evidence was produced.
5. **The one owning page**: the `docs/wiki/` section for an engineering fact, or the
   `project-wiki/references/` file for a user-method change. Update its `> Reviewed:` line.
6. **Evidence (only if produced)**: one dated report under `evals/reports/` plus its
   index line in `evals/reports/README.md`.
7. **Version (only for a release)**: `plugin.json` `version`, the rows of
   [status.md](status.md) (the old ones move to the [log](plan-history/version-status-log.md)), and the CHANGELOG heading that replaces "Unreleased".
8. **The plan**: update the row of the task in [sdd-roadmap.md](sdd-roadmap.md).

Do not add a version paragraph to `README.md` or the top of
`SKILL.md`. Do not restate caveats. Link to the report that measured them.

`SKILL.md` is read whole on every use, so it stays under 500 lines and 20,000 bytes and holds the short form. The full
rule is in `references/working-rules.md`, a command's output and limits in `references/helper-commands.md`. Change the
full text first, then the line of `SKILL.md` that says it in short.

| If you change… | Guarding tests | Also check |
|---|---|---|
| `project-wiki/scripts/wiki.py` | `test_wiki.py`, `test_task_maps.py`, `test_engineering_depth.py`, `test_skill_package.py` | `evals/fixture-project` (CI runs `check` and `evaluate` on it); `evals/reports/fixture-structure.json` and `fixture-routing.json` (must equal live `audit`/`evaluate` on the fixture); the fixture's `route-index.*` (`wiki.py build --root evals/fixture-project`); [route-contract.md](../../project-wiki/references/route-contract.md) |
| `project-wiki/scripts/workflow.py` | `test_workflow.py`, `test_readonly_baseline.py`, `test_lifecycle.py` (lifecycle loads workflow.py) | [collaboration-workflow.md](../../project-wiki/references/collaboration-workflow.md), [#packet-kinds](architecture.md#packet-kinds) |
| `project-wiki/scripts/lifecycle.py` | `test_lifecycle.py` | `hooks/claude.json`, `hooks/codex.json`, [hooks-and-gates.md](hooks-and-gates.md) |
| `project-wiki/scripts/edit_gate.py` | `test_edit_gate.py` | `hooks/claude.json`, [maintenance.md#pre-edit-gate-host-delivery-of-wiki-first](../../project-wiki/references/maintenance.md#pre-edit-gate-host-delivery-of-wiki-first) |
| `scripts/package_plugin.py` | `test_plugin_package.py`, `test_legacy_hooks.py`, `test_portable_hooks.py`, `test_package_newlines.py`, `test_package_integrity.py` | `scripts/plugin_doctor.py` (it re-derives the receipt) |
| `scripts/release_plugin.py`, `scripts/pws_sync.py`, `scripts/pws-sync`, release job | `test_release_sync.py` (synthetic API only) | [Release/check boundary](architecture.md#release-gate-and-offline-comparison); no real publication in tests |
| `scripts/plugin_doctor.py` | `test_plugin_package.py`, `test_package_integrity.py`, `test_package_newlines.py`, `test_codex_inventory.py`, `test_codex_hooks.py`, `test_lifecycle.py` | Receipt fields in `package_plugin.py` |
| `hooks/*.json` | `test_lifecycle.py`, `test_legacy_hooks.py`, `test_edit_gate.py`, `test_portable_hooks.py`, `test_codex_hooks.py` | Packaging profile, [hooks-and-gates.md](hooks-and-gates.md) |
| `project-wiki/references/repository-hygiene.md` | `test_repository_hygiene.py`, `test_repository_visibility.py`, `test_file_placement.py` (real temporary Git repositories, synthetic metadata and native routes) | Existing Maintenance entries, fixture routes/evaluation and retention protections |
| `engineering-depth.md` diagnostic path | `test_log_contract_navigation.py`; fixture `test_diagnostic_evidence.py` | Default packaged entry, ordinary-task skip cue and the existing fixture contract owner |
| `project-wiki/SKILL.md`, `project-wiki/references/*.md`, `project-wiki/agents/openai.yaml`, `README.md`, `README.zh-CN.md` | `test_skill_package.py` (metadata; every link and anchor resolves inside the repo), `test_front_page.py` (length, the same commands in both languages, no version number) | The owning reference only; no version or caveat paragraph |

Before handing back, run `python scripts/prepush.py`. CI runs the same script on Ubuntu, Windows and macOS with
Python 3.10 and 3.13 ([check.yml](../../.github/workflows/check.yml)).

This is a public repository. Never name a consumer project, its paths, page numbers,
pull requests, commits or task names. Write "the pilot project" or describe the
mechanism generically.
