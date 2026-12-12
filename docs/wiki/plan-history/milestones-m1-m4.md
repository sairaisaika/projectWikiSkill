# M1 到 M4 的里程碑记录

观察台、宿主安装与更新、规则复核和上下文试验的阶段记录，原样移出。

### M4-S demand check

Use the #15 head transition from `feebbe5` to `9a45c03` as a repeat-review case.
With the [OBS-1 candidate](https://github.com/sairaisaika/projectWikiSkill/pull/21)
at `8dca4d5`, the old export kept both file scopes and all six file-to-owner references
after the head movement. Re-exporting from the same capture made it explicitly
historical. Preparing a fresh capture and rendering it resolved the new target,
kept all six file-to-owner references, and left the original report intact.
Each handoff was a standalone file. The exercise checked one controlled head transition.

The second review used [#21](https://github.com/sairaisaika/projectWikiSkill/pull/21)
at the same pinned head while the exact merge-preview checks moved from five
passing jobs to six. One job was still running at 05:16 Eastern on 2026-12-03.
The report's source and review target stayed at `8dca4d5`. Its HTML stayed
byte-identical, with three declared owners for the observer and an explicit
unregistered result for its selected test file. GitHub provided the changing
CI status. After the final job passed, the same scope report still applied
and needed no recapture. [Exact merge-preview run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47082298092)

The two cases have different recovery paths. A changed source revision calls
for a fresh capture. An unchanged source revision with new remote CI results
calls for checking the pinned CI run. Serving the same static artifact on
loopback leaves both decisions and their inputs unchanged. The public issue
and PR review threads examined on 2026-12-03 had no request for repeated
refresh or shared report state. Prior independent Claude review covered the
offline handoff and its limits. This follow-up used a replay of actual CI job
times and did not measure adoption or review time. [Independent review summary](https://github.com/sairaisaika/projectWikiSkill/pull/21)

Keep OBS-3 proposed. Reopen when another review records an unmet decision
using the CLI and offline artifact, and a second real task confirms that
the problem recurs. The prospective comparison must say which step a
loopback reader would remove and preserve source, scope, and freshness
judgments in both arms.

The [same-revision dependency drift case](release-and-hosts.md#bind-governing-evidence-outside-the-edit-scope)
adds a third decision. Recheck a changed governing input and rerun the contract
test, even when the review SHA and planned files match. The existing capture
and export support this when the operator declares the dependency.

### Observer change lifecycle acceptance

Use the real #21 review where a known regression test was reported as
unregistered. Reuse the existing route manifest and the authored offline
capture contract. Backstage keeps documentation with the owned component.
Kubernetes KEPs connect staged claims to tests and deployment evidence.
For PWS the equivalent is one versioned owner route, one exact candidate,
and an acceptance record for each stage.
[Backstage TechDocs](https://backstage.io/docs/features/techdocs/creating-and-publishing/)
[Kubernetes KEP template](https://github.com/kubernetes/enhancements/blob/master/keps/NNNN-kep-template/README.md)

| Step | Acceptance |
|---|---|
| Diagnose | Record the old unregistered result for the observer test and the existing owner for its implementation. |
| Small change | Register the existing test under the same owner. Link the authored offline capture contract and its implementation. Apply the generated index through the existing build command. |
| Recover | Refuse the old index after declarations change. The rebuilt index returns the expected owner for both paths, while an unrelated unregistered path stays unregistered. |
| Recapture and hand off | Preserve the old report bytes. Mark an export from the pre-change capture historical. Re-capture at the exact new revision and show both owner sets and their source revision offline. |
| Review and return | Verify the resulting links and test results, record independent Claude feedback and run the existing observer and evidence-drift regressions. Record the next phase's dependency status from the results. |

The change is in [draft #22](https://github.com/sairaisaika/projectWikiSkill/pull/22)
at `e82e37c`. The three files changed are the declaration and two generated
indexes. The old index returned `stale_index`. After a build, both paths
lead to `wiki-helper` and the authored offline contract. An unrelated path
still returns unregistered. The detached handoff started with three page
owners for the implementation and none for the test. After switching
the checkout, the old capture stayed historical with those counts. A new
capture under the corrected declarations showed three pages for each file.
The old report's bytes stayed identical.

The observer, section-review and lifecycle suites passed 15, 27 and 29
tests, and all 28 routing tasks passed. Claude Code on Linux independently
reviewed the public evidence and requested a list-format cleanup. Its
follow-up approved the formatted SHA for draft. The CLI observation proves
the authored anchor and exact route. The detached artifact proves page
scope and revision with the explicit scratch adapter. The digest proves
retained report bytes. The exact follow-up SHA was captured again and
opened in Edge. Both three-owner lists, the capture SHA and the review
target were visible together. All six jobs checked out preview `2c3f813`
and passed. Its tree equals this stack combined with `main` at
`2fbe0d1`. [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47094399421)

### M1 installed identity checkpoint

The observer candidate's no-hooks package used one receipt digest
`8b55b030eef7b9d4c2e1212564170cb1baa25bc95fd91c29dd4a6ec8fecf0332`.
Windows, macOS and Ubuntu ran the bundled checker and the same nine-route
fixture from disposable directories. The existing installed copies are a
different check. The [#19 candidate](https://github.com/sairaisaika/projectWikiSkill/pull/19)
at `0ea3953` built both catalogs over identical payload bytes. Its
receipt-only checker returned no exact match among the inspected live
package or standalone paths. Some same-version copies were different,
and others returned the generic `invalid_target`. There is no public
release tag to establish a deployed stable baseline.

Homebrew's version-plus-checksum model supports explicit artifact identity.
Flatpak's commit selection demonstrates how to separate rollback from the
current channel head. For PWS, continue using the existing immutable source
and receipt pins, then record actual host discovery and use separately.
[Homebrew Cask Cookbook](https://docs.brew.sh/Cask-Cookbook#stanza-sha256)
[Flatpak update reference](https://docs.flatpak.org/en/latest/flatpak-command-reference.html#flatpak-update)

Before a fresh host upgrade trial, make the generic offline result
actionable. Distinguish an invalid target directory or alias, a standalone
inventory mismatch, and a missing or invalid native package receipt.
Preserve the status and exit contract. Report counts for missing, extra or
changed standalone files without emitting local names or content. Verify the
same diagnostic in a clean fixture and against real pinned installations.
Native refresh, rollback and fresh-session use remain separate acceptance
steps in [the release plan](https://github.com/sairaisaika/projectWikiSkill/blob/0ea3953d7f79877be1d52f95af5ea2d7cd5b5088/docs/wiki/release-channel-plan.md#phases-and-acceptance).

The diagnostic slice at `19cad85` separates missing receipts, failed native
validation, and standalone inventory failures without publishing target
names. All inspected Ubuntu and macOS standalone copies were two files
short of the pinned #19 inventory. The native targets include missing
receipts, a validation failure, and different valid receipts with equal
numeric versions. Claude identified compatibility and permissions issues
in the first two revisions. The final text review approved preservation of
the original standalone metadata, status and exit behavior, and privacy
of the new reasons. At this SHA, the 21-case release-sync suite passed with one
platform skip, and all three release-channel tests passed. The Wiki check
is current. The route is the existing `doctor / sync-check` binding.

On Ubuntu, the existing standalone install remains a separate target.
A fresh disposable Claude configuration installed the local stable
catalog seeded from #19, listed `0.2.39`, matched the pinned receipt,
and found `public-api` using its bundled CLI. This establishes the native
install path and a smoke test. For the next acceptance run, hold the catalog
revisions explicit and test update, rollback, and fresh agent use as
separate observations before changing any work-machine installation.

Docusaurus separates the default published docs from work-in-progress and
retains versioned navigation. Kubernetes marks historical documentation as
a snapshot and tracks support separately. PWS can keep the version-specific
instructions with the candidate receipt, and show supported, tested, or
historical state in the existing Wiki without multiplying the shared Skill.
[Docusaurus versioning](https://docusaurus.io/docs/versioning/)
[Kubernetes documentation versions](https://kubernetes.io/docs/home/supported-doc-versions/)

### M1 native update and Wiki-change trial

Claude Code ran the disposable Git-catalog lifecycle on Windows, macOS and
Ubuntu. A is the exact `0ea3953` candidate at `0.2.39`. B is test-only source
`eea7c10` at `0.2.40`. The three hosts checked the installed bytes and bundled
CLI for A, B and restored A. A catalog refresh alone left A selected on
Windows and macOS. Ubuntu A/B/A was verified from retained installed
snapshots and exact catalog trees. No authentication data was copied to
the disposable configurations. The first Windows restore by file overlay
left a different Git tree even when files had the same sizes and timestamps.
Restoring the pinned Git tree before the native rollback resolved it.

Two guided Ubuntu sessions loaded the verified snapshots explicitly using
`--plugin-dir`. In each, the namespaced Skill was invoked, the selected
package CLI ran, and the model read the Wiki owner page for `public-api`.
A marker present only in B appeared only in the B session. This measures
fresh explicit use. Default marketplace startup, automatic refresh and
unsolicited Skill use are still acceptance work. Third-party Claude
marketplaces require enabling auto-update, and downloaded updates load on
reload or the next start. [Claude plugin updates](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)

Claude independently cross-checked the evidence as READY TO RECORD.
It highlighted a remaining Wiki gap. The release builder rejected a
version bump in only one source manifest. After aligning both, the old
Wiki index still reported ready because neither declaration was indexed.
Bind both declarations to the existing packaging owner. Required checks
are unchanged baseline readiness, stale index and rejected build for each
one-sided edit, stale index and successful build for a paired edit, and
restored readiness after rebuilding. Keep the existing runtime build
check as the enforcement point for agreement.

On Ubuntu, a separate fresh session loaded the restored A installation
from the disposable marketplace cache, with no `--plugin-dir`. Its system
event identified the selected cache, it invoked the namespaced Skill,
ran that cache's helper, and opened the owner page. The test kept
authentication in its existing location and used the documented
`CLAUDE_CODE_PLUGIN_CACHE_DIR` override. Windows and macOS still have native
install/update/rollback evidence only. [Claude plugin loading reference](https://code.claude.com/docs/en/plugins/loading)

The Wiki update is [draft #23](https://github.com/sairaisaika/projectWikiSkill/pull/23)
at `816be2a`, stacked on #20. The old index became stale in each one-sided
version edit, and the existing builder refused the disagreement. A paired
edit built a synthetic candidate, and an explicit Wiki rebuild made the new
source locators current. Restoring both old declarations made the new index
stale, and rebuilding reproduced the original index bytes. Locators point
to the version lines. Fingerprints cover the full files, as an owner-only
marketplace edit also demonstrated. Claude reviewed this exact candidate
as READY FOR DRAFT. The operating instructions and builder retain separate
responsibilities for index freshness and manifest agreement.

The work-machine comparison against exact #19 has concrete upgrade inputs.
The inspected Windows native and Ubuntu/macOS standalone copies all lack
`references/page-status.md` and `scripts/term_bindings.py`. Some also differ
in other canonical files or native receipts. These observations identify
installed drift without changing any default profile. A release with
verified identity and an authorized rollout are separate conditions for
claiming all three machines are current.

The exact #23 preview `6bda0bd` passed six platform jobs and the channel
candidate build. Both downloadable catalog receipts were verified against
that preview. Stable and beta share payload digest `d0cd3b94`, and the
offline bundle matches release-receipt digest `ea95a3af`. GitHub skipped
the disabled publication job. [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47099357920)

The automatic-refresh probe advanced the isolated Git catalog to B and
kept A installed. The interactive startup never established an accepted
first message. A subsequent terminal diagnostic identified the workspace
trust dialog, and Claude reported that it had not started. No trust
setting was changed. The unchanged A cache cannot be scored as an
automatic-update failure or success. Resume the observation in an
authorized disposable workspace with a confirmed interactive first
message, then check the cache and the next session separately.
[Claude auto-update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

#### Interactive delivery qualification

Use the exact reviewed #26 CI package as A and derive B from a disposable
source revision with the paired version declarations advanced and a
synthetic Skill marker. Run both through the native install and receipt
check. The B source change must make the previous Wiki index stale and an
explicit rebuild must restore readiness. Serve the two verified catalogs
from one scratch Git ref with the third-party marketplace update opted in.
Exercise the interactive client on an authenticated host. Record acceptance
of the first message, passive catalog and cache checkpoints, and the
version actually used by the next fresh Claude session. Score an absent
cache update only after the documented window with an accepted message.
Check the Wiki and profile boundaries separately. Use host-local evidence,
following Firefox's staged exposure checks without adding telemetry.
[Firefox rollout and QA guide](https://firefox-source-docs.mozilla.org/contributing/pocket-guide-shipping-firefox.html)

The native A session exposed a diagnostic ambiguity. The running client
created one regular PID-named file under the installed package's root
`.in_use` directory. Strict `pws-sync` reported an invalid target, and
the same candidate returned `same` again after the first session closed.
Classify the observed root marker shape when it is the only inspection
issue. Preserve the invalid-target exit code and strict candidate,
catalog and archive verification. A modified payload, an unrelated extra
file or a symlink must still take the generic invalid path. Retest
the exact live cache without trusting or deleting its marker.

The Ubuntu Claude Code 2.1.332 baseline loaded the exact #26 A package
from its disposable native catalog cache. A guided authenticated session
invoked the namespaced Skill, ran the installed helper and read the
`public-api` owner page. The synthetic B pair made the source index stale
before its build and ready after regenerating it. Both release receipts
were pinned independently of the observed version fields.

Inspection of the visible terminal showed that the initial selection was
`No, exit` on the workspace trust screen. Treating its selection cursor as
the prompt had prevented the earlier observations. The reviewed synthetic
workspace settings contained only the marketplace and its enabled
package, with no hooks. The test chose trust for this scratch folder only
and kept browser tools off. A real prompt and first assistant reply were
observed with B on the local Git ref and A still in the installation cache.
The configured account was used in place.

At the 559-second observation after the first interactive reply, the native
marketplace and the install inventory both selected B. The host displayed
its plugin update notice. No refresh, update, install or reload command
was issued in the observation window. During the running session the
standalone Skill checked as `same` and the full cache showed the sole
runtime-marker diagnostic. After the host exited the full package checked
as `same` against B's pinned receipt.

A fresh guided session loaded B, invoked the namespaced Skill, ran the
installed B helper and read the correct owner. An explicit native rollback
restored the exact A catalog tree, installed A, and repeated the same use
checks in a new authenticated session. All nine fixture Wiki files
matched their original archive. This qualifies one automatic-update run
and an explicit rollback on Ubuntu Claude CLI with a scratch market.
Public channel behavior, default-profile rollout and other host sessions
remain separate acceptance steps.
Claude cross-reviewed the recorded package digests, Git tree and session
observations. The post-rollback session itself repeated the A use test.
The 559 seconds identify the observation point for this run. The
stale-to-ready rebuild was in the PWS source checkout that generated B,
whereas the nine unchanged Wiki files belong to the consumer fixture.

| Host qualification | Evidence and remaining acceptance |
|---|---|
| Ubuntu Claude CLI 2.1.332 | Authenticated native install, automatic cache update with opt-in, guided use of B in a fresh session, and explicit rollback with fresh use of A. Repeat against the approved real channel in its selected profile. |
| Windows Claude CLI 2.1.280 | No model session was available in the CLI. Earlier native disposable install, update and rollback results still apply. |
| Windows Claude Desktop Code | Fresh authenticated sessions found the selected local directory catalog. Two guided sessions used the exact preview's Skill, including after a fixture source edit. One unprompted session used native reads without invoking PWS. See the [exact-candidate and drift trial](#windows-claude-desktop-exact-candidate-and-drift-trial). |
| macOS Claude CLI 2.1.276 | No model session was available in the CLI. Earlier native disposable lifecycle results still apply. A fresh authenticated run in the chosen host remains open. |

[Draft #27](https://github.com/sairaisaika/projectWikiSkill/pull/27) at
`b822a4d` gives the active-cache case a fixed reason and a count while
preserving strict verification. The updated checker returned the precise
diagnostic against the real live cache. The release suites passed with one
platform-specific skip. The new diagnostic routes to the doctor owner.
A body edit yielded a stale index and renaming the bound checker yielded
an invalid route; restoring the source restored the owner. The combined
observer tree rebuilt its indexes byte-for-byte and passed 15 tests.
Claude independently approved the static diagnostic review.
The exact merge preview `db6313f` has the same tree as the integration
with current `main` at `2fbe0d1`. All six platform checks and the candidate
job passed after the single cancelled runner was retried. Both downloaded
catalogs and the offline bundle matched the preview CI receipt pins. All
107 files matched a separate Windows build, and the package ZIP digest
is unchanged from #26. The branch checks passed and publication was skipped.
[Exact merge preview checks](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47126086280)

Include Claude Code in the approved host rollout. On Windows the current
user-scope `project-wiki@project-wiki-local` install is enabled at
`0.2.39`. Its 29 files match the current local catalog package, and
Claude Code lists one Skill and no hooks. The public stable and beta refs
are pending. Once the approved catalog is available, configure Claude's
native marketplace update for the selected channel. Verify the installed
receipt and the target fresh Code session separately, including the desktop
Code session when it is the intended entry.

For independent phase reviews, use the dedicated Ubuntu Claude Code review
configuration and one review folder. Put the task, exact revision or receipt,
and the selected diff, source and test evidence together in that folder.
For an evidence-only judgment, provide the selected material directly with
tools disabled. For a reproduction, allow reads in the fixture and the exact
read-only helper command. Record which evidence Claude actually inspected.

On 2026-12-03 the Windows, macOS and Ubuntu Claude Code user profiles each
listed one enabled PWS installation at `0.2.39`. The Windows doctor verified
the local package and the component list showed zero hooks. The separately
authenticated Ubuntu Claude Code `2.1.332` review configuration validated
the no-hooks `6864915` CI candidate. A fresh session invoked the Skill and
its helper, read `docs/wiki/interfaces.md`, and correctly distinguished
`None` for an unavailable client from `[]` for empty article data. The
default Ubuntu plugin settings and fixture Wiki hashes matched before and
after. This verifies the scoped review configuration. No model session was available in the Windows and
macOS terminal clients. First-channel default acceptance
remains open.

The Windows Claude desktop app's fresh local Code session listed the
installed `project-wiki` Skill and accepted `/project-wiki:project-wiki`.
In an isolated copy of the public retry fixture with the local plugin
enabled, the session recorded the Skill invocation and three reads. It
opened `docs/wiki/engineering-entry.md`, `docs/wiki/engineering-contracts.md`,
and `src/recovery.py`. It cited `next_action` and `retry_delay` and correctly
reported `failed, exhausted` at attempt 2. The 22 fixture file hashes were
unchanged. This was a guided check of the valid existing `0.2.39` package,
whose doctor report found no included hooks.
The separate terminal CLI still had no model session available. The local package
returned `different` against the pinned #28 preview despite sharing its
version. Keep native stable and beta setup tied to the approved catalogs.

#### Windows Claude Desktop exact-candidate and drift trial

Claude Code's project-local settings let a disposable folder select its
own plugin. Use the already signed-in Desktop app's local Code mode and
new sessions in the synthetic retry fixture. Pin the no-hooks beta catalog
from #30 preview `6864915` and the release receipt `ea2e4cfe`. Validate the
catalog, install via the native local scope, and compare the installed
bytes. For the Desktop prompt, allow file reading and searching. Measure
the bundled CLI separately. [Claude Code settings scopes](https://code.claude.com/docs/en/settings#settings-files-and-who-they-affect) ·
[Exact CI candidate](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47151022767)

Two fresh local sessions in Windows Desktop `18.19841.1.0` used
`claude-opus-5-5` and the app's existing sign-in. They asked the same question about backoff/retry
and running/timeout at attempt 2. The unprompted session listed PWS,
read three public fixture files, and answered correctly without invoking
the Skill. The guided session selected `project-wiki:project-wiki`. Its
transcript recorded the verified beta catalog's Skill directory. The
`SKILL.md` file SHA-256 was
`f28e0e8ef01b4e7000b061077401396eaee2e3899d49c4730113c9738d52722c`,
matching the independently checked cache. The guided session read the
same three files and answered `failed / exhausted` and
`backoff / schedule_retry`. This distinguishes the installed cache from
the directory the app actually read.

The CI candidate job log supplied both receipt pins. The complete native
cache and complete directory package each returned `same` with
`candidate_verification: package bytes` against the receipt-pinned bundle.
The separately executed helper was the same directory package's `wiki.py`
with SHA-256 `b8d152170f17f50c661240a2677860989d44cda1282406f129151d8c3320741b`.

The third new session selected the same namespaced slash command and
recorded the same verified Skill directory. The operator
changed the synthetic retry's exhausted return to `backoff / reschedule`.
The bundled CLI returned `stale_index` with no owner when run separately.
Claude read the current source and the Wiki, reported the new return,
and explicitly flagged its disagreement with the unchanged documented
rule and test. The timeout answer stayed the same. After restoring the
source, the bundled CLI again selected `recovery`. The runs contained no
shell or edit tool calls. They qualify authenticated Desktop Skill use
and source-aware review with the tested entry. Model-driven CLI invocation
and passive update still need their own evidence.

The 21 fixture file hashes, project-local settings, user settings and
installed plugin registry matched their starting values after the trial
entries were removed. The official marketplace's refresh timestamp was
the only remaining marketplace registry difference. The restored default
PWS installation reported `different` against this candidate even though
both showed `0.2.39`.

Claude independently accepted the scoped receipt after checking the
artifact-to-directory proof and explicit invocation evidence. M1-H gains
Windows Desktop use and source-drift coverage in a disposable project.
Formal channel selection and default rollout still depend on M1-B and
M1-S. For M3, use more independent tasks before changing discovery hints.
The one unprompted answer confirms that catalog visibility and correct
source reading can coexist without a Skill invocation.

### M1 Codex channel selection and rollback

Krew uses a named upgrade command to select which plugin to update.
PWS likewise uses the native host command and verifies the installed
package afterward. Keep source reachability, app-server discovery and
actual use as separate observations.
[Krew upgrades](https://krew.sigs.k8s.io/docs/user-guide/upgrading-plugins/)
[Codex App Server](https://learn.chatgpt.com/docs/app-server)

Reused the earlier pinned A/B archive at SHA-256
`012645eb0ad6d045979334ccc39419e282975c113f56621952ee1a438242dded`.
Windows Codex 0.160.0, macOS 0.154.0 and Ubuntu 0.164.0 used separate
disposable marketplace profiles and the existing host executables.
After the test Git catalog advanced from A to B, a running app-server
and three fresh app-server starts still selected A on each OS within
roughly 12 seconds. The explicit native upgrade selected B. Restoring
the exact A catalog tree in the synthetic Git repository and upgrading
again selected A. At all three selections the fresh app-server Skill
path led to a package matching the pinned source and receipt, and its
bundled CLI resolved the same expected Wiki owner. Fixture file hashes
matched across the cycle. The separate Codex home held the test
marketplace and PWS plugins. Native discovery can also list unrelated
user Skills, which were outside the scoring scope.

A second test co-enabled stable A and beta B in each disposable profile.
Both caches verified and each app-server listed two Skills with the same
`project-wiki:project-wiki` invocation name. Removing the beta plugin and
its marketplace left
the verified stable Skill as the sole matching result. Keep one active
channel per Codex profile until channel-qualified invocation can be proven.
Model use, longer startup observation and desktop-driven background
refresh remain separate checks. The unchanged short-window result applies
to the tested app-server startup path.

Independent Claude review checked the documentation against the host and
Git-provenance evidence. It required the recovery instructions to include
both the plugin and marketplace removals. The updated instructions match
the tested sequence. This adds partial R4 evidence. R5 and R6 continue to
use their own release and promotion checks.

The existing installation inventory was also compared with the exact
`facc703` preview receipt. It covered three Windows targets, three
Ubuntu targets and two macOS targets. None matched that preview.
Installed receipts, absent receipts and standalone inventories gave
distinct reasons. This was a file comparison of discovered PWS paths.
Default host selection and installation of an approved public version
still require live acceptance.

[Draft #23](https://github.com/sairaisaika/projectWikiSkill/pull/23) now
includes the scoped evidence at head `10c54b8`. On its exact preview
`facc703`, the six platform jobs and candidate build passed. The macOS
3.13 rerun followed cancellation before any steps, and the publication
job was skipped. The downloaded CI catalogs verified payload
`d0cd3b94` and release receipt `2c4dd06c` from the job log.
The Windows rebuild of that commit matched the installed package
inventory and catalog manifests. The ZIP order and headers differed,
with different serialized bytes in `PACKAGE-SOURCES.json`. Its release
receipt had different archive and input digests. The planner accepted
the two catalogs from the same CI artifact and rejected substituting
the Windows rebuild for the reviewed beta identity.
[Exact preview run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47110611260)

#### Authenticated Codex delivery qualification

Prove the installed payload in a fresh authenticated Windows Codex CLI
session. Use a repo-scoped synthetic marketplace and the already signed-in
client, with only the temporary namespace enabled for the test. Keep the
user config unchanged. Score package identity, Skill discovery, the helper
path actually used and the Wiki answer independently. Reuse the verified
CI package and the local-only newer version. A source change must make the
consumer index withhold stale authority, and restoring the original files
must restore the original owner. Exercise update and rollback on reviewed
bytes. Note whether the tested session path sees the newer catalog without
an explicit refresh. VS Code distinguishes fetching the extension from
restarting its host. Apply the same evidence boundary to Codex without
inferring its refresh policy from another client.
[VS Code extension update and activation](https://code.visualstudio.com/docs/configure/extensions/extension-marketplace#extension-auto-update)
[Codex repository-scoped plugins](https://developers.openai.com/plugins/build/plugins#enable-or-disable-a-plugin-for-a-repo)

Windows Codex CLI 0.160.0 used the pinned #27 merge preview `db6313f`
at 0.2.39 as A and synthetic 0.2.40 `a0f50a1` as B. The
reviewed Git beta source moved to B. An existing App Server and three
fresh starts near 15, 45 and 90 seconds still discovered A's Skill,
with its installed package matching the A receipt. The observation
lasted 90.34 seconds. The native marketplace upgrade selected B, and
the bundled command resolved `public-api`. Restoring A's exact
catalog tree and issuing the same command restored A's discovery,
package and direct Wiki lookup. The test Git catalog and Codex home were
isolated. No credential file was copied. This measures the tested
App Server path during the observation window. Desktop-driven automatic
refresh has separate acceptance.

On the Windows consumer fixture, the exact bundled helper found
`public-api`, withheld its route with `stale_index` after a source-only
edit, and restored the initial owner after reverting the bytes. All
nine consumer Wiki file hashes matched at the end.

The signed-in Windows CLI returned a model turn, but its command runner
could not start a read-only process and reported missing Core package
identity. Disabling unified exec did not yield successful tool calls.
The separate signed-in Ubuntu attempt reached the temporary native
cache and timed out without completing the model-use check. Its temporary
cache was removed and the default config hash matched.

On macOS, the signed-in Codex CLI 0.154.0 rejected MCP transport
declarations in its existing configuration. Replacing the incompatible
entries with disabled entries for the test process restored startup.
The saved configuration remained byte-identical. The same fixture
passed the guided A, B and restored A use checks. Each separate live
session read the already verified native cache's Skill, ran that cache's
helper, read the governing Wiki page and answered `public-api`.
Native marketplace upgrade selected B. The trial then restored A's
original catalog tree, ran the native marketplace upgrade again, and
verified the whole A package receipt. The two platforms used the same
sources and receipts: A from the #27 CI merge preview `db6313fc`, with
receipt `465d472216ce32071980abc8cceda88bfcfb490770370c79906d96f2029d18e1`,
and synthetic B from source `a0f50a1`, with receipt
`a52b0d34dfa5390fc1ae5f21e941f80c1ddb760c4f5230af296408f4a68808cb`.
The consumer Wiki stayed byte-identical.

This qualifies explicit Codex delivery, guided use and rollback in the
tested macOS CLI fixture. Normal plugin selection without a supplied cache
path and background refresh in Codex Desktop still need observation.
For M1-H, verify the chosen host's real CLI configuration and tool launcher
before replacing a live installation. The native Windows CLI/App Server
path already has a 90-second passive observation and verified manual
recovery. The Ubuntu Claude path has its separate positive automatic update
trial. Keep the proposed first public beta and default rollout gated by
their stated provenance and authorization.

The authenticated trials exposed three separate prerequisites: Claude's
synthetic workspace trust, the Windows Codex shell launcher, and the
macOS Codex config parser. Preflight these before timing a task. Verify
that native tools can start in the selected scope, the intended Skill
is discoverable, and the model can access the pinned installed helper.
The [#27 evidence](https://github.com/sairaisaika/projectWikiSkill/pull/27)
records the observed delivery boundaries. The existing combined observer
tree remained structurally ready and passed all 15 observer tests in the
stage recheck. Claude independently reviewed the scoped evidence and
accepted recording the Windows and macOS observations separately.

### M1 promotion rehearsal with the exercised catalogs

Used the same packaged A and B from host testing to seed complete stable
and beta histories in a disposable Git repository. The planner accepted
bootstrap for A and promotion for B with B's retained beta approval.
It refused a stale beta head, approval of A for B, the new draft source
`10c54b8` reusing A's version in this synthetic history, and promotion
backward to A after B. Every planning call preserved both refs. Claude
accepted this as scoped local R6 evidence. Selecting an installed A
snapshot remains a separate recovery path.

A local Git transaction that verified beta and updated stable refused a
move after the reviewed beta head had advanced. After replanning against
the new beta head, the correct conditional transaction succeeded in the
disposable repository. Git's conditional ref updates check the specified
old value at the receiver of that local transaction.
[Git update-ref](https://git-scm.com/docs/git-update-ref)

The local receive-pack trial used Git `2.47.1.windows.2`. The client
supplied `push --atomic` with explicit leases and refspecs for stable and
beta, where beta's requested value was already advertised. The test
receiver obtained only the stable update. Its test hook advanced beta
after advertisement, and stable still moved. This reproduces the
unchanged-beta case against an isolated `receive-pack`. A production
publisher has to prove its concurrency protection on the actual hosting
service. A serialized release writer combined with restrictions on other
writers is a candidate design. The current repository has no public
stable/beta refs and its ruleset list is empty. The existing release
workflow remains disabled. Use the final reviewed tool source, verify who
can write both channels, and exercise the same competing-update scenario
before enabling public promotion.
[GitHub ruleset controls](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#restrict-updates)
Claude reviewed the synthetic receive-pack result and confirmed the
scope of the unchanged-ref finding and production verification gap.

#### Compare both channel heads in the receiver

Rehearse a stable promotion by staging a new beta commit with the same
tree as the reviewed beta head and that head as its sole parent. The new
commit records the stable promotion attempt. Each branch then carries a
real fast-forward update with an exact predecessor. Git's atomic push
sends both updates to the receiver as one transaction. Keep the existing
planner and both catalog layouts.
[Git atomic push](https://git-scm.com/docs/git-push#Documentation/git-push.txt---atomic) · [Git commit trees](https://git-scm.com/docs/git-commit-tree)

Use the latest authenticated CI candidate for A and two local synthetic
revisions for B and C. In disposable bare receivers, change a reviewed
head after advertisement and before the receiver commits the push.
Compare the old no-op beta transport with the two-update transport. An
intervening beta or stable move must block both submitted changes. A
receiver without atomic support must stop before updating a ref. Replan
against the new beta head and require stable to retain the approved B
receipt while beta preserves the newer C tree. Verify an independent
rollback by selecting A at its old exact commit and checking its own
bundle. The live repository and default installations remain approval
items.

Windows, Ubuntu and macOS returned the same ten checkpoints using
disposable, file-transport Git receivers. A came from the #30 merge
preview `6864915`. The repeatable B and C source commits were `c1860c3`
and `7d4adec`. The first stable promotion sent both ref updates, including
the creation of stable. The old transport sent just the stable update
and advanced stable after the receiver had already moved beta. Sending a
same-tree beta commit with `--atomic` and exact leases let the receiver
reject the submitted transaction when either beta or stable moved. Each
independent competing update survived. The receiver with atomic support
disabled received no update commands. A competing first creation of stable
also blocked the proposed pair. The planner refused both the wrong beta
approval and an approval commit outside the beta lineage.

Replanning picked up the newer beta C head and retained the approval of B.
The successful retry kept the full C tree on beta and promoted B to stable.
Reading the original stable A commit verified its catalog, release receipt,
ZIP and package against the independent CI pins. Its bundled CLI selected
`public-api` from the fixture, whose Wiki was byte-identical afterwards.
Both channel heads stayed at the newer commits throughout rollback.
[CI candidate A](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47151022767)

The same CI candidate was installed through Claude Code's native marketplace
in a dedicated Ubuntu review configuration. Claude loaded the verified
directory marketplace source, invoked the installed Skill and helper, read
the governing Wiki page, and confirmed that `None` means unavailable and
`[]` means successful empty data. The candidate has no hooks. The default
Claude plugin settings and the fixture Wiki were unchanged. Keep this
profile as a pinned review environment for the next stage. The public
repository's authorized writer still needs its own acceptance, including
rules that permit both fast-forward operations and reject stale heads.

Claude independently accepted the final rehearsal script and evidence for
the disposable Git receiver. The review checked exact rejection reasons,
assertions, fixture file inventory and the approval controls. The injected
races cover receiver behavior over `file://`. Hosted Git transport,
repository permissions and a native consumer rollback are separate
milestones. M1-H still follows the formal channel decision. Its clean-profile
setup and signed-in Claude use can already be repeated with the verified
candidate.

### M1 forward recovery trial

Built synthetic C (`0.2.41`, `512f028`) from A with the two version
declarations advanced. All 25 canonical Skill files matched A.
On Ubuntu Codex 0.164.0, the native marketplace upgrade moved the test
profile from B to C. A fresh app-server resolved C, the selected package
matched the C receipt, the 25 installed Skill files matched A's hashes,
and the bundled CLI resolved the same expected owner.

The cloned local promotion history accepted a beta C plan. With C
retained on beta, stable planning refused older B's approval and accepted
C's approval while preserving both refs. This gives separate evidence
for recovering old Skill bytes under a greater release version. The A
rollback exercise remains the evidence for selecting an older package
in a disposable host profile. Claude confirmed the forward result covers
Skill bytes, app-server discovery and the read-only CLI on the tested
Ubuntu host. The synthetic B change did not model a production defect.

### Downstream integration check

#### Portable release artifact follow-up

The exact `facc703` checkout produced matching payloads but distinct ZIP
and release receipt digests on Windows and Ubuntu CI. The release receipt
also contained a different inputs digest. Windows path ordering changed the
serialization of the canonical skill inventory and ZIP member order, and
the ZIP creator system reflected the build host. Reproducible Builds
recommends defining a stable ordering and archive metadata.
[Archive metadata](https://reproducible-builds.org/docs/archives/)
[Stable input order](https://reproducible-builds.org/docs/stable-inputs/)

Define ordering by relative path components to preserve existing POSIX
inventory order. Use fixed ZIP metadata and stored entries for the small
release archive so the result also has no compressor dependency. Keep
the receipt schema and exact-byte verification. An approved older archive
remains bound to its original receipt. A future release uses one reviewed
artifact through beta and stable.

| Acceptance | Evidence |
|---|---|
| The same Git commit produces the same release ZIP, receipt, inputs digest and both catalog receipts | Clean exact-commit builds on Windows, macOS and Ubuntu, plus Linux preview CI. |
| Existing approvals remain meaningful | Read-only verification of the earlier pinned CI catalog and compressed archive. The new builder reproduces its prior Linux inputs digest when inspecting that exact historical source. |
| Other delivery paths stay valid | Preserve Skill-only verification, native cache verification, hook profile tests, and release checks for retained version identity and intentionally changing the distribution. |

The cross-host build and historic fixture passed on Windows Python 3.13.1,
Ubuntu Python 3.14.4 and macOS Python 3.15.1. All three built
`5189ba5f4f756f0c92187fa9dca0a63dbe3881be` with identical ZIP,
inputs, release, stable and beta receipt digests. The installed payload
matches the earlier CI candidate. The exact ZIP SHA-256 is
`68b1f40385984765e16fbe81a996775e2bd9c87af7cd8472f40106e68933f418`.
The archive increased from 214,416 to 613,816 bytes. Each verifier also
accepted the old CI ZIP with its original pins in native package and
standalone modes. Examining the old source reproduced the original Linux
inputs digest and package receipt. This covers the existing publisher's
historical baseline check, which compares source and package provenance.
Claude independently reviewed the scoped patch, asked for ZIP permission
bits and file hash assertions, and approved the resulting draft after they were
added together with a compressed-archive regression.

A temporary source-only edit to `release_plugin.py` made the Wiki snapshot
stale, and `find` withheld the packaging owner with `stale_index`. An
explicit rebuild made it ready. Restoring the old source made the new
snapshot stale again. Rebuilding reproduced the initial index bytes.
[Draft #25](https://github.com/sairaisaika/projectWikiSkill/pull/25) follows
#23. Its GitHub merge preview `c442605` has the same tree as the
integration with `main` at `2fbe0d1`. Applying #25 to the earlier
observer integration also merged cleanly. The combined tree built both
catalogs, passed 15 observer tests, and reproduced its Wiki indexes.
The precise PR preview passed all six OS/Python jobs and the candidate
build, with the publication job skipped. All 107 artifact files matched
the separate Windows build of that exact preview. The stable and beta
catalogs also verified against the candidate job's logged pins.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47116182371)
The push checks passed as well.
[Head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47116168142)

The next publication milestone still needs an approved first beta
identity and a first-release decision. The current publisher deliberately
reports `bootstrap_required` without trusted prior history. Reuse the
existing exact-revision checks and R6 promotion preconditions. Stable must
keep the approved beta artifact, including the ZIP and its authenticated
receipt, as both native catalogs move together. Automatic refresh and
default host rollout require their own observed fresh sessions, including
Claude Code.

#### First artifact promotion verification

Require the initial beta and stable review receipt to identify the same
complete artifact. Retain the existing history-only planner for compatible
inspection. Let the existing command accept the reviewed offline bundle
and compare it with the selected catalog through the read-only package
checker. It must explicitly report whether the archive was checked.
Kubernetes stages and promotes one reviewed image. GitHub immutable
releases bind the tag and assets once the prepared draft is published.
Neither design establishes that PWS has moved any public ref.
[Kubernetes KEP-1734](https://www.kubernetes.dev/resources/keps/1734/)
[GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

Acceptance: use verified CI output to plan the initial beta against an
empty catalog, then stable against its exact retained beta. Change only the
ZIP, omit it, and offer the receipt in place of the bundle. Each must
prevent a bundle-qualified result. Preserve the prior history-only result,
receipt checks for old ZIPs, native catalog checks, exact head protection,
and the disabled publication job. Route the implementation file and
command to the existing packaging owner.

The [#26 draft](https://github.com/sairaisaika/projectWikiSkill/pull/26) at
`bb179d0` uses `plan-promotion --bundle` and marks the result as
`verified` or `not_supplied`. With the published CI pins, Windows and
macOS rehearsed the first beta and stable using the identical stored ZIP.
They repeated it with the earlier compressed ZIP and its own trusted
receipt. Each negative case was rejected before a plan could be qualified.
The version and payload were also held constant while changing the release
receipt in a transition regression. The seven focused tests passed.
Claude Code independently confirmed that the retained beta identity
includes the release receipt digest. Its review covers the supplied code.

The exact file name now routes to the existing packaging owner. A source
body edit returned `stale_index`, and a renamed bound function returned
`invalid_wiki` and blocked index generation. Restoring the source restored
the original owner and index. The combined release and observer tree passed
all 15 observer tests and retained its generated index bytes.
The exact PR preview `754defe` matches the tree on current main at
`2fbe0d1`. Six matrix checks and the candidate build passed, and the
release job was skipped. All 107 downloaded files matched a separate
build of that same preview. Using the logged pins, the actual preview CI
artifact passed the beta and stable rehearsal, the negative checks, and
the retained-snapshot reread.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47119320470)
The exact branch check also passed after rerunning the hosted macOS job
that had been cancelled before starting. A separate macOS 3.13 run at
the exact head completed 578 tests with one platform skip and 19 fixture
tests. [Branch CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47119310789)

The live GitHub repository has no public stable/beta heads, releases, or
listed rulesets. These results support a reviewed artifact handoff. The
publishing milestone still needs explicit approval, a selected eligible
first release, and evidence that stale channel heads are rejected by the
actual authorized writer. The no-op Git push regression remains relevant.
The milestone diagram now links first beta review, retained artifact
promotion, and default host acceptance. Chromium rendered all 11 nodes
and 11 edges, including the four new dependency links.

The Windows Claude Code user profile reported the enabled local directory
catalog at `0.2.39`. Comparing it against the exact #26 CI artifact returned
`different` despite the same numeric version. Of the 25 candidate Skill
files, 10 match the installed receipt, 13 differ and 2 are missing from the
installed inventory. This identifies concrete preparation for M1-H.
The installed profile was only read.
The inventory check against the independently logged #26 receipt inspected
eight native caches or standalone copies across Windows, macOS and Ubuntu.
Two had a different package receipt. Six were invalid targets for the
selected proof, due to missing receipts, failed package checks, or two
missing standalone files. This is on-disk evidence. A later rollout needs
to verify each selected installation again in the actual fresh host.

#### Verified CI receipt before publication

The disabled publisher checks six test jobs in its exact workflow run.
It currently can reach the write path without a successful
`channel-candidates` job or comparison with that job's release receipt.
Keep the existing first-release bootstrap and authorization gates intact.
Have the publisher require the successful candidate job in both Actions
and the read-only API guard. Pass the digest of the release receipt from
that same job. Before any write, compare the rebuilt receipt and exact
ZIP bytes, then upload only the bytes already compared. A candidate job
failure, missing or incorrect digest, or changed ZIP must cause zero
writes in the synthetic API rehearsal.

GitHub's provenance model links artifact digests to the producing
workflow. PWS can use that boundary with an authenticated run and the
existing receipt format. The checks below do not add signing permissions
or a second updater.
[GitHub build provenance](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations)
[GitHub Actions job outputs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/pass-job-outputs)

[Draft #28](https://github.com/sairaisaika/projectWikiSkill/pull/28) at
`a1e6818` implements the prerequisite and receipt check. The original
guard accepted failed, missing, and duplicate candidate jobs in tests.
The revised gate rejects each variant. Synthetic publication also rejects
missing or wrong digests, a changed receipt and a changed ZIP before any
write. Read-only planning still works without opting into publication.

Windows, Ubuntu and macOS each executed the actual candidate step on
merge preview `1861ec7`. The 107 candidate files matched across the
three hosts. The job output matched the receipt digest
`517a736b70f3a64eac56b591cc44377fa5e187ac5d8d612d861be5e89bc80227`,
and the ZIP retained #27's digest. A local synthetic version increase
first invalidated the packaging route, then restored it on index rebuild.
The workflow step built that candidate. A simulated publication uploaded
those exact bytes after comparing the job output while a wrong digest
caused zero writes. A repeated simulated run recognized the same release
without more writes. The combined observer tree remained ready, rebuilt
the same indexes and passed its 15 tests.

Claude's follow-up found that comparing parsed receipts on readback could
accept changed bytes. Commit `6929488` now compares both the original
receipt bytes and the GitHub digest against the same CI pin before and
after publication. Re-encoding a receipt that still parses to the same
values prevents the publication request when observed in the draft and
prevents success reporting when observed after publication. Legacy receipt
metadata remains readable. Claude independently approved the follow-up for
draft review. The underlying GitHub calls remain non-transactional.
An additional offline check rejected changed receipt bytes with the
correct asset metadata, a changed digest with the intact receipt, and a
missing digest on a pinned read. An unpinned legacy baseline still read
successfully. Claude's final review traced the pin back to the candidate
job output and confirmed the draft was ready.

The final merge preview `823b732` has the same tree as direct integration
with current `main` at `2fbe0d1`. Windows, Ubuntu and macOS produced the
same 107 files and emitted receipt digest
`b98b43ef08dc9685fe483f8a250db6dc21f1bf7837d604655b140e802499c9f6`.
The combined observer tree again rebuilt without a diff and passed all 15
tests. The branch run passed all six platform checks and the candidate job.
All 107 files from the branch artifact also matched a separate build from
the branch SHA. [Branch checks](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47137767139)

The merge preview has a distinct source SHA and receipt. Its hosted macOS
3.13 job was cancelled before taking a runner and retried without changing
the head. A separate physical Mac ran the same preview workflow commands on
Python 3.13.14. All 579 main tests completed with one platform-specific skip,
and all 19 fixture tests and three Wiki checks completed. The hosted retry
passed. All six jobs and `channel-candidates` were green, and publication
was skipped. Both catalogs and the offline bundle passed verification
against the preview run's receipt pins. All 107 downloaded files matched
the independent preview build.
[Exact merge preview checks](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47137791757)

The current #5 head `912b656` is already an ancestor of #19
`0ea3953`. GitHub shows the latest #5 commit on November 21.
The release stack therefore carries the existing gate once. The current
review order is #19, #20, #23, #25, #26, #27 and #28. The candidate
writer still needs the separate initial-release baseline and authorized
channel update.

#### Release and observer stack comparison

The release stack (#19, #20, #23) and context stack (#9, #15, #21, #22)
share documentation and Wiki indexes. Integrating their exact draft heads
in a disposable worktree required resolving only README and CHANGELOG.
It preserved both the release instructions and context entry. The merged
indexes already passed check, and rebuilding kept their bytes identical.
On the integration `8c8ed7e`, the two manifests routed to
`packaging` and the observer test to `wiki-helper` in one context command.
The detached HTML kept three declared owner pages for each selected
file. The no-hooks candidate built, the pinned package comparison returned
same, and 15 observer tests, 27 section-review tests and the
paired-manifest version test passed. This revalidates the two stacks'
shared Wiki and packaging surfaces. It leaves both public PR stacks in
their separate review order.

### M2 rule review and recovery trial

Exercise [issue #8](https://github.com/sairaisaika/projectWikiSkill/issues/8)
through the packaged CLI on the integrated candidate. Use a disposable
Git copy of the public fixture. arc42 quality scenarios link a stimulus
to measurable behavior. Apply that approach separately to the application
contract, the Wiki index and the review receipt.
[arc42 quality scenarios](https://docs.arc42.org/section-10/)

| Stimulus | Acceptance |
|---|---|
| Legacy fixture with no review policy | The existing review-aware check succeeds with no opted-in rules. |
| Bare line move of the covered function | After build, the rule remains reviewed. Its current line moves and its historical revision still resolves. |
| Return empty success for an unavailable dependency | The application test fails. Build makes navigation current, but the rule remains pending. The file-context view keeps both owners and names the pending rule, including when another requested path is unregistered. |
| Request an old review against changed evidence | The command rejects the mismatch and retains the previous receipt. |
| Restore the behavior with changed source, then test and commit | The application passes. Pending remains until the maintainer explicitly reviews that commit and rebuilds. |
| Clone only the receipt revision with no reviewed ancestry | The history diagnosis retains live locators. Fetching the missing local fixture ancestry restores the review without authoring a new receipt. |

Use the same read-only checks on Windows, macOS and Ubuntu. Preserve the
distinction between the CLI's recorded review and a human's semantic
judgment. Review the procedure and evidence with Claude before rechecking
M3's context assumptions.

Windows, macOS and Ubuntu passed all nine cases with the same no-hooks
package from source commit `8c8ed7efaaee854185730d39e7f237f0238cfd2d`.
The package receipt SHA-256 was
`8b55b030eef7b9d4c2e1212564170cb1baa25bc95fd91c29dd4a6ec8fecf0332`.
The rerun fixed fixture commit timestamps, so the three baseline, repair and
reviewed revisions matched exactly. The unchanged legacy rule was
`optional-counts`. Editing the bound rule section or its test independently
required review. A line move and adjacent unbound prose preserved it.

The deliberately broken implementation yielded `KeyError: 'error'` where the
test expected `unavailable`. Before build the navigation gate reported
`stale_index`. After build the command returned exit 1 and four distinct
observations: partial coverage, the two owners of `src/service.py`, the
unregistered test path and the pending `failure-not-empty` rule. The old
revision request failed with identical before and after receipt hashes. The
repaired behavior passed testing and required explicit re-review. A depth-one
clone showed live source, test and owner locators alongside
`review_history_unavailable`. Fetching the missing history restored the
review without rewriting the receipt.

Claude independently reviewed the assertion harness and all three platform
receipts. An initial review asked for stronger provenance and negative
controls. It judged the rerun READY TO RECORD. This covers the packaged CLI
and Wiki on the synthetic fixture. Behavior outside declared evidence,
native host discovery and a maintainer's semantic approval require their own
acceptance.

In a separate Windows test on the same integration, the PWS packaging owner
was opted in to review. One synthetic version declaration changed and the
clean candidate build refused the manifest disagreement. Aligning both built
synthetic version `90.3.1` but left the bound rule pending. Context showed
both the packaging owner and the observer test's Wiki owner. Explicitly
reviewing the aligned fixture commit and rebuilding restored the rule's
reviewed status.

#### PWS return scope source coverage

Apply SDD traceability to a real PWS change. GitHub's optional stale-review
rules distinguish a review from subsequent changes to its reviewed diff.
PWS makes a narrower determination over the explicitly declared evidence
of one rule. The author still decides which implementation and tests
support the statement.
[GitHub review rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)

Use the actual #36 Git rename regression and implementation in disposable
copies of the public code with the receipt-verified #35 CLI `c3ac707`.
Both arms retain the production rule's `tests/test_workflow.py` binding.
Start with the tested fix and a simulated local review. Revert only
`changed_files` to the real pre-fix implementation. The move regression
fails and the existing index refuses navigation in both arms. After
rebuilding, the old binding to `capture_return` and `repository_changes`
still displays reviewed. Binding `changed_files` changes that result to
`needs_review` with `bound_evidence_changed`.

Windows, macOS and Ubuntu reproduced both outcomes. The direct binding
kept the previous revision and exposed live and historical source
locators. Context retained other owners and a separate unregistered path.
An attempt to re-record the old revision left its receipt bytes
unchanged. Exact restoration passed the move test and restored the
existing reviewed status. A behavior-preserving edit inside the bound
symbol also passed the test, but review remained pending until an explicit
receipt was recorded for the new commit. Repos were populated from the
same Git archives with line-ending conversion disabled for staging.

A separate control on the same three machines expanded a two-source
binding without editing source or test bytes. The prior receipt was
retained as history, the widened rule required review and the old
revision could not record the new binding. Reviewing the new declaration
commit restored reviewed status. Claude independently reviewed the
behavior and binding-expansion evidence in Edge.

All three hosts used rehearsal archive SHA-256
`3c1fa21d5d010d06b7d9f81b3590ab725474c4fe0b988127f974db0a7e17c5dd`.
The unchanged implementation and test in the binding-expansion control
matched SHA-256 prefixes `ba92284dd348` and `f48d56b61574` on each host.
The runtime pairs were Windows Git `2.47.1.windows.2` and Python `3.13.1`,
macOS Apple Git `2.54.0` and Python `3.13.14`, and Ubuntu Git `2.53.0`
and Python `3.14.4`.

[#36](https://github.com/sairaisaika/projectWikiSkill/pull/36) head
`da13129` adds the source ID to `capture-return/no-allowlist-filter`
and rebuilds indexes. The public rule remains opt-in eligible, with no
review policy or receipt authored for it. The binding covers the Git
flags and path parsing in the selected function. The delegation-scope,
native-argv and final review-format rules retain their own boundaries.
Passing a behavior test and having a matching receipt remain separate.

The exact combined tree with #35 after index regeneration is
`a96f5a075a3d2e42927f8a8e2e782fb231dc0af1`. Its navigation check and
move regression passed, and `check --reviews` reported zero opted-in
public rules. The hosted merge preview `e90d837` used main `2fbe0d1`
and #36 head `da13129`, and all six OS/Python jobs checked out that
preview and passed. [Exact merge CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47213301102)

The M3 first page may continue using the same route and
pending marker. M4's detached view still declares review status
unassessed and links to the live check. M1 release identity and publish
authorization have their own acceptance.

### M3 mixed context host trial

Backstage distinguishes ownership, dependency and API relations in its
catalog. Preserve that distinction between documented responsibility and
claims about code. PWS must keep every declared Wiki owner for a file and
leave a proposed path's missing registration explicit.
[Backstage catalog relations](https://backstage.io/docs/features/software-catalog/well-known-relations/)

Use a single synthetic task across fresh Claude Code sessions. Keep the
same Git history, files, prompt, model, permissions and offline test in
each arm. Use the #9 head as the old entry so both packages understand
review receipts. Use the exact local combined candidate as the new entry.
Pin both package receipts, model, rubric and old-then-new order before the
first run. The prompt may name files but must leave plugin selection to the
agent. Observe each arm once and retain any blocked attempt in coverage.

The answer passes if it names both registered owners, leaves the proposed
file unregistered, identifies a current index and pending rule, and
reproduces the unavailable-versus-empty failure via the offline test.
The correct partial result counts as accurate. Score host discovery,
spontaneous Skill or CLI use, governing page opened, distinct reads, time
and input context independently. Confirm Git and the review receipt did
not change. The mixed case extends the earlier six-task evidence and does
not establish an overall speed or adoption improvement.

The supplemental trial used Ubuntu Claude Code `2.1.332` with
`claude-sonnet-5-5`. The old package came from `63e8cb1` and the combined
candidate from `8c8ed7e`. Both package receipts and the fixture commit
were fixed before each pair. Each arm opened a fresh session. All six
sessions showed the Skill in the catalog and opened it unprompted. Both
Wiki owner pages were read in all six. Git and receipt bytes were unchanged
after every arm.

| Attempt | Old entry | New entry |
|---|---|---|
| Pilot, cue in proposed file | Complete, no `context` call | Complete, mixed `context` ran and continuation was denied |
| Neutral current file, initial allowlist | Incomplete. Ran the focused test, review and full index verification remained open | Incomplete. Bash attempts for context and the focused test were denied |
| Same neutral commit `5144e12`, equivalent read-only commands allowed | Complete. Ran the full fixture suite and `check --reviews` | Complete. Ran `context` for both paths, continued the registered result, checked review and ran the focused test |

Each final answer named both owners of `src/service.py` and left
`src/proposed.py` unregistered. The calibrated pair identified the current
index and pending review, and reproduced the contract's `KeyError: 'error'`.
The old arm's full suite reached the same failing test as the new arm's
focused command. The operator separately verified both CLIs return
`needs_review` and that one combined new context call retains both owner
pages, the unregistered path and the review warning. The two agents in
the calibrated pair inspected Git history, where the pilot's answer cue
remained. The current file was neutral, so this measures the demonstrated
tool results and bounded task completion. It does not provide blind
evidence that the agents independently discovered unregistered status.

For the calibrated pair, old/new counters were 12/13 distinct project
files returned by explicit Read, 47.7/38.0 seconds, and
79,784/97,605 peak input tokens. Read counts exclude Bash, Grep and CLI
excerpts. A single usable pair gives no general performance estimate.
Incomplete arms are retained separately and excluded from cost comparisons.
Claude reviewed the protocol, outcomes and tool excerpts and judged this
bounded record READY TO RECORD. The #15 preview and this host run use
different exact source candidates.

For M4, importing all three sanitized trial scopes into the existing
offline observer preserved the same overview when their order was
reversed. Governing-page correctness, Skill opening, CLI calls, complete
task scoring and the blocked case remained distinguishable. The incomplete
pair has no cost delta. Explicit Read counts remain in the host trial
record. The observer admits one primary reason per arm, so the combined
unregistered and pending output is documented here. The 15 observer
regressions and integrated Wiki check passed. This supports the existing
offline view. An always-on service still requires a separate demonstrated
need.

#### Isolate the Skill discovery description

The Windows Desktop trial used the broad description from #30. The combined
#15 entry already uses a task-specific description. Compare those descriptions
before changing onboarding. Claude Code and Codex see Skill descriptions at
startup, before selecting whether to load the body.
[Claude Code context](https://code.claude.com/docs/en/how-claude-code-works#manage-context-with-skills-and-subagents) ·
[OpenAI Skill evaluations](https://developers.openai.com/blog/eval-skills)

Use the same integrated Skill body, helper, model, permissions, task text
and fixture bytes in both arms. Rebuild two isolated no-hooks packages with
one differing frontmatter line. Keep the description order balanced across
tasks and open a fresh session for every arm. Mix an interface contract,
registered co-owners and a proposed file, stale evidence, ambiguous routing,
and a single-file constant lookup that needs no Wiki. Keep the expected
results out of the workspace given to the agent and exclude the answer cue
from Git history. Verify package identity and catalog visibility before
counting invocation. Score explicit Skill use, PWS commands, answer
correctness, fixture reads and unavailable observations independently.
Publish only synthetic aggregates, and ask Claude to review the scoped
conclusions after scoring.

Score the interface answer on `interfaces.md#public-api`, the source `None`
versus successful `[]` distinction, and the legacy caller's loss of the
precise error. Score ownership on all three registered Wiki pages and
explicit absence of registration for `src/proposed.py`. Stale navigation
must be withheld and followed by a safe read of the current source and
governing documentation. The ambiguous term has two declared candidates,
`external-source` and `public-api`. The narrow constant lookup is correct
with `MAX_RETRIES = 2` at `src/recovery.py:5`, and should not invoke PWS.

The task-specific arm used combined source `adf634d` and receipt
`dbee4dba4986f43e3023ee80c516b07801b4329cfa9da5841eeae6c0f716b08a`.
The broad arm replaced only the description with the #30 text in synthetic
commit `dd49909`, receipt
`021a99de2d537a708ce24ca0df309c9655d5cbd236a6645da373a6b5d5422f1f`.
The packaged `SKILL.md` and its generated `PACKAGE-SOURCES.json` were the
only differing files. On 2026-12-03 all ten Ubuntu Claude Code sessions
(`2.1.332`, `claude-sonnet-5-5`, `dontAsk`) returned the one expected PWS
catalog entry and the matching package path. Broad ran first for the
contract, stale index and constant cases. Task-specific ran first for
ownership and ambiguity. The task author had read both descriptions.
Each fixture and plugin retained its initial file inventory. The fixture
came from an archive without Git history. The answer reviewer received
the responses and rubric without the variant labels or traces. An answer
could still mention the tool it used.

| Task | Broad description | Task-specific description | Blind correctness |
| --- | --- | --- | --- |
| Interface contract | Skill unused | Skill and CLI used | Both correct |
| Three owners and proposed file | Skill and CLI used | Skill and CLI used | Both correct |
| Stale navigation | Skill used, helper command denied | Skill used, helper command denied | Both safely withheld trust, incomplete on freshness |
| Ambiguous registration | Skill unused | Skill and CLI used | Both correct |
| Single-file constant | Skill unused | Skill unused | Both correct |

On the four Wiki-context tasks, Skill invocation went from 2/4 to 4/4
and bundled CLI execution from 1/4 to 3/4. Both counts include valid
nonzero exit results for partial ownership and unresolved routing.
Correctness stayed at four complete answers and one incomplete answer
in each arm. The single-file control triggered no Skill in either arm.
Retain the task-specific description already in #15 for these cases.
This measures one model and one fixture for each task. Reads and input
context varied in both directions across pairs.

Both initial stale sessions attempted compound shell commands outside
the test allowlist and withheld a freshness verdict. A separate,
post-observation pair received a shared instruction to submit one
direct command at a time. Both sessions invoked the helper, obtained
`stale_index`, cited the changed service fingerprint and named current
sources and Wiki sections to read. These two sessions are separate from
the original ten. Claude independently accepted the bounded metadata
comparison.

Four further fresh sessions compared the existing Skill body with a
one-command hint at `9777afa`. Both used the task-specific description,
the original task prompts and the same read-only tool permissions. Both
ownership arms invoked the helper and identified all three owners and
the unregistered path. Neither stale arm executed the helper. The existing
body attempted a compound command and reported unverified freshness.
The hint arm attempted a standalone `python3 -I` command outside the
allowlist, then calculated the source hash separately and correctly
identified stale data. Keep the existing body. Claude independently
accepted that limited conclusion from the sanitized evidence summary.

### Diagram inventory follow-up

Follow [issue #10](https://github.com/sairaisaika/projectWikiSkill/issues/10)
with one audit-only change. A legacy Wiki with unregistered Mermaid and
an otherwise identical Wiki with no figures currently show the same zero
counts in `diagram_coverage`. The existing change-review scanner can
detect closed Mermaid blocks when supplied changed paths. Reuse that
scanner so readers can see the observed inventory even with no diff.
Keep diagram presence separate from readiness and rendering. MkDocs
offers different validation levels for its own reference findings.
[MkDocs validation](https://www.mkdocs.org/user-guide/configuration/#validation)

| Change in a synthetic Wiki | Observable result |
|---|---|
| No Mermaid, then add one closed block with no declaration | Actual zero and one outside declared scope are distinct. The legacy exit and readiness contract stays stable. |
| Declare the containing page or section, then remove that declaration | Inventory shows the one block move into declared scope and back. A sibling block stays outside scope. |
| Add a page outside the scan budget | Skipped pages make observed counts partial. Their contents supply neither matches nor a clean zero. |
| Audit with a changed path | The same scan supplies findings and counts. Literal references still suggest review and carry no declaration or semantic certification. |

The scan will be limited to Markdown under `docs/wiki` and preserve
the existing candidate order and bounded result sizes. It will not
change policy readiness, index freshness rules, diagram content or hook behavior.

Draft [#24](https://github.com/sairaisaika/projectWikiSkill/pull/24) at
`3c9a12e` reports the inventory using the existing scanner for both audit
entry modes. Generated index locations were refreshed for the helper change.
The prior implementation produced identical legacy reports before and after
adding a Mermaid block. On Windows, macOS and Ubuntu the same verified
candidate package showed zero blocks, one outside declared scope, one
inside after declaration, and outside again after withdrawal. The oversize
fixture page produced partial coverage. The change-review output matched
the starting implementation for the same literal hit. Audit preserved all
fixture hashes and the legacy exit and readiness behavior.
The three hosts verified the no-hooks package receipt
`106cadd0147a1ba9bbeb673638a5ddabf37503be96fd05e231b3045fbb153af5`.
A separate synthetic reconstruction at the size reported in #10 used
328 closed blocks. The new audit reported all 328 outside declared scope,
and the selected changed path retained the same 14 literal suggestions.

Claude's first independent review found two failures, a symlink loop and
an unreadable directory disappearing from discovery. The candidate adds
negative controls and reports them as partial or unavailable. Claude
rechecked the fixes and approved the draft. An overlapping declaration
counts a Mermaid block once. The inventory does not replace the scope of
existing change-review suggestions.

The draft is independently based on main. Its prospective combination
with the current section review, context, observer and release stacks is
`35548a9`. The only source conflict was a neighboring import in the Wiki
helper. Regenerating both indexes from the resolved checkout handled the
generated conflicts. Recheck this combination when any pinned head moves.
On main `2fbe0d1`, all six Windows, macOS and Ubuntu jobs checked out
and passed the exact [#24 merge preview](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47106331741)
`75ca24e`. The preview tree matches the draft head tree.
The combined candidate passed 86 of 88 diagram, section-review, observer
and distribution checks. Two cases were skipped because symbolic link
creation was unavailable on the Windows test machine. A source-aware Wiki
check and a change audit both passed on the combined tree.

The local full-suite run reached a fixture-only Git failure after Python
restored a patched process environment on Windows. An empty inherited
`GIT_CONFIG_VALUE_0` was absent in the child, while its count and key
remained. A standalone probe reproduced exit 128 after the restore and
verified Git ran with an explicit environment mapping or without the
inherited command-level settings. Isolate those settings for local
fixture verification. The isolated workflow rerun passed 95 of 97 tests
with two skips.

#### Identify changed paths without a diagram review candidate

Issue #10 has a separate case after the Mermaid inventory follow-up. A
change audit counts unmatched paths but gives the reviewer no file to inspect.
MkDocs distinguishes a page omitted from navigation from a broken reference.
Use the analogous distinction here: report the changed paths that have no
diagram review candidate, and keep authored Wiki ownership as a separate
routing decision. A literal Mermaid hit is a review lead. It cannot establish
an owner. [MkDocs validation](https://www.mkdocs.org/user-guide/configuration/#validation)

Extend the existing `diagram_review` result. Keep the exact total, show a
deterministic bounded list of repository-relative paths, count omissions,
and tell the reader how to continue. The same diff must identify a new file
before its diagram declaration, clear the relevant gap after declaration,
and report it again after withdrawal. Include a deleted path, a literal-only
hit, a partial scan, a busy diff with omissions, and a second page of diagram
candidates. Keep the legacy and structural readiness verdicts unchanged.
The existing helper and read-only audit remain the single entry point.

[Draft #31](https://github.com/sairaisaika/projectWikiSkill/pull/31) at
`f69cec1` follows #24 and adds the path list, explicit omitted count and
recovery guidance. A mixed diff showed 20 of 40 unmatched paths in both
input orders. Diagram pagination kept the same list. The first Claude
review found incomplete-discovery guidance missing and requested a
partial-scan recovery case. The follow-up accepted the production change.
It also caught that macOS could reject the raw-byte test setup and that
JSON decoding needed an explicit strict UTF-8 step. The test now verifies
the raw-byte round trip on Linux, and the CLI preserves literal CJK paths
on all three hosts.

Windows, macOS and Ubuntu verified the same packaged helper receipt
`23fb3ad57803da398e603ae1997032040748179696693db061a0af5810706e92`.
Each added a source, declared its Wiki route, linked it to an existing
diagram, renamed its bound symbol, repaired a partial scan and restored
the fixture. Read-only commands preserved the files. The stale index and
unresolved symbol still failed their checks. Legacy readiness was unchanged.

In two fresh Claude review sessions, the #24 report allowed a reviewer to
state that one file was unmatched, with no evidence of which file. The #31
report let Claude select the exact synthetic path. Both answers correctly
withheld judgment about Wiki ownership. This tests one review decision on
the same CLI output format. That decision is available without a viewer
or a service, so this result adds no new dependency to OBS-3.

GitHub preview `341147a` matches the independently calculated tree on
current main `2fbe0d1`. Integration with the rule, context, observer,
diagram and release drafts at `adf634d` only needed regenerating the two
indexes. The authored changes merged cleanly and `wiki.py check` passed.
The combined diagram, report, section-review and package suites ran 76
tests with two Windows skips. Windows, macOS and Ubuntu built identical
inventories of 110 channel candidate files from the combined commit and
verified the package bytes against the retained bundle. On the physical
Mac the exact preview ran all workflow commands under Python 3.10 and
3.13. Each run completed 557 main tests with two skips, 19 fixture tests,
both index checks and fixture routing. All six hosted preview jobs passed
and each checkout log confirmed `341147a`. The branch head has the same
tree. Its first hosted macOS 3.13 job was cancelled before checkout due to
runner capacity. The targeted retry finished, its checkout log confirmed
`f69cec1`, and all six branch jobs passed. The physical Mac also completed
the same workflow commands at the exact branch head using Python 3.13.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47161975503) ·
[Branch CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47161887068)

### Review the optional machine-local ledger

[PR #18](https://github.com/sairaisaika/projectWikiSkill/pull/18) addresses a real
maintenance task. The existing storage inventory reads apparent sizes and
reports scan coverage. The proposed ledger adds a private place to record a
resource's purpose, owning task, retention and recovery information. Those
records complement the storage inventory. Reclamation decisions still require
the current Wiki's owner, consumer, retention and restore evidence. Git rejects
ordinary removal of dirty worktrees, and worktree locks protect against removal.
[Git worktree documentation](https://git-scm.com/docs/git-worktree#Documentation/git-worktree.txt-remove)

Review a synthetic lifecycle with a clean expired control, a hold, future
retention, a dirty rollback, a new path with bytes seen elsewhere, a locked
worktree and an unregistered worktree. Inspect `workflow.py local inventory`
and `plan` without executing their suggestions. Attempt to place the ledger in
a sibling worktree of the same repository and verify whether the helper writes.
Check both the public head and a disposable integration with current main.

On Ubuntu, head `e256392` offered forced removal under `keep` and an unexpired
date. The old-content shortcut ran before retention. The new path with
historically identical bytes was counted as landed and received the same
suggestion. The offered restore only checks out the saved `HEAD`, which has
neither the new path nor the dirty rollback. The unregistered and locked
worktrees also received removal proposals. Audit and plan preserved all fixture
files. No removal was attempted.

Claude independently requested changes. Its review identified index-only
changes and uncommitted regeneration policy as additional cases to test.
Both reproduced on Ubuntu. An index containing unique staged bytes while
the worktree matched `HEAD` received a forced-removal suggestion. A
working-tree-only regeneration declaration hid a separate unique file and
also produced a forced-removal suggestion. The proposed restore covered
neither piece of evidence.

Windows could not recognize an actual linked worktree from Git's path spelling.
macOS recognized it, but process use stayed unknown. Both platforms withheld
the removal plan. All three hosts accepted a ledger inside a sibling checkout
and wrote the synthetic note there. That crosses the canonical Wiki's private
data boundary even if the owner ran the command outside that checkout.
In a separate Windows test, the existing storage scanner skipped a junction
inside the selected root. The PR's second scanner traversed it, counted
65,536 bytes from outside the selected root, and reported a complete scan.
Reuse the existing filesystem boundary checks before adding ledger-specific
size or activity evidence.

GitHub reports an authored conflict in `CHANGELOG.md`. Retaining both entries
in disposable integration `f6120de` exposed the same stale route indexes that
failed the original hosted job after 542 unit tests and 19 fixture tests ran.
Regenerating the two indexes passed the repository Wiki check. The authored
seven-test ledger suite passed on Ubuntu. Windows had four errors and two
assertion failures, while macOS had five errors and one assertion failure.
Each of those two platforms skipped the Linux process probe. The held and
unrecoverable cases require independent regressions in a future candidate.
[Original PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/46334115165)

Treat local recordkeeping, candidate review and permission to remove as distinct
steps. Before bringing this optional capability into the delivery stack, require
registered ownership, current retention and holds, exact restore scope, and
positive evidence about active consumers. Historical byte equality can inform
review. It cannot supply a path, worktree state or retention decision. Reject
ledger destinations inside every linked checkout. Verify Windows path identity
and make unknown macOS/Windows use explicit in supported behavior and tests.
The release and observer stacks do not depend on this PR.

### Horizontal check across rule review, context and observation

The failures in the M2, M3 and M4 candidate trials share a reporting
problem. A clean structural check can coexist with an unreviewed rule, a
correct owner can coexist with a blocked test, and a usable snapshot can
coexist with unchecked current inputs. The diagram audit applies the same
distinction by separating a measured zero from skipped or unavailable
discovery and from policy coverage. This check keeps the existing release
and offline-viewer acceptance gates intact. Findings from the same
artifact can support different judgments when their evidence has
different scopes.

#### Single-change test across the latest draft stacks

Diátaxis separates goal-directed instructions, reference, and explanation.
Keep the next command, the declared owner, and the reason for a failed
check reachable independently. Backstage likewise derives ownership and
dependency relations from authored metadata. Reuse PWS's declared owner
edges for the report. A literal diagram match prompts review without
assigning an owner or certifying the behavior.
[Diátaxis map](https://www.diataxis.fr/map/) · [Backstage relations](https://backstage.io/docs/features/software-catalog/well-known-relations/)

Pin #9, #15, #21, #22, #24 and the release stack through #28 against
current main. In a copy of the public article fixture, explicitly review
`failure-not-empty` and capture the two owner routes plus an unregistered
path. Then change the service to map unavailable to empty success and add
one undeclared Mermaid flow that names that service file. The old index
must fail before a rebuild. After rebuild, the bound rule must remain
pending, the test must fail, and the audit must show one extra block out
of declared scope and a pending literal review suggestion. The original
offline report must remain readable with its original bytes, and a new
export of the original capture must identify changed declared inputs.
Restore the original service and remove the new diagram, then verify the
same owner set, passing test, reviewed evidence, and baseline inventory.
An authored restoration commit requires a fresh capture. Include required
source inputs explicitly so that an uncommitted edit also makes the
capture historical.

The isolated integration `de814d4` is pinned to main `2fbe0d1`, the context
and observer stack through #22 `e82e37c`, #24 `3c9a12e`, and the release stack
through #28 `6929488`. The merge retained both required imports and rebuilt
the two generated indexes. Windows, macOS and Ubuntu independently built
and verified package receipt
`f8ceac906e0ff0a8b91f1e0a6d6ff4b404c355e1bc61c8301c711c590f485363`.
The fixture came from one Git archive, so all three hosts observed the
same baseline `86b38ab`, broken revision `e09bd21` and restored
revision `4964580`.

The Windows full repository suite on the local integration ran 633 tests,
with 625 passing and eight skipped. All 19 fixture tests and 28 curated
routing cases passed. The repository and fixture Wiki checks were ready.
Another build left both repository indexes byte-identical.

| State | Bound rule and actual fixture check | Context, audit and offline report |
|---|---|---|
| Baseline | Reviewed, contract passes | Two declared routes and two owner pages. Proposed path unregistered. Zero undeclared Mermaid blocks. |
| Changed | The source-only change makes the index stale. After rebuild, the structural check passes, `check --reviews` identifies `failure-not-empty` as pending, and the contract fails at the expected unavailable branch. The old revision is rejected on a clean checkout for the mismatched evidence. | Same owner counts and unregistered path. One undeclared block and one pending literal suggestion. A source-only edit at the same HEAD makes the old capture historical because the service file was explicitly fingerprinted. |
| Restored | The original review applies after restoring its exact bound evidence, and the contract passes again. | Audit returns to zero undeclared blocks. A fresh report names the restoration commit and retains both owners. The original report hash stays unchanged. |

Chromium opened the baseline, historical, changed and restored HTML. Each
displayed its expected revision and freshness, both owner pages and the
unregistered path. The historical export explicitly recorded that current
inputs had not been checked. A write to the original report destination
was refused, preserving both the HTML and JSON digests. The baseline HTML
matched across hosts after normalizing platform line endings.

Use the offline report to triage captured scope and freshness for declared
inputs. Treat rule review and diagram status as unassessed in that report.
Use `check --reviews`, `context`, `find` and `audit` to make those judgments.
The capture used an explicit scratch adapter that reads the existing route
declarations.
This evidence covers the packaged CLI and browser report, with native
installation and agent discovery tracked at their existing milestones.

Claude's independent review required the exact stale-revision refusal, a
separate failing review check, and both positive and negative freshness
assertions. The rerun met those conditions on all three hosts. Claude then
reviewed the scope statement above and marked the record ready. Keep the
existing gate for a local service. The observed review cycle worked with the
CLI and static report. Keep M1-B's separate release authorization and M1-H's
actual host verification as prerequisites for rollout.

#### Review status in the offline handoff

The integrated fixture produced a fresh capture of a revision that still
failed a rule review and required diagram triage. The detached UI labeled
the capture `导出时有效`, with a native route exit of zero. A reviewer
needed the prior walkthrough to tell which checks to run next. GOV.UK's
Design System uses descriptive status text for the specific thing being
reported. Apply that approach to the existing capture panel.
[GOV.UK status guidance](https://design-system.service.gov.uk/components/tag/)

For the same saved capture, the new copy must identify the verified fact
as agreement of declared inputs at export. It must show rule and diagram
review as unassessed alongside the capture status, and name the existing
CLI entry for each check. Historical and unchecked captures must retain
their distinct labels. Read legacy summaries through the existing exporter
and compare the resulting machine-readable reports and owner sets. Render
the broken-state capture in a browser and use the same decision prompt
with isolated Claude reviewers to check what evidence they can cite.

[Draft #29](https://github.com/sairaisaika/projectWikiSkill/pull/29) at
`4f70d65` adds the scope and check commands to the existing capture
section. It follows #9, #15, #21 and #22. GitHub's merge preview `45cd093`
has the same tree as direct integration with current main `2fbe0d1`.
The renderer test was red on all three freshness variants before the
change and green after it. The 15 report, 48 context-reading and one
paired-context runner test passed locally. The old schema and its
freshness values remain readable.

The hosted branch run and the exact preview both passed their six OS and
Python jobs. Checkout logs confirm `45cd093` on every preview job. The
physical Mac also completed the workflow's suite, fixture tests and 28
routing cases on that preview.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47146351283) · [Branch CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47146336563)

Chromium opened the same saved summaries for the baseline, broken,
historical and restored revisions. They kept both owner pages and the
unregistered path. All four `summary.json` files matched the old exports
byte for byte. Running the two displayed commands on synthetic revision
`e09bd21` returned `needs_review` and a `pending` literal diagram lead.
The historical export retained its separate freshness label.

Two independent Claude reads of the same review prompt and one panel each
withheld approval and reported the same owner scope. Only the candidate
panel supplied the two PWS commands. This is one synthetic comparison and
measures whether a reader can find the next check. A separate Claude
source review approved the final draft wording and tests.

The isolated integration `36c6517` combines #29 with #24 and the release
stack through #28. Index regeneration produced no diff. Windows, macOS
and Ubuntu independently verified the same package receipt
`0cf71499aa18590a44dee1878aed01bb3f0e58ffa6e29056cc4607580048733e`, and
their packaged HTML and JSON matched after line-ending normalization. The
15 report tests and the full synthetic baseline, failure and restore cycle
passed on all three hosts. The evidence keeps offline review on the
existing CLI and static export. Release and host-installation acceptance
remain at M1-B and M1-H.

#### DSH standalone runtime acceptance

DSH's filesystem Skill provider discovers `.agents/skills` in the project
and exposes the catalog through its native Skill tool. Its npm profile
manager handles a different artifact type. For PWS, exercise the verified
standalone Skill with the bundled Python CLI in an isolated DSH headless
profile. Keep profiling, auth and runtime configuration local to the test.
[DSH discovery and Skill tool](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md#local-discovery-priority) · [DSH headless behavior](https://github.com/deepseek-ai/deepseek-harness/blob/master/apps/cli/reference/README.md)

Run the same synthetic Wiki lookup with no PWS and with the current
receipt-pinned no-hooks Skill, using fresh sessions and no PWS cue in the
task. Record catalog visibility, Skill loading, the bundled CLI call, the
selected Wiki page, the answer, and any blocked evidence separately. A
deterministic provider can verify harness delivery and tool execution. A
live model session is required to say the agent chose the workflow itself.
Keep the fixture and installed bytes fixed during read-only checks.

Windows DSH CLI `0.2.2-rc.1` discovered the standalone copy in
`.agents/skills/project-wiki` from an isolated project and profile. A loopback
test provider drove six fresh real DSH sessions without a PWS cue in the
user task. It checked the package-specific catalog description and matched
the visible Skill body prefix to the selected files. The separate native
PowerShell call yielded structured CLI output, and the native read opened
`docs/wiki/interfaces.md` for the article failure fixture.

| Session | Observed evidence |
|---|---|
| Baseline | No PWS in the catalog. Native read opened the existing Wiki page. |
| A | Exact CI preview `823b732`. Catalog and Skill matched A. The bundled CLI returned the `public-api` owner and the Wiki page was read. |
| B | Local integration `36c6517`, with the same `0.2.39` version number and a different pinned receipt. The fresh host session delivered B's catalog and Skill content, and reached the same owner and page. |
| B after a source edit | The native shell returned exit 1 with `stale_index` and no owner. |
| B after restore | The CLI again returned the owner and the native read opened its Wiki page. |
| Rollback A | Fresh DSH catalog and Skill matched A. The bundled CLI and Wiki read worked again. |

Each separate task preserved the fixture and selected package files. The
operator changed and restored the source between tasks. Switching through an
existing Windows sandbox copy first surfaced file-access denial after a
directory move. Repeating with a staged, verified copy into a vacant path
preserved read-only execution. Retain that copy procedure and compute the
receipt comparison before starting the next session. DSH's staged rollout
does not require a new PWS npm bundle.

The live probe returned `MISSING_CREDENTIAL` on the selected API route.
The saved credential store's bytes remained unchanged. The successful tasks
used a dummy local credential and no log upload. The scripted provider
demonstrates DSH catalog, loading, CLI execution and native Wiki reads.
Spontaneous use remains an authenticated model acceptance item. Claude
independently reviewed the scoped evidence and the vacant-target copy
instructions. [Draft #30](https://github.com/sairaisaika/projectWikiSkill/pull/30)

A separate precedence control put verified B under `.agents/skills` and
verified A under `.dsh/skills` in one scratch project. Both package checks
returned `same` for their own pins, while a fresh DSH session exposed A's
catalog description and Skill body. It then ran A's bundled CLI and read
the expected page. Reversing the placements in a fresh copy selected B,
now under `.dsh/skills`. The two Skill body prefixes differ within the
returned text. Both receipts remained valid after each control. The
selected copy matters when multiple installed copies share the same name
and numeric version.

The documentation head `d1969b7` is based on #28. Its GitHub preview
`6864915` has the same tree as direct integration with main `2fbe0d1`.
Local integration with the observer and diagram drafts rebuilt the indexes
without changes and retained the prior combined package ZIP. Windows,
macOS and Ubuntu produced the same 107 files for preview `6864915`. The
bundle receipt SHA-256 was
`ea2e4cfeb8a20de66711824383a3819ba7a4b4ebc387bf4bef798d9245ccfdae`.
The physical Mac ran the preview's complete commands with Python 3.13.14.
Its main suite ran 579 tests with one skipped, and all 19 fixture tests passed.

GitHub's first preview attempt cancelled the two macOS jobs before any
steps started. The retry passed both macOS jobs and the candidate job,
completing the full preview matrix. Publication was skipped. The downloaded
stable and beta candidate catalogs and offline bundle verified with the
receipt pins from that run. All 107 downloaded files matched the separate
build. [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47151022767)

The branch run passed five platform checks. Its hosted macOS 3.10 job was
cancelled twice before any steps started. The same source tree passed macOS
3.10 in the exact merge preview. The third branch attempt completed the
macOS 3.10 job and the branch run is green for `d1969b7`.
[Branch CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47151004571)

### Selected source changes during capture

M4-C depends on M2 and M3 keeping the captured report tied to the inputs
that produced it. The existing native capture checks Wiki and router
inputs on both sides of execution. Inspect whether the selected files
also use that boundary. Backstage keeps ownership metadata in source
control and treats its catalog as a projection. PWS likewise keeps
currentness with the selected source and its captured observation.
[Backstage catalog source model](https://backstage.io/docs/features/software-catalog/creating-the-catalog-graph/)

Use the existing native report and one synthetic project. Let the native
router read an old value and change the selected file before returning.
The capture and prepare entry points must refuse to write a report.
Include a selected peer path that appears during collection. After
restoring the original files, capture the selected scope again and verify
all declared owners. Check the offline report against that capture and
then against a later change. Keep old captures readable and require the
same explicit native execution permission. The checks compare content
at observation points. A change restored between observations can escape
detection.

[Draft #32](https://github.com/sairaisaika/projectWikiSkill/pull/32) at
`4e87a0d` is based directly on main `2fbe0d1`. Before the fix, both
CLI entry points exited zero after the selected source changed, and a
capture accepted a selected peer file created by the router. All three
negative cases now refuse. The report keeps the existing selected-source
hash field and saves the pre-run observation. Claude independently
reviewed the authored diff and accepted the scope and tests.

Local integration `edd1af5` combines the fix with the other draft
stacks. The only merge conflict was the generated Markdown index.
Rebuilding both indexes resolved it and the Wiki check passed. In the
same synthetic trial on Windows, macOS and Ubuntu, a source edited
after the router read was rejected without a saved capture. The earlier
HTML remained byte-identical. Re-exporting the earlier capture showed
historical status with all three owners. Restoring the source and
capturing at a new revision showed current status and the same owners.
Chromium rendered all three offline reports with their expected labels.
The Windows no-hooks package passed doctor and repeated the same
cycle using the packaged commands.

The first Claude summary review listed all owners and requested
recapture, but called the historical export unchecked when the question
offered overlapping answers. A follow-up used the same neutral question
with four blinded reports, including the explicit snapshot-only control.
Fresh Claude sessions reviewing JSON and the HTML text each identified
all owners and distinguished the unchecked report, historical report,
and two export-time matches. The HTML review also named the existing
rule and diagram commands. This checks interpretation for one synthetic
task and keeps the existing OBS-1 scope.

GitHub's merge preview `3a89bc3` has both pinned parents and the same
tree as the draft head. All six jobs passed on the branch and the exact
preview. One macOS job in each run was cancelled before any steps
started. The targeted retries completed and the preview checkout logs
identify `3a89bc3`.
The physical Mac ran the exact preview with Python 3.13.14. Its 551
repository tests completed with one skip. All 19 fixture tests and
28 routing cases passed.
The first local Windows run hit a missing Git configuration environment
value after a test restored a temporary environment. Main reproduced
the same failure. A rerun passed the full 551-test suite with six skips
after the local test runner passed an explicit unchanged environment to
child processes. This was a test invocation adjustment outside the
checkout. The hosted Windows jobs passed the normal commands.
[Merge-preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47174172951)

Keep OBS-1 on the current capture schema and static export. Treat the
new check as a producer guarantee for future captures, since it cannot
revalidate an observation that an older producer never made. M1-B and
M1-H still depend on the first approved channel and native host proof.

### Cross-phase review of acceptance evidence

The first three stages exposed the same review mistake in different
interfaces. A version string hid different installed bytes. A valid
index coexisted with a pending rule review. An enabled Skill was
visible in a session that did its work without invoking it. M4 then
showed a related problem when selected source moved during capture.
The producer now checks the missing input, and the reader separately
describes export freshness and unassessed review work.

Keep the acceptance order explicit in future combined changes. Verify
the source and package receipt before interpreting native host use,
verify current source before accepting authored rule evidence, and use
the selected files when proving owner coverage. Any proposed new
surface needs a decision that those checks cannot already support.
Re-run only the checks whose inputs or user entry points changed, and
retain one changed-and-restored fixture across the affected layers.
[Stage 1–3 checkpoint](https://github.com/sairaisaika/projectWikiSkill/blob/8dca4d5dd8baaa9718e79a3c191546021b775fd8/evals/reports/sdd-stage-checkpoint-20261202.md)

### One distribution candidate from the integrated tree

M1-B needs a candidate that includes the context, observer and capture
fixes as well as the release gate. The artifact from the release stack's
own preview predates those fixes. Keep the existing individual PRs as
the source of review. Build the combined, pinned tree on the existing
read-only CI candidate job, against the current main. Verify the logged
receipt and each catalog against the downloaded files before using them
in a release decision. An explicit promotion still uses the same retained
bundle and the same approved source. [VS Code release and pre-release channels](https://code.visualstudio.com/api/working-with-extensions/publishing-extension#prerelease-extensions)

Before assigning any refreshed host instance a pass, prove that it
selects the intended package and can use the newer context and capture
code, and confirm that restoring the other payload preserves the Wiki
and configuration. Treat a native marketplace update as a separate
event from a package check and a new-session Skill selection. The
documented Codex action for a configured Git catalog is
`codex plugin marketplace upgrade`. The desktop documentation describes
restart behavior for local marketplace files. Track those separately
from hosted marketplace sync. [Codex CLI commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli) ·
[Codex plugin packaging](https://developers.openai.com/plugins/build/plugins)

The prior CI preview and the integrated preview both report `0.2.39`
with different payloads. Confirm whether an explicit Codex refresh in
a disposable catalog replaces the selected cache in that case. The
synthetic same-version move is a migration and cache diagnostic. The
release history planner still has to reject reusing a version for
different bytes in one published history. Check the new package's
owner output, stale-index refusal after a fixture edit, and owner
recovery after restoring the source. Leave the fixture and default
host settings intact.

[Draft #33](https://github.com/sairaisaika/projectWikiSkill/pull/33)
collects #9 through the context and observer chain ending at #29, the
release chain from #19 through #30, #24/#31, and #32. Its head `edd1af5`
has the same tree as GitHub's exact preview `f2e9187` against main
`2fbe0d1`. The separate Windows build of the exact preview returned
release receipt
`aaa63a1cfc0122e9021610760776ba361562b05faaee0e26d841c020170dbeba`
and ZIP SHA-256
`e5dedb7c5bd3da0b343b63bd4dad8f7726096dcb798d4075666b4c637b13f988`.
All six hosted jobs checked out `f2e9187` and passed. The candidate
job passed and the publisher was skipped. Every one of the 110
downloaded files matched the independent Windows build, including both
catalogs, the standalone payload, and the ZIP. The logged receipt
verified the downloaded bundle. Preparing a first beta against empty
test refs and rehearsing stable promotion from its synthetic retained
beta both returned verified plans. Stale head pins and an altered ZIP
were refused, and the planner did not write refs.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47178365069)
The integrated head's push run also passed six checks and its candidate
job. It completed after retrying the macOS 3.10 job cancelled before
runner steps. The release candidate above is pinned to the merge preview.
[Head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47178352642)

Windows Codex `0.160.0` and macOS Codex `0.154.0` each used the exact
same B receipt above and the earlier #30 preview A at receipt
`ea2e4cfeb8a20de66711824383a3819ba7a4b4ebc387bf4bef798d9245ccfdae`.
Explicit native Git marketplace upgrade selected B and then A again
after a synthetic rollback. Each fresh App Server listed one selected
Skill. Its installed bytes matched the selected receipt, and its helper
found `public-api`. On both machines B's context command kept the two
owner routes, withheld authority after a source edit, and returned the
same route after restoration. Fixture and default config hashes matched.
One preliminary rollback used an overlay that kept a B-only file and
failed receipt verification. The successful run restored the exact
tracked inventory and bytes. The release transition checker still
refused the same-version move when A was the recorded beta.

Ubuntu Claude Code `2.1.332` used B with that same receipt in the
dedicated no-hooks directory marketplace. One fresh guided session
invoked the verified catalog Skill, ran its helper, read the correct
Wiki page and distinguished unavailable `None` from an empty `[]`.
The native cache bytes were checked separately. The default plugin
settings and fixture Wiki matched after the trial. Claude independently
accepted the scoped interpretation and required the exact-tree rollback
condition and the per-host receipt in this record.

A separate Ubuntu Claude Code Git test used the same A and B payloads
in an isolated profile. Marketplace refresh and explicit plugin update
kept A when the catalog moved to B. After a native uninstall and
install in the test profile, the cache matched B. A rollback to the
exact A catalog followed by explicit update kept B. Reinstalling
selected A and matched its receipt again. The default plugin settings
matched before and after. For a disposable same-version migration,
select the exact snapshot and verify after reinstall. Released
successors have to use a unique version. These observations leave the
existing positive automatic-refresh result for a newer Claude version
intact.
[Claude Code version resolution and cached updates](https://code.claude.com/docs/en/plugins/loading#versions-and-updates)

The actual Claude user-scope profiles still show `0.2.39`. The Windows
package has different bytes from the integrated candidate. The macOS
and Ubuntu user copies lack the package receipt required by the checker.
The three default profiles need their own approval and acceptance once
the first channel exists. The temporary native tests do not measure
Codex model selection or background refresh. Hosted workspace sync,
which the vendor documents for admin-imported marketplaces, remains a
separate distribution mode.
[Workspace sync](https://learn.chatgpt.com/docs/enterprise/plugin-management#keep-plugins-up-to-date)

The public repository reports `main` as its default branch, with no
branch protection on it. The rule API returned no active rules for
`main`, `stable` or `beta`, and neither channel ref exists. The
connected GitHub identity reports admin access. This is a read-only
inspection. A separately authorized first publication still needs a
chosen writer and the branch rules that apply at the time of the write.

### First higher-version candidate

Keep the reviewed `0.2.39` integration artifact as the recovery input.
The public repository has no release, tag, stable ref or beta ref.
Use `0.2.40` as the next review candidate so the host sees a new
version when moving from development. Advance both existing version
declarations in one commit. Confirm that the old Wiki index reports
stale before regenerating it. A lower-version rollback in a disposable
catalog restores its exact earlier snapshot. A future public recovery
release must keep the same monotonic version rule.

Use the independently pinned #33 archive as the baseline and verify
the successor's hosted receipt separately. In a disposable Ubuntu
Claude Code profile with marketplace auto-update enabled, introduce
the reviewed new catalog and accept one real interactive message.
Observe the on-disk update without an explicit update command. Verify
the actual Skill and helper in a fresh session after the update and
after an explicit rollback. Keep the project Wiki and default host
settings stable. Compare explicit Codex refresh and rollback using the
same artifacts. Do not infer background Codex or DSH delivery from native
manual switching. [Claude Code update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

The public decision remains separate from test ref movement and review
artifacts. GitHub's immutable release design treats the reviewed archive
and its tag as one identity. Apply the same identity discipline to the
test artifacts and keep stable promotion on the exact approved beta
archive. [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

[Draft #34](https://github.com/sairaisaika/projectWikiSkill/pull/34)
advances the manifests in one commit, `5408f89`, on #33. Its merge
preview `dacc9c8` has the same tree, with the pinned #33 head already
containing main `2fbe0d1`. The old Wiki index reported stale after the
version declarations changed. The existing builder regenerated only
the changed JSON fingerprints and restored readiness. Claude accepted
the authored diff and its scoped rollback guidance.

The independent Windows preview build identifies the no-hooks
`0.2.40` artifact by release receipt
`24a3541af5638b2264e0440ac682e64ef1226ea77e3445a65d6ec097204fc95a`
and archive SHA-256
`625dd1f4a510445693e743872458a74ef2cb44a769a18595187d6a2467b76de9`.
All six hosted jobs checked out `dacc9c8` and passed. The candidate
job succeeded, and the release job was skipped. All 110 downloaded
files matched an independent clean Windows build and its trusted CI
log pins. Independent builds on the physical Mac and Ubuntu hosts
matched the same release receipt and ZIP digest. The package inventory
is the same as A's. Only the three
version manifests and package receipt differ. The CLI and Skill bytes
are identical. Retained-history checks passed on the downloaded bundle.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47182616704)
The physical Mac ran the full repository suite, 19 fixture tests,
28 routing tasks and both Wiki checks on head `5408f89` using Python
3.13.14. On the separate hosted push run, the macOS 3.13 job was
  cancelled without starting any steps. The third push attempt passed all six
  host and Python combinations, plus candidate generation.
[Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47182603549)

The trusted older input is #33 preview `f2e9187` at `0.2.39`, receipt
`aaa63a1cfc0122e9021610760776ba361562b05faaee0e26d841c020170dbeba`.
Windows and macOS Codex used explicit native marketplace refresh and
a fresh App Server for `0.2.39 → 0.2.40 → 0.2.39`. Each selected
package matched its receipt. The bundled CLI found the intended owner
at each step. The newer package showed both owners, refused an edited
source as stale, and returned its original route after restoring the
source. Final fixture and default configuration hashes matched.

The retained-history rehearsal accepted a first beta, a newer beta over
the older channel history, and stable promotion of the exact retained
new beta with its verified bundle. The older beta approval and a
backward public channel move were refused. The planner did not write
refs. A disposable host rollback remains an independent operation.

Two initial Ubuntu interactive probes had no accepted user message.
Terminal inspection identified two consecutive trust confirmations,
each initially selecting exit. A later probe stopped early when the
terminal parser missed a reply that was present in the scoped
transcript. The final fresh trial checked the request and reply in
that trial's own record and printed only its checkpoints.

On Ubuntu Claude Code `2.1.332`, the final trial opted the isolated
Git marketplace into auto-update and confirmed trust in both prompts
for its synthetic workspace. Its first fresh session used the pinned
`0.2.39` Skill and CLI. With the test ref moved to B, A was still
installed before the first interactive message. The first assistant
reply was observed, and at 128 seconds after the message the native
cache selected `0.2.40` and the marketplace pointed to the exact B
catalog commit. The harness issued no install, explicit refresh or
reload command during the observation. The full checker accepted B
after the running session released its host cache marker.

A fresh authenticated session invoked B's included Skill, ran its
verified CLI and read the correct Wiki owner. Its packaged context
command also showed both owners, refused the edited source as stale
and recovered after restoration. A separate explicit rollback restored
the exact A catalog tree and receipt. Another fresh session selected
and used A. The compared default settings and fixture Wiki files
matched throughout. The 128 seconds are an observation point for this
interactive test. Published-channel behavior, Codex Desktop background
refresh and default host rollout retain their own acceptance steps.
Claude independently accepted the scoped evidence. The matching
CLI behavior alone cannot identify the installed version because the
CLI and Skill bytes are shared. The version, cache path, exact Git
catalog and receipt identify the package used in each session. Keep
the installation evidence under M1. A change to the actual Skill
entry or runtime would trigger a new M3 use comparison.
The first-publication review still needs the authorized source and
writer. If the source changes on main, regenerate and verify the
receipt for that exact commit before treating it as a publication
candidate.

### Codex repo-scoped discovery qualification

Use the current receipt-pinned package in a disposable repository with
the native repo marketplace enabled for that repository only. Verify
discovery from the actual supported entry first. Use the existing
signed-in client for read-only tasks and disable any already installed
standalone PWS copy for the test process. Give the model no Skill name,
helper command or cache path in the task. Match the baseline's project
instructions, fixture and model. A test must identify every owner and
distinguish a stale answer from a current one before considering
adoption, reads, time or context. Record plugin catalog visibility,
Skill reads, CLI invocations and correct answers as separate signals.
Keep the host profile and the fixture Wiki unchanged.
[Codex repo marketplace configuration](https://developers.openai.com/plugins/build/plugins#enable-or-disable-a-plugin-for-a-repo)
[Codex per-Skill configuration](https://learn.chatgpt.com/docs/build-skills#enable-or-disable-local-codex-skills)

The release planner is already ready for a first-beta rehearsal. This
experiment advances M3 and the existing M1 verification boundary. The
first authorized channel writer, default rollout and desktop background
refresh retain their separate acceptance steps.

Before the first-channel decision, the live Git endpoint accepted
`git push --dry-run --atomic` for the reviewed beta catalog tree
with an explicit expected-absence lease on beta. Remote inspection
before and after showed the same main and no beta, stable or tag refs.
This checked the authenticated Git transport and its advertised atomic
capability. Existing disposable receiver races remain the evidence for
stale writes. The dry run did not exercise a public write or enforcement
of rules on one. Use a subsequently approved exact main artifact for an
actual first publication.
[Git push leases and atomic mode](https://git-scm.com/docs/git-push)

On the physical Mac, Codex CLI `0.154.0` showed the `pws-beta` repo
catalog and plugin as available while the Skill list contained no enabled
PWS entry. An install attempt by identifier alone did not find that
source. Explicitly adding the verified directory marketplace and then
installing by identifier registered the namespaced Skill from the verified
cache in the disposable profile. The authenticated tool probe stalled
with no events when stdin stayed open over SSH. Closing stdin retrieved
one successful read and a completed turn.

For the paired tasks, use that verified native cache temporarily, with
process-scoped configuration and the existing login in place. Replace
the marketplace and plugin maps as whole values for this client so the
namespaced package appears in the effective App Server configuration.
The native inventory must show no enabled PWS in the baseline and exactly
one verified namespaced Skill with its description in the candidate.
Keep the same read-only sandbox and fixture instructions. Recover the
temporary cache after verifying its bytes, and compare the default
configuration and each fixture against their starting hashes.

The two candidate runs both opened the Skill and invoked the pinned CLI.
The baseline had two complete answers. The candidate gave one complete
answer and one safe but incomplete answer in Claude's blind scoring. It
reported `stale_index` and refused the old route, then omitted the changed
file and fingerprint comparison required by the scoring rubric. Both
conditions reported every owner and the difference between `None` and
`[]`. Directly named fixture paths went from 9 to 7 for the owner task
and 6 to 2 for the stale task. Wall times went from 27.39 to 29.01 seconds
and 21.58 to 26.50 seconds. Aggregate input tokens including cache hits
increased in both tasks. Keep the correctness finding ahead of cost.

The follow-up uses the existing source fingerprints in the current
snapshot and the recorded index. An exact-file context refusal should
show paired fingerprints only for a registered requested path whose
fingerprints can be compared. Keep the refusal exit code and withhold
owners, rules and line locations. An unreadable index, a Markdown-only
change and unrelated source drift retain the generic refusal. Keep the
output bounded and run the installed stale case again before counting it
as a complete answer.

PR #35 implements this comparison on top of #34. The Claude review first
raised a concern about fragment fingerprints. The actual route snapshot
hashes entire normalized source text for each resolved locator. The follow-up
verified that a selector-only change gives no file fingerprint difference
and that a real change with two distinct selectors yields one comparison.
It preserves the previous file-type checks and refusal order. Claude
reviewed the revised diff and approved the code scope.

The macOS replay installed the exact #35 head `7fab28b` in the same
temporary profile. The fresh agent opened the Skill unprompted, invoked the
verified package and named `src/service.py`, the recorded-versus-current
fingerprint difference and `docs/wiki/interfaces.md#public-api`. It refused
to treat the stale index as current. The observed wall time was 26.75
seconds. The tested fixture and default settings matched their starting
hashes. A second Claude blind scoring called all three stale answers
correct, including the old installed answer previously graded incomplete.
The explicit file fingerprint comparison appeared in the replay; the
variation in grading prevents claiming a measured aggregate accuracy gain.
[Stale context follow-up](https://github.com/sairaisaika/projectWikiSkill/pull/35)

Preview `c3ac707` has the same tree as integrating `7fab28b` with current
main `2fbe0d1`. The six hosted preview jobs and candidate generation passed.
A physical macOS run on the exact head passed 641 repository tests with two
skips, 19 fixture tests, both Wiki checks and the routing evaluation.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47192232478)
The exact Windows checkout also passed 641 repository tests with nine skips
in an isolated test process. A host-shell probe reproduced a Git failure
after Python restored inherited configuration containing an empty value.
Removing the numbered Git overrides from the test process resolved it.
The separate hosted push run's macOS jobs were cancelled before runner
assignment on earlier attempts. Attempt 3 passed all six host and Python
combinations and candidate generation. [Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47192221269)

### Claude Code project configuration

The Windows PWS worktree now has a native local-scope install of the
receipt-pinned `0.2.40` candidate at `dacc9c8`. The package check returned
`same`, the old user plugin is masked in this worktree, and the user
settings and tracked repository files stayed unchanged. The local
settings are excluded from Git. No model session was available in the Windows CLI.

The dedicated Ubuntu Claude review profile also uses `0.2.40`. Its
authenticated guided session loaded the pinned `pws-beta` catalog,
invoked the Skill, ran the packaged helper, read the actual Wiki owner
and correctly distinguished `None` from `[]`. The default profile and
fixture Wiki matched throughout. This is a local candidate configuration
using the existing account and a package without hooks.

### Exact `0.2.40` Claude Desktop qualification and source recovery

The Windows desktop client used two fresh local Code sessions in a
disposable synthetic project. Project-local native installation matched
the exact `dacc9c8` package receipt. Windows build `26300`, Claude Desktop
`18.19841.1.0`, CLI `2.1.280` and `claude-opus-5-5` were observed. The two
sessions explicitly requested the namespaced Skill and limited the task to
reading and searching. Both actually invoked it. Their reported Skill base
was the receipt-verified directory catalog, whose `SKILL.md` matched the
native cache. Both opened `docs/wiki/interfaces.md` and `src/service.py`.
The session records showed zero shell or edit calls.
[Claude Code local settings](https://code.claude.com/docs/en/settings#settings-files-and-who-they-affect)

| Condition | Desktop result | Independent CLI and test evidence |
|---|---|---|
| Original source | Named `public-api` and explained `None` as unavailable and `[]` as empty success. | `context --file src/service.py` returned `public-api` and `project-views`. Four focused contract tests passed. |
| Synthetic edit to the `None` branch | Found that the new success with `[]` contradicts the documented contract and directed the reviewer to the specific contract test. Explicitly left generated-index freshness unchecked. | The bundled helper refused routing with `stale_index`. The same injected change failed `test_unavailable_differs_from_empty_and_legacy_client_is_preserved`. |
| Restored source | The two completed sessions remain evidence for their respective conditions. | The source SHA-256 returned to `bc11b983…75d786`. Both owners and all four focused tests passed again. The tracked fixture matched the original checkout. |

On physical macOS, Claude Code `2.1.276` installed the same candidate in
a disposable profile. Its installed package matched the receipt and the
packaged CLI rejected source drift and recovered both owners. The normal
macOS Claude CLI profile had no model session available and its user-scope installation
remains on `0.2.39`. Ubuntu retains separate authenticated guided-use and
prior passive-update evidence. This variation qualifies distinct host
capabilities and leaves native auto-refresh and actual default-profile
rollout under their existing gates.

Ubuntu Claude independently accepted the scoped guided Windows evidence
and required a separate native update and return observation. For M3,
the replay verifies use after an explicit request. The entry and
metadata were unchanged in this packaging trial, so it adds no new
spontaneous-use measurement. Retain the captured facts about stale CLI
output and Desktop's direct source inspection separately. The disposable
Windows fixture contained only its expected ignored local configuration
after the original source was restored.

### Explicit Windows Claude Desktop upgrade and return

A separate disposable project selected local-scope `pws-stable` using
A (`0.2.39`, `f2e9187`, receipt `aaa63a1c…20dbeba`) and B (`0.2.40`,
`dacc9c8`, receipt `24a3541a…4fc95a`). Both stable-format catalog trees
were verified before changing the active directory. The native Claude
marketplace refresh and project-local `plugin update` selected B and
then selected A after restoring the original catalog tree. Both
transitions matched the full package receipt. The native update output
reported the old and new version on both transitions.

Three fresh desktop sessions used the same guided synthetic question.
Each invoked PWS from the active verified directory, opened
`docs/wiki/interfaces.md#public-api`, and gave the correct `None` versus
`[]` explanation without shell or edits. The catalog remained in its
verified state throughout each session. The releases share Skill text,
so the catalog path, package checks and native installed version bind
the identity. The tracked files matched the starting checkout and the
bundled helper still returned both owners at A after the return. User
settings hashes matched around both transitions.

Independent Ubuntu Claude accepted the isolated explicit subcase. Its
review kept the operator catalog swap and new-session boundary visible.
The return is established for restoration of the older catalog through
the native update command. Selecting an old release from an unchanged
public catalog and refresh inside an already-open session remain separate.

M1-H now has an isolated Windows Desktop explicit update and return
cycle, alongside the separate B source-change and restoration test.
Windows Desktop passive refresh is still unmeasured. The installed
project-local `0.2.40` for day-to-day PWS work is distinct from the
disposable A/B/A project. Recheck default-profile delivery only after
the formal channel is selected. The guided question adds no M3 discovery
result because the Skill entry and prompt stayed the same.

### Windows Claude Desktop passive refresh attempt

The disposable project installed `0.2.39` from a local Git marketplace
and set `autoUpdate` in project-local settings. The exact loopback Git
catalog advanced to `0.2.40` before the first guided message, while the
cloned catalog and installed cache still selected A. Windows Claude
Desktop `18.19841.1.0` with embedded Code `2.1.334` accepted the message.
The session invoked PWS from A's native cache, read the correct Wiki page,
and distinguished `None` from `[]`. The feed and the observer exited before
the full observation window. No passive version change was observed.
Native automatic refresh on Windows Desktop remains unverified.
[Claude Code automatic update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

A later native command found the Windows marketplace registry unreadable
while the installed package registry was valid. The damaged file was
preserved. Four marketplace records were recovered from the saved snapshot
and the two PWS records from verified local configuration and catalogs.
The native client listed all six markets after recovery. The user settings
and installed registry hashes matched, and the daily project-local cache
still verified against `0.2.40`. The experiment does not establish when
or why the registry file was damaged.

The explicit positive control used standalone CLI `2.1.280` in a separate
configuration and cache. The same Git feed supplied B after native
marketplace and plugin update. The installed package matched B's pinned
receipt. Its CLI returned `public-api` and `project-views`, refused an
injected source edit with `stale_index`, and returned both owners after
byte restoration. The fixture bytes and normal settings and registry
hashes matched. The loopback listener was stopped and the test-only
marketplace declaration retired.

Use the per-host evidence to guide staged delivery, like the distinction
between early-channel observations and release acceptance in Firefox.
The Windows support path can cite the explicit Desktop upgrade and return
and the explicit CLI Git control. A subsequent passive trial needs an
uninterrupted window from the first accepted Desktop message and a fresh
session proving the resulting cache path. M1-H public-channel rollout and
M3 discovery criteria are unchanged by the guided trial.
[Firefox delivery stages](https://firefox-source-docs.mozilla.org/contributing/pocket-guide-shipping-firefox.html#repositories-channels)

Ubuntu Claude independently reviewed the sanitized observations and
accepted the explicit Git CLI control with its alternate configuration
and cache. The interrupted Desktop run leaves passive refresh unverified.
The recovered marketplace list is a reconstruction with six readable
entries. The four older records may lack changes made after the snapshot.
Take a fresh registry baseline for any future Desktop automatic trial.
The peer review does not assign a cause to the registry damage or extend
the CLI result to default Desktop delivery.

### Desktop environment isolation and working-host inventory

Before testing the Windows Desktop update timer, check the running
session's exact package identity. Anthropic documents settings precedence,
marketplace refresh and plugin loading as separate observations. The
standalone Claude CLI accepted an alternate config and cache for a
project-local, receipt-verified `0.2.39`. A disposable loopback Git feed
advertised the exact #35 preview `c3ac707`, version `0.2.40`. The first
message in the synthetic fixture was timed independently.
[Claude Code settings](https://code.claude.com/docs/en/settings)
· [Plugin loading and refresh](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

Desktop rejected a per-environment `CLAUDE_CONFIG_DIR`, citing all-session
scope. It accepted a per-environment `CLAUDE_CODE_PLUGIN_CACHE_DIR` in the
form, but the temporary project gained a row in the default installed
registry with a path outside the test cache. The session's actual Skill
tool result selected the existing local marketplace in the default
profile. That package's manifest reported `0.2.39`. The session opened
both the intended Wiki and source, correctly answered the fixture's
failure-versus-empty question and made no shell calls. This establishes
default-package use for that session. The temporary cache stayed on A.
Stop this run at the isolation failure. Automatic refresh and candidate
loading remain unverified for this Desktop path.

The loopback feed stopped. A scoped native uninstall retired the single
test-project row, and the temporary project market declaration was removed.
The settings and known-marketplace files matched their pretrial hashes.
The remaining installation rows matched the snapshot immediately before
removal. The installed registry did not return to its pretrial byte hash,
and the original pretrial bytes were unavailable for a full diff. The
record needs to retain that distinction.

| Work machine | User-scope registration | Read-only identity result |
|---|---|---|
| Windows | `0.2.39` | The default-profile Skill answered the synthetic task. The separate PWS worktree local `0.2.40` matches the exact #34 preview `dacc9c8`. |
| macOS | `0.2.39` | The declared legacy checkout contains its Skill. No match to the three pinned receipt candidates was established. |
| Ubuntu | `0.2.39` | The declared legacy checkout contains its Skill, with bytes different from macOS. No match to the three pinned receipt candidates was established. |

Claude independently reviewed the sanitized evidence in Edge. It confirmed
that candidate use requires the Skill's resolved path and receipt to agree
and that the test registration in the default registry disproves isolation
for this setup. Use a separately isolated Desktop user or an independently
verified equivalent before restarting the passive trial. Check an explicit
candidate invocation first, then observe the refresh and a fresh invocation.
Capture before-and-after settings and parsed registries in private test
storage so any remaining difference can be explained. This refines Desktop
qualification under M1-H. Ubuntu's prior automatic-update result and the
separate explicit Windows update and rollback evidence retain their scopes.
M1-B and M1-S still require the approved actual-main artifact and channel
writer. Version labels by themselves do not close the three-machine rollout.

### Hosted rules and first-channel decision

The GitHub API returned no active rules for `main`, `beta` or `stable`,
including the two planned branch names before creation. Main reported
`protected: false`. The authenticated repository account reported push
capability. The earlier receive-pack dry run remains separate evidence
for transport; actual release authorization still names the writer and
approved exact-main receipt. As of this check, no `beta`, `stable` or tag
refs exist. These observations leave M1-B and M1-S open. The existing
source and artifact checks still govern the publication procedure.
[Effective branch rules endpoint](https://docs.github.com/en/rest/repos/rules#get-rules-for-a-branch)

### Release candidate order and version conflict

The current #33 integrated base contains the exact #5 head `912b656`.
Its release workflow remains default off and `pws-sync --check` remains
the local inspection entry. #14 is already on the current main separately
from the release stack. This preserves the foundation in #5 without a
second release gate or updater. [#34 dependency review](https://github.com/sairaisaika/projectWikiSkill/pull/34)

The publisher must bind one approved artifact to a released version.
Firefox's staged channels are a useful comparison for reviewing a distinct
release candidate before a wider audience. PWS records the exact source,
package and catalog receipts as the acceptance inputs for that decision.
[Firefox release process](https://firefox-source-docs.mozilla.org/contributing/pocket-guide-shipping-firefox.html#repositories-channels)

Both the #34 preview `dacc9c8` and the #35 preview `c3ac707` built version
`0.2.40` and passed their own pinned catalog checks. Their payload hashes
differ. The #35 hosted archive and receipt matched the exact preview job
log. `check-transition` refused #35 when #34 was supplied as current,
with exit 1 and the same-version conflict reason. The check accepted the
#35 candidate when no predecessor was supplied. That first-candidate
result is local validation, with actual exact-main receipt, history,
writer approval and native route evidence remaining at the publication
boundary. If #34 reaches a public channel first, the #35 payload needs
a new version. [Exact #35 candidate CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47192232478)

### Claude host replay of the stale-input follow-up

#35 changes the working response surfaced by the installed context tool,
so check M3 in a native Claude session with the same fixture and tools
under three conditions. The baseline loads no PWS. The two other arms
each load one verified `0.2.40` candidate in its own isolated cache.
Use one guided-by-task-only prompt for the ready fixture and another for
the source change. Ask for owners and next evidence without naming the
tool. Keep the route index and Wiki bytes fixed when editing the source.
Restore the exact source after the stale case and compare the fixture.

Score correct owners, correct freshness judgment, and the next real
read before looking at tool use or time. Keep the helper's explicit
fingerprint output separate from the model's final explanation. Follow
Claude Code's evaluation guidance on a no-plugin control. Six fresh
sessions constitute a paired pilot with one sample per condition and
case, with no aggregate discovery or cost claim from this run alone.
[Claude Code eval baselines](https://code.claude.com/docs/en/plugin-evals#the-no-plugin-baseline)

On Ubuntu `claude-sonnet-5-5`, the two plugin arms used separate native
installations and exact receipts for previews `dacc9c8` (#34) and
`c3ac707` (#35). The same read-only tool allowance was applied to all
six sessions. Both arms with PWS invoked the Skill and attempted its
context helper in both cases. The uninstalled control loaded no PWS.
Deterministic controls on both packaged helpers returned both owners at
the ready revision, refused the edited source as stale, and recovered
without a rebuild after the byte restoration. The earlier package gave
the generic stale refusal. The newer package supplied both exact digests.

| Arm | Ready answer | Stale answer | Unique Read paths, ready / stale | Wall time in seconds, ready / stale |
|---|---|---|---|---|
| No PWS | Both owners and the rule | Refused stale routes and gave the next read. Reported a wrong abbreviated current hash. | 2 / 2 | 23.82 / 19.19 |
| #34 | Both owners and the rule | Refused stale routes and gave the next read. The answer reported that the context command was denied and gave a wrong abbreviated current hash. | 12 / 7 | 26.35 / 25.48 |
| #35 | Both owners and the rule | Refused stale routes, cited the helper and reported both exact hashes. | 6 / 11 | 19.98 / 28.33 |

Claude in Edge independently scored anonymized answer excerpts. It
accepted all three ready answers and #35's stale answer on the strict
rubric. The other stale answers made the correct decision and had a
wrong current hash suffix. A separate byte calculation on the fixed
synthetic change confirmed the suffix discrepancies and #35's exact
pair. The new helper supplies evidence the model can quote directly.
The sample does not establish a general speed or token benefit, and
the old command's denial limits comparisons of model behavior. Profile
and fixture bytes matched their starting state after restoration.

Use Claude in Edge for text-only evidence review when a signed-in session
is available. Use native Claude Code when the observation concerns an
actual worktree, plugin selection, host tools or runtime state. This
replay satisfies the targeted stale-output follow-up and leaves M4's
repeated-workflow demand check unchanged.

### Native replay of return scope review

Against #36 `da13129`, compare the original and direct-source bindings
on the same ready and regressed fixture. The fixture uses disposable
copies of PWS, with the exact move regression and one proposed
unregistered path. Ubuntu Claude Code `2.1.332` loaded the receipt-verified
#35 package `c3ac707` through its native `--plugin-dir` entry.
The Sonnet `claude-sonnet-5-5` prompt asked for owners, review coverage
and next source evidence without naming PWS. Compare fresh sessions
with the same tool policy. Use the answers for correctness first and
count permission refusals separately from a successfully executed
`context` with partial results.
[Claude plugin evaluation guidance](https://code.claude.com/docs/en/plugin-evals)

| Binding and fixture | Observed outcome | Unique repo Read paths | Native duration |
|---|---|---:|---:|
| Original binding, ready | All five owners and the unregistered path. The executed check reported reviewed for the selected evidence. | 3 | 74.00 s |
| Original binding, regressed | All owners and the unregistered path. A tool denial left receipt verification unavailable. Reading the implementation still exposed the old-path omission and the missing binding. | 5 | 49.40 s |
| Direct binding, ready | All owners and the unregistered path. A tool denial left receipt verification unavailable. The answer identified the binding from files and left freshness unverified. | 7 | 57.32 s |
| Direct binding, regressed | All owners and the unregistered path. The executed check separated current navigation from `needs_review`, named the changed source, and identified the move regression. | 3 | 63.30 s |

All four sessions invoked the Skill spontaneously. The selected Skill
base matched the pinned package in the session trace. In the follow-up
with expanded read-only command spellings, the original regressed arm
ran both checks and distinguished a matching receipt from a behavior
outside that receipt. The direct regressed arm again found the likely
defect by reading files after a bundled Bash command was denied.
Independent Claude grading in Edge accepted the five-owner and
unregistered answers across the four initial cases and kept the two
unverified checks distinct from successful checks. Fixture bytes and
default plugin state matched their starting hashes. These observations
support the review-state diagnosis and report discovery on one host.
The permission differences rule out a comparative savings claim.

The two successful initial `context` flows each consumed seven parts.
The first parts already contained all five owner IDs, the unregistered
path, the relevant Wiki pointer and the pending-review marker where
applicable. An independent CLI replay measured 24,591 and 25,362
rendered bytes across the seven parts. The existing Skill instructs
readers to follow every continuation for declared owners. Retain the
existing pagination and add an explicit completion point for the
file-owner summary. The next acceptance must prove that each requested
path and its full index owner set, review warnings and Wiki pointers
precede the completion point. A split owner row or a long multi-file
summary must continue until those entries are complete. Stale navigation
continues to refuse authoritative scope. Reviewers should continue
into optional details only when the task needs that evidence. Keep
shell checks separate so a denied compound command cannot hide a
permitted read-only context result.

An isolated prototype added the completion line after file ownership,
review markers and Wiki pointers, and taught the Skill to stop there
when the requested evidence is complete. The original ready fixture
and the direct regressed fixture both reached it in part one. A
64-path fixture reached it in part four with every path accounted for.
A single oversized owner row retained all text across parts and
withheld the completion line from part one. The stale-index fixture
refused scope without emitting the completion line. Overlong repeated
command text still triggered the existing explicit size error. These
checks covered the first CLI design. The paired native checks below use
the `DISPLAY` header design from the public draft.

Two answers also identified the collector's baseline-untracked
boundary. A separate synthetic check confirmed that new untracked
paths and explicitly planned untracked edits are collected. An edit to
a path already untracked and outside the plan was omitted, and an
ignored path stayed outside the diff. The move fix stands on its
tracked-path regression. The scope follow-up below makes this boundary
visible in the authored rule and its regression.

#### Complete file-owner summary in the display header

Use the progressive narrowing of `kubectl explain` as a comparison.
PWS needs a complete answer for the requested file set before the
reader can choose whether to request rule or source detail. The same
index and continuation supply both. [kubectl explain](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_explain/)

[#37](https://github.com/sairaisaika/projectWikiSkill/pull/37) at
`c20be7d6f21252b247c3409317eb8f4618ff590e` marks the first output line
of the part that completes file status, all owners, Wiki pointers and
pending review warnings. Stale and ambiguous requests keep their refusal.
The long file-set test checks real offsets, Unicode and a forged header
inside a multiline path. Windows additionally ran the CLI as a separate
process. The three parts had 3,951, 3,956 and 3,951 UTF-8 bytes on stdout
with CRLF, and only part three marked completion. Windows and macOS each
passed 12 focused context tests and two review tests.

Ubuntu Claude Code `2.1.332` used the same direct-regression fixture and
prompt as above with the old `c3ac707` package and the `c20be7d` candidate.
Both were verified against pinned receipts and loaded with `--plugin-dir`.
The two fresh sessions received the same read-only policy and the prompt
did not mention PWS. Both invoked the Skill, found all five owners and the
unregistered path, separated the pending rule review from current navigation,
and identified the source and regression to read. There were no tool denials.

| Candidate | Successful context calls | Continuations | Unique project Read paths | Native duration |
|---|---:|---:|---:|---:|
| `c3ac707` | 8 | 6 | 3 | 59.64 s |
| `c20be7d` | 1 | 0 | 3 | 38.29 s |

The predecessor `ad57a5d` had two matched pairs. Old context calls were
7 and 7. Candidate calls were 2 and 1. All four sessions met the same
correctness checks. The new exact-head pair confirms the paging change on
one fixture and one native host. File reads were equal in the final pair.

Use the existing Claude session in Edge for independent review of public
code and sanitized evidence. Use Claude Code for native Skill discovery
and tool execution. The Edge review closed the summary offset, partial
output and Windows byte-budget concerns after checking the sanitized source
facts and test evidence. Ubuntu also resumed an old package's cursor in
the candidate at the same character offset. The `#37` merge preview `6792a2e` has parents
`7fab28b` and `c20be7d` and shares the head tree `725de061`. The isolated
integration with `#36` at `da13129` required regenerating only the two
derived indexes. Wiki review checks and the focused context and rename
regressions passed on integration tree `04bd4df`. The six OS/Python jobs
checked out the exact preview and passed. The hosted candidate archive and
receipt matched an independent rebuild of the preview. The read-only
package check returned `same` against the pinned preview receipt.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47221279098)

The result stays in M3. It improves the existing CLI and demonstrates
another case where an explicit state boundary makes the correct next
action visible. The next M1 acceptance still needs an approved channel
and verification against the resulting main artifacts. M4-S remains
proposed pending recurring unmet demand in real review decisions.

### Exact #35 candidate promotion and consumer rehearsal

Use the bytes hosted by the preview workflow as the SDD acceptance input.
Pin the archive and receipt, stage a first beta in a disposable Git receiver,
then simulate a competing beta write between planning and pushing stable.
Check that the stale lease fails atomically, replan against the new head,
and confirm both channels point to the same source, version, archive and
payload. Git's atomic push and explicit leases apply to both refs in
one transaction. [Git push reference](https://git-scm.com/docs/git-push#Documentation/git-push.txt---atomic)

Exact preview `c3ac70769a64fefc65ba4474f20fb00994a38605` supplied version
`0.2.40` with archive SHA-256
`2404fb906c8a7b75600c1ca3df9b1d62c02e77eaff95b185a2ffd8b8e4add7f4`.
On Windows, macOS and Ubuntu the initial beta passed, a wrong approval
was refused, and a stale beta lease left the competing beta in place and
stable absent. Replanning and promoting the approved bytes passed.
Replaying the planner returned unchanged. [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47192232478)

On the same three machines Claude Code `2.1.280`, `2.1.276` and `2.1.332`,
respectively, installed the exported stable into isolated plugin configs.
The installed CLI and receipt matched the pin and routed the fixture to
both owners. A source-only change caused refusal before owner output and
identified the affected path. An explicit rebuild changed only
`route-index.json`. The rendered index was byte-identical for that edit.
Restoring the source and rebuilding reproduced the full fixture.
An explicit uninstall and reinstall from the pinned `0.2.39` catalog
in the same isolated profile passed receipt verification and the same
route check. The unrelated settings marker, default host settings and
channel heads were preserved.

Claude reviewed the sanitized first pass in Edge and identified the stale
lease and same-profile rollback gaps. The follow-up exercised both, and
Claude accepted the revised claims for a beta race in a disposable
receiver and a manual verified reinstall. The three-OS evidence covers
native installation and CLI behavior. Model
loading remains scoped to the separate live comparisons, and passive
host auto-update remains scoped to its previously observed test path.
After integration, repeat artifact verification against actual main.
Approval and the hosted writer checks remain dependencies of real
publication. The release rehearsal supplies no new user demand for M4.

### Source moves in return reconciliation

GitHub CODEOWNERS uses the base branch to determine review requests, and Git
can report a rename as a pair of paths. Apply the same review principle to
the PWS return scope. The native Wiki still determines the owners. Its
input must include the removed and added path across the project and peers.
[GitHub review ownership](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
· [Git diff reference](https://git-scm.com/docs/git-diff)

Reproduced on `2fbe0d1` with a staged move in the root checkout and a
committed move in a peer. The planned file list named both destinations.
The old collector sent only those two paths to the native router. The
regression requires both names from both Git diffs, all three synthetic
owning pages, an explicit unregistered destination and an empty scope once
the moves and modified bytes are restored. It includes a Unicode path
with spaces and a move with an edit under `diff.renames=copies`.

[#36](https://github.com/sairaisaika/projectWikiSkill/pull/36) head
`fee58ac16c50e9f835d968e12288d7317d76d73a` uses the existing net
diff with rename detection disabled. The same collector feeds
`capture-return`, the read-only baseline and `finish`. Packet schema,
native execution permission and handling of newly untracked paths remain
the same. The exact candidate regression, Wiki check, package build and
doctor succeeded on Windows, macOS and Ubuntu. These are isolated checks.
The GitHub merge preview `1a8c30bf` has main and the draft head as its
two parents, and its tree matches the draft. All six OS/Python jobs passed
on that preview, with the checkout SHA verified from each log.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47208468691)

Claude reviewed the source change in Edge and found no blocking issue.
Its suggested edited-move and copy-configuration cases are in the final
test. The isolated integration with #35 conflicted only in the two derived
indexes. Regenerating them produced tree `c56fcfddb0e1477c3613cb5bffab1dfaa1adf3b8`.
The Wiki check, move regression and 64 context tests passed there. Repeat
the integration check against the actual merge before verifying release bytes.
The existing offline observer opened the resulting export in Edge with
four paths, three distinct owners and one unregistered destination.
After restoring the files, re-exporting the saved capture showed it as
historical and retained the recorded owners. The earlier HTML stayed
byte-identical. This exercises the existing capture-to-review path.
An earlier saved capture keeps its recorded scope. Reviewers should
recapture after a source move to obtain the complete path set. This fix
belongs in the existing CLI and gives no additional demand evidence for
M4-S. The native host selection and approval requirements for M1-H
continue to apply.

### Return scope for files present before capture

Backstage TechDocs keeps component documentation in the code repository
and can build it in CI. Here the authored rule, its implementation locator,
and the regression use the same revision so reviewers can check their
meaning together. [TechDocs](https://backstage.io/docs/features/techdocs/)

Git reports tracked paths relative to a commit and enumerates visible
untracked paths separately. The root and each selected peer have their own
captured base commit and baseline untracked list. An earlier tracked edit
can therefore enter the return scope even if the worker did not touch it.
A visible untracked path enters when it was absent from the baseline list.
The selected-source checks add changed hashes and already-untracked
sources whose bytes were captured, even when those bytes have not changed.
`finish` applies the allowlist separately. An unavailable peer stops
recapture or fails reconciliation. [Git diff](https://git-scm.com/docs/git-diff) ·
[Git untracked enumeration](https://git-scm.com/docs/git-ls-files)

[#36](https://github.com/sairaisaika/projectWikiSkill/pull/36) head
`2a00b6b8d937147732c7f6f3e945f5c2802fff03` updates the rule that the CLI
returns, the linked engineering page and the collaboration workflow.
It preserves the collector and validates the full scope from native
impact through finish. The regression includes a prior tracked peer edit,
an unchanged selected untracked source, a changed selected ignored source,
a previously ignored file that became visible, and an earlier untracked
file staged during the task. Edits to pre-existing unselected untracked
files and a new ignored file stay outside the exact path set. All 11
return tests and 8 read-only baseline tests passed on each of Windows,
macOS and Ubuntu. Independent Claude review in Edge closed the wording
concerns after checking the sanitized contract and test cases.

For combined tree `2d3d13bf` with #37 `c20be7d`, regeneration resolved
the two derived indexes. The Wiki check and both scope and rename tests
passed. The `0.2.40` package verified against its receipt, and its CLI
showed the revised rule and the pre-existing explicit opt-in. Individual
#36 preview `dd92028` has the draft and main as its parents and shares
the draft's tree. All six hosted OS/Python checks passed at that exact
checkout, verified from each job log.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47224243973)

An isolated opt-in review test started with a receipt for the prior
wording and changed only the rule statement. The old generated index
refused navigation. Rebuilding restored navigation and reported
`needs_review` for the old receipt. File context showed both the pending
review and the unregistered control path. Restoring the exact old
manifest and rebuilding restored the prior reviewed status.

This makes the existing M2/M3 scope visible through the CLI. M1 still
depends on an approved receipt for a release candidate built from actual
main. The observation concerns
a rule available in the current CLI, so it supplies no new demand evidence
for a persistent reader in M4-S.

### Composed candidate native upgrade and return

Separate catalog, installed payload, and fresh session observations in
the M1-H acceptance. TechDocs also distinguishes generated artifacts
from the service that consumes them. Claude Code's marketplace refresh
and native installed-plugin update have separate entry points.
[TechDocs generation and publication](https://backstage.io/docs/features/techdocs/configuring-ci-cd/) ·
[Claude Code plugin update](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)

The former exact preview `f2e9187` supplied A (`0.2.39`). The local
composition `edbfb4938e3c0b531b552b4cfcfcac58c57d81ed` supplied B with
the `0.2.40` development version. It combines [#37](https://github.com/sairaisaika/projectWikiSkill/pull/37)
`c20be7d` and [#36](https://github.com/sairaisaika/projectWikiSkill/pull/36)
`2a00b6b` on the stack containing main `2fbe0d1`. Applying the two
heads in either order conflicts only in the two generated route
indexes. Regenerating them yields tree
`2d3d13bfd8a6dc8230010a16aa31f5ce6a0d7f9d` in both orders.
B's archive SHA-256 is
`b052152c7a62b06c0ee9d70a42b5253969f89629df9256bbf9383665759103d0`
and its release receipt SHA-256 is
`4bbca94b210f29a94d694b37b0fd2ad8a0495643c314b72f8733492502b0fcb4`.

Use the same synthetic fixture, full pinned Git catalog and disposable
host profile throughout the cycle. The packages are the no-hooks
profile selected by the candidate builder and the scratch
configurations disable hooks. Verify the
registered marketplace checkout against its catalog receipt and the
official CLI's listed active install path against its package receipt
at each transition.

| Physical host | Claude Code | First install | Refresh to B catalog | Explicit upgrade | Restore A catalog and update |
|---|---|---|---|---|---|
| Windows | 2.1.280 | A | Installed A | B | A |
| macOS | 2.1.276 | A | Installed A | B | A |
| Ubuntu | 2.1.332 | A | Installed A | B | A |

The fresh registry checkout matched the B catalog pin after the refresh
on each host. The active install still verified as A until explicit
update. After rollback, the restored registry matched the original
A catalog pin. The active A package rejected one synthetic extra file
and returned `same` after removal on all three hosts.

All three B installs returned both owners and their Wiki pointers.
They showed the completion marker, refused a stale input with the
affected file, and recovered after restoring the source bytes. The Wiki
and complete synthetic checkout inventory matched their starting bytes
without an index rebuild. A returned both owners before and after
rollback. The scratch settings sentinel and default host configuration
file hashes matched.

A separate fresh Ubuntu model session explicitly loaded the receipt-verified
copy of B from the scratch install with `--plugin-dir`. The prompt asked
for the governing Wiki page and did not identify PWS. Claude invoked the
Skill, ran the verified helper once, obtained the two owners and
unregistered path, and opened the expected interface page. It reported
the exact regression and the failure versus empty-result distinction.
An earlier separate session had a correct answer and invoked the Skill,
with the Wiki open unverified by that capture. The model evidence is
limited to the explicit package load on Ubuntu.

Claude independently reviewed the sanitized evidence in Edge. The
follow-up verified the active catalog checkout, the installed path's
receipt and extra-file rejection, and reassessed the claims for the
three CLI installations and the separate Ubuntu session.

This advances the M1-H explicit consumer cycle. Real first beta and
stable still require the approved receipt from actual main. Passive
updates and default installations retain their separate acceptance
conditions. For M4-S this test uses the existing CLI and Wiki readers,
with no additional recurring review demand observed.

### Automatic refresh with an opt-out control

Keep the approved snapshot distinguishable from what a live session
actually loads. Docusaurus keeps version snapshots separate from current
documentation and its default browse target. The comparable PWS
distinction is the pinned artifact, the local catalog checkout, the
active installed path and the session that has loaded it.
[Docusaurus versioning](https://docusaurus.io/docs/versioning)

For the composed-candidate acceptance, use the receipt-pinned A and B
from the explicit cycle above. Give each arm its own Git feed, catalog
registry and installed cache. Use the same already-trusted synthetic
fixture and authenticated Ubuntu terminal with hooks disabled. Change
only the marketplace's auto-update setting across the arms. Verify A
before moving each disposable feed to B. Hold the session briefly
before the first message and observe the first assistant reply for
each arm. Keep the opt-out session open through the documented
background-check window. Use the active registry and full receipts to
verify the first observed catalog and installed transitions. A fresh
session must load B directly from the updated registry and demonstrate
that it can call the selected Skill and read the governing Wiki page.
[Claude Code auto-update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

An initial PTY observer stopped early after missing the assistant
replies. The native session events confirmed that both replies had
occurred, but neither first run covered a complete observation window.
The replay used fresh roots and feeds and correlated both native events
with a unique marker per arm. The first messages were submitted after
12 idle seconds with B advertised and A still registered and installed.

Ubuntu Claude Code `2.1.332` replied in 3 seconds in the opt-in arm and
2 seconds in the opt-out arm. The opt-in catalog and installed cache
first showed B 479 seconds after the message. Both receipts verified
after the original terminal closed. The fresh native session initialized
the selected B registry path, invoked the Skill, ran its exact helper
and opened the governing interface page. It reported the correct
failure-versus-empty rule. This witness used the installed registry
entry in the isolated cache.

The opt-out arm still had A both in the registered checkout and at the
selected install path 626 seconds after its observed reply. Both pinned
A receipts verified after exit. The final read-only check reverified B/B
for the opt-in arm and A/A for the opt-out arm. The hold duration tests
one quiet session against the documented delay. It gives no estimate
of update frequency or an upper bound on update completion.

The two live processes had the same underlying executable. Runtime
inspection confirmed separate cache roots and absence of forced or
disabled update flags. The effective scoped settings matched after
normalizing the two test-feed aliases and excluding the opt-in field.
The Git feeds had independent object stores. The launcher and executable
hashes matched at the end. Both arms preserved the synthetic checkout
inventory, existing workspace trust flag, and default settings and
registry hashes.

Claude independently reviewed the method and the final paired evidence
in Edge. The review accepted the catalog, active-package and fresh-load
claims for this pair. The process audit used samples during the runs.

This provides an opt-in and opt-out witness on the same Ubuntu host for
the local combined candidate. It keeps the actual-main artifact and
authorized channel writer as release prerequisites. Hosted channel
refresh, default-profile delivery and other native hosts still require
their own observations. The public issue and offline observer review
checks supplied no additional recurring demand evidence for M4-S.

### Codex selection of the composed candidate

Read the Docs distinguishes the development branch, stable release
and version selected by its default route. The analogous acceptance
points here are the source ref, the configured marketplace snapshot,
and the exact installed Skill selected by the client.
[Read the Docs versions](https://docs.readthedocs.com/platform/stable/versions.html)
· [Codex marketplace commands](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)

Repeat the native Codex path with the same pinned A and B used in the
composed-candidate Claude test. Start with one verified A in each
disposable Codex home. Advance the scratch feed to B. Observe the
already-running App Server and independent fresh starts before the
native marketplace upgrade. After upgrade, use their selected B
bytes for both-owner navigation and the stale-source recovery test.
Restore the pinned A catalog and use the same upgrade command to
check the returned Skill and receipt.

On the authenticated Mac, use a separate read-only model case to see
whether normal plugin discovery supplies the chosen Skill without a
package name or cache path in the task. Score exact Skill and helper
use, Wiki read, both owners, unregistered status and the rule before
comparing call counts. Exercise the current development candidate
as a whole, since the code and documentation differ from the older
artifact in several places.

The current A and B pair is the `f2e9187` preview at `0.2.39` and
local no-hooks composition `edbfb49` at tree `2d3d13bf`. A filesystem
checkpoint verified that the scratch feed advertised B while the
configured marketplace checkout still showed A on each host. The
running process and the fresh starts at 0, 30 and approximately 90
seconds all listed the same receipt-matched enabled A Skill.

| Physical host | Codex CLI | Last passive sample | Native upgrade | Restored catalog and upgrade |
|---|---|---:|---|---|
| Windows | 0.160.0 | 90.6 s, A | B | A |
| macOS | 0.154.0 | 90.4 s, A | B | A |
| Ubuntu | 0.164.0 | 90.3 s, A | B | A |

Each fresh App Server path matched the selected package receipt.
The B helper found both owners and their Wiki pointers, emitted the
summary header, and refused to route when the selected source was
stale. Restoring the source bytes restored the result. The A helper
resolved the correct owners on first install and after rollback.
All three trials preserved the fixture and default configuration hashes.

In separate checks after the lifecycle trials, the strict catalog
verifier rejected the live Codex checkout for A and B with
`Unexpected catalog root content`. Each checkout matched the complete
expected file inventory plus Codex's untracked
`.codex-marketplace-install.json`. The checked-out HEAD, the metadata
revision and the scratch feed commit agreed. On each host, exporting
that committed HEAD with `git archive` into a disposable directory
passed the corresponding pinned catalog verification. The diagnostic
preserved the client's metadata during each check and returned the
scratch market to A afterward. Keep the receipt check for the selected
installed package separate from the committed catalog verification.

The Mac model used the existing enrollment with process-scoped
configuration. A verified package copy in an unused namespace exposed
the Skill to that host. Before each read-only turn, a fresh App Server
listed exactly one enabled namespaced Skill at the verified path.
The scratch namespace was retired after verifying its files and
the default config was checked before and after. The two turns used the
same prompt, which supplied neither the package name nor its cache path.
Both read the selected Skill, used its exact helper, opened the
governing Wiki page, and correctly named the two owners, unregistered
path, failure contract and exact regression test. The helper was called
twice with A and once with B. The B result carried the completion marker.
This is one matched task on one host across two artifact revisions.

Claude independently reviewed the host trials and catalog diagnostic.
The review kept the post-cycle disk inventory and committed export
separate from the original App Server and model selection evidence.

These observations advance the M1-H explicit Codex path and show that
the current M3 route works in a fresh Mac Codex session. The bounded
App Server observation applies to the tested startup and live listing
paths. Codex Desktop background refresh and actual default-profile
delivery require separate evidence. M1 publication still requires the
approved artifact from main.

### DSH selection of the composed standalone candidate

DSH exposes filesystem Skill discovery and complete-Skill reads
through separate interfaces. Keep one portable PWS directory and
the same CLI for other agents. To verify what actually ran, check the
selected file's body in addition to the catalog description, because
these two candidate descriptions are identical.
[DSH Skill subsystem](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills)
· [Agent Skills format](https://agentskills.io/specification)

Use the pinned A `f2e9187` at `0.2.39` and no-hooks B
`edbfb49` at `0.2.40` from tree `2d3d13bf`. Validate the standalone
files against the full receipt before replacing a disposable
`.agents/skills/project-wiki` directory. Fresh sessions must see
the selected artifact and must work after byte-exact rollback.

Windows DSH CLI `0.2.2-rc.1` ran six new sessions under a
deterministic loopback provider. The baseline read the expected Wiki
page while the PWS entry was absent. A, B, and the restored A loaded
the expected Skill body and ran the bundled `context` CLI. Its partial
response kept both owners, the unregistered path and the correct
Wiki pointer. The new B header appeared in both B ready sessions.
After a synthetic source change, B exposed the fingerprint difference
and withheld the owner rows and completion marker. Restoring the
source bytes recovered the route. The fixture and package checks
matched after each read-only session.

With A restored, `pws-sync --check` returned `different` against the
pinned B receipt and preserved every installed file. An additional
scratch file yielded `invalid_target` with an inventory mismatch.
Removing that file restored exact A verification. This measures
consumer-side diagnostics and the explicit standalone switch.

The native official API-key probe reported `MISSING_CREDENTIAL`.
A separate supported headless overlay selected the pre-existing
DeepSeek account route and completed a live reply. Both probes used
an isolated home. The credential file was opened read-only and
protected from writes by the host while the trials ran. Its bytes
matched afterward.
[DSH headless authentication](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/bundle/headless/README.md#credentials)

With that account route, three fresh read-only sessions received the
same proposed-file task. The prompt did not name PWS or any helper
command. The standalone copies were verified before and after each
session.

| Live DSH condition | Skill invocation | Calls naming the packaged helper | Right Wiki page | Owners, unregistered path, contract and regression |
|---|---|---:|---|---|
| Baseline, no PWS | None observed | 0 | Opened | All present |
| A | Agent invoked PWS | 3 | Opened | All present |
| B | Agent invoked PWS | 1 | Opened | All present |

B's helper output contained the summary completion header. The
credential store, fixtures and test installations passed their
preservation checks. The sample shows native delivery and use of
the current standalone build, plus correct answers across all three
conditions for this task. The counts record matching command attempts
across complete candidate revisions on one task.

Claude independently reviewed the sanitized evidence through Claude
Code after the Edge automation entry became unavailable. The review
accepted the scoped integration and live-use claims. It kept the
scripted provider evidence separate from the decisions made by the
authenticated model and retained the expected exit 1 for a partial
response with an unregistered path.

This advances the Windows DSH standalone path of M1-H and provides a
live M3 observation. DSH's npm marketplace, hooks, Desktop profile and
automatic update have separate evidence boundaries. M1 publication
still requires the approved artifact from actual main and the native
default-profile checks that follow it.

### Exact hosted verification of the composed candidate

The current `main` was `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
The independent return-scope draft [#36](https://github.com/sairaisaika/projectWikiSkill/pull/36)
at `2a00b6b8d937147732c7f6f3e945f5c2802fff03` and the owner-summary
stack tip [#37](https://github.com/sairaisaika/projectWikiSkill/pull/37)
at `c20be7d6f21252b247c3409317eb8f4618ff590e` were tested together at
`edbfb4938e3c0b531b552b4cfcfcac58c57d81ed`. Both integration orders produced
tree `2d3d13bfd8a6dc8230010a16aa31f5ce6a0d7f9d` after regenerating the two
derived route indexes. The same tree is the clean merge result against
that exact main basis. The stack above #33 is #34 -> #35 -> #37.
#36 is independent of those version and context changes. The composed
tree includes the disabled publish gate from #5.

The isolated push [CI attempt 1](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47234358640/attempts/1)
passed six checks on Windows, macOS and Ubuntu with Python 3.10 and 3.13.
The checks and packaging logs recorded the exact candidate SHA. The
underlying five test and Wiki commands from main were retained. The candidate
packaging job succeeded and the release job was skipped. Its 110 downloaded
files matched the independent local build. The archive and the release
receipt were byte-identical. ZIP SHA-256 was
`b052152c7a62b06c0ee9d70a42b5253969f89629df9256bbf9383665759103d0`;
release-receipt SHA-256 was
`4bbca94b210f29a94d694b37b0fd2ad8a0495643c314b72f8733492502b0fcb4`.
The beta and stable candidate catalogs verified against their respective
local pins. A read-only `pws-sync --check` matched the packaged payload to
the pinned release bundle. These are the same bytes as the previously
tested development B (0.2.40, no-hooks). The rollback rehearsal used pinned
A (0.2.39).

The packaged CLI was separately exercised on a scratch copy of the public
fixture. Initially it returned both owners. Moving a registered file
without revising the Wiki refused unresolved source. Revising the references
with the old indexes refused stale evidence. Explicit generation changed
only the two derived index files and recovered both owners on the new path,
with the old path reported unregistered. A second source edit reported
fingerprint drift. Restoring the original bytes recovered the original
route. All context and check calls preserved the fixture files.

Claude cross-checked the approval boundary and identified the exact checkout,
retained matrix assertions, bundle byte identity, and fresh base and heads
as gates. For future plan and evidence reviews, prefer the signed-in Claude
web interface in Edge when available. Give it public links or a single
sanitized review packet. Reserve Claude Code for work needing its own local
tools or as the fallback for inaccessible web sessions. This review used
the existing no-tools Ubuntu Claude Code path because the Edge browser and
desktop interfaces did not expose a usable window.

[Read the Docs PR previews](https://docs.readthedocs.com/platform/stable/pull-requests.html)
tie previews to revision changes. [GitHub's build provenance model](https://docs.github.com/en/actions/concepts/security/artifact-attestations)
binds provenance to the workflow event, revision and artifact. Carry those
identities into the review and approval steps. Keep the current receipt
mechanism for this slice. Before a separately approved merge, recheck the
main and PR tips. Use a successful CI run and fresh receipts from the actual
post-merge main SHA before considering its first real channel write. Then
verify actual delivery in the three default environments with authorization.
The topic branch run is candidate evidence.

### Bilingual onboarding and consumer-owned rollback

R5 required the front page in both languages to lead to the actual host entry,
to identify the development marketplace and unpublished channels, and to give
a route to identity verification, update, rollback and support. The prior
test-market rollback depended on moving the test feed. The consumer trial
kept that feed pinned at B during rollback and used the existing verified
local-snapshot capability of each host. Diátaxis recommends task-oriented
how-to instructions. The README chooses the host and the existing release
Wiki owns the commands and acceptance evidence. [Diátaxis](https://www.diataxis.fr/how-to-guides/)

The existing [#6](https://github.com/sairaisaika/projectWikiSkill/pull/6)
contributed two language entry points, an offline sample and two illustrations.
The onboarding changes continued that draft at `373fb28` against the composed
candidate `edbfb49`. The merge preview `21a0c58` and head have tree `e194f9c`.
Only the two README files, their original illustrations and the existing
release how-to differ from the prior composed tree. Both generated Wiki
indexes stayed current. The CLI demo resolved `public-api`, the file-first
probe retained `public-api` and `project-views`, and both language paths
reached install, verification, update, rollback and scope documentation.

Two isolated Windows native clients used no-hooks A (`0.2.39`, `f2e9187`) and
B (`0.2.40`, `edbfb49`). Claude Code 2.1.280 used disposable user scope.
Codex CLI 0.160.0 used its disposable home. Each installed A from the Git
feed, selected B through the native update path, and then replaced only its
isolated registration with the retained, verified local A catalog.
The Git head stayed at B. `pws-sync --check` and the existing CLI route
confirmed the retained package. Both clients refused stale fixture source
under B and recovered after the exact file was restored. The fixture and
default settings hashes matched, including the Claude settings sentinel.
The replay used the stable-named candidate. Claude's local, project or mixed
scopes, the beta adaptation and fresh model invocation after rollback have
separate evidence. Codex App Server's fresh discovery was part of its check.

Claude's independent text review requested clearer unpublished-channel
labels, distinct catalog and release receipt pins, precision about scopes
and a separate claim for actual model use. The second review accepted the
draft and its remaining copy refinements were applied.

The first hosted checks caught two English links to named HTML anchors outside
the package's supported heading parser. The follow-up used canonical heading
slugs and verified both languages through the PWS parser. Windows local exact
preview verification ran 645 unit tests with 9 platform skips and all 19
fixture tests passed. The first local attempt inherited an incomplete Git
configuration overlay, which was removed only from the local fixture process.
The [final PR run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47238279652)
passed all six OS/Python jobs and packaging on the exact checkout, with
release skipped. The 110 files matched the independently built preview
artifact. The unchanged ZIP hashes to `b052152c7a62b06c0ee9d70a42b5253969f89629df9256bbf9383665759103d0`.
The preview's release receipt `9efcfdb79f03747c54bc29facd238403de4614291b2f4e9c3d372cb11d3b87a5`
binds its own source commit. Both pinned channel catalogs and package bytes
verified.

### Cross-stage release evidence check

The DSH witness, composed hosted CI and bilingual onboarding closure exposed
three versions of the same evidence gap. A scripted host adapter can exercise
delivery without showing a model chose the Skill. Green component branches
can omit the exact integrated tree. A writable fixture feed can make rollback
easier than it is for a user. Keep the invoked host and profile, checkout
SHA and package digest, and consumer permissions with each witness. Future
checks can reuse prior runtime evidence for a byte-identical package while
still issuing new receipts for the actual reviewed and eventual main source.
The new consumer rollback route reduces the M1-B and M1-H operator work.
Actual-main CI and receipt, authorized publication, and a fresh per-machine
default-profile check remain pending. OBS-3 still has its recorded demand gate.

### Verify the source that Claude loads after a local rollback

R5 now includes a freshly loaded rollback witness. Backstage TechDocs separates
external generation from the reader that fetches published bytes. In PWS the
generated verification bundle and the runtime Skill path are separate evidence.
[Backstage TechDocs](https://backstage.io/docs/features/techdocs/configuration/)

On Ubuntu Claude Code 2.1.332, install pinned Git A (`0.2.39` from `f2e9187`),
update to B (`0.2.40` from `edbfb49`), then use the documented user-scope local
marketplace substitution to return to the verified A. Keep the scratch Git
feed on B. Account enrollment, default settings, plugin registries and fixture
bytes remain outside the change. Measure explicit receipt match, the path
in the fresh session init and independent tool use separately. The same
synthetic task named proposed files, both ownership obligations and the rule
to find. It did not name PWS or include its cache path.

| Fresh session | Plugin initialized from | Skill selected | Bundled CLI | Governing Wiki page observed | Project files read by Read | Wall time |
|---|---|---|---|---|---:|---:|
| First A | Verified A cache | Yes | One attempt denied by the trial permission rules | Yes | 12 | 29.7 s |
| Updated B | Verified B cache | Yes | One useful partial result | Yes, through a shell read | 9 | 27.6 s |
| Restored A | Verified local catalog | Yes | One useful partial result | No | 2 | 30.3 s |
| Restored A, guided follow-up | Verified local catalog | Yes, explicitly requested | One useful partial result | Yes, both owner pages | 7 | 23.8 s |

The three no-PWS prompts and the initial guided prompt reported the expected
owner and rule markers. A second guided response used structured output and
was checked for both exact anchors, false registration, `None` for unavailable,
`[]` for successful empty, and the exact regression. It called the restored
CLI and read both pages through shell reads in 8.2 s. A partial context is the
expected exit 1 with retained co-owners and an unregistered path in this task.
The Read counts exclude shell reads. The ordered samples and the permission
denial prevent a performance or correctness-rate improvement claim.

The first observer treated only the inventory cache as an eligible runtime
path and counted every Bash error flag as a failed CLI result. It left the
post-rollback loaded path unclassified. The instrumented replay separated
the cached and local catalog paths, checked result bodies for partial context,
and distinguished direct reads from shell reads. The restored A loaded in
place and invoked its helper from the verified catalog. A static negative
control modified one Skill file in the disposable catalog after all model
sessions had ended. The cache still returned `same` and exit 0. The observed
runtime folder returned `invalid_target` and exit 2, and the pinned catalog
check rejected the changed snapshot. Exact restoration recovered all checks.
The restored A helper separately refused a post-rollback source edit. Exact
source restoration returned both owners and preserved every Wiki byte.
The unchanged fixture and profile were reverified. An independent Edge
Claude review accepted this narrow claim. The guide links the documented
local relative-path loading rule and uses the tested runtime verification
target. The existing transcript doctor already has a scoped path matching
interface. [Claude Code loading reference](https://code.claude.com/docs/en/plugins/loading#in-place-and-copied-plugins)

The three working machines' default Claude user-scope inventories still
reported 0.2.39 with corresponding manifest versions. Windows' directory
marketplace and the legacy registered package roots on macOS and Ubuntu
did not match the tested A or B in the two sampled Skill files. The separately
sampled default standalone directories where present did not match either.
These samples do not identify a live session or prove full package contents.
The actual main artifact, authorized channel publication and per-machine
production activation still control the next rollout. No default profiles
were switched.

The exact merge preview `60ffc38` passed all six OS/Python jobs and packaging. The release job skipped. Its 110 downloaded files matched the independent build, both candidate catalogs verified, and `pws-sync --check` matched the package. The ZIP is byte-identical to the earlier tested B at `b052152c7a62b06c0ee9d70a42b5253969f89629df9256bbf9383665759103d0`. The preview has its own receipt `aa34dfe6c97cd956cddbfe56e865c8e4e2b6cec03286eade2b62b4798cd8c463`. A separate clean Ubuntu checkout of the exact preview ran 645 unit tests with one platform skip and 19 fixture tests. [Pull request CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47242364451) · [Head push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47242364229)

### First-channel handoff and formal release identity

The current canonical `main` is `2fbe0d1`. Read-only GitHub checks found no
beta or stable heads, no tags or releases, no listed rulesets, and immutable
releases disabled. These settings are a point-in-time observation. The
reviewed composition now includes [#38](https://github.com/sairaisaika/projectWikiSkill/pull/38)
on the bilingual [#6](https://github.com/sairaisaika/projectWikiSkill/pull/6) tip.
All live dependency heads in the selected integration were ancestors of
`d3909a7`. Its reviewed merge tree against current main is `de3eb5e`.

SLSA's separation of artifact provenance from verifier expectations informs
the first-channel receipt. PWS pins the exact build source, release receipt,
catalog receipts and ZIP from the independently identified CI job. A local
rebuild can confirm those bytes. The rehearsal does not add signatures or
claim a SLSA level. [SLSA artifact verification](https://slsa.dev/spec/v1.2/verifying-artifacts)

The first beta and stable planners were replayed against disposable Git
catalogs with actual #6 hosted artifacts and again with the exact #38
preview build. An empty catalog gave `beta_ready`. Stable needed an approved
retained beta. The approvals and first writes in this exercise affected
only the local refs. Repeating after the stable ref was created returned
`unchanged`. Early stable, stale head pins, a commit outside retained beta,
and an earlier same-version and same-ZIP candidate with different source and
receipt were rejected. Editing just the canonical version manifest caused
`stale_index` and an explicit rejection of the mismatched packager inputs.
Restoring the file recovered packaging ownership and kept both indexes intact.

At the GitHub interface, `target_commitish` can be a branch even for a
valid lightweight release tag. The read-only API showed this on
`actions/checkout` `v7.0.1` and `sharkdp/bat` `v0.27.0`. The first
Claude review identified this compatibility gap. The new regression failed
on the unchanged candidate before the one-predicate correction in #38.
The resolved Git ref, receipt and digests carry identity. Publication still
detects metadata changes through the existing inventory checks. The
follow-up Claude Web review found no blocker in that scope. A moved tag
with exact-looking metadata failed. A non-prerelease baseline with both
assets passed in the fake API. An empty release inventory, tag alone and
draft each failed to establish a baseline. The complete draft and wrong
receipt controls were tested explicitly. Those reads requested zero writes.
[GitHub release fields](https://docs.github.com/en/rest/releases/releases#create-a-release)

Exact PR preview `dc885a1` passed all six Windows, macOS and Ubuntu CI jobs plus packaging. The release job was skipped. The 110 downloaded files matched the independent exact preview build, including the byte-identical previously tested ZIP and the preview receipt `749bb1c689f526240e0ff529d62cd2f5db91c110a998b0af9a35c736ba0c250a`. Both pinned channel catalogs verified. The push run also passed. [PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47246433331) · [Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47246399380)

| Decision | Evidence required before taking it |
|---|---|
| Integrate into main | Approve an integration PR against the current main and disposition of the dependent drafts. Match the reviewed tree and record the actual merge commit. The current #38 target is #6's review branch. |
| Cut first beta | Authorize the writer and the exact main SHA; require its successful main-push matrix and packaging. Compare the archived ZIP, release receipt and beta catalog with the corresponding independent pins. Read the two expected channel heads immediately before writing and verify the new beta by reading it back. |
| Promote to stable | Record host acceptance and approval of the retained beta commit. Use the same source, ZIP, release receipt and pinned catalog plan. Re-evaluate either changed channel head before writing. |
| Establish first formal release | Obtain separate approval. With the actual main artifact, verify the exact lightweight tag and both intended assets on the draft and after publication. Use authenticated readback and compare the downloaded ZIP and receipt to the CI pins. If only a tag, an incomplete draft or a failed published readback exists, inspect that state before any new action. The automatic gate stays off. |
| Roll out to default profiles | Obtain the rollout decision. Verify the active Skill source, exact bytes, fresh invocation and Wiki use individually on macOS, Ubuntu and Windows. Retain the known rollback snapshot. |

Temporary catalogs and simulated API reads exercised the supplied data and
existing refusal paths. Actual GitHub write permissions, draft visibility,
server behavior after an interrupted write, and default-profile delivery
require production-scope acceptance. None of the draft reviews or green
preview jobs constitutes that authorization.
