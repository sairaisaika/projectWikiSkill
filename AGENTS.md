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
- Every change follows SBTS, in this order, in [docs/wiki/sdd-roadmap.md](docs/wiki/sdd-roadmap.md):
  1. Spec: a requirement with `WHEN … THEN …` acceptance.
  2. BDD: at least one scenario with real values.
  3. TDD: the check written first and seen to fail, then the change that makes it pass.
  4. SDD: a task row with its stage and merge gate. Once its check passes, record in the 反哺 table whether what was
     found changes the requirement or a scenario. "No change" is a valid decision; loosening an acceptance needs the
     user's consent first.
  A request that arrives during a task, and a finding that reaches other tasks: decide by the three questions and three
  impacts under 两层 SBTS there, and write the plan before the source.
- Use `python3` where `python` is not on the path.
- Before asking for review, match each new sentence that says the helper does something to a test or a measured number.
- Before pushing, run `python scripts/prepush.py`. It builds, checks review receipts, compares with `origin/main`
  and runs the tests. CI's check job runs the same script on three systems and two Python versions.
