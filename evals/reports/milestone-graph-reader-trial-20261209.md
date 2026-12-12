# Reader trial of the roadmap's milestone dependency graph, 2026-12-09

Subject: the section [里程碑依赖图](../../docs/wiki/plan-history/reviews-and-retrospectives.md#里程碑依赖图) of the SDD
roadmap as it was on main `d7b914f`, and four revisions of its legend and labels made
during the trial. This is the last acceptance row of
[M4-W](../../docs/wiki/plan-history/reviews-and-retrospectives.md#m4-w-wiki-diagram-authoring): given one dependency
change, can a reader name the blocked work, the work that can continue, and the
condition for each recheck.

## Method

Each reader got the section as text (Mermaid source, node table, prose) followed by the
questions, and nothing else. Readers were fresh sessions with no tools beyond reading
that one file: Claude Sonnet and Claude Haiku as subagents, and GPT-5.4 through DSH.
The answer key was derived from the graph's edges and written before the first reader
ran. Keys for later scenarios were written before the round that first used them.
A control removed the Mermaid block and kept everything else.

Questions, as given:

- 情景一：正式 beta 的批准被推迟，M1-B 暂时无法完成。 1 哪些里程碑被卡住 2 哪些可以并行
  3 恢复后哪两个里程碑之间要回头复验、条件是什么 4 M1-V 的责任页面和下一步
- 情景二：M3 的宿主入口行为发生了变化。 5 哪些要重做或受下游影响 6 哪些不受影响
  7 触发哪些带条件的复验，方向和条件，M1 或 M1-H 是否因此要复验
- 情景三（第二轮加入）：M1-S 的 stable 晋级被撤回。 8 哪些要等待或重做 9 会不会触发 M3 复验
- 情景四（第四轮加入）：M4-D 被卡住，期间 M2 改了证据绑定。 10 哪些在等待 11 哪些重做、哪些复验
- 情景五（第五轮加入）：M3-CI 要换候选重做。 12 沿实线哪些等待或重做 13 触发哪条复验

Key, from the edges: 1 M1-V, M1-S, M1-H. 2 M2, M3, M3-CI, M4-W, M4-D and its branches.
3 M3-CI ⇢ M1-C when its candidate enters release. 4 the M1-V row. 5 M3-CI, M4-D and its
branches. 6 M2, M4-W and the M1 chain. 7 M3-CI ⇢ M1-C only; M1 and M1-H are not rechecked,
their dotted arrows point into M3. 8 M1-H. 9 only through M1-H ⇢ M3 when the loaded entry
changes. 10 M4-C, M4-V, M4-S. 11 redo M3 by the solid arrow M2 → M3, with M3's solid
downstream, and recheck M4-W by the dotted arrow M2 ⇢ M4-W whose condition is met. An answer
that left out M3 was scored wrong. 12 none. 13 M3-CI ⇢ M1-C.

## Versions

| Version | Change from the previous one |
|---|---|
| v1 | The section on main. Legend: "实线是前置结果或带条件的分支。虚线表示相邻工作在标注的改动发生时需要复验。" Dotted labels name a change without saying whose |
| v2 | Legend says a dotted arrow runs from the side that changes to the side that is rechecked and that arrows do not apply in reverse. Each dotted label names its subject, for example "M1 改了宿主入口或 Skill 行为时，复验 M3". A two-step reading note: follow outgoing solid arrows to the end, then the dotted arrows leaving those nodes |
| v3 | Reading note adds: when blocked work resumes, look for dotted arrows from work that kept moving into the waiting chain |
| v4 | That sentence names the blocked step, its upstream and its downstream instead of "the waiting chain" |
| v5 | Two solid labels reworded as dependencies: "M3 的联合验收用到 M2 的规则复核结果", "M4-D 复用 M3 的 CLI 和观察台证据" |

## Results

Wrong answers per run, by question number. "—" means a run with no wrong answer, and
"·" separates runs. The last two columns count answers over all runs in the row.

| Version | Questions | Claude Sonnet | Claude Haiku | GPT-5.4 runs | Answers | Wrong |
|---|---|---|---|---|---|---|
| v1 | 1–7 for Sonnet and the first GPT-5.4 run, 1–9 for the others | — | 3, 7 | 5, 6, 7 · 7 · 5, 6, 7 | 7 + 9 + 7 + 9 + 9 = 41 | 0 + 2 + 3 + 1 + 3 = 9 |
| v2 | 1–9 | 3 | 3 | — · — | 4 × 9 = 36 | 1 + 1 + 0 + 0 = 2 |
| v3 | 1–9 | — | — | — · 3 | 4 × 9 = 36 | 0 + 0 + 0 + 1 = 1 |
| v4 | 1–11 | — | — | 11 · 5, 6, 11 | 4 × 11 = 44 | 0 + 0 + 1 + 3 = 4 |
| v5 | 1–13 | not run | not run | 3 · 3, 11 · — | 3 × 13 = 39 | 1 + 2 + 0 = 3 |
| Control, no graph | 1–7 | 1 and 4 right; said the material was insufficient for most of the rest | not run | 4 right only, the rest guessed | not counted in the totals | |

Revised versions v2 to v5 together: 36 + 36 + 44 + 39 = 155 answers, 2 + 1 + 4 + 3 = 10
wrong. GPT-5.4 on v2 to v5: 18 + 18 + 22 + 39 = 97 answers, 0 + 1 + 4 + 3 = 8 wrong.
Question 11 was asked in v4 and v5. GPT-5.4 got it wrong in both v4 runs and in the second
of the three v5 runs, so it was right in 0 of 2 and then 2 of 3.

Totals: on the original section 32 of 41 answers were right. On the revised versions
145 of 155 were right; by reader, Sonnet 28 of 29, Haiku 28 of 29, GPT-5.4 89 of 97.

A third model family was added after the first report. Gemini, in its signed-in web app
at the default mode, got the v5 legend, reading note and graph without the node table,
so question 4 was not asked. One run: 12 of 12 right, including questions 3, 7 and 11.
This run is not in the totals above because its material was shorter.

By question:

- **Direction of a dotted arrow (question 7).** Original: right in 1 of 5 runs. The
  readers matched the scenario's words "宿主入口行为变了" to the label on M1 ⇢ M3 and
  reported that recheck as triggered, or said M1 had to be rechecked. Revised: right in
  15 of 15 runs. Two of those named the correct recheck and wrote "材料不足" on whether
  M1 is rechecked, without claiming it is.
- **Solid downstream of M3 (questions 5 and 6).** Original: GPT-5.4 missed M3 → M4-D in
  2 of 3 runs. Revised: missed once in 15 runs.
- **Recheck after a block is lifted (question 3).** Original: right in 4 of 5. The v2
  reading note made both Claude readers answer M1-H ⇢ M3 and miss M3-CI ⇢ M1-C, because
  the note only followed arrows leaving the blocked node. With the v3 sentence the Claude
  readers were right in 4 of 4. GPT-5.4 stayed unstable: right in 4 of 7 runs from v3 on.
- **A change at M2 (question 11).** Claude readers right in 2 of 2. GPT-5.4 right in 0 of 2
  with the original label and 2 of 3 with the reworded one. In the misses it answered
  with the dotted M2 ⇢ M4-W whose label repeats the scenario's words and did not walk
  the solid arrow.
- **Without the graph** neither reader could answer the dependency questions. One said
  so; the other guessed and was wrong.

## What changed in the roadmap

The v5 legend, reading note and labels are now the text of the section. The node table
gained a note that most rows predate the merge of the stacked pull requests on
2026-12-08, and six rows were checked against current main and marked with the date.

## Rendering

On GitHub the roadmap file (681 KB, 10,559 lines) renders, and the graph renders as one
Mermaid frame of 966 by 1919 pixels at a 1400 pixel wide window. Labels were legible and
no label was clipped in the part inspected. The graph is about two screens tall, so the
two ends of a long dotted arrow are not visible together.

## Limits

- Readers were language models reading Mermaid source. No human reader took the
  questions; the only human-style check was looking at the rendered page.
- Questions 1 to 9 were reused while the wording changed, so gains on them may partly
  fit the questions. Scenarios 4 and 5 were new when first used; scenario 4's question
  11 was then reused once.
- Two to four runs per cell. GPT-5.4 answers varied between runs on the same text.
- One graph, one page. The result says nothing yet about milestone graphs in other
  projects.
- The third model family is a single run on a shorter material without the node table.
- The control without the graph was two runs and is not in the totals.
- The rendered page was inspected in part: the frame size, and the labels in the
  middle third of the graph.
- The roadmap's remarks on Kubernetes and Rust come from reading one page of each and
  are context, not a result of this trial.

## Open option, not built

GPT-5.4's remaining misses come from matching a label to the scenario instead of walking
edges. A lookup table beside the graph ("when X changes: redo these, recheck these")
would turn the walk into a row lookup. It would also be a second statement of the same
dependencies that can drift from the graph unless a check compares the two.
