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

**Trace each task.** For every task you add or change, write down before its code is
written how it will be shown to work and where it joins the work: the scenarios it must
make true, the check written first, and the stage and gate. Rows written before a plan
used this form may lack it until they change. Add a scenario table:

| Column | Content |
|---|---|
| ID | `S-1`, `S-2`, … stable within the page |
| Requirement | the one `R-` row the scenario illustrates |
| Scenario | one concrete case: `Given … when … then …` (假如…当…那么…) |

and three columns to the task table:

| Column | Content |
|---|---|
| Scenarios | the `S-` rows the task must make true |
| First check | the test or check written before the change, by name; once the task is in source, followed by where it failed first and where it passed: `` `name`: failed at <revision>, passed at <revision> ``. Where it failed may be written as soon as it has |
| Stage and gate | `current stage` or `next stage`, then `; gate:` and what must pass before it merges |

The headers may also be written 场景, 先写的检查 and 阶段和门. A scenario is narrower than
acceptance: acceptance states the rule, a scenario one case of it with real values.
`check` reads them and lists, under each plan's `trace`, the tasks traced, the tasks with none of the
three (`untraced`) and what is `missing`: a task with only some of them or naming a scenario the plan
lacks, a scenario that names no requirement of the plan or is not one `Given … when … then …` case,
a check without a name (a placeholder such as TBD is not one), a landed task without where its check
failed and passed, a task not yet landed that records where its check passed, a stage not written
`current stage` or `next stage` with its gate, a trace column named twice, and a scenario ID written twice. A cell outside the plan
subset is reported once, among the plan's problems. So is a header cell outside the subset that GitHub shows as the name of
one of these columns, such as `**Scenarios**`: that column is then not read, and no task is said to lack what stands in it.
It traces no task by itself, and beside a column of the same kind whose name is read it counts for nothing. Whether a scenario's values are real is left to the
reader. It only reports: `ready` and the exit code do not depend on it, so a plan without these columns
passes as before.

**Record what the check taught.** The check of a task, or trying out what it built, often shows a case
nobody had written down. Write one row or more for each landed task with a trace, also when nothing changes:

| Column | Content |
|---|---|
| ID | `F-1`, `F-2`, … stable within the page |
| Task | the task whose check or trial showed it: `T-1`, or `Task 1` for a task written as a heading |
| Finding | what it showed |
| Feedback | `none`, or one thing that does to which rows: `add S-2`, `tighten R-1`, `loosen R-1, S-2`; write another row for a second one |
| User | the day the user agreed, as `2026-01-31 agreed`; only `loosen` needs it |

The headers may also be written 任务, 验证中发现, 反哺 and 使用者, and in the cells 不反哺, 补充, 收紧, 放宽
and 同意. Any table with a column headed Feedback or 反哺 and rows `F-n` is read. `check` adds to
`missing`: a landed task with a trace that no row names, a row that names no task of the plan, has no
finding, or says neither `none` nor what it does to which rows, a row that names a requirement or scenario
the plan lacks or loosens one without that day, a feedback column named twice (that table is read no
further), and a feedback ID written twice. Whether the decision is right, and whether the user did agree, is left to the reader.
A plan with several tasks may add a column Impact: see [two levels](page-status.md#two-levels-the-project-and-the-task).

````markdown
<!-- pws:plan -->
| ID | Requirement | Acceptance |
|---|---|---|
| R-1 | An order total survives a page reload | WHEN the page reloads THEN the total shown equals the saved total |

| ID | Requirement | Scenario |
|---|---|---|
| S-1 | R-1 | Given a saved order of three items totalling 42.00 when the page reloads then the total shows 42.00 |
| S-2 | R-1 | Given the order was saved here at 42.00 and then in another tab at 50.00 when this page reloads then the total shows 50.00 |

```mermaid
flowchart LR
  T1[T-1 read totals back] --> T2[T-2 newer total wins]
```

| ID | Outcome | Requirements | Scenarios | First check | Stage and gate | State | Evidence |
|---|---|---|---|---|---|---|---|
| T-1 | Totals are read back from storage | R-1 | S-1 | `test_total_survives_reload`: failed at a1b2c3d, passed at e4f5a6b | current stage; gate: tests and review | in source | e4f5a6b |
| T-2 | A newer total from another tab wins | R-1 | S-2 | `test_newer_total_wins`, written first | next stage; gate: tests, review and a two-tab trial | proposed | |

| ID | Task | Finding | Feedback | User |
|---|---|---|---|---|
| F-1 | T-1 | Nobody had written down what shows after another tab saves a newer total | add S-2 | |
<!-- /pws:plan -->
````

### What the rows of a plan lack

A plan of the right shape can still leave things open. `check` lists them under each plan's
`gaps`, one line each, and only where it is sure:

- an acceptance with a clause that is neither `WHEN … THEN …`, one of each with words
  after it, nor `WHEN … THE … SHALL …`, all written in capitals. A second `WHEN` starts
  another clause, and each clause is asked by itself. Before the first `WHEN`, words up
  to a colon are no clause (the colon of a time or ratio, as in `10:30`, ends none), and
  neither is what only counts the clause after them. A counter is made of parts joined
  by dots or hyphens, with a number among them where there are several. Each part is one
  character, a Roman numeral of up to four letters, a number with at most four
  characters before it and one after it, or a label of at most four characters without
  a digit whose number follows, with nothing between them but parts of one character
  and Roman numerals: `1.`, `(a)`, `①`, `AC1`, `AC1a`, `AC-1.2`, `AC-A-1`, `R1-AC1`,
  `一、`, `第三条`, `步骤一` and `Acceptance: 1.` are counters. 零 and 一 to 十 and 百 count
  as numbers. Any other word there is a clause: one that holds a numeral with two
  characters after it, as 同一用户 does, one written right after its counter, as in
  `1.Rows`, a longer name such as `ORDER-12`, and a measure such as `200ms`. A short
  condition with a number in it, such as 失败3次, has the shape of a counter and is
  passed over;
- a placeholder left in any cell of a row with an ID `R-n`, `S-n` or `T-n`, or of a
  feedback row `F-n`: TBD, TBA or TODO in capitals, 待定 or 待补 with no letter, digit or
  character right after it, or an ellipsis (`…` or three dots) in a cell that holds
  nothing but ellipses and dots, as `……` does. Other forms are left to the
  reader: an ellipsis among other words mostly shortens a text or joins the ends of a
  range, `3 todo` counts tests, 待定项 names a thing, and a mark that is one part of a
  name, path or date, as in `tests/todo2.py`, is none. A mark inside a code span is
  listed like any other. A state column is not searched: a page may have states of its
  own, TODO among them;
- a requirement in a table with an acceptance column, or a scenario, that no task names,
  unless it is dropped or the scenario's requirement is. A state that starts as a known
  one and goes on in a way that is not read, as in `dropped/merged`, may say dropped too,
  so its row is not asked for. A dropped task names nothing, and
  a range such as `S-1 to S-3` names only its two ends, so write each ID. Requirements are
  asked for only where every task row has its requirements read, scenarios only where a
  task, dropped or not, has a scenarios cell and none of those of a task that is not
  dropped is left unread or under a column named twice;
- a scenario that writes `when` more or less than once, or one in Chinese that writes 假如
  or 那么 more or less than once. 当 is not counted: it is also part of words such as 当前;
- a revision of a first check that no commit in the history of the checked-out commit
  starts with, or that several start with, and a failure that is not before its pass. A
  commit left on a branch that was squashed or never merged is not in that history, so
  record the revisions as the checked-out branch holds them. Commits are read as the
  repository stores them: one that only `git replace` joins to the history is not in it.
  A first check that says twice where it failed is not looked up, which `unchecked` says;
- in a marked plan, a scenario a task names that the plan at the task's failing revision
  did not hold, in any words and under any number, unless a feedback row of that task
  adds it (`add S-3`). A scenario whose number stood then, in whatever words, is left to
  the reader, and a dropped task is not asked, nor one whose state may say dropped. The
  two plans are compared only where that
  is sure, and `unchecked` says when they were not: the page marked one plan then, read
  whole, and marks one now, counted as `check` reports them (a marker left open is a
  plan, so is a marker line `check` cannot read, and one opened again inside a plan is
  none); every line of the page then that is a plan marker was read as one, since one in
  a code block, or indented as code is, may still mark a plan where the page is shown;
  that plan held the task, under its
  number or with the same words in its second cell, unless that cell stands under a
  column the plan is read by, such as the state, or another task of either plan has the
  same words there, as an owner would be; it shares at least one requirement or scenario
  with the plan of today, word for word and in a row that says something, which an empty
  cell, a dash or a cell with TBD in it does not (TBD shown as an example, in 「 and 」, is
  no placeholder), since a task of that number is in many plans; and every
  scenario it held stands in a row today, word for word. A scenario is the one it was by
  its words, whatever number or requirement it stands under now. Where one of then is in
  no row word for word, a scenario under a new number may be that one in other words,
  also when its old number is a row today: a new row may have taken the number.

Text between 「 and 」 is an example and is not read: write 「TBD」 to show the word, not to
leave it. `unchecked` appears only when something was not looked at, and says what and
why. No gap is listed while a marked plan holds lines outside the subset (its `problems`),
a picture whose file is missing among them: what a row that was not read lacks cannot be
told. The entry `check` reports for a marker line it cannot read, or for a closing marker
without its opening one, has `gaps` and `unchecked` in the same way. Revisions are looked
up only when a task records one, and then only in a Git checkout that holds its whole
history and whose checked-out commit holds the page as a file, not a folder of that name;
when Git does not list what that commit holds, none is looked up either. Git is the program a
folder of `PATH` holds, started by its whole path, which on Windows names its drive: a
program of that name in the folder `check` runs in is not started unless `PATH` names that
folder so. One run of `check` gives Git 15 seconds for all of it, the walks that ask
which commit is before which and the questions that ask why Git refused included. What was found
before they ran out stays listed, and a Git that does not hand back its answer is given
up on a second later. The page at each failing revision costs two questions: a plan in
which 150 tasks each record another one took 10 seconds on Windows. `gaps` and
`unchecked` only report: `ready` and the exit code do not depend on them.

### Mark the plan so `check` reads it

Put `<!-- pws:plan -->` before the plan and `<!-- /pws:plan -->` after it, on a page a
route cites. `wiki.py check` then reports `plan_sections` and fails until the plan has:

- at least one requirement row (`R-n`), each with acceptance criteria in a column headed
  Acceptance, Acceptance criteria, 验收 or 验收标准;
- at least one diagram: a Mermaid block that is not empty, or a picture file shown on a
  line of its own (see below);
- at least one task row (`T-n`) whose column headed Requirements, Requirement, Reqs, 需求
  or 关联需求 names a requirement of the same plan (an ID such as `R-2`, not joined to
  other letters, digits or hyphens; a link's text counts, its target does not), with a
  state from the list above (or 提议, 已接受, 已入源码, 已部署, 已验证, 已放弃) in a
  column headed State, Status or 状态, and evidence in a column headed Evidence, 证据 or
  依据 once deployed or verified.

A header is matched whole, ignoring case and a note in parentheses, so "Evidence
required" is not the evidence column; a table that names the same kind of column twice
is reported. A state starts its cell; a note may follow after a space or punctuation, as
in `verified (2026-12-10)` or `提议，等批准`, but `proposedish` is not a state. The row
ID is the whole first cell.

#### The plan subset

Inside the markers the check reads a small subset of GitHub Markdown and reports anything
else with its page line, instead of guessing how GitHub shows it. GitHub reads many forms
differently from how they look: a line under a table becomes a row, a definition
elsewhere on the page turns `[ ][x]` into an empty link, a comment hides the rows after
it. A check that reads such a form wrongly can pass a plan GitHub shows broken, so the
subset leaves them out:

- **Blocks.** Headings written with `#`, paragraphs, flat lists, tables, code blocks
  fenced with backticks, and an image on a line of its own. Every line starts at the
  first column. Tabs are reported outside code blocks, and form feeds and vertical tabs
  anywhere outside a code block's body.
- **Blank lines.** Leave a blank line between any two blocks: text and a table, a
  heading and a table, a list and text. Lines of one paragraph, items of one list and
  rows of one table follow each other directly. The opening marker follows a blank line,
  or a heading that itself follows a blank line or starts the page, so that no block
  GitHub opens on the line before, such as HTML after a thematic break, can hold it. The
  closing marker needs no blank line before it.
- **Not in the subset.** Block quotes, HTML, comments other than the markers (in
  headings too), `~~~` fences, fences of more than 255 backticks, indented code,
  thematic breaks and `=` or `-` underlines, reference definitions, and a line or list
  item starting with `[` that is not a link.
- **Lists.** Each item is one line starting with `-`, `*`, `+` or a number and `.` or
  `)`, with one kind of marker per list. An item holds text, not a heading, a quote, a
  table row, a code block, a checkbox or another list, so its text may not start with
  `# `, `>`, `|`, `<`, three backticks or tildes, or a list marker.
- **Text.** Paragraphs and list items feed no check, so their inline Markdown is free,
  apart from comments. An image inside text is not a diagram.
- **Tables.** A header row, a delimiter row and data rows, each starting and ending with
  `|` and holding the same number of cells, at most 100. Write a pipe inside a cell as
  `\|`.
- **Cells.** Plain text, code spans closed in the cell (with at most 80 backticks on
  each side, as GitHub reads them), and inline links such as
  `[text](https://example.org/x)`, whose text is plain or code and whose target has no
  spaces, parentheses, angle brackets or backslashes, and no title. Reported in a cell:
  emphasis (`*`, `_`), strikethrough (`~`), math (`$`), HTML or any `<`, character
  references such as `&amp;`, backslashes other than `\|`, images, and any other
  bracket. Since a cell holds no reference link, definitions elsewhere on the page
  cannot change it. Put `*`, `_` or `$` inside code when a cell needs one. A code span
  loses one space at each end, as on GitHub, so ``x` R-1 ` `` shows `xR-1` and names no
  requirement. A cell that shows only white space, control characters, or characters
  Unicode marks as ignored in display (such as U+034F), in code or a link included, is
  empty.
- **Diagrams.** A code block whose info string begins with the word `mermaid` and whose
  body is not empty. The check reads it as a diagram candidate and does not check that
  the Mermaid is valid. Or a line holding only an image, `![alt]` directly followed by
  `(path)`, with plain alt text and a path relative to the page: written with `/` and
  the exact case of each name, ending in `.png`, `.svg`, `.jpg`, `.jpeg`, `.gif` or
  `.webp`, with no scheme, query, fragment, spaces or parentheses. The path is resolved
  by name, as a browser resolves it, and may use `..` but not `.` and not leave the
  repository. The file must be a regular file, not a Git LFS pointer, and no folder on
  the way from the repository root, the page's own included, may be a symbolic link or
  junction. This proves the picture is in the repository, not that its content is valid.
- **Markers and lines.** The markers start at the first column. Lines end only at a line
  feed or a carriage return.

The project-wiki repository's tests hold 102 sample pages of tables and diagrams as
GitHub's renderer showed them. On the 20 written inside the subset the check reads the
same tables GitHub shows and no more diagrams; three show an image inside text or a
list, which does not count. The tests also hold 4,367 random plans whose rendering on
GitHub breaks a rule (an empty acceptance or evidence cell, an unknown state, an
untraced task or a missing part). The check fails every one: 4,359 for a form outside
the subset, and on the other eight it reports the rules GitHub's rendering breaks. The
comparison covers these samples; a form they do not include is not proven.

A marker counts only on a line of its own outside code and outside an HTML block; a
second opening marker before the closing one, and a closing marker with no opening one,
are problems. Any other line holding only a marker is reported too, unless it is in a
code block that follows a blank line or starts the page: the check does not follow every
way GitHub opens and ends a comment or an HTML block (a code span across lines can hold
a `<!--` that GitHub shows as code, and HTML after a thematic break can hold a line of
backticks). Keep markers out of HTML and comments, and show an example marker in a code
block after a blank line. A heading named Plan, Roadmap, 计划, 规划 or 路线图 whose section
holds no marker is listed under `unmarked`, enclosing headings included; it does not
fail the check. Plan headings may be written with `#` or underlined with `=` or `-`; an
underlined heading inside a list item is not listed. The check reads shape only; whether
the plan is right stays a review.

### A plan kept in the project's own wiki

A project that already keeps its stage plans in its own wiki, for example one file per
stage with a heading per task as the Superpowers writing-plans skill writes them, need
not move them or add a marker. Name each page in the manifest instead:

```json
"plans": [{"page": "specs/007-export/plan.md"}]
```

A page is named once, by a project-relative path ending in `.md`. `check` then reads the
whole page and never changes it. The reader reads the page's top level only.

**Ordinary forms.** On a page written only in the forms below, the reader reads each
task and `T-n` row GitHub shows at the top level, and no task, row or label GitHub does
not show there. It reads each label too, except one given again and one that follows a
heading inside a quote or list item, and a note says so. It names the tasks, rows and
labels inside a quote or list item:

- paragraphs, and headings written with `#` or as one line underlined with `=` or `-`.
  `Task N` itself is plain text, with a space, a colon or the end of the line after it;
- plan tables in the subset above, with `|` at both ends of each row;
- the labels below, each on a line of its own;
- bullet and numbered lists, steps to check off included, with what belongs to an item
  indented to its text;
- quotes with `>` on each line, and fences closed by the same marker.

Text in these forms, a label's value included, is written as in a cell of the subset
above: plain text, code and inline links, each closed on its line. A link's target is not
empty, has no title and holds no white space, backtick, `\`, `(`, `)`, `[`, `]`, `<` or
`>`; any other character may stand in it. Elsewhere `*`, `_`, `~`, `$`, `<`, `\`, `[` and
`]` stand only in code. Three things differ from a cell: code has one backtick on each
side, holds none and does not touch other code; a web address stands only as a link's
target, or in code outside a link's text; and outside labels and tables, text may also be
set in `*` or `**`, closed on its line. No line of text, and no item's text, starts with the marker of
another block, or with a `[` whose first `]` has a colon after it, as a link reference
definition does. An emoji name such as `:x:`, for which GitHub shows a picture, is read as
written.

Each block starts at the first column, or at the text of the item that holds it, with a
blank line between it and the next block; the items of one list, and a list nested in an
item, may follow without one. This page is written in ordinary forms only; `check`
reads five tasks on it:

````markdown
# Export, stage 4

> The reader of stage 3 stays as it is.

| ID | Requirement | Acceptance |
|---|---|---|
| R-1 | The report is written to a file | WHEN the export ends THEN the file holds each row |

| ID | Requirement | Scenario |
|---|---|---|
| S-1 | R-1 | Given 2 rows, when the export ends, then the file holds 2 rows |

| ID | Outcome | Requirements | State |
|---|---|---|---|
| T-1 | The file format is agreed | R-1 | in source |
| T-2 | The old export is removed | R-1 | proposed |

### Task 1: Write the rows

**Scenarios:** S-1
**First check:** `test_writes_rows`, written first
**Stage and gate:** current stage; gate: tests and review

- [x] Write the failing test
- [ ] Write the rows
  - one line per row

### Task 2: Show where the file is

**Scenarios:** S-1
**State:** proposed

1. Print the path:

   ```text
   ### Task 9: an example in a fence, not a task
   ```

- [ ] Write the failing test

Task 3: Name the file
---------------------

**First check:** `test_names_the_file`, written first

- [ ] Write the failing test

## Not in this plan

Nothing else.
````

Any other form, such as HTML, comments, footnotes, reference definitions, character
references, backslash escapes, indented code, tabs and any other white space than a
space, characters that take no room, or blocks without a blank line between them, is read on a best effort: the rules below say
what the reader does with it, but on such a page it may leave out a task without a note,
or read one GitHub does not show. Write a plan you want read for certain in ordinary
forms, and compare the number of tasks `check` reports with the page.

The reader takes these from the page:

- **Tasks.** A heading at the top level that starts with `Task N` or `任务 N`, written
  with `#` or underlined with `=` or `-`, opens a task; N may have points, as in `Task 1.2`. Any text may follow the number,
  as in `任务 1实现`, but directly after it a letter that has a capital or small form, any
  Latin letter, a number sign such as `²`, a combining mark or `_`, as in `Task 1a`,
  makes it no task. The task runs to the next heading of its level or above, so a deeper
  heading stays inside it. A task opened under a deeper heading ends there too, and the
  task around it goes on after it. The `T-n` rows of a plan table are tasks as well. A
  task heading written with code, emphasis, a link or a character reference, such as
  ``### `Task 1` ``, is named and not read. A link reference definition is not part of
  an underlined heading's title, also one that runs over lines.
- **Labels.** In a task, a line of a top-level paragraph written `**Label:** value` or
  `**Label**: value`, with white space before the value, gives one item of its trace:

  ```markdown
  ### Task 2: The newer total wins

  **Scenarios:** S-2
  **First check:** `test_newer_total_wins`, written first
  **Stage and gate:** next stage; gate: tests, review and a two-tab trial
  **State:** proposed
  ```

  The labels may also be written 场景, 先写的检查, 阶段和门 and 状态. Their values are
  written as in the columns above. A label given twice keeps the later value.
- **Tables.** A plan table is a table at the top level that does not continue a
  paragraph's text and follows the plan subset: each row, header and divider included,
  starts and ends with `|`, and every row is one the subset reads. Requirement and
  scenario rows are read from plan tables too.
- **Steps.** A list item written `- [ ]` or `- [x]`, with text after it on the line, in
  a task is a step to check off, as GitHub gives it a checkbox.

Nothing inside a quote, a list item, a footnote, HTML, a comment, a fence or indented
code is read, including a line that continues a quote, a list item or a footnote without
its marker or indent. A footnote, `[^name]: text`, also holds the lines under it
indented four columns, and GitHub shows it at the end of the page, not in the task it is
written in. A line in a table is not a label. Inside a paragraph the reader follows only
code spans, links, brackets, tags, comments and autolinks written in a plain form on one
line; after any other backtick, `[` or `<` that a later one, `]` or `>` may close, it
reads no label in the rest of the paragraph, since GitHub may hide or show it. Nor does
it read a label in a link reference definition (`[name]: target "title"`), or after a
start that looks like one and is none.

`check` lists each such page under `plan_sections.declared`: its number of tasks, its
`trace` as above, and `notes`. Each note names a line the reader left unread where GitHub
may show something:

- a heading, task heading, task label or `T-n` row inside a quote, list item, footnote,
  HTML, comment or indented code, or an `F-n` row of a feedback table inside a quote, list
  item or footnote (in a quote, list item or footnote, a `T-n` row only in
  a table there or on a line a delimiter row follows: elsewhere a `|`, also one in a link
  target, parts no cells), or a label in a definition or after such a form left
  open in its paragraph; in HTML, a block or a tag in a heading, paragraph, table row,
  quote, list item or footnote, each heading tag `<h1>` to `<h6>`, also written over
  lines or left unclosed, and each line whose text shows an ID, also written with a
  character reference or a tag inside it: any in an HTML block, elsewhere one after a
  table cell's tag `<td>` or `<th>`. HTML is not parsed further, so a heading tag inside
  an attribute or comment is named too, and stops reading as below. An element or
  comment HTML leaves open, such as a `<div>` or `<pre>` without its end tag, can wrap
  or hide the Markdown after it on GitHub; the reader reads that Markdown by its own
  blocks;
- a task heading written with formatting, or with a character reference, a character that
  takes no room or white space other than a space or tab in `Task N`, such as
  `### Task&nbsp;1`;
- a heading whose task number goes on as a word, such as `### Task 1a`;
- a row whose ID holds a character that takes no room, such as a zero-width space or a
  control character, which GitHub drops or replaces;
- a label written in another form, such as `__First check:__` or `**First check:**x`,
  with any other formatting, such as `***First check:***`, over up to three lines, or
  after a `<br>`; text such as `First check: x` without formatting is no label and is
  not named, nor is code that goes on after the colon, such as `` `state: done` ``;
- a label given twice;
- a label's value, or a cell of a row whose first cell shows an ID, outside the plan subset,
  or such a cell in the header of a feedback table, whose column Task, Finding, Feedback or
  User is then left unread, or in the header of a table with `R-n`, `S-n` or `T-n` rows
  where GitHub shows it as the name of a column the plan is read by, which is then not
  read (see the trace columns above);
- a row that shows an ID in a table that is not a plan table, or in the header of any table;
- a page that no longer exists, or one that holds a NUL character, which GitHub shows as
  plain text and the reader does not read.

After a heading inside a quote, list item or footnote, a heading written in HTML, or a
task heading written with formatting or a number that goes on as a word, no label or
step is read up to the next heading of its level or above that the reader reads, or the
next task heading it reads, since the task a label belongs to is unknown; the note says
so. A heading in indented code, also inside a quote, list item or footnote, is an
example and stops nothing. Code in a fence, also one inside a quote, list item or
footnote or one nested in them, is an example: it is not named, and a step in it is not
counted, nor one indented four columns or more past the content of the deepest list item
open around it. The reader may see less than GitHub shows. Tests hold it against the
page in ordinary forms above, against 27 pages that put one ordinary text each after
task numbers, around and in labels, and in quotes, items and headings inside them, and against 1400 generated
pages as GitHub renders them, built from the forms this section names and from forms
reviews found: on those pages it reads nothing GitHub does not show under that task, and
names every task heading and `T-n` row GitHub shows that it leaves out.
Another test does the same for 2400 labels, task headings and IDs among random
backticks, brackets, tags and other inline marks, after text like a link reference
definition or a footnote, or in HTML cells and headings, for labels written with such
marks inside them, for underlined headings over lines in quotes, list items and
footnotes, and for steps in quotes, list items, footnotes, code and HTML nested at
random, which it counts where GitHub shows one and nowhere else. The limits GitHub sets
on one line or name are followed (nested blocks, parentheses in a target, the length of
a label); those on a whole table, 65535 columns and 524288 cells filled in for short
rows, are not. Markdown has forms no test holds, and outside the ordinary forms the
reader promises nothing about them. It only reports: `ready` and the exit code do not depend on it, and the shape a marker asks
for (acceptance criteria, a diagram) is not checked there. To have the shape checked,
mark the plan on a page a route cites.

`check` lists a named page's `gaps` too (see What the rows of a plan lack), from the rows
of its tables and from the revisions its tasks record, tasks written as headings
included. It asks less than of a marked plan. Whether a task names each requirement and
scenario is asked only where the reader left no line of the page unread, which
`unchecked` says otherwise, and each requirement only where every task is a table row.
Whether one names each scenario is not asked either where a Scenarios label under a task
heading is empty, or is followed by a line that is neither blank, a label nor a heading:
what it names may go on there, and `unchecked` says so. A label under a task heading is
not searched for placeholders, and the page at a failing revision is not compared. A
page that does not exist has no gaps, and `unchecked` says that nothing was looked at.
`adopt` lists no gaps and starts no Git process for this.

`wiki.py adopt` lists, under its item `plans`, the pages in the documentation
directories it reads (`--docs DIR` names others, such as `specs`) that hold a plan the
manifest does not name and carry no plan marker: a page with `T-n` rows, also in a
table's header or in a table inside a quote, list item, footnote or HTML but not in
code, or with task headings of which at least one holds a step to check off (`- [ ]` or
`- [x]`), also in a quote or footnote or after a heading that stops reading, as long as
the task has not ended, or with a task heading inside a quote, list item, footnote or
HTML or written with formatting or a number that goes on as a word on a page that holds
such a step, also in a quote or footnote. A record kept per task, such as rulings under
`Task N` headings, holds no step and is not listed. `adopt --write` names the pages it
lists under `plans`, and changes none of them.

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

## Two levels: the project and the task

Use this for a plan whose tasks share requirements or depend on each other. The project and each task
go through the same four steps, and hold different things. Two levels are enough; add no third.

| Step | Project | Task |
|---|---|---|
| Specification | goals, trade-offs, shared rules, the interfaces between tasks | one requirement and its acceptance |
| Scenarios | a use that crosses several tasks | one behaviour |
| Check first | an acceptance of the stage, which passes once all its tasks have landed | one check that fails first |
| Plan and gates | order, dependencies, parallel work, budget, release | the steps and the gate of one task |

Between them stands an agreement. The project tells a task what to guarantee, what it may rely on and how
much it may spend; the task returns the evidence of its checks and whatever it found that concerns others.

**When a new request arrives during a task**, change no source yet. Ask in this order, and write the answer into the plan first:

1. Which requirement of the plan does it belong to? None: go to the project. Add the requirement, its
   scenario and a task of its own, and decide the order there. The task in progress keeps its scenarios.
2. Would it stop a task that depends on this one from working as before? Yes: go to the project.
3. Can the acceptance of the task in progress pass without it? No: add it to that task as a scenario.
   Yes: open another task, and let the project decide the order.

A request that does what the first line of the next table names, such as loosening an acceptance, goes to the project
whatever the three questions answer. If a request that goes to the project gets a feedback row, its impact is `return to
the project` with the requirement it adds or changes.

**When a task finds something**, take the first line that fits:

| Impact | When | What to do |
|---|---|---|
| Return to the project | an acceptance or a scenario is loosened; more is asked of input or of another task; an interface or shared rule changes so that dependants stop working as before; two requirements conflict; a premise fails or the user was misunderstood; the fifth round of review has not passed; release, permissions or what is public are touched | stop, and change the requirement, decision or task in the project's plan first; ask the user where the decision is theirs |
| Notify | a requirement or scenario changed, and a task that has not landed serves the same requirement or depends on this task | carry on; look at each of those tasks and write down whether it changed |
| Stay in the task | anything else, such as a change of the implementation alone | carry on |

If another task relies on behaviour nobody wrote down, write it down as a scenario of the task that provides it first;
then the line for Notify applies.
What returns to the project notifies the affected tasks as well.

Record it in the feedback table, in a column headed Impact (or 影响), in one of these forms:

| Form | 中文写法 |
|---|---|
| `stays in the task` | `留在任务` |
| `notify T-6 (changed), T-7 (no change)` | `通知 T-6（已改）、T-7（不用改）` |
| `return to the project R-1, D-3`, with `; notify T-6 (no change)` after it where tasks are affected | `返回项目 R-1、D-3；通知 T-6（不用改）` |

`(changed)` says that the row or the scenarios of that task changed because of this. For a loosened scenario name its
requirement after `return to the project`; where nothing but the task is in question, as after the fifth round of review,
name the task. The column Feedback names requirements and scenarios only: where only a decision or a task changes, write
`none` there and the decision (`D-n`) or task here.

`check` does not judge this column yet, so the reviewer compares it with the plan. Like any cell of the row it is read
for placeholders and for text outside the plan subset.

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
