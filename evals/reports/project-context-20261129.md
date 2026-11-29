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
the project-local `project-wiki` Skill in both sessions. The old invocation
resolved to the old checkout and neither trace showed a PWS hook. Both fixture
worktrees remained clean. Plan mode wrote its usual notes outside the fixtures.

| Observed result | Old entry | New entry |
|---|---:|---:|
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
spontaneous use of the candidate entry. The other cases have deterministic
CLI coverage and are still unmeasured in Claude Code desktop sessions.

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
other PWS installations from appearing in the baseline. Check Skill visibility
out of band before scoring, and give the agent only the case prompt. The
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

```sh
python project-wiki/scripts/wiki.py eval --root evals/fixture-project --tasks evals/tasks.json > "<private-dir>/fixture.json"
python project-wiki/scripts/context_report.py --eval-result "<private-dir>/fixture.json" --records "<private-dir>/observations.json" --output "<private-dir>/new-report"
```

`--records` may be repeated. Omit both inputs for an empty report. A record
has `schema_version: 1`, `kind: paired_trial` or `observation`, `data_class`
(`synthetic`, `public` or `sanitized`), and `rows`. Each row has a short
`host`, `version` and `case` label. Paired rows use the same label for each
case and the `baseline`, `old` or `new` arm. Optional booleans cover eligibility,
invocation, correctness, page selection, evidence use, complete owners and
grep. Optional counts cover explicit unrelated reads, seconds and host-reported
input/output tokens. Include a reason from the report's closed vocabulary where
observed. A failed host probe can use `tool_blocked` with outcome fields
omitted. Counters that are unknown can be omitted or set to null. Use
`pages_applicable: false` or `evidence_applicable: false` for inapplicable controls.

Daily records may supply `date` and `maintenance` counts for `wiki_new`,
`wiki_revised`, `generated_index`, `wiki_stale`, and `pr_rounds`. Generated
index changes are counted separately from authored body revisions, and a
continuous day-by-day series appears only when supported by the input.
Keep any raw transcripts and worktree paths out of records. Imports from
`wiki.py eval` project only numerical fixture counts. No runtime collection
or upload is enabled by the CLI or the report.
