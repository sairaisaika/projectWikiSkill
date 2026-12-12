# Page status, plans and retirement

A reader arriving at a page — a person or an agent starting a task — should be able to
see three things without searching: how complete the documented feature is, what work
is planned for it, and which old implementation is waiting to be removed. This guide
defines one derived status line and two structured sections that make those visible,
keep them connected, and keep them honest.

Use it for an established native wiki that already keeps feature completion records
and a debt ledger. A small wiki can adopt the retirement ledger alone. Do not add any
of this to a page that has nothing to say; an empty table is noise.

## The status line is derived, never typed

Each page may carry one generated line under its title. Every figure on it is computed
from records the page already owns. Nobody types a percentage.

| Figure | Numerator / denominator | Source on the page |
|---|---|---|
| Completion | dimensions reviewed with evidence / applicable dimensions | the feature completion record ([feature completeness](feature-completeness.md)) |
| Debt recovery | closed ledger items / all ledger items located on this page | the project's debt ledger, by its declared page location |
| Plan | plan rows deployed or verified / plan rows not dropped | the page's plan section (below) |
| Retirement | rows awaiting removal, and how many are removable now | the page's retirement ledger (below) |
| Verified | the date and revision of the page's current verification stamp | the page's stamp |

Rules that keep the line meaningful:

- Show counts. A percentage may sit beside the counts and never replaces them.
- Name the basis once, in the wiki's manual: what each numerator and denominator
  counts, and what is excluded. A dimension marked not applicable leaves the denominator.
- A page without an adopted completion record shows **not assessed**. It is not 0% and
  not 100%. A page with no ledger items shows **no ledger items**, not "100% recovered".
- A reviewed dimension means its explanation and cited evidence were reviewed. It does
  not mean the product is deployed or accepted. Eight of eight is not acceptance; keep
  the acceptance evidence in the project's own receipts.
- Do not blend the figures into one score, and do not sum pages into a site score
  ([quality model](quality-model.md)). A generated index may list pages with their counts.
- Validate the probe before trusting it: change one record (flip one dimension, close
  one ledger item) and confirm the line moves. A figure that does not move across such a
  control is not measuring what its label says.

## Plan section: requirements, design and tasks on the owning page

Plans kept in chat or in a side document are lost at the next handoff. Put planned work
for a feature on the page that owns the feature, in the order spec-driven development
uses: what must be true, how it will be built, and the work that gets there. Each part
is short, and each points at the next.

**Requirements.** One row per outcome a user or caller will notice:

| Column | Content |
|---|---|
| ID | `R-1`, `R-2`, … stable within the page |
| Requirement | the outcome, in the user's or caller's terms |
| Acceptance | conditions someone can check: `WHEN … THEN …` or `WHEN … THE SYSTEM SHALL …` |

**Design.** The approach, as decisions and at least one diagram: the components and
interfaces the work touches, a sequence or state diagram where order or state decides
behaviour, and the milestone graph below. Mark proposed APIs as proposed. A decision
names what it chose, what it ruled out and why.

**Tasks.** One row per deliverable:

| Column | Content |
|---|---|
| ID | `T-1`, `T-2`, … stable within the page |
| Outcome | the result, not the steps |
| Requirements | the `R-` rows it serves |
| Lands in | owner section, interfaces or files expected to change |
| Depends on | other rows, decisions, external preconditions |
| State | proposed → accepted → in source → deployed → verified; or dropped, with the reason |
| Evidence | the decision record, change, revision or receipt that supports the state |

- A proposal is marked proposed until its owner accepts it; record who decided and when.
- A row cannot be deployed or verified without naming the revision or receipt.
- A row that replaces an existing implementation names the retirement row it will
  release. This is the link that makes removal follow delivery.
- When a row is verified, move its lasting facts into the page's current-state text and
  keep the row as a dated one-line history entry, so the plan does not become a second
  description of the system. Long working records (trial logs, review rounds) go to a
  history page the row links to, not into the plan.

### Mark the plan so `check` reads it

Put `<!-- pws:plan -->` before the plan and `<!-- /pws:plan -->` after it, on a page a
route cites. `wiki.py check` then reports `plan_sections` and fails until the plan has:

- at least one requirement row (`R-n`), each with acceptance criteria in a column headed
  Acceptance, Acceptance criteria, 验收 or 验收标准;
- at least one diagram: a Mermaid block that is not empty, or an image: Markdown image
  syntax with an inline target or with a reference label defined on the page, or an HTML
  `<img>` element with a `src`;
- at least one task row (`T-n`), each naming a requirement of the same plan (an ID
  alone or wrapped in emphasis, such as `_R-2_`, not one joined to other word characters,
  accented letters included,
  or to an escaped or encoded `*` or `_`), with a
  state from the list above (or 提议, 已接受, 已入源码, 已部署, 已验证, 已放弃) in a
  column headed State, Status or 状态, and evidence in a column headed Evidence, 证据 or
  依据 once deployed or verified.

A header is matched whole, ignoring case, a note in parentheses and emphasis or code
marks around the whole cell (`**State**`, `_proposed_`), and with links shown as their
text, so "Evidence required" is not
the evidence column and `pro_posed` is not a state. A state starts its cell; a note may
follow after a space or punctuation, as in `verified (2026-12-10)` or `提议，等批准`,
but `proposedish` is not a state. The row ID is the whole first cell.

The check reads a plain subset of GitHub Markdown. It is built to read no more than
GitHub shows, so that an unusual form makes a marked plan fail rather than pass, and an
example is not taken for a plan. Write the plan so that the subset holds:

- Put a blank line before each table, and begin every header, delimiter and data row
  with a pipe. GitHub continues a table with the lines after it up to a blank line or
  another block, so a line without a leading pipe is read as a row; a line that may
  start another block (a list marker, `>`, `#`, a rule, a fence or a tag) is reported,
  since GitHub may show it as a row or as a new block. Cells past the header's width
  are not shown, so they are not read.
- Keep the plan's tables and its diagram at the top level, not inside a block quote or
  a list item.
- A diagram is a Mermaid block (info string starting with the word `mermaid`) that is
  not empty, or an image GitHub shows: Markdown image syntax with an inline target or
  a reference label defined on the page, or an HTML `<img>` with a `src` attribute,
  closed on the same line (the first `src` read as an attribute of its own, not as text inside
  another attribute's value). A target is one URL, optionally followed by a title in
  quotes or parentheses; a target followed by a bare word is not an image. GitHub
  empties a target that is only a `#fragment` or a `?query`, or that names a scheme
  other than http or https, so such an image shows nothing and does not count; the
  target is judged after escapes and character references are decoded, so `&#35;x`
  is `#x`. A reference definition shows nothing itself, title included; the first
  definition of a label is the one that counts, and definitions written directly
  above a table's header row are shown as text and define nothing. Outside code, a bare
  `*` or `_` does not count as content: around a link or a reference that shows nothing
  it is emphasis, which shows nothing either, so a cell of only such marks is empty. An image whose description holds
  another image is one image, judged by its own target; the inner one is alt text. Escaped image syntax,
  and images in code spans, do not count.
- Not read: code (a fence inside a list item opens up to three columns past the item's
  content, so an example inside a list item stays code; at the top level, and inside an
  HTML block, a fence line indented four spaces or more is not a fence and does not hide
  what follows; a closing fence indented four spaces or more, relative to its list item,
  does not close it, a line that leaves the list item does, and only spaces and tabs may
  surround a fence), lines
  indented four spaces or more, code that starts inside a list item or a quote, nested
  containers inside a quote (a quote's own text is read), HTML comments, and raw HTML blocks apart from their
  `<img>` elements, read across the whole block so that an `<img>` inside another tag's
  quoted attribute, or inside a processing instruction, is not one. Inside a quote, a
  comment or HTML hides the rest of the quote. `<pre>`, `<script>`, `<style>` and `<textarea>` blocks run to their
  closing tag, processing instructions (`<?`) to `?>`, CDATA sections to `]]>` and
  declarations (`<!` and a letter) to `>`, across blank lines; other HTML blocks end at
  a blank line; a line starts one of these only with a well-formed tag (`<a b=<>` is
  text). `<!-->` and `<!--->` are complete, empty comments.
- Lines end only at a line feed or a carriage return, as in Markdown, not at other
  Unicode line or paragraph separators.
- A `<!--` in a table row that is never closed is text, as GitHub shows it. If a `-->`
  follows before a blank line, GitHub may show the lines between as rows or hide them,
  so the check reports it.
- Cells are split before comments are removed, so a pipe inside a comment still
  separates cells. A cell is then read left to right as GitHub shows it: code as
  written (so `` `<b>proposed</b>` `` is not a state, and neither is an escaped
  `\_proposed\_`), comments, tags, processing instructions and declarations hidden,
  character references decoded (a decoded `*` or `_` is not emphasis), links shown as
  their text (the tags GitHub filters, such as `<script>` and `<title>`, stay as text),
  using the page's reference definitions (labels match with inner white
  space collapsed and case ignored). Escaped brackets and parentheses
  do not close a link or an image. A requirement named only in
  hidden content is not named. A cell that shows nothing (only a comment, empty tags
  such as `<span></span>`, an empty link, or a reference to a space or an invisible
  character such as `&#32;` or `&#x200B;`) is empty; an `<img>` counts as content.
- A line is blank only if it holds nothing but spaces and tabs; a line of other white
  space, such as a no-break space, does not end a paragraph or an HTML block.
- Only ASCII white space separates markup: a no-break space inside a tag or a delimiter
  row leaves it text, as GitHub shows it.
- A reference definition whose destination is on the next line, anywhere on the page, is
  reported: write it on one line.
- A link destination may hold parentheses balanced up to three deep. A row that still shows
  `](` outside code holds a link the check did not read, and is reported.
- A cell that shows only `*`, `_` or `~` marks around nothing has no content.
- A reference definition counts only where GitHub reads one, with a valid destination
  (`<plan.svg` without its `>`, or unbalanced parentheses, defines nothing): after a blank line,
  a heading, a line of three or more `-` or another definition; directly below a
  paragraph line or a table row it does not. A definition inside a quote or a list item
  also defines its label, but never makes an image count.
- Plan headings may be written with `#` or underlined with `=` or `-`; an underlined
  heading inside a list item is not listed.

The project-wiki repository's tests compare the reader with GitHub's own rendering of
102 sample pages of tables and diagrams, 30 of headings and 13 of markers. The reader
reads no more than GitHub shows on any of them. It reads the same on all but nine of
the first group, each written outside the subset, and misses only the underlined
heading inside a list item. The tests also hold 4,367 random plans whose
rendering on GitHub breaks one of the rules above (an empty acceptance or evidence cell,
an unknown state, an untraced task or a missing part); the check fails every one. On a
further 4,000 random plans not recorded there, no plan passed the check whose rendering
broke a rule. The comparison covers these samples; a form they do not include is not
proven.

A marker counts only on a line of its own outside code and outside an HTML block; a
second opening marker before the closing one, and a closing marker with no opening one,
are problems. A heading
named Plan, Roadmap, 计划, 规划 or 路线图 whose section holds no marker is listed under
`unmarked`, enclosing headings included; it does not fail the check. The check reads
shape only; whether the plan is right stays a review.

### Milestone dependency graph

Every plan carries a milestone diagram beside its task rows before implementation:
it is the plan's required diagram unless another one serves better. Draw the outcomes that change a decision
about starting work, handing it off, or accepting it. A Mermaid flowchart works
when the questions are ordering and dependencies. Use dates when a real calendar
commitment drives the decision.

- Use the plan row IDs as node labels. Link each ID to its owning section, and put
  the exit check and its evidence on that row.
- Draw solid arrows from prerequisite to dependent when the dependent needs
  that outcome or a stated gate. Label dotted arrows with the change that calls
  for a downstream recheck. Work with independent prerequisites can proceed in
  parallel.
- Before starting work, read the selected row, its prerequisite evidence, and
  the cited owner sections. When a milestone changes, follow outgoing links to
  the affected rows. On acceptance, record the checked revision or receipt on
  the owner page and update the graph if dependencies changed.
- In a short plan the graph can be two or three nodes; it still shows what waits on
  what, which rows alone leave the reader to reconstruct.

Four practices from one reader trial on one graph, with language-model readers. Try
them and check the result on your own graph:

- Say in the legend that a dotted arrow runs from the side that changes to the side
  that is rechecked, and that no arrow applies in reverse. Name the subject in every
  label: "when M1 changes the host entry, recheck M3", and for a solid arrow what the
  dependent uses, "M3's acceptance uses M2's review result". A label that names only
  a change is read as applying to whichever node the reader is thinking about.
- Give the reader the walk beside the graph: follow the solid arrows leaving the
  changed or blocked row to the end; then the dotted arrows leaving those rows; and
  when blocked work resumes, the dotted arrows that point into its chain from work
  that kept moving.
- Write the date a row was last checked in the row. After a merge closes the pull
  requests a row cites, treat an undated row as unchecked.
- Try the graph on a fresh reader before relying on it: state one change, and ask
  what waits, what can continue and what is rechecked under which condition. Write
  the expected answer from the arrows first.

## Retirement ledger: old implementations awaiting removal

Replaced code, flags, routes, columns, generated outputs and build products linger
because nothing states when they may go. Give each one a row on the page that owns the
replacement:

| Column | Content |
|---|---|
| ID | stable within the page |
| What | path and symbol, route, table and column, flag, or stored artifact |
| Replaced by | the current implementation, or the plan row that will deliver it |
| Still used by | consumers that keep it alive, each with its source |
| Removable when | a condition someone can check (a flag at 100%, a minimum client version passed, zero rows, a date) |
| State | in use → removable → removed, with the date and the deletion record |

- Establish consumers from evidence before marking a row removable: actual callers,
  clients on older versions, scheduled jobs, stored data, external links. "No one seems
  to use it" is not evidence.
- Size, age and ignore status never grant removal authority
  ([maintenance](maintenance.md#inventory-storage-without-cleaning-it)). Protected
  retention overrides a satisfied condition.
- Removal is an ordinary reviewed change with the project's deletion record and focused
  checks. The ledger never wires deletion into a hook, gate or agent startup.
- An opt-in structural check may require that a row not yet removed names something that
  exists, and that a removed row names something absent. That proves the bookkeeping,
  not that removal was safe.
- When the plan row that replaces something reaches deployed and the condition holds,
  move the retirement row to removable in the same change. When the removal lands, close
  both.

## Make it reachable at task start

The sections only help if the task entrance shows them. When a task selects a page, the
first bounded response should include its status line, its open plan rows and its
retirement rows. When a task names files, any retirement row that lists one of those
files should appear before the edit: the agent learns that the file is scheduled for
removal and what replaces it, instead of improving code that is about to go.

Generate one index of all plan rows and one of all retirement rows, removable items
first. These indexes are the reclamation plan. They are projections; the rows on the
pages remain the only source.

## Anti-patterns

- A typed percentage, or a percentage without its counts.
- Treating a full completion record as acceptance.
- Counting unknown, pending or not-assessed as done.
- One blended score for a page or for the whole wiki.
- Marking something removable because it is old or large.
- Deleting because the ledger says removable, without re-checking consumers at that time.
- A plan document that the owning pages do not link, or plan rows that restate current
  behaviour after delivery.
- A plan that is a chronological log: task rows with no requirement, requirements with
  no acceptance, and no diagram of what waits on what.

## Minimal shape

```text
> Status: completion 5/8 reviewed (2 gaps, 1 to verify) · debt 3/5 closed · plan 1/3 deployed · retirement 2 waiting (1 removable) · verified <date> <revision>

## Plan
<!-- pws:plan -->
| ID | Requirement | Acceptance |
(design decisions and at least one diagram)
| ID | Outcome | Requirements | Lands in | Depends on | State | Evidence |
<!-- /pws:plan -->

## Retirement
| ID | What | Replaced by | Still used by | Removable when | State |
```

Adopt the shape in the project's own language and native representation
([native wiki adoption](native-wiki-adoption.md)); the column meanings matter, not the
headings.
