# Audit an established wiki without building a parallel truth system

> Reviewed: 2026-11-21 against 6639e41 for task-facing section placement; other sections retain their prior scope.

An existing wiki can already have stronger domain coverage than this skill's
fixture: responsibility chapters, diagrams, producer/consumer tables, a reverse
source index, cross-repository contracts and change-touch gates. Keep those assets.
`routes.json` is the bundled helper's input format, not a prerequisite for a useful
wiki. Without that manifest, report the native audit results; do not call the wiki
invalid merely because `wiki.py` cannot ingest it. An adapter is a separate design
choice and must reuse native metadata rather than introduce hand-maintained copies.

`wiki.py adopt` is that adapter for Markdown pages. It reads the pages where they
are and takes the bindings they already state: `path » name`, `path::name`, or a
path with a declaration named on the same line. A line that gives only a path names
the whole file, and becomes a `whole_file` source; a bare file name such as
`settings.json` counts as a path when it resolves to exactly one file. From those it derives candidate
routes; see [routes derived by adopt](route-contract.md#routes-derived-by-adopt).
The pages stay the authored source. The manifest written by `adopt --write` is a
derived copy, and from then on it is a second artifact to keep: when a page later
cites something new, the checklist item `routes-follow-pages` names the declaration
the derived route lacks, and bringing the route back in line is done by hand. Weigh
that upkeep before writing a manifest beside a wiki that already has its own index.
It does not derive rules or review dates, it never widens a name it cannot find
to the whole file, and it leaves out a page that binds more than 150 declarations,
which is an index of the project and not a topic. It does not run the project's
own wiki tooling.

When the pages already say which implementation is the one to use ("统一用 X",
"X is the single source"), the `single-sources` item lists those statements. Accept
the ones a reader must follow with `--single-sources --accept NAME`, then add the
words a requester would use as aliases: a requester rarely uses the statement's own
wording. An implementation used on one page and never written down is found by no
signal; record it when it is written.

When `context` returns `helper_manifest_missing`, it can list unverified
`native_doc_candidates` for a common Sphinx layout. It checks for `index.rst`
and `contents.rst` beside `conf.py` in `doc/`, `docs/`, or one directory below
either. The paths are sorted, the routing gate stays closed, and ownership
remains unresolved. Read the relevant entry through the project's own
navigation and confirm the rule in current source and tests.

For repository hygiene, add missing boundary/configuration fields to the existing
entry in place using [the Wiki boundary](repository-hygiene.md#wiki-boundary-and-configuration-index).
Preserve native owners and private storage; don't invent a second canonical Wiki.

## Recover the actual review baseline

Before taking over interrupted work, compare working tree, local commits, remote
branch, worktrees and durable handoff. A clean main checkout can coexist with a
complete uncommitted review in another worktree. For each changed page compare
base, current main and review output; preserve overlapping edits and already-merged
work. Record recovered edits separately from claims independently rechecked now.
Do not inherit an earlier reviewer's stamp as evidence of your own semantic audit.

Before writing native records, inspect the current parser or schema and one
accepted local example. Reuse its exact headings, relation/status vocabulary and
source syntax; do not guess them from a visually similar Markdown table. Run a
focused native check before generating a large set. If touching a legacy entry
requires completing its classification or relationships, plan that repair before
the final commit rather than discovering the native contract only at push time.

## Verify a claim through its whole chain

Choose representative questions before reading implementation. Draft the plan
from the native entry and relevant pages, record missing facts, then inspect code.
Use a compact claim ledger:

| Question | Evidence to inspect | Common false positive |
|---|---|---|
| Does this state actually occur? | Declaration, reachable writer, caller, consumer and guards | State exists only in a union or constant set |
| Does this reminder ever appear? | Producer field, serializer/storage, consumer query and display | Reader uses a column while writer only fills metadata |
| Does this setting change behavior? | Write target and the rule's real downstream read | Admin updates a cache the decision never reads |
| Is this privacy rule active? | Application projection, direct access grants, migration ledger, deployed revision | A rolled-back dry run described as production enforcement |
| Does every caller behave alike? | Return/throw/catch boundaries, bypasses and deliberate exceptions | Matching function name treated as equivalent behavior |
| Will this tool survive packaging? | Import closure, build exclusions and real build context | Local type-check succeeds because omitted files exist locally |

Record individual source-backed findings, not a single confidence percentage.
Separate proposed, written, tested, built, deployed and observed. An older live
observation remains tied to its older revision; neither a review date nor a source
hash upgrades it. Direct database grants and app projection are separate controls.

Name the deployed unit when several executables evolve separately: an application,
release controller, reader or native package can each run a different revision.
Enforcement in a candidate controller does not establish host adoption, and a
controller update does not establish an application release. Bind release evidence
to the actual accepted target, not just a mutable tag or an old successful report;
exercise missing fresh output and same-source target replacement as negatives.

## Keep terminology and review methods discoverable

When ambiguous wording repeatedly causes wrong routing or completion claims,
first find the project's existing domain glossary, actor/resource definitions and
review/acceptance methods. A short, optional disambiguation route can link these
authorities rather than duplicate their definitions. Distinguish product terms,
who can act on which resource, and what evidence an action word such as "verified",
"supported", "deployed" or "complete" actually describes. Delivery evidence may
refer to application acceptance, a queue, a provider, a device or a user; name the
observer instead of treating all of them as "received".

Keep this proportional: ordinary task lookup should still go straight to its
feature. Add entries for observed ambiguity, not an exhaustive vocabulary,
forbidden-word scanner, mandatory startup reading or labels on every sentence.
Existing code, policy and domain dictionaries retain ownership; an evidence table
is not a new permission or business-state registry. Test an actual ambiguous query,
follow the rendered links to the original rule, then check whether a real review
misstates its scope. Structural/navigation success alone does not establish less
agent work or better conclusions; distinguish familiar-author trials from an
independent evaluation before expanding the convention.

### Bind declared terms to their source locations

The native glossary remains the owner of meaning. It may point to the optional
`.project-wiki/terms.json` sidecar for machine-readable links to implementation,
display surfaces and the owning wiki section. For example:

```json
{"bindings": [{
  "term": "Block", "forms": {"fr": "Bloc"},
  "implementation": {"path": "src/booking.py", "symbol": "make_block"},
  "surfaces": [
    {"path": "locales/en.json", "key": "booking.label"},
    {"path": "copy/fr.txt", "anchor": "Bloc", "locale": "fr"},
    {"path": "tests/test_copy.py", "anchor": "Block"}
  ],
  "owner": "docs/wiki/booking.md#terminology"
}]}
```

Paths are normalized repository-relative paths. A surface has exactly one locator:
`key` is a dot-separated object key path, and `anchor` is a unique literal
line substring. A JSON key must resolve to a decoded string value. Duplicate JSON keys
are rejected. For JavaScript/TypeScript code dictionaries, a lightweight scanner accepts
standalone quoted values and checks their literal source text. It skips comments and
ignores unnamed levels such as the exported object. Use an anchor for computed
values or other syntax outside this subset. Locales must have an entry in `forms`.
Without a locale the expected form is `term`. Declare test pins as surfaces when
they should appear in the rename plan. `wiki.py terms Block`, `wiki.py terms --path
locales/en.json --key booking.label`, and `wiki.py terms Block --rename Reservation`
inspect or preview bindings without edits. `wiki.py terms --check` reports missing
files, missing or ambiguous locators, absent expected forms, missing implementation
symbol text, and missing Wiki owner pages or anchors. Keep the sidecar and
glossary reviewed together. Malformed declarations fail closed.

### Place task entrances without moving their owners

Use this when adopting or repairing a task-facing entry, not as a startup preamble
or a required hierarchy. After honoring applicable repository instructions, an
existing AGENTS can give a conditional first cue to the native Wiki front door;
it need not contain the Wiki's section tree.

- **Sibling entrances:** task lookup/troubleshooting and maintenance/handoff can
  sit beside one another at that front door. They route work; Maintenance is not
  a parent for every engineering topic.
- **Owner sections:** feature-local diagrams and behavioral contracts stay as
  children or neighbors of their existing feature/mechanism owner. Keep active
  execution and acceptance with the native task/acceptance owner, and durable
  lessons with the relevant rule or decision owner. Reuse
  [page anatomy](page-anatomy.md#navigation-and-reading-order) and the existing
  [maintenance return path](maintenance.md#closeout-and-maintenance-sweeps).
- **Cross-links:** when the authoritative section is known, link directly to that
  exact section. A hierarchy can provide orientation without requiring readers to
  open every ancestor; do not copy the target's rules into the entrance.
- **Optional conveniences:** installed/local skills, private drafts and host tools
  may accelerate work, but must not be a required dead end in a fresh public
  checkout. Point to an approved tracked equivalent if one exists; otherwise state
  the capability/access limit. Do not expose private paths, automatically install
  anything or create a placeholder to make a link look complete.

Check one real task path and a routine known-file edit when repairing this entry.
The latter keeps its native lightweight path, without extra adoption reading or
records solely for PWS. Preserve the project's mandatory gates and any relevant
file-creation, staging or publication safeguards; no new page, hook or gate follows
from this section architecture.

## Learn from native strengths

- Producer/consumer matrices expose features with no write path or no client.
- Reverse source-to-page indexes reveal affected diagrams; they do not enumerate
  every behavioral dependency. Related-page top-N results are explicitly truncated.
- Change-touch gates can require a changed page or a concrete reviewed-no-change
  reason. They prove review acknowledgement, not that the prose is true.
- Coverage ratchets can count unmentioned routes/tables/registries. A name appearing
  in prose is mention coverage; it is not semantic coverage or an acceptance test.
- Multi-repo wikis need explicit repository aliases and separate skip reporting.
  A missing sibling checkout is NOT RUN, even if the native gate exits zero.
- Exact declaration resolution and useful local interaction contracts can improve
  native substring checks, but do not replace an existing source index by default.

Report four separate outcomes: native structural checks, navigation trials,
source-reviewed claims and runtime observations. Distinguish carried-forward
review work from fresh sampling. Keep safety and workflow rules already authorized
by the project; do not turn a generic preference for light process into authority
to erase a founder's existing review requirements.

For a concrete application and remaining limits, see the repository's
`evals/reports/pilot-native-audit.md`.

## Verify the reading surface

When a wiki has a generated reading site, identify the serving process/repository,
build input and page revision before concluding that edits reach the reader. A Git
Markdown file and a local or hosted wiki may be projections of one source or divergent
copies; verify which. After a relevant update, inspect a changed rendered page,
diagram and source-view link. Record stale server/build state separately from wrong
content; successful parsing or indexing alone does not prove the displayed revision.
If source-view pages depend on a provenance registry, check that the exact path is
registered in a parser-recognized source section. A valid filesystem or Markdown
link alone does not establish that the reading site has generated that source page.

For paired worktrees, bind the reader, source validator and test runner to the same
explicit companion checkout. A convenient sibling-directory default can silently
show main while documenting a candidate branch. Record both revisions, use the
native checkout override if available, and test an added companion-source link;
do not modify the canonical checkout merely to make documentation tests pass.

Verify the generated link closure as well: every emitted source-view URL must
have a generated destination. Ordinary body/fact-source links may need reader
pages even when they are not architecture dependencies; generating their views
must not silently add them to the impact registry. Detect provenance-shaped
entries accidentally placed in unrelated sections before they vanish from the
native parser. Keep prose references and fenced examples distinguishable from
actual registration. A passing file-existence check does not cover these cases.

Validate authored fragments against the reader's actual rendered heading IDs,
including its curated root navigation documents. File existence and a guessed
GitHub-style slug do not prove a usable link; punctuation, Unicode encoding and
duplicate headings can differ. Reuse the renderer and its document set in native
Jest/change-touch checks, demonstrate a real wrong-fragment negative, then verify
the corrected link in the reading UI. Keep source-file and external fragments
under their own contracts rather than treating them as wiki headings.

An explicitly declared fact-source header is different from an ordinary body link:
it states authority for the page and should participate in the same native impact
model even without a duplicated symbol entry. Test a real contract edit against
its feature page; a viewer page alone does not establish that dependency.

If agents bypass the wiki, first investigate its task-facing cost: guessed search
terms, competing entrances, long rule preambles, late impact reports, incomplete
satellites, broken reader links or prose that confuses a target with implemented
behavior. Improve the useful default path and test it before prescribing more
attestations. Preserve authorized project requirements; the improvement is to
make them executable and informative, not to remove truthful review.

An engineering reader can expose source text as well as prose. Record its actual
listener addresses, SSH or proxy path, authentication boundary and exported-file
policy; a localhost URL, noindex or a product's admin session alone establishes
none of the other controls. Check runtime proxy/tunnel routes separately from
repository configuration. Export only intended, version-controlled sources within
the selected checkouts, resolving symlinks and excluding credential paths; being
tracked is not proof that a file contains no secrets. Exercise wrong Host/Origin,
write methods and traversal alongside normal reading. Use metadata-only process
and configuration probes: raw arguments, environment dumps and connector logs may
contain credentials. A test passing through an outer 403 does not establish the
origin's authorization behavior.

Verify a reading site's **source identity and refresh inputs** as well as its
links. Show which selected repository/worktree revisions supply prose and source
views, including controlled modifications, untracked/ignored-state limits and
unknown Git state. Compute this once per generation, not once per page. Label it
as a source snapshot rather than deployment, review or feature-acceptance evidence.
A docs-only mtime watcher misses source-only edits, companion changes, deletions
and restored timestamps. Derive a conservative input signature or a complete
native dependency set, state the refresh interval and module-restart boundary,
and compare inputs before/after generation rather than attaching a new identity
to mixed output. This is not a transactional filesystem snapshot. Test actual
served source bytes after a source-only edit and a second edit while already
dirty; restore original bytes and verify the clean label. Keep probe markers out
of commits and preserve the authoring wiki during the source-only test. Use
metadata and bounded status summaries without exposing credentials or raw status
records; a healthy page alone does not prove refresh behavior.

An agent entry routes design work; it should not prescribe a single visual answer.
Put brand semantics, ownership, accessibility and shared component constraints in
their owning feature/design pages. Within those constraints, let agents propose
and implement layout, density, type and resource choices, inspect the actual result,
and record the adopted rationale there. Historical examples and screenshots are
evidence of an iteration, not a permanent style ban or an implicit approval gate.

Verify that a native parser actually adopted the intended model, not just that its
generator exited successfully. Inspect the parsed record's stable IDs and expected
endpoint/relation counts. A valid-looking heading can silently leave a table outside
the parser's grammar. Check which sections feed symbol validation and file satellites:
evidence in a diagram ledger may not be indexed as chapter sources. Register the
necessary source records in the native representation, then check their resolution.

An imported component or retained conditional branch does not establish active use.
Trace the calling route, passed props, defaults and effective role/account/rollout
predicates. Render the actual reachable variant for each affected audience. Keep
inactive references visible as gaps, rather than describing them as deployed
consumers or activating them merely to make documentation match an assumption.

Projection tests should preserve the authored scope and its evidence boundaries,
not freeze a page at its current maturity. After real acceptance, a pending scope
can become partially or fully verified without keeping a token such as “pending”
solely to satisfy a string assertion. Check the source-to-card projection and the
remaining unverified audiences separately; advancing one scope must not silently
accept other roles, subscription tiers or clients.
