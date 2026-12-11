# Working in this repository

This repository documents itself with its own skill. Ask the wiki before reading widely.

- To find where something lives: `python project-wiki/scripts/wiki.py find --root . "your question"`.
- Before adding a piece or a behaviour: `python project-wiki/scripts/wiki.py query --root . "what you are adding"`.
  A `REUSE` line names the implementation to reuse or extend instead of writing another.
- Before changing a file you do not know: `python project-wiki/scripts/wiki.py context --root . --file PATH --history`.
  It names the owning route, the wiki sections to read and the rules bound to that file.
- An answer of `unknown` or `UNREGISTERED` is a gap in the wiki. Run
  `python project-wiki/scripts/wiki.py adopt --root . --file PATH` and add or repair the route as part of your change.
- Maintainer entry page: [docs/wiki/engineering-entry.md](docs/wiki/engineering-entry.md).
  Open work and its acceptance criteria: [docs/wiki/sdd-roadmap.md](docs/wiki/sdd-roadmap.md), section 3 任务
  (requirements R-n with acceptance, tasks T-n with state and evidence); stage records are in `docs/wiki/plan-history/`.
- Use `python3` where `python` is not on the path.
- Before asking for review, match each new sentence that says the helper does something to a test or a measured number.
- Before pushing, run the tests, `python project-wiki/scripts/wiki.py build --root .` after changing the helper or
  the manifest, and `python project-wiki/scripts/wiki.py check --root . --reviews --base-root <checkout of main>`.
  CI blocks on that last command.
