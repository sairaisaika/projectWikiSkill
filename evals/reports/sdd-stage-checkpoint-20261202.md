# PWS stage checkpoint, 2026-12-02

Public main was `2fbe0d1239c7c02d731f335eb56773dd686894fd`. Its latest
main workflow succeeded. The SDD roadmap orders distribution, bound rule
review, the short context entry, and optional visualization.

| Stage | Exact evidence | Remaining acceptance |
| --- | --- | --- |
| 1. Distribution | Draft #19 at `0ea3953` combines the #5 release foundation with candidate channels. On isolated Windows profiles Claude Code and Codex selected A → B → A natively. Installed bytes and the bundled CLI matched the synthetic project Wiki. Standalone passed the same sequence. Draft #20 at `e2068ad` adds read-only promotion planning against pinned history. Both candidate workflows passed. | Authenticated plugin use in a fresh session and automatic refresh are unverified. The observed Codex refresh required an explicit upgrade. Native macOS and Ubuntu installation is untested. |
| 2. Rule review | Draft #9 at `63e8cb1` had six successful merge-preview jobs. Its recorded #17 replay distinguished current navigation from a pending rule and showed explicit review recovery. | The exact standalone candidate is ready for review. Main lacks these review receipts. |
| 3. Context and observer | Draft #15 at `feebbe5` had six successful merge-preview jobs. In the Windows Claude Desktop trial, the no-PWS and old-entry arms each answered 5/5 correctly. The new arm was correct on 4/4 scored first attempts, with coverage 4/5 because one attempt awaited Plan approval. The fresh retry passed. The candidate used the new context command on 3/5 initial attempts. | The platform-specific trial covers one host and synthetic tasks. No native paired trial covers the combined candidate. No speed or context reduction is established. |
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

The fresh Codex read-only file probe returned no successful tool result. The
DSH headless probe reported a missing configured credential. The Claude CLI
had no active login. The integration has no new independently scored native
agent run. Earlier #15 measurements remain attached to their recorded runtime.

On Windows, the combined repository suite ran 594 tests in four groups.
588 passed and six platform-dependent tests skipped. The observer regression
passed for reversed import order, missing coverage, observed zero, and
pending approval. The fixture behavior suite passed 19/19. Both Wiki checks
and the 28-case curated routing evaluation passed. The default package built,
and doctor validated it against the same source checkout. The separate phase
one release suite ran 25 tests at `e2068ad` with 24 passing and one
platform-dependent skip.
