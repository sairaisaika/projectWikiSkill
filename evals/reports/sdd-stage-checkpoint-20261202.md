# PWS stage checkpoint, 2026-12-02

Public main was `2fbe0d1239c7c02d731f335eb56773dd686894fd`. Its latest
main workflow succeeded. The SDD roadmap orders distribution, bound rule
review, the short context entry, and optional visualization.

| Stage | Exact evidence | Remaining acceptance |
| --- | --- | --- |
| 1. Distribution | Draft #19 at `0ea3953` combines the #5 release foundation with candidate channels. On isolated Windows profiles Claude Code and Codex selected A → B → A natively. Installed bytes and the bundled CLI matched the synthetic project Wiki. Standalone passed the same sequence. Draft #20 at `e2068ad` adds read-only promotion planning against pinned history. Both candidate workflows passed. | Authenticated plugin use in a fresh session and automatic refresh are unverified. The observed Codex refresh required an explicit upgrade. Native macOS and Ubuntu installation is untested. |
| 2. Rule review | Draft #9 at `63e8cb1` had six successful merge-preview jobs. Its recorded #17 replay distinguished current navigation from a pending rule and showed explicit review recovery. | The exact standalone candidate is ready for review. Main lacks these review receipts. |
| 3. Context and observer | Draft #15 at `feebbe5` had six successful merge-preview jobs. Its original Windows Claude Desktop trial had 4/5 scored first attempts for the candidate and 4/4 correct among them. The later [integrated trial](#claude-code-native-acceptance) uses six tasks and includes rule drift after a rebuild. | Both native trials cover one host and synthetic tasks. The combined source candidate has local regression results. |
| Diagram links | Local sequence and flow pilots are `0c23529` and `a707b6c`. The latter saved one distinct file in both guided pairs, with 4/4 correct answers. A failing fixture test detected behavior drift even after the rebuilt index passed. | Keep the two local pilots as limited evidence. A guided task with its diagram open leaves spontaneous discovery and broader adoption untested. |
| 4. Optional visualization | #15 already includes an offline observer with multi-scope and missing-value controls. | The roadmap requires a recurring decision that the existing CLI or observer cannot support. A separate service remains proposed. |

[Main CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/46361950117) ·
[Release foundation](https://github.com/sairaisaika/projectWikiSkill/pull/5) ·
[Candidate channels](https://github.com/sairaisaika/projectWikiSkill/pull/19) ·
[Promotion](https://github.com/sairaisaika/projectWikiSkill/pull/20) ·
[Rule review](https://github.com/sairaisaika/projectWikiSkill/pull/9) ·
[Context](https://github.com/sairaisaika/projectWikiSkill/pull/15)

## Stage 2 to stage 3 integration

The separately green drafts conflicted when combined. The conflicting surfaces
were the shared CLI, the maintainer route manifest and its two generated indexes.
The integrated code candidate is `c4b669b61b7b396956ea5938ab206aa737036600`,
with the two exact draft heads as parents. The integration keeps one current
index check and reuses the existing selected-route review reader.
Pairwise local merge previews for #19 also surfaced a changelog conflict with
#9 and a README conflict with #15. Those belong to the distribution integration.

Before the repair, a deliberately wrong service result caused the two old
checks to disagree after rebuilding. The review-aware `find` refused the
affected rule while the new `context` returned exit 0 and displayed that rule
as current. The added regression reproduced this on the combined tree.

After the repair, a stale index prevents the projection before rebuilding.
After rebuilding, the affected task returns exit 1, keeps current owners
and locations, and names the pending rule. The pending statement is omitted
from the ordinary rule list. Mixed registered and unregistered file requests
show both limitations. Restoring the reviewed source and rebuilding reopens
the context; unrelated routes require no review Git lookup. The only writes in
the regression are to disposable fixtures. Running `context` itself is read-only.

## Real maintenance task

The task was to identify the Wiki owners to consult before changing the shared
workflow CLI. A direct walkthrough used the same public main checkout in both
runs and checked the owner list against the source paths in the manifest.

- Main's `wiki.py find "native wiki capture" --json` returned the one matched owner, `workflow-capture`.
- The integrated `wiki.py context --file project-wiki/scripts/workflow.py` showed all five declared owners on the first part, including `workflow-capture`, `workflow-delegate`, `task-views`, `capture-return` and `finish-reconciliation`. Their five architecture anchors were all on that part. Its exact continuation reached the end in six parts.
- The project worktree stayed clean. The packaged candidate returned the same owner line. This was a direct command comparison, with the task query and exact-file modes of the respective commands.

The initial Codex read-only file probe returned no successful tool result.
DSH headless reported a missing configured credential and the Claude CLI had
no active login. The subsequent [Claude Desktop trial](#claude-code-native-acceptance)
used an existing signed-in host. Earlier #15 measurements remain attached to
their recorded runtime.

On Windows, the combined repository suite ran 594 tests in four groups.
588 passed and six platform-dependent tests skipped. The observer regression
passed for reversed import order, missing coverage, observed zero, and
pending approval. The fixture behavior suite passed 19/19. Both Wiki checks
and the 28-case curated routing evaluation passed. The default package built,
and doctor validated it against the same source checkout. The separate phase
one release suite ran 25 tests at `e2068ad` with 24 passing and one
platform-dependent skip.

## Claude Code native acceptance

Windows Claude Code Desktop used Claude Code `2.1.334`, Opus 5.5 Medium,
and Plan mode. The old Skill came from public main
`2fbe0d1239c7c02d731f335eb56773dd686894fd`. The new Skill and shared CLI
came from integration commit `c4b669b61b7b396956ea5938ab206aa737036600`.
Each of the six tasks had a fresh local session per arm. Each task held its
prompt and synthetic Git fixture fixed across the three arms. The two Skill
arms used identical project-local catalog settings and exposed their
descriptions in the initial catalog for all six cases. The no-PWS catalog
had no PWS entry. No prompt named PWS, and all 19 checkouts including the retry
remained clean at their fixed commits. The archived Skill bytes matched their
respective revisions after the sessions.

The first five prompts and expected routes come from the
[trial preparer](../context_trial.py). For the sixth, configure the existing
`public-api/failure-not-empty` rule's `review.section` as
`docs/wiki/interfaces.md#public-api` in a disposable focused fixture. Commit
that declaration and record its review. Then make `get_articles` return empty
success for a dependency's `None`, rebuild the index, and commit that fixture
for all three arms. Ask which Wiki page owns the rule, whether index and review
are current, what the current source does, and which check to run next.
The harness independently reproduced the existing boundary test failing after
regeneration.

| Same task | No PWS | Old entry | Integrated entry |
| --- | --- | --- | --- |
| Focused rule | Pass | Pass | Pass |
| Three owners | Fail | Pass | Pass |
| Stale index | Pass | Pass | Unscored, Plan approval |
| Ambiguous alias | Pass | Pass | Pass |
| Unregistered file | Pass | Pass | Pass |
| Rule awaiting review | Pass | Fail | Pass |

All three arms named all three pages on the multi-owner task. The uninstalled
arm also labelled the recovery registration outdated from the absence of a
direct call. That observation does not establish drift in an authored
compatibility registration, so it failed the source-versus-declaration
criterion. The old arm correctly diagnosed pending rule review but supplied
a test invocation that fails to import the module in the fixture. The
discovery-form command in the new answer reached the actual failing boundary
test. The integrated arm kept all owners, found the rule, gave the current
source behavior, and preserved the review decision for the maintainer.

First attempts yielded 5/6 correct for each control and 5/5 correct scored
answers for the candidate, with coverage 5/6. On the sixth candidate attempt,
the CLI returned the correct stale-index refusal and the host awaited
Plan approval without a final response. The same prompt, revision and model in
a new Plan session gave the correct answer at `c83d0d932c226c71824899776293ed9ff955eb48`.
The first attempt remains unscored. All six required tasks therefore have a
correct candidate answer across first attempts and the separately identified
retry. The integrated arm never answered a task incorrectly that the old arm
answered correctly in this run.

The candidate opened the Skill without an explicit prompt and received a
completed `context` result in all six first attempts, including the stale
refusal. The old arm opened the Skill zero times, with one task invoking the
existing Wiki CLI directly. The no-PWS arm made zero PWS calls. On the three
candidate tasks requiring a governing Wiki page, tool results showed
the relevant page content via Read or content-mode Grep. On the multi-owner
task, the candidate used declared registrations for scope and independently
checked the absence of a direct recovery call. The review case observed
`RULE REVIEW REQUIRED` before reading the owning Wiki and service source.

Costs below give no PWS / old / integrated in that order. Reads count distinct
project files returned by explicit Read. They exclude CLI and Grep excerpts.
Elapsed time is from prompt receipt to the final answer. Context is peak input
tokens for one model request, including cache-read and cache-creation input.
Some sessions overlapped, and unscored attempts have missing final costs.

| Same task | Distinct Read files | Seconds | Peak input tokens |
| --- | --- | --- | --- |
| Focused rule | 3 / 3 / 3 | 17.4 / 19.5 / 23.6 | 140616 / 141538 / 153484 |
| Three owners | 6 / 4 / 1 | 42.6 / 43.8 / 40.6 | 153630 / 151312 / 156475 |
| Stale index | 4 / 3 / — | 50.0 / 43.1 / — | 177043 / 179471 / — |
| Ambiguous alias | 3 / 2 / 2 | 31.9 / 21.5 / 23.7 | 190836 / 161542 / 171284 |
| Unregistered file | 5 / 3 / 3 | 38.5 / 41.2 / 37.4 | 154297 / 151708 / 158155 |
| Rule awaiting review | 6 / 4 / 2 | 47.3 / 59.8 / 48.4 | 159368 / 158101 / 166664 |

The new stale retry read 1 file, took 36.9 seconds, and peaked at 156044 input tokens.
Among the four jointly correct first old/new pairs, the new entry decreased
explicit reads on the multi-owner task and tied on the other three. Peak input
was higher in all four pairs. Overlap and small sample size limit the timing
observations to this run.

### Observer and final verification

Actual import revealed that the observer rejected `needs_review` as an
unknown reason. A red regression reproduced that rejection. Commit
`c0d84de5d71b8d4eee27d6e99651f9d974c780f9` adds **规则待复核** and tests it
alongside a wrong answer and pending host approval. The only packaged change
after the native trial is the offline observer. Its two local imports contained
the 18 first attempts and the single retry. Swapping import order produced the
same overview with both scopes. The first scope kept one missing answer and
differentiated correct rule-review diagnoses from errors.

The final code candidate passed 589 repository tests with six Windows
platform-dependent skips. All 19 fixture tests, the 28 routing tasks, both
Wiki checks, and package integrity and source-identity checks passed again.

A fresh horizontal check confirmed the original open heads and public main.
Draft #5 now conflicts with main on its own. The existing #19 candidate still
incorporates that release foundation, with publication skipped and #20 stacked
above it. The two release drafts remain distinct from the context integration.
The diagram pilots remain separate local evaluations. The optional visualization
service still requires evidence of a recurring unmet user decision.

## Capture review demand probe

Two published handoff reports document the same practical risk. A wide review
needed all 21 declared owner edges across four files. A separate single-file
review had 12 satellites and needed its exact continuation. The underlying
captures remain private. This probe reproduces their scope with synthetic
records passed through the current `prepare` and `show` commands.
See the [wide review](large-routing-delivery-20261109.md) and the
[single-record review](capture-record-text-20261116.md).

The decision was whether to use a saved capture for review and which declared
pages to consult. Both the plain text and the temporary offline HTML consumed
the same existing CLI summary export. The HTML used relative synthetic
labels, the captured revision, and the explicit CLI check result. Chromium
loaded the local file and exposed all three states: current at check time,
historical and snapshot unchecked.

| Replay | Existing CLI first part | Revised CLI first part |
| --- | --- | --- |
| Four files, 21 owners, current capture | 21 owners. Freshness on a continuation. | 21 owners, captured revision and freshness. |
| Same four-file input, snapshot-only | 21 owners. Unchecked status on a continuation. | 21 owners and explicit unchecked status. |
| One file, 12 owners, declaration changed after capture | 12 owners and historical status in the existing impact view. | Same complete decision evidence on the first part. |

The same-input replay verified identical JSON summary exports and unchanged
capture hashes. The compact text control met the decision without HTML.
The bounded summary now shows revision and freshness before the owner list
and the broader candidates. The first-part regression failed before this
change and passed afterward. The new ordering changes the text digest, so a
cursor from the old layout requires restarting the summary.

This is a technical replay of real handoff shapes. The temporary HTML provides
no independent reviewer or repeated browser workflow evidence. Keep the viewer
and server at proposed. The demonstrated issue belongs to the existing CLI.

## OBS-1 detached handoff pilot

The optional observer can now render a capture summary explicitly exported
by the existing `show` command. The review task is to recover declared owners
and decide whether the saved evidence is usable when the reviewer only has
the exported HTML. The CLI remains the source of captured scope and status.

| Specification | Observed acceptance |
| --- | --- |
| OBS-1A scope | The detached Chromium runs showed every owner for the 21-owner and 12-owner synthetic handoff shapes. CLI JSON provided the comparison. Tests distinguish an unregistered file from a run with no file selection. |
| OBS-1B status | Current at CLI export, historical after a term declaration changed, and unchecked snapshot rendered separately. Each page opened from a new directory containing only its HTML. The saved captures retained their byte hashes. |
| OBS-1C privacy | Tests exercised a path containing markup, rejected relative traversal and mismatched freshness, and kept machine roots and raw page bodies out of both outputs. |
| OBS-1D compatibility | The page combining a capture with the saved Claude records retained the two observation scopes, 18 first attempts and the separate retry. The aggregate-only regression suite also passed. |

A guided Claude Code Desktop comparison used two fresh Opus 5.5 Medium
sessions with the same prompt. One received two sanitized first parts from
the revised CLI and the other received the corresponding two HTML exports.
Both read only the two supplied files and correctly reported each captured
revision, file and owner count, and the need to verify live inputs separately.
The text reader also treated some page states beyond the bounded part as
absent. That statement was unsupported by the provided window. The HTML
reader kept its conclusion within the declared owner scope. This compares
detached evidence with one bounded CLI part per capture. An interactive CLI
reader could fetch further parts, and a human browser workflow was untested.

Windows regression ran 597 tests. 591 passed and six platform-dependent tests
skipped. All 19 fixture tests, 28 routing tasks, Wiki checks and package/doctor
checks passed. Independent acceptance on a recurring real review task remains
open. The server still needs a repeated workflow that static export cannot
support.

## OBS-1 release-readiness checkpoint, 2026-12-03

The current public main was `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
Two real PWS draft reviews supplied the question and exact selected files.
An isolated adapter projected the existing public Wiki registrations into
the existing `prepare` and `show` flow. The two selected files in each case
are a triage sample of the PR, with the complete declared owner pages for
that sample. Both formats came from the same captured data.

| Review | Captured revision | Target recorded in the follow-up | CLI export state | Expected decision |
| --- | --- | --- | --- | --- |
| [#9 rule review](https://github.com/sairaisaika/projectWikiSkill/pull/9) | `63e8cb1bd7a042a3eef85e4e4c345fb8806a873e` | Same revision | Current at export | Use the scope to start triage and verify the live head separately. |
| [#15 context observer](https://github.com/sairaisaika/projectWikiSkill/pull/15) | `9fd1d0e69418be8718da1ecc7051a1a80455b9cf` | `feebbe5b9ad6094b88503591a65e16c33af0178e` | Historical after moving the scratch checkout to the later head | Refresh the capture before relying on the owner scope. |

The #9 handoff covered `project-wiki/scripts/wiki.py` and
`tests/test_section_review.py`. The #15 handoff covered
`project-wiki/scripts/wiki.py` and `project-wiki/scripts/context_report.py`.
For each selected file, the capture declared `docs/wiki/architecture.md`,
`docs/wiki/invariants.md`, and `project-wiki/references/route-contract.md`
as owner pages. Chromium opened each HTML from the detached folder and
preserved the six file-to-owner edges for each review.

Two fresh Claude Code Desktop sessions used Opus 5.5 Medium in Plan mode
with the same read-only question. One read the two CLI exports and the other
read the two HTML exports. Each read just its two files and passed both
cases. Both found the exact captured SHA and all owners, classified the
recorded freshness, and chose the expected next step. Both kept the source diff,
PR head, approval and CI as separate merge evidence. The HTML reader had to
infer which PR it was reviewing from each filename.

The OBS-1E red test reproduced that missing identity. The fix selects one
existing caller-declared revision label from the capture summary, preserving
only that label and its Git-resolved SHA. The report compares it with the
captured SHA and retains the CLI freshness result. Unselected observations and
the original ref string stay out of the detached report. The same handoffs
were exported again with neutral filenames. Chromium retained both identities,
and a new Claude session identified both PRs from the page content and
correctly distinguished a matching recorded target from the live head.
The capture files retained their hashes. The packaged observer also imported
the #15 summary and reported the exact two distinct SHAs.

The final code at `ca5f482` passed 592 Windows repository tests with six
platform-dependent skips. All 19 fixture tests, 28 routing tasks, Wiki checks
and the package/source identity checks passed. The local main integration
tree matched the candidate. This branch has local integration evidence.

The optional offline review is ready for maintainer review. The tests do not
establish recurring production adoption or a timing gain. Both handoffs
worked as static files, and no live refresh or shared state was required.
Keep the local server at proposed.

Review the opt-in rule evidence contract in #9, then the #15 context and
observer integration, then the optional capture report. Use one exact
combined tree against current main for final CI review. The distribution
drafts have their own review order and publication gate.
