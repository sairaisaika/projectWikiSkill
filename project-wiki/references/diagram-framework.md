# Six complementary views of one project

Use these six views as a project-level reasoning framework. The stages/complexities
below are typical guidance, not a schedule that blocks useful work. Cover the six
questions across the wiki; select local views by task rather than requiring every
small feature or patch to repeat all six.

| View / manifest kind | Focus | Typical stage | Typical complexity | Minimum engineering question |
|---|---|---|---|---|
| 架构图 / architecture | System structure | Design | Medium–high | Which components own which responsibilities and depend on which interfaces? |
| 流程图 / flow | Business flow | Requirements/design | Low–medium | Which branch, failure or recovery action happens next? |
| 时序图 / sequence | Interaction order | Detailed design | Medium | In which order do real participants call, return, fail or callback? |
| 数据模型图 / data-model | Data structure | Design | Medium | Which records/fields/relations carry the facts, with which constraints? |
| 部署图 / deployment | Runtime environment | Before deployment, or current runtime review | Medium | What runs in each process/environment and where do connections cross boundaries? |
| 状态图 / state-machine | State transitions | Stateful/complex behavior | Medium | Which events and guards permit, reject or leave a transition unknown? |

## Architecture

Locate responsibilities, module/service boundaries, dependency direction and public
ports. Distinguish in-process libraries from separate processes. Link real declarations,
implementations and consumers; identify optional/unimplemented dependencies. A folder
tree without interface direction is not an architecture explanation.

## Flow

Show trigger, actor, decisions, successful and failed outcomes, recovery and exit.
Label branch conditions and side effects; distinguish retrying from committed
success. Avoid implying that any exception is caught just because the diagram has
an error arrow. Useful for deciding where a business rule or validation belongs.

## Sequence

Bind lifelines/messages to actual callable boundaries, not guessed services. Show
request/response, async completion/callback, timeout/cancellation, alt/loop and ordering
where relevant; otherwise explicitly label the limited scenario. Capture which side
owns an attempt, transaction or reference. A sequence is not a deployment map.

## Data model

Show entities/value records, IDs and relations/cardinalities where they exist. Give
field types, units, nullability, constraints and authoritative type/schema links.
Declare conceptual vs persisted vs serialized records. A class diagram is acceptable
for a wire value record; it does not imply an ORM class, database table or native ABI.
Use ER relations only when backed by real storage/contract facts. Use the optional
data-contract profile for checkable field and byte geometry.

## Deployment

Show hosts/environments, processes, containers or device boundaries, runtime versions
where verified, protocols/ports and resource placement where relevant. Do not draw
every source module as a microservice. A proposed production layout stays proposed;
an offline test process can be the current deployment view for a library fixture.
Diagramming an environment does not prove it is installed, reachable or live-verified.

## State machine

Name states, events, guards, actions and terminal/rejected/unknown outcomes. Include
retry bounds and late responses when implemented. Put context such as attempt,
generation or response identity beside the graph: a state/event projection may hide
critical guard domains. Link the transition table and code. Use the lifecycle profile
for enumeration checks; do not claim formal completeness from a closed-looking graph.

## Structure and cross-view review

Each diagram record has kind, local path/anchor, question, scope and preferably
source_ids. Use one stable feature/route ID across views. A project-level record may
link architecture/deployment while feature routes link local flow/state/sequence/data.
Names and arrows must agree across these views:

- Architecture dependency ↔ sequence participant and actual call.
- Flow branch ↔ state event/guard and returned/thrown error behavior.
- Data record ↔ interface payload/serializer, not a fictitious persistence layer.
- Deployment process boundary ↔ actual IO/IPC; in-process calls stay in-process.
- State outcome ↔ visible completion/commit rule and recovery acceptance.

The helper validates source/doc references and declared type coverage. It does not
parse Mermaid, infer semantic edges or prove cross-view consistency. Render available
diagrams and inspect labels/clipping; review semantics against cited code separately.
Split crowded diagrams by scenario instead of shrinking them into unreadable images.
Use [page anatomy](page-anatomy.md) for local diagram versus section source blocks,
message-level traceability, polling/cursor contracts and manual review counts.

### Keep one diagram readable

Four manual checks, adapted from the layout method of
[Diagram Design](https://github.com/cathrynlavery/diagram-design) (MIT). They are
review guidance; the helper enforces none of them, and no reading-cost effect has
been measured.

- **Budget.** Aim for at most about nine nodes and twelve edges in one diagram.
  Past that, draw an overview that names the parts and one detail diagram per
  scenario, each linked from the overview, rather than one dense figure.
- **Removal test.** For each node and edge, ask whether the reader's answer to the
  diagram's stated question changes if it is removed. If not, remove it. If the
  question is a list of fields, values or owners with no relationship between them,
  use a table instead of a diagram.
- **Redraw ledger.** When a diagram is redrawn, split or restyled, list beside the
  change every node and edge of the old version and where it went: kept, moved to a
  named detail diagram, merged, or dropped with a reason. A redraw that only looks
  cleaner can silently lose a parallel owner, a failure branch or an evidence link.
- **Text alternative.** Give each Mermaid diagram `accTitle` and `accDescr`: the
  title states the question and the description states the conclusion in one or two
  sentences, so a reader who cannot see the rendering, and a search over the page
  text, still get the answer.

## Project-level coverage policy

The optional root policy makes the selected project's coverage executable:

```json
{
  "diagram_policy": {
    "scope": "Project-level engineering views; not six diagrams per route",
    "required_kinds": ["architecture", "flow", "sequence", "data-model", "deployment", "state-machine"],
    "not_applicable": []
  }
}
```

`audit` reports documented kinds, per-kind counts, missing kinds and explicit
not_applicable reasons separately. `check` fails for missing required views. A waiver
is `{ "kind": "deployment", "reason": "Concrete task-scoped rationale" }`; it is
reported as not applicable, never as a rendered diagram. Do not waive a hard question
merely to get a green check. Existing wikis without a policy stay compatible.

The fixture demonstrates all six with a shared vocabulary. They describe synthetic
offline code; its deployment view does not claim a production system exists.


## Author at project, section and page scope

Diagrams are required engineering content when a boundary, interaction, branch,
state or data relationship needs explaining, not optional decoration. Make the
question-to-view decision when creating the Wiki or opening a new scope, before
writing a large prose page. Record question → one of the six kinds → canonical
page anchor → relevant source anchors. Do not infer implementation from the drawing.

| New scope | Authoring acceptance |
|---|---|
| Project Wiki entry | A system-boundary architecture diagram identifies actors, system ownership and external dependencies. Review all six project questions: provide a canonical view, link an existing view, or justify why that question is inapplicable. Missing evidence stays pending, not implicitly waived. |
| Section introducing a domain, subsystem or cross-role flow | A scope diagram shows its entrance, responsibility boundary, upstream and downstream relationships. Choose architecture, flow or sequence by the actual question; add other views when they answer distinct questions. |
| Feature page | Select local views for the decision: branches → flow; calls/order → sequence; events/guards → state-machine; fields/relations → data-model; runtime placement → deployment; responsibilities → architecture. Explain why a view is unnecessary when no such question exists. |
| Pure index, FAQ, glossary or historical log | Link the owning canonical views rather than copying them. A short exemption reason is sufficient when the page introduces no new behavior or boundary; the label FAQ alone does not exempt a new domain design. |

A section diagram may live on another canonical page. Link that anchor from the
section and register the same existing diagram reference, rather than maintaining
another rendering. Reuse project vocabulary and stable source IDs. Beside each
figure state the question, a short conclusion, scenario limits, source links and
whether it is proposed, implemented or observed. Keep local figure provenance
separate from the provenance of the whole chapter; see [page anatomy](page-anatomy.md).
A planned drawing is useful, but is not proof of installation or runtime acceptance.

Trend, bar and other quantitative charts answer measurement questions outside
these six engineering kinds. Use them when data warrants it, name units, source,
period and uncertainty, and keep their data verification separate. Do not invent
a seventh engineering kind or force a chart onto a relationship question.

For delivery order, prerequisites, and downstream rechecks, use a
[milestone dependency graph](page-status.md#milestone-dependency-graph)
beside the existing plan rows. It belongs to the planning view.

## Optional mechanical authoring declaration

For schema-2 helper adopters, put the decision on the existing route, not in a
second manifest. Existing diagrams and their path/question/scope/source_ids stay
the only diagram inventory:

```json
"diagram_requirement": {
  "level": "section",
  "required": true,
  "reason": "New scheduling domain: explain entrance, ownership and downstream effects"
}
```

`audit` and `check` reject a declared required scope with no diagram references,
invalid references or broken source IDs. For opted-in required scopes, each selected
section must contain a closed nonempty Mermaid fence. A canonical link on another
page counts; a drawing elsewhere on that page does not satisfy an empty section.
For a pure FAQ use `required: false` with a concrete reason and `level: page`.
The declaration does not judge that reason or classify Markdown automatically.
Presence parsing supports ATX heading sections (including their subsections), duplicate
heading slugs and standalone `<a id="name"></a>` immediately before a heading,
with optional blank lines. A whole-page reference checks that page. This is bounded
to 1 MiB per page, does not parse Mermaid syntax, and does not accept image/assets,
Setext headings or arbitrary HTML anchors as mechanically checked diagrams. Those
formats need native/manual review rather than opting into this Mermaid check.
It does not discover unregistered pages or require a new manifest in native projects. Keep their parser and review records.
The root `diagram_policy` remains the six-view coverage mechanism. Required
presence is not semantic completeness, and a green structural check is not approval.

### Optional call edge on a declared diagram

When one arrow is the point of a drawing, a diagram record may declare it between two
of its own `source_ids`. Both must be Python `symbol` sources:

```json
"source_ids": ["handler", "delay"],
"calls": [{"from": "handler", "to": "delay"}]
```

An edge has exactly those two keys. The helper looks for a call to the `to` symbol's
last name in the body of the `from` symbol's definition. Decorators and default
arguments do not count. A found edge is recorded in the built index with
`status: resolved` and the `path` and `line` of the first such call, at the line that
names the callee. Moving the code keeps the edge and updates the line after a rebuild.

If the caller stops calling that name, for example because the call moved into a
helper or was replaced, the edge becomes `status: unresolved` with a detail naming
both symbols. Declaring the edge is the opt-in, so there is no second flag:

- `check` exits 1 and lists the edge under `diagram_calls.unresolved` until the arrow
  is redrawn and its `calls` entry is updated or removed.
- `audit` lists the same edge. The route stays valid.
- `build` still writes the index and keeps the edge as unresolved, without a line.
- `find` keeps answering for every route and shows the route's declared calls, with
  an unresolved one marked as such.

A renamed or deleted symbol is a different result. It remains an unresolved source
that closes `find` for the Wiki, as before. A malformed declaration is invalid.

This is a static name match on the located definitions. It does not follow imports,
aliases, wrappers or dynamic dispatch, and it does not execute project code. It
therefore accepts a call in a nested function or lambda and an unrelated attribute
with the same name defined outside these files, and it does not match `Class()` for
a `Class.__init__` callee. When another definition in the caller's or callee's file
shares the callee's last name, the declaration is refused as ambiguous instead of
being matched by name.
It does not read the Mermaid text, so it cannot tell whether the drawn arrow matches
the declaration. A passing edge says the call exists, not that its behavior is
unchanged; that remains with the bound tests and rule review. Diagrams without
`calls` are unaffected.

### Optional review receipt on a declared diagram

When a cited source changes and the drawing still holds after comparison, a diagram
with `source_ids` can opt in with `"review": {}` and record a receipt:
`wiki.py review ROUTE --diagram "page.md#anchor" --revision FULL_COMMIT`. The receipt
binds the Mermaid blocks of the declared section and each cited source to that
commit. `check --reviews` fails while it needs review, `status`, `find` and `context`
show its state without closing, and `check --base-root` accepts a current one in
place of an edit to the section. An unresolved `calls` edge blocks recording. See
[the field contract](route-contract.md#review-receipt-on-a-diagram).

## Change review and finish

From the actual reviewed diff, pass selected repository-relative changed paths to
existing audit; the helper neither invokes Git nor reads changed source contents
for these suggestions. Include both old and new names of renamed files. Deleted
paths can still locate declared relationships. For example:

```sh
python <skill>/scripts/wiki.py audit --root <project> --changed-file src/service.py --changed-file docs/wiki/project-views.md --diagram-limit 20
```

The `diagram_review` field follows `diagram.source_ids` through the route's sources
and matches diagram page paths. Missing source IDs use an explicitly labelled
conservative route fallback; routes with no diagrams request an authoring decision.
The review also reads closed Mermaid blocks under `docs/wiki/` and suggests matching
sections without their own declaration when the text names a changed file by its
repository-relative path or file name. A standalone HTML anchor immediately above an
ATX heading shares its declaration with the heading's generated anchor. A matching
child section within a declared parent remains a separate review lead, with its
parent scope shown in the basis. If an anchor matches headings inside and outside
declared scope, the lead asks the reviewer to verify the intended section.
Literal leads carry `route_id: null`. The match is literal and bounded (2,000
pages of at most 1 MiB; larger or further pages are counted in
`undeclared_pages_skipped`): it does not parse Mermaid, follow renamed symbols or see a
drawing that names a module only by a label, so an empty result is not a clean review.
Declaring the diagram with `source_ids` remains the precise form.
`audit` also returns `native_diagram_inventory` without changed paths, including
on legacy manifests. It counts closed nonempty Mermaid blocks in Markdown
under `docs/wiki/`. A block inside an authored page or ATX section declaration
counts once, even if declarations overlap. The scan reports pages read and
skipped under its 2,000-page, 1 MiB per page and 16 MiB total limits.
Unreadable or aliased Markdown pages count as skipped pages. Traversal
gaps such as an unreadable directory are reported as `discovery_skips`. Treat
`partial` and `unavailable` as incomplete observations. These counts
describe authored scope and do not affect readiness, policy coverage,
rendering or semantic review.

`unmapped_file_count` is the number of changed paths without a diagram review
candidate in the inputs inspected. `unmapped_files` shows the first paths in
sorted repository-relative order, at most 20 paths and 8 KiB of UTF-8 JSON.
The byte limit applies to the list serialized on its own.
`unmapped_files_omitted` counts the remaining paths. For a large diff, audit
smaller groups of the same changed paths to inspect omissions. Paging diagram
candidates leaves the unmatched path list unchanged.
Use the project Wiki routing to check ownership. A path can already have a
route without a matching diagram. A literal Mermaid match offers a review
lead even when the path has no authored owner. If routing cannot find an
owner, register it or record why the path is outside Wiki scope.
`unavailable_route_count` reports skipped malformed route shapes. Check those
errors and the inventory state before treating an unmatched path as absence
of a figure. An unmatched path still needs a review decision. Results are deterministic, bounded
to 50 candidates and 10,000 candidate JSON bytes per page. Repeat the identical
file list with `--diagram-offset NEXT_OFFSET` until `next_offset` is null. The rest
of audit retains its existing full structural report; this is not a new whole-report
byte limit. Inputs are limited to 256 paths of at most 1,024 characters; partition
larger diffs deliberately and record that review coverage, never silently drop files.

Both a business-rule change and a copy-only edit in the same source file may flag
the same drawing. A path match suggests review, not a required redraw. Inspect the
actual source hunk and existing drawing before choosing a disposition in the native
task return, bound to the reviewed base/head and any working-tree changes:

- **updated**: link the corrected canonical anchor, changed relationship and checks.
- **reviewed unchanged**: link the anchor and explain why the source/text change
  leaves its depicted contracts unchanged, for example only message wording changed.
- **pending**: name missing information, unavailable render check or unresolved design.

All suggestions start pending; a previous task's completion is not carried forward.
The audit remains advisory. To require a disposition, use
[the optional diagram check in the existing task return](collaboration-workflow.md#optional-diagram-dispositions).
Review the existing drawings and record outcomes with the task's checks and evidence.
A recorded disposition is a reviewer statement. Rendering, source truth and diagram
behavior still require their own checks.

Run existing reference/structural checks, then the project's usable renderer and
inspect clipping/labels when available. A renderer failure can block that project's
configured render check; this helper does not install or invoke a renderer. An absent
renderer is explicitly unverified, not passed. Compare the picture with source and
prose separately; never turn an inferred semantic disagreement into an automatic
write or generic blocking gate.
