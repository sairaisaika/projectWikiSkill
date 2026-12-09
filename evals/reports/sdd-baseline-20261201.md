# Rule review baseline on main, 2026-12-01

Source `2fbe0d1239c7c02d731f335eb56773dd686894fd`, extracted with `git archive` into a
temporary directory. Each mutation ran on its own copy of the public article fixture.
Command under test came from the same source revision. [Issue #8](https://github.com/sairaisaika/projectWikiSkill/issues/8)
describes the original problem. The [SDD roadmap](../../docs/wiki/sdd-roadmap.md)
defines proposed acceptance.

| Case | Perturbation | Observed result |
|---|---|---|
| Baseline | Original fixture | `status` exit 0, `find` exit 0, owner `public-api`, contract tests pass |
| Source drift | Change `src/service.py::get_articles` so a dependency returning `None` produces a successful empty list | `find` exit 1 with `stale_index`. After `build`, `find` exit 0 with the same authored rules. The unavailable-versus-empty contract test fails. |
| Authored prose | In `interfaces.md` change the prose describing `None` while retaining the `public-api` anchor and leaving the route registry intact | `status` reports `find_gate: open` and `find` exits 0 |
| Test-only reference | Append a synthetic comment to `tests/test_diagnostic_evidence.py`, a declared test absent from `sources` | `status` reports `find_gate: open` |

Use the normal `wiki.py status --root <fixture>`, `wiki.py find --root <fixture>
"Change the ArticleSource failure contract" --json` and `wiki.py build --root
<fixture>` entry points. Run `python -m unittest discover -s tests -p
test_contracts.py -q` from inside the copied fixture. Before and after rebuilding,
compare `evidence.rules` in the `find` JSON. For the source case, replace the
unavailable return value with `{'ok': True, 'data': []}`. For the prose case,
replace `means unavailable;` with `means successful empty;`.

The test-only comment demonstrates that the current lookup does not track that
test file as review evidence. It does not demonstrate semantic change. These
are controlled structural and fixture behavior observations, with no new host,
installation, user-adoption or deployment evidence.
