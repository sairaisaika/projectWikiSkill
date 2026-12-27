# Version status log

Superseded states of the [version status page](../status.md), newest first. Moved here on
2026-12-24 with their text unchanged, apart from link targets and the heading of the first one.

## State at 0.2.39, 2026-11-17

To check a selected plugin's files and installation source, see
[Verify the selected package](../release-channel-plan.md#verify-the-selected-package).

| Version / surface | Verified state | Evidence |
|---|---|---|
| Declared native router source candidate | `prepare`/`capture` read a committed `.project-wiki/native-router.json` when `--native-argv` is omitted; 4 new synthetic controls (short prepare + reuse + stale-on-edit, no execution without opt-in, explicit argv wins / absence names both ways in, 7 malformed declarations refused); 526 unit tests (one platform skip), fixture tests, both Wiki checks and evaluation pass locally. One pilot-project prepare run (real native router) returned file owners on line 3 in 1.6 s. Not measured: unprompted worker adoption; no install, release or CI result yet | CHANGELOG Unreleased; tests/test_native_router_declaration.py |
| Release/check source candidate | Default-off release gate and check-only CLI; local/CI verification recorded separately from publication and installation | [Evidence](../../../evals/reports/release-sync-20261121.md) |
| Log-to-contract source candidate | Seven synthetic fixture checks and packaged positive/ordinary-negative navigation pass; two cold controls used 1 and 0 specialist references respectively. Combined main 08bc35b closure: 495 unit tests (1 platform skip), 19 fixtures, 14 joint navigation/package checks, both Wiki checks/evaluation and all three package doctors pass. Actual service/error and consumer assertions strengthened; new exact-head CI and independent review pending | [Evidence and limits](../../../evals/reports/log-contract-debugging-20261120.md) |
| Visibility review source candidate | Eleven synthetic metadata/Git/scaffold/ref-scope controls and all 12 hygiene controls pass; 492 unit tests (one platform skip), 12 fixtures, both Wiki checks/evaluation and all three package/source doctor profiles pass locally. Exact-head CI and independent review pending | [Evidence and limits](../../../evals/reports/repository-visibility-20261120.md) |
| Repository hygiene source candidate | Shipped method and twelve synthetic Git controls pass; 481 unit tests (one platform skip), 12 fixtures, Wiki checks/evaluation and three package/source doctor profiles pass locally. Exact-head CI and independent review pending | [Evidence and boundaries](../../../evals/reports/repository-hygiene-20261120.md) |
| 0.2.39 source | Merged atf58c9169e7e8c401d4cdb8702e08bb1692a57448; the saved current reader selects one authored span or returns unknown/ambiguous, with existing bounded continuation | PR69 (pre-reset PR 69, removed), [source and controls](../../../evals/reports/current-view-20261117.md) |
| Exact platform CI | Corrected PR head9f7d219 passes both event matrices; merge-main44049860690 passes all four Ubuntu/Windows × Python3.10/3.13 jobs. Initial Windows fixture failures remain in the report | [main matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/44049860690), [portability failures](../../../evals/reports/current-view-20261117.md#first-platform-ci-failure-and-windows-reproduction) |
| Local source/package checks |436 unit tests with one existing platform skip,12fixtures and all three package/source doctor layouts pass;16 current-view controls pass on actual Windows3.13 and Linux after fixture repair | [closure](../../../evals/reports/current-view-20261117.md#final-local-source-closure) |
| Linux standalone installation |21/21 payload hashes match the merge after a quiet manual atomic exchange;0.2.38 backup remains outside discovery. No automatic updater, hook/settings change or original-session restart | [installation follow-up](../../../evals/reports/current-view-20261117.md#installation-follow-up) |
| Observed use | Three guided saved-snapshot replays select original Chinese current labels without a supplied title. A fresh guided review manually read the installed Skill but still used native head/excerpts and omitted owner bodies; no bounded-current-reader adoption, complete pre-edit reading or natural-adoption conclusion | [replay](../../../evals/reports/current-view-20261117.md#guided-saved-snapshot-replay), [actual guided review](../../../evals/reports/current-view-20261117.md#fresh-guided-real-task-review) |
| Unverified scope | The six-pair real handoff experiment, general token/time savings, semantic accuracy and runtime product acceptance remain open | [limits](../../../evals/reports/current-view-20261117.md#limits) |

## Historical evidence

### State snapshot2026-11-17 before039 installation return

````markdown
## Current state

| Version / surface | Verified state | Evidence |
|---|---|---|
| 0.2.39 current-section view (source candidate) | Isolated-branch source and tests only: `show --view current` reads one saved authored current section; 16 controls green after generated-boundary repair, including two independent nested/mismatched controls that first failed. Root independently ran436 unit tests (1 existing platform skip),12fixtures, Wiki checks/evaluation, and all3 package/source doctor layouts successfully. Initial PR Windows CI exposed an LF-only test expectation; Root reproduced preserved CRLF on Windows3.13 and repaired the assertion to compare the exact saved span. Replacement exact-head CI is pending; not merged or installed; installed0.2.38 is unchanged | [controls and limits](../../evals/reports/current-view-20261117.md) |
| 0.2.38 source | Merged at00f1f05171c9cffa21054d712b1c0ce106cd8a00; complete-line paging preserves the original budgets, content and JSON | PR67 (pre-reset PR 67, removed), [source and replay](../../evals/reports/line-boundary-pages-20261116.md) |
| Exact platform CI | PR43968111533 and main43970675216: all four Ubuntu/Windows × Python3.10/3.13 jobs succeed | [PR matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/43968111533), [main matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/43970675216) |
| Linux standalone installation |21/21 payload hashes match the merge after a quiet manual atomic refresh; no automatic updater, hook/settings change or original-session restart | [installation and guided-use follow-up](../../evals/reports/line-boundary-pages-20261116.md#installation-and-guided-use-follow-up) |
| Fresh use | A genuine engineering task uses installed38 file-first preparation and reads two summary parts and a two-part section outline; remaining Context/page reading is incomplete | [observed scope and limits](../../evals/reports/line-boundary-pages-20261116.md#installation-and-guided-use-follow-up) |
| Unverified scope | Independent R7, natural adoption, full pre-edit reading and general token/time savings remain open | [limits](../../evals/reports/line-boundary-pages-20261116.md#limits) |
````


### State snapshot 2026-11-16 before038 installation return

````markdown
## Current state

**0.2.38 source candidate** adjusts the existing pager to prefer a complete content-line boundary when one fits. JSON, capture bytes, digests, displayed provenance and byte/line limits stay unchanged; oversized individual lines still need explicit partial continuation. Four new source controls reproduce eight failed subcases before the fix; local full420 (one existing platform skip),12fixtures and Wiki checks pass. Root independently repeats the420-unit run and all three package/source doctor layouts pass; exact platform/main CI and installation for this candidate remain pending. [Scope and evidence](../../evals/reports/line-boundary-pages-20261116.md).

**0.2.37 source, platform CI and Linux static installation are verified**: PR66 (pre-reset PR 66, removed), mergeb545dc861146502a7ed5dff48aeddd8de30de4d8, exact PR43959207988 and main43960700400 all four jobs succeed. Root verifies21/21 installed payload hashes after quiet atomic exchange. This is a manual static refresh, with no automatic updater, hook/settings change or original-session restart.

**Fresh use is partial and guided.** A genuine engineering task invokes installed37 query/file preparation, then reads one complete Web impact record and all11owners of a Native impact record in two bounded parts. Correct aliasing restores existing ownership; caller cut and a Wiki-page-as-source mistake are not helper defects. Earlier summary complaints do not establish an impact defect. The observed remaining mid-title break is the source candidate above; complete pre-edit reading, natural adoption, independent R7 and general time/token savings remain unproven. [Installed-use follow-up](../../evals/reports/capture-record-text-20261116.md#installed037-guided-follow-up).
````


### State snapshot 2026-11-16 before038

```markdown
## Current state

**0.2.37 source candidate** fixes the default raw-capture feature/impact text path that0.2.35 left JSON-shaped. Complete native records, root/base/peers/path bases, freshness and exact reader commands remain, with no invented task permissions. Machine JSON, capture bytes, packet views and budgets are unchanged. Focused68/48/97, full416collected415executed1existing skip,12fixtures and Wiki checks pass. Root independently repeats the416-unit run and all three0.2.37 package/source doctors pass; real saved packet all/impact JSON is also byte-identical across the change. Platform/CI closure remains pending. [Replay and correction](../../evals/reports/capture-record-text-20261116.md).

**Installed baseline remains0.2.36**: PR64/source and exact PR/main matrices,21/21 Linux static payload hashes and PR65 documentation/main CI are verified. The copy is manually refreshed; no automatic updater, hook/settings change or original-session restart was added.

**Observed use is partial and guided.** The pilot reader used default text, which still emitted an indented JSON wrapper; it did not explicitly choose JSON. It also clipped raw reads, missed some continuations/Context and later used jq. The marked [installed/use correction](../../evals/reports/installed-036-observation-20261116.md) preserves those limitations. New candidate replay is not installed use, independent cold start, comprehension or general efficiency proof.
```


### State snapshot 2026-11-16 before037

```markdown
## Current state

**0.2.36 source and Linux static installation verified**: PR64 (pre-reset PR 64, removed), merge44162a52a6832712c7845843616402b64b306cf5; exact PR43938712631 and main43940304098 CI succeed in all four platform/Python jobs. Focused48/full413collected412executed1existing skip, fixture12/check/evaluation and all three package/source doctors passed. The contextual history reader/planner fix and its limits are in the [source report](../../evals/reports/qualified-history-20261116.md).

**Installation**:21/21 tracked standalone payload hashes match that merge after a quiet atomic exchange; the previous copy remains outside discovery. Hooks/settings/session untouched. This is a manually refreshed static Skill, with no automatic updater.

**Fresh guided use** invokes the installed workflow for query and file-specific preparation in one genuine engineering task. It still clips some raw reads, leaves summary/impact continuations unread, reads a default-text raw capture impact view (no `--format` option) through `head -45` and then uses jq, because that default text was still an indented JSON-shaped wrapper (corrected from an earlier "explicitly chooses JSON" inference), and misses some nearest Context files. File-first preparation is observed; complete pre-edit reading, natural adoption and reduced repeated retrieval are not. See [installation and use evidence](../../evals/reports/installed-036-observation-20261116.md).

R7 independent cold-start, general semantic/handoff success and token/time savings remain open. Earlier baselines and pending statements are retained as history.
```

### State snapshot 2026-11-16 installed036 return

```markdown
## Current state

**0.2.36 source candidate** on an isolated branch: qualified sibling continuations stay within their explicit archive. The first global matcher passed410 but was returned after Opus found shared write-planner regressions; the final contextual implementation passes48 focused tests, preserving product subtitles outside archives and original snapshot ownership; reader/planner generated-block boundaries agree. Root final413 collected/412 executed/1 existing skip, fixture12/check/evaluation, maintainer check and all three package/source doctors pass. Final scoped Opus source review reports no further actionable issue; exact platform/main CI and installation remain pending. [Actual-source replay and limits](../../evals/reports/qualified-history-20261116.md).

**0.2.35 source verified**: PR63/sourceb393f62 and merge556a082d37ee3f22de298b0ab3849deee054fedd; exact main CI43932281261 and PR43930976271 succeed in all four Ubuntu/Windows Python3.10/3.13 jobs. Root full407 collected/406 executed/1 platform skip, fixture12/check/evaluation and all three package/source doctors pass. Still uninstalled; the guided follow-up found this new history defect and did not establish per-file adoption. [Compact lookup evidence](../../evals/reports/narrow-packet-text-20261116.md).

### Installed and accepted baseline

**0.2.34 adopted** through PR62, tested 5cfe14e and merge49a51fcaeed611fba6d4917d59b005aa3ecedc32. All PR/platform and exact main CI43375666106 succeed. Focused65/full405collected404executed1platformskip, fixture12/check/evaluation, fresh maintainer check, skill-creator validation and all3 package/source-closure doctors pass.

The text section outline puts its saved heading/status inventory before repeated exact open commands. [Same-capture replay](../../evals/reports/section-outline-first-20261113.json) shows the actual G5 heading in the first viewport, with unchanged normalized JSON/capture hashes and five full parts in both versions. It proves ordering, not reduced total output.

**Installation**: at06:07:36Z, Linux Claude static Skill was atomically exchanged after two observations with zero active global helpers.21/21 payload files match merge49a51f; prior0.2.33 remains outside discovery. Hooks/settings unchanged, no session restart or automatic updater. This remains a static copy; future GitHub commits do not update it automatically.

**Real use**: a fresh Opus QA23 acceptance-plan task performs one file-first preparation, follows the summary continuation and reads one impact view. It still greps the live24.4 page instead of using page/outline; therefore natural use of the new outline and reduced duplicate retrieval remain unproven. It identifies missing retarget/settle locator symbols, which Root repairs in the existing project page. [Installed/use evidence](../../evals/reports/section-outline-adoption-20261113.json) keeps source installation separate from reader behaviour. The standalone payload has no embedded version/provenance marker, so the reader could not independently verify its installed version; coordinator hash evidence establishes this installation.

R7 cold-start, full semantic reading, general independent adoption and cost savings remain open. The task only designed the next device acceptance; it did not run an API/device journey or accept a new APK. Earlier observations are retained in History.
```

### State snapshot 2026-11-13T06:22:03.795492+00:00

```markdown
## Current state

**0.2.34 source candidate** on fix/compact-section-outline-20261113: saved section outlines list their compact heading/status inventory before repeated absolute open commands. Exact commands stay reachable in the same bounded continuation. JSON, unique-title selectors, unknown/ambiguous metadata, byte/line limits and current/history separation are unchanged.

A long-capture-path regression fails against0.2.33 and passes the candidate. Focused65 tests pass; full405 collected/404 executed/one platform skip. [Same frozen capture replay](../../evals/reports/section-outline-first-20261113.json) makes the actual G5 heading visible in the first viewport; both versions still need five parts for the complete outline. Normalized outline data hashes and capture bytes match. This proves ordering, not reduced total output or independent Agent adoption.

0.2.33 remains the installed Linux Claude static payload. Its merge/main CI and bounded real review are recorded in [the installed/use receipt](../../evals/reports/owner-first-adoption-20261113.json); the documentation return merged through PR61 with main CI43372293736 success. No automatic updater or session restart was added. The new source has not been installed; fixture12/check/evaluation, fresh maintainer check, skill-creator validation and all3 package/source-closure doctors pass; platform/main CI and a fresh-use check remain separate exit evidence. Prior adoption/current statements are retained in History.

```

### State snapshot 2026-11-13T05:46:52.600388+00:00

```markdown
## Current state

**0.2.33 adopted** through PR60 (pre-reset PR 60, removed), tested source73dfb2c68833984417af9599a93ef2b5855135a6 and merge30fdf2c53cea7b7bd51c5ac653adda918e5d924e. All PR/push checks and [exact main CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/43368475279) pass. Local404 collected/403 executed/one platform skip,64 focused cases,12 fixture tests/check/evaluation, maintainer check, skill-creator validation and default/legacy/portable package/source-closure doctors pass.

Known-file text starts with the requested files/owners; query-only text starts with matched cards. Candidate counts stay early and every record remains reachable through exact continuation. The [same-capture replay](../../evals/reports/owner-first-20261113.json) keeps identical capture/summary-data hashes and two full parts in both versions; the owner becomes visible in the first view. This does not demonstrate token savings.

**Installed host**: Linux Claude global static Skill was atomically exchanged at05:03:31Z after two observations with zero active global helpers.21/21 payload files match merged30fdf2c; the entire prior0.2.32 directory is retained outside discovery. Hooks/settings were unchanged, no session was restarted and no automatic updater was added. This static copy does not follow future main commits automatically. Existing session instructions may remain cached; new helper calls use the new files.

**Observed use**: unchanged preparation reuses the saved capture without native execution; capture hash/mtime stay identical. A fresh known-path, read-only MCP review uses one prepare with --files and sees both owners in its first viewport, then independently passes31 mocked/SDK service tests and types. [Bounded installed/use receipt](../../evals/reports/owner-first-adoption-20261113.json) distinguishes these observations from installation.

**Remaining friction**: that review reads only the first part of the large5.3 page, then greps the live file;18.2 body is unread. Owner delivery improves, but long-page consumption and duplicate lookups remain open. No full cold-start R7, general independent adoption, semantic completeness, token/time saving or business-completion claim is made. Previous current-state observations are preserved in History.

```

### State snapshot 2026-11-13T05:17:13.385814+00:00

```markdown
## Current state

**0.2.33 source candidate** on `fix/owner-first-context-20261113`, based on 963f69f: known-file owner context precedes candidate inventory; query-only output starts with matched cards. The complete candidate inventory and bounded continuation remain. Focused64 tests pass; the two new first-viewport cases fail against the original renderer. [Real saved-context replay](../../evals/reports/owner-first-20261113.json) has identical capture/summary-data hashes and two complete parts in both versions, but the registry owner appears in the candidate first view. This is a coordinator replay, not independent adoption or token savings. Local full suite404 collected/403 executed/one platform skip,12 fixture tests, fixture check/evaluation and skill-creator validation passed. The maintainer check first correctly reported a stale generated snapshot; it is regenerated in this batch. Fresh default/legacy/portable packages and source-closure doctors all pass. Platform matrix CI/main adoption/installation remain pending at this checkpoint.

The Linux global static payload was freshly compared against adopted0.2.32:21/21 tracked files match. It has not been changed for this candidate. No hook/settings update or automatic updater is added. The existing stable adoption evidence follows.

**0.2.32 adopted** through PR58 (pre-reset PR 58, removed), merge5f162420fb7b2ea6566178b9ec49c7590e6cfa50 from tested12265cd. [PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42940288106) and [main CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42941237716) succeed on Ubuntu/Windows × Python3.10/3.13. Root local402 collected/401 executed/one platform skip,12 fixture tests,24-task fixture evaluation, maintainer check and all three fresh package/source closures passed. First PR run42938956437 failed on a long Python3.13 runner path; the700-byte regression, Windows raw-byte probe and fixes remain in the historical checkpoint below.

**Installed host**: Linux Claude's static global Skill was atomically exchanged at a helper-idle observation after main CI passed;21/21 payload files match5d33632, whose payload equals tested12265cd. Prior installation is retained outside Skill discovery. No hook/settings change, session restart or automatic updater was added. Existing session instructions are not force-refreshed.

**Observed use**: a fresh scoped read-only W11 acceptance review loaded global project-wiki from the installed directory; its actual Skill body contained the new4000-byte/40-line entry. It then used saved query/file contexts and exact continuations. The review completed and identified a plausible same-name wrong-recipient test-fixture risk plus timeout/report-freshness gaps; the reviewed Web driver was repaired separately without changing product runtime. The reviewer correctly declined to infer a version from a missing installed VERSION/manifest; its observed workflow.py hash93d233ddb1d07508 matches Root’s21-file source receipt. Reading evidence: query and file summaries each used one exact continuation to COMPLETE, registered22.3 Current and scoped5.2 fragments preceded source reads; the section outline was only partially opened. No R7 cold-start, general adoption, whole-page comprehension or savings claim follows.

**Limits kept visible**: earlier guided project-local previews completed bounded continuations, but one task attempted edits before file preparation and was blocked by an existing project hook; page fragments also used raw grep and combined shell output exceeded a single reader-part budget. One caller's own cut shortened a displayed continuation and required reading the saved line again. The reader bounds its own CLI view, preserves complete JSON/current-history evidence and exposes exact continuation; arbitrary downstream clipping, natural file-first behavior and overall token/time efficiency remain unproven. Business acceptance is separate.

```

### State snapshot 2026-11-11T01:56:46.803515+00:00

```markdown
## Current state

Source candidate **0.2.32**, isolated and not installed globally: query-only prepare captures the first native route, keeps every selected feature card and says file owners are unknown until paths are supplied. All CLI text views use4000 UTF-8 bytes/40 stdout lines including prefixes; partial views repeat the exact continuation on line2 and at the footer. JSON remains complete, saved request reuse and current/history source checks remain authoritative. Source commits74aeea6/3439c07; PR58 (pre-reset PR 58, removed) is open. First platform run42938956437 failed on Python3.13: a longer runner path made duplicate continuation commands exceed an existing700-byte programmatic budget; three peer jobs were cancelled, not passed. The candidate repair makes the early duplicate an explicit CLI option while preserving the programmatic footer-only default. Deterministic long-path old-red/new-green and local402 checks pass; replacement platform CI is pending. A separate real Windows3.13 raw-stdout probe also found4013 bytes despite3998 normalized bytes; CLI budgets now reserve CRLF expansion, and the real CLI regression measures raw bytes. A deterministic old-budget replay gives4031/4000 and the fixed case passes; the first short-line control was not byte-bound and passed both versions, so it is not a negative proof.

Root independent local acceptance:402 collected,401 executed,one platform skip;12 fixture tests, fixture check/evaluation(24 tasks), maintainer route check pass. The regression follows actual printed CLI commands through300 Unicode candidates and all owner edges with one native execution. These are source/transport checks, not a token-saving result.

A guided real calendar task loaded a unique project-local snapshot 3439c07 (the personal same-name Skill would otherwise win). Query prepare returned COMPLETE; file prepare returned PARTIAL with NEXT PART; one exact continuation returned COMPLETE. Root verified the recorded calls/results. Two attempted edits came BEFORE file preparation and were rejected by the existing project hook; successful mutations came after it. Thus pre-edit successful-write ordering was protected, but natural file-context-first behavior is NOT established. The continuation was combined with raw grep into a27.6KB/61-line tool result; no truncation marker is present in that saved result, but this is no general bound on arbitrary shell output, reading completeness or efficiency. Related page fragments were read through raw scoped grep, not full saved-page views.

Installed baseline remains0.2.31 from PR57/3f6bf0b, with its Ubuntu/Windows × Python3.10/3.13 CI and prior guided observations retained below. Project-local preview copies do not update that installation, hooks or active sessions. Static skill copies still have no automatic updater. No R7 cold start, cost/time/token reduction or product acceptance is claimed.

```

### State snapshot 2026-11-11T01:24:43.923644+00:00

```markdown
## Current state

0.2.31 adopted through PR57 (pre-reset PR 57, removed), merge 3f6bf0b from tested head442ca40. [PR matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42667619658) and [main CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42668882253) succeed on Ubuntu/Windows × Python3.10/3.13. Linux static skill copy quietly exchanged; one guided real read-only review received complete21-edge routing before tools. Tool delivery is repaired for that packet; the agent opened2 impact views, followed1 NEXT and read no Wiki page body, so complete method adoption is not shown. Root replay of its two head-60 calls shows full60-line output with NEXT on line59: head did not clip them, contrary to the reviewer's own statement. [Evaluation](../../evals/reports/large-routing-delivery-20261109.md), [sanitized receipt](../../evals/reports/large-routing-installed-20261109.json). Static installed skills have no automatic updater.

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
|0.2.31|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42667619658), [main CI passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42668882253); local397 collected/396 executed/one platform skip,12 fixture tests|PR57 3f6bf0b from tested442ca40|plain/legacy/portable packages match source/support/input/identity|Linux atomic exchange2026-11-09T17:54:09Z;21/21 payload files match 3f6bf0b; backup outside discovery; no active helper, settings change, session restart or updater|guided real read-only review: SessionStart event9 before first tool event18; index_delivered false, routing_delivered true; routing5961/full6644 bytes vs6144 data budget; all21 owner edges (page registry22 incl. feature/omitted candidates)|first review:2 impact/1 NEXT/0 page bodies; later guided close:5 requested fragments with filtered metadata and7 Current updates; separate reader-only audit used explicit paths|not inferred; no R7 cold-start or token/cost/time claim|

A second guided maintainer Wiki-close task invoked the installed Skill before writes, queried the native owner route and moved the previous candidate paragraph into History. Root verified the five allowed documentation changes and the receipt/check results. The worker raw-cat of this34 KB page exceeded the host preview; it then used scoped reads. Repeated Current state strings below are fenced historical snapshots, not live headings; grep alone had misclassified them. Native query-only maintainer routing has no file capture, so this task used direct owning-page edits rather than update-state. This is bounded writing-use evidence, not natural adoption or an efficiency result.

The observed SessionStart delivery used the existing optional per-invocation hook settings; copying the Linux static Skill does not register that hook globally. A later real independent follow-up review was launched with only the packet environment variable and omitted those settings: it received no Wiki task context and opened source diff before Wiki. Root corrected the private task launcher to pass the existing hook settings. This is an observed coordinator dispatch omission, not a failure of the registered delivery path; natural default adoption remains unproven.

The later guided pilot Wiki-close requested five index fragments to COMPLETE but filtered continuation metadata, so full unfiltered index reading is not established. It used preview/paged show-state/apply for seven Current sections across twelve allowed existing pages. History was preserved. Whole-page host overflow, long-line cuts and stale prose outside Current still required scoped recovery/reconciliation; a separate reader-only fallback audit used explicit task paths rather than the saved reader. These are distinct outcome/use observations, not natural adoption or efficiency. The [same evaluation and sanitized receipt](../../evals/reports/large-routing-delivery-20261109.md) retain the exact limits; payload, installed version and global settings are unchanged.

```

### 0.2.31 candidate before CI and installation

0.2.31 candidate on isolated fix/large-session-context-20261109: routing-first overflow keeps complete owner edges, explicitly defers other saved records, and gives a real bounded reader when routing cannot fit. Worker and Root independent397 unittest/12 fixtures/maintainer index checks pass; Root plain/legacy/portable package closure and exact21-edge/21-deferred-key source replay pass. CI remains pending. Linux still installed0.2.30; no update or host-use claim yet. [Evidence](../../../evals/reports/large-routing-delivery-20261109.md). Static installed skills have no automatic updater.

### Earlier version adoption records (superseded by0.2.30)

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
|0.2.29|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42471252111), [main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42471667986);380 collected/379 executed/1 local platform skip|PR55 mainf5c7e4d; payload equals testede8950af|skill-only package valid; source/support/input bytes and identity match; hooks absent|Linux atomic exchange2026-11-08T10:34:32Z;21/21 files matchf5c7e4d; old0.2.28 outside discovery retained; no active helper observed|fresh guided maintenance task first read installed SKILL; original sessions not restarted|complete saved impact and outlines via NEXT, eight relevant sections before a narrow documentation edit;16 helper calls without host clipping markers; optional historical prefix explicitly partial; [scope and counterevidence](../../../evals/reports/section-outline-20261108.md)|not inferred|
|0.2.28|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42442586778), [main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42443478032); local371 collected/370 executed/1 platform skip|PR54 main8bf340cf; payload equals testedf94afff|source/package unit checks and skill-only build passed; no new updater/hooks|Linux atomic exchange2026-11-08T03:45:11Z;21/21 files match5af9; old0.2.27 outside discovery retained; no active helper observed|resumed Opus read installed SKILL in two guided read-only Journal E2E review tasks; no original pet-session restart; other hosts unchanged|fresh worker prepare/index + two complete file-impact records; same-input reuse returns826-char locator/no native execution; six scoped page sections COMPLETE after host prefix fix; no actual NEXT in follow-up, no state mutation; [bounded use evidence](../../../evals/reports/capture-index-alias-20261107.md#fresh-guided-journal-review-tasks)|not inferred|
|0.2.27|[main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42407941201), Ubuntu/Windows × Python3.10/3.13;369 collected /368 executed /1 local platform skip; fixtures/check/evaluation passed|PR53 merged 3c6df9d5fab4372064f76514e01cbca27dc0c06e; installed payload equals tested 8775533a|source/unit checks passed; no new updater/hooks|Linux atomic directory exchange20:03:49Z;21/21 files match merge ae22; no active helper observed; old0.2.26 retained|existing session instructions not forcibly refreshed; other hosts unchanged|Codex real20.2 current-state preview/apply archived complete old body and every old verification line; original Claude hit Fable limit18:38–18:39Z, no new reset time or natural0.2.27 adoption evidence|not inferred|
|0.2.26|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42400300691), [main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42401197822);365 collected /364 executed /1 local platform skip|PR52 maina20420c, payload equals tested940e3ae|source checks pass|Linux atomic directory exchange18:38:12Z,21/21 files match; no active helper; old0.2.25 retained|existing session instructions not forced to refresh|installed helper replays original bad path successfully; original release S2 task used native wiki-task/head before installation and reached model limit, so no natural0.2.26 adoption claim|not inferred|
|0.2.25|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42395696217), [main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42396074414);361 collected /360 executed /1 local platform skip|PR51, mainc622e79 tree matches tested65fe838|source/package unit checks pass; no new hook configuration|Linux manual copy21/21 matchesc622e79, quiet boundary17:24:13Z, old copy retained|fresh Skill payload delivery observed17:30:44Z|CI audit prepared file contexts and used NEXT before Wiki application; one wrong-basis page call needed retry; nightly script owner still unregistered and retained as a gap|bounded observations, not general efficiency or product acceptance|

### 0.2.30 pre-adoption checkpoint

```markdown
Candidate0.2.30 on `fix/compact-lifecycle-context-20261109`: independent Opus review found two real command defects after first local tests: deferred summary fields were missing from text output, and review-template wrongly received a show-only format flag. Both have actual CLI red/green regressions and are fixed; local391 tests pass (one platform skip). Three package profiles/source checks are being refreshed for the final head; CI/adoption pending. The earlier task-local real host delivered6 owner edges at6092/6144 bytes before tools, but made zero bounded-reader calls, so it did not exercise those commands. Final corrected source replay is6078 bytes, not another host run. Global installed0.2.29 remains unchanged. [Evaluation](../../evals/reports/compact-lifecycle-index-20261109.md), [scoped receipt](../../evals/reports/compact-lifecycle-host-20261109.json).
```

### 0.2.28 adoption snapshot before fresh worker review

|0.2.28|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42442586778), [main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42443478032); local371 collected/370 executed/1 platform skip|PR54 main8bf340cf; payload equals testedf94afff|source/package unit checks and skill-only build passed; no new updater/hooks|Linux atomic exchange2026-11-08T03:45:11Z;21/21 files match5af9; old0.2.27 outside discovery retained; no active helper observed|existing sessions not restarted; other hosts unchanged|original failed capture command replays through installed index alias; coordinator historical replay only, no fresh worker-use claim|not inferred|

This prior row recorded installation and coordinator replay only; the current row adds bounded guided use.

### State snapshot 2026-11-07T20:19:47.147493+00:00

```markdown
## Current state

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
|0.2.27 candidate|369 collected /368 executed /1 platform skip; fixtures/check/evaluation pass; platform CI pending|isolated dated-state branch|pending|not installed|not delivered|actual dated release-page reproduction, not natural model adoption|not inferred|
|0.2.26|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42400300691), [main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42401197822);365 collected /364 executed /1 local platform skip|PR52 maina20420c, payload equals tested940e3ae|source checks pass|Linux atomic directory exchange18:38:12Z,21/21 files match; no active helper; old0.2.25 retained|existing session instructions not forced to refresh|installed helper replays original bad path successfully; original release S2 task used native wiki-task/head before installation and reached model limit, so no natural0.2.26 adoption claim|not inferred|
|0.2.25|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42395696217), [main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42396074414);361 collected /360 executed /1 local platform skip|PR51, mainc622e79 tree matches tested65fe838|source/package unit checks pass; no new hook configuration|Linux manual copy21/21 matchesc622e79, quiet boundary17:24:13Z, old copy retained|fresh Skill payload delivery observed17:30:44Z|CI audit prepared file contexts and used NEXT before Wiki application; one wrong-basis page call needed retry; nightly script owner still unregistered and retained as a gap|bounded observations, not general efficiency or product acceptance|

Dated-heading work is bounded to the common reader/state transform: it does not infer the latest true deployment from dates. See [dated-state evidence](../../evals/reports/dated-state-20261107.md).

No automatic updater was added; settings/original sessions and other hosts remain unchanged. One controlled same-scope repeat reduced stdout2829→840 bytes, with complete context recoverable; no token/fee claim. Guided tasks and source/host/use are separate. Evidence: [reuse locator](../../evals/reports/reuse-locator-20261107.md), [captured paths](../../evals/reports/captured-page-path-20261107.md).

```

### State snapshot 2026-11-07T17:58:44.758338+00:00

```markdown
## Current state

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
|0.2.25 candidate|361 collected /360 executed /1 platform skip locally;44 focused pass; platform CI pending|isolated branch|pending|not installed; Linux remains0.2.24|not yet delivered|one Codex duplicate-index counterexample led to this change; new-version adoption unmeasured|not inferred|
|0.2.24|[matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42377141265)|PR50 plus documentation updates|three recorded matching profiles|Linux manual static copy matches21/21 current payload files; other hosts unchanged|installed helper used in real Codex takeover|one actual prepare1.302s/reuse0.182s, unchanged capture; saved state diff read fully and applied; native source-index miss required correction|bounded source/document and declared observations only|

No automatic updater was added. The source/installed/agent-use distinction remains; a short locator is not a reading acknowledgement. Counterevidence and prior guided-task limits remain in history. Evidence: [reuse locator](../../evals/reports/reuse-locator-20261107.md), [saved application](../../evals/reports/apply-saved-state-20261107.md).

```

### State snapshot 2026-11-07T17:13:36.620226+00:00

```markdown
## Current state

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
|0.2.24|[final matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42377141265);360 Linux cases ran,1 platform skip;9 new cases also passed locally on Windows|PR50 (pre-reset PR 50, removed),8e43bcf same tree as tested 44b4749; includes PR48/49 repairs|three final source/support/input/identity-matching profiles|one Linux Claude manual skill copy,21/21 payload files match8e43bcf|fresh0.2.24 task loaded installed Skill and helper|one approved saved plan read in two complete bounded parts and applied once; no plan rewrite or recollection; byte equality retained through native generation|bounded source/document acceptance only; live deployment and general efficiency unmeasured|

The Linux copy remains manually pinned to8e43bcf; no updater was added. Settings
and plugin registry stayed unchanged, old sessions were not restarted, and other
host installations were not changed. Later Wiki-only commits do not imply that a
new payload was installed. Actual observations are guided tasks with different
scopes, not an independent blind comparison.

Counterevidence remains: the earlier0.2.22 task clipped raw native output and read
some secondary contexts late; the0.2.23 task used NEXT but filtered some preview
chunks and reread one cursor.0.2.22 history also disappeared during native
generation until the0.2.23 boundary correction. Neither initial structural checks
nor an installation was sufficient adoption evidence. Remaining shell filtering,
locale defaults and unrelated legacy routes are not declared solved.

Evidence: [reading flow](../../evals/reports/reading-flow-20261107.md),
[saved previews/history](../../evals/reports/state-preview-20261107.md),
[exact saved application](../../evals/reports/apply-saved-state-20261107.md).

```

### State snapshot 2026-11-07T13:46:55.288255+00:00

```markdown
## Current state

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
|0.2.24 candidate|360 Linux cases ran, one platform skip;9 new saved-apply cases; final matrix pending|isolated source branch|pending refreshed profiles|none for0.2.24; Linux remains0.2.23|not yet delivered for0.2.24|not yet observed for0.2.24|not inferred|

The installed0.2.23 payload was delivered to a fresh guided documentation task.
It read the three owning originals before editing, used saved previews and NEXT,
and retained history through native generation. Some preview chunks were filtered
or clipped afterward; not all displayed preview bytes were read. No platform
truncation marker is not proof of complete reading.0.2.24 addresses its repeated
apply-parameter handling, not arbitrary shell filters or general efficiency.

Source/installation/use details remain distinct:
[preview/history repair](../../evals/reports/state-preview-20261107.md),
[exact saved application](../../evals/reports/apply-saved-state-20261107.md).

```

### State snapshot 2026-11-07T13:26:24.065033+00:00

```markdown
## Current state

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
| 0.2.23 candidate |351 Linux cases passed, one platform skip;17 new saved-preview/boundary cases; platform CI pending | isolated branch; not yet merged | pending refreshed profiles | none for0.2.23; Linux remains0.2.22 |0.2.23 not delivered | no worker use of0.2.23 yet | not inferred |

The bounded reading/reuse/state mechanics in0.2.22 remain installed on one Linux
Claude manual skill copy. Its guided fresh task received the payload and read both
primary file impacts and the owning original before implementation. It also used
raw native `tail` when scope expanded, and edited some secondary documents before
collecting their file contexts. These are counterevidence, not full conformance.
The state operation itself already emits a compact receipt; source verification
corrected an initial attribution of long output to that operation.0.2.23 adds a
saved-preview reader; it is not installed or worker-verified yet. Evidence and
limits: [saved-preview report](../../evals/reports/state-preview-20261107.md).

```

Earlier status and installation observations are preserved below as records;
read their original dates and evidence scopes. They do not override current state.

### Before the0.2.22 source/installation checkpoint

The following observations predate the bounded0.2.22 installation.

### Previous0.2.21 current-state observation

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
| 0.2.21 | [final source matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42355922508), Ubuntu/Windows × Python 3.10/3.13 | PR47 (pre-reset PR 47, removed), merge 1c6af59 (same tree as tested 990de29) | [three byte-matching profiles](../../../evals/reports/selected-wiki-context-20261107.md#final-0221-candidate-verification) | one Linux Claude skill-only copy; 21/21 payload files match 1c6af59 | fresh task loaded installed skill and helper | selected Wiki originals captured and read before product edit | bounded source-task acceptance; live product and efficiency unknown |

Installation and actual use evidence: [bounded adoption](../../../evals/reports/selected-wiki-context-20261107.md#bounded-host-adoption-and-actual-use).
The Linux copy is pinned to 1c6af59; no auto-updater was added. Existing sessions
were not restarted. Windows and Mac copies were not updated in this task.

### Earlier0.2.22 candidate observation

An isolated source revision adds bounded continuation, current exact-request reuse
and explicit source-bound state/history updates. The installed host remains0.2.21.
Source/fixture/package checks and subsequent host/fresh-task evidence are separate:
[reading-flow report](../../../evals/reports/reading-flow-20261107.md).


### Superseded 0.2.20 / candidate observation

The following was recorded before the bounded 0.2.21 installation.

#### Previous current state

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
| 0.2.20 | [PR head: passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42335123267); merge-head CI checked separately | PR45 (pre-reset PR 45, removed), PR46 (pre-reset PR 46, removed), merge d222a3e | [three source-matching profiles](../../../evals/reports/context-reading-20261106.md#source-verification-receipts) | [one Linux Claude skill-only copy, 21/21 bytes matched](../../../evals/reports/context-reading-20261106.md#merged-source-and-bounded-installation) | [fresh Claude task delivery](../../../evals/reports/selected-wiki-context-20261107.md#observation) | [guided source task and Wiki rework](../../../evals/reports/selected-wiki-context-20261107.md#observation) | Source behavior accepted after Wiki rework; live acceptance and efficiency unmeasured |

The installed payload is bound to d222a3e (same tree as reviewed 85a6b05).
Installation, actual delivery, guided worker use, semantic rework and live outcomes
remain separate evidence. The subsequent guided observation is linked above; it
does not establish general efficiency improvement.

#### Previous candidate state

Directly selected Wiki-page preparation and explicit verification-history reading
are changed on an isolated branch, with source tests and coordinator replay. The
active worker installation stays at 0.2.20. See the [candidate report](../../../evals/reports/selected-wiki-context-20261107.md).


### Status table

| Version | Source CI | main adopted | package closure | installed host(s) | hook discovered | trusted | delivered | agent use observed | business acceptance |
|---|---|---|---|---|---|---|---|---|---|
| post-68f9db4 payload (unreleased, still 0.2.19) | unknown | pending | [yes](session-log.md#history) (2026-11-03, at 5056787) | [no](session-log.md#history) | n/a | n/a | n/a | unknown | unknown |
| 0.2.19 | [yes](../../../evals/reports/wiki-evolution-pipeline-20261029.md#source-verification-and-remaining-limitations) | pending | [yes](../../../evals/reports/wiki-evolution-pipeline-20261029.md#distribution-verification-and-wiki-end) | [yes](../../../evals/reports/host-skill-only-20261030.json) | n/a | n/a | [yes](../../../evals/reports/wiki-evolution-pipeline-20261029.md#scoped-skill-only-installation-and-native-delivery) | [yes](../../../evals/reports/wiki-evolution-pipeline-20261029.md#following-real-integration-task-adoption-with-failed-first-pass-use) | pending |
| 0.2.18 | [yes](session-log.md#history) | pending | [yes](../../../evals/reports/evidence-selection-diagnostics-20261029.md#independent-review-and-next-real-handoff) | [no](../../../evals/reports/evidence-selection-diagnostics-20261029.md#independent-review-and-next-real-handoff) | n/a | n/a | n/a | [yes](../../../evals/reports/evidence-selection-diagnostics-20261029.md#actual-task-return-and-efficiency-review) | pending |
| 0.2.17 | [yes](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption) | [yes](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption) | [yes](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption) | [yes](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption) | [yes](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption) | [yes](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption) | pending | unknown | pending |
| 0.2.16 | pending | [yes](#notes-on-specific-cells) | pending | [no](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption) | n/a | n/a | n/a | [yes](../../../evals/reports/actual-return-capture-c134-20261024.md#actual-paired-project-use) | pending |
| 0.2.15 | pending | [yes](#notes-on-specific-cells) | unknown | [no](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption) | n/a | n/a | n/a | unknown | pending |
| 0.2.14 | [yes](../../../evals/reports/repeated-file-groups-c126-20261024.md#subsequent-official-host-adoption-2026-10-24) | [yes](../../../evals/reports/repeated-file-groups-c126-20261024.md#subsequent-official-host-adoption-2026-10-24) | [yes](../../../evals/reports/repeated-file-groups-c126-20261024.md#subsequent-official-host-adoption-2026-10-24) | [yes](../../../evals/reports/repeated-file-groups-c126-20261024.md#subsequent-official-host-adoption-2026-10-24) | [yes](../../../evals/reports/repeated-file-groups-c126-20261024.md#subsequent-official-host-adoption-2026-10-24) | [yes](../../../evals/reports/supplied-hook-observations-c179-20261025.md) | pending | [yes](../../../evals/reports/repeated-file-groups-c126-20261024.md#subsequent-official-host-adoption-2026-10-24) | pending |
| 0.2.13 | pending | [yes](#notes-on-specific-cells) | [yes](../../../evals/reports/wiki-path-basis-c122-20261024.md#change-boundary) | unknown | unknown | unknown | unknown | unknown | pending |
| 0.2.12 | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#normal-adoption-and-actual-discovery) | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#normal-adoption-and-actual-discovery) | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#normal-adoption-and-actual-discovery) | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#normal-adoption-and-actual-discovery) | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#normal-adoption-and-actual-discovery) | [yes](../../../evals/reports/wiki-path-basis-c122-20261024.md#observation) | [yes](../../../evals/reports/wiki-path-basis-c122-20261024.md#observation) | [yes](../../../evals/reports/wiki-path-basis-c122-20261024.md#observation) | pending |
| 0.2.11 | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#what-changed-the-next-action) | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#what-changed-the-next-action) | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#what-changed-the-next-action) | [yes](../../../evals/reports/runtime-hook-layout-c120-20261024.md#what-changed-the-next-action) | [no](../../../evals/reports/runtime-hook-layout-c120-20261024.md#what-changed-the-next-action) | n/a | unknown | unknown | pending |
| 0.2.10 | [yes](../../../evals/reports/portable-hook-declaration-c119-20261024.md) | [yes](../../../evals/reports/portable-hook-declaration-c119-20261024.md) | [yes](../../../evals/reports/portable-hook-declaration-c119-20261024.md) | [yes](../../../evals/reports/portable-hook-declaration-c119-20261024.md) | [no](../../../evals/reports/portable-hook-declaration-c119-20261024.md) | n/a | unknown | unknown | pending |
| 0.2.9 | [yes](../../../evals/reports/snapshot-reading-c103-20261024.md#normal-adoption-and-bounded-host-observation) | [yes](../../../evals/reports/snapshot-reading-c103-20261024.md#normal-adoption-and-bounded-host-observation) | [yes](../../../evals/reports/snapshot-reading-c103-20261024.md#normal-adoption-and-bounded-host-observation) | [yes](../../../evals/reports/snapshot-reading-c103-20261024.md#normal-adoption-and-bounded-host-observation) | n/a | n/a | [yes](../../../evals/reports/snapshot-reading-c103-20261024.md#normal-adoption-and-bounded-host-observation) | [yes](../../../evals/reports/readonly-acceptance-review-c110-20261024.md) | pending |
| 0.2.8 | pending | [yes](#notes-on-specific-cells) | [yes](../../../evals/reports/preserved-evidence-c96-20261023.md#actual-local-checks) | [yes](../../../evals/reports/snapshot-reading-c103-20261024.md#normal-adoption-and-bounded-host-observation) | n/a | n/a | unknown | unknown | pending |
| 0.2.7 | [yes](../../../evals/reports/native-source-consistency-c91-20261023.md#adoption-after-the-candidate-checkpoint) | [yes](../../../evals/reports/native-source-consistency-c91-20261023.md#adoption-after-the-candidate-checkpoint) | [yes](../../../evals/reports/native-source-consistency-c91-20261023.md#adoption-after-the-candidate-checkpoint) | [yes](../../../evals/reports/native-source-consistency-c91-20261023.md#adoption-after-the-candidate-checkpoint) | n/a | n/a | unknown | [yes](../../../evals/reports/native-source-consistency-c91-20261023.md#adoption-after-the-candidate-checkpoint) | pending |
| 0.2.6 | [yes](../../../evals/reports/codex-inventory-doctor-c77-20261023.md#host-adoption-after-source-merge) | [yes](../../../evals/reports/codex-inventory-doctor-c77-20261023.md#host-adoption-after-source-merge) | [yes](../../../evals/reports/codex-inventory-doctor-c77-20261023.md#host-adoption-after-source-merge) | [yes](../../../evals/reports/codex-inventory-doctor-c77-20261023.md#host-adoption-after-source-merge) | n/a | n/a | unknown | [yes](../../../evals/reports/source-sdk-boundaries-c80-20261023.md) | pending |
| 0.2.5 | [yes](plugin-plan.md#codex-inventory-observations-026-candidate) | [yes](../../../evals/reports/host-adoption-v025-20261022.md) | [yes](../../../evals/reports/host-adoption-v025-20261022.md#official-windows-update-and-observed-cache-replacement) | [yes](../../../evals/reports/host-adoption-v025-20261022.md#official-windows-update-and-observed-cache-replacement) | n/a | n/a | [yes](../../../evals/reports/host-adoption-v025-20261022.md#fresh-codex-cli-observation) | [yes](../../../evals/reports/host-adoption-v025-20261022.md#fresh-codex-cli-observation) | pending |

### Legend

| Cell | Meaning |
|---|---|
| yes | A record shows the layer happened for this version; the link is that record. Scope is whatever the record says (often one host, one task) |
| no | A record shows it was checked and did not happen, or that this version was skipped (for example, the host went from 0.2.14 straight to 0.2.17) |
| pending | The latest record names the layer as still open, and no later record closes it |
| n/a | The layer cannot apply: no hook profile existed before 0.2.10 (no `hooks/` in the tree), the copy is skill-only, or the version was not installed |
| unknown | No record either way |

Column meanings:

- **Source CI**: the Ubuntu/Windows × Python 3.10/3.13 workflow passed on this version's source, PR or main head.
- **main adopted**: a record says the version was merged to main.
- **package closure**: `package_plugin.py` built it and `plugin_doctor.py` matched package, source and identity.
- **installed host(s)**: placed on a real host through its official plugin or skill installer.
- **hook discovered / trusted**: the host's own hook listing showed the plugin's hook, and as trusted.
- **delivered**: the installed skill (host catalog) or hook-injected context reached a fresh session.
- **agent use observed**: an agent used this version's skill, helper or delivered context in recorded work. Test suites, command replays and doctor runs do not count. Not proof of correct or efficient use.
- **business acceptance**: the consumer project's own outcome was accepted. No version has this; every report keeps it separate.

### Notes on specific cells

- Installed hosts: 0.2.5 to 0.2.17 "yes" means one Windows Codex host via the official plugin CLI. 0.2.19 "yes" means skill-only copies (no hooks) on a Mac Codex and a Linux Claude host.
- 0.2.5 Source CI: recorded in PLUGIN_PLAN ("exact main CI green"), not in a report.
- main adopted for 0.2.8, 0.2.13, 0.2.15 and 0.2.16 comes from `git log --merges origin/main` (e68d893, 409cc80, 6d5f7aa, 76d0578); no report records it and their CI result is unrecorded. That historical inspection was at main 0.2.17 (45a1888); its pending cells are observations from that date, not the current merge state.

### Canonical copies

Historical copy observations; the current source/host record is the single table
at [Current state](#state-at-0239-2026-11-17). These earlier rows are not live inventory.

| Copy | What it is | Last recorded state |
|---|---|---|
| This repository, [`project-wiki/`](../../../project-wiki/SKILL.md) + [`plugin.json`](../../../plugin.json) | The only editable source. `plugin.json` is the version identity; packages are generated projections | Source identity 0.2.21; merged 1c6af59; see the dated observation above |
| Linux Claude `~/.claude/skills/project-wiki` | Skill-only copy, pinned | 21 payload files match 1c6af59; this is the previous dated installation observation |
| Mac Codex `~/.codex/skills/project-wiki` | Skill-only copy, pinned | 19 files from 68f9db4 ([receipt](../../../evals/reports/host-skill-only-20261030.json)) |
| Windows Codex plugin install | Official plugin CLI install with hook profile | 0.2.17 ([report](../../../evals/reports/supplied-hook-observations-c179-20261025.md#normal-source-and-bounded-host-adoption)) |

Historical lag measurement (before the Linux update): since 68f9db4, source had changed 11
`project-wiki/` files (SKILL.md and 10 references) and added
`scripts/edit_gate.py`. Check with `git diff --stat 68f9db4 HEAD -- project-wiki`.

### State snapshot 2026-11-07T12:53:10.031338+00:00

```markdown
## Current state

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
| 0.2.22 | [final334 source matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42364450790), Ubuntu/Windows × Python3.10/3.13 | PR48 (pre-reset PR 48, removed), merge0d30ecf (same tree as tested9241185) | three refreshed source/support/input/identity-matching profiles | one Linux Claude skill-only copy;21/21 payload files match3ce0aef | pending next fresh task | pending post-reset real task; coordinator replay is separate | not inferred; live product and efficiency unmeasured |

The Linux copy is manually pinned to3ce0aef. It was atomically exchanged while
no direct installed helper process was observed, with previous tree retained and
settings unchanged. Old sessions were not restarted; Windows/Mac copies were not
updated. No background updater was added. Actual post-reset use must be recorded
separately in the [reading-flow report](../../evals/reports/reading-flow-20261107.md).

```

### 0.2.30 status before0.2.31 candidate

0.2.30 adopted through PR56 (pre-reset PR 56, removed), mergeaeb6568 with the same tree as testedbef1348. [PR matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42613337167) and [main matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42614029818) pass Ubuntu/Windows × Python3.10/3.13; local391 collected/390 executed/one platform skip, fixture and maintainer Wiki checks pass. Three package profiles match source/support/input/identity. Linux installed copy atomically exchanged at12:04:51Z,21/21 payload files matche106f73;0.2.29 backup remains outside discovery, no active helper, global settings change or original-session restart. This static copy has no automatic updater. [Install receipt](../../../evals/reports/install-0230-20261109.json).

Fresh guided Opus received the installed6049/6144-byte complete6-edge index before tools, read the actual bounded summary including deferred scope/return/baseline fields, and opened three relevant complete sections before source inspection. It still used head/grep filters and left two outlines explicitly partial; no claim of all owner pages read or natural adoption. Its19-turn budget stop was followed by one final-report turn. The earlier6092-byte source-host proof never exercised these commands; actual CLI red/green fixes and corrected6078-byte source replay remain separate. [Installed task receipt](../../../evals/reports/compact-lifecycle-installed-20261109.json), [evaluation](../../../evals/reports/compact-lifecycle-index-20261109.md). No global managed-plugin registration, full security audit, paired handoff trial or efficiency gain is inferred.

| Version | Source CI | main adopted | package closure | installed hosts | context delivered | actual agent use | business acceptance |
|---|---|---|---|---|---|---|---|
|0.2.30|[PR matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42613337167), [main matrix passed](https://github.com/sairaisaika/projectWikiSkill/actions/runs/42614029818); local391 collected/390 executed/one platform skip|PR56 e106f73, tree equals testedbef1348|plain/legacy/portable packages match source/support/input/identity|Linux atomic exchange12:04:51Z;21/21 payload files matche106f73; old0.2.29 retained outside discovery; no global settings/session restart|fresh guided task-local SessionStart before tools, complete6-edge index6049/6144 bytes|actual complete summary and3 scoped owner sections; head/grep and2 partial outlines remain; [receipt](../../../evals/reports/compact-lifecycle-installed-20261109.json)|not inferred|

Dated-heading handling is bounded to the common reader/state transform: it does not infer the latest true deployment from dates. See [dated-state evidence](../../../evals/reports/dated-state-20261107.md).

No automatic updater was added; global settings/original sessions and other hosts remain unchanged. One controlled same-scope repeat reduced stdout2829→840 bytes, with complete context recoverable; no token/fee claim. Guided tasks and source/host/use are separate. Evidence: [reuse locator](../../../evals/reports/reuse-locator-20261107.md), [captured paths](../../../evals/reports/captured-page-path-20261107.md).

Optional term bindings provide file-first context, lookup, structural drift checks and read-only rename previews; they do not establish semantic correctness.
