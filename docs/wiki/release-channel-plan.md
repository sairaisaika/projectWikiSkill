# PWS stable and beta release plan

## Scope and current evidence

Priority 1 for PWS. Start from the reviewed main tree. The first usable
slice is a versioned host installation that can receive or discover the next
version, prove what loaded, and return to the prior version.

PR #5 provides the exact-Git-object bundler, disabled release gate and
read-only offline comparison. The candidate integrates that foundation with
current main, including regenerated indexes. Review the combined candidate or
land #5 and rebase the channel work. The publication guard stays disabled. Its first-release bootstrap was done by
hand on 2026-12-12: `v0.2.41`, with `beta` and `stable` written from the same
reviewed build ([record](plan-history/release-and-hosts.md#promote-stable-and-publish-the-first-release)). The offline
comparison diagnoses package identity.

Context7 and Superpowers publish host-specific installation instructions for
one product. PWS can follow the same distribution split and retain a shared
Skill/CLI. Claude Code can update through an enabled marketplace. Codex
supports configured Git sources and marketplace upgrade. Its startup path
and the version actually loaded need a real host check. DSH manages
profile-specific packages through its plugin manager. Standalone Skill/CLI
and a release notification path cover DSH first.

- [Context7 installation](https://context7.com/docs/installation)
- [Superpowers installation](https://github.com/obra/superpowers#installation)
- [Claude Code update behavior](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)
- [Codex marketplace operations](https://learn.chatgpt.com/docs/developer-commands#codex-plugin-marketplace)
- [DSH plugin packaging](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/develop/basic/publish.md)
- [DSH Skill discovery order](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md#local-discovery-priority)
- [PR #5](https://github.com/sairaisaika/projectWikiSkill/pull/5)

## Distribution contract

Use one source commit and one canonical numeric plugin version per artifact.
Separate the catalog selectors for stable and beta from development main.
The proposed names are `pws-stable` and `pws-beta`. Both host projections inside each catalog point to the same local packaged
plugin directory. Its content is pinned by the catalog Git commit. The channel name is catalog metadata. Beta promotion
points stable at the already verified beta source and payload digest. The
same version always identifies the same source and payload, across channels.
Keep the canonical plugin version and the development marketplace entry in
agreement before building a candidate. The packaging route links both
source declarations and the builder's alignment check. The locators point
to the version fields, and each fingerprint covers its whole manifest.
An edit to either manifest invalidates the old Wiki index. Use the owning
route to review the change, rebuild the index, then build and verify the
exact source receipt.
Fixture checks can compare individually supplied receipts. The promotion
planner reads the complete history reachable from both reviewed catalog
heads. Stable can skip beta versions that were never approved for promotion.

Provide separate catalog Git refs where host support is verified. Test
whether each host can keep identities and caches separate before documenting
a shared-profile switch. A clean profile selects one channel. Test a newer beta followed by an older
stable in isolation. Require the stable bytes or an explicit refusal. An exact
prior snapshot or verified offline package provides an explicit rollback path.
Keep that distinct from recovery by publishing a higher version with the last
good Skill bytes. Verify both paths from the actual payload and a fresh session
to rule out reuse of stale cache. Review profile
behavior before removing any existing marketplace. Ship only Skill/CLI in
the default artifact. Installation and updates preserve project data,
user config and hook trust decisions.

Every candidate records channel, source commit, plugin version, archive and
receipt SHA-256, and the selected host manifests. Supply real host evidence
separately for catalog seen, installed cache, Skill loaded and read-only Wiki use.
For automatic evidence, record the startup/session boundary and settings and
watch without issuing an update command. Label manual refresh and notification
separately. Compare installed Skill and bundled CLI against the same receipt. An
authenticated reference to the exact catalog or release supplies provenance
for its hashes.

Claude Code can add process markers under `.in_use/` in a selected
package cache during a live session. If they are the only inspection issue,
`pws-sync --check` reports `claude_cache_markers_present` with an
`invalid_target` status. Recheck the installed package after the host
releases the cache. Leave the markers to the host. The checker still
requires the candidate and the installed package to pass strict validation
for a complete match.

Release builds order the canonical skill inventory and ZIP members by
case-sensitive relative path components. The ZIP uses stored entries and
fixed timestamps and permissions. The archive digest binds the exact
container bytes. Rebuilding a historically compressed ZIP with the current
builder changes its digest. Keep the original ZIP and receipt together for
verification or rollback.

## Phases and acceptance

| Step | Change and evidence | Stop condition |
|---|---|---|
| R0 Review | Check official host docs and existing plugins. Review the work breakdown with Claude using only non-private planning text. Record actual feedback and disposition. | Keep unresolved distribution assumptions visible. An unavailable reviewer is a reported dependency for that review. |
| R1 Reuse | Integrate #5 into the current-main candidate. Preserve its read-only checker and disabled write-enabled job. Rebuild indexes, run #5 focused tests, verify exact commit parents. | Stop for unresolved integration or a weakened guard. |
| R2 Build | Add a write-new local channel catalog projection over the exact-commit bundle and verify it using the existing receipt and package checks. Generate Codex and Claude marketplace layouts and an independent artifact, with one shared payload per version. | Reject wrong source/version, tampering, unsafe output, or channel/payload mismatches. Validate any proposed same-version promotion against existing beta evidence. |
| R3 Push check | On repository push or PR, build both candidate catalogs with read-only Actions permissions and surface version, digests and output archives in the job summary. Supply the exact receipt digest to the default-disabled publisher as a same-run output. | Stop before writes if the candidate job did not succeed or the rebuilt receipt or ZIP differs from the candidate evidence. |
| R4 Lifecycle | Use isolated Git catalogs and two synthetic versioned sources. Execute A install, B update or discovery, B identity check, A rollback and A identity check. Reuse actual host-native commands where available without reusing the user's profile or changing login. Validate the exact package separately. | Record activation/auto-update only when observed in a matching host and profile. A blocked model or unsupported host is marked with the specific missing evidence. |
| R5 Review candidate | Test stable/beta separation, corrupt package rejection, repeated candidate build, prior version rollback, and no profile/wiki changes. Run the suite, wiki check and packaging verify. Update bilingual onboarding and the support matrix. | Formal refs, real tags/releases, package registries and any auto-publication remain separately reviewed actions. |
| R6 Prepare promotion | Check a candidate against both complete pinned catalog histories. Rehearse the initial beta and a later stable promotion in an isolated catalog Git repository. | Reject conflicting version records, missing history, stale heads and a mismatched beta approval. Produce a read-only plan for the expected predecessor heads. |

### Host checks

| Host | Native path to prove | Fallback and evidence |
|---|---|---|
| Claude Code | Validate catalog and package. In a disposable configuration install source A, let the enabled marketplace see B, confirm the cache and new-session invocation, then select A again and verify. | Native manual update/reload if startup update cannot be observed. Explicit install/reload and manifest validation receive their own labels. |
| Codex | Register a Git-backed catalog or supported equivalent. Check whether client startup refreshes it. Compare explicitly refreshing and loading a new session with A then B and rolling back to A. | Native marketplace upgrade plus version and installed-source verification. Distinguish any app-server refresh from actual invocation. |
| DSH | First verify the standalone CLI payload in an isolated scratch project. Select an official profile-manager path for a later native adapter only if there is real need and documented compatibility. | GitHub release watch after formal releases exist, plus authenticated standalone package check and explicit switch. Automatic update of PWS through DSH remains unverified. |

For a real use check, start a fresh session with the same task and no special
prompt. A resolved Wiki page or source consultation is the useful result.
A recorded version string or package fingerprint has a lower evidence scope.
When release publication is authorized, users can subscribe to the repository
release notifications through GitHub. Candidate CI reports are maintainer
signals and do not trigger an end-user install.

## Independent review disposition

Claude Desktop, Opus 5.5, reviewed the public design as text on 2026-12-01.
Seven findings were returned. This is plan review evidence.

| Finding | Applied acceptance |
|---|---|
| Cache identity | Reject a reused numeric version with different bytes or source across trusted receipts. Host cache key behavior remains an isolated empirical check. |
| Channel switching | Record the higher-beta-to-lower-stable case separately. Only claim switches the tested host can distinguish. Numeric versions stay globally unique across both channels. |
| Atomic promotion | Both projections and payload must resolve inside one catalog Git tree. Promote identical reviewed beta content. A future authorized ref update checks its predecessor and commits both manifests together. |
| False rollback | Confirm real installed bytes and fresh invocation. Record literal downgrade and higher-version recovery independently. |
| Automatic update claims | Record seen, cached, loaded, used, and automatic trigger per host. Use a read-only Wiki query and tool evidence. Release notices have their own status. |
| Skill/CLI mismatch | Compare both via the existing package and offline check before recommending use. The shipped workflow continues to use its bundled helper. |
| Isolation and failure controls | Use new output and temporary host configs. Compare repeated build bytes under the same toolchain and package inventories across hosts. Exercise corrupted output, same-version collision, and stable from unapproved beta. Verify the read-only CI permission declaration and disabled release job. |

A Wiki write stamp, forced host profile replacement, and real publication tests
are outside this slice. A fresh read-only Wiki task can give the use evidence.

## Operating a candidate

Use an exact reviewed commit and a clean source checkout. Choose a new output
directory outside the checkout. The workflow runs the same builder after the
matrix and uploads the candidate directory, including the native dotfile
manifests. The source content for review is the recorded source SHA plus the
verified bundle and receipts.

```sh
python scripts/release_channels.py build --commit <source-sha> --output <new-output>
python scripts/release_channels.py verify --catalog <new-output>/catalogs/beta --receipt-sha256 <trusted-beta-pin>
python scripts/release_channels.py check-transition --candidate <new-output>/catalogs/stable <trusted-stable-pin> --approved-beta <reviewed-beta-catalog> <trusted-beta-pin>
python scripts/pws-sync --check --candidate <new-output>/bundle --trusted-receipt-sha256 <trusted-release-receipt-pin> --target <installed-package>
```

Use `--current CATALOG PIN` to check the current version in that channel.
Repeat `--known CATALOG PIN` for retained verified versions from either channel.
A stable transition needs the explicitly reviewed matching beta. All hashes
need an independently authenticated origin, such as an exact reviewed Git
tree or a future canonical release. A checksum supplied along with untrusted
bytes is only an integrity value. A failed build lacks `candidates.json`.
The output is ready for isolated review only when it has this verified record.

### Review a promotion against retained history

The release maintainer reviews the candidate receipt digest, both catalog head
SHAs, and the approved beta commit before running the planner. Use a full
local clone of the catalog repository with the exact reviewed heads at
`refs/heads/stable` and `refs/heads/beta`. A disposable catalog can be used
for rehearsal. Use `absent` only for a channel that has never been created in
that catalog. A stable snapshot needs a matching retained beta so both
histories must preserve every released snapshot.

```sh
python scripts/release_channels.py plan-promotion \
  --history-repo <local-catalog-repo> \
  --stable-head <reviewed-stable-sha-or-absent> \
  --beta-head <reviewed-beta-sha> \
  --approved-beta-commit <approved-beta-catalog-sha> \
  --bundle <output>/bundle \
  --candidate <output>/catalogs/stable <trusted-stable-receipt-sha256>
```

For a beta proposal, use the beta candidate and omit `--approved-beta-commit`.
The first beta can start with both heads `absent` in a new disposable
repository. Stable checks the exact approval commit on the retained beta
lineage, including when a newer beta exists. Each snapshot binds its receipt
and both host projections to one Git tree.

For an artifact handoff, supply `--bundle` with the retained bundle
directory (`<output>/bundle`) containing `release-receipt.json`,
`package.zip` and `package/`.
The pinned catalog receipt supplies the expected release receipt digest.
The checker verifies the ZIP digest and both package inventories against it.
Preserve that archive through beta and stable approval. A history-only
plan reports `bundle_verification: not_supplied`. Use a result with
`bundle_verification: verified` for a reviewed artifact handoff.
The result covers the bytes read during the review. A later publication
must use the preserved archive and recheck its digest and both required
channel heads before writing.

```mermaid
flowchart LR
    CI["Candidate catalog and receipt"] --> Planner["Local promotion planner"]
    Git["Stable and beta Git histories"] --> Planner
    Review["Reviewed heads and beta approval"] --> Planner
    Planner --> Result["Maintainer review of result and expected heads"]
```

The result reports `beta_ready`, `promotion_ready` or `unchanged`, the source
and payload identity, both expected heads, the selected approval and the
numbers of inspected commits, and the scope of offline bundle verification.
A mismatch exits 1 with an error. For stale
pins, review the actual heads again. For missing or shallow history, supply
a complete clone. If a version already means different bytes or source,
reconcile the trusted catalog before using a new unique version. For an
approval mismatch, review the beta commit that actually matches the
candidate and rerun the same command.

The planner reads committed objects without fetching or checking them out.
It does not write repository refs. The local head pins and candidate receipt
must come from a trusted review. The output records the expected predecessors
for a future approved publishing operation, which must recheck both
authoritative refs before publishing.

#### Reconcile an uncertain first beta push

Record the intended beta catalog commit and both expected channel heads in the
approved handoff, together with the catalog and release receipt pins. If a push
fails or disconnects, read both refs from the same authoritative repository
before deciding whether to retry.

```sh
git ls-remote --refs "<catalog-git-url>" refs/heads/beta refs/heads/stable
```

A successful query with no row for a requested ref shows that ref is absent.
If the read fails, repeat the read before classifying the write.

| Observed refs | Next step |
|---|---|
| Beta points to the exact intended commit and stable is at its expected head. | Read the committed catalog in a fresh full clone. Verify it with the original pins and archived bundle. Record the completed write when the planner returns `unchanged` with the bundle verified. |
| Both heads match their pre-write values. | Check the reported rejection or transport error. Recheck the original approval and inputs, then replan against these heads. An approved retry when beta is absent uses `--force-with-lease=refs/heads/beta:` to require that it is still absent. |
| Either head differs from those cases. | Reconcile the live heads with the handoff. A different beta commit falls outside this first-write approval, even when the catalog tree and payload match. Obtain fresh approval of the exact live state before writing again. |

The planner's `unchanged` status compares candidate identity with channel
history. The exact beta commit is a separate check for the handoff and future
stable promotion. [Git push status](https://git-scm.com/docs/git-push#_output)

### Install, update and roll back in a disposable profile

#### Claude Code candidate

In a disposable project, add the selected Git catalog
with `claude plugin marketplace add <git-url>#beta --scope local`, then run
`claude plugin install project-wiki@pws-beta --scope local`. After the reviewed
snapshot advances, run `claude plugin marketplace update pws-beta` followed by
`claude plugin update project-wiki@pws-beta --scope local`. Read the selected
version and install path with `claude plugin list --json`. For a local
candidate, use its catalog directory in place of the Git URL with ref.

#### Codex candidate

In a disposable Codex profile, run
`codex plugin marketplace add <git-url> --ref beta` and
`codex plugin add project-wiki@pws-beta`. Use
`codex plugin marketplace upgrade pws-beta` after the reviewed snapshot advances.
Check `codex plugin list --json --marketplace pws-beta` and verify the selected
cache with the receipt. To test a local-path catalog, omit `--ref` and explicitly
reinstall after changing the local snapshot.

#### DSH and standalone candidate

Select the candidate's
`bundle/package/skills/project-wiki` and its bundled Python CLI. For DSH,
close the project's sessions before switching. Verify the new folder against
its authenticated receipt in staging outside the discovery directories. Move
any existing `.agents/skills/project-wiki` to a backup outside those directories
before copying the staged folder to that vacant project path. Check the copy
with `pws-sync --check --target-kind standalone-skill` against the same bundle
and receipt pin. Start a fresh session from the project when the check returns
exit 0 and `same`. If the check fails, move the copy aside and restore the backup
if there is one. For rollback, select the previous verified folder and repeat
the same procedure with its own receipt.
From the synthetic project root, the example CLI command is
`python -B .agents/skills/project-wiki/scripts/wiki.py find "client failures" --json --root .`.
Check for a higher-priority project-local `.dsh/skills/project-wiki` if DSH shows
unexpected content.
A published GitHub release provides an optional notification through
**Watch → Custom → Releases**.

Record exact version, receipt and selected cache after every operation.
Claude Code uses the resolved version to decide whether to replace a
Git marketplace cache entry. A catalog can point to new bytes while an
unchanged version keeps the old installed copy. Advance the version for
each released successor and verify the result against its receipt.
[Claude Code version resolution](https://code.claude.com/docs/en/plugins/loading#versions-and-updates)

Use ref `stable` and selector `pws-stable` when testing the stable catalog.
For rollback in a test catalog, make a new synthetic catalog commit containing
the previous pinned snapshot and repeat the native operation and verification.
Restore the complete snapshot, including removal of paths added later.
If a same-version development rehearsal still selects the old Claude cache,
reinstall in the disposable profile and verify the selected receipt again.
An offline rollback uses that pinned snapshot directly. Published channel
versions advance monotonically. A future recovery release can carry the previous
verified Skill payload under a new unique version. Only one channel should
be active in a profile while switching is unverified.

候选包从选定源码提交生成，两种入口使用同一份 Skill/CLI。选 beta 或 stable
候选市场，在临时配置中安装。更新、回退后用宿主清单和 `pws-sync --check`
核对实际选中的包，再用新会话确认使用。只有在未发刷新或更新命令的情况下观察到
相应版本才记为自动更新。用户需要的实际支持范围以本页证据矩阵为准。

### Other ways to install

The [front page](../../README.md#install) has the shortest way. Use one channel per profile.

**Claude Code before 2.1.292** takes two commands:

```sh
claude plugin marketplace add https://github.com/sairaisaika/projectWikiSkill.git#stable
claude plugin install project-wiki@pws-stable
```

**One project only**, without a plugin: copy the whole `project-wiki/` directory, with its references and scripts,
to `.claude/skills/project-wiki/` and invoke `/project-wiki` in
[Claude Code](https://code.claude.com/docs/en/skills), or to `.agents/skills/project-wiki/` and invoke
`$project-wiki` in [Codex](https://developers.openai.com/codex/skills). Another host needs its own documented path.

**The development version** follows `main` and is not a release:

```sh
claude plugin marketplace add sairaisaika/projectWikiSkill
claude plugin install project-wiki@project-wiki
```

A plugin is invoked with `/project-wiki:project-wiki`. It holds one Skill and no hooks; the
[optional ones](../../project-wiki/references/collaboration-workflow.md#optional-lifecycle-delivery) are set up
separately. If two marketplaces supply the name, `claude plugin list` shows which one is in use.

#### 其他安装方式

2.1.292 之前的 Claude Code 用上面的两条命令。只装进一个项目时，把整个 `project-wiki/` 目录复制到
`.claude/skills/project-wiki/`（Claude Code 用 `/project-wiki` 调用）或 `.agents/skills/project-wiki/`
（Codex 用 `$project-wiki` 调用）。开发版跟随 `main`，不是发行版。插件用 `/project-wiki:project-wiki` 调用，
只有一个 Skill，不带 hook。

### Receive updates by host

| Host | How to get updates |
| --- | --- |
| Claude Code | In `/plugin`, open **Marketplaces**, select the Git catalog you intend to follow, and enable auto-update. An interactive session checks in the background after your first message. Once Claude Code reports an update or the [installed record](#verify-the-selected-package) shows the expected new version, use `/reload-plugins` or start a fresh session to load it. Turn off auto-update before holding a prior snapshot. |
| Codex | Use the [explicit native marketplace upgrade](#codex-candidate) when the selected catalog advances. Open a fresh session and verify the selected Skill. |
| DSH or standalone | On GitHub select **Watch → Custom → Releases** for published release notices. Use the [standalone switch procedure](#dsh-and-standalone-candidate) with the new package and its trusted receipt. |

Use the catalog for your chosen channel once it is published. A release
notice tells you a release is available. [Verify the selected package](#verify-the-selected-package)
for the version your host is using.

After updating the Claude Code plugin, invoke `/project-wiki:project-wiki`
in a fresh session to check that the marketplace Skill loads. If you kept a
standalone copy, `/project-wiki` can still select it. If the session shows the
Skill's base directory, check that it is inside the verified package or
in-place catalog described below.
[Claude Code update settings](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated) ·
[GitHub release notifications](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications#configuring-your-watch-settings-for-an-individual-repository)

#### 按宿主接收更新

Claude Code 在 `/plugin` 的 **Marketplaces** 中打开所选 Git 市场并开启自动更新。
交互式会话发出第一条消息后会在后台检查。收到更新提示，或从
[安装记录](#verify-the-selected-package)确认预期的新版本已安装后，用
`/reload-plugins` 或新会话加载新包。准备保留旧快照时先关闭该市场的自动更新。
Codex 用[原生市场升级命令](#codex-candidate)，然后开新会话确认所选版本。
DSH 或独立 Skill 用户可在 GitHub 的 **Watch → Custom → Releases** 接收正式发行通知，
再按[独立切换流程](#dsh-and-standalone-candidate)用可信回执核验新包。
正式渠道发布后，选择自己要跟随的市场，并[检查实际使用的版本](#verify-the-selected-package)。
如果多个项目共用 Claude beta，在[独立配置和检出目录](#roll-back-a-claude-project-local-beta)回退。

更新 Claude Code 的 PWS 插件后，在新会话调用 `/project-wiki:project-wiki`
确认市场版 Skill 已加载。如果保留了独立 Skill，`/project-wiki` 仍可能选中那份副本。
如果会话显示 Skill 所在目录，核对它是否位于下文已验证的插件包或原地加载的市场目录内。

### Verify the selected package

For Claude Code, `claude plugin list --json` can show installs for more
than one project. For the selected `installPath` and recorded `gitCommitSha`,
match the plugin ID, active scope and, for project or local scope, the
project in `plugins/installed_plugins.json` under the configuration
directory. Use `CLAUDE_CONFIG_DIR` if set, or `~/.claude` by default.
With `CLAUDE_CODE_PLUGIN_CACHE_DIR` set, read `installed_plugins.json`
directly under that directory.
If you cannot identify one matching record with a commit, leave the installed
Git commit unverified.
[Claude Code configuration directory](https://code.claude.com/docs/en/env-vars)

For Codex, `codex plugin list --json --marketplace pws-stable` shows the
marketplace inventory. To find the selected package, use the Skill path
resolved by the active profile, such as the `skills/list` result in a fresh
App Server session, and locate its enclosing plugin package. For standalone,
select the installed Skill folder.

For Claude Code registered from a local PWS catalog, verify
`<catalog>/plugins/project-wiki` as the target. Claude Code can load that
relative plugin in place even when `installPath` reports a cache copy.
Keep the verified catalog directory in place for as long as it is registered.
A cache check can still return `same` after the catalog changes. If the catalog
target returns `invalid_target`, reverify the snapshot and restore the
verified bytes before starting a session.
[Claude Code loading reference](https://code.claude.com/docs/en/plugins/loading#in-place-and-copied-plugins)

From a trusted PWS checkout, compare the selected files to a retained bundle
and a release receipt SHA-256 obtained from your trusted review or publisher.
The catalog receipt pin authenticates the catalog. The release receipt pin
below authenticates the package comparison. Keep both from a trusted review
or publication record. A candidate workflow artifact with a reviewed source
commit retains both the catalog and the bundle.

```sh
python scripts/pws-sync --check --target "<selected-package>" --candidate "<verified-bundle>" --trusted-receipt-sha256 "<release-receipt-sha256>"
```

For a standalone copy, add `--target-kind standalone-skill` and use its Skill
directory as `--target`. Exit 0 with `same` confirms matching files. The
reported `source_commit` and `version` are read from the supplied candidate
receipt.

If the standalone copy contains Python bytecode outside the receipt,
`python_bytecode_present` reports the number of observed cache files and
returns exit 2. Compare a fresh copy of the pinned Skill for a clean
check. The packaged `wiki.py` and `workflow.py` now suppress their own
bytecode writes on direct invocation. Use `python -B` with older
copies to get the same behavior. The verifier leaves existing files
in place.

For a Git-backed marketplace, record the verified catalog's Git commit and
compare it with the installation record when the host exposes that commit.
In an isolated Claude Code 2.1.332 profile, a marketplace refresh followed
by an explicit plugin update kept the older `gitCommitSha` in
`plugins/installed_plugins.json` even though the package files matched.
Reinstalling from the verified catalog aligned the installation record
with that catalog. In a fresh session, ask a Wiki question to check behavior.
Where the host exposes a loaded Skill path, confirm it matches the verified
copy.

### Roll back from a verified local snapshot

Keep the previous complete catalog and bundle with their trusted receipt
pins before updating. Verify the previous catalog first. Close open sessions.
In the disposable profile, replace the rolling marketplace with the verified
local snapshot. The rolling channel stays on its current version.

```sh
python scripts/release_channels.py verify --catalog "<previous-catalog>" --receipt-sha256 "<previous-catalog-receipt-sha256>"
```

Run the commands for your host and marketplace. The Claude Code commands
below replace a market registered in a disposable profile. The replay
covered the stable-named user-scope example. For a Claude beta already
used by multiple projects, follow the
[isolated project-local rollback](#roll-back-a-claude-project-local-beta) below.

**Claude Code**

```sh
claude plugin uninstall project-wiki@pws-stable --scope user --keep-data
claude plugin marketplace remove pws-stable --scope user
claude plugin marketplace add "<previous-catalog>" --scope user
claude plugin install project-wiki@pws-stable --scope user
```

**Codex**

```sh
codex plugin remove project-wiki@pws-stable
codex plugin marketplace remove pws-stable
codex plugin marketplace add "<previous-catalog>"
codex plugin add project-wiki@pws-stable
```

To roll back DSH or a standalone copy, select your verified previous Skill
with the [standalone switching steps](release-channel-plan.md#dsh-and-standalone-candidate). Use the
previous version's bundle and release receipt pin to verify the final
selection. Check the Wiki route in a fresh session as described above. The
profile will stay on the retained snapshot until you register the rolling
marketplace again.

The Windows local-snapshot replay used the stable-named catalog. It verified
native CLI selection, package bytes and the bundled helper's Wiki result.
Fresh model use has separate evidence.

#### Roll back a Claude project-local beta

Claude Code can share a marketplace under the same name across projects
in one profile. On Windows with Claude Code 2.1.280,
`claude plugin marketplace remove pws-beta --scope local` removed the
second project's installation record while its local settings still
showed the plugin as enabled. Replacing that market changed the catalog
visible to both projects. The plugin list then showed 0.2.39 from the
first project in both checkouts, even though the second still had no
matching installation record.
[Claude marketplace management](https://code.claude.com/docs/en/plugins/install#manage-marketplaces)

Leave the shared profile's `pws-beta` registration in place. For the
previous beta, start in a separate checkout. In its shell, set
`CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_PLUGIN_CACHE_DIR` to dedicated
rollback directories. Verify the local snapshot against its pinned
catalog receipt SHA-256, then install from that same local directory:

```sh
claude plugin marketplace add "<verified-local-beta-catalog-directory>" --scope local
claude plugin install project-wiki@pws-beta --scope local
```

[Match the installation record to the rollback project](#verify-the-selected-package).
Verify the snapshot's `plugins/project-wiki` against the old package
receipt, keep the snapshot directory in place, and check a route through
the verified package's CLI. In the Windows replay, the isolated checkout
selected verified 0.2.39 and its CLI returned both owners. The two
checkouts in the original profile retained verified 0.2.40 and their
settings and registry files. The rolling test ref stayed on 0.2.40.
Loading the Skill in a fresh model session has separate acceptance.

回退前用旧目录回执 SHA-256 核验完整市场快照。上面的 stable 示例使用隔离配置和
Claude Code 的 `--scope user`。两个项目共用 Claude beta 时，使用独立检出目录、
`CLAUDE_CONFIG_DIR` 和插件缓存来安装旧快照。Windows 实测，在原配置里以
`--scope local` 移除共享市场会删除另一个项目的安装记录，即使它的启用配置仍在。
核对项目对应的安装记录、旧包回执和包内 CLI 的 Wiki 路由。Claude Code 从本地市场
就地加载时，也核验并保留快照里的 `plugins/project-wiki`。新模型会话的加载另行验收。

## Host coverage for the rehearsed candidate

The isolated rehearsals compared development `0.2.39` with `0.2.40`.
Use the [evidence for the exact composition](https://github.com/sairaisaika/projectWikiSkill/pull/37)
to identify the earlier tested source commit and receipts. The
[Windows local-snapshot replay](https://github.com/sairaisaika/projectWikiSkill/pull/6)
uses the same A and B package bytes.

| Entry | Explicit install, update and return | Observed automatic behavior |
|---|---|---|
| Claude Code CLI | Windows, macOS and Ubuntu verified with a temporary Git catalog. The local-snapshot rollback was verified on Windows and Ubuntu; a fresh Ubuntu model session was observed using the restored Skill in place. | Ubuntu CLI updated in one enabled trial and stayed on the old copy in its disabled control. Other environments remain unverified for that trial. |
| Codex CLI | Windows, macOS and Ubuntu verified with native marketplace commands. The additional local-snapshot rollback above was verified on Windows. | App Server still selected the old copy through the 90-second sample. The explicit upgrade selected the new copy. |
| DSH standalone | Earlier Windows headless trials verified a scripted switch and rollback. Live baseline, A and B tasks also succeeded. | Use the documented manual switch. |

Package identity, fresh agent use and passive refresh have separate evidence.
The default work profiles and public-channel delivery have separate acceptance.

## Acceptance observed on Windows

An isolated local Git remote supplied synthetic versions 0.2.39 and 0.2.40.
Both hosts used their native Git marketplace commands. At each step, the
installed inventory identified the selected version and the bundled Skill
and CLI matched its verified release receipt. The bundled CLI resolved
`docs/wiki/interfaces.md#public-api` from the same synthetic task throughout.
The fixture Wiki files were byte-identical at the end.

| Entry | Catalog and selection | Fresh process and Wiki use | Automatic delivery |
|---|---|---|---|
| Claude Code 2.1.280 | Native A → B → A verified. With beta B removed, stable A was selected and independently verified. | Bundled CLI found the expected page at all three steps. An authenticated agent session was unavailable in the scratch profile. | Startup auto-update unverified. |
| Codex CLI 0.160.0 | Native Git marketplace A → B → A verified. With beta B removed, stable A was selected and independently verified. | Fresh app-server `skills/list` resolved the selected Skill path after each native operation. The bundled CLI found the expected page. Authenticated model invocation is unverified. | Three fresh app-server observations after the B push still selected A. Explicit marketplace upgrade selected B. |
| Standalone Skill/CLI for DSH | A disposable Windows DSH headless profile exercised a staged A → B → A switch at the project-local Skill path. Both candidates were `0.2.39` and had distinct pinned receipts. | A deterministic local provider issued scripted native Skill, shell and read calls. DSH delivered the selected catalog entry and Skill body prefix, the bundled CLI returned the expected owner, and the read returned the Wiki page. A source edit caused the CLI to return `stale_index`, and restoration recovered navigation. Authenticated model selection and spontaneous use remain unverified. | Release notification requires a published release and a subscription. Automatic update through DSH is unverified. |

The Windows DSH check used CLI `0.2.2-rc.1` and a disposable fixture. A was
CI preview `823b732` and B was local integration candidate `36c6517`.
The baseline could read the Wiki with no PWS catalog entry. At each
selection, a fresh session matched the expected catalog description and
Skill body prefix for the receipt-verified package. The structured CLI
result came from the shell call. An initial live probe stopped at
`MISSING_CREDENTIAL` for its selected API route. Each local-provider task
preserved the fixture's file contents with upload disabled. The harness
applied and restored the source edit between tasks.

## Codex lifecycle on Windows, macOS and Ubuntu

The same synthetic Git catalog supplied A (`0.2.39`, source `0ea3953`)
and B (`0.2.40`, test-only source `eea7c10`) to a disposable Codex profile
on each OS. Git's URL rewrite mapped the fixture URL to a local repository.
After Git resolved the B commit, a running app-server and three
fresh app-server starts still selected A. Each observation used
`skills/list` to resolve the namespaced Skill. The observation window
ended at approximately 12 seconds, immediately before the first refresh
request. The fixture archive SHA-256 was
`012645eb0ad6d045979334ccc39419e282975c113f56621952ee1a438242dded`.
Each process used a disposable `CODEX_HOME` and file-only credential storage.
The test profiles contained no `auth.json` at the end of the trials.

| OS | Codex CLI | Explicit selection | Result from the selected Skill path |
|---|---|---|---|
| Windows | 0.160.0 | A → B → A | Receipts matched. Bundled CLI resolved the expected `public-api` owner. |
| macOS | 0.154.0 | A → B → A | Receipts matched. Bundled CLI resolved the expected `public-api` owner. |
| Ubuntu | 0.164.0 | A → B → A | Receipts matched. Bundled CLI resolved the expected `public-api` owner. |

In all three profiles, `codex plugin marketplace upgrade pws-stable`
selected B. In the synthetic publisher repository the test restored and
committed A with `git restore --source=<A-catalog-commit> --staged --worktree -- .`
and checked the resulting tree before running the same native command again.
The matching A tree was `1c17a28cedd98a921c7b33840cfa6ab43539211f`.
The B tree was `7147032612106f0e4a008f5122a27808501804c2`.
Windows recorded catalog commits `001bb22 → 9591fca → b39b9fa`.
macOS and Ubuntu recorded `0df9c48 → 49b4f15 → aabb38e`.
These are synthetic commits. For user rollback, select the verified prior
catalog snapshot or independently verified offline package described above.
All 21 fixture file hashes matched before and after.

The native cache, app-server discovery and direct execution of the bundled
CLI supply partial R4 evidence. Authenticated model use and desktop
background refresh still have separate acceptance. In these profiles the
`plugin list` source path points to the marketplace snapshot. For
verification, use the package containing the Skill path
returned by a fresh app-server. Run the read-only verifier from the
reviewed PWS source and compare the exact source commit in its response.

```sh
python scripts/pws_sync.py --check --target "<package-containing-Skill>" --candidate "<release-receipt.json>" --trusted-receipt-sha256 "<digest>"
```

The tested release receipt pins were
`e030d943495a6f60d618b8cb040623f7990c8631d31df78fbf545a84c526cddc`
for A and
`9e5bb6f17faeb4c787383b8fb461a280c233ad07c6943cfa95e616a10e929069`
for B.
[Codex App Server skill discovery](https://learn.chatgpt.com/docs/app-server)

The same three profiles also installed stable A and beta B simultaneously
as a test. Each cache independently verified its pinned receipt.
In every profile, app-server listed two Skills with the same invocation
name, `project-wiki:project-wiki`, pointing inside the disposable profile.
The count covers those namespaced paths. Use one active PWS channel per
Codex profile. To return to stable when both are active, verify the stable
cache with its receipt, run `codex plugin remove project-wiki@pws-beta`,
then run `codex plugin marketplace remove pws-beta` and verify the stable
Skill from a fresh process. All three tests
rediscovered stable A with its matching receipt and expected owner.
Model selection when both entries are present remains unverified.

The macOS and Ubuntu cases in this section cover Codex. Their other host
combinations have separate acceptance. The CI matrix covers repository
tests and fixture checks on all three operating systems. The default
package omits hooks. Hook trust and use statistics are separate from this
install acceptance.
