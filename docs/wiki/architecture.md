# Architecture

> Reviewed: 2026-11-22 for opt-in section reviews in wiki-helper; 2026-11-17; saved current-section view in task-views only. 2026-11-16: narrow packet text, capture record text, qualified history boundaries and text_page line-boundary parts in task-views/bounded continuation only; other sections retain their earlier review scope.

These are module contracts read from code. All scripts use only the standard library.
The CLIs primarily print JSON; `wiki.py list`, non-JSON queries and the new
workflow preparation/reading views print text by default. Reported errors normally
exit 1; missing helper format exits 2 with adoption guidance. The two hooks exit 0 on their own errors once loaded (see their
summaries). Rationale and dated evidence live in
[collaboration-workflow.md](../../project-wiki/references/collaboration-workflow.md) and
[evals/reports](../../evals/reports/README.md). Start at [engineering-entry.md](engineering-entry.md).

## wiki-helper

`project-wiki/scripts/wiki.py` validates and navigates a project's route manifest.

- **Files**: two parts stand beside it in `pws/`. `base.py` holds what the parts share: the errors, checked paths, what one lookup keeps and the bounded Git queries. `plan.py` reads plans, and `check` and `adopt` load it when they need it. `part` in `wiki.py` loads both by their place beside it, so a project's own module of that name is not run and no bytecode is written there. A name shared by both is patched in the module that calls it: `history_git` in `wiki.py` for file history, in `plan.py` for the plan's revisions. `evals/command_comparison.py --before REV --after REV` runs the same commands with two versions of the helper and lists every answer that differs; use it for a change that only moves code.

- **CLI**: `query|task|list|audit|build|check|evaluate|find|status|eval|review|context`, and `adopt`, which does not need a manifest (see [existing-wiki-adoption](#existing-wiki-adoption)). Missing this helper’s manifest returns exit 2 and a next step that names `adopt`, without invoking a native router or creating a manifest. A malformed existing manifest still fails. Every command takes `--root PATH` (default: cwd). `query QUESTION [--limit {1..5}] [--brief] [--json]` (limit defaults to 2); `--brief` answers with each route, its sections and the file and line of each source; reuse lines and the notice that more routes matched stay, the route's rules, contract and checks are left out. `task [TASK_ID]`. `evaluate --tasks PATH`.
- **Terminal CLI (v0)**: optional `find QUESTION [--json]` returns route owner and evidence only when the audit and on-disk index are current and a unique candidate resolves. `status` reports that source-only gate by default; opted-in rule reviews additionally check their retained Git evidence, never installation or runtime state. `eval --tasks PATH [--ledger PATH.jsonl]` separates deterministic fixture reachability from supplied cold discovery and explicit use. The optional `required_routes` case field names exactly two required top-two routes; legacy `expected_routes` remains alternatives. Vetted ledger inputs, of class synthetic or public, or private where the manifest states the repository private, are strictly bounded and rejected whole on defects without echoing path or values. Probe validation requires a routing-agreeing cold discovery and both negative controls; it is not semantic proof. Time savings are not measured in v0. No telemetry, hooks, capture or network are involved.
- **Reading once**: within one `find`, `query` or `context` call, resolving routes resolves a cited path once, scans a page for its anchors once and reads a source file once, however many routes cite them; a file is taken as it was when the call first read it. This is kept for the calling thread only and dropped when the call ends, so the next command sees a changed file. Diagram checks (that a section holds its diagram, and its call edges), review checks and reuse rules read and scan on their own.
- **Name matches**: `find`, `query`, `context` and `evaluate` order routes by their id, title and aliases. A whole alias found in the question adds 10 points and a tenth of its length, up to 3 more. Each question word that a route names adds between 1 and 2: 1 when every route names it, 2 when one route does, scaled by the logarithm in between. Common words (`COMMON_WORDS`, the list unverified candidates also drop) count for nothing as single words, but still inside a whole alias. A question word also meets a route word without one English ending (`ies`, `ing`, `ed`, `es`, `s`) when what is left has four letters or more, so "builds" meets "build"; route words are taken as written, so "book" never meets "booking". An ASCII word that only stands apart because Han text touches it counts only through a whole alias, without other forms. ASCII letters or digits joined by a hyphen in the question also read as one word for whole ASCII aliases (Han text is not joined), so "pre-push" meets the alias `prepush`; the joined word adds nothing as a single word, and the words between the hyphens count as before. Each ranked route carries `match_alias`, true when its id, title or an alias appears whole in the question. A leader without one must be ahead by more than half a point, and every route within half a point of it ties with it; when a whole alias matched the leader, only equal scores tie, so a longer whole alias still wins. A tie makes `find` and a task's `context` select no owner; `query` still lists the tied routes in order, and `evaluate` counts the first of them.
- **No name matches**: when no route id, title or alias matches the question, `find`, `query` and `context` list at most three routes that share words with it, as `unverified_candidates` in JSON and as lines starting `unverified:` in text, each with its sections, the shared words and where they were found (name, rule, source, section, other). They are read from the manifest alone: two-character pieces of Han text (the basic block only) without a function character and ASCII words that start with a letter, have three or more letters or digits and are not common ones, with names in camel or snake case split into their words; a rarer word counts for more, a word in a name twice, and routes whose shares add up to the same are ordered by id. A long answer of `context` for such a task can be continued with its cursor like any other. Page text is not read and nothing is resolved; `find` stays not determinable and no source location is given.
- **Inputs**: `<root>/docs/wiki/routes.json` (`schema_version` 1 or 2; see [route-contract.md](../../project-wiki/references/route-contract.md)) and the source files and Markdown anchors it references.
- **Outputs**: `build` writes `docs/wiki/route-index.json` and `route-index.md`. With `"route_index": "live"` in the manifest, which this repository sets, `build` writes only `route-index.md`, a view of the manifest that names sources by file and symbol or needle and never by line, and removes a left-over `route-index.json`; `find`, `context` and `query` then compute positions when asked and never refuse for an old index. `build` and `check` print the audit report and exit 1 when the audit is not ready (nothing is written). Otherwise `check` reports `snapshot_stale` and exits 1 when the index is stale; for a live index that means the view differs from the manifest, is missing, or has a `route-index.json` beside it, each listed in `view_problems`. `audit` exits 1 when not ready. `query` exits 1 when a hit carries a warning. `evaluate` exits 1 below its thresholds.
- **Section review (opt-in)**: existing rule `review.section` selects its authored section; `source_ids` and `tests` select evidence. `review ROUTE RULE --revision FULL_COMMIT [--repository-url URL]` records only a baseline receipt in routes.json after checking selected committed bytes/bindings. `find` and `status` expose `needs_review`; `check --reviews` fails until an explicit current review is recorded. `build` cannot clear the baseline. Current locators and immutable Git evidence remain distinct. See the [canonical field and command contract](../../project-wiki/references/route-contract.md#opt-in-section-evidence-review).
- **Diagram review (opt-in)**: a declared diagram with `source_ids` opts in with `"review": {}`. `review ROUTE --diagram PATH --revision FULL_COMMIT` records a baseline receipt for the Mermaid blocks of its section and each cited source, verified against Git like a rule receipt. `check --reviews` reports `diagram_reviews` and fails while one needs review; `check --base-root` accepts a current receipt in place of an edit to the section. `status`, `find` and `context` show a diagram receipt that needs review and stay open. See the [diagram receipt contract](../../project-wiki/references/route-contract.md#review-receipt-on-a-diagram).
- **Review recovery** uses `navigation_gate` to show whether an opted-in route can navigate and `section_reviews.rules[].diagnostics` to show why a rule needs review and how to recheck it. Follow both diagnostics when both are closed. Use the resolved current and immutable historical locators to recover missing evidence. The CLI reports semantic validation as unverified. See the [public PR replay](../../evals/reports/2026-11-22-section-review.md#public-maintenance-replay).
- **Private information by visibility**: when the manifest holds a `repository` block, or `check` is given `--base REVISION`, `--snapshot` or `--visibility`, `check` loads `private_information.py` and reports `private_information`: the commits from the base to HEAD (or every tracked file of HEAD) read from Git with fixed read-only queries that share 30 seconds (the reading of what Git gave is not bounded), and one entry per place that holds a machine path, a private session link, a secret-looking string or a listed name, by kind, commit, file and line and never by its text; every other string of the `check` output that holds such a text is replaced by one fixed text. An entry, or a history that cannot be read whole, makes `ready` false. This repository states `public`. See [what `check` lists](../../project-wiki/references/repository-hygiene.md#what-check-lists-by-the-stated-visibility).
- **Structure agreement**: when the project has `.project-wiki/structure.json`, `check` loads `structure.py` and reports `structure_agreement`: what is wrong or missing in the base rules, areas and exceptions written there. With `--base-root` its `additions` lists the added files that lie in no area or in no form their area gives, found by the same `added_files` in `adoption.py` as `unrouted_additions`. It is a notice and never changes the result. This repository has one. See [the agreement](../../project-wiki/references/structure-agreement.md).
- **Pre-push command**: `python scripts/prepush.py` runs, in this repository, what CI's check job runs: `build`, failing when that changed a committed file; `check --reviews`; `check --base-root` against `origin/main` (or `--base REV`, or `--base none`), listing the routes it could not compare; both checks are told with `--base` where private information is read from: the remote-tracking branch `refs/remotes/origin/main`, as the checkout has it, while HEAD holds commits it does not, so that a line an earlier push added is still read, and on main itself the base revision; a check that fails for private information says so in one line with the count of each kind; the fixture project's `check` and `evaluate`; and both test suites (`--no-tests` runs the checks of the plan in their place, and the last lines then say that the suites did not run). Without `--base` it compares a branch that `origin` already has with that last push as well, because a rule can hold against `main` and still have changed since the last push. CI calls the same script with the pull request's base revision, or for a push the commit the push replaced; it compares the working tree even when HEAD is the base, and lists routes the base manifest does not have as not compared. It records no review receipt.
- **Never**: executes recorded commands or project code. Only `build` writes generated indexes and explicit `review` updates rule or diagram receipts; opt-in review reads use fixed Git object/revision queries, not project-supplied commands.

## existing-wiki-adoption

`wiki.py adopt` reads a project's existing Markdown pages in their own shape and
reports what the manifest form still lacks. The code is `project-wiki/scripts/adoption.py`;
`run_adopt` in `wiki.py` loads it and passes the helper's own functions in, so
page scanning, source resolution and scoring are the same ones `check` uses.

```mermaid
flowchart LR
    pages[Existing pages] --> read[read_page: citations outside fences]
    tree[Working tree] --> resolver[Resolver: path and declaration]
    read --> resolver
    resolver --> survey[survey: checklist and drafts]
    manifest[routes.json if present] --> survey
    survey --> report[JSON report]
    survey -->|--write only| write[write: create, append or follow]
    write --> manifest
```

- **Read-only by default.** Without `--write` no file changes. `--write` creates the
  manifest with a quality floor of 25, or appends routes for pages and files that had
  none when each draft meets the existing floor. Without `--follow-pages` an existing
  route is never altered.
- **Following pages.** `--write --follow-pages` adds, to each route adopt derived that
  has no review date and whose boundary is still word for word the one adopt wrote for
  its first page, a source for every declaration its page binds and the route lacks. It
  removes nothing and changes no other field. A route that does not resolve with the
  additions is named and left as it was; the others are written. The survey resolves
  the same candidates in one reading, so what it announces is what a write adds unless
  the write is refused as a whole. It was first written
  to stop at the first route that does not resolve; replayed
  on two steps of a real project's history that wrote nothing at all, because 2 of 172
  and 14 of 207 routes no longer resolved. Removal stays manual because the manifest
  does not record who wrote which source, and a diagram or rule may depend on one.
- **Whole-file sources.** A source may say `"whole_file": true` instead of naming a
  symbol or a needle. `resolve_source` checks the flag before it reads the file and
  gives such a source no line; `where` prints it as `path (whole file)` in every text
  output. The base comparison, the index and review receipts already treated a needle
  outside Python as the whole file, so a whole-file source reuses that boundary
  (`cited_digest`, `review_source_targets`). A reuse rule and a call edge still need a
  named declaration. `audit` counts whole-file sources per route apart from the others.
  `adopt` gives a citation whose line names only a file the state `whole_file`
  (`resolve_page`); a bare file name that resolves to exactly one file is a path, not a name to
  look for. `bound_sources` adds such files after the declarations a page binds,
  except files the page also binds by name, and `page_sources` keeps a new derived
  route within 150 sources, declarations first. Following a page (`lacking`) adds a
  whole file only when the route names that file as neither a source nor a test, and
  only while the route as written stays within 150 sources. A name that is not found
  never becomes the whole file.
- **Left out on purpose.** The root `left_out` lists files and directories, each with a
  reason, that no reader needs to find. `adopt` subtracts their code from `code-covered`
  unless a page or a route refers to the file, counts a citation that names only such a
  file apart in `citations-bound`, never derives or follows a whole-file source for
  such a file, and lists an entry that does neither. A citation
  of a file a route holds, as a source or a test, is not listed in either way. `check --base-root` leaves its files out of the unrouted additions. The loader
  checks its shape for every command.
- **Binding.** A citation becomes a source only when the named declaration is found
  exactly once in the cited file. A plain mention of the name counts only when the
  page itself wrote the binding (`path » name`, `path::name`); such a source is
  marked as a mention, because the line can be a use and not a definition.
- **Missing paths.** An unresolved path with a directory is listed as missing only
  when its first directory exists in the project. Others are kept apart as outside
  the project, with a total and, under `--detail`, the list. This came from a trial
  where sibling-repository paths and shortened paths made up almost all of the first
  version's missing list. The cost is that a path whose directory moved below
  another one lands in the lower-confidence list.
- **Index pages.** A page that binds more than 150 declarations gets no route.
- **Scope.** `--file PATH` limits the survey to pages that cite the file and offers a
  skeleton route from the file's public declarations when no page mentions it.
- **Output size.** The default answer carries counts and the first ten items of each
  list; `--detail` carries every citation and the full drafts.

- **Single sources.** `statement_candidates` reads every Markdown file for lines with
  strong single-source wording that name one implementation; `shared_exports` counts,
  for names exported once, how many other non-test files import them. Only candidates
  named with `--accept` are written, as routes with a reuse rule marked `derived_from`.
- **Duplicate notice.** `duplicate_notices` compares declarations added since a base tree
  with the implementations reuse rules name, by shared words in the two names, and
  `check --base-root` reports them as `reuse_notices` without changing its result.
- **Unrouted additions.** `unrouted_additions` lists the code files a change added that
  no route names as a source or a test and no `left_out` entry names; a file that only
  moved is not new, and the move is settled before routes are looked at.
  `check --base-root` reports them without changing its result, and says `incomplete`
  when a directory could not be listed. It shares `named_test_files`, `sources_of`,
  `left_out_names` and `as_listed` with the survey, so the two agree on what a route
  names.
- **Reuse rules in answers.** `reuse_matches` in `wiki.py` matches the question against
  reuse rules separately from route ranking and `query` prints up to three as `REUSE`
  lines, reviewed first.

What it does not do: derive rules or review dates, bind a citation that gives only
a path, read a project's own generated index, rewrite a route when its page later
changes (the `routes-follow-pages` item reports it), or record that a file is left
out on purpose. After the first `--write` the manifest is therefore a second
artifact that is kept in line with the pages by hand. Field-level description:
[routes derived by adopt](../../project-wiki/references/route-contract.md#routes-derived-by-adopt).

## File-first preparation and state reading

`workflow.py prepare` reuses the native `capture` validation and stores a
`prepared_reading` projection plus integrity digest. There is no new gate or
manifest: every requested file keeps all native owners and all omissions remain
explicit. `prepare` needs the original execution opt-in. Without files it saves the
native query (`query --json --files` with no paths, `impact: []`) so matched cards
and omissions are read through the bounded summary; its index prints that file owners
are unknown, not none. A later file-scoped request is a different request (new output,
one more native run); it is not merged into the query-only capture.
It records tracked/untracked selected changes without attributing authorship or
claiming pre-edit reading. New captures are transport-budget bounded. An identical prepare request may reuse its current existing output without native execution or rewriting; different/stale artifacts remain immutable. Other capture/packet outputs remain write-new-only.

A selected `.md` file under the configured Wiki root is saved as a reading page
without changing the native source-owner inventory. `prepared_reading.selected_wiki_pages`
records its source-relative file, Wiki-relative page and captured/missing status;
the compact index labels these as direct selections, not owner declarations.
Explicit history presence is shown separately from older top-level note counts;
moving a note into history cannot make the index claim there is no history.
Missing planned pages remain explicit and are not created. Existing native pages
are deduplicated, and snapshot-only views still use only saved text. Paths outside
the selected Wiki root are not inferred to be Wiki pages.

`context_reading.py` separates authored current-state sections, the first listed
verification note, older notes and explicit history. Ambiguous body qualifiers
are review candidates, never auto-promoted from Git ancestry. Explicit `Verification history`, `Review history` and `核验历史` headings are
also historical sections. This is an exact heading convention, not a semantic
classifier: a current product feature with an identical heading would also move
to the history view. Give such a feature an unambiguous heading. A trailing
verification note under a final history section belongs to that history. Quoted verification notes inside explicit history remain
there and cannot become the latest top-level verification note. Product headings such as "History editor" remain body content. All captured body/history text is
preserved for explicit reading; snapshots do not reopen live pages or invoke Git.

`show --capture` defaults to the summary; impact/feature show one complete native
record, page shows saved authored body, history shows older material. Long CLI text views are continued within 4000 UTF-8 bytes and 40 stdout lines; the exact NEXT command is bound to saved text and preserves view/path/section/format/snapshot mode. Large sections and Unicode single lines remain reachable. CLI budgets include Windows text stdout newline expansion and regressions measure raw bytes; CLI renderers opt into early_continuation; programmatic defaults retain footer-only continuation and explicit small-byte-budget compatibility, including long CI runner paths. Explicit JSON export remains complete. New views also accept a work
packet through its existing saved context. Legacy captures without prepared
pages have no invented page view. Live selected-source drift is historical data,
not current context. Caller-declared revision observations are not production
or capability verification. See [the command](../../project-wiki/references/collaboration-workflow.md#file-first-preparation).

## Bounded continuation, reuse and authored-state updates

`context_reading.text_page` emits an explicit character range and COMPLETE/PARTIAL
status, within 6000 UTF-8 bytes and 60 lines by default for programmatic callers. Every CLI
text part (prepare, show, show-state, locator, section outline) uses `workflow.cli_budget`:
`context_reading.CLI_TEXT_BYTES` 4000 / `CLI_TEXT_LINES` 40 measured on stdout, including
print's newline and the prepare REUSED prefix. A partial part repeats its exact continuation on
line 2 (`NEXT PART:`) and at the end (`NEXT:`), so a caller keeping only the first lines
(observed: `| head -45`) still sees it; a caller clipping to one line can still lose it. CLI stdout explicitly uses UTF-8/LF so Windows newline translation does not inflate the wire budget. A digest-bound cursor resumes the exact
saved view; text changes or a different capture/view/path/section reject the cursor.
A partial part first takes the largest prefix within both budgets, then ends after the last
`\n` in that prefix when the prefix holds at least one complete nonempty line and the shorter
part still fits; the cut is recorded as the cursor offset, so concatenated parts and
offsets stay exact. This applies to every text view (it is the one pager, not a capture-only
seam). A single line that cannot fit with the required display metadata still continues mid-line at a character
boundary; whole records are not atomic, and a line budget can cost one line per part.
The printed command preserves snapshot-only mode and explicit text format. Shell
commands are quoted for POSIX or PowerShell on the running host; PowerShell quoting
doubles ASCII and typographic single quotes, which it also treats as delimiters. Scope is neither
silently clipped nor falsely called fully delivered; a cursor never certifies reading.
New prepared captures carry the additive text_display=bounded-v1 marker and
default to bounded text, including impact/feature/all. Older captures, raw native
captures and packet views retain default JSON for active clients; `--format text` bounds them too.
Explicit `--format json` is an unpaginated machine export, not a bounded display.

`prepare_request` binds root/query/selected files/native prefix/runtime inputs,
Wiki root, peers, observed refs, preserved artifacts and reader implementation.
Repeated prepare at the same output validates the request and current declared
inputs, selected-source baseline and observed refs, then reuses original bytes and
capture time without calling the native router. A valid hit returns a bounded
`locator` (scope counts, missing-input counts and an exact `show --view summary`
command), not another copy of the file/owner index. The complete summary and JSON
exports remain available; snapshot-only locators still make no currentness claim.
It never silently refreshes stale
or differently scoped evidence. This is reuse over a declared closure, not a cache
of the entire project or a check of external host task-stamp existence.

`update-state --capture --path --state-file --output [--apply]` previews an authored
current-section replacement and original/proposed hashes. `state_update` requires
the selected captured page still match its original bytes; unrelated code edits
are allowed at finish. `apply_state` atomically replaces that unchanged Markdown
page inside the selected Wiki root, preserving mode and refusing symlink targets.
Previous current sections and older verification lines are retained verbatim
in fenced history; one latest recorded note remains for native provenance readers.
Optional --verification supplies a new caller-authored single note and archives
the previous one, never inventing a verification from Git. Recognized current headings accept an optional ISO date in ASCII or full-width parentheses; the reader displays a dated declared heading without certifying its date or claims; undated page output stays unchanged. On changed-state rotation a dated heading loses its old date while its original dated heading/body are archived verbatim. Nondate qualifiers, historical sections and fenced examples are not promoted. Older saved unknown projections remain unknown until a new preparation. Undated current
headings and preamble/keyword metadata positions are retained; native section links
are checked separately. Existing history/body stay intact, repeated identical updates
are no-ops. ATX closing hashes/indentation are normalized consistently for projection,
section selection and rotation; fenced examples stay literal. The new state body
cannot inject top-level/history sections, temporal verification notes or an unclosed
code fence. These are local transform input checks, not completion gates.

Caller-authored state remains claims. The tool cannot infer business correctness,
deployment, rollout, or acceptance from source/Git. Applying is an optimistic byte
check in an owned isolated checkout, not a concurrent-writer lease. No background
updater, new registry or task gate is introduced. Regression and adoption evidence:
[reading-flow report](../../evals/reports/reading-flow-20261107.md).

### Read-only project context

`wiki.py context TASK` selects a unique leading route using the same ranking as
`find`. `context --file PATH` can be repeated and reports every route that
declares the exact path in its sources, Wiki references, tests, or diagrams.
File overlaps are declared co-owners. Ranked task ties list all candidates
without selecting an owner. A mixed registered/unregistered request exits 1
and retains the known owners. Missing helper manifests retain the native
adoption guidance and exit 2.

`context --file PATH --history [N]` adds the last N changes (default 3, at most
10) to each of the first eight requested files, read from Git when asked and
never stored. The default is the first-parent line, which on a merge-commit
repository is one entry per merged pull request, its number taken from the
merge subject and its title from the first body paragraph;
`--all-commits` lists the individual commits instead. Squash-style subjects
ending in `(#N)` give the number too, and a revert is marked. The block sits
after the owner summary and before the rules, is labelled as unverified author
text, and caps each title and description. Without the flag `context` starts no
process. When Git is missing, older than 2.45, refuses the query, or the
directory is not a repository, one line says which; a shallow clone and an untracked file are
named. A project without a manifest gets the same data as `file_history` in its
JSON answer.

The live projection requires a ready audit and current index. It supplies next
pages, rule IDs linked to source IDs, resolved lines, and content hashes. Planned
and proposed rules are labelled. For selected routes with opt-in review
receipts, a pending review keeps the owner and current locations readable,
omits the pending statement from the rule list, and exits 1. The early review
marker names the affected rule. Its review details and `check --reviews` show
the current and historical evidence separately. Rebuilding does not clear a
pending review. Verify prose at the cited page and source.
Text uses the existing 4,000-byte / 40-line continuation. Each part checks
freshness and the rendered-content identity.
In file mode, the `DISPLAY` header says `FILE OWNER SUMMARY COMPLETE` on
the part that completes the file ownership list, pending review warnings,
and Wiki pointers. That can be a later part. Follow further continuations
for the specific rule or source details you need.
The command reads live inputs and
has no native execution, saved-packet or write path. Opted-in receipts can
read local Git history through the existing review reader.

Claude Code and Codex discover the same Skill entry; dsh can call the same CLI.
Native `prepare` still requires explicit authorization. See the
[paired context trial](../../evals/reports/project-context-20261129.md).

#### Offline capture review

For a detached handoff, save stdout from
`workflow.py show --capture CAPTURE --view summary --format json` to a local
JSON file. Pass that file to the existing `context_report.py --capture-summary SUMMARY --output NEW`
command. It adds the saved scope to the local observer. The HTML file can be
opened on its own. The optional `--records` imports keep their separate scopes.

The observer compares `baseline` with `new` for install trials and `old`
with `new` for entry trials. A record can contain both comparisons. Pairing
uses the host and task inside each imported record. Read the comparison
heading before interpreting a cost difference. The overview counts only
tasks with both arms of the stated comparison. Unpaired rows stay visible
in the details without contributing to the overview counts. When there is
only one reference, the detail table marks an unpaired row's costs as
`待配对` (awaiting a pair). Cost deltas require two correct answers and
both measured values. An observed delta of zero remains visible, and a
missing measurement displays as unmeasured.

The report copies the recorded revision, freshness, native exit status,
relative Wiki base, and every file-to-owner record. It omits machine roots,
page bodies and raw native payloads. The current label refers to agreement between
declared inputs and their captured values at export. A historical result and an
unchecked `--snapshot-only` export have their own labels. Rule review and diagram
audit are unassessed in the report. Confirm the checkout and capture inputs,
then use `wiki.py check --reviews` for rule-review status and
`wiki.py audit --changed-file PATH` for diagrams that may need review. The
browser performs no check against the original checkout. Relative
file and page names still belong to the capture's own project and audience.

For a file handed off by itself, record a target with
`prepare --observed-revision LABEL=REV` and pass the same label to
`context_report.py --review-target LABEL`. The page keeps the selected label
and its Git-resolved SHA and compares it with the captured SHA. The report
retains that caller-specified revision after renaming the HTML. Other revision
observations and the original ref string stay in the capture. Verify the
current PR head separately before making a merge decision.

## workflow-capture

`workflow.py capture` turns one native task-context report into a `native-wiki-capture`.

- **CLI**: `capture --root PATH --query TEXT --native-argv JSON --output NEW [--wiki-root PATH] [--files PATH ...]... [--runtime-input PATH]... [--allow-native-execution] [--peer ALIAS=CHECKOUT]... [--native-source-context JSON_POINTER] [--preserve-artifact ABS_PATH]...`. `--wiki-root` defaults to `docs/wiki`. Repeated `--files` groups accumulate.
- **Behavior**: refuses to run without `--allow-native-execution` and at least one `--runtime-input`. It records the root HEAD, hashes the wiki `*.md` files and runtime inputs, records each peer's resolved root/availability/HEAD, and hashes selected artifacts and source files, then runs `[*argv, query, '--json', '--files', *files]` with `cwd=root` and no shell (60 s timeout, 4 MiB budget). The capture is refused if those observations differ after the run, including a selected missing file that appeared. A transient edit restored between observations can go undetected. It validates the report shape (see [#ownership-boundary](#ownership-boundary)) and, when a pointer is given, compares native `{root, revision}` observations with every selected checkout.
- **Declared prefix**: `capture` and `prepare` may omit `--native-argv` when the checkout commits `.project-wiki/native-router.json` (`argv`, `runtime_inputs`, optional `note`; `declared_native_router`). The declaration is appended to the runtime inputs, so editing it makes saved captures stale; extra `--runtime-input` values are added, an explicit `--native-argv` wins, and `--allow-native-execution` is still required. `prepare` prints `NATIVE PREFIX: …` when it used the declaration. `capture-return` still takes argv explicitly.
- **Never**: takes argv from wiki text, copies native stderr (only its byte count), truncates, or overwrites `--output` (exclusive create).

For review handoffs, read the current owner rule and its cited source before
capturing. Add a governing source outside the planned changes with
`--runtime-input PATH` alongside the normal router inputs. Keep `--files` and
the work packet's `--allow-file` list tied to the approved task. The runtime
input adds a freshness check for those bytes and grants no edit authorization.
Record the capture hash and approved repository-relative governing files in
the private handoff when the receiver needs to verify coverage. Before sending
an export as current, run `wiki.py context` and the relevant contract test.
Use a separate, authorized maintenance step to rebuild a stale index. See the
[same-revision acceptance case](plan-history/release-and-hosts.md#bind-governing-evidence-outside-the-edit-scope).

## workflow-delegate

`workflow.py start` and `delegate` produce a `wiki-work-packet`.

- **CLI**: `start --capture PATH --task-id ID --owner NAME --outcome TEXT --acceptance TEXT... --capability TEXT... --output NEW [--allow-file PATH]... [--read-only]`. `delegate --packet PATH --task-id ID --owner NAME --output NEW [--allow-file PATH]... [--read-only]`. Both `--acceptance` and `--capability` are repeatable and required.
- **Behavior**: both recheck that the capture is current. An edit task's `allowed_files` must cover the planned files. A read-only task grants no paths and records a `read_only_baseline` observation. A delegated child keeps the same kind, adds `parent_task_id`, and may only narrow `allowed_files`.
- **Never**: dispatches anything (`dispatch: "not performed"`) or acts as a filesystem sandbox. Access is task scope only.

## task-views

For `--capture`, explicit `--view index` aliases the compact `summary` projection.
The bounded summary leads with the captured revision and CLI freshness result,
then the selected files and declared owners before broader candidates.
Resume a summary started on an earlier text layout from its first part.
Its bounded text continuation keeps the requested `index` view and snapshot mode;
explicit JSON contains the same complete scope as summary. The legacy `--packet`
index shape/default format and lifecycle delivery remain unchanged.

Capture page/history and current-state input paths accept an exact saved Wiki key
or that page’s repository-relative Wiki path. `captured_page_key` resolves stored
keys only, rejects ambiguity, and performs no filesystem/Git lookup. State previews
use the resolved canonical key before constructing the existing protected target.
An unknown key in a populated capture is distinct from an older capture without
saved page views; existing integrity and source-byte checks remain unchanged.

The text outline lists its complete heading/status inventory before the exact open-command appendix. Long capture/CLI paths no longer interrupt heading discovery. All commands remain in bounded continuation; JSON/open argv and current/history semantics are unchanged. The long-path first-viewport regression and continuation/quoting tests cover this ordering; actual installation/adoption is separate.

`show --view page|history --path PAGE --section-index` (capture or packet) prints a
saved heading outline instead of page text. `context_reading.section_outline` lists
the page's saved `section_index` rows for that view (body headings for `page`, explicit
history headings for `history`; fenced snapshot headings were never indexed) and
checks each title against the same saved text `--section` reads via `saved_headings`.
Only a unique titled heading gets an exact open argv (`--section=TITLE` when the title
starts with `-`); duplicates are marked AMBIGUOUS and empty headings UNTITLED, with no
selector. Missing or malformed metadata is reported UNKNOWN and is not rebuilt from
live files. Text output uses the same bounded `text_page` continuation, whose NEXT
keeps `--section-index`, view, path, capture and snapshot mode; `--format json`
returns the outline with `open_argv` lists. It cannot be combined with `--section` or
other views. The default page/history/JSON outputs are unchanged; the summary `Expand`
line and a failed `--section` error point to the option. Listing is not reading.

`show --capture|--packet PATH --view current --path PAGE [--snapshot-only] [--format json]`
reads only the saved authored current section, without guessing its heading.
`context_reading.current_section` (shared by capture and packet through `capture_view`)
takes the page's saved non-history `section_index` rows whose title matches the existing
`CURRENT` labels (`Current`, `Current state|status`, `当前`, `当前状态`, `现状`, optionally
dated), cross-checks them against the same saved `body_markdown` headings `--section`
reads, and returns `selected` only for exactly one authored heading. Generated markers are balanced by their saved marker name (including nested blocks); a mismatched close never exposes generated text as authored. This affects only this new read view. A heading inside an
unfenced generated block (`<!-- name:begin -->`/`<!-- BEGIN -->` through its `end` marker, or
to the end of the body when unclosed) is not authored and is not a candidate. The selected
text runs from the heading to the next heading at the same or a higher level or, as in the
state planner, the first unfenced generated opener; fenced marker examples stay literal
text. A generated block's internal comment matching an `end` marker would close it early;
this is a saved-text convention, not a generator parser. The result carries path, declared heading/level/line, any declared date (not
certified), freshness and an authored-not-verified label. Zero matches, metadata missing
or not aligned with the saved body, or only generated current headings (counted in
`generated_current_headings`) → `unknown`; several authored (siblings, nested, or one after
a generated-block reset) → `ambiguous` with the candidate list and no text. Neither is
reconstructed from live files, from the latest verification note or from history, and
duplicates are never merged or picked. Both include exact outline/page/history reader
commands. Text uses the existing `text_page` pager and CLI budget with its own
`[source, 'current', path]` cursor identity; it is not a whole-page read and records no
acknowledgement. `--section` and `--section-index` are rejected with this view. Default
views, page/history text and cursors, JSON exports and capture bytes are unchanged; the
summary `Expand` line names the generic option once. Older captures without saved page
views keep the existing explicit error.

`workflow.py show` renders a saved capture or packet for a reader; new capture
reading views are described above, with legacy packet views retained below.

- **CLI**: `show --packet PATH [--view {index,feature,impact,all}] [--path KEY] [--snapshot-only]`. The default view is `index`. `feature` and `impact` need one exact `--path` taken from the index. Output goes to stdout; there is no `--output`.
- **Behavior**: without `--snapshot-only` it re-runs the capture currentness check and reports `freshness`. With `--snapshot-only` it renders saved records only. The legacy index/feature/impact/all packet views carry `path_bases`, `native_workflow` (quoted, not executed), `view_observation` and `review_preparation`. New summary/page/history views expose saved reading projections and freshness, plus task scope when invoked with a packet; the complete native return contract remains in the saved capture. `lifecycle.py` consumes the snapshot index view.
- **Never**: calls Git in snapshot-only mode, clips native records silently, or authorizes dispatch. The separate explicit update-state --apply operation can edit its selected Wiki page; show never writes.
- **Qualified history continuation**: only inside an already explicit history container, a same-level heading using an existing label plus an ASCII/fullwidth colon continues that archive (including a bare colon). Standalone product headings such as History: back-button support or Archive: supported export remain body text when no explicit history container is active; placed directly after an archive at the same level, that labelled heading continues the archive. Fences and later unrelated siblings keep their original behaviour. The shared contextual helper is used by page_projection and heading_rows; the exact HISTORY matcher for write-target selection and current-body validation is unchanged. Both scanners reset history at an unfenced generated-block opener, so a continuation after that boundary cannot retain stale planner context. New capture projections use this rule; saved older projections are not rewritten. Guarded by the qualified-history, state-snapshot owner and current-product controls in test_context_reading.py.
- **Narrow packet text**: packet `feature`/`impact` with `--format text` prints `narrow_text_projection`, not the whole `task_view`. It keeps the selected `native_context` (every satellite, unregistered flag and native limits) and `expansion` unchanged, plus task id, access, freshness, `current_inputs_checked`, path bases, wiki root, root, base, each peer's captured root/availability/head (a missing head is `unknown`; nothing is re-observed), `access_scope` (packet metadata-not-sandbox limits, `edit_scope_file_count`, and for impact `selected_file_writable`, which is false for read-only review) and the read-only baseline status fields. The other envelope keys are listed once in `not_repeated`; its readers are exact commands built from the same show argv (resolved packet path, selected path, snapshot mode) and quoted with `context_reading.shell_command`: the packet index with `--format text` (bounded) and this view with `--format json`. The concatenated text is therefore a projection, not the JSON object. `--format json` is unchanged, byte for byte. Paging, cursors and the byte/line limits are the existing `text_page`; a cursor from the earlier full-envelope text fails as a changed cursor. Lifecycle delivery names this command but keeps its own deferred keys pointing at `all`/`summary`, not at impact text. Guarded by `test_packet_narrow_text_is_a_compact_projection_and_json_stays_complete`.
- **Capture record text**: capture `feature`/`impact` text (the default for prepared `bounded-v1` captures; explicit `--format text` for older ones) is `capture_record_text`, not indented JSON of `capture_view`. Its first lines name the selected record and state that a raw capture is not a task packet: no task, owner, access mode, edit scope or capability is recorded, so the view grants no permission and marks no file writable. It then gives freshness and `current_inputs_checked`, root, Wiki root and the captured base head, each captured peer's root/availability/head (a missing head is `unknown`; nothing is re-observed) and the shared `PATH_BASES` text the packet views also use. The selected record follows with every key in saved order; a non-empty list of objects (satellites, card sections) prints one exact compact-JSON line per item, and other values print as exact compact JSON, so the record reconstructs exactly and is never reduced to matching anchors. Native and capture limits follow, then exact summary and `--format json` reader commands quoted with `shell_command`. `--format json`, the capture bytes, `all`, packet views and `text_page` paging/budgets are unchanged; a cursor from the earlier JSON-shaped text fails as a changed cursor. Guarded by `CaptureRecordTextTests` in `test_reading_flow.py`.
- **Implemented candidate**: packet index puts native_index first and omitted candidates first inside it. `prepare` defaults to a compact scope index: declared files/owners precede broad candidates, while query-only views start with actual matched cards; candidate counts remain early and the complete inventory uses explicit bounded continuation. Behavioral coverage is in `tests/test_context_reading.py`; installation/adoption is separate.


### Plan for the optional observation interface

Proposed on 2026-11-30 from main revision 2fbe0d1. The reader is an optional
surface for inspecting evidence. The CLI remains the entry point for producing
a capture and works with the reader closed or absent.
See the [milestone dependency graph](plan-history/reviews-and-retrospectives.md#里程碑依赖图) for the prerequisites
to the viewer and service decisions.

#### Validate demand before implementation

[PR #14](https://github.com/sairaisaika/projectWikiSkill/pull/14) records a pilot
worker missing co-owners because the short native command buried them and
file-first preparation was cumbersome. [Issue #16](https://github.com/sairaisaika/projectWikiSkill/issues/16)
records a terminology gap during a copy change. Both point to friction during
work. [PR #15](https://github.com/sairaisaika/projectWikiSkill/pull/15) tests the
report against synthetic tasks. Demand for a separate evidence viewer remains
unverified.

Start with a real task that a PWS user already needs to complete, such as
reviewing a proposed change or deciding whether a saved capture can still be
used. Have someone who did not design the viewer try it with the current CLI.
Record which decision they needed to make, where the evidence was hard to
retrieve, and what they did next. If the existing offline report is relevant,
let them try it on the same evidence. Keep private artifacts local and retain
only a de-identified result the user agrees to share.

Proceed with a viewer slice when an observed decision remains hard with the
CLI and the existing report, and a minimal view helps the reviewer complete it
correctly. Try a second real task before treating the problem as recurring. If
the issue is easier to fix at the CLI or still lacks a real example, keep the
viewer at proposed. A local service also needs a repeated workflow that a
static report cannot handle.

On 2026-12-02 an independent Claude reader reviewed the actual #15 draft
decision with the public CLI, Git and CI evidence, then read the existing
offline report. The difficult step was tying the tested runtime to the PR
head. The PR description now records the verified relationship. The report
helped identify the scope and comparability of the trials and exposed a
false missing-Skill advisory for uninstalled controls. The existing
observer now distinguishes that control, a correct refusal, and a first
attempt awaiting Plan approval. This walkthrough establishes one agent
review on a real PR. It leaves the saved-capture viewer and service at
proposed pending a real user decision that the current CLI and observer
cannot support. [Walkthrough and evidence](https://github.com/sairaisaika/projectWikiSkill/blob/feebbe5b9ad6094b88503591a65e16c33af0178e/evals/reports/project-context-20261129.md#maintainer-review-walkthrough-2026-12-02)

The stage-three checkpoint used the local integration at `98b7d9c` and
rechecked public main at `2fbe0d1`. A second decision walkthrough replayed
the public [#17 correction](https://github.com/sairaisaika/projectWikiSkill/pull/17)
in a disposable checkout. After rebuilding the index, the existing
`context --file` showed all five declared owners, flagged
`workflow-capture / exact-impact` for review, and directed the maintainer
to `check --reviews`. That command kept current and previously reviewed
locations and identified the changed evidence. The CLI was sufficient to
decide that the rule still needed explicit review.

The offline observer also regenerated both scopes from the actual Claude
trial, keeping the 18 first attempts, one missing answer, and the scored
retry distinct. This verifies the local OBS-2 path on the integration.
The new viewer and service remain proposed. Their next decision depends
on a recurring review task that the CLI and the offline report cannot
already support, with a demonstrated benefit from a minimal view.

A follow-up probe reproduced the 21-owner wide handoff and the 12-owner
single-record review from the published reading reports. An offline HTML
prototype and a compact text control both showed the decision evidence. The
remaining CLI gap was freshness below the first part of a wide summary.
Local candidate `1f4da51` moves the captured revision and freshness into
that first part while preserving the complete owner list and JSON exports.
The prototype remains evidence for this decision. An independent reviewer
workflow that needs the browser view has yet to be observed.

| ID | Outcome | Lands in | Depends on | State | Evidence |
|---|---|---|---|---|---|
| OBS-1 | Open a saved capture and see its provenance, currentness and every declared owner. | Existing capture and show interfaces plus the observer's optional capture section. | Verify the detached scope and privacy contract on the exact candidate. | Verified locally, ready for review | Local `ca5f482` retained owner scope and a selected review target in #9 and #15 handoffs. |
| OBS-2 | Import sanitized evaluations and understand adoption and accuracy for each scope. | The observation record import and its scoped overview. | Validate the report contract and settle PR #15 admission on an exact current-main candidate. | proposed | [PR #15](https://github.com/sairaisaika/projectWikiSkill/pull/15) has an offline aggregate report prototype and paired trial results. |
| OBS-3 | Reopen an existing local report on demand when a browser launch or refresh needs a server. | Optional loopback serving command for an explicitly selected report. | Verify OBS-1 and OBS-2 and observe a need that static HTML cannot meet. | proposed | Static HTML is the first acceptance target. Serving remains a separate decision. |

#### OBS-1 pilot specification

A maintainer who receives a saved capture summary needs to recover the selected
files, every declared Wiki owner, the recorded revision, and the freshness
reported when the CLI exported it. The read should work from one local HTML
file, including when the reviewer is offline or lacks the original checkout.
The export is optional and uses the existing observer and
`workflow.py show --view summary --format json` projection.

| Check | Acceptance |
|---|---|
| OBS-1A · scope | The offline page preserves each file's complete owner list. Unregistered scope and a capture with no selected files are distinct. |
| OBS-1B · freshness | Current at export, historical, and unchecked snapshot each have an explicit label. Reopening the file performs no fresh check. |
| OBS-1C · input and privacy | Render only the captured revision, check result, native exit status, and relative scope. Escape text, reject malformed scope, and exclude root paths and page bodies. |
| OBS-1D · compatibility | The existing CLI and aggregate observer work on their own. The combined page still shows each imported observation scope. Run a browser handoff against the same exported summary and record what improved. |

Acceptance of the optional feature still needs the independent reviewer task
above. The pilot can establish whether a detached browser handoff adds value.

Local candidate `0ce9142` implements this pilot in the existing observer.
The browser reached all 21 and 12 owners from isolated HTML files and retained
the current-at-export, historical and unchecked states. The combined page kept
the two existing Claude observation scopes. In a guided detached comparison,
Claude recovered the required provenance and owner counts from both the CLI
text and HTML. Evidence is at local commit `978d380`. That trial used
synthetic handoff shapes. The public PR review acceptance follows below.

#### OBS-1 release-readiness acceptance

Use two current public review tasks, with a fixed candidate and recorded PR
heads, to test a detached handoff. The reviewer must recover selected-file
ownership and decide whether to use the supplied evidence or request a fresh
capture. Scope is the files named in the handoff. Final approval and semantic
verification use their existing review process.

| Case | Fixture and expected decision |
|---|---|
| Rule review / #9 | Capture the changed rule-review entry and its regression file at the checked draft head. Recover every declared owner page. Read the export as a scope record from that revision and verify current inputs before approval. |
| Context observer / #15 | Record scope before the latest review changes, then re-export from the checkout at the later head. Recover every recorded owner and the earlier SHA. Flag the historical scope and request a new capture before relying on the owner list. |
| Delivery | Ask an independent Claude Code reviewer the same questions with an exported CLI control and the offline view in separate sessions. Score both cases on owner completeness, exact revision, freshness and the next decision. Preserve missing observations separately. |
| OBS-1E · detached identity | When the operator explicitly selects a label recorded by `prepare --observed-revision`, the HTML keeps that label and its resolved SHA after renaming or copying the file. It shows whether the captured SHA differs from the selected target. The resolved revision is a caller observation. Current PR state still needs a live check. |

Generate both arms from the same CLI projection and keep the detached
reader's folder limited to the handoff. The browser view passes on its own
when it opens without the checkout and preserves the expected evidence and
decision. A repeated workflow that needs live refresh or shared state
would be new evidence for M4-S. Keep source, report output and review results
in the existing owner and evidence records.

The first independent comparison passed the owner, revision and triage
questions in both arms. Its HTML reader needed the filenames to associate
the exports with the PRs. Local `ca5f482` fixes that gap by displaying one
explicitly selected revision observation. Chromium and a second Claude
session recovered both targets and the correct revision match after the
files were renamed. Both handoffs were practical as static files. M4-S
remains proposed pending a repeated need for refresh or shared state.

#### Data flow and evidence

- The user explicitly produces a capture using the existing CLI. Native
  execution retains its reviewed inputs and opt-in. The viewer consumes the
  JSON from [task views](#task-views), preserving the CLI's capture identity,
  revision, selected scope, parallel owners and freshness result. Ask the CLI to
  revalidate current inputs explicitly. Offline reads name the CLI's recorded
  state at export time, including whether the CLI checked the inputs.
- Keep capture created, evidence still current, source or Wiki opened, and
  agent actually used the Wiki as distinct observations. A valid capture or an
  open browser tab establishes only its own stage. Import witnessed use and
  correctness only as explicitly supplied aggregate observations. Show coverage
  alongside scored ratios and distinguish observed zero, unmeasured, inapplicable,
  and host blocked. Compare costs only within jointly correct pairs.
- Treat capture contents as private local input. The offline reader writes to
  the user's chosen directory outside worktrees. An explicitly exported aggregate
  excludes absolute paths, raw conversations, logs, and private project content.
  Collection stays off by default and the data stays local. Browser views escape
  report data and render it as text.
- If an on-demand server is approved, it binds to loopback and serves just the
  selected output until explicitly stopped. The reader's first delivery is a
  local file, so CLI-only users retain their existing workflow.

#### Acceptance and proactive checks

| Check | Passing evidence |
|---|---|
| Real workflow | A reviewer outside the implementation team uses current tooling on an existing task. Record the decision, where the evidence was hard to retrieve, and whether the proposed view changed the outcome. |
| Capture pairing and failure states | A synthetic two-owner task shows both owners and the next read. Repeat after modifying the index, a declared source, or the optional term declaration. The CLI and reader agree on freshness. Old captures and snapshot-only reads retain the saved content and label. Include ambiguity and unregistered cases. |
| Rendering and aggregation | Import tool-blocked and scorable records in both orders against the same fixture. Both scopes remain identifiable. Partial coverage, observed zero, unmeasured, inapplicable and pairs with incompatible evidence stay distinct. Confirm representative HTML and Unicode in a browser. |
| Privacy and optional use | Run the same CLI task with the viewer absent and with its output selected. Capture and route results match. Exercise malformed input, source text that looks like HTML, path confinement, and sanitized export. Keep synthetic evidence in the public repository. |
| Agent trial | First verify a real read-only file probe on a usable host. Run the same unprompted cases against old and exact integrated new entry in fresh sessions and score owners, rules, source evidence and safe refusals. No new correctness regression is the first gate. Invocation, file reads, time and context counts are reported with their own denominators. |

## capture-return

`workflow.py capture-return` recaptures the complete actual return for the coordinator.

- **CLI**: `capture-return --packet PATH --native-argv JSON --output NEW [--allow-native-execution]`. Without the flag it refuses to run.
- **Behavior**. `--native-argv` must equal the saved `native_argv`, and saved runtime inputs, source comparison and artifacts must be unchanged. It uses the same `repository_changes` scope as `finish`, re-runs `capture` for those paths, and rejects any source, peer or head movement during the run. The result is a `native-wiki-capture` with an added `return_scope`.
- **Scope**. Compare the root and each selected peer with their captured Git base commits. Existing tracked edits appear even if they predate capture. Include visible untracked paths absent from the respective baseline lists. For files selected at capture, also include hash changes and paths with source bytes captured while untracked, even if those bytes stay unchanged. A move retains the old and new paths when both meet these criteria.
- **Never**: filters the list by `allowed_files` or the planned files, retries, or replaces `finish`.

## finish-reconciliation

`workflow.py review-template` and `finish` reconcile a return against the final capture.

- **CLI**: `review-template --packet PATH --after-capture PATH --output NEW`. `finish --packet PATH --after-capture PATH --review PATH --output NEW`.
- **review-template**: writes a `wiki-review-template` in which every satellite page, capability and unregistered file is `unreviewed`.
- **finish**: rejects a review whose `pages`, `capabilities` or `unregistered` is a list rather than an object. It recomputes the actual diff and reports `issues`: uncovered diff, unplanned files, a page marked `updated` without a real change, `no_update` without a reason, an unreviewed capability, a verified capability without reachable references, an unjustified unregistered file, a satellite page left unreviewed, a capability decision without a reason, unavailable peer sources, a native nonzero exit or placement issues, a missing handoff, or a read-only task with differences. It exits 1 when `structural_reconciliation` is false.
- **Never**: edits project files, runs checks, or certifies semantic review, runtime or product completion.

## lifecycle.py summary

Optional SessionStart adapter. With `PROJECT_WIKI_PACKET` set to an absolute packet path
whose `root` contains the session `cwd`, it injects a compact projection of the
`show --snapshot-only` index view with every file→owner-page edge (6 KiB budget). Over budget it delivers that
complete routing with every other record named by key path in the `--view index` reader, or, when routing
itself cannot fit, no inventory and an exact reader argv. Once the module has loaded, it always exits 0; a missing or broken sibling
`workflow.py` fails at import with a traceback. Full contract: [hooks-and-gates.md#lifecycle-delivery](hooks-and-gates.md#lifecycle-delivery).

## edit_gate.py summary

Optional Claude PreToolUse gate for `Edit|Write|MultiEdit`. It is active only in a checkout
with `.project-wiki/edit-gate.json`. It blocks (exit 2) a locked path that lacks a fresh
context stamp or a design-first wiki change, and passes on its own defects. Full contract: [hooks-and-gates.md#edit-gate](hooks-and-gates.md#edit-gate).

## storage_inventory.py summary

`project-wiki/scripts/storage_inventory.py` ranks the immediate children of one selected directory by the apparent
bytes it scanned and prints JSON. It reads metadata only. `inventory` visits immediate children first and then
subtrees breadth-first, within an entry budget and a depth budget; a reached budget or an unreadable entry makes the
status `partial` with a reason. A row is marked when its own subtree was cut short, and `root_entries_complete` says
whether the root listing itself finished. A root that passes the path check but cannot be listed gives a partial
result, not an error. Symlinks, reparse points and entries on another device are counted and
not descended into, and `root_directory` rejects a filesystem root, a `..` path and a root whose own path contains a
link. An excluded path is seen only as a name in its parent's listing: it is counted, never inspected itself or
descended into, and its name is not printed; directories above a nested exclusion are inspected as usual. Allocated and reclaimable
sizes are always `null`: the script does not say what is safe to remove. Usage and limits for a consumer project:
[inventory storage without cleaning it](../../project-wiki/references/maintenance.md#inventory-storage-without-cleaning-it).

## packaging

> Release/check extension reviewed: 2026-11-21 against the candidate based on `68f6a6c`; other sections retain their prior scope.

`scripts/package_plugin.py` builds a plugin directory from the canonical skill.

Claude Code can also install from the GitHub checkout. [The marketplace catalog](../../.claude-plugin/marketplace.json)
points to the repository root and explicitly loads the canonical `project-wiki/` skill directory. The catalog mirrors
the name, description and version in `plugin.json`; the package test checks that they agree. Direct installation
exposes the skill. The separately built package provides provenance receipts and the optional hook profile.

- **CLI**: `package_plugin.py --output NEW_DIR [--with-lifecycle-hooks] [--hook-layout {legacy,portable}]`. The layout defaults to `legacy`. `portable` is allowed only together with `--with-lifecycle-hooks`.
- **Outputs**: `skills/project-wiki/**` (only `.md/.py/.yaml/.yml/.json`; `__pycache__` and `.pytest_cache` are skipped; any other suffix or a hidden path fails the build), `LICENSE`, `scripts/plugin_doctor.py`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, plus `hooks/{codex,claude}.json` when hooks are included, and the receipt `PACKAGE-SOURCES.json` (`schema_version` 2, `source_byte_policy` `utf8-crlf-to-lf-v1`). `root_manifest_projection` is `canonical-identity-v1` without hooks, `legacy-host-hooks-v1` for the legacy layout (no root `plugin.json`), or `portable-openai-hooks-v1` (root `plugin.json` whose `extensions["com.openai"].hooks` is `./hooks/codex.json`).
- **Never**: installs, enables or trusts anything, writes inside the source checkout, overwrites an existing output, follows symlinks or junction aliases, or packages hidden or unlisted files.

### Release channels

[Release channels and acceptance](release-channel-plan.md) defines stable,
beta, candidate verification and separate host-use evidence. The
[projection tool](../../scripts/release_channels.py) derives both native
catalogs from the existing verified bundle. Push and pull-request CI produces
read-only review artifacts. Publication requires a separately reviewed enable
change.

### Release gate and offline comparison

[`release_plugin.py`](../../scripts/release_plugin.py) orchestrates the existing
builder/doctor; it does not define another payload inventory. The no-hooks default
is the only automatic-release profile. Maintainer Wiki/tests and release/check
orchestration are not package inputs; changes under the **shipped** `project-wiki/`
method are inputs. The release comparison derives canonical input hashes from the
builder receipt, adds its projection implementation and marketplace catalog, and
removes only version fields. Actual distribution changes require a numeric,
increasing `plugin.json` version mirrored in the Claude marketplace, in the
current push. Version-only edits are rejected. This infrastructure PR changes no
payload and does not bump either manifest.

The `release` job in [check.yml](../../.github/workflows/check.yml) depends on
the six OS/Python checks and the channel candidate job in the **same run**.
It accepts only a non-forced canonical
`push` to `main`, repository ID `1466210381`, an exact commit confirmed as a merged
PR into that main, and the still-current main SHA. It rechecks the workflow/run
identity and the seven required successful jobs through the API. The job-level condition starts with literal `false`, so no runner or write token
is provisioned until a separate reviewed enable change. Only this serialized job
has `contents: write` (plus read access to Actions/PR metadata); no added secret,
`workflow_run`, PR artifact download or execution of release contents is involved.
The normal project review must approve each payload/version change; this does not
claim a server-enforced review or branch-protection policy.

**Default off:** the leading `false &&` in the job's `if` is the reviewed enable
switch. Inside the enabled-only job, `PWS_RELEASE_ENABLED` also gates the script.
Dry-run planning remains an explicit read-only script path, not a writable CI job.
Even when enabled in a future reviewed change, absence of a formal release returns
`bootstrap_required`. There is no automatic first release, baseline inference from
`0.2.39`, or bootstrap flag. A separately authorized bootstrap must establish an
exact main tag and complete receipt/assets accepted by this gate. That bootstrap
was done by hand on 2026-12-12: the lightweight tag `v0.2.41` on `62f5bb4` and a
formal release whose only assets are that build's `package.zip` and
`release-receipt.json`. A missing or incompatible baseline, ambiguous inventory,
ancestry gap, changed audience, stale main or failed matrix blocks publication.

After bootstrap, compare against the highest numeric formal release, not the
previous commit alone. Verify its exact lightweight tag, commit, version and asset
digests and reproduce its package using the **current trusted builder**, without
executing historical code. Resolve the existing Git tag to the commit in the
receipt. GitHub uses `target_commitish` to select a commit when creating a
missing tag. Release metadata changes still count as changes to the inventory
during publication. [GitHub release metadata](https://docs.github.com/en/rest/releases/releases#create-a-release)

Both description and bundle materialize exact tracked
Git blobs through `ls-tree`/`cat-file`; ignored checkout files cannot enter them.
Git archive `export-ignore`/`export-subst` are deliberately not applied. Aliases and
submodules in the tracked tree fail closed. The bundle descriptor must equal the
preflight descriptor before any write. The rebuilt receipt must match the SHA-256
passed by the same run's candidate job, and the ZIP bytes must match the digest
in that receipt. The writer uploads the verified bytes. Multi-commit pushes compare aggregate inputs both to
that formal baseline and to the event's `before` commit. Earlier unreleased input
changes cannot be silently backfilled by a Wiki-only push. The new push must
contain a real input change and version increase. A complete same-version,
same-commit release is a no-op; other existing versions/tags/drafts block rather
than overwrite. API inventories are bounded at 100 and fail closed at the bound.

Before writing and again before publishing, recheck live main, CI and the release
inventory/formal baseline; external publication changes stop this attempt. Create a new
exact tag and draft, upload `package.zip` and `release-receipt.json`, verify both
asset digests plus the complete draft receipt, then publish. Report success only
after reading back the published release, tag and receipt. Both readbacks verify
the original receipt bytes and GitHub's receipt asset digest against the CI pin.
Failures can leave a
tag/draft: automatic retry will not overwrite, delete or resume it; an owner must
inspect it under separate recovery authorization. A failed write response can be
uncertain (including publication); inspect remote state before retrying. Serialization is not a promise
of transactional publication or immunity to concurrent administrator changes;
GitHub provides no compare-and-swap transaction across these API writes. This
script refuses overwrites but does not assert or enable GitHub Immutable Releases.
The receipt binds repository ID/name, source commit, version, SHA256 archive and
the existing complete package receipt. GitHub metadata/access and independent
receipt authentication are the trust boundary; hashes alone are not signatures.

[`pws-sync`](../../scripts/pws-sync) is a repository-local **check-only** CLI. Run
it from a reviewed checkout with Python 3.10+, never from candidate package code:

```sh
python3 -B scripts/release_plugin.py --bundle /approved/scratch/new-bundle
python3 -B scripts/pws-sync --check --target /explicit/local/package \
  --candidate /approved/scratch/new-bundle \
  --trusted-receipt-sha256 DIGEST_FROM_INDEPENDENTLY_TRUSTED_RECEIPT
```

These paths are illustrative handles, not required directories. `--bundle` requires
a clean exact checkout, writes a new scratch bundle only and prints its digest.
For a local experiment, independently review that checkout and its output before
trusting that digest. A published candidate's receipt digest must come from the
verified canonical release or another approved channel, not from an untrusted
file merely accompanying the download. No network fetch is performed by `--check`.

`--candidate` accepts the complete bundle directory or just a pinned
`release-receipt.json`. Directory mode requires the archive and actual package to
validate. Receipt-only mode compares the complete pinned receipt against the
explicit target validated by the trusted doctor; it does **not** claim to have
inspected absent candidate bytes. No argument is inferred from host caches or
configuration. The default target kind is a package produced by the existing builder.
For an independently installed skill directory, explicitly select
`--target-kind standalone-skill --target APPROVED_SKILL_DIRECTORY`. It projects
`canonical_skill_files` from the same authenticated receipt and uses the existing
`utf8-crlf-to-lf-v1` byte policy. Coverage must match exactly: missing/extra files,
symlinks/junction aliases or escapes fail. Only the builder's existing
`__pycache__` and `.pytest_cache` noise is excluded (reported, never removed), and
aliases even inside those caches are refused. Unexpected files are not read.
A complete differing skill reports `different`; `same` means these files match,
not that a particular host installed, selected or loaded them. No host discovery
or client connection is performed.

| Report | Meaning / exit |
|---|---|
| `same` | Valid target and complete candidate receipt match, exit 0; no session-load claim |
| `different` | Valid target differs, including equal-version/different-byte cases, exit 1; not necessarily a newer version |
| `not_installed` | Explicit target path is absent, exit 1; no global installation claim |
| `no_trusted_input` | Candidate or independently authenticated receipt pin missing, exit 2 |
| `invalid_candidate` / `invalid_target` | Corrupt/incomplete/aliased input, exit 2; never equal or updated |

Target diagnostics retain the existing statuses and exit codes. Directory
and read failures use `target_not_directory`, `aliased_target`, or
`target_unreadable`. Native package results distinguish
`package_receipt_missing`, `package_validation_failed`, and
`package_receipt_mismatch`. The first two indicate a check failure.
A receipt mismatch means the valid package differs from the pinned one.
Use the local doctor to see native validation details.

Standalone checks distinguish `aliased_target_entry`,
`unsupported_target_entry`, and `standalone_validation_failed`.
An `inventory_mismatch` reports missing and unexpected counts.
A `file_content_mismatch` reports the changed count and preserves
status `different`. Unreadable entries fail verification. Target names
and local contents stay out of the diagnostic.

Checking does not install, replace, cache, enable hooks, change configuration,
execute/download candidate content or report a successful update. Host loading,
trust, active sessions and adoption remain unverified. Linux handoff commands and
measured limits are in the [offline release/check evidence](../../evals/reports/release-sync-20261121.md).

## doctor

`scripts/plugin_doctor.py` inspects a built package and, optionally, evidence the caller supplies.

- **CLI**: `--package PATH [--source PATH] [--claude-transcript PATH] [--codex-inventory PATH --codex-marketplace NAME [--codex-version-file PATH] [--codex-hooks PATH --codex-hooks-cwd PATH_STRING]]`. The pairings are enforced by `parser.error`.
- **Outputs**: one report (`schema_version` 1) with `package_valid`, `issues`, source/support/identity match flags, and `codex_observation`, `codex_hooks_observation` and `cli_observation` with kinds `provided-codex-plugin-inventory`, `provided-codex-hooks-list` and `provided-local-cli-transcript`. Install, trust, execution, delivery and use stay `unverified` or `not established`. It exits 0 only when the package and any source comparison are valid. A package is not valid when it lacks a file of `pws/` that its `wiki.py` loads.
- **Never**: runs host commands, grants trust, or stats or resolves host path strings (they are compared lexically).

For a Claude transcript, a matching init record establishes that the
package appears in the supplied evidence. For `--package`, inspect the
local package at `plugins[].path` from `system/init`. The registry path
can differ from this reported path. The doctor compares the reported
string with both the caller's absolute `--package` spelling and the
resolved path of the inspected package. A generic Skill launch needs one
initialization and a unique origin in the host's reported plugin list.
`cli_observation.skill_attribution_issue` reports `same_name_plugins` or
`multiple_initializations` when the launch cannot be attributed to the
inspected package. The transcript identifies the load by path and version.
The integrity check reads the selected package's current bytes.

### Plan for a diagnosable plugin ecosystem

Proposed on 2026-12-01. Start with the existing canonical Skill and CLI,
the host manifests, the doctor and the project's own Wiki. Keep a working
Skill-only path throughout. Track support and failure evidence by host and
version, from installation through actual use.

| ID | Outcome | Lands in | Depends on | State | Evidence |
|---|---|---|---|---|---|
| ECO-1 | A user can find and install the appropriate release for their host, verify what loaded, and return to a previous version. | Existing package builder, host manifests, install instructions, and doctor. | A clean-profile install and rollback on one supported host. Expand the matrix as each host is observed. | proposed | [Packaging](#packaging) and [host adapters](#host-manifests). |
| ECO-2 | A user can tell what failed, what action can recover it, and whether recovery worked. | Existing doctor, Wiki status/find, capture reader, and owning troubleshooting pages. | One real failure walkthrough using the existing CLI. Add the smallest missing diagnostic at its owning layer. | proposed | [Known failures](known-failures.md), [capture evidence](#task-views), and [PR #17](https://github.com/sairaisaika/projectWikiSkill/pull/17) freshness regressions. |
| ECO-3 | Projects can adopt native routing and maintain their own rules using a tested example, and share reproducible feedback. | Existing Skill guidance, native router declaration, synthetic fixtures, and repository issue intake. | A real project task and a maintainer or reader outside the implementation team. | proposed | [Native routing pilot](https://github.com/sairaisaika/projectWikiSkill/pull/14) and [terminology gap](https://github.com/sairaisaika/projectWikiSkill/issues/16). |

#### Error discovery and recovery

The first diagnostic path starts from a symptom. Check the relevant layer with
the existing tool and show the observed result, the relevant version or input,
the next safe action, and the command to verify recovery. Standardize new reason
codes at the owning CLI when a real task exposes a gap. Preserve the existing
evidence boundaries and JSON consumers.

| Symptom or injected fault | First check | Recovery acceptance |
|---|---|---|
| Wrong or modified package | Doctor checks package identity, provenance and payload. | Inspect a damaged test copy, then verify the selected known-good package using the same check. |
| Install, load, or hook outcome uncertain | Obtain the specific host evidence or run a harmless read-only task in a clean profile. | Show observed install, load, explicit trust, hook execution and actual use individually. Mark unchecked stages unverified. |
| Source, index, or capture out of date | Use Wiki status or the capture reader to identify the failed freshness check. | Change one fixture input, observe refusal or a historical label, then verify the reviewed rebuild or new capture. |
| Competing owners, unregistered file, or wrong answer despite green checks | Compare the native owner declarations, cited source and actual answer. | Preserve ties, label unknown ownership and retain the missed answer as a regression. |
| Report looks healthier than the evidence | Replay a small aggregate with observed zero, missing samples and known ineligible attempts. | A reader can recover the in-scope denominator and identify unknown data and host blockers. |

Exercise these cases with deliberate faults during release verification. Turn
a new support incident into a small sanitized regression once the owning layer
is known. Start from one real task before expanding diagnostics or adding a
viewer. A CLI-only user can perform the same checks. The
[optional observation interface](#plan-for-the-optional-observation-interface)
can surface these results after its real-task demand check. Shared examples use
synthetic data, and private receipts and logs stay local.

## host-manifests

| File | Declares | Included when |
|---|---|---|
| `plugin.json` | Canonical identity: `name`, `version` (the version source), `description`, `author`, `license` | Always (projected into both host manifests; omitted at the root only with `--with-lifecycle-hooks --hook-layout legacy`) |
| `hooks/claude.json` | SessionStart (`startup\|resume\|clear\|compact\|fork`) → `lifecycle.py`; PreToolUse `Edit\|Write\|MultiEdit` → `edit_gate.py`; 10 s timeout | `--with-lifecycle-hooks` |
| `hooks/codex.json` | SessionStart only → `lifecycle.py`, with `commandWindows`, `additionalContextLimit` 8000 and a status message | `--with-lifecycle-hooks` |

Both hook files start scripts through `runpy` under `$CLAUDE_PLUGIN_ROOT/skills/project-wiki/scripts/`.

## packet-kinds

All come from `workflow.py`. Each written file is new-only and at most 4 MiB.

| `kind` | `schema_version` | Producer | Consumers | Key fields |
|---|---|---|---|---|
| `native-wiki-capture` | 1 | `capture`; `capture-return` (adds `return_scope`) | `start --capture`; `review-template`/`finish --after-capture`; embedded as packet `context` | `root`, `wiki_root`, `query`, `files`, `base{head,inputs}`, `runtime_inputs`, `native_argv`, `native_exit_code`, `peers`, `baseline_untracked`, `baseline_peer_untracked`, `native_report` (+ raw and canonical sha256), `native_source_context`, `native_source_comparison`, `preserve_artifacts`, `preserved_artifact_hashes`, `planned_source_hashes`, `evidence`, `limits` |
| `wiki-work-packet` | 1 | `start`; `delegate` (child: same kind + `parent_task_id`) | `delegate`, `show`, `capture-return`, `review-template`, `finish`, `lifecycle.py` | `task_id`, `owner`, `root`, `base_sha`, `outcome`, `access` (`edit`/`read_only`), `allowed_files`, `acceptance`, `capabilities`, `context`, `dispatch`, `return_requirements`, `limits`, optional `read_only_baseline` |
| `wiki-review-template` | none | `review-template` | Filled by a reviewer, then passed as `finish --review` (`finish` checks the shape, not `kind`) | `task_id`, `artifact_preservation`, `pages`, `capabilities`, `unregistered`, `handoff`, `guidance` |
| `wiki-work-reconciliation` | 1 | `finish` | The coordinator or a human; no in-repo consumer | `task_id`, `access`, `base_sha`, `head_sha`, `actual_files`, `structural_reconciliation`, `issues`, `capability_gaps`, `review`, `native_omitted_candidates`, `source_state`, `handoff`, `artifact_preservation`, `native_source_comparison`, `limits` |

`show` output has no `kind`. The package receipt (`PACKAGE-SOURCES.json`) and the doctor
observations are separate formats, covered in [#packaging](#packaging) and [#doctor](#doctor).

## path-kinds

| Kind | Meaning | Where it appears |
|---|---|---|
| Native page key | The string the native router emits for a page. It is used unchanged as a key. | `native_report.cards[].path`, `impact[].pages[].path`, review `pages` keys, `show --path` for `feature` |
| wiki_root-relative | A page key resolved under `root/wiki_root`. `validate_native` requires keys to be normalized POSIX relative paths (no `..`, `\`, `:`). | `within(root/wiki_root, key)` checks; `finish` prefixes `wiki_root + '/'` to compare against the diff; edit-gate `generated` globs |
| Checkout-relative | A normalized POSIX path from the task root. A peer file uses an `alias/` prefix. | `files`, `allowed_files`, `actual_files`, `runtime_inputs`, `planned_source_hashes`, `impact[].file`, capability `references`, `wiki_root` itself; `wiki.py` manifest paths; edit-gate `locked` globs, `stamp.path`, `map_file`, `skip_file` |
| Resolved absolute | `Path.resolve()` on the capturing host | Capture/packet `root`, `peers[alias].root`, `preserve_artifacts` (must already equal their resolved form) |
| Host-received string | Data a host supplied, never validated against the local filesystem unless stated | `PROJECT_WIKI_PACKET` (must be absolute, not a symlink); hook event `cwd` and `tool_input.file_path` (edit gate resolves a relative one against `cwd`); doctor `--codex-hooks-cwd` and hooks/list `cwd`/`sourcePath` (compared lexically); artifact paths in `show --snapshot-only` (`local_path_validation: not performed`) |

`show` reports the bases in `path_bases`. A missing `wiki_root` is unknown, not a default.

## ownership-boundary

| Concern | Owner |
|---|---|
| Pages, routing metadata, rules, debt ledger, finish and commit gates | The consumer project's native wiki and tooling. These stay **authoritative**. |
| Task-context command (argv) and its runtime inputs | The consumer project. The caller passes them explicitly, and the skill never reads them from wiki text. |
| Capture, packet, task view, actual-diff reconciliation, handoff | The skill (`workflow.py`) |
| Packaging and package/host-evidence inspection | The skill (`package_plugin.py`, `plugin_doctor.py`) |
| Installation, hook trust, enabling | The host and the human. The skill never performs them. |

The native report must hold `query` (equal to the task query) and the lists `cards`,
`impact`, `omitted` and `placementIssues`, plus a nonempty `limits` string. Each `impact`
row needs `file`, a boolean `unregistered` and `pages`, and the `impact` files must equal the
requested files exactly. A registered row with empty
`pages` is rejected, and every page must exist under `wiki_root`. Each `cards` entry needs a
string `title` and a `path` that exists under `wiki_root`. An optional `workflow` object is
quoted to readers. Rationale:
[PLUGIN_PLAN.md#architecture-and-ownership](plan-history/plugin-plan.md#architecture-and-ownership).

## Historical evidence

> Reviewed: 2026-11-03 against 5056787; task-views known gap verified against b8dd295


### Saved state-preview reader (0.2.23)

The first guided0.2.22 task read bounded impact views, then inspected a saved state
proposal by printing its diff directly. Initial attribution to operation stdout
was corrected by source inspection: `update-state` already returns compact JSON,
not the page-sized plan. Keep that receipt contract and add a bounded reader for
the saved proposal instead of adding reminders, gates or another workflow.

New plans retain the exact original page bytes alongside the existing
proposal. Pure `show-state --plan PATH --view diff|proposed` validates saved
hashes and uses the existing byte/line cursor mechanism. Continuation must not
inspect live project inputs, rerun native collection or apply writes. Old plans
remain readable in proposed mode; diff requires a saved original, never an
inferred reconstruction. Explicit JSON remains a deliberate complete export.
The existing compact operation receipt will add an exact preview-reader command.
Test large Unicode previews, complete reconstruction, changed-plan/cross-view
cursors, legacy proposals, explicit JSON, and read-only behavior after apply.

The earlier initial design assumption is superseded by this source verification;
there was no implementation of that assumption. An unrelated remaining boundary:
a newly planned file triggered the host's old native-command hint, and the worker
piped that query to `tail`. A saved-preview reader cannot prevent arbitrary raw
native calls; that external route stays separate evidence.


### Archive placement follow-up (design checkpoint)

Independent reconciliation of the first real state update found that its saved
proposal contained the old current section, but the consumer's subsequent native
generation removed it. The archive entry had been inserted immediately before the
next heading, after the opening generated-block comment that precedes that heading.
Structural/anchor checks did not prove byte preservation through regeneration.

Insert new entries immediately after an existing authored history heading instead
of at the next heading boundary. This keeps the previous history unchanged and
avoids consuming the next section's leading generated-block marker. With no history,
continue appending a new history section after the full page. Test both exact
insertion and a simulated native generated-block rewrite, then rerun a real native
generator before claiming preservation. No new reminder, gate or status inference.

The same next-heading boundary can also consume a generated opener when replacing
an old current section. Recognized `name:begin` / `BEGIN` HTML block markers must
bound authored current/history projection and current replacement; markers inside
fenced examples remain literal. Preserve the generated block itself and verify its
regeneration independently from the archived old state.


### Applying the reviewed saved plan (0.2.24)

The second guided task reviewed saved previews but had to reconstruct the body and
verification arguments for `update-state --apply`, producing a new plan rather
than applying the reviewed one. Add `apply-state --plan PATH` as an explicit write
operation over the existing saved-plan applier. It must not rerun collection,
re-read a body file, reconstruct verification text or overwrite the reviewed plan.
Reuse the existing kind/hash, target-root, symlink and original-source-byte checks.
Expose an exact apply argv in the compact preview receipt; keep the original
single-operation `update-state --apply` compatible. A stale source still refuses
application rather than silently refreshing. The operation is not a business or
human approval certificate. Test exact reviewed bytes, changed external body,
stale/tampered plans, no-op, legacy plans and no native/Git/recomputation calls.
