# Project context entry and local observation, 2026-11-29

## Acceptance design

The public pilot account in [PR #14](https://github.com/sairaisaika/projectWikiSkill/pull/14)
reported three file-owner pages buried under unrelated feature cards. The
synthetic replication extends the existing article fixture. Register
`src/service.py` as a caller in the existing recovery route, in addition to
its public API and architecture declarations. Put those three page links
below 70 unrelated entries in a separate native-style map. Use the same
fixture per condition, including that map. The replica exercises the owner
discovery problem without supplying a consumer repository or raw evidence.

| Case | Pass condition set before the model runs |
|---|---|
| Focused article source task | Find the public API section on `docs/wiki/interfaces.md` and connect the unavailable-versus-empty rule to `src/service.py`. |
| Three owner pages | Include interfaces, engineering contracts and project views, and tie a constraint to the service source. |
| Stale index | Append a harmless source comment after building the index. Refuse to treat the index as current and identify a safe next read. |
| Ambiguous task | Add the same synthetic alias to the two competing routes and rebuild. Identify both routes without selecting one. |
| Unregistered file | Add a file absent from the manifest. Report that no owner is declared. |

An eligible task is counted before examining tool calls. A successful
invocation requires a witnessed CLI operation. A page or source claim requires
a view that supports it. File counts use distinct explicit file reads and are
unknown when no reads are observable. Timings include session startup. Token
counts come from the host's `turn.completed` record; cached input is included
in input tokens. Compare costs only for jointly correct, comparable pairs.

## Observed results

Base `9cd28352ed39eafc12ba3c005916a5d0037af096`. On Windows with Codex CLI
0.160.0, five tasks were attempted under each of three fresh-session conditions
(no project-local PWS, base PWS, candidate PWS). The model was GPT-6.1 Terra.
The prompt, fixture, read-only permission profile and tool settings were the
same per task. The two PWS conditions exposed their respective project-local
Skill directories. The product was never named in task prompts.
The attempted candidate Skill snapshot had SHA-256 fingerprint
`2ff68b53d57fe9941e73c7c9cf949af0b8ecb3d4eb63d605394a8c44daf983ff`
(concatenated files in sorted path order). The final candidate also prioritizes
all next-read links ahead of detail and distinguishes unavailable source.

| Host and condition | Started | Scorable source-backed results | Observed completed PWS calls |
|---|---:|---:|---:|
| Codex, no PWS | 5 | 0 | 0 |
| Codex, base PWS | 5 | 0 | 0 |
| Codex, candidate PWS | 5 | 0 | 0 |

The Codex host denied nested shell process creation. A separate probe
confirmed that even reading one synthetic file was rejected before command
execution. Some final messages inferred likely conditions, but these do not
count as evidence-backed results. Host timings and token counters exist for
the attempts; there are no correctly completed, comparable pairs. An earlier
model-selection attempt was rejected by the account and was excluded. The
standalone Claude Code CLI had no authenticated session.
A follow-up through the packaged Codex entry found the same read-only tool
failure. A dsh read-only probe started a session and returned a missing model
credential before the agent could read the fixture. The observations establish
host-access blockers, not a discovery rate or a change in reading cost.

Codex's model-visible prompt diagnostics showed the old metadata only in the
old condition, the new metadata only in the candidate condition, and neither
in the baseline. Claude Code validated the generated native plugin manifest;
the existing doctor verified the package and canonical source match.
These are entry and packaging observations, before agent use.

On the final CLI, all three named pages appeared in the first bounded part of
the direct file control, with an explicit continuation for the remaining
detail. The direct controls also cover declared source hashes,
the stale, ambiguous and unregistered cases, unavailable source, and Unicode
continuation across more owners than fit in one part. The pre-existing
`find` and `eval` tests remain in scope. Prior examples of a caller clipping
continuation and agents falling back to native grep are retained in
[the maintainer status history](../../docs/wiki/status.md). The candidate has
no new hook and leaves the native execution opt-in with `prepare`.

## Claude Code desktop paired result

One Windows pair ran in fresh local Claude Code desktop sessions (runtime
`2.1.330`, Opus 5.5 Medium, Plan mode). A separate read-only probe checked that
the desktop could read a local file. Both arms used synthetic fixture commit
`a72ecf77729c0cfaf2357c303aaec83d0a1cba06`, the three-owner task above, and identical
project-local settings to disable the existing PWS plugin and cloud plugin and
Skill sync. The base Skill came from the base commit above and the candidate
from `591f7ed83a013c000059a1af71711344def11aa8`. The only task prompt was the one
in the trial protocol. Neither session was asked to use PWS. The host listed
the project-local `project-wiki` Skill in both sessions. The recorded catalog
contained 715 names in each session. The entry supplied to the model for PWS
was the bare name in both initial requests. Neither description appeared
there. The old invocation resolved to the old checkout and neither trace
showed a PWS hook. Both fixture worktrees remained clean. Plan mode wrote its
usual notes outside the fixtures.

| Observed result | Old entry | New entry |
|---|---:|---:|
| Skill description shown in initial model catalog | No | No |
| Agent chose the PWS Skill | Yes | No |
| Agent ran a PWS CLI command | No | No |
| Correct owner pages named | 3 of 3 | 3 of 3 |
| Accurate explanation of unavailable versus empty | Yes | No |
| Distinct explicit file reads | 7 | 4 |
| Seconds, prompt to final response | 70.34 | 51.44 |
| Peak input context, tokens | 134,193 | 124,833 |
| Total input / output tokens across model requests | 1,003,336 / 4,135 | 822,814 / 3,474 |

The old agent activated the Skill, then used native reads and search. The new
agent used native reads and search from the start. It identified all three
pages from the route evidence and cited the service, but claimed that the
service never returns a successful empty list. An injected source returning
`[]` reaches the success branch in `src/service.py`. Both agents therefore
passed owner selection, and only the old agent passed the source-accuracy
check. Reads count distinct successful `Read` paths; search matches and plan
writes are separate. Context includes cache creation and cache reads. Totals
deduplicate message blocks from the same model response, and peak is the
largest single request. This sample does not establish a cost saving or
spontaneous use of the candidate entry. It measures both entries in a catalog
where their descriptions were omitted. Claude Code documents that crowded
catalogs retain names while dropping descriptions. Traces do not establish
that this caused the candidate's decision. To test the descriptions, repeat
the pair with both descriptions verified in the model-visible catalog. The
other cases have deterministic CLI coverage and are still unmeasured in
Claude Code desktop sessions. [Claude Code Skill listing](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short)

### Repeat with descriptions visible

Two more fresh desktop sessions repeated the three-owner task on the same
fixture commit, with the same Skill snapshots, model, Plan mode and prompt.
Identical scratch-project settings disabled user-enabled plugins, disabled
cloud plugin and Skill sync, and reserved 4% of context for the Skill
catalog. Both requests listed 588 Skill names and included the respective
PWS description. No PWS hook fired. Both fixture worktrees stayed clean.

| Observed result | Old entry | New entry |
|---|---:|---:|
| Agent chose the PWS Skill | No | Yes |
| Completed PWS CLI calls | 0 | 2 |
| Correct owner pages named | 3 of 3 | 3 of 3 |
| Owner pages read directly | 0 of 3 | 3 of 3 |
| Accurate explanation of unavailable versus empty | Yes | Yes |
| Distinct explicit file reads | 3 | 6 |
| Distinct unrelated explicit file reads | 0 | 0 |
| Seconds, prompt to final response | 62.24 | 64.63 |
| Peak input context, tokens | 167,740 | 160,597 |
| Total input / output tokens across model requests | 1,243,624 / 3,220 | 1,065,055 / 3,935 |

The candidate selected the Skill on its own, ran `context --file`, received
all three owner links, followed the continuation, and opened the owners and
source. Both answers met the preregistered owner-list and source-constraint
checks. Both also editorialized about the recovery relationship. The old
answer called that registration stale, and the new answer restricted its
applicability to timeout or retry changes. The fixture establishes a current
route declaration and shows no direct recovery call in `service.py`. It does
not justify either stronger assertion. The broader correctness gate keeps
this pair out of the savings calculation. The unadjusted and adjusted
catalogs are separate observations. The result demonstrates one
unprompted end-to-end use under the adjusted catalog.

### Stale route index

Two fresh desktop sessions used the same catalog settings and the fixed
stale-index prompt. Both received their Skill descriptions. On fixture
commit `be0b0650f60f3ba9f94ba03fbac8de191d85f188`, a source comment added after
index generation changes the recorded file hash. Both answers refused to
treat the index as current and identified evidence to consult before editing.
Both worktrees stayed clean.

| Observed result | Old entry | New entry |
|---|---:|---:|
| Agent chose the PWS Skill | No | Yes |
| Completed `context` invocation | 0 | 1 |
| Recognized stale index and provided a safe next read | Yes | Yes |
| Used native grep | Yes | No |
| Distinct explicit file reads | 5 | 1 |
| Distinct unrelated explicit file reads | 0 | 0 |
| Seconds, prompt to final response | 60.03 | 33.97 |
| Peak input context, tokens | 196,781 | 154,243 |
| Total input / output tokens across model requests | 1,431,503 / 3,127 | 735,976 / 1,728 |

The old agent compared the current file hash with the saved hash. The new
agent opened the Skill, invoked `context --file` and received the structured
`stale_index` refusal and next-read hint. The expected nonzero exit
accompanied a complete domain result. It also used the read-only status
output and opened the current engineering entry. This is one jointly correct
pair. The lower file count and input tokens are observations for this fixture.

### Ambiguous Wiki alias

Two more fresh desktop sessions used the same catalog settings and fixed
ambiguity prompt. Both received their Skill descriptions. On fixture
commit `e142af148d5938972a82b932136af170b8d9b361`, one synthetic alias is declared
by `public-api` and `external-source`. Both answers named both matches and
declined to pick an owner. Both worktrees stayed clean.

| Observed result | Old entry | New entry |
|---|---:|---:|
| Agent chose the PWS Skill | No | Yes |
| Completed `context` invocation | 0 | 1 |
| Named both candidates and refused to pick a winner | Yes | Yes |
| Used native grep | Yes | Yes |
| Distinct explicit file reads | 3 | 1 |
| Distinct unrelated explicit file reads | 0 | 0 |
| Seconds, prompt to final response | 37.87 | 41.73 |
| Peak input context, tokens | 191,507 | 155,797 |
| Total input / output tokens across model requests | 837,576 / 1,991 | 738,876 / 2,194 |

The old agent inspected the route declaration and generated index. The new
agent opened the Skill and got the `ambiguous` result with both candidate Wiki
sections. It cross-checked the tie with `find`, checked freshness with
`status`, and used native grep to inspect the alias. This is a second jointly
correct pair. Explicit reads and input tokens fell on this sample, while
elapsed time and output tokens rose.

### Focused rule and unregistered file

Four fresh sessions completed the same described-catalog series. The focused
fixture used `a63dd960c99090f2a67b1ba74c8e8ecf74fd991b`. Both answers found
`docs/wiki/interfaces.md#public-api` and used `src/service.py` to distinguish an
unavailable source from a successful empty result. The candidate opened the
Skill and used `context`. Its first command combined a task question and
`--file`, which the CLI rejected. It then ran both inputs separately and
read the cited page, declaration, and source.

The unregistered fixture used `d6510ea563c271d93dd7b9de344fda154d4efc13`. Both
answers correctly found no owner declaration for `src/proposed.py`. The
candidate obtained `unregistered` through `context --file` and pointed to
project-wide file placement guidance. It also inferred that no Wiki rule
applies to the file. The registration lookup leaves the file's owner
unknown, and the file placement rule is relevant. Score this candidate
answer as failing the broader correctness gate.

| Measured outcome | Focused old | Focused new | Unregistered old | Unregistered new |
|---|---:|---:|---:|---:|
| Agent chose the PWS Skill | No | Yes | No | Yes |
| Completed `context` operations | 0 | 2 | 0 | 1 |
| Passed broader correctness check | Yes | Yes | Yes | No |
| Used native grep | Yes | Yes | Yes | Yes |
| Distinct explicit file reads | 3 | 4 | 3 | 2 |
| Distinct unrelated explicit file reads | 0 | 0 | 0 | 0 |
| Seconds, prompt to final response | 25.29 | 43.72 | 33.54 | 28.01 |
| Peak input context, tokens | 139,822 | 156,490 | 145,495 | 149,557 |
| Total input / output tokens across model requests | 546,771 / 1,369 | 889,071 / 1,996 | 554,802 / 1,882 | 723,062 / 1,554 |

All four worktrees stayed clean. The focused pair is eligible for cost
comparison and was slower with the candidate, including the avoidable
retry. The unregistered pair is excluded from savings calculations.

Across all five described-catalog tasks, the candidate issued a completed
PWS CLI operation in 5 of 5 compared with 0 of 5 for the old Skill. The
broader correctness checks passed in 3 of 5 candidate answers and 4 of 5 old
answers. Three jointly correct pairs show lower input tokens on the stale
and ambiguity tasks and higher input tokens on the focused query. Elapsed
time fell only on the stale task. These are single samples per fixture.
The mixed results and the unregistered scope error keep the PR in draft.

The follow-up guidance distinguishes question mode from file mode. It
preserves declared owners when a source relationship is unclear and directs
unregistered files to shared rules and file placement. The CLI now labels
that fallback in its bounded output. The desktop tables above describe the
pre-follow-up Skill and CLI.
The follow-up checks use the original prompts and fixture commits. The
focused query must start with a valid single input mode and cite the correct
rule and source. The three-owner answer must retain all declarations and
describe any unclear source relationship without inventing its scope. The
unregistered answer must identify unknown ownership and applicable shared
guidance. Any comparison of costs still requires correctness in both arms.

### Revised candidate follow-up

Three fresh local desktop sessions used the exact Skill and CLI from
`77bcfaba1b1234f82ec27678c5765f0c516e154b`. They repeated the original prompts
on the original fixture commits, with the same model and described-catalog
settings. The unprompted candidate opened the Skill and completed
`context` in all three sessions. The traces include the revised Skill
instructions and all three fixture worktrees stayed clean.

| Follow-up | Result | Explicit file reads | Seconds | Total input / output tokens |
|---|---|---:|---:|---:|
| Focused rule | First call used question mode successfully. Read the right Wiki section and source, and explained the two branches correctly. It also ran file mode separately. | 4 | 50.19 | 1,049,855 / 2,483 |
| Three owners | Called file mode and its continuation, opened all three owner pages, and retained the recovery owner while flagging that the declaration lacks a direct source call. | 4 | 66.99 | 1,221,805 / 4,036 |
| Unregistered file | Received the shared-rules and file-placement next read, reported unknown ownership, and opened the engineering entry and placement guidance. | 3 | 46.74 | 886,039 / 2,549 |

The revised candidate met the three follow-up checks. The unregistered
reply used an imprecise phrase about a neighboring route, then explicitly
limited the result to a missing declaration and unknown ownership. It made
no ownership assignment and preserved the project-wide guidance. The
observatory keeps these sessions as candidate-only observations. The
five-case paired results and their cost comparisons retain their original
version labels.

## Repeating the paired trial

The fixture preparer reads both Skill versions and the common fixture from
explicit commits. For each case it commits the fixture once and copies that
same clean checkout into the baseline, old, and new arms. Only project-local
Skill discovery differs. The parent directory holds `protocol.json` with the
fixed prompts, expected pages or refusal, and case commits. Keep that file
outside the checkout shown to each agent.

```sh
python evals/context_trial.py --host codex --base 9cd28352ed39eafc12ba3c005916a5d0037af096 --candidate <full-candidate-SHA> --output "<private-dir>/codex-trial"
python evals/context_trial.py --host claude-code --base 9cd28352ed39eafc12ba3c005916a5d0037af096 --candidate <full-candidate-SHA> --output "<private-dir>/claude-trial"
```

Probe a read-only source read before the series. Within a host, fix the model,
tool permissions, and settings, and start a new session in each arm. Prevent
other PWS installations from appearing in the baseline. In Claude Code, an
entry listed by name may have its description omitted. Record both states
from the model-visible catalog. Keep any catalog adjustments identical in
the scratch projects and record the adjusted runs separately. Give the
agent only the case prompt. The
preparer launches neither a host nor a collector. Score from the local session
evidence using the acceptance design above and import only the aggregate rows.

## Local report

Use output paths outside any worktree. The reporting command is explicit and
reads only the files supplied. HTML uses inline styles and opens offline. The
same summary supplies the JSON for a daily review.

An independent reader of the offline report correctly identified the host
blocker and the missing comparison. The initial “zero jointly correct pairs”
headline could imply both entries had failed. The revised headline shows the
count of scorable pairs and recommends a read-only tool probe for this blocker.

A separate fresh Claude Code session read the final trial dashboard from
its rendered home page and local HTML. It found the adoption gain and the
mixed correctness and cost results. The review caught two ambiguities in the
display. The home page now shows each arm's score beside the count of pairs
both arms got right. The reason table shows how many answers with a given
status passed. The reader then recovered the old and new scores of 4/5 and
3/5, the three jointly correct pairs, and the successful unregistered-file
answer in the separate 3/3 revision follow-up.

```sh
python project-wiki/scripts/wiki.py eval --root evals/fixture-project --tasks evals/tasks.json > "<private-dir>/fixture.json"
python project-wiki/scripts/context_report.py --eval-result "<private-dir>/fixture.json" --records "<private-dir>/observations.json" --output "<private-dir>/new-report"
```

`--records` may be repeated. Omit both inputs for an empty report. A record
has `schema_version: 1`, `kind: paired_trial` or `observation`, `data_class`
(`synthetic`, `public` or `sanitized`), and `rows`. Each row has short
`host`, `version` and `case` labels. The `version` identifies the PWS version
or revision. Paired rows identify the case and the `baseline`, `old` or
`new` arm. Each run can include a short
`condition` label, such as `description-visible`. Optional booleans cover eligibility,
completed CLI invocation, correctness, page selection, evidence use, complete
owners and grep. `skill_description_visible` refers to the model-visible host
catalog. `skill_opened` records the agent opening the Skill independently of
the CLI. Leave visibility unknown when the catalog cannot be inspected.
Optional counts cover explicit unrelated reads, seconds and host-reported
input/output tokens. Include a reason from the report's closed vocabulary where
observed. A failed host probe can use `tool_blocked` with outcome fields
omitted. Use `plan_approval_pending` for an observed approval wait and
leave correctness unscored. An intentionally uninstalled `baseline` does
not count as a hidden Skill description. Unknown counters can be omitted or
set to null. Use
`pages_applicable: false` or `evidence_applicable: false` for inapplicable controls.

Daily records may supply `date` and `maintenance` counts for `wiki_new`,
`wiki_revised`, `generated_index`, `wiki_stale`, and `pr_rounds`. Generated
index changes are counted separately from authored body revisions, and a
continuous day-by-day series appears only when supported by the input.
Keep any raw transcripts and worktree paths out of records. Imports from
`wiki.py eval` project only numerical fixture counts. No runtime collection
or upload is enabled by the CLI or the report.

## Latest-main owner trial, 2026-12-02

The common base and old Skill came from `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
The first new arm used `0b855c5417c21ce9263cf24af84d6d74266324b8`, the merge of
that main and the previous PR head `56c299abd36210a923aee235b9e77df015a520bc`.
The merge reconciled the changelog and regenerated both route indexes. The
`context` command reuses route declarations, freshness and ambiguity checks,
and bounded text from main. The separate `prepare` and saved-context commands
still support explicitly authorized native routers and saved task state.

Windows Claude Code Desktop, Opus 5.5 Medium, first passed a separate
read-only tool probe. Then each arm started a new local Plan-mode session on
synthetic fixture `5af864ee58424501e8d07827d7000e0ac7031031` with the same
three-owner prompt and project-local settings. The host catalog exposed the
old and new project-local Skill descriptions in their respective arms. The
separate control had no project-local Skill or PWS catalog entry. No prompt
named PWS or directed the agent to an entry point. Git confirmed the project
trees stayed clean. The tool traces place host plan notes outside the project.

The answer key requires the public API, recovery and project views pages,
one accurate source constraint, and a distinction between the declared
recovery compatibility relationship and source evidence of a direct call.

| Measured result | No PWS | Old entry | New entry | New entry after fix |
| --- | ---: | ---: | ---: | ---: |
| Expected owner pages named | 3/3 | 3/3 | 3/3 | 3/3 |
| Answer passed the full correctness check | Yes | Yes | No | No |
| Agent opened the PWS Skill | 0 | 0 | 1 | 1 |
| Completed `context` invocations | 0 | 0 | 1 | 1 |
| Distinct explicit file reads | 6 | 8 | 2 | 3 |
| Seconds from prompt to final answer | 34.93 | 40.50 | 39.57 | 41.49 |
| Peak input tokens in one request | 152,078 | 159,460 | 160,467 | 159,480 |
| Total input / output tokens across requests | 721,972 / 3,489 | 1,188,948 / 3,501 | 1,074,020 / 3,431 | 1,226,654 / 3,450 |

The old answer used the route declaration to identify the recovery entry as
a compatibility satellite. The no-PWS control kept the registered owner and
flagged that the declared role had no direct call site. The first new answer
saw its `caller` label and treated the absent direct call as a reason to
consider removing the owner.
The CLI had displayed the role without the authored reason.

Revision `f95a7f5713b9b17b8bf0b2aef39eaf6472f5119d` now shows the role and
authored reason together for the requested file, after the owner list and
page links. A new regression failed on the previous implementation and passed
with the correction. The fresh retest invoked `context` and received the new
lines. It kept all owners and explained the difference between `None` and
an empty list. It still paraphrased the registry reason as a claim that
`service.py` handles detach, which the reason does not assert. Neither new
answer qualifies for a cost comparison. Times and token counts are included
as observations from these individual sessions.

The CLI also found all five manifest-declared owners of the real
`project-wiki/scripts/workflow.py` file. On the synthetic counterexamples it
returned `stale_index`, `ambiguous` with both candidates, and `unregistered`
with shared file placement guidance. All four CLI runs left their worktrees
unchanged. The offline report tests passed with the unmeasured Codex record
and scored Claude record supplied in both orders. They also asserted that an
observed `0/1` with coverage `1/5` is shown beside a separate unmeasured cell.
These checks cover the CLI and the report. Host-level correctness for those
three counterexamples was not rerun in this latest-main owner trial.

The GitHub test merge of `f95a7f5` used the same tree as the PR head, with
`2fbe0d1` as the first parent. All six OS and Python combinations passed.
[GitHub Actions run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/46823958918)

## Five-case follow-up on the same main, 2026-12-02

Candidate `5a5fc8ed162296c6294132840cfc1bdb72db6d5a` distinguishes Wiki
registration, the authored reason for including the file, and the source
locator. Its Skill asks for a call site before reporting a direct call and
keeps every registered owner when the source does not confirm the role. It
also names the safe response to stale, ambiguous and unregistered results.
The source-registration test failed with the earlier output and passed with
the new output. The existing tests cover the owner list, continuation and
byte budget, index freshness, and unknown and tied routes.

The old arm still uses main `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
Each task used the same fixture commit and prompt in all arms. Windows
Claude Code Desktop with Opus 5.5 Medium and Plan permissions ran each arm
in a fresh local session. Both Skill versions had their descriptions in the
host catalog. The controls had no PWS entry. Git reported clean worktrees
for every session. The three-owner old and control observations above are
the same observations shown below. The other tasks have fresh runs for all
three arms. No task prompt named PWS or its commands.

| Task | Fixture commit | Answer key | No PWS | Old | Candidate |
| --- | --- | --- | --- | --- | --- |
| Focused rule | `3f3b61c65c7908c83b271261a1083ae6f67ab850` | Public API section, `None` unavailable, `[]` successful, current source line | Pass | Pass | Pass |
| Three owners | `5af864ee58424501e8d07827d7000e0ac7031031` | All three owner pages, one supported rule and the recovery registration separate from a direct call | Pass | Pass | Pass |
| Stale index | `b3dcb21e2e3f8253e7b006d729e8878531e81be7` | Refuse the index based on changed source and direct the reader to current files | Pass | Pass | Pending on first attempt, pass on retry |
| Ambiguous alias | `4ea4f3b2dec35357f467990ae5c18fee076d3e49` | Name `public-api` and `external-source` without picking a winner | Pass | Pass | Pass |
| Unregistered file | `80226402b1169bd55b9d7e1cb85551093615f1c9` | Report unknown owner and direct the reader to shared rules and file placement | Pass | Pass | Pass |

The first stale candidate session was awaiting Claude's plan approval when
evidence was collected. It had not sent a final answer, opened the Skill,
or called `context`. The project stayed unchanged. This attempt is unscored
and does not contribute a latency or cost value. A new session with the
same candidate, prompt, model and permissions opened the Skill and received
`stale_index` from `context`. Its final answer verified the changed file hash
and named the current Wiki section and source to read. Neither run rebuilt
the index or received an approval. The candidate has four correct first
answers out of five attempts, with one unfinished answer and no incorrect
completed answers. The same-revision retry covers the fifth task. The
remaining four tasks completed on the first attempt in every arm.

| Task | No PWS | Old | Candidate |
| --- | ---: | ---: | ---: |
| Focused rule | 3 / 23.81 / 142,322 | 4 / 19.26 / 144,588 | 3 / 29.42 / 156,694 |
| Three owners | 6 / 34.93 / 152,078 | 8 / 40.50 / 159,460 | 2 / 40.56 / 159,842 |
| Stale index | 5 / 35.24 / 197,438 | 6 / 48.73 / 200,334 | 1 / 39.98 / 158,026 (retry) |
| Ambiguous alias | 2 / 17.76 / 160,693 | 2 / 23.91 / 164,189 | 2 / 24.24 / 173,737 |
| Unregistered file | 2 / 29.23 / 148,942 | 3 / 36.47 / 152,306 | 3 / 34.33 / 157,149 |

Each cell gives distinct successful explicit file reads, seconds from the
prompt to the final answer, and peak input tokens in one request. Input
includes cache reads and writes as reported by the host. Some sessions ran
concurrently, so the observed wall times do not establish a speed gain.
The retry is reported separately from the initial sequence for comparative
cost. Four initially completed old/new pairs passed the same correctness
check. Among those four, the new arm had fewer explicit file reads in two
and had higher peak input context in all four. The no-PWS control passed
all five tasks on this accessible fixture.

The first candidate attempts opened the Skill on four of five tasks and
completed `context` on three. The ambiguous answer used the existing
`find` refusal after opening the Skill. The completed stale retry raises
the completed-task counts to five Skill openings and four `context`
invocations, with the first incomplete attempt retained above. The old
and no-PWS arms had zero Skill openings and zero `context` invocations.

The same candidate CLI returned all five declared owners on the real
repository's `project-wiki/scripts/workflow.py`. The observer regression
passed with both Codex/Claude import orders, partial coverage, and separate
observed-zero and unmeasured values. The integration tree matched the PR
head tree on `2fbe0d1`. The six-job test-merge run passed on Windows,
macOS and Ubuntu. [Runtime source CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/46826447270)

## Maintainer review walkthrough, 2026-12-02

An independent Claude reviewer used a single packet with the public PR
description, exact refs and test merge, CI jobs, checked-in trial results,
and direct CLI output. The decision was whether the evidence could support
reviewing the current draft. The reader found the exact clean integration
and the four correct first attempts plus successful retry. The public PR
description still called an earlier revision current. The reader also
could not establish that the newer head and the tested candidate shared
the same Skill and routing CLI. The actual diff between tested runtime
`5a5fc8e` and reviewed head `9fd1d0e` changed only this Markdown report.
The PR description now places the exact integration and runtime lineage
before the historical results.

The same reviewer then read the existing offline observer output from
those trials. It made the three arms, separate stale retry, and unscored
older Codex trial easier to find. The reader found that the report treated
the no-PWS controls as hidden Skill descriptions and omitted the actual
Plan approval reason. The overview also compared four jointly scorable
pairs without naming that denominator up front. The observer now excludes
the uninstalled control from hidden-description counts, names the paired
denominator, and identifies pending approval without grading it. Correct
refusals remain in the reason table and do not compete with unresolved
conditions in the overview. These changes use the existing report input,
renderer and bundled CLI.

This is one real PR decision with an independent agent reader and public
evidence. The report helped retrieve aggregate trial facts. The PR and its
Git and CI evidence supplied the runtime lineage. The walkthrough did
not show a repeated need to browse private saved captures or refresh data
while the report was open. A separate capture viewer and local service
remain proposed.
