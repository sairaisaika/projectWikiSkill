# Structure agreement: base rules and areas

> Reviewed: 2026-12-29 against `project-wiki/scripts/structure.py`.

A project grows without end, but a few things in it stay fixed: the rules everything else follows, and the
real folders it is laid out in. The structure agreement writes those few down in `.project-wiki/structure.json`,
so that a new file has a place before it is written and a broken rule is a written, agreed exception.
It is optional. Without the file every command answers as before.

Write it from the project as it is, with the owner. Use the project's own folder and rule names, and do not
create folders to fit a model. An early project that still changes its layout every month needs few areas or none.

## Write it

```json
{
  "rules": [
    {"id": "1", "statement": "The web part uses only the shared library.",
     "basis": ["docs/wiki/architecture.md#layers"], "held_by": ["tests/test_layers.py"]}
  ],
  "areas": [
    {"name": "web", "path": "src/web", "holds": "pages and their handlers", "not": "price rules",
     "new": ["*/**"], "may_use": {"rule": "1", "areas": ["lib"]}},
    {"name": "lib", "path": "src/lib", "holds": "helpers without state", "new": ["*.py"], "public": true}
  ],
  "exceptions": [
    {"rule": "1", "path": "src/web/old", "may_use": "billing", "reason": "Moves with the next release.",
     "agreed": "2026-12-01", "until": "2027-03-01"}
  ],
  "kept_apart": [
    {"name": "round_price", "paths": ["src/web/tax.py", "src/billing/tax.py"],
     "reason": "The law asks for two ways of rounding.", "together": true}
  ],
  "limits": {"rules": 9, "reason": "Two products share this repository."}
}
```

| Part | What to write |
|---|---|
| `rules` | At most seven. Ask: what runs when, who may use whom, who owns state, what outsiders rely on, where a new thing is registered, what is generated from what, how a change gets in. Leave out a question the project has no answer to. |
| `statement`, `basis` | One line, and at least one path (or `page#heading`) that shows it. When a wiki page already states the rule, let the statement name that page instead of saying it a second time; the page is what counts. |
| `held_by` | The tests or checks that fail when the rule is broken, by path. Write `[]` when nothing does; that is an answer, silence is not. |
| `areas` | A real folder each, with the `name` the other parts call it by, at most nine beside each other. `holds` says what belongs there; `not`, which may be left out, what does not and is easily put there. An area may lie inside another; a path belongs to the area with the longest path that holds it. Files directly in the project root belong to none. |
| `new` | How a new file in the area is addressed, from the folder of the area down: `*` stands for one name or a part of it, `**` for one or more names, so `*/**` leaves out a file put straight into the area. No other sign has a special meaning, and a form names files, so it does not end in `/`. One form that fits is enough. Without it, or with `[]`, no form is agreed. |
| `may_use` | The areas this one may refer to, and the rule that says so, as `{"rule": "1", "areas": []}` when it may use none. An area may always refer to itself. Naming an area names those inside it too, and an area without its own `may_use` follows the one it lies in. Leave it out when nothing is agreed. |
| `public` | `true` when something outside the repository uses the addresses in this area. |
| `exceptions` | The rule, the path and the area that may be used besides, with the reason and the day a person agreed. `until` is the last day it holds. |
| `kept_apart` | Functions of one name that are separate on purpose, where they are and why. `together` is `true` when a change to one asks for a look at the others. |
| `limits` | Another number of rules or areas, with the reason. The numbers are reading budgets, not laws; without a reason the default stays. The number of areas holds for every level. |

An `id` or `name` is any text that no other entry of its part has. `id` and `statement` of a rule, `name`, `path` and `holds` of an
area, `rule`, `path`, `may_use` and `reason` of an exception, and `name`, `paths` and `reason` of functions kept apart are needed for the file to be read at all.
Every path is written from the project root with `/`, in the case it has there.

A [file placement table](repository-hygiene.md#file-placement) says who owns a place and how long a file stays.
Where a project has both, let `holds` name the table's heading and do not copy it.

## What check lists

`check` adds `structure_agreement` with `status`, `total`, at most ten `items` and the number of rules nothing
holds. It is a notice: it never changes `ready` or the exit code. In a project without a route manifest `check` still
answers with exit code 2 and names the missing manifest; the agreement stands beside that answer.

| `kind` | Meaning |
|---|---|
| `unreadable` | The file is not valid JSON or not in the shape above; `error` says why, `part` and `number` which entry. Nothing else in it is judged. |
| `path_missing`, `same_path` | The path of an area is not there or is no folder, a path of an exception or of functions kept apart is not there, or two areas have the same one. A folder that cannot be listed counts as empty. |
| `name_unknown` | `may_use` names an area or a rule that is not in the agreement. |
| `folder_without_area` | A top-level folder that no area holds or lies in. Folders whose name starts with a dot, folders with a usual name of build output or dependencies (`build`, `dist`, `node_modules` and the like), folders Git ignores, other work trees of the repository and folders without a file, which Git does not keep, are not looked at. A submodule is one of the folders. |
| `rule_without_basis` | No path of `basis` is there. The heading after `#` is not looked up. |
| `held_by_missing`, `held_by_not_said` | A named test or check is not there, or the rule does not say what holds it. |
| `too_many_rules`, `too_many_areas` | More than the limit; areas are counted beside each other, by the area they lie in. |
| `exception_without_rule`, `exception_not_agreed` | The rule is not in the list, or `agreed` is missing, no date or still to come. |
| `exception_over` | The day in `until` has passed, or is no date. A day counts for as long as it is that day anywhere on earth. |

An item about one entry has its `number` in the file, one about two areas their `numbers`, and one about a folder without an area the
place of the folder in the sorted list of those looked at. When a path or a name is kept back because the
[stated visibility](repository-hygiene.md#what-check-lists-by-the-stated-visibility) asks for it, the number still finds it.

`check` does not judge whether a rule is right, whether a named test really holds it, or whether `may_use` says
what the page says. Those are for the review of the change.

### Files a change adds

With `check --base-root <dir>` the section gains `additions`: the files that are in the tree and not in the base tree,
held against the agreement as it is in the tree now. It has its own `total` and at most ten `items`; they are not
counted in the `total` above, and they never change the result either.

| `kind` | Meaning |
|---|---|
| `form_not_agreed` | The files lie in an area and in none of the forms its `new` gives. |
| `no_area` | The files lie in no area; those put straight into the project root are among them, with `.` as their `folder`. |

Files of the same area, or of none, that share a new folder are one item, named by the topmost folder the base does not have; those
put into a folder the base has are one item for that folder. An item says how many `files` it stands for, three of them as
`examples`, and how many files and folders the base has `beside` them in the same place. With an area it gives the `area`
and the forms of its `new`, which count from the folder of the area. `git diff --no-renames --name-only --diff-filter=A <base> -- <folder>` prints them all, with
those that fit; add new files to the index first (`git add -N`).

`check` does not say whether the files should be there. Move them; or, with the owner, add the form or the area to the agreement; or leave
them and say why in the change's description. The item goes away once the base holds the files.

- A file that only moved is not listed, wherever it went: each base file that is gone accounts for one added file with the
  same bytes, one with its own name if there is one and otherwise the first by path; an empty file only for one of its name; upper and lower case are one name here. Line ends are bytes too. A file
  that comes from a folder that is not looked at is new.
- Git says which files are the project's, under the names it has for them: what it ignores and what lies in a submodule or another work tree is left out.
  A tracked file that a sparse checkout does not put on the disk is still there. Of the base only what is tracked counts; a base, or a project, in which Git
  has no file at all is taken as it lies on the disk. Make the base with `git worktree add`: `git archive` leaves out what `export-ignore` names, and a file
  the base does not have on its disk cannot show that an added one only moved. When Git is there and gives no answer, or cannot read a folder, `status` is `incomplete`.
- Files below a folder whose name starts with a dot, and those in folders with a usual name of build output or dependencies, are not looked at.
  A folder in which the base has no other file counts as new.
- Names that differ only in upper and lower case are one file on many disks; where a tree holds two such names, the list can be wrong there.
- An area without a form allows every file. A top-level folder the change brings is counted here and not a second time as `folder_without_area`.
- `status` is `compared`; `incomplete` with a `note` when the list may lack files or hold wrong ones, and with the number of
  `unlisted_directories` when folders of either tree could not be listed; `no_base_tree` when the folder given is not there.
- `area_number` is the place of the area in the file, and `number` that of the item's first file among all added files by path, without those that
  only moved. They are for a path or a name that is kept back.

### References a change writes

With a base tree the section also gains `references`: what files of an area with a `may_use` newly write that refers to an
area they may not use. An area follows its own `may_use`, or that of the nearest area around it that has one. The list has its
own `total` and at most ten `items`, and changes no result.

One item, `reference_not_agreed`, stands for all new references from one area to another. It gives the `rule`, the `area` and
the area it `uses`, both with their number in the file, the number of `references` counted as lines, and three `examples` with
`path` and `line`. References that an exception would allow, if it counted, are an item of their own: `exception_over` or
`exception_not_agreed` gives the numbers of such exceptions.

Change the reference; or, with the owner, add an exception with a reason and the day, or the area to `may_use`.

**What is new.** A line the base has in the same file is not new: a reference written the same, wherever it leads now, or one to
the same place. If the base's file cannot be parsed, its lines are compared as text. One that went away from another file of the
same area accounts for one to the same place. Then one to a place that is gone accounts for one to a place in the same used area
that the base did not have. An area whose folder has another name now, in the agreement too, is still the same area by its name.
`already_there` counts the lines that are not allowed and not new.

**What is read.** The imports of Python (`.py`, `.pyi`, `.pyw`), wherever they stand in a file, and in JavaScript and TypeScript the addresses that
start with `.` in `import`, `export … from`, `import()` and `require()`. `files_not_checked` counts files that have not passed: those that
cannot be read, Python that cannot be parsed, and files whose ending says another language `check` knows as code, such as Go or
Vue. Files with any other ending are not counted. Not read are names made at run time (an address
that starts with a fixed text is read as far as that text), aliases of a bundler such as `@/x`,
package names in scripts, and `require.resolve()`.

**Which file a Python name means.** The places looked in are the file's own folder, the folders around it that are no package, the
project root, and the project folders: every folder `src`, each folder that holds `pyproject.toml`, `setup.py`, `setup.cfg` or `pytest.ini`, and the folders those files name
under `where`, `pythonpath`, `package_dir` or `package-dir`, `dev-mode-dirs` and `from`, or in `find_packages()`.

- As in Python, a package or a file goes before folders without `__init__.py`. Such folders count only when the name leads on to a
  file in them, because an installed package may have the same name. What leads to the whole module goes before what leads to a part of its name,
  and nothing lies below a file. When no place has the whole module, a folder of that name around the file may be meant too.
- Of the places left, the project folder nearest around the file wins. If none of them is around it, or a file beside the importing one,
  in a folder that is no package, has the name too, all of them stay. So does a folder without `__init__.py` in that nearest project.
- `unclear` counts lines that then may lead to an area that may not be used, or else to another area or a file in no area. They are not listed. Several places in one area are listed as one.
- A name of the standard library is never one of the project. A package whose folder has another name is not found.

**Scripts are not parsed whole.** An address leads to the file it names, to one with a script ending or `.d.ts`, or to the `index` file of a
folder; what follows a `?` is left out. Comments and texts are told from code, but the text between the tags of JSX is
read as code: an import written out there can be listed. A backtick or `/*` in it, or in a regular expression, can make a later comment or text count as code.
In a file that holds `</` an `import()` or `require()` in a comment or a text can count as `unclear`. An `import()` or `require()` that such text seems to hide is counted under `unclear`.
In a minified line a regular expression with a quote in it can hide what follows.

A reference to a file that lies in no area is not listed. `areas_without_rule` counts the areas for which nothing is agreed.
`status` is that of the comparison of files above.

### Functions written a second time

With a base tree the section also gains `copies`, with its own `total` and at most ten `items`; it changes no result. `ask` says what to do,
and `status` is that of the comparison of files above.

`same_function_elsewhere`: the change wrote a Python function that another folder has too. Name, parameters and body are the same, and the
body has at least three statements, those inside others included. A method goes by its bare name, whatever its class. The types and
defaults of the parameters count, and so do type parameters; comments, layout, the function's own decorators and description and what it is said to
return do not. One other number or one more space in a text makes it another function. The item gives the number of
`places` in the whole project, how many of them are `new`, and three `examples`, the new ones first. Not listed are:

- two in the same folder;
- a function that only moved. When one moved and another was added, the one in a file of the old name counts as moved;
- copies that were there before and were changed alike under the same name, in place or in a file that only changed its folder. When two such
  groups are made the same, the smaller one is listed. What they said before accounts for no other place then;
- a function that stood word for word in a file whose base could not be parsed.

Call the one that is there. When the places are separate on purpose, write them in `kept_apart` with the reason: a new place
that an entry of the function's name holds, itself or by a folder, is not listed.

`changed_alone`: an entry of `kept_apart` says `"together": true`, and the change altered or removed the function in some of its `paths` and
not in the others. `changed` and `not_changed` name them, `number` the entry. The same things count as above, but not the
least of three statements. One more function of the name is no change, nor is a place that was not there before. In another language than Python the whole file
is compared, and only a path that is a file counts. Nothing is said about a path with a file of that function that cannot be parsed.

`files_not_compared` counts the added and changed files in other languages `check` knows as code, Python that cannot be parsed, and files with a
new function that is too deeply nested to read, all as they are now. A copy under another name or with a small difference is not found.

## When to add a level

A new folder level changes real addresses, so it needs a reason that a check or a person can hold it to: what is
inside is used by others than its neighbours, is built apart, runs at another time, lives for another span or is kept by someone else.
A number of files is not a reason by itself. The owner decides; do not move files on your own.

### List what a move touches

Write the move that is asked for in a JSON file and ask for the list before you move anything:

```json
{
  "gain": "built apart: the parser becomes its own wheel",
  "old_addresses": "app/parser.py imports the new place until 3.0",
  "moves": [{"from": "app/parser", "to": "packages/parser"}]
}
```

```sh
PYTHON <skill>/scripts/wiki.py moves --root <project> --plan <moves.json> --target main
```

`from` and `to` are a file or a folder, from the project root; `to` is the whole new address, the name included. What is said of a file goes
before what is said of its folder. The command writes and moves nothing, and every list it gives is whole. Without Git it leaves out
folders that start with a dot and those of dependencies and builds, and `incomplete` says so. Submodules are not looked at; `incomplete` names them.

`gain` says what can be held to once the files lie apart; one of the five reasons above. Without it there is no list, only the item
`gain_missing`. Whether the reason is good is for a person. The other `problems`, which end the command with exit code 1 beside the list:

- `address_taken`: two files get one address, or a file or folder that stays has it, also when only the case differs, when Git leaves it out, or when a file lies in the way;
- `old_address_not_said`: a file lies in an area the agreement calls `public`, and `old_addresses` does not say how the old address stays usable.

The list has these parts:

- `moves`: each file with its old and new address, and in how many places it is referred to and mentioned; 0 means none was found, not that nobody uses it.
  `folders` gives the same for each folder of which nothing is left, if something names it or no folder around it goes too; `to` is empty when its files part;
- `to_change`: the lines whose import or link no longer leads to the file once the files lie at their new addresses, also those in the moved files themselves. Read are
  Python imports, relative addresses in JavaScript and TypeScript, and local links of Markdown pages, in HTML too. An import that still leads there, such as one between two
  files that move together, is not listed;
- `starts`: folders that packages start from and that will be another one, such as `src` when it is renamed or `app` goes into it: `from`, `to`, how many `imports` lead there from
  then on, and the settings it is `named_in`. The imports are not listed one by one, because one setting repairs them all; its line is in `to_look_at`. A folder the settings name already is left out;
- `to_look_at`: for a person,
  - other lines with an old address: settings, comments, commands, texts, web addresses, a path given name by name such as `"app" / "parser.py"`, and links in a block of code, fenced or behind four spaces. In a list, a quotation or a block of HTML a link behind four spaces counts as a link, though it may be code.
    The end of an address counts when no file that stays has the same end;
  - imports that may lead to more than one file, or that hold only when the file is run by its path, as they lead to one beside it;
  - in the moved files, relative addresses such as `../x.json` or `js/app.js` that no longer hold, and `__file__`, `__dirname`, `import.meta.url` and their like: what is counted from there may be off;
- `branches`: the local branches not merged into `--target` that change one of the files or add one to a folder that goes; `not_compared` names those without common history. Without
  a target this part is `not_checked`;
- `not_checked`: addresses put together while the program runs and one name alone, users outside the project folder, in this repository or in others, and branches that are only on a remote;
- `files_not_read`: files over 2 MB, files that cannot be read, and Python whose imports cannot be parsed. Only its text is looked through. Files that hold no text, such as pictures, are not counted unless they are over 2 MB.

One name alone is no address: a folder in a drawn tree, the bare name of a module in a text, a setting such as `testpaths = ["tests"]`, or what an alias like `@/utils` leaves is
not listed. After the move, run the project's own build and tests, and ask for the old addresses with a text search.
