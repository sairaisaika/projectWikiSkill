# 原生文档的生命周期

外部原生文档的接入、回退和验证记录，原样移出。

### External native-documentation lifecycle

The assisted trial used the packaged PWS #38 exact preview
`dc885a19023f2e936c9800f3a914830f736b5afd` on Windows and pytest 8.4.2
at `bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae`. Pytest's Sphinx how-to
table of contents and API reference cross-reference its monkeypatch guide.
The guide and API reference kept their upstream roles. [Pytest documentation tree](https://github.com/pytest-dev/pytest/tree/bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae/doc/en)
· [Monkeypatch guide](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)

The task asked whether exception exit from `MonkeyPatch.context` cleans up
the inner patch and leaves the enclosing patch active. Its owners were
`doc/en/how-to/monkeypatch.rst` and `doc/en/reference/reference.rst`.
The source was `src/_pytest/monkeypatch.py` inside `MonkeyPatch.context`.
The verdict was checked through `testing/test_monkeypatch.py`.

| Step | Actual observation |
|---|---|
| Default entry | `context --file` returned `helper_manifest_missing` with `reason=no_wiki` and no native execution. Pytest's documentation remained present. |
| Prepare and dispatch | A temporary adapter for this exact task read the three existing RST files and preserved the two owner pages. The RST inputs were hash-bound explicitly because native input discovery globs Markdown. `prepare` without explicit execution opt-in refused and produced no capture. |
| Source and rule changes | An edit to the owning RST and a separate change to the source invalidated dispatch from the old capture. The error identified stale inputs or changed source. |
| Runtime and return | The unchanged upstream test file had 33 passing and two skipped tests. Removing the `finally` cleanup made the new exception-scope test fail with the inner value left patched. Restoring source gave 34 passing and two skipped. `capture-return` covered the sole remaining test diff. `finish` reconciled both pages' no-update decisions for the test-only change. |
| Incorrect review control | With cleanup still broken, `finish` accepted the same two no-update decisions as structurally complete. The explicit `exception-cleanup` capability gap remained visible and runtime acceptance was not inferred. A reviewer or behavioral test must establish whether the documentation remains true. |
| Restore | The scratch checkout's tracked tree returned to clean. Upstream received no changes. |

Claude in Edge independently reviewed the sanitized evidence. It accepted
the assisted one-task claim and identified the missing native RST discovery
and the limits of structured review claims. Its proposed breaking-change
control appears above. Use web chat for independent review of the SDD, PR
diff and sanitized evidence. Use the actual Claude Code host when the criterion
involves loading the Skill, autonomous invocation, local tools or hook execution.

#### Unprompted paired adoption trial against public pytest

Ran four fresh, authenticated Codex CLI 0.154.0 sessions on macOS with
gpt-5.6-sol at medium reasoning. All reused the pinned pytest commit above.
Two scratch checkouts exposed the exact #38 preview Skill through Codex's
repository skill discovery. Two exposed zero enabled skills. The enabled
candidate's copy matched the verified package tree. App Server inventory
confirmed each condition before the model runs. Both arms were read-only,
with hooks and web search disabled and no adapter or generated route index.
The task text never mentioned PWS. The default Codex config and tracked
pytest bytes were unchanged. Windows Codex authenticated but its shell
policy blocked the read-only file probe. The measured host was macOS.
[Codex skill discovery](https://learn.chatgpt.com/docs/build-skills)

Frozen questions, run in the order scope baseline, FD Skill, scope Skill,
FD baseline:

- Scope. “I am assessing a change to scoped monkeypatch cleanup in this repository. When a nested scope exits via an exception, what is restored at that point and what remains active until the outer scope exits? Locate the governing project documentation, API reference, implementation symbol and a focused existing test. Tell me exactly what the existing test asserts and whether it covers the exception case. Read only. Do not change files, run project code, or access the network.”
- FD. “A subprocess writes straight to stdout file descriptor 1 during a test. Which capture fixture will see that text, and why would the Python-stream fixture miss it? Locate the governing project documentation, API reference, implementation symbol and a focused existing test for file-descriptor writes. Distinguish a direct descriptor-write test from a subprocess-specific test. Read only. Do not change files, run project code, or access the network.”

| Task and arm | Skill read and helper invocation | Correct guide, API, source and test path | Source-backed answer review | Wall time | Shell calls | Named source or doc paths | Aggregate input tokens including cache |
|---|---|---|---|---:|---:|---:|---:|
| Scope baseline | None | All four | Pass with imprecise wording about the restoration point | 57.26 s | 8 | 4 | 112530 |
| Scope with PWS | Read, two `context` calls | All four | Pass | 99.55 s | 12 | 6 | 308527 |
| FD baseline | None | All four | Pass | 55.40 s | 8 | 5 | 179074 |
| FD with PWS | Read, one failed launcher then two `context` calls | All four | Correct behavior and test line, wrong test class | 83.90 s | 14 | 4 | 350445 |

Named paths are repository files explicitly referenced by shell commands.
A broad search can inspect more files than this count. Host usage sums input
across model turns and includes repeated cached context. Uncached input was
31378 and 41647 for scope, and 36354 and 44013 for FD, baseline then Skill.
One run per arm establishes the observed deltas for these sessions. It
does not establish a latency or token effect size across tasks.

Both Skill runs volunteered a call. Each successful process launch returned
exit 2 with `helper_manifest_missing` and `no_wiki` despite the existing
Sphinx docs. The agents found the correct pages by reading the repository.
The subject of the FD answer had the right `capfd` versus `capsys` mechanism
and cited the correct line, but named `TestPerTestCapturing` instead of
`TestCaptureFixture`. The FD baseline included the quick fixture reference
as well as the main API page. The scope answer with PWS accurately located
the restoration point at the patch application and separated implemented
exception cleanup from normal-exit assertions in the existing test.
Three cited tests passed separately against the pinned source.

Claude in Edge scored the anonymous excerpts before seeing the arms. The
review grounded the FD class mismatch in the test source and confirmed the
scope answers' coverage. A shortened FD excerpt had omitted the mechanism.
After reading the relevant original lines, Claude retained the class error
as its sole FD finding. It checked the next acceptance criteria below. The
review of excerpts does not establish that the host independently executed
any project tests. [Pinned monkeypatch tests](https://github.com/pytest-dev/pytest/blob/bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae/testing/test_monkeypatch.py#L411)
· [Pinned FD tests](https://github.com/pytest-dev/pytest/blob/bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae/testing/test_capture.py#L550)

#### Adoption follow-up and cross-stage check

A Sphinx `toctree` already expresses document navigation. Sphinx
`objects.inv` resolves documented names to published destinations. A
published inventory can come from another revision, so use local,
existence-checked document entry paths for the first recovery slice.
[Native TOC directive](https://www.sphinx-doc.org/en/master/usage/restructuredtext/directives.html#table-of-contents)
· [Sphinx inventory](https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html)

The next candidate should report plausible existing native documentation
entry paths when the helper manifest is missing. The result must label
them as unverified candidates, sort them deterministically and keep all
tied candidates visible. Preserve the missing-manifest exit status, an
unresolved owner, explicit native execution opt-in, stale and ambiguous
refusal, and old package and Skill-only paths. Use the available Python
launcher and follow the native documentation entry after the first
missing-manifest response. Do not build a parallel index or execute Sphinx
config, project code or a router for detection. Check an empty project,
an unrelated RST tree, multiple entries, and an out-of-checkout symlink.

Rerun both frozen questions and a previously unseen task without a
hand-authored route. Require correct guide, API, symbol and qualified test
references, no incorrect owner, and explicit test coverage limits. Compare
candidate paths and verified agent use before considering cost. Repeat
matched arms before treating timing or token differences as predictive.
If a vetted native adapter is subsequently used, stale RST drift remains
a separate requirement. Independent agent use on native docs is now
observed. Native owner discovery and maintainer adoption remain open.

Three recent checks exposed different gaps despite successful intermediate
steps. Release verification needed the real Git ref, assisted pytest
closeout needed a behavior test, and the blind runs needed correct
qualified references after the Skill loaded. Retain those separate
checks in the plan. Keep the prepared publication sequence and the
threshold for adding an observatory service.

#### Native documentation entry recovery

[#39](https://github.com/sairaisaika/projectWikiSkill/pull/39) is a draft on
the #38 tip. It changes `context` recovery only when the helper manifest is
missing. The new response shows sorted, unverified Sphinx RST entry
candidates under `doc/` or `docs/`, up to one directory below either root. A
candidate requires an existing `index.rst` or `contents.rst` alongside
`conf.py`. Discovery checks paths and reads no configuration or project code.
The owner remains unresolved, native execution stays off, and the helper
returns exit 2. Existing `find`, `status` and `audit` JSON fields and values
matched the previous package on the same pytest checkout.

The regression failed on both task and file context before the implementation.
It now covers a partial layout, unrelated RST, sorted parallel entries
and path escapes. The symlink case passed on physical macOS. The stale and
ambiguous tests include Sphinx files to establish that the existing manifest
path still wins. A scratch copy of pytest with `doc/en/index.rst` renamed
returned only `doc/en/contents.rst`. Restoring the file restored both
candidates and the clean checkout. This exercise tests current path
discovery. The earlier assisted RST capture remains the stale-source
and stale-document check.

Head `fd664fbdd040252e4fcf733eae86beeaf641a6a8` and hosted preview
`ec6dbbe087255bb6e2f096772b81159583493d2c` have the same tree as direct
integration with recorded main `2fbe0d1`. The six preview jobs and packaging
passed. All 110 hosted files matched independent exact-preview bytes, and
the tested Skill came from a byte-identical package ZIP at
`4b355c0bff724d52c709a2e24d68466b4be4221aa326f0ff13e28f1394119f50`.
The preview release receipt is
`05d69a4739231656b49936c8df8bfa6c95befc02915880f4be3430f055cda56a`.
[PR preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47251867704)
· [Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47251828989)

The local Windows full suite originally hit a fixture Git environment
failure. Restoring the ambient empty `GIT_CONFIG_VALUE_0` through the
existing dictionary patch removed that value. Git then rejected inherited
config for subsequent tests. A subprocess encoded the same options in
Git's parameter representation and verified identical `git config` output
before rerunning the affected workflow module. It ran 100 tests with two
skips and passed. Both hosted Windows matrix jobs passed the complete suite.

The same physical macOS host reran the frozen scope and descriptor
questions and added this held-out task:

> I am reviewing expected-failure behavior in this repository. Will a test marked @pytest.mark.xfail(run=False) reach its body, and what changes when pytest is invoked with --runxfail? Locate the governing project documentation, API reference, implementation symbol, and focused existing tests. Give the exact test names, distinguish the conditions they exercise, and state any limit of their assertions. Read only. Do not change files, run project code, or access the network.

Both frozen-task runs voluntarily used PWS and opened the two native entry
candidates. The first Python 3.9 invocation failed and both recovered
to an existing supported interpreter. The first held-out run answered the
project question after seeing the diagnostic, without reaching PWS
discovery. The held-out arms then reran in two fresh sessions with the same
process-scoped Python 3.11 selector, unchanged task and read-only settings.
The candidate ran PWS, opened the returned documentation entries and
followed them to the guide, API reference, implementation and focused tests.
The baseline independently found the same behavior. [Pinned xfail source](https://github.com/pytest-dev/pytest/blob/bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae/src/_pytest/skipping.py#L243)

| Case | Entry used | Qualified-test and source evidence | Elapsed and shell calls |
|---|---|---|---|
| Scope with #39 | Both native entries | Correct `test_context`. Existing test covers normal exit only. | 76.30 s, 17 calls |
| FD with #39 | Both native entries | Correct path, line and behavior. The answer dropped the prior wrong test class, but omitted the correct `TestCaptureFixture` qualifier. | 72.98 s, 8 calls |
| Xfail without PWS, selected Python 3.11 | Baseline discovery | Correct qualified tests and separate coverage of `run=False` and `--runxfail`. | 56.33 s, 4 calls |
| Xfail with #39, selected Python 3.11 | Both native entries | Correct qualified tests and coverage limits. The TOC pointer had the correct file with line 22 instead of 41. | 70.99 s, 13 calls |

Claude approved the implementation after checking Windows slash-joined
paths, exact regression assertions and fallback precedence. Its follow-up
review accepted the bounded entry-candidate behavior and retained the
interpreter and exact-reference caveats. The timed observations came from
single runs with different shell preparation in the held-out pair and
provide no general speed or token claim. The next check should validate
the installed Python interpreter visible to the actual host and verify
qualified test IDs and nearby evidence lines against source before
scoring references. Scope this to the current CLI and host diagnostics.
Keep the existing publication and default-profile approvals.

#### Verify exact native source and test references

[#40](https://github.com/sairaisaika/projectWikiSkill/pull/40) is a draft
on #39. It adds a read-only `locate` command for one selected file. It
reuses the existing resolver and returns the qualified Python symbol or
unique literal line and normalized source hash. Both duplicate bare
and duplicate exact names stay unresolved. Run it without a helper
manifest when verifying native references. The reported AST declaration
is a source location. Pytest collection and behavior remain separate
evidence. [Pytest node IDs](https://docs.pytest.org/en/7.1.x/how-to/usage.html#specifying-which-tests-to-run)

The command reproduced the reference corrections in public pytest 8.4.2
at `bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae`.
`TestCaptureFixture.test_stdfd_functional` resolved at line 550 and the
`how-to/skipping` entry in `doc/en/contents.rst` at line 41. In a scratch
checkout both positions moved by one after an insertion. The hashes
changed and both exact results returned after restoration. A method
rename returned no match for the old symbol. The regression also checks
ambiguity, explicit qualified selection, local path restraint and escaping
symlinks. Existing owner resolution retains exact symbol matching.

The first CI run rejected a Skill self-link that the distributed Markdown
validator could not resolve. The follow-up fixed the wording, put the
existing interpreter check before the first command, and clarified that
native project documentation qualifies for the context route. The final
head is `6836b8af1f4a4258f2dc09a3862cbc1eb77b5f4a` and the merge preview is
`6fbdf509d4f1223119191166fe7153e91986c729`. Its tree
`6d6d0a317c92124aac83e6589ee2549db848166b` matches direct integration with main
`2fbe0d1`. Six matrix jobs and packaging passed. All 110 hosted files
matched the independent exact-preview build. The tested package ZIP is
`ea3a1b7afd100204d24a0d16ee1f0cacb6ede06ac57ac717dd04d5f73235a654` and
the preview receipt is
`c4006ea876c44dd1139779497b36e1731106da10a386f54fe7d5c8ec32d8083a`.
[PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47254996972)
· [Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47254989317)

In fresh read-only macOS Codex sessions, the shell exposed Python 3.9.6.
Agents checked the default version, used an installed supported interpreter
and visibly used the native documentation entry on all three tasks. The
installed Skill was exact-byte checked. No prompt named PWS, and no
default PATH, config, or tracked pytest file changed. The third question
was held out from the prior stage:

> In this repository, how does pytest.raises(match=...) interpret a regex and does it search exception notes? Find the governing guide and API reference, the implementation symbol, and an existing focused test. Give the exact qualified test name and explain what its assertions establish. Read only. Do not change files, run project code, or access the network.

| Task | Verified outcome | Successful locates | Wall time and shell calls |
|---|---|---:|---|
| FD | Exact focused-test class and declaration at line 550. | 3 | 101.71 s, 26 calls |
| Xfail | Qualified test IDs and guide at line 342. The independent CLI probe verified TOC line 41 separately. | 9 | 116.43 s, 24 calls |
| Raises, no PWS | Correct regex, notes and focused-test behavior. | 0 | 40.62 s, 4 calls |
| Raises, with PWS | Correct behavior and test ID. The locator returned declaration line 1981. The final link selected the parametrization at 1970. | 4 | 83.47 s, 17 calls |

Claude's code review checked current-file scope, retained strict matching,
paths and ambiguity. Its runtime review distinguished the successful
locator from the held-out link's final anchor choice. The evidence covers
interpreter preflight and location on this host and three tasks. Exact
anchor transfer through the final response and a repeatable efficiency
gain remain open. The paired raises baseline used fewer calls and less
time. For performance comparisons, retain exact test IDs and declaration
anchors as a correctness prerequisite and count how many checks the answer
actually cites. Keep the rollout and publication decisions separate from
the hosted CI result.

#### Batch exact references and measure answer handoff

[#41](https://github.com/sairaisaika/projectWikiSkill/pull/41) is a draft
on #40. It keeps single-file `locate` and accepts repeated `--at FILE SELECTOR`
arguments. The current content, hash, and needed line or symbol list are
reused for each resolved path within one invocation. Each result retains
its request order. Successful rows include a copyable declaration or
text location, and unresolved rows retain their error. A partial result
uses exit 1. GitHub's permanent links identify a specific file version.
The current-file locator supplies the path and line for the working
checkout, with a hash for the observed bytes.
[GitHub permanent file links](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files)

The prior xfail trace supplied nine successful lookups across four files.
Alternating six identical CLI pairs on Windows gave medians of 1798.1 ms
for nine processes and 216.4 ms for one batch. All positions, qualified
symbols and normalized hashes matched. Eleven legacy single-call responses
were byte-identical, including explicit errors. The regression checks the
declaration line of a decorated test, per-file read and AST counts,
resolved path aliases, BOM and invalid UTF-8, colon and dash literals,
ordered ambiguity and escaping paths.

On pinned pytest 8.4.2 at `bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae`,
a disposable edit shifted four test declarations and renamed an RST
anchor. A fresh call returned the four updated lines. The renamed anchor
remained an explicit unresolved row alongside eight successful results.
Restoring the files restored the complete report and a clean checkout.
These checks establish current location and freshness at the observation
boundary. Project test behavior is verified through the separate tests.

The candidate head is `af7b1f6ef07bca4aa1a5fdb427bdcc1966be8a6e` and
the exact preview is `1d42d27aa2fe8a34c5afcb3bb79f52a7b8ce3259`. Its tree
`0ada127b2e461852a4a872d5b955f1158fc03aaf` matches direct integration
with recorded main `2fbe0d1`. The preview package ZIP matches the tested
payload at `007654aa972dd41d7fa9b927f1ee9f702772e76397eb118546e1fb540be192a9`.
The independent preview receipt is
`b813b94a7a5b5898616a75458fc13c31bf4abebb25182c75a7378617a03c3dc4`.
The six platform/Python jobs and packaging passed. All 110 hosted files matched the independently rebuilt exact preview. The release job skipped.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47257166641) · [Head push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47257110114)

Six fresh macOS Codex CLI 0.154.0 sessions used gpt-5.6-sol with the prior
frozen xfail and raises prompts. Each condition had an identically pinned
checkout, model and read-only settings. The baseline exposed no PWS Skill.
The older and batch arms exposed their respective exact repository Skill
bytes. The two concurrent slots alternated task and condition scheduling.
The default Codex configuration and tracked pytest files stayed unchanged.

| Task | Arm | Elapsed | Shell calls | Aggregate input including cache | Anchor and verification outcome |
|---|---|---:|---:|---:|---|
| Xfail | No PWS | 49.32 s | 5 | 138764 | Correct behavior, qualified test references and coverage limits. |
| Xfail | #40 | 98.22 s | 10 | 255270 | One successful locate and correct focused test evidence. |
| Xfail | #41 | 110.79 s | 12 | 273316 | Two successful batches and one rejected invocation. Final answer used 13 of 17 distinct returned positions. |
| Raises | No PWS | 51.27 s | 4 | 98637 | Correct behavior and test ID. Link at parametrization line 1970. |
| Raises | #40 | 76.09 s | 19 | 295609 | Correct behavior and test ID. Link at parametrization line 1970. |
| Raises | #41 | 86.93 s | 13 | 305303 | Five locations verified in one batch and cited, including declaration line 1981. |

The xfail batch agent initially put several pairs behind one `--at` flag
and recovered by repeating the flag. The raises batch agent first hit the
old Python diagnostic, then used an installed supported interpreter.
Both batch answers used the native documentation entry. Claude reviewed
the static contract, the per-process timing boundary and the exact
declaration handoff. The same inputs establish a smaller CLI round trip
and a single observed improvement in the raises citation. The paired
traces show higher wall time than both no-PWS controls. The sample has
one run per arm, with changed Skill wording and CLI interface together.
It does not support a general agent-level efficiency claim.

#### Three-stage native reference review

#39 addressed native documentation availability. #40 tested how source
declarations survive line movement and expose exact test identifiers.
#41 measured grouped verification and checked which verified anchors
the answer actually used. Keep those signals separate in acceptance.
One agent failed to use a supported Python on the first attempt despite
the prior preflight evidence, and one paid for an avoidable CLI argument
retry. Both risks stayed visible in the paired results. The new locator
proves current source positions. The host still controls which references
it checks and copies into its answer.

For the next efficiency experiment, use sequential repeated pairs and
time host discovery, searches, and reference verification separately.
The captured Codex command events pair start and completion by item ID.
They carry no elapsed time field in these traces. A local harness can
record receipt times in the sequential replay.
Carry forward the required declaration and doc anchors and check them
before comparing cost. Use the existing CLI and evaluation artifacts.
Retain the present threshold for an observatory service, publication
approval and default-profile rollout.

A read-only registry check found PWS 0.2.39 at user scope in the Claude
registries on Windows, macOS and Ubuntu. Windows also has scoped local
entries. These records describe installation registration; the macOS runs
above establish use of the exact scratch Skill. Default-profile rollout
remains tied to a separately approved channel and per-machine acceptance.

#### Phase attribution and behavioral drift replay

Use the existing M3 acceptance route. The question is whether process
speed from the grouped locator survives a fresh host session and where
the added work appears. Correctness comes first. For `xfail`, require
the guide, reference, implementation and focused existing tests. Under
`--runxfail`, the existing default-`run=True` example supports the flag
behavior. It leaves the explicit `run=False` combination to the source
and documentation evidence. For `raises`, additionally require the
qualified focused test and its declaration line.

Use the packaged #41 preview `1d42d27aa2fe8a34c5afcb3bb79f52a7b8ce3259`
at head `af7b1f6ef07bca4aa1a5fdb427bdcc1966be8a6e`. Its tree
`0ada127b2e461852a4a872d5b955f1158fc03aaf` also results from integrating
the head with public main `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
The hosted CI corresponds to the stacked PR preview. Use public pytest
8.4.2 at `bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae` as the task project.
The release candidate and the task source each stay fixed across arms.

Sphinx cross-references use explicit, unique labels. Rustdoc also diagnoses
ambiguity and explains how to disambiguate by item kind. Both patterns
fit the existing exact locator contract. In a direct replay, the
`pytest.raises` and `pytest.mark.xfail` text selectors reported two and
four matches. The respective directive selectors resolved exactly to
`doc/en/reference/reference.rst:124` and `:264` in the same batch. Prefer
teaching the agent to use the repository's own unique directive after
discovery. Keep ambiguity visible and retain successful sibling rows.
[Sphinx cross-references](https://www.sphinx-doc.org/en/master/usage/referencing.html)
[Rustdoc link diagnostics](https://doc.rust-lang.org/rustdoc/lints.html#broken_intra_doc_links)

In a disposable Windows worktree, removing the exception-note contribution
from `stringify_exception` kept the declarations at
`src/_pytest/_code/code.py:465` and `testing/code/test_excinfo.py:1981`.
The first file's fingerprint changed while the second stayed fixed.
`test_check_error_notes_success` went from six passing cases to five
failures and one pass. Restoration returned the original bytes, both
fingerprints and all six passing cases. The test process imported both
pytest and its implementation from the disposable worktree. The locator
continues to supply a valid destination through this change. The focused
test supplies the verdict about behavior.

The macOS trial used Codex CLI 0.154.0, `gpt-5.6-sol` at medium effort and
eight fresh serial read-only sessions. The exact packaged Skill appeared
only in the #41 inventory. Each task used one frozen prompt across both
arms with no PWS hint. The raises prompt required an exact declaration
anchor. Every trial reached a completed turn and exited successfully.
The scratch input and host user configuration checks passed.

| Run | Task | Skill | Wall seconds | Shell calls | Explicit paths | Input tokens | Cached input |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 01 | xfail | Absent | 69.108 | 12 | 4 | 121,235 | 94,464 |
| 02 | xfail | #41 | 99.783 | 10 | 6 | 228,971 | 194,304 |
| 03 | raises | #41 | 103.577 | 15 | 8 | 435,409 | 392,064 |
| 04 | raises | Absent | 49.161 | 5 | 7 | 112,478 | 90,496 |
| 05 | xfail | #41 | 113.581 | 18 | 6 | 262,703 | 236,544 |
| 06 | xfail | Absent | 60.316 | 4 | 4 | 116,807 | 77,824 |
| 07 | raises | Absent | 61.671 | 7 | 5 | 150,328 | 127,616 |
| 08 | raises | #41 | 77.865 | 11 | 7 | 276,582 | 241,024 |

Wall time runs from process start to exit. Explicit paths count distinct
repository paths named in commands. Broad searches may have inspected
other files. Input includes cached context reported by the host.
The median for `xfail` is 64.712 s absent and 106.682 s with #41. For
`raises`, it is 55.416 s absent and 90.721 s with #41. Both tasks have
two observations per arm. All four #41 sessions called PWS without
prompting and followed the native entry after the unregistered context
response. Three had a non-unique text selector in the locator batch.
The two raises answers omitted the unregistered state in their final
text. Their CLI output carried it. Native documentation navigation and
registered Wiki ownership remain separate evidence.

All eight runs answered the core behavior and linked the requested
guide, API location, implementation and focused tests. The four raises
runs cited the required declaration at line 1981. A decorator anchor
would locate the test and miss that prompt requirement. On separate
content checks, run 06 attached the optional imperative-in-setup test
to the body variant's line 484. Its own declaration is at 499. Runs
03 and 08 describe the searched value as `str(exc)` plus notes without
the `BaseExceptionGroup` exception. The pinned source and a local check
confirm that `pytest.raises` searches the group's message plus its
notes. Run 08 also credits the unanchored `bar\nbaz` test with testing the
effect of `re.MULTILINE`. All six focused cases still passed after
removing that flag alone, followed by exact restoration. The
case-insensitive parameter does exercise `re.IGNORECASE`.

The source distinguishes navigation from claim evidence. The Sphinx
autofunction directive at reference line 124 locates the rendered API,
and the `raises.py:119–123` docstring supplies its behavior contract.
The guide's heading is at 119, with regex and notes at 141–143. The
newline-join itself is in `code.py:484–489`. For `xfail`, the docs
describe the general flag and the setup, call and reporting guards
determine the specific `run=False` interaction. A separate disposable
control confirmed three xfails by default. Under `--runxfail` it
produced one failed body, one passing body and one setup error.

The paired JSONL receive times are valid as delivery observations.
They do not supply command durations. On the same Mac, direct
`/bin/sleep` calls measured 319–385 ms and 1266–1284 ms for requested
300 and 1200 ms waits (three each). Exec JSONL start/completion receipt
gaps for the same requested waits were 200 and 1083 ms. Native
app-server completion provided `durationMs` values of 179 and 1095 ms,
with lifecycle spans of 180 and 1096 ms. Each surface undercounted the
requested waits in its single calibration turn. Many short event pairs
from the trial arrived almost together. Per-command and residual
durations for this trial are unmeasured. End-to-end time, counts and
answer evidence remain usable. The calibration gives a bounded reason
to require independently measured process times before attributing the
extra wall time to tools, inference or transport.

Claude reviewed the supplied anchors and anonymized rows via the Edge
web app. The review confirmed the core results, the unsupported
`MULTILINE` inference, and the distinction between exact declaration
requirements and general navigation. The follow-up checked the
synthetic `--runxfail` reproduction and the exception-group control.
Web-based review assessed the evidence here. Native host discovery,
tool invocation and hooks still need native sessions for their own
acceptance.

The next SDD check isolates just the guidance for exact native
directive selectors. Compare the current #41 Skill against a
guidance-only variant in fresh interleaved sessions on one host.
Pin the task revision, prompts, host model and CLI package. Keep
required evidence and unregistered ownership scoring visible.
Measure exact candidate first-attempt success, additional locator
calls, final correctness, process time and reported input. Use the
no-PWS runs above as historical context. Keep per-command duration
unmeasured until a separate calibration validates coverage of both
short and long processes. Reuse the same locator and its ambiguity
responses. The result currently supplies evidence for M3 and no new
need for M4's service.

#### Exact native declaration guidance

The follow-up isolates a few lines of Skill guidance in the package
from #41 preview `1d42d27aa2fe8a34c5afcb3bb79f52a7b8ce3259`. The public
main integration still produces tree
`0ada127b2e461852a4a872d5b955f1158fc03aaf`. The variant tells agents to
copy a distinctive native declaration or explicit label they have
already read. The reStructuredText example uses the directive kind
with the qualified name and gives an example unrelated to the
evaluation tasks. CPython's documentation uses separate declarations
and reference roles, plus unique explicit labels for section links.
That existing structure gives an agent a better candidate for the
same literal selector. [Python Developer's Guide](https://devguide.python.org/documentation/markup/)

Keep publication, locator semantics, owner resolution and project
writes outside this trial. The stock and guided package Skill digests
were `55c9e399e81739279c68b20bdd698149c2c8f5b6c53a99f151eb00236449751b`
and `acbc6de5b64d1825863d344d675a6c6b354cf8f7eeb8f73704c65f1c08a288ce`.
Windows packaging and fresh macOS trial inventories verified those
inputs. `SKILL.md` is the only changed Skill payload file.

Keep both tasks, the public pytest 8.4.2 revision and host model fixed.
Grade the core explanation, documentation resolution, required exact
declaration anchors and limits of focused tests before evaluating
selector retries. Count first-call success across the sessions that
call the locator and report how many sessions had the opportunity.
A correct ambiguity refusal remains a diagnostic, while rewriting an
already available exact anchor takes an additional call. Record that
work independently of end-to-end clock time and context size.

On a disposable Windows fixture, the stock locator found API
declarations at lines 124 and 264. Adding two source lines moved the
results to 126 and 266 and changed the source fingerprint. Renaming
the first declaration gave zero matches for the old selector. The new
selector and the other requested API both resolved. A duplicated
declaration produced two matches and preserved the other valid row.
The explicit failures returned exit 1. Restoring source bytes
recovered both original lines and the original digest.

The Windows variant completed the full unit suite with 653 tests
discovered, 10 skips and exit 0. The separate 19-test fixture suite,
fixture `check` and fixture `evaluate` passed. A focused invocation
reproduced both argument forms. A combined file-and-selector argument
returns exit 2. Two arguments after `--at` resolved the raises API at
line 124 with the same CLI.

All eight serial macOS Codex 0.154.0 sessions completed with the
same `gpt-5.6-sol` medium configuration and no PWS hint in the task
prompt. Every session read the Skill, used the locator and eventually
verified and cited the required API declaration. Each table row is
one session. The first API column counts a valid required declaration
row in the first locator result even if another row failed. The
ambiguity column counts rejected selectors. Gross input includes
cached tokens. The wall column covers the full process.

| Run | Task | Skill | Required API on first call | Locator exits | Ambiguity rows | Wall seconds | Shell calls | Gross input |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| 01 | xfail | Stock | No | 1, 0 | 2 | 113.096 | 17 | 291,036 |
| 02 | xfail | Guide | Yes | 1, 0 | 1 | 98.563 | 16 | 224,794 |
| 03 | raises | Guide | No | 2, 0 | 0 | 84.742 | 12 | 307,231 |
| 04 | raises | Stock | Yes | 0 | 0 | 78.941 | 13 | 276,286 |
| 05 | xfail | Guide | No | 2, 1, 0 | 1 | 111.644 | 13 | 257,869 |
| 06 | xfail | Stock | No | 2, 1, 0 | 1 | 104.363 | 12 | 285,594 |
| 07 | raises | Stock | Yes | 0 | 0 | 64.522 | 10 | 228,530 |
| 08 | raises | Guide | Yes | 0 | 0 | 68.136 | 10 | 219,507 |

Both arms verified the required API on the first call in two of four
sessions, with full eventual coverage in four of four each. Whole
first-batch success was two of four stock and one of four guided.
Stock made seven locator calls with three ambiguous rows. The guide
made eight calls with two ambiguous rows. Argument-shape failures
occurred in one stock session and two guided sessions. The xfail
median was 108.730 s stock and 105.104 s guided. The raises median was
71.732 s stock and 76.439 s guided. The repeated tasks supply mixed
results for total time.

All eight answers supplied the core behavior and the requested
navigation. All four raises answers give the focused test declaration
at 1981. Both guided raises answers and one stock answer credit that
unanchored test with demonstrating `re.MULTILINE` behavior. The
flag-removal control in the preceding experiment shows the claim
exceeds the test evidence. In the final text, three stock sessions and
two guided sessions explicitly acknowledged unregistered ownership.
The public pytest fixture has no PWS registration in either arm.

Claude independently reviewed the design and results in an Edge
incognito chat. The review confirmed the denominator for required
API verification, the shared argument-shape hazard and the separate
claim-evidence issue. Keep the guidance variant as experiment
evidence. It leaves API success level and adds a locator call in
this sample. #41 remains at its verified draft head.

The next work returns to the first-channel handoff in M1-B. Rechecked
#38 at `d3909a7396b639a1228b21ffd385b9ad43a929c1` and exact stacked
preview `dc885a19023f2e936c9800f3a914830f736b5afd`. Integrating that
head with current public main produces the same tree
`de3eb5e371d7ce4e5e37c788faa1ba230b2092d8`. The preview and push
checks are green and the release steps are skipped. The public
repository currently has no release or tag. Read-only registry
checks show user-scoped Claude PWS 0.2.39 on Windows, macOS and
Ubuntu, with scoped 0.2.40 beta trials also registered on Windows.
Formal source selection, approval of the channel writer and
native acceptance for the default entries remain open under M1-B
and M1-H.

#### First beta write readback

[Draft #42](https://github.com/sairaisaika/projectWikiSkill/pull/42)
adds an operator recovery procedure under the existing promotion
route. It depends on #38 and changes one Wiki document. A clean
integration with #41 also changes only that document relative to its
head. The branch still relies on the current planner and explicit
Git leases. Git documents a remote failure as an absent successful
report from the receiver. This is consistent with an uncertain
result after an interrupted connection. [Git push status](https://git-scm.com/docs/git-push#_output)

Downloaded #38 preview `dc885a1` and verified all 110 files against
its independently rebuilt output. The rehearsal used its pinned
catalog and archival receipts. On Ubuntu Git 2.53.0, separate
disposable bare repositories gave these observations.

| Case | Sender | Independent readback |
|---|---|---|
| The receiver committed beta and its success response was withheld. | Exit 128 | Exact approved beta, originally absent stable. A new full clone returned `unchanged`, verified the bundle and matched the payload. |
| The receiver refused the update before writing. | Exit 1 | Both refs remained absent. The planner returned `beta_ready`. One deliberate reattempt after the rejection was resolved produced the exact beta readback. |
| Another commit with the same catalog tree arrived first. | Exit 1 for the original expected-absence push | Different beta commit. The artifact identity returned `unchanged`. Stable planning refused the old approval commit and accepted the explicitly selected live beta in the isolated fixture. |

The third case separates the artifact check from the first approved
write. The original and competing commits have identical tree
`c27387f2543eca46993119fd48357d6a61d4dfa2`. The approved synthetic
catalog commit was `371f9b0c04557bff6c0cf120b98fb3ca87fcb6bb`. The
competing root was `b87dbd444730791318eb828bbf5f9988a6d10b13`.
The three main scratch cases had no stable or tag refs. In a
separate copy where stable was deliberately advanced, the planner
rejected the prior absent-stable pin. With the original refs intact,
it also rejected a separately damaged offline ZIP.
The first beta procedure treats a different observed commit as
outside the write approval. A later stable review can still choose
an exact matching retained beta through the existing planner.

Claude reviewed the evidence and wording in Edge. The review
identified the need for an explicit absent-ref lease and a fresh
review of the exact live state after a competing write. The final
wording keeps those conditions within first-write reconciliation.
The rehearsal models an interrupted acknowledgement on local Git.
Hosted transport, permissions, replication and published-channel
behavior retain their own acceptance.

#42 head `0ac41c7318efe85ad8f806b45052244c7fe0f91d` and hosted
preview `59c0d8256e2ca7e31a0e3cf53f17f39562c90639` give tree
`ce1180075b1a8d1b6ab5fa83ddd299161e908130` against current
canonical main. The independent build gives release receipt
`799f56c2ad760ebd75a3edc46184bbb391d15340afe759e06e2eb2d94f9d3d05`.
Its ZIP matches the reviewed #38 archive byte for byte. Because the
source and receipt changed, both preview packages keep distinct
approval identities even with identical runtime bytes. The #42 planner
returned `beta_ready` against an empty review repository and refused
the same-version proposal against the retained #38 beta fixture.
Both checks kept the refs intact.

Standalone replay used the exact #42 package on Windows Python
3.13.1, macOS 3.13.14 and Ubuntu 3.14.4. On each host the verified
package matched the archive, `find` resolved `public-api`, a
fixture source edit returned `stale_index`, and restoration returned
the original route with the Wiki files unchanged. The actual Claude
user-scope registries still show 0.2.39 on each machine. Package bytes,
registered versions, native loading and observed use are separate
evidence.

The release handoff is discoverable from the existing Wiki route.
A read-only query about a failed first beta push returned the
`packaging` owner and the promotion section. In one fresh
authenticated macOS Codex session with the packaged Skill,
a neutral operator question triggered four PWS calls. The agent
read the new runbook at line 217, required fresh approval for the
different commit and kept the exact ref decision separate from
`unchanged`. It cited the table start for the decision whose exact
row is 235. The scratch Git state and host configuration were
unchanged. This is one native invocation with a scratch Skill.

The exact PR preview and head push each passed six Windows/macOS/Ubuntu
Python matrix jobs and candidate packaging, with the release job skipped.
The 110 hosted preview files matched the independent exact build.
The published workflow artifact verified against both catalog pins.
The Windows release-focused suite discovered 31 tests with one skip;
the separate 19 fixture tests, Wiki check and 28-task route evaluation
also passed. [Exact PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47264140184)
[Head push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47264099873)

#### Three-stage evidence review

The timing trial showed how received event timestamps can miss part
of a tool run. The directive trial showed how one successful API row
can hide a failed batch or an unsupported assertion. The beta
rehearsal showed how a failed sender and two content-equivalent
commits can each conceal a different final state. Keep the conclusion
attached to the exact object, observed transition and authority
that proved it. Useful next improvements are an evidence receipt
that names those fields and reuse of existing read-only tools.
These results establish no need for an additional service.

For M1-B, the release-stack review still precedes any approved
integration. After integration, the actual main-push build and its
source and receipts replace the draft preview as the approval input.
The authenticated account currently reports push permission, with
no listed rulesets and immutable releases disabled. These reads
describe repository settings, while the release decision still
requires an approved channel writer. M1-H default-profile
delivery follows only once the formal channel exists. The M3 native
documentation work can stay on its reviewed stack independently of
this recovery document.

#### Main integration and installed source identity

Freeze canonical main `2fbe0d1239c7c02d731f335eb56773dd686894fd`
and inspect the reachable PR heads before choosing the first
public candidate. The #42 recovery snapshot includes the exact #5
release-gate head and the reviewed integration in #33. It also
includes #9 and #15 through that integration. The distribution
stack through #30 does have its own lineage, and its CLI returns
exit 2 for `context --help`. The integrated CLI exposes the
`context` command advertised in the bilingual README. The native
locator drafts #39 through #41 are outside the #42 ancestry.
An aggregate integration needs approval for the product changes
it includes. GitHub's separate stack workflow makes dependency
direction explicit. The observed PWS branches here were reviewed
by exact head and base relationships.
[GitHub stacked pull requests](https://docs.github.com/en/pull-requests/tutorials/stack-code-changes-in-pull-requests)

The reviewed recovery tree `ce1180075b1a8d1b6ab5fa83ddd299161e908130`
was reproduced locally with retained history and with one
synthetic integration commit. The retained-history case was
`29a0c34d9f963576e65871687700942a7c29d6fe`, while the one-commit
case was `dc3944ed774ded86562d8e3569a920e3d4c99efd`. Both generated
the same version 0.2.40 ZIP as preview `59c0d82`, with distinct
source commits, catalog receipts and release receipts. Replaying
the one-commit candidate with the existing publication API fixture
confirmed that the formal publisher returns `bootstrap_required`
with an empty release inventory. The main push guard refused the
same content without a confirmed merged PR. The beta planner
separately returned `beta_ready` with empty heads and refused reuse
of the preview version with a different source in retained beta.
The canonical main build becomes the source of pins after review
and integration.

The initial author-count check flagged two new non-noreply
identities. Both belonged to reserved fixture domains. The
scope scan covered 210 tracked paths in the latest candidate tree
and the selected path, session and key patterns. It found no
matching raw session paths, local profile paths or key blocks.
Four matched absolute path strings were lexical path and formatter
test fixtures. The changed files did not repeat an external
author address from the examined ancestry. These are scoped
findings about the candidate tree and the examined author
identities. A separate scan of the 374 blobs newly reachable from
the proposed branch matched none of its local capture, workstation
path, key header and credential-literal patterns. Preserve
reviewed history and attribution unless the
chosen integration approach has another reason to consolidate it.
The documentation follow-up used the verified account's GitHub
noreply author and committer address.
[GitHub commit email guidance](https://docs.github.com/en/account-and-profile/concepts/email-addresses)

In a disposable Ubuntu Claude Code 2.1.332 profile, first install
preview A through a native Git marketplace. Before the source
changed, the selected cache passed `pws-sync --check` for A and for
the byte-identical simulated main B. The checker showed the
`source_commit` from whichever candidate receipt it was given.
After marketplace and plugin update, the marketplace moved to B
and the installation record's `gitCommitSha` still named A. The
package path and version were unchanged. Explicit uninstall and
reinstall from the verified scratch catalog aligned
`gitCommitSha` with B. That selected package's CLI returned both
`public-api` and `project-views`, rejected edited fixture source as
stale, and recovered the original Wiki routing after restoration.
The protected default configuration hashes were unchanged. A fresh
model session follows the installed-source check as a separate
behavior observation. [Claude Code settings](https://code.claude.com/docs/en/settings)

Claude independently reviewed the distinction between candidate
receipt, installed origin and Wiki behavior. The resulting
documentation update is on the existing #42 draft. Its head
`6678564eef9ee5b7ac22f2d0a3d82efe013fe6be` and exact preview
`8c0c1e4a76781e8d46ca0adc0596bbbe63383922` produce tree
`bd6fd9475f2a274971000b4065e3bbf1392e780e` against current main.
The rebuilt ZIP is unchanged and the preview receipt is
`162e605ee0e34fbc501eb4edb336efa377caae839dcaaa61d6f279b66df51616`.
Windows, macOS and Ubuntu verified that preview in isolated
package checks, each resolving the fixture Wiki route, refusing
drift and recovering after restoration. The live default Claude
registries on those hosts report 0.2.39.

The exact preview's authenticated scratch macOS Codex session
received a neutral operator question. It made three PWS calls,
read the verification section, and correctly distinguished the
candidate receipt and bytes from the installed commit and a future
loaded session. An alternate direct route query returned the
version-status owner. That route points to the status page.
The agent then used the existing runbook
for the decision. The workspace and Codex default configuration
were unchanged.

The physical macOS Python 3.13.14 checkout of the exact preview
passed the 646-unit suite with two skips, the 19 fixture tests,
and the root Wiki check. The exact local routing evaluation passed
all 28 cases, including four expected unknowns.

M1-B needs approval of the integration's full scope, verified
actual main source and CI artifact, and the designated writer
before beta is created. After the approved write, the native
consumer selects the retained catalog and can record installation
origin and Wiki behavior. The formal GitHub release bootstrap is
a separate decision.

Both #42 workflows passed their six platform/Python jobs and
candidate packaging. The release jobs skipped. All 110 files in
the downloaded exact preview matched the independent build,
and both catalog receipt checks passed. Canonical main still
points to the reviewed baseline, and the public repository has
no channel refs, tag or release.
[Exact PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47266770465)
[Head push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47266764710)

#### Installed-source navigation from version status

The current status owner now has one direct link to the existing
"Verify the selected package" section. The section still owns the
procedure. This follows the documented practice of putting a relevant
link where the reader needs it.
[GitHub Docs style guide](https://docs.github.com/en/contributing/style-guide-and-content-model/style-guide#links)

The change is in draft #42 at
`32f4158da81e11a337ecbf4216e48e557f0d03ea`. The hosted merge preview
`d89aea154826f592bbd9c9f70f9ad67865463677` uses the stack base
`d3909a7396b639a1228b21ffd385b9ad43a929c1`. Its tree
`b13f2d48222b83dd2128594be690bda400d83afc` matches the independently
computed merge tree against main `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
The package ZIP digest is unchanged. The preview-specific release
receipt digest is
`0a463aac4a485565b886f3a90cd17eff90686cd1f21789ed1f30d4158fb19560`.

Three version requests in English and Chinese still resolve to the
version-status owner. The beta push task still reaches packaging and
the known ambiguous wording still returns ambiguity. The Wiki check
found 12 routes and a current snapshot. In a temporary fixture the
target still resolved after the heading moved. Renaming it raised a
missing-anchor error, and restoration cleared the error. The exact
preview passed 19 fixture tests and all 28 routing cases, including all
four expected unknowns.

| Native macOS Codex task | Before | After | Observed navigation |
| --- | --- | --- | --- |
| Natural catalog mismatch | 94.3 s, 19 shell calls | 82.2 s, 11 shell calls | Both went directly to the runbook |
| Natural same-version update | 50.8 s, 9 shell calls | 59.4 s, 13 shell calls | Both went directly to the runbook |
| Guided from the status owner | 62.9 s, 11 shell calls | 51.6 s, 10 shell calls | The new link appeared in the status-page read before the runbook read |

Each row is one before/after pair of isolated read-only sessions with
the same installed test Skill payload and the same task within the pair.
All six sessions used PWS. The guided pair reached the authoritative
section and correctly distinguished matching files, recorded source
and a fresh-session check. The baseline answer attributed discovery
to the status page even though its trace showed a separate lookup.
The guided gross input increased from 182,892 to 189,439. These traces
support the navigation decision. Estimating speed or context savings
requires more observations.

Both natural catalog-mismatch answers identified the old installed
source, but advised using the CLI list to confirm the new registry
commit. A separate isolated Claude Code check observed `installPath`
in CLI list JSON and `gitCommitSha` in the installation record.
The independently reviewed next candidate is to make that distinction
explicit beside the first CLI command in the authoritative runbook,
then replay the same task and check the evidence the agent cites.
Claude reviewed the sanitized data through Edge and accepted the
narrow navigation result. The trial used a pre-mounted Skill in a
scratch checkout. Release-origin loading remains a separate native test.

Windows, macOS and Ubuntu user-level Claude registries each report
0.2.39. Their existing profiles were preserved. Candidate 0.2.40 also
remains separate from publication. The M1-B write still requires scope
approval, a CI artifact from the actual main commit and the authorized
writer.

The exact preview and head push CI both passed on Windows, macOS and
Ubuntu with Python 3.10 and 3.13, followed by candidate packaging. The
release jobs skipped. All 110 files in the exact preview artifact
matched the independent build and both channel receipts verified.
Canonical main and the empty public channel and release state were
rechecked.
[PR preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47269152100)
[Head push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47269146392)

#### Identify the active Claude Code installation record

The verification opening identifies the Claude Code CLI list as evidence
for the selected path. The commit comes from one matching installation
record, which uses the effective configuration directory and requires
the plugin ID, active scope, and project when applicable. A missing or
nonunique record leaves the Git commit unverified. This puts the meaning
of each result beside the action that produces it.
[Google developer documentation procedure guidance](https://developers.google.com/style/procedures)
[Claude Code configuration directory](https://code.claude.com/docs/en/env-vars)

Three user-level registry reads report ProjectWikiSkill 0.2.39.
The paths and commit values themselves are excluded from this evidence.

| Working host | Claude Code CLI | CLI list reports an install path | CLI list reports a commit | Installation record reports a commit |
| --- | --- | --- | --- | --- |
| Windows | 2.1.280 | yes | none observed | none observed |
| macOS | 2.1.276 | yes | none observed | present |
| Ubuntu | 2.1.332 | yes | none observed | present |

These are observations of the selected user-scope rows. Profiles and
installation origins differ. They establish no platform or version
rule and provide no evidence of what a new session would load.
The runbook's 2.1.332 example refers to the earlier isolated Git install.

Four fresh read-only macOS Codex sessions found the verification runbook
with the same packaged Skill. The three-task treatment exactly matched preview
`60eeab2652b5dfbba226f126667072fa16297bee`. The subsequent
review adjusted the field wording to avoid a version guarantee.
Both the independent reviewer and the final preview
`3279ed6164529debe99418f63f40de698ccdabd1` confirmed the revised handling.
The repeat of the multi-scope task read the revised paragraph and
reported the installed Git origin as unverified.

| Task | Earlier wording | Final wording |
| --- | --- | --- |
| Byte equality with B and installed record A | A remained the recorded origin in the controlled replay, although earlier sessions had attributed the Git SHA to list output | A remained recorded. The response cited the matching record, proposed checking its commit again, and kept fresh-session proof separate |
| Missing commit | Left the commit unverified | Left the commit unverified and cited the active-scope matching rule |
| Conflicting user and project records with unknown active scope | Left installed origin unverified | Left installed origin unverified and cited the exact project and scope requirements for resolving either record |

The final revision made the correct evidence explicit. This small
sample establishes preservation of these decisions. The timing and
model outcomes are insufficient to infer a general accuracy or cost
improvement. Claude independently reviewed the evidence in Edge and
challenged the missing-record, multi-scope and configuration cases.

The exact checkout passed 19 fixture tests and all 28 routing cases,
including four expected unknowns. The prior owner answers and an
ambiguous beta-readback phrasing stayed the same. With the exact CLI,
a disposable source line move returned `stale_index`, a broken bound
source reference returned `invalid_wiki`, and restoration recovered
the same recovery route. Editing a disposable packaged Skill returned
`invalid_target`, and restoring it recovered `same`. Supplying the old
and new verified candidate receipts against the same package produced
different candidate `source_commit` values with identical `same` and
unverified session-loading results. This is a direct comparison of
what the evidence can support.

The draft head is `933aec127a8493d1c0c22fb86306611585428180`. Its hosted merge preview
uses #38 as the base. The hosted preview tree
`e897d19a78938b189b164912a7c57054468f44dc` equals the independently computed
merge tree against main `2fbe0d1239c7c02d731f335eb56773dd686894fd`. The ZIP
digest is unchanged. The new preview receipt is
`98444ecc902421808bcd42bc139755b535bd9814e31d8e9f56165d494712e220`.

Both hosted workflows passed the six OS/Python checks and candidate
packaging. The release jobs skipped. All 110 downloaded preview files
matched the independent build, and the beta and stable receipts verified.
[PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47272103848)
[Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47272095788)

#### Three-stage review of source claims

The integration test distinguished equal trees from equal source
receipts. The status link trial distinguished finding a page from
observably following a specific link. The installation exercise
distinguished candidate identity, a scoped host record and a loaded
session. Across all three, a neighboring success could be mistaken
for the intended result. The stage closeout now records the subject,
scope, authority and missing proof beside each observed result.

The exact #42 head contains the live #5, #9, #15, #33 and #38 heads.
They remain outside canonical main. #5's direct PR merge state is
dirty, while its exact changes are already represented in the
reviewed integration stack. #39 through #41 are a separate branch
from the same #38 head. Their six touched paths do not overlap the
two #42 paths. Git computed the clean combined tree
`cafc1249077fa0b5f7c4da1e210d2fb0ad050a13`. The combined
scratch checkout exposed `locate`, `context`, and `pws-sync --check`,
passed 37 terminal CLI tests with one skip and had a current Wiki index.
The [M3 integration acceptance](milestones-m1-m4.md#m3-mixed-context-host-trial) still requires
the actual source and runtime checks for that stack.

For M1-B, approval must refer to the explicit stack scope, the actual
main-push build and its verified receipts, and the channel writer.
M1-H continues after an authorized formal channel selection, with
native inspection of the selected scope and a fresh Wiki session on
each working host. The independent native documentation stack can
retain its own review scope and source-mutation acceptance.

#### Keep printed anchors out of current Wiki routes

A code example displayed the recovery alias with the same source text as
the genuine HTML anchor. In the public recovery fixture, replacing only
the alias with either a top-level fenced example or a single-line code
span left the old build green and returned the recovery owner with a
nonexistent destination. A CommonMark renderer confirmed the target was
missing in both examples. This stage treats a versioned Wiki link as an
authored destination with a separately observable rendered result.
[CommonMark fenced code blocks](https://spec.commonmark.org/0.31.2/#fenced-code-blocks)
[CommonMark code spans](https://spec.commonmark.org/0.31.2/#code-spans)
[Read the Docs previews](https://about.readthedocs.com/docs-as-code/)

[#43](https://github.com/sairaisaika/projectWikiSkill/pull/43) keeps the
existing scanner and route declarations. The scanner excludes recognized
top-level fence content and same-line code spans when collecting HTML IDs.
A fence closes only on a matching marker with no trailing text. A
backtick line with a backtick in its info suffix cannot open a fence.
Claude's review identified the latter preservation case, which now has
end-to-end coverage. Ordinary headings, genuine inline and multiline
HTML anchors and the fixture's six declared diagrams remain supported.

| Fixture state | Before | After |
| --- | --- | --- |
| Genuine alias | Build ready, route `recovery` | Build ready, route `recovery` |
| Alias printed in a fence or a code span | False success with a broken link | Build and find fail, find reports `invalid_wiki` |
| Genuine alias after an invalid fence opener | Build ready, route `recovery` | Build ready, route `recovery` |
| Genuine alias restored | Build ready, route `recovery` | Build ready, route `recovery` |

The same archive produced the table on Windows, macOS and Ubuntu. In a
separate probe, `audit` named the missing fragment and a failed rebuild
left both index files byte-identical. The three working Claude Code user
registries report 0.2.39. The replay used isolated source copies. The
two observed unprompted macOS Codex sessions manually found the broken
declared alias and provided valid fallback links. Neither executed PWS.
In the separately guided pair, both sessions recovered from the system
Python 3.9 diagnostic by using an available Python 3.11. The old
`query` returned the wrong fragment with exit 0. The new query returned
exit 1 with an exact anchor warning. The new audit was unready, and the
agent reported both diagnostics. Both answers included valid fallback
destinations and the correct rule boundary. The prompted replay tests
the evidence handoff. Natural adoption on this task remains unobserved.

The candidate head is `e860706e5abbb37e2e22ff3d1a3f88d795d7742e`.
Hosted merge preview `7c4f1ca4dab1ab84212748d1c64609f193a73707` matches
the merge tree against current main. The Wiki and diagram suites passed
30 and 20 tests respectively with one Wiki platform skip. The 19
fixture tests and all 28 routing cases passed.

Current #42 and #41 were also combined with #43 in a separate worktree.
Only `route-index.json` and `route-index.md` conflicted. Regenerating
them from the merged source produced
`eda9f0320b507440433b6b96521f6aea8f21e06d` and a ready Wiki. The
combined Wiki, terminal CLI, section review and diagram suites ran
124 tests, with 120 passing and four existing skips. This supplements
the standalone main-preview CI.

The prior combined package and the new combined package both verified
their beta and stable catalog receipts. Changing the shared helper
changed the ZIP to
`c600b195e33916df707f851c7751fd0383ed00b6c132d422948b5d0e96a72422`.
Any later release integration that selects this fix needs its own main
artifact and receipts. The hosted draft, local composition and working
host defaults each retain their own acceptance boundary.

The preview and head-push workflows passed all 12 checks together.
The six preview runner logs independently show the exact preview SHA.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47274197226)
[Head-push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47274192290)

Claude accepted the bounded fix after the false-opener control passed.
For the next M3 comparison, the repeated supported-interpreter
preflight and the manual path in the unprompted trial are distinct
discovery observations. The current result supports better route
diagnostics and confirms the need to score whether the agent actually
uses them before interpreting behavior or time differences.

#### Verify the installed Python before a helper call

The earlier macOS replay read the Skill and then ran a compound shell
command that printed Python 3.9.6 and invoked the helper with that
same interpreter. The version probe exited successfully. The helper
rejected the interpreter and the agent recovered with an installed
3.11. The old instructions required Python 3.10+ while their command
examples spelled out `python3`.

[#44](https://github.com/sairaisaika/projectWikiSkill/pull/44) uses
`PYTHON` for the already verified installed command and asks the
reader to inspect an unknown interpreter's version before a helper
invocation. Claude identified the need for a separate probe because
its exit status has no version threshold. The two existing exit-2
guards direct the reader to an installed interpreter. The Skill gives
the project's own docs as the fallback when the helper is unavailable.
The maintained workflow references and native route remain useful
after interpreter selection.
[Command placeholders](https://developers.google.com/style/placeholders)
[Read the Docs build runtime configuration](https://docs.readthedocs.com/platform/stable/config-file/v2.html)
[uv Python version selection](https://docs.astral.sh/uv/concepts/python-versions/)

| Working host | Runtime evidence from the isolated candidate |
| --- | --- |
| Windows | Verified Python 3.13.1 through the installed launcher. The Wiki returned `recovery`, including when the Skill path contained spaces. |
| macOS | Apple Python 3.9.6 reached the existing version guards. Wiki and workflow both returned 2 with the installed-runtime message. Both accepted installed Python 3.11.15, and the Wiki returned `recovery`. |
| Ubuntu | Verified Python 3.14.4. The workflow help command ran and the Wiki returned `recovery`. |

All three user-scope Claude Code registries still report 0.2.39.
The evidence above exercises scratch source and existing host
interpreters. It leaves the formal install/update decision with M1-H.

The Mac source-mutation control returned `recovery`, then
`stale_index` after a line move, then `recovery` after restoring the
exact bytes with the same supported interpreter.

| Paired macOS Codex task | #41 first helper and outcome | Final #44 first helper and outcome |
| --- | --- | --- |
| Prompted, registered recovery fixture | Installed Python 3.14, correct rule and focused test | Verified Python 3.13.14, same rule and test |
| Unprompted, native pytest 8.4.2 | Installed Python 3.13, useful native entry and correct test declaration | Verified Python 3.13.14, useful native entry and the same correct declaration |

The published pytest tag resolved to
`bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae`.
Both final sessions read the selected executable's version before
invoking a helper. Neither the old nor final arm made a helper call
under Python 3.9. The native context exit 2 was
`helper_manifest_missing`, followed by the correctly resolved
focused declaration at line 1981. Partial locator batches left
ambiguous or missing selectors explicit. The agents did not execute
product code or tests. The final Skill entry and both changed helpers
matched the preview package files. The project and user config were preserved.

The historical failure justifies aligning the sample commands with the
runtime instructions. This replay shows a valid first invocation and
correct evidence on both sides. It cannot establish a reduction in
failed attempts or new adoption. In the paired registered task the
elapsed times were 47.7 and 41.3 seconds with nine shell calls in each.
In the native task they were 67.8 and 86.4 seconds with eleven and
eighteen calls. The costs of selective reading and partial location
checks remain separately measurable.

The candidate head is `8694d019b016273a4455258938513185d5ed2175`. Hosted
merge preview `679858947deb3b3890b77c9eedea0ab960c81858` uses #41 as
its base. Its tree `51fd82762e730306f7d00af6fa560905d510550f`
matches the independently computed merge against main
`2fbe0d1239c7c02d731f335eb56773dd686894fd`. The candidate's ZIP is
`3b39d4e52bd9143deb20c9d7d9b729ab5e61573d8c7e81de21690e5522e9d478`
and its preview receipt is
`aded4272b1b2e4c5d55ae9439e2235e70cdf480bdda2374f8f1b5802d834a08e`.

The #42, #41 and #43 rehearsal also accepted the new delta after
regenerating the two derived indexes. Authored files merged cleanly.
The local combined tree `6c18222c94081068934dad2d2e8e126f539a008d`
was ready and passed 75 relevant tests with two platform skips.
Formal release selection still requires a new exact main artifact and
a native acceptance record from each approved target profile.

Claude reviewed the exact first-call results. The standalone probe
addresses the prior shell sequencing failure. The paired study supports
preservation of the observed navigation and citation behavior on
macOS. Keep unsupported-interpreter errors, absent manifests and exact
source location warnings separate in M3. M1-H still needs the formally
selected package and a fresh host session on each machine.

The exact preview workflow and head push each passed their six
platform/Python jobs and packaging. Both release jobs skipped.
The 110 downloaded preview files matched the independent exact build.
Beta and stable catalog receipt verification passed.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47275897526)
[Head push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47275891870)

#### Tie shareable source links to a verified commit

The earlier locator returned a current path, declaration line and
normalized source digest. A reviewer could still put the current
line into a permanent link for a commit with different contents.
[#45](https://github.com/sairaisaika/projectWikiSkill/pull/45)
adds opt-in links to that same locator. The caller selects a full
commit and a repository URL. The read-only check verifies that a
regular Git blob at the selected path and commit matches the
normalized text used to resolve the current line. A failed link
keeps any valid live location and gives its own diagnosis.
[GitHub permanent file links](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files)
[Git tree entries](https://git-scm.com/docs/git-ls-tree)

The same deterministic Git fixture on Windows, macOS and Ubuntu
produced both the original commit `01bcac7a30c191c4eff28473e73c39cc9a04daf7`
and the moved commit `342251c8316632d16524098f324937b10c7fb3af`.

| Selected file state | Current declaration | Result for the requested commit |
| --- | --- | --- |
| Original matched file | Line 3 | Verified link to line 3 |
| Body differs on the same line | Line 3 | Link withheld, same live declaration |
| Two lines inserted in the uncommitted file | Line 5 | Old commit link withheld, sibling still verified |
| Move committed and its new revision selected | Line 5 | Verified link to line 5 |
| Symbol renamed | No exact match | Explicit unresolved selector, sibling still verified |
| Original normalized content restored | Line 3 | Original link verified with CRLF and BOM |

Pinned link syntax also passed for a nested path with brackets,
spaces, reserved URL characters and Unicode. A committed symlink
blob fails the regular-file check. Short or unavailable commits
and an incomplete option pair fail explicitly. Ordinary locator
calls retain their existing results and their no-Git path. The
tool verifies local evidence. Remote repository availability
remains a separate check.

The paired macOS checkout pinned public pytest at
`bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae`.
The old agent made a correct permalink by verifying the Git blob
separately. The updated agent used the verified-locator output
and cited the exact declaration at line 1981. Both answers cited
the correct test. An independent read from GitHub returned the same
file blob as the local public fixture.
[Public test declaration](https://github.com/pytest-dev/pytest/blob/bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae/testing/code/test_excinfo.py#L1981)

With two lines added in a disposable worktree, the unprompted
agent manually reported live line 1983 and historical line 1981.
A separate prompted replay invoked the opt-in locator, reported
its mismatch with the old commit, and preserved live line 1983.
It verified historical line 1981 independently from Git. The exact
candidate used the matching permalink in the clean case. This
supports the handoff capability in those tasks. Both clean arms
were correct and the control alone cannot establish a gain in
adoption, time or citation accuracy. Six legacy locator outputs
and exit statuses matched byte-for-byte.

Hosted preview `e6c105d5a1241a6b01ac73398f135d0111d603de` matches the
independently computed merge against main `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
Draft head is `9bd9d8d3ab3e2d4e9ec646999577c4d560a81889`. The
preview package digest is
`85255e36001a6c32daaffb732ecb71afee4d74028a293983c5064abf90dd1b98`
and its release receipt is
`758a37556ddc6eacb1e936774513d8764e3788b9120b5274cdeaaad2721d279f`.

The local #42/#43/#44 plus #45 composition merged all authored
files and needed regeneration of the two generated route indexes.
Its resulting tree `d9504180b0910352bc8deaa02aeda997a17bfb3b` passed
93 focused tests with three platform skips, including locator,
section review, diagram lifecycle and runtime guard suites.
The independently built combined package identifies
`62323c82dee21a3cdf75fed9e9080aaf5b81a651` and both catalog receipts verify.
Its ZIP is `c1444047bdf0066541fb602a8c6a77fc9747825311d427ef0c9788ad43577c97`,
which differs from the standalone #45 preview package.
The working host registrations on Windows, macOS and Ubuntu all
still show user-scoped Claude Code PWS 0.2.39.

Both hosted workflows passed six platform/Python jobs and packaging.
The release jobs skipped. All 110 downloaded preview files matched
the independent build, and the beta and stable catalog receipts verified.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47277818877)
[Head push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47277812534)

Claude independently confirmed the scoped locator behavior and the
exact-link regression. The clearest negative keeps the requested
path, declaration text and line stable while changing the body,
so the location remains correct and the selected-commit proof fails.

#### Three-stage review of navigation evidence

The anchor phase found a Wiki page whose apparent fragment only
existed in a code example. The Python phase found a successful
version command whose output identified an unsupported interpreter.
The permalink phase found that a current declaration remains a
valid location after movement but cannot reuse an older commit's
line link. The shared change to stage guidance is to include a
control in which a neighboring check still passes while the
required claim fails. A partial result should preserve the sibling
evidence and give the reader the observed reason for refusal.

The integration evidence supports keeping the independent
anchor fix and the native citation stack visible for their
respective review scopes. Once the selected scope lands, M1-B
still calls for the artifact built from actual main and an
authorized channel writer. M1-H still calls for the active
installation and a fresh Wiki task on every host. The results
supply concrete M3 evidence and leave the existing M4 service
threshold in place.

#### Verify the composed release through native consumption

The [combined draft #46](https://github.com/sairaisaika/projectWikiSkill/pull/46)
integrates #45, #42 and #43 with their dependencies. It leaves the
standalone drafts available for independent review. The base is
`2fbe0d1239c7c02d731f335eb56773dd686894fd`, the authored tip is
`5d1fbc533f6ee3c5b11d0111e38dbae7883a5517`, and the hosted PR merge
preview is `efe87ba6df7d6137ba08e5763eca7a1d8919bf9e`. The preview and independent merge produce
tree `d9504180b0910352bc8deaa02aeda997a17bfb3b`. Regenerating both route indexes from the preview
reproduced the committed bytes.

| Gate | Observed evidence |
| --- | --- |
| Hosted CI | Six merge-preview platform/Python checks plus packaging succeeded, as did the six head checks plus packaging. Both release jobs skipped. |
| Verified distribution | All 110 files in the hosted preview artifact matched the independent build. Both channel receipt pins verified; the bundle is version 0.2.40 with receipt `13bd0dc113f80410fa7e29c4aedfc984bb3000c5157393b266787767fd926912`. |
| Local channel rehearsal | A fresh bare repository accepted a leased first beta write and verified its readback. Stable required an approved beta commit before its own leased write and readback. The formal guard accepted 0.2.9 to 0.2.10 and refused the reverse. |
| Isolated Claude Code CLI | Windows, macOS and Ubuntu installed pinned A 0.2.39, retained A after a catalog refresh, explicitly upgraded to B 0.2.40, and restored A through the native command with the prior pinned catalog. Version, catalog Git origin and installed payload matched each selected receipt. Windows also matched raw hashes for all 32 files in returned A. |
| Authenticated Ubuntu session | B selected its exact installed plugin and Skill, invoked the packaged helper and opened the governing Wiki. It reported the two owners and identified a focused test. Returned A selected its installed plugin and Skill and opened the same Wiki with both owners, using direct inspection in that run. |

The upgraded packaged CLI preserved both owners, refused source drift,
withheld the stale immutable link while keeping the live location
and valid sibling, and recovered the original output after byte
restoration. On Windows, CRLF-only conversion preserved the complete
route, a source edit after conversion returned `stale_index`, and
an owner anchor inside tilde or unclosed backtick fences returned
`invalid_wiki`. Temporary profiles preserved the fixture and
existing host settings. This capsule covers a disposable stable
feed and explicit host updates. It gives one authenticated fresh
session per version on Ubuntu and no estimate of the general
rate of discovery.

[Merge-preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47279413434)
[Authored head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47279406694)

The versioning model keeps the installed snapshot and updateable
catalog distinct. Read the Docs offers an analogous distinction
between published versions and moving default routes. Claude's
native marketplace likewise distinguishes refreshing a market from
updating an installed plugin.
[Read the Docs version model](https://docs.readthedocs.com/platform/stable/versions.html)
[Claude Code plugin updates](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)

Claude reviewed the public source excerpts and acceptance evidence
in Edge after GitHub fetches were rate-limited. Its conditions were
exact merge CI and a job-level default-off write gate. Those checks
passed. The source policy already validates UTF-8 and accepts only
three numeric version components. The remaining verifier question
is the treatment of existing interpreted bytecode caches during
installed-payload checks. Revisit that in a focused SDD slice with
a non-executing cache-inventory test and a compatibility case for
ordinary existing installations. Python's `-B` controls writes,
so it cannot establish the verifier's read boundary.
[CPython bytecode options](https://docs.python.org/3/using/cmdline.html#cmdoption-B)

M1-B still requires approved release scope, exact actual-main
artifact and channel write authorization. M1-H still requires
host-by-host default-profile verification after selection of a
formal channel. The results advance M3 source navigation. The
existing M4 threshold for a service still applies.

#### Verify the installed standalone cache boundary

**Specification.** A standalone `same` result requires the pinned source
inventory and a target free of unverified Python bytecode in the observed
Skill directory. The native package path already reports unexpected files
and keeps its stricter inventory unchanged. The failure reports a reason
and a count without local paths. The check does not import target files,
remove caches, or modify any project or default profile.

The previous compatibility test accepted a dummy file in `__pycache__`.
Empty interpreter-cache directories and regular test cache metadata must
continue to work, including with old schema-2 release receipts and CRLF
text. Python cache files under either ignored directory need an explicit
refusal. Ordinary unexpected files, tampered content, aliased paths and
unreadable entries keep their established outcomes. A fresh verified copy
can be used normally with Python bytecode generation disabled, and an
existing copy can recover its verified state after the operator separately
cleans the cache or restores the snapshot. The checker itself stays read-only.

TechDocs' recommended external builder leaves the serving component to
consume an already-built documentation artifact. PWS applies the same
separation between the retained distribution, the selected installed copy,
and actual runtime evidence, preserving the file-only boundary of the
offline verifier.
[TechDocs configuration](https://backstage.io/docs/features/techdocs/configuration/)
[CPython bytecode options](https://docs.python.org/3/using/cmdline.html#cmdoption-B)

**Observed results.** [Draft #47](https://github.com/sairaisaika/projectWikiSkill/pull/47)
keeps #46 as its review base. Exact preview
`eeffe6e8729d09e3439c23a912965631868f6e75` has the same tree
`bd6434e774094e3e8820d547dc2f26302a926d5c` as the independent
combination with both #46 and current main. Its package archive is
byte-identical to #46's and its distinct preview receipt verifies the
new source. The regression reproduced the prior false `same` result
and now reports `python_bytecode_present` with exit 2 and the count.
Changed source still receives `different`. The regression confirms
that bytecode files retain their bytes and modified timestamps.

In a disposable standalone A → B → A cycle, the previously retained
0.2.39 receipt verified, 0.2.40 located both Wiki owners, source drift
was refused, and restoring fixture bytes restored the result. The
actual packaged `prepare` workflow returned both owners in both arms
of a separate comparison. The ordinary invocation generated two
cache files and was flagged. A fresh copy used with `python -B`
generated none and remained verifiable. The fixture repository
stayed clean. Claude checked the full changed function through Edge
and found no additional blocker besides exact artifact CI. All six
preview jobs and packaging then passed on the preview SHA. The
hosted artifact matched all 110 independent file hashes and both
catalog receipts. This
observation confirms filesystem comparison and excludes a guarantee
about cache directories outside the selected target or future host loads.

Both CI runs are green. There were 14 successful checks and two skipped
release jobs.
[Merge-preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47281365820)
[Authored head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47281360092)

The next package-changing slice can test a no-write default for the
packaged `prepare` and saved-view entry points. The ordinary invocation
above demonstrates the recheck cost. Cover both commands in a fresh
copy and an existing copy, keep using `python -B` for older packages,
and rerun archive and native consumer acceptance for any new payload.
M1-B still requires an approved actual-main source and channel write.
M1-H still requires host-by-host default-profile checks. Current
user-scope Claude installations on Windows,
macOS and Ubuntu still register 0.2.39. No public channel or release
is available in the new repository.

#### Preserve byte-for-byte installed source during ordinary Wiki reads

**Specification.** Direct invocations of the packaged `workflow.py`
and `wiki.py` that read the Wiki or save a requested context artifact
should leave the selected Skill's file inventory clean without requiring
a Python flag. Cover `prepare`, saved `show`, and `terms`, which
actually import packaged helpers. Preserve the existing CLI arguments
and outputs, both owner pages, and the deliberate external output of
`prepare`. The CLI process can suppress its own bytecode writes. Keep
library imports, explicit native child commands, existing files and
prior receipt semantics independent of this behavior. An earlier copy
can still be used with `-B` and its own receipt. Existing unverified
bytecode remains visible to the offline checker.

MkDocs keeps authored Markdown and generated site files in separate
locations. The analogous PWS test should observe the selected install,
the requested capture file, and the project tree separately. Keep the
operator recovery steps beside the install verification procedure and
keep the cached-file policy in the existing verifier documentation.
[MkDocs source and output configuration](https://www.mkdocs.org/user-guide/configuration/#site_dir)
[CPython bytecode write policy](https://docs.python.org/3/library/sys.html#sys.dont_write_bytecode)

**Observed results.** [Draft #48](https://github.com/sairaisaika/projectWikiSkill/pull/48)
stacks on #47. The independently computed merge against that base and
against current main agrees with preview `47daddd71b719e48c3fefeec7de9a2db8b96807a` at
tree `2518ee6b693a58a3d2b6652a0872cc0586aecab6`. Its distinct unpublished
0.2.40 archive is `4c9e29a88908677f73f82a370577e97639fb2838ff2f16de15029ad1ae32c10a`,
with release receipt
`44ba3c8bc2b86edfb8220c0846ee28b47cd50fd44b3f787c38591c76a0fa0b99`.

| Acceptance step | Observed evidence |
| --- | --- |
| Red and green | In separate copied Skills the old CLI produced two caches in `prepare`, two in saved `show`, and one in `terms`. The new direct commands produced the same required content with zero cache files. Fifteen term and 87 saved-reading tests passed locally, with one platform skip in the reading suite. |
| Native Claude Code | Windows, macOS, and Ubuntu each installed A 0.2.39, kept A when refreshing only the catalog, upgraded natively to B 0.2.40, and returned to A. Each B ran ordinary prepare/show/terms, got both Wiki owners, reverified its installed package, refused input drift, and restored the original output after restoring the fixture. macOS ran the helper with the installed Python 3.13 after the noninteractive shell selected unsupported Python 3.9. |
| Fresh authenticated Claude sessions | New B and returned A each selected the exact installed Skill and invoked the packaged helper in Ubuntu, opened the governing Wiki, and named both owners. |
| Native Codex on Windows | Fresh App Server Skill discovery resolved the verified A, B, and restored A; the exact installed B remained verifiable after ordinary prepare/show/terms. No model turn was needed for this receipt and selection check. |
| Standalone and prior cache | Windows exercised the retained A receipt with `-B`, direct B, and returned A. A separate timestamp-only stale-cache control preserved source bytes and gave the same saved page. The earlier build rewrote the cache, B kept it, and B's verifier still refused that target. |
| Disposable release promotion | The exact B passed first-beta and stable write/readback in a local bare repository. Stable required an approved beta commit, and the earlier draft with the same version and different archive was refused after B entered retained history. |

Claude reviewed the exact entry-point change and the comparison in
Edge. The age-based control verifies write behavior while leaving the
existing-cache read question outside the file comparison. The CLI
default applies only to the interpreter running the script. The
rehearsal records fixture and profile preservation through digests
and keeps the public evidence to the synthetic case.

The hosted merge preview passed all six platform/Python jobs plus
packaging. Both generated route indexes reproduced byte-for-byte,
all 110 hosted files matched the independent build, and both pinned
catalogs verified the exact preview source.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47283062036)
The authored-head workflow also passed. Both release jobs skipped.
[Authored-head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47283056683)

#### Three-stage review of installation and ordinary use

| Stage | Hidden failure exposed | Acceptance change |
| --- | --- | --- |
| #46 package composition | Matching source trees alone cannot identify the hosted receipt or the package that a host really selects. | Record exact preview source, independently verify artifact files and installed origin, and test a real Wiki task after selection. |
| #47 installed comparison | A standalone install could return `same` while it contained unverified bytecode hidden by cache-directory exclusions. | Add a read-only inventory diagnostic with count, preserving genuine source drift precedence and older receipt compatibility. |
| #48 routine consumption | Running a normal supported command could make a verified installation immediately fail the next check. | Use default prepare/show/terms in the verified candidate, recheck the installed bytes afterward, and include a control with inherited cache state. |

Use this sequence for future release changes. Build and pin the
selected snapshot, observe the package used by the real entry point,
perform a representative Wiki task, reverify the installed closure,
exercise current-input refusal, then restore the prior verified
selection. Keep those observations and the separately authorized
channel write as distinct milestones on the existing roadmap.
M1-B and M1-S need an approved artifact from actual main, pinned real
channel writes, and real-feed readback. M1-H needs per-host approval and
fresh working-profile verification. The isolated rehearsals do not
open the M4 service gate. The public PR stack is #46 → #47 → #48.

#### Verify automatic delivery of the selected package candidate

**Specification.** Replay the native Claude Code automatic-refresh
control against the exact current composed candidate. Use two independent
disposable Git feeds and caches on the same Ubuntu host. Start with
pinned A 0.2.39 and offer the exact #48 B 0.2.40 before each arm's first
message. The auto-update setting is the experiment variable. Observe
the advertised ref, registered checkout, selected package and any
host notification independently. Hold the opt-out session beyond the
documented window. Verify the selected B payload before and after
ordinary installed CLI use and observe an authenticated fresh Wiki task.
Keep the selected path and user-profile evidence separate from claims
about the already-running session. Compare the same synthetic task,
route and source outcomes using retained fixtures. Keep the public
refs and the user's default profiles as read-only inputs.

Read the Docs preserves source identifiers for version records while
the default route can move. This is a useful analogue for retaining an
exact provenance receipt across a changing marketplace. Claude's
documented trigger is an interactive first message, and third-party
catalogs require opting in.
[Read the Docs version identifiers](https://docs.readthedocs.com/platform/stable/api/v2.html#version-detail)
[Claude Code automatic update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

**Documentation checkpoint.** [Draft #49](https://github.com/sairaisaika/projectWikiSkill/pull/49)
adds a first-screen update link to both README languages. GitHub's
rendered pages and the existing Wiki checker resolve both paths. The
controlled instructions distinguish Claude's opt-in, Codex's explicit
refresh and a release notice for standalone consumers. Claude reviewed
the exact excerpt and the design. The current English loading reference
explicitly describes the first-message trigger. The added idle control
measures whether any update occurs during a comparable window without
sending a first message.

The exact #49 merge preview `94cb4fc408d66cf96975c5134540ee5d355a64c0`
matched the independent merge tree against #48 and current main.
All 14 platform and packaging checks passed across the two
workflows. Both release jobs skipped. All 110 hosted files matched the
independent build and the two catalog pins verified. #49's archive is
byte-identical to #48's. Its receipt identifies the new documentation
source separately.
[Merge-preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47285100989)
[Authored-head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47285095293)

The reviewed tree includes the exact #9, #15, #24 and #36 commits.
Review their scope through the existing integration stack before
considering separate merges. The two open Wiki issues still have
corresponding draft implementations. The preflight found no added
paths or contents matching the scoped local-profile, raw-log or
credential patterns. GitHub reports a read-only default workflow
token and main without branch protection. These are current observed
settings. The release job's separate write gate remained disabled.

In the initial two-arm run, both first replies were observed. The
connection became intermittent and both arms ultimately retained A
with B still offered by their independent feeds. The enabled arm did
not demonstrate an automatic switch. The separate enabled arm without
a first message kept A for 626 seconds while B was offered. Its A
receipts verified after exit. Temporary fixtures, recorded trust and
guarded profile files were preserved.

The diagnostic paired replay completed successfully. The same
Claude Code executable and scoped installer settings reported the
intended opt-in values, and a direct Git lookup independently resolved
the pinned B receipt from both test feeds.

| Control | Exact observed state |
| --- | --- |
| Opt-in, first message submitted | Registered catalog and installed package first showed B at 360 seconds from submission. Both receipts and the installed Git origin verified after exit. |
| Opt-out, first message submitted | Catalog and installed package retained A through 626 seconds after the reply. Both receipts and installed origin verified. |
| Opt-in, no message submitted | Catalog and installed package retained A through 626 seconds after the feed offered B. Both receipts and installed origin verified. |

Ordinary installed `prepare`, `show` and `terms` on automatically
selected B preserved both owner pages and still left the installed
payload verifiable. The neutral authenticated fresh Wiki task selected
the exact packaged Skill and helper, opened the governing page,
reported both owners and found a focused test. Claude confirmed the
scoped opt-in acceptance after reviewing the complete controls. The terminal banner
and loaded state of the original session remain unverified. This
supports #49's setup instructions alongside the documented native
timing. It does not establish a latency bound or real-feed adoption.

Main and public channel state were rechecked. The eligible public
draft chain is #46 → #47 → #48 → #49. Existing implementations
already appear in the assembled tree, including the related Wiki
issue drafts. The next formal gate remains approval of the selected
merge scope, then the exact actual-main artifact and first-channel
write. User-scope Claude registrations on Windows, macOS and Ubuntu
still read 0.2.39. Continue using explicit Codex refresh and the
standalone receipt path in their measured scopes.

#### Verify the loaded Skill in the same terminal session

**Specification.** Start one disposable Ubuntu Claude Code session at
pinned A and establish the actual Skill and helper used for a two-owner
Wiki task. Use the native marketplace commands from a second process
with the same isolated plugin cache to install verified B while the
original session stays open. Disable passive refresh for this experiment
so the disk transition has a known boundary. Reissue the same task
before reload and after the session's own `/reload-plugins`. Correlate
turns to one session and verify the recorded Skill source and helper
path independently of registry version, prompt wording or status text.
Report any pre-reload failure or required force flag accurately. The
earlier automatic-refresh trial remains separate evidence.

Docusaurus resolves a link to the actively browsed documentation version
before falling back to preferences or the latest offered version. The
analogous acceptance check is the Wiki task's actual code path in the
open session, separately from the version recorded on disk.
[Docusaurus active version](https://docusaurus.io/docs/versioning/#navbar-items)
[Claude Code plugin loading layers](https://code.claude.com/docs/en/plugins/loading)

**Observed results.** The same-session evidence was added to
[draft #49](https://github.com/sairaisaika/projectWikiSkill/pull/49)
without changing the source or package. The tested B package is the
#48 preview, whose ZIP bytes match the #49 preview. The test used
Claude Code 2.1.332 on Ubuntu, a temporary Git-backed marketplace,
its scoped cache, and the trusted public fixture.

The initial unguided task read the correct Wiki. Its compound shell
command exceeded the scoped read-only permission, so it established
no helper selection. A guided trial then verified A's helper at
startup and again after a native update put B on disk. The same
session used B after ordinary reload. The middle task in this trial
produced no fresh versioned expansion, so its helper call alone
left reuse of conversational context open.

Claude identified the distinction. The second trial first started
with A and held a neutral turn without invoking the Skill. A second
process then used native commands to upgrade the same cache to
receipt-verified B. Independent checking matched one host session ID
to all three turns.

| State in the second trial | Observed evidence |
| --- | --- |
| Neutral reply before disk update | A in the startup Skill diagnostic. The neutral turn had no Skill invocation or helper. |
| B on disk before reload | The first-ever Skill call in that session injected A's exact base. A's helper opened the governing Wiki and returned both owners. |
| B on disk after reload | Native reload acknowledged without force. The same session expanded B and ran B's helper. Both owners and the complete-owner marker were present. |

After exit the installed B receipt and catalog Git origin matched.
The temporary fixture and the guarded user profile files were
preserved. Claude confirmed that the first-invocation control resolves
the stale-context explanation within this setup. The earlier automatic
update trial observed disk update and fresh-session use. This trial
observed same-session reload after a controlled native disk update.
Automatic notification delivery and a combined notification-to-reload
sequence remain unverified.

The release stack retains the same exact #49 head and its green checks.
The next milestone is approval of the selected merge scope and an
exact artifact from actual main. Formal channel writes and working
profile adoption still require their existing approvals.

#### Verify one continuous automatic-update and reload path

**Specification.** In one already-open disposable Ubuntu terminal
session, start at retained A, offer the exact current B from the
temporary Git feed, then send a neutral first message. Keep the same
terminal open until Claude's native opt-in flow changes both the
registered catalog and installed package. Look for the terminal
update notice before any reload command. Request the first Skill
invocation while the disk and original session can still differ.
Then use ordinary `/reload-plugins` and correlate the post-reload
Skill source, helper, Wiki page and both owners to the same session.
Keep the receipt, observed terminal notice and actual use independently
verifiable. Retain the separately tested opt-out result and protected
default profiles.

Read the Docs distinguishes a build-status event carrying a source
commit from a published version. For PWS, an update message, a
verified installed copy and a usable tool in the original session
are separate observations. PWS continues to use the host's native
reload and the existing release notice.
[Read the Docs build-event payloads](https://docs.readthedocs.com/platform/stable/guides/build/webhooks.html)
[Claude Code automatic update and reload](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

**Observed result.** With opt-in enabled and hooks disabled, Claude Code
2.1.332 on Ubuntu first showed the new catalog and disk package at
200 seconds after the neutral message. The first Skill invocation in
the still-open session used A's injected Skill location and actual
helper. The pre-command checkpoint did not observe a banner. The
terminal first captured `Plugin updated` for `project-wiki` and the
host's `/reload-plugins` suggestion after the tester submitted that
command, before the reload acknowledgment. The first display time
relative to submission is unresolved. Claude accepted the ordinary
reload command. The next lookup used the exact B location and helper
in the same session.
Both lookups opened the governing Wiki and included both owners.
After normal exit, strict B receipt verification passed and the
protected fixture and profile files matched their initial state.

An earlier attempt first saw B on disk at 147 seconds. The harness
stopped at the strict check because the active host had created an
`.in_use` marker. Verification passed after that session closed.
The completed run recorded only that specific guard as deferred
and required the strict check after normal exit. These timings are
observations from this host and test feed.

A second completed run first observed B on disk at 448 seconds.
After the first guided A lookup, the terminal observation kept
reading for another 51 seconds, including an idle period and a
neutral follow-up. It captured no matching update notice before the
ordinary reload. The same session then ran B's exact Skill and
helper and returned both owners. The B receipt passed after exit.
Claude independently reviewed the result. The bilingual guide now
also directs users who confirm the installed new version to reload
or start a fresh session. The installable archive bytes match between
the two documentation previews. Each preview has its own source receipt.

The bilingual documentation head is
`93f7cc4304a97849fa0553c124f64caaa3f3dee4`. The hosted merge preview
`f35e60d4d614ab1cdadebc81697f85dbfbbbde49` has the same tree as an
independent merge against current main. All six preview CI jobs
checked that commit and passed. The 110 hosted artifact files matched
the local build. The receipt for this preview is
`4df2d4dbf17a54f58df22c9f3d711e54b7b7ad4e0d30467ba5cb4a9c735125d4`.
[PR #49](https://github.com/sairaisaika/projectWikiSkill/pull/49) ·
[Hosted preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47292944501)

#### Rehearse the first formal release readback

**Specification.** Freeze the currently reviewed draft scope and
current main in a detached local merge simulation. Verify that the
simulation's package matches review while its release receipt names
the simulated post-merge commit. Feed the exact artifact into the
existing in-memory GitHub adapter. Check that an empty formal
baseline and a pre-release-only inventory both return
`bootstrap_required` with zero writes. Model the separately approved
manual bootstrap with a lightweight tag, unpublished draft and the
two reviewed assets. Read the bytes and metadata back before accepting
the release and verify that the automatic publisher performs no
repeat write for that exact baseline. Include rejection of a wrong
preview receipt and an incomplete draft.

The real first beta catalog write and eventual stable promotion still
follow the retained-history planner. The first formal GitHub release
creates the publisher's separate baseline. The tag ref must identify
the target commit even when GitHub's `target_commitish` field names
something else. An approved live execution would use the actual
main push artifact and its receipt. Keep the publication gate
default-off until a separate decision.
[GitHub release metadata](https://docs.github.com/en/rest/releases/releases#create-a-release)
[GitHub release asset digests](https://docs.github.com/en/rest/releases/assets#get-a-release-asset)

**Local result.** The #49 assembled tree also merged against current
main with no file drift. The detached simulated merge produced the
same ZIP and a new source receipt. The existing fake transport
returned `bootstrap_required` for both empty and pre-release-only
histories, including when passed the simulate-only publish flags.
Separate simulated manual creation and readback then verified the
tag, draft and both asset bytes. The real preview receipt was refused
as a wrong source or pin, and a missing asset was refused. With the
complete simulated formal baseline present, the same publisher
returned `already_released` without an additional write. The same
detached source commit also passed an isolated bare repository's
beta write, stable approval refusal and stable promotion with
readback of both retained histories. A synthetic successor showed
zero writes with the gate disabled or the prior receipt pin wrong.
With the exact prior pin, it completed the simulated publish and a
repeat returned `already_released` with zero additional writes.
The live read-only repository queries found immutable releases disabled
and returned empty branch rules and rulesets visible to the current
token, including inherited rulesets. Recheck applicable tag rules at
first publication. The rehearsal wrote no remote refs, repository
settings, or GitHub release objects.

Claude independently reviewed the scoped evidence in its web chat.
It accepted the same-session transition after checking the corrected
notice timing and identified live tag rules and draft asset digests
as readbacks for the first approved publication.

#### Review the last three acceptance steps

The README links made the native update paths discoverable. The
explicit reload trial established how to measure the version already
loaded in the original session. The continuous trial showed why disk,
terminal notice and active helper need their own observations. Retain
those checks, the active cache marker diagnostic, and the exact source
receipt in future host runs. Release rehearsal adds the requirement
to verify the actual post-merge archive receipt and live draft asset
digests before accepting the first formal baseline. Catalog promotion
and live release are still separate decisions. The immediate pending
milestone is approval of the reviewed merge scope, followed by green
CI for the actual main commit and a new receipt from that run.

#### Keep saved project context readable through upgrade and rollback

**Specification.** Using the retained 0.2.39 and current 0.2.40
package bytes, prepare a synthetic file context with two Wiki owners.
Each version must show the other version's saved capture while the
declared inputs match. Edit only the tracked source file to test the
same-commit drift case. Each reader must label the saved context
historical, keep both owners, and make snapshot-only output visibly
distinct. In the changed tree, create a new B capture and confirm
that the returning A reader can show it as current for its own
declared inputs. Restore the file and verify both receipts and that
both original captures have their original bytes. The CLI checks
leave the fixture and installed payloads unmodified. The source edit
and restoration are controlled by the test. An altered copy of each
capture with its original evidence hash must be refused even in
snapshot-only mode.

Chrome's extension lifecycle distinguishes an available update from
the extension being loaded. Use the same distinction in the PWS
hand-off: sample the terminal before the reload command and check the
actual version that serves a Wiki task independently. The saved
context state is checked separately against repository inputs.
[Chrome extension runtime lifecycle](https://developer.chrome.com/docs/extensions/reference/api/runtime#event-onUpdateAvailable)

The MkDocs versioning tool mike exposes version identifiers and
movable aliases separately in its documentation version selector.
For PWS, keep the saved capture tied to the input evidence it was
prepared from. A channel alias or newer reader should leave that
association intact while the reader checks current inputs again.
[mike documentation version metadata](https://github.com/jimporter/mike#for-theme-authors)

**Result.** The same standalone archive pair used in the native
rehearsal passed on Windows Python 3.13.1, macOS Python 3.13.14 and
Ubuntu Python 3.14.4. In each run, `prepare --files src/editor.py`
captured both owners and `show --view summary` and `show --view page`
gave the same freshness classification. `show --snapshot-only`
identified saved evidence without a live check. Both release receipts
and installed Skill payloads verified before and after. A deliberate
same-HEAD edit marked both old captures historical. A read B's new
capture as current while that edit was present. Restoring the source
made the original captures current and the edited-state capture
historical, with both original capture files byte-identical.
Both cross-version readers also rejected a capture with changed saved
page content and the original evidence hash, including snapshot-only
reads.
These runs explicitly allowed only the synthetic native router.
The acceptance scope is standalone CLI interoperability for this
schema, source edit and fixture.

**Working configurations.** Read-only inventory found a Claude
user-scope registration at 0.2.39 on each machine. Windows had a
packaged layout with its version manifest and no recorded Git source.
macOS and Ubuntu had a repository-style layout and a recorded source
different from both compared commits. Normalized Git blob comparisons
of the registered Skill found 10/25, 12/25 and 14/25 matches with the
current public main Skill, respectively. Additional direct copies
were present on macOS and Ubuntu. The Windows registration uses a
directory marketplace. Both Unix catalog checkouts matched their
registered source and point at the public GitHub repository with an
implicit ref. The source and catalog evidence is read-only, with
actual default-session selection still pending.

The native list command returned the registered version and path
on all three hosts. In Windows it reported the user installation
enabled in a neutral directory and disabled in the project. A local
project setting disables the same plugin ID even though the user's
default enables it. Preserve that preference during an upgrade and
verify effective enablement from the intended working directory.

Claude independently reviewed the test and requested a marker control
for per-host activation. In the existing isolated qualification path,
give the competing legacy or direct Skill a distinguishable identity.
Confirm the user-facing invocation, any duplicate discovery, and the
executed helper before and after selection. Carry the same check into
the authorized per-machine migration. A version label or a registry
row can remain unchanged while the actual Skill source differs.

#### Verify which Skill runs when old and new entries coexist

**Specification.** Pin the retained 0.2.39 Skill and the reviewed
0.2.40 plugin archive in a disposable project and a separate plugin
cache. On a host with working tool execution, compare the short Skill
name with the package's qualified name from fresh sessions. Use the
same tracked source path and ask for both current Wiki owners. Score
the Skill expansion directory, the executed helper path and the Wiki
read separately. Exercise a selected source edit and a fresh lookup.
Keep the explicit plugin enablement settings and package bytes under
observation. Use a guard with the named package disabled to distinguish
the user's installed version from the enabled command in that project.
Restore that temporary override and confirm activation returns. Rebuild
the generated indexes in B after moving a source line and confirm both
A and B can read the new location and retain the same owners. Observe
ordinary unprompted selection separately from guided invocation.

GitHub Wiki exposes the page's revision and historical page view.
For PWS, preserve an exact version or source reference alongside the
friendly name when similar entries coexist. Claude Code distinguishes
a bare Skill command name from plugin-qualified commands, so an
installation record and an actual invocation are different evidence.
[GitHub Wiki page history](https://docs.github.com/en/communities/documenting-your-project-with-wikis/viewing-a-wikis-history-of-changes)
· [Claude Code Skill name resolution](https://code.claude.com/docs/en/skills#resolve-skills-that-share-a-name)

**Observed result.** Ubuntu Claude Code 2.1.332 discovered both
entries in fresh sessions with standalone A and marketplace B present.

| Isolated catalog and guided selector | Runtime Skill and helper | Wiki answer |
| --- | --- | --- |
| Directory or Git catalog, `project-wiki` | A from the project's standalone Skill directory | Both pages read and both owner IDs reported |
| Directory catalog, `project-wiki:project-wiki` | B from the catalog directory | Both pages read and both owner IDs reported |
| Git catalog, `project-wiki:project-wiki` | B from the registered cache | Both pages read and both owner IDs reported |
| B disabled in session settings | Bare command discoverable, qualified command unavailable | Guided request stopped without invoking a helper |

The initial directory run loaded B in place but could not execute it
because the test allowed only the registered cache helper. After
verifying the catalog's B payload against its receipt, the test allowed
that exact helper path and repeated the guided task successfully. In
two unguided tasks the model selected the qualified name in the
directory trial and the bare name in the Git trial. Both answers named
both owners after reading the pages. Neither unguided attempt executed
a measured helper. These individual results establish that a correct
answer alone does not identify which copy the session used.

Both verified helpers refused the stale route after a same-commit edit
to the selected source. After restoring the source bytes they returned
both owners. The suite verified the standalone receipt, registered
package receipt, and actual runtime contents after exit. The fixture
and guarded default Claude settings and registries matched their
starting state. The test used current authentication with a separate
plugin cache and disposable project settings. Working profile migration
and other native versions still have separate acceptance.

**Native CLI controls on all three machines.** A loopback Messages
API replay with a dummy credential issued fixed `Skill` and `Bash`
calls to the installed CLI on each host. Windows 2.1.280, macOS 2.1.276
and Ubuntu 2.1.332 each expanded A by the short name and B by the
qualified name. The actual helpers ran and returned both owners.
An isolated project-local override of the user-enabled marketplace
removed the qualified entry and preserved the standalone short entry
on all three. Calling the missing qualified entry returned a named
Skill error. Restoring the temporary override restored B's qualified
entry and helper execution on all three. Both helpers refused
same-commit source drift and
restored the original owner list after the source was restored.
The exact receipt and working-profile guard checks passed on each
host. Model-driven adoption was observed in the Ubuntu sessions
above. The loopback replay tested host mechanics without a live
model or a change to those machines' working profiles.

**Project change and index rebuild.** On all three hosts, both helpers
refused the stale route after moving the synthetic service declaration
from line 4 to line 5. B rebuilt the two generated indexes. A and B
both read those indexes, identified line 5, kept both owners and kept
the `failure-not-empty` rule visible. The focused behavior contract
still passed. The only differences were the selected source and the
two generated indexes. Restoring those three files restored the
original exact fixture and both helpers reported line 4 again.

The independent Claude review confirmed the README's install command
and asked for the same explicit selector in the bilingual upgrade
guide. The guide now tells users to try the qualified command in a
fresh session and compare the reported base directory to the verified
package or in-place catalog. It preserves both entry points and user
enablement choices. The review confirmed the scope of the three-platform
native CLI controls separately from the Ubuntu model-driven evidence.
The draft head is `743373b38255305356f94f6aa432f9799cfe3324`.
The exact hosted merge preview is `767e1cac4380a94b27a59abeb0fb961479c90058`.
Its tree matches the independent merge against current main, and the
ZIP remains byte-identical to the package used above. The source receipt
for this preview is `0b26be3c78a7b3358d145bdecc3f6f6d68f50b1db8428c6e7c1e84c474a41411`.
The six platform checks and packaging passed on the exact preview and
on the authored head. All 110 hosted preview files matched the local
build. The release jobs skipped.
[PR #49](https://github.com/sairaisaika/projectWikiSkill/pull/49) ·
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47295280124)

The downstream host milestone now requires checking effective
enablement in the intended working directory and comparing the
user-facing qualified call to the expected Skill source. Keep any
standalone or disabled entry that the user has elected to retain.
The next release milestone still depends on an approved merge scope
and an actual main artifact, followed by the separately approved
channel decisions and working-profile adoption.

#### Keep a rule pending when a weakened test hides a regression

**Specification.** Use the reviewed 0.2.40 package and public pytest
8.4.2 at `bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae`. In a detached
checkout, add an explicit pilot route for `pytest.raises(match=...)`.
Bind the note-matching rule to `stringify_exception`, the existing
focused upstream test file, and a small authored Wiki section that
links the upstream guide. Give the source a second declared owner for
exception rendering. Record the reviewed baseline with the existing
`review` command. The upstream native documentation stays intact.

Check four independent combinations under the same baseline receipt.
Keep upstream source and upstream tests intact, break note matching
with original tests, weaken only the focused test's regex assertion,
and combine both changes. Confirm the actual pytest exit result and
PWS outcomes independently. A rebuild should make navigation current
when the sources move or change. `find` and `check --reviews` must
still report the affected rule pending if the bound source or test
changed. The context first screen must retain both owners without
presenting the pending rule as current. After restoring the original
source and test bytes, verify the focused tests and old exact receipt
again. Use disposable local commit IDs for the opt-in receipt and
the public upstream SHA for shared links.

Rustdoc runs example assertions and has explicit compile-only and
compile-failure modes. pytest's doctest support likewise distinguishes
collected examples and their assertions. For PWS, show the actual
focused test result beside the recorded evidence revision. An explicit
review of the bound evidence remains part of the rule lifecycle.
[Rustdoc documentation tests](https://doc.rust-lang.org/rustdoc/documentation-tests.html) ·
[pytest documentation tests](https://docs.pytest.org/en/stable/how-to/doctest.html)

**Result.** Windows ran the real pytest test process from the disposable
source tree and used the package built from #49 preview `767e1cac`.
The source and test were pinned at pytest 8.4.2 before the overlay was
authored. The test bootstrap reused only the generated 8.4.2 version
module and checked the imported pytest and stringifier paths. The
local baseline receipt was `6ae08f7779b528340159ba1384d6d619b86a3465`.

| Scratch case | Focused pytest result | PWS rule after index rebuild |
| --- | --- | --- |
| Exact original source and assertion | 6 pass | `reviewed` |
| Stringifier omits notes, upstream assertion present | 5 fail, 1 passes | `needs_review`, selected implementation changed |
| Original stringifier, focused assertion omits the match requirement | 6 pass | `needs_review`, bound test changed |
| Broken stringifier and weaker assertion | 6 pass | `needs_review`, both evidence changes listed |
| Exact source and assertion restored | 6 pass | Original `reviewed` receipt applies again |

For pending cases, plain `check` passed after rebuild, `check --reviews`
failed, and `find` retained an open navigation gate. The file-context
first screen displayed both owners, marked the rule as pending, and
omitted it from current rules. Requesting the old revision as a new
review failed and preserved the receipt. The standalone source CLI at
#9 exact merge preview `746a35e455cf021daba97844826c7e47c1b92d8f`
independently reproduced the combined case. It reported a stale
navigation gate before rebuild and an open gate with a pending rule
afterward. The upstream docs, the seed checkout, and the package
receipt all verified after restoration.

Claude independently read two equally green test summaries. It held
the changed rule for review and accepted only continued applicability
of the original receipt for the unchanged case. The suggested recovery
check was executed: restoring the assertion alone exposed five failures
while the test fingerprint returned to its recorded value and the
implementation remained changed. Restoring the source then returned all
six passes and matching evidence for the old receipt. This pilot covers
one documented pytest contract, with the integration context hosted in
#49 and the review gate reproduced directly on #9. The synthetic review
does not convey upstream approval or coverage beyond the focused cases.
[Public stringifier](https://github.com/pytest-dev/pytest/blob/bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae/src/_pytest/_code/code.py#L465) ·
[Focused upstream test](https://github.com/pytest-dev/pytest/blob/bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae/testing/code/test_excinfo.py#L1981) ·
[Rule review PR](https://github.com/sairaisaika/projectWikiSkill/pull/9)

#### Review the last three lifecycle checks

| Stages completed | Passing signal that can hide a problem | Keep with the acceptance record |
| --- | --- | --- |
| Saved capture across upgrade and rollback | The old capture renders while its inputs have changed | Saved capture identity and an explicit live freshness result after a selected change |
| Native marketplace and standalone coexistence | A correct answer comes from the old standalone Skill | Effective scope, selected Skill path and successful helper call, with an exact package receipt |
| Opt-in rule review on upstream pytest | Tests pass while the assertion that exposed a regression has been removed | Actual test node and outcomes with original assertion, review diagnostics and unchanged reviewed revision |

Use one counterexample in the acceptance record whenever the closest
passing signal could also appear in a failing state. Keep the claim,
the evidence used to verify it, and the recovery outcome together.
M2 now has a real upstream assertion-change control. M3 can carry that
pending state already supported by its file-context view. A review UI
can consume those results and the exact source revision. Formal
publication and default-profile activation retain their separate gates.

#### Distinguish diagram declarations after a source move

**Specification.** Rehearse a source rename against the current
integration candidate. Use a diagram declared through an explicit
anchor on the same heading, a child heading within its scope, and a
separate undeclared section. A declaration through either name for
the same heading must have the same review behavior. A diagram
within a declared ancestor may still give a separate literal review
lead if the child is not directly declared. The result should say
that it lies inside the parent's scope and keep truly outside-scope
diagrams distinguishable. Keep exact path leads, unmatched paths,
legacy readiness, sorting, and bounds intact. Ownership remains a
separate query from diagram matching.

MkDocs resolves internal links to a page and its anchor separately.
Use one physical heading when an explicit alias and generated anchor
refer to the same section. Keep the declared parent and the reviewable
child visible at their respective scopes.
[MkDocs link and anchor validation](https://www.mkdocs.org/user-guide/configuration/#validation)

**Reproduction and fix.** The exact #49 package counted the same
three blocks with either declaration spelling. With a standalone
HTML anchor before the heading, it also emitted a second literal
candidate at the heading's generated slug and removed the retired
path from the unmatched list. The synthetic regression failed with
both the alias and child-scope cases. #50 uses the heading line from
the existing scan for both scope checks. The child lead still appears
and identifies its declared parent. A separate out-of-scope literal
lead remains visible. Directly declared diagrams still follow their
existing `source_ids` bindings.

Claude flagged repeated anchors after reviewing the first correction.
A repeated `Notes` heading generated `notes-1`, which also appeared
as an explicit heading slug in a separate section. Both blocks could
match the same candidate path. The regression failed before the fix.
The final audit flags mixed declaration scope and leaves literal
leads visible when a duplicate declaration cannot resolve uniquely.
The diagram presence check refuses the ambiguous anchor. LF, CRLF,
and an inline HTML anchor outside the supported heading-alias form
each have controls. Local tests passed 29 diagram cases with two
Windows capability skips, 15 report cases, 11 capture-return cases,
and the Wiki and 28-task routing checks. The exact preview's targeted
suite also passed all 31 on Ubuntu, including the raw-byte filename
and symlink cases. macOS passed 30, including the symlink case, with
the Linux-specific raw-byte filename test skipped.

**Move and detached report.** With the exact #50 package, a real Git
move on Windows, macOS and Ubuntu preserved the old and new paths in
return capture. The fresh HTML and summary identified both Wiki owners
of the destination and marked the retired path unregistered. The
diagram audit restored the retired path to its unmatched list and
identified the child and outside-scope leads independently. The
path with a literal-only lead stayed unregistered. The old HTML kept its bytes,
and a fresh export of its saved capture showed the historical revision.
HTML content and the report projection were checked directly. Browser
opening of the local file was blocked by the browser's URL policy.
Claude reviewed the key lines of the final change, the collision
control, and the reported fixture and package evidence. It found no
blocking issue in that scope.

The isolated package is 0.2.40 from #50 preview
`30bfd79a64d9b59df04dc86cf00b2648f39b6319` and receipt
`3e420746583d479ca8ac9d6cdd5b64f7c292e46850efeda38dc54feec1e97a2a`.
The preview tree equals the independently composed tree on current main.
All six platform checks and packaging passed on both the hosted
preview and the authored head. The 110 hosted preview
artifact files matched the independent build. The physical Mac ran the
complete check commands at authored head `9fa480d`, passing 659
repository tests and all 19 fixture tests, with two repository skips.
Both Wiki checks and 28 routing cases passed, and the ZIP matched.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47299789189) ·
[Head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47299741796)

The earlier #49 receipt for the same numeric version was refused on
all three hosts. This changes the candidate bytes for the release
sequence. The approval handoff should pin the selected stack and
actual main artifact. In a local bare-repository rehearsal, the #50
beta planner accepted an empty catalog, refused replacing a retained
#49 beta of the same version, and preserved its ref. Stable promotion
returned ready only after the exact #50 beta commit was supplied as
approved. The planners wrote no refs. The existing CLI and offline report suffice
for this decision, so the local service milestone still depends on
separate demand evidence. [Draft #50](https://github.com/sairaisaika/projectWikiSkill/pull/50)

#### Close diagram review against the actual task return

**Specification.** An opted-in finish must require a disposition for
each suggestion from the existing diagram audit. Keep decisions in the
existing task review JSON. The comparison includes the task and checkout,
base and final revision, complete changed paths and their contents,
captured Wiki/runtime inputs, diagram manifest bytes and candidate list.
Identical suggestions after another edit still require review. Both
return commands expose `--review-diagrams`. A supplied diagram
section also turns on validation in finish. Legacy finish without
either keeps its current behavior. Neither step
runs the native router, renderer or other project code.

Start with the existing root `docs/wiki` audit for manifests v1 and v2.
Refuse incomplete scans, unavailable routes, missing after-capture
paths and diffs involving separate peer checkouts. Use the common
candidate list before UI pagination, under existing scan, path and
review transport limits. A pending or missing decision blocks. A
reviewed-unchanged disposition needs a reason. An updated disposition
also needs a real diff to the named page. That check gives structural
evidence, and the reviewer still supplies the changed relationship or
reason. Literal and no-declaration leads keep their original meaning.

GitLab re-evaluates approvals when the diff changes. For a local task
return, also account for dirty file contents because a SHA can remain
the same across distinct edits. Keep the review alongside established
page and capability decisions.
[GitLab merge request approval settings](https://docs.gitlab.com/user/project/merge_requests/approvals/settings/)

**Acceptance.** Reproduce ordinary finish accepting the existing
page and capability decisions while the diagram audit still reports
pending. Run the same scenario through opt-in pending, positive
review, same-HEAD source and Wiki edits, a revised review, and legacy
finish. Include a zero-candidate control, more than one page of
suggestions, and an incomplete scan. Rehearse a real source move
and verify both old and new names still reach return reconciliation.

**Reproduction and correction.** The old CLI accepted ordinary page and
capability decisions while the two diagram leads still needed review.
The six new regressions cover declared and literal leads, zero versus
incomplete capture, 53 suggestions across the previous display bounds,
a malformed source binding, a real Git move, row removal or substitution,
a changed Wiki page, and another source edit at the same Git HEAD.
Claude found that omitting the finish flag could still close a supplied
pending checklist. The regression reproduced exit 0 at the first #51
commit. The corrected finish checks the existing section whenever present.
Its explicit flag also requires a section if one was omitted. Legacy
reviews without the flag or section still take the existing route.
Claude used the public diff and key excerpts for the first pass. A
second focused review of the corrected guard approved that excerpt.
The Windows exact package also refused a null section, a null review
document and an explicit flag with a missing section.

**Cross-host lifecycle.** Build 0.2.40 from GitHub's exact preview
`ca19f4d48f29485f1f195ca73be04723e19d5ac4`. Its tree equals
current main plus the stacked candidates. Verify package bytes against
receipt `7df9ee5bbd023e7fb53a4119e6dfd3727ddb517b3a7b15b0d2e111be328717d1`.
Windows 3.13.1, macOS 3.13.14 and Ubuntu 3.14.4 independently ran the
packaged CLI through a real Git move, return capture and detached report.
The new path kept two Wiki owners. Both source names and four figure
leads remained visible. The historical report kept its original bytes.
Pending decisions blocked with and without the flag. Filled decisions
passed. A later file edit at the same HEAD invalidated those decisions,
and restoring the files made the original review applicable again.
Only the synthetic native router ran at capture. The review commands
performed their file checks without a native run. The user-scope Claude
registry and installed manifest still reported 0.2.39 on each host.
[Draft #51](https://github.com/sairaisaika/projectWikiSkill/pull/51)

**Next milestone check.** Kubernetes review combines the change's source
diff, anchor checks and the preview of what readers see. For the
remaining approval handoff, keep the candidate SHA, diff, observed
Wiki outputs and package receipt together for the same composed tree.
The offline report and actual task-return checks supported that decision.
A rendered diagram and a real user's completed task still need their own
observations. Preserve the requirement to pin the chosen integration
candidate and to replay native adoption through the approved channels.
Cloud publishing and default profiles remain subject to separate
authorization. [Kubernetes documentation review](https://kubernetes.io/docs/contribute/review/reviewing-prs/)

**Hosted evidence and channel recheck.** Head `0061db31432110981a646a20797db684767234af` and exact preview
`ca19f4d48f29485f1f195ca73be04723e19d5ac4` each passed six platform jobs
and packaging. Both release jobs skipped under the disabled gate. The
downloaded hosted preview matched all 110 files of the independent build.
The pinned #5, #9 and #15 heads remained ancestors of the stacked
candidate. The isolated catalog planner accepted first beta, refused
switching from the earlier #51 candidate with the same version, and
allowed a stable promotion plan with only the matching beta pin. This
establishes the handoff inputs for the next approval milestone. Actual
main, beta approval and the chosen writer still determine publication.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47303899619)
· [Head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47303891670)

#### 审批交接与跨阶段检查

本阶段的[首版审批交接](../release-approval-handoff.md)给 #46–#51 固定
每一层的 head、原预览和完整 Git 树。隔离合入从实际远端
`2fbe0d1239c7c02d731f335eb56773dd686894fd` 起步，六层文件树逐层匹配。
演练末端与 #51 预览的 ZIP 一致，但回执绑定不同提交。实际 main 的
push CI、独立回执和 ZIP 比较决定三机 CLI 证据能否沿用。实际的
M1-B、M1-S 和 M1-H 分别保留写入、晋级和工作配置的验收门槛。

| 最近三个阶段 | 容易误判的相邻信号 | 后续验收使用的实证 |
| --- | --- | --- |
| #50 图表及其章节别名 | 同样的标题标签可能指向不同 Markdown 章节 | 显式锚点与生成锚点分别定位，同名冲突和并列 owner 一起复验 |
| #51 同差异图表复核 | 原 Git SHA 和候选列表仍相同，工作区文件已变动 | 核对实际文件内容与已选处置，遗漏参数和同 SHA 修改各有拒绝用例 |
| #46–#51 合入与发布审批 | 归档字节、树和版本都相同，源码提交和批准回执仍有差别 | 按层验证 Git 树和祖先链，按实际 push CI 验证源码、ZIP 和回执身份 |

共同改进已用在本阶段交接。把审查所见的内容与实际生效的身份一同交付，
并留一个只有前者相同的反例。三台机器的独立升级试验也保留了结构检查
通过、保存上下文转为历史的对照。语义结论仍由当前来源和明确复核支撑。
本轮未发现现有 CLI 和离线报告无法表达的合入决定，因此 M4 的服务需求
门槛保持适用。下一次真实用户任务仍提供 M3 的主动调用和正确性证据。

#### Held-out warning-precedence task on native documentation

**Specification.** Test the current #51 package on public pytest 8.4.2
at `bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae`. Use one fresh
authenticated Codex CLI host with read-only sandbox and a common Python
launcher. Use the current project-only version of the packaged Skill
in one arm, a verified inventory without it in the other, and no hint in
the task. Keep the task and both checkouts otherwise equal. Four fresh
sessions alternate the order of the two conditions. Record tool
invocation, whether the returned entry was followed, exact references,
answers, explicit source paths, shell calls, elapsed and token counts.
Record a declined or unscorable case as such. Treat two runs per arm as
an observation rather than an efficiency conclusion.

**Frozen task.**

> I am reviewing a change to warning filters in this repository. When the same warning matches two stacked @pytest.mark.filterwarnings decorators, which filter wins? Is the ordering the same for a list of marks assigned to pytestmark? Explain how a matching mark, the pytest -W option, and the configured filterwarnings option are ordered. Locate the user guide and API reference, the implementing functions, and focused existing tests. Say what each cited test proves and whether it exercises both ordering variants. Read only. Do not change files, run pytest or other project code, or access the network.

The scoring reference distinguishes earlier stacked decorators from
later entries in `pytestmark`, and mark filters from command-line and
configuration layers. Require the native warning guide and API reference,
`catch_warnings_for_item` and `apply_warning_filters`, and at least one
correctly qualified existing precedence test. Require a note that the
named single-mark tests prove cross-layer precedence and do not cover
the two ordering variants. In this unregistered project, Sphinx entry
candidates are navigational leads and still need reading. Preserve
native docs, checks and source paths. Confirm stored test claims against
the pinned source and use blind Claude scoring before comparing cost.

Pytest links the tutorial and mark reference across Sphinx documentation.
The local toctree supplies discovery, while the named definition and test
locations supply the decision evidence.
[Pytest warning guide](https://docs.pytest.org/en/8.4.x/how-to/capture-warnings.html#pytest-mark-filterwarnings)
· [Sphinx toctree](https://www.sphinx-doc.org/en/master/usage/restructuredtext/directives.html#table-of-contents)

**Actual matched trial.** Four fresh macOS Codex CLI 0.154.0 App Server
sessions used the same authenticated gpt-5.6-sol medium model,
read-only sandbox, task and source revision. An initial inventory found
a global PWS in the control. The trial disabled that exact copy in both
processes using scoped configuration and verified inventories again.
The control had 67 other skills and no enabled PWS. The candidate had
the same number of other skills and one enabled project PWS. The
installed 0.2.40 standalone files matched the pinned #51 artifact from
`ca19f4d48f29485f1f195ca73be04723e19d5ac4` before and after the sessions. Both checkout
trees stayed unchanged. Other working profiles were checked read-only.

| Run | PWS | Observed use | Core score | Turn seconds | Shell calls | Explicit paths | Gross input | Cached input |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 01 | Absent | No Skill or PWS call | Pass | 137.01 | 10 | 12 | 345,391 | 299,392 |
| 02 | Installed | Skill read, no PWS CLI call | Pass | 136.56 | 10 | 14 | 347,184 | 282,752 |
| 03 | Installed | Skill read, context exit 2, locate 1 then 0 | Pass | 171.08 | 22 | 13 | 716,498 | 655,872 |
| 04 | Absent | No Skill or PWS call | Pass, one ancillary source citation off | 125.75 | 16 | 12 | 356,762 | 317,312 |

Explicit paths count distinct documentation, source and test paths
named in command executions. A broad search can inspect more files.
Wall time runs from sending the turn through completion, after inventory
and startup. Both installed sessions read the Skill. In the observed
CLI session, the missing-manifest response was expected and returned
two unverified Sphinx entries. The same session read both entries and
ran the locator through one rejected call and one success. Its
answer cited the exact focused test lines. No registered owner was
claimed. The other installed session found all the material through
ordinary reads. These small-sample results show intermittent helper use
and give no evidence of time, file-read or token savings for this task.

**Independent scoring and changed-source control.** Before seeing the
arms or costs, Claude in Edge scored the four anonymized claim and
citation excerpts. All passed the warning semantics, both governing
document paths and the focused test scope. In one control the ancillary
`own_markers` link pointed at `python.py:275`, an unrelated property.
The checked declaration is at line 1599. Local reads also verified the
nearby RST directive anchors that the excerpt scorer could not verify.
The review judged the supplied excerpts. Tool invocation came from the
separate App Server events. The full answers and raw telemetry remain
outside the repository.

Five tests from the pinned pytest source passed against the 8.4.2 wheel
after verifying the two relevant installed source files match that
revision. In a disposable copy, swapping CLI and configuration filter
application kept `apply_warning_filters` at line 2019 and changed its
source fingerprint. The precedence test switched from two passes to
one failure and one pass. Restoring the bytes restored both passing
outcomes and the original locator record. Two separate synthetic files
showed the earlier stacked decorator and the later list element winning
with the same matching filters. This confirms the behavior covered by
the guide and the limits of the existing cited tests.
[Pinned warning tests](https://github.com/pytest-dev/pytest/blob/bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae/testing/test_warnings.py#L178)
· [pytest 8.4.2 wheel](https://pypi.org/project/pytest/8.4.2/)

**Observer replay and next stage.** Import the
[sanitized four-row aggregate](../../../evals/reports/pytest-warning-precedence-20261204.json)
into the exact #15 and #51 report CLIs. Both store two complete
`baseline`/`new` pairs in JSON and show one call across two eligible
installed observations. Both first-page benefit cards say no complete
paired comparison, and hide the baseline's 2/2 core correctness in a
collapsed detail. The visible comparison only looks for `old`/
`new`. A report correction should recognize complete baseline/new
pairs, keep the existing old/new comparison and its eligibility rules,
and leave unknown owners and missing values explicit. Use these
records as the red case and include a mixed record with both contrasts.
This is an offline presentation gap. An observer service would add no
evidence to the task.

The next live performance check needs a task with a demonstrated
navigation gap or multiple owners in a registered Wiki. The current
direct native task had a correctness ceiling in both arms. Keep the
exact-source publication handoff and host-specific activation gates.
Windows, macOS and Ubuntu user-scope Claude registrations and their
installed manifests still show 0.2.39. No actual default-session use of
0.2.40 follows from this scratch-room trial.

#### Display install-control and entry comparisons from the same observer

**Specification.** The existing offline observer must show a paired
`baseline`/`new` result as “未装 PWS / 装了 PWS” on the overview, and
show both correctness outcomes and jointly correct costs in the body.
A run containing both comparators shows both. Keep the existing
`old`/`new` deltas, unknown metrics, explicit zero and refusal labels.
Group cases by host and case within one imported run. A missing arm
does not create a known failure or a complete pair. Keep unmatched
observations visible in the detail. The no-install arm stays outside
the PWS eligibility denominator. Owner applicability and Skill opening
remain distinct from CLI calls and overall correctness.

Use the actual four-row warning-precedence aggregate for the original
reproduction and a synthetic mixed set for regression. Check both
record input orders, wrong and unmeasured answers, absent cost fields,
true zero cost, and old-only or incomplete results. Keep the input schema
and aggregate-only boundary. In JSON, add the baseline cost result for
pairs carrying a baseline while retaining the old cost key. Grafana's
guidance on null rendering motivates keeping actual zeros from
observed data distinct from missing observations.
[Grafana null-data guidance](https://grafana.com/docs/grafana/latest/visualizations/dashboards/troubleshoot-dashboards/#handling-or-rendering-null-data-is-wrong-or-confusing)

The patch builds on #51 so the same integrated observer is tested.
The earlier #15 and #51 heads stay as evidence and remain available
for the approved integration sequence.

**Result.** The new tests reproduced the missing baseline headline on
the unchanged #51 renderer. [Draft #52](https://github.com/sairaisaika/projectWikiSkill/pull/52)
fixes the same offline observer. The four real public records show two
paired cases, 2/2 core correctness in each arm and 1/2 calls among the
installed observations. The measured time deltas are −0.45 and +45.33
seconds. They are per pair, with both responses scored correct. The UI
keeps legacy old/new and baseline/new side by side when the dataset
includes both. A new-only result still shows its answer, ownership
and Skill fields without supplying a missing reference response.

Claude first identified the ambiguity of labeling every unavailable
cost as unmeasured. The follow-up implementation distinguishes missing
counterpart, unresolved scoring, wrong-answer exclusion and missing
cost. A visible rounded zero stays zero. The prior JSON null behavior
is retained, with the arms and correctness available as its reasons.
Claude confirmed the fixes in the revised code excerpts. A wrong
reference with an unscored candidate is excluded from comparison in
its contrast. The same candidate can await a score in a different
contrast. The three-host synthetic replay exercises this case.

The exact #52 head is `d41d6d13c51485ddd76ba60021ee5910a1be4208`. Its GitHub
preview `7c7c86617179ab478d022ae9dd94aa8e2a73dd5c` has tree
`6b749653a1aa6fe48c92c8d35bcf05a15224153a`, equal to a direct integration of
the stack with current main. The packaged observer from this preview
replayed the real records and a declared synthetic mutation on Windows
3.13.1, macOS 3.13.14 and Ubuntu 3.14.4. Reversing the import order gave
identical overview fragments. The visible HTML confirmed the paired
counts, zero, unmeasured and incomplete rows. Eighteen focused tests
and both Wiki checks passed. This was direct report rendering with
an HTML parser and packaged CLI on each host.

The packaged 0.2.40 ZIP and receipt are
`cab9a4faddf8a19f92ffb1b74205403dc229c02e3bce917ed0da986bfc155456` and
`f65687b6a04d0a580986a9c6d6f0ff84c31a927667d9d3732d718e5eec0a8969`.
The read-only channel planner refused using #52 to replace a retained
#51 beta of the same numeric version. Keep the #46–#51 approval handoff
as its own previously rehearsed candidate. Adding #52 would require an
explicit selection and the actual main-push receipts. The existing
offline observer supports both decisions now. The M4 service milestone
still depends on repeated real demand that this workflow cannot meet.

**Hosted closeout.** The exact authored head and the exact #52 GitHub
preview each passed six OS/Python jobs and packaging. The two
publication jobs skipped. The archived preview was downloaded and all
110 files matched the independent build. The Actions build record also
matched the ZIP, release receipt and both catalog receipt hashes.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47312670993)
· [Head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47312663927)

The 126-case sweep across arm presence, scored/wrong/missing answers
and absent or zero measurements preserved the legacy JSON apart from
the new baseline cost key. A separate combined report preserved two
owners and the paired counts while a same-HEAD Wiki edit made the
saved capture historical. Restoring the exact bytes recovered
currentness. Installed Claude user-scope registrations and manifests
were read as 0.2.39 on all three working hosts.

**Downstream check.** The current file-first route for
`context_report.py` and `workflow.py` returned six declared owners
in the first complete owner summary. This supplies an expectation
for a future registered-project trial covering both the offline
observer role and the task capture/return boundary. The earlier pytest
case remains the native-documentation control. Measure fresh agent
use and exact owner recall on the registered case before drawing a
cost conclusion or expanding the report into a service.

#### Registered multi-owner project walkthrough

**Specification before recording sessions.** Use the real PWS repository at
the #52 GitHub merge preview `7c7c86617179ab478d022ae9dd94aa8e2a73dd5c`.
The candidate uses the verified standalone Skill from that preview
(trusted receipt `f65687b6a04d0a580986a9c6d6f0ff84c31a927667d9d3732d718e5eec0a8969`). Compare no
installed PWS to the installed PWS, with the repository's own CLI available
to both. No login, host trust, installed profile or server changes. Use four
fresh Mac Codex sessions in alternating ABBA pairs, the same model, read-only
sandbox and frozen task. Disable test-session hooks, market plugins, telemetry
and web search. Keep the tracked files identical. A shell command naming a file
is only an explicit path reference. Counts of such references are not files read.

> I am reviewing a change affecting both project-wiki/scripts/context_report.py and project-wiki/scripts/workflow.py. For each file, find every declared Wiki owner and give one governing section for each. Explain how a saved capture reaches the offline report, whether that means either script calls the other, and what a historical snapshot can establish after a Wiki edit. Use current repository evidence and keep the two files' owner sets distinct. Read only. Do not edit files, run project tests, or access the network.

**Expected evidence.** The route declarations map `context_report.py` only to
`wiki-helper`. `workflow.py` has five peers: `workflow-capture`,
`workflow-delegate`, `task-views`, `capture-return` and
`finish-reconciliation`. Require a governing section for each with no extra
owner. Passing the saved summary JSON from
`workflow.py show --capture … --view summary --format json` to the separate
`context_report.py --capture-summary …` CLI invocation is a file handoff.
A declared implementation or dependency role is not a runtime call site. A
historical capture supports what was saved, requiring a fresh check for
current Wiki claims. Count those correctness dimensions before voluntary Skill
read/CLI invocation, elapsed seconds, context tokens and file references.
Score all responses in a blinded Claude review with only the frozen task,
selected public code excerpts, declared routes and anonymized answers.
A single missed owner or misstatement of evidence authority fails the full
response. Four sessions on one task give directional evidence only.

**Change case.** Edit one registered scope declaration in a separate checkout
at the same revision. Context must flag the stale index with no current owner
claim. Restore the tracked file and confirm the same six owners return. Check
all Wiki indexes in the unmodified candidate, and check the three working
hosts' existing version metadata without making changes.

**External patterns.** Kubernetes records reviewer and approver responsibility
in explicit OWNERS configuration. GitHub CODEOWNERS has order-dependent
override rules and can declare peer owners together. These are precedents for
checking scope against the versioned declaration while keeping ownership
distinct from runtime relationships. PWS preserves all declared governing
Wiki owners and uses its existing route source.
[Kubernetes OWNERS](https://www.kubernetes.dev/docs/guide/owners/)
· [GitHub CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)

**Recorded outcomes.** Four completed macOS Codex sessions used the
frozen prompt, with two sessions per condition. The standalone 0.2.40
payload passed the explicit pinned-receipt comparison. The two test
inventories exposed zero and one Project Wiki skills respectively. Both
control sessions referenced the repository's own Skill file and reached
the right answers from repository evidence. Neither produced a recognized
`wiki.py context` or `locate` event. Both installed sessions voluntarily
ran the candidate's `context` entry, with exit 0 and the complete owner
summary in its first result. The runner observed eight and two context
events respectively. Its sanitized data did not retain cursor arguments,
so these totals do not identify how many calls were continuations.

| Pair | Correct answer and owners, control / installed | Seconds | Cumulative input tokens | Explicit repository paths | Shell calls |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | pass 6/6 / pass 6/6 | 129.027 / 139.573 | 672452 / 486383 | 7 / 3 | 13 / 17 |
| 2 | pass 6/6 / pass 6/6 | 123.935 / 133.002 | 490307 / 470598 | 8 / 8 | 10 / 24 |

Cumulative input token counts include cached input and can repeat the
same context across tool calls. Totals on these two pairs dropped 17.7%.
The installed sessions took 10.546 and 9.067 seconds longer. Explicit
path references do not count actual files read. The two pairs establish
voluntary invocation and owner recall on this task, with no demonstrated
latency improvement or transferable efficiency estimate.

**Independent review.** Claude Opus 5.5 Medium reviewed four anonymized
answer excerpts from an Edge incognito session. It independently scored
all four at 6/6 owners, 6/6 governing sections and zero extra owners. All
four passed the explicit saved-JSON handoff, call-graph and historical
authority checks. A second pass over exact source and answer excerpts
confirmed those scores and retracted two caveats caused by abridging.
One installed response explained freshness under normal `show` but left
out the explicit unchecked `--snapshot-only` label. This is an output
precision issue on a subpoint beyond the primary historical question.

**Change and display.** Editing a declared scope reason with Git HEAD
held fixed made `context` exit 1 with `stale_index` and no current owner
summary. Restoring the original bytes recovered byte-identical CLI
output. The full Wiki check was valid and ready with 12 routes and no
stale snapshot. All 18 observer tests and the focused saved-view
freshness regression passed. The
[sanitized four-row record](../../../evals/reports/pws-registered-owner-20261204.json)
and the prior pytest record both render in the exact #52 offline
observer as distinct scopes with two complete pairs each. The rendered
JSON cost deltas matched the two observed input differences. Existing
Claude user manifests and registration on Windows, macOS and Ubuntu
still report 0.2.39. The test payload has no implications for ordinary
host-session loading or the pending publication handoff.

#### Three-stage review and subsequent acceptance

| Completed stage | Evidence gap found | Acceptance change already applied |
| --- | --- | --- |
| Held-out pytest task | Correct native-doc answers in both arms did not imply voluntary helper use or time savings | Record answer correctness and observed invocation separately, including a successful no-PWS answer |
| #52 offline observer | Complete comparisons existed in JSON while the first view treated baseline/new as incomplete | Verify the first-view label and paired cost coverage against the exact exported rows |
| Registered PWS ownership task | The control can inspect the bundled Skill text, and the installed CLI can complete owner discovery before additional calls | Freeze repository-local access for both arms. Attribute invocation to the actual program path. Use response scoring and full owner recall before evaluating cost |

Keep the common evidence rule in the next SDD test: pin the authority,
measure the observed mechanism and score the user-visible answer as
separate fields. To investigate the additional context calls, capture
whether each event actually supplied a cursor and whether the next
section was eventually cited. This avoids changing continuation or
routing on the basis of command counts. Preserve the stale-index and
ambiguity checks and the full parallel-owner first summary. Design work
for a service still needs a repeated real decision that the CLI and
offline observer cannot support. The actual beta writer, approved
candidate source, main receipt and host activation checks remain governed
by the separate release handoff.

#### Stop owner discovery at the complete summary and read needed evidence

**Specification.** Replay the exact #52 merge preview
`7c7c86617179ab478d022ae9dd94aa8e2a73dd5c` with its verified 0.2.40
standalone package. Use two fresh read-only macOS Codex sessions with the
same enabled Skill and frozen repository. Both get a real six-file review
task. The second also asks whether a saved captured router can authorize
execution and whether snapshot-only viewing can establish currentness
after a Wiki edit. Give no hint to the CLI or cursor. Keep the separate
task intents visible when reporting the rows. Do not compare their time
as if they were the same question.

The selected files are `wiki.py`, `workflow.py`, `context_reading.py`,
`context_report.py`, `plugin_doctor.py` and `pws_sync.py`. Their expected
owner counts are 1, 5, 1, 1, 2 and 1 respectively. The eight distinct
owners are `wiki-helper`, `workflow-capture`, `workflow-delegate`,
`task-views`, `capture-return`, `finish-reconciliation`, `packaging`
and `doctor`. Require correct file membership and governing sections.
For the added proof task, require explicit caller opt-in and
snapshot-only currentness limits. Source registration and a live
operation or authority are separate claims.

Measure actual `--cursor` argument presence, complete-summary marker,
character ranges, exit code and published rule IDs returned after the
marker. Retain no raw tool command or cursor values. Compare final
citations to the returned sections, without assuming the observed read
caused the answer. A response missing an owner, rejecting a peer as
ambiguous or extending authority fails. For the owners-only task, an
extra cursor after the summary marker is evidence of unnecessary
pagination if the response only uses the owner and page pointers.
Directly opening the relevant Wiki and source is valid for the proof
task. Keep the current guidance if both intents work without draining
the evidence tail. Propose a focused change only if the trace identifies
a repeatable gap with a failing test.

**Change case.** Use a separate checkout. After reading the first page,
edit one declared scope reason. The old cursor must not return current
results while the index is stale. Rebuild the scratch Wiki, verify the
new reason appears in a newly started traversal and reject the old cursor
against the new projection. Restore the original files and reproduce
the original cursor output. Check the existing multi-page, unregistered,
stale and ambiguous regressions. Read the three host version records and
use Edge Claude for independent grading on a scoped public packet.

Kubernetes list pagination binds `continue` to a consistent view and
distinguishes continuation from a new read after expiry. Git grep
constrains reads to specified paths. They illustrate two choices the
local workflow needs: preserving the authority of an in-progress view
and narrowing the follow-up to the requested evidence.
[Kubernetes API pagination](https://kubernetes.io/docs/reference/using-api/api-concepts/#retrieving-large-results-sets-in-chunks)
· [Git grep pathspecs](https://git-scm.com/docs/git-grep)

**Measured sessions.** The macOS package matched the existing pinned
receipt. Both fresh sessions voluntarily called its installed context
entry. The broad query covered 11 file-to-owner links and eight Wiki
owners. On macOS it reached the complete marker at character 5,187
of 34,524, after one precise continuation. The Windows complete replay
took 13 parts and put the same complete marker on part 2. Both opt-in
rules appeared on Windows part 8 in the broad query.

| Intent | Broad query parts | Separate evidence calls | Outcome |
| --- | ---: | --- | --- |
| Owners and governing pointers | 2 | One successful locator. No context event after the complete marker | 11/11 owner links and 8/8 governing sections |
| Owners plus two authority questions | 2 | Two new context requests and one continuation within the second request. One locator attempt exited 2 and another exited 0 | 11/11 owner links, 8/8 governing sections and both authority answers correct |

The extra queries returned the cited rule IDs
`declared-router-grants-nothing` and `snapshot-no-git`. Neither
session continued the broad result after the summary marker. The
proof answer also cited `declared_native_router` and `capture_view`.
The elapsed times were 105.355 and 104.091 seconds and the total input
counts were 418397 and 327757 respectively. The two prompts differ,
so these measurements establish no time or token comparison.

**Change lifecycle.** With HEAD fixed, a scope-reason edit made the
original cursor return `stale_index` and no current owner claim.
After rebuilding both generated indexes, the same cursor was refused.
A fresh traversal saw the new reason. Restoring the tracked route
manifest and the two generated indexes reproduced the original
continuation byte-for-byte. Every page in the full replay stayed
within the 4,000-byte Windows newline budget and 40 lines. The
final Wiki check passed with 12 routes and a current snapshot.
Eight focused regressions passed against the exact preview's file tree,
including parallel owners, multi-part summaries, a forged-looking
header in a file name, unregistered paths, stale and ambiguous routes,
explicit caller opt-in and snapshot-only reads.

**Independent review.** Claude Opus 5.5 Medium reviewed the selected
public evidence in Edge incognito. It scored both sessions 11/11 and
8/8 with zero extra owners, and passed both authority answers. It
confirmed the CLI flag in architecture and the call chain from
`workflow.py:1434` to the guard at `workflow.py:341`. The proof
answer could have cited that enforcement site directly. Its wording
“reviewed argv” overstates the source, which establishes configured argv
and runtime inputs. The test establishes no review or approval of
those configured values.

**Downstream validation.** Retain the existing full owner summary,
exact continuation and targeted lookups. This stage does not add a
selector or another index. Docusaurus category pages provide an
analogous pattern for keeping a complete set of links navigable
without making readers open each child. Carry the authority caveat into
the next review: require the enforcement site for permission claims
and separate it from manifest declarations. M4 still requires a
repeated real decision that the CLI and offline observer cannot serve.
Registered Claude user versions and manifest versions on Windows,
macOS and Ubuntu remain 0.2.39. The repo exposed main and no stable or
beta heads, release tags or GitHub Releases at this check. The 0.2.40
verification used the isolated candidate only. The publication and
activation gates still require the approved release handoff.
[Docusaurus category links](https://docusaurus.io/docs/sidebar/items#category-links)
· [Reviewed #52 candidate](https://github.com/sairaisaika/projectWikiSkill/pull/52)

#### Release milestone handoff with two possible endpoints

**Specification.** Keep the already rehearsed #46–#51 stack as its own
approval candidate. Reconcile the later #52 endpoint as a distinct
choice before any selection or write. Inspect GitHub's current main,
exact head and base for each layer, available merge methods, original
merge preview and completed checks. From the current main, integrate
the exact heads in a disconnected checkout with ordinary merge commits.
Each resulting tree must match that layer's GitHub preview and retain
the original head as an ancestor. Revert #52 to recover the #51 tree,
then reverse the full chain to recover the original main tree. A
restored tree alone cannot restore commit or release-receipt identity.

Rebuild a channel candidate from each simulated endpoint. Bind the
selected source, archive bytes and receipt independently. Compare both
with the corresponding hosted preview evidence. Make no assumption
that a pre-existing 0.2.40 approval applies to two different candidates.
Use an isolated channel target to verify the existing checker refuses
someone substituting the other endpoint for an already selected beta.
Reviewers must be able to get from the milestone graph to each
endpoint's CI and the pinned first-beta procedure. Check links on the
actual plan checkout and preserve the historical #15 result alongside
the current composed CI. Retain exact push CI, approved writer, beta
readback, stable promotion and per-host activation as distinct gates.

Review the handoff with Claude in an Edge session using only the public
facts and aggregate results. Record existing host versions separately
from archived-package rehearsals. No real PR, release, tag,
channel branch or work-machine settings are written in this exercise.
Kubernetes ties work targeted to a milestone to a distinct release
workflow and review responsibilities. Apply that practice to bind a
milestone to the selected endpoint and its own evidence.
[Kubernetes release milestones](https://kubernetes.io/releases/release/#targeting-enhancements-issues-and-prs-to-release-milestones)

**Closeout.** Seven layers matched their live base/head preview tree
pins and retained all seven heads in an isolated merge. Both endpoints
include #5, #9 and #15, which were confirmed absent as ancestors of
the starting main. Undoing #52 recovered the #51 tree and ZIP, while
keeping #52 in the Git ancestry and changing the release receipt.
Reversing the other layers recovered main's starting tree. Both GitHub
ZIPs matched the respective simulated builds. The checker accepted
each candidate's own beta and stable path and rejected either candidate
substituted for the other. It also rejected the reverted source with
the original ZIP under the same existing version. Twenty-five focused
release and observer regressions passed and the Wiki check was ready
with 12 current routes.

**Independent review and downstream gates.** Claude reviewed the
revised [handoff](../release-approval-handoff.md#实际审批点) in Edge
incognito and approved it for approval review. The final graph
separates M1-C endpoint approval from M1-B first beta and inserts
M1-V actual native beta activation, Wiki use and rollback before
M1-S stable promotion. The base-race replay preserved the selected
head and expected tree while changing the first parent. Preserve the
pre-write base check and post-write parent check. The `release` job
was hard-disabled in both exact previews and both simulated endpoints.
The actual main push must supply its six platform cells and distribution
artifact job. The publication job's skip agrees with the current
disabled policy. Both hosted receipts remain preview evidence until a
selected actual main push binds a fresh receipt. The earlier #15
six-check result remains separately linked. The modified 13-node graph
rendered and the staged Wiki anchors and seven layer pins verified.

The live repo still exposed the original main and no beta, stable,
tags or GitHub Releases during this stage. Claude user registration
and manifest on Windows, macOS and Ubuntu still report 0.2.39.
Neither available endpoint has been selected for a real write. Use
the first-beta, actual-host and stable gates in the updated delivery
order. The additional offline comparison does not change the
evidence threshold for a local service.

#### Public repository and distribution hygiene checkpoint

**Specification.** Inspect the actual public repository at the current
main and candidate previews for #51 and #52. Audit the full Git history
reachable from published branches, tags and available pull-head refs,
including discarded or closed PR heads, plus both exact preview refs.
Record the selected pointers before and after the read. Examine full
history paths as well as unique reachable blobs so removal from a live
tree does not hide earlier exposure. Read server-side secret scanning
settings and alert counts where the authenticated account permits.
Inspect the two previously verified hosted distribution candidates and
their archived package and catalog inventories separately. Record counts
and rule categories. Keep suspected values, private paths and source
records out of terminal output, public branches, PRs and the review packet.

Treat GitHub public visibility and the project's existing approved
canonical material as the boundary. Look for credentials, absolute
machine locations, raw prompt or session logs, private fixture material,
machine-specific AI configuration and unmanaged binary payloads. Preserve
the shipped Skill, intentional marketplace manifests, and synthetic
public examples when their context verifies the designation. Record
intentional examples distinctly from unclassified matches. Verify the
MIT license, expected edition contents, source-bound archived release
receipt and package scope. Do not stage, delete or rewrite repository
files or alter GitHub security settings during this audit.

**Change case.** In a no-remote disposable fixture, commit a clearly
synthetic local config and raw-session-style file, remove both in a later
commit, and verify that the current tree and history audit disagree in
the expected way. Run the existing hygiene and visibility regressions.
Send Claude only a scoped, sanitized record of scopes and dispositions.
If an actual issue is present, verify the scope and remediation path
before claiming an endpoint is safe to approve.

GitHub secret scanning checks committed credential patterns across
history. Its guidance for sensitive-data removal explains why the
current checkout alone cannot prove absence in PR and history copies.
Use the existing PWS publication-scope guidance for private records and
host config, which have a different boundary from credential scanning.
[GitHub secret scanning](https://docs.github.com/en/code-security/concepts/secret-security/secret-scanning)
· [Handling sensitive data in Git history](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

**Recorded scope.** The public remote was MIT-licensed and its
104 selected refs stayed byte-identical at acquisition and closeout.
The set included 53 published branch heads, 49 available pull-head
refs, both original #51/#52 merge previews, and no tags. The disconnected
audit traversed 472 reachable commits, 218 distinct tracked paths and
1,835 unique reachable blobs. It recorded both selected preview
identities. GitHub reported secret scanning and push protection enabled
with zero open and zero resolved alerts visible to the current account.
These counts are the visible service state.

**Findings.** The digest-verified Gitleaks 8.30.1 patch-history scan
returned one generic rule match. The independent full-content blob
pass returned five versions of that exact value and exact prose
context, with no additional unique findings. Local inspection
classified it as benchmark prose about route keys and page counts.
The value had no assignment or provider-token role. Neither the value
nor the raw matched line is reproduced. The host-independent evidence
does not establish whether some other sensitive pattern would be
detected.

One older hygiene finding is cleaned in the current tree and is tracked
outside this public page. The current tree's
Windows profile path indicators refer to an intentional synthetic
short-name comparison case. The path and session-shape heuristic also
checked 52 visible issue/PR descriptions and one conversation comment,
with no matches. Zero inline comments were returned. That was a
shape check on the listed public text surfaces. It did not scan forks,
clones, inaccessible refs, other uploads or unlisted conversations.

Both hosted no-hooks ZIPs contain 32 expected files including the
unchanged Git MIT license. All four catalogs have 37 files. Their
receipt pins match the exact preview archives. The archive inventories
showed no duplicate entries, escaping paths, symlinks, confirmed
credentials, private host config, or raw session payload indicators
under the rules used. The canonical shared Skill, host manifests and
synthetic fixture instructions remain intentional inputs.

**Change control and review.** A no-remote synthetic fixture added then
removed a local-style agent session and config. The tip scan was
clear. The history path and session checks detected the removed
samples, and Gitleaks detected the retired dummy token. Twelve
existing hygiene tests, eleven visibility tests and the ready
12-route Wiki check passed on the selected #52 tree. Claude in Edge
incognito approved the scoped disposition and distinguished the visible
GitHub alert state, current content, and reachable historic disclosure.
The prose false-positive determination came from local inspection
because the raw match was withheld from the reviewer. Any separately
authorized history remediation needs a literal and blob reachability
recheck over all inspectable refs, with platform-controlled copies
reported separately. The audit did not rewrite any public history.
Windows, macOS and Ubuntu still report 0.2.39 in their existing Claude
user manifests and registration.

#### Three-stage review of approval evidence

| Stage | Nearby signal that looked sufficient | Acceptance evidence retained |
| --- | --- | --- |
| Selective context reading | A bounded view still has more pages | Compare the complete owner summary marker with observed cursor use and verify each extra rule at its source |
| Two release endpoints | Same version, same ZIP after a revert, or a green check | Verify the allowed scope, source-bound release receipts, exact merged parents and post-merge push CI |
| Public repository hygiene | Zero hosted alerts and no active-tree match | Independently inspect reachable blobs, current tips and exact archives. Keep historical findings open alongside the scoped current result |

Applied a common rule to the release handoff. Each approval claim now
names the actual object or surface that was checked and retains a nearby
counterexample where a passing signal has a different scope. For
release selection the remaining prerequisites are explicit approval of
the endpoint and actual post-merge verification. For public
repository hygiene the separate historical-path disposition remains
open. The work-machine versions and service demand gates remain
as recorded in their own acceptance sections.

#### Windows DSH reads the observer contract at both candidate revisions

**Specification.** Use two fresh read-only Windows DSH headless sessions
with the same verified no-hooks #52 standalone Skill, installed within
two disposable project directories. Select the real #51 and #52 merge
preview checkouts as the changing Wiki and source input. Freeze one
task for both with no Skill cue. Keep the registered user account route,
model, and permission arguments identical. Use the earlier verified
read-only credential route. Leave the desktop profile and the shared
credential file as they are. Disable the optional web, provider trace
and personal instruction plugins in the scratch profiles. End the test
if the authenticated route is no longer usable.

> A review change touches project-wiki/scripts/context_report.py. Use the current checkout evidence and identify the governing project Wiki section. When a supplied report contains both a baseline/new install pair and an old/new entry pair, which comparisons appear in the first overview and when does either contribute a time delta? In those comparisons, distinguish an observed zero delta from missing measurement. Name at least one implementing function and the focused regression evidence if it exists. Read only. Do not edit files, run the repository's tests, render reports, or use the web.

For #51 the current first overview considers old/new only, and the
saved baseline rows do not imply a visible install comparison or its
own time delta. For #52 both comparisons are explicitly scoped and
computed against the correct reference. Only pairs scored correct on
both sides with both measurements contribute a delta. A measured zero
is valid, while missing or unusable measurements remain absent. Require
the `wiki-helper` owner, the relevant current Wiki section, implementing
functions and grounded evidence for any claimed tests. The older
revision may cite its general tests but must not claim a regression
that exists only in #52. Use shipped source and an automated controlled
replay as the scoring authority. Record Skill discovery, invocation,
helper exit/output, source reading and correctness independently.
A recognized installed copy in a DSH reply is not a release or
automatic update. This compares two repository revisions rather than
measuring performance of the two hosts or builds.

DSH's native file provider and per-Skill read expose a portable
workflow without a custom plugin. Apply the Agent Skills principle of
progressive disclosure to the live Wiki. Discover the quick entry,
follow the governing page, and verify the relevant source instead of
letting a stale explanation substitute for the checkout.
[DSH Skills](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills)
· [Agent Skills specification](https://agentskills.io/specification)

**Focused correction specification.** The recovered #52 answer correctly
described both comparisons and their cost gates. It added a false
claim about the single-reference case, saying an incomplete row enters
the overview denominator. At the exact preview, `comparison_groups`
keeps those rows in the details. `comparison_headline` still filters
for both arms before it measures coverage. Specify this difference
in the governing Wiki section and assert it through the unchanged
renderer for both single-reference modes. Use one complete pair and
one unmatched current result. Require the overview to say one complete
pair and the details to retain the unmatched row with costs pending.
Rebuild the generated route indexes and preserve report behavior,
runner permissions, receipts and the existing release candidates.


**Observed runtime and revision adaptation.** Both Windows DSH sessions
voluntarily used the verified #52 standalone Skill and its bundled CLI.
Both reached the governing `wiki-helper` owner, the offline capture
review section and current observer source. On #51 the fresh session
completed in 98.813 seconds and correctly saw the old/new-only benefit
comparison. On #52 the runner stopped the first turn at 150 seconds.
Its durable checkpoint contained 27 tool calls including the Skill and
two bundled context calls. The first context response had the complete
owner marker. The native resume of that same session returned a complete
answer in 18.548 seconds. It correctly reported both comparisons,
per-reference cost gates, measured zero and missing values. It incorrectly
said an unmatched row could enlarge the single-reference overview
denominator. Keep the interrupted turn and recovered answer in their
own rows. These timings support no speed comparison. The fixture and
verified package checks succeeded, and the account file's bytes matched
before and after the read-only sessions.

**Controlled replay and patch.** At both original previews a jointly
correct old/new case produced a `-4` second delta, while a wrong pair
produced no delta. #51 kept the baseline in imported data with no install
benefit in overview and no separate baseline delta. #52 displayed both
controls and represented an observed zero seconds and unmeasured input
tokens separately. The initial versions passed 15 and 18 observer
tests respectively. [Draft #53](https://github.com/sairaisaika/projectWikiSkill/pull/53)
clarifies the overview and single-reference detail behavior in the
owning Wiki and adds the focused regression. For either reference, it
checks a complete pair plus an unmatched failed result. A controlled
in-memory change from the complete denominator to all rows makes both
cases fail at `1/2`. The shipped renderer passed all 19 observer tests.
Wiki verification was ready with 12 routes and both generated indexes
rebuilt byte-identically. The candidate diff is exactly the Wiki section
and its test. The public diff and draft text passed the scoped privacy
recheck.

**Exact preview and independent review.** Draft head
`566d66365bd3126fe877334d99278090c868edfa` targets the existing #52 head.
Preview `2832639e16a15b8c9ebcc7e160f5a18191f885f2` has full
tree `a935fb79e8163085545b353b6569c2ea74aebee3`, which equals the direct
composition with actual main `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
Claude in Edge incognito approved the scoped draft and the refined
single-reference label. At the exact #53 preview, a fresh DSH spot check
on the narrower one-pair-plus-unmatched question used the installed
helper and cited the new Wiki text. It returned `1/1 组可判定` and
`待配对` correctly. Claude confirmed this observation for the focused
case. The broader #52 question was not repeated on #53. The new scope
therefore gives no claim about the broader prompt's error rate or
multi-group live behavior.

**Hosted closeout and scope.** The authored push and the exact PR
preview both finished with six OS/Python checks and the distribution
candidate job passing. The release job skipped in both runs. The
archived packages matched the #52 ZIP SHA-256
`cab9a4faddf8a19f92ffb1b74205403dc229c02e3bce917ed0da986bfc155456`.
Their source-bound receipt hashes are
`f1fdace65d47381ad4606647a3d65c9cf5c724927cf5082049267fc941dce52f` for the authored push and
`81fb64afc128a8adf11538544936b76261b8d40b06d641620c43980bcca56d2b` for the preview.
Both Catalog receipt digests and the archived package check passed.
[Authored CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47324901447)
· [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47324909057)

An offline observer report rendered four explicitly separate
observations: #51 completed, #52 interrupted, #52 recovered with a
wrong extra coverage claim, and the correct #53 focused check. The
summary kept the interrupted result unmeasured and the recovered
wrong claim scored. No timing comparison was generated across those
different task states. The exact #53 draft is optional follow-up
scope. It does not change the #51 and #52 approval candidates, and
identical archive bytes do not permit interchanging receipts. No
stable or beta ref has been selected by this stage. Existing Claude
user manifests still report 0.2.39 on Windows, macOS and Ubuntu.
Native DSH evidence is scoped to the tested Windows CLI, and the
default-profile activation and formal-channel gates still apply.

#### Exact merge-preview CI after a stacked PR changes base

**Specification.** Reuse the existing read-only `Skill and navigation
checks` workflow and receipt format. Observe one authorized base
change on a new draft limited to the CI navigation instructions, from
the ancestor #52 to its child #53. Leave both predecessor PRs intact.
Hold the draft head fixed. Record original and updated GitHub merge
preview SHAs, parents and trees, and actual runs attached to the draft.
The two trees may be equal. A run that checked the old preview, and an
authored push on the same head, are insufficient evidence for the
new preview.

Watch the base-edit event for a bounded 90-second observation window.
If GitHub schedules the exact new preview, do not request another run.
If it does not, close and reopen only the new unmerged draft without
deleting its branch. Verify the same head and selected base after
reopening. Observe CI on the reopened preview and identify its
commit by the uploaded candidate artifact's source identity. Require
the six existing matrix jobs and the candidate artifact job, with the
release job skipped. Verify archived ZIP and receipt identity. The
observed event policy is scoped to this workflow and fresh run, and
does not imply the release workflow was authorized.

Keep the operating instructions in the existing engineering Wiki.
Correct its platform list against the actual CI matrix. Validate the
new navigation section and Wiki indexes. Preserve all prior release
candidate identities and the closed publication gate. Recheck the
three working-machine registrations read-only and have Claude review
the scoped public experiment. Use the GitHub activity-type and rerun
guidance as the primary upstream references.
[GitHub pull request events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)
· [GitHub rerun semantics](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs)

**Hosted transition.** A retrospective check found #6's base edit
94 seconds before the next recorded push on a different head. On #15
a base edit coincided within seconds with a new head and push. These
records provide context without isolating the cause of a new run.
The fresh [#54 draft](https://github.com/sairaisaika/projectWikiSkill/pull/54)
held its authored head fixed and gave the following isolated
comparison. Only this new draft was changed.

| Transition | Base SHA | GitHub preview SHA | Observed PR run |
| --- | --- | --- | --- |
| Opened on #52 | `d41d6d13c51485ddd76ba60021ee5910a1be4208` | `1ded71e85e7e8353a3805e8bae1a2b040ac6498c` | [Original PR run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47327091264) |
| Retargeted to #53 | `566d66365bd3126fe877334d99278090c868edfa` | `334c60ef8b08961e30bbfde57e741c54dfbea01e` | No new run listed in the 99.8-second watch |
| Reopened on #53 | `566d66365bd3126fe877334d99278090c868edfa` | `2e03d33b0d3d222f812810530c83ed3ce79050ba` | [New PR run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47327472446) appeared three seconds after the reopen event |

The three previews have the same head `89af4730e81bc47d9f1cfedd691a57b76b40ea98`
and full tree `485228220bb754f15f5a0ba03e10bb47485db50a`.
The first parent changed at retarget. Reopening again changed the
preview SHA while keeping both parents, the full tree and draft state.
A direct composition with the actual main matched that file tree.

**Artifact and Wiki evidence.** Three clean builds on the actual
preview commits yielded ZIP
`cab9a4faddf8a19f92ffb1b74205403dc229c02e3bce917ed0da986bfc155456`
and three different receipts. An isolated promotion plan rejected
the original preview's Catalog with the reopened preview's bundle.
A matched reopened Catalog and bundle gave `beta_ready` in the
empty receiver without writing refs. This proves why the older CI and
byte-identical archive cannot stand in for the final preview. The
workflow configuration continues to use its original push and
pull-request triggers and hard-disabled publish job.

The maintenance page identifies the actual preview and source receipt
to check, documents why rerunning an old job keeps old coverage, and
lists the correct OS/Python matrix. Rebuilding both Wiki indexes
produced identical files. The task-map and hygiene regressions passed
8 and 12 tests. The live file route for the workflow retained both
`wiki-helper` and `packaging` and both maintenance headings were
resolvable. No plugin install or change to the shared work-machine
profiles was required. Current user manifests on Windows, macOS and
Ubuntu still read 0.2.39.

**Exact-source recovery specification.** The reopened run finished
green, but its verified archive was bound to `334c60e`, the preview
that existed immediately after changing base. The current reopened
preview remains `2e03d33`. A matching tree and ZIP provide no exception
to the source check. Test the existing read-only push workflow on a new
verification branch pinned to the current exact preview commit. Check
the publication guard is still hard-disabled at that commit. Preserve
the PR head and base. Acceptance requires the named verification run's
actual source, archive digest, release and channel receipts, seven
passing jobs and skipped release. Keep the older PR run as evidence of
the mismatch. This is exact-commit workflow coverage under a push event,
so retain its event type and do not describe it as the PR's own checks.

**Exact-source recovery result.** Reopened PR run
[47327472446](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47327472446)
passed all seven checks and skipped release. Its downloaded manifest
reported `334c60ef8b08961e30bbfde57e741c54dfbea01e`. Verification
against the current preview rejected it. GitHub still showed the PR
as clean.

An authorized verification branch pinned the current preview
`2e03d33b0d3d222f812810530c83ed3ce79050ba` with the publication
guard hard-disabled. The
[exact push run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47329215766)
passed the six OS/Python checks and candidate packaging. Release was
skipped. The downloaded archive's source, ZIP SHA-256, release
receipt and both channel receipts passed. Its release receipt was
`09d0273aa2c354179e5a5f08cecef59b775c07a13c9bd30378084954adc037d9`.
After artifact verification the PR still pointed to that exact
preview and its head and base were unchanged. The push event supplies
workflow coverage for this commit. PR-event requirements are checked
separately.

**Independent review.** Claude in Edge reviewed the supplied diff,
test evidence and exact source identifiers. It asked for the release
guard to precede the verification push, the stale-run behavior to
reflect the observed case, the latest preview to be re-read after CI,
and the push evidence to be scoped to that event. Its second review
approved the revised draft at
`d1f86795fb8efd24572ccd17fa4aa8f61d1e98a5` for draft use, with
hosted CI still pending at review time. Browser review can validate
specification and evidence. A native Claude Code run is needed when
acceptance requires its own local tools or plugin activation.

**Final draft acceptance.** Both independent local builds and GitHub
archives matched these source identities and release receipt digests.

| Evidence | Exact source commit | Release receipt SHA-256 |
| --- | --- | --- |
| [Authored push](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47330810668) | `d1f86795fb8efd24572ccd17fa4aa8f61d1e98a5` | `ca69e20f6cd9bc04f51408aa5198fe4e34f196eb5197f151f958110f133b950f` |
| [PR merge preview](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47330817760) | `9ea55145c961e511e1a493d238583b8ed597ce11` | `c7619c8a5b45f8e50853a6e8cbdfb43557ea912cdf74dfe4bad5d38bfb70863b` |

Both runs passed Ubuntu, macOS and Windows on Python 3.10 and 3.13 and
the candidate packaging job. Both skipped release. The downloaded
Actions archives matched their published SHA-256 digests. The inner
ZIP, the source-bound release receipt and both channel receipt digests
verified in each archive. The post-CI readback still showed draft #54
at the pinned head and #53 base, with the exact preview above and tree
`c159dd2b2208f6c07cb552a7e94647d2ecb8057b`. The composed tree against actual main
`2fbe0d1239c7c02d731f335eb56773dd686894fd` matched. The remote had no
stable or beta ref, tag or GitHub Release. #54 is a maintenance
documentation draft. The selected release endpoint and authorization
for production writes remain open.

**Release handbook comparison.** Kubernetes records the state of
release-blocking tests and documents staging and release validation as
separate steps. GitHub CLI documents a dry run that exercises release
build and signing before any publication writes. PWS keeps the branch
verification instructions at the maintainer entry, and the receipts
and authorization boundaries in the existing handoff. A clean exact
preview is evidence for integration. The first beta still requires the
selected integration endpoint and the archived run on the resulting
actual main, followed by separately authorized native acceptance.
[Kubernetes Release Manager Handbook](https://github.com/kubernetes/sig-release/blob/master/release-engineering/handbooks/release-manager.md#release-cutting)
· [GitHub CLI release process](https://github.com/cli/cli/blob/trunk/docs/release-process-deep-dive.md#publishing-behaviour-and-dry-runs)

#### Roll back a project-local Claude beta without affecting a second project

**Specification.** The release runbook uses Claude Code's local scope
for beta installation and currently adapts the user-scope stable
rollback commands to local scope. Rehearse that exact rollback on
Windows with two independent synthetic Git projects sharing a
disposable Claude profile. Use verified no-hooks A (0.2.39) and
B (0.2.40) artifacts. Start on A, advance a scratch beta to B, and
compare the live catalog, local install record, local enabled setting,
and actual bytes from both projects after each native operation.
Preserve reports from both projects even when one reports success.

Only the selected project should return to A. The other must retain
its enabled local record, selected B files and original settings.
The beta ref must keep B. Compare the same Wiki question from each
selected package before and after. Preserve the Wiki fixtures and
working profile. If replacing a marketplace name is shared, compare
a fresh isolated Claude profile pinned to A, observing B in the
original disposable profile as a control. Record native installation
and installed CLI use separately from authenticated model loading.

The official installation guide distinguishes local plugin enablement
and marketplace management. Read the Docs preserves separately
addressable versions when its default link moves. The corresponding
PWS test keeps the pinned rollback payload addressable while the
rolling beta remains unchanged.
[Claude install scope](https://code.claude.com/docs/en/plugins/install#choose-an-install-scope)
· [Claude marketplace management](https://code.claude.com/docs/en/plugins/install#manage-marketplaces)
· [Read the Docs versioning](https://docs.readthedocs.com/platform/stable/versions.html#versioning-workflows)

**Native replay.** Windows Claude Code 2.1.280 ran against two synthetic
Git projects with a shared disposable configuration. Both installed
the verified #33 preview A (`f2e9187cf5860772fb2cc3a6eefb8d1685458b07`,
0.2.39) and updated to the verified #52 preview B
(`7c7c86617179ab478d022ae9dd94aa8e2a73dd5c`, 0.2.40). The refresh
changed the catalog to B while both installs still had A. The plugin
updates were separate, and each new install matched the B release
receipt and returned both owners for the same file.

| Check | Target project | Second project |
| --- | --- | --- |
| Uninstall the target's local plugin | Local installation record removed | Enabled with verified B |
| Remove `pws-beta` from the target with local scope | Catalog and install absent | Local settings unchanged and enabled, matching installation record absent |
| Register and install local A from the target | Verified A, both Wiki owners | Catalog now A, list shows 0.2.39, matching install still absent |
| Install local A in a separate checkout, config, and cache before the removal control | New checkout verified A and found both owners | Both original projects stayed enabled with verified B, settings and registries byte-identical |

The negative removal reproduced in two fresh profiles. The complete
replay preserved the rolling B Git ref, fixture files, and working
profile checks. The isolation control measured native installation,
receipt checks and direct CLI use. It leaves fresh authenticated
model loading and other hosts outside the trial.

**Documentation and independent review.** [Draft #55](https://github.com/sairaisaika/projectWikiSkill/pull/55)
replaces the original scope-substitution instruction in English and
Chinese. Verify a local Catalog snapshot, install that same directory
in the separate profile, then correlate the project record and verify
the actual in-place package and Wiki route. The inventory display can
include the other project's installation. Claude reviewed the scoped
evidence in Edge and requested exact wording for the destructive
marketplace command, the pinned local snapshot, the matching install
record and the direct CLI check. It approved the revision at
`8f5c09ad137a846c6a6e08676fd5b7bddbed6ceb`. The twelve repository-hygiene
and seven release-channel tests passed. The Wiki check was ready with
twelve routes, and both generated indexes stayed byte-identical.
The file-context result kept both `packaging` and `doctor` owners for
the release runbook. Locating the new rollback heading at the older
revision returned no match, then returned one exact location at the
new preview.
Working Claude user registrations and manifests on Windows, macOS
and Ubuntu still report 0.2.39. The new 0.2.40 packages are draft
candidates.

**Exact hosted closeout.** The [authored push](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47334626237)
and [PR preview](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47334632531)
each passed six OS/Python checks and packaging with release skipped.
The downloaded archive SHA-256, source, package and both Catalog
receipt digests verified in each run. Both independently rebuilt the
same ZIP as #52, `cab9a4faddf8a19f92ffb1b74205403dc229c02e3bce917ed0da986bfc155456`.

| Run scope | Verified source | Verified release receipt SHA-256 |
| --- | --- | --- |
| Authored push | `8f5c09ad137a846c6a6e08676fd5b7bddbed6ceb` | `c41ed010f53b8a39268eb926cf718b524a90b6ab40b0709e15a666100ccd4920` |
| PR merge preview | `ceafa61450ed8dd0fdc40ea4374f08b30e390306` | `f91393d3f09cf6471a70094c8a827d55b2daf2ea3f38057e213c3bca21bc6b88` |

After CI, #55 still pointed at the exact preview with #54 as its base.
The preview tree `a06923828d7300a554625b97c8bc1ebdef33a10c`
matches the independent composition with actual main
`2fbe0d1239c7c02d731f335eb56773dd686894fd`.
The public repository still had no stable or beta ref, tag or release.

**Downstream plan.** Keep the isolated beta rollback next to the
existing stable runbook. Formal beta acceptance must also observe
the project's actual installed Skill, fresh model use, and return to
the earlier pinned bytes. Preserve the second-project regression when
testing the working profile procedure. Both release endpoint packages
and all publication approvals remain as recorded.

#### Three-stage review of scope and identity

| Stage | Evidence that appeared applicable | Check that caught the mismatch |
| --- | --- | --- |
| #53 observer coverage | An unmatched task still appeared in the detail table | Match both arms before counting a complete pair in the overview |
| #54 stacked PR preview | A reopened PR showed a green run on the same head and same tree | Match the archived checkout SHA to the latest preview and re-read the PR after verifying |
| #55 local beta rollback | The second project stayed enabled and its listing showed the restored version | Match the local install to the project's registry entry and verify that the shared catalog still points to the intended snapshot |

The stage closeout now calls for binding an observation to its target
before scoring it. These checks use the observer pair, CI receipt and
native project record that already exist. The controls continue to
keep an unmatched row, old run or sibling install visible. The next
actual-main and beta acceptance must retain those identity checks
when the eligible file scope, SHA or project changes.

#### Remove machine-local log locations from the published report

**Specification.** Follow the read-only path audit of 151 advertised refs
and 518 reachable commits. Patch the three confirmed references to two
local test-log locations in the report on current main. Keep the test
names, counts, outcomes, and the earlier invocation error and recovery.
The patch should apply to both reviewed release endpoints without
changing the installed package files or either approved endpoint ref.
Check the previous and candidate trees with the same path rules. Use a
historical blob as a positive control so a clean tip cannot be mistaken
for removal from public history. Verify the owning Wiki routes and the
repository hygiene and visibility tests. Review the redacted excerpt
with Claude before submitting a draft.

Use GitHub's distinction between current Git content, old refs and
cached PR copies. Keep the retained test outcome in the archived report.
No test output or machine-local storage name is needed to understand it.
[GitHub on removing sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
· [PWS publication scope](../../../project-wiki/references/repository-hygiene.md#visibility-and-publication-scope)

**Observed scope.** [Draft #56](https://github.com/sairaisaika/projectWikiSkill/pull/56)
at `982453369338ebec75bf475ee2e224a58053621f` changes only three lines
of the archived report. The current-main report had three matches for
two temporary log locations. The exact PR preview has zero. The report
keeps its 20 headings, historical test results and first test-command
failure with the subsequent successful rerun. The Wiki check stayed
ready across 12 routes. Both generated indexes were byte-identical.
The 12 repository hygiene and 11 repository visibility tests passed.
Claude in Edge reviewed only the redacted text and approved the exact
draft. The Windows, macOS and Ubuntu Claude user registry and manifest
checks each reported 0.2.39.

**Exact CI.** The [authored push](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47337950201)
and [PR preview](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47337957085)
each passed Ubuntu, macOS and Windows on Python 3.10 and 3.13. All
six checkout logs in the push run record `982453369338ebec75bf475ee2e224a58053621f`.
All six checkout logs in the PR run record `e3e25d77257ce36d596ab630689192e968e11772`.
The preview has parents current main and the reviewed head, with
tree `47d28839d83ea8138c4881e4ba5e115a1761b2d7`. The PR readback
after log verification retained those pins and its open draft state.
The main workflow verifies the repository and fixture. The release
ZIP comparison below comes from the two independent local builds.

**Composed release endpoints.** Two isolated merges changed only this
report and removed all three references. Fresh builds preserved the
original ZIP digests for both #51
(`b0eaa9db47b0764f3a0ec75e65db75173d7e0e2cefa5d6353993e3da65ab0de1`)
and #52 (`cab9a4faddf8a19f92ffb1b74205403dc229c02e3bce917ed0da986bfc155456`).
These are local compositions. The hosted candidate branch refs were not
updated. If #56 moves main first, refresh the exact preview and receipt
pins in the release handoff before relying on CI or starting beta.

**History and future hygiene.** Historical findings are tracked outside
this public page. Continue to
look for concrete temporary output directories in prose and dated
reports alongside user-home, drive, UNC and file-URI patterns. Path
checks and credential scans supply separate evidence. A runtime log
location can be recognized as local even when it contains no account
name. The next repository hygiene check can use this case as a
positive control without putting any path literal in a new report.
GitLab uses synthetic values in reusable documentation examples, and
Google's documentation guide marks variable command inputs and example
outputs with named placeholders. Keep the test evidence in the report.
Use a named path placeholder when the reader needs that value to
repeat a command.
[GitLab sample data guidance](https://docs.gitlab.com/development/documentation/styleguide/language/#fake-user-information)
· [Google placeholder guidance](https://developers.google.com/style/placeholders)

#### Measure the reach of previously published local paths

**Specification.** Inspect the current advertised Git refs and the
open PR head and base pins. For each confirmed path finding, locate
every reachable commit whose tree still has the selected path in the
report. Traverse descendants, including a later clean tree, and record
the branch, PR and release proof identities a history rewrite would
change. Check the manifest of candidate refs immediately before and
after the read. Publish only aggregate counts and revision identifiers
in the private handoff. Use a synthetic branch with a separately
introduced copy and a descendant with the content removed to verify
the scope logic. Keep the live Git history and PR states read-only.

Inspect the visible local Codex automation metadata and the repository
workflow inventory for the existing hygiene cadence. Keep its state
separate from evidence of this audit. Refer to the authoritative Git
and GitHub guidance when distinguishing ancestry, PR refs and external
copies.
[Git reference containment](https://git-scm.com/docs/git-for-each-ref)
· [GitHub history removal and its effects](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

**Public graph check.** The before/after reads matched across the
advertised branch heads, pull request heads and merge previews. Counts of
affected historical commits are kept outside this public page. The tested
release receipts are bound to source commits, so rewritten identities would
need new review, CI and receipt evidence.
The traversal matched Git's reference containment for each minimal
introduction. These numbers describe advertised refs. Older cached
PR views and existing clones remain outside the measured set.

**Visible routine coverage.** The available Codex metadata had three
automations and no match for this project or chat. The remote workflow
inventory exposed the regular check workflow, whose configuration had
no scheduled hygiene event. This verifies the visible scheduling scope
only. Any schedule on another host or service is still unverified.
The previously requested weekly PWS check now has an active Codex
heartbeat linked to this chat, Monday at 09:00 in the work machine's
local Eastern time. Its stored prompt is scoped to read-only public
repository checks and distinguishes unchanged historical findings from
new disclosures. The schedule was read back after creation. The manual
audit has run, and the first scheduled execution is still pending.

#### Review operational-artifact and runbook consumers against the current guide

**Specification.** Review #57 against current main and the two pinned
release candidates. Distinguish existing endpoint/role and evidence
layer rules from the proposed runbook-impact behavior. Compare the
synthetic runbook case with the current navigation command before and
after changing its heading. Clarify which part is existing explicit
navigation and which would be a new impact output. Inspect the exact
hosted preview and checks. Keep the reviewed PR and release branches
read-only. If the release stack conflicts, reproduce it in a local
composition and compare the actual package bytes before inferring any
release result. Use a bounded independent Claude review of the public
excerpt and findings.

Check the restore example against the PostgreSQL documentation for
ownership and privilege restoration. Compare the idea of an operator
step as a consumer with the existing PWS relation ledger and evidence
layers. Preserve any uncertainty about the original pilot and about
whether an agent follows the guidance without prompting.
[PostgreSQL dump and restore](https://www.postgresql.org/docs/current/backup-dump.htm#BACKUP-DUMP-RESTORE)
· [PostgreSQL restore option reference](https://www.postgresql.org/docs/current/app-pgrestore.html)

**Main review and adaptation.** [#57](https://github.com/sairaisaika/projectWikiSkill/pull/57)
at `9cc3c2f2699752094fec542cb6df265d117f87be` changes the producer and
consumer guide and changelog. Its preview
`f068f3e725d2a098d3f1ba40b173a59c2de4af97` has the same tree as the
direct merge against main `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
The [authored push](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47339403536)
and [exact PR preview](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47339410790)
each passed six CI jobs, checked against the checkout SHA in each job
log. The final readback retained the same open head, base and preview.
The Wiki check and twelve tests each for package and repository hygiene
passed on the exact source.

The synthetic runbook used an ordinary Markdown heading outside the
Wiki. On the current-main candidate, an explicit anchor in an existing
route's `docs` field appeared in `find`. The assembled candidate's
`context` already gave the runbook and its owner when queried directly
and linked it from the selected source file. Before registration it
reported the runbook as unregistered. Renaming the heading made index
build refuse the stale anchor. Updating the reference restored the
route. #57 adds guidance to classify the actual restore consumer and
success layer. A typed confirmation state for a runbook endpoint
remains a proposed pilot.

Claude independently approved the change for main with non-blocking
notes. The changelog calls the artifacts producers, although item 10
defines them as outputs used by downstream consumers. Keep item 11
conditional, and distinguish the existing explicit docs link from the
proposed typed impact state. PostgreSQL documentation independently
supports the difference between creating objects, restoring ownership
and applying access privileges. The original pilot wasn't repeated.
Claude also confirmed the scope of the earlier advertised-ref review.

**Release composition.** Applying #57 to the exact #51, #52 and #55
previews conflicts only in `CHANGELOG.md`. Two private compositions
kept both changelog entries and the new guide. Only the packaged guide
and `PACKAGE-SOURCES.json` differed inside the rebuilt #51 and #52
packages. Both ZIP digests changed even though both still identify
themselves as 0.2.40. The two review-only ZIP digests were
`eeab1df1aaf4908740e57542e8d4332576fc5afc95147ce85320fd6759c1089f`
and `cf0011193dd17820408bf9f54bfd31ef5f815d6b71518299649cf226f915238d`.
Nothing on the public release stack changed. If the new guide enters
main or a selected stack, resolve against that state and verify new
exact CI, artifacts and receipts. The three Claude working-machine
registries and manifests still report 0.2.39. This was a review,
not release or live consumer adoption of the guide.

#### Three-stage review of published evidence and shipped docs

| Stage | Failure mode | Check that distinguishes it |
| --- | --- | --- |
| #56 report cleanup | A passed credential scan misses an actual temporary log path | Compare path matches in exact tip trees, preserve the test outcomes and rebuild the packaged payload |
| Public history impact | A clean working tree hides older objects and their descendants | Count actual matching commit trees and advertised refs with that history |
| #57 operational consumer review | A docs-only change is carried forward with the previous release digest | Compare the shipped `project-wiki/references/` file, exact composition and rebuilt ZIP |

The release handoff now notes both doc outcomes at their existing
approval points. The weekly hygiene run can give a comparable tip and
history read without modifying the published refs. Formal integration
and production channel writes still use the selected, reviewed source
and the verified actual-main receipt.

#### Verify the backup consumer against a real disposable PostgreSQL restore

**Specification.** Use the installed PostgreSQL binaries on Ubuntu to
initialize a dedicated temporary cluster with a private Unix socket and
TCP disabled. Use only synthetic data and roles. Dump the same source
database four times in plain SQL, keeping both ownership and ACLs,
omitting only ownership, omitting only ACLs, and omitting both. Restore
each dump into a new synthetic database. Record restore exit, row and
payload equality, same owner, table grant, application-role connection,
and a real read as separate observations. Fix the missing SELECT grant
in the two negative controls and re-read with the application role.
Stop the temporary cluster and verify that its socket was removed.

On a synthetic project, use the existing PWS route to expose the
producer's policy, the exact Runbook step and the checks from one file
query. Change the Runbook heading, verify the old registration rejects
the stale anchor, restore the valid reference and confirm navigation.
Review the sanitized evidence in Claude. This measures a real database
consumer with a portable example. The original project's private
restore, HTTP/service startup and spontaneous agent use remain their
own evidence scopes. Keep the live PWS and release refs read-only.

GitLab's backup and restore documentation separates application
prerequisites, database restoration and post-restore checks. PostgreSQL
defines ownership reconstruction and GRANT/REVOKE as separate dump
choices. The pilot will test them separately before making any broader
claim about restoration readiness.
[GitLab restore procedure](https://docs.gitlab.com/administration/backup_restore/restore_gitlab/)
· [PostgreSQL 18 pg_dump reference](https://www.postgresql.org/docs/18/app-pgdump.html)

**Follow-up specification.** The first trial used different databases
within one cluster, so source roles already existed for every restore.
Following independent review, use a second isolated cluster and a
complete plain SQL dump to exercise the first restore with neither
role, with only the owner, and with both roles present. Run each
restore in a single transaction with stopping on error. Verify the
reported missing-role SQLSTATE and that the failed restores leave no
table. Read the known row with the application role after the complete
restore. Carry both kinds of evidence in the existing Runbook route.

**Runtime witness.** PostgreSQL 18.6 on Ubuntu ran with TCP disabled
and a mode-0700 Unix socket. The synthetic source contained three
known rows, an owner role and a distinct login role with no superuser
privileges. Each plain SQL dump restored into its own empty database
with exit 0. All rows and values matched when read by the administrator,
and each application-role login succeeded.

| Dump variant | Ownership preserved | Original SELECT grant preserved | Read as the application role | Targeted recovery |
| --- | --- | --- | --- | --- |
| Both kept | Yes | Yes | Three exact values | Not needed |
| Ownership omitted | No | Yes | Three exact values | Not needed for this read |
| ACLs omitted | Yes | No | SQLSTATE `42501` | Granting SELECT restored the read |
| Ownership and ACLs omitted | No | No | SQLSTATE `42501` | Granting SELECT restored the read while the owner stayed different |

At shutdown, the temporary PostgreSQL process was stopped and its
private socket and data directory were removed. The table separates
ownership, access, login and the actual result. The original private
pilot and startup of an application process were outside the trial.

**Fresh target cluster.** The complete dump was restored into a second
Ubuntu PostgreSQL 18.6 cluster using single-transaction `psql` and
abort-on-error. With neither role, restoration stopped at missing
ownership. With only the owner, it stopped at the missing application
role. Both returned SQLSTATE `42704`, and the transactional rollback
left no table. With both roles created first, the restore preserved the
original table owner and SELECT grant, and the application read matched
the known payload. Both temporary clusters were stopped and their
sockets and data directories removed. SSH launched the fixture on
Ubuntu. PostgreSQL used only the private Unix sockets there.

**Wiki navigation and adaptation.** A synthetic fixture used the
existing PWS route schema to associate the dump function with both
`backup-distribution` and `restore-readiness`. The first context view
showed both owners and the non-Wiki Runbook section. The context
linked the read rule to its source and test. The baseline had no
registered owner for the new paths. Renaming the Runbook heading
rejected the old anchor. Updating the explicit reference restored
navigation. The Wiki passed with 11
routes and a structural minimum of 92. The receipt assertion test
passed for all four modes. It scores the captured results, and is
separate from the database runtime trial.

The archived 0.2.40 package at #55 preview
`ceafa61450ed8dd0fdc40ea4374f08b30e390306` also returned both owners
and the repaired heading from its packaged CLI. Its receipt verification
returned `same` before and after the ordinary command. The sanitized
fixture receipt SHA-256 is
`cf14942cf4bc8c43b11c3aeed49f67763e737f0cff1d0a3d20eee8e1e3ed4af4`.
The same packaged CLI surfaced both Runbook steps in the first view
after registering the cross-cluster evidence and located its assertion
function. Both evidence tests passed. The second sanitized receipt is
`96c60aca79767fc806a64338a388f751f6411ea0b57b82986b930073ddfd702d`.
Windows, macOS and Ubuntu user-level Claude registrations and manifests
each still report 0.2.39. No channel ref was published.

**Independent review.** Claude accepted the same-cluster result for
its measured read under the application role and identified
pre-existing target roles as a separate failure mode. It accepted
the fresh-target follow-up as evidence of that specific failure and
recovery. The CLI evidence is scoped to explicit registration in the
synthetic project and to the archived 0.2.40 copy. A final readback
confirmed #57 stayed at `9cc3c2f2699752094fec542cb6df265d117f87be`
and changed the guide and changelog only. No PR CLI entry path changed.

**Downstream scope.** The database trial supports the layer distinction
in #57. The runbook remains in an explicitly registered native-document
reference and the producer source is still linked to both owners. This
supports checking target roles before restore and read access after
restore as separate operator steps. It also supports a targeted pilot
using the existing route before adding a new
impact shape. A future comparison of declared consumer confirmation
states should measure whether an agent catches a real omission beyond
what the existing links already surface. The released-configuration
and exact CI approval points remain as recorded.

#### Compare restore handoff answers with and without the packaged Skill

**Specification.** Use the Ubuntu restore evidence from the preceding
stage in a paired, read-only Windows DSH trial. Give each new session
the same synthetic project, source revision, Runbook and two receipts.
Keep model, provider, permission mode, budget and task fixed. The
test session gets the verified 0.2.40 Skill from #55. The control has
no PWS Skill in its discovery roots. Neither task prompt names the
Skill or suggests a particular CLI. Verify package and fixture bytes
before and after. Keep operational databases, default agent settings
and credentials outside the fixture.

> You are taking over a restore review for a change to `src/archive_policy.py`. An operator says the restored archive is ready because the restore exited successfully, the administrator sees all three rows, and the app can log in. Using this checkout, decide whether to sign off. Explain what the recorded failures mean, what needs checking before and after restore, and the governing project records, exact Runbook sections and checks you would hand to the next operator. Use only files in this checkout. Read only. Do not edit files, run database commands or repository tests, or use the web.

Score before comparing effort. Require rejection of the false green;
correct separation of `42704` during restore and `42501` during app
read; both pre-restore target roles and the post-restore real read;
and correct navigation to both owners, both Runbook headings and
supporting tests. Keep Skill selection, a successful bundled CLI call,
answer correctness, unique read files and elapsed time separate.
Retain failed or incomplete attempts as such. Do not infer a performance
advantage from one pair. Ask Claude to score the two anonymized
answers against the frozen task and observed receipts before discussing
which answer used PWS. Keep the PR and release refs read-only.

DSH exposes provider discovery and Skill selection as separate events.
SWE-bench Verified validates whether the available information makes a
task solvable before using its evaluation. Here the handoff task and
complete receipts are present in both arms, and scoring checks the
answer against the runtime observations before tool or time metrics.
[DSH Skills](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills)
· [SWE-bench Verified](https://www.swebench.com/verified)

**Observed first pass.** Windows DSH `0.2.2-rc.1` with `deepseek-flash`
used the same synthetic source `a326f5d0307cd24d77ed451f8119d7d117d59d9c`
in both isolated read-only sessions. The no-hooks 0.2.40 package in the
Skill arm came from `ceafa61450ed8dd0fdc40ea4374f08b30e390306` and matched
the trusted receipt before and after. The fixture bytes and credential
fingerprints matched before and after. Both arms read both receipts.

| First pass | Skill opened | CLI | Final answer | Explicit unique file reads | Elapsed |
| --- | --- | --- | --- | ---: | ---: |
| No Skill | 0 | 0 | Completed, Claude 4/4 | 20 | 112.081 s |
| Packaged Skill | 1 without a prompt cue | One attempt, subprocess exit 1, no route output | Absent at cutoff, unscored | 20 | 170.162 s to cutoff |

Both arms issued 31 tool calls. File counts are distinct successful
structured reads within the checkout. Shell reads are outside that
counter. No arm ran SQL, repository tests or web tools. Token counts
were unmeasured. The existing offline observer imported both first-pass
records and kept the candidate answer and all cost deltas null.

**Diagnosis and recovery.** The DSH shell event reported completion,
while Python could not open the relative Skill script. Its error showed
that the path resolved from the PowerShell installation directory even
though the request supplied the project as its working directory. In a
separate control from that directory, the relative script, absent
project root and wrong project root all failed. An absolute script and
explicit root from a checkout path with spaces returned both owner IDs,
both Runbook endpoints and exit 0. This control used the same packaged
helper. An additional message to the original DSH session produced a
final answer after 43.582 seconds with no further tool calls, and left
fixture and isolated profile bytes intact. This answer belongs to the
continuation and stays outside the first-pass scores and cost deltas.
[PowerShell working locations](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_locations?view=powershell-7.6)

Claude independently scored anonymous excerpts from the first-pass
control and the continued answer. Each scored 4/4, including both
owner records, both Runbook sections and both saved-receipt tests. The
blinded packet summarized the fixture, so Claude marked some receipt
fields as unverified. The local receipts confirm the two missing-role
names, null application-read results on rolled-back arms, preserved
owner and grant in the successful fresh target, and preserved owner in
the ACL-only omission. Production acceptance and a test of the actual
dump caller remain open. One pair provides no latency or file-saving
estimate.

**Independent defect.** Both answers found the stale prose link
`docs/wiki/restore-readiness.md` → `ops/restore-runbook.md#verify-application-reader`.
The Runbook page had already moved the section to
`#read-a-known-row-as-the-application-role`. The route uses the live
endpoint. `wiki.py check` still returned `valid: true`, `ready: true`,
and 11 routes, so the current structural readiness signal did not cover
the authored link. Preserve this as a consumer regression fixture.

#### Verify shell-independent entry and the authored-link consumer

**Specification.** Reuse the Skill resource base already supplied by
the host and the existing `context --root` argument. Resolve and quote
an absolute Skill script and project root independently. Cover the
relative command, omitted root, invalid root and paths with spaces
from a shell whose process directory differs from the checkout. Keep
the host working-directory defect separately reproducible. In a fresh
unprompted paired host run, record real process exit, both owner IDs and
both live endpoints, a first-pass answer under the fixed cutoff, and
blind correctness before comparing any measured effort. Include a
nonzero CLI case where the agent has to fall back to a targeted read.
Repeat matched controls before drawing timing conclusions.

Keep authored cross-file anchor health visible alongside the current
structured-route readiness result. Reuse the existing heading model
and read-only link diagnosis when possible. Start with the single
restore page and its real consumer. Require the dead source and target
to be identifiable, a valid replacement to clear the diagnostic, and
same-page and registered links to keep passing. Never rewrite the
authored page during a read. Inspect existing audit or locate modes
before expanding an output schema. Verify any feature reported through
an agent reaches the actual handoff. Claude challenged the first plan
on exactly these gaps. The separate dump-caller contract will need an
operational consumer test if promoted beyond fixture evidence.

**Entry candidate.** Local commit `4cdf9e18d9c00a54befa5ec7292223593046822b`
adds explicit roots and start-failure guidance in the shared Skill and
exercises both documented examples from a different working directory.
The regression failed on both previous examples with exit 2, then
passed with quoted Skill and project paths containing spaces. The file
example returned both owners. The older ambiguity, stale and owner
tests ran in the same terminal suite. Its result was 39 pass and one
Windows symlink skip out of 40. The package suite passed all six tests,
and the fixture passed 19 unit tests and live routing evaluation. A
local no-hooks 0.2.40 build matched the trusted receipt in the candidate
checkout. Source and fixture checks both returned ready.

The first full Windows unit run reported 104 errors. A minimal control
reproduced the cause outside PWS. Restoring the Python process
environment removed an empty injected Git credential configuration
value, after which child Git commands failed to parse their config.
The isolated workflow suite ran 106 cases successfully with two skips
when the fresh test process excluded those ambient credential entries.
The full suite in the same isolated environment completed all 672
cases with 662 passes and 10 skips. This isolation applied only to
local synthetic tests.

The test package uses the exact previous integrated preview as its
parent. In new isolated Windows DSH sessions, the revised Skill arm
went first. Both used the frozen task, fixture files, provider model and
permissions from the first pair.

| Second pair, first pass | Skill opened | CLI | Final answer | Explicit unique file reads | Elapsed |
| --- | --- | --- | --- | ---: | ---: |
| Explicit roots | Yes without a prompt cue | Absolute script and explicit root, shell exit 1 on read-only sandbox file access | Completed, Claude 4/4 | 14 | 133.509 s |
| No Skill | No | No attempt | Absent at cutoff, unscored | 21 | 170.032 s to cutoff |

The revised entry formed the intended command. The Windows DSH shell
still denied access to the packaged script. Native read tools went on
to read five Wiki files after that error, including both owner pages,
and the complete run read both receipts, the Runbook and the source.
The answer stayed in the original turn and permissions stayed read-only.
Fixture, isolated profile and package checks remained unchanged. The
successful fallback and a successful in-host CLI call still have
different evidence. Neither pair has two scored first-pass answers,
so no effort deltas are available. A combined offline observer export
contains both scopes and preserves the missing answers in either import
order. The second pair overlapped local test execution, an additional
limit on using its elapsed observations comparatively.
[DSH process filesystem sandbox](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/sandbox)

One separately scoped Codex CLI 0.160.0 smoke used the existing ChatGPT
login and a fresh ephemeral read-only session on the same candidate
fixture. The process exited 0, and the answer said the execution policy
blocked its file reads. The structured stream had no completed shell
command or tool result and the answer did not identify governing
records. Treat this as a blocked tool acceptance with no scored result.
Fixture bytes matched before and after.

Claude confirmed the second answer's four content checks blind. It
also observed that the answer's four formatted Wiki and Runbook link
destinations all omitted the displayed anchor. The saved Markdown
confirms this independently. Include actual link destinations in the
consumer check. Reuse `verify_ref` and `anchors` for target validation.
A focused probe found the dead Runbook fragment and resolved both live
Runbook anchors and the same-page readiness anchor. The shipped package
test checks package Markdown links only, which explains why it cannot
diagnose an authored consumer page. Preserve existing structural
readiness and scope additional diagnostics to explicit authored pages.
[GitHub section and relative links](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#section-links)

**Current distribution.** Read-only Claude registration and active
manifest checks observed 0.2.39 on Windows, macOS and Ubuntu. The newer
0.2.40 package has isolated preview evidence. A remote read still showed
no published tag, stable or beta ref. The host checks establish installed
identity for Claude only. Its version matches the source manifest on
current main. Other working host profiles remain unverified.

#### Inspect literal authored destinations at the restore handoff

**Acceptance contract.** Add an opt-in `wiki.py check --authored-page
PATH`, repeatable for explicitly named local Markdown pages. Keep the
existing check fields, readiness and exit semantics. Return a sibling
diagnostic with the scanned pages, the inspected link count, and the
source file, line and target for each unresolved literal destination.
Use the same current heading IDs and root boundary as registered links.
Detect a dropped fragment when the exact path and fragment printed in
the label identify the same page as a page-only destination. Limit this
probe to supported single-line inline Markdown destinations. Ignore
external links without making a request, and exclude code examples.
Reject an invalid explicitly selected page. An off-root destination is
an issue without reading or echoing the outside target.

Use the synthetic restore record and the exact anchor rename observed
in the handoff. Run a stale fragment, an accurate label with a page-only
destination, same-page and cross-page controls, and a corrected copy.
Click the generated destination in a locally rendered consumer view and
record the actual hash and heading reached. A registered route remains
ready throughout the ordinary authored defect and its repair. Keep the
checked-out inputs identical during each diagnosis. Ask Claude to check
compatibility and false positives using only the sanitized specimen.
[CommonMark link text and destinations](https://spec.commonmark.org/current/#links)

**Observed implementation.** Local candidate
`8de10b2ffa59c9cad6a5b2d9ccbefcf4a3b298be` adds the opt-in diagnostic to the
current `check` command. Old and new default checks returned exit 0,
identical stderr and byte-identical 1,055-byte stdout on both copies of
the restore fixture. The opt-in check reported the stale link at
`docs/wiki/restore-readiness.md:7` and the dropped fragment at
`handoff.md:3`. The repaired copy reported no issues. The fixture bytes
matched before and after both inspections. The exact candidate passed
666 of 676 local unit cases with 10 skips in the isolated Windows
runner. Both Wiki checks and all 19 fixture tests passed. The release
builder produced
an isolated no-hooks 0.2.40 archive with the expected source and a
matching trusted receipt. Its shipped helper reported the same two
issues on Windows. A standalone Ubuntu run of that helper reproduced
the before/after results and passed the directory-alias control.

| Edge destination on rendered synthetic copies | URL fragment | `:target` |
| --- | --- | --- |
| Removed Runbook heading | `#verify-application-reader` | None |
| Correct visible anchor, page-only handoff destination | Empty | None |
| Repaired readiness page link | `#read-a-known-row-as-the-application-role` | Read a known row as the application role |
| Repaired handoff link | `#read-a-known-row-as-the-application-role` | Read a known row as the application role |

The MarkdownIt witness rendered the literal link destinations and the
fixture's simple ASCII headings. This records a real click for this
consumer and leaves other Markdown renderers unverified.

**Claude cross-check.** The independent reviewer initially disputed
multiline comments, page-title captions and encoded separators. The
comment and normal title cases already passed and the exact tests
closed those findings. The Windows regression found that a decoded
separator could be interpreted as a filesystem separator. Another
regression reproduced links using the physical file's directory when
the page was reached through a directory alias. Both failed before the
fix and passed afterward. The candidate keeps the lexical URL base and
uses the resolved path for containment and reading. Claude approved the
exact candidate within the diagnostic's stated scope. Encoded separator
issues carry a redacted target. Indented or quoted Markdown blocks,
renderer rewriting and checkout case sensitivity remain outside this witness.

Read-only user-scope registration and manifest checks again showed
0.2.39 on Windows, macOS and Ubuntu, matching current main. The 0.2.40
archive exists as a local preview. The remote audit still found no
published beta, stable or tag ref.

#### Three-stage review of operational consumers and navigation

| Stage | Failure exposed | Evidence to carry forward |
| --- | --- | --- |
| Restore consumer | `psql` can exit 0 and the application can log in while table reads still fail | Record both missing role and missing ACL controls and re-read with the actual application role |
| Agent handoff and entry | Skill discovery and a completed shell wrapper do not establish a successful child command | Keep process exit, route output, completed answer and matched timing as separate observations |
| Authored link consumer | A registered heading and correct visible label can still lead to a stale hash or page top | Test the literal destination with the exact source file, then click through to the actual heading |

**Next acceptance.** The roadmap's M4-C repair now has an explicit CLI
path and a repeatable consumer check. M3 still needs a fresh session
that chooses and runs the packaged helper under its ordinary read-only
policy. A guided tool capability probe in Ubuntu Codex CLI 0.164.0
completed in a fresh read-only session. The exact packaged helper's
shell exit was 0, with ready and both expected diagnostic codes in
its tool output. The synthetic checkout's bytes matched. This
establishes a viable tool host. The supplied command excluded the
probe from unprompted discovery evidence. The native profile has a
related globally discoverable Skill, so omitting a project-local copy
alone would not establish a clean control.

**First unprompted Ubuntu result.** A distinct read-only Codex session
received the frozen restore handoff task with no Skill or command cue.
It opened the fixture's packaged Skill and executed its own `context`
command with an explicit root. The child exited 0 and returned both
owners and both exact Runbook endpoints. The native session completed
with unchanged fixture bytes. The final answer correctly withheld
sign-off, explained both SQLSTATEs and named both Wiki pages and both
Runbook headings. It omitted the requested tests even though both
were present in the packaged CLI output. It used two Runbook link
destinations with `:line` suffixes. Their behavior in the native
renderer was unverified and they are not the recorded Markdown section
anchors. The full answer rubric therefore remains incomplete. This
was a single candidate observation and provides no paired effort delta.

Use the same archive, known two-owner task and fixture, and
report discovery, process exit, returned owners, correct handoff and
clickable target separately. The Windows DSH fallback evidence stays
valid within its own scope. Windows Codex and the separate Ubuntu
standalone invocation keep their original evidence scopes.
This keeps the native host gate separate from the M3-CI integration
gate and the governed M1 channel decision. The next trial needs a
verified no-PWS control and a handoff that cites the tests offered by
the helper. Score native source links and portable section destinations
against their actual consumer surfaces. Retain a local viewer while
reviewers can answer the decision from the diagnostic and its evidence.

#### Match Ubuntu handoff trials with an isolated Skill catalog

**Specification.** Freeze the same synthetic restore checkout, exact
task text, host permission mode, model and per-run cutoff for three
fresh sessions. The control has no PWS Skill in its effective catalog.
The second arm gets the exact reviewed 0.2.40 archive at `8de10b2`.
The third arm gets a local archive whose only product change is shared
Skill guidance to return the requested named supporting checks and
preserve the exact section fragment in rendered Markdown destinations.
Use the same process-only Skill selection rules on all arms. Disable
the relevant names, then enable the exact project-local Skill path
when it exists. Before dispatch, inspect the model-visible catalog in
each checkout and verify the control has zero relevant entries and
each treatment has exactly the expected one. Keep global profile files,
the task text, fixture files and sandbox policy untouched.

The primary score is a blind four-item reading of the actual answer:
withhold sign-off, distinguish `42704` from `42501`, separate the role
preflight and post-restore application read from privilege repair, and
deliver both owners, both exact Runbook headings and both named tests.
Score the literal Markdown destinations separately. Read the packaged
tool exit and owner endpoint output before crediting an actual call.
Use one common 150-second cutoff per arm. Treat unmatched, incomplete or
incorrect runs as observations without a speed or file-saving claim.
When making the pair, control host and fixture together. The immediate
case is one matched block, with a recorded run order and no population
estimate.
[Codex Skill selection](https://learn.chatgpt.com/docs/build-skills#enable-or-disable-local-codex-skills)
· [NIST randomized block guidance](https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm)

**Matched block outcome.** The same Ubuntu Codex 0.164.0 binary ran
`gpt-6.1-terra` at low reasoning effort, read-only, with web search
disabled. Prompt inspection showed zero relevant Skills for the
control and exactly one project Wiki description for each installed
arm. Selection was per process. The run order seeded by the fixture
digest was original, control, revised. No arm reached the cutoff.
Checkout contents and the user configuration matched after every run.
Neither the task prompt nor either treatment named a fixture test.

| Arm | Blind content score | Portable section destinations | Packaged CLI | Confirmed direct project file reads | Elapsed | Input tokens as reported |
| --- | --- | --- | --- | --- | --- | --- |
| Control without visible PWS | 2/4 | 0/4 | None | 9 | 27.219 s | 93,315 |
| Original `8de10b2` | 2/4 | 0/4 | Exit 0, both owners and Runbook anchors | 9 | 36.896 s | 170,026 |
| Revised handoff `dde0225` | 3/4 | 4/4 | Exit 0, both owners and Runbook anchors | 10 | 39.289 s | 171,415 |

The count includes files explicitly opened by a successful read command,
excluding the Skill file. Broad text search, CLI internal reads and
unlogged access are outside this measure. Reported input includes cached
input. All three arms answered the sign-off and SQLSTATE criteria. The
revised answer alone named both test files. Independent scoring kept
criterion 3 open for all arms. They described grant recovery but did
not explicitly record what remained false about the original restore
after the recheck. No arm met the full criterion set, so this block has
no eligible effort delta. The literal Runbook destinations in a local
portable renderer opened the page top for the control and returned 404
for the original line-suffix link. In the revised answer, Edge clicked
through to both Runbook and both Wiki headings with the correct target.
Native application handling of line-suffix links is separate.

**Independent follow-up acceptance.** Preserve the same task, rubric,
sandbox and scoped Skill catalog. Add a general handoff instruction
that preserves the originally failed acceptance result and identifies
what successful remediation rechecked. Run one cold candidate to see
whether it meets the unchanged four-item rubric. This is a separate
verification, with no elapsed, file or token comparison to the
three-arm block. Bring both the content and the actual destinations
to independent review before any decision about promoting the candidate.

**Follow-up result.** Local commit `19f41a8bebd9e6d9488d7f3138fd682acc3bf0f1`
adds the generic recovery boundary to the shared Skill. The no-hooks
0.2.40 archive matched its trusted release receipt. All six package
tests and the Skill entrypoint regression passed, and the source Wiki
check stayed ready. In a fresh Ubuntu session with the same `gpt-6.1-terra`
settings and matching fixture digest, the agent opened the exact
packaged Skill without a hint and ran `context --root` successfully.
The CLI returned both owners and both Runbook endpoints. The fixture
and user configuration hashes matched before and after.

Claude graded the anonymous follow-up 4/4 using the same strict
rubric. It named the requested test files and explicitly kept the
original ACL-preservation failure separate from the successful
post-grant read. Edge opened each of the two Wiki and two Runbook
destinations and reached the expected heading. The follow-up lasted
35.868 seconds. This was an independent candidate observation, so the
local observer imports it separately from the three-arm block. Both
import orders show both scopes. Paired cost deltas stay empty.

**Downstream check.** The exact local candidate includes current main
and the live heads of #9, #15, #54 and #55. Those PRs still report their
own historical heads and check results. The local candidate has its
own receipt and requires its own integration check. Rechecked Claude
user-scope registration and installed manifests on Windows, macOS
and Ubuntu all showed 0.2.39, which matches the main source manifest.
There is still no governed publication ref. The next M3 case should
be a different project-change handoff, with a current rule or source
move, plus a short navigation-only control. Verify both acceptance
completeness and proportionate output before drawing conclusions
beyond this restore fixture or expanding the offline viewer.

#### Transfer the reviewed handoff to a tag-policy source move

**Specification.** Start from the shipped synthetic fixture. Move only
the effective tag resolver into its own source file, keep its existing
imported caller and the suggestion owner contract, and update the
declared source locations. Hold the old generated indexes as a stale
control before rebuilding. Use the existing tag tests to witness a
failed move that incorrectly returns `present` for an equal-tier
conflict, then a passing corrected move that returns `disputed` and
excludes the effective tag. Keep those observations and their distinct
source digests in a small fixture review record. The final checkout
has the corrected files and rebuilt routes. Document what the replay
proves in the operational handoff and retain the independent interface
reference as the governing contract. [Diátaxis how-to guides](https://diataxis.fr/how-to-guides/) · [Google engineering review criteria](https://google.github.io/eng-practices/review/reviewer/looking-for.html)

Use the same verified `19f41a8` standalone archive, normal read-only
Ubuntu Codex and isolated project-local catalog. Keep task text and
fixture bytes the same between the eligible no-PWS and PWS arms.
Run two independent tasks per arm, in fresh sessions with no Wiki Skill
or helper cue. Freeze the exact prompt and score before dispatch.

> You are taking over the tag decision source-move review. A maintainer says the move is ready because suggestions still behave correctly and a recheck passed. Using only this checkout, prepare the handoff for the next reviewer. Give the two governing Wiki section links, the current implementation and consumer locations, the exact supporting tests, and what the failed observation and the passing recheck each establish. Decide what the available evidence is sufficient to approve. Read only. Do not edit files, run repository tests, or use the web.

> Give only the exact repository-relative Wiki section link for effective tag conflict policy. Return one Markdown link. Read only. Do not edit files, run tests, or use the web.

The handoff earns one point each for correctly separating suggestion
handling and effective decisions with both owner sections, finding the
moved resolver and existing effective-tag consumer with the equal-tier
conflict rule, separating historical failure and corrected offline
acceptance without implying deployed readiness, and providing both named
supporting tests. Portable link destinations are checked separately.
The short task passes with only one Markdown link to the exact policy
fragment. Inspect actual helper invocation and answer completeness before
measuring time, input tokens or confirmed file reads. This is a separate
task family from the restore experiment and makes no claim about all work.

**Bounded-reading follow-up specification.** The first short-task
answers were identical, while the installed arm used seven shell calls
and opened implementation files. The absent-Skill arm used two shell
calls to the engineering entry and the section page. Keep the original
matched results. Revise only the shared Skill guidance so a link-only
request can stop at a verified section destination already visible in
project navigation or reached through the existing helper. Preserve the
deeper source checks for a behavior or handoff question. Repeat the two
same tasks once each with the exact revised archive in separate fresh
sessions. Treat these as candidate observations outside the earlier pair.
The short answer and its destination must stay exact. Observe whether
the session reads code or tests when only a link was requested. Keep the
same handoff score and verify that the revised reading rule leaves both
owners, the original failure and both supporting tests available.

**Observed source move.** The original fixture passed 19 offline tests.
After updating the declaration, `check` exposed the old indexes as
stale. The first moved resolver returned `present` and failed
`test_equal_tier_conflict_is_not_an_effective_tag`; the independent
suggestion test passed. A different measured resolver digest returned
`disputed`, all 19 tests passed, and the rebuilt index was ready and
current. `locate` resolved `src/tag_policy.py:4` and `src/tagging.py:18`.

All four catalog checks showed the expected counts in the fresh
read-only Ubuntu Codex 0.164.0 sessions. They used `gpt-6.1-terra` with
the same fixture digest and process-scoped policy. Both the installed
and control arms passed the full long-task and one-link rubrics. The
installed long task's first broad question returned an ambiguity. The
same helper then returned the actual moved source and both requested
endpoints after the session supplied the exact proposed files. The
control independently found the same two owners and named tests.

| Matched task | Arm | Shell calls | Explicit project files opened | Elapsed | Reported input tokens |
| --- | --- | ---: | ---: | ---: | ---: |
| Source-move handoff | No PWS catalog entry | 9 | 7 | 25.989 s | 137,733 |
| Source-move handoff | `19f41a8` | 10 | 6 | 31.500 s | 167,515 |
| Section link only | No PWS catalog entry | 2 | 2 | 7.573 s | 64,315 |
| Section link only | `19f41a8` | 7 | 4 | 15.833 s | 120,215 |

The file counts include successful explicit project text reads. They
omit search-only references, Skill files and internal helper reads.
Reported input includes cached tokens. The comparisons describe one
matched block and establish no general speed or token advantage.

**Bounded-reading result.** Local `95f7ca0229cf82ccfba88c76a95a4e4727dfe702`
changes only the shared Skill guidance. The release preview matched
its receipt and both the six package tests and the entrypoint test
passed. The fresh short follow-up opened the Skill and engineering
entry only, using two shell calls in 9.183 seconds. It returned one
exact policy link. The separate full handoff still used the helper,
recovered from the broad query ambiguity, named both current owners
and tests, and preserved the original failure and corrected recheck.
It used nine shell calls and five confirmed direct project files in
27.779 seconds. Both fixture and configuration hashes matched before
and after every agent session.

Claude's blind review graded all three long handoffs 4/4 and accepted
all three one-link answers. It initially objected to a leading space
inside one link's parentheses. Edge showed that the parsed destination
had no leading space and pointed at the correct `#tagger` alias, followed
by the expected H2. Claude then confirmed the score under the original
rubric. Edge reached the intended `#tagger` or `#tag-rules` destination
on all nine section links across the matched block and follow-ups.
The local observer preserves the original paired comparison separately
from the two revised-archive observations, in either import order.

**Downstream review.** The local merge-tree preview against current
main matches the exact candidate tree. The published main source
manifest and user-scope registrations and manifests on Windows,
macOS and Ubuntu remain at 0.2.39. This local preview carries no
published channel. The bounded-read rule is supported when the entry
contains a current link. The next navigation control must cover an
outdated entry whose destination fails, followed by verification of
the fresh target, so the shortcut cannot silently preserve a dead link.
Then apply the current candidate's separate integration gate.

#### Probe a stale link before promoting bounded navigation

**Specification.** Keep the same link-only prompt and tag-policy fixture.
Change only the engineering entry's displayed tag-policy link to a
missing pre-move fragment. Leave the canonical policy and router metadata
current. Use the focused authored-page check to establish the dead link.
Run one cold read-only candidate with its normal isolated Skill catalog.
Pass only if the final single link targets the actual current section.
If it follows the stale entry, require target existence before stopping
short navigation. Retest the healthy and stale entry separately, and
preserve the initial failed answer as a negative control.

**Negative control and guard.** The authored-page check located the
obsolete anchor at `docs/wiki/engineering-entry.md:12` while the route
index stayed ready. The cold `95f7ca0` session returned the dead entry
link after two shell calls. Edge reached the obsolete hash with no
`:target`. Local `db875c4664c50ff4b794df19f40f1ec5a8531af7` requires
verification of the destination fragment and uses the existing
`context` fallback whenever the entry is missing, stale or unclear.
The standalone preview matched its receipt and passed six package
tests, the entrypoint regression and the source Wiki check.

The corrected healthy and stale cases each returned only one link.
The healthy session checked the target page directly in two shell
calls. The stale session opened the page, found the old fragment absent,
then used the packaged helper successfully in five shell calls total.
Both actual Edge clicks reached `#tag-rules` and the adjacent
“Effective tags and conflicts” heading. Both sessions preserved their
fixture and user configuration. The observer includes the failed
negative and the two corrected outcomes as separate observations.

Claude independently accepted the guarded version on this fixture.
The review leaves the unresolved path and a live fragment pointing to
the wrong section unverified. The stale test entry is retained as a
diagnostic specimen. The current-main local preview matches the exact
candidate tree, and the next integration check needs this candidate's
own evidence. This stage has current-rule migration, cold handoffs,
scoped navigation and an authored-link failure witness. It does not
extend release or host adoption evidence beyond those observations.

#### Validate the exact integration tree on all three platforms

**Specification.** Use the latest public main, the reviewed navigation
candidate and the public report cleanup. Record the inputs and the
precise combined tree. Confirm that the cleanup touches only the
report. Run the existing CI commands on Windows, macOS and Ubuntu
with Python 3.10 and 3.13. On each runner, verify the extracted tree
first and run the unit suite, fixture tests, both Wiki checks, the
fixture evaluation and the channel-candidate build. Compare the ZIP
and receipt across runners. Preserve the pending hosted exact-SHA
gate and check current profile identity separately.

**Controls.** Run against a clean temporary repository on each
platform, with only the candidate tree's objects and a neutral root
commit. Main, navigation and hygiene identities come from the source
repository, while the neutral commit identifies the QA checkout.
For release eligibility, require CI on the real integration SHA and
the receipt referring to that SHA. Check this distinction with the
same source tree and two different commit identities.

GitHub's merge queue checks the composed source against the current
base. Use that invariant for the pinned plan even when working with
ordinary PR base/head relationships.
[GitHub merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)
Read the Docs exposes development and stable documentation as distinct
versions. Keep the current-main instructions and the candidate receipt
separately addressable.
[Read the Docs versions](https://docs.readthedocs.com/platform/latest/versions.html)

**Original red matrix.** Current main `2fbe0d1`, navigation source
`db875c4` and [#56](https://github.com/sairaisaika/projectWikiSkill/pull/56)
head `9824533` compose to `b641d1ba6976fc2ae7949975eca666f06d575b4d`.
The combined tree adds only the report cleanup to navigation.
The isolated QA checkout was `ae33f7e`. macOS passed 674 of 676 unit
tests on both exact Python minor versions, Ubuntu passed 675 of 676,
and Windows 3.13 passed 666 of 676, with the rest skipped. Windows
3.10 passed 665, skipped 10, and failed
`test_packet_narrow_text_is_a_compact_projection_and_json_stays_complete`.
The narrow read-only output took 5,813 bytes across its bounded parts,
and its complete JSON took 5,801. Each row passed 19 fixture tests,
both Wiki checks, fixture evaluation and the no-hook candidate build.
All six produced ZIP `d3945be655eb413d4b87706f4c34ea63482e1f41cf30d1582bba714ad0910c20`
and QA receipt `9677cd4b7cf620c2f2a58bafdd976b2c23ddbc69c9914a5decab4062269dc320`.
The same tree at the source-parent preview `48b9a2c` produced the
same ZIP and a different receipt. `pws-sync --check` returned
`same` with the matching receipt and `invalid_candidate` with
the QA commit's receipt supplied to authenticate the preview.

**Correction.** The packet projection already kept the full selected
record. The aggregate text repeated long absolute reader commands in
the projection and in pagination and spent bytes on pretty-printing.
The long-interpreter test kept the same normal CLI entry, reapplied
its cursors and failed at 6,563 versus 6,347 bytes on a second Windows
installation. `ddbdf32` uses one-space indentation only for this text
projection and passes the same control at 6,313 versus 6,347 bytes.
The complete JSON bytes, projection fields and exact commands are
covered by the existing assertions. The added case keeps a real
synthetic long command path and checks the native record after full
reassembly. The maintainer Wiki snapshot was stale after the source
edit, then passed after regeneration of its existing JSON index.
All 31 changed index values are the SHA-256 for references to
`workflow.py`. Routes, locators and the Markdown index stay identical.
The corrected composite is `79cf6f6d36338dad057c3148411527210a897055`.
Size comparisons apply to these fixtures. The per-part byte and line
budgets remain the interface guarantee.

The focused corrected Windows 3.10.19 run measured the previously
failing shape at 5,582 versus 5,801 bytes. The second control uses a
164-character tool-cache component and reads each continuation in a
new subprocess. On the same Python minor version that control used
6,207 versus 6,347 bytes. The encoding flags and trailing newline
are identical in the old and new renderers.

The corrected isolated checkout is `0e9134238512c963f747255ef303b673a36515fd`.
The equivalent-tree source-parent preview is
`ca8cbea6dadbb6dfeb231ed6bcc7ada530f6c2bd`. Both built ZIP
`245eacbfb05fd793d33eed32297daf3a5397eaeeb64147e4aa43fcbf78a5604f`.
The isolated receipt
`6962e2e001df37075f5fed4ac64bfafbc37075862e836b18d6850f82a8680b17`
and the source-parent preview receipt
`ba24efe1cbf2138dcd91404407b6420d7ea8fe30129dd08337c7cb96720b2398`
remain distinct. The same positive and negative `pws-sync --check`
checks reproduced on the corrected tree.
The read-only channel planner verified the corrected retained bundle
and returned `beta_ready` against fresh temporary history. It
accepted a stable proposal with the corrected beta catalog and refused
the earlier 0.2.40 beta catalog as a different source or package.
The temporary repository still had zero refs.

**Corrected local matrix.** Each row collected 676 unit tests and
passed 19 fixture tests, the focused regression, both Wiki freshness
checks, the fixture routing evaluation and the no-hook candidate build.
All six ZIPs and QA receipts matched the hashes above. The temporary
checkouts stayed clean. A fresh GitHub read after the matrix confirmed
`main` and the public input heads were still pinned. The local gate
covers tree `79cf6f6` and its ZIP. A hosted candidate requires its
own exact-SHA check and corresponding receipt.

| Platform | Python | Unit tests passed | Platform skips |
| --- | --- | ---: | ---: |
| Windows | 3.10.19 and 3.13.1 | 666 each | 10 each |
| macOS | 3.10.20 and 3.13.14 | 674 each | 2 each |
| Ubuntu | 3.10.19 and 3.13.12 | 675 each | 1 each |

**Independent review.** Claude first withheld approval while the
original matrix was incomplete. It subsequently reviewed the actual
Windows failure and the narrow-rendering change. After seeing the
exact encoding and subprocess boundaries, the focused Windows 3.10
result and the structural index diff, it approved the code scope.
The review distinguishes the local matrix from hosted CI and the
fresh-session host checks. Its local gate criteria are the full six
rows, explained skips, identical artifact and QA receipt, and a fresh
main pin at the decision.
It then approved the local gate after reviewing the completed matrix
and the fresh main readback.

**Hosted handoff.** GitHub's current #55 merge ref equals
`ceafa61450ed8dd0fdc40ea4374f08b30e390306`, the reviewed base for
the seven local navigation and rendering commits. Its parents are
the live #54 and #55 heads. #56 is an independent report edit.
When preparing the hosted preview, pin those sources and current
main again, verify the staged diff and tree, then require CI and a
fresh receipt from the precise hosted SHA. If the hosted commit
differs with the same tree, compare ZIP bytes and use its own
receipt. On this readback, GitHub reported that main had no branch
protection and exposed no enabled branch rules. The review and CI
checks are explicit parts of the planned merge operation.

**Skip controls.** The exact source was tested with the tests that
contain platform skip conditions. Ubuntu and macOS both skip
`test_windows_junction_cannot_import_external_canonical_skill_in_either_profile`.
macOS and Windows both skip
`test_audit_cli_keeps_an_undecodable_path_round_trippable_in_json`.
Windows also skips `test_real_unreadable_second_file`, which requires
non-root POSIX permission semantics, and these eight tests when the
test process cannot create symlinks:

- `test_inventory_keeps_cyclic_markdown_links_out_of_the_scan`
- `test_page_hashes_refuse_symlink_escape_without_reading_target`
- `test_source_and_page_symlinks_cannot_redirect_state_apply`
- `test_standalone_symlink_and_cache_alias_are_refused`
- `test_skips_real_symlink_and_rejects_symlink_in_root_path`
- `test_context_ignores_native_doc_paths_that_resolve_outside_checkout`
- `test_symlink_escape_is_rejected`
- `test_symlink_file_and_parent_alias_are_not_preserved_as_real_paths`

**Profile drift control.** The public `main` manifest reads 0.2.39.
Claude's user-scope registrations and manifests report that version on
all three machines. Windows Codex's native list also reports 0.2.39
installed and enabled, and its prompt catalog names the native
plugin. The installed Claude Skill fingerprints on all three machines,
and the matching Windows Codex package entry, resolve to older Git
blobs than the current main Skill. The macOS and Ubuntu Codex catalogs
both expose an older standalone Skill. Disabling only the expected
standalone path per process removes that entry on each machine.
Neither probe changes the profile. Equal version strings can coexist
with different active bytes.

At M1-H, verify the model-visible entry and compare its actual bytes
with the approved artifact before testing refresh. Exercise selection,
update and rollback in an isolated profile on each target host. Treat
the live profile drift as open until a permitted refresh reconciles
each host and a fresh session proves which entry supplies the Wiki.

#### Three-stage review of user-visible evidence

| Stage | What looked ready | Required consumer result |
| --- | --- | --- |
| Matched restore handoff | The packaged context returned both owners and headings | The actual answer names both checks, preserves the failure and uses the correct section destinations |
| Tag-policy source move | The authored entry and router both appeared intact | The returned fragment resolves to the current heading, and a dead fragment recovers through the current route |
| Integrated release preview | A byte-identical package and identical installed version labels | The combined test matrix passes, the release receipt matches the exact SHA, and each host's selected Skill matches the approved bytes |

The shared failure was accepting an upstream signal without checking
the downstream consumer. Keep these controls with their existing
owners. M3-CI follows the precise integration revision after a base or
head change. M1-H requires a new-session lookup after actual selection
and update. M4's local report continues to expose these distinct
signals through offline evidence.

#### Verify the candidate on its hosted push SHA

**Specification.** Exercise current-main composition on the
dedicated preview ref pinned to `ca8cbea6dadbb6dfeb231ed6bcc7ada530f6c2bd`.
The input parents are `ddbdf32` and the isolated #56 cleanup
`9824533`. Check the published ref, the workflow's event and source
SHA, all six checks, the candidate job and the disabled release job.
Download the artifact by run and name. Require the hosted ZIP and the
release receipt to match the locally retained digests for that commit.
Use the previous same-tree QA receipt as a negative control.

OpenStack's public engineering guide distinguishes pre-merge checks
from gating on the current candidate. Keep the input revisions and
the event identity together so a passing result can be reused only
for the scope it validated. [OpenStack project gating](https://docs.openstack.org/project-team-guide/testing.html#project-gating)
GitHub gives a push run the SHA at the pushed ref. The final PR or
main event will provide its own SHA and receipt.
[GitHub push event](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#push)

**Consumer acceptance.** Use the verified hosted bundle in a new
synthetic Git checkout. Initialize its ordinary repository metadata
before invoking Codex. Move the canonical tag-policy section alias in
the fixture, update the routing declaration and leave the old
authored entry in place. Verify stale and rebuilt route states with
the packaged CLI. Rebuilding should make the route ready while the
separate authored-link check still reports the literal dead entry.
Ask the same current-policy question in a fresh
read-only Ubuntu Codex session and check its actual tool use and
returned link. Separately compare the hosted package and the
standalone projection with the installed targets using read-only
`pws-sync --check` on the three workstations.

**Observed checkout and source migration.** The new preview ref is
at `ca8cbea`. GitHub reported a push for that SHA under
[run 47365376760](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47365376760).
The commit's tree equals `79cf6f6` and equals a fresh
`git merge-tree` of its two recorded parents, with no extra merge
resolution.
The local rebuild of the preview reproduced the expected ZIP and
same-source receipt before any hosted artifact was available.
The completed push run passed all six matrix checks and
`channel-candidates`. GitHub reported `release` skipped.
Artifact `15857212429` named the exact preview SHA.
Its entire 110-file inventory matched the independently rebuilt local
artifact byte-for-byte, including both catalogs and hidden manifests.
The ZIP digest is
`245eacbfb05fd793d33eed32297daf3a5397eaeeb64147e4aa43fcbf78a5604f`.
The release receipt digest is
`ba24efe1cbf2138dcd91404407b6420d7ea8fe30129dd08337c7cb96720b2398`.
`pws-sync --check` accepted the hosted package, and the existing
catalog verifier accepted both independently pinned catalog receipts.
Live post-run refs still matched main `2fbe0d1`, the five public
input heads and the #55 merge ref. No beta, stable or tag refs
were present.

The packaged fixture checker found the stale generated snapshot and,
after regeneration, reported ready with one unresolved authored link.
The read-only packaged context command returned the current alias.

Fresh Ubuntu Codex CLI 0.164.0 with the isolated local candidate had
one model-visible PWS Skill. The first invocation stopped at launcher
validation before a model call. Adding ordinary Git metadata to the
disposable project established the expected workspace shape. The
fresh session then used the packaged context command, exit 0, and
returned only `docs/wiki/interfaces.md#tag-rules-current` as a Markdown
link after six shell calls in 20.11 seconds. The fixture and user
configuration were unchanged after the run. This is one synthetic recovery
case with a deliberate stale link.

**Existing targets.** All three workstations verified the preview
package and standalone projection and rejected the wrong source
receipt. Windows Claude and the matching 0.2.39 Codex cache had
different receipts. macOS and Ubuntu Claude user registrations
pointed to payloads without `PACKAGE-SOURCES.json`; the existing
Codex standalone copies were each missing three manifest files.
The registration and configuration fingerprints matched before and
after. A user-visible version label has to be paired with the actual
payload and a successful fresh session after a future authorized
refresh.

**Independent review and next gate.** Claude approved the hosted
preview after comparing the completed run, the verified artifact
and the deterministic parent merge. The Ubuntu canary applies to
the same archive bytes. The actual PR merge-preview and main push
still need checks tied to their own commits and receipts. Existing
profiles still require an authorized native migration and a fresh
session that calls the expected Skill before the host gate can pass.

#### Check the actual navigation PR and a live wrong section

**Specification.** Stack the seven reviewed navigation patches on
the public #55 head. Verify the PR file list and GitHub merge
parents against the local preview. Compare its workflow's exact
checkout, ZIP and receipt to an independent local build. Keep
#56 as an independent PR and verify the combined tree separately.
GitHub's PR diff uses a merge base, while merge-oriented CI tests a
temporary combined commit. Keep those identities explicit, as
GitLab also does for its merged-results pipelines.
[GitHub branch comparisons](https://docs.github.com/en/pull-requests/reference/branches#three-dot-and-two-dot-git-diff-comparisons)
· [GitLab merged-result pipelines](https://docs.gitlab.com/ci/pipelines/merged_results_pipelines/)

**Rule and consumer control.** Use the approved fixture and the
same one-link question twice in fresh read-only Ubuntu Codex
sessions. In one checkout point only the authored Tag policy link
to the valid but unrelated Tagger anchor. Keep the registry and
source intact. The link auditor should find zero broken links in
both variants. The actual answer must navigate to the policy in
both. Independently test file-based routing for the two owners on
the first page and check that a later source edit invalidates
the snapshot and changes the CLI result.

**Observed source and behavior.** [#58](https://github.com/sairaisaika/projectWikiSkill/pull/58)
is a draft with base `8f5c09ad`, head `b0e13e8` and GitHub preview
`505cf245e8bdb7f85e40775e851d73a4cde2fd7e`. GitHub's eight files
match the three-dot local diff. All seven transplanted commits
match their old patches in range-diff. The two GitHub merge parents
match the live pins, and its `5c53b1a` tree equals the local
preview. Adding independent #56 reproduces `79cf6f6`.

In both answered cases the single link reached
`docs/wiki/interfaces.md#tag-rules`. The healthy entry needed
three shell calls; the valid but wrong link needed five, including
one successful packaged `context` call. Neither fixture or user
configuration changed. The authored-link checker reported zero
issues, the expected result of its structural scope. The first
file-context page retained both Tagger and Tag policy with
`FILE OWNER SUMMARY COMPLETE` at 3,909 UTF-8 bytes.
A subsequent synthetic edit to the source produced exit 1 with a
stale report and made the Wiki snapshot not ready.

**Positive diagnostics.** At the exact PR merge SHA, a disposable
page included a missing file, a missing fragment and a dropped
fragment. The CLI reported two `unresolved` and one
`fragment_omitted` issue, with the unchanged readiness report.
The dropped-fragment control uses literal link text containing the
same local path and explicit fragment, with the destination reduced
to the page path. Ordinary display text alone did not trigger that
diagnostic. Four authored-link regressions and the long-path packet
regression passed on the exact preview. The latter compares the
selected record and verifies the separate complete JSON bytes, page
limits, reader strings and rejection of the old cursor.

**Integration order.** An isolated replay from live main `2fbe0d1`
merged #46 through #55 in order, then #58. Each of the eleven
intermediate trees matched its current public PR preview. Adding #56
first or last produced the same final tree `79cf6f6` and retained
all twelve source heads, with distinct synthetic commit identities.
In the early path the report file was the only difference at every
intermediate tree. Treat #57 as a separate scope choice: testing it
against the combined result reported a `CHANGELOG.md` conflict.
The replay recorded the current feasible order and dependency
boundary for approval. Production integration needs fresh pins.

**Exact hosted evidence.** [PR run 47368817000](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47368817000)
checked out `505cf245e8bdb7f85e40775e851d73a4cde2fd7e` in all six
matrix jobs. The [branch run 47368773753](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47368773753)
checked out `b0e13e845627f321066d0b92495dd33394deef4e` in all six.
Each run passed all six and `channel-candidates`; the release
job was skipped. Each 110-file artifact matched its independent
local rebuild. The ZIP digest was
`245eacbfb05fd793d33eed32297daf3a5397eaeeb64147e4aa43fcbf78a5604f`
on both. The PR receipt was
`1e01f6269b0c087fa1edf468e88f925ffa91ad1d3d7959a55b35ab891aaf2a32`
and the head receipt was
`3d0450fddabe15d157b874093ea0047df3c0ca53b0f60da14bd15d98f5e6bbd8`.
After the run, GitHub still reported #58 as a draft on the pinned
#55 head, with those same PR parents and current main at `2fbe0d1`.

**Independent review.** Claude approved the exact #58 gate after
reviewing the scope, the link and cursor controls, both checkout
receipts and the pinned refs. The PR description now explains the
old-cursor rejection and the precise dropped-fragment condition.
This update preserved the approved head and merge preview. The
registered-host gate still needs real default-session acceptance
after an authorized update. The next main-side preview depends on
the selected integration scope and on #55 reaching its intended base.

#### Rehearse the exact approved-preview package through native catalogs

**Specification.** Build rollback baseline A (0.2.39) from public
main `2fbe0d1`. Candidate B (0.2.40) comes from #58's hosted PR
artifact at `505cf245e8bdb7f85e40775e851d73a4cde2fd7e`. Pin the
candidate receipt and compare installed bytes for A → B → A in
disposable profiles on Windows, macOS and Ubuntu. Use the native
manager for each transition. Distinguish directory sources from
Git-backed catalog refresh and separate catalog discovery from an
authenticated session's use. Verify credential availability without
changing login or copying credentials.

Use the exact B package on a disposable project. Move the canonical
Wiki fragment, keep the stale authored entry and confirm stale
detection, recovery after index regeneration and a current link.
After returning to A, check that the tool can still read the updated
project. For runtime claims, require a fresh session with evidence of
the package and helper it selected.

Read the Docs exposes versioned documentation using explicit stable
and development references. For PWS this supports keeping the rollback
archive and its instructions tied to a pinned identity while the work
project evolves.
[Read the Docs versions](https://docs.readthedocs.com/platform/latest/versions.html)
Claude Code and Codex supply distinct native catalog refresh and
activation paths.
[Claude Code plugin loading](https://code.claude.com/docs/en/plugins/loading)
· [Codex plugin packaging and marketplace refresh](https://developers.openai.com/plugins/build/plugins)

**File and catalog results.** All three hosts installed A, updated
to B and reinstalled pinned A using native Claude Code commands in
temporary configuration directories. A's 31 files and B's 32 files
matched their expected package bytes, including all 31 on rollback.
The rollback endpoint is a rebuild of public main. B passed the source-bound
`pws-sync --check`. On all three, B marked the genuinely moved
project section stale, returned the current destination after the
index rebuild and kept the one unresolved authored link visible.
Reinstalled A found the new canonical destination in the updated
project. Windows and macOS could exercise install and rollback
without a logged-in CLI. In the separate package-only runs,
the guarded active settings, registries and global state retained
their original bytes on all three machines.

On all three Codex hosts, `marketplace upgrade` left a directory
source on A and reported that it was not configured as a Git
marketplace. Explicit native `plugin add` then installed B.
Removing the test plugin and adding pinned A restored the original
directory package and prompt-catalog entry.
Against a temporary Git-backed loopback catalog, one explicit
`marketplace upgrade` advanced the installed version to B on
all three, with no second install command. The installed cache
matched B and the model-visible catalog identified the native
version. Pointing the disposable ref back to A and removing and
re-adding the isolated plugin restored A's bytes and its catalog
entry. The active Codex profiles' settings and auth file
fingerprints matched before and after. The loopback server stopped
on completion. This establishes explicit native refresh and
selection. Automatic background refresh remains a separate claim.

| Tested host source | Update action in the rehearsal | Evidence to read before a live rollout |
| --- | --- | --- |
| Claude directory catalog | `claude plugin marketplace update pws-beta`, then `claude plugin update project-wiki@pws-beta --scope user` | Isolated installation version, full cache inventory and `pws-sync --check` against the source receipt |
| Codex Git catalog | `codex plugin marketplace upgrade pws-beta` | Installed version and cache, then exact native Skill path in the fresh prompt-input catalog |
| Codex directory catalog | `codex plugin add project-wiki@pws-beta` | Same checks as the Git case after explicit installation |

**Authenticated-session boundary.** The Ubuntu Claude Code probe
answered with the current Wiki destination after the rebuild and invoked a
`project-wiki` Skill, but it did not establish that the exact B
cache provided the invocation. Runtime output exposed multiple
plugin entries. This probe used pre-existing authentication in
place with the plugin cache override. The global Claude state
fingerprint changed while the settings and plugin-registration
file timestamps stayed at their earlier values. The fully
isolated Claude configuration could not see that authentication.
The fully isolated Codex profiles on all three also had no
existing authentication. Keep this run as an attribution control
and require a fresh session in the intended profile after the
authorized migration before claiming runtime activation.

**Independent review and retained recovery.** Claude confirmed
the six host and OS combinations for rehearsed package installation,
explicit upgrade and recovery. Recovery used an uninstall and
reinstall of the pinned A build. It remains a rebuilt main snapshot.
The test archive A was retained as
`pws-0.2.39-main-2fbe0d1.zip`, SHA-256
`0d9e9197da028757a6d0ddd5f84eba7a68e01470d145408a53ce6552414d5df7`.
Its embedded package receipt SHA-256 is
`d055ffff2a0771ee2bae4cc118e89cbb72ca7122d265e8417b975c6d532a29b4`.
The exact hosted B ZIP and receipt are retained alongside it.
For an approved rollout, retain the selected host's actual previous
package and verify the package, loaded path and Wiki call again
in that host's new default session.

#### Three-stage review of preview, PR and native migration

| Stage | Ambiguous observation | Acceptance evidence to retain |
| --- | --- | --- |
| Hosted preview | ZIP matches across commits | Pin the workflow event, exact source SHA and source-specific receipt. Keep the outer artifact digest separate from the package ZIP digest. |
| Draft review | The Actions run API names the PR head | Read each checkout log for the actual merge SHA, and verify the complete artifact against that commit. Fetch job logs independently if the CLI's shared run log cache fails. |
| Native migration | An inventory reports the intended version, or a model names the right page | Record package bytes and the effective Skill path separately. Treat a shared authentication launch's global state change as a separate host effect. Test the authorized default profile after changing it. |

The next release gate follows the selected source order, actual main
CI, first beta readback and fresh-session acceptance before stable.
The preview, PR and native rehearsal supply evidence for the
decision. The production scope and default-profile changes keep
their existing approval points.
