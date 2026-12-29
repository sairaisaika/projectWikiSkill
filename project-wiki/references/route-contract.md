# Structured engineering routes (schema 2)

Use `docs/wiki/routes.json` as the curated manifest. Use a small engineering entry
to explain query vocabulary; keep large explanations feature-local. Source declarations
and explanations have different jobs: a file list alone is not an engineering wiki.

When a technical boundary needs diagnostics, link its existing owner to the
[evidence-to-contract path](engineering-depth.md#debug-from-evidence-to-a-technical-contract).
Use native schema/tests and safe observations; no new route fields or logging
schema are required. Logs do not replace the contract.

## Record shape

```json
{
  "schema_version": 2,
  "project": "Example",
  "quality": {"min_structural_score": 85, "max_query_words": 450},
  "routes": [{
    "id": "public-api",
    "title": "Public request failures",
    "kind": "interface",
    "aliases": ["HTTP errors", "client failures"],
    "sources": [
      {"id": "port", "role": "declaration", "path": "src/ports.py", "symbol": "ArticleSource", "reason": "Public dependency shape"},
      {"id": "service", "role": "implementation", "path": "src/service.py", "symbol": "load_articles", "reason": "Maps dependency results"},
      {"id": "client", "role": "consumer", "path": "src/client.py", "symbol": "read_articles", "reason": "Consumes service failure"}
    ],
    "docs": ["docs/wiki/interfaces.md#public-api"],
    "interface": {
      "inputs": ["Article query"], "outputs": ["Result with articles"],
      "errors": ["Unavailable differs from empty"],
      "failure_modes": {"returned": ["Unavailable result"], "thrown": ["Dependency exceptions propagate"], "unsupported": ["No capability negotiation"]},
      "compatibility": "Keep existing data/null consumers working."
    },
    "rules": [{"id": "failure-not-empty", "statement": "Do not turn unavailable into zero articles.", "source_ids": ["service"], "tests": ["tests/test_service.py"]}],
    "impact": ["Client errors and empty-state copy must stay aligned."],
    "tests": ["tests/test_service.py"],
    "checks": [{"command": "python -m unittest discover -s tests", "scope": "Offline service mapping; not a live-provider check."}],
    "boundary": "Mocked transport does not verify real-provider behavior.",
    "unknowns": ["Live-provider failure behavior has not been observed."],
    "evidence": {"implementation": "implemented", "observations": [
      {"level": "source", "reference": "src/service.py", "claim": "Mapping implementation exists.", "revision": "reviewed revision", "observed_at": "2026-10-14"}
    ]},
    "reviewed_at": "2026-10-14"
  }]
}
```

This is a shape example, not an assertion that these paths exist in your project.
The repository's `evals/fixture-project/` provides a complete navigation fixture.
Adapt records to actual code; do not populate fields with guessed paths.

## Field semantics

- `route_index` (top level, optional): `committed` (the default) or `live`. `committed`
  keeps the generated index below in the repository. `live` keeps only a view of the
  manifest without positions; readers compute positions when asked. See
  [Generated artifacts](route-contract.md#generated-artifacts).
- `aliases`: the words a requester would use for the route. A whole alias in a question
  counts for most; otherwise each shared word counts, and a word that few routes
  name counts for more than one that most routes name. Write a route word in its
  plain form ("build", not "builds"): a question word meets it with or without an
  English ending, but route words are not reduced.
- `kind`: interface, behavior, architecture, or plan. An implemented interface
  should locate its declaration and implementation separately; one source may serve
  both roles through two records. Pure functions do not need invented callers:
  state a justified non-applicability in impact/unknowns and report the scoring limit.
- Source IDs are unique within a route. Roles: declaration, implementation, caller,
  consumer, contract. `reason` explains why the editor should open that position.
  Optional `visibility` (public/internal) and nonempty `edit_for` string arrays
  identify declared edit seams; they do not prove sufficient impact coverage or
  increase the baseline score. See [change navigation](change-navigation.md).
- Choose exactly one `symbol` or `needle`. Python symbols use class/function
  qualification (`Repository.load`). Other languages use an exact declaration-line
  substring with one match. Duplicate needles fail; do not silently use the first.
- Or name the whole file: `"whole_file": true` and neither `symbol` nor `needle`
  (a `symbol` or `needle` key next to it fails, even when empty or null, and so does
  any value other than literal `true`). Use it when the file is the unit the text is
  about: a schema, a script, a configuration. A source with no selector and no flag
  still fails, so a forgotten selector cannot widen a source. The file must be readable
  UTF-8 inside the root; a Python file need not parse. It has no line: JSON gives
  `"line": null` with `"whole_file": true`, and text prints `path (whole file)`. It
  says which file a route covers, not which declaration in it does what the page says.
  A reuse rule and a diagram call edge still need a named declaration, schema 1 refuses
  it, and `locate` writes only `symbol` or `needle`. Helpers older than this one reject
  a manifest that uses it.
- Source/test/doc/evidence paths are repository-relative and root-confined.
  Symlink escapes, absolute paths and `..` escapes are rejected. Shared multi-repo
  wikis link remote responsibility pages rather than escaping the source root.
- `docs` are Markdown paths with optional real headings/explicit HTML anchors.
  `rules` reference source IDs and optional test files, not just prose with no anchor.
  A rule row is the schema's invariant: `statement` is the rule, `source_ids` with
  role implementation enforce it and role consumer depend on it, `tests`/`checks`
  verify it, and the `docs` anchor declares it. Rule IDs are unique within a route,
  not site-wide, and there is no per-rule status, ledger citation or generated
  reverse projection; see [route by rule](change-navigation.md#route-by-rule-not-only-by-file)
  before using rules to key a gate.
- `interface` records inputs, outputs, errors and compatibility as understood by a
  caller. Lack of a supported cancellation or global budget port belongs in unknowns,
  not in a fabricated declaration.
- Interface routes also require `failure_modes.returned`, `thrown`, and `unsupported`
  as nonempty string arrays. State not applicable or not yet verified explicitly,
  rather than silently assuming exceptions are caught or optional methods exist.
- `checks` describe commands and their evidentiary scope. The helper never runs them.
  An existing test path does not prove its assertions cover the documented rule.
- Evidence has two axes: implementation (planned/implemented/mixed/unknown) and
  observations (source/offline-tested/installed/live-verified). They are not one
  progress percentage. Evidence references must exist; the helper does not certify
  their claims. Revision/date bind a review but do not turn it into runtime proof.
- Plans may have no sources and no completed observations; they must remain planned.
  Keep a plan's proposed interfaces apart from existing implementation records.
- A `kind: plan` route additionally requires a `plan` object with string arrays:
  `outcomes`, `dependencies`, `interfaces`, `deliverables`, `exit_evidence`, `unknowns`.
  Dependencies and unknowns may be explicitly empty; the other four must be nonempty.
  Audit reports 6/6 **field coverage**, not that a reviewer approved the plan's content.
- `unknowns: []` explicitly states none identified during this review. It does not
  prove none exist. `reviewed_at` records human/agent review, not CI generation time.
- Optional `diagrams`: objects with path (Markdown anchor), kind, question and scope.
  Choose architecture, flow, sequence, data-model, deployment or state-machine only
  when it clarifies the task. Do not demand six diagrams for every feature.
- Optional `engineering` profiles and diagram `source_ids` are specified in
  [engineering depth](engineering-depth.md). They add checkable lifecycle, data,
  execution and decision detail without making hardware constraints universal.

Optional route `diagram_requirement` declares `level` (project/section/page), a
boolean `required` and a nonempty `reason`. Required routes must have valid existing
`diagrams` references; explicit exemptions retain their reason. This is an opt-in
presence check, not automatic discovery of new pages or semantic classification.
See [diagram authoring and review](diagram-framework.md#author-at-project-section-and-page-scope).

The optional root `diagram_policy` declares required view kinds and explicit
not_applicable reasons. See the [six-view framework](diagram-framework.md). Coverage
counts only diagrams on structurally valid routes; it is not render or semantic proof.

Optional root `task_maps` declare compound work surfaces and existing route IDs;
their docs/scope are checked and enter snapshots. Use `task` to list them and
`task <id>` to expand all declared surfaces without application source reads.
See [change navigation](change-navigation.md) for schema and scope evaluation.


## Rule statements carried over a changed source

This section applies to a `committed` index. `build` recomputes positions and hashes. It copies each rule `statement` unchanged, so
a rebuilt index can present a rule whose cited code now behaves differently. Without
any opt-in the helper makes that visible at three points:

- While the index is stale, `find`, `context` and `check` list `rules_to_review`:
  each rule whose statement is unchanged while a source file it cites through
  `source_ids` differs from the recorded index.
- `build` returns the same list once, for the rebuild that carries those statements
  over, with a note that rebuilding is not a review.
- A determinable `find` reports `rule_reviews` (`declared`, `opted_in`) and, when some
  rule has no recorded review, one line saying so.

The comparison uses the whole-file hashes of the recorded and live JSON index only. It
reads no Git history and stores nothing, so the list is gone after the rebuild. Know
its limits before relying on it:

- It is coarse. A comment or a line move in a cited file lists every rule that cites
  that file, and a change that keeps the file bytes is not seen.
- Routes, rules and sources are matched by `id`. A renamed route, rule or source id,
  or a rule pointed at a newly added source id, is treated as a reviewed edit and is
  not listed. A rule revised together with its source is not listed either.
- Only `source_ids` are compared. A change to a rule's `tests` files alone lists nothing.
- The same bytes at a new path are not a change.
- A missing or unparseable JSON index gives the plain stale refusal. An unreadable
  route inside it is skipped without hiding the others.
- `build` replaces the JSON index last. If a write fails first, the recorded hashes
  stay and the next `build` reports the list again. A JSON write cut off midway leaves
  an unparseable index and the plain refusal.
- `context --file` names a rule only for the requested files that changed, in line
  with its file fingerprint report. A task request and `find` name every such rule.
- `find` text and `context` show at most ten rules and two paths per rule on bounded
  lines. `check`, `build` and `find --json` carry the full list.
- `rule_reviews` counts rules that cite a source. A proposed rule with no source is
  not counted.

This is a prompt to compare the statement with the source and its tests, not a review
state. The retained state is the opt-in below.

## Comparing against a base tree

A pull request usually commits the changed source together with the rebuilt index, so
plain `check` sees a fresh index and the notice above is already gone. To keep the
signal in CI, give `check` a checkout of the base revision:

```sh
git worktree add --detach ../base BASE_COMMIT
python <skill>/scripts/wiki.py check --root . --base-root ../base
```

The helper reads both trees and compares what each rule and each declared diagram
cites through `source_ids`. The base side is read source by source, so an unrelated
defect in the base Wiki does not hide a change.

| Cited source | Compared by | Reported as |
|---|---|---|
| Python `symbol` | the parsed definition: decorators, docstrings and type comments count, other comments and formatting do not | `symbol` |
| `needle` in a `.py` file | the text of its own line | `line` |
| `needle` in any other file | the whole file, as the review receipts do | `file` |
| `whole_file` source, in any file | the whole file | `file` |
| source that does not resolve in the base tree | treated as changed | `unresolved_in_base` |
| source cited in the base and gone from the route | treated as changed | `removed` |

Line endings are ignored everywhere, so the same commit checked out on two systems
compares clean. A needle line in a `.py` file is also compared without its surrounding
whitespace; a whole file keeps all whitespace inside it, so re-indenting it is a change.
A definition or a needle line moved
elsewhere in its file is not a change, and neither is a comment above a definition. A
source id dropped from a rule is still compared.

`base_comparison` lists `rules_to_review` and `diagrams_to_review`: entries whose own
text is the same in both trees while something they cite changed. With any entry
listed, `check` exits 1. An entry leaves the list when the change also

- revises the rule `statement` in more than whitespace, or
- records a current review receipt for an opted-in rule (see below), or
- for a diagram, edits the Wiki section that holds it, or records a current review
  receipt for an opted-in diagram (see
  [Review receipt on a diagram](route-contract.md#review-receipt-on-a-diagram)).
  A diagram reference with no heading section, such as a whole page, an inline
  anchor or an image file, is compared as the whole target.

The flag is the opt-in. Without it `check` is unchanged. The comparison itself runs no
Git and writes nothing; the caller creates the base checkout. Receipts keep their own
Git verification, so CI must have the receipt's commit: in a shallow clone an
acknowledged rule or diagram is listed again.

These states do not fail `check`, because the change under review cannot cause them:

- `no_base_wiki`: the base tree has no `routes.json`, so there is nothing to compare.
- `base_wiki_invalid`: the base manifest cannot be read. `detail` says why.
- `skipped_routes`: a base route record is malformed. It is named and not compared.

Routes, rules and sources are matched by id and diagrams by path, so a renamed one is
treated as new. A diagram whose target is missing in the base tree is not listed.

Limits. A changed docstring or decorator on a cited definition lists its rules, as
does any statement change that leaves behavior the same. Only cited sources are compared: a constant or helper that a cited function uses is not
seen unless it is cited too, and a rule's `tests` files are not compared. A diagram
with no `source_ids` is not compared. A diagram that did not opt in to review is
acknowledged only by an edit to its section. The comparison says the cited text
changed, not that the statement is now wrong.

## Opt-in section evidence review

Use this only when a stable rule needs a retained evidence-review baseline. A fresh
index says locations were rebuilt; it does not say the authored rule was reviewed.
On an **existing schema 2 rule**, add a `review.section` pointing to one of that
route's existing `docs` anchors. Reuse the rule's `source_ids` and `tests`; do not
create a parallel registry. For the public offline fixture's `failure-not-empty`:

```json
"review": {"section": "docs/wiki/interfaces.md#public-api"}
```

Review that exact section, rule statement, selected source/config and tests yourself.
Commit the opt-in, exact `review.section`, reviewed content and bindings, then
explicitly record its **full Git
commit ID**. For example, from the repository checkout (replace `FULL_COMMIT`):

```sh
python project-wiki/scripts/wiki.py review --root evals/fixture-project public-api failure-not-empty --revision FULL_COMMIT --repository-url https://github.com/sairaisaika/projectWikiSkill
python project-wiki/scripts/wiki.py build --root evals/fixture-project
python project-wiki/scripts/wiki.py find --root evals/fixture-project "client failures"
python project-wiki/scripts/wiki.py check --root evals/fixture-project --reviews
```

`review` writes only a `baseline` receipt under that rule in `routes.json`: the
explicitly reviewed commit, rule/section/evidence SHA256 fingerprints and reviewed
locations. Inspect that receipt diff before committing. It verifies the selected
content and bindings against the supplied commit and rechecks them before writing.
If the manifest or selected evidence changes during review, inspect the new inputs
and run the command again. A reviewer may verify an unchanged rule against changed
evidence or revise it first. Either requires this explicit recording step.
`build` regenerates indexes. Run the bound tests and assess the rule independently.

`find` reports `needs_review` for a selected rule whose prose, statement, evidence
or selection changed, including after rebuilding. `status` exposes outstanding
opted-in rules. Only `check --reviews` adds the review condition to the existing
check; plain `check` keeps its structure/index contract. Rules without `review`
retain their existing behavior and need no Git history. There is no automatic hook,
background collection or adoption/migration requirement.

For opted-in rules, `find`, `status`, and `check --reviews` keep navigation
and evidence review visible independently. In JSON, read `navigation_gate`
for the index or audit state and `section_reviews.rules[].diagnostics` for
the rule-specific reason and next action. When navigation is closed, `find.reason`
and `status.closed_reason` retain the navigation code (`stale_index` or
`invalid_wiki`). Both still report the rule review. With open navigation, an
outstanding review can return `needs_review`. `semantic_validation: unverified`
stays visible after recording a review. Run the bound tests and verify behavior
separately.

| Reported diagnostic | Recovery and verification |
|---|---|
| `stale_index` | Inspect the changed inputs, then run `build` and `check --reviews` with the same root. Read the review result again. |
| `invalid_wiki` | Use `audit` to locate structurally invalid routes. Restore the affected paths or unique selectors before rerunning `check --reviews`. |
| `bound_evidence_changed` | Open the current and historical locators, inspect the diff, and run the bound tests. Record the reviewed revision explicitly, rebuild, and repeat `find` and `check --reviews`. |
| `current_evidence_unavailable` | Restore or correct the declared target, using the remaining current and historical locators to recover it. Verify with `check --reviews`. |
| `review_history_unavailable` | Restore the recorded commit and its evidence objects locally, then rerun `check --reviews`. |
| `review_not_recorded` or `review_receipt_invalid` | Inspect the committed inputs and record the chosen revision explicitly, or restore a verifiable receipt. Rebuild and rerun `check --reviews`. |

For `context --file`, a stale refusal can show `INPUT FINGERPRINT DIFFERS`
for an explicitly requested source file. Both snapshots must supply a
consistent hash of the entire normalized source text, even when their
selectors differ. A missing comparison leaves the source state unknown.
Review the current source and index before using a Wiki rule or rebuilding.

Fingerprint boundaries are deliberately explicit:

- The exact ATX section (including its subsections) ends at the next same/higher
  heading. Standalone anchors inside the section are fingerprinted. Aliases for
  the next heading belong to that heading. Unrelated neighboring prose does not
  invalidate the section. Missing or ambiguous headings/attached anchors fail closed.
- A Python source symbol hashes its text including decorators and body, independent
  of its file/line position. A pure move remains reviewed after the project updates
  the declared source path and rebuilds; no scanner guesses new paths. Dependencies
  outside that body must be selected separately through existing route sources.
- Other languages/config use the existing unique `needle` locator and hash the
  **whole selected file**, conservatively; no universal syntax parser is implied.
  Selected tests also hash their whole file, and so does a `whole_file` source: its
  receipt target has kind `file`, an empty selector and line 1, the same form a test
  file has always been recorded in. Turning a source into or out of a whole file changes
  its target, so the rule needs a new review. Physical CRLF, CR, and LF line endings
  are normalized. Unicode separators inside a physical line remain part of the
  fingerprint. Same line/function counts cannot hide content changes.

Text and JSON `find` expose the current path/line when it resolves and retain
the independently verified historical location when a current target goes
missing. The recorded statement, source bindings and locators must agree with
the rule and tree at the reviewed commit. Optional `--repository-url` supplies GitHub-compatible
`/blob/COMMIT/PATH#L…` links; it is caller-declared, never inferred from a remote or
proof of repository identity/access. Without it, use the recorded Git object with
`git show`. The opt-in path requires Git 2.45+ with `--no-lazy-fetch` support. It disables optional
locks, replace refs and lazy object downloads, and bounds each Git lookup to 15 seconds.
The reviewed commit must remain available locally (including in CI);
missing history, evidence, duplicate targets or damaged receipts remain unresolved,
not fresh. Receipts are review records, not signatures or semantic/runtime proof.

The opt-in pilot runs on isolated copies of the public offline fixture in
`tests/test_section_review.py`; the shipped fixture's normal route behavior remains
unchanged. Projects choose their own small set of rules and PR check invocation.

### Review receipt on a diagram

A declared diagram can record the same kind of receipt. Use it when a cited function
changes and the drawing was compared and still holds, so there is nothing true to
edit in its section. On an existing schema 2 diagram that has `source_ids`, add:

```json
"review": {}
```

Commit the opt-in and the compared content, then record the full commit ID and
rebuild:

```sh
python project-wiki/scripts/wiki.py review --root . ROUTE --diagram "docs/wiki/page.md#anchor" --revision FULL_COMMIT
python project-wiki/scripts/wiki.py build --root .
python project-wiki/scripts/wiki.py check --root . --reviews
```

`review` takes either a rule ID or `--diagram` with the diagram's declared `path`,
never both. The receipt is written under that diagram in `routes.json` and is
verified against Git in the same way as a rule receipt. It fingerprints:

- every closed Mermaid block in the diagram's declared section, or on the whole page
  when the path has no anchor. Prose around the blocks is left out, so a wording fix
  in the section keeps the receipt current while an edited drawing does not;
- each source in the diagram's `source_ids`, with the boundaries listed above.

A diagram has no statement and no tests, so the receipt records neither.
`review` refuses a diagram that has no `source_ids`, has no closed Mermaid block in
its section, did not opt in at the named commit, or declares a `calls` edge that is
currently unresolved.
An opted-in diagram that cannot be fingerprinted, for example one that lost its
`source_ids` or whose block is no longer a closed Mermaid block, is reported as
`needs_review` with `current_evidence_unavailable`; it is never treated as reviewed.
A receipt whose commit is not available locally reports `review_history_unavailable`.

`check --reviews` reports opted-in diagrams under `diagram_reviews.diagrams[]` with
the same `status`, `reasons` and `diagnostics` as rules, and exits 1 while one needs
review. `check --base-root` stops listing a diagram whose receipt is current. Plain
`check` does not read diagram receipts.

`status`, a determinable `find` and `context` show the state without gating on it.
`status` and `find --json` carry `diagram_reviews`; for `find` it holds only the
owning route's diagrams. Text `find` prints `diagram review: PATH STATUS` with the
reason and the next step. `context` prints `DIAGRAM REVIEW REQUIRED: ROUTE / PATH`
and stays `CONTEXT CURRENT`. Unlike a rule receipt, a diagram receipt that needs
review does not close any of them or change their exit code: a drawing is a
projection of the route, and one stale drawing should not stop a reader from
reaching the owner. The exit code of `status` reports whether navigation is open,
so it stays 0 here; `check --reviews` is the gate for receipts.

A receipt says the drawing and its cited sources were as recorded at that commit and
that someone ran the command. It does not read the drawing's meaning.

## Authored Markdown links

When a section moves or a handoff includes exact references, inspect the
destinations in the affected Markdown page. Pass each repository-relative
page explicitly. The diagnostic reports source lines and destination
paths for missing targets and fragments. A page-only destination also
reports a dropped fragment when its exact link text names a section in
the same file.

```sh
python "<skill-dir>/scripts/wiki.py" check --root "<project-root>" --authored-page docs/wiki/engineering-entry.md
```

Repeat `--authored-page` for additional pages. Read `authored_links.issues`
alongside the usual structural result. Link issues keep the existing
`ready` status and exit code. The scan covers single-line inline links
to local `.md` pages in ordinary prose. Reference-style links, external
URLs, and links in code, quoted or indented blocks are outside this
check. Encoded path separators are reported without a destination path.
Open the rendered link to verify navigation when handing it to someone else.

## Existing schema 1 wikis

`audit` reads schema 1 as a **legacy gap analysis** and lists missing precision
fields. It does not silently upgrade, manufacture rule provenance, or award schema-2
readiness. Schema 1 can still be queried using its original sources/docs/checks.
`build`, `check`, and schema-2 quality gates require schema 2, and so does a
`whole_file` source. Migrate a small set of
high-value routes by inspecting their declaration/implementation/consumer and
recording real contracts, rules, checks and evidence. Leave unreviewed routes explicit.

## Generated artifacts

`build` writes only `docs/wiki/route-index.json` and `route-index.md`, never source
or curated routes. Locations use current line numbers and UTF-8/LF-normalized SHA-256;
CRLF/LF changes alone do not cause drift. A changed source file flags all routes
referencing that file: this is a conservative review signal, not semantic diffing.

That is the `committed` index. Because it records line numbers and whole-file hashes,
two branches that each change a cited file both rewrite it, and merging them conflicts
in the index even when the sources merge cleanly. With `"route_index": "live"`:

- `build` writes only `route-index.md`: each route under its own heading, its sources
  named by file and symbol, needle or whole file, never by line, and its sections. It is
  computed from the manifest alone, so a source edit never changes it, and edits to
  different routes change different lines. `build` removes a left-over `route-index.json`.
- `find`, `context`, `query` and `status` compute positions and hashes from the current
  sources on every call and never refuse for an old index. They still refuse for a
  broken route or an unresolved source, and a stale review receipt still closes `find`.
- `check` fails, and writes nothing, while `route-index.md` is missing or differs from the
  manifest, or a `route-index.json` is left beside it; `view_problems` lists which.
- There is no recorded index, so `build` lists no rules carried over (see below). A
  changed cited source is found by `check --base-root` against the target branch, and an
  opted-in rule by its receipt.

The mode is read from the manifest, never inferred from which files exist, so deleting
a committed index does not turn its checks off. Replaying the 47 merges of `main` into a
branch in this repository's history, the view conflicted once, where `routes.json` also
conflicted, and each of the other 45 merges that could be checked equalled the view
built from the merged manifest.

`check` fails for malformed records, broken/ambiguous source positions, missing
docs/anchors/tests/evidence, stale snapshots or a structural score below the configured
floor. No command is inferred or run to repair a failure. Queries tolerate unrelated
broken routes and return selected-route warnings plus their remaining doc pointers.

## Reuse rules

A rule may say that its route's capability has one implementation to reuse:

```json
{"id": "one-editor", "statement": "Every place that lets a user write a note uses NoteEditor.",
 "source_ids": ["editor"], "reuse": true}
```

`reuse` must be `true` when present, and the rule must name exactly one source: the
implementation to reuse or extend, by `symbol` or `needle`, not a `whole_file` source.
`derived_from` (a Markdown path and line,
`page.md:LINE`; the path is not checked against the tree) marks a rule that `adopt`
imported from the project's own page and nobody has reviewed.

`query` lists up to three reuse rules before its usual answer, as
`REUSE path:line Name — statement`, reviewed rules first. They are matched to the
question separately from route ranking, so they cannot change which route a question
resolves to: a rule matches when its statement, its route's title or an alias shares
an ASCII word of three or more letters, or a two-character piece of Han text, with
the question. Pieces are taken inside one unbroken run of Han characters, so
punctuation or Latin letters between two characters break the piece. A piece shared by fewer rules counts for more, and a few common
pieces (统一, 不要, 组件, 页面 and similar) do not count. `context --file` labels the
owning route's reuse rules `REUSE RULE`. `--json` gives the matches as `reuse`.

What was measured: on seven real cases where an agent once wrote a second
implementation, one reviewed reuse rule plus an entry line asking to `query` before
adding turned the re-duplicated cases into reuse in five of six sessions, and in
both sessions that saw the rule as a `REUSE` line. Matching is by shared words, so a
request worded far from the rule finds nothing, and with hundreds of imported rules
the right one was not among the first three; keep reuse rules few and reviewed.

### A notice when a change adds code no route names

With `check --base-root <dir>` the answer carries `unrouted_additions`: the code
files that are in the tree and not in the base tree, and that no route names as a
source or as a test, up to ten by path, with the total. It is a notice: it never
changes `ready` or the exit code. Each listed file is new code no route names. Add
it to the route it belongs to, run `adopt --file PATH` for a skeleton route, or
record it under `left_out` with its reason.

- A code file is one with a source suffix (`.py`, `.ts`, `.tsx`, `.go`, `.rs` and the
  others `adopt` counts as code). Test files, dot-directories and dependency or build
  directories are not listed.
- Only whole files are compared, by path. A function added to a file the base already
  had is not seen, and neither is a file the base already had and no route names:
  `adopt` lists those that no page cites either under `code-covered`.
- A file that only moved is not new. Among readable regular code files that are not
  tests, each base file that is gone accounts for one added file with the same bytes,
  one with its own file name if there is one and otherwise the first by path, whether or
  not a route names that file. An empty file accounts only for one of its name. A file that moved and
  changed is listed, and so is one that moved out of the tests.
- A page that cites the file does not count; a route must name it, although a reader
  may still reach the file through that page. Paths are compared in one spelling, so
  `./src/a.py` in a source names `src/a.py`. Where the file system ignores case, a
  source or test a route names in another case names the listed file, and only when
  the two spellings are one file; a `left_out`
  path is compared as written.
- Both trees are listed by name. File contents are opened only for the move check:
  when a code file is gone, the added and the gone files of equal size are hashed, a
  piece at a time.
- When a directory of either tree cannot be listed, `status` is `incomplete` instead
  of `compared`, `unlisted_directories` counts them, and the note says that files may
  be missing from the list or wrongly on it. The result of the check is still unchanged.

Measured on the last merges of two real projects, with no route at all so that
every added code file counts: of 20 merges of a Python project 16 listed nothing
and the others 1, 6, 8 and 20 files; of 40 merges of a large TypeScript project 27
listed nothing and the most was 5. On those trees, about 5,000 files, the notice took
at most 0.15 s; that is a measurement, not a bound.

### A notice when a change adds something alike

With `check --base-root <dir>` and at least one reuse rule, the answer carries
`reuse_notices`: up to ten declarations (with the total) that were added since the
base tree, whose name resembles the implementation a reuse rule names, and whose
file does not mention that implementation. It is a notice: it never changes `ready`
or the exit code. Without a reuse rule nothing is scanned.

- Compared are exported functions, classes and values in JavaScript and TypeScript
  and top-level functions and classes in Python that do not start with an underscore;
  test files are left out. A name the same file already declared in the base is not new.
  Functions that are not exported, `export { x }` lists and Python assignments are not
  looked at. An export may be indented, as inside a namespace.
- A line that only looks like a declaration is not one. A Python file with a candidate
  is parsed, so text in a string or a docstring does not count; a Python file that does
  not parse gives no notice.
- In a JavaScript or TypeScript file with a candidate, comments, strings and template
  text are blanked first, and code inside `${ }` of a template is kept. Whether a slash
  opens a regular expression cannot be told without parsing, so the file is read twice:
  once taking no slash for one, and once taking a slash for one after an operator, an
  opening bracket, a comma or a word such as `return` when the same line closes it. The
  comparison with the base tree, moves included, is made under each reading on its own,
  and a notice is given when either reading gives it. A reading that ends inside a
  template or a comment reads that file as it is, without blanking.
- So a wrong reading does not hide a declaration that the other reading sees as new. It
  can add a notice that is not due: for a declaration in a comment or a template that
  one reading takes for code, and for a declaration that was already there, or only
  moved, when one reading did not see it in the base tree.
- JSX text is not recognised by either reading, so JSX text that looks like an export is
  reported. A quote or `//` in JSX text hides the rest of its line. A backtick or `/*`
  in it makes what follows be read wrongly until the next backtick or `*/`; when both
  readings are misled alike and can close, that hides a declaration.
- Two names resemble each other when they share at least two words of three or more
  letters and one of those is not a generic word such as panel, list, view or get.
  Words come from camel case, snake case and acronyms. A second declaration with the
  same name in another file always counts, however short the name.
- A file that mentions the original's name anywhere, even in a comment, is taken to
  use it and gets no notice.
- A declaration that only moved is left out. Each base file that stopped declaring the
  name accounts for one file that now declares it: a file with that very content first,
  otherwise the first by path. When the moved file was also edited and a copy was added
  in the same change, the notice can name either of the two.
- Every source file of the current tree that is not a test is read, and its base file
  only when it holds a candidate. When something is left to report, every source file
  of the base tree is read as well, to tell a move from an addition, and the current
  file of each base file that declared the name is read again. Only regular files are
  read: not symbolic links, pipes or devices.

Measured on current trees: in a TypeScript project of 3,334 source files, of 6,286 lines
that look like a declaration two were seen by neither reading, both text inside a
template, and four were seen only by the reading with regular expressions, all four real
exports after a regular expression with a backtick in it; the reading without regular
expressions could not close eight files. In a Python project of about 390 files, parsing
set aside three of about 2,850, all three inside strings.

Measured on the history of one project: of seven commits that really wrote a second
implementation, the notice names the duplicate in two, the two in which the new
name was modelled on the old one; the other five used unrelated names and get no
notice. With one rule per case, 200 other commits adding 331 exported names gave no
notice. With about a thousand rules, 200 commits gave 71 notices on 12 commits, not
checked one by one. The two thresholds were chosen after looking at those same seven
commits, so the two-in-seven figure is not from an independent sample. Expect it to
catch copies that keep part of the name and to miss a plural, a single-word name and
a copy under another name; expect siblings such as `createUserSession` beside a
registered `deleteUserSession` to be reported; and expect more noise the more reuse
rules there are. On a tree of 5,000 source files with 1,000 rules the scan took 6 to
14 seconds on a Windows laptop, almost all of it opening files, and 0.2 to 0.8 seconds
on the Linux trees of the project above.

## Routes derived by adopt

`wiki.py adopt` reads an existing wiki and reports a checklist. Each item has an
`id`, a `state` (`done` or `missing`), a one-line `summary`, a `next` step while it
is missing, and for list items a `total` with the first ten `items` (`--detail`
lists all).

| Item | Done when |
|---|---|
| `pages-exist` | The documentation directory holds at least one page |
| `manifest` | `docs/wiki/routes.json` loads |
| `pages-routed` | Every page is named in some route's `docs` |
| `routes-follow-pages` | Every declaration a page binds is a source of the route derived from it; a route whose `boundary` is no longer, word for word, the one adopt wrote for the page it lists first is not compared. Sources adopt derived that their page no longer binds are listed under `no_longer_bound` and do not change the state |
| `citations-bound` | No citation of an existing file is left without a bound declaration; a citation that names only the file counts once a route holds that file, or once a `left_out` entry names it |
| `cited-paths-exist` | No cited path is missing from the working tree |
| `rules` | Every route states at least one rule |
| `single-sources` | Every implementation that the project's own pages call the one to use has a reuse rule |
| `code-covered` | Every code file is named by a page, a route source or a route test, or is recorded under `left_out` |
| `plans` | Every page that holds a stage plan without a plan marker (`T-n` rows, or `Task N` headings with a step to check off, either also inside a list item, quote, footnote or HTML, and headings also written with formatting) is named under `plans`; see [a plan kept in the project's own wiki](page-status.md#a-plan-kept-in-the-projects-own-wiki) |
| `quality-floor` | `quality.min_structural_score` is at the default of 85 |
| `index-current` | The generated index matches the manifest and sources |
| `agent-entry` | `AGENTS.md` or `CLAUDE.md` points at the wiki |

A citation is bound when the page names a file together with a declaration that is
found exactly once in that file. For Python the declaration is an AST symbol; for
other languages it is the one line that declares the name, stored as a `needle`.
When the page writes the binding itself (`path » name` or `path::name`) and no
declaration is recognised, the single line that mentions the name is accepted.
That line can be a use and not a definition: the citation carries `match: mention`,
the derived source says so in its `reason`, and `draft.mention_bindings` counts them.
A citation whose line names only the file, with no name in code spans, is
`whole_file`: it is about the file. A line that names something stays with that
name; when the name is not found there the citation is unbound and never falls back
to the file. `page_counts` counts `whole_file` apart from `bound`.
Unbound citations of a file that no route holds as a source or a test are listed with a reason: `name_not_found`, `name_not_unique`,
`path_not_unique` or `unreadable` (a file named only by path that is not readable
UTF-8). `citations-bound` also lists each `whole_file` citation of a file that no
route holds as a source or a test, with the reason `path_only_not_routed`, unless a
`left_out` entry names the file: such a citation is counted under `left_out.total`
(`left_out.items` lists them) and in the summary, not in the items. A name that is not
found stays listed even when its file is left out. A shortened path resolves when
exactly one file ends with it. An unresolved path with a directory is reported as
missing only when its first directory exists in the project. The others are not
counted as missing: `outside_project_total` gives their number and `--detail` lists
them under `outside_project`. A path whose directory was moved below another one
ends up in that list, so read it when a move of that kind is likely.

A derived route has `kind: behavior`, `evidence.implementation: unknown`, a
`boundary` that says it was derived and not reviewed, the page and its citing
sections as `docs`, the page title, second-level headings and any `Keywords:` or
`关键词：` line as `aliases`, and one `implementation` source for each bound
declaration. After those come `whole_file` sources, one for each file the page
names only by path, binds no declaration in and no `left_out` entry names, each
with a `reason` that says it is the whole file named by path only; `draft.whole_file_sources` counts them. A
route holds at most 150 sources: whole files fill the room the declarations leave,
and `whole_file_omitted` names each page with whole files left out and how many
(with `route` when the page's derived route had no room while being followed).
A page that binds more than 150 declarations is an index and gets no route; its
whole files stay listed under `citations-bound`. It has no `rules` and no `reviewed_at`. A skeleton route for a file no
page mentions has no `docs`; its sources are the file's public top-level
declarations, at most twelve.

`adopt --write` sets `quality.min_structural_score` to 25 in a manifest it creates,
because a derived route scores below the default. That floor is a way to start, not
a passing grade: while it stands, `check` accepts routes with no rule, and the
`quality-floor` item stays open until the project raises it. A schema 1 manifest is
refused with `schema_1_manifest`, and a draft the helper does not accept is named
with `draft_rejected`; in both cases nothing is written. After writing, the whole
manifest is loaded once more; if that fails the file is put back as it was and the
answer is `write_rejected`. A created manifest takes the directory name as
`project`; change it to the project's own name. It adds to an existing manifest only when each
draft meets that manifest's floor, and otherwise prints the drafts for completion
by hand. Limits: a binding shows that a named declaration exists once in the cited
file, not that the text about it is true; a needle is a line, so when the declaring
line is rewritten the source stops resolving instead of being reported as changed;
without `--follow-pages` the manifest is not rewritten when a routed page later
changes, only reported.

`adopt --write --follow-pages` adds, to each route adopt derived, a source for every
declaration its page binds and the route lacks, and a `whole_file` source for every
file its page names only by path while the route as written stays within 150
sources, unless the route
already names that file as a source or a test or a `left_out` entry names it. A route is followed when its
`boundary` is, word for word, the one adopt wrote for the page it lists first in
`docs`, and it has no `reviewed_at`. A boundary with words added, or another first
page, counts as taken over: the route is neither compared nor followed. A route
with a review date is named under `not_followed`. When several routes were derived
from one page, each is compared and followed. Only `sources` grows: existing
sources keep their ids and fields, a new one gets an id the route does not use yet,
and no other field changes. Each followed route must resolve as a whole with the
additions. One that does not is named under `not_followed` with the error, and with
the ids of its sources the page no longer binds, and is left as it was; the other
routes are still written, so exit 0 can mean that only some were followed. The
survey makes the same check: `follow` gives the routes and sources a write adds
when it goes through, and the same `not_followed`. A write can still be refused as
a whole, and then follows nothing: when a new draft route is rejected or scores
below the manifest's floor, or the combined manifest does not load. `--file`
narrows a write to the pages that cite one file. Nothing is removed: a rule, a diagram or a later
edit may depend on a source, and the manifest does not record who wrote which one.
`no_longer_bound` lists the sources adopt derived for a page whose path and selector
the page does not bind any more. That happens when the citation was removed, and
also when the page still cites the declaration but the symbol was renamed, the
declaring line was rewritten, or a declaration is now recognised where only a
mention was. So after a rename the old source stays, the route does not resolve,
and following it waits until someone removes that source. With `--file`, only
routes of the pages that cite the file are considered. `--follow-pages` needs
`--write` and cannot be combined with `--single-sources`. Sections in `docs` are
not followed. Paths are compared in one spelling: `./src/a.py` in a source or a
test, and `src/./a.py` in a page, are `src/a.py`, which is also what a derived
source records.

The optional root `left_out` records files that are kept out of the wiki on purpose:

```json
"left_out": [{"path": "tools/legacy/", "reason": "One-off migration scripts; nobody extends them."}]
```

`path` is a project-relative file, or a directory when it ends with `/`; it is
compared literally, without patterns. `reason` is required. An entry of another
shape, a path written twice, or one with a backslash, a colon, `.` or `..` makes the
manifest invalid for every command. An entry may name any file, code or not. `adopt`
uses the entries twice: the code files they name are subtracted from `code-covered`
and counted in its summary, unless a page, a route source or a route test refers to
the file, which then stays covered; and a citation that names only such a file is
counted apart in `citations-bound` instead of being listed, unless a route holds the
file. `check --base-root` leaves the code files they name out of the unrouted
additions. An entry that does neither in `adopt` is listed under
`left_out.unused` with the reason: it matches no file; it names no code file, and a
route holds every file it names that a page cites by path alone; a page or a route
refers to every file it names; or, for an entry that names code and other files, a
page or a route refers to every code file and a route holds every other file a page
cites by path alone. It does not change the state
of the item. A directory entry keeps leaving out whatever
is added below it later, so review the entries when the directory changes purpose.
The generated index does not contain `left_out`.

`single-sources` reads every Markdown file outside code fences for lines that say one
implementation is the one to use (唯一, 统一用, 必须用, 只能用, single source, must use,
do not duplicate and similar; a plain "reuse" is not enough) and name, in backticks,
`path » name` or a name exported exactly once in the project. It also lists, without
drafting anything, names that three or more other non-test files import and that no
route source covers. Importers are counted from named imports in JavaScript,
TypeScript and Python (`import { a as b } from`, `from m import a as b`, also across
several lines); `import module` followed by `module.name`, re-exports, `require` and
dynamic imports are not counted, so the number is a lower bound. `adopt --write --single-sources --accept NAME` records the named
candidates as routes with a reuse rule marked `derived_from` its page line; without
`--accept` nothing is written. On a large project such statements named about a
thousand implementations; imported together they buried the relevant rule below
unrelated ones, which is why each one is accepted by name.

## Repository visibility statement

The manifest may state the visibility that was observed for its repository, at the top level:

| Field | Meaning |
|---|---|
| `repository.visibility` | `public`, `private` or `internal`; may be left out, which is read as `unknown` |
| `repository.observed_at` | the day of the observation, `YYYY-MM-DD`, not later than today; needed with a visibility |
| `repository.basis` | where the visibility was observed, a non-empty string; needed with a visibility |
| `repository.allowed` | different non-empty strings: paths and links that `check` may leave out |

A block that breaks one of these makes the manifest invalid for every command. `check` uses the statement to
list private information in what a branch adds; see
[what `check` lists by the stated visibility](repository-hygiene.md#what-check-lists-by-the-stated-visibility).
