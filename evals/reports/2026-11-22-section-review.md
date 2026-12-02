# Section evidence review pilot

Scope: issue #8, public offline fixture copied into isolated temporary Git repositories.
The shipped fixture stays non-opted-in; no downstream project, installed host or live
runtime is exercised. Review records attest an explicit review step, not semantic truth.

`tests/test_section_review.py` reproduces same-count service behavior drift and checks
that the actual fixture contract tests fail. `find` and `check --reviews` retain
`needs_review` after build, which leaves the baseline unchanged. Explicit review of
an available committed revision alone replaces the baseline; dirty selected content
or bindings cannot be attributed to an older commit.

Additional controls cover authored-section-only drift, test-only drift, selected
config evidence, missing/duplicate source and section, corrupt/missing receipts and
Git commits, changed evidence selection, current/immutable text+JSON locators,
normalized CRLF, adjacent prose, unselected source bodies, declared pure symbol move,
read-only queries and projects without opt-in or Git history. Tests execute only
synthetic code; the helper never executes recorded check commands.

Validation commands:

```sh
python -m unittest discover -s tests -p test_section_review.py -v
python -m unittest discover -s tests -v
python -m unittest discover -s evals/fixture-project/tests -v
python project-wiki/scripts/wiki.py check --root evals/fixture-project
python project-wiki/scripts/wiki.py evaluate --root evals/fixture-project --tasks evals/tasks.json
python project-wiki/scripts/wiki.py check --root .
```

The 18 focused review regressions and 540 repository tests pass locally (one existing
platform skip), as do 19 fixture tests, both Wiki checks and 28 routing tasks. A default
package build and doctor source comparison pass; nothing is installed. Exact-head CI
results are recorded in the draft PR after publication; a fresh generated index alone
is not those results. No automatic hooks, daemon, network fetch, authored prose repair,
installation or release were added. Whole-file needle/test boundaries are conservative;
only selected Python symbols have a bounded syntax-aware fingerprint in this pilot.

The first candidate CI exposed a Windows-only test setup error: directly removing
read-only Git objects failed. The no-Git negative control now moves the temporary
Git directory outside the fixture instead; no permission or production behavior
is changed. Final exact-head matrix results are retained in the PR.

Recording also requires the exact opted-in section in the supplied committed rule;
dirty opt-in additions and switches to another existing anchor are rejected. Fresh
non-opt-in controls require no Git executable; only opt-in cases capability-skip
when Git 2.45+ / `--no-lazy-fetch` is unavailable. The no-fetch guard is not relaxed.

## 2026-12-01 follow-up after integration with main

On the synthetic `public-api / failure-not-empty` rule, the existing draft
accepted an edited statement when the receipt's statement hash was edited
with it. A receipt could also cite a byte-identical file outside the reviewed
rule's binding. Both cases now require review. Historical evidence is resolved
from the immutable rule and its declared targets. A missing current source
keeps its verified historical link available for recovery.

Two writer checks simulate edits during review. Replacing the manifest with
an unrelated new title or changing the selected implementation before saving
refuses the write and preserves the affected files. The original behavior,
prose, bound-test and pure-move probes still pass. The four new cases all
failed against the integrated draft before the fix. All 22 focused cases pass
afterward on Windows.

## Public maintenance replay

The first phase-two maintainer replay used the public
[`workflow-capture / exact-impact` owner](../../docs/wiki/architecture.md#workflow-capture)
and the corrective commit from [PR #17](https://github.com/sairaisaika/projectWikiSkill/pull/17).
In an isolated checkout, a test-only opt-in selected the existing rule, owner
section, `validate_native`, `check_capture`, and the bound workflow tests.
The baseline used public revision `853a7da8ad2e6c5ea3cf2e7d4aa7cd99f46d5c99`.
The replay applied the actual patch through `0952a622aa8cff3cd1c72adde571b478a3acc1d1`
and regenerated indexes separately. The original rule statement remained valid
after inspecting the changed capture input check.

The same default package from `51d383a386064da557c8edcb7c4cb4260a7d8037` drove
the complete walkthrough on Windows. Doctor matched the package to that
source, including support files and identity. The bundled `wiki.py` SHA-256
was `1cd90239271f6e10bd0b8b3a519f4855aa1331feddd7930b1787706ab319836d`.

| Operation | Observed result |
|---|---|
| Record the baseline, build, then find the existing owner | Navigation open and rule reviewed. The earlier package also resolved the same owner through its original commands. |
| Apply the actual source fix, then run `find`, `status`, and `check --reviews` | All three returned 1 and reported `stale_index` alongside `bound_evidence_changed`. The affected `source:current` resolved to `project-wiki/scripts/workflow.py:401` on both sides. Its fingerprint changed even though the line did not move. |
| Rebuild and rerun checks | Navigation opened and plain `check` passed. `find` and `check --reviews` still required review. |
| Verify the change | The new public regression `test_terms_created_after_capture_make_it_historical` exited 1 before the fix and 0 after it. All 97 bound workflow cases in the replay passed. |
| Explicitly record the reviewed revision, build and recheck | The rule returned to `reviewed`. The receipt write changed only `docs/wiki/routes.json`. Builds changed only the generated indexes. The diagnostic commands left tracked bytes intact. |

The opt-in and two receipt revisions were local to the replay. This measures
one maintainer walkthrough on an actual public change. The CLI still reports
semantic validation as unverified. Independent adoption, installed host
behavior and general accuracy remain unmeasured.
