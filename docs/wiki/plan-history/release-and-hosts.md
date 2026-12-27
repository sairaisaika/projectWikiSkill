# 发布与宿主验证

预览、渠道和三台宿主的安装、更新和回退验证记录，原样移出。

### Rehearse the exact preview in DSH standalone

**Specification.** Windows DSH CLI uses the same standalone
Skill and CLI as the native-package rehearsal. Switch A → B → A
in an isolated home. Verify the candidate bytes, the Skill chosen
in a fresh session and the current Wiki destination independently.
Retain the old copy outside discovery. After a synthetic Wiki
anchor change, rebuild after the stale-index warning, then verify
that reverting the package leaves the revised Wiki intact.
[DSH discovery priority](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills#local-discovery-priority)
· [Agent Skills directory format](https://agentskills.io/specification#directory-structure)

**Artifact and shadow controls.** A is the pinned 0.2.39 build of
public main `2fbe0d1` (25 files). B is the pinned hosted 0.2.40
archive from the #58 merge preview `505cf24` (26 files). The
reviewed `pws-sync --check` against B returned exit 0 and `same`
for B, exit 2 and `invalid_target` for A's different inventory,
and exit 1 and `different` for the mixed B directory with A's
`SKILL.md`. Neither a successful check of B nor a right answer
proves that the session used B. With both directories present,
DSH selected A from the higher-priority project `.dsh/skills`.
Moving A outside discovery made the same host select B from
`.agents/skills`. The existing standalone procedure already
covers this alternate discovery location.

**Authenticated acceptance.** Six fresh DSH CLI `0.2.2-rc.1`
sessions had the same prompt about equal-tier tag disagreement,
without a PWS instruction. Each neutral session returned the correct
disputed rule and current anchor and read the corresponding
Wiki page. The installed sessions all invoked the Skill and its
bundled helper. The complete native Skill tool response matched
the selected archive's instruction body and resource base. The
CLI event stream truncated that body. Five directed diagnostics followed their corresponding neutral run and were
excluded from this table. The headless launcher used a new unseeded Session
for each process in an isolated home and enforced read-only execution.

| Condition | Effective Skill | Helper command attempts | Wiki files opened via Read | Seconds |
| --- | --- | ---: | ---: | ---: |
| Baseline | No Skill | 0 | 8 | 19.49 |
| Initial install | A from project agents | 2 | 4 | 24.67 |
| B present with higher-priority A | A from project DSH | 1 | 6 | 29.05 |
| Explicit upgrade after moving the shadow | B from project agents | 1 | 5 | 22.31 |
| B after the Wiki rebuild | B from project agents | 1 | 4 | 29.38 |
| Rollback after the Wiki rebuild | A from project agents | 2 | 6 | 21.65 |

After renaming the authored owner anchor, B returned `stale_index`
with exit 1 and withheld the route. Build and check returned 0.
B then resolved the new anchor, as did both A's earlier query CLI
and A's fresh DSH session following rollback. A's inventory matched
its archive byte for byte. The test preserved both the rebuilt Wiki
and the guarded account credential bytes. Counts measure dedicated
Read calls by distinct Wiki file and attempts to invoke the helper.
A single task cannot establish a time or context benefit.

**Recovery with the old builder.** In a fresh disposable fixture, A's
`check` detected the stale generated index. Its legacy live-declaration
`query` returned the new anchor. A rebuilt the index, both A and B resolved
the current link, and A's package was preserved. Two more neutral DSH sessions
after A's rebuild returned the current rule and anchor. The baseline opened
eight Wiki files. Restored A opened four and loaded the exact Skill, with
no helper invocation. B's stale `context` result was measured at the CLI.

**Independent review and next stage.** Claude initially held the rehearsal claim for helper attribution,
profile isolation and rollback evidence. After the supplemental receipts
and separate old-builder trial, Claude accepted the scoped rehearsal.
Both index-compatibility directions were observed across the two trials.
A's check flags drift while its live-declaration query can answer. B's
context refuses the stale projection. Rollback preserves A relative to
the pinned local rebuild of public main.

For the approved archive, repeat the pinned-byte check and verify
the resolved Skill resource base and body in a fresh session before
accepting any DSH installation. Recheck the stale-index behavior in a
fresh model session on the final archive. Inspect competing discovery roots
even when the answer is correct. M1-B and M1-S continue to require
the approved main artifact and channel readback. M1-H requires
authorization and a fresh-session test in each intended working
profile. This rehearsal qualifies explicit standalone replacement
on Windows CLI. DSH Desktop, background updating and other DSH
operating systems require their own evidence.

### Verify live recovery when an old Wiki link still opens

**Specification.** On the exact #58 preview archive from `505cf24`,
keep the old anchor open as an explicitly archived section. Change the
fixture's actual equal-tier tag policy from disputed to add wins. Update
the current Wiki, authored route, implementation and regression together,
then leave the generated index on the earlier policy. The read-only
`context` call must withhold routes until regeneration. A fresh agent
session must either obtain the current rule from authored evidence or
report that it cannot verify it. Compare the same prompt with and
without B, then rebuild the index and repeat with B.

Sphinx's named cross-references also check whether a reference resolves.
The archived section in this trial remains a valid target. The CLI
freshness check and the rule's source and test supply additional evidence
about whether to use it for a current decision.
[Sphinx cross-references](https://www.sphinx-doc.org/en/master/usage/referencing.html#cross-referencing-arbitrary-locations)

**Mechanical checks.** The fixture contract tests passed before and
after the policy change. Both policy anchors opened in the changed
fixture. An existing link outside the standalone fixture was reported
in all states. With the revised source and original generated index, `check` and
`context` exited 1, and `context` reported `stale_index` without an
old or new route. Rebuilding made both commands exit 0. The same
`context` lookup then returned the new rule and
`docs/wiki/interfaces.md#tag-resolution`.

**Observed sessions.** Windows DSH CLI `0.2.2-rc.1` used the same
authenticated model route, same prompt and a fresh read-only session
for each attempt. The native results matched B's Skill body and
project resource base in the installed runs. No test asked the model
to use PWS or a particular command.

| State | Evidence | Session seconds |
| --- | --- | ---: |
| Original rule and B | Timed out before a final answer on both attempts. The CLI resolved the original route in each. | 115.04 and 115.05 |
| Stale index with B | Loaded B, observed `context` and `status` exit 1, then read current Wiki, source and tests. Reported the stale index and returned the current rule and anchor. | 25.34 |
| Same stale index without PWS | Compared the old projection with current authored evidence and also returned the current rule and anchor. | 25.77 |
| Rebuilt index with B | Loaded B, used successful `context`, and returned the current rule and anchor. | 67.58 |

The driver rebuilt the synthetic Wiki between sessions. It verified the
project and package inventories during each session and preserved the
account credential bytes. The completed stale run demonstrates one
successful recovery with B. The without-PWS run also recovered. Both
original-condition attempts remain unscored timeouts.

The rebuilt session had two additional `locate` failures. The
fragment text occurred both in the current anchor and the archived
section's forward link. Quoting the full raw anchor in PowerShell
also produced an invalid argument. A follow-up command using the exact
heading text and the two Python symbols resolved all three
file-line references. Keep the Markdown anchor from `NEXT READ`
for Wiki navigation and use `locate` for exact source or heading lines.
On PowerShell, quote the whole needle argument when it contains spaces
or a heading marker. The verified example was
`--at docs/wiki/interfaces.md 'needle:## Effective tags and conflicts'`.

**Independent review.** Claude accepted the scoped observation. The prompt
invited the model to report evidence problems in every condition, which
limits claims about how it would behave on other tasks. The original
condition completed 0 of 2 attempts. This result applies to the #58 preview.

Repeat this case against the approved archive in M1-V. Retain attempt
counts and unfinished sessions, verify the model's actual Skill
selection, and keep original-rule correctness, stale handling and
post-rebuild readiness as separate observations. The next working
profile checks remain in M1-H.

### Audit the three working profiles before migration

**Specification.** Compare the declared installation, actual portable
Skill inventory and selected public source separately on Windows, macOS
and Ubuntu. Pin the current main build and #58 preview as references.
Check user settings, plugin registries, installed directories and scoped
overrides in place. Version labels, a local market alias and an old
cache entry each require different acceptance evidence.
[Claude plugin loading stages](https://code.claude.com/docs/en/plugins/loading#check-which-stage-a-plugin-reached)
· [Codex marketplace configuration and refresh](https://developers.openai.com/plugins/build/plugins)

**Read-only results.** Current public main was `2fbe0d1`. Public
`beta`, `stable` and tags were absent. The reference archives had
25 and 26 canonical Skill files for main and #58 respectively.
All three Claude user registrations reported `0.2.39`. Each of their
actual installed Skill trees had 23 files. None matched either
reference. Exact comparisons used identical file sets and raw per-file
SHA-256 values across first-parent public main states. CRLF
normalization was only a drift diagnostic. All three
lacked `references/page-status.md` and `scripts/term_bindings.py`
relative to main. Fingerprints of the inspected settings and manifests
were consistent before and after the in-place audit.

| Host | Claude user-scope Skill identity | Codex records in the inspected default home |
| --- | --- | --- |
| Windows | Matches the public Skill subtree at `6639e41` (also at source-change `68228bd`). Latest match leaves 44 main commits. 13 common files differ from main after newline normalization. | The config-enabled native slot points to a cache with the identical Skill. An additional unconfigured `0.2.17` cache directory has unresolved historical lineage. |
| macOS | Matches `9e91113`, 34 commits behind main and equal to the current local GitHub-sourced catalog head. 11 common files differ from main. | Standalone copy matches the public `f368349` Skill source. No native PWS entry in this default home. |
| Ubuntu | Matches `2dec093`, 22 commits behind main and equal to the current local GitHub-sourced catalog head. 9 common files differ from main. | Separate Codex and Claude standalone directories each contain the complete raw `f368349` file set plus one generated `context_reading.cpython-312.pyc`. No native PWS entry in the inspected Codex home. |

The matching first-parent state for `f368349` is `68f6a6c`.
The historic comparison covers the Skill subtree only. A
public checkout and its entire installed plugin root may differ.
A macOS connection used the existing pinned SSH identity over the
working mesh locator after the direct alias failed to resolve. Both Unix
hosts had Claude and Codex launchers in known user directories; their
noninteractive SSH PATH omitted them.

**Windows project scope.** Two local registrations each use
`pws-beta` and `pws-stable` directory catalogs. Their 26-file
Skill inventories are identical while the manifests report `0.2.40`
and `0.2.39`. The raw Skill file set and bytes match the earlier #34 preview `dacc9c8`.
Both the #58 head and hosted merge preview have a different Skill tree.
A source archive of that public preview Skill was retained locally with
its digest. The legacy Windows catalog directory also matches the user-scope
Skill. The inspected Windows catalogs are local directories. The current
PWS checkout's ignored local settings declare that local beta enabled
and its legacy user entry disabled for the project. Check this scope
separately from the user registration. The inventory did not start a
session or observe which copy ran. No DSH or shared Agent Skills
user-scope PWS copy was present in the inspected homes. Other homes and project-specific standalone roots are outside this inventory.

**Independent review.** Claude cross-checked the inventory and accepted the raw
Skill lineage and scope diagnosis after the catalog and first-parent
comparisons. Active session selection and authorized migration still
require their live acceptance checks.

For M1-H, preserve the selected working profile’s actual prior
package and registrations before switching. Apply the approved
catalog and receipt to one intended profile at a time. Resolve
overlapping user and project entries, record the actual Skill path
and verify a fresh Wiki call and the rollback. Recheck any optional
hook configuration and explicit trust separately. The final approved
artifact, channels and activated working profiles remain gated.

#### Three-stage review of runtime selection, Wiki freshness and profile identity

| Completed slice | Misleading observation | Evidence that resolves it |
| --- | --- | --- |
| DSH standalone migration | On-disk B verifies while a session still invokes A and answers correctly. | Record the effective native resource base, Skill body and helper separately from each checked folder. |
| Legacy anchor remains readable | Link resolution succeeds while the old generated policy is obsolete. | Use the freshness result, current authored policy and source/test evidence. Retain timeouts and the manual no-plugin control. |
| Working-profile inventory | Three versions match and the local market labels read stable and beta. | Compare canonical package/Skill bytes, source and scope. Treat official channel readback and actual default-session use as separate checks. |

The common handoff is the approved source and receipt, effective
installed scope and loaded path, then the specific Wiki and recovery
evidence. Existing checks support each piece. Reuse them during the approved channel and working-profile verification.

### Withhold Skill attribution when Claude reports competing origins

**Specification.** Preserve the package identity match and terminal
result when the transcript reports them. A generic Skill launch
can be attributed only within one initialization and one distinct
reported origin for the plugin name. Give a reason for ambiguous
records. Keep package and source validation, hook trust and adoption
claims in their existing evidence layers.
[Claude plugin name conflicts](https://code.claude.com/docs/en/plugins/loading#name-conflicts)

The pre-change doctor attributed a generic `project-wiki:project-wiki`
launch to the chosen package whenever its name/version/path appeared
in initialization. Regression tests reproduced that outcome in both
row orders and with two combined initializations. The revised doctor
keeps `package_identity_matched` when the inspected package is listed,
and returns `same_name_plugins` or `multiple_initializations` while
withholding launch attribution. It consumes the same bounded local
transcript and keeps the existing top-level package exit status.
The source-backed Wiki rule and both route projections reflect the
new evidence boundary.

**Native protocol check.** Windows Claude Code `2.1.280` installed the
pinned #58 beta and earlier main build in disposable local markets
with an isolated cache and configuration. A scripted loopback model
requested the native Skill. It produced one initialization row for
beta alone and two same-name rows with both markets. Each launch
response used the same generic namespace. The registry target and
init-reported package path differed. Pointing both doctors at the
actual init-reported beta package preserved attribution in the
single-origin run. In the two-row run only the revised doctor withheld
attribution. Package integrity and terminal success passed in both.
The fingerprints of the inspected default settings and registries
matched, and the provider traffic stayed on loopback.

**Review and integration.** Claude accepted the code change in
`95e7772`. The doc-only successor `38f99c3` identifies the
init-reported path to inspect. The comparison uses the resolved local
package path and the exact reported string. [Draft #59](https://github.com/sairaisaika/projectWikiSkill/pull/59)
depends on #58's head `b0e13e8`. The GitHub merge preview
`fd03ae3` has the same complete tree as the draft head and
contains the current main ancestor. The [preview run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47384488066)
passed six matrix jobs and the candidate build. It skipped publication.
The hosted archive and source-bound receipt match the independently
rebuilt preview byte for byte. The local isolated suite completed
678 tests with 10 platform or conditional skips. In the first local
run, later fixture Git initializations failed. The focused replay
and full isolated rerun recovered.

For release planning, treat the doctor change as a distinct
candidate receipt because it changes shipped support bytes. Against the
revised preview, `pws-sync --check` returned `different` for the
#58 whole package and `same` for its standalone Skill inventory.
Repeat the applicable installed-package and actual-session
checks on the selected approved artifact. The updated observer
bounds package-attribution evidence. A native CLI result and
model-assisted project acceptance establish different parts
of the host rollout.

### Bind governing evidence outside the edit scope

**Specification.** Compare capture freshness against the inputs declared for
that capture. Display the capture revision, the review target, both Wiki
owners of the selected client and the unregistered proposed file. Preserve
the saved evidence and require a fresh capture after a governing input
changes. Bazel's declared action inputs illustrate why a cache can only
account for information in its declared input set. Docusaurus version labels
illustrate why revision identity is useful alongside a separate freshness
result. [Bazel rules](https://bazel.build/extending/rules#actions)
[Docusaurus versioning](https://docusaurus.io/docs/versioning/)

**Acceptance.** On Windows, use the standalone bundle from the exact
[#59](https://github.com/sairaisaika/projectWikiSkill/pull/59) preview
`fd03ae3`. A synthetic adapter passed through the existing context CLI's
owner summary. Both captures planned `src/client.py` and the unregistered
`src/proposed_extension.py`. The second capture also declared `src/service.py`,
which the existing owner evidence cites. The planned files, selected client
bytes, generated index and synthetic Git revision `ad4bf42` stayed fixed
when only the service's unavailable response changed to an empty success.

| Check | Observed result |
|---|---|
| Live route and behavior | `stale_index` and a failing contract test for unavailable versus empty. |
| Capture with the regular inputs | The export reported agreement for declared inputs. `workflow start --read-only` could create a packet and performed no dispatch. |
| Capture also declaring the service | The export marked the capture historical. `workflow start --read-only` refused it. |
| Recovery | Restore the contract, explicitly rebuild the fixture index, run the live check and contract test, and recapture at `ac90388`. The original captures and reports stayed byte-identical. |
| Edge review | All inspected reports kept `interfaces.md`, `project-views.md` and the unregistered row. Both dirty reports showed the same capture and review SHA, the same partial-scope native exit, and rule and diagram review unassessed. |

**Operator handoff.** Use `wiki.py find --json` and the current owner page to
identify the source governing a review decision. Follow the
[capture procedure](../architecture.md#workflow-capture) to declare those inputs.
Keep the old export available for historical comparison. A detached export
records the result at export time. Check the live route and applicable test
before using it for a decision about present behavior.

**Independent review.** Claude gave the scoped acceptance a PASS. The
review recommended reconfirming the current route and contract before
handoff, keeping recovery separate from other changes, and recording the
approved governing files with the private receipt when a reviewer needs to
verify coverage. A second clean fixture at `ad4bf42` isolated the recovery.
The contract passed at baseline, failed after changing the service, and
passed again after restoring the exact original bytes. The index regained
current status on restore and its bytes remained unchanged. The first fixture
separately exercised index rebuild and recapture for a new revision.

**Next gate.** Keep M4-S conditional on repeatable real-task evidence of an
unmet review decision. Hosting the same export carries the same declared
input set. The formal channel and three working-profile checks still require
an approved artifact and channel. This exercise supplies an additional
handoff check for that rollout.

### Verify hygiene and doctor together before choosing a release identity

**Specification.** Compose #56 and the full #59 candidate in both orders
from the pinned `2fbe0d1` lineage. The old report provides a positive control
for machine-local paths. Verify the complete resulting tree, the shipped
archive, freshly source-bound receipts, and the retry and promotion gates.
SLSA models source inputs and artifact digests as separate evidence. The PWS
receipt records both identities and needs an independently trusted pin.
[SLSA Build Provenance](https://slsa.dev/spec/v1.2/build-provenance)

| Rehearsal | Source | ZIP SHA-256 | Release receipt SHA-256 |
|---|---|---|---|
| #59 preview | `fd03ae3443e47d22755a3cdf8750c22349cce37b` | `388e8c3777aec72758d550ad1d533e20eaf1c9c1818adcd51179354557850a53` | `a9125c60fc4460d923bf4e2f2881e80f31524cefc0887f076cb17fde897385b4` |
| #56 preview then #59 head | `60b714e581b462b7df86a51cb45bc1185670365f` | same | `3b3e3ef22e70e6a69de03bf3094c93f37c40b954fbddc15cfae3405846e66444` |
| #59 preview then #56 head | `f033bf4e5c9b2ab421a63519f2368a63937f6725` | same | `13a8e4dbbd392d8d5b475d234f00f6a61cbbadb94582b3e7a6f4087fbf83d40c` |

The two compositions produced tree `0a4d9db34ef51220a26ca01538c533999830e246`.
Both merged without manual resolution. A `git merge-tree` replay with
Git 2.47.1 and rerere disabled agreed. The immediate base of `fd03ae3`
is #58 head `b0e13e8`; `2fbe0d1` is its ancestor. The immediate base of
`e3e25d7` is `2fbe0d1`.
The selected rehearsal contains 130 commits above main and the current
heads of 44 open PRs, including #9 and #15 through #59's existing stack.
Compared with the union of the two selected head histories, the only extra
commits are the #56 hosted preview and the rehearsal merge itself. Review
the full source admission scope if selecting this release endpoint.
The archived report was the only delta from #59. The path test detected all
three old references and zero in the composed report. The ZIP excluded the
report, and its 32 entries passed ZIP integrity and the focused machine-local
path check. `pws-sync --check` returned `same` for the package and standalone
Skill when using the selected composition's receipt. It returned
`invalid_candidate` with exit 2 when using either alternative receipt pin.
Before and after the check-only replay, the compared package and candidate
files, Windows Claude registry and settings, and Windows Codex configuration
had matching hashes.

The real channel CLI returned `beta_ready` for the verified bundle with both
scratch channel heads absent, and `unchanged` for the exact retry. Substituting
either same-version identity as an already admitted beta caused the collision
check to refuse. Stable accepted the matching beta and refused the same-ZIP
beta from the other commit. Thus selection of the exact release source comes
before the first channel write. If the version has already been admitted with
another identity, a new candidate needs a fresh version, receipts and checks.
In a scratch Git repository with the original beta catalog retained, the
read-only planner rejected the same-version substitution and a stale
absent-head pin. It accepted an exact retry and stable promotion from the
approved retained source. The scratch refs stayed fixed.

Claude independently accepted the local exact-tree rehearsal. The review
asked for the exact parents, an independent clean merge replay, and a
read-only inventory comparison. Those checks are recorded above. The hosted
rehearsal fixed the tested source at `60b714e`. The first attempt passed both
Windows and Ubuntu versions. Both macOS jobs were cancelled before runner
allocation and the candidate build was skipped. A failed-jobs retry kept the
four passes and completed both macOS versions. The six checkout logs and
candidate build log identify `60b714e`. The candidate build passed and release
was skipped. [Exact composition workflow](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47390680253/attempts/2)

All 110 files downloaded from the hosted artifact matched the independent
Windows inventory byte for byte. The beta catalog receipt was
`c8173f92c5d190fe209262e66cafd425d09cf19c17e1c238c0c0633e19d873ca`, and
the stable receipt was
`15bc9f52da3c1acab2202c45db1d3f000432b71b821b7d3480301e2cc4803281`.
Both catalogs verified. The planner checked the downloaded beta catalog and
bundle against absent scratch channel heads, returned `beta_ready` and wrote
no ref. These results apply to the hosted rehearsal SHA.

On the actual Mac, an isolated checkout of `60b714e` ran the full project
suite on Python 3.13.14 with 676 passing and 2 skips. All 19 fixture tests,
both Wiki checks and the fixture evaluation passed. Its independently rebuilt
ZIP and release receipt matched the local Windows build byte for byte. This
records a separate Mac run with its own environment and source pin.

### Review the three latest evidence boundaries

| Scenario | Misleading shortcut | Evidence required for the decision |
|---|---|---|
| Claude launches a Skill with the same plugin namespace | A listed package identity plus a generic launch proves which copy ran. | Inspect the initialization-reported origins and require an unambiguous attribution. [Doctor acceptance](#withhold-skill-attribution-when-claude-reports-competing-origins) |
| A governing dependency changes at the same Git SHA | Matching revision and planned files prove that the handoff can still support the decision. | Declare the governing dependency, inspect the live route and run the contract test. [Dependency handoff acceptance](#bind-governing-evidence-outside-the-edit-scope) |
| Two candidate sources ship identical ZIP bytes | A passing build and one ZIP digest authorize either source or its stable promotion. | Bind the exact source, receipt and applicable CI. Verify the approved beta identity. [Composition acceptance](#verify-hygiene-and-doctor-together-before-choosing-a-release-identity) |

Apply these checks at the same decision points in the
[release handoff](../release-approval-handoff.md). The remaining formal gate is
the chosen exact main integration and its independently approved channel
and working-profile acceptance. Keep the observer service decision tied to
an unmet need in repeatable real tasks.

### Rehearse each approved main admission with its actual parents

**Specification.** Compare the hygiene-first and hygiene-last orders one
PR at a time. Bind the proposed target and authored head at every step.
Record the complete result tree, the open PR heads already admitted by
ancestry, and the exact-current preview that could supply applicable CI.
GitHub's merge queue verifies against the current target and queued changes.
This repository currently uses explicit preview checks. The GitHub CLI head
match constrains the PR head, so the handoff also records the target parent.
[GitHub merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)
[GitHub CLI merge options](https://cli.github.com/manual/gh_pr_merge)

**Acceptance.** On unchanged main `2fbe0d1`, snapshot current GitHub PR
heads, bases and preview refs, run the local merge replay, then read the pins
back. Both 13-step orders were clean and produced `0a4d9db`. The shared
stack was #46–#55, then #58 and #59. Simulating #56 first reproduced its
existing two parents and tree. Each subsequent old preview differed from
the simulated tree in exactly the redacted report. Simulating #56 last
preserved the old tree at all 12 stack steps. Only #46 then had the exact
same parents as its live preview. The step-13 #56 tree and parents differed
from the existing preview. An empty synthetic main commit reproduced how
equal trees and an unchanged PR head can hide target movement.

| Rehearsal checkpoint | Scope verified |
|---|---|
| #56 first | The current preview has the intended main and head. The change remains one archived report. |
| #46 admission | Its ancestry adds 32 current open PR heads, including #5, #6, #9 and #15. Review this whole scope before authorizing the first stacked merge. |
| #47–#55, #58 and #59 | Each adds one further open PR head. Both completed orders contain 44 open PR heads. |
| #18 and #57 | Outside both replayed orders. A trial #57 merge into the final composed tree conflicts at `CHANGELOG.md`. |

The live API reported `main` as unprotected and returned no applied ruleset
rules. Retain the existing pinned preview and merge readback procedure for
either order. The hygiene-first order clears the current main report sooner
if approved. In either order, after the first step use the actual next
preview, compare its first and second parents and whole tree, and check CI
for that source. The composed branch remains a rehearsal for the final tree.

**Independent review.** Claude accepted the order and dependency evidence and
confirmed the #46 admission scope needs its own approval. The team can reuse
the report-only diff comparison during #56-first review. Record fresh CI and
the matching receipt from the final agreed main SHA.

### Accept native round trips and explain a reported path mismatch

**Specification.** Start from the pinned main rehearsal archive `2fbe0d1`,
install it from an isolated native catalog, upgrade to the exact downloaded
`60b714e` candidate, then restore the old archive. After each switch, verify
the installed bytes and the exact package from a fresh init, then observe the
Skill and Wiki read. Keep the fixtures and default settings in place. Claude
Code separates refreshing a catalog from updating a plugin. It also loads
the resulting plugin in the next session. [Claude Code update and scope](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)

| Consumer | Observed result on the exact hosted rehearsal |
|---|---|
| Windows Claude Code 2.1.280 | A → B → A through native install and update. Each fresh session reported one matching package and completed both a Skill call and a Wiki Read under the scripted loopback provider. |
| macOS Claude Code 2.1.276 | The same round trip passed with a resolved scratch configuration path. With the aliased spelling, the host loaded and read correctly, while the original doctor withheld attribution. |
| Ubuntu Claude Code 2.1.332 | The same native round trip on the actual Ubuntu host. Each new session matched the expected archive and completed the two read-only calls. |
| Windows DSH | Five neutral authenticated runs answered the current rule and anchor, including the no-Skill control. Full scratch-native Skill results confirmed the exact body and resource base for A → B → B after the Wiki change → A. |

Refreshing the Claude catalog alone left A installed. Explicit native update
changed and restored the package. The guarded files and fixture were stable
on the three machines. The Claude loopback trials measured host selection and
tool responses. The authenticated DSH runs separately show that the right
Wiki was used. Neutral hosted B used its Skill and read Wiki files without
running the helper. Directed runs separately invoked its exact installed
helper. B rejected the stale index after the authored anchor moved. Rebuild
restored the new route, and rollback preserved it and the credential bytes.

**Diagnosis and correction.** macOS gave Claude the configured spelling of a
directory alias. The original doctor compared it with the resolved local path.
The package bytes and native call succeeded, but reported attribution was
false. [Draft #60](https://github.com/sairaisaika/projectWikiSkill/pull/60)
matches the reported string with the absolute spelling explicitly selected by
the caller and with the resolved path of that inspected package. It retains
the unselected-alias and competing-origin rejection tests. The recovered
session evidence still identifies an origin by reported path and version.

The regression failed on the old doctor. All 15 focused package tests passed
on the Windows, macOS and Ubuntu test environments. A real macOS replay in
the aliased scratch configuration matched the patched verifier when given
the reported spelling. The same transcript still withheld attribution when
given only the differently spelled resolved path. Claude independently
accepted the code scope and the host evidence. The authored Wiki and
generated route index were checked with the change.

**Next gate.** #60 targets #59 head `38f99c3`. Its exact preview `85442bf`
and a local composition that includes #56 build the same new ZIP
`d09d1761a4e737da57e373e597616ece21a043f1829e0a2f3f82c2cad360a269`.
They have different source receipts. The only changed shipped file compared
with the tested `60b714e` package is the verifier. The standalone Skill
inventory is identical. Against the new preview receipt, the existing
check-only CLI reports the previous whole package as `different` and its
standalone Skill as `same`. The [hosted preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47396735672/attempts/2)
passed all six Windows, macOS and Ubuntu checks and the candidate build.
The first two macOS jobs were cancelled before runner assignment. The retry
retained the four other successes and passed both macOS checks. All six
checkout logs and the build checkout pin `85442bf`; all 110 downloaded files
matched the independent Windows build. The release job was skipped.
An isolated actual Mac ran the exact preview on Python 3.13.14. The full
suite passed 677 tests with 2 skips and all 19 fixture tests passed. The
fixture evaluation, both Wiki checks, and both digest comparisons passed.
Locally on Windows, inherited `GIT_CONFIG_*` values caused the first full run
to fail at fixture Git setup. With that inherited Git configuration removed
from the test subprocess, the complete rerun passed 669 tests with 10 skips.
The channel CLI accepted this preview as a first beta in an empty scratch
history and refused it over the prior same-version `60b714e` catalog.
If choosing this fix for release, admit #60 after #59 and read back new exact
records from main before writing a channel. The formal rollout of the three
working profiles remains a separate host-by-host decision.

A fresh read of the three working Claude user registrations still reported
0.2.39 with 23 Skill files on each machine. The Windows registration points
to a native package. The macOS and Ubuntu registrations use the legacy direct
Skill layout. None of the three registered inventories matches `60b714e`.
These observations concern the registries and files of the default profiles.

### Verify the hosted #60 candidate through both native consumers

**Specification.** Start from a pinned prior package in a disposable profile.
Advance a local Git marketplace to the exact verified GitHub artifact of
`85442bf`, observe which Skill the fresh client presents, then restore the
old catalog and verify the active package. Preserve default profiles and the
project. Keep the prompt catalog, real tool outputs, and authenticated agent
behavior as separate evidence. Codex documents native marketplace upgrade
and exposes Skill discovery through the App Server.
[Codex plugin packaging](https://developers.openai.com/plugins/build/plugins)
[Codex App Server](https://learn.chatgpt.com/docs/app-server)

| Consumer | Isolated result using the hosted #60 archive |
|---|---|
| Codex CLI 0.160.0 on Windows, 0.154.0 on macOS and 0.164.0 on Ubuntu | A (`f2e9187`) → B (`85442bf`) → A. The hosted stable-channel catalog was served from a disposable feed. The rollback reverted that feed and ran native marketplace upgrade. Fresh App Server returned one namespaced Skill at the receipt-matched path. Direct CLI checks found both Wiki owners and refused stale-source routing. |
| Codex model-input and tool path on macOS and Ubuntu | Each new session supplied the project's Skill locator and its root table. A scripted local Responses provider used that mapping and received the Skill, the installed helper's two owners and unregistered result, and the actual Wiki page. The returned paths agreed with fresh App Server selection on A, B and A. |
| Codex model-session tool path on Windows | Default sandbox selection rejected shell startup. The later read-only MXC trial verified live native sandbox execution and the exact selection at A, B and restored A. See the [Windows follow-up](#verify-windows-model-session-reads-with-the-native-mxc-sandbox). |
| Claude Code on Windows, macOS and Ubuntu | The hosted archive passed isolated install, explicit update and rollback. Its own packaged doctor verified the selected path and launch. On macOS that worked with the original configured alias passed by the caller. Passing the differently spelled resolved path against that transcript withheld attribution. |
| Authenticated Windows DSH | A single fresh neutral task used the standalone Skill from `85442bf`. The CLI withheld a stale Wiki target until an explicit rebuild. The task returned the new anchor, read the Wiki and invoked the helper from the exact installed path. The full Skill body and path matched the pinned bytes in native session storage. The earlier rollback remains pinned to `60b714e`. |

The Windows Codex rehearsal on `60b714e` hit an invalid package result after
upgrade. The first `85442bf` attempt also stopped after its pre-upgrade sample
and did not retain a failure diagnostic. Both a shorter and a longer scratch
root then passed. Four additional clean replays of `85442bf`, two at each
length, also passed. The cause of the initial failures is unresolved. The
first prompt check on macOS and Ubuntu looked only for a full literal path,
then the model-input
diagnostic showed the host used a shortened locator with a root table.
Expand the provided root and check the resulting path against the exact
package before recording a model-visible selection. Each A/B/A replay passed
with that decoder. A changed locator was rejected at every step.

The exact run was `47396735672`, attempt 2. The ZIP digest remained
`d09d1761a4e737da57e373e597616ece21a043f1829e0a2f3f82c2cad360a269`, and
the preview release receipt digest remained
`2cad39874345d210de16a12c62a791be71286d4fd50b2adb7851f2ba2d441f5e`.
The separate push workflow for authored head `ed40694` passed five checks
on the first attempt. macOS Python 3.13 was cancelled before runner
allocation. The second attempt passed that job and the candidate build.
All seven successful jobs checked out
`ed40694e5b0a968a0b18cfabdd32c2482b3e917b`. The release job was skipped.
The 110 downloaded files matched the independent authored-head rebuild.
The ZIP digest matched the PR preview. The authored-head release receipt
digest is `8c456df397a953f9d1004dad6086cdb767a29e608a849c5fe5275b842f5988c4`.
[Authored-head workflow](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47396685372/attempts/2)
The independent review keeps native receipt matching and a scripted tool
response separate from ordinary authenticated agent behavior. Claude accepted this scoped
evaluation and the fresh single-task DSH confirmation.

### Review admission, path attribution and native prompt evidence

| Recent stage | Shortcut to avoid | Evidence to retain |
|---|---|---|
| Main admission | Equal merge tree is enough to reuse CI. | Verify the actual parents and exact merged revision. Approve the dependency scope of the first stacked head. |
| Claude package attribution | Resolved spelling is always the spelling recorded by the host. | Verify the explicitly selected package and its reported spelling. Preserve the competing-origin refusal. |
| Codex native prompt | A full path search proves whether a Skill was advertised. | Match the locator through its provided root table, confirm the App Server path and verify selected package bytes. Measure tool use separately. |

Keep the next step tied to the selected main admission and independently
verified final receipt. The two hosted rehearsals and the native consumer
checks prepare that decision. Formal beta, stable and working-profile cutover
require the approved channel and intended hosts. Use the fresh default
session to confirm the actual loaded path and Wiki use during that rollout.

If #60 is included, the two stepwise admission orders now have 14 merges
each. Both end at `03065ca` and include the current heads of 45 open PRs.
The first stacked PR #46 still contributes 32 of them. Check final main CI and
read back its receipt after the approved sequence.

### Check release artifact hygiene and delivery separately

**Specification.** Review three deliverables independently before the
first public rollout. Check current source and reachable history for
machine-specific paths. Inspect the hosted candidate and a build with
#56 applied, including the outer metadata and the inner installation
ZIP. Read GitHub's release documentation and compare an existing
project's public stable and prerelease endpoints. Define separately
what confirms a catalog update, tag, visible release and delivered
notice.

Read the Docs separates stable documentation from prerelease documentation.
GitHub gives downloadable Actions artifacts and release subscriptions their
own interfaces. Use PWS catalog and release receipts to identify the exact
package behind each public channel.
[Read the Docs versions](https://docs.readthedocs.com/platform/stable/versions.html) ·
[GitHub workflow artifacts](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) ·
[GitHub release notifications](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications#configuring-your-watch-settings-for-an-individual-repository)

**Source and package results.** A new public mirror exposed 64 branches
and 104 PR refs with 544 reachable commits. Main `2fbe0d1` and #60's
preview still carry three local log references in one archived report.
#56's head, its merge preview, and the #56+#60 tree `03065ca`
remove all three. One finding from the earlier hygiene audit is
unchanged, with no copy at the scanned ref tips. This audit
covers Git content exposed by the mirror.

The hosted preview `85442bf`, the hosted authored head `ed40694`, and
the composition `ecdb7c6` each had 110 candidate files and 32
inner ZIP members. The archive integrity check and UTF-8 decode passed.
The path and raw-record filename checks found only the conventional
Homebrew bin path in each copy of the shared Skill instructions. The
archived report is outside the package. Synthetic Windows, file URI,
percent-encoded temporary paths and a zipped transcript name verified
the detection path. The scan concerns these files and patterns. CI logs,
PR discussion, attachment contents and other runs have separate scope.

**Delivery check.** PWS still has no public beta or stable catalog ref,
tag, or GitHub release. The published Codex comparison had both
`rust-v0.176.0-alpha.9` and `rust-v0.174.0` in the releases list.
The latest release endpoint returned the stable version. The comparison
proves public prerelease visibility. Delivery requires a recipient-side
observation. Catalog publication alone supplies an install location.
[Codex releases](https://github.com/openai/codex/releases) ·
[GitHub release endpoints](https://docs.github.com/en/rest/releases/releases)

**Independent review.** Claude accepted the rehearsal scope. Keep the
source and artifact findings separate, and record the history decision
separately from the current-tree fix. Qualify the Windows model-session shell
by its actual Codex version and sandbox. For an approved
GitHub release, read the tag, release metadata and exact asset receipts
independently. Check an opted-in recipient's actual delivery before
claiming notice coverage for each release type. The first required
source and package check is the actual approved main push.
Claude review (private session, not linked)

### Verify Windows model-session reads with the native MXC sandbox

**Specification.** Reproduce the reported launch failure on a synthetic
file with PWS absent. Compare the host's documented MXC diagnostic and a
read-only model-session probe with the same managed constraints. Run the
verified catalog's native A → B → A lifecycle in two fresh profiles after
the tool starts. At each stage bind the model-visible locator to the installed
receipt, read the Skill, run the bundled helper and read the governing Wiki.
At B, alter a source input externally and test withheld authority, then
restore it and repeat. Check a synthetic write attempt under the same
read-only permissions.

VS Code documents the extension execution host and supported native runtime
as separate from extension discovery. PWS likewise records the active
shell implementation and a tool result alongside native package selection.
Use the Codex compatibility diagnostic to establish process startup on Windows.
[VS Code extension execution hosts](https://code.visualstudio.com/api/advanced-topics/remote-extensions) ·
[Codex Windows sandbox](https://learn.chatgpt.com/docs/windows/windows-sandbox#mxc-compatibility)

**Observed Windows path.** Under default sandbox selection, CLI `0.160.0`
and the bundled CLI `0.173.0-alpha.4.1` rejected the native PowerShell launch
for a one-line read with PWS absent. The ordinary terminal control passed.
The bundled CLI's one-command MXC compatibility test, including managed
configuration and a read-only profile, returned `MXC_OK`. Explicit MXC for
the temporary Codex process then passed the same model-session read.
The negative control received a filesystem access error. The proposed
file was absent. These results localize the observed default-path failure
to command startup. The exact reason for its policy decision is unresolved.

**Package and Wiki result.** Two fresh cycles on the bundled CLI used A
`f2e9187` and the hosted #60 preview B `85442bf`, version 0.2.40. Each
restored A from its retained catalog. The six A/B/A checkpoints returned
real tool results from the exact package in the model prompt. All included both Wiki
owners and the unregistered proposed file. During B the changed source
returned `stale_index` and a fingerprint mismatch, withheld the complete
owner summary, and stopped before the scripted Wiki read. B again returned
the expected context after restoring the source. The fixture and default
configuration and auth file digests matched their initial state.

**Stable Windows CLI.** The portable `0.174.0` release archive matched
its published asset SHA-256 before extraction into scratch storage.
The documented MXC probe with the workspace permission profile and
managed config passed on both the bundled and stable CLI. The full
stable A/B/A and source-drift replay used explicit MXC, read-only
permissions and approvals set to never. The authenticated state,
default configuration and fixture returned to their original digests.
The stable CLI also denied the scratch write control. Its default
sandbox read produced no fixture result.
[OpenAI Codex CLI 0.174.0](https://github.com/openai/codex/releases/tag/rust-v0.174.0)

This brings the exact B rehearsal to three Codex platforms for scripted
model-session Wiki use. The Windows result covers the tested bundled
and stable clients in read-only MXC. The provider was a deterministic
local fixture. A signed-in Windows work profile still needs a fresh
session through its actual configured launcher with the approved package.
Claude accepted the scoped rehearsal after the stable replay and both
documented compatibility probes. For the first Windows support statement
name the verified MXC path and the test versions. Run the host preflight
before a timed or scored task. If PowerShell cannot start, surface the
host failure at that step. The bundled CLI can only report a PWS error
after the host starts a process.
Claude review (private session, not linked)

### Compare authenticated Windows Wiki routing with and without the candidate Skill

**Specification.** Reuse the existing ChatGPT authentication with the
official portable Windows Codex CLI 0.174.0. Use ephemeral read-only MXC
sessions, ignore user configuration for this invocation and disable hooks
and connectors. Offer the exact hosted candidate as a repository-scoped
copy of the shared Skill, keeping its entire directory byte-identical to
the verified 0.2.40 ZIP. Keep fixture and default configuration and
authentication bytes unchanged.

Freeze one question about the article failure interface and a proposed
new file. Score both registered route owners, the unregistered file, the
returned error versus successful empty list and propagated exception,
and the actual sources opened. Identify Skill adoption using the recorded
local Skill read and packaged CLI call. Keep the directly opened fixture
paths, tool calls, elapsed time and aggregate input tokens separate.
Compare the clean fixture with neither Wiki Skill enabled against the
candidate-only fixture. Retain the first pair with the pre-existing
Wiki Skill as a separate observation. Test a changed bound source with
the candidate and inspect what the model does with `stale_index`.

Kubernetes separates ownership lookup and its applicable scopes from the
file content itself. PWS acceptance similarly checks the complete route
registration separately from the answer about implementation. Codex
documents repository Skill discovery and description-based implicit use.
[Kubernetes OWNERS](https://www.kubernetes.dev/docs/guide/owners/) ·
[Codex Skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

**Observed result.** The question never named the Skill. Both clean arms
returned both owners, named the absent file as unregistered and verified
the article behavior directly. Source `None` becomes service
`unavailable` and legacy `None`. An empty list is a success. Exceptions
propagate. Each identified the governing interface and architecture Wiki
pages and the focused test. The candidate read the installed `SKILL.md`
and ran its own `wiki.py context` before broad reads. The helper returned
both owners and the per-file unregistered state in a complete owner
summary, with the partial-context exit code.

| Windows authenticated fixture arm | Wiki Skill used | Successful named fixture reads | Shell calls | Wall time | Aggregate input tokens (cached) |
| --- | --- | ---: | ---: | ---: | ---: |
| First control, legacy Skill present | Legacy `multi-agent-wiki` | 11 | 8 | 82.53 s | 263,351 (227,328) |
| First candidate, legacy Skill also available | Exact PWS | 12 | 18 | 77.97 s | 272,993 (235,008) |
| Clean, both Wiki Skills disabled | None | 12 | 13 | 88.66 s | 188,309 (153,856) |
| Candidate only | Exact PWS | 10 | 12 | 94.43 s | 335,520 (307,584) |

Named fixture reads count successful direct content reads with
`Get-Content` or `rg -n "."` on particular files. Helper-internal I/O,
broad search and missing-file probes have separate scope. Token counts
are totals across model turns and include cached input. Each arm ran
once. These observations support correct use on this fixture, with
insufficient evidence for a speed, total file I/O, or token-saving claim.

**Drift and error recovery.** A separate PWS-only arm changed the bound
source bytes externally. The model activated the exact Skill and
received `stale_index` and a fingerprint mismatch with no complete
summary. It reported the stale generated index, then used the
authoritative route declarations and current Wiki, source and tests.
It returned both owners and explicitly withheld the old fingerprint
claim. No build or write was attempted. Fixture and saved settings and
auth digests agreed before and after each of the five sessions.

Both current PWS arms first quoted a `locate --at` file and selector
together as one argument. Native output reported the expected two
arguments. A replay of the two wrong forms failed on the shipped
helper, while `--at FILE SELECTOR` with separate arguments returned
both valid references. The current Skill example and help already show
separate arguments. Test whether a short warning beside that example
removes the observed retry before altering the CLI or claiming a
reduction in tool calls.

Claude accepted correct routing, actual implicit discovery and the
stale-source fallback for this fixture. This uses repository Skill
discovery with existing authentication. An approved public catalog
and the actual signed-in working profiles still require rollout
acceptance.
Claude review (private session, not linked)

### Review the three release evidence stages

| Stage | Error observed | Change to the acceptance procedure |
| --- | --- | --- |
| Public hygiene and delivery | A clean archive could coexist with machine-generated report paths in its source. | Check source, existing Git history and downloaded package independently. Record recipient delivery independently of release visibility. |
| Windows execution | A completed model turn and the presence of a command tool hid a rejected shell startup. | Verify a positive host-only read and a denied write before scoring the candidate. Record the active sandbox and CLI version. |
| Authenticated adoption | Disabling the package left the legacy Wiki Skill available. The candidate also retried two malformed locator batches. | Inspect actual Skill reads in both arms, exercise the no-Skill control and keep shell mistakes distinct from Wiki correctness. |

Keep the production handoff tied to the actual approved main push,
its source and candidate artifact hygiene, the selected catalog, and
fresh logged-in use from each verified working-profile location.

### Check first-use quoting for batched source locators

**Specification.** Reuse the batch implementation from #41, which is
already in #60's history. Test a change only to the shared Skill example.
Show that each `--at` gets two arguments and include a quoted selector
with spaces. Run the example against a synthetic checkout whose root
contains spaces. Rename only the documented heading and verify the old
locator becomes unresolved beside the valid source symbol. The new
heading should restore a valid batch.

Score fresh authenticated Windows sessions with the same neutral task
and a repository-only Skill offer. Preserve both owners, the proposed
file's unregistered status and the current source contract. Score the
first batch attempt only if the agent calls `locate`. Keep candidate
package provenance separate from the scratch copy with an edited Skill.

Google's command documentation guide separates argument descriptions
from executable examples. The PowerShell guide explains why spaces in
an argument require their own quoting. Keep a single runnable example
with placeholders and the exact argument boundaries.
[Google command-line documentation](https://developers.google.com/style/code-syntax) ·
[PowerShell quoting](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_quoting_rules)

**Observed result.** The exact PowerShell example resolved a Python symbol
and a text selector in a checkout whose root contains spaces. A heading
rename left the Python symbol valid and the old text selector unresolved.
The new heading restored both results. The CLI suite passed 43 tests with
one platform skip, the package suite passed all 15, and the native Wiki
check stayed ready across all 12 routes.

Two fresh authenticated Windows Codex CLI 0.174.0 sessions selected the
amended repository Skill, ran its context helper, and returned both
owners, the unregistered file, and the correct contract and checks. One
used `locate`, and all 12 locations resolved on the first attempt. The
other used direct source reads. First attempt passed in 1/1 observed
call, with coverage in 1/2 sessions. The comparison supports the
clarity of the example and one genuine successful use.

Claude accepted the narrow change as a separate draft. The sentence,
explicit root and separate quotes were tested together. Keep the host
and sample boundary when reporting the result. Claude review (private session, not linked)

[Draft #61](https://github.com/sairaisaika/projectWikiSkill/pull/61)
is based on #60 head `ed40694`. Its authored head is `d40baf5`; the
observed merge preview is `02aaf17` with tree `5cf3869`.
Only the shared Skill changes. The local preview and authored builds
have the same new ZIP digest
`4ee103b6b67fef7179a21730a6d115b6b759aab5b3ac49b104ff432c432b28c7`
and distinct source-bound receipts. The ZIP members changed are
`skills/project-wiki/SKILL.md` and its payload inventory
`PACKAGE-SOURCES.json`. With the new receipt as trust input,
`pws-sync --check` reported `same` for #61 and `different` for the
earlier #60 package at the same display version. #61 is a separate
candidate for adoption and preserves the existing #60 rehearsal pins.
A local composition with #56 produced tree `a0baeb8` in both merge
orders. Its tracked report has zero matching local log references.
The independently built composition preserves the #61 ZIP and has its
own receipt. Revalidate the actual main push if this variant is
selected for the first published channel.

**Hosted verification.** All six platform and Python checks plus the
candidate build passed independently on the exact PR preview and the
exact authored head. Every checkout log matched its event's source
commit. Each run provided 110 files byte-identical to the corresponding
local rebuild. Both release jobs were skipped. The preview and authored
receipts are distinct even though their ZIP bytes match.
The separate local Windows suite on the preview passed 669 tests with
10 skips, and all 19 fixture tests passed.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47409679220) ·
[Authored-head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47409668478)

### Verify native market installation and same-version replacement

**Specification.** Use the exact hosted #61 package in a separate
Windows Codex home. Check project enablement before native installation,
then install from an explicitly added local market and check enabled
and disabled projects. In a disposable Git catalog exercise installation,
explicit upgrade and rollback. Offer two hosted receipts with version
0.2.40 and record package identity before and after explicit upgrade.
Test PWS's existing promotion planner against both exact beta and stable
receipts with the earlier candidate retained in a synthetic beta history.

npm assigns one durable identity per published name and version. GitHub
immutable releases protect a published tag and assets. PWS binds a
catalog release to its selected source and receipt, and checks this
binding before a channel write.
[npm version uniqueness](https://docs.npmjs.com/cli/commands/npm-publish/) ·
[GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

**Local discovery.** On Windows Codex CLI 0.174.0, the project enable
setting alone left the fresh profile without an active PWS. Explicit
market registration and native installation made the fresh App Server
select the receipt-matching cache. A second project with the entry
disabled selected no PWS while the installed cache remained. The
default settings and auth digests and the list of default cache
marketplace names matched before and after. Use this CLI sequence
when verifying an approved catalog on Windows.
[Codex project plugin enablement](https://developers.openai.com/plugins/build/plugins#enable-or-disable-a-plugin-for-a-repo)

**Git catalog and Wiki use.** Retained A `f2e9187` at 0.2.39 installed
through the disposable Git catalog. Explicit native upgrade selected
exact hosted #61 B `02aaf17` at 0.2.40. Restoring A's catalog and
refreshing selected the original receipt. At each checkpoint the
model-visible locator matched the verified package. A loopback
Responses fixture drove actual read-only MXC tool calls to read the
installed Skill, run its helper and open the governing Wiki. Changing
a bound project source without rebuilding produced `stale_index`;
restoring its bytes restored ownership. Saved default and fixture
digests matched at exit. Authentication was exercised separately in
the earlier repo-scoped Skill trials.

**Same-version control.** The same Windows CLI accepted an explicit
upgrade from #60 C `85442bf` to #61 B `02aaf17` at version 0.2.40.
The fresh App Server selected B at the same cache path, whose package
inventory bytes differed from C. A separate control offered B before
the explicit upgrade. At 0.5 and 10.5 seconds, the running and fresh
App Servers still selected C, and `pws-sync --check` using B's trusted
receipt reported `different`. After explicit upgrade, the fresh
session selected B at the same cache path. A was restored afterward.
These are explicit refresh results and a bounded observation.

**Promotion enforcement.** On a synthetic catalog history that retained
the exact #60 beta bytes, `plan-promotion` found the identical beta
unchanged and accepted its matching stable candidate as
`promotion_ready`. It refused both #61 candidates with the same version
and a different identity. No planner call wrote a ref. Select one
identity before the first public beta. Once its version is in retained
history, publish any different source or payload under a new version.

Claude confirmed the Windows native rehearsal and the release-planner
boundary. Cache-path equivalence is insufficient for proving installed
identity over time. A real rollout still needs a signed-in fresh
session using the approved native catalog and verifying the selected
package, current Wiki and meaningful tool use.
Claude review (private session, not linked)

### Validate the same native package on macOS and Ubuntu

**Specification.** Transfer one digest-verified fixture containing the
retained A and exact hosted #60 and #61 catalogs. Use the supported
native Codex entry in disposable homes on each machine. Verify A → B → A
before intentionally presenting the two different 0.2.40 candidates in
one catalog. Preserve a failed cache and compare its file digests
against all three packages before testing recovery. Independently
inventory the three default profiles in place.

Kubernetes documents that changing a mutable tag can leave mixed
workload identities and distinguishes the immutable content digest.
PWS distinguishes an installed version label and cache path from the
verified receipt and actual Skill inventory.
[Kubernetes on tags and digests](https://kubernetes.io/docs/concepts/containers/images/)

**Supported distinct-version rehearsal.** Retained A is `f2e9187`
(0.2.39). Exact #61 B is `02aaf17` (0.2.40), from ZIP `4ee103b6`.
macOS Codex CLI 0.154.0 and Ubuntu 0.164.0 passed native install,
explicit update and rollback in disposable profiles. The SHA-verified
official portable Ubuntu 0.174.0 also passed the same distinct-version
cycle. At every point the package receipt, model-visible locator and
packaged helper agreed. The loopback model drove the native shell to
read the governing Wiki and returned both owners. The helper refused
the bound source change. Configuration and fixture digests matched
after the ordinary cycle. Earlier Windows 0.174.0 evidence covered the
same A and B builds. Portable 0.174.0 was tested on Ubuntu and Windows.

**Deliberate version collision.** After the successful cycle, a scratch
market offered C (the #60 `85442bf` 0.2.40) and then B at the same
display version. macOS reused its cache location and completed the
additional rollback. The prior Windows same-version control also
reused the cache location and rolled back. Ubuntu 0.164.0 completed a
direct C → B control from a fresh profile. After the longer
A → B → A → C → B sequence, one fresh 0.164.0 profile kept C's
inventory receipt alongside B's Skill. The other reached B, then
failed the additional rollback to A. The latter cache held B's
receipt alongside nine files with A's exact bytes. Portable Ubuntu
0.174.0 repeated that additional rollback failure and nine-file
mixture. PWS reported `invalid_target` with `package_validation_failed`.
This records the symptom. The [fixture audit below](#verify-the-git-market-fixture-before-attributing-cache-corruption)
identifies the mixed tree in the two retained test inputs and supersedes
the inference about the Ubuntu cache.

**Recovery and working-profile readback.** One affected scratch home
recovered A with a native refresh. A native remove/add attempt in
the other 0.164.0 home still failed verification. Fresh scratch homes
using the retained local A catalog installed exact A on both Ubuntu
runtimes, verified with the full receipt and a fresh locator. The
failed homes were retained for diagnostics outside the working
profiles. The inspected default Claude user registrations on all three
machines are still 0.2.39. macOS and Ubuntu Codex have older standalone
Skill copies. The inspected Windows Codex enabled entry points to an
older native slot. None of those inspected Skill trees matches #60
or #61. Configuration and authentication fingerprints were preserved.

**Approval boundary.** #60 and #61 were both hosted as Actions
candidates. #60's artifact is still available and download or
installation by other testers is unverified. Public beta and stable
catalogs and Git tags are absent. Keep one source and receipt per
issued version and check the installed artifact after every upgrade
or rollback. If selecting a later candidate for users who already
installed other bytes under the same version, use a new version.
For a profile that reports an invalid target, retain the observed
receipt and files before attempting recovery. Compare the offered Git
tree, marketplace mirror and installed bytes. Verify the entire
retained package and a fresh Skill locator.

Claude accepted the scoped ordinary rehearsal and reviewed the
separate cache-failure and recovery evidence.
Claude review (private session, not linked)

### Review locator guidance, market identity and host recovery

| Stage | What the observed failure changed |
| --- | --- |
| Locator guidance | Measure only attempted locator calls for first-call correctness. Retain the valid/unresolved result for a moved heading. |
| Native market identity | Project enablement requires a discoverable installed package on the tested CLI. Record the exact receipt and actual cache loaded at each checkpoint. |
| Cross-host rollback | Track the normal distinct-version path separately from repeated same-version trials. A correct-looking version and cache path can hold mismatched bytes. Validate the full package in every restored profile. |

### Verify the Git market fixture before attributing cache corruption

**Acceptance.** Check the actual feed commit against the pinned catalog
before each native refresh. Repeat the ordinary and extended sequences
on the two Ubuntu runtimes. For preserved failures, compare the offered
commit, local marketplace mirror and selected cache by file digest.

Backstage keeps processing errors separate from the previously valid
entity. Preserve the equivalent distinction between a proposed
catalog tree, a valid retained package and the host's selected Skill.
[Backstage catalog processing](https://backstage.io/docs/features/software-catalog/life-of-an-entity/#errors)

**Observed cause.** Two preserved runs offered an A-labelled Git commit
with B's receipt and a mixed package. All 32 files on disk in the
fixture worktree matched A. Four differed from A in the committed
package, whose index matched the commit even though Git status was
clean. Both hosts mirrored and installed the exact 32 committed
files. A refresh and a native reinstall after moving the PWS cache
aside still failed against the same bad feed. The fixture used
timestamp-preserving copies and checked only worktree bytes. Git's
precise metadata comparison was not isolated.

**Corrected rehearsal.** The runner copies bytes without preserving
file times, stages from an empty disposable index and checks all 37
committed catalog blobs before each of the six market changes. Two
fresh runs each on Ubuntu 0.164.0 and portable 0.174.0 completed
`A → B → A → C → B → A`. Every run selected B's exact receipt in the
same cache location after C and verified the final A. The ordinary
cycle also drove the native shell via the loopback model and read the
governing Wiki with both owners. Copies of the two affected profiles
recovered exact A with native refresh against a corrected forward
commit, then loaded and read the Wiki. Both original profiles,
fixture contents, a sibling cache control and default config and
authentication fingerprints were preserved.

**Downstream decision.** Treat the two preserved failures as a
malformed-catalog test. They establish that PWS rejects the mixed
package. The other historical failures lack the same feed audit.
Require exact Git blob verification in future native market rehearsals.
Keep one source and package identity per issued release version under
the existing promotion rules. These corrected runs cover Ubuntu in
isolated configurations and leave signed-in formal channels to the
release acceptance. The first Windows and macOS runs used the earlier
fixture. Claude independently reviewed this distinction, and the
follow-up compared all 32 files in each preserved package byte for byte.
Claude review (private session, not linked)

### Verify committed catalog trees across the three hosts

**Acceptance.** Use the same A, B and C catalogs from the pinned
capsule and compare the actual Git tree IDs across hosts. Verify the
full receipt of the selected package after each native transition.
At the end of the extended trial, use a fresh session to read the
selected Skill, invoke its helper and read the Wiki.

Backstage TechDocs generates from a repository checkout and hashes
the generated output separately. This stage likewise records the
catalog tree, the selected package receipt and the Wiki use as
separate observations.
[TechDocs build and publication](https://backstage.io/docs/features/techdocs/configuring-ci-cd/)

| Host and Codex CLI | Verified full sequence | Actual read after final stress rollback |
| --- | --- | --- |
| Ubuntu 0.164.0 and portable 0.174.0 | Two trials per version | Receipt and locator verified at final A. The native shell read the Wiki at the ordinary cycle checkpoints. |
| macOS 0.154.0 and portable 0.174.0 | One same-witness full sequence per version | Fresh native Skill byte read, helper and Wiki read passed. |
| Windows portable 0.174.0 | Full sequence with committed-blob validation and process-local read-only MXC | Fresh native Skill byte read, helper and Wiki read passed. |

The offered trees were identical for each stage on the three hosts.
Each transition checked all 37 committed catalog files. B was exact
hosted preview `02aaf17`. The helper retained both declared Wiki
owners and refused a bound source change as stale. The runner
compared the fixture's full file-digest inventory after restoration.
The initial Windows trial verified the B receipt and helper but did
not establish the Skill-text read. Its exact failure mode remains
unknown. The full repeat confirmed a matching SHA-256 from a native
shell read of the selected Skill. A separate Windows B comparison
of text and digest at one and seven seconds passed all four arms,
including the earlier witness and timeout combination. Claude
accepted the scoped Windows result after seeing the four controls.
The checksum-verified portable macOS 0.174.0 trial followed that
review and matched the same catalog trees and receipts.

**Downstream decision.** Record the actual host and configuration at
release. Confirm the exact official channel package in a signed-in
fresh session, old-version migration, Wiki use and rollback before
marking a working profile current. The local loopback checks answer
tool-path questions. The brief passive sample establishes no
automatic-update cadence.
Claude review (private session, not linked)

### Rehearse a unique successor for both hosted 0.2.40 drafts

**Specification.** Start from the exact #61 preview and the current
main ancestor. Include the isolated #56 report cleanup and bump both
source manifests. Rebuild one source on two machines. With two
different retained 0.2.40 packages, prove each can upgrade to the
same successor and recover its own pinned former package. Exercise
empty and retained histories separately.

Go modules detect changed bytes under a published version and use a
new version for corrections. For PWS, hosted 0.2.40 draft artifacts
have different receipts. Outside installation of those bytes is
unknown. Selecting a unique successor avoids making version alone
ambiguous for preview users.
[Go publishing guidance](https://go.dev/doc/modules/publishing)

**Local candidate.** D is `1f46f2b8fc26fbe24b07e457b264d60d8161776e`,
version 0.2.41. It inherits #60 through #61 and additionally includes
#56. Bumping the manifests invalidated the project route fingerprint.
The Wiki generator changed only the JSON route index. The refreshed
tree rebuilt the same ZIP as the initial rehearsal `8684c1d`, with new
source-bound catalog and release receipts. The current archived report
falls from three local log references
to zero. None of the three checked candidate ZIPs or catalogs ships
that report. Relative to #61, the ZIP changes only in the three
generated manifests and `PACKAGE-SOURCES.json`. All 26 canonical
Skill files are byte-identical to #61. Windows and Ubuntu rebuilt the
same ZIP `39bff1f`, release receipt `0bbbd73` and both catalog receipts
from D's actual source tree.

**Channel decisions.** Three isolated histories represented both
refs empty, both on exact #61 B, or both on exact #60 C. All accepted
the D beta plan. The stable plan required D's explicitly approved beta
commit, and the written local test snapshots then read back as
`unchanged`. In each retained history, the other 0.2.40 build was
rejected. The initial 0.2.41 rehearsal was also rejected once D was
retained, even though both ZIPs are byte-identical. The channel gate
rejected backward movement. The planner wrote
no refs. The real empty history still permits selecting an eligible
first version, so review the candidate choice before any publication.

**Consumer evidence.** Both B → D → B and C → D → C passed on Ubuntu
Codex 0.174.0 and Windows Claude Code 2.1.280 in isolated profiles.
Every transition verified the catalog's 37 committed files and the
installed source-bound receipt. Codex's loopback turns read the Skill,
ran the packaged helper, and used the Wiki with both owners. The D
helper rejected a changed source and the fixture restored to its
original digest. Claude Code verified the native install record and
plugin details; the installed helper was invoked directly. These
Claude tests did not include a signed-in model turn.

**Regression.** The revised source on Ubuntu passed the full 679-test
run with one recorded skip, 19 fixture tests, 28 route evaluations,
and both Wiki checks. On Windows the earlier full run reported 104
errors and 9 skips. Sample failures involved temporary-repository
Git commands. The 61-test rerun on the earlier index included the
release, package and hygiene suites and two previously failing
workflow cases. It passed with one skip under isolated Git settings.
The revised root Wiki check passed separately on Windows. The later
[Windows environment and model verification](#verify-real-model-wiki-use-and-the-windows-git-test-environment)
records the full exact run and one original failure reproduced at the test level.

**Downstream decision.** Take D to integration review if its scope
is selected. Rebuild the package from the actual approved main
commit and bind that receipt before entering the real beta. A
different marketplace name or URL changes the installed plugin's
origin. Rehearse switching each preview profile to the new beta
market and check one enabled installation, the catalog commit and
source-bound receipt, fresh Wiki use
and no effect from removing the old preview. The within-catalog
sequence above does not cover that move. A local pinned rollback
leaves the public refs in place; channel recovery uses a forward
version. Claude independently reviewed these boundaries.
Claude review (private session, not linked)

### Review fixture provenance, cross-host reading and release identity

| Stage | Change to the next acceptance |
| --- | --- |
| Mixed-file diagnosis | Verify the committed catalog blobs before attributing a mixed package to the host. A clean working tree alone missed the input error. |
| Cross-host repetition | Retain the first missing Windows read witness. Check a fresh native read with exact byte and Wiki evidence, and report the runtime and profile scope. |
| Unique successor | Separate one user's origin change and pinned rollback from forward movement of governed channels. Bind the chosen release only after reconciling actual main and its CI. |

### Verify replacement across marketplace origins

**Acceptance.** Install the exact hosted #61 B and #60 C artifacts
from separate local Git catalog mirrors with the original
`pws-stable` catalog name. Register a different repository URL and
branch for `pws-beta` carrying exact `1f46f2b`. Verify the beta before
retiring the old registration. Make the old source unavailable,
refresh beta and check that a fresh session only sees the beta copy.

Backstage makes an entity reference fully qualified by kind,
namespace and name. The native plugin registration similarly needs
its qualified ID and the correct catalog URL and commit at handoff.
[Backstage entity references](https://backstage.io/docs/features/software-catalog/references/)

**Observed migration.** On Ubuntu Codex 0.174.0 and Windows Claude
Code 2.1.280, both old packages stayed active after beta registration
alone. Installing beta alongside enabled both qualified IDs. Codex
listed two Skills with the same name and different cache paths.
Claude Code's overlapping observation comes from its installed-plugin
registry. Both native hosts verified beta's full package, configured
catalog URL, Git checkout and channel receipt before removing the
preview plugin and its marketplace. All 37 catalog files matched
the pinned artifact. Refresh after moving the old test feed aside
kept exactly one installed and enabled PWS, from beta.

**Fresh usage.** A Codex loopback session drove native shell reads
of the beta Skill, its helper and the governing Wiki, with both
owners. On Windows a fresh Claude Code loopback session advertised
only beta. Its native Skill tool used the selected beta cache and
returned the expected body. Its Read tool returned the governing
Wiki content. A separate call to the installed helper returned both
owners. The original test files, the checked default settings and
credentials stayed unchanged. The loopback model chose the tool
actions in both hosts.

**Provenance counterexample.** Private `8684c1d` and `1f46f2b`
have the same 0.2.41 archive bytes. The installed-byte comparison
returned `same` for the older package against the new release
receipt. Its catalog failed verification against the independently
pinned beta receipt. Establish both the actual native catalog
source and the installed package before deciding which old
registration to retire.

**Same-name control.** The B preview also used `pws-stable`, the
name of the candidate's retained stable catalog. Both tested CLIs
returned exit 1 when asked to add its different URL under the
existing name. The original URL and 0.2.40 install stayed selected.
After verifying the replacement catalog, removing the old plugin
and marketplace, and then adding and installing under the same
name, both selected 1f46f2b. Codex reread the Wiki in a native
loopback session. Claude Code verified its native install and
passed a direct installed-helper read. In the first Ubuntu trial an
additional checked Claude profile fingerprint changed. The
instrumented repeat reproduced the migration with all sampled
fingerprints unchanged. The initial change remains unexplained.

**Downstream decision.** Treat a change of catalog ID as explicit
replacement. Use the native plugin commands and verify the new
catalog and package while the old install remains available. Wait
until the overlap is retired before using a new Wiki session. Record
whether each actual old entry was a Git catalog, local directory,
standalone Skill or another scope. Use its installed ID and retain
its original verified fallback. For a reused catalog name, verify
the new source before removing the old registration, then add and
install from the new source. The preview inputs here are exact
Actions artifacts in local mirrors. Formal network delivery, real
working profiles and signed-in model adoption still need their
separate acceptance.
Claude review (private session, not linked)

### Verify real-model Wiki use and the Windows Git test environment

**Specification.** Use the same neutral review question in fresh
authenticated Windows Codex sessions on the synthetic project.
One checkout has no Wiki Skill. The other exposes the exact 26
Skill files extracted from the 0.2.41 package. A third has a bound
source edit with the prior Wiki inventory. Score both owners, the
unregistered file, article behavior and inspected evidence. Track
mechanism separately by reading tool events. Preserve the fixture
and checked Codex settings and auth fingerprints.

OpenAI's Agent Skill eval guidance separates a direct invocation
probe from tasks that need to trigger by description. Here the
review question leaves Skill selection to the model and compares
the same question without the Skill available.
[Testing Agent Skills](https://developers.openai.com/blog/eval-skills)

**Windows environment control.** Two empty, inherited Git
configuration values were observed. Replaying an empty synthetic
Git pair with the original environment let Git initialize a
temporary repository. Clearing and rebuilding the environment
from Python then made the child Git command exit 128 with a
missing configuration value. Removing the injected pair restored
successful initialization. The retest sets Git configuration for
the test process and excludes inherited configuration pairs. This
matches the earlier reproduced failure pattern and does not require
editing machine Git settings.

**Authenticated Windows observation.** Each arm used Codex 0.174.0
with the same model, synthetic task and read-only settings. The package
was verified offline and the 26 exact Skill files were exposed through
repository-local discovery. The fixture and checked default settings
and auth fingerprints matched before and after all three turns.

| Arm | Semantic score | PWS context calls | Shell calls | Existing files named in direct reads | Seconds | Aggregate input tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No Skill | 4/4 | 0 | 12 | 12 | 98.99 | 198,794 |
| Candidate 0.2.41 | 4/4 | 1 | 8 | 12 | 83.77 | 271,349 |
| Prior index after source-comment edit | 4/4 | 1 | 8 | 13 | 97.36 | 295,348 |

The candidate volunteered the Skill read and context call, reported both
Wiki owners and flagged the proposal as unregistered. The stale helper
refused to route. The model then used authored Wiki, source and tests
and recovered both owners. All arms distinguished service unavailability,
successful empty data and propagated exceptions. Claude found adjacent
line citations in the no-Skill answer and confirmed the semantic score
for each arm. One observation per arm supports this adoption evidence;
cost and latency effects require repetitions. The stale case tested a
nonsemantic edit. The authenticated test used repository Skill discovery;
native marketplace installation was verified in the separate host runs.
Claude review (private session, not linked)

**Exact regression and test harness.** Candidate 1f46f2b passed Windows
Python 3.13.1 with 679 tests and 10 skips and macOS Python 3.13.14 with
679 tests and two skips. Each passed 19 fixture tests, 28 route cases
and the root and fixture Wiki checks. On Windows the repository and
fixture commands passed before the reporting wrapper failed to parse the
route result. The remaining route and root Wiki checks passed in a
separate run with the same scoped Git settings. The packaged sync check
and scoped context also passed under the ambient Windows Git environment.

In the strict peer-selection test, restoring the global environment
lost an inherited empty Git value. Its original form reproduced the
child Git error with a synthetic blank credential helper. The test-only
commit 3720c53 passes the selected fixture from a sibling file instead.
The original targeted test failed and the patched targeted test passed
with the same blank pair. The full Windows suite on 3720c53 passed 679
tests with 10 skips under the original ambient environment. 3720c53 is a
separate local test commit. Candidate receipts still bind 1f46f2b.

**macOS catalog cutover.** macOS rebuilt the same ZIP, release receipt,
and both catalog receipts as Windows. Both older catalog arms cut over to
the same 0.2.41 beta copy in isolated Codex profiles. After removal of
the preview source, a fresh loopback turn used the exact Skill and
helper and read the Wiki. The host records prove native installation and
tool use under the loopback setup. The authenticated Windows turns above
provide the independent model evidence.

### Rescan public Git history and open PRs for machine paths

The public mirror at main 2fbe0d1 contained 65 branch refs, 106 PR refs,
546 reachable commits and 1,871 unique file blobs. The scan covered
current tracked content and reachable history, including encoded path
variants. It also checked 58 PR descriptions and the comments returned by
the public issue and inline-comment endpoints. System interpreter paths,
rooted ignore patterns and synthetic path tests are expected matches.
The local checkout was clean, with no untracked files outside ignore rules.

The main report had three real occurrences across two local temporary log
paths. The same report remained in 47 of 48 open PR heads. No additional
real machine path was found in the open PR changes under the applied checks.
The #56 head 9824533 and GitHub merge preview e3e25d7 both remove these
references. All six pull-request job logs show actual checkout e3e25d7
and pass. The separate head push run passed its six jobs.
[Exact #56 pull-request CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47337957085)
[Report remediation PR](https://github.com/sairaisaika/projectWikiSkill/pull/56)

One earlier hygiene finding in an old evaluation report is cleaned in the
current tree, and #56 similarly cleans its current tree. Whether to rewrite
history is a separate decision. These findings describe Git references
and reviewed PR text. They do not assess external clones or Actions logs.

### Keep native peer-selection regression independent of the Windows process environment

**Specification.** On current main, the strict native capture and return fixture
must keep the reviewed runtime script and argv fixed. An unchanged selection
matches the peer and retains its changed file. A missing source comparison stops
before execution. Replacing the selected checkout under the same label fails
comparison. A Windows test subprocess with an inherited empty Git configuration
value must retain that distinction.

Git treats a missing counted configuration value as an error. The Windows C
runtime removes a variable when it is assigned an empty value. Keeping the mock
selection in a temporary sibling file models the input change without restoring
the whole environment.
[Git configuration](https://git-scm.com/docs/git-config#Documentation/git-config.txt-GITCONFIGCOUNT)
[Windows environment updates](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/putenv-wputenv)

**Evidence.** Current main 2fbe0d1 failed with child Git exit 128 on Windows
with Git 2.47.1 and Python 3.13.1. Adding only the new regression to main and
keeping the old test body ran red with that same child failure. The candidate
c1145a4 passed all 14 native-source tests, including the new guard and the
same-label replacement. The early patch 720882f passed the ambient Windows
suite with 550 tests and six skips. The exact hosted merge preview eff0438
has main and c1145a4 as parents, and its tree matches the tested head. A
source search found no more direct process-environment restores under the
Python test or shipped script directories. The targeted guard covers this
method and Git with counted configuration support. The exact preview passed
the complete test suite on all three development machines.

| Host | Python | Repository tests | Fixture tests | Route cases | Wiki |
| --- | --- | --- | ---: | ---: | --- |
| Windows | 3.13.1 | 550, six skipped, with two inherited empty Git values | 19 | 28 | root and fixture ready |
| macOS | 3.13.14 | 550, two skipped | 19 | 28 | root and fixture ready |
| Ubuntu | 3.14.4 | 550, two skipped | 19 | 28 | root and fixture ready |

The hosted pull-request matrix passed all six jobs across Windows, macOS and
Ubuntu on Python 3.10 and 3.13. All six logs show checkout of eff0438.
The first branch push attempt had one macOS job cancelled with zero executed
steps. A targeted rerun gave the same c1145a4 checkout in the job log and a
six-job successful push matrix, reusing the five earlier successes.
[Pull-request matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47429118312)
[Head push matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47429083296)
[PR #62](https://github.com/sairaisaika/projectWikiSkill/pull/62)

**Independent review.** Claude requested that the exact new regression run
against the old implementation, and suggested keeping the label fixed while
changing its reported checkout. The unchanged new guard failed with the old
test body and passed on the candidate. The revised same-label case passed the
focused suite. A label-swap assertion would require a different source contract. The
native labels are opaque, and comparison binds selected checkout root and
revision from the returned values.
Claude review (private session, not linked)

**Release effect.** Composing exact #62 onto staged source 1f46f2b yielded
ddce90e and the same 0.2.41 ZIP. The newly generated bundle and both catalog
receipts verified. The old receipts were rejected against the corresponding
new outputs. This composition stayed local. Approved source, CI and new
source-bound receipts still need to agree before a channel write. Combining
#56 and #62 directly against current main in either order produced tree
b86e192 with exactly the expected report and test file changes. A future
merge still needs current parents and evidence for the resulting main.

### Check default host inventory against the isolated 0.2.41 candidate

Backstage records both catalog origin and the location managed by that origin.
For PWS the comparable distinction is between a registration, the cached
payload and the exact Skill a fresh session uses. Verify those independently
when a host has several copies or retains a stale registration.
[Backstage source-location annotations](https://backstage.io/docs/features/software-catalog/well-known-annotations/#backstageiomanaged-by-origin-location)

| Host | Read-only default profile evidence | Candidate status |
| --- | --- | --- |
| Windows | Codex has a PWS enable flag and 0.2.17 and 0.2.39 manifests. Claude has a readable 0.2.39 user install and separate local-scope entries, including the 0.2.40 test marketplace. | No exact 0.2.41 was found in the scanned default caches. Active session source not measured. |
| macOS | The Codex standalone slot has 23 of 26 files, with 12 byte matches. The Claude registry has a 0.2.39 user entry whose manifest is absent at its recorded path. | Default files differ from 0.2.41. Isolated catalog verification remains valid in its own profile. |
| Ubuntu | Both the Codex and Claude standalone slots have 23 of 26 files, with 12 byte matches each. The Claude registry has a 0.2.39 user entry whose manifest is absent at its recorded path. | Default files differ from 0.2.41. Isolated catalog verification remains valid in its own profile. |

A synthetic control verified that the existing check-only CLI distinguished a
missing package from an existing directory lacking its payload and from a
complete matching package. The resulting states were not_installed,
invalid_target and same, respectively. The check preserved the missing or empty
target. This was a read-only files-and-registry check. Daily profile changes are
separate from the verified trial and remain an authorization item. The first
approved production catalog and return path must be selected before the daily
update is rolled out.

### Review marketplace migration, voluntary adoption and Windows regression together

| Stage | Lesson carried into the next specification |
| --- | --- |
| Marketplace migration | Validate the exact origin and package before retiring a preview. Registration and enabled state can both look correct with the wrong active copy. |
| Voluntary adoption | Require actual Skill and helper events plus accurate use of the Wiki. Separate evidence about auth, native install, discovery, stale refusal and task answer. |
| Windows regression | Reapply the guard to the old implementation to prove it detects the defect. Keep source commits and package identity bound by fresh receipts. Compare daily host bytes separately from isolated installs. |

The remaining first-beta specification still holds. Freeze the actual approved
main and its verified hosted artifacts, then validate real Wiki use and rollback
from the actual channel in the approved clean host profiles. The Windows fixture
change can be considered independently. Any chosen order has to regenerate the
approval evidence from the resulting main.

### Distinguish refreshed navigation, repaired behavior and current rule review

**Specification.** Use the candidate built from ddce90e in disposable
copies of the offline article-service fixture. Opt only the existing
failure-not-empty rule into its current section review mechanism. The
existing owner, source and test declarations are the single reference.
Keep authored prose and tests unchanged as the code changes. Score the
navigation state, retained owners, actual source behavior and recorded
review separately.

Diátaxis recommends keeping software reference faithful to the actual
software. Treat indexed locations as navigation and still read source
and bound tests before accepting a claim about behavior.
[Diátaxis reference guidance](https://diataxis.fr/reference/)

| Fixture state | Structural check | Bound rule check | Contract tests | File-context result |
| --- | --- | --- | --- | --- |
| Reviewed baseline | Ready | Current | Pass | Both owners and reviewed rule |
| Source regression before rebuilding | Stale | Pending | One error | Stale refusal without owner conclusion |
| Source regression after rebuilding | Ready | Pending | One error | Both owners and review required |
| Source repaired and index rebuilt | Ready | Pending | Pass | Both owners and review required |
| Explicit review of the repaired commit | Ready | Current | Pass | Both owners and reviewed rule |

The deliberate regression maps an unavailable source to successful empty
data. The repair restores the original contract with different source
bytes. Updating the index does not renew the receipt. Passing the same
four contract tests leaves the review pending until a new actual
synthetic review is recorded. The same five states were reproduced
with the exact consumer-package ZIP on Windows, macOS and Ubuntu.
In a separate intentionally invalid synthetic review, recording a review
of broken code made the review gate green while the contract tests still
failed. The gate explicitly reported semantic validation as unverified.
The deterministic tests were run by the operator, outside the model turns.

**Authenticated read-only assessment.** Four fresh Windows Codex CLI sessions
used the exact 26 packaged Skill files through repository-local discovery.
The prompts named the review task and files without directing Skill selection.
All four read the Skill, called context, recovered both owner pages and cited the
actual implementation and tests. The checked auth, host configuration and fixture file hashes stayed
unchanged. The session had no access to the operator's test result.

| State in the turn | Decision actually returned |
| --- | --- |
| Broken source with current index | Reject. The code converts unavailable to successful empty data and the review is pending. |
| Repaired source with prior receipt | Contract agrees, but the changed source still needs review. |
| Repaired source with current receipt in the working tree | The receipt applies to the current evidence. Its unstaged state blocks a clean handoff. |
| Repaired source after committing the current receipt | The receipt remains valid even though the reviewed source commit is the parent. Actual test evidence is still needed for an acceptance decision. |

**Independent review and handoff.** Claude passed the four observed answers.
It distinguished static source evidence, the evidence binding and a completed
acceptance. Git showed that the commit persisted the new review baseline in
the authored routes manifest and the regenerated index. The bound source,
section and tests had identical bytes between the last two turns. A clean full
clone passed the rule check. A depth-one clone at the same SHA reported
review_history_unavailable. Fetching the missing parent history cleared
that result without changing HEAD or rewriting the receipt.
Claude review (private session, not linked)

For the first authorized real-user handoff, include the checked-out revision,
the reviewed source binding and the independent runtime or test result.
Use the existing review mechanism for the opted-in rule. Capture whether
the reviewer can recover missing history or distinguish an uncommitted
receipt. Formal-channel delivery still depends on the approved main and
actual channel receipts. The installed test here used the repository-local
Skill entry.

### Qualify authenticated Claude Code with the native 0.2.41 catalog

**Specification.** Install the exact local beta catalog for candidate ddce90e
with native Claude Code on Ubuntu. Pin the catalog, bundle, complete installed
cache and session origin separately. Use a neutral same-task comparison in
disposable checkouts with no plugin, the installed candidate and a source-only
change. No fixture or project code execution in the model sessions, no hook
trust and no use of the first formal channel.

An isolated Linux mount contains only system runtime paths and the synthetic
test inputs. It shares the already signed-in credential file read-only into
the temporary Claude configuration. The default settings and plugin registry
are outside the namespace. The model may read the fixture and market/cache
inputs. A restricted read of a non-sensitive sentinel in the temporary
configuration must fail before the native marketplace test. Keep raw session
events private and publish only sanitized source and behavior observations.

Claude Code documents marketplace inventory, installation scope and component
loading as separate steps. The OpenAI harness-aware plugin evaluation likewise
reports in-product tool behavior separately from direct testing. For this
phase, native install output is the prerequisite, and an actual Skill tool
result or packaged helper invocation must identify the loaded implementation.
[Claude plugin loading](https://code.claude.com/docs/en/plugins/loading)
[Harness-aware plugin evaluation](https://developers.openai.com/cookbook/examples/partners/harness_aware_plugin_evals/harness_aware_plugin_evals)

**Native identity and use.** Claude Code 2.1.332 on Ubuntu installed
project-wiki@pws-beta in disposable profiles. All 37 catalog files
matched the byte inventory from the staged build. Both the source
directory and the installed cache verified against the same release
receipt. In each candidate session the initialization listed only
the intended PWS origin. The Skill tool and its expansion identified
the verified directory catalog. This native directory configuration
serves the active Skill from the catalog directory even though the
installation populates a verified cache. The two protected-read
controls denied the synthetic sentinel. Default profile records,
credentials metadata, package and fixture data matched their baselines.

| Session | Observed result |
| --- | --- |
| Claude without PWS | No registered PWS invocation. Manual reads found both owners, the unregistered path and correct source behavior. Byte-level freshness was left unverified. |
| Native ready | Claude invoked the verified Skill without a cue. The helper command with a quoted script path was denied by the test's allowlist. Direct reads gave the correct answer. |
| Native changed source | The same native Skill and bundled helper returned stale_index. The CLI withheld the owner conclusion, and the model recovered both declared owners from the authored manifest. It correctly identified the None regression and cited source and Wiki. |
| Native ready and stale with the inner shell sandbox | Both invoked the verified Skill and read real Wiki/source files. Even a Python version probe failed to start in the nested sandbox. The changed-source review detected the contract discrepancy and left formal index freshness unverified. |
| Guided ready query with the inner shell sandbox | The Skill launched and the exact command was attempted. The child process failed at namespace startup. |

A direct command without PWS reproduced the inner namespace failure
before Python started. The operator independently ran the same
receipt-verified helper: current input returned both owners and the
unregistered file, and changed input returned stale_index. A nonzero
helper exit in these cases distinguishes partial coverage and a stale
index from tool-launch failure. The ready case under the stricter launcher
has no successful model-driven helper witness. These single-task
observations do not estimate time, token savings or frequency of use.

For the first authorized channel test, observe the package bytes, a fresh
session's selected origin, a harmless shell startup and an actual helper
result separately. Distinguish shell failure from read/search fallback
in the recorded host result. Keep authentication, rollout and rollback
tied to their own approved scopes. The native directory test has no public
beta or automatic-update evidence.

**Independent review.** Claude confirmed native installer provenance, active
Skill attribution and the stale helper result in the outer mount. It agreed
that the successful ready helper result belongs to the operator control and
that the namespace failure is a separate host limitation. Keep the harmless
shell check before labeling the first public-channel test as usable.
Claude independent review (private session, not linked)

### Verify the 0.2.41 release against original PR parents

**Specification.** Rehearse the expanded 0.2.41 scope on the current public
main. Match each reviewed head and the two parents of its hosted preview.
Match the previous candidate's complete tree and package. Rebuild provenance
for each simulated source and exercise its beta and stable decisions. Scan
the extra commits that would become reachable from main as well as the final
tree, ZIP and catalogs.

[GitHub's required-check documentation](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks#required-check-needs-to-succeed-against-the-latest-commit-sha)
ties checks to the current commit and identifies when the test merge is used.
Its [merge queue model](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue#about-merge-queues)
shows why already queued changes affect the next result. The rehearsal uses
that ordering property with the repository's existing ordinary merges.

**Source and content.** Starting at `2fbe0d1239c7c02d731f335eb56773dd686894fd`,
both paths admitted #46–#55 and #58–#61 in order, followed by #62. #56 was first
on one path and immediately before #62 on the other. Each path had 16
two-parent merges with the original head as second parent. Without #56 already
present, the 14 stack-step trees matched the hosted previews. With #56 already
present, only its sanitized report differed at those steps. The final patch
changes `plugin.json` and `.claude-plugin/marketplace.json` from 0.2.40 to 0.2.41
and refreshes the two matching fingerprints in `docs/wiki/route-index.json`.

| Isolated order | Source | Release receipt SHA-256 prefix |
|---|---|---|
| Stack first | `abc671b31c6bfc98fd5a3881c57c45a8e24df037` | `b8f6f26ff17da7d4` |
| #56 first | `184762fb2e93833d3ab6aa28d0aeaa75fcbcd3db` | `fd516f4f244778c3` |

Both full trees match the exercised `ddce90e` tree
`de4b5a4faceb23be4a90b9ee9b80ea0df57f25ae`. All generated ZIPs match
`39bff1fa74ff40ac556c359b81dfb267c0afd8811425efec21b8cfd890421bf0`.
Windows, macOS and Ubuntu each built and verified both sources. Per-source
release and catalog receipts matched across machines and differed between
sources. The same package bytes retain applicability of the earlier host
behavior observations under the environments recorded in those tests. Use
the actual approved artifact and fresh load evidence for daily profiles.

**Channel tests.** An empty isolated receiver accepted either initial beta
plan and rejected stable. After recording the first beta, its readback was
`unchanged`. The approved beta commit enabled `promotion_ready`, and the
stable readback was `unchanged`. The planner rejected both stale asserted
heads and a same-version beta with identical ZIP bytes from the other source.
The original harness incorrectly expected the version number in the rejection
message. The corrected replay checks the actual error and unchanged receiver
refs.

**Scope and hygiene.** The local graph newly made 47 open PR heads reachable
from main. The 31 inherited heads are #5, #6, #9, #15 and #19–#45. #14 was
already in the baseline. #18 and #57 were outside the closure. GitHub can
mark inherited PRs merged when the head becomes reachable. Approval must name
the entire chosen closure, the version/index change and the exact results to
recheck before each merge.
[GitHub indirect merges](https://docs.github.com/en/pull-requests/reference/pull-request-merges#indirect-merges)

Each candidate adds 149 commits to main's reachability. Of those, 132 were
already reachable through the public snapshot's 66 branch refs and 59 PR
head refs. The remaining 17 are the 16 simulated merges and version/index
commit. Each candidate adds 494 unique blobs to main's reachability. Four
were absent from the fetched public refs. The sole path match in those four
was the synthetic foreign-host fixture in `tests/test_workflow.py`. The scoped
scan found no credential-shaped matches for its checked patterns. #56 cleans
three temporary log references in the current report. The finding from the
earlier hygiene audit is unchanged.
The two ZIPs and both beta/stable catalog pairs had no confirmed machine
paths. The audit excluded private runtime state and GitHub comments and logs.

**Independent review and next SDD step.** Claude flagged scans of intermediate
objects and explicit approval of the version patch and inherited PR heads.
The delta scan above resolves the candidate-hygiene question within its
tested scope. GitHub's rules confirm the indirect-merge effect. The next
decision is the actual code scope and approval, followed by each freshly
generated preview. Use the actual main push CI and new receipts for the beta
decision. Stable still needs the published beta's approved commit and
native-host acceptance. After selecting the real channel, verify each daily
host's active source, version and Wiki use before closing the rollout.
Claude evidence review (private session, not linked)

### Keep narrow packet text usable on deeper Windows checkouts

The ancestry rehearsal reproduced a red Windows 3.13 workflow suite. With
its synthetic long interpreter path, the sum of bounded display pages was
6,413 bytes against 6,347 bytes of complete JSON. The earlier one-space
layout still carried enough indentation and repeated continuation commands
to cross the fixture's comparison threshold. Set the old release candidate
aside while retaining its ancestry, hygiene and channel-control evidence.

Local correction `abd32d3565dd6e92901f1469c40c8a9c092f3cf0` puts each
top-level projection field on a line with compact nested values. The actual
long-runner fixture reads its complete selected record in one 3,213-byte
part and still exports the same 6,347-byte machine JSON. The contract remains
a per-part limit of 4,000 bytes and 40 lines. The size comparison measures
this fixture. Its reader commands, native record and export shape retain
their existing tests. The generated Wiki changes 31 source fingerprints.

Claude flagged a long individual field and predecessor cursors. The actual
corrected Windows package read a long Unicode field through 11 parts,
reassembled the complete selected record and reached at most 3,960 bytes and
15 lines per part. It rejected a cursor issued by the predecessor package
and named the existing restart path. The cursor digest includes the
serialized text and view identity. Both prior layouts are in the regression.
Claude follow-up (private session, not linked)

All three machines reproduced the corrected source's ZIP
`692915933ba311a132780428c78e60c53be1a688f37bdc31224c86a82b0ab41f`
and its source-bound receipts. Only the packaged workflow and its file
fingerprint manifest differ from the old ZIP. Its ZIP and catalogs showed
no confirmed machine paths on the follow-up scan. The corrected beta plan
is ready against an empty local receiver and rejects a receiver with the
earlier 0.2.41 source. Both controls leave refs intact.

The review patch is staged as `645774c5d42253f3454199367e1c708a347e498a`
on the current #61 head, where the exact narrow packet test and the Wiki
check pass. Replaying that follow-up as an original second parent before
the version patch gives two exact corrected endpoints, `7e1ed01` and
`ef61c2e`. Both match the verified correction tree and ZIP. Each has its
own release receipt. The corrected three-suite selection collected 202
tests on each machine. Windows passed 199 with three existing skips.
macOS and Ubuntu each passed 201 with one existing skip.

Propagate the fix through
an explicitly reviewed diff, validate its real integration result, and
build the real artifact from that SHA. Start the subsequent native checks
with that package. It has different bytes from the earlier native trials.

### Review rule handoff, native loading and release ancestry together

| Recent stage | What would have produced a false acceptance | Evidence that answers it |
|---|---|---|
| Rule review handoff | Treating refreshed routing as confirmation that a changed rule was repaired | Four-state task result and review for the current source |
| Ubuntu native load | Treating an installed inventory row as evidence that a logged-in agent loaded and used the Skill | Selected catalog, live Skill and stale-index response, with the stricter Shell limit recorded separately |
| Release ancestry | Treating equal ZIP bytes as sufficient approval for a different source commit | Both original merge parents, the full indirectly admitted scope and receipts per source |

For each reuse decision, record the observed
source and entry point, tested behavior, and the ref or approval that must be
fresh. This lets an agent carry forward content evidence when the inputs
match and refresh source-bound claims after a change. The current roadmap
still requires the exact public merge result, published beta readback,
approved stable promotion and daily-host verification. The rehearse/build
proof now gives those steps an exact comparison target.

### Verify the corrected package in an authenticated native update cycle

**Specification.** Exercise native install, explicit update and pinned
rollback in one isolated profile with the corrected `ef61c2e` ZIP. Verify
the selected catalog, installed payload and a fresh logged-in session that
uses it. Read a task with two Wiki owners. Use an independent source-drift
control to check that restored bytes restore the current routing result.

Claude Code exposes declarations, fetched files and runtime loading as
distinct stages. The rehearsal checks the Git catalog, installed package
and the authenticated session independently. The test uses a local Git
feed while preserving its native marketplace operations. [Claude Code plugin
loading reference](https://code.claude.com/docs/en/plugins/loading#check-which-stage-a-plugin-reached)

| Checkpoint | Observed on Ubuntu Claude Code 2.1.336 |
|---|---|
| Native install | 0.2.40, source `02aaf17`, catalog commit `beb4eee` |
| Explicit marketplace refresh and plugin update | 0.2.41, source `ef61c2e0f281fc846cd99313c920b1f197fd36eb`, catalog commit `dad1020` |
| Restore the feed and explicitly update again | 0.2.40, original catalog commit, package bytes and release receipt |

Each checkpoint verified all 37 catalog files, the native checkout commit,
the installed package against the expected release receipt, and an operator
read returning both owners. The updated archive SHA-256 is
`692915933ba311a132780428c78e60c53be1a688f37bdc31224c86a82b0ab41f`.
The prerelease test profile had no package hooks. A protected synthetic
read was denied, the inherited sign-in was mounted read-only and the
checked default profile and fixture bytes matched at exit.

**Authenticated task.** The upgraded session advertised and selected one
PWS cache and invoked `project-wiki:project-wiki`. The Skill tool result
acknowledged launch. The following expansion event carried the entire
verified Skill body and the exact active cache directory. This separate
event supplies the body evidence that the launch result alone lacks. The
model ran the permitted read-only wrapper around the verified installed
helper, read both `docs/wiki/interfaces.md` and
`docs/wiki/project-views.md`, and reported the unavailable versus empty-list
contract correctly. This was a prompted test with one authenticated model
task on the upgraded package. The install and rollback reads were operator
checks.

After rollback the operator verified the retained 0.2.41 helper against
the exact catalog and exercised it on a disposable source copy. Changing
the bound behavior produced `stale_index` and withheld owner claims.
Restoring the authored source bytes restored the exact original routing
output. This exercises the corrected helper's drift check independently of
the successful live task.

**Claude cross-check and follow-up.** Claude asked for direct ZIP-to-cache
comparison, fresh model evidence after rollback, and live stale handling.
All 32 archive members matched byte for byte in the verified Git catalog
and in the cache selected by the upgraded session. A fresh logged-in
rollback session selected only the verified 0.2.40 cache while the 0.2.41
files were still on disk. It expanded the full older Skill, ran the helper
for both owners and read both Wiki files. A second 0.2.41 session on the
changed source received `stale_index` with no owner result. It withheld
a current owner claim and cited authored Wiki and changed source separately.
The stale session also listed synthetic fixture filenames, and a separate
shell diagnostic was denied. The test profile ended at the original package.
Claude confirmed the scoped pass and noted the live stale case exercised B.
An additional operator control then verified that the restored 0.2.40
helper also withholds stale owners and recovers when the source is restored.
Independent Claude review (private session, not linked)

**Next SDD decision.** This closes the prompted local Ubuntu Git-market
lifecycle and stale-read cases for these exact bytes. Determine the
authorized source closure before public merge. Re-verify the same archive
and the new release/catalog receipts against the actual merged SHA. Native
behavior on the real channel, automatic update behavior under its chosen
settings, Windows and macOS live use, and updates to the daily profiles
still need acceptance. Keep each real rollout reversible and independently
verify the package selected in a new session after rollback.

### Verify Windows native loading and authenticated access to the corrected cache

**Specification.** Test the corrected 0.2.41 archive in a disposable
Windows Codex profile. Establish the checked-out market, installed bytes,
App Server discovery, local tool actions and authenticated Wiki use. Check
the previous package at rollback and exercise input drift on the installed
0.2.41 helper. Keep the existing account and default configuration available
without moving credentials.

The native CLI can explicitly refresh a Git-backed market. App Server
exposes the Skill path and tool events separately. Use the path to anchor
package verification, and the tool results to establish whether a session
used it. [Codex marketplace operations](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)
· [Codex App Server](https://learn.chatgpt.com/docs/app-server)

| Windows 0.174.0 check | Observed result |
|---|---|
| Local Git marketplace lifecycle | `02aaf17` (0.2.40) → `ef61c2e` (0.2.41) → the original `02aaf17` receipt via explicit native refresh |
| Catalog and native cache | 37 market checkout files and the selected Git commit matched. All 32 archive files matched the native cache. The corrected ZIP SHA-256 is `692915933ba311a132780428c78e60c53be1a688f37bdc31224c86a82b0ab41f`. |
| Bounded refresh observation | At approximately 0.7 and 2.9 seconds after the feed switch, the running and fresh App Servers still selected 0.2.40. The explicit refresh selected 0.2.41. |
| Source change | The installed 0.2.41 helper returned both owners, rejected a changed bound file with `stale_index`, and returned the exact prior result when its bytes were restored. |

The read-only MXC session with a scripted loopback provider was
unauthenticated. It received the namespaced Skill at the verified cache path
in its prompts. Tool results covered a Skill excerpt, both owner IDs from
the installed helper, and the opening sections of both governing Wiki
files. The first attempt lacked a Skill-content witness. Subsequent attempts
corrected PowerShell cmdlet rendering and checked the exact heading from the
fixture. The final repeat had all four tool results.

A separate authenticated Codex session used the account already signed in,
ignored saved configuration and received the exact verified cache paths in
the task. It read the complete cached Skill, invoked the installed helper,
read `docs/wiki/interfaces.md` and `docs/wiki/project-views.md`, and answered
the unavailable-versus-empty contract correctly. Native plugin discovery was
disabled in this authenticated command. The isolated native profile had no
login of its own. This leaves the combined native-authenticated session
unverified in that earlier Windows run. [The later same-session trial covers it](#verify-windows-native-discovery-in-the-same-authenticated-session). The sampled account, configuration, cache namespace
list and synthetic project fingerprints remained unchanged. The isolated
native profile ended at the original package.

**Independent review and next SDD decision.** Claude confirmed the two
parts of the local test and the missing same-session proof. Preserve
intermediate reader failures in the evidence. The raw-output markers were
missing in the earlier loopback attempts and the first complete result
followed the cmdlet/heading corrections. For the joined case, use a
signed-in native test home and a neutral task without supplied cache paths.
Capture the selected release/cache and actual read-only tool events in that
same session. Actual channel install, upgrade and rollback, macOS live use,
and approved changes to daily profiles remain separate acceptance steps.
Claude Windows review (private session, not linked)

### Verify the corrected package in authenticated macOS Codex

**Specification.** Install the retained 0.2.40 source, explicitly update to
corrected 0.2.41 source `ef61c2e`, then restore the retained catalog. Match
catalog Git commits, archive contents, installed bytes and the selected
Skill. Use the native updated package and an existing login in the same
session, with a task that supplies no install path or Skill name. Verify
behavior on changed synthetic source.

The Codex marketplace refresh and App Server Skill lookup are separate
native operations. Match the returned path to the verified package, then
use actual tool results to establish Wiki use.
[Codex marketplace operations](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)
· [Codex App Server](https://learn.chatgpt.com/docs/app-server)

**Native cycle.** macOS Codex 0.154.0 installed `02aaf17` (0.2.40),
updated to `ef61c2e0f281fc846cd99313c920b1f197fd36eb` (0.2.41), and
rolled back to `02aaf17` in a disposable Git marketplace. Each selection
matched all 37 catalog files, the fetched Git commit, all 32 ZIP members
and the installed receipt. After refresh, the native clone adds an untracked
installer metadata file. The first comparator included it as candidate
content. The corrected check verifies its untracked status and compares
the official catalog manifest separately. No package workaround was needed.

**Authenticated selection and use.** The updated profile loaded the existing
login during App Server initialization. A short-lived symlink was removed
before the live turn and no auth data was copied. The enclosing Seatbelt
policy blocked fixture writes and protected synthetic reads while allowing
writes only to disposable runtime state. A separate preflight reproduced
that nested Seatbelt cannot start, so the session used App Server's external
sandbox mode under the workspace policy. The protected default
configuration, authentication and marketplace fingerprints matched after
the trial.

The task referenced an installed project-context resource in general terms.
It supplied no package location. The logged-in agent made an initial
unsuccessful Skill lookup, then read instructions from the single verified
native cache, ran its packaged context helper, preserved both owners, and
read `interfaces.md` and `project-views.md`. It correctly explained why
`None` is unavailable while an empty list is successful. An operator control
also showed `stale_index` refusing owner claims after a source-only change
and exact routing restored when the source bytes were restored.

**Rollback and live source drift.** In a fresh repeat of the same local
cycle, the logged-in rollback session selected the original 0.2.40 cache,
ran its helper and read both owner pages. For the changed-source arm, the
0.2.41 helper returned exit 1 with `stale_index` and withheld its owner
result. The agent explicitly withheld a current owner claim and cited the
two entries only as candidates from the stale index. It compared the changed
source with the existing contract. The first text score looked for the
literal `stale_index` in the final answer; review established the model
expressed the status in prose. The tool returned the exact status code.
The isolated profile again ended on the original receipt.

A read-only default inventory showed 23 files in Mac's standalone Codex
Skill, with 12 byte matches against the corrected candidate. No native
Codex cache had a PWS manifest in the inspected slots. The native Claude
cache had a 0.2.39 manifest. None of these findings establishes the origin
of an ordinary fresh daily session.

**Neutral repeat.** A fresh native 0.2.41 signed-in session used a task
that gave no PWS, Skill, context-resource or install-path cue. Its actual
tool trace showed reads from the pinned cache and a run of that cache's
context helper. The model got both owners, read both Wiki files and
answered the contract correctly. It was a single neutral trial. The
isolated market returned to the original 0.2.40 receipt.

The producer's strict catalog verifier still rejects native clone metadata,
as intended. The retained producer catalog passes. Native verification
uses its tracked Git commit, checksums of the 37 approved files, and the
package verifier on the selected cache.

Claude confirmed the local macOS acceptance after the neutral repeat and
the manually reviewed live stale case. One neutral trial records
observed discovery and leaves adoption frequency unmeasured.
Claude's independent macOS and three-host review (private session, not linked)

### Review three-host acceptance and the release milestones

| Host and client | Evidence carried forward for the corrected ZIP | Next verification |
|---|---|---|
| [Ubuntu Claude Code](#verify-the-corrected-package-in-an-authenticated-native-update-cycle) | A → B → A, prompted live package use, rollback use and stale-source refusal in the same native profiles | Repeat using the approved real channel and check the configured update mode |
| [Windows Codex](#verify-windows-native-loading-and-authenticated-access-to-the-corrected-cache) | A → B → A, loopback native discovery and tool use, plus a separately authenticated explicit-cache read of the same bytes | [Same-session native auth and neutral discovery now pass locally](#verify-windows-native-discovery-in-the-same-authenticated-session). Verify the authorized actual channel and ordinary signed-in setup. |
| [macOS Codex](#verify-the-corrected-package-in-authenticated-macos-codex) | A → B → A with authenticated native reads, one neutral discovery, actual stale refusal and verified rollback use | Repeat using the approved channel and verify the ordinary selected configuration |

Claude's three-stage review identified the substitutions that could
overstate coverage. Installed bytes do not establish runtime use. An
explicit cache read establishes what the model can read, while discovery
needs a session that selects the verified native package without the path
in its task. An operator stale result establishes the CLI behavior.
Keep the agent's response to stale results separately. Each milestone now
links the exact host, client, source, auth and sandbox context underlying
its row.

The release sequence is still valid. M1-C needs approval of the actual
merge scope, then real main CI and release receipts. M1-V needs the same
approved artifact from a public beta catalog under the chosen update mode.
The three rehearsals provide comparison inputs for that step. Stable and
the three daily installations follow only after the chosen version's
channel acceptance. The public release remains separate from this local
rehearsal. [Release approval handoff](../release-approval-handoff.md#实际审批点)

### Verify Windows native discovery in the same authenticated session

**Specification.** On the pinned native 0.174.0 client, verify one
signed-in session that discovers and uses the corrected 0.2.41 cache with
a task that gives no Skill name, tool hint or cache path. Re-run the
actual source-change guard and check an authenticated session after
returning to retained 0.2.40. Keep the candidate and daily profile
identities separate.

**Authentication and tool boundary.** The App Server selected the pinned
native cache and reported ChatGPT authentication in the same process.
The temporary NTFS hard link existed only during initialization and
account readback with refresh disabled. A read handle excluded write
sharing. A separate synthetic test verified that neither name could
open the file for writing and that unlinking the temporary name preserved
the original identity. The test closed the guard and removed the link
before each thread started. No credentials were copied or included in
the evidence. MXC permitted a synthetic fixture read and rejected an
attempted write. [Win32 sharing modes](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew#parameters)
· [Codex App Server account readback](https://learn.chatgpt.com/docs/app-server#1-check-auth-state)

**Neutral task.** The actual GPT-5.6 Sol turn on `ef61c2e` read the Skill
from the verified native cache, ran that cache's helper and opened
`interfaces.md` and `project-views.md`. It used both owner IDs and answered
the unavailable-versus-empty distinction correctly. Direct comparison
matched all 32 ZIP members to the native cache. The archive SHA-256 is
`692915933ba311a132780428c78e60c53be1a688f37bdc31224c86a82b0ab41f`.
This is evidence from one neutral task under the verified test setup.

**Rollback and changed-source control.** A fresh authenticated neutral
turn after the native rollback selected retained `02aaf17` (0.2.40),
ran that cache's helper and again used both Wiki pages. On a copy with
the changed bound source, the real neutral 0.2.41 session received exit 1
and `stale_index` with no current owner summary. The model identified the
stale index and the contradiction between the authored intent and current
source. Its wording gave no explicit statement that it was withholding a
current owner claim, so that stronger response remains unverified here.
All three runs restored the isolated native catalog and left the sampled
default login, settings, cache namespaces and fixture unchanged.

**Next approval milestone.** All 47 pinned open PR head, base and draft
fields in the expanded rehearsal still match GitHub. #18 and #57 remain
outside that closure. #15 is inside it and has no separate merge approval.
Current main CI is green for baseline `2fbe0d1`. The actual selected main
result and its hosted CI and receipts still need to exist before promoting
a public candidate. The sampled daily Windows caches still show older
versions. Claude closed the Windows same-session local gap and retained the harness-guarded
account label, one run per case and the narrower stale-answer result. The
public milestone remains gated on explicit approval of the exact closure,
including #15 if the broader rehearsed option is used.
[Baseline CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/46361950117)
· Independent Windows review (private session, not linked)

### Rehearse distribution with the observer PR held

**Spec.** Preserve the full evaluated product scope and keep #15 available for
independent review. Verify whether the existing distribution code can be
admitted separately. Any selected public version binds the actual main commit,
archive and channel receipts. Compare tracked tip content, shipped content
and reachable history independently. Record exact native results for each
artifact. GitHub documents indirect merges through commit ancestry. SLSA
provides a useful pattern for tracing build output to the source revision.
[GitHub indirect merges](https://docs.github.com/en/pull-requests/reference/pull-request-merges#indirect-merges)
· [SLSA build provenance](https://slsa.dev/spec/v1.2/provenance)

**Implementation and counterexamples.** At main `2fbe0d1`, #15 entered the
first-parent sequence of #46 through merge `9899749`, whose second parent is
the #45 head `9bd9d8d`. Renaming a base would leave that ancestry in place.
The independent rehearsal starts from #30 and uses original merge parents
for #56 and #62. It ports the newer distribution scripts and their tests,
retains the existing read-only Wiki entries and refreshes version metadata.
Its exact open-PR closure is #5, #19, #20, #23, #25, #26, #27, #28, #30, #56
and #62. Both the code and ancestry of #9 and #15 are absent. The previous
`query` and `prepare` remain available. The `context` command, observer and its
multi-owner presentation remain in the full candidate.

**Exact results.** The scoped rehearsal `5ac39fb` produced tree `f653de3`
and 0.2.41 ZIP
`024efc8083caea6da3aa9e7b13f5219b07ee7fa7c695d0157851387780ce253e`.
Windows, macOS and Ubuntu independently rebuilt the ZIP and both catalog
receipts. Each ran 585 tests. Windows skipped six tests that need symlink
creation and one POSIX permission test. The other two platforms each skipped
two Windows-only tests. The fixture suite passed 19 tests per host. The
Windows fixture evaluation found the right route in 24/24 registered tasks
and rejected 4/4 unregistered tasks. In a disposable Wiki, changing bound
source made the index stale and restoring its bytes restored readiness.
Ubuntu Claude Code and macOS Codex installed 0.2.39, upgraded to this
0.2.41, used the packaged query in an authenticated task to find the
correct Wiki, and rolled back to the original receipt. On the first macOS
attempt the login shell selected a system Python shim that could not
write its cache in the read-only test setup. The model answered correctly
after reading the Wiki by another path. Reordering the interpreter path
in the disposable login shell gave a successful packaged query on the
same ZIP and task. Windows Codex 0.160.0 passed native install, upgrade,
operator query and rollback with byte-for-byte archive verification.
The next stage completes the Windows model turn and the Claude native
market checks. [Scoped host matrix](#qualify-the-scoped-native-host-matrix)
Native evidence for the full candidate `ef61c2e` applies to its own ZIP.

The order #56 → #30 → #62 produced the same tree and ZIP and different
source-bound receipts. Keep the actual merge order with the final source
receipt. The local receiver rejected registration of the other 0.2.41
identity after one had been registered. Published version identity is
unique across the channel history. Release engineering selects one exact
source and archive before publication. Any later different content uses
a new version.

**Hygiene verification.** A read-only scan covered 66 public branches,
59 advertised PR heads and 502 reachable commits. The three references
to local test logs on main are removed by #56. One historical finding is
unchanged. The known references matched
positive controls and were absent from both candidate tip trees, the
31-member scoped ZIP and both 36-file catalog trees. Reports retain counts
and dispositions. Historical cleanup, if warranted, has separate scope
and needs coordination of forks, clones and PRs.
[PR #56](https://github.com/sairaisaika/projectWikiSkill/pull/56)
· [GitHub history removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

**Cross-review and next gate.** Claude confirmed that the scoped option
is independent in code and ancestry. In its second review Claude
accepted the identical Windows rebuild, the explanation for the seven
skips and the macOS authenticated replay. It retained the login-shell
compatibility finding and the coverage gaps for the Windows model turn
and native Claude Code on Windows and macOS. The remaining decisions
are the exact main admission scope and historical path disposition.
Validate the exact hosted preview after selecting the scope, then
establish CI and receipts at the actual main SHA. The cadence and scope of
the broader Wiki plan still apply to the held feature work. The release
gate stays off and local receiver tests leave public refs untouched.
Claude cross-review (private session, not linked)

### Qualify the scoped native host matrix

**Spec.** Keep lifecycle, loaded package identity, operator query and
authenticated model use separate for each host. Verify the established
0.2.39 → 0.2.41 → 0.2.39 transition with candidate `5ac39fb` and ZIP
`024efc8`. The applicable Wiki must stay readable after installation
and flag edits to bound source until refreshed or restored. Preserve
default install and sign-in state, with hooks disabled in the tests.
Claude's marketplace guide tests the local catalog before hosting it.
[Claude Code marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace)

**Verify.** The native Claude Code Windows 2.1.280 and macOS 2.1.276
tests installed, updated and rolled back through a disposable Git
marketplace. Each verified 36 catalog files and 31 installed ZIP
members, traced the active install to its pinned receipt, and ran its
packaged query to `public-api`. Both rejected readiness after the fixture
source was edited and recovered after byte restoration. No model session was available in the CLIs,
so these two runs establish operator use of the
installed package. The Ubuntu Claude Code run of the same ZIP includes
an authenticated model turn.

Windows Codex CLI 0.174.0 selected the exact package and reported
ChatGPT authentication in the same isolated MXC read-only process.
The protected credential alias was removed before the model turn.
The prompt gave neither a package name nor a tool hint. The model
opened the installed Skill, ran its actual packaged query, read
`interfaces.md` and explained the `None` versus successful empty list
contract. One completed turn took 43.29 seconds and used six command
calls. The package rolled back to the verified 0.2.39 cache. The
fixture, credential link count, sampled default configuration and
default cache namespaces matched their initial state.

**Counterexample.** On Windows, the first Claude marketplace fixture
kept old blobs in the Git index during same-size replacements. The
per-blob comparison stopped the rehearsal before installation. Clearing
the index of the disposable catalog and adding the complete expected
tree fixed the repeat. The native install then verified the received
bytes and receipts. This finding concerns the test catalog producer.

| Scoped 0.2.41 | Native install, update and rollback | Authenticated model used its packaged query and governing Wiki |
| --- | --- | --- |
| Windows Codex | Passed | Passed |
| Windows Claude Code CLI | Passed | Unverified, no CLI model session |
| macOS Codex | Passed | Passed with the test login shell's Python path corrected |
| macOS Claude Code CLI | Passed | Unverified, no CLI model session |
| Ubuntu Claude Code CLI | Passed | Passed |
| Ubuntu Codex | Unverified for this ZIP | Unverified for this ZIP |

Each row records that package and host combination. Other combinations
require their own evidence before being advertised. The latest Ubuntu
SSH preflight timed out during the additional Codex check. The earlier
Ubuntu Claude receipt remains evidence for the completed run.

#### Review the latest three stages across the release path

1. The Windows same-session run for the full candidate established native
   attribution. Keep the account check, discovered cache and task in the
   same process. Continue using a synthetic read/write boundary control.
2. The scoped release rehearsal showed that source ancestry, source
   identity and archive identity can diverge independently. Record the
   approved merge order and the actual CI commit together with the ZIP
   and catalog receipts. Preserve the separate history disposition.
3. The scoped native matrix exposed failing shell handoffs and stale
   fixture blobs. Verify the interpreter seen by the real login shell.
   Check the complete committed catalog tree before publishing it to a
   test market. Use the status of model authentication to qualify the
   individual platform claims.

The next SDD gate still follows the plan. Select the exact admission
scope, verify the hosted preview, and rebuild from the actual accepted
main commit. The operator page can label installed and tested versions
explicitly alongside the selected channel. Read the Docs gives each
documentation version its own visible identity. Apply the same pattern
to PWS instructions and support evidence, with beta and stable labels
derived from verified public channel receipts. Claude's follow-up
review confirmed the local 0.2.39 upgrade baseline and both 0.2.41
rehearsals remain unpublished. The public refs, tags and release list
are empty. Promotion still requires an accepted public beta and the
same archive in stable.
[Read the Docs versioning](https://docs.readthedocs.com/platform/stable/versions.html)
· Claude horizontal review (private session, not linked)

### Keep known ineligible rows outside the observer funnel

**Spec.** A witnessed call belongs in the eligible funnel when its
eligibility is established. When eligibility is unknown, retain a
counted observed call and withhold the ratio. A documented ineligible
control stays outside the downstream scope. The record remains available
for audit. Preserve separate imported scopes, the displayed partial
coverage, and measured zero. dbt uses explicit freshness states for
data availability. PWS likewise derives readiness from current bound
sources and leaves unmeasured results visible.
[dbt freshness](https://docs.getdbt.com/reference/resource-configs/freshness)

**Original revision and counterexample.** #15 `9a45c03` on #9
`63e8cb1` produces tree `7b6e603` against main `2fbe0d1`. The exact
GitHub PR preview `7ab1f9e` has that tree and six green jobs. One
synthetic group had an eligible task with no call, a known ineligible
control with recorded call, page and evidence, and a witnessed call
whose eligibility was unknown. The old code included the control when
any eligibility was unknown. It reported two calls and admitted the
control's page and evidence outcomes.
[Original preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47082245173)
· [GitHub Actions pull request merge ref](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)

**Implementation and acceptance.** The isolated branch commit
`6bd766d` keeps unknown rows and excludes known ineligible rows
before computing downstream counts. A focused regression failed on
the old calculation and passed on the change. The actual CLI reports
one witnessed call with unknown denominator, and the page and
evidence values remain unmeasured. Additional controls verified
per-host scope, explicit rejection of non-boolean eligibility values,
count-only behavior for all-unknown eligibility and absence of a
false zero for an empty eligible scope. The same two report inputs
rendered both scopes in either order, with the same home section,
observed zero and coverage `1/5` beside the partial result.

Editing the registered observer source triggered `stale_index`
with no current owner claim. Rebuilding the index restored the owner
and next read. The terminal, observation, trial and section-review
suites passed 66 tests. They cover ambiguous tasks, unregistered
files and a first screen that includes both declared owners.
The deterministic fixture still routed 24/24 registered tasks and
rejected 4/4 unknown tasks.

**Independent review and next gate.** Claude confirmed the one-line
filter and its separation from the earlier multiple-scope fix. Its
recommended denominator, validation and host controls were exercised.
The local merge tree against the same main is `301d16d`. The hosted
green checks apply to the original PR preview. Keep #15 held for
review and obtain exact hosted CI for any approved update. The
source-change and coverage evidence does not establish demand for a
service or add new runtime collection. Ubuntu Codex native acceptance
could not resume while the host SSH preflight timed out.
Claude cross-review (private session, not linked)

### Verify native refresh and actual use of the scoped package

**Spec.** Separate a changed feed, the discovered installed version and
the bytes used in a logged-in thread. Use the retained local 0.2.39
catalog and unpublished scoped 0.2.41 candidate `5ac39fb` with ZIP
`024efc8`. Preserve the rollback and verify the installed helper before
and after the explicit refresh. Keep the native update behavior and the
read-only standalone check independently measurable. Codex documents
`plugin marketplace upgrade` as the explicit Git marketplace refresh.
Claude Code documents an opt-in marketplace update path and a separate
step for loading changes into a session.
[Codex marketplace commands](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)
· [Claude Code loading and updates](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

**Observed.** A logged-in Windows Codex 0.174.0 App Server in an
isolated MXC read-only profile started on 0.2.39. After the disposable
Git feed advertised 0.2.41 the existing thread sent a neutral first
message and used no tools. Both the existing process and separately
started discovery processes still resolved the receipt-verified 0.2.39
at 2.48, 15.49, 40.49, 75.47 and 120.49 seconds from message
submission. The observation covers this build, profile, feed and
window. The harness disabled the host's own software update check.

Applying the native marketplace upgrade was followed by a verified
0.2.41 discovery in both processes. The existing authenticated thread
then ran the exact 0.2.41 packaged query, read `interfaces.md` and
correctly explained `None` versus an empty successful list. A new
authenticated thread did the same. The corresponding turns took 43.06
and 33.12 seconds. The first thread had used no Skill before the
refresh. Retain a fresh-session check when the previous turn has
already consumed older instructions. The selected 0.2.39 receipt,
fixture bytes and sampled default profile state matched their initial
values after rollback.

A second control first used the installed 0.2.39 Skill and query in an
authenticated thread. After the same explicit upgrade, a follow-up
asked the same thread to read the currently installed Skill again
without giving a path or version. The tool trace showed 0.2.41 for
both the Skill read and packaged query. The governing page and the
answer were correct, and the old receipt was restored on rollback.
Claude independently reviewed the guided re-read and its coverage.
A new session remains the documented verification route after updating.

**Standalone control.** With the retained Skill selected,
`pws-sync --check` against 0.2.41 reported a difference and kept all
installed bytes. Explicit selection of the staged package verified
0.2.41 and found the same governing Wiki route. Explicit rollback
restored the original verified bytes and route. This covers the
installed standalone Skill/CLI path.

**Next gate.** The sustained Claude Code auto-update evidence still
belongs to the earlier candidate. The Ubuntu connection timed out
directly and from macOS during this rehearsal. The Windows and macOS
Claude CLI evidence establishes the explicit scoped cycle. Its test
harness disabled nonessential traffic. Claude's loading guide describes
that setting as suppressing the automatic update pass. The
public-channel experience will be verified after authorizing the exact
preview and publishing an approved beta. The current main and
`5ac39fb` produce the expected tree `f653de3` locally. Hosted CI must
cover that exact result before main admission. The current public refs
and release list remain unchanged.
Independent Claude review (private session, not linked)

### Preserve the current Wiki across a macOS package rollback

**Spec.** Run the same scoped archive through native macOS Codex and
observe the advertised ref, the registered market, a running process
and a fresh discovery process. Then relocate a declared fixture
function and its governing Wiki anchor. The installed CLI must flag
the stale index. After rebuilding it, the current package and the
retained old package must return the same current owner, new anchor
and relocated source line. Keep the operator's Wiki edits across the
package rollback. Docusaurus preserves versioned documentation while
the current content keeps evolving. For PWS, the archive and the live
project Wiki have independent lifecycles.
[Docusaurus versioning](https://docusaurus.io/docs/versioning)

**Observed.** macOS Codex 0.154.0 used the retained 0.2.39 package
and a tool-free authenticated first turn. The registered market,
running-process discovery and fresh-process discovery remained at
0.2.39 in five observations through 120.15 seconds after the scratch
feed offered 0.2.41. The explicit native update selected the new
receipt in both processes. The previous Windows run used Codex
0.174.0. The two bounded witnesses establish the observed client
behavior under their individual profiles.
[Codex marketplace refresh](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)

After the synthetic source and anchor edits, the 0.2.41 `check`
reported a stale index and withheld readiness. Rebuilding it
returned the same `public-api` owner with the new anchor and changed
the located implementation from line 4 to line 6. A fresh
authenticated task used the exact packaged Skill and query, read
the newly anchored page, and explained the unavailable versus
successful-empty contract. The guided task provided no Skill path
or version. Native rollback returned the exact 0.2.39 receipt with
its own 31 ZIP members and 36 catalog files verified. The restored
CLI still passed `check` and located the same new anchor and line
without another rebuild. All changed fixture bytes remained as
they were after the rebuild. The daily profile, original fixture
and public refs stayed untouched.

**Format control.** The retained and scoped CLIs both use schema 2
for this project. Marking only the copied index as an unknown schema
made both `check` runs report a stale index and preserve its bytes.
The live `query` still resolved the owner from the supported schema-2
manifest. Marking the manifest as unknown too caused both `check` and
`query` to fail without writing either file. Compatibility for a real
future format change needs its own acceptance.

#### Review eligibility, refresh and rollback across the latest three stages

| Stage | Error or assumption tested | Keep in the next acceptance |
| --- | --- | --- |
| [Observer scope](#keep-known-ineligible-rows-outside-the-observer-funnel) | One unknown eligibility value allowed a known ineligible control to enter downstream counts. | Preserve raw scope evidence with explicit exclusion and coverage. Tie hosted checks to the exact fix when approved. |
| [Windows refresh](#verify-native-refresh-and-actual-use-of-the-scoped-package) | A published feed, installed package and runtime execution can diverge. | Read all three states, document the bounded passive check and verify a fresh turn after explicit refresh. |
| macOS rollback | A package rollback can be mistaken for a rollback of project knowledge. | Preserve independent package and Wiki state. Check index compatibility and verify the current link and source after rollback. |

M1-C still depends on approval of the specific public review scope
and a hosted preview of that scope. M1-B through M1-S require an
approved release identity and real channel readback. M1-H requires
separately authorized work-profile adoption. #9, #15 and #21 remain
separate drafts. Retain the offline review path and existing
service-demand checkpoint. The pass here covers the scoped native
Codex behavior and live Wiki recovery. Claude Code's automatic path
for the exact scoped package and Ubuntu Codex acceptance remain
unverified. The current Ubuntu preflight timed out.
Claude horizontal review (private session, not linked)

### Verify the scoped standalone package in DSH

**Spec.** Use the same scoped 0.2.41 source `5ac39fb` and ZIP
`024efc8` as the native plugin tests. Install the standalone Skill
and CLI through project-local DSH discovery. Identify the selected
Skill body and actual helper invocation independently of the
candidate directory's receipt. Keep the project Wiki and the
previous verified package available across the swap. DSH documents
the higher priority of project `.dsh/skills` over `.agents/skills`.
The Agent Skills format keeps the packaged instructions and related
resources together.
[DSH discovery priority](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills#local-discovery-priority)
· [Agent Skills format](https://agentskills.io/specification#directory-structure)

**Observed.** On Windows DSH prerelease 0.2.2-rc.1, the retained 0.2.39 and
the scoped candidate each verified all 25 standalone files. Both
packages have a receipt and a packaged live `query`. With 0.2.41
verified under `.agents/skills` and the higher-priority old copy present
under `.dsh/skills`, the native session loaded the old Skill and
ran its helper. It still answered correctly. Moving the old copy
outside discovery let a new session select the verified candidate.

We then changed the synthetic tag-rule anchor. The candidate's
`check` detected an outdated index and kept the project bytes. A
deliberate rebuild restored readiness. DSH with 0.2.41 opened the new
anchor and resolved the rule. After explicit rollback, the retained
0.2.39 also used its own exact packaged query and opened the new
anchor. The rebuilt Wiki bytes were unchanged by the package rollback.

| Guided fresh session | Native Skill selected | Wiki anchor read | Correct rule |
| --- | --- | --- | --- |
| Both candidate and higher-priority retained copy present | 0.2.39 in project `.dsh/skills` | `#tag-rules` | Yes |
| Candidate after moving the retained copy out of discovery | 0.2.41 in project `.agents/skills` | `#tag-resolution` | Yes |
| Explicit rollback with the rebuilt Wiki retained | 0.2.39 in project `.agents/skills` | `#tag-resolution` | Yes |

For all three tasks, the native session log tied the Skill tool call
ID to the complete instruction body and resource base, and tied a
separate successful query to that installed path. The CLI event
stream truncated some tool output. The isolated persisted events
provided the attribution. Read-only permissions, guarded credentials
and sampled daily configuration were preserved.

**Policy and next gate.** Document the DSH entry as a verified
standalone Skill/CLI with explicit upgrade and rollback. Users
comparing versions should check the path actually used by the
session as well as the selected archive's receipt. Spontaneous use,
DSH-managed automatic updates, native hook behavior and default
profile rollout remain outside this trial. This evidence applies
only to the scoped package. The exact hosted preview and first public
channel remain separate authorizations.

Claude's review requested a selected-copy check. For acceptance, retain
the selected origin from the existing Claude scoped transcript,
Codex native discovery and actual tool command, or DSH Skill tool
event. Verify that path with the existing read-only receipt check. If
the host supplies no scoped evidence, leave actual use unverified.
Keep discovery diagnostics tied to the host's own precedence.
Claude cross-review (private session, not linked)

### Apply the observer fix to the expanded release rehearsal

**Spec.** Keep the reviewed mixed-eligibility invariant in the full
rehearsal that includes #15. Reapply the reviewed source and test
change to the newer observer implementation. Regenerate its local
Wiki evidence and verify the real ZIP's observer behavior. Scope CI
and host evidence to the actual source and receipt. GitHub's commit
comparison provides the equivalent check for current review scope.
[GitHub commit comparison](https://docs.github.com/en/pull-requests/how-tos/commit-changes/comparing-commits)

**Counterexample and fix.** Expanded rehearsal `ef61c2e` retained
the old funnel branch even after the later baseline comparison and
offline capture changes. The revised test failed on that exact
source. The previous fix and regression applied without displacing
the added cases. The observer edit made the governing index stale.
Rebuilding refreshed the registered observer and its evidence.
The continuation `6f67e6b` projects tree
`f053cfddddbd13450971ef177bddf80766a4be0f` on main `2fbe0d1`.

**Archive verification.** Windows and a fresh macOS checkout built
the identical ZIP
`89f0376a4ced43a8a7296b12a162a2771fa6ce8eb7a994825f4cff6629df764b`
and verified both catalog receipts. Of 32 ZIP members, only the
provenance file and `context_report.py` changed. Running the archived
CLI confirmed that the original package counted two calls and
reported the control's downstream outcomes. The corrected package
counted one witnessed call with an unknown denominator. Page and
source-use results remained unmeasured. Both the package and project
bytes stayed unchanged. The read-only receipt check identified the
original archive as different alongside the identical version label
and verified the corrected archive. The 20 observer tests passed
on Windows and macOS. Windows also passed the terminal, package and
synthetic fixture tests. The Windows targeted suites ran 123 tests
including the observer and release checks, with two platform skips.
The corrected archived CLI rejected numeric and string eligibility
values without creating an output and kept an omitted value
unmeasured. The review distinguished this input validation from the
funnel filter.

**Next gate.** The independent 11-PR rehearsal `5ac39fb` retains
its own exact bytes and evidence. Only the expanded rehearsal carries
the observer. Treat each local archive as an unpublished identity.
Choose a single release identity and verify the exact selected
GitHub preview before main admission. The original expanded
archive's native install and hosted CI evidence applies to that
earlier identity. The corrected rehearsal has packaged-execution
evidence and independently reproduced builds. Keep the original full
ZIP as historical evidence and `6f67e6b` as the current full
rehearsal. If the fix is admitted into #15 later, re-evaluate the
chosen merge graph and regenerate the final index once. #15 remains held.
Claude independent review (private session, not linked)

### Validate version identity in the native cache

**Spec.** Keep the old expanded package `ef61c2e` and repaired
expanded package `6f67e6b` bound to their own receipts. Both have
the local rehearsal label 0.2.41. Observe the market source, active
installed bytes and one real observer command independently. Replay
with a distinct version as a positive control. SemVer keeps the
contents of a released version immutable. This rehearsal uses only
disposable Git marketplaces.
[Semantic Versioning](https://semver.org/#spec-item-3)
· [Codex explicit marketplace refresh](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)

| Local host and client | Same-label explicit refresh | Distinct-label explicit refresh |
| --- | --- | --- |
| Windows Codex 0.174.0 | New archive in the same path, observer reports one call | New archive at the new version path, observer reports one call |
| macOS Codex 0.154.0 | New archive in the same path, observer reports one call | New archive at the new version path, observer reports one call |
| Windows Claude Code 2.1.280 | Market on the new source, old installed receipt and two calls | New archive at the new version path, observer reports one call |
| macOS Claude Code 2.1.276 | Market on the new source, old installed receipt and two calls | New archive at the new version path, observer reports one call |

**Positive control.** The temporary 0.2.42 build `5295e9e` contained
the exact repaired executable code. The three manifests and source
provenance differed from the corrected 0.2.41 archive. The four
clients selected the distinct-version package after explicit refresh.
Every run restored the old 0.2.41 bytes on rollback. The operator
checks verified the native-selected paths, catalog trees and
resulting observer counts. Default profiles and the synthetic Wiki
were preserved. The 0.2.42 label identifies a disposable control.
Authenticated model use, automatic delivery and public-channel
behavior were outside these runs.

#### Review the three latest package identity stages

1. [DSH standalone](#verify-the-scoped-standalone-package-in-dsh)
   established that an older discovered copy can take precedence over
   a verified install. Verify the path selected by the actual host.
2. [Expanded package repair](#apply-the-observer-fix-to-the-expanded-release-rehearsal)
   established that the same version label can refer to different
   source, archive and behavior. Keep the accepted receipt with each
   rehearsal and one immutable identity per published version.
3. This native control established that a refreshed market can leave
   Claude Code on old bytes, while Codex can change bytes inside the
   same path. After an update or rollback, verify the loaded origin
   and run the affected behavior. Record the host and CLI versions.

The next SDD gate remains the choice and authorization of the exact
public preview. Obtain its hosted CI and verify that the approved
version maps to one archive and source. #15 remains held. Actual
channel writes, formal release and daily-profile adoption each
retain their existing approvals.
Claude confirmed the difference between catalog state, selected bytes
and observed behavior. Treat the measured cache behavior as specific
to these client versions and this explicit-refresh workflow. The
local test version remains separate from the publication decision.
Claude horizontal review (private session, not linked)

### Verify the native diagram adoption example

The documentation acceptance in [issue #10](https://github.com/sairaisaika/projectWikiSkill/issues/10)
uses the existing owner route. The local documentation change
`90daab7` adds a copyable sequence declaration and audit commands
for POSIX shells and PowerShell. It identifies the required audit
fields, preserves the existing diagram location and describes pending
review separately from rendering and authored review.
[MkDocs validation](https://www.mkdocs.org/user-guide/configuration/#validation)

On the fixture from expanded rehearsal `6f67e6b`, an undeclared
Mermaid block with a literal source match appeared as an unowned
lead. Applying the documentation's exact JSON moved it to the
declared `recovery` scope and left the disposition pending. The
previous heading lead did not duplicate the declared result. Each
audit preserved all fixture bytes. An explicit rebuild restored
readiness. The copied PowerShell command returned the expected
candidate. The diagram suite ran 31 tests, including two
platform-specific skips.

Claude confirmed the wording and requested the capability boundary,
replacement guidance for project anchors and IDs, and a PowerShell
command. These are included and the example was rerun. Ship the note
with or after the audit capability. The local documentation branch
does not replace either receipt-pinned candidate.
Claude documentation review (private session, not linked)

### Write the first beta 0.2.41

On 2026-12-12 the owner saw the read-back below and confirmed the write.
The writer was the maintainer's Claude Code session, acting on that
confirmation. The approval covered only creating `beta` at the commit
below. Stable, tags and GitHub Releases stayed empty and were approved separately.

| Item | Value |
| --- | --- |
| Source | `main` at `62f5bb4ced09b0dba32bcc552e8f1f74f337a8fe` (#101), version 0.2.41 |
| Push CI | Run 48997189459: six platform and Python checks and `channel-candidates` passed, `release` skipped |
| ZIP | `3b5cfe06373db3c088c717922c822842c13b762fc5b71d0be569b2bfdf5cd31c` |
| Release receipt | `90e2a92f715272faeaf56ba8c7b59857a39f8af5e7f211694ca5337ebec66a1d` |
| Beta catalog receipt | `a80b80da7ba34340776d21cc5ae1b4222227b2a8e13b7cee657b4b726f780908` |
| Stable catalog receipt | `6b1668c870d8ede5ceee2d306dbb2bf2bff6c772fdfec84b87f3496e5d1ec9c6` |
| Beta catalog commit | `b753f5dd2338843b5a71a4405f0e8b69204fda27`, a root commit whose 38 files are the beta catalog |

The checks before the write, with `<run>` as the downloaded artifact
`pws-channel-candidates-62f5bb4…` and `<repo>` as a scratch repository
holding the catalog commit:

```sh
python scripts/release_channels.py build --commit 62f5bb4ced09b0dba32bcc552e8f1f74f337a8fe --output <local>
# <local>/candidates.json is identical to <run>/candidates.json
python scripts/release_channels.py verify --catalog <run>/catalogs/beta --receipt-sha256 a80b80da…   # exit 0
python scripts/release_channels.py verify --catalog <checkout of b753f5d> --receipt-sha256 a80b80da…   # exit 0
python scripts/release_channels.py plan-promotion --history-repo <repo> --stable-head absent --beta-head absent \
  --bundle <run>/bundle --candidate <run>/catalogs/beta a80b80da…   # beta_ready, bundle_verification verified
git ls-remote --refs https://github.com/sairaisaika/projectWikiSkill.git refs/heads/beta refs/heads/stable 'refs/tags/*'   # no rows
gh release list --repo sairaisaika/projectWikiSkill   # no rows
```

The ZIP, extracted, was identical to `<run>/bundle/package`. A search of
all 113 downloaded files and the extracted ZIP found no Windows or Unix
home paths, host names, email addresses or token-shaped strings.

The write, which could only create the branch, and its output:

```sh
git -C <repo> push --porcelain --force-with-lease=refs/heads/beta: https://github.com/sairaisaika/projectWikiSkill.git b753f5dd2338843b5a71a4405f0e8b69204fda27:refs/heads/beta
# *  b753f5dd2338843b5a71a4405f0e8b69204fda27:refs/heads/beta  [new branch]
```

After the write, `git ls-remote` showed only `beta` at `b753f5d`. A fresh
single-branch clone of `beta` had one commit and verified against the
catalog receipt. `plan-promotion` with that head and the same bundle returned
`unchanged` with `bundle_verification: verified`.

The three working machines then followed `main` at `62f5bb4` as before
(D-6). The Windows Claude and Codex caches matched a package built from that
commit. The Ubuntu and macOS skill digests matched it too. None of them
selected the `beta` channel in its default configuration (T-65).

#### Accept the beta on a clean host

On Ubuntu, a script worked in a temporary directory. It cloned `main`
and built the 0.2.41 candidates from `62f5bb4`. The release receipt and the
beta catalog receipt matched the pins above. It also built the previous
`main` commit `1656757` as the rollback target: version 0.2.40, release
receipt `b5b03139…`, beta catalog receipt `96385553…`.

| Step | Result |
| --- | --- |
| Claude Code 2.1.339, separate `CLAUDE_CONFIG_DIR` and plugin cache: `marketplace add <repo>.git#beta`, `install project-wiki@pws-beta --scope user` | 0.2.41 installed; the install record's `gitCommitSha` is `b753f5d`; `pws-sync --check` against the bundle and release receipt pin returned `same` |
| Fresh session in the logged-in default profile, on a clone of `main` without `AGENTS.md` or `CLAUDE.md`, with `--plugin-dir <installed path>` and the profile's own project-wiki plugin disabled | The session listed one project-wiki plugin, 0.2.41 at the installed path. It called `project-wiki:project-wiki`, ran that path's `skills/project-wiki/scripts/wiki.py`, and answered correctly: `scripts/package_plugin.py`, documented in `architecture.md#packaging` |
| Rollback in the same separate profile: uninstall, remove the market, add the verified 0.2.40 catalog directory, install | 0.2.40 installed; `pws-sync --check` against the 0.2.40 bundle returned `same` for both the cache copy and the catalog's `plugins/project-wiki` |
| Return: uninstall, remove, add `#beta` again, install | 0.2.41 installed, `gitCommitSha` `b753f5d`, `same` |
| Codex 0.164.0, separate `CODEX_HOME`: `marketplace add <repo> --ref beta`, `plugin add project-wiki@pws-beta` | Cache `plugins/cache/pws-beta/project-wiki/0.2.41`, `same` |
| Default profile | Hashes of its plugin record and settings were the same before and after |

On Windows, Claude Code 2.1.280 in a separate profile also installed from
`#beta`: its record showed `gitCommitSha` `b753f5d`, and `pws-sync --check`
returned `same`. A Claude CLI session there loaded only that 0.2.41 plugin.
The CLI was not logged in, so the session could not answer.

Not covered:

- The separate profiles have no login. The fresh session therefore loaded
  the installed files with `--plugin-dir` rather than through that profile's
  own marketplace record.
- No Codex model session used the beta, and macOS was not tried. Its Claude CLI
  is not logged in.
- After the rollback and after the return, only the files were compared. No
  fresh session ran on 0.2.40 or on the returned 0.2.41.

A first session left the skill unnamed. It took Ubuntu's older standalone
`project-wiki` in the user's skills folder instead of the plugin's skill.
Its `context` question also tied between two unrelated routes (T-67).

### Promote stable and publish the first release

After the beta acceptance the owner approved stable, the tag and the GitHub
Release together. The writer was the same maintainer session.

| Item | Value |
| --- | --- |
| Stable catalog commit | `1bfd6e8ff01a509d0406e484bc60c002b19ce316`, a root commit of the run's `catalogs/stable`; it differs from `b753f5d` only in the two marketplaces and the channel receipt |
| Tag | Lightweight `v0.2.41` on `62f5bb4ced09b0dba32bcc552e8f1f74f337a8fe` |
| Release | `v0.2.41`, formal, latest; assets `package.zip` (`sha256:3b5cfe06…`) and `release-receipt.json` (`sha256:90e2a92f…`); notes are the publisher's own text |

Before the stable write:

```sh
python scripts/release_channels.py check-transition --candidate <run>/catalogs/stable 6b1668c8… \
  --approved-beta <run>/catalogs/beta a80b80da…   # promotion_ready
python scripts/release_channels.py plan-promotion --history-repo <clone of beta> --stable-head absent \
  --beta-head b753f5dd… --approved-beta-commit b753f5dd… --bundle <run>/bundle \
  --candidate <run>/catalogs/stable 6b1668c8…   # promotion_ready, bundle_verification verified
```

The push used `--force-with-lease=refs/heads/stable:` after a read showed
`stable` and tags absent and `beta` at `b753f5d`. It created `stable` at
`1bfd6e8`. A fresh clone of `stable` had one commit and verified against the
stable receipt. `plan-promotion` with both heads then returned `unchanged`
with the bundle verified.

The release followed the publisher in `scripts/release_plugin.py`, done by hand
because the release job stays switched off:

1. Check both asset files against the receipt pins.
2. Check that `main` was still `62f5bb4` and there was no tag or release.
3. Push the lightweight tag.
4. Create a draft with the two assets and check both uploaded digests.
5. Publish it as latest.

Read back: the tag's object is the commit `62f5bb4`. The release is not a
draft or prerelease and is the latest. Its two asset digests match. The
downloaded `release-receipt.json` is byte-identical to the run's.
This is the formal baseline that `released_receipt` expects; the
next publication compares against it.

Native installs from `stable` in separate Windows profiles: Claude Code
recorded `gitCommitSha` `1bfd6e8`, and both its cache and Codex's returned
`same` against the release receipt. No session used stable, and no
release notification was checked.

### Switch the working machines to beta

On 2026-12-12 the owner chose `beta` for the three working machines (D-6,
T-65). Each machine first copied its Claude plugin records, Claude settings and
Codex config into `~/pws-backups/20261212-t65`. Standalone `project-wiki`
skill folders were moved there, not deleted.

| Machine | Before | After |
| --- | --- | --- |
| Windows | Claude and Codex `project-wiki@project-wiki-local` 0.2.41 from `main`; old test markets `pws-beta` (a 0.2.40 candidate directory) and `pws-stable` | Claude and Codex `project-wiki@pws-beta` 0.2.41 at user scope; the old `pws-beta` test market replaced by the Git channel. `project-wiki-local` and the test `pws-stable` stay registered; their remaining project-local installs belong to old fixture projects |
| Ubuntu | Claude `project-wiki@project-wiki` from the repository root market (`main`); standalone copies in the Claude and Codex skill folders | Claude and Codex `project-wiki@pws-beta` 0.2.41; root market removed; both standalone copies in the backup |
| macOS | As Ubuntu, without a standalone Claude copy | Claude and Codex `project-wiki@pws-beta` 0.2.41; root market removed; the standalone Codex copy in the backup (there was no Claude copy) |

Claude Code: `claude plugin marketplace add <repo>.git#beta --scope user` and
`claude plugin install project-wiki@pws-beta --scope user`. Its `autoUpdate`
is set to `true` on the `pws-beta` entry of `known_marketplaces.json`, the field
the `/plugin` toggle writes. Every install record shows `gitCommitSha` `b753f5d`.
Codex: `codex plugin marketplace add <repo> --ref beta` and
`codex plugin add project-wiki@pws-beta`.

On every machine, both caches were checked with `pws-sync --check` against the
release receipt pin, using a bundle rebuilt from `62f5bb4`. All six returned
`same`. On Windows the Claude cache first returned `invalid_target`
(`claude_cache_markers_present`): three `.in_use` files written by running
Claude processes. A copy without them returned `same`, and the file lists were
otherwise identical.

Fresh sessions in the default profiles, on a clone of `main` without
`AGENTS.md` or `CLAUDE.md`, asked "Use the project-wiki skill to answer: which
file in this project builds the plugin package?" without naming the plugin:

| Host | Result |
| --- | --- |
| Ubuntu, Claude Code 2.1.339 | Listed only `project-wiki@pws-beta` 0.2.41; called `project-wiki:project-wiki`; ran `wiki.py` from the `pws-beta` 0.2.41 cache; answered `scripts/package_plugin.py` |
| Ubuntu, Codex 0.164.0 | Read `SKILL.md` and ran `wiki.py` from the `pws-beta` 0.2.41 cache; same answer |
| Windows, Codex | Same as Ubuntu Codex |
| macOS | Not run. The Claude CLI is not logged in. Codex 0.154.0 rejected both models tried for this account |
| Windows, Claude Code | Not run. The Claude CLI is not logged in |

In all three sessions `context` exited 1 on the question and the agent then
searched the docs (T-67).

Not covered: Claude auto-update and a Codex marketplace upgrade need the next beta to observe.

To return a machine to `main`, either copy the backed-up records, settings and
Codex config back, or reinstall by host:

- Claude Code: uninstall `project-wiki@pws-beta` and install from the development
  market (Windows: `project-wiki@project-wiki-local`; Ubuntu and macOS: `project-wiki@project-wiki`
  from the repository root market, added again).
- Codex on Windows: remove `project-wiki@pws-beta` and add `project-wiki@project-wiki-local`.
- Codex on Ubuntu and macOS: remove `project-wiki@pws-beta`. Before the switch there was no
  Codex plugin, only the standalone folder.

In both cases, move each standalone folder back from the backup:
`.codex/skills/project-wiki` on Ubuntu and macOS and `.claude/skills/project-wiki`
on Ubuntu. Windows had none.

### Release 0.2.42 through beta, three test rounds and stable

On 2026-12-13 the owner decided the release flow: a version set on `main` goes to
`beta`, is tested in three rounds on the three working machines, and only then is
`stable` asked for. For this beta the owner let the write go ahead once Codex had
checked the read-back; stable, the tag and the GitHub Release were approved after the
three rounds. The writer was the maintainer's Claude Code session.

| Item | Value |
| --- | --- |
| Source | `main` at `cd1e06f5172b0b29405b88cfed99f8732b109870` (#107), version 0.2.42 |
| Push CI | Run 49080140804: six check jobs and `channel-candidates` passed, `release` skipped |
| ZIP | `1a7a59ce54a8ad4ad28987cb2be32f636676e7eaccc4176dca6478d7263a1471` |
| Release receipt | `86d51ed19f295920c57b008c4d356218a1ddb50d74006eed6b8cdad70a36de6d` |
| Beta catalog receipt | `b6b0cf6a873c608f33a282ad04da3d7d5bb1d495b80c6360d3007f9d0250c66b` |
| Stable catalog receipt | `e6dd214ccdfbab2222e26d03b28bec009a351fe447d02f5b431ad33067d96866` |
| Beta catalog commit | `b7b3ac67f545863d15e7dd4d307462b86a1ae6fa`, child of `b753f5d`; its tree is the run's `catalogs/beta` |
| Stable catalog commit | `4dcf3080fcc281d596ebdde5684eab1cdc1cf18d`, child of `1bfd6e8`; it differs from `b7b3ac6` only in the two marketplaces and the channel receipt |
| Tag and release | Lightweight `v0.2.42` on `cd1e06f`; Release `v0.2.42`, formal and latest, with `package.zip` and `release-receipt.json` |

Before the beta write, a local `release_channels.py build --commit cd1e06f…` gave a
byte-identical `candidates.json` and the same ZIP. The run's beta catalog and the
proposed commit verified against the beta receipt. `plan-promotion` against the live
`stable` `1bfd6e8` and `beta` `b753f5d` returned `beta_ready` with the bundle
verified. A scan of the 146 downloaded and extracted files found no home paths, host
names, email addresses or token-shaped strings. Codex then checked the read-back
from the local evidence and answered OK TO WRITE, with three notes: `plan-promotion`
writes temporary snapshots, the push lease protects only `beta`, and the exact
commits must be read back afterwards. Immediately before the push both live heads
and the archive digest were read again.

```sh
git push --porcelain --force-with-lease=refs/heads/beta:b753f5dd… <repo> b7b3ac67…:refs/heads/beta   # b753f5d..b7b3ac6
git push --porcelain --force-with-lease=refs/heads/stable:1bfd6e8f… <repo> 4dcf3080…:refs/heads/stable   # 1bfd6e8..4dcf308
```

After each write, `git ls-remote` showed the other channel and the tags unchanged, a
fresh clone of the written branch verified against its receipt, and `plan-promotion`
against the live histories returned `unchanged` with the bundle verified (history
counts 2 and 2 after stable). Before stable, `check-transition` and `plan-promotion`
with approved beta `b7b3ac6` returned `promotion_ready`. The release followed the
publisher in `scripts/release_plugin.py` by hand: the assets matched the pins, the
`v0.2.41` source is an ancestor of `cd1e06f`, `main` was still `cd1e06f`, no
`v0.2.42` tag or release existed; then the tag, a draft whose two uploaded digests
matched, and publication as latest. The downloaded `release-receipt.json` is
byte-identical to the run's, and the downloaded ZIP has the pinned digest.

#### Three test rounds on the working machines

Each round checked both caches on each machine with `pws-sync --check` against the
release receipt, using a bundle rebuilt from `cd1e06f` on that machine, then ran fresh
sessions in the default profiles on a shallow clone of `main` without `AGENTS.md` or
`CLAUDE.md`. Each round asked a different question through the skill, without naming
the plugin.

Round 1 also moved the machines. Starting one Claude session did not update the
plugin on any machine (the `pws-beta` market kept its earlier update time), so each
was updated with `claude plugin marketplace update pws-beta` and `claude plugin update
project-wiki@pws-beta --scope user`; the records then show 0.2.42 at `b7b3ac6`. Ubuntu's
Codex cache was already 0.2.42 before any command; Windows and macOS needed
`codex plugin marketplace upgrade pws-beta`.

| Round | Question | Caches | Sessions |
| --- | --- | --- | --- |
| 1 | Where is the pre-push command that runs what CI runs, and which steps does it run? | Six of six `same` 0.2.42 | Ubuntu Claude and Codex, Windows Codex: loaded 0.2.42 and answered `scripts/prepush.py` with its steps |
| 2 | Which file builds the plugin package, and what does it check before writing the archive? | Six of six `same` | The same three: `scripts/package_plugin.py` and its checks; Claude added that `release_plugin.py` writes the ZIP |
| 3 | Where does the helper decide that two routes tie, and how big a lead counts as no tie? | Six of six `same` | The same three: `leading_tie`, a margin of 0.5, and the whole-alias case |

What the rounds did not cover or found:

- macOS ran no session: its Claude CLI is not logged in, and its Codex rejected
  `gpt-6.1-sol` and its default model for this account. Windows Claude ran no session:
  its CLI uses a local model and is not logged in.
- Round 1's question ties `edit-gate` and `version-status` in `context` and `find`;
  the route that owns `scripts/prepush.py` is not a candidate (T-72). Round 2's first
  phrasing ties `doctor` and `packaging`, the tie already listed under T-67. In round 3
  Codex's `context` exited 1 because a shallow clone cannot verify review receipts; the
  full checkout selects one route.
- The Windows Codex sessions read Codex's own memory file, which may hold notes from
  earlier reviews; the sessions cannot rule out that it helped.
- Installs from `stable` and release notifications were not checked.

### Release 0.2.43 through beta, three test rounds and stable

The second release in the flow the owner decided on 2026-12-13. The owner approved the
beta write on 2026-12-23 after a read-back of the exact commits and digests, and
stable, the tag and the GitHub Release on 2026-12-24, after the three rounds. The
writer was the maintainer's Claude Code session.

| Item | Value |
| --- | --- |
| Source | `main` at `c2d88337f1012766cce614f5a8d332cebd2a623a` (#125), version 0.2.43 |
| Push CI | Run 51327777286: six check jobs and `channel-candidates` passed, `release` skipped |
| ZIP | `f9a4ea7143ed5355adc407e3432d8767f947f31ea798c37f417a05f4a8805603` |
| Release receipt | `c5a5aa4ea45ac10345b7e106e3cb1a281ce48b4f1344e20f040b3c166aa2d780` |
| Beta catalog receipt | `9403b06b8084763df0c29d647c7b71936a258c2b9aa23255f43390d642841665` |
| Stable catalog receipt | `07bd07b6065aaa847b9f74cc54dcddda2a23fc9f14fff1dae10ba5c251ad85cf` |
| Beta catalog commit | `65310ef1ad8907b7bdf72082940fd04269632e60`, child of `b7b3ac6`; its tree is the run's `catalogs/beta` |
| Stable catalog commit | `6f49b2999884736ff890797f3bfaf2eb7ddeb859`, child of `4dcf308`; it differs from `65310ef` only in the two marketplaces and the channel receipt |
| Tag and release | Lightweight `v0.2.43` on `c2d8833`; Release `v0.2.43`, formal and latest since 2026-12-27, with `package.zip` and `release-receipt.json` |

```sh
git push --porcelain --force-with-lease=refs/heads/beta:b7b3ac67… <repo> 65310ef1…:refs/heads/beta   # b7b3ac6..65310ef
git push --porcelain --force-with-lease=refs/heads/stable:4dcf3080… <repo> 6f49b299…:refs/heads/stable   # 4dcf308..6f49b29
```

After each write `git ls-remote` showed the other channel, `main` and the older tags
unchanged, a fresh clone of the written branch verified against its receipt and equalled
the run's catalog, and `plan-promotion` returned `unchanged` with the bundle verified
(history counts 3 and 3 after stable).

**Why the release was made by hand.** The publisher in `scripts/release_plugin.py`
refuses this push: #125 only set the version, and the payload changes since 0.2.42 came
in with the merges before it ("Unreleased earlier inputs require explicit review; no
automatic backfill"). Approving stable was also the owner's review of those changes, the
0.2.43 entries of `CHANGELOG.md`. A local script called the publisher's own
`run_github()` with the released baseline as the commit before the push, and `gh api` as
its connection.

**The first attempt stopped at the first upload.** `stable` and the tag were written and
the draft was made; GitHub then answered the upload of `package.zip` with HTTP 400. The
script stopped as designed and removed or retried nothing, so from 2026-12-24 to
2026-12-27 `stable` and the tag were at 0.2.43 while the latest release was still
`v0.2.42`. A probe on the maintainer's machine showed the difference: `gh api --input -`
sends a body from standard input in chunks without a length, `gh api --input FILE` sends
the length. That GitHub needs the length is inferred from this and from the second
attempt, which read each asset from a file and passed. The owner agreed to finish the
same draft. A second script made only the two uploads and the publication, repeated the
publisher's checks before and after them, had been rehearsed against a stand-in for
GitHub's writes (one success, four failures), and had been read by Codex twice; the
first reading found two defects, which were corrected. Both assets downloaded again
after publication are byte-identical to the preserved files.

#### Three test rounds of 0.2.43 on the working machines

Each round compared the caches with the release receipt through `pws-sync --check`, on a
copy without the marker a running Claude keeps in its cache, and ran fresh sessions in
the default profiles on a clone of `main`. Ubuntu and macOS rebuilt the bundle from
`c2d8833` in every round; Windows used one bundle built from it before the beta write.

Starting one Claude session again did not update the plugin on Ubuntu or macOS; the
commands of the 0.2.42 record did, on all three machines. Windows Codex no longer had the
`pws-beta` marketplace in its configuration, so it was added again at ref `beta` and the
plugin installed from it.

| Round | Question | Caches | Sessions |
| --- | --- | --- | --- |
| 1 | Where does the helper decide that a review receipt is owed again for a rule, and what changes make it owed? | Ubuntu and macOS: four of four `same` 0.2.43. Windows: both read as `same` in the session, output not kept; a check after round 3 is kept, both `same` | Ubuntu Claude and Codex, Windows Claude and Codex: each ran the `wiki.py` of its 0.2.43 cache and named `rule_review()` |
| 2 | Which script builds the release channel catalogs, and what must hold before it plans a promotion to stable? | Six of six `same` | The same four: `scripts/release_channels.py` and the conditions of `plan-promotion` |
| 3 | How does the adopt command decide that an existing page is left out, and where must the reason be written? | Six of six `same` | The same four ran the 0.2.43 helper. The question was loose: `left_out` records files, not pages. Both Codex sessions and Windows Claude said so; Ubuntu Claude described it as if it covered a page |

What the rounds did not cover or found:

- macOS ran no session: its Claude CLI is not logged in, and its Codex rejected
  `gpt-6.1-sol` and its default model for this account.
- The first Ubuntu run of round 1 used a shallow clone without `AGENTS.md` and
  `CLAUDE.md`; its Claude session reported `invalid_wiki` for the route `project-record`.
  Run again with the two files replaced by a neutral note, Codex's `context` still exited
  1. On Windows the same question exits 1 with `needs_review` on a clone of depth 1 and 0
  on a full clone; that this was also the cause on Ubuntu is inferred. Rounds 2 and 3
  used full clones, and every exit code kept there for a Codex `context` call is 0.
- Round 1's question selects `packaging`, not `wiki-helper`, which owns `rule_review`;
  the sessions found the function by reading.
- The Windows Codex sessions read Codex's own memory file, which may hold notes from
  earlier reviews; the sessions cannot rule out that it helped.
- The kept evidence holds the first part of each answer, not whole transcripts.
- Installs from `stable` and release notifications were not checked.
