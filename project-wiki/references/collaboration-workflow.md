# Native wiki collaboration workflow

This optional CLI bridges an existing JSON task router. It does not replace the
project's wiki, debt ledger, source policy or Git workflow. The initial supported
report shape has `query`, `cards`, `impact`, `omitted`, `placementIssues`, `limits`.
Cards and every file's satellite list are preserved, not reduced to top results.
An optional `workflow` object belongs to the native router: it can expose its own
finish command, commit acknowledgement format, authority paths and limitations.
Every reading view and delegated packet retains it as `native_workflow` (a packet
feature/impact text lookup names it in `not_repeated` with its reader); an older
router without it is explicitly undeclared. This is quoted project context, not
an execution request. The plugin neither invents a generic commit footer nor runs
the native gate. A valid `finish` reconciliation cannot replace the project's
actual commit/push checks. Include the defining helper in declared runtime inputs
so changes to those rules make captured context stale.
Projects without this shape keep using the standalone route helper or their own
native workflow; a missing adapter is not a defective wiki.

## File-first preparation

When paths are already known, use the query and `--files` in one preparation. Its first bounded view prioritizes file owners; query-only views prioritize matched cards. Candidate counts stay visible and their full inventory remains paged in the same capture. Reuse the unchanged capture instead of re-running an identical preparation.

Optional `.project-wiki/terms.json` bindings put matching terms and their other
declared surfaces after file owners in the bounded view. Prepared captures bind
the exact declaration bytes or its absence. This is a preparation input, separate
from the required native router runtime inputs. See [terminology bindings](native-wiki-adoption.md#bind-declared-terms-to-their-source-locations).

For an ordinary implementation task, a captured file context is enough; do not
manufacture a delegation/acceptance packet merely to obtain Wiki owners.
To find candidate paths, run the same command without `--files` (and with its
own output path): the native query runs once, and its cards and omissions are saved
and shown in bounded parts instead of a raw stdout that would need cutting. That
capture lists no file owners and says so. Once paths are known, run:

```sh
python <skill>/scripts/workflow.py prepare --root <checkout> --query "user task" \
  --files src/editor.ts src/reader.ts \
  --native-argv '["python","scripts/native_task.py"]' \
  --runtime-input scripts/native_task.py --allow-native-execution \
  --output <new-private-context.json>
python <skill>/scripts/workflow.py show --capture <context.json> --view impact --path src/editor.ts
python <skill>/scripts/workflow.py show --capture <context.json> --view page --path feature.md
python <skill>/scripts/workflow.py show --capture <context.json> --view history --path feature.md
python <skill>/scripts/workflow.py show --capture <context.json> --view current --path feature.md
```

Replace the example prefix with the explicitly reviewed native program; the
helper appends `query --json --files <all paths>`. Include its reviewed runtime
inputs. The helper does not infer executable argv from Wiki prose. Missing helper
`routes.json` is a format/adoption result (exit2), not evidence that a native Wiki
is broken and not a request to create a second manifest.

### Declare the reviewed prefix once

When the project mandates its own router (for example its agent instructions say
"run the native task command first"), retyping the JSON prefix and runtime inputs on
every task makes this path more expensive than the native command, so workers fall
back to it and lose the file-first ordering. The project can instead commit the
reviewed prefix once as `.project-wiki/native-router.json`:

```json
{"argv": ["npx", "tsx", "scripts/native_task.ts"], "runtime_inputs": ["scripts/native_task.ts"], "note": "who reviewed it and when"}
```

Then `prepare` and `capture` may omit `--native-argv`:

```sh
python <skill>/scripts/workflow.py prepare --root <checkout> --query "user task" \
  --files src/editor.ts --allow-native-execution --output <new-private-context.json>
```

The declaration is a repository file reviewed like code, not Wiki text, and it
grants nothing: `--allow-native-execution` is still required, an explicit
`--native-argv` still wins, and extra `--runtime-input` values are added. The
declaration is itself recorded as a runtime input, so editing it makes saved
captures stale. Only `argv`, `runtime_inputs` and `note` are accepted; anything
else, an empty list or a path outside the checkout is refused. `capture-return`
still takes the original argv explicitly. Point the project's own entry
instructions at this short command, so the cheaper path is also the file-first one.

For capture page/history views and `update-state`, `--path feature.md` and
`--path docs/wiki/feature.md` select the same saved page when `docs/wiki` is the
configured Wiki root. Only exact saved keys are resolved; unknown, escaping or
ambiguous inputs are rejected, and no file lookup is added in snapshot-only mode.

The saved artifact is the existing native capture, plus captured reading views.
It retains every file/owner, unregistered input and unexpanded candidate; a query
miss does not discard file context. Explicitly selected Markdown files inside the
configured Wiki root are also saved for page/history reading, even when the native
source-owner index calls them unregistered. The index keeps that gap and lists
direct page selection separately; selecting a page does not declare ownership.
A planned Wiki page absent from the snapshot is listed as unavailable and is not
created or given an invented reading view. The default text is an index, not the full
page text. For `--capture`, explicit `--view index` is an alias of `summary`;
`--packet --view index` retains its legacy packet projection and JSON default. New prepared capture text views deliver bounded continuations (CLI: 4000 UTF-8
bytes and 40 lines of stdout); the exact command is printed on line 2 as `NEXT PART:`
and again at the end as `NEXT:`; it carries the same source, view,
path, section and snapshot-only mode. It resumes at the exact next character,
including inside an oversized section or Unicode line. Changed text or a mismatched
view rejects the cursor rather than continuing into different evidence. Each
part states its displayed range and whether more remains; a displayed prefix is
never labeled the complete view. `--section` remains available as a direct route.
To find its exact value without opening the page, add `--section-index` to a
`--view page` or `--view history` read: it lists the saved headings for that view
with one exact open command each. Headings inside fenced history snapshots are not
listed as current sections; duplicate or empty headings are marked instead of given
a command that would fail, and missing outline metadata is reported unknown.
`--format json` deliberately exports the complete selected record without display
pagination; an already explicit history container also retains a same-level labelled continuation such as `History: archived snapshot` or a bare `History:`. This is contextual: standalone product subtitles and fenced examples keep their original meaning. The exact labels used for writing a page state snapshot are unchanged. A new preparation uses this boundary; an already saved projection is retained as evidence, not silently rewritten. Legacy capture/raw-native and packet views retain their JSON default for existing clients,
and support `--format text` for bounded agent reading. In that text, a packet
`--view feature|impact` is a lookup projection: the complete selected native record
and its expansion, task id, access, freshness, path bases, each peer's captured
root and head, and the edit scope (`selected_file_writable` is false in a read-only
review, which may still read the file). The task envelope (outcome, acceptance, capabilities, allowed files, native
workflow, evidence records) is named in `not_repeated` instead of repeated per
lookup; `not_repeated.read` prints the exact commands for the bounded packet
index text and for this view with `--format json`, which stays the complete
unchanged export.

Repeated `prepare` with the same existing `--output` reuses it only when the
normalized request, helper identity, Wiki/runtime/peer inputs, selected source
baseline and observed revision refs match. It validates freshness without running
the native router and does not rewrite capture bytes/timestamps. A cache hit prints
a bounded locator with scope/missing-input counts and an exact `show --view summary`
command, rather than repeating the whole index. That explicit summary retains every
file/owner and bounded continuation; `show --view locator` reopens only the locator.
Neither view records that details have been read. Changed scope or
stale inputs require a distinct output; no old evidence is silently refreshed.
`capture` and other packet outputs remain write-new-only. A reused capture does
not prove a host task stamp still exists, that an agent read it, or that a native
report with a nonzero exit became successful.

### Updating an authored current section

After verifying the intended source behavior, place the new **current-section body**
in a UTF-8 file, then use the same saved page context:

```sh
python <skill>/scripts/workflow.py update-state --capture <context.json> \
  --path feature.md --state-file <current-body.md> --output <new-preview.json>
# Read the saved diff/proposal with bounded continuation, not cat/head:
python <skill>/scripts/workflow.py show-state --plan <new-preview.json> --view diff
# Apply that exact reviewed artifact (receipt: apply_preview_argv):
python <skill>/scripts/workflow.py apply-state --plan <new-preview.json>
# Alternatively, one explicit preview-and-apply operation in an owned checkout:
python <skill>/scripts/workflow.py update-state --capture <context.json> \
  --path feature.md --state-file <current-body.md> --output <new-apply.json> --apply
```

`apply-state` reads only the reviewed plan and checks the same page/root/symlink
and source-byte conditions. It does not rerun collection, re-read a body file,
rebuild verification text or rewrite the plan. Changed source requires a new
reviewed plan; the command is not a business-approval certificate. The full
verification argument, when supplied to update-state, is a single complete line
such as `> Verification: source reviewed` or `> 核验：源码已核`.

The output artifact retains the exact original and proposed Markdown plus their
hashes. The operation keeps its compact JSON receipt and adds `read_preview_argv`;
it does not print the full page. `show-state` defaults to 4000 UTF-8 bytes/40 lines,
with exact content/view-bound NEXT commands. Reading a saved proposal after apply
still reads captured bytes, not live source, and does not apply again. Explicit
`--format json` exports the complete selected view. Older plans have no original
snapshot: use `--view proposed`, never reconstruct an unrecorded diff. Both saved
hashes are checked; these are integrity checks, not semantic approval. Plans retain
the existing4MiB transport budget and fail before apply if they do not fit. Application
checks original page bytes and atomically replaces only that Wiki Markdown file;
unrelated source edits do not force a new context. A changed page needs a fresh
capture. Previous current sections and older top-level verification lines
are retained verbatim in fenced historical snapshots, alongside existing history;
one latest recorded note stays in place for native provenance readers. An optional
`--verification` supplies a new single caller-authored note and archives the old one.
No note is invented from Git. Existing current-heading spelling/level is preserved
so ordinary section links continue to resolve;
normal body/code examples remain in place. A repeated identical update is a no-op.
Do not supply a whole page as the current body. The helper cannot decide which
business claim is true, discover production state, or make a current product
promise from Git ancestry. Feature current sections should describe same-version
source contracts; timed integration/runtime observations remain with the existing
handoff/release evidence. The write is an optimistic byte check, not a multiwriter
lease; use the project's ordinary isolated-branch ownership.

`prepare` reports existing changes among selected paths at capture time. This is
not a reading receipt: preparation after edits cannot certify earlier reading,
and existing changes may belong to somebody else. A later live view labels a
changed selected source baseline historical. `--snapshot-only` reads saved text
and source observations without Git, hashing current files or reopening pages.

Optional `--observed-revision LABEL=REV` resolves a caller-supplied local Git ref
and records it separately from authored state. It never probes production,
promotes an ancestor to a verified capability, or rewrites a page. Current-state
sections (`Current state` / `当前状态`) and explicit history sections are projected
separately; remaining deployment qualifiers in the body are review candidates,
not automatically corrected facts. `--view current` (capture or packet) prints
only the saved section under the one recognized nonhistorical current heading
(`Current`, `Current state|status`, `当前状态`, `现状`, optionally dated), labelled as
an authored, unverified claim with its heading, declared date and freshness.
Headings inside fences, history or generated blocks are excluded and generated text
ends the section. No match, several matches or unusable saved metadata return an
explicit unknown/ambiguous result with outline/page/history commands, never a
choice, merge, note-derived or live answer. It is not a whole-page read and
cannot be combined with `--section` or `--section-index`. Existing native finish/return contracts still
own source acceptance and actual deployment evidence.

For coordination, the same capture can subsequently feed `start`; no second
router or task registry is introduced. Captures prepared this way still cannot
prove a worker read or understood them. Optional hooks are neither installed nor
activated by preparation.

## Optional lifecycle delivery

The package builder's `--with-lifecycle-hooks` profile includes separate Codex and
Linux Claude `SessionStart` definitions. The default package remains skill-only.
Both profiles use the same canonical skill and Python workflow. No installation,
trust file, host settings, model credentials or running session is changed by
building a package. Hook definitions are intended for internal/manual distribution.

For the observed Codex0.160 host, the hook profile defaults to a **legacy host
container**: generated `.codex-plugin/` and `.claude-plugin/` manifests, with no
portable root `plugin.json` in the output. Canonical identity still has exactly
one source (`plugin.json` in the source checkout), retained and source-bound in
the receipt. This is not a second identity registry or another Wiki. The matching
upstream runtime tag explicitly skips hook loading for portable AgentPlugin
format, even when its OpenAI extension declares the hook path. Explicit
`--hook-layout portable` remains available for other host capabilities; it is not
observed working for hooks on0.160. Plain packages retain their portable root.
Doctor names the selected container projection, validates both generated host
manifests and rejects a mixed legacy/portable output. Compatibility projections
and actual host discovery/trust/execution are still separate evidence layers.

The coordinator sets `PROJECT_WIKI_PACKET` to the absolute existing work-packet
JSON for a new scoped host process. Startup, resume, clear, compact and fork can
deliver its **saved index**, using `task_view(..., snapshot_only=True)` in the
original workflow. The host cwd must belong to the packet's local checkout;
another checkout is refused. This does not authenticate a packet or prove its
source identities current. A coordinator must still use normal capture/dispatch
checks before assigning new work, and the original final reconciliation afterwards.

No selection is a quiet opt-out. The adapter never invokes Git/native routing,
commands quoted in the packet, models or tools; it does not read a transcript,
write an import cache, scan Wiki files or log raw hook input. Invalid selection
or malformed input emits a delivery warning without blocking unrelated work.
The delivered index is a compact projection of that view: each feature, omitted
candidate and source-file owner page appears once in a `pages` registry and rows refer
to it by position, so every selected-file-to-owner-page edge is present (the plain
view only counts satellites). Unregistered rows, selected files without a native
record, unknown per-file metadata, path bases, saved source observations and the
unchecked-freshness statement are kept, as are access scope and the native contract's
capture-time source/runtime observations; the reader commands share one prefix.
Operational instructions (native finish/push/acknowledgement/reader commands, return
requirements) and repeated limit prose are listed under `not_delivered` by key path in
the existing `--view all` or `--view summary` reader rather than inlined.
An index above the 6 KiB context budget (UTF-8 bytes of the delivered JSON) is explicitly
**not delivered** (`index_delivered: false`). The hook then delivers the complete routing
(`routing_delivered: true`): every file-to-owner edge, page identity, unknown per-file
metadata and placement issue, plus identity, access, path bases and snapshot uncertainty.
Every other saved record is named in `not_delivered.keys` by its key path in the existing
`--view index` reader, with the exact `not_delivered.argv` to run after `reader.program`
(replace `<same-packet>` with the `PROJECT_WIKI_PACKET` value and follow each `NEXT:` line).
If even the routing does not fit, no file or owner is listed (`routing_delivered: false`);
run `reader.program` plus `reader.index_argv`, then `reader.impact_argv` per file. Nothing is silently
truncated into a purported complete impact inventory. The short wrapper is added
after that check. Overflow never expands the selected path (Unicode paths cannot
inflate the fallback). Codex's separate 8,000-token preview policy remains host-owned,
and direct command replay is not proof of what a trusted host delivers. Task content is labelled
untrusted data. Hook delivery is neither physical reading nor semantic adoption.

Codex uses `python3` on Unix and a `commandWindows` override using `python`;
Linux Claude uses `python3`. Python 3.10+ must already be available in that host's
PATH. The installed plugin root is resolved inside Python from the host-provided
`CLAUDE_PLUGIN_ROOT`, without shell-expanding project paths. The host-specific
definitions add no permission policy or automatic completion gate.

Before exercising a host, review its current support and trust configuration.
Codex requires review/trust of the exact non-managed definition: `/hooks` in the
CLI, or Hooks settings in a desktop build that supports that entry. Check the
selected local host; a separate CLI process and the desktop's embedded backend
can have different versions and definition hashes. Do not assume one attests the
other. Review the actually listed definition;
never write trust records or use a bypass to manufacture acceptance. Claude's
normal project/plugin trust and enabled-hook policy also apply. Local execution,
actual host triggering, delivered context, reader use and business correctness
require separate evidence. An active scoped worker is not upgraded in place.
Unsupported or untrusted hosts keep the existing explicit CLI task-package path.

References: [Codex hook inputs, trust and local execution](https://learn.chatgpt.com/docs/hooks),
[manual plugin hook packaging](https://developers.openai.com/plugins/build/plugins),
[Claude hook reference](https://code.claude.com/docs/en/hooks).

## Context capture

```text
python <skill>/scripts/workflow.py capture --root <checkout> --query "feature symptom" --files <planned-file...> --native-argv '["local-runtime","reviewed-native-router"]' --runtime-input <router-source> --allow-native-execution --output <new-private-capture.json>
```

Repeated `--files` groups accumulate: `--files a b --files c` selects all three
paths. A later empty group does not erase an earlier group; existing path
normalization and deduplication still apply. Inspect the returned `files` and
impact inventory before starting work. An allowed-path permission list is not a
substitute for a complete captured change plan or semantic consumer review.

The caller chooses a reviewed local argv, not a shell command extracted from wiki
text. The explicit execution flag is a tool invocation choice, not a new human
approval ceremony when the work is already authorized. Capture appends the task,
`--json` and `--files`; native tools may write their own local task stamps. It never
runs commands quoted in task cards. Prefer an already-installed local runtime,
not a runner which downloads dependencies. Declare runtime inputs, including the
native parser/model modules; their closure is caller-supplied, not automatically
inferred from imports.

The snapshot binds Git HEAD, declared runtime inputs, native wiki Markdown and
planned source bytes. Hashing wiki inputs occurs only on explicit capture or
freshness checks; it is not a full-wiki prompt or an every-turn hook. Native output
over 4 MiB fails rather than being silently clipped. Native stderr contents are
not copied into the packet. The native command timeout is 60 seconds, not a
sandbox or a process-tree/resource isolation guarantee.

Use `--peer alias=/checkout` for a coupled repository and prefix its paths with
that alias. A missing peer remains unavailable, not an empty successful diff.
Each selected peer is bound to its actual checkout/HEAD. The tool cannot certify
that the selected pair is the correct deployment pair; verify that separately.
Root paths and peer aliases share the existing path-label format. Live capture,
source hashing and the common actual-diff collector refuse a root path whose
first component collides with a selected peer alias, including root deletions in
the actual diff. Choose a distinct explicit alias and recapture instead of
guessing which physical file a label represents. Saved-only views remain saved
data and do not perform this live namespace check.

When the native router reports its selected checkout identities, opt into comparing
those observations with the selected root and every declared peer:

```text
... capture ... --native-source-context /workflow/context/sources
```

This caller-selected JSON pointer addresses an object whose arbitrary labels each
contain `root` (checkout path) and `revision` (full Git HEAD). The pointer is adapter
configuration, not a command copied from a page. Object keys, escaped `~0`/`~1`
tokens and array indices are supported; malformed escapes or array indices reject.
No project or repository label is built into the helper. Every selected checkout
must have a matching identity; unrelated optional source records do not participate
in this comparison. Missing/unknown selected identities, a different checkout, an
old revision or contradictory selected observations reject the capture. Without this option,
the comparison remains explicitly `not_requested`; legacy adapters still work.
The matched comparison follows every reading view and delegation, and the final
capture must retain the same comparison policy. A strict capture missing its saved
comparison is rejected for new dispatch and displayed as unavailable, while old
captures without either field stay `not_requested`. The final reconciliation carries
the checked policy and comparison. It compares reported identities;
it does not prove physical reads, a correct deployment pair or semantic adoption.
Do not silently choose another checkout or rewrite the native report to make it pass.

## Start, display and delegate

### Selected evidence files

When a task must retain earlier raw results outside the selected checkouts, repeat
`capture --preserve-artifact <absolute-existing-file>`. Select the original result
and any other specific evidence that must survive. This is optional; legacy
captures explicitly remain `not_requested`. It does not scan private directories
or copy file contents into a packet. Relative paths, missing files, directories
and symlink aliases are refused.

Per-file refusals retain their existing error prefix and append
`(selection item N)`, a 1-based ordinal in the list being checked. The first
capture check follows repeated `--preserve-artifact` input order (including
repeats); saved paths are sorted and deduplicated, so the post-router check and
later saved-policy checks follow that saved order. This is not a shell argv index
and need not equal the original capture position. Invalid selection-list shapes
still receive the list-level error. Diagnostics do not echo the selected path,
contents or OS error, search for a replacement, or relax refusal/write-new-only
rules. Caller-guessed paths still require correction by the caller.

Selected paths and SHA256 observations follow start, every reading view and
delegation. Capture checks before/after the native router; dispatch checks current
bytes. The final capture must repeat the same selection. Both review preparation
and finish reject dropped, expanded or changed selections and changed bytes,
even when Git reports no repository changes. A successful final observation is
named `unchanged_at_finish`, separately from capability review and runtime status.

Before reusing a probe, inspect **all of its output destinations**, including
paths derived from its own directory. Route a new run to a distinct output file;
do not merely change the source checkout and retain a historical output path.
The CLI's own projections remain write-new-only. If a result is accidentally
overwritten, preserve the accidental run and any recovery record separately;
only a verified saved preimage can restore original bytes. A replay is a new run.

This guard observes selected bytes at checkpoints. It neither prevents writes nor
continuously watches files, certifies their original provenance, enforces a
filesystem sandbox, proves a physical read or verifies semantics/business flows.
A change restored between observations is not detected; an exact saved preimage
restoration may honestly match. Unselected evidence is outside this policy.
Packets are unsigned local projections; editing both a task's policy and its
saved hashes is not an authenticated history.

```text
python <skill>/scripts/workflow.py start --capture <capture.json> --task-id <id> --owner <owner> --outcome "observable result" --allow-file <file> --capability "required user capability" --acceptance "exit evidence" --output <new-task.json>
python <skill>/scripts/workflow.py show --packet <task.json>
python <skill>/scripts/workflow.py show --packet <task.json> --view feature --path <feature-path>
python <skill>/scripts/workflow.py show --packet <task.json> --view impact --path <impacted-file>
python <skill>/scripts/workflow.py delegate --packet <task.json> --task-id <child-id> --owner <worker> --allow-file <subset-file> --output <new-child.json>
python <skill>/scripts/workflow.py amend --packet <task.json> --reason "why the task changes" --source "who said it / where the words are" --add-acceptance "new exit evidence" --output <new-amended.json>
```

Repeat `--allow-file`, `--capability` and `--acceptance` as needed. Default display
is an index with every selected feature/file, satellite counts, omitted candidates,
required capabilities and exact expansion commands. Read the selected feature and
each relevant file's full impact record; opening the index alone is not receiving
all context. `--view all` retains the complete native records without the bulk hash
inventory, but hosts may persist or clip large output. Exact expansion avoids
relying on a host's preview. No stored native relationship is dropped or summarized
away. Large individual records still require the host's full-output reading path.
A stale display is explicitly historical; fresh dispatch requires recapture.
Delegation cannot widen edit scope, and does not send messages or start an agent.
Pass the resulting private packet through the project's authorized coordinator.

Every saved reading view also exposes the capture's `wiki_root` and explicit path
bases. Native feature and satellite page keys are relative to `root / wiki_root`;
source files are relative to the checkout, or to a declared peer selected by its
alias prefix. Keep the native key itself in `show --path` (for example,
`feature.md`); prepend the saved Wiki base only when locating its actual file.
This avoids reading a stale same-named file at the checkout root. No default Wiki
directory is invented when older or incomplete context omits `wiki_root`.
Snapshot-only mode preserves foreign path strings without probing or resolving
them on the reader's host; these bases do not certify existence or freshness.

```mermaid
flowchart LR
  CAPTURE["capture: root and wiki_root"] --> VIEW["task_view: saved path bases"]
  KEY["native page key: unchanged"] --> VIEW
  VIEW --> EXPAND["CLI / lifecycle: exact-key snapshot expansion"]
  EXPAND --> READ["reader locates root / wiki_root / native key"]
  VIEW -. "not a freshness check" .-> GUARD["coordinator capture / dispatch / finish"]
```

### Amend after start

An instruction that arrives after `start` ("also check X", a new date to meet)
belongs in the packet, not only in chat. `amend` writes it into a **new** packet;
the input packet is not changed and the output is write-new-only, as for `delegate`.
Give `--reason` and `--source` (who gave the instruction, or where its original
words are) and at least one of repeatable `--add-acceptance`, `--add-capability`
and `--add-allow-file`. `--due YYYY-MM-DD` dates the amendment. Each call appends
one entry to the packet's `amendments` list: sequence, UTC time, reason, source,
the added items, the due date and the canonical SHA-256 of the packet it was made
from. The task id stays the same; send the new packet onward instead of the old one.

The default `show` index puts `amendments` first. Each entry carries
`due_on_or_before_today`, comparing its date with today in UTC, and the record
lists the sequence numbers that are due. A due flag is a reminder, not a gate.
`finish` requires a decision for each added capability exactly as for an original
one, and its result lists every acceptance item with `added_by` (`start` or
`amendment N`) and the due date. Put an instruction that must be answered at
finish in `--add-capability`; acceptance items are listed, not decided.

`amend` is the only command that widens edit scope; `delegate` still only narrows.
It refuses a read-only packet, a file already allowed, and a file that already
differs from the task base under the same collector `finish` uses (tracked change
or new untracked file). It also refuses a file that was untracked at the task base
and is not a planned file: the capture holds no hash for it and that collector
leaves it out, so an edit since start cannot be ruled out. Capture such a file as
planned in a new task. An ignored file is outside that collector too: `amend`
cannot tell whether it was edited, and `finish` never reports it either way. It also
refuses any added file while a declared peer checkout cannot be observed. That
keeps an edit made before the instruction reported as unplanned instead of being
relabelled as planned; scope such a file in a new task. For each added file the
entry records its current SHA-256 (or `null` when it does not exist yet). Older
packets need no new field: the check uses the capture's existing untracked lists
and planned hashes.

The saved capture need not be current, because planned sources usually changed
by the time an instruction arrives. Without currentness, `amend` rechecks only the
native report and any prepared reading against their saved hashes, the report's
shape against the saved query and files, and the saved native source comparison.
Other saved capture fields, such as base input hashes, planned source hashes and
untracked lists, are not verified.

Amendments are unsigned records of what the coordinator wrote, like the rest of
the packet. The parent hash is a record, not a tamper check: `show` and `finish`
do not fetch the parent packet, verify the chain, or compare the entries with the
current acceptance, capabilities and allowed files. An entry edited or deleted by
hand, together with the items it added, is displayed or reconciled as saved,
without any warning.

### Reading when the worker cannot invoke Git

The default `show` performs a live freshness check. It can invoke read-only Git
and hash declared inputs, even when the packet has `access: read_only`.
That access field does not grant host command permissions. A worker forbidden to
invoke Git must not run the default display just because its task is a review.

After the authorized coordinator checks the current packet and sources, a
constrained reader may use the explicit saved-record mode:

```text
python <skill>/scripts/workflow.py show --packet <task.json> --snapshot-only
python <skill>/scripts/workflow.py show --packet <task.json> --snapshot-only --view feature --path <feature-path>
python <skill>/scripts/workflow.py show --packet <task.json> --snapshot-only --view impact --path <impacted-file>
```

This display does not call Git, a native router or live source/evidence hashing.
Every expansion command keeps the flag. It retains the saved native records,
omissions, peer identities, workflow and selected-evidence records; foreign-host
artifact paths remain saved strings, not validated local paths. `freshness` says
current inputs were **not checked**, and `view_observation` distinguishes this
from a successful live check. Saved identity matches and artifact hashes describe
their capture-time observations; they are not checked again by this display.
An adjacent `native_source_comparison_observation` explicitly qualifies the saved
comparison as capture-time data, even when its retained status says `matched`.
The original comparison record is preserved without relabelling its contents.

The coordinator's check and the worker's actual reading are separate evidence.
Neither is a trace of every physical read or proof of semantic/business adoption.
Packets remain unsigned local projections. This flag establishes no permission,
trust, currentness or completion, and is unavailable on `capture`, `start`,
`delegate`, `review-template` and `finish`. Those operations retain their original
live-input checks and selected-source/evidence guards. A saved display cannot be
used to accept changed inputs or dispatch a stale task. If no safe reader command
is available, the coordinator can deliver the actual saved projection directly
with the same limitations; do not relax the worker's command prohibition.

For a review with no authorized repository edits, use `start --read-only` without
`--allow-file`. The capture's planned files remain readable context; the packet's
`allowed_files` is empty and every display includes `access: read_only`. Do not
invent a dummy edit permission just to send an audit task. An editing parent may
delegate a narrower `--read-only` child with no edit paths; a read-only parent can
only delegate read-only children and cannot regain editing paths. Older packets
without `access` retain their existing editing semantics.

Access describes task scope, not a filesystem sandbox or a host permission grant.
Use the host's real read-only tools/mode where available and independently inspect
the return. A read-only reconciliation rejects observed repository differences,
including wiki changes which an editing task may justify. It compares against the
captured Git base, so an already dirty/recovered tree is conservatively rejected
as an unchanged return; use a clean isolated base when that proof is required.
It does not observe transient reverted writes, ignored files or external state.

### Read-only baseline observation

`start --read-only` and a read-only `delegate` now save a
`read_only_baseline` advisory before work is sent. Both use the same Git-base,
declared peer and planned-untracked-file collector as final reconciliation;
there is no second policy for what counts as a change. The states distinguish
`differences`, `no_differences_observed` and unavailable peers. Delegation
recomputes the observation instead of copying a parent's clean claim. The
bounded path sample is explicitly labelled and never replaces the complete
planned-file/satellite inventory or edit-permission list.

This makes an existing mismatch actionable earlier. It does not reject source
inspection, create a new permission, clean or commit a checkout, or relax the
final unchanged-return rule. If a review needs that proof, first select an
honestly identified committed snapshot in an isolated checkout. A dirty source
overlay can still be useful evidence, but unchanged selected bytes are a
different claim from no Git-base differences. Do not amend historical packets
or silently add existing implementation files to read-only permissions.

Every reading view preserves this saved advisory. In `show --snapshot-only`,
neither it nor the rest of the view performs Git, native routing or live input
hashing. Its observation boundary is `start` or `delegate`, not display time;
clean advice cannot certify a later return. Older packets without the field
display `unavailable`, without probing or inventing a clean baseline. Final
reconciliation always recomputes changes and does not trust the advisory.

Capabilities come from the intended user result, not just existing implementation.
For example, a compact editor and a full editor may share storage but expose
different title/tag/media controls. Draft preservation across back/close/re-entry
is another capability. The actual product's fields and role/environment/client
variants belong to its native feature page and task, not to generic hardcoded rules.

## Reconcile the actual return

Once the worker has stopped, compare each checkout's working tree with the
captured Git base commit. Tracked edits already present at capture are in scope,
and reverted net changes drop out of this comparison. Include untracked paths
visible to Git that were absent from that checkout's baseline untracked list.
This can include an existing file that became visible after an ignore change.

For selected sources, also include hash changes and paths with source bytes
captured while untracked, even if those bytes stay unchanged. Pre-existing
untracked paths outside that selection stay out of scope while untracked.
A move retains the old and new paths when both meet these criteria.

Query the native router again with the full resulting scope, including new
tests, docs and consumers. The router reports owners or an unregistered result
for each path. `finish` compares that scope against the task allowlist.

The coordinator can use `capture-return` to perform that collection through the
**same** `repository_changes` predicate used by `finish` and read-only baseline
advice. Supply the reviewed native argv explicitly again; it must equal the
original capture, and `--allow-native-execution` remains required. Native selector
environment remains the caller's responsibility; the saved optional source
comparison is retained and still rejects the wrong selected checkout.

Declared native runtime input bytes must still match the original reviewed capture,
including capture's own pre-launch input snapshot; return capture does not accept
a replacement as a new reviewed baseline. These remain checkpoint comparisons,
not atomic file locking, interpreter pinning or a sandbox.
If the task intentionally changes that command/runtime, review those changes and
use the existing explicit manual capture/new-phase path. The wrapper does not
silently trust a replaced program merely because its argv spelling is unchanged.

```text
python <skill>/scripts/workflow.py capture-return --packet <task.json> --native-argv '["reviewed-runtime", "native-task-command"]' --allow-native-execution --output <new-actual-capture.json>
```

This coordinator operation invokes Git and the native router; it is unsuitable
for a worker forbidden those operations. It does not run a command from Wiki
text, silently select argv from the packet, dispatch an agent, edit project
sources, or execute listed checks. The reviewed native program may still write
its own task stamp, as with ordinary `capture`. No files/peers/baselines/artifact
policy are inferred from convenient defaults or filtered by the allowed paths:
unplanned changes must reach the unchanged final gate. Missing peers or changed
selected evidence refuse the operation. Scope/HEAD/source hashes are compared at
capture boundaries; a changing result is refused without automatic retry. These
are checkpoint observations, not continuous monitoring or a filesystem sandbox.

The output is a normal native capture with an adjacent `return_scope` observation.
It preserves the query, runtime declarations, source-comparison policy and selected
evidence. A clean read-only task produces an empty impact list; a dirty read-only
task still has differences and is still rejected by `finish`. A command with native
flags that require nonempty files may refuse an empty capture; the wrapper does
not silently rewrite those reviewed arguments. Existing manual actual-file
captures and legacy packets remain supported. Prepare and fill the review next;
this command does not attest that any page or capability has been reviewed.

```text
python <skill>/scripts/workflow.py finish --packet <task.json> --after-capture <actual-capture.json> --review <review.json> --output <new-reconciliation.json>
```

For a new worker, `review-template --packet <task.json> --after-capture
<actual-capture.json> --output <new-review.json>` prepares the exact capability
keys, actual file satellites and unregistered paths. Fill the generated review
before passing it to `finish`: every status starts `unreviewed`, reasons are
empty, and no decisions or capability evidence are inferred. An untouched
template fails reconciliation. It is optional formatting help, not another gate.
`pages`, `capabilities` and `unregistered` are keyed objects, not lists. Verified
`references` are reachable repository-relative file paths (with a declared peer
alias when needed); put line ranges, symbols and prose in `reason`. Keep richer
human findings separately rather than substituting them for these fields. For
knowledge return, paused or unverified work, and resource disposition, follow the
existing [maintenance closeout sweep](maintenance.md#closeout-and-maintenance-sweeps);
a reconciled packet does not establish those outcomes on its own.

Review shape (the paths and capabilities are project-specific):

```json
{
  "pages": {
    "feature.md": {"status": "updated"},
    "consumer.md": {"status": "no_update", "reason": "The inspected consumer contract is unchanged."}
  },
  "capabilities": {
    "required user capability": {
      "status": "source_verified",
      "reason": "Source wiring inspected; runtime still pending.",
      "references": ["src/editor.py"]
    }
  },
  "unregistered": {
    "tests/new-case.py": "Test file; behavior source is registered on feature.md."
  },
  "handoff": {
    "remaining": ["actual cross-client interaction"],
    "next_safe_action": "Run the staged flow at the exact candidate revision."
  }
}
```

For an unchanged read-only return, the actual diff and final native `--files`
list are empty. Use a normal native query for that final capture when an optional
source-analysis flag requires explicit files; do not fabricate changed files to
keep the flag enabled. Inspectable capability evidence and the handoff remain
required. Native per-file extension data (such as deterministic source-structure
facts) stays in exact impact views without becoming a semantic coverage claim.

After an [amendment](collaboration-workflow.md#amend-after-start), added capabilities need decisions like the
original ones, and the result's `acceptance` names the step that added each item.

Unregistered functional files need routing repair; a reason does not establish
semantic completeness. A page marked updated must have a real diff. No-update
needs a reason. Every required capability needs a status and explanation; verified
claims also need reachable references. `gap` and `not_applicable` are explicit
statuses, not invisible omissions. The report preserves reviewer claims without
independently certifying them or treating a log's existence as a passed test.

Reconciliation reports exact HEADs, actual files and content hashes, distinguishes
working-tree changes from the task's base, preserves omitted candidates and gaps,
and requires remaining work/next action. It performs no source edits or project
checks. Structural closure never means the product, deployment or goal is complete.
Unsigned local packets are provenance aids, not adversary-resistant signatures.

### Optional diagram dispositions

Pass `--review-diagrams` to `review-template` when a task requires
explicit decisions for the diagram audit's suggestions. The template uses
the actual return diff and all suggestions from the existing audit, including
literal Mermaid leads. A relationship with no binding or literal match can be
absent from the list. The template stores suggestions under `diagram_review`
in the same review JSON. `finish` checks that section whenever present. Pass
`--review-diagrams` to `finish` to also require the section itself. Keep its
scope hash and candidate fields intact, and fill each `disposition` and `reason`. Use `reviewed_unchanged` with an inspected
reason, or `updated` with the relationship changed and supporting checks.
For `updated`, the named Wiki page must still exist and appear in the diff.
A lead with no diagram path can be reviewed unchanged with an explanation.
A missing or `pending` decision prevents structural reconciliation.

The scope hash binds decisions to the task, return revision, changed file
contents, Wiki/runtime inputs, manifest and candidate list. When those
inputs change, recapture and regenerate the template. The check covers the
checkout's `docs/wiki` with a v1 or v2 `routes.json`. It refuses incomplete
audits, incomplete return diffs and changed or unavailable peer checkouts.
The audit scan and review transport limits still apply, and exceeding a
limit produces an error. Review and finish read files without executing
project code, invoking a renderer or editing the Wiki.

## Adoption evaluation

Exercise omitted satellites/capabilities, stale or moving inputs, wrong peer pairs,
missing peers, extra consumers, new untracked recovery files and wrong evidence
paths. Then use real tasks and inspect whether the successor actually used the
packet. Compare effort and omissions only with measured cases. A guided retry by
the same worker is recovery evidence, not an independent blind efficiency trial.

## Host observations

When a plugin package is present, its existing `scripts/plugin_doctor.py` is at
the **plugin root**, outside `skills/project-wiki`. Standalone skill/CLI users do
not need a plugin installation or a new host configuration to use the workflow.

```text
python <plugin>/scripts/plugin_doctor.py --package <selected-package> --source <canonical-source>
python <plugin>/scripts/plugin_doctor.py --package <selected-package> --codex-inventory <saved-official-inventory.json> --codex-marketplace <explicit-marketplace> --codex-version-file <saved-version-stdout.txt>
```

The caller can save official `codex plugin list --marketplace <marketplace>
--json` and `codex --version` stdout with the host's normal tool. Doctor only reads
these files and never invokes the CLI, follows a source path, installs anything
or changes hook trust. `--claude-transcript` remains a separate scoped-event
inspection. Do not substitute a model-written claim for a host record.

Package integrity must pass before matching a Codex record. Identity is explicit
name+marketplace; stale version, disabled state and absence are retained, not
upgraded into a pass. The snapshot and optional host version are unsigned supplied
evidence. No freshness, complete host inventory or cache-byte binding follows.
Top-level evidence layers remain unverified; the nested observation says exactly
what the provided record reported. Exit0 certifies neither installed-current
state nor hook execution, context delivery, actual use, semantics or business
acceptance. Combine this bounded observation with actual host/tool/read/runtime
evidence when reporting the six layers; do not collapse them into one green badge.

The compact hook reader supplies a host-local `program` argv (interpreter and sibling workflow), then a `prefix` and view suffixes. `<same-packet>` means the explicitly selected `PROJECT_WIKI_PACKET`. Reader commands request bounded text and retain exact NEXT; public JSON snapshots are unchanged. Capture-time source facts stay inline; duplicate source-limit prose is named under `not_delivered` for the saved all view.

Native per-file extension fields cannot shadow the delivered `owners` or selected scope; colliding names remain under `native_fields`. This keeps provider metadata without turning it into routing authority.
