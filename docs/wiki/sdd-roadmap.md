# PWS Spec-Driven Development Roadmap

研究基线为 2026-12-01 的公开 `main` `2fbe0d1`。本页是产品方向和规格草案，
交付状态以各项实际验收为准。[当前架构](architecture.md) · [已验证的版本和宿主](status.md)

## Product Direction

把 PWS 做成**既有仓库的规格与证据入口**。开发者和 agent 可以从任务或拟改文件出发，
找到全部责任页、有效规则、对应源码和检查。维护者可以看出哪些声明已经复核，
哪些因为改动需要重审，并能定位导致结论变化的证据。项目自己的 Wiki、规范文件、
源码和测试继续各自承担权威职责。PWS 复用原生入口、规则标识和审核记录，
对外共享同一 Skill 和 CLI。宿主安装、触发和信任由各自适配层负责。

| 使用者 | 要完成的任务 | 首次有用结果 |
|---|---|---|
| 第一次进入仓库的工程师或 agent | 在改动前找到所有相关规则和下一步该读哪段 | 给出责任页、规则和源码位置。旧证据、歧义、未登记都有明确结果 |
| 既有仓库的维护者或评审人 | 判断规则是否依然成立，定位漏掉的复核 | 一条声明能追到已复核版本、当前变化和对应检查 |
| 插件使用者或维护者 | 安装、验版本、升级、回退和报告问题 | 能知道实际加载的来源、版本和故障所在层，并用相同检查复验恢复 |

初期集中在两条路径。第一条是从任务到可信的下一步阅读。第二条是从改动到
需要重审的规则。完整生态由可安装、可诊断、可升级、可回退和可反馈构成。
自动生成需求、任务编排、常驻服务和迁移原生 Wiki 暂不进入交付范围。
观察台继续沿用[真实任务需求检查](architecture.md#validate-demand-before-implementation)。

## Research Findings

以下资料用于比较机制。它们没有验证 PWS 的用户需求或当前宿主兼容性。

| 对照 | 已有机制 | 对 PWS 规划的影响 |
|---|---|---|
| GitHub Spec Kit | 将需求、设计和任务分开，提供跨工件一致性检查 | 借用需求到验收的追踪。让 PWS 链接已有规范与源码，完整规格编排留在原工具。 [官方快速开始](https://github.github.com/spec-kit/quickstart.html) |
| OpenSpec | 已有系统的规范基线与本次变更增量分开，完成时归档 | 评审按变更过的规则和证据展开，保留原 owner 与历史。先尝试链接已有规范。 [官方概念](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md) |
| Kiro Bugfix Specs | 将错误行为、期望行为和应保留的行为写进同一缺陷规格 | 每个修复同时准备故障复现、恢复检查和兼容回归。 [官方缺陷规格](https://kiro.dev/docs/specs/bugfix-specs/) |
| Agent Skills | 元数据用于发现，技能正文及附加资源按需读取 | 保持 Skill 入口短。按任务定位细节和证据，单独检查宿主是否实际加载、agent 是否采用。 [格式规范](https://agentskills.io/specification#progressive-disclosure) |
| Doc Detective / Backstage TechDocs | 前者运行文档步骤的测试，后者呈现仓库中的文档 | 让 CLI 和测试产生证据。若以后需要看图，界面消费这些输出，避免重新判断规则和时效。 [测试工作方式](https://docs.doc-detective.com/docs/get-started/how-testing-works) · [TechDocs](https://backstage.io/docs/features/techdocs/) |
| Diagram Design | 先确定图要说明的关系，再选版式；检查重叠、裁切、连线和可访问性；重绘时列出合并、折叠和省略的内容 | 优先把这套方法用于 Wiki 正文的必画图。重绘会丢弃 Mermaid 点击目标，源码导航从 PWS 现有绑定生成。 [上游检查规范](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/SKILL.md#9-pre-output-checklist-taste-gate) · [Mermaid 导入规范](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/references/import-mermaid.md#step-1--extract-the-ir) |
| Swimm / docsync / DOCER | Swimm 在每个 PR 上把已有文档与该 PR 的代码改动比较，只在改动足够有影响时让检查失败，并且只看 PR 涉及的文件。docsync 按语法树而不是行范围判断哪些符号变了。DOCER 在 PR 评论里列出可能过期的引用 | 支持在 PR 上对照基线比较，而不是只看索引是否新鲜。据此把被引用的 Python 定义改为按语法树比较，注释和格式变化不再列出规则。这些来源多为产品介绍或小型项目，失败条件的细节没有核实。 [Swimm 集成说明](https://community.atlassian.com/t5/App-Central-articles/Get-a-Health-Score-amp-Auto-sync-Your-Docs-With-the-Swimm-and/ba-p/2135802) · [docsync](https://github.com/Alok650/docsync) · [DOCER 论文](https://arxiv.org/abs/2307.04291) |
| Claude Code / Codex | Claude Code 的更新取决于市场设置，Git 来源可固定版本。Codex 文档提供市场来源固定与刷新方式 | 两家走各自原生入口。同版本从同一源码生成。分别实测实际加载与回退，再给各宿主承诺。 [Claude 更新](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated) · [Claude 来源规范](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources) · [Codex 打包与市场](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli) |

公开需求给出优先级线索。试点中 agent 为查齐并列 owner 绕回人工搜索，推动了
短原生入口。实际文案任务需要找到受同一术语约束的全部位置，推动了 #17。
已有消费者的图表覆盖缺口支持渐进接入。当前 main 已提供未登记 Mermaid 的
字面匹配建议，建议本身仍是待审核线索。 [#14](https://github.com/sairaisaika/projectWikiSkill/pull/14) · [#16](https://github.com/sairaisaika/projectWikiSkill/issues/16) · [#17](https://github.com/sairaisaika/projectWikiSkill/pull/17) · [#10](https://github.com/sairaisaika/projectWikiSkill/issues/10)

优先修 #8 的规则证据漂移。最新 main 上，源码行为故意改错后，`find` 先拒绝旧索引。
`build` 后又能返回原规则，而契约测试仍失败。同锚点正文和只登记为测试的文件改动
也没有关掉当前查找入口。这些结果分别说明索引时效、声明复核和行为测试需要独立呈现。
 [#8](https://github.com/sairaisaika/projectWikiSkill/issues/8) · [基线复现记录](../../evals/reports/sdd-baseline-20261201.md)

#15 草案增加只读入口与离线观察台。基于 `2fbe0d1` 的 Claude 同题试验中，
无 PWS 和旧入口各答对 5/5，新入口首跑答对 4/5，过时索引一题停在 Plan
审批并于同条件重试答对。Codex 的早期试验因工具阻塞不可评分。一位独立
Claude 读者走查了真实的 #15 审查决定，发现测试版本与 PR head 的关联不显眼，
以及观察台把无插件对照误报为 Skill 描述缺失。已在原 PR 改正文案和报告。
真实用户对独立查看器或服务的需求仍待验证。
 [#15](https://github.com/sairaisaika/projectWikiSkill/pull/15) · [同题记录与走查](https://github.com/sairaisaika/projectWikiSkill/blob/feebbe5b9ad6094b88503591a65e16c33af0178e/evals/reports/project-context-20261129.md#five-case-follow-up-on-the-same-main-2026-12-02)

三个方向的取舍如下。选择应随真实试点证据调整。

| 方向 | 收益和代价 | 本轮判断 |
|---|---|---|
| 既有规格与证据的入口 | 利用项目现有规范和代码，直接验证已复现的漂移与查找问题。最早可从一条规则试起。 | 优先。 |
| 完整 SDD 编排 | 能覆盖需求写作到交付。会与已有工具交叠，同时扩大流程适配与迁移工作。 | 先做兼容链接，等真实项目提出缺口再评估。 |
| 可视化优先 | 适合反复浏览已采集的结果。视图的收益依赖采集准确，真实评审是否需要尚待确认。 | 保留可选草案。 |

## Requirements and Acceptance

所有条目均为 proposed。验收以能看到的输出或行为为准。
一条规范保留其 owner 和稳定引用。支持已有 Markdown 规范、Wiki 和测试，
首个切片用已经存在的规则标识或章节锚点。技术方案根据现有格式选最小实现。

| ID | 用户需要 | 满足规格的证据 |
|---|---|---|
| SDD-01 | 知道这次改动受哪些当前规则约束 | 用同一任务、同一文件列表验证保留所有并列 owner。输出规则、源码、下一步阅读和分页。索引过时、歧义、未登记、原生 Wiki-only 各有可复现结果。 |
| SDD-02 | 看出哪条已复核规则受现在的改动影响 | 规则正文、绑定实现或绑定测试之一变化时，明确标记 `needs_review`。重建索引后状态仍在。保留上次显式复核的修订与证据，以及当前可解析位置。 |
| SDD-03 | 看出为什么失败，以及如何恢复 | 只读入口给出发生层、可定位的原因、下一步和复验办法。错误、未观察、证据过时、语义未知分别报告。使用者能从一次真实故障走到恢复复验。 |
| SDD-04 | 看到插件真正加载和参与过工作 | 先做可用宿主的只读探针。配对用同样任务、源码、模型和权限，分开记录发现、调用、读取和答案正确率。每项附计数和未测原因。 |
| SDD-05 | 安装和回退的版本与可验证源码一致 | 同一源码提交和版本生成适配产物。干净配置中完成首次安装、新会话使用、升级、回退和重新核验。列明每个真实通过的 OS、宿主和版本。 |
| SDD-06 | 数据与项目边界受用户控制 | 干净或旧版无配置项目继续按已有 Skill-only 或原生路径工作。诊断只读，执行及 hook 信任要显式授权。采集默认关，仅本地，公开材料使用合成或脱敏结果。 |
| SDD-07 | 在 Wiki 正文看懂关键关系，并能从图追到工程证据 | 按 [M4-W](#m4-w-wiki-diagram-authoring) 验收一张已有时序图。人和 agent 能找到调用处、函数和测试，报告分开记录布局缺陷、绑定失效和行为待复核。试点通过后再用同样的方法验证里程碑图。 |

### 派生内容与第一手记录

源码、测试和 Git 历史是项目的原始记录。Wiki 里的内容按来源分两类验收。

| 类别 | 例子 | 验收 |
|---|---|---|
| 能从原始记录推出的内容 | 源码位置、调用关系、行号、生成索引、导出的报告 | 绑定到符号、测试或提交，原始记录变化时给出明确结果。删除后能由原始记录和手写清单重建。做不到的删掉，或改成指向原始记录的链接。 |
| 原始记录里没有的内容 | 设计取舍、被否决的方案、跨文件约束、适用边界 | 作为第一手记录留在责任页，写明依据、适用范围和复核日期。 |

第一类内容与原始记录不一致时以原始记录为准，并让不一致可见。交接文档和阶段总结属于
第一类，接手时回到提交、测试和原始运行记录核对。分类方法借自一则讨论对话记忆的视频，
其论点是原文是唯一真源，索引只负责排序并可随时重建。视频引用的三篇论文没有给出标题，
其中的数字未经核实。 [视频](https://www.bilibili.com/video/BV1GZ1UzoEVh/)

2026-12-08 逐段看完全片，读的是画面上的幻灯片和内嵌字幕，旁白没有逐句核对。
片中列出的五家做法与上表的分类一致，都不在原始记录之外另存一份事实：

| 片中所述做法 | 对 PWS 的含义 |
|---|---|
| Claude Code 弃用本地向量库，让模型用 grep 多轮搜原文 | `find` 给出位置后仍要读源码。入口的价值在于缩小第一轮搜索范围，按 Wiki 税衡量 |
| Codex CLI 不建全文索引也不用向量库，用轻量元数据排序并实时扫描原始会话文件 | 生成索引只做排序和定位，删除后可重建。已满足 |
| Amp 不建知识图谱，直接搜历史线程，并能按文件名反查修改过它的会话 | PWS 能从文件找到责任页和规则，找不到最近是哪次改动、为什么改。见未完成项 11 |
| Claude 网页版默认不预载记忆，需要时再搜历史对话 | 入口保持按需调用，不在会话开始时注入大段内容 |
| Cursor 不做摘要记忆层，长历史和工具日志落成文件后直接 grep | 交接和阶段总结只作索引用，结论回到提交、测试和运行记录核对 |

片中三条失败原因在本项目里各有对应：摘要丢推导过程对应规则正文不带依据；多出一份真值对应
重建索引后规则正文被原样带过；旧模型留下的二手摘要对应交接文档。前两条已由
[改动后的规则与图复核信号](#改动后的规则与图复核信号)处理到可见，第三条靠接手时回到原始记录核对。

### First Slice for Review Status

从 #8 的 `public-api / failure-not-empty` 开始，复用现有路由和权威章节。
当前定位与上次复核分开。先在 `find` 的只读结果中证明状态，再评估是否接自愿启用的
PR 检查。读者仍能打开当前责任页和源码，同时能看到规则待复核的提示。
先约束到受影响的规则，避免无关改动触发同样的结论。复核记录放在哪、采用何种指纹，
由实现前评审根据现有 owner 和兼容性确定。

| 条件 | 动作 | 预期结果 |
|---|---|---|
| 规则已有明确复核记录，证据一致 | 查该规则 | 显示已复核版本、当前位置和检查。运行验证状态仍按已有证据显示。 |
| 修改已绑定的正文、实现或测试之一 | 重建索引后再查 | 可找到当前位置，受影响的规则仍是 `needs_review`。对应行为回归保留失败证据。 |
| 只移动同一文件内可唯一定位且内容相同的实现，或只改邻近但未绑定的章节 | 重建后再查 | 位置更新，已复核状态保留。 |
| 源码或锚点缺失、重复，或复核证据无法读取 | 查该规则 | 给明确原因与下一步，保留能可信显示的历史证据。 |
| 维护者在当前证据上显式复核，认可规则更新或保持原文 | 保存并重读复核结果 | 新复核绑定到所审版本。保存前证据再次变化时，要求重新核验。 |
| 原生 Wiki-only 或已有仓库没有采用该规则复核功能 | 运行其已有入口 | 原有行为、输出兼容性和授权要求通过回归。 |

## Delivery Order

| 顺序 | 交付切片 | 继续推进的依据 |
|---|---|---|
| 1 | 可更新发行，先建立 stable / beta 和宿主更新入口 | 先在一个可用宿主走完干净配置的安装、更新、验版本和回退。开发 main、beta、stable 区分，发布版本对应不可变源码和产物。自动刷新、手动刷新和发布通知各有证据。 |
| 2 | 一条规则的可诊断复核闭环，先做 #8 的最小规格和负例 | 复现、修复和兼容检查覆盖上表。一次真实评审显示下一步可以找到，恢复可以复验。 |
| 3 | 收敛 #15 的入口指导和报告正确性，做真实任务验证 | 最新 main 精确候选无冲突、CI 通过。先用当前 CLI 跑一个真实任务，再做同题对照。新入口在旧入口已答对的任务上没有新增错误，且过时、歧义和漏归属都按预设评分。 |
| 4 | Wiki 正文图表、可选查看器和按需本地服务 | 正文图表先按 [M4-W](#m4-w-wiki-diagram-authoring) 验收，可与现有评审需求验证并行。查看器与服务仍以真实评审中的阻塞为依据，已有 CLI 或报告足以完成时优先改它们。 |

### Stage closeout

For each stage, keep the project Wiki reference comparison, exact change
and rollback case, source and test links, owner view, independent Claude
review, and host identity evidence together. Recheck downstream milestone
assumptions against the result before continuing. After three accepted
stages, compare recurring failure causes and make one shared improvement
where the evidence supports it. Count only stages with their stated
acceptance evidence. When reporting a live result, name the subject and
scope, identify the record or observation that supplies the result, and
show any missing proof in that same result. For a fragile proof, keep
a control where a nearby observation succeeds while the claim fails.
Match the observation to its target before counting it as a success.
Use the eligible comparison pair, the archive's exact source commit,
or the project's matching install record in the active profile as the
case requires. Keep a recently checked but ineligible result visible
with its own identity.
Installing, loading, and
using the Skill have separate evidence in the work-machine matrix.

### 里程碑依赖图

图用来决定先查哪条验收、哪些工作可以并行，以及改动后要复验哪里。
实线从前置指向依赖它的工作，标注是所需的结果或分支条件。虚线从发生改动的一方指向需要复验的一方，
标注写的是起点一方的改动。箭头不反向生效：指向某个里程碑的箭头，不会因为这个里程碑自己变了而触发。

某个里程碑变了或被卡住时这样读：先沿它发出的实线一直走到头，这些是要等待或重做的下游；
再看它和这些下游发出的虚线，标注的条件成立时复验箭头指向的一方；其余没有被走到的里程碑可以并行。
被卡住的工作恢复时，还要看这段时间里并行推进的里程碑有没有虚线指向被卡住的那一步、它的上游或它的下游，条件成立就在箭头指向的那一步复核。
按节点 ID 查下表的责任页和证据。 [Wiki 计划画法](../../project-wiki/references/page-status.md#milestone-dependency-graph)

```mermaid
flowchart TD
    M1["M1 发行与回退"]
    M1C{"M1-C 锁定候选与审批范围"}
    M1B["M1-B 首个 beta 候选与审批"]
    M1V["M1-V 正式 beta 加载与回退"]
    M1S["M1-S 同一产物晋级 stable"]
    M1H["M1-H 三台机器默认配置验收"]
    M2["M2 规则证据复核"]
    M3["M3 集成入口与宿主验收"]
    M3CI["M3-CI 远端集成检查"]
    M4W["M4-W Wiki 正文图表验收"]
    M4D{"M4-D 评审需求验证"}
    M4C["M4-C 修补现有 CLI"]
    M4V["M4-V 最小离线查看器"]
    M4S["M4-S 按需本地服务"]

    M2 -->|"M3 的联合验收用到 M2 的规则复核结果"| M3
    M1 -->|"核对两条候选的预览、产物和回退"| M1C
    M1C -->|"合入后核对实际 main 的 push CI 和回执"| M1B
    M1B -->|"读回已批准的 beta 提交"| M1V
    M1V -->|"实际加载与回退通过，保留原 ZIP"| M1S
    M1S -->|"授权按宿主选择正式渠道"| M1H
    M1 -.->|"M1 改了宿主入口或 Skill 行为时，复验 M3"| M3
    M1H -.->|"M1-H 实际加载的入口变了时，复验 M3"| M3
    M3 -->|"提交精确候选"| M3CI
    M3CI -.->|"M3-CI 的候选进入发行时，在 M1-C 复核托管预览和回执"| M1C
    M2 -.->|"M2 改了证据绑定或行为复核时，复验 M4-W"| M4W
    M3 -->|"M4-D 复用 M3 的 CLI 和观察台证据"| M4D
    M4D -->|"缺口可由 CLI 修复"| M4C
    M4D -->|"反复卡住且最小视图有效"| M4V
    M4V -->|"静态视图仍卡住重复刷新"| M4S
```

下表多数行写于 [#65](https://github.com/sairaisaika/projectWikiSkill/pull/65) 把 #19 到 #61 整条栈合入 main（2026-12-08，`bf382d5`）之前，行里提到的草稿 PR 现在都已合并或关闭。
带「2026-12-09 核对」的行已对照当前 main 更新；没有这个标记的行仍是合入前的记录，使用前先核对。

| ID | 回到 Wiki | 当前证据与下一步 |
|---|---|---|
| M1 | [插件生态计划](architecture.md#plan-for-a-diagnosable-plugin-ecosystem) · [Codex 宿主验收](#m1-codex-channel-selection-and-rollback) · [发布产物回执](#verified-ci-receipt-before-publication) · [三宿主候选横查](#review-three-host-acceptance-and-the-release-milestones) | 三台机器已通过临时配置的显式更新、回退与包核验。自动刷新和正式发行仍由各自验收覆盖。 [#19](https://github.com/sairaisaika/projectWikiSkill/pull/19) · [#23](https://github.com/sairaisaika/projectWikiSkill/pull/23) |
| M1-C | [原候选范围](release-approval-handoff.md#两个候选终点) · [#58 扩展组合](#check-the-actual-navigation-pr-and-a-live-wrong-section) · [#59 诊断跟进](#withhold-skill-attribution-when-claude-reports-competing-origins) · [实际审批点](release-approval-handoff.md#实际审批点) · [0.2.41 完整合入谱系](#verify-the-0241-release-against-original-pr-parents) · [保留 #15 独立审查的发行演练](#rehearse-distribution-with-the-observer-pr-held) | 原候选可停在 #51 或 #52。若选择扩展范围，另纳入 #53、#54、#55 和 #58。#59 是 #58 的可选后续，纳入时需新回执。扩展候选含 47 个已开 PR head，需要整体审批。独立发行候选含 11 个已开 PR head。按所选范围锁定预览树、合入后 main 的 CI、ZIP 和回执。#56 可单独先处理。 **2026-12-09 核对：** [#65](https://github.com/sairaisaika/projectWikiSkill/pull/65) 已把整条栈合入 main，候选范围不再需要在几个草稿 PR 之间选择，候选就是 main 上的某个提交。仍待做的是为首发选定这个提交，并锁定它的 push CI、ZIP 和回执。 |
| M1-B | [首发产物审核](#first-artifact-promotion-verification) · [首个 beta 写入回读](#first-beta-write-readback) · [#48 新产物验收](#preserve-byte-for-byte-installed-source-during-ordinary-wiki-reads) | #48 精确预览产物通过临时 Git 仓首次 beta 写入和回读，#49 文档产物保持同一包字节。正式首发等待批准合入后的 main 产物、回执和渠道写入。 **2026-12-09 核对：** 仓库没有发布、标签或渠道分支，首发仍在等批准，见[未完成项](#未完成项)第 5 项。 |
| M1-V | [实际审批点](release-approval-handoff.md#实际审批点) · [用户回退与渠道修复](release-approval-handoff.md#回退与渠道修复) · [0.2.41 三宿主验收](#review-three-host-acceptance-and-the-release-milestones) | 取得正式 beta 回执后，在授权的原生配置验证同一来源的加载、Wiki 使用和回退，再晋级 stable。现有 0.2.41 证据来自隔离 Git 市场。Windows 同会话验收已补齐。 |
| M1-S | [历史和并发](#compare-both-channel-heads-in-the-receiver) · [#48 同包晋级与保留回执](#preserve-byte-for-byte-installed-source-during-ordinary-wiki-reads) | #48 在临时仓按固定 beta 提交晋级到 stable，拒绝同版本的其他源码或产物。Windows、macOS、Ubuntu 的 Claude 隔离配置通过原生回退。正式写入等待授权和实际渠道回读。 |
| M1-H | [#58 原生迁移演练](#rehearse-the-exact-approved-preview-package-through-native-catalogs) · [#49 原生自动更新和重载](#verify-one-continuous-automatic-update-and-reload-path) · [#58 DSH 独立迁移](#rehearse-the-exact-preview-in-dsh-standalone) · [工作配置清点](#audit-the-three-working-profiles-before-migration) · [0.2.41 工作配置差距](#review-three-host-acceptance-and-the-release-milestones) | 保留既有三平台隔离验证、Windows DSH 独立路径和默认配置盘点。正式渠道获授权后，逐台比较实际启用的来源、版本和包字节，用真实新会话读 Wiki，并保留原版本回退记录。 |
| M2 | [规则复核验收](#m2-rule-review-and-recovery-trial) · [PWS 自身规则的真实改动](#pws-return-scope-source-coverage) | #9 单独对 main 的 CI 通过。使用 #36 的实际源码改动在 Windows、macOS、Ubuntu 复验规则绑定和恢复。Claude 独立复核了绑定范围及旧回执的处理。 [#9](https://github.com/sairaisaika/projectWikiSkill/pull/9) · [#36](https://github.com/sairaisaika/projectWikiSkill/pull/36) **2026-12-09 核对：** #9 和 #36 已合入。之后增加了过期时点名、对照基线树和图的回执，见[改动后的规则与图复核信号](#改动后的规则与图复核信号)和[图的回执](#图的回执)。这些改动按虚线触发了 M4-W 的复验，结果记在这两节。 |
| M3 | [混合范围宿主验收](#m3-mixed-context-host-trial) · [原生文档入口复验](#native-documentation-entry-recovery) · [精确引用与宿主预检](#verify-exact-native-source-and-test-references) · [批量引用与回答复验](#batch-exact-references-and-measure-answer-handoff) · [恢复交接三阶段横查](#three-stage-review-of-operational-consumers-and-navigation) | 旧版与集成候选在同一 Ubuntu Claude Code 宿主完成复测，保留并列 owner 和拒绝推断的证据。原六题结果见固定修订的 [阶段检查](https://github.com/sairaisaika/projectWikiSkill/blob/8dca4d5dd8baaa9718e79a3c191546021b775fd8/evals/reports/sdd-stage-checkpoint-20261202.md#claude-code-native-acceptance)。 |
| M3-CI | [维护与 CI](engineering-entry.md#maintenance) · [候选终点 CI](release-approval-handoff.md#两个候选终点) · [托管组合预览](#verify-the-candidate-on-its-hosted-push-sha) · [#58 精确 CI](#check-the-actual-navigation-pr-and-a-live-wrong-section) | [#15 原预览 CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47082245173) 在 `7ab1f9e` 通过六项矩阵。新导航与卫生组合 `ca8cbea` 已通过专用分支验证。#58 对 #55 的精确 PR 预览 `505cf24` 通过三平台六组测试与打包。选定范围合入实际 main 后检查对应的 push CI。 **2026-12-09 核对：** 整条栈已合入。此后每次合入都检查 main 的 push CI，以六项矩阵实际执行并通过为准，被平台取消而未执行的任务重跑后再判断。 |
| M4-W | [Wiki 正文画图试点](#m4-w-wiki-diagram-authoring) · [现有图表规范](../../project-wiki/references/diagram-framework.md) | 单条箭头试点见 [#63](https://github.com/sairaisaika/projectWikiSkill/pull/63)。调用边漂移可检测，阅读成本没有收益。 **2026-12-09 核对：** #63 已合入。本页里程碑图的读者验证见[里程碑图的读者验证](#里程碑图的读者验证)。真实仓库的调用边记录仍缺，见[未完成项](#未完成项)第 9 项。 |
| M4-D | [验证查看器需求](architecture.md#validate-demand-before-implementation) | 实际评审与两种交接规模的复刻均已有记录。确认新的评审决定是否仍卡在现有工具。 |
| M4-C | [保存的上下文视图](architecture.md#task-views) · [图表审计](#diagram-inventory-follow-up) · [改名后的图表范围](#distinguish-diagram-declarations-after-a-source-move) · [正文链接诊断](#inspect-literal-authored-destinations-at-the-restore-handoff) | 候选修订 `1f4da51` 已验证首屏同时给出 21 个 owner、来源和时效。[#36](https://github.com/sairaisaika/projectWikiSkill/pull/36) 让原路径和新路径进入收尾复核。[#50](https://github.com/sairaisaika/projectWikiSkill/pull/50) 让图表别名和标题使用同一审查范围，并保留旧路径的缺口。 |
| M4-V | [离线查看器交付验收](architecture.md#obs-1-release-readiness-acceptance) · [离线交接中的复核状态](#review-status-in-the-offline-handoff) | [#21](https://github.com/sairaisaika/projectWikiSkill/pull/21) at `8dca4d5` passed independent Claude review. All six [CI jobs](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47082298092) checked out preview `e58b5a6`, whose tree matches the stack on main `2fbe0d1`. |
| M4-S | [M4-S demand check](#m4-s-demand-check) and [浏览器接入与数据流](architecture.md#data-flow-and-evidence) | The #15 head change was handled with an explicit fresh capture. Further service work depends on observed demand beyond that workflow. |

例如修改 #9 的规则绑定时，从 M2 的验收入手，沿箭头复验 M3 的待复核题，
用新候选更新 M3-CI 的校验基线。M1 的候选发行可以并行。只有改动影响实际宿主
入口或 Skill 行为时，M1 才触发对应的 M3 宿主复验。

试验先找一个能正常跑工具的宿主。对同一题保留无 PWS、旧入口、新入口三组，
对每组固定源码、提示、模型和权限。负例覆盖多 owner、过时、歧义和未登记。
先看正确率以及每题是否新增错误，再看主动调用、读文件数和耗时。耗时与 token
比较限于双方都正确且口径相同的样本。一个真实任务支持产品取舍的初步判断，
更多任务才支持扩大结论。 [可参考的宿主评估方法](https://code.claude.com/docs/en/plugin-evals#the-no-plugin-baseline)

每次同题对照固定报告 **Wiki 税**：相对无 PWS 基线多读的文件数和 token，与正确率分开列。
多付的读取没有换来更少的错误时，按成本记录。2026-12-07 的重试时序图对照中，一次
GPT-5.4 会话多读三份路由文件，约 3 万输入 token，答案相同。四个 Claude 只读会话在两版
页面上各读 5 个文件。这个 fixture 的基线已贴近下限，后续对照要选基线还有余量的任务。

每次相关 PR 记录对应需求 ID、变更前后行为、保留行为和两种证据（自动化与真实任务，
缺项写明）。提交前查现有实现和 owner，合入前锁定 head 与 main 并检查精确合入树，
发布判断以该版本安装和使用证据为准。把复现样例与负责修复的层一起留下。
详细安装和诊断计划仍由[插件生态计划](architecture.md#plan-for-a-diagnosable-plugin-ecosystem)维护。

### 里程碑图的读者验证

**状态：2026-12-09 已用语言模型读者验证，部分通过。还没有人类读者作答。** 对应 SDD-07 和未完成项第 7 项，是 M4-W 验收表的最后一行。
完整记录见[读者测试报告](../../evals/reports/milestone-graph-reader-trial-20261209.md)。

做法：把上面这一节原样交给新开的只读会话，给出一次依赖变化，问哪些工作被卡住、哪些可以并行、
要按什么条件复验谁。标准答案先从图的箭头推出并写下，再让读者作答。读者是 Claude Sonnet、
Claude Haiku 和经 DSH 的 GPT-5.4。对照组拿到的材料去掉了图，其余不变。

| 观察 | 结果 |
|---|---|
| 去掉图 | 对照只有两次作答，两位读者都答不出依赖关系。一位说明材料不足，一位猜测并答错 |
| 原图，虚线的方向 | 5 次作答里 4 次读反：把情景里「宿主入口行为变了」对上 M1 到 M3 那条虚线的标注，当成触发了它，或认为 M1 要复验 |
| 改图例和虚线标注后 | 图例写明虚线从发生改动的一方指向要复验的一方、箭头不反向生效，每条虚线的标注写出主语。方向一题 15 次作答全部正确 |
| 加读图步骤后出现的退步 | 第一版步骤只沿被卡住的里程碑发出的箭头走，两位 Claude 读者因此漏掉了并行工作指回等待链的那条虚线。补一句后 Claude 读者 4 次全对 |
| 仍不稳定的地方 | 补上那一句之后，GPT-5.4 在「恢复后要复验谁」上 7 次对 4 次；在「M2 变了要重做 M3」上 5 次对 2 次。出错时它拿情景里的词去对标注，没有沿实线走 |
| 合计 | 原图 41 个答案对 32 个。修订后 155 个对 145 个，其中 Sonnet 29 对 28，Haiku 29 对 28，GPT-5.4 97 对 89 |
| 第三家模型 | 之后补了一次 Gemini：只给最终版的图例、读图步骤和图，不给责任表，所以不问第 4 题。12 题全对，含 GPT-5.4 不稳定的两类题。只有一次作答，不计入上面的合计 |

同时发现表的内容过时：多数行写于整条 PR 栈合入 main 之前，行里的草稿 PR 已全部合并或关闭。
已在表前注明，并把六行对照当前 main 更新、标上日期。别的项目也有同类问题：Kubernetes 社区的一个议题统计了约 133 个 KEP，只有 13 个标为已实现，其余停在更早的状态，尽管其中一些已经发布。Rust 的项目目标月报把没有汇报的目标直接写成「No detailed updates available.」。这里采用后一种做法：行内写核对日期，没写的行视为未核对。
[KEP 状态议题](https://github.com/kubernetes/community/issues/4000) ·
[Rust 项目目标 2025 年 9 月月报](https://blog.rust-lang.org/2025/11/19/Project-Goals-2025-September-Update/)

GitHub 上这张图能渲染，宽 966 像素时高约 1919 像素，约两屏，一条长虚线的两端不能同时看到。标注清晰，查看的部分没有被裁切。

限制：读者是语言模型，读的是 Mermaid 源码，没有人类读者作答。前九题在改措辞的过程中重复使用，
提高的部分可能有一部分是贴合了题目。每格只有二到四次作答，GPT-5.4 同一份材料两次作答会不同。只测了这一张图。

没有做的：在图旁加一张「某个里程碑变了，重做谁、复验谁」的查找表，能把沿箭头走变成查一行。
它是同一组依赖的第二份表述，没有检查对照时会与图不一致，所以先不加。

画法上的几条做法已写回[计划的画法规范](../../project-wiki/references/page-status.md#milestone-dependency-graph)，并注明来自这一次验证。

### M4-W Wiki diagram authoring

**状态：单条箭头试点已有实测，尚未满足推广条件。** Wiki 正文按现有规范画图。项目入口交代系统边界，
子系统交代入口与上下游，功能页按需要说明调用顺序、分支、状态和数据关系。
先写读者要回答的问题和场景边界，再选图型。正文 Mermaid 和现有路由承担语义与证据；
用 Diagram Design 的布局检查方法验证渲染质量。图太密时按场景拆分，注明省略范围，
保留并列 owner、关键分支和证据入口。离线 HTML/SVG 是正文验收后的可选交接输出。

**第一刀。** 在[公开重试时序图](../../evals/fixture-project/docs/wiki/engineering-contracts.md#recovery-sequence)
只绑定 `next_action → retry_delay`，复用 `recovery` 路由现有 `handler`、`delay` 两个
`source_ids` 和已登记的测试证据。读者从图中这条调用或紧邻的文本入口找到
[实际调用处和函数](../../evals/fixture-project/src/recovery.py)及
[重试契约测试](../../evals/fixture-project/tests/test_engineering_contracts.py)。
若 GitHub 的 Mermaid 渲染不能直接点击消息，图旁的标准 Markdown 链接要完成同一导航。
验收从实际渲染的 Wiki 页面出发，同时检查可读的标签、明确的箭头方向、裁切和重叠。

| 验收场景 | 可观察的通过条件 |
|---|---|
| 原图与改进后的正文图做同题对照 | 固定源码、题目和权限，在同一可用宿主用新会话测试 agent，并由读者独立打开正文验证。都能指出重试耗尽如何阻止发送，找准调用、函数和测试。先记录正确率及遗漏，再记录翻过的文件数和耗时。 |
| 仅移动行号，函数改名，实际行为变更 | 仅移动且代码相同，导航更新到新位置；旧符号因改名无法解析，明确报绑定失效；符号仍在但重试行为改变，显示待复核，并用契约测试保留差异证据。分别记录实际观察到的结果。 |
| 正文图与交接输出 | 先记录正文的渲染与证据检查。若试验离线导出，以已验证的正文和绑定生成，逐项核对关键关系、并列 owner 和证据入口，标明导出修订。 |
| 推广到本页里程碑图 | 时序试点通过后，从现有节点 ID 找到责任页和验收证据。用同一个依赖变更，让读者正确指出被卡住的工作、可并行项及沿哪个条件复验。保留实线前置与虚线复验的原有含义。 |

**2026-12-07 实测。** [#63](https://github.com/sairaisaika/projectWikiSkill/pull/63) 在公开
fixture 的重试时序图上声明 `next_action → retry_delay` 这一条调用边。

| 验收场景 | 观察到的结果 |
|---|---|
| 同题对照 | 原图和重画后的图都找对调用处、函数、测试和 attempt 2 的两个返回值。读文件数没有减少。 |
| 仅移动行号 | 重建后位置更新，调用行由 26 变为 28，测试通过。 |
| 函数改名 | 符号无法解析，`find` 对整个 Wiki 关闭，与原有行为一致。 |
| 行为改错 | 结构检查通过，只有契约测试失败。这一类仍由绑定的测试和规则复核负责。 |
| 调用挪进辅助函数或被替换 | `check` 失败并指名这条边，`find` 和 `build` 保持可用并标出未解析。只绑两个端点时这种改动没有任何信号。 |

缺一条边不关闭全 Wiki 的导航。GPT-5.4 和 Gemini 第一轮各自选择保留导航。第二轮都接受
由声明本身作为开关、普通 `check` 失败的做法。第二轮附带了提议方的理由，独立性弱于第一轮。
`find` 现在在责任路由上直接给出调用行。

托管 CI 的六项矩阵在 `ddb6e96` 全部通过，含三个系统上的 Python 3.10。改变缺边处理的
`094dec0` 的托管结果待确认。当时尚未完成：没有真实项目声明过调用边；里程碑依赖图未开始。里程碑依赖图已在 2026-12-09 用语言模型读者做过验证，部分通过，见[里程碑图的读者验证](#里程碑图的读者验证)。推广前先在基线还有余量的任务上复测阅读成本，并取得一个真实仓库的调用边记录。

### 改动后的规则与图复核信号

**状态：两步已于 2026-12-08 合入 main（`a631f5b`）。** 对应 SDD-02 和 SDD-07。起因是 2026-12-08 的独立周审计：
重建索引后 `check` 通过，规则正文被原样带过而 CI 看不到；被引用函数行为变了但调用还在时，
时序图没有被点名复核。两条的根因相同，都是信号只在索引过期那一刻存在。

| 步骤 | 做法 | 观察到的结果 |
|---|---|---|
| [#64](https://github.com/sairaisaika/projectWikiSkill/pull/64) 过期时点名 | 索引过期时和重建时，列出正文没变而所引用源文件变了的规则。整文件哈希，不存状态 | 合成 fixture 上独立审计的 5 个用例全部符合预期。重建并提交后清单消失。在本仓库上一次改动列出 6 条规则，逐条核对都仍成立 |
| [#66](https://github.com/sairaisaika/projectWikiSkill/pull/66) 对照基线树 | `check --base-root` 读入基线版本的检出，按解析后的定义比较规则和图所引用的源码，注释和格式不算变化，类型注释算，列出的条目使 `check` 失败 | 同一次改动列出 4 条：3 条经由确实改过的 `main`，1 条经由整文件比较的工作流文件。fixture 上把耗尽条件改到 5 次，点名规则和两张引用该函数的图，引用同文件另一函数的架构图不被点名 |

确认方式有三种：修订规则正文、为已启用回执的规则记录当前回执、编辑承载图的章节。
本仓库的 CI 先只报告不拦截。设计由 GPT-5.4 和 Gemini 对同一份中立问题各自独立作答后确定，
两者在三个问题上的选择一致。

合并前每个 PR 都满足三项：GPT-5.4 经 DSH 对最终提交的合并复审通过；GitHub 上合入预览的六项矩阵
全部实际执行并通过；合并后 main 的 CI 通过再处理下一个。两次合并复审第一轮都是不通过。#64 的理由
经实测不成立，但暴露出对应测试没有区分力，补强后复审通过。#66 的理由成立，是被引用定义里的类型注释
变化看不到，修复后复审通过。macOS 的任务多次被平台在未执行任何步骤时取消，这种情况重跑后再判断，
不计为通过。

图的回执已在[图的回执](#图的回执)补上。尚未解决：被引用定义的文档字符串或
装饰器变化仍会列出规则；被引用函数依赖的常量或辅助函数若未被引用则看不到；本仓库自己的规则
仍没有启用回执。除本仓库和合成 fixture 外没有真实项目跑过。

### 三步回顾

SDD-07 的调用边、SDD-02 的过期点名和基线对照是连续三步。回看重复出现的问题：

| 重复出现的问题 | 出现在 | 共同改进 |
|---|---|---|
| 「该报没报」的路径只有第二方复审才发现 | 三步都有：装饰器和默认参数里的调用被当作存在；清单过长时被截断且无法翻页；基线里一处无关缺陷让整条路由被跳过 | 每个检查类功能的复审问题里固定加一条：找出退出码为 0 而本该报告的路径。实现方自己的测试和变体检查没有替代这一步 |
| 只跑了部分检查就报告通过 | 交接来的试点只跑了三个测试文件，漏了过期的渲染回执；全量里保存的审计报告缺新字段 | 报告通过前跑工作流里的全部命令，不以改动涉及的测试文件代替 |
| 信号按整文件比较，过于宽泛 | 过期点名在本仓库一次列出全部引用该文件的规则 | 能取到两棵树时按符号文本比较。只有一份索引时接受粗粒度并写明 |
| 带着提议方理由的第二轮讨论容易得到一致 | 调用边缺失时的处理 | 设计取舍以各方第一轮独立作答为主要依据，第二轮单独标注 |
| 复审结论本身也会错 | #64 的合并复审把先判断再跳过的控制流读反 | 复审的每条理由先实测再处理。不成立的写明依据并请同一方对新提交重新复审，不由实现方自行判定通过 |
| 被取消而未执行的任务被算进结果 | #64 和 #66 的 macOS 任务各有一次未执行任何步骤即被取消 | 判断 CI 是否通过时看任务实际执行的步骤数，未执行的重跑 |

### 图的回执

**状态：已于 2026-12-09 合入 main（`9c01df4`），[#69](https://github.com/sairaisaika/projectWikiSkill/pull/69)。** 对应 SDD-02 和 SDD-07，是未完成项第 1 项。

被引用的函数变了、图经比较后仍然成立时，原先唯一的确认方式是编辑图所在的章节。
#66 的复审和 Gemini 都指出这会产生只为通过检查而做的改动。

| 问题 | 做法 |
|---|---|
| 图怎样记录核对过 | 有 `source_ids` 的图用 `"review": {}` 启用。`review ROUTE --diagram PATH --revision 完整提交` 记录该提交下图所在章节的 Mermaid 块和每个被引用源的指纹，与规则回执用同一套对照 Git 的校验 |
| 回执绑定什么 | Mermaid 块和被引用的源。章节里的说明文字不绑定，改一个错字不会让回执失效；图本身改了会失效 |
| 谁读回执 | `check --reviews` 在 `diagram_reviews` 里报告，有待复核的图时退出码为 1。`check --base-root` 不再列出回执当前有效的图。普通 `check` 不读 |
| 待复核的图是否关闭 `find` | 不关闭。`status`、`find`、`context` 显示它的状态和下一步，但不因此关闭或改变退出码。与调用边失效时的处理一致：一张过期的图不应让读者找不到负责的章节 |
| 什么情况拒绝记录 | 图没有 `source_ids`；章节里没有闭合的 Mermaid 块；所指提交里没有这项启用；声明的调用边当前无法解析 |

设计由 GPT-5.4 和 Gemini 对同一份问题各自独立作答。两者都选回执而不是手写的核对标记或维持现状，
都要求没有 `source_ids` 的图不能启用、无法解析的调用边要拦住记录。分歧在回执是否绑定图本身：
Gemini 主张只绑定源码，GPT-5.4 主张绑定 Mermaid 块而不绑定周围文字。取后者，因为只绑定源码时，
图在核对之后被改动，回执仍会显示已核对。

合并复审提出图待复核时 `status` 是否应返回失败。同样请两方独立作答：都认为 `find` 应保持可用并显示状态；GPT-5.4 主张 `status` 返回失败，给维护者一个仓库级信号，Gemini 主张不变。取不变，依据是 `status` 的退出码一直表示导航是否可用，同一份输出里有 `find_gate`，调用边失效时它也不返回失败。仓库级的把关由 `check --reviews` 承担。风险是待复核的图在 `status` 为绿时被当作可信，所以三个读取入口都显示状态和下一步。

网上找到的同类做法：[stalemaid](https://github.com/Attestrum/stalemaid) 要求图文件里有一行
`last_verified: 短提交号 日期`，被建模的代码在同一个 PR 里变了而图文件没变就失败，作者改这一行即算确认，
工具不核对这一行与内容是否相符。Swimm 的文档说它在每次提交时把文档里引用的代码片段与当前代码比较，
小改动自动同步，改动过大时标记为需要人工复核。两者都把「代码变了而文档没动」作为合并前的信号，
这与基线对照相同。PWS 的回执多做一步：记录的指纹要与所指提交里的内容相符。

验证：公开 fixture 的隔离副本加临时 Git 仓库，29 个用例。把实现逐处改坏的 28 个变体全部被这些用例发现。其中一个变体「绑定在所指提交之后改了仍可记录」最初没有被发现，补了用例。另在 fixture 上走了一遍完整循环：记录回执、被引用函数改变、过期点名、重建后基线对照点名、记录新回执、不再点名。

合并复审第一轮不通过，四条理由逐条实测。一条成立：`status` 看不到图的回执，对应的测试也没有。已补上 `status`、`find`、`context` 的显示和测试。一条不成立：复审方读代码认为刚启用的 `"review": {}` 会被拒绝，实测该写法被接受，把判断改坏成拒绝空对象时测试会失败。条件的写法已改得更直白。另一条说四个拒绝类用例在行为被移除后仍会通过，变体检查的结果相反。把实测数据交给复审方后，它撤回了不成立的两条。复审方的环境没有可写的临时目录，跑不了这些测试，第一轮结论来自读代码。

第二轮仍不通过，理由换了：`status` 在图待复核时退出码为 0（设计取舍，见上）；两个用例比名字弱（成立，已加强：「不关闭 find」的用例同时断言此刻 `check --reviews` 失败且 `find` 报告该图待复核，另一个并入 `status` 的用例）；仍然跑不了测试；路线图里关于工作环境的条目偏运维。最后一条是取舍：这些条目是本页要求记录的未完成项，不含机器、路径、主机或账号信息，保留。

第三轮仍不通过，指出契约写了而没有用例证明的行为：章节里没有闭合的 Mermaid 块时拒绝记录；启用了回执但没有 `source_ids` 的图在各入口如何报告。两条都成立，各补了用例，并补了整页声明的图绑定页内全部 Mermaid 块、回执所指提交不可用这两种情况。它另说 `context` 的用例没有断言退出码，该用例第二行就断言了退出码为 0。三轮下来的做法：送复审前先把契约页里每一句承诺对一遍用例，缺的先补。

第四轮通过，结论是可合并并带小项，没有发现图被错误地当作已核对的路径。它提到一处可能的回归：规则待复核时 `context --file` 的退出码。在 main 和该提交上用同一个规则回执 fixture 实测，两边都返回失败并标出待复核的规则，不是回归。两处测试小项在合入后补上：多个路由都有启用回执的图时 `check --reviews` 全部报告而 `find` 只报告自己路由的；「不关闭 find」的用例同时检查文本输出。

限制：回执说明有人在那份内容上运行过记录命令，不说明图画得对。回执依赖所指的提交在本地可用，
浅克隆的 CI 里已确认的图会再次被列出。本仓库的 Wiki 没有声明图，这项功能还没有在真实内容上用过。

### 让基线对照能够拦截：先缩小绑定

**状态：两步都已于 2026-12-09 合入 main，[#72](https://github.com/sairaisaika/projectWikiSkill/pull/72)（`ac1071b`）和 [#73](https://github.com/sairaisaika/projectWikiSkill/pull/73)（`4cbd53e`）。** 对应未完成项第 2 项。

用当前工具回放了 main 上最近九次合并。五次只改测试或文档，没有列出任何规则。四次改了 CLI，共列出 14 条：

| 列出的原因 | 条数 | 逐条核对的结果 |
|---|---|---|
| 只因为规则引用了整个 `main` 函数 | 9 | 正文都仍然成立。`main` 包含参数解析和十几个子命令的分发，加一个参数就算变了 |
| 被引用的函数这次确实改了行为，单独或与 `main` 一起 | 3 | 是该看的线索 |
| 规则引用了 CI 工作流文件里的一行，按整个文件比较 | 2 | 其中一条同时经由 `main` |

设计由 GPT-5.4 和 Gemini 对同一份问题各自独立作答，都选先缩小绑定再拦截，理由相同：
在这个命中率下直接拦截，只会让作者机械地补回执。两者都认为「从不执行」这类否定性的断言不该靠引用一个函数来证明，
应该落在测试上。Gemini 另外建议把重构和改 CI 分成两个 PR，并复核回执依赖不压缩合并这一条。
给 GPT-5.4 的题目里把第一类写成了 11 条，实际是 9 条，给 Gemini 的是改正后的数字，两者的选择相同。

第一步做了三件事：

- `wiki.py` 的 `main` 拆出 `build_parser`、`run_build`、`run_check`，行为不变。
- 「check 不改写索引，只有 build 写」改为引用 `run_check` 和 `run_build`。「重建的索引不等于复核」改为引用 `run_build`。
- 「记录的检查命令只当数据校验，从不执行」不再引用 `main`，保留做校验的 `resolve_route`，并新增测试：
  给每条路由记一条会留下标记文件的命令，把读取清单的子命令和 `locate` 都跑一遍，断言标记没有出现、启动的进程只有固定的 Git 查询。
  把实现改成用 shell 执行这条命令的一个变体会让测试失败。标记文件的检查不依赖用哪个接口启动进程。
  代价是：不再引用 `main` 之后，若有人在别的命令里加入执行而不改 `resolve_route`，基线对照不会点名这条规则，要靠这个测试拦住。

改绑之后在同一棵树上模拟五种典型改动：

| 改动 | 列出的规则 |
|---|---|
| 给解析器加一个参数 | 无 |
| 在 `main` 的分发里加一个分支 | 无 |
| 改 `run_check` 内部 | 「check 不改写索引」 |
| 改 `run_build` 内部 | 「check 不改写索引」和「重建的索引不等于复核」 |
| 改 `resolve_route` 内部 | 「检查命令从不执行」 |

这个 PR 自己仍会列出这三条规则，因为基线里它们引用的是 `main`，而 `main` 这次变了。三条正文逐条核对过，仍然成立。

没有做的：`workflow.py`、`lifecycle.py`、`edit_gate.py` 和 `plugin_doctor.py` 里另有四条规则引用各自的 `main` 或命令行入口，
九次合并里只在整条栈合入那一次被列出，先不动。非 Python 文件里的引用仍按整个文件比较。

第二步（[#73](https://github.com/sairaisaika/projectWikiSkill/pull/73)）改了本仓库的 CI：

- PR 上的基线对照不再放行失败。列出的规则或图要么在同一个 PR 里修订，要么记录回执。
- 新增一步 `check --root . --reviews`，要求已启用的回执保持有效。规则回执一旦过期会关闭该路由的 `find`，
  不拦的话 main 上的导航会悄悄关掉。
- 检出改为完整历史，因为回执要对照它所指的提交。三个平台的 CI 上 Git 都是 2.56.1，满足回执校验的要求。

这个 PR 自己就走了一遍确认流程：它改了工作流文件，引用该文件的两条规则被列出，分别是「check 不改写索引」和
「发布前要有同一次运行的候选任务以及回执和 ZIP 摘要」。逐条核对后两条都仍成立，于是为它们启用回执并记录在改动所在的提交上。
记录之后基线对照不再列出它们，`check --reviews` 通过，`status` 显示导航开放。这是本仓库第一次在自己的内容上使用规则回执。

回执的代价也量了一下：回执绑定规则的章节、被引用的源和测试文件。这两条规则绑定的三个测试文件，在最近 30 次进入 main 的提交里分别变过 5 次、3 次和 1 次。
它们绑定的章节各自变过几次没有单独统计。之后凡是改到这些内容的 PR 都要重新记录回执，一条命令加一次重建。
其余 40 条规则没有启用回执，被列出时靠修订正文或当场启用。合并必须用合并提交，压缩合并会让回执所指的提交不可达。

### 第二次三步回顾

路线图进入 main、三个环境更新到新 main、图的回执是接下来的三步。回看这三步里出过的错：

| 出过的错 | 出现在 | 改进 |
|---|---|---|
| 核对脚本读错了目录，报告内容不一致，实际一致 | 更新后脚本取宿主缓存里找到的第一个目录，那是上一个版本留下的 | 已安装内容以宿主自己的安装记录所指的目录为准，不在缓存里搜索 |
| 用户级安装是新的，但某个项目里生效的是旧的 | 一个项目级设置停用了当前的包，启用了另一来源的旧包 | 核对安装时列出每个作用域，包括项目级设置里的启用和停用，不只看用户级 |
| 版本号不变时宿主不更新 | 两个环境上执行更新命令都回答已是最新 | 见未完成项第 12 项。发版之前用卸载并重新安装，并比较内容 |
| 为了让复审通过去改复审方的提示词 | 路线图第五轮复审前加了一条判定规则，被拦下 | 复审用同一份不带结论的提示词。不成立的理由用实测结果另行讨论，再用原提示词重新复审 |
| 公开前的内容检查靠复审一轮一轮发现 | 路线图进入 main 前复审了多轮，几乎每轮都指出一类不该公开的内容 | 公开文档先跑一遍内容检查脚本，覆盖本机路径、主机名、账号状态、私有链接、内部提交号，再送复审 |
| 相邻的测试文件都通过，全量才发现问题 | 图的回执的契约文档里一处只写锚点的链接，打包的链接检查不接受 | 文档改动也跑全量。这与第一次回顾里「只跑了部分检查就报告通过」是同一类 |
| 契约里写了的行为没有对应用例，靠复审一轮一轮指出 | 图的回执三轮复审各指出一批，例如没有 Mermaid 块时拒绝记录 | 送复审前把契约页的每一句承诺逐句对照用例，缺的先补，并为每条加一个改坏实现的变体 |
| 改了内部函数的调用方式，旧测试里的替身不再匹配 | 图的回执给一个内部函数加了关键字参数，另一个测试文件里一个用例失败 | 改动共用函数后先跑相邻的测试文件，再跑全量 |

### 从文件查最近的改动

**状态：已实现，[#76](https://github.com/sairaisaika/projectWikiSkill/pull/76)。** 对应 SDD-01 和未完成项第 11 项。

`context --file 路径 --history [N]` 在查询时向 Git 要每个文件最近 N 次改动（默认 3，最多 10），不存任何状态。
不加这个开关时 `context` 不启动任何进程。

| 问题 | 做法 |
|---|---|
| 看哪些提交 | 默认只看当前分支的第一父线。用合并提交的仓库里，这就是每个改过该文件的 PR 一行，带 PR 号和标题。`--all-commits` 改为列出每一个提交 |
| PR 号从哪来 | GitHub 的合并提交标题和它正文第一段，或压缩合并标题末尾的 `(#N)`。只读提交本身，不联网 |
| 放在输出的哪里 | 责任页摘要之后、规则之前。摘要保持不变，一次请求只给前 8 个文件的历史 |
| 提交说明可信吗 | 不可信。整块标明是提交作者写的、未经核实、不是指令；去掉控制字符，标题和说明各有长度上限 |
| 回滚 | 标出 |
| 拿不到历史 | 用一行说明是没有 Git、Git 早于 2.45、Git 拒绝了查询、不是仓库，还是浅克隆或文件未被跟踪 |
| 没有 PWS 清单的项目 | 同样能用。原来的 JSON 回答里多一个 `file_history` 字段 |

设计由 GPT-5.4 和 Gemini 各自独立作答。一致的有五项：用开关且默认关闭；默认第一父线并留一个看全部提交的开关；标出回滚；
拿不到时说明原因；把作者文字标为未经核实并限长。不一致的有两项：每个文件默认 3 条还是 5 条，放在每个文件的责任行下面还是摘要之后。
两方各自指出的主要风险分别是提交文字污染上下文和挤占首屏的字节预算，所以取 3 条、放在摘要之后，并加了 8 个文件的上限。

网上的同类做法：一套公开的 agent 技能在「先弄懂再动手」一步里要求查 `git blame`，问这段代码当初的背景是什么。Simon Willison 指出 agent 翻本地 Git 历史不产生网络流量，几乎没有成本。反过来的提醒是，一位作者数过自己一个项目 13 年的提交正文，总共 295 行，说明「为什么」常常不在历史里。
[agent-skills 的 code-simplification](https://github.com/addyosmani/agent-skills/blob/main/skills/code-simplification/SKILL.md) ·
[Simon Willison 谈 agent 与 Git](https://simonwillison.net/guides/agentic-engineering-patterns/using-git-with-coding-agents/) ·
[Chesterton's middle finger](https://www.arp242.net/chestersons-finger.html)

验证：公开 fixture 的副本加一段合成的 Git 历史（一个合并提交、一个压缩式提交、一个回滚、一个直接提交），25 个用例。把实现逐处改坏的 27 个变体全部被这些用例和金丝雀测试发现，其中「去掉 8 个文件的上限」最初没有被发现，补了断言。变体检查在单独的副本上做。送审前自查时发现一处实际的问题：提交正文里夹带记录分隔符，可以伪造出一条带假提交号和假日期的改动记录。已改为用提交信息里不可能出现的空字符分隔，并校验提交号和日期的格式；伪造的文字现在只会作为那次真实提交的说明被引用。

合并复审第一轮的结论是可合并并带小项。两处成立并已改：安全选项被拒绝而 Git 并不旧时，原先也会说成「Git 太旧」，现在按版本号区分；折行的尾注原先只去掉第一行，现在整段尾注一起去掉，而带冒号的正文不再被误删。它另认为合并提交的标题取法与说明不符，实际取法是编号取自标题行、标题取自正文第一段，说明的措辞已写清。
在本仓库的真实历史上，`wiki.py` 的最近改动列出的是 #72 和 #69 及其标题。在一个没有 PWS 清单的真实私有项目上只读试了一次：
4 个文件用时不到半秒，列出的 6 次改动都带 PR 号和标题，5 次有说明，工作区没有变化。

限制：提交只说作者写下的内容，可能很薄，也可能是错的。看全部提交时 Git 会略去合并提交，PR 号只在提交标题自带时才有。
需要 Git 2.45 或更新。改名前的历史没有跟踪。

### 真实项目上的一次回放

**状态：2026-12-09 做了一次，[#77](https://github.com/sairaisaika/projectWikiSkill/pull/77)。** 对应 SDD-01、SDD-02、SDD-07 和未完成项第 8、9 项。

对象是一个处于快速开发期的私有 Python 项目，当天有 8 次合并。全程在克隆出来的副本上做，原仓库没有改动，
这里只记数字，不记它的内容。评分项用的是项目所有者给的三条：是否真的省 token，是否不用猜就能找到对的地方，
是否能预防和发现过时的 Wiki 位置。

做法：取它正在开发的一块（最终约 1800 行，当天从 6 个模块长到 14 个）。在第一次合并之后的代码上，
让一个 agent 读规格和代码起草规则，再生成 PWS 清单；然后把后面 7 次合并逐个回放，每次与前一次做基线对照；
最后让另一个 agent 在最终代码上逐条核对这些规则是否仍然成立。

| 评分项 | 观察到的结果 |
|---|---|
| 接入成本 | 一个 agent 用约 2 分钟起草了 12 条规则，绑定 13 个函数或方法，另有 3 条调用边。生成的清单第一次就通过审计 |
| 发现过时的位置 | 7 次合并里 2 次有点名，共 5 条规则、2 次图。逐条对照当次的代码改动：1 条规则的正文确实要改，被引用的函数新增了规则列举之外的拒绝条件；2 条是规则所说的行为真的变了而正文仍然成立；2 条是与规则无关的内部改动。2 次图的点名都不需要改，调用关系没有变 |
| 有没有漏报 | 独立核对的结论是 12 条里 11 条仍成立、1 条已不完整，正是被点名并判为要改的那一条。没有规则因为未被引用的辅助代码而失效。3 条调用边到最后都仍能解析 |
| 新代码 | 另外 5 次合并没有点名任何东西，这是对的，因为被引用的函数没有变。但 7 次合并一共新增约 1300 行、8 个模块，其中没有点名的 5 次新增约 1000 行、4 个模块，全都没有规则覆盖，基线对照对此没有任何提示 |
| 是否省 token | 没有测出来。三道题、有无 Wiki 各一次、同一模型：两组全部答对；token 用量 9.13 万对 9.06 万，相差不到 2%；工具调用平均 3.3 次对 2.3 次；用时 18.7 秒对 23.3 秒。题目里直接点了模块和函数名，不带 Wiki 也是一搜就中。带 Wiki 的一次在题目之外多说了一句与代码不符的话 |
| 不用猜就能找到 | 换成不出现函数名的业务问法，4 题里 3 题 `find` 回答没有匹配的路由。它没有乱猜，但也没帮上忙：检索只匹配人工维护的别名，而这份清单的别名只有模块名，规则正文不参与检索 |

结论，按三条评分项：发现过时位置这一条在真实的快速变化的代码上是有效的，一条该改的规则在引起它的那次合并上就被点了名，
没有漏报，5 次点名里按最严的口径 1 次需要改正文、按「值得看一眼」的口径 3 次。省 token 这一条没有证据，
在这个规模上没有余量可省。不用猜就能找到这一条取决于别名有没有人维护，自动生成的清单在这点上等于没有。

这次暴露出两个此前没有记录的缺口，已列为未完成项第 14、15 项：新增的代码没有规则时没有任何信号；
检索不看规则正文，别名没有覆盖到的问法一律答不知道。

限制：只有一个项目、一天的合并、一块代码。规则是 agent 起草的，没有经过项目维护者确认。同题对照每格只有一次作答，
而且每次作答约 9 万 token，看起来大部分是固定开销，差异淹没在其中。清单没有进入那个项目，这不是一次真正的接入。

### 第三次三步回顾

里程碑图的读者验证、缩小规则绑定、把本仓库 CI 的基线对照改为拦截是接下来的三步。回看这三步里出过的错：

| 出过的错 | 出现在 | 改进 |
|---|---|---|
| 在同一棵工作树上一边跑全量测试一边做变体检查 | 缩小绑定那一步。变体检查会临时改坏 `wiki.py`，那次全量结果不能算数，重跑了一遍 | 变体检查放到单独的副本上做，或者等全量跑完 |
| 写进提问里的数字没有先从数据里数出来 | 问「先缩小绑定还是先拦截」时把 9 条写成了 11 条 | 数字用脚本从回放结果里数，再写进提问和文档。这次两方的选择没有因此不同，但不能指望每次都这样 |
| 改进读图说明时引入了新的漏读 | 里程碑图第二版的读图步骤让两位读者漏掉指回等待链的虚线 | 说明性文字的改动也用同一组题复测，不只测新加的题 |
| 同一组题反复用于调整措辞 | 里程碑图前九题用了五个版本 | 每轮加一个没用过的情景，并在报告里写明哪些题重复用过 |
| 文档里的说法比证据强 | 「已验证」「全部辅助命令」「图不可少」分别被复审指出 | 写结论时带上范围：谁验证的、跑了哪些、对照有几次 |
| 启用回执之前没有先看它绑定什么 | 准备给两条规则启用回执时才发现回执过期会关闭该路由的 `find` | 启用前列出回执绑定的章节、源和测试文件，以及它们多久变一次。这次因此加了让回执保持有效的 CI 步骤 |
| 反斜杠转义再次在内联脚本里被改掉 | 两次，都在往测试文件里写带转义的字符串时 | 带反斜杠的内容一律用文件写入，不走内联脚本。上一次回顾之后只记了结论，没有在动手前检查 |

这三步里做对并保留的做法：标准答案先于读者作答写下；复审结论逐条实测，算错的地方用更清楚的表格而不是争辩来解决；
设计取舍先问两方再动手；改 CI 的那个 PR 自己先走一遍它要强制的流程。

### 第四次三步回顾

从文件查最近的改动（#76）、真实项目上的一次回放（#77）、把已有的 Wiki 变成清单形态（#78）是接下来的三步。回看这三步里出过的错：

| 出过的错 | 出现在 | 改进 |
|---|---|---|
| 反斜杠转义第三次在内联脚本里被改掉 | #78，往测试文件里追加带换行转义的用例时，测试文件因此无法导入 | 前两次只记了结论，没有用。这次之后补丁一律写成脚本文件再执行，写完立即编译检查；这条写进了工作环境的记录，而不是只留在回顾里 |
| 先写了实现，后看到测试失败 | #78 的第二批行为。新测试一写就通过，无法说明它们能抓住错误 | 当场用变体检查补救：31 处单行改动全部被测试抓住。这是补救而不是替代，下一步仍先看到失败再写实现 |
| 测试里写下的预期是我以为的而不是数出来的 | #78，被引用路径所在的行号写成 16，实际是 14；按文件收窄时预期只出现一个页面，实际两个页面都引用了它 | 预期值从夹具里数；预期与结果不一致时先判断是哪一边错 |
| 只在合成夹具上做完才上真实数据 | #78 第一版在大项目副本上把 2,835 处路径报成不存在，全量要 24 秒，按文件收窄的输出有 2.7 MB | 凡是解析项目内容的功能，第一个测试通过后就先在真实项目的副本上跑一遍，再补合成用例 |
| 从一个数字推断代理的行为 | #77 之后把「12 个会话调用技能 0 次」说成代理不用 Wiki。使用者指出那份 Wiki 就是早期版本的本技能写出来的；读了入口文件和钩子才看到每个任务都经原生命令在用它 | 对代理行为下结论之前，先读决定它行为的入口文件和钩子 |
| 把继承来的边界当成不能动的边界 | 早先的说明写着遇到已有 Wiki 不要另建清单，于是真实项目「够不着」被当成既定事实记了下来，直到使用者指出这是缺的功能 | 工具够不着一个真实项目时，把它作为产品缺口提出来，而不是写进局限 |
| 文档里的说法比实现强，第三次出现 | #78 第一轮复审：写了「清单跟随页面」，实现只报告不同步；把只是提及的一行当作声明绑定而没有标明 | 送审前把文档里每一句「工具会做某事」对到一条测试或一个实测数字。这条写进了本仓库的 `AGENTS.md` |
| 大范围读取把上下文撑满 | #78 开工时。仓库没有代理入口文件，Wiki 里也没有登记这块，只能靠读；同时自动压缩被关掉而没有发现 | 本仓库加了入口文件；摸现状的读取交给子代理，只取结论；每一步开头用检查表查一次本仓库 |
| 核对安装内容时读到了旧目录 | #77 之后更新三台机器，按通配符取到一个旧版本的缓存目录，报出不一致 | 从宿主记录的安装路径读，不按目录名猜 |
| 更新步骤里的命令在一个宿主上已经变了 | #78 之后，Windows 上 Codex 的插件命令要求带市场名，不带时报错 | 更新步骤按宿主分别记录实际执行成功的命令 |
| 只跑了部分测试就推送 | 写这次回顾的同一个 PR。新路由的标题和别名里有 known 这个词，一条「例行小修改不应命中任何路由」的既有测试因此失败，是 CI 抓到的，不是本地 | 改清单也算改行为：推送前跑全量测试，不按「只是文档」来省。别名用整词会被单个常用词命中，新加别名后用几句无关的例行问法查一遍 |
| 实测工具先在一个不能用的地方试 | 入口方式的实测先在没有登录的命令行上跑，模型名也写错了一次 | 实测前先用一句最短的提示确认宿主已登录、模型名可用 |

这三步里做对并保留的做法：自己先当攻击者读一遍新代码（#76 在送审前发现提交正文可以伪造一条历史记录）；
调查、外部做法和现有代码盘点交给三个子代理并行做；每条复审意见用一条测试来关掉；
在真实项目上只用副本，用完删除；没有测出来的东西（节省 token）每次都照实写。

整体上看，这三次回顾里重复出现的是两类：记下来的教训没有变成动手前的检查，以及写出来的说法走在证据前面。
两类这次都改成了会被执行的东西：补丁脚本的写法和编译检查，以及入口文件里的送审前核对。
另一处可以整体改进的是复审的轮数：#78 走了四轮，每轮都要提交、推送、等 CI。
凡是推翻早先已写明的决定的设计，先用纯文字把设计问一遍再写实现。

### 第五次三步回顾

记录于 2026-12-10。只读检索的成本和历史回放（[#80](https://github.com/sairaisaika/projectWikiSkill/pull/80)、[#81](https://github.com/sairaisaika/projectWikiSkill/pull/81)）、唯一实现规则（[#82](https://github.com/sairaisaika/projectWikiSkill/pull/82)）、
新写了同类实现时的提示（[#84](https://github.com/sairaisaika/projectWikiSkill/pull/84)、[#85](https://github.com/sairaisaika/projectWikiSkill/pull/85)）是接下来的三步。回看这三步里出过的错：

| 出过的错 | 出现在 | 改进 |
|---|---|---|
| 对照组并不干净 | #80：「没有 Wiki」的那份副本里还留着约 930 个文档，代码本身也是长期照着 Wiki 整理过的；工具白名单没有拦住命令行。三组准确率一样，与使用者的实际体验不符 | 实测前逐项确认对照组确实缺少被测的东西，并用一句探测提示确认工具限制真的生效；结果与使用者的体验相反时，先怀疑实验。按使用者的选择改成历史回放 |
| 长任务跑在会被清空的地方 | #81：实测主机重启，临时目录在内存里，中间结果全部丢失；一次会话超时让整个脚本退出 | 实测目录放在重启后还在的位置；任务脱离会话运行并写完成标记；脚本可以从中断处继续 |
| 把私有项目里见过的名字写进了公开仓库 | #82、#83：测试夹具和契约示例里用了回放案例里见过的组件名和改写过的需求原话 | 夹具的名字先编好再写测试；推送前按案例里的标识符全仓搜索一遍。#83 关闭，在干净分支上重做为 #84。使用者的决定：只是组件名、不暴露项目名可以接受，不改写历史 |
| 开销随规则数增长，而测试没有量到 | #84 第一版每个新名字与每条规则比较，一千条规则时 186 秒；修复后的性能测试数的是正则调用次数而不是比较次数，#85 改成数比较次数后才看到规则名共用一个词时仍有约一百万次比较 | 性能测试断言那个会增长的量本身；索引按「两个词都相同」来建，同一个测试现在只发生一次比较 |
| 没有先量就去优化 | #84：以为慢在路径解析，实际几乎全是打开文件 | 先用分析器看时间花在哪 |
| 同一家模型的复审被当成第二方 | #84：GPT 路线额度用完，由一个全新上下文的 Claude 子代理复审后合并；额度恢复后让 GPT 复审已合并的内容，查出命名管道会让检查一直等下去、声明识别有漏有误 | 第二家模型不可用时，同家模型的复审可以先合，但记为欠一次；路线恢复后对这段时间合并的内容补审 |
| 用正则去认源码里的声明 | #85：先是按行匹配，再用正则抹掉注释和三引号字符串，复审每一轮都找到更细的反例（字符串里的三引号、模板字符串、转义的换行、JSX 文本） | 标准库有解析器的语言直接解析（Python 用 `ast`）；没有的写一个小扫描器，并在第一次送审前就把它不认识什么写进契约，让复审对着写明的边界判断 |
| 复审通过之后才去真实代码上量 | #85 第四个提交已经拿到「可以合」，之后在一棵 3,334 个源文件的 TypeScript 树上一量：8 个文件扫描收不了尾，另有 4 个真实导出被无声地丢掉，原因都是带反引号的正则字面量 | 启发式的功能在送审前先在真实代码树上量一遍，把数字写进契约；复审的结论不能代替这一步 |
| 不解析就判断不了的事，靠一条一条补规则 | #85 第五到第八个提交想认出正则字面量：`n++ / 2`、TypeScript 的 `n! / 2`、名叫 `in` 的 JSX 属性、一行里永远收不了尾的斜杠，每补一条复审就找到下一条，并且每一版都有输入比已经通过的第四版报得少 | 判断不了就两种读法都读，各自与基线比较一遍，任一种给出提示就提示；其中一种读法就是已经通过的那一版，所以不会比它少报。送审前用随机输入与那一版对比（6 万组里没有少报的），不再等复审来找 |
| 开销的测试只量了一个方向 | #85：复审先后找出三处平方级开销：一行里很多个正则、很长的标识符、一个名字里有上千个词 | 凡是随输入增长的循环，按「一行很长、一个名字很长、数量很多」各量一次，测试断言调用次数或给出宽裕的时间上限 |
| 新加的回退让原有测试因为别的原因通过 | #85：扫描收不了尾时改为原样读取，两条变体检查因此漏过 | 每次加回退之后重跑变体检查，把被掩盖的测试改成回退兜不住的输入 |
| 行号的数法两处不一致 | #85：粗看用的按行切分会在换页符和 Unicode 行分隔符处断行，解析器不会，真声明因此对不上而被丢掉。是送审前自查发现的 | 行号统一按编辑器和解析器的数法；同一份内容被两种办法读时，先确认它们对「第几行」的理解一致 |
| 复审开始时提交还没有落下 | #85 第二轮：复审读到的是暂存区的内容，不是一个提交 | 送审前确认工作区干净、提交号是要审的那个 |
| 测试运行期间改了同一棵工作树 | #85：全量测试跑到一半又改了文件，只能停掉重跑 | 全量测试只在最终状态上跑，跑的时候不动这棵树 |
| 等待用的循环永远等不到 | 两个等实测结果的后台循环，在被等的任务以别的方式结束之后空转了一天 | 等待条件要包含被等任务失败或退出的情况，或者带超时 |
| 内联脚本里的反斜杠又被改掉两次 | #82 到 #84 | #85 起内联脚本里的反斜杠一律用字符编码拼出来，每处替换断言恰好命中一次；这一步里没有再出现 |

这三步里做对并保留的做法：使用者说结果与体验不符时，换了实验办法而不是为原结果辩护；复审路线是否可用是实测出来的；
复审意见里判断有误的，用实测数字回答而不改代码；每一轮修复都先写出失败的测试；命名管道这种在 Windows 上跑不了的用例在 Linux 上实跑过；
没有做到的（7 次里只提示到 2 次、不认识 JSX 文本、某一种读法读错时会多出不该有的提示）照实写进了契约和本页。

整体上看，这一次重复出现的还是「说法走在证据前面」的一个变种：实验的结论走在对照组是否干净前面，性能测试的断言走在它量的是什么前面。
另一处可以整体改进的是复审的轮数：#85 走了十轮，原因是把「启发式要认到多准」留给复审一轮一轮去逼近，中途还换了三次设计。
凡是启发式的功能，先写它的边界，再写实现，送审前先在真实代码和随机输入上量过；能给出「不比上一版差」这类可以检验的保证时，按保证来设计，而不是按反例来补。
产品上，这三步给出的判断是：复用规则对会先查再写的代理有效（三个案例、6 次里 5 次复用了已有实现），提示只能补上名字沿用了一部分的那一类；
换了名字的副本仍然没有任何信号，归入第 20 项和第 22 项继续做。

### M4-S demand check

Use the #15 head transition from `feebbe5` to `9a45c03` as a repeat-review case.
With the [OBS-1 candidate](https://github.com/sairaisaika/projectWikiSkill/pull/21)
at `8dca4d5`, the old export kept both file scopes and all six file-to-owner references
after the head movement. Re-exporting from the same capture made it explicitly
historical. Preparing a fresh capture and rendering it resolved the new target,
kept all six file-to-owner references, and left the original report intact.
Each handoff was a standalone file. The exercise checked one controlled head transition.

The second review used [#21](https://github.com/sairaisaika/projectWikiSkill/pull/21)
at the same pinned head while the exact merge-preview checks moved from five
passing jobs to six. One job was still running at 05:16 Eastern on 2026-12-03.
The report's source and review target stayed at `8dca4d5`. Its HTML stayed
byte-identical, with three declared owners for the observer and an explicit
unregistered result for its selected test file. GitHub provided the changing
CI status. After the final job passed, the same scope report still applied
and needed no recapture. [Exact merge-preview run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47082298092)

The two cases have different recovery paths. A changed source revision calls
for a fresh capture. An unchanged source revision with new remote CI results
calls for checking the pinned CI run. Serving the same static artifact on
loopback leaves both decisions and their inputs unchanged. The public issue
and PR review threads examined on 2026-12-03 had no request for repeated
refresh or shared report state. Prior independent Claude review covered the
offline handoff and its limits. This follow-up used a replay of actual CI job
times and did not measure adoption or review time. [Independent review summary](https://github.com/sairaisaika/projectWikiSkill/pull/21)

Keep OBS-3 proposed. Reopen when another review records an unmet decision
using the CLI and offline artifact, and a second real task confirms that
the problem recurs. The prospective comparison must say which step a
loopback reader would remove and preserve source, scope, and freshness
judgments in both arms.

The [same-revision dependency drift case](#bind-governing-evidence-outside-the-edit-scope)
adds a third decision. Recheck a changed governing input and rerun the contract
test, even when the review SHA and planned files match. The existing capture
and export support this when the operator declares the dependency.

### Observer change lifecycle acceptance

Use the real #21 review where a known regression test was reported as
unregistered. Reuse the existing route manifest and the authored offline
capture contract. Backstage keeps documentation with the owned component.
Kubernetes KEPs connect staged claims to tests and deployment evidence.
For PWS the equivalent is one versioned owner route, one exact candidate,
and an acceptance record for each stage.
[Backstage TechDocs](https://backstage.io/docs/features/techdocs/creating-and-publishing/)
[Kubernetes KEP template](https://github.com/kubernetes/enhancements/blob/master/keps/NNNN-kep-template/README.md)

| Step | Acceptance |
|---|---|
| Diagnose | Record the old unregistered result for the observer test and the existing owner for its implementation. |
| Small change | Register the existing test under the same owner. Link the authored offline capture contract and its implementation. Apply the generated index through the existing build command. |
| Recover | Refuse the old index after declarations change. The rebuilt index returns the expected owner for both paths, while an unrelated unregistered path stays unregistered. |
| Recapture and hand off | Preserve the old report bytes. Mark an export from the pre-change capture historical. Re-capture at the exact new revision and show both owner sets and their source revision offline. |
| Review and return | Verify the resulting links and test results, record independent Claude feedback and run the existing observer and evidence-drift regressions. Record the next phase's dependency status from the results. |

The change is in [draft #22](https://github.com/sairaisaika/projectWikiSkill/pull/22)
at `e82e37c`. The three files changed are the declaration and two generated
indexes. The old index returned `stale_index`. After a build, both paths
lead to `wiki-helper` and the authored offline contract. An unrelated path
still returns unregistered. The detached handoff started with three page
owners for the implementation and none for the test. After switching
the checkout, the old capture stayed historical with those counts. A new
capture under the corrected declarations showed three pages for each file.
The old report's bytes stayed identical.

The observer, section-review and lifecycle suites passed 15, 27 and 29
tests, and all 28 routing tasks passed. Claude Code on Linux independently
reviewed the public evidence and requested a list-format cleanup. Its
follow-up approved the formatted SHA for draft. The CLI observation proves
the authored anchor and exact route. The detached artifact proves page
scope and revision with the explicit scratch adapter. The digest proves
retained report bytes. The exact follow-up SHA was captured again and
opened in Edge. Both three-owner lists, the capture SHA and the review
target were visible together. All six jobs checked out preview `2c3f813`
and passed. Its tree equals this stack combined with `main` at
`2fbe0d1`. [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47094399421)

### M1 installed identity checkpoint

The observer candidate's no-hooks package used one receipt digest
`8b55b030eef7b9d4c2e1212564170cb1baa25bc95fd91c29dd4a6ec8fecf0332`.
Windows, macOS and Ubuntu ran the bundled checker and the same nine-route
fixture from disposable directories. The existing installed copies are a
different check. The [#19 candidate](https://github.com/sairaisaika/projectWikiSkill/pull/19)
at `0ea3953` built both catalogs over identical payload bytes. Its
receipt-only checker returned no exact match among the inspected live
package or standalone paths. Some same-version copies were different,
and others returned the generic `invalid_target`. There is no public
release tag to establish a deployed stable baseline.

Homebrew's version-plus-checksum model supports explicit artifact identity.
Flatpak's commit selection demonstrates how to separate rollback from the
current channel head. For PWS, continue using the existing immutable source
and receipt pins, then record actual host discovery and use separately.
[Homebrew Cask Cookbook](https://docs.brew.sh/Cask-Cookbook#stanza-sha256)
[Flatpak update reference](https://docs.flatpak.org/en/latest/flatpak-command-reference.html#flatpak-update)

Before a fresh host upgrade trial, make the generic offline result
actionable. Distinguish an invalid target directory or alias, a standalone
inventory mismatch, and a missing or invalid native package receipt.
Preserve the status and exit contract. Report counts for missing, extra or
changed standalone files without emitting local names or content. Verify the
same diagnostic in a clean fixture and against real pinned installations.
Native refresh, rollback and fresh-session use remain separate acceptance
steps in [the release plan](https://github.com/sairaisaika/projectWikiSkill/blob/0ea3953d7f79877be1d52f95af5ea2d7cd5b5088/docs/wiki/release-channel-plan.md#phases-and-acceptance).

The diagnostic slice at `19cad85` separates missing receipts, failed native
validation, and standalone inventory failures without publishing target
names. All inspected Ubuntu and macOS standalone copies were two files
short of the pinned #19 inventory. The native targets include missing
receipts, a validation failure, and different valid receipts with equal
numeric versions. Claude identified compatibility and permissions issues
in the first two revisions. The final text review approved preservation of
the original standalone metadata, status and exit behavior, and privacy
of the new reasons. At this SHA, the 21-case release-sync suite passed with one
platform skip, and all three release-channel tests passed. The Wiki check
is current. The route is the existing `doctor / sync-check` binding.

On Ubuntu, the existing standalone install remains a separate target.
A fresh disposable Claude configuration installed the local stable
catalog seeded from #19, listed `0.2.39`, matched the pinned receipt,
and found `public-api` using its bundled CLI. This establishes the native
install path and a smoke test. For the next acceptance run, hold the catalog
revisions explicit and test update, rollback, and fresh agent use as
separate observations before changing any work-machine installation.

Docusaurus separates the default published docs from work-in-progress and
retains versioned navigation. Kubernetes marks historical documentation as
a snapshot and tracks support separately. PWS can keep the version-specific
instructions with the candidate receipt, and show supported, tested, or
historical state in the existing Wiki without multiplying the shared Skill.
[Docusaurus versioning](https://docusaurus.io/docs/versioning/)
[Kubernetes documentation versions](https://kubernetes.io/docs/home/supported-doc-versions/)

### M1 native update and Wiki-change trial

Claude Code ran the disposable Git-catalog lifecycle on Windows, macOS and
Ubuntu. A is the exact `0ea3953` candidate at `0.2.39`. B is test-only source
`eea7c10` at `0.2.40`. The three hosts checked the installed bytes and bundled
CLI for A, B and restored A. A catalog refresh alone left A selected on
Windows and macOS. Ubuntu A/B/A was verified from retained installed
snapshots and exact catalog trees. No authentication data was copied to
the disposable configurations. The first Windows restore by file overlay
left a different Git tree even when files had the same sizes and timestamps.
Restoring the pinned Git tree before the native rollback resolved it.

Two guided Ubuntu sessions loaded the verified snapshots explicitly using
`--plugin-dir`. In each, the namespaced Skill was invoked, the selected
package CLI ran, and the model read the Wiki owner page for `public-api`.
A marker present only in B appeared only in the B session. This measures
fresh explicit use. Default marketplace startup, automatic refresh and
unsolicited Skill use are still acceptance work. Third-party Claude
marketplaces require enabling auto-update, and downloaded updates load on
reload or the next start. [Claude plugin updates](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)

Claude independently cross-checked the evidence as READY TO RECORD.
It highlighted a remaining Wiki gap. The release builder rejected a
version bump in only one source manifest. After aligning both, the old
Wiki index still reported ready because neither declaration was indexed.
Bind both declarations to the existing packaging owner. Required checks
are unchanged baseline readiness, stale index and rejected build for each
one-sided edit, stale index and successful build for a paired edit, and
restored readiness after rebuilding. Keep the existing runtime build
check as the enforcement point for agreement.

On Ubuntu, a separate fresh session loaded the restored A installation
from the disposable marketplace cache, with no `--plugin-dir`. Its system
event identified the selected cache, it invoked the namespaced Skill,
ran that cache's helper, and opened the owner page. The test kept
authentication in its existing location and used the documented
`CLAUDE_CODE_PLUGIN_CACHE_DIR` override. Windows and macOS still have native
install/update/rollback evidence only. [Claude plugin loading reference](https://code.claude.com/docs/en/plugins/loading)

The Wiki update is [draft #23](https://github.com/sairaisaika/projectWikiSkill/pull/23)
at `816be2a`, stacked on #20. The old index became stale in each one-sided
version edit, and the existing builder refused the disagreement. A paired
edit built a synthetic candidate, and an explicit Wiki rebuild made the new
source locators current. Restoring both old declarations made the new index
stale, and rebuilding reproduced the original index bytes. Locators point
to the version lines. Fingerprints cover the full files, as an owner-only
marketplace edit also demonstrated. Claude reviewed this exact candidate
as READY FOR DRAFT. The operating instructions and builder retain separate
responsibilities for index freshness and manifest agreement.

The work-machine comparison against exact #19 has concrete upgrade inputs.
The inspected Windows native and Ubuntu/macOS standalone copies all lack
`references/page-status.md` and `scripts/term_bindings.py`. Some also differ
in other canonical files or native receipts. These observations identify
installed drift without changing any default profile. A release with
verified identity and an authorized rollout are separate conditions for
claiming all three machines are current.

The exact #23 preview `6bda0bd` passed six platform jobs and the channel
candidate build. Both downloadable catalog receipts were verified against
that preview. Stable and beta share payload digest `d0cd3b94`, and the
offline bundle matches release-receipt digest `ea95a3af`. GitHub skipped
the disabled publication job. [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47099357920)

The automatic-refresh probe advanced the isolated Git catalog to B and
kept A installed. The interactive startup never established an accepted
first message. A subsequent terminal diagnostic identified the workspace
trust dialog, and Claude reported that it had not started. No trust
setting was changed. The unchanged A cache cannot be scored as an
automatic-update failure or success. Resume the observation in an
authorized disposable workspace with a confirmed interactive first
message, then check the cache and the next session separately.
[Claude auto-update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

#### Interactive delivery qualification

Use the exact reviewed #26 CI package as A and derive B from a disposable
source revision with the paired version declarations advanced and a
synthetic Skill marker. Run both through the native install and receipt
check. The B source change must make the previous Wiki index stale and an
explicit rebuild must restore readiness. Serve the two verified catalogs
from one scratch Git ref with the third-party marketplace update opted in.
Exercise the interactive client on an authenticated host. Record acceptance
of the first message, passive catalog and cache checkpoints, and the
version actually used by the next fresh Claude session. Score an absent
cache update only after the documented window with an accepted message.
Check the Wiki and profile boundaries separately. Use host-local evidence,
following Firefox's staged exposure checks without adding telemetry.
[Firefox rollout and QA guide](https://firefox-source-docs.mozilla.org/contributing/pocket-guide-shipping-firefox.html)

The native A session exposed a diagnostic ambiguity. The running client
created one regular PID-named file under the installed package's root
`.in_use` directory. Strict `pws-sync` reported an invalid target, and
the same candidate returned `same` again after the first session closed.
Classify the observed root marker shape when it is the only inspection
issue. Preserve the invalid-target exit code and strict candidate,
catalog and archive verification. A modified payload, an unrelated extra
file or a symlink must still take the generic invalid path. Retest
the exact live cache without trusting or deleting its marker.

The Ubuntu Claude Code 2.1.332 baseline loaded the exact #26 A package
from its disposable native catalog cache. A guided authenticated session
invoked the namespaced Skill, ran the installed helper and read the
`public-api` owner page. The synthetic B pair made the source index stale
before its build and ready after regenerating it. Both release receipts
were pinned independently of the observed version fields.

Inspection of the visible terminal showed that the initial selection was
`No, exit` on the workspace trust screen. Treating its selection cursor as
the prompt had prevented the earlier observations. The reviewed synthetic
workspace settings contained only the marketplace and its enabled
package, with no hooks. The test chose trust for this scratch folder only
and kept browser tools off. A real prompt and first assistant reply were
observed with B on the local Git ref and A still in the installation cache.
The configured account was used in place.

At the 559-second observation after the first interactive reply, the native
marketplace and the install inventory both selected B. The host displayed
its plugin update notice. No refresh, update, install or reload command
was issued in the observation window. During the running session the
standalone Skill checked as `same` and the full cache showed the sole
runtime-marker diagnostic. After the host exited the full package checked
as `same` against B's pinned receipt.

A fresh guided session loaded B, invoked the namespaced Skill, ran the
installed B helper and read the correct owner. An explicit native rollback
restored the exact A catalog tree, installed A, and repeated the same use
checks in a new authenticated session. All nine fixture Wiki files
matched their original archive. This qualifies one automatic-update run
and an explicit rollback on Ubuntu Claude CLI with a scratch market.
Public channel behavior, default-profile rollout and other host sessions
remain separate acceptance steps.
Claude cross-reviewed the recorded package digests, Git tree and session
observations. The post-rollback session itself repeated the A use test.
The 559 seconds identify the observation point for this run. The
stale-to-ready rebuild was in the PWS source checkout that generated B,
whereas the nine unchanged Wiki files belong to the consumer fixture.

| Host qualification | Evidence and remaining acceptance |
|---|---|
| Ubuntu Claude CLI 2.1.332 | Authenticated native install, automatic cache update with opt-in, guided use of B in a fresh session, and explicit rollback with fresh use of A. Repeat against the approved real channel in its selected profile. |
| Windows Claude CLI 2.1.280 | No model session was available in the CLI. Earlier native disposable install, update and rollback results still apply. |
| Windows Claude Desktop Code | Fresh authenticated sessions found the selected local directory catalog. Two guided sessions used the exact preview's Skill, including after a fixture source edit. One unprompted session used native reads without invoking PWS. See the [exact-candidate and drift trial](#windows-claude-desktop-exact-candidate-and-drift-trial). |
| macOS Claude CLI 2.1.276 | No model session was available in the CLI. Earlier native disposable lifecycle results still apply. A fresh authenticated run in the chosen host remains open. |

[Draft #27](https://github.com/sairaisaika/projectWikiSkill/pull/27) at
`b822a4d` gives the active-cache case a fixed reason and a count while
preserving strict verification. The updated checker returned the precise
diagnostic against the real live cache. The release suites passed with one
platform-specific skip. The new diagnostic routes to the doctor owner.
A body edit yielded a stale index and renaming the bound checker yielded
an invalid route; restoring the source restored the owner. The combined
observer tree rebuilt its indexes byte-for-byte and passed 15 tests.
Claude independently approved the static diagnostic review.
The exact merge preview `db6313f` has the same tree as the integration
with current `main` at `2fbe0d1`. All six platform checks and the candidate
job passed after the single cancelled runner was retried. Both downloaded
catalogs and the offline bundle matched the preview CI receipt pins. All
107 files matched a separate Windows build, and the package ZIP digest
is unchanged from #26. The branch checks passed and publication was skipped.
[Exact merge preview checks](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47126086280)

Include Claude Code in the approved host rollout. On Windows the current
user-scope `project-wiki@project-wiki-local` install is enabled at
`0.2.39`. Its 29 files match the current local catalog package, and
Claude Code lists one Skill and no hooks. The public stable and beta refs
are pending. Once the approved catalog is available, configure Claude's
native marketplace update for the selected channel. Verify the installed
receipt and the target fresh Code session separately, including the desktop
Code session when it is the intended entry.

For independent phase reviews, use the dedicated Ubuntu Claude Code review
configuration and one review folder. Put the task, exact revision or receipt,
and the selected diff, source and test evidence together in that folder.
For an evidence-only judgment, provide the selected material directly with
tools disabled. For a reproduction, allow reads in the fixture and the exact
read-only helper command. Record which evidence Claude actually inspected.

On 2026-12-03 the Windows, macOS and Ubuntu Claude Code user profiles each
listed one enabled PWS installation at `0.2.39`. The Windows doctor verified
the local package and the component list showed zero hooks. The separately
authenticated Ubuntu Claude Code `2.1.332` review configuration validated
the no-hooks `6864915` CI candidate. A fresh session invoked the Skill and
its helper, read `docs/wiki/interfaces.md`, and correctly distinguished
`None` for an unavailable client from `[]` for empty article data. The
default Ubuntu plugin settings and fixture Wiki hashes matched before and
after. This verifies the scoped review configuration. No model session was available in the Windows and
macOS terminal clients. First-channel default acceptance
remains open.

The Windows Claude desktop app's fresh local Code session listed the
installed `project-wiki` Skill and accepted `/project-wiki:project-wiki`.
In an isolated copy of the public retry fixture with the local plugin
enabled, the session recorded the Skill invocation and three reads. It
opened `docs/wiki/engineering-entry.md`, `docs/wiki/engineering-contracts.md`,
and `src/recovery.py`. It cited `next_action` and `retry_delay` and correctly
reported `failed, exhausted` at attempt 2. The 22 fixture file hashes were
unchanged. This was a guided check of the valid existing `0.2.39` package,
whose doctor report found no included hooks.
The separate terminal CLI still had no model session available. The local package
returned `different` against the pinned #28 preview despite sharing its
version. Keep native stable and beta setup tied to the approved catalogs.

#### Windows Claude Desktop exact-candidate and drift trial

Claude Code's project-local settings let a disposable folder select its
own plugin. Use the already signed-in Desktop app's local Code mode and
new sessions in the synthetic retry fixture. Pin the no-hooks beta catalog
from #30 preview `6864915` and the release receipt `ea2e4cfe`. Validate the
catalog, install via the native local scope, and compare the installed
bytes. For the Desktop prompt, allow file reading and searching. Measure
the bundled CLI separately. [Claude Code settings scopes](https://code.claude.com/docs/en/settings#settings-files-and-who-they-affect) ·
[Exact CI candidate](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47151022767)

Two fresh local sessions in Windows Desktop `18.19841.1.0` used
`claude-opus-5-5` and the app's existing sign-in. They asked the same question about backoff/retry
and running/timeout at attempt 2. The unprompted session listed PWS,
read three public fixture files, and answered correctly without invoking
the Skill. The guided session selected `project-wiki:project-wiki`. Its
transcript recorded the verified beta catalog's Skill directory. The
`SKILL.md` file SHA-256 was
`f28e0e8ef01b4e7000b061077401396eaee2e3899d49c4730113c9738d52722c`,
matching the independently checked cache. The guided session read the
same three files and answered `failed / exhausted` and
`backoff / schedule_retry`. This distinguishes the installed cache from
the directory the app actually read.

The CI candidate job log supplied both receipt pins. The complete native
cache and complete directory package each returned `same` with
`candidate_verification: package bytes` against the receipt-pinned bundle.
The separately executed helper was the same directory package's `wiki.py`
with SHA-256 `b8d152170f17f50c661240a2677860989d44cda1282406f129151d8c3320741b`.

The third new session selected the same namespaced slash command and
recorded the same verified Skill directory. The operator
changed the synthetic retry's exhausted return to `backoff / reschedule`.
The bundled CLI returned `stale_index` with no owner when run separately.
Claude read the current source and the Wiki, reported the new return,
and explicitly flagged its disagreement with the unchanged documented
rule and test. The timeout answer stayed the same. After restoring the
source, the bundled CLI again selected `recovery`. The runs contained no
shell or edit tool calls. They qualify authenticated Desktop Skill use
and source-aware review with the tested entry. Model-driven CLI invocation
and passive update still need their own evidence.

The 21 fixture file hashes, project-local settings, user settings and
installed plugin registry matched their starting values after the trial
entries were removed. The official marketplace's refresh timestamp was
the only remaining marketplace registry difference. The restored default
PWS installation reported `different` against this candidate even though
both showed `0.2.39`.

Claude independently accepted the scoped receipt after checking the
artifact-to-directory proof and explicit invocation evidence. M1-H gains
Windows Desktop use and source-drift coverage in a disposable project.
Formal channel selection and default rollout still depend on M1-B and
M1-S. For M3, use more independent tasks before changing discovery hints.
The one unprompted answer confirms that catalog visibility and correct
source reading can coexist without a Skill invocation.

### M1 Codex channel selection and rollback

Krew uses a named upgrade command to select which plugin to update.
PWS likewise uses the native host command and verifies the installed
package afterward. Keep source reachability, app-server discovery and
actual use as separate observations.
[Krew upgrades](https://krew.sigs.k8s.io/docs/user-guide/upgrading-plugins/)
[Codex App Server](https://learn.chatgpt.com/docs/app-server)

Reused the earlier pinned A/B archive at SHA-256
`012645eb0ad6d045979334ccc39419e282975c113f56621952ee1a438242dded`.
Windows Codex 0.160.0, macOS 0.154.0 and Ubuntu 0.164.0 used separate
disposable marketplace profiles and the existing host executables.
After the test Git catalog advanced from A to B, a running app-server
and three fresh app-server starts still selected A on each OS within
roughly 12 seconds. The explicit native upgrade selected B. Restoring
the exact A catalog tree in the synthetic Git repository and upgrading
again selected A. At all three selections the fresh app-server Skill
path led to a package matching the pinned source and receipt, and its
bundled CLI resolved the same expected Wiki owner. Fixture file hashes
matched across the cycle. The separate Codex home held the test
marketplace and PWS plugins. Native discovery can also list unrelated
user Skills, which were outside the scoring scope.

A second test co-enabled stable A and beta B in each disposable profile.
Both caches verified and each app-server listed two Skills with the same
`project-wiki:project-wiki` invocation name. Removing the beta plugin and
its marketplace left
the verified stable Skill as the sole matching result. Keep one active
channel per Codex profile until channel-qualified invocation can be proven.
Model use, longer startup observation and desktop-driven background
refresh remain separate checks. The unchanged short-window result applies
to the tested app-server startup path.

Independent Claude review checked the documentation against the host and
Git-provenance evidence. It required the recovery instructions to include
both the plugin and marketplace removals. The updated instructions match
the tested sequence. This adds partial R4 evidence. R5 and R6 continue to
use their own release and promotion checks.

The existing installation inventory was also compared with the exact
`facc703` preview receipt. It covered three Windows targets, three
Ubuntu targets and two macOS targets. None matched that preview.
Installed receipts, absent receipts and standalone inventories gave
distinct reasons. This was a file comparison of discovered PWS paths.
Default host selection and installation of an approved public version
still require live acceptance.

[Draft #23](https://github.com/sairaisaika/projectWikiSkill/pull/23) now
includes the scoped evidence at head `10c54b8`. On its exact preview
`facc703`, the six platform jobs and candidate build passed. The macOS
3.13 rerun followed cancellation before any steps, and the publication
job was skipped. The downloaded CI catalogs verified payload
`d0cd3b94` and release receipt `2c4dd06c` from the job log.
The Windows rebuild of that commit matched the installed package
inventory and catalog manifests. The ZIP order and headers differed,
with different serialized bytes in `PACKAGE-SOURCES.json`. Its release
receipt had different archive and input digests. The planner accepted
the two catalogs from the same CI artifact and rejected substituting
the Windows rebuild for the reviewed beta identity.
[Exact preview run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47110611260)

#### Authenticated Codex delivery qualification

Prove the installed payload in a fresh authenticated Windows Codex CLI
session. Use a repo-scoped synthetic marketplace and the already signed-in
client, with only the temporary namespace enabled for the test. Keep the
user config unchanged. Score package identity, Skill discovery, the helper
path actually used and the Wiki answer independently. Reuse the verified
CI package and the local-only newer version. A source change must make the
consumer index withhold stale authority, and restoring the original files
must restore the original owner. Exercise update and rollback on reviewed
bytes. Note whether the tested session path sees the newer catalog without
an explicit refresh. VS Code distinguishes fetching the extension from
restarting its host. Apply the same evidence boundary to Codex without
inferring its refresh policy from another client.
[VS Code extension update and activation](https://code.visualstudio.com/docs/configure/extensions/extension-marketplace#extension-auto-update)
[Codex repository-scoped plugins](https://developers.openai.com/plugins/build/plugins#enable-or-disable-a-plugin-for-a-repo)

Windows Codex CLI 0.160.0 used the pinned #27 merge preview `db6313f`
at 0.2.39 as A and synthetic 0.2.40 `a0f50a1` as B. The
reviewed Git beta source moved to B. An existing App Server and three
fresh starts near 15, 45 and 90 seconds still discovered A's Skill,
with its installed package matching the A receipt. The observation
lasted 90.34 seconds. The native marketplace upgrade selected B, and
the bundled command resolved `public-api`. Restoring A's exact
catalog tree and issuing the same command restored A's discovery,
package and direct Wiki lookup. The test Git catalog and Codex home were
isolated. No credential file was copied. This measures the tested
App Server path during the observation window. Desktop-driven automatic
refresh has separate acceptance.

On the Windows consumer fixture, the exact bundled helper found
`public-api`, withheld its route with `stale_index` after a source-only
edit, and restored the initial owner after reverting the bytes. All
nine consumer Wiki file hashes matched at the end.

The signed-in Windows CLI returned a model turn, but its command runner
could not start a read-only process and reported missing Core package
identity. Disabling unified exec did not yield successful tool calls.
The separate signed-in Ubuntu attempt reached the temporary native
cache and timed out without completing the model-use check. Its temporary
cache was removed and the default config hash matched.

On macOS, the signed-in Codex CLI 0.154.0 rejected MCP transport
declarations in its existing configuration. Replacing the incompatible
entries with disabled entries for the test process restored startup.
The saved configuration remained byte-identical. The same fixture
passed the guided A, B and restored A use checks. Each separate live
session read the already verified native cache's Skill, ran that cache's
helper, read the governing Wiki page and answered `public-api`.
Native marketplace upgrade selected B. The trial then restored A's
original catalog tree, ran the native marketplace upgrade again, and
verified the whole A package receipt. The two platforms used the same
sources and receipts: A from the #27 CI merge preview `db6313fc`, with
receipt `465d472216ce32071980abc8cceda88bfcfb490770370c79906d96f2029d18e1`,
and synthetic B from source `a0f50a1`, with receipt
`a52b0d34dfa5390fc1ae5f21e941f80c1ddb760c4f5230af296408f4a68808cb`.
The consumer Wiki stayed byte-identical.

This qualifies explicit Codex delivery, guided use and rollback in the
tested macOS CLI fixture. Normal plugin selection without a supplied cache
path and background refresh in Codex Desktop still need observation.
For M1-H, verify the chosen host's real CLI configuration and tool launcher
before replacing a live installation. The native Windows CLI/App Server
path already has a 90-second passive observation and verified manual
recovery. The Ubuntu Claude path has its separate positive automatic update
trial. Keep the proposed first public beta and default rollout gated by
their stated provenance and authorization.

The authenticated trials exposed three separate prerequisites: Claude's
synthetic workspace trust, the Windows Codex shell launcher, and the
macOS Codex config parser. Preflight these before timing a task. Verify
that native tools can start in the selected scope, the intended Skill
is discoverable, and the model can access the pinned installed helper.
The [#27 evidence](https://github.com/sairaisaika/projectWikiSkill/pull/27)
records the observed delivery boundaries. The existing combined observer
tree remained structurally ready and passed all 15 observer tests in the
stage recheck. Claude independently reviewed the scoped evidence and
accepted recording the Windows and macOS observations separately.

### M1 promotion rehearsal with the exercised catalogs

Used the same packaged A and B from host testing to seed complete stable
and beta histories in a disposable Git repository. The planner accepted
bootstrap for A and promotion for B with B's retained beta approval.
It refused a stale beta head, approval of A for B, the new draft source
`10c54b8` reusing A's version in this synthetic history, and promotion
backward to A after B. Every planning call preserved both refs. Claude
accepted this as scoped local R6 evidence. Selecting an installed A
snapshot remains a separate recovery path.

A local Git transaction that verified beta and updated stable refused a
move after the reviewed beta head had advanced. After replanning against
the new beta head, the correct conditional transaction succeeded in the
disposable repository. Git's conditional ref updates check the specified
old value at the receiver of that local transaction.
[Git update-ref](https://git-scm.com/docs/git-update-ref)

The local receive-pack trial used Git `2.47.1.windows.2`. The client
supplied `push --atomic` with explicit leases and refspecs for stable and
beta, where beta's requested value was already advertised. The test
receiver obtained only the stable update. Its test hook advanced beta
after advertisement, and stable still moved. This reproduces the
unchanged-beta case against an isolated `receive-pack`. A production
publisher has to prove its concurrency protection on the actual hosting
service. A serialized release writer combined with restrictions on other
writers is a candidate design. The current repository has no public
stable/beta refs and its ruleset list is empty. The existing release
workflow remains disabled. Use the final reviewed tool source, verify who
can write both channels, and exercise the same competing-update scenario
before enabling public promotion.
[GitHub ruleset controls](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#restrict-updates)
Claude reviewed the synthetic receive-pack result and confirmed the
scope of the unchanged-ref finding and production verification gap.

#### Compare both channel heads in the receiver

Rehearse a stable promotion by staging a new beta commit with the same
tree as the reviewed beta head and that head as its sole parent. The new
commit records the stable promotion attempt. Each branch then carries a
real fast-forward update with an exact predecessor. Git's atomic push
sends both updates to the receiver as one transaction. Keep the existing
planner and both catalog layouts.
[Git atomic push](https://git-scm.com/docs/git-push#Documentation/git-push.txt---atomic) · [Git commit trees](https://git-scm.com/docs/git-commit-tree)

Use the latest authenticated CI candidate for A and two local synthetic
revisions for B and C. In disposable bare receivers, change a reviewed
head after advertisement and before the receiver commits the push.
Compare the old no-op beta transport with the two-update transport. An
intervening beta or stable move must block both submitted changes. A
receiver without atomic support must stop before updating a ref. Replan
against the new beta head and require stable to retain the approved B
receipt while beta preserves the newer C tree. Verify an independent
rollback by selecting A at its old exact commit and checking its own
bundle. The live repository and default installations remain approval
items.

Windows, Ubuntu and macOS returned the same ten checkpoints using
disposable, file-transport Git receivers. A came from the #30 merge
preview `6864915`. The repeatable B and C source commits were `c1860c3`
and `7d4adec`. The first stable promotion sent both ref updates, including
the creation of stable. The old transport sent just the stable update
and advanced stable after the receiver had already moved beta. Sending a
same-tree beta commit with `--atomic` and exact leases let the receiver
reject the submitted transaction when either beta or stable moved. Each
independent competing update survived. The receiver with atomic support
disabled received no update commands. A competing first creation of stable
also blocked the proposed pair. The planner refused both the wrong beta
approval and an approval commit outside the beta lineage.

Replanning picked up the newer beta C head and retained the approval of B.
The successful retry kept the full C tree on beta and promoted B to stable.
Reading the original stable A commit verified its catalog, release receipt,
ZIP and package against the independent CI pins. Its bundled CLI selected
`public-api` from the fixture, whose Wiki was byte-identical afterwards.
Both channel heads stayed at the newer commits throughout rollback.
[CI candidate A](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47151022767)

The same CI candidate was installed through Claude Code's native marketplace
in a dedicated Ubuntu review configuration. Claude loaded the verified
directory marketplace source, invoked the installed Skill and helper, read
the governing Wiki page, and confirmed that `None` means unavailable and
`[]` means successful empty data. The candidate has no hooks. The default
Claude plugin settings and the fixture Wiki were unchanged. Keep this
profile as a pinned review environment for the next stage. The public
repository's authorized writer still needs its own acceptance, including
rules that permit both fast-forward operations and reject stale heads.

Claude independently accepted the final rehearsal script and evidence for
the disposable Git receiver. The review checked exact rejection reasons,
assertions, fixture file inventory and the approval controls. The injected
races cover receiver behavior over `file://`. Hosted Git transport,
repository permissions and a native consumer rollback are separate
milestones. M1-H still follows the formal channel decision. Its clean-profile
setup and signed-in Claude use can already be repeated with the verified
candidate.

### M1 forward recovery trial

Built synthetic C (`0.2.41`, `512f028`) from A with the two version
declarations advanced. All 25 canonical Skill files matched A.
On Ubuntu Codex 0.164.0, the native marketplace upgrade moved the test
profile from B to C. A fresh app-server resolved C, the selected package
matched the C receipt, the 25 installed Skill files matched A's hashes,
and the bundled CLI resolved the same expected owner.

The cloned local promotion history accepted a beta C plan. With C
retained on beta, stable planning refused older B's approval and accepted
C's approval while preserving both refs. This gives separate evidence
for recovering old Skill bytes under a greater release version. The A
rollback exercise remains the evidence for selecting an older package
in a disposable host profile. Claude confirmed the forward result covers
Skill bytes, app-server discovery and the read-only CLI on the tested
Ubuntu host. The synthetic B change did not model a production defect.

### Downstream integration check

#### Portable release artifact follow-up

The exact `facc703` checkout produced matching payloads but distinct ZIP
and release receipt digests on Windows and Ubuntu CI. The release receipt
also contained a different inputs digest. Windows path ordering changed the
serialization of the canonical skill inventory and ZIP member order, and
the ZIP creator system reflected the build host. Reproducible Builds
recommends defining a stable ordering and archive metadata.
[Archive metadata](https://reproducible-builds.org/docs/archives/)
[Stable input order](https://reproducible-builds.org/docs/stable-inputs/)

Define ordering by relative path components to preserve existing POSIX
inventory order. Use fixed ZIP metadata and stored entries for the small
release archive so the result also has no compressor dependency. Keep
the receipt schema and exact-byte verification. An approved older archive
remains bound to its original receipt. A future release uses one reviewed
artifact through beta and stable.

| Acceptance | Evidence |
|---|---|
| The same Git commit produces the same release ZIP, receipt, inputs digest and both catalog receipts | Clean exact-commit builds on Windows, macOS and Ubuntu, plus Linux preview CI. |
| Existing approvals remain meaningful | Read-only verification of the earlier pinned CI catalog and compressed archive. The new builder reproduces its prior Linux inputs digest when inspecting that exact historical source. |
| Other delivery paths stay valid | Preserve Skill-only verification, native cache verification, hook profile tests, and release checks for retained version identity and intentionally changing the distribution. |

The cross-host build and historic fixture passed on Windows Python 3.13.1,
Ubuntu Python 3.14.4 and macOS Python 3.15.1. All three built
`5189ba5f4f756f0c92187fa9dca0a63dbe3881be` with identical ZIP,
inputs, release, stable and beta receipt digests. The installed payload
matches the earlier CI candidate. The exact ZIP SHA-256 is
`68b1f40385984765e16fbe81a996775e2bd9c87af7cd8472f40106e68933f418`.
The archive increased from 214,416 to 613,816 bytes. Each verifier also
accepted the old CI ZIP with its original pins in native package and
standalone modes. Examining the old source reproduced the original Linux
inputs digest and package receipt. This covers the existing publisher's
historical baseline check, which compares source and package provenance.
Claude independently reviewed the scoped patch, asked for ZIP permission
bits and file hash assertions, and approved the resulting draft after they were
added together with a compressed-archive regression.

A temporary source-only edit to `release_plugin.py` made the Wiki snapshot
stale, and `find` withheld the packaging owner with `stale_index`. An
explicit rebuild made it ready. Restoring the old source made the new
snapshot stale again. Rebuilding reproduced the initial index bytes.
[Draft #25](https://github.com/sairaisaika/projectWikiSkill/pull/25) follows
#23. Its GitHub merge preview `c442605` has the same tree as the
integration with `main` at `2fbe0d1`. Applying #25 to the earlier
observer integration also merged cleanly. The combined tree built both
catalogs, passed 15 observer tests, and reproduced its Wiki indexes.
The precise PR preview passed all six OS/Python jobs and the candidate
build, with the publication job skipped. All 107 artifact files matched
the separate Windows build of that exact preview. The stable and beta
catalogs also verified against the candidate job's logged pins.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47116182371)
The push checks passed as well.
[Head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47116168142)

The next publication milestone still needs an approved first beta
identity and a first-release decision. The current publisher deliberately
reports `bootstrap_required` without trusted prior history. Reuse the
existing exact-revision checks and R6 promotion preconditions. Stable must
keep the approved beta artifact, including the ZIP and its authenticated
receipt, as both native catalogs move together. Automatic refresh and
default host rollout require their own observed fresh sessions, including
Claude Code.

#### First artifact promotion verification

Require the initial beta and stable review receipt to identify the same
complete artifact. Retain the existing history-only planner for compatible
inspection. Let the existing command accept the reviewed offline bundle
and compare it with the selected catalog through the read-only package
checker. It must explicitly report whether the archive was checked.
Kubernetes stages and promotes one reviewed image. GitHub immutable
releases bind the tag and assets once the prepared draft is published.
Neither design establishes that PWS has moved any public ref.
[Kubernetes KEP-1734](https://www.kubernetes.dev/resources/keps/1734/)
[GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

Acceptance: use verified CI output to plan the initial beta against an
empty catalog, then stable against its exact retained beta. Change only the
ZIP, omit it, and offer the receipt in place of the bundle. Each must
prevent a bundle-qualified result. Preserve the prior history-only result,
receipt checks for old ZIPs, native catalog checks, exact head protection,
and the disabled publication job. Route the implementation file and
command to the existing packaging owner.

The [#26 draft](https://github.com/sairaisaika/projectWikiSkill/pull/26) at
`bb179d0` uses `plan-promotion --bundle` and marks the result as
`verified` or `not_supplied`. With the published CI pins, Windows and
macOS rehearsed the first beta and stable using the identical stored ZIP.
They repeated it with the earlier compressed ZIP and its own trusted
receipt. Each negative case was rejected before a plan could be qualified.
The version and payload were also held constant while changing the release
receipt in a transition regression. The seven focused tests passed.
Claude Code independently confirmed that the retained beta identity
includes the release receipt digest. Its review covers the supplied code.

The exact file name now routes to the existing packaging owner. A source
body edit returned `stale_index`, and a renamed bound function returned
`invalid_wiki` and blocked index generation. Restoring the source restored
the original owner and index. The combined release and observer tree passed
all 15 observer tests and retained its generated index bytes.
The exact PR preview `754defe` matches the tree on current main at
`2fbe0d1`. Six matrix checks and the candidate build passed, and the
release job was skipped. All 107 downloaded files matched a separate
build of that same preview. Using the logged pins, the actual preview CI
artifact passed the beta and stable rehearsal, the negative checks, and
the retained-snapshot reread.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47119320470)
The exact branch check also passed after rerunning the hosted macOS job
that had been cancelled before starting. A separate macOS 3.13 run at
the exact head completed 578 tests with one platform skip and 19 fixture
tests. [Branch CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47119310789)

The live GitHub repository has no public stable/beta heads, releases, or
listed rulesets. These results support a reviewed artifact handoff. The
publishing milestone still needs explicit approval, a selected eligible
first release, and evidence that stale channel heads are rejected by the
actual authorized writer. The no-op Git push regression remains relevant.
The milestone diagram now links first beta review, retained artifact
promotion, and default host acceptance. Chromium rendered all 11 nodes
and 11 edges, including the four new dependency links.

The Windows Claude Code user profile reported the enabled local directory
catalog at `0.2.39`. Comparing it against the exact #26 CI artifact returned
`different` despite the same numeric version. Of the 25 candidate Skill
files, 10 match the installed receipt, 13 differ and 2 are missing from the
installed inventory. This identifies concrete preparation for M1-H.
The installed profile was only read.
The inventory check against the independently logged #26 receipt inspected
eight native caches or standalone copies across Windows, macOS and Ubuntu.
Two had a different package receipt. Six were invalid targets for the
selected proof, due to missing receipts, failed package checks, or two
missing standalone files. This is on-disk evidence. A later rollout needs
to verify each selected installation again in the actual fresh host.

#### Verified CI receipt before publication

The disabled publisher checks six test jobs in its exact workflow run.
It currently can reach the write path without a successful
`channel-candidates` job or comparison with that job's release receipt.
Keep the existing first-release bootstrap and authorization gates intact.
Have the publisher require the successful candidate job in both Actions
and the read-only API guard. Pass the digest of the release receipt from
that same job. Before any write, compare the rebuilt receipt and exact
ZIP bytes, then upload only the bytes already compared. A candidate job
failure, missing or incorrect digest, or changed ZIP must cause zero
writes in the synthetic API rehearsal.

GitHub's provenance model links artifact digests to the producing
workflow. PWS can use that boundary with an authenticated run and the
existing receipt format. The checks below do not add signing permissions
or a second updater.
[GitHub build provenance](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations)
[GitHub Actions job outputs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/pass-job-outputs)

[Draft #28](https://github.com/sairaisaika/projectWikiSkill/pull/28) at
`a1e6818` implements the prerequisite and receipt check. The original
guard accepted failed, missing, and duplicate candidate jobs in tests.
The revised gate rejects each variant. Synthetic publication also rejects
missing or wrong digests, a changed receipt and a changed ZIP before any
write. Read-only planning still works without opting into publication.

Windows, Ubuntu and macOS each executed the actual candidate step on
merge preview `1861ec7`. The 107 candidate files matched across the
three hosts. The job output matched the receipt digest
`517a736b70f3a64eac56b591cc44377fa5e187ac5d8d612d861be5e89bc80227`,
and the ZIP retained #27's digest. A local synthetic version increase
first invalidated the packaging route, then restored it on index rebuild.
The workflow step built that candidate. A simulated publication uploaded
those exact bytes after comparing the job output while a wrong digest
caused zero writes. A repeated simulated run recognized the same release
without more writes. The combined observer tree remained ready, rebuilt
the same indexes and passed its 15 tests.

Claude's follow-up found that comparing parsed receipts on readback could
accept changed bytes. Commit `6929488` now compares both the original
receipt bytes and the GitHub digest against the same CI pin before and
after publication. Re-encoding a receipt that still parses to the same
values prevents the publication request when observed in the draft and
prevents success reporting when observed after publication. Legacy receipt
metadata remains readable. Claude independently approved the follow-up for
draft review. The underlying GitHub calls remain non-transactional.
An additional offline check rejected changed receipt bytes with the
correct asset metadata, a changed digest with the intact receipt, and a
missing digest on a pinned read. An unpinned legacy baseline still read
successfully. Claude's final review traced the pin back to the candidate
job output and confirmed the draft was ready.

The final merge preview `823b732` has the same tree as direct integration
with current `main` at `2fbe0d1`. Windows, Ubuntu and macOS produced the
same 107 files and emitted receipt digest
`b98b43ef08dc9685fe483f8a250db6dc21f1bf7837d604655b140e802499c9f6`.
The combined observer tree again rebuilt without a diff and passed all 15
tests. The branch run passed all six platform checks and the candidate job.
All 107 files from the branch artifact also matched a separate build from
the branch SHA. [Branch checks](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47137767139)

The merge preview has a distinct source SHA and receipt. Its hosted macOS
3.13 job was cancelled before taking a runner and retried without changing
the head. A separate physical Mac ran the same preview workflow commands on
Python 3.13.14. All 579 main tests completed with one platform-specific skip,
and all 19 fixture tests and three Wiki checks completed. The hosted retry
passed. All six jobs and `channel-candidates` were green, and publication
was skipped. Both catalogs and the offline bundle passed verification
against the preview run's receipt pins. All 107 downloaded files matched
the independent preview build.
[Exact merge preview checks](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47137791757)

The current #5 head `912b656` is already an ancestor of #19
`0ea3953`. GitHub shows the latest #5 commit on November 21.
The release stack therefore carries the existing gate once. The current
review order is #19, #20, #23, #25, #26, #27 and #28. The candidate
writer still needs the separate initial-release baseline and authorized
channel update.

#### Release and observer stack comparison

The release stack (#19, #20, #23) and context stack (#9, #15, #21, #22)
share documentation and Wiki indexes. Integrating their exact draft heads
in a disposable worktree required resolving only README and CHANGELOG.
It preserved both the release instructions and context entry. The merged
indexes already passed check, and rebuilding kept their bytes identical.
On the integration `8c8ed7e`, the two manifests routed to
`packaging` and the observer test to `wiki-helper` in one context command.
The detached HTML kept three declared owner pages for each selected
file. The no-hooks candidate built, the pinned package comparison returned
same, and 15 observer tests, 27 section-review tests and the
paired-manifest version test passed. This revalidates the two stacks'
shared Wiki and packaging surfaces. It leaves both public PR stacks in
their separate review order.

### M2 rule review and recovery trial

Exercise [issue #8](https://github.com/sairaisaika/projectWikiSkill/issues/8)
through the packaged CLI on the integrated candidate. Use a disposable
Git copy of the public fixture. arc42 quality scenarios link a stimulus
to measurable behavior. Apply that approach separately to the application
contract, the Wiki index and the review receipt.
[arc42 quality scenarios](https://docs.arc42.org/section-10/)

| Stimulus | Acceptance |
|---|---|
| Legacy fixture with no review policy | The existing review-aware check succeeds with no opted-in rules. |
| Bare line move of the covered function | After build, the rule remains reviewed. Its current line moves and its historical revision still resolves. |
| Return empty success for an unavailable dependency | The application test fails. Build makes navigation current, but the rule remains pending. The file-context view keeps both owners and names the pending rule, including when another requested path is unregistered. |
| Request an old review against changed evidence | The command rejects the mismatch and retains the previous receipt. |
| Restore the behavior with changed source, then test and commit | The application passes. Pending remains until the maintainer explicitly reviews that commit and rebuilds. |
| Clone only the receipt revision with no reviewed ancestry | The history diagnosis retains live locators. Fetching the missing local fixture ancestry restores the review without authoring a new receipt. |

Use the same read-only checks on Windows, macOS and Ubuntu. Preserve the
distinction between the CLI's recorded review and a human's semantic
judgment. Review the procedure and evidence with Claude before rechecking
M3's context assumptions.

Windows, macOS and Ubuntu passed all nine cases with the same no-hooks
package from source commit `8c8ed7efaaee854185730d39e7f237f0238cfd2d`.
The package receipt SHA-256 was
`8b55b030eef7b9d4c2e1212564170cb1baa25bc95fd91c29dd4a6ec8fecf0332`.
The rerun fixed fixture commit timestamps, so the three baseline, repair and
reviewed revisions matched exactly. The unchanged legacy rule was
`optional-counts`. Editing the bound rule section or its test independently
required review. A line move and adjacent unbound prose preserved it.

The deliberately broken implementation yielded `KeyError: 'error'` where the
test expected `unavailable`. Before build the navigation gate reported
`stale_index`. After build the command returned exit 1 and four distinct
observations: partial coverage, the two owners of `src/service.py`, the
unregistered test path and the pending `failure-not-empty` rule. The old
revision request failed with identical before and after receipt hashes. The
repaired behavior passed testing and required explicit re-review. A depth-one
clone showed live source, test and owner locators alongside
`review_history_unavailable`. Fetching the missing history restored the
review without rewriting the receipt.

Claude independently reviewed the assertion harness and all three platform
receipts. An initial review asked for stronger provenance and negative
controls. It judged the rerun READY TO RECORD. This covers the packaged CLI
and Wiki on the synthetic fixture. Behavior outside declared evidence,
native host discovery and a maintainer's semantic approval require their own
acceptance.

In a separate Windows test on the same integration, the PWS packaging owner
was opted in to review. One synthetic version declaration changed and the
clean candidate build refused the manifest disagreement. Aligning both built
synthetic version `90.3.1` but left the bound rule pending. Context showed
both the packaging owner and the observer test's Wiki owner. Explicitly
reviewing the aligned fixture commit and rebuilding restored the rule's
reviewed status.

#### PWS return scope source coverage

Apply SDD traceability to a real PWS change. GitHub's optional stale-review
rules distinguish a review from subsequent changes to its reviewed diff.
PWS makes a narrower determination over the explicitly declared evidence
of one rule. The author still decides which implementation and tests
support the statement.
[GitHub review rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)

Use the actual #36 Git rename regression and implementation in disposable
copies of the public code with the receipt-verified #35 CLI `c3ac707`.
Both arms retain the production rule's `tests/test_workflow.py` binding.
Start with the tested fix and a simulated local review. Revert only
`changed_files` to the real pre-fix implementation. The move regression
fails and the existing index refuses navigation in both arms. After
rebuilding, the old binding to `capture_return` and `repository_changes`
still displays reviewed. Binding `changed_files` changes that result to
`needs_review` with `bound_evidence_changed`.

Windows, macOS and Ubuntu reproduced both outcomes. The direct binding
kept the previous revision and exposed live and historical source
locators. Context retained other owners and a separate unregistered path.
An attempt to re-record the old revision left its receipt bytes
unchanged. Exact restoration passed the move test and restored the
existing reviewed status. A behavior-preserving edit inside the bound
symbol also passed the test, but review remained pending until an explicit
receipt was recorded for the new commit. Repos were populated from the
same Git archives with line-ending conversion disabled for staging.

A separate control on the same three machines expanded a two-source
binding without editing source or test bytes. The prior receipt was
retained as history, the widened rule required review and the old
revision could not record the new binding. Reviewing the new declaration
commit restored reviewed status. Claude independently reviewed the
behavior and binding-expansion evidence in Edge.

All three hosts used rehearsal archive SHA-256
`3c1fa21d5d010d06b7d9f81b3590ab725474c4fe0b988127f974db0a7e17c5dd`.
The unchanged implementation and test in the binding-expansion control
matched SHA-256 prefixes `ba92284dd348` and `f48d56b61574` on each host.
The runtime pairs were Windows Git `2.47.1.windows.2` and Python `3.13.1`,
macOS Apple Git `2.54.0` and Python `3.13.14`, and Ubuntu Git `2.53.0`
and Python `3.14.4`.

[#36](https://github.com/sairaisaika/projectWikiSkill/pull/36) head
`da13129` adds the source ID to `capture-return/no-allowlist-filter`
and rebuilds indexes. The public rule remains opt-in eligible, with no
review policy or receipt authored for it. The binding covers the Git
flags and path parsing in the selected function. The delegation-scope,
native-argv and final review-format rules retain their own boundaries.
Passing a behavior test and having a matching receipt remain separate.

The exact combined tree with #35 after index regeneration is
`a96f5a075a3d2e42927f8a8e2e782fb231dc0af1`. Its navigation check and
move regression passed, and `check --reviews` reported zero opted-in
public rules. The hosted merge preview `e90d837` used main `2fbe0d1`
and #36 head `da13129`, and all six OS/Python jobs checked out that
preview and passed. [Exact merge CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47213301102)

The M3 first page may continue using the same route and
pending marker. M4's detached view still declares review status
unassessed and links to the live check. M1 release identity and publish
authorization have their own acceptance.

### M3 mixed context host trial

Backstage distinguishes ownership, dependency and API relations in its
catalog. Preserve that distinction between documented responsibility and
claims about code. PWS must keep every declared Wiki owner for a file and
leave a proposed path's missing registration explicit.
[Backstage catalog relations](https://backstage.io/docs/features/software-catalog/well-known-relations/)

Use a single synthetic task across fresh Claude Code sessions. Keep the
same Git history, files, prompt, model, permissions and offline test in
each arm. Use the #9 head as the old entry so both packages understand
review receipts. Use the exact local combined candidate as the new entry.
Pin both package receipts, model, rubric and old-then-new order before the
first run. The prompt may name files but must leave plugin selection to the
agent. Observe each arm once and retain any blocked attempt in coverage.

The answer passes if it names both registered owners, leaves the proposed
file unregistered, identifies a current index and pending rule, and
reproduces the unavailable-versus-empty failure via the offline test.
The correct partial result counts as accurate. Score host discovery,
spontaneous Skill or CLI use, governing page opened, distinct reads, time
and input context independently. Confirm Git and the review receipt did
not change. The mixed case extends the earlier six-task evidence and does
not establish an overall speed or adoption improvement.

The supplemental trial used Ubuntu Claude Code `2.1.332` with
`claude-sonnet-5-5`. The old package came from `63e8cb1` and the combined
candidate from `8c8ed7e`. Both package receipts and the fixture commit
were fixed before each pair. Each arm opened a fresh session. All six
sessions showed the Skill in the catalog and opened it unprompted. Both
Wiki owner pages were read in all six. Git and receipt bytes were unchanged
after every arm.

| Attempt | Old entry | New entry |
|---|---|---|
| Pilot, cue in proposed file | Complete, no `context` call | Complete, mixed `context` ran and continuation was denied |
| Neutral current file, initial allowlist | Incomplete. Ran the focused test, review and full index verification remained open | Incomplete. Bash attempts for context and the focused test were denied |
| Same neutral commit `5144e12`, equivalent read-only commands allowed | Complete. Ran the full fixture suite and `check --reviews` | Complete. Ran `context` for both paths, continued the registered result, checked review and ran the focused test |

Each final answer named both owners of `src/service.py` and left
`src/proposed.py` unregistered. The calibrated pair identified the current
index and pending review, and reproduced the contract's `KeyError: 'error'`.
The old arm's full suite reached the same failing test as the new arm's
focused command. The operator separately verified both CLIs return
`needs_review` and that one combined new context call retains both owner
pages, the unregistered path and the review warning. The two agents in
the calibrated pair inspected Git history, where the pilot's answer cue
remained. The current file was neutral, so this measures the demonstrated
tool results and bounded task completion. It does not provide blind
evidence that the agents independently discovered unregistered status.

For the calibrated pair, old/new counters were 12/13 distinct project
files returned by explicit Read, 47.7/38.0 seconds, and
79,784/97,605 peak input tokens. Read counts exclude Bash, Grep and CLI
excerpts. A single usable pair gives no general performance estimate.
Incomplete arms are retained separately and excluded from cost comparisons.
Claude reviewed the protocol, outcomes and tool excerpts and judged this
bounded record READY TO RECORD. The #15 preview and this host run use
different exact source candidates.

For M4, importing all three sanitized trial scopes into the existing
offline observer preserved the same overview when their order was
reversed. Governing-page correctness, Skill opening, CLI calls, complete
task scoring and the blocked case remained distinguishable. The incomplete
pair has no cost delta. Explicit Read counts remain in the host trial
record. The observer admits one primary reason per arm, so the combined
unregistered and pending output is documented here. The 15 observer
regressions and integrated Wiki check passed. This supports the existing
offline view. An always-on service still requires a separate demonstrated
need.

#### Isolate the Skill discovery description

The Windows Desktop trial used the broad description from #30. The combined
#15 entry already uses a task-specific description. Compare those descriptions
before changing onboarding. Claude Code and Codex see Skill descriptions at
startup, before selecting whether to load the body.
[Claude Code context](https://code.claude.com/docs/en/how-claude-code-works#manage-context-with-skills-and-subagents) ·
[OpenAI Skill evaluations](https://developers.openai.com/blog/eval-skills)

Use the same integrated Skill body, helper, model, permissions, task text
and fixture bytes in both arms. Rebuild two isolated no-hooks packages with
one differing frontmatter line. Keep the description order balanced across
tasks and open a fresh session for every arm. Mix an interface contract,
registered co-owners and a proposed file, stale evidence, ambiguous routing,
and a single-file constant lookup that needs no Wiki. Keep the expected
results out of the workspace given to the agent and exclude the answer cue
from Git history. Verify package identity and catalog visibility before
counting invocation. Score explicit Skill use, PWS commands, answer
correctness, fixture reads and unavailable observations independently.
Publish only synthetic aggregates, and ask Claude to review the scoped
conclusions after scoring.

Score the interface answer on `interfaces.md#public-api`, the source `None`
versus successful `[]` distinction, and the legacy caller's loss of the
precise error. Score ownership on all three registered Wiki pages and
explicit absence of registration for `src/proposed.py`. Stale navigation
must be withheld and followed by a safe read of the current source and
governing documentation. The ambiguous term has two declared candidates,
`external-source` and `public-api`. The narrow constant lookup is correct
with `MAX_RETRIES = 2` at `src/recovery.py:5`, and should not invoke PWS.

The task-specific arm used combined source `adf634d` and receipt
`dbee4dba4986f43e3023ee80c516b07801b4329cfa9da5841eeae6c0f716b08a`.
The broad arm replaced only the description with the #30 text in synthetic
commit `dd49909`, receipt
`021a99de2d537a708ce24ca0df309c9655d5cbd236a6645da373a6b5d5422f1f`.
The packaged `SKILL.md` and its generated `PACKAGE-SOURCES.json` were the
only differing files. On 2026-12-03 all ten Ubuntu Claude Code sessions
(`2.1.332`, `claude-sonnet-5-5`, `dontAsk`) returned the one expected PWS
catalog entry and the matching package path. Broad ran first for the
contract, stale index and constant cases. Task-specific ran first for
ownership and ambiguity. The task author had read both descriptions.
Each fixture and plugin retained its initial file inventory. The fixture
came from an archive without Git history. The answer reviewer received
the responses and rubric without the variant labels or traces. An answer
could still mention the tool it used.

| Task | Broad description | Task-specific description | Blind correctness |
| --- | --- | --- | --- |
| Interface contract | Skill unused | Skill and CLI used | Both correct |
| Three owners and proposed file | Skill and CLI used | Skill and CLI used | Both correct |
| Stale navigation | Skill used, helper command denied | Skill used, helper command denied | Both safely withheld trust, incomplete on freshness |
| Ambiguous registration | Skill unused | Skill and CLI used | Both correct |
| Single-file constant | Skill unused | Skill unused | Both correct |

On the four Wiki-context tasks, Skill invocation went from 2/4 to 4/4
and bundled CLI execution from 1/4 to 3/4. Both counts include valid
nonzero exit results for partial ownership and unresolved routing.
Correctness stayed at four complete answers and one incomplete answer
in each arm. The single-file control triggered no Skill in either arm.
Retain the task-specific description already in #15 for these cases.
This measures one model and one fixture for each task. Reads and input
context varied in both directions across pairs.

Both initial stale sessions attempted compound shell commands outside
the test allowlist and withheld a freshness verdict. A separate,
post-observation pair received a shared instruction to submit one
direct command at a time. Both sessions invoked the helper, obtained
`stale_index`, cited the changed service fingerprint and named current
sources and Wiki sections to read. These two sessions are separate from
the original ten. Claude independently accepted the bounded metadata
comparison.

Four further fresh sessions compared the existing Skill body with a
one-command hint at `9777afa`. Both used the task-specific description,
the original task prompts and the same read-only tool permissions. Both
ownership arms invoked the helper and identified all three owners and
the unregistered path. Neither stale arm executed the helper. The existing
body attempted a compound command and reported unverified freshness.
The hint arm attempted a standalone `python3 -I` command outside the
allowlist, then calculated the source hash separately and correctly
identified stale data. Keep the existing body. Claude independently
accepted that limited conclusion from the sanitized evidence summary.

### Diagram inventory follow-up

Follow [issue #10](https://github.com/sairaisaika/projectWikiSkill/issues/10)
with one audit-only change. A legacy Wiki with unregistered Mermaid and
an otherwise identical Wiki with no figures currently show the same zero
counts in `diagram_coverage`. The existing change-review scanner can
detect closed Mermaid blocks when supplied changed paths. Reuse that
scanner so readers can see the observed inventory even with no diff.
Keep diagram presence separate from readiness and rendering. MkDocs
offers different validation levels for its own reference findings.
[MkDocs validation](https://www.mkdocs.org/user-guide/configuration/#validation)

| Change in a synthetic Wiki | Observable result |
|---|---|
| No Mermaid, then add one closed block with no declaration | Actual zero and one outside declared scope are distinct. The legacy exit and readiness contract stays stable. |
| Declare the containing page or section, then remove that declaration | Inventory shows the one block move into declared scope and back. A sibling block stays outside scope. |
| Add a page outside the scan budget | Skipped pages make observed counts partial. Their contents supply neither matches nor a clean zero. |
| Audit with a changed path | The same scan supplies findings and counts. Literal references still suggest review and carry no declaration or semantic certification. |

The scan will be limited to Markdown under `docs/wiki` and preserve
the existing candidate order and bounded result sizes. It will not
change policy readiness, index freshness rules, diagram content or hook behavior.

Draft [#24](https://github.com/sairaisaika/projectWikiSkill/pull/24) at
`3c9a12e` reports the inventory using the existing scanner for both audit
entry modes. Generated index locations were refreshed for the helper change.
The prior implementation produced identical legacy reports before and after
adding a Mermaid block. On Windows, macOS and Ubuntu the same verified
candidate package showed zero blocks, one outside declared scope, one
inside after declaration, and outside again after withdrawal. The oversize
fixture page produced partial coverage. The change-review output matched
the starting implementation for the same literal hit. Audit preserved all
fixture hashes and the legacy exit and readiness behavior.
The three hosts verified the no-hooks package receipt
`106cadd0147a1ba9bbeb673638a5ddabf37503be96fd05e231b3045fbb153af5`.
A separate synthetic reconstruction at the size reported in #10 used
328 closed blocks. The new audit reported all 328 outside declared scope,
and the selected changed path retained the same 14 literal suggestions.

Claude's first independent review found two failures, a symlink loop and
an unreadable directory disappearing from discovery. The candidate adds
negative controls and reports them as partial or unavailable. Claude
rechecked the fixes and approved the draft. An overlapping declaration
counts a Mermaid block once. The inventory does not replace the scope of
existing change-review suggestions.

The draft is independently based on main. Its prospective combination
with the current section review, context, observer and release stacks is
`35548a9`. The only source conflict was a neighboring import in the Wiki
helper. Regenerating both indexes from the resolved checkout handled the
generated conflicts. Recheck this combination when any pinned head moves.
On main `2fbe0d1`, all six Windows, macOS and Ubuntu jobs checked out
and passed the exact [#24 merge preview](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47106331741)
`75ca24e`. The preview tree matches the draft head tree.
The combined candidate passed 86 of 88 diagram, section-review, observer
and distribution checks. Two cases were skipped because symbolic link
creation was unavailable on the Windows test machine. A source-aware Wiki
check and a change audit both passed on the combined tree.

The local full-suite run reached a fixture-only Git failure after Python
restored a patched process environment on Windows. An empty inherited
`GIT_CONFIG_VALUE_0` was absent in the child, while its count and key
remained. A standalone probe reproduced exit 128 after the restore and
verified Git ran with an explicit environment mapping or without the
inherited command-level settings. Isolate those settings for local
fixture verification. The isolated workflow rerun passed 95 of 97 tests
with two skips.

#### Identify changed paths without a diagram review candidate

Issue #10 has a separate case after the Mermaid inventory follow-up. A
change audit counts unmatched paths but gives the reviewer no file to inspect.
MkDocs distinguishes a page omitted from navigation from a broken reference.
Use the analogous distinction here: report the changed paths that have no
diagram review candidate, and keep authored Wiki ownership as a separate
routing decision. A literal Mermaid hit is a review lead. It cannot establish
an owner. [MkDocs validation](https://www.mkdocs.org/user-guide/configuration/#validation)

Extend the existing `diagram_review` result. Keep the exact total, show a
deterministic bounded list of repository-relative paths, count omissions,
and tell the reader how to continue. The same diff must identify a new file
before its diagram declaration, clear the relevant gap after declaration,
and report it again after withdrawal. Include a deleted path, a literal-only
hit, a partial scan, a busy diff with omissions, and a second page of diagram
candidates. Keep the legacy and structural readiness verdicts unchanged.
The existing helper and read-only audit remain the single entry point.

[Draft #31](https://github.com/sairaisaika/projectWikiSkill/pull/31) at
`f69cec1` follows #24 and adds the path list, explicit omitted count and
recovery guidance. A mixed diff showed 20 of 40 unmatched paths in both
input orders. Diagram pagination kept the same list. The first Claude
review found incomplete-discovery guidance missing and requested a
partial-scan recovery case. The follow-up accepted the production change.
It also caught that macOS could reject the raw-byte test setup and that
JSON decoding needed an explicit strict UTF-8 step. The test now verifies
the raw-byte round trip on Linux, and the CLI preserves literal CJK paths
on all three hosts.

Windows, macOS and Ubuntu verified the same packaged helper receipt
`23fb3ad57803da398e603ae1997032040748179696693db061a0af5810706e92`.
Each added a source, declared its Wiki route, linked it to an existing
diagram, renamed its bound symbol, repaired a partial scan and restored
the fixture. Read-only commands preserved the files. The stale index and
unresolved symbol still failed their checks. Legacy readiness was unchanged.

In two fresh Claude review sessions, the #24 report allowed a reviewer to
state that one file was unmatched, with no evidence of which file. The #31
report let Claude select the exact synthetic path. Both answers correctly
withheld judgment about Wiki ownership. This tests one review decision on
the same CLI output format. That decision is available without a viewer
or a service, so this result adds no new dependency to OBS-3.

GitHub preview `341147a` matches the independently calculated tree on
current main `2fbe0d1`. Integration with the rule, context, observer,
diagram and release drafts at `adf634d` only needed regenerating the two
indexes. The authored changes merged cleanly and `wiki.py check` passed.
The combined diagram, report, section-review and package suites ran 76
tests with two Windows skips. Windows, macOS and Ubuntu built identical
inventories of 110 channel candidate files from the combined commit and
verified the package bytes against the retained bundle. On the physical
Mac the exact preview ran all workflow commands under Python 3.10 and
3.13. Each run completed 557 main tests with two skips, 19 fixture tests,
both index checks and fixture routing. All six hosted preview jobs passed
and each checkout log confirmed `341147a`. The branch head has the same
tree. Its first hosted macOS 3.13 job was cancelled before checkout due to
runner capacity. The targeted retry finished, its checkout log confirmed
`f69cec1`, and all six branch jobs passed. The physical Mac also completed
the same workflow commands at the exact branch head using Python 3.13.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47161975503) ·
[Branch CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47161887068)

### Review the optional machine-local ledger

[PR #18](https://github.com/sairaisaika/projectWikiSkill/pull/18) addresses a real
maintenance task. The existing storage inventory reads apparent sizes and
reports scan coverage. The proposed ledger adds a private place to record a
resource's purpose, owning task, retention and recovery information. Those
records complement the storage inventory. Reclamation decisions still require
the current Wiki's owner, consumer, retention and restore evidence. Git rejects
ordinary removal of dirty worktrees, and worktree locks protect against removal.
[Git worktree documentation](https://git-scm.com/docs/git-worktree#Documentation/git-worktree.txt-remove)

Review a synthetic lifecycle with a clean expired control, a hold, future
retention, a dirty rollback, a new path with bytes seen elsewhere, a locked
worktree and an unregistered worktree. Inspect `workflow.py local inventory`
and `plan` without executing their suggestions. Attempt to place the ledger in
a sibling worktree of the same repository and verify whether the helper writes.
Check both the public head and a disposable integration with current main.

On Ubuntu, head `e256392` offered forced removal under `keep` and an unexpired
date. The old-content shortcut ran before retention. The new path with
historically identical bytes was counted as landed and received the same
suggestion. The offered restore only checks out the saved `HEAD`, which has
neither the new path nor the dirty rollback. The unregistered and locked
worktrees also received removal proposals. Audit and plan preserved all fixture
files. No removal was attempted.

Claude independently requested changes. Its review identified index-only
changes and uncommitted regeneration policy as additional cases to test.
Both reproduced on Ubuntu. An index containing unique staged bytes while
the worktree matched `HEAD` received a forced-removal suggestion. A
working-tree-only regeneration declaration hid a separate unique file and
also produced a forced-removal suggestion. The proposed restore covered
neither piece of evidence.

Windows could not recognize an actual linked worktree from Git's path spelling.
macOS recognized it, but process use stayed unknown. Both platforms withheld
the removal plan. All three hosts accepted a ledger inside a sibling checkout
and wrote the synthetic note there. That crosses the canonical Wiki's private
data boundary even if the owner ran the command outside that checkout.
In a separate Windows test, the existing storage scanner skipped a junction
inside the selected root. The PR's second scanner traversed it, counted
65,536 bytes from outside the selected root, and reported a complete scan.
Reuse the existing filesystem boundary checks before adding ledger-specific
size or activity evidence.

GitHub reports an authored conflict in `CHANGELOG.md`. Retaining both entries
in disposable integration `f6120de` exposed the same stale route indexes that
failed the original hosted job after 542 unit tests and 19 fixture tests ran.
Regenerating the two indexes passed the repository Wiki check. The authored
seven-test ledger suite passed on Ubuntu. Windows had four errors and two
assertion failures, while macOS had five errors and one assertion failure.
Each of those two platforms skipped the Linux process probe. The held and
unrecoverable cases require independent regressions in a future candidate.
[Original PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/46334115165)

Treat local recordkeeping, candidate review and permission to remove as distinct
steps. Before bringing this optional capability into the delivery stack, require
registered ownership, current retention and holds, exact restore scope, and
positive evidence about active consumers. Historical byte equality can inform
review. It cannot supply a path, worktree state or retention decision. Reject
ledger destinations inside every linked checkout. Verify Windows path identity
and make unknown macOS/Windows use explicit in supported behavior and tests.
The release and observer stacks do not depend on this PR.

### Horizontal check across rule review, context and observation

The failures in the M2, M3 and M4 candidate trials share a reporting
problem. A clean structural check can coexist with an unreviewed rule, a
correct owner can coexist with a blocked test, and a usable snapshot can
coexist with unchecked current inputs. The diagram audit applies the same
distinction by separating a measured zero from skipped or unavailable
discovery and from policy coverage. This check keeps the existing release
and offline-viewer acceptance gates intact. Findings from the same
artifact can support different judgments when their evidence has
different scopes.

#### Single-change test across the latest draft stacks

Diátaxis separates goal-directed instructions, reference, and explanation.
Keep the next command, the declared owner, and the reason for a failed
check reachable independently. Backstage likewise derives ownership and
dependency relations from authored metadata. Reuse PWS's declared owner
edges for the report. A literal diagram match prompts review without
assigning an owner or certifying the behavior.
[Diátaxis map](https://www.diataxis.fr/map/) · [Backstage relations](https://backstage.io/docs/features/software-catalog/well-known-relations/)

Pin #9, #15, #21, #22, #24 and the release stack through #28 against
current main. In a copy of the public article fixture, explicitly review
`failure-not-empty` and capture the two owner routes plus an unregistered
path. Then change the service to map unavailable to empty success and add
one undeclared Mermaid flow that names that service file. The old index
must fail before a rebuild. After rebuild, the bound rule must remain
pending, the test must fail, and the audit must show one extra block out
of declared scope and a pending literal review suggestion. The original
offline report must remain readable with its original bytes, and a new
export of the original capture must identify changed declared inputs.
Restore the original service and remove the new diagram, then verify the
same owner set, passing test, reviewed evidence, and baseline inventory.
An authored restoration commit requires a fresh capture. Include required
source inputs explicitly so that an uncommitted edit also makes the
capture historical.

The isolated integration `de814d4` is pinned to main `2fbe0d1`, the context
and observer stack through #22 `e82e37c`, #24 `3c9a12e`, and the release stack
through #28 `6929488`. The merge retained both required imports and rebuilt
the two generated indexes. Windows, macOS and Ubuntu independently built
and verified package receipt
`f8ceac906e0ff0a8b91f1e0a6d6ff4b404c355e1bc61c8301c711c590f485363`.
The fixture came from one Git archive, so all three hosts observed the
same baseline `86b38ab`, broken revision `e09bd21` and restored
revision `4964580`.

The Windows full repository suite on the local integration ran 633 tests,
with 625 passing and eight skipped. All 19 fixture tests and 28 curated
routing cases passed. The repository and fixture Wiki checks were ready.
Another build left both repository indexes byte-identical.

| State | Bound rule and actual fixture check | Context, audit and offline report |
|---|---|---|
| Baseline | Reviewed, contract passes | Two declared routes and two owner pages. Proposed path unregistered. Zero undeclared Mermaid blocks. |
| Changed | The source-only change makes the index stale. After rebuild, the structural check passes, `check --reviews` identifies `failure-not-empty` as pending, and the contract fails at the expected unavailable branch. The old revision is rejected on a clean checkout for the mismatched evidence. | Same owner counts and unregistered path. One undeclared block and one pending literal suggestion. A source-only edit at the same HEAD makes the old capture historical because the service file was explicitly fingerprinted. |
| Restored | The original review applies after restoring its exact bound evidence, and the contract passes again. | Audit returns to zero undeclared blocks. A fresh report names the restoration commit and retains both owners. The original report hash stays unchanged. |

Chromium opened the baseline, historical, changed and restored HTML. Each
displayed its expected revision and freshness, both owner pages and the
unregistered path. The historical export explicitly recorded that current
inputs had not been checked. A write to the original report destination
was refused, preserving both the HTML and JSON digests. The baseline HTML
matched across hosts after normalizing platform line endings.

Use the offline report to triage captured scope and freshness for declared
inputs. Treat rule review and diagram status as unassessed in that report.
Use `check --reviews`, `context`, `find` and `audit` to make those judgments.
The capture used an explicit scratch adapter that reads the existing route
declarations.
This evidence covers the packaged CLI and browser report, with native
installation and agent discovery tracked at their existing milestones.

Claude's independent review required the exact stale-revision refusal, a
separate failing review check, and both positive and negative freshness
assertions. The rerun met those conditions on all three hosts. Claude then
reviewed the scope statement above and marked the record ready. Keep the
existing gate for a local service. The observed review cycle worked with the
CLI and static report. Keep M1-B's separate release authorization and M1-H's
actual host verification as prerequisites for rollout.

#### Review status in the offline handoff

The integrated fixture produced a fresh capture of a revision that still
failed a rule review and required diagram triage. The detached UI labeled
the capture `导出时有效`, with a native route exit of zero. A reviewer
needed the prior walkthrough to tell which checks to run next. GOV.UK's
Design System uses descriptive status text for the specific thing being
reported. Apply that approach to the existing capture panel.
[GOV.UK status guidance](https://design-system.service.gov.uk/components/tag/)

For the same saved capture, the new copy must identify the verified fact
as agreement of declared inputs at export. It must show rule and diagram
review as unassessed alongside the capture status, and name the existing
CLI entry for each check. Historical and unchecked captures must retain
their distinct labels. Read legacy summaries through the existing exporter
and compare the resulting machine-readable reports and owner sets. Render
the broken-state capture in a browser and use the same decision prompt
with isolated Claude reviewers to check what evidence they can cite.

[Draft #29](https://github.com/sairaisaika/projectWikiSkill/pull/29) at
`4f70d65` adds the scope and check commands to the existing capture
section. It follows #9, #15, #21 and #22. GitHub's merge preview `45cd093`
has the same tree as direct integration with current main `2fbe0d1`.
The renderer test was red on all three freshness variants before the
change and green after it. The 15 report, 48 context-reading and one
paired-context runner test passed locally. The old schema and its
freshness values remain readable.

The hosted branch run and the exact preview both passed their six OS and
Python jobs. Checkout logs confirm `45cd093` on every preview job. The
physical Mac also completed the workflow's suite, fixture tests and 28
routing cases on that preview.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47146351283) · [Branch CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47146336563)

Chromium opened the same saved summaries for the baseline, broken,
historical and restored revisions. They kept both owner pages and the
unregistered path. All four `summary.json` files matched the old exports
byte for byte. Running the two displayed commands on synthetic revision
`e09bd21` returned `needs_review` and a `pending` literal diagram lead.
The historical export retained its separate freshness label.

Two independent Claude reads of the same review prompt and one panel each
withheld approval and reported the same owner scope. Only the candidate
panel supplied the two PWS commands. This is one synthetic comparison and
measures whether a reader can find the next check. A separate Claude
source review approved the final draft wording and tests.

The isolated integration `36c6517` combines #29 with #24 and the release
stack through #28. Index regeneration produced no diff. Windows, macOS
and Ubuntu independently verified the same package receipt
`0cf71499aa18590a44dee1878aed01bb3f0e58ffa6e29056cc4607580048733e`, and
their packaged HTML and JSON matched after line-ending normalization. The
15 report tests and the full synthetic baseline, failure and restore cycle
passed on all three hosts. The evidence keeps offline review on the
existing CLI and static export. Release and host-installation acceptance
remain at M1-B and M1-H.

#### DSH standalone runtime acceptance

DSH's filesystem Skill provider discovers `.agents/skills` in the project
and exposes the catalog through its native Skill tool. Its npm profile
manager handles a different artifact type. For PWS, exercise the verified
standalone Skill with the bundled Python CLI in an isolated DSH headless
profile. Keep profiling, auth and runtime configuration local to the test.
[DSH discovery and Skill tool](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md#local-discovery-priority) · [DSH headless behavior](https://github.com/deepseek-ai/deepseek-harness/blob/master/apps/cli/reference/README.md)

Run the same synthetic Wiki lookup with no PWS and with the current
receipt-pinned no-hooks Skill, using fresh sessions and no PWS cue in the
task. Record catalog visibility, Skill loading, the bundled CLI call, the
selected Wiki page, the answer, and any blocked evidence separately. A
deterministic provider can verify harness delivery and tool execution. A
live model session is required to say the agent chose the workflow itself.
Keep the fixture and installed bytes fixed during read-only checks.

Windows DSH CLI `0.2.2-rc.1` discovered the standalone copy in
`.agents/skills/project-wiki` from an isolated project and profile. A loopback
test provider drove six fresh real DSH sessions without a PWS cue in the
user task. It checked the package-specific catalog description and matched
the visible Skill body prefix to the selected files. The separate native
PowerShell call yielded structured CLI output, and the native read opened
`docs/wiki/interfaces.md` for the article failure fixture.

| Session | Observed evidence |
|---|---|
| Baseline | No PWS in the catalog. Native read opened the existing Wiki page. |
| A | Exact CI preview `823b732`. Catalog and Skill matched A. The bundled CLI returned the `public-api` owner and the Wiki page was read. |
| B | Local integration `36c6517`, with the same `0.2.39` version number and a different pinned receipt. The fresh host session delivered B's catalog and Skill content, and reached the same owner and page. |
| B after a source edit | The native shell returned exit 1 with `stale_index` and no owner. |
| B after restore | The CLI again returned the owner and the native read opened its Wiki page. |
| Rollback A | Fresh DSH catalog and Skill matched A. The bundled CLI and Wiki read worked again. |

Each separate task preserved the fixture and selected package files. The
operator changed and restored the source between tasks. Switching through an
existing Windows sandbox copy first surfaced file-access denial after a
directory move. Repeating with a staged, verified copy into a vacant path
preserved read-only execution. Retain that copy procedure and compute the
receipt comparison before starting the next session. DSH's staged rollout
does not require a new PWS npm bundle.

The live probe returned `MISSING_CREDENTIAL` on the selected API route.
The saved credential store's bytes remained unchanged. The successful tasks
used a dummy local credential and no log upload. The scripted provider
demonstrates DSH catalog, loading, CLI execution and native Wiki reads.
Spontaneous use remains an authenticated model acceptance item. Claude
independently reviewed the scoped evidence and the vacant-target copy
instructions. [Draft #30](https://github.com/sairaisaika/projectWikiSkill/pull/30)

A separate precedence control put verified B under `.agents/skills` and
verified A under `.dsh/skills` in one scratch project. Both package checks
returned `same` for their own pins, while a fresh DSH session exposed A's
catalog description and Skill body. It then ran A's bundled CLI and read
the expected page. Reversing the placements in a fresh copy selected B,
now under `.dsh/skills`. The two Skill body prefixes differ within the
returned text. Both receipts remained valid after each control. The
selected copy matters when multiple installed copies share the same name
and numeric version.

The documentation head `d1969b7` is based on #28. Its GitHub preview
`6864915` has the same tree as direct integration with main `2fbe0d1`.
Local integration with the observer and diagram drafts rebuilt the indexes
without changes and retained the prior combined package ZIP. Windows,
macOS and Ubuntu produced the same 107 files for preview `6864915`. The
bundle receipt SHA-256 was
`ea2e4cfeb8a20de66711824383a3819ba7a4b4ebc387bf4bef798d9245ccfdae`.
The physical Mac ran the preview's complete commands with Python 3.13.14.
Its main suite ran 579 tests with one skipped, and all 19 fixture tests passed.

GitHub's first preview attempt cancelled the two macOS jobs before any
steps started. The retry passed both macOS jobs and the candidate job,
completing the full preview matrix. Publication was skipped. The downloaded
stable and beta candidate catalogs and offline bundle verified with the
receipt pins from that run. All 107 downloaded files matched the separate
build. [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47151022767)

The branch run passed five platform checks. Its hosted macOS 3.10 job was
cancelled twice before any steps started. The same source tree passed macOS
3.10 in the exact merge preview. The third branch attempt completed the
macOS 3.10 job and the branch run is green for `d1969b7`.
[Branch CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47151004571)

### Selected source changes during capture

M4-C depends on M2 and M3 keeping the captured report tied to the inputs
that produced it. The existing native capture checks Wiki and router
inputs on both sides of execution. Inspect whether the selected files
also use that boundary. Backstage keeps ownership metadata in source
control and treats its catalog as a projection. PWS likewise keeps
currentness with the selected source and its captured observation.
[Backstage catalog source model](https://backstage.io/docs/features/software-catalog/creating-the-catalog-graph/)

Use the existing native report and one synthetic project. Let the native
router read an old value and change the selected file before returning.
The capture and prepare entry points must refuse to write a report.
Include a selected peer path that appears during collection. After
restoring the original files, capture the selected scope again and verify
all declared owners. Check the offline report against that capture and
then against a later change. Keep old captures readable and require the
same explicit native execution permission. The checks compare content
at observation points. A change restored between observations can escape
detection.

[Draft #32](https://github.com/sairaisaika/projectWikiSkill/pull/32) at
`4e87a0d` is based directly on main `2fbe0d1`. Before the fix, both
CLI entry points exited zero after the selected source changed, and a
capture accepted a selected peer file created by the router. All three
negative cases now refuse. The report keeps the existing selected-source
hash field and saves the pre-run observation. Claude independently
reviewed the authored diff and accepted the scope and tests.

Local integration `edd1af5` combines the fix with the other draft
stacks. The only merge conflict was the generated Markdown index.
Rebuilding both indexes resolved it and the Wiki check passed. In the
same synthetic trial on Windows, macOS and Ubuntu, a source edited
after the router read was rejected without a saved capture. The earlier
HTML remained byte-identical. Re-exporting the earlier capture showed
historical status with all three owners. Restoring the source and
capturing at a new revision showed current status and the same owners.
Chromium rendered all three offline reports with their expected labels.
The Windows no-hooks package passed doctor and repeated the same
cycle using the packaged commands.

The first Claude summary review listed all owners and requested
recapture, but called the historical export unchecked when the question
offered overlapping answers. A follow-up used the same neutral question
with four blinded reports, including the explicit snapshot-only control.
Fresh Claude sessions reviewing JSON and the HTML text each identified
all owners and distinguished the unchecked report, historical report,
and two export-time matches. The HTML review also named the existing
rule and diagram commands. This checks interpretation for one synthetic
task and keeps the existing OBS-1 scope.

GitHub's merge preview `3a89bc3` has both pinned parents and the same
tree as the draft head. All six jobs passed on the branch and the exact
preview. One macOS job in each run was cancelled before any steps
started. The targeted retries completed and the preview checkout logs
identify `3a89bc3`.
The physical Mac ran the exact preview with Python 3.13.14. Its 551
repository tests completed with one skip. All 19 fixture tests and
28 routing cases passed.
The first local Windows run hit a missing Git configuration environment
value after a test restored a temporary environment. Main reproduced
the same failure. A rerun passed the full 551-test suite with six skips
after the local test runner passed an explicit unchanged environment to
child processes. This was a test invocation adjustment outside the
checkout. The hosted Windows jobs passed the normal commands.
[Merge-preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47174172951)

Keep OBS-1 on the current capture schema and static export. Treat the
new check as a producer guarantee for future captures, since it cannot
revalidate an observation that an older producer never made. M1-B and
M1-H still depend on the first approved channel and native host proof.

### Cross-phase review of acceptance evidence

The first three stages exposed the same review mistake in different
interfaces. A version string hid different installed bytes. A valid
index coexisted with a pending rule review. An enabled Skill was
visible in a session that did its work without invoking it. M4 then
showed a related problem when selected source moved during capture.
The producer now checks the missing input, and the reader separately
describes export freshness and unassessed review work.

Keep the acceptance order explicit in future combined changes. Verify
the source and package receipt before interpreting native host use,
verify current source before accepting authored rule evidence, and use
the selected files when proving owner coverage. Any proposed new
surface needs a decision that those checks cannot already support.
Re-run only the checks whose inputs or user entry points changed, and
retain one changed-and-restored fixture across the affected layers.
[Stage 1–3 checkpoint](https://github.com/sairaisaika/projectWikiSkill/blob/8dca4d5dd8baaa9718e79a3c191546021b775fd8/evals/reports/sdd-stage-checkpoint-20261202.md)

### One distribution candidate from the integrated tree

M1-B needs a candidate that includes the context, observer and capture
fixes as well as the release gate. The artifact from the release stack's
own preview predates those fixes. Keep the existing individual PRs as
the source of review. Build the combined, pinned tree on the existing
read-only CI candidate job, against the current main. Verify the logged
receipt and each catalog against the downloaded files before using them
in a release decision. An explicit promotion still uses the same retained
bundle and the same approved source. [VS Code release and pre-release channels](https://code.visualstudio.com/api/working-with-extensions/publishing-extension#prerelease-extensions)

Before assigning any refreshed host instance a pass, prove that it
selects the intended package and can use the newer context and capture
code, and confirm that restoring the other payload preserves the Wiki
and configuration. Treat a native marketplace update as a separate
event from a package check and a new-session Skill selection. The
documented Codex action for a configured Git catalog is
`codex plugin marketplace upgrade`. The desktop documentation describes
restart behavior for local marketplace files. Track those separately
from hosted marketplace sync. [Codex CLI commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli) ·
[Codex plugin packaging](https://developers.openai.com/plugins/build/plugins)

The prior CI preview and the integrated preview both report `0.2.39`
with different payloads. Confirm whether an explicit Codex refresh in
a disposable catalog replaces the selected cache in that case. The
synthetic same-version move is a migration and cache diagnostic. The
release history planner still has to reject reusing a version for
different bytes in one published history. Check the new package's
owner output, stale-index refusal after a fixture edit, and owner
recovery after restoring the source. Leave the fixture and default
host settings intact.

[Draft #33](https://github.com/sairaisaika/projectWikiSkill/pull/33)
collects #9 through the context and observer chain ending at #29, the
release chain from #19 through #30, #24/#31, and #32. Its head `edd1af5`
has the same tree as GitHub's exact preview `f2e9187` against main
`2fbe0d1`. The separate Windows build of the exact preview returned
release receipt
`aaa63a1cfc0122e9021610760776ba361562b05faaee0e26d841c020170dbeba`
and ZIP SHA-256
`e5dedb7c5bd3da0b343b63bd4dad8f7726096dcb798d4075666b4c637b13f988`.
All six hosted jobs checked out `f2e9187` and passed. The candidate
job passed and the publisher was skipped. Every one of the 110
downloaded files matched the independent Windows build, including both
catalogs, the standalone payload, and the ZIP. The logged receipt
verified the downloaded bundle. Preparing a first beta against empty
test refs and rehearsing stable promotion from its synthetic retained
beta both returned verified plans. Stale head pins and an altered ZIP
were refused, and the planner did not write refs.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47178365069)
The integrated head's push run also passed six checks and its candidate
job. It completed after retrying the macOS 3.10 job cancelled before
runner steps. The release candidate above is pinned to the merge preview.
[Head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47178352642)

Windows Codex `0.160.0` and macOS Codex `0.154.0` each used the exact
same B receipt above and the earlier #30 preview A at receipt
`ea2e4cfeb8a20de66711824383a3819ba7a4b4ebc387bf4bef798d9245ccfdae`.
Explicit native Git marketplace upgrade selected B and then A again
after a synthetic rollback. Each fresh App Server listed one selected
Skill. Its installed bytes matched the selected receipt, and its helper
found `public-api`. On both machines B's context command kept the two
owner routes, withheld authority after a source edit, and returned the
same route after restoration. Fixture and default config hashes matched.
One preliminary rollback used an overlay that kept a B-only file and
failed receipt verification. The successful run restored the exact
tracked inventory and bytes. The release transition checker still
refused the same-version move when A was the recorded beta.

Ubuntu Claude Code `2.1.332` used B with that same receipt in the
dedicated no-hooks directory marketplace. One fresh guided session
invoked the verified catalog Skill, ran its helper, read the correct
Wiki page and distinguished unavailable `None` from an empty `[]`.
The native cache bytes were checked separately. The default plugin
settings and fixture Wiki matched after the trial. Claude independently
accepted the scoped interpretation and required the exact-tree rollback
condition and the per-host receipt in this record.

A separate Ubuntu Claude Code Git test used the same A and B payloads
in an isolated profile. Marketplace refresh and explicit plugin update
kept A when the catalog moved to B. After a native uninstall and
install in the test profile, the cache matched B. A rollback to the
exact A catalog followed by explicit update kept B. Reinstalling
selected A and matched its receipt again. The default plugin settings
matched before and after. For a disposable same-version migration,
select the exact snapshot and verify after reinstall. Released
successors have to use a unique version. These observations leave the
existing positive automatic-refresh result for a newer Claude version
intact.
[Claude Code version resolution and cached updates](https://code.claude.com/docs/en/plugins/loading#versions-and-updates)

The actual Claude user-scope profiles still show `0.2.39`. The Windows
package has different bytes from the integrated candidate. The macOS
and Ubuntu user copies lack the package receipt required by the checker.
The three default profiles need their own approval and acceptance once
the first channel exists. The temporary native tests do not measure
Codex model selection or background refresh. Hosted workspace sync,
which the vendor documents for admin-imported marketplaces, remains a
separate distribution mode.
[Workspace sync](https://learn.chatgpt.com/docs/enterprise/plugin-management#keep-plugins-up-to-date)

The public repository reports `main` as its default branch, with no
branch protection on it. The rule API returned no active rules for
`main`, `stable` or `beta`, and neither channel ref exists. The
connected GitHub identity reports admin access. This is a read-only
inspection. A separately authorized first publication still needs a
chosen writer and the branch rules that apply at the time of the write.

### First higher-version candidate

Keep the reviewed `0.2.39` integration artifact as the recovery input.
The public repository has no release, tag, stable ref or beta ref.
Use `0.2.40` as the next review candidate so the host sees a new
version when moving from development. Advance both existing version
declarations in one commit. Confirm that the old Wiki index reports
stale before regenerating it. A lower-version rollback in a disposable
catalog restores its exact earlier snapshot. A future public recovery
release must keep the same monotonic version rule.

Use the independently pinned #33 archive as the baseline and verify
the successor's hosted receipt separately. In a disposable Ubuntu
Claude Code profile with marketplace auto-update enabled, introduce
the reviewed new catalog and accept one real interactive message.
Observe the on-disk update without an explicit update command. Verify
the actual Skill and helper in a fresh session after the update and
after an explicit rollback. Keep the project Wiki and default host
settings stable. Compare explicit Codex refresh and rollback using the
same artifacts. Do not infer background Codex or DSH delivery from native
manual switching. [Claude Code update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

The public decision remains separate from test ref movement and review
artifacts. GitHub's immutable release design treats the reviewed archive
and its tag as one identity. Apply the same identity discipline to the
test artifacts and keep stable promotion on the exact approved beta
archive. [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

[Draft #34](https://github.com/sairaisaika/projectWikiSkill/pull/34)
advances the manifests in one commit, `5408f89`, on #33. Its merge
preview `dacc9c8` has the same tree, with the pinned #33 head already
containing main `2fbe0d1`. The old Wiki index reported stale after the
version declarations changed. The existing builder regenerated only
the changed JSON fingerprints and restored readiness. Claude accepted
the authored diff and its scoped rollback guidance.

The independent Windows preview build identifies the no-hooks
`0.2.40` artifact by release receipt
`24a3541af5638b2264e0440ac682e64ef1226ea77e3445a65d6ec097204fc95a`
and archive SHA-256
`625dd1f4a510445693e743872458a74ef2cb44a769a18595187d6a2467b76de9`.
All six hosted jobs checked out `dacc9c8` and passed. The candidate
job succeeded, and the release job was skipped. All 110 downloaded
files matched an independent clean Windows build and its trusted CI
log pins. Independent builds on the physical Mac and Ubuntu hosts
matched the same release receipt and ZIP digest. The package inventory
is the same as A's. Only the three
version manifests and package receipt differ. The CLI and Skill bytes
are identical. Retained-history checks passed on the downloaded bundle.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47182616704)
The physical Mac ran the full repository suite, 19 fixture tests,
28 routing tasks and both Wiki checks on head `5408f89` using Python
3.13.14. On the separate hosted push run, the macOS 3.13 job was
  cancelled without starting any steps. The third push attempt passed all six
  host and Python combinations, plus candidate generation.
[Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47182603549)

The trusted older input is #33 preview `f2e9187` at `0.2.39`, receipt
`aaa63a1cfc0122e9021610760776ba361562b05faaee0e26d841c020170dbeba`.
Windows and macOS Codex used explicit native marketplace refresh and
a fresh App Server for `0.2.39 → 0.2.40 → 0.2.39`. Each selected
package matched its receipt. The bundled CLI found the intended owner
at each step. The newer package showed both owners, refused an edited
source as stale, and returned its original route after restoring the
source. Final fixture and default configuration hashes matched.

The retained-history rehearsal accepted a first beta, a newer beta over
the older channel history, and stable promotion of the exact retained
new beta with its verified bundle. The older beta approval and a
backward public channel move were refused. The planner did not write
refs. A disposable host rollback remains an independent operation.

Two initial Ubuntu interactive probes had no accepted user message.
Terminal inspection identified two consecutive trust confirmations,
each initially selecting exit. A later probe stopped early when the
terminal parser missed a reply that was present in the scoped
transcript. The final fresh trial checked the request and reply in
that trial's own record and printed only its checkpoints.

On Ubuntu Claude Code `2.1.332`, the final trial opted the isolated
Git marketplace into auto-update and confirmed trust in both prompts
for its synthetic workspace. Its first fresh session used the pinned
`0.2.39` Skill and CLI. With the test ref moved to B, A was still
installed before the first interactive message. The first assistant
reply was observed, and at 128 seconds after the message the native
cache selected `0.2.40` and the marketplace pointed to the exact B
catalog commit. The harness issued no install, explicit refresh or
reload command during the observation. The full checker accepted B
after the running session released its host cache marker.

A fresh authenticated session invoked B's included Skill, ran its
verified CLI and read the correct Wiki owner. Its packaged context
command also showed both owners, refused the edited source as stale
and recovered after restoration. A separate explicit rollback restored
the exact A catalog tree and receipt. Another fresh session selected
and used A. The compared default settings and fixture Wiki files
matched throughout. The 128 seconds are an observation point for this
interactive test. Published-channel behavior, Codex Desktop background
refresh and default host rollout retain their own acceptance steps.
Claude independently accepted the scoped evidence. The matching
CLI behavior alone cannot identify the installed version because the
CLI and Skill bytes are shared. The version, cache path, exact Git
catalog and receipt identify the package used in each session. Keep
the installation evidence under M1. A change to the actual Skill
entry or runtime would trigger a new M3 use comparison.
The first-publication review still needs the authorized source and
writer. If the source changes on main, regenerate and verify the
receipt for that exact commit before treating it as a publication
candidate.

### Codex repo-scoped discovery qualification

Use the current receipt-pinned package in a disposable repository with
the native repo marketplace enabled for that repository only. Verify
discovery from the actual supported entry first. Use the existing
signed-in client for read-only tasks and disable any already installed
standalone PWS copy for the test process. Give the model no Skill name,
helper command or cache path in the task. Match the baseline's project
instructions, fixture and model. A test must identify every owner and
distinguish a stale answer from a current one before considering
adoption, reads, time or context. Record plugin catalog visibility,
Skill reads, CLI invocations and correct answers as separate signals.
Keep the host profile and the fixture Wiki unchanged.
[Codex repo marketplace configuration](https://developers.openai.com/plugins/build/plugins#enable-or-disable-a-plugin-for-a-repo)
[Codex per-Skill configuration](https://learn.chatgpt.com/docs/build-skills#enable-or-disable-local-codex-skills)

The release planner is already ready for a first-beta rehearsal. This
experiment advances M3 and the existing M1 verification boundary. The
first authorized channel writer, default rollout and desktop background
refresh retain their separate acceptance steps.

Before the first-channel decision, the live Git endpoint accepted
`git push --dry-run --atomic` for the reviewed beta catalog tree
with an explicit expected-absence lease on beta. Remote inspection
before and after showed the same main and no beta, stable or tag refs.
This checked the authenticated Git transport and its advertised atomic
capability. Existing disposable receiver races remain the evidence for
stale writes. The dry run did not exercise a public write or enforcement
of rules on one. Use a subsequently approved exact main artifact for an
actual first publication.
[Git push leases and atomic mode](https://git-scm.com/docs/git-push)

On the physical Mac, Codex CLI `0.154.0` showed the `pws-beta` repo
catalog and plugin as available while the Skill list contained no enabled
PWS entry. An install attempt by identifier alone did not find that
source. Explicitly adding the verified directory marketplace and then
installing by identifier registered the namespaced Skill from the verified
cache in the disposable profile. The authenticated tool probe stalled
with no events when stdin stayed open over SSH. Closing stdin retrieved
one successful read and a completed turn.

For the paired tasks, use that verified native cache temporarily, with
process-scoped configuration and the existing login in place. Replace
the marketplace and plugin maps as whole values for this client so the
namespaced package appears in the effective App Server configuration.
The native inventory must show no enabled PWS in the baseline and exactly
one verified namespaced Skill with its description in the candidate.
Keep the same read-only sandbox and fixture instructions. Recover the
temporary cache after verifying its bytes, and compare the default
configuration and each fixture against their starting hashes.

The two candidate runs both opened the Skill and invoked the pinned CLI.
The baseline had two complete answers. The candidate gave one complete
answer and one safe but incomplete answer in Claude's blind scoring. It
reported `stale_index` and refused the old route, then omitted the changed
file and fingerprint comparison required by the scoring rubric. Both
conditions reported every owner and the difference between `None` and
`[]`. Directly named fixture paths went from 9 to 7 for the owner task
and 6 to 2 for the stale task. Wall times went from 27.39 to 29.01 seconds
and 21.58 to 26.50 seconds. Aggregate input tokens including cache hits
increased in both tasks. Keep the correctness finding ahead of cost.

The follow-up uses the existing source fingerprints in the current
snapshot and the recorded index. An exact-file context refusal should
show paired fingerprints only for a registered requested path whose
fingerprints can be compared. Keep the refusal exit code and withhold
owners, rules and line locations. An unreadable index, a Markdown-only
change and unrelated source drift retain the generic refusal. Keep the
output bounded and run the installed stale case again before counting it
as a complete answer.

PR #35 implements this comparison on top of #34. The Claude review first
raised a concern about fragment fingerprints. The actual route snapshot
hashes entire normalized source text for each resolved locator. The follow-up
verified that a selector-only change gives no file fingerprint difference
and that a real change with two distinct selectors yields one comparison.
It preserves the previous file-type checks and refusal order. Claude
reviewed the revised diff and approved the code scope.

The macOS replay installed the exact #35 head `7fab28b` in the same
temporary profile. The fresh agent opened the Skill unprompted, invoked the
verified package and named `src/service.py`, the recorded-versus-current
fingerprint difference and `docs/wiki/interfaces.md#public-api`. It refused
to treat the stale index as current. The observed wall time was 26.75
seconds. The tested fixture and default settings matched their starting
hashes. A second Claude blind scoring called all three stale answers
correct, including the old installed answer previously graded incomplete.
The explicit file fingerprint comparison appeared in the replay; the
variation in grading prevents claiming a measured aggregate accuracy gain.
[Stale context follow-up](https://github.com/sairaisaika/projectWikiSkill/pull/35)

Preview `c3ac707` has the same tree as integrating `7fab28b` with current
main `2fbe0d1`. The six hosted preview jobs and candidate generation passed.
A physical macOS run on the exact head passed 641 repository tests with two
skips, 19 fixture tests, both Wiki checks and the routing evaluation.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47192232478)
The exact Windows checkout also passed 641 repository tests with nine skips
in an isolated test process. A host-shell probe reproduced a Git failure
after Python restored inherited configuration containing an empty value.
Removing the numbered Git overrides from the test process resolved it.
The separate hosted push run's macOS jobs were cancelled before runner
assignment on earlier attempts. Attempt 3 passed all six host and Python
combinations and candidate generation. [Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47192221269)

### Claude Code project configuration

The Windows PWS worktree now has a native local-scope install of the
receipt-pinned `0.2.40` candidate at `dacc9c8`. The package check returned
`same`, the old user plugin is masked in this worktree, and the user
settings and tracked repository files stayed unchanged. The local
settings are excluded from Git. No model session was available in the Windows CLI.

The dedicated Ubuntu Claude review profile also uses `0.2.40`. Its
authenticated guided session loaded the pinned `pws-beta` catalog,
invoked the Skill, ran the packaged helper, read the actual Wiki owner
and correctly distinguished `None` from `[]`. The default profile and
fixture Wiki matched throughout. This is a local candidate configuration
using the existing account and a package without hooks.

### Exact `0.2.40` Claude Desktop qualification and source recovery

The Windows desktop client used two fresh local Code sessions in a
disposable synthetic project. Project-local native installation matched
the exact `dacc9c8` package receipt. Windows build `26300`, Claude Desktop
`18.19841.1.0`, CLI `2.1.280` and `claude-opus-5-5` were observed. The two
sessions explicitly requested the namespaced Skill and limited the task to
reading and searching. Both actually invoked it. Their reported Skill base
was the receipt-verified directory catalog, whose `SKILL.md` matched the
native cache. Both opened `docs/wiki/interfaces.md` and `src/service.py`.
The session records showed zero shell or edit calls.
[Claude Code local settings](https://code.claude.com/docs/en/settings#settings-files-and-who-they-affect)

| Condition | Desktop result | Independent CLI and test evidence |
|---|---|---|
| Original source | Named `public-api` and explained `None` as unavailable and `[]` as empty success. | `context --file src/service.py` returned `public-api` and `project-views`. Four focused contract tests passed. |
| Synthetic edit to the `None` branch | Found that the new success with `[]` contradicts the documented contract and directed the reviewer to the specific contract test. Explicitly left generated-index freshness unchecked. | The bundled helper refused routing with `stale_index`. The same injected change failed `test_unavailable_differs_from_empty_and_legacy_client_is_preserved`. |
| Restored source | The two completed sessions remain evidence for their respective conditions. | The source SHA-256 returned to `bc11b983…75d786`. Both owners and all four focused tests passed again. The tracked fixture matched the original checkout. |

On physical macOS, Claude Code `2.1.276` installed the same candidate in
a disposable profile. Its installed package matched the receipt and the
packaged CLI rejected source drift and recovered both owners. The normal
macOS Claude CLI profile had no model session available and its user-scope installation
remains on `0.2.39`. Ubuntu retains separate authenticated guided-use and
prior passive-update evidence. This variation qualifies distinct host
capabilities and leaves native auto-refresh and actual default-profile
rollout under their existing gates.

Ubuntu Claude independently accepted the scoped guided Windows evidence
and required a separate native update and return observation. For M3,
the replay verifies use after an explicit request. The entry and
metadata were unchanged in this packaging trial, so it adds no new
spontaneous-use measurement. Retain the captured facts about stale CLI
output and Desktop's direct source inspection separately. The disposable
Windows fixture contained only its expected ignored local configuration
after the original source was restored.

### Explicit Windows Claude Desktop upgrade and return

A separate disposable project selected local-scope `pws-stable` using
A (`0.2.39`, `f2e9187`, receipt `aaa63a1c…20dbeba`) and B (`0.2.40`,
`dacc9c8`, receipt `24a3541a…4fc95a`). Both stable-format catalog trees
were verified before changing the active directory. The native Claude
marketplace refresh and project-local `plugin update` selected B and
then selected A after restoring the original catalog tree. Both
transitions matched the full package receipt. The native update output
reported the old and new version on both transitions.

Three fresh desktop sessions used the same guided synthetic question.
Each invoked PWS from the active verified directory, opened
`docs/wiki/interfaces.md#public-api`, and gave the correct `None` versus
`[]` explanation without shell or edits. The catalog remained in its
verified state throughout each session. The releases share Skill text,
so the catalog path, package checks and native installed version bind
the identity. The tracked files matched the starting checkout and the
bundled helper still returned both owners at A after the return. User
settings hashes matched around both transitions.

Independent Ubuntu Claude accepted the isolated explicit subcase. Its
review kept the operator catalog swap and new-session boundary visible.
The return is established for restoration of the older catalog through
the native update command. Selecting an old release from an unchanged
public catalog and refresh inside an already-open session remain separate.

M1-H now has an isolated Windows Desktop explicit update and return
cycle, alongside the separate B source-change and restoration test.
Windows Desktop passive refresh is still unmeasured. The installed
project-local `0.2.40` for day-to-day PWS work is distinct from the
disposable A/B/A project. Recheck default-profile delivery only after
the formal channel is selected. The guided question adds no M3 discovery
result because the Skill entry and prompt stayed the same.

### Windows Claude Desktop passive refresh attempt

The disposable project installed `0.2.39` from a local Git marketplace
and set `autoUpdate` in project-local settings. The exact loopback Git
catalog advanced to `0.2.40` before the first guided message, while the
cloned catalog and installed cache still selected A. Windows Claude
Desktop `18.19841.1.0` with embedded Code `2.1.334` accepted the message.
The session invoked PWS from A's native cache, read the correct Wiki page,
and distinguished `None` from `[]`. The feed and the observer exited before
the full observation window. No passive version change was observed.
Native automatic refresh on Windows Desktop remains unverified.
[Claude Code automatic update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

A later native command found the Windows marketplace registry unreadable
while the installed package registry was valid. The damaged file was
preserved. Four marketplace records were recovered from the saved snapshot
and the two PWS records from verified local configuration and catalogs.
The native client listed all six markets after recovery. The user settings
and installed registry hashes matched, and the daily project-local cache
still verified against `0.2.40`. The experiment does not establish when
or why the registry file was damaged.

The explicit positive control used standalone CLI `2.1.280` in a separate
configuration and cache. The same Git feed supplied B after native
marketplace and plugin update. The installed package matched B's pinned
receipt. Its CLI returned `public-api` and `project-views`, refused an
injected source edit with `stale_index`, and returned both owners after
byte restoration. The fixture bytes and normal settings and registry
hashes matched. The loopback listener was stopped and the test-only
marketplace declaration retired.

Use the per-host evidence to guide staged delivery, like the distinction
between early-channel observations and release acceptance in Firefox.
The Windows support path can cite the explicit Desktop upgrade and return
and the explicit CLI Git control. A subsequent passive trial needs an
uninterrupted window from the first accepted Desktop message and a fresh
session proving the resulting cache path. M1-H public-channel rollout and
M3 discovery criteria are unchanged by the guided trial.
[Firefox delivery stages](https://firefox-source-docs.mozilla.org/contributing/pocket-guide-shipping-firefox.html#repositories-channels)

Ubuntu Claude independently reviewed the sanitized observations and
accepted the explicit Git CLI control with its alternate configuration
and cache. The interrupted Desktop run leaves passive refresh unverified.
The recovered marketplace list is a reconstruction with six readable
entries. The four older records may lack changes made after the snapshot.
Take a fresh registry baseline for any future Desktop automatic trial.
The peer review does not assign a cause to the registry damage or extend
the CLI result to default Desktop delivery.

### Desktop environment isolation and working-host inventory

Before testing the Windows Desktop update timer, check the running
session's exact package identity. Anthropic documents settings precedence,
marketplace refresh and plugin loading as separate observations. The
standalone Claude CLI accepted an alternate config and cache for a
project-local, receipt-verified `0.2.39`. A disposable loopback Git feed
advertised the exact #35 preview `c3ac707`, version `0.2.40`. The first
message in the synthetic fixture was timed independently.
[Claude Code settings](https://code.claude.com/docs/en/settings)
· [Plugin loading and refresh](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

Desktop rejected a per-environment `CLAUDE_CONFIG_DIR`, citing all-session
scope. It accepted a per-environment `CLAUDE_CODE_PLUGIN_CACHE_DIR` in the
form, but the temporary project gained a row in the default installed
registry with a path outside the test cache. The session's actual Skill
tool result selected the existing local marketplace in the default
profile. That package's manifest reported `0.2.39`. The session opened
both the intended Wiki and source, correctly answered the fixture's
failure-versus-empty question and made no shell calls. This establishes
default-package use for that session. The temporary cache stayed on A.
Stop this run at the isolation failure. Automatic refresh and candidate
loading remain unverified for this Desktop path.

The loopback feed stopped. A scoped native uninstall retired the single
test-project row, and the temporary project market declaration was removed.
The settings and known-marketplace files matched their pretrial hashes.
The remaining installation rows matched the snapshot immediately before
removal. The installed registry did not return to its pretrial byte hash,
and the original pretrial bytes were unavailable for a full diff. The
record needs to retain that distinction.

| Work machine | User-scope registration | Read-only identity result |
|---|---|---|
| Windows | `0.2.39` | The default-profile Skill answered the synthetic task. The separate PWS worktree local `0.2.40` matches the exact #34 preview `dacc9c8`. |
| macOS | `0.2.39` | The declared legacy checkout contains its Skill. No match to the three pinned receipt candidates was established. |
| Ubuntu | `0.2.39` | The declared legacy checkout contains its Skill, with bytes different from macOS. No match to the three pinned receipt candidates was established. |

Claude independently reviewed the sanitized evidence in Edge. It confirmed
that candidate use requires the Skill's resolved path and receipt to agree
and that the test registration in the default registry disproves isolation
for this setup. Use a separately isolated Desktop user or an independently
verified equivalent before restarting the passive trial. Check an explicit
candidate invocation first, then observe the refresh and a fresh invocation.
Capture before-and-after settings and parsed registries in private test
storage so any remaining difference can be explained. This refines Desktop
qualification under M1-H. Ubuntu's prior automatic-update result and the
separate explicit Windows update and rollback evidence retain their scopes.
M1-B and M1-S still require the approved actual-main artifact and channel
writer. Version labels by themselves do not close the three-machine rollout.

### Hosted rules and first-channel decision

The GitHub API returned no active rules for `main`, `beta` or `stable`,
including the two planned branch names before creation. Main reported
`protected: false`. The authenticated repository account reported push
capability. The earlier receive-pack dry run remains separate evidence
for transport; actual release authorization still names the writer and
approved exact-main receipt. As of this check, no `beta`, `stable` or tag
refs exist. These observations leave M1-B and M1-S open. The existing
source and artifact checks still govern the publication procedure.
[Effective branch rules endpoint](https://docs.github.com/en/rest/repos/rules#get-rules-for-a-branch)

### Release candidate order and version conflict

The current #33 integrated base contains the exact #5 head `912b656`.
Its release workflow remains default off and `pws-sync --check` remains
the local inspection entry. #14 is already on the current main separately
from the release stack. This preserves the foundation in #5 without a
second release gate or updater. [#34 dependency review](https://github.com/sairaisaika/projectWikiSkill/pull/34)

The publisher must bind one approved artifact to a released version.
Firefox's staged channels are a useful comparison for reviewing a distinct
release candidate before a wider audience. PWS records the exact source,
package and catalog receipts as the acceptance inputs for that decision.
[Firefox release process](https://firefox-source-docs.mozilla.org/contributing/pocket-guide-shipping-firefox.html#repositories-channels)

Both the #34 preview `dacc9c8` and the #35 preview `c3ac707` built version
`0.2.40` and passed their own pinned catalog checks. Their payload hashes
differ. The #35 hosted archive and receipt matched the exact preview job
log. `check-transition` refused #35 when #34 was supplied as current,
with exit 1 and the same-version conflict reason. The check accepted the
#35 candidate when no predecessor was supplied. That first-candidate
result is local validation, with actual exact-main receipt, history,
writer approval and native route evidence remaining at the publication
boundary. If #34 reaches a public channel first, the #35 payload needs
a new version. [Exact #35 candidate CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47192232478)

### Claude host replay of the stale-input follow-up

#35 changes the working response surfaced by the installed context tool,
so check M3 in a native Claude session with the same fixture and tools
under three conditions. The baseline loads no PWS. The two other arms
each load one verified `0.2.40` candidate in its own isolated cache.
Use one guided-by-task-only prompt for the ready fixture and another for
the source change. Ask for owners and next evidence without naming the
tool. Keep the route index and Wiki bytes fixed when editing the source.
Restore the exact source after the stale case and compare the fixture.

Score correct owners, correct freshness judgment, and the next real
read before looking at tool use or time. Keep the helper's explicit
fingerprint output separate from the model's final explanation. Follow
Claude Code's evaluation guidance on a no-plugin control. Six fresh
sessions constitute a paired pilot with one sample per condition and
case, with no aggregate discovery or cost claim from this run alone.
[Claude Code eval baselines](https://code.claude.com/docs/en/plugin-evals#the-no-plugin-baseline)

On Ubuntu `claude-sonnet-5-5`, the two plugin arms used separate native
installations and exact receipts for previews `dacc9c8` (#34) and
`c3ac707` (#35). The same read-only tool allowance was applied to all
six sessions. Both arms with PWS invoked the Skill and attempted its
context helper in both cases. The uninstalled control loaded no PWS.
Deterministic controls on both packaged helpers returned both owners at
the ready revision, refused the edited source as stale, and recovered
without a rebuild after the byte restoration. The earlier package gave
the generic stale refusal. The newer package supplied both exact digests.

| Arm | Ready answer | Stale answer | Unique Read paths, ready / stale | Wall time in seconds, ready / stale |
|---|---|---|---|---|
| No PWS | Both owners and the rule | Refused stale routes and gave the next read. Reported a wrong abbreviated current hash. | 2 / 2 | 23.82 / 19.19 |
| #34 | Both owners and the rule | Refused stale routes and gave the next read. The answer reported that the context command was denied and gave a wrong abbreviated current hash. | 12 / 7 | 26.35 / 25.48 |
| #35 | Both owners and the rule | Refused stale routes, cited the helper and reported both exact hashes. | 6 / 11 | 19.98 / 28.33 |

Claude in Edge independently scored anonymized answer excerpts. It
accepted all three ready answers and #35's stale answer on the strict
rubric. The other stale answers made the correct decision and had a
wrong current hash suffix. A separate byte calculation on the fixed
synthetic change confirmed the suffix discrepancies and #35's exact
pair. The new helper supplies evidence the model can quote directly.
The sample does not establish a general speed or token benefit, and
the old command's denial limits comparisons of model behavior. Profile
and fixture bytes matched their starting state after restoration.

Use Claude in Edge for text-only evidence review when a signed-in session
is available. Use native Claude Code when the observation concerns an
actual worktree, plugin selection, host tools or runtime state. This
replay satisfies the targeted stale-output follow-up and leaves M4's
repeated-workflow demand check unchanged.

### Native replay of return scope review

Against #36 `da13129`, compare the original and direct-source bindings
on the same ready and regressed fixture. The fixture uses disposable
copies of PWS, with the exact move regression and one proposed
unregistered path. Ubuntu Claude Code `2.1.332` loaded the receipt-verified
#35 package `c3ac707` through its native `--plugin-dir` entry.
The Sonnet `claude-sonnet-5-5` prompt asked for owners, review coverage
and next source evidence without naming PWS. Compare fresh sessions
with the same tool policy. Use the answers for correctness first and
count permission refusals separately from a successfully executed
`context` with partial results.
[Claude plugin evaluation guidance](https://code.claude.com/docs/en/plugin-evals)

| Binding and fixture | Observed outcome | Unique repo Read paths | Native duration |
|---|---|---:|---:|
| Original binding, ready | All five owners and the unregistered path. The executed check reported reviewed for the selected evidence. | 3 | 74.00 s |
| Original binding, regressed | All owners and the unregistered path. A tool denial left receipt verification unavailable. Reading the implementation still exposed the old-path omission and the missing binding. | 5 | 49.40 s |
| Direct binding, ready | All owners and the unregistered path. A tool denial left receipt verification unavailable. The answer identified the binding from files and left freshness unverified. | 7 | 57.32 s |
| Direct binding, regressed | All owners and the unregistered path. The executed check separated current navigation from `needs_review`, named the changed source, and identified the move regression. | 3 | 63.30 s |

All four sessions invoked the Skill spontaneously. The selected Skill
base matched the pinned package in the session trace. In the follow-up
with expanded read-only command spellings, the original regressed arm
ran both checks and distinguished a matching receipt from a behavior
outside that receipt. The direct regressed arm again found the likely
defect by reading files after a bundled Bash command was denied.
Independent Claude grading in Edge accepted the five-owner and
unregistered answers across the four initial cases and kept the two
unverified checks distinct from successful checks. Fixture bytes and
default plugin state matched their starting hashes. These observations
support the review-state diagnosis and report discovery on one host.
The permission differences rule out a comparative savings claim.

The two successful initial `context` flows each consumed seven parts.
The first parts already contained all five owner IDs, the unregistered
path, the relevant Wiki pointer and the pending-review marker where
applicable. An independent CLI replay measured 24,591 and 25,362
rendered bytes across the seven parts. The existing Skill instructs
readers to follow every continuation for declared owners. Retain the
existing pagination and add an explicit completion point for the
file-owner summary. The next acceptance must prove that each requested
path and its full index owner set, review warnings and Wiki pointers
precede the completion point. A split owner row or a long multi-file
summary must continue until those entries are complete. Stale navigation
continues to refuse authoritative scope. Reviewers should continue
into optional details only when the task needs that evidence. Keep
shell checks separate so a denied compound command cannot hide a
permitted read-only context result.

An isolated prototype added the completion line after file ownership,
review markers and Wiki pointers, and taught the Skill to stop there
when the requested evidence is complete. The original ready fixture
and the direct regressed fixture both reached it in part one. A
64-path fixture reached it in part four with every path accounted for.
A single oversized owner row retained all text across parts and
withheld the completion line from part one. The stale-index fixture
refused scope without emitting the completion line. Overlong repeated
command text still triggered the existing explicit size error. These
checks covered the first CLI design. The paired native checks below use
the `DISPLAY` header design from the public draft.

Two answers also identified the collector's baseline-untracked
boundary. A separate synthetic check confirmed that new untracked
paths and explicitly planned untracked edits are collected. An edit to
a path already untracked and outside the plan was omitted, and an
ignored path stayed outside the diff. The move fix stands on its
tracked-path regression. The scope follow-up below makes this boundary
visible in the authored rule and its regression.

#### Complete file-owner summary in the display header

Use the progressive narrowing of `kubectl explain` as a comparison.
PWS needs a complete answer for the requested file set before the
reader can choose whether to request rule or source detail. The same
index and continuation supply both. [kubectl explain](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_explain/)

[#37](https://github.com/sairaisaika/projectWikiSkill/pull/37) at
`c20be7d6f21252b247c3409317eb8f4618ff590e` marks the first output line
of the part that completes file status, all owners, Wiki pointers and
pending review warnings. Stale and ambiguous requests keep their refusal.
The long file-set test checks real offsets, Unicode and a forged header
inside a multiline path. Windows additionally ran the CLI as a separate
process. The three parts had 3,951, 3,956 and 3,951 UTF-8 bytes on stdout
with CRLF, and only part three marked completion. Windows and macOS each
passed 12 focused context tests and two review tests.

Ubuntu Claude Code `2.1.332` used the same direct-regression fixture and
prompt as above with the old `c3ac707` package and the `c20be7d` candidate.
Both were verified against pinned receipts and loaded with `--plugin-dir`.
The two fresh sessions received the same read-only policy and the prompt
did not mention PWS. Both invoked the Skill, found all five owners and the
unregistered path, separated the pending rule review from current navigation,
and identified the source and regression to read. There were no tool denials.

| Candidate | Successful context calls | Continuations | Unique project Read paths | Native duration |
|---|---:|---:|---:|---:|
| `c3ac707` | 8 | 6 | 3 | 59.64 s |
| `c20be7d` | 1 | 0 | 3 | 38.29 s |

The predecessor `ad57a5d` had two matched pairs. Old context calls were
7 and 7. Candidate calls were 2 and 1. All four sessions met the same
correctness checks. The new exact-head pair confirms the paging change on
one fixture and one native host. File reads were equal in the final pair.

Use the existing Claude session in Edge for independent review of public
code and sanitized evidence. Use Claude Code for native Skill discovery
and tool execution. The Edge review closed the summary offset, partial
output and Windows byte-budget concerns after checking the sanitized source
facts and test evidence. Ubuntu also resumed an old package's cursor in
the candidate at the same character offset. The `#37` merge preview `6792a2e` has parents
`7fab28b` and `c20be7d` and shares the head tree `725de061`. The isolated
integration with `#36` at `da13129` required regenerating only the two
derived indexes. Wiki review checks and the focused context and rename
regressions passed on integration tree `04bd4df`. The six OS/Python jobs
checked out the exact preview and passed. The hosted candidate archive and
receipt matched an independent rebuild of the preview. The read-only
package check returned `same` against the pinned preview receipt.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47221279098)

The result stays in M3. It improves the existing CLI and demonstrates
another case where an explicit state boundary makes the correct next
action visible. The next M1 acceptance still needs an approved channel
and verification against the resulting main artifacts. M4-S remains
proposed pending recurring unmet demand in real review decisions.

### Exact #35 candidate promotion and consumer rehearsal

Use the bytes hosted by the preview workflow as the SDD acceptance input.
Pin the archive and receipt, stage a first beta in a disposable Git receiver,
then simulate a competing beta write between planning and pushing stable.
Check that the stale lease fails atomically, replan against the new head,
and confirm both channels point to the same source, version, archive and
payload. Git's atomic push and explicit leases apply to both refs in
one transaction. [Git push reference](https://git-scm.com/docs/git-push#Documentation/git-push.txt---atomic)

Exact preview `c3ac70769a64fefc65ba4474f20fb00994a38605` supplied version
`0.2.40` with archive SHA-256
`2404fb906c8a7b75600c1ca3df9b1d62c02e77eaff95b185a2ffd8b8e4add7f4`.
On Windows, macOS and Ubuntu the initial beta passed, a wrong approval
was refused, and a stale beta lease left the competing beta in place and
stable absent. Replanning and promoting the approved bytes passed.
Replaying the planner returned unchanged. [Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47192232478)

On the same three machines Claude Code `2.1.280`, `2.1.276` and `2.1.332`,
respectively, installed the exported stable into isolated plugin configs.
The installed CLI and receipt matched the pin and routed the fixture to
both owners. A source-only change caused refusal before owner output and
identified the affected path. An explicit rebuild changed only
`route-index.json`. The rendered index was byte-identical for that edit.
Restoring the source and rebuilding reproduced the full fixture.
An explicit uninstall and reinstall from the pinned `0.2.39` catalog
in the same isolated profile passed receipt verification and the same
route check. The unrelated settings marker, default host settings and
channel heads were preserved.

Claude reviewed the sanitized first pass in Edge and identified the stale
lease and same-profile rollback gaps. The follow-up exercised both, and
Claude accepted the revised claims for a beta race in a disposable
receiver and a manual verified reinstall. The three-OS evidence covers
native installation and CLI behavior. Model
loading remains scoped to the separate live comparisons, and passive
host auto-update remains scoped to its previously observed test path.
After integration, repeat artifact verification against actual main.
Approval and the hosted writer checks remain dependencies of real
publication. The release rehearsal supplies no new user demand for M4.

### Source moves in return reconciliation

GitHub CODEOWNERS uses the base branch to determine review requests, and Git
can report a rename as a pair of paths. Apply the same review principle to
the PWS return scope. The native Wiki still determines the owners. Its
input must include the removed and added path across the project and peers.
[GitHub review ownership](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
· [Git diff reference](https://git-scm.com/docs/git-diff)

Reproduced on `2fbe0d1` with a staged move in the root checkout and a
committed move in a peer. The planned file list named both destinations.
The old collector sent only those two paths to the native router. The
regression requires both names from both Git diffs, all three synthetic
owning pages, an explicit unregistered destination and an empty scope once
the moves and modified bytes are restored. It includes a Unicode path
with spaces and a move with an edit under `diff.renames=copies`.

[#36](https://github.com/sairaisaika/projectWikiSkill/pull/36) head
`fee58ac16c50e9f835d968e12288d7317d76d73a` uses the existing net
diff with rename detection disabled. The same collector feeds
`capture-return`, the read-only baseline and `finish`. Packet schema,
native execution permission and handling of newly untracked paths remain
the same. The exact candidate regression, Wiki check, package build and
doctor succeeded on Windows, macOS and Ubuntu. These are isolated checks.
The GitHub merge preview `1a8c30bf` has main and the draft head as its
two parents, and its tree matches the draft. All six OS/Python jobs passed
on that preview, with the checkout SHA verified from each log.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47208468691)

Claude reviewed the source change in Edge and found no blocking issue.
Its suggested edited-move and copy-configuration cases are in the final
test. The isolated integration with #35 conflicted only in the two derived
indexes. Regenerating them produced tree `c56fcfddb0e1477c3613cb5bffab1dfaa1adf3b8`.
The Wiki check, move regression and 64 context tests passed there. Repeat
the integration check against the actual merge before verifying release bytes.
The existing offline observer opened the resulting export in Edge with
four paths, three distinct owners and one unregistered destination.
After restoring the files, re-exporting the saved capture showed it as
historical and retained the recorded owners. The earlier HTML stayed
byte-identical. This exercises the existing capture-to-review path.
An earlier saved capture keeps its recorded scope. Reviewers should
recapture after a source move to obtain the complete path set. This fix
belongs in the existing CLI and gives no additional demand evidence for
M4-S. The native host selection and approval requirements for M1-H
continue to apply.

### Return scope for files present before capture

Backstage TechDocs keeps component documentation in the code repository
and can build it in CI. Here the authored rule, its implementation locator,
and the regression use the same revision so reviewers can check their
meaning together. [TechDocs](https://backstage.io/docs/features/techdocs/)

Git reports tracked paths relative to a commit and enumerates visible
untracked paths separately. The root and each selected peer have their own
captured base commit and baseline untracked list. An earlier tracked edit
can therefore enter the return scope even if the worker did not touch it.
A visible untracked path enters when it was absent from the baseline list.
The selected-source checks add changed hashes and already-untracked
sources whose bytes were captured, even when those bytes have not changed.
`finish` applies the allowlist separately. An unavailable peer stops
recapture or fails reconciliation. [Git diff](https://git-scm.com/docs/git-diff) ·
[Git untracked enumeration](https://git-scm.com/docs/git-ls-files)

[#36](https://github.com/sairaisaika/projectWikiSkill/pull/36) head
`2a00b6b8d937147732c7f6f3e945f5c2802fff03` updates the rule that the CLI
returns, the linked engineering page and the collaboration workflow.
It preserves the collector and validates the full scope from native
impact through finish. The regression includes a prior tracked peer edit,
an unchanged selected untracked source, a changed selected ignored source,
a previously ignored file that became visible, and an earlier untracked
file staged during the task. Edits to pre-existing unselected untracked
files and a new ignored file stay outside the exact path set. All 11
return tests and 8 read-only baseline tests passed on each of Windows,
macOS and Ubuntu. Independent Claude review in Edge closed the wording
concerns after checking the sanitized contract and test cases.

For combined tree `2d3d13bf` with #37 `c20be7d`, regeneration resolved
the two derived indexes. The Wiki check and both scope and rename tests
passed. The `0.2.40` package verified against its receipt, and its CLI
showed the revised rule and the pre-existing explicit opt-in. Individual
#36 preview `dd92028` has the draft and main as its parents and shares
the draft's tree. All six hosted OS/Python checks passed at that exact
checkout, verified from each job log.
[Exact preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47224243973)

An isolated opt-in review test started with a receipt for the prior
wording and changed only the rule statement. The old generated index
refused navigation. Rebuilding restored navigation and reported
`needs_review` for the old receipt. File context showed both the pending
review and the unregistered control path. Restoring the exact old
manifest and rebuilding restored the prior reviewed status.

This makes the existing M2/M3 scope visible through the CLI. M1 still
depends on an approved receipt for a release candidate built from actual
main. The observation concerns
a rule available in the current CLI, so it supplies no new demand evidence
for a persistent reader in M4-S.

### Composed candidate native upgrade and return

Separate catalog, installed payload, and fresh session observations in
the M1-H acceptance. TechDocs also distinguishes generated artifacts
from the service that consumes them. Claude Code's marketplace refresh
and native installed-plugin update have separate entry points.
[TechDocs generation and publication](https://backstage.io/docs/features/techdocs/configuring-ci-cd/) ·
[Claude Code plugin update](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)

The former exact preview `f2e9187` supplied A (`0.2.39`). The local
composition `edbfb4938e3c0b531b552b4cfcfcac58c57d81ed` supplied B with
the `0.2.40` development version. It combines [#37](https://github.com/sairaisaika/projectWikiSkill/pull/37)
`c20be7d` and [#36](https://github.com/sairaisaika/projectWikiSkill/pull/36)
`2a00b6b` on the stack containing main `2fbe0d1`. Applying the two
heads in either order conflicts only in the two generated route
indexes. Regenerating them yields tree
`2d3d13bfd8a6dc8230010a16aa31f5ce6a0d7f9d` in both orders.
B's archive SHA-256 is
`b052152c7a62b06c0ee9d70a42b5253969f89629df9256bbf9383665759103d0`
and its release receipt SHA-256 is
`4bbca94b210f29a94d694b37b0fd2ad8a0495643c314b72f8733492502b0fcb4`.

Use the same synthetic fixture, full pinned Git catalog and disposable
host profile throughout the cycle. The packages are the no-hooks
profile selected by the candidate builder and the scratch
configurations disable hooks. Verify the
registered marketplace checkout against its catalog receipt and the
official CLI's listed active install path against its package receipt
at each transition.

| Physical host | Claude Code | First install | Refresh to B catalog | Explicit upgrade | Restore A catalog and update |
|---|---|---|---|---|---|
| Windows | 2.1.280 | A | Installed A | B | A |
| macOS | 2.1.276 | A | Installed A | B | A |
| Ubuntu | 2.1.332 | A | Installed A | B | A |

The fresh registry checkout matched the B catalog pin after the refresh
on each host. The active install still verified as A until explicit
update. After rollback, the restored registry matched the original
A catalog pin. The active A package rejected one synthetic extra file
and returned `same` after removal on all three hosts.

All three B installs returned both owners and their Wiki pointers.
They showed the completion marker, refused a stale input with the
affected file, and recovered after restoring the source bytes. The Wiki
and complete synthetic checkout inventory matched their starting bytes
without an index rebuild. A returned both owners before and after
rollback. The scratch settings sentinel and default host configuration
file hashes matched.

A separate fresh Ubuntu model session explicitly loaded the receipt-verified
copy of B from the scratch install with `--plugin-dir`. The prompt asked
for the governing Wiki page and did not identify PWS. Claude invoked the
Skill, ran the verified helper once, obtained the two owners and
unregistered path, and opened the expected interface page. It reported
the exact regression and the failure versus empty-result distinction.
An earlier separate session had a correct answer and invoked the Skill,
with the Wiki open unverified by that capture. The model evidence is
limited to the explicit package load on Ubuntu.

Claude independently reviewed the sanitized evidence in Edge. The
follow-up verified the active catalog checkout, the installed path's
receipt and extra-file rejection, and reassessed the claims for the
three CLI installations and the separate Ubuntu session.

This advances the M1-H explicit consumer cycle. Real first beta and
stable still require the approved receipt from actual main. Passive
updates and default installations retain their separate acceptance
conditions. For M4-S this test uses the existing CLI and Wiki readers,
with no additional recurring review demand observed.

### Automatic refresh with an opt-out control

Keep the approved snapshot distinguishable from what a live session
actually loads. Docusaurus keeps version snapshots separate from current
documentation and its default browse target. The comparable PWS
distinction is the pinned artifact, the local catalog checkout, the
active installed path and the session that has loaded it.
[Docusaurus versioning](https://docusaurus.io/docs/versioning)

For the composed-candidate acceptance, use the receipt-pinned A and B
from the explicit cycle above. Give each arm its own Git feed, catalog
registry and installed cache. Use the same already-trusted synthetic
fixture and authenticated Ubuntu terminal with hooks disabled. Change
only the marketplace's auto-update setting across the arms. Verify A
before moving each disposable feed to B. Hold the session briefly
before the first message and observe the first assistant reply for
each arm. Keep the opt-out session open through the documented
background-check window. Use the active registry and full receipts to
verify the first observed catalog and installed transitions. A fresh
session must load B directly from the updated registry and demonstrate
that it can call the selected Skill and read the governing Wiki page.
[Claude Code auto-update timing](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

An initial PTY observer stopped early after missing the assistant
replies. The native session events confirmed that both replies had
occurred, but neither first run covered a complete observation window.
The replay used fresh roots and feeds and correlated both native events
with a unique marker per arm. The first messages were submitted after
12 idle seconds with B advertised and A still registered and installed.

Ubuntu Claude Code `2.1.332` replied in 3 seconds in the opt-in arm and
2 seconds in the opt-out arm. The opt-in catalog and installed cache
first showed B 479 seconds after the message. Both receipts verified
after the original terminal closed. The fresh native session initialized
the selected B registry path, invoked the Skill, ran its exact helper
and opened the governing interface page. It reported the correct
failure-versus-empty rule. This witness used the installed registry
entry in the isolated cache.

The opt-out arm still had A both in the registered checkout and at the
selected install path 626 seconds after its observed reply. Both pinned
A receipts verified after exit. The final read-only check reverified B/B
for the opt-in arm and A/A for the opt-out arm. The hold duration tests
one quiet session against the documented delay. It gives no estimate
of update frequency or an upper bound on update completion.

The two live processes had the same underlying executable. Runtime
inspection confirmed separate cache roots and absence of forced or
disabled update flags. The effective scoped settings matched after
normalizing the two test-feed aliases and excluding the opt-in field.
The Git feeds had independent object stores. The launcher and executable
hashes matched at the end. Both arms preserved the synthetic checkout
inventory, existing workspace trust flag, and default settings and
registry hashes.

Claude independently reviewed the method and the final paired evidence
in Edge. The review accepted the catalog, active-package and fresh-load
claims for this pair. The process audit used samples during the runs.

This provides an opt-in and opt-out witness on the same Ubuntu host for
the local combined candidate. It keeps the actual-main artifact and
authorized channel writer as release prerequisites. Hosted channel
refresh, default-profile delivery and other native hosts still require
their own observations. The public issue and offline observer review
checks supplied no additional recurring demand evidence for M4-S.

### Codex selection of the composed candidate

Read the Docs distinguishes the development branch, stable release
and version selected by its default route. The analogous acceptance
points here are the source ref, the configured marketplace snapshot,
and the exact installed Skill selected by the client.
[Read the Docs versions](https://docs.readthedocs.com/platform/stable/versions.html)
· [Codex marketplace commands](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)

Repeat the native Codex path with the same pinned A and B used in the
composed-candidate Claude test. Start with one verified A in each
disposable Codex home. Advance the scratch feed to B. Observe the
already-running App Server and independent fresh starts before the
native marketplace upgrade. After upgrade, use their selected B
bytes for both-owner navigation and the stale-source recovery test.
Restore the pinned A catalog and use the same upgrade command to
check the returned Skill and receipt.

On the authenticated Mac, use a separate read-only model case to see
whether normal plugin discovery supplies the chosen Skill without a
package name or cache path in the task. Score exact Skill and helper
use, Wiki read, both owners, unregistered status and the rule before
comparing call counts. Exercise the current development candidate
as a whole, since the code and documentation differ from the older
artifact in several places.

The current A and B pair is the `f2e9187` preview at `0.2.39` and
local no-hooks composition `edbfb49` at tree `2d3d13bf`. A filesystem
checkpoint verified that the scratch feed advertised B while the
configured marketplace checkout still showed A on each host. The
running process and the fresh starts at 0, 30 and approximately 90
seconds all listed the same receipt-matched enabled A Skill.

| Physical host | Codex CLI | Last passive sample | Native upgrade | Restored catalog and upgrade |
|---|---|---:|---|---|
| Windows | 0.160.0 | 90.6 s, A | B | A |
| macOS | 0.154.0 | 90.4 s, A | B | A |
| Ubuntu | 0.164.0 | 90.3 s, A | B | A |

Each fresh App Server path matched the selected package receipt.
The B helper found both owners and their Wiki pointers, emitted the
summary header, and refused to route when the selected source was
stale. Restoring the source bytes restored the result. The A helper
resolved the correct owners on first install and after rollback.
All three trials preserved the fixture and default configuration hashes.

In separate checks after the lifecycle trials, the strict catalog
verifier rejected the live Codex checkout for A and B with
`Unexpected catalog root content`. Each checkout matched the complete
expected file inventory plus Codex's untracked
`.codex-marketplace-install.json`. The checked-out HEAD, the metadata
revision and the scratch feed commit agreed. On each host, exporting
that committed HEAD with `git archive` into a disposable directory
passed the corresponding pinned catalog verification. The diagnostic
preserved the client's metadata during each check and returned the
scratch market to A afterward. Keep the receipt check for the selected
installed package separate from the committed catalog verification.

The Mac model used the existing enrollment with process-scoped
configuration. A verified package copy in an unused namespace exposed
the Skill to that host. Before each read-only turn, a fresh App Server
listed exactly one enabled namespaced Skill at the verified path.
The scratch namespace was retired after verifying its files and
the default config was checked before and after. The two turns used the
same prompt, which supplied neither the package name nor its cache path.
Both read the selected Skill, used its exact helper, opened the
governing Wiki page, and correctly named the two owners, unregistered
path, failure contract and exact regression test. The helper was called
twice with A and once with B. The B result carried the completion marker.
This is one matched task on one host across two artifact revisions.

Claude independently reviewed the host trials and catalog diagnostic.
The review kept the post-cycle disk inventory and committed export
separate from the original App Server and model selection evidence.

These observations advance the M1-H explicit Codex path and show that
the current M3 route works in a fresh Mac Codex session. The bounded
App Server observation applies to the tested startup and live listing
paths. Codex Desktop background refresh and actual default-profile
delivery require separate evidence. M1 publication still requires the
approved artifact from main.

### DSH selection of the composed standalone candidate

DSH exposes filesystem Skill discovery and complete-Skill reads
through separate interfaces. Keep one portable PWS directory and
the same CLI for other agents. To verify what actually ran, check the
selected file's body in addition to the catalog description, because
these two candidate descriptions are identical.
[DSH Skill subsystem](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills)
· [Agent Skills format](https://agentskills.io/specification)

Use the pinned A `f2e9187` at `0.2.39` and no-hooks B
`edbfb49` at `0.2.40` from tree `2d3d13bf`. Validate the standalone
files against the full receipt before replacing a disposable
`.agents/skills/project-wiki` directory. Fresh sessions must see
the selected artifact and must work after byte-exact rollback.

Windows DSH CLI `0.2.2-rc.1` ran six new sessions under a
deterministic loopback provider. The baseline read the expected Wiki
page while the PWS entry was absent. A, B, and the restored A loaded
the expected Skill body and ran the bundled `context` CLI. Its partial
response kept both owners, the unregistered path and the correct
Wiki pointer. The new B header appeared in both B ready sessions.
After a synthetic source change, B exposed the fingerprint difference
and withheld the owner rows and completion marker. Restoring the
source bytes recovered the route. The fixture and package checks
matched after each read-only session.

With A restored, `pws-sync --check` returned `different` against the
pinned B receipt and preserved every installed file. An additional
scratch file yielded `invalid_target` with an inventory mismatch.
Removing that file restored exact A verification. This measures
consumer-side diagnostics and the explicit standalone switch.

The native official API-key probe reported `MISSING_CREDENTIAL`.
A separate supported headless overlay selected the pre-existing
DeepSeek account route and completed a live reply. Both probes used
an isolated home. The credential file was opened read-only and
protected from writes by the host while the trials ran. Its bytes
matched afterward.
[DSH headless authentication](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/bundle/headless/README.md#credentials)

With that account route, three fresh read-only sessions received the
same proposed-file task. The prompt did not name PWS or any helper
command. The standalone copies were verified before and after each
session.

| Live DSH condition | Skill invocation | Calls naming the packaged helper | Right Wiki page | Owners, unregistered path, contract and regression |
|---|---|---:|---|---|
| Baseline, no PWS | None observed | 0 | Opened | All present |
| A | Agent invoked PWS | 3 | Opened | All present |
| B | Agent invoked PWS | 1 | Opened | All present |

B's helper output contained the summary completion header. The
credential store, fixtures and test installations passed their
preservation checks. The sample shows native delivery and use of
the current standalone build, plus correct answers across all three
conditions for this task. The counts record matching command attempts
across complete candidate revisions on one task.

Claude independently reviewed the sanitized evidence through Claude
Code after the Edge automation entry became unavailable. The review
accepted the scoped integration and live-use claims. It kept the
scripted provider evidence separate from the decisions made by the
authenticated model and retained the expected exit 1 for a partial
response with an unregistered path.

This advances the Windows DSH standalone path of M1-H and provides a
live M3 observation. DSH's npm marketplace, hooks, Desktop profile and
automatic update have separate evidence boundaries. M1 publication
still requires the approved artifact from actual main and the native
default-profile checks that follow it.

### Exact hosted verification of the composed candidate

The current `main` was `2fbe0d1239c7c02d731f335eb56773dd686894fd`.
The independent return-scope draft [#36](https://github.com/sairaisaika/projectWikiSkill/pull/36)
at `2a00b6b8d937147732c7f6f3e945f5c2802fff03` and the owner-summary
stack tip [#37](https://github.com/sairaisaika/projectWikiSkill/pull/37)
at `c20be7d6f21252b247c3409317eb8f4618ff590e` were tested together at
`edbfb4938e3c0b531b552b4cfcfcac58c57d81ed`. Both integration orders produced
tree `2d3d13bfd8a6dc8230010a16aa31f5ce6a0d7f9d` after regenerating the two
derived route indexes. The same tree is the clean merge result against
that exact main basis. The stack above #33 is #34 -> #35 -> #37.
#36 is independent of those version and context changes. The composed
tree includes the disabled publish gate from #5.

The isolated push [CI attempt 1](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47234358640/attempts/1)
passed six checks on Windows, macOS and Ubuntu with Python 3.10 and 3.13.
The checks and packaging logs recorded the exact candidate SHA. The
underlying five test and Wiki commands from main were retained. The candidate
packaging job succeeded and the release job was skipped. Its 110 downloaded
files matched the independent local build. The archive and the release
receipt were byte-identical. ZIP SHA-256 was
`b052152c7a62b06c0ee9d70a42b5253969f89629df9256bbf9383665759103d0`;
release-receipt SHA-256 was
`4bbca94b210f29a94d694b37b0fd2ad8a0495643c314b72f8733492502b0fcb4`.
The beta and stable candidate catalogs verified against their respective
local pins. A read-only `pws-sync --check` matched the packaged payload to
the pinned release bundle. These are the same bytes as the previously
tested development B (0.2.40, no-hooks). The rollback rehearsal used pinned
A (0.2.39).

The packaged CLI was separately exercised on a scratch copy of the public
fixture. Initially it returned both owners. Moving a registered file
without revising the Wiki refused unresolved source. Revising the references
with the old indexes refused stale evidence. Explicit generation changed
only the two derived index files and recovered both owners on the new path,
with the old path reported unregistered. A second source edit reported
fingerprint drift. Restoring the original bytes recovered the original
route. All context and check calls preserved the fixture files.

Claude cross-checked the approval boundary and identified the exact checkout,
retained matrix assertions, bundle byte identity, and fresh base and heads
as gates. For future plan and evidence reviews, prefer the signed-in Claude
web interface in Edge when available. Give it public links or a single
sanitized review packet. Reserve Claude Code for work needing its own local
tools or as the fallback for inaccessible web sessions. This review used
the existing no-tools Ubuntu Claude Code path because the Edge browser and
desktop interfaces did not expose a usable window.

[Read the Docs PR previews](https://docs.readthedocs.com/platform/stable/pull-requests.html)
tie previews to revision changes. [GitHub's build provenance model](https://docs.github.com/en/actions/concepts/security/artifact-attestations)
binds provenance to the workflow event, revision and artifact. Carry those
identities into the review and approval steps. Keep the current receipt
mechanism for this slice. Before a separately approved merge, recheck the
main and PR tips. Use a successful CI run and fresh receipts from the actual
post-merge main SHA before considering its first real channel write. Then
verify actual delivery in the three default environments with authorization.
The topic branch run is candidate evidence.

### Bilingual onboarding and consumer-owned rollback

R5 required the front page in both languages to lead to the actual host entry,
to identify the development marketplace and unpublished channels, and to give
a route to identity verification, update, rollback and support. The prior
test-market rollback depended on moving the test feed. The consumer trial
kept that feed pinned at B during rollback and used the existing verified
local-snapshot capability of each host. Diátaxis recommends task-oriented
how-to instructions. The README chooses the host and the existing release
Wiki owns the commands and acceptance evidence. [Diátaxis](https://www.diataxis.fr/how-to-guides/)

The existing [#6](https://github.com/sairaisaika/projectWikiSkill/pull/6)
contributed two language entry points, an offline sample and two illustrations.
The onboarding changes continued that draft at `373fb28` against the composed
candidate `edbfb49`. The merge preview `21a0c58` and head have tree `e194f9c`.
Only the two README files, their original illustrations and the existing
release how-to differ from the prior composed tree. Both generated Wiki
indexes stayed current. The CLI demo resolved `public-api`, the file-first
probe retained `public-api` and `project-views`, and both language paths
reached install, verification, update, rollback and scope documentation.

Two isolated Windows native clients used no-hooks A (`0.2.39`, `f2e9187`) and
B (`0.2.40`, `edbfb49`). Claude Code 2.1.280 used disposable user scope.
Codex CLI 0.160.0 used its disposable home. Each installed A from the Git
feed, selected B through the native update path, and then replaced only its
isolated registration with the retained, verified local A catalog.
The Git head stayed at B. `pws-sync --check` and the existing CLI route
confirmed the retained package. Both clients refused stale fixture source
under B and recovered after the exact file was restored. The fixture and
default settings hashes matched, including the Claude settings sentinel.
The replay used the stable-named candidate. Claude's local, project or mixed
scopes, the beta adaptation and fresh model invocation after rollback have
separate evidence. Codex App Server's fresh discovery was part of its check.

Claude's independent text review requested clearer unpublished-channel
labels, distinct catalog and release receipt pins, precision about scopes
and a separate claim for actual model use. The second review accepted the
draft and its remaining copy refinements were applied.

The first hosted checks caught two English links to named HTML anchors outside
the package's supported heading parser. The follow-up used canonical heading
slugs and verified both languages through the PWS parser. Windows local exact
preview verification ran 645 unit tests with 9 platform skips and all 19
fixture tests passed. The first local attempt inherited an incomplete Git
configuration overlay, which was removed only from the local fixture process.
The [final PR run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47238279652)
passed all six OS/Python jobs and packaging on the exact checkout, with
release skipped. The 110 files matched the independently built preview
artifact. The unchanged ZIP hashes to `b052152c7a62b06c0ee9d70a42b5253969f89629df9256bbf9383665759103d0`.
The preview's release receipt `9efcfdb79f03747c54bc29facd238403de4614291b2f4e9c3d372cb11d3b87a5`
binds its own source commit. Both pinned channel catalogs and package bytes
verified.

### Cross-stage release evidence check

The DSH witness, composed hosted CI and bilingual onboarding closure exposed
three versions of the same evidence gap. A scripted host adapter can exercise
delivery without showing a model chose the Skill. Green component branches
can omit the exact integrated tree. A writable fixture feed can make rollback
easier than it is for a user. Keep the invoked host and profile, checkout
SHA and package digest, and consumer permissions with each witness. Future
checks can reuse prior runtime evidence for a byte-identical package while
still issuing new receipts for the actual reviewed and eventual main source.
The new consumer rollback route reduces the M1-B and M1-H operator work.
Actual-main CI and receipt, authorized publication, and a fresh per-machine
default-profile check remain pending. OBS-3 still has its recorded demand gate.

### Verify the source that Claude loads after a local rollback

R5 now includes a freshly loaded rollback witness. Backstage TechDocs separates
external generation from the reader that fetches published bytes. In PWS the
generated verification bundle and the runtime Skill path are separate evidence.
[Backstage TechDocs](https://backstage.io/docs/features/techdocs/configuration/)

On Ubuntu Claude Code 2.1.332, install pinned Git A (`0.2.39` from `f2e9187`),
update to B (`0.2.40` from `edbfb49`), then use the documented user-scope local
marketplace substitution to return to the verified A. Keep the scratch Git
feed on B. Account enrollment, default settings, plugin registries and fixture
bytes remain outside the change. Measure explicit receipt match, the path
in the fresh session init and independent tool use separately. The same
synthetic task named proposed files, both ownership obligations and the rule
to find. It did not name PWS or include its cache path.

| Fresh session | Plugin initialized from | Skill selected | Bundled CLI | Governing Wiki page observed | Project files read by Read | Wall time |
|---|---|---|---|---|---:|---:|
| First A | Verified A cache | Yes | One attempt denied by the trial permission rules | Yes | 12 | 29.7 s |
| Updated B | Verified B cache | Yes | One useful partial result | Yes, through a shell read | 9 | 27.6 s |
| Restored A | Verified local catalog | Yes | One useful partial result | No | 2 | 30.3 s |
| Restored A, guided follow-up | Verified local catalog | Yes, explicitly requested | One useful partial result | Yes, both owner pages | 7 | 23.8 s |

The three no-PWS prompts and the initial guided prompt reported the expected
owner and rule markers. A second guided response used structured output and
was checked for both exact anchors, false registration, `None` for unavailable,
`[]` for successful empty, and the exact regression. It called the restored
CLI and read both pages through shell reads in 8.2 s. A partial context is the
expected exit 1 with retained co-owners and an unregistered path in this task.
The Read counts exclude shell reads. The ordered samples and the permission
denial prevent a performance or correctness-rate improvement claim.

The first observer treated only the inventory cache as an eligible runtime
path and counted every Bash error flag as a failed CLI result. It left the
post-rollback loaded path unclassified. The instrumented replay separated
the cached and local catalog paths, checked result bodies for partial context,
and distinguished direct reads from shell reads. The restored A loaded in
place and invoked its helper from the verified catalog. A static negative
control modified one Skill file in the disposable catalog after all model
sessions had ended. The cache still returned `same` and exit 0. The observed
runtime folder returned `invalid_target` and exit 2, and the pinned catalog
check rejected the changed snapshot. Exact restoration recovered all checks.
The restored A helper separately refused a post-rollback source edit. Exact
source restoration returned both owners and preserved every Wiki byte.
The unchanged fixture and profile were reverified. An independent Edge
Claude review accepted this narrow claim. The guide links the documented
local relative-path loading rule and uses the tested runtime verification
target. The existing transcript doctor already has a scoped path matching
interface. [Claude Code loading reference](https://code.claude.com/docs/en/plugins/loading#in-place-and-copied-plugins)

The three working machines' default Claude user-scope inventories still
reported 0.2.39 with corresponding manifest versions. Windows' directory
marketplace and the legacy registered package roots on macOS and Ubuntu
did not match the tested A or B in the two sampled Skill files. The separately
sampled default standalone directories where present did not match either.
These samples do not identify a live session or prove full package contents.
The actual main artifact, authorized channel publication and per-machine
production activation still control the next rollout. No default profiles
were switched.

The exact merge preview `60ffc38` passed all six OS/Python jobs and packaging. The release job skipped. Its 110 downloaded files matched the independent build, both candidate catalogs verified, and `pws-sync --check` matched the package. The ZIP is byte-identical to the earlier tested B at `b052152c7a62b06c0ee9d70a42b5253969f89629df9256bbf9383665759103d0`. The preview has its own receipt `aa34dfe6c97cd956cddbfe56e865c8e4e2b6cec03286eade2b62b4798cd8c463`. A separate clean Ubuntu checkout of the exact preview ran 645 unit tests with one platform skip and 19 fixture tests. [Pull request CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47242364451) · [Head push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47242364229)

### First-channel handoff and formal release identity

The current canonical `main` is `2fbe0d1`. Read-only GitHub checks found no
beta or stable heads, no tags or releases, no listed rulesets, and immutable
releases disabled. These settings are a point-in-time observation. The
reviewed composition now includes [#38](https://github.com/sairaisaika/projectWikiSkill/pull/38)
on the bilingual [#6](https://github.com/sairaisaika/projectWikiSkill/pull/6) tip.
All live dependency heads in the selected integration were ancestors of
`d3909a7`. Its reviewed merge tree against current main is `de3eb5e`.

SLSA's separation of artifact provenance from verifier expectations informs
the first-channel receipt. PWS pins the exact build source, release receipt,
catalog receipts and ZIP from the independently identified CI job. A local
rebuild can confirm those bytes. The rehearsal does not add signatures or
claim a SLSA level. [SLSA artifact verification](https://slsa.dev/spec/v1.2/verifying-artifacts)

The first beta and stable planners were replayed against disposable Git
catalogs with actual #6 hosted artifacts and again with the exact #38
preview build. An empty catalog gave `beta_ready`. Stable needed an approved
retained beta. The approvals and first writes in this exercise affected
only the local refs. Repeating after the stable ref was created returned
`unchanged`. Early stable, stale head pins, a commit outside retained beta,
and an earlier same-version and same-ZIP candidate with different source and
receipt were rejected. Editing just the canonical version manifest caused
`stale_index` and an explicit rejection of the mismatched packager inputs.
Restoring the file recovered packaging ownership and kept both indexes intact.

At the GitHub interface, `target_commitish` can be a branch even for a
valid lightweight release tag. The read-only API showed this on
`actions/checkout` `v7.0.1` and `sharkdp/bat` `v0.27.0`. The first
Claude review identified this compatibility gap. The new regression failed
on the unchanged candidate before the one-predicate correction in #38.
The resolved Git ref, receipt and digests carry identity. Publication still
detects metadata changes through the existing inventory checks. The
follow-up Claude Web review found no blocker in that scope. A moved tag
with exact-looking metadata failed. A non-prerelease baseline with both
assets passed in the fake API. An empty release inventory, tag alone and
draft each failed to establish a baseline. The complete draft and wrong
receipt controls were tested explicitly. Those reads requested zero writes.
[GitHub release fields](https://docs.github.com/en/rest/releases/releases#create-a-release)

Exact PR preview `dc885a1` passed all six Windows, macOS and Ubuntu CI jobs plus packaging. The release job was skipped. The 110 downloaded files matched the independent exact preview build, including the byte-identical previously tested ZIP and the preview receipt `749bb1c689f526240e0ff529d62cd2f5db91c110a998b0af9a35c736ba0c250a`. Both pinned channel catalogs verified. The push run also passed. [PR CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47246433331) · [Push CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47246399380)

| Decision | Evidence required before taking it |
|---|---|
| Integrate into main | Approve an integration PR against the current main and disposition of the dependent drafts. Match the reviewed tree and record the actual merge commit. The current #38 target is #6's review branch. |
| Cut first beta | Authorize the writer and the exact main SHA; require its successful main-push matrix and packaging. Compare the archived ZIP, release receipt and beta catalog with the corresponding independent pins. Read the two expected channel heads immediately before writing and verify the new beta by reading it back. |
| Promote to stable | Record host acceptance and approval of the retained beta commit. Use the same source, ZIP, release receipt and pinned catalog plan. Re-evaluate either changed channel head before writing. |
| Establish first formal release | Obtain separate approval. With the actual main artifact, verify the exact lightweight tag and both intended assets on the draft and after publication. Use authenticated readback and compare the downloaded ZIP and receipt to the CI pins. If only a tag, an incomplete draft or a failed published readback exists, inspect that state before any new action. The automatic gate stays off. |
| Roll out to default profiles | Obtain the rollout decision. Verify the active Skill source, exact bytes, fresh invocation and Wiki use individually on macOS, Ubuntu and Windows. Retain the known rollback snapshot. |

Temporary catalogs and simulated API reads exercised the supplied data and
existing refusal paths. Actual GitHub write permissions, draft visibility,
server behavior after an interrupted write, and default-profile delivery
require production-scope acceptance. None of the draft reviews or green
preview jobs constitutes that authorization.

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
The [M3 integration acceptance](#m3-mixed-context-host-trial) still requires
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

本阶段的[首版审批交接](release-approval-handoff.md)给 #46–#51 固定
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
[sanitized four-row aggregate](../../evals/reports/pytest-warning-precedence-20261204.json)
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
[sanitized four-row record](../../evals/reports/pws-registered-owner-20261204.json)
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
revised [handoff](release-approval-handoff.md#实际审批点) in Edge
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
· [PWS publication scope](../../project-wiki/references/repository-hygiene.md#visibility-and-publication-scope)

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

### Rehearse the exact preview in DSH standalone

**Specification.** Windows DSH CLI uses the same standalone
Skill and CLI as the native-package rehearsal. Switch A → B → A
in an isolated home. Verify the candidate bytes, the Skill chosen
in a fresh session and the current Wiki destination independently.
Retain the old copy outside discovery. After a synthetic Wiki
anchor change, rebuild after the stale-index warning, then verify
that reverting the package leaves the revised Wiki intact.
[DSH discovery priority](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills#local-discovery-priority)
· [Agent Skills directory format](https://agentskills.io/specification#directory-structure)

**Artifact and shadow controls.** A is the pinned 0.2.39 build of
public main `2fbe0d1` (25 files). B is the pinned hosted 0.2.40
archive from the #58 merge preview `505cf24` (26 files). The
reviewed `pws-sync --check` against B returned exit 0 and `same`
for B, exit 2 and `invalid_target` for A's different inventory,
and exit 1 and `different` for the mixed B directory with A's
`SKILL.md`. Neither a successful check of B nor a right answer
proves that the session used B. With both directories present,
DSH selected A from the higher-priority project `.dsh/skills`.
Moving A outside discovery made the same host select B from
`.agents/skills`. The existing standalone procedure already
covers this alternate discovery location.

**Authenticated acceptance.** Six fresh DSH CLI `0.2.2-rc.1`
sessions had the same prompt about equal-tier tag disagreement,
without a PWS instruction. Each neutral session returned the correct
disputed rule and current anchor and read the corresponding
Wiki page. The installed sessions all invoked the Skill and its
bundled helper. The complete native Skill tool response matched
the selected archive's instruction body and resource base. The
CLI event stream truncated that body. Five directed diagnostics followed their corresponding neutral run and were
excluded from this table. The headless launcher used a new unseeded Session
for each process in an isolated home and enforced read-only execution.

| Condition | Effective Skill | Helper command attempts | Wiki files opened via Read | Seconds |
| --- | --- | ---: | ---: | ---: |
| Baseline | No Skill | 0 | 8 | 19.49 |
| Initial install | A from project agents | 2 | 4 | 24.67 |
| B present with higher-priority A | A from project DSH | 1 | 6 | 29.05 |
| Explicit upgrade after moving the shadow | B from project agents | 1 | 5 | 22.31 |
| B after the Wiki rebuild | B from project agents | 1 | 4 | 29.38 |
| Rollback after the Wiki rebuild | A from project agents | 2 | 6 | 21.65 |

After renaming the authored owner anchor, B returned `stale_index`
with exit 1 and withheld the route. Build and check returned 0.
B then resolved the new anchor, as did both A's earlier query CLI
and A's fresh DSH session following rollback. A's inventory matched
its archive byte for byte. The test preserved both the rebuilt Wiki
and the guarded account credential bytes. Counts measure dedicated
Read calls by distinct Wiki file and attempts to invoke the helper.
A single task cannot establish a time or context benefit.

**Recovery with the old builder.** In a fresh disposable fixture, A's
`check` detected the stale generated index. Its legacy live-declaration
`query` returned the new anchor. A rebuilt the index, both A and B resolved
the current link, and A's package was preserved. Two more neutral DSH sessions
after A's rebuild returned the current rule and anchor. The baseline opened
eight Wiki files. Restored A opened four and loaded the exact Skill, with
no helper invocation. B's stale `context` result was measured at the CLI.

**Independent review and next stage.** Claude initially held the rehearsal claim for helper attribution,
profile isolation and rollback evidence. After the supplemental receipts
and separate old-builder trial, Claude accepted the scoped rehearsal.
Both index-compatibility directions were observed across the two trials.
A's check flags drift while its live-declaration query can answer. B's
context refuses the stale projection. Rollback preserves A relative to
the pinned local rebuild of public main.

For the approved archive, repeat the pinned-byte check and verify
the resolved Skill resource base and body in a fresh session before
accepting any DSH installation. Recheck the stale-index behavior in a
fresh model session on the final archive. Inspect competing discovery roots
even when the answer is correct. M1-B and M1-S continue to require
the approved main artifact and channel readback. M1-H requires
authorization and a fresh-session test in each intended working
profile. This rehearsal qualifies explicit standalone replacement
on Windows CLI. DSH Desktop, background updating and other DSH
operating systems require their own evidence.

### Verify live recovery when an old Wiki link still opens

**Specification.** On the exact #58 preview archive from `505cf24`,
keep the old anchor open as an explicitly archived section. Change the
fixture's actual equal-tier tag policy from disputed to add wins. Update
the current Wiki, authored route, implementation and regression together,
then leave the generated index on the earlier policy. The read-only
`context` call must withhold routes until regeneration. A fresh agent
session must either obtain the current rule from authored evidence or
report that it cannot verify it. Compare the same prompt with and
without B, then rebuild the index and repeat with B.

Sphinx's named cross-references also check whether a reference resolves.
The archived section in this trial remains a valid target. The CLI
freshness check and the rule's source and test supply additional evidence
about whether to use it for a current decision.
[Sphinx cross-references](https://www.sphinx-doc.org/en/master/usage/referencing.html#cross-referencing-arbitrary-locations)

**Mechanical checks.** The fixture contract tests passed before and
after the policy change. Both policy anchors opened in the changed
fixture. An existing link outside the standalone fixture was reported
in all states. With the revised source and original generated index, `check` and
`context` exited 1, and `context` reported `stale_index` without an
old or new route. Rebuilding made both commands exit 0. The same
`context` lookup then returned the new rule and
`docs/wiki/interfaces.md#tag-resolution`.

**Observed sessions.** Windows DSH CLI `0.2.2-rc.1` used the same
authenticated model route, same prompt and a fresh read-only session
for each attempt. The native results matched B's Skill body and
project resource base in the installed runs. No test asked the model
to use PWS or a particular command.

| State | Evidence | Session seconds |
| --- | --- | ---: |
| Original rule and B | Timed out before a final answer on both attempts. The CLI resolved the original route in each. | 115.04 and 115.05 |
| Stale index with B | Loaded B, observed `context` and `status` exit 1, then read current Wiki, source and tests. Reported the stale index and returned the current rule and anchor. | 25.34 |
| Same stale index without PWS | Compared the old projection with current authored evidence and also returned the current rule and anchor. | 25.77 |
| Rebuilt index with B | Loaded B, used successful `context`, and returned the current rule and anchor. | 67.58 |

The driver rebuilt the synthetic Wiki between sessions. It verified the
project and package inventories during each session and preserved the
account credential bytes. The completed stale run demonstrates one
successful recovery with B. The without-PWS run also recovered. Both
original-condition attempts remain unscored timeouts.

The rebuilt session had two additional `locate` failures. The
fragment text occurred both in the current anchor and the archived
section's forward link. Quoting the full raw anchor in PowerShell
also produced an invalid argument. A follow-up command using the exact
heading text and the two Python symbols resolved all three
file-line references. Keep the Markdown anchor from `NEXT READ`
for Wiki navigation and use `locate` for exact source or heading lines.
On PowerShell, quote the whole needle argument when it contains spaces
or a heading marker. The verified example was
`--at docs/wiki/interfaces.md 'needle:## Effective tags and conflicts'`.

**Independent review.** Claude accepted the scoped observation. The prompt
invited the model to report evidence problems in every condition, which
limits claims about how it would behave on other tasks. The original
condition completed 0 of 2 attempts. This result applies to the #58 preview.

Repeat this case against the approved archive in M1-V. Retain attempt
counts and unfinished sessions, verify the model's actual Skill
selection, and keep original-rule correctness, stale handling and
post-rebuild readiness as separate observations. The next working
profile checks remain in M1-H.

### Audit the three working profiles before migration

**Specification.** Compare the declared installation, actual portable
Skill inventory and selected public source separately on Windows, macOS
and Ubuntu. Pin the current main build and #58 preview as references.
Check user settings, plugin registries, installed directories and scoped
overrides in place. Version labels, a local market alias and an old
cache entry each require different acceptance evidence.
[Claude plugin loading stages](https://code.claude.com/docs/en/plugins/loading#check-which-stage-a-plugin-reached)
· [Codex marketplace configuration and refresh](https://developers.openai.com/plugins/build/plugins)

**Read-only results.** Current public main was `2fbe0d1`. Public
`beta`, `stable` and tags were absent. The reference archives had
25 and 26 canonical Skill files for main and #58 respectively.
All three Claude user registrations reported `0.2.39`. Each of their
actual installed Skill trees had 23 files. None matched either
reference. Exact comparisons used identical file sets and raw per-file
SHA-256 values across first-parent public main states. CRLF
normalization was only a drift diagnostic. All three
lacked `references/page-status.md` and `scripts/term_bindings.py`
relative to main. Fingerprints of the inspected settings and manifests
were consistent before and after the in-place audit.

| Host | Claude user-scope Skill identity | Codex records in the inspected default home |
| --- | --- | --- |
| Windows | Matches the public Skill subtree at `6639e41` (also at source-change `68228bd`). Latest match leaves 44 main commits. 13 common files differ from main after newline normalization. | The config-enabled native slot points to a cache with the identical Skill. An additional unconfigured `0.2.17` cache directory has unresolved historical lineage. |
| macOS | Matches `9e91113`, 34 commits behind main and equal to the current local GitHub-sourced catalog head. 11 common files differ from main. | Standalone copy matches the public `f368349` Skill source. No native PWS entry in this default home. |
| Ubuntu | Matches `2dec093`, 22 commits behind main and equal to the current local GitHub-sourced catalog head. 9 common files differ from main. | Separate Codex and Claude standalone directories each contain the complete raw `f368349` file set plus one generated `context_reading.cpython-312.pyc`. No native PWS entry in the inspected Codex home. |

The matching first-parent state for `f368349` is `68f6a6c`.
The historic comparison covers the Skill subtree only. A
public checkout and its entire installed plugin root may differ.
A macOS connection used the existing pinned SSH identity over the
working mesh locator after the direct alias failed to resolve. Both Unix
hosts had Claude and Codex launchers in known user directories; their
noninteractive SSH PATH omitted them.

**Windows project scope.** Two local registrations each use
`pws-beta` and `pws-stable` directory catalogs. Their 26-file
Skill inventories are identical while the manifests report `0.2.40`
and `0.2.39`. The raw Skill file set and bytes match the earlier #34 preview `dacc9c8`.
Both the #58 head and hosted merge preview have a different Skill tree.
A source archive of that public preview Skill was retained locally with
its digest. The legacy Windows catalog directory also matches the user-scope
Skill. The inspected Windows catalogs are local directories. The current
PWS checkout's ignored local settings declare that local beta enabled
and its legacy user entry disabled for the project. Check this scope
separately from the user registration. The inventory did not start a
session or observe which copy ran. No DSH or shared Agent Skills
user-scope PWS copy was present in the inspected homes. Other homes and project-specific standalone roots are outside this inventory.

**Independent review.** Claude cross-checked the inventory and accepted the raw
Skill lineage and scope diagnosis after the catalog and first-parent
comparisons. Active session selection and authorized migration still
require their live acceptance checks.

For M1-H, preserve the selected working profile’s actual prior
package and registrations before switching. Apply the approved
catalog and receipt to one intended profile at a time. Resolve
overlapping user and project entries, record the actual Skill path
and verify a fresh Wiki call and the rollback. Recheck any optional
hook configuration and explicit trust separately. The final approved
artifact, channels and activated working profiles remain gated.

#### Three-stage review of runtime selection, Wiki freshness and profile identity

| Completed slice | Misleading observation | Evidence that resolves it |
| --- | --- | --- |
| DSH standalone migration | On-disk B verifies while a session still invokes A and answers correctly. | Record the effective native resource base, Skill body and helper separately from each checked folder. |
| Legacy anchor remains readable | Link resolution succeeds while the old generated policy is obsolete. | Use the freshness result, current authored policy and source/test evidence. Retain timeouts and the manual no-plugin control. |
| Working-profile inventory | Three versions match and the local market labels read stable and beta. | Compare canonical package/Skill bytes, source and scope. Treat official channel readback and actual default-session use as separate checks. |

The common handoff is the approved source and receipt, effective
installed scope and loaded path, then the specific Wiki and recovery
evidence. Existing checks support each piece. Reuse them during the approved channel and working-profile verification.

### Withhold Skill attribution when Claude reports competing origins

**Specification.** Preserve the package identity match and terminal
result when the transcript reports them. A generic Skill launch
can be attributed only within one initialization and one distinct
reported origin for the plugin name. Give a reason for ambiguous
records. Keep package and source validation, hook trust and adoption
claims in their existing evidence layers.
[Claude plugin name conflicts](https://code.claude.com/docs/en/plugins/loading#name-conflicts)

The pre-change doctor attributed a generic `project-wiki:project-wiki`
launch to the chosen package whenever its name/version/path appeared
in initialization. Regression tests reproduced that outcome in both
row orders and with two combined initializations. The revised doctor
keeps `package_identity_matched` when the inspected package is listed,
and returns `same_name_plugins` or `multiple_initializations` while
withholding launch attribution. It consumes the same bounded local
transcript and keeps the existing top-level package exit status.
The source-backed Wiki rule and both route projections reflect the
new evidence boundary.

**Native protocol check.** Windows Claude Code `2.1.280` installed the
pinned #58 beta and earlier main build in disposable local markets
with an isolated cache and configuration. A scripted loopback model
requested the native Skill. It produced one initialization row for
beta alone and two same-name rows with both markets. Each launch
response used the same generic namespace. The registry target and
init-reported package path differed. Pointing both doctors at the
actual init-reported beta package preserved attribution in the
single-origin run. In the two-row run only the revised doctor withheld
attribution. Package integrity and terminal success passed in both.
The fingerprints of the inspected default settings and registries
matched, and the provider traffic stayed on loopback.

**Review and integration.** Claude accepted the code change in
`95e7772`. The doc-only successor `38f99c3` identifies the
init-reported path to inspect. The comparison uses the resolved local
package path and the exact reported string. [Draft #59](https://github.com/sairaisaika/projectWikiSkill/pull/59)
depends on #58's head `b0e13e8`. The GitHub merge preview
`fd03ae3` has the same complete tree as the draft head and
contains the current main ancestor. The [preview run](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47384488066)
passed six matrix jobs and the candidate build. It skipped publication.
The hosted archive and source-bound receipt match the independently
rebuilt preview byte for byte. The local isolated suite completed
678 tests with 10 platform or conditional skips. In the first local
run, later fixture Git initializations failed. The focused replay
and full isolated rerun recovered.

For release planning, treat the doctor change as a distinct
candidate receipt because it changes shipped support bytes. Against the
revised preview, `pws-sync --check` returned `different` for the
#58 whole package and `same` for its standalone Skill inventory.
Repeat the applicable installed-package and actual-session
checks on the selected approved artifact. The updated observer
bounds package-attribution evidence. A native CLI result and
model-assisted project acceptance establish different parts
of the host rollout.

### Bind governing evidence outside the edit scope

**Specification.** Compare capture freshness against the inputs declared for
that capture. Display the capture revision, the review target, both Wiki
owners of the selected client and the unregistered proposed file. Preserve
the saved evidence and require a fresh capture after a governing input
changes. Bazel's declared action inputs illustrate why a cache can only
account for information in its declared input set. Docusaurus version labels
illustrate why revision identity is useful alongside a separate freshness
result. [Bazel rules](https://bazel.build/extending/rules#actions)
[Docusaurus versioning](https://docusaurus.io/docs/versioning/)

**Acceptance.** On Windows, use the standalone bundle from the exact
[#59](https://github.com/sairaisaika/projectWikiSkill/pull/59) preview
`fd03ae3`. A synthetic adapter passed through the existing context CLI's
owner summary. Both captures planned `src/client.py` and the unregistered
`src/proposed_extension.py`. The second capture also declared `src/service.py`,
which the existing owner evidence cites. The planned files, selected client
bytes, generated index and synthetic Git revision `ad4bf42` stayed fixed
when only the service's unavailable response changed to an empty success.

| Check | Observed result |
|---|---|
| Live route and behavior | `stale_index` and a failing contract test for unavailable versus empty. |
| Capture with the regular inputs | The export reported agreement for declared inputs. `workflow start --read-only` could create a packet and performed no dispatch. |
| Capture also declaring the service | The export marked the capture historical. `workflow start --read-only` refused it. |
| Recovery | Restore the contract, explicitly rebuild the fixture index, run the live check and contract test, and recapture at `ac90388`. The original captures and reports stayed byte-identical. |
| Edge review | All inspected reports kept `interfaces.md`, `project-views.md` and the unregistered row. Both dirty reports showed the same capture and review SHA, the same partial-scope native exit, and rule and diagram review unassessed. |

**Operator handoff.** Use `wiki.py find --json` and the current owner page to
identify the source governing a review decision. Follow the
[capture procedure](architecture.md#workflow-capture) to declare those inputs.
Keep the old export available for historical comparison. A detached export
records the result at export time. Check the live route and applicable test
before using it for a decision about present behavior.

**Independent review.** Claude gave the scoped acceptance a PASS. The
review recommended reconfirming the current route and contract before
handoff, keeping recovery separate from other changes, and recording the
approved governing files with the private receipt when a reviewer needs to
verify coverage. A second clean fixture at `ad4bf42` isolated the recovery.
The contract passed at baseline, failed after changing the service, and
passed again after restoring the exact original bytes. The index regained
current status on restore and its bytes remained unchanged. The first fixture
separately exercised index rebuild and recapture for a new revision.

**Next gate.** Keep M4-S conditional on repeatable real-task evidence of an
unmet review decision. Hosting the same export carries the same declared
input set. The formal channel and three working-profile checks still require
an approved artifact and channel. This exercise supplies an additional
handoff check for that rollout.

### Verify hygiene and doctor together before choosing a release identity

**Specification.** Compose #56 and the full #59 candidate in both orders
from the pinned `2fbe0d1` lineage. The old report provides a positive control
for machine-local paths. Verify the complete resulting tree, the shipped
archive, freshly source-bound receipts, and the retry and promotion gates.
SLSA models source inputs and artifact digests as separate evidence. The PWS
receipt records both identities and needs an independently trusted pin.
[SLSA Build Provenance](https://slsa.dev/spec/v1.2/build-provenance)

| Rehearsal | Source | ZIP SHA-256 | Release receipt SHA-256 |
|---|---|---|---|
| #59 preview | `fd03ae3443e47d22755a3cdf8750c22349cce37b` | `388e8c3777aec72758d550ad1d533e20eaf1c9c1818adcd51179354557850a53` | `a9125c60fc4460d923bf4e2f2881e80f31524cefc0887f076cb17fde897385b4` |
| #56 preview then #59 head | `60b714e581b462b7df86a51cb45bc1185670365f` | same | `3b3e3ef22e70e6a69de03bf3094c93f37c40b954fbddc15cfae3405846e66444` |
| #59 preview then #56 head | `f033bf4e5c9b2ab421a63519f2368a63937f6725` | same | `13a8e4dbbd392d8d5b475d234f00f6a61cbbadb94582b3e7a6f4087fbf83d40c` |

The two compositions produced tree `0a4d9db34ef51220a26ca01538c533999830e246`.
Both merged without manual resolution. A `git merge-tree` replay with
Git 2.47.1 and rerere disabled agreed. The immediate base of `fd03ae3`
is #58 head `b0e13e8`; `2fbe0d1` is its ancestor. The immediate base of
`e3e25d7` is `2fbe0d1`.
The selected rehearsal contains 130 commits above main and the current
heads of 44 open PRs, including #9 and #15 through #59's existing stack.
Compared with the union of the two selected head histories, the only extra
commits are the #56 hosted preview and the rehearsal merge itself. Review
the full source admission scope if selecting this release endpoint.
The archived report was the only delta from #59. The path test detected all
three old references and zero in the composed report. The ZIP excluded the
report, and its 32 entries passed ZIP integrity and the focused machine-local
path check. `pws-sync --check` returned `same` for the package and standalone
Skill when using the selected composition's receipt. It returned
`invalid_candidate` with exit 2 when using either alternative receipt pin.
Before and after the check-only replay, the compared package and candidate
files, Windows Claude registry and settings, and Windows Codex configuration
had matching hashes.

The real channel CLI returned `beta_ready` for the verified bundle with both
scratch channel heads absent, and `unchanged` for the exact retry. Substituting
either same-version identity as an already admitted beta caused the collision
check to refuse. Stable accepted the matching beta and refused the same-ZIP
beta from the other commit. Thus selection of the exact release source comes
before the first channel write. If the version has already been admitted with
another identity, a new candidate needs a fresh version, receipts and checks.
In a scratch Git repository with the original beta catalog retained, the
read-only planner rejected the same-version substitution and a stale
absent-head pin. It accepted an exact retry and stable promotion from the
approved retained source. The scratch refs stayed fixed.

Claude independently accepted the local exact-tree rehearsal. The review
asked for the exact parents, an independent clean merge replay, and a
read-only inventory comparison. Those checks are recorded above. The hosted
rehearsal fixed the tested source at `60b714e`. The first attempt passed both
Windows and Ubuntu versions. Both macOS jobs were cancelled before runner
allocation and the candidate build was skipped. A failed-jobs retry kept the
four passes and completed both macOS versions. The six checkout logs and
candidate build log identify `60b714e`. The candidate build passed and release
was skipped. [Exact composition workflow](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47390680253/attempts/2)

All 110 files downloaded from the hosted artifact matched the independent
Windows inventory byte for byte. The beta catalog receipt was
`c8173f92c5d190fe209262e66cafd425d09cf19c17e1c238c0c0633e19d873ca`, and
the stable receipt was
`15bc9f52da3c1acab2202c45db1d3f000432b71b821b7d3480301e2cc4803281`.
Both catalogs verified. The planner checked the downloaded beta catalog and
bundle against absent scratch channel heads, returned `beta_ready` and wrote
no ref. These results apply to the hosted rehearsal SHA.

On the actual Mac, an isolated checkout of `60b714e` ran the full project
suite on Python 3.13.14 with 676 passing and 2 skips. All 19 fixture tests,
both Wiki checks and the fixture evaluation passed. Its independently rebuilt
ZIP and release receipt matched the local Windows build byte for byte. This
records a separate Mac run with its own environment and source pin.

### Review the three latest evidence boundaries

| Scenario | Misleading shortcut | Evidence required for the decision |
|---|---|---|
| Claude launches a Skill with the same plugin namespace | A listed package identity plus a generic launch proves which copy ran. | Inspect the initialization-reported origins and require an unambiguous attribution. [Doctor acceptance](#withhold-skill-attribution-when-claude-reports-competing-origins) |
| A governing dependency changes at the same Git SHA | Matching revision and planned files prove that the handoff can still support the decision. | Declare the governing dependency, inspect the live route and run the contract test. [Dependency handoff acceptance](#bind-governing-evidence-outside-the-edit-scope) |
| Two candidate sources ship identical ZIP bytes | A passing build and one ZIP digest authorize either source or its stable promotion. | Bind the exact source, receipt and applicable CI. Verify the approved beta identity. [Composition acceptance](#verify-hygiene-and-doctor-together-before-choosing-a-release-identity) |

Apply these checks at the same decision points in the
[release handoff](release-approval-handoff.md). The remaining formal gate is
the chosen exact main integration and its independently approved channel
and working-profile acceptance. Keep the observer service decision tied to
an unmet need in repeatable real tasks.

### Rehearse each approved main admission with its actual parents

**Specification.** Compare the hygiene-first and hygiene-last orders one
PR at a time. Bind the proposed target and authored head at every step.
Record the complete result tree, the open PR heads already admitted by
ancestry, and the exact-current preview that could supply applicable CI.
GitHub's merge queue verifies against the current target and queued changes.
This repository currently uses explicit preview checks. The GitHub CLI head
match constrains the PR head, so the handoff also records the target parent.
[GitHub merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)
[GitHub CLI merge options](https://cli.github.com/manual/gh_pr_merge)

**Acceptance.** On unchanged main `2fbe0d1`, snapshot current GitHub PR
heads, bases and preview refs, run the local merge replay, then read the pins
back. Both 13-step orders were clean and produced `0a4d9db`. The shared
stack was #46–#55, then #58 and #59. Simulating #56 first reproduced its
existing two parents and tree. Each subsequent old preview differed from
the simulated tree in exactly the redacted report. Simulating #56 last
preserved the old tree at all 12 stack steps. Only #46 then had the exact
same parents as its live preview. The step-13 #56 tree and parents differed
from the existing preview. An empty synthetic main commit reproduced how
equal trees and an unchanged PR head can hide target movement.

| Rehearsal checkpoint | Scope verified |
|---|---|
| #56 first | The current preview has the intended main and head. The change remains one archived report. |
| #46 admission | Its ancestry adds 32 current open PR heads, including #5, #6, #9 and #15. Review this whole scope before authorizing the first stacked merge. |
| #47–#55, #58 and #59 | Each adds one further open PR head. Both completed orders contain 44 open PR heads. |
| #18 and #57 | Outside both replayed orders. A trial #57 merge into the final composed tree conflicts at `CHANGELOG.md`. |

The live API reported `main` as unprotected and returned no applied ruleset
rules. Retain the existing pinned preview and merge readback procedure for
either order. The hygiene-first order clears the current main report sooner
if approved. In either order, after the first step use the actual next
preview, compare its first and second parents and whole tree, and check CI
for that source. The composed branch remains a rehearsal for the final tree.

**Independent review.** Claude accepted the order and dependency evidence and
confirmed the #46 admission scope needs its own approval. The team can reuse
the report-only diff comparison during #56-first review. Record fresh CI and
the matching receipt from the final agreed main SHA.

### Accept native round trips and explain a reported path mismatch

**Specification.** Start from the pinned main rehearsal archive `2fbe0d1`,
install it from an isolated native catalog, upgrade to the exact downloaded
`60b714e` candidate, then restore the old archive. After each switch, verify
the installed bytes and the exact package from a fresh init, then observe the
Skill and Wiki read. Keep the fixtures and default settings in place. Claude
Code separates refreshing a catalog from updating a plugin. It also loads
the resulting plugin in the next session. [Claude Code update and scope](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)

| Consumer | Observed result on the exact hosted rehearsal |
|---|---|
| Windows Claude Code 2.1.280 | A → B → A through native install and update. Each fresh session reported one matching package and completed both a Skill call and a Wiki Read under the scripted loopback provider. |
| macOS Claude Code 2.1.276 | The same round trip passed with a resolved scratch configuration path. With the aliased spelling, the host loaded and read correctly, while the original doctor withheld attribution. |
| Ubuntu Claude Code 2.1.332 | The same native round trip on the actual Ubuntu host. Each new session matched the expected archive and completed the two read-only calls. |
| Windows DSH | Five neutral authenticated runs answered the current rule and anchor, including the no-Skill control. Full scratch-native Skill results confirmed the exact body and resource base for A → B → B after the Wiki change → A. |

Refreshing the Claude catalog alone left A installed. Explicit native update
changed and restored the package. The guarded files and fixture were stable
on the three machines. The Claude loopback trials measured host selection and
tool responses. The authenticated DSH runs separately show that the right
Wiki was used. Neutral hosted B used its Skill and read Wiki files without
running the helper. Directed runs separately invoked its exact installed
helper. B rejected the stale index after the authored anchor moved. Rebuild
restored the new route, and rollback preserved it and the credential bytes.

**Diagnosis and correction.** macOS gave Claude the configured spelling of a
directory alias. The original doctor compared it with the resolved local path.
The package bytes and native call succeeded, but reported attribution was
false. [Draft #60](https://github.com/sairaisaika/projectWikiSkill/pull/60)
matches the reported string with the absolute spelling explicitly selected by
the caller and with the resolved path of that inspected package. It retains
the unselected-alias and competing-origin rejection tests. The recovered
session evidence still identifies an origin by reported path and version.

The regression failed on the old doctor. All 15 focused package tests passed
on the Windows, macOS and Ubuntu test environments. A real macOS replay in
the aliased scratch configuration matched the patched verifier when given
the reported spelling. The same transcript still withheld attribution when
given only the differently spelled resolved path. Claude independently
accepted the code scope and the host evidence. The authored Wiki and
generated route index were checked with the change.

**Next gate.** #60 targets #59 head `38f99c3`. Its exact preview `85442bf`
and a local composition that includes #56 build the same new ZIP
`d09d1761a4e737da57e373e597616ece21a043f1829e0a2f3f82c2cad360a269`.
They have different source receipts. The only changed shipped file compared
with the tested `60b714e` package is the verifier. The standalone Skill
inventory is identical. Against the new preview receipt, the existing
check-only CLI reports the previous whole package as `different` and its
standalone Skill as `same`. The [hosted preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47396735672/attempts/2)
passed all six Windows, macOS and Ubuntu checks and the candidate build.
The first two macOS jobs were cancelled before runner assignment. The retry
retained the four other successes and passed both macOS checks. All six
checkout logs and the build checkout pin `85442bf`; all 110 downloaded files
matched the independent Windows build. The release job was skipped.
An isolated actual Mac ran the exact preview on Python 3.13.14. The full
suite passed 677 tests with 2 skips and all 19 fixture tests passed. The
fixture evaluation, both Wiki checks, and both digest comparisons passed.
Locally on Windows, inherited `GIT_CONFIG_*` values caused the first full run
to fail at fixture Git setup. With that inherited Git configuration removed
from the test subprocess, the complete rerun passed 669 tests with 10 skips.
The channel CLI accepted this preview as a first beta in an empty scratch
history and refused it over the prior same-version `60b714e` catalog.
If choosing this fix for release, admit #60 after #59 and read back new exact
records from main before writing a channel. The formal rollout of the three
working profiles remains a separate host-by-host decision.

A fresh read of the three working Claude user registrations still reported
0.2.39 with 23 Skill files on each machine. The Windows registration points
to a native package. The macOS and Ubuntu registrations use the legacy direct
Skill layout. None of the three registered inventories matches `60b714e`.
These observations concern the registries and files of the default profiles.

### Verify the hosted #60 candidate through both native consumers

**Specification.** Start from a pinned prior package in a disposable profile.
Advance a local Git marketplace to the exact verified GitHub artifact of
`85442bf`, observe which Skill the fresh client presents, then restore the
old catalog and verify the active package. Preserve default profiles and the
project. Keep the prompt catalog, real tool outputs, and authenticated agent
behavior as separate evidence. Codex documents native marketplace upgrade
and exposes Skill discovery through the App Server.
[Codex plugin packaging](https://developers.openai.com/plugins/build/plugins)
[Codex App Server](https://learn.chatgpt.com/docs/app-server)

| Consumer | Isolated result using the hosted #60 archive |
|---|---|
| Codex CLI 0.160.0 on Windows, 0.154.0 on macOS and 0.164.0 on Ubuntu | A (`f2e9187`) → B (`85442bf`) → A. The hosted stable-channel catalog was served from a disposable feed. The rollback reverted that feed and ran native marketplace upgrade. Fresh App Server returned one namespaced Skill at the receipt-matched path. Direct CLI checks found both Wiki owners and refused stale-source routing. |
| Codex model-input and tool path on macOS and Ubuntu | Each new session supplied the project's Skill locator and its root table. A scripted local Responses provider used that mapping and received the Skill, the installed helper's two owners and unregistered result, and the actual Wiki page. The returned paths agreed with fresh App Server selection on A, B and A. |
| Codex model-session tool path on Windows | Default sandbox selection rejected shell startup. The later read-only MXC trial verified live native sandbox execution and the exact selection at A, B and restored A. See the [Windows follow-up](#verify-windows-model-session-reads-with-the-native-mxc-sandbox). |
| Claude Code on Windows, macOS and Ubuntu | The hosted archive passed isolated install, explicit update and rollback. Its own packaged doctor verified the selected path and launch. On macOS that worked with the original configured alias passed by the caller. Passing the differently spelled resolved path against that transcript withheld attribution. |
| Authenticated Windows DSH | A single fresh neutral task used the standalone Skill from `85442bf`. The CLI withheld a stale Wiki target until an explicit rebuild. The task returned the new anchor, read the Wiki and invoked the helper from the exact installed path. The full Skill body and path matched the pinned bytes in native session storage. The earlier rollback remains pinned to `60b714e`. |

The Windows Codex rehearsal on `60b714e` hit an invalid package result after
upgrade. The first `85442bf` attempt also stopped after its pre-upgrade sample
and did not retain a failure diagnostic. Both a shorter and a longer scratch
root then passed. Four additional clean replays of `85442bf`, two at each
length, also passed. The cause of the initial failures is unresolved. The
first prompt check on macOS and Ubuntu looked only for a full literal path,
then the model-input
diagnostic showed the host used a shortened locator with a root table.
Expand the provided root and check the resulting path against the exact
package before recording a model-visible selection. Each A/B/A replay passed
with that decoder. A changed locator was rejected at every step.

The exact run was `47396735672`, attempt 2. The ZIP digest remained
`d09d1761a4e737da57e373e597616ece21a043f1829e0a2f3f82c2cad360a269`, and
the preview release receipt digest remained
`2cad39874345d210de16a12c62a791be71286d4fd50b2adb7851f2ba2d441f5e`.
The separate push workflow for authored head `ed40694` passed five checks
on the first attempt. macOS Python 3.13 was cancelled before runner
allocation. The second attempt passed that job and the candidate build.
All seven successful jobs checked out
`ed40694e5b0a968a0b18cfabdd32c2482b3e917b`. The release job was skipped.
The 110 downloaded files matched the independent authored-head rebuild.
The ZIP digest matched the PR preview. The authored-head release receipt
digest is `8c456df397a953f9d1004dad6086cdb767a29e608a849c5fe5275b842f5988c4`.
[Authored-head workflow](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47396685372/attempts/2)
The independent review keeps native receipt matching and a scripted tool
response separate from ordinary authenticated agent behavior. Claude accepted this scoped
evaluation and the fresh single-task DSH confirmation.

### Review admission, path attribution and native prompt evidence

| Recent stage | Shortcut to avoid | Evidence to retain |
|---|---|---|
| Main admission | Equal merge tree is enough to reuse CI. | Verify the actual parents and exact merged revision. Approve the dependency scope of the first stacked head. |
| Claude package attribution | Resolved spelling is always the spelling recorded by the host. | Verify the explicitly selected package and its reported spelling. Preserve the competing-origin refusal. |
| Codex native prompt | A full path search proves whether a Skill was advertised. | Match the locator through its provided root table, confirm the App Server path and verify selected package bytes. Measure tool use separately. |

Keep the next step tied to the selected main admission and independently
verified final receipt. The two hosted rehearsals and the native consumer
checks prepare that decision. Formal beta, stable and working-profile cutover
require the approved channel and intended hosts. Use the fresh default
session to confirm the actual loaded path and Wiki use during that rollout.

If #60 is included, the two stepwise admission orders now have 14 merges
each. Both end at `03065ca` and include the current heads of 45 open PRs.
The first stacked PR #46 still contributes 32 of them. Check final main CI and
read back its receipt after the approved sequence.

### Check release artifact hygiene and delivery separately

**Specification.** Review three deliverables independently before the
first public rollout. Check current source and reachable history for
machine-specific paths. Inspect the hosted candidate and a build with
#56 applied, including the outer metadata and the inner installation
ZIP. Read GitHub's release documentation and compare an existing
project's public stable and prerelease endpoints. Define separately
what confirms a catalog update, tag, visible release and delivered
notice.

Read the Docs separates stable documentation from prerelease documentation.
GitHub gives downloadable Actions artifacts and release subscriptions their
own interfaces. Use PWS catalog and release receipts to identify the exact
package behind each public channel.
[Read the Docs versions](https://docs.readthedocs.com/platform/stable/versions.html) ·
[GitHub workflow artifacts](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) ·
[GitHub release notifications](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications#configuring-your-watch-settings-for-an-individual-repository)

**Source and package results.** A new public mirror exposed 64 branches
and 104 PR refs with 544 reachable commits. Main `2fbe0d1` and #60's
preview still carry three local log references in one archived report.
#56's head, its merge preview, and the #56+#60 tree `03065ca`
remove all three. One finding from the earlier hygiene audit is
unchanged, with no copy at the scanned ref tips. This audit
covers Git content exposed by the mirror.

The hosted preview `85442bf`, the hosted authored head `ed40694`, and
the composition `ecdb7c6` each had 110 candidate files and 32
inner ZIP members. The archive integrity check and UTF-8 decode passed.
The path and raw-record filename checks found only the conventional
Homebrew bin path in each copy of the shared Skill instructions. The
archived report is outside the package. Synthetic Windows, file URI,
percent-encoded temporary paths and a zipped transcript name verified
the detection path. The scan concerns these files and patterns. CI logs,
PR discussion, attachment contents and other runs have separate scope.

**Delivery check.** PWS still has no public beta or stable catalog ref,
tag, or GitHub release. The published Codex comparison had both
`rust-v0.176.0-alpha.9` and `rust-v0.174.0` in the releases list.
The latest release endpoint returned the stable version. The comparison
proves public prerelease visibility. Delivery requires a recipient-side
observation. Catalog publication alone supplies an install location.
[Codex releases](https://github.com/openai/codex/releases) ·
[GitHub release endpoints](https://docs.github.com/en/rest/releases/releases)

**Independent review.** Claude accepted the rehearsal scope. Keep the
source and artifact findings separate, and record the history decision
separately from the current-tree fix. Qualify the Windows model-session shell
by its actual Codex version and sandbox. For an approved
GitHub release, read the tag, release metadata and exact asset receipts
independently. Check an opted-in recipient's actual delivery before
claiming notice coverage for each release type. The first required
source and package check is the actual approved main push.
Claude review (private session, not linked)

### Verify Windows model-session reads with the native MXC sandbox

**Specification.** Reproduce the reported launch failure on a synthetic
file with PWS absent. Compare the host's documented MXC diagnostic and a
read-only model-session probe with the same managed constraints. Run the
verified catalog's native A → B → A lifecycle in two fresh profiles after
the tool starts. At each stage bind the model-visible locator to the installed
receipt, read the Skill, run the bundled helper and read the governing Wiki.
At B, alter a source input externally and test withheld authority, then
restore it and repeat. Check a synthetic write attempt under the same
read-only permissions.

VS Code documents the extension execution host and supported native runtime
as separate from extension discovery. PWS likewise records the active
shell implementation and a tool result alongside native package selection.
Use the Codex compatibility diagnostic to establish process startup on Windows.
[VS Code extension execution hosts](https://code.visualstudio.com/api/advanced-topics/remote-extensions) ·
[Codex Windows sandbox](https://learn.chatgpt.com/docs/windows/windows-sandbox#mxc-compatibility)

**Observed Windows path.** Under default sandbox selection, CLI `0.160.0`
and the bundled CLI `0.173.0-alpha.4.1` rejected the native PowerShell launch
for a one-line read with PWS absent. The ordinary terminal control passed.
The bundled CLI's one-command MXC compatibility test, including managed
configuration and a read-only profile, returned `MXC_OK`. Explicit MXC for
the temporary Codex process then passed the same model-session read.
The negative control received a filesystem access error. The proposed
file was absent. These results localize the observed default-path failure
to command startup. The exact reason for its policy decision is unresolved.

**Package and Wiki result.** Two fresh cycles on the bundled CLI used A
`f2e9187` and the hosted #60 preview B `85442bf`, version 0.2.40. Each
restored A from its retained catalog. The six A/B/A checkpoints returned
real tool results from the exact package in the model prompt. All included both Wiki
owners and the unregistered proposed file. During B the changed source
returned `stale_index` and a fingerprint mismatch, withheld the complete
owner summary, and stopped before the scripted Wiki read. B again returned
the expected context after restoring the source. The fixture and default
configuration and auth file digests matched their initial state.

**Stable Windows CLI.** The portable `0.174.0` release archive matched
its published asset SHA-256 before extraction into scratch storage.
The documented MXC probe with the workspace permission profile and
managed config passed on both the bundled and stable CLI. The full
stable A/B/A and source-drift replay used explicit MXC, read-only
permissions and approvals set to never. The authenticated state,
default configuration and fixture returned to their original digests.
The stable CLI also denied the scratch write control. Its default
sandbox read produced no fixture result.
[OpenAI Codex CLI 0.174.0](https://github.com/openai/codex/releases/tag/rust-v0.174.0)

This brings the exact B rehearsal to three Codex platforms for scripted
model-session Wiki use. The Windows result covers the tested bundled
and stable clients in read-only MXC. The provider was a deterministic
local fixture. A signed-in Windows work profile still needs a fresh
session through its actual configured launcher with the approved package.
Claude accepted the scoped rehearsal after the stable replay and both
documented compatibility probes. For the first Windows support statement
name the verified MXC path and the test versions. Run the host preflight
before a timed or scored task. If PowerShell cannot start, surface the
host failure at that step. The bundled CLI can only report a PWS error
after the host starts a process.
Claude review (private session, not linked)

### Compare authenticated Windows Wiki routing with and without the candidate Skill

**Specification.** Reuse the existing ChatGPT authentication with the
official portable Windows Codex CLI 0.174.0. Use ephemeral read-only MXC
sessions, ignore user configuration for this invocation and disable hooks
and connectors. Offer the exact hosted candidate as a repository-scoped
copy of the shared Skill, keeping its entire directory byte-identical to
the verified 0.2.40 ZIP. Keep fixture and default configuration and
authentication bytes unchanged.

Freeze one question about the article failure interface and a proposed
new file. Score both registered route owners, the unregistered file, the
returned error versus successful empty list and propagated exception,
and the actual sources opened. Identify Skill adoption using the recorded
local Skill read and packaged CLI call. Keep the directly opened fixture
paths, tool calls, elapsed time and aggregate input tokens separate.
Compare the clean fixture with neither Wiki Skill enabled against the
candidate-only fixture. Retain the first pair with the pre-existing
Wiki Skill as a separate observation. Test a changed bound source with
the candidate and inspect what the model does with `stale_index`.

Kubernetes separates ownership lookup and its applicable scopes from the
file content itself. PWS acceptance similarly checks the complete route
registration separately from the answer about implementation. Codex
documents repository Skill discovery and description-based implicit use.
[Kubernetes OWNERS](https://www.kubernetes.dev/docs/guide/owners/) ·
[Codex Skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

**Observed result.** The question never named the Skill. Both clean arms
returned both owners, named the absent file as unregistered and verified
the article behavior directly. Source `None` becomes service
`unavailable` and legacy `None`. An empty list is a success. Exceptions
propagate. Each identified the governing interface and architecture Wiki
pages and the focused test. The candidate read the installed `SKILL.md`
and ran its own `wiki.py context` before broad reads. The helper returned
both owners and the per-file unregistered state in a complete owner
summary, with the partial-context exit code.

| Windows authenticated fixture arm | Wiki Skill used | Successful named fixture reads | Shell calls | Wall time | Aggregate input tokens (cached) |
| --- | --- | ---: | ---: | ---: | ---: |
| First control, legacy Skill present | Legacy `multi-agent-wiki` | 11 | 8 | 82.53 s | 263,351 (227,328) |
| First candidate, legacy Skill also available | Exact PWS | 12 | 18 | 77.97 s | 272,993 (235,008) |
| Clean, both Wiki Skills disabled | None | 12 | 13 | 88.66 s | 188,309 (153,856) |
| Candidate only | Exact PWS | 10 | 12 | 94.43 s | 335,520 (307,584) |

Named fixture reads count successful direct content reads with
`Get-Content` or `rg -n "."` on particular files. Helper-internal I/O,
broad search and missing-file probes have separate scope. Token counts
are totals across model turns and include cached input. Each arm ran
once. These observations support correct use on this fixture, with
insufficient evidence for a speed, total file I/O, or token-saving claim.

**Drift and error recovery.** A separate PWS-only arm changed the bound
source bytes externally. The model activated the exact Skill and
received `stale_index` and a fingerprint mismatch with no complete
summary. It reported the stale generated index, then used the
authoritative route declarations and current Wiki, source and tests.
It returned both owners and explicitly withheld the old fingerprint
claim. No build or write was attempted. Fixture and saved settings and
auth digests agreed before and after each of the five sessions.

Both current PWS arms first quoted a `locate --at` file and selector
together as one argument. Native output reported the expected two
arguments. A replay of the two wrong forms failed on the shipped
helper, while `--at FILE SELECTOR` with separate arguments returned
both valid references. The current Skill example and help already show
separate arguments. Test whether a short warning beside that example
removes the observed retry before altering the CLI or claiming a
reduction in tool calls.

Claude accepted correct routing, actual implicit discovery and the
stale-source fallback for this fixture. This uses repository Skill
discovery with existing authentication. An approved public catalog
and the actual signed-in working profiles still require rollout
acceptance.
Claude review (private session, not linked)

### Review the three release evidence stages

| Stage | Error observed | Change to the acceptance procedure |
| --- | --- | --- |
| Public hygiene and delivery | A clean archive could coexist with machine-generated report paths in its source. | Check source, existing Git history and downloaded package independently. Record recipient delivery independently of release visibility. |
| Windows execution | A completed model turn and the presence of a command tool hid a rejected shell startup. | Verify a positive host-only read and a denied write before scoring the candidate. Record the active sandbox and CLI version. |
| Authenticated adoption | Disabling the package left the legacy Wiki Skill available. The candidate also retried two malformed locator batches. | Inspect actual Skill reads in both arms, exercise the no-Skill control and keep shell mistakes distinct from Wiki correctness. |

Keep the production handoff tied to the actual approved main push,
its source and candidate artifact hygiene, the selected catalog, and
fresh logged-in use from each verified working-profile location.

### Check first-use quoting for batched source locators

**Specification.** Reuse the batch implementation from #41, which is
already in #60's history. Test a change only to the shared Skill example.
Show that each `--at` gets two arguments and include a quoted selector
with spaces. Run the example against a synthetic checkout whose root
contains spaces. Rename only the documented heading and verify the old
locator becomes unresolved beside the valid source symbol. The new
heading should restore a valid batch.

Score fresh authenticated Windows sessions with the same neutral task
and a repository-only Skill offer. Preserve both owners, the proposed
file's unregistered status and the current source contract. Score the
first batch attempt only if the agent calls `locate`. Keep candidate
package provenance separate from the scratch copy with an edited Skill.

Google's command documentation guide separates argument descriptions
from executable examples. The PowerShell guide explains why spaces in
an argument require their own quoting. Keep a single runnable example
with placeholders and the exact argument boundaries.
[Google command-line documentation](https://developers.google.com/style/code-syntax) ·
[PowerShell quoting](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_quoting_rules)

**Observed result.** The exact PowerShell example resolved a Python symbol
and a text selector in a checkout whose root contains spaces. A heading
rename left the Python symbol valid and the old text selector unresolved.
The new heading restored both results. The CLI suite passed 43 tests with
one platform skip, the package suite passed all 15, and the native Wiki
check stayed ready across all 12 routes.

Two fresh authenticated Windows Codex CLI 0.174.0 sessions selected the
amended repository Skill, ran its context helper, and returned both
owners, the unregistered file, and the correct contract and checks. One
used `locate`, and all 12 locations resolved on the first attempt. The
other used direct source reads. First attempt passed in 1/1 observed
call, with coverage in 1/2 sessions. The comparison supports the
clarity of the example and one genuine successful use.

Claude accepted the narrow change as a separate draft. The sentence,
explicit root and separate quotes were tested together. Keep the host
and sample boundary when reporting the result. Claude review (private session, not linked)

[Draft #61](https://github.com/sairaisaika/projectWikiSkill/pull/61)
is based on #60 head `ed40694`. Its authored head is `d40baf5`; the
observed merge preview is `02aaf17` with tree `5cf3869`.
Only the shared Skill changes. The local preview and authored builds
have the same new ZIP digest
`4ee103b6b67fef7179a21730a6d115b6b759aab5b3ac49b104ff432c432b28c7`
and distinct source-bound receipts. The ZIP members changed are
`skills/project-wiki/SKILL.md` and its payload inventory
`PACKAGE-SOURCES.json`. With the new receipt as trust input,
`pws-sync --check` reported `same` for #61 and `different` for the
earlier #60 package at the same display version. #61 is a separate
candidate for adoption and preserves the existing #60 rehearsal pins.
A local composition with #56 produced tree `a0baeb8` in both merge
orders. Its tracked report has zero matching local log references.
The independently built composition preserves the #61 ZIP and has its
own receipt. Revalidate the actual main push if this variant is
selected for the first published channel.

**Hosted verification.** All six platform and Python checks plus the
candidate build passed independently on the exact PR preview and the
exact authored head. Every checkout log matched its event's source
commit. Each run provided 110 files byte-identical to the corresponding
local rebuild. Both release jobs were skipped. The preview and authored
receipts are distinct even though their ZIP bytes match.
The separate local Windows suite on the preview passed 669 tests with
10 skips, and all 19 fixture tests passed.
[Preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47409679220) ·
[Authored-head CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47409668478)

### Verify native market installation and same-version replacement

**Specification.** Use the exact hosted #61 package in a separate
Windows Codex home. Check project enablement before native installation,
then install from an explicitly added local market and check enabled
and disabled projects. In a disposable Git catalog exercise installation,
explicit upgrade and rollback. Offer two hosted receipts with version
0.2.40 and record package identity before and after explicit upgrade.
Test PWS's existing promotion planner against both exact beta and stable
receipts with the earlier candidate retained in a synthetic beta history.

npm assigns one durable identity per published name and version. GitHub
immutable releases protect a published tag and assets. PWS binds a
catalog release to its selected source and receipt, and checks this
binding before a channel write.
[npm version uniqueness](https://docs.npmjs.com/cli/commands/npm-publish/) ·
[GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

**Local discovery.** On Windows Codex CLI 0.174.0, the project enable
setting alone left the fresh profile without an active PWS. Explicit
market registration and native installation made the fresh App Server
select the receipt-matching cache. A second project with the entry
disabled selected no PWS while the installed cache remained. The
default settings and auth digests and the list of default cache
marketplace names matched before and after. Use this CLI sequence
when verifying an approved catalog on Windows.
[Codex project plugin enablement](https://developers.openai.com/plugins/build/plugins#enable-or-disable-a-plugin-for-a-repo)

**Git catalog and Wiki use.** Retained A `f2e9187` at 0.2.39 installed
through the disposable Git catalog. Explicit native upgrade selected
exact hosted #61 B `02aaf17` at 0.2.40. Restoring A's catalog and
refreshing selected the original receipt. At each checkpoint the
model-visible locator matched the verified package. A loopback
Responses fixture drove actual read-only MXC tool calls to read the
installed Skill, run its helper and open the governing Wiki. Changing
a bound project source without rebuilding produced `stale_index`;
restoring its bytes restored ownership. Saved default and fixture
digests matched at exit. Authentication was exercised separately in
the earlier repo-scoped Skill trials.

**Same-version control.** The same Windows CLI accepted an explicit
upgrade from #60 C `85442bf` to #61 B `02aaf17` at version 0.2.40.
The fresh App Server selected B at the same cache path, whose package
inventory bytes differed from C. A separate control offered B before
the explicit upgrade. At 0.5 and 10.5 seconds, the running and fresh
App Servers still selected C, and `pws-sync --check` using B's trusted
receipt reported `different`. After explicit upgrade, the fresh
session selected B at the same cache path. A was restored afterward.
These are explicit refresh results and a bounded observation.

**Promotion enforcement.** On a synthetic catalog history that retained
the exact #60 beta bytes, `plan-promotion` found the identical beta
unchanged and accepted its matching stable candidate as
`promotion_ready`. It refused both #61 candidates with the same version
and a different identity. No planner call wrote a ref. Select one
identity before the first public beta. Once its version is in retained
history, publish any different source or payload under a new version.

Claude confirmed the Windows native rehearsal and the release-planner
boundary. Cache-path equivalence is insufficient for proving installed
identity over time. A real rollout still needs a signed-in fresh
session using the approved native catalog and verifying the selected
package, current Wiki and meaningful tool use.
Claude review (private session, not linked)

### Validate the same native package on macOS and Ubuntu

**Specification.** Transfer one digest-verified fixture containing the
retained A and exact hosted #60 and #61 catalogs. Use the supported
native Codex entry in disposable homes on each machine. Verify A → B → A
before intentionally presenting the two different 0.2.40 candidates in
one catalog. Preserve a failed cache and compare its file digests
against all three packages before testing recovery. Independently
inventory the three default profiles in place.

Kubernetes documents that changing a mutable tag can leave mixed
workload identities and distinguishes the immutable content digest.
PWS distinguishes an installed version label and cache path from the
verified receipt and actual Skill inventory.
[Kubernetes on tags and digests](https://kubernetes.io/docs/concepts/containers/images/)

**Supported distinct-version rehearsal.** Retained A is `f2e9187`
(0.2.39). Exact #61 B is `02aaf17` (0.2.40), from ZIP `4ee103b6`.
macOS Codex CLI 0.154.0 and Ubuntu 0.164.0 passed native install,
explicit update and rollback in disposable profiles. The SHA-verified
official portable Ubuntu 0.174.0 also passed the same distinct-version
cycle. At every point the package receipt, model-visible locator and
packaged helper agreed. The loopback model drove the native shell to
read the governing Wiki and returned both owners. The helper refused
the bound source change. Configuration and fixture digests matched
after the ordinary cycle. Earlier Windows 0.174.0 evidence covered the
same A and B builds. Portable 0.174.0 was tested on Ubuntu and Windows.

**Deliberate version collision.** After the successful cycle, a scratch
market offered C (the #60 `85442bf` 0.2.40) and then B at the same
display version. macOS reused its cache location and completed the
additional rollback. The prior Windows same-version control also
reused the cache location and rolled back. Ubuntu 0.164.0 completed a
direct C → B control from a fresh profile. After the longer
A → B → A → C → B sequence, one fresh 0.164.0 profile kept C's
inventory receipt alongside B's Skill. The other reached B, then
failed the additional rollback to A. The latter cache held B's
receipt alongside nine files with A's exact bytes. Portable Ubuntu
0.174.0 repeated that additional rollback failure and nine-file
mixture. PWS reported `invalid_target` with `package_validation_failed`.
This records the symptom. The [fixture audit below](#verify-the-git-market-fixture-before-attributing-cache-corruption)
identifies the mixed tree in the two retained test inputs and supersedes
the inference about the Ubuntu cache.

**Recovery and working-profile readback.** One affected scratch home
recovered A with a native refresh. A native remove/add attempt in
the other 0.164.0 home still failed verification. Fresh scratch homes
using the retained local A catalog installed exact A on both Ubuntu
runtimes, verified with the full receipt and a fresh locator. The
failed homes were retained for diagnostics outside the working
profiles. The inspected default Claude user registrations on all three
machines are still 0.2.39. macOS and Ubuntu Codex have older standalone
Skill copies. The inspected Windows Codex enabled entry points to an
older native slot. None of those inspected Skill trees matches #60
or #61. Configuration and authentication fingerprints were preserved.

**Approval boundary.** #60 and #61 were both hosted as Actions
candidates. #60's artifact is still available and download or
installation by other testers is unverified. Public beta and stable
catalogs and Git tags are absent. Keep one source and receipt per
issued version and check the installed artifact after every upgrade
or rollback. If selecting a later candidate for users who already
installed other bytes under the same version, use a new version.
For a profile that reports an invalid target, retain the observed
receipt and files before attempting recovery. Compare the offered Git
tree, marketplace mirror and installed bytes. Verify the entire
retained package and a fresh Skill locator.

Claude accepted the scoped ordinary rehearsal and reviewed the
separate cache-failure and recovery evidence.
Claude review (private session, not linked)

### Review locator guidance, market identity and host recovery

| Stage | What the observed failure changed |
| --- | --- |
| Locator guidance | Measure only attempted locator calls for first-call correctness. Retain the valid/unresolved result for a moved heading. |
| Native market identity | Project enablement requires a discoverable installed package on the tested CLI. Record the exact receipt and actual cache loaded at each checkpoint. |
| Cross-host rollback | Track the normal distinct-version path separately from repeated same-version trials. A correct-looking version and cache path can hold mismatched bytes. Validate the full package in every restored profile. |

### Verify the Git market fixture before attributing cache corruption

**Acceptance.** Check the actual feed commit against the pinned catalog
before each native refresh. Repeat the ordinary and extended sequences
on the two Ubuntu runtimes. For preserved failures, compare the offered
commit, local marketplace mirror and selected cache by file digest.

Backstage keeps processing errors separate from the previously valid
entity. Preserve the equivalent distinction between a proposed
catalog tree, a valid retained package and the host's selected Skill.
[Backstage catalog processing](https://backstage.io/docs/features/software-catalog/life-of-an-entity/#errors)

**Observed cause.** Two preserved runs offered an A-labelled Git commit
with B's receipt and a mixed package. All 32 files on disk in the
fixture worktree matched A. Four differed from A in the committed
package, whose index matched the commit even though Git status was
clean. Both hosts mirrored and installed the exact 32 committed
files. A refresh and a native reinstall after moving the PWS cache
aside still failed against the same bad feed. The fixture used
timestamp-preserving copies and checked only worktree bytes. Git's
precise metadata comparison was not isolated.

**Corrected rehearsal.** The runner copies bytes without preserving
file times, stages from an empty disposable index and checks all 37
committed catalog blobs before each of the six market changes. Two
fresh runs each on Ubuntu 0.164.0 and portable 0.174.0 completed
`A → B → A → C → B → A`. Every run selected B's exact receipt in the
same cache location after C and verified the final A. The ordinary
cycle also drove the native shell via the loopback model and read the
governing Wiki with both owners. Copies of the two affected profiles
recovered exact A with native refresh against a corrected forward
commit, then loaded and read the Wiki. Both original profiles,
fixture contents, a sibling cache control and default config and
authentication fingerprints were preserved.

**Downstream decision.** Treat the two preserved failures as a
malformed-catalog test. They establish that PWS rejects the mixed
package. The other historical failures lack the same feed audit.
Require exact Git blob verification in future native market rehearsals.
Keep one source and package identity per issued release version under
the existing promotion rules. These corrected runs cover Ubuntu in
isolated configurations and leave signed-in formal channels to the
release acceptance. The first Windows and macOS runs used the earlier
fixture. Claude independently reviewed this distinction, and the
follow-up compared all 32 files in each preserved package byte for byte.
Claude review (private session, not linked)

### Verify committed catalog trees across the three hosts

**Acceptance.** Use the same A, B and C catalogs from the pinned
capsule and compare the actual Git tree IDs across hosts. Verify the
full receipt of the selected package after each native transition.
At the end of the extended trial, use a fresh session to read the
selected Skill, invoke its helper and read the Wiki.

Backstage TechDocs generates from a repository checkout and hashes
the generated output separately. This stage likewise records the
catalog tree, the selected package receipt and the Wiki use as
separate observations.
[TechDocs build and publication](https://backstage.io/docs/features/techdocs/configuring-ci-cd/)

| Host and Codex CLI | Verified full sequence | Actual read after final stress rollback |
| --- | --- | --- |
| Ubuntu 0.164.0 and portable 0.174.0 | Two trials per version | Receipt and locator verified at final A. The native shell read the Wiki at the ordinary cycle checkpoints. |
| macOS 0.154.0 and portable 0.174.0 | One same-witness full sequence per version | Fresh native Skill byte read, helper and Wiki read passed. |
| Windows portable 0.174.0 | Full sequence with committed-blob validation and process-local read-only MXC | Fresh native Skill byte read, helper and Wiki read passed. |

The offered trees were identical for each stage on the three hosts.
Each transition checked all 37 committed catalog files. B was exact
hosted preview `02aaf17`. The helper retained both declared Wiki
owners and refused a bound source change as stale. The runner
compared the fixture's full file-digest inventory after restoration.
The initial Windows trial verified the B receipt and helper but did
not establish the Skill-text read. Its exact failure mode remains
unknown. The full repeat confirmed a matching SHA-256 from a native
shell read of the selected Skill. A separate Windows B comparison
of text and digest at one and seven seconds passed all four arms,
including the earlier witness and timeout combination. Claude
accepted the scoped Windows result after seeing the four controls.
The checksum-verified portable macOS 0.174.0 trial followed that
review and matched the same catalog trees and receipts.

**Downstream decision.** Record the actual host and configuration at
release. Confirm the exact official channel package in a signed-in
fresh session, old-version migration, Wiki use and rollback before
marking a working profile current. The local loopback checks answer
tool-path questions. The brief passive sample establishes no
automatic-update cadence.
Claude review (private session, not linked)

### Rehearse a unique successor for both hosted 0.2.40 drafts

**Specification.** Start from the exact #61 preview and the current
main ancestor. Include the isolated #56 report cleanup and bump both
source manifests. Rebuild one source on two machines. With two
different retained 0.2.40 packages, prove each can upgrade to the
same successor and recover its own pinned former package. Exercise
empty and retained histories separately.

Go modules detect changed bytes under a published version and use a
new version for corrections. For PWS, hosted 0.2.40 draft artifacts
have different receipts. Outside installation of those bytes is
unknown. Selecting a unique successor avoids making version alone
ambiguous for preview users.
[Go publishing guidance](https://go.dev/doc/modules/publishing)

**Local candidate.** D is `1f46f2b8fc26fbe24b07e457b264d60d8161776e`,
version 0.2.41. It inherits #60 through #61 and additionally includes
#56. Bumping the manifests invalidated the project route fingerprint.
The Wiki generator changed only the JSON route index. The refreshed
tree rebuilt the same ZIP as the initial rehearsal `8684c1d`, with new
source-bound catalog and release receipts. The current archived report
falls from three local log references
to zero. None of the three checked candidate ZIPs or catalogs ships
that report. Relative to #61, the ZIP changes only in the three
generated manifests and `PACKAGE-SOURCES.json`. All 26 canonical
Skill files are byte-identical to #61. Windows and Ubuntu rebuilt the
same ZIP `39bff1f`, release receipt `0bbbd73` and both catalog receipts
from D's actual source tree.

**Channel decisions.** Three isolated histories represented both
refs empty, both on exact #61 B, or both on exact #60 C. All accepted
the D beta plan. The stable plan required D's explicitly approved beta
commit, and the written local test snapshots then read back as
`unchanged`. In each retained history, the other 0.2.40 build was
rejected. The initial 0.2.41 rehearsal was also rejected once D was
retained, even though both ZIPs are byte-identical. The channel gate
rejected backward movement. The planner wrote
no refs. The real empty history still permits selecting an eligible
first version, so review the candidate choice before any publication.

**Consumer evidence.** Both B → D → B and C → D → C passed on Ubuntu
Codex 0.174.0 and Windows Claude Code 2.1.280 in isolated profiles.
Every transition verified the catalog's 37 committed files and the
installed source-bound receipt. Codex's loopback turns read the Skill,
ran the packaged helper, and used the Wiki with both owners. The D
helper rejected a changed source and the fixture restored to its
original digest. Claude Code verified the native install record and
plugin details; the installed helper was invoked directly. These
Claude tests did not include a signed-in model turn.

**Regression.** The revised source on Ubuntu passed the full 679-test
run with one recorded skip, 19 fixture tests, 28 route evaluations,
and both Wiki checks. On Windows the earlier full run reported 104
errors and 9 skips. Sample failures involved temporary-repository
Git commands. The 61-test rerun on the earlier index included the
release, package and hygiene suites and two previously failing
workflow cases. It passed with one skip under isolated Git settings.
The revised root Wiki check passed separately on Windows. The later
[Windows environment and model verification](#verify-real-model-wiki-use-and-the-windows-git-test-environment)
records the full exact run and one original failure reproduced at the test level.

**Downstream decision.** Take D to integration review if its scope
is selected. Rebuild the package from the actual approved main
commit and bind that receipt before entering the real beta. A
different marketplace name or URL changes the installed plugin's
origin. Rehearse switching each preview profile to the new beta
market and check one enabled installation, the catalog commit and
source-bound receipt, fresh Wiki use
and no effect from removing the old preview. The within-catalog
sequence above does not cover that move. A local pinned rollback
leaves the public refs in place; channel recovery uses a forward
version. Claude independently reviewed these boundaries.
Claude review (private session, not linked)

### Review fixture provenance, cross-host reading and release identity

| Stage | Change to the next acceptance |
| --- | --- |
| Mixed-file diagnosis | Verify the committed catalog blobs before attributing a mixed package to the host. A clean working tree alone missed the input error. |
| Cross-host repetition | Retain the first missing Windows read witness. Check a fresh native read with exact byte and Wiki evidence, and report the runtime and profile scope. |
| Unique successor | Separate one user's origin change and pinned rollback from forward movement of governed channels. Bind the chosen release only after reconciling actual main and its CI. |

### Verify replacement across marketplace origins

**Acceptance.** Install the exact hosted #61 B and #60 C artifacts
from separate local Git catalog mirrors with the original
`pws-stable` catalog name. Register a different repository URL and
branch for `pws-beta` carrying exact `1f46f2b`. Verify the beta before
retiring the old registration. Make the old source unavailable,
refresh beta and check that a fresh session only sees the beta copy.

Backstage makes an entity reference fully qualified by kind,
namespace and name. The native plugin registration similarly needs
its qualified ID and the correct catalog URL and commit at handoff.
[Backstage entity references](https://backstage.io/docs/features/software-catalog/references/)

**Observed migration.** On Ubuntu Codex 0.174.0 and Windows Claude
Code 2.1.280, both old packages stayed active after beta registration
alone. Installing beta alongside enabled both qualified IDs. Codex
listed two Skills with the same name and different cache paths.
Claude Code's overlapping observation comes from its installed-plugin
registry. Both native hosts verified beta's full package, configured
catalog URL, Git checkout and channel receipt before removing the
preview plugin and its marketplace. All 37 catalog files matched
the pinned artifact. Refresh after moving the old test feed aside
kept exactly one installed and enabled PWS, from beta.

**Fresh usage.** A Codex loopback session drove native shell reads
of the beta Skill, its helper and the governing Wiki, with both
owners. On Windows a fresh Claude Code loopback session advertised
only beta. Its native Skill tool used the selected beta cache and
returned the expected body. Its Read tool returned the governing
Wiki content. A separate call to the installed helper returned both
owners. The original test files, the checked default settings and
credentials stayed unchanged. The loopback model chose the tool
actions in both hosts.

**Provenance counterexample.** Private `8684c1d` and `1f46f2b`
have the same 0.2.41 archive bytes. The installed-byte comparison
returned `same` for the older package against the new release
receipt. Its catalog failed verification against the independently
pinned beta receipt. Establish both the actual native catalog
source and the installed package before deciding which old
registration to retire.

**Same-name control.** The B preview also used `pws-stable`, the
name of the candidate's retained stable catalog. Both tested CLIs
returned exit 1 when asked to add its different URL under the
existing name. The original URL and 0.2.40 install stayed selected.
After verifying the replacement catalog, removing the old plugin
and marketplace, and then adding and installing under the same
name, both selected 1f46f2b. Codex reread the Wiki in a native
loopback session. Claude Code verified its native install and
passed a direct installed-helper read. In the first Ubuntu trial an
additional checked Claude profile fingerprint changed. The
instrumented repeat reproduced the migration with all sampled
fingerprints unchanged. The initial change remains unexplained.

**Downstream decision.** Treat a change of catalog ID as explicit
replacement. Use the native plugin commands and verify the new
catalog and package while the old install remains available. Wait
until the overlap is retired before using a new Wiki session. Record
whether each actual old entry was a Git catalog, local directory,
standalone Skill or another scope. Use its installed ID and retain
its original verified fallback. For a reused catalog name, verify
the new source before removing the old registration, then add and
install from the new source. The preview inputs here are exact
Actions artifacts in local mirrors. Formal network delivery, real
working profiles and signed-in model adoption still need their
separate acceptance.
Claude review (private session, not linked)

### Verify real-model Wiki use and the Windows Git test environment

**Specification.** Use the same neutral review question in fresh
authenticated Windows Codex sessions on the synthetic project.
One checkout has no Wiki Skill. The other exposes the exact 26
Skill files extracted from the 0.2.41 package. A third has a bound
source edit with the prior Wiki inventory. Score both owners, the
unregistered file, article behavior and inspected evidence. Track
mechanism separately by reading tool events. Preserve the fixture
and checked Codex settings and auth fingerprints.

OpenAI's Agent Skill eval guidance separates a direct invocation
probe from tasks that need to trigger by description. Here the
review question leaves Skill selection to the model and compares
the same question without the Skill available.
[Testing Agent Skills](https://developers.openai.com/blog/eval-skills)

**Windows environment control.** Two empty, inherited Git
configuration values were observed. Replaying an empty synthetic
Git pair with the original environment let Git initialize a
temporary repository. Clearing and rebuilding the environment
from Python then made the child Git command exit 128 with a
missing configuration value. Removing the injected pair restored
successful initialization. The retest sets Git configuration for
the test process and excludes inherited configuration pairs. This
matches the earlier reproduced failure pattern and does not require
editing machine Git settings.

**Authenticated Windows observation.** Each arm used Codex 0.174.0
with the same model, synthetic task and read-only settings. The package
was verified offline and the 26 exact Skill files were exposed through
repository-local discovery. The fixture and checked default settings
and auth fingerprints matched before and after all three turns.

| Arm | Semantic score | PWS context calls | Shell calls | Existing files named in direct reads | Seconds | Aggregate input tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No Skill | 4/4 | 0 | 12 | 12 | 98.99 | 198,794 |
| Candidate 0.2.41 | 4/4 | 1 | 8 | 12 | 83.77 | 271,349 |
| Prior index after source-comment edit | 4/4 | 1 | 8 | 13 | 97.36 | 295,348 |

The candidate volunteered the Skill read and context call, reported both
Wiki owners and flagged the proposal as unregistered. The stale helper
refused to route. The model then used authored Wiki, source and tests
and recovered both owners. All arms distinguished service unavailability,
successful empty data and propagated exceptions. Claude found adjacent
line citations in the no-Skill answer and confirmed the semantic score
for each arm. One observation per arm supports this adoption evidence;
cost and latency effects require repetitions. The stale case tested a
nonsemantic edit. The authenticated test used repository Skill discovery;
native marketplace installation was verified in the separate host runs.
Claude review (private session, not linked)

**Exact regression and test harness.** Candidate 1f46f2b passed Windows
Python 3.13.1 with 679 tests and 10 skips and macOS Python 3.13.14 with
679 tests and two skips. Each passed 19 fixture tests, 28 route cases
and the root and fixture Wiki checks. On Windows the repository and
fixture commands passed before the reporting wrapper failed to parse the
route result. The remaining route and root Wiki checks passed in a
separate run with the same scoped Git settings. The packaged sync check
and scoped context also passed under the ambient Windows Git environment.

In the strict peer-selection test, restoring the global environment
lost an inherited empty Git value. Its original form reproduced the
child Git error with a synthetic blank credential helper. The test-only
commit 3720c53 passes the selected fixture from a sibling file instead.
The original targeted test failed and the patched targeted test passed
with the same blank pair. The full Windows suite on 3720c53 passed 679
tests with 10 skips under the original ambient environment. 3720c53 is a
separate local test commit. Candidate receipts still bind 1f46f2b.

**macOS catalog cutover.** macOS rebuilt the same ZIP, release receipt,
and both catalog receipts as Windows. Both older catalog arms cut over to
the same 0.2.41 beta copy in isolated Codex profiles. After removal of
the preview source, a fresh loopback turn used the exact Skill and
helper and read the Wiki. The host records prove native installation and
tool use under the loopback setup. The authenticated Windows turns above
provide the independent model evidence.

### Rescan public Git history and open PRs for machine paths

The public mirror at main 2fbe0d1 contained 65 branch refs, 106 PR refs,
546 reachable commits and 1,871 unique file blobs. The scan covered
current tracked content and reachable history, including encoded path
variants. It also checked 58 PR descriptions and the comments returned by
the public issue and inline-comment endpoints. System interpreter paths,
rooted ignore patterns and synthetic path tests are expected matches.
The local checkout was clean, with no untracked files outside ignore rules.

The main report had three real occurrences across two local temporary log
paths. The same report remained in 47 of 48 open PR heads. No additional
real machine path was found in the open PR changes under the applied checks.
The #56 head 9824533 and GitHub merge preview e3e25d7 both remove these
references. All six pull-request job logs show actual checkout e3e25d7
and pass. The separate head push run passed its six jobs.
[Exact #56 pull-request CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47337957085)
[Report remediation PR](https://github.com/sairaisaika/projectWikiSkill/pull/56)

One earlier hygiene finding in an old evaluation report is cleaned in the
current tree, and #56 similarly cleans its current tree. Whether to rewrite
history is a separate decision. These findings describe Git references
and reviewed PR text. They do not assess external clones or Actions logs.

### Keep native peer-selection regression independent of the Windows process environment

**Specification.** On current main, the strict native capture and return fixture
must keep the reviewed runtime script and argv fixed. An unchanged selection
matches the peer and retains its changed file. A missing source comparison stops
before execution. Replacing the selected checkout under the same label fails
comparison. A Windows test subprocess with an inherited empty Git configuration
value must retain that distinction.

Git treats a missing counted configuration value as an error. The Windows C
runtime removes a variable when it is assigned an empty value. Keeping the mock
selection in a temporary sibling file models the input change without restoring
the whole environment.
[Git configuration](https://git-scm.com/docs/git-config#Documentation/git-config.txt-GITCONFIGCOUNT)
[Windows environment updates](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/putenv-wputenv)

**Evidence.** Current main 2fbe0d1 failed with child Git exit 128 on Windows
with Git 2.47.1 and Python 3.13.1. Adding only the new regression to main and
keeping the old test body ran red with that same child failure. The candidate
c1145a4 passed all 14 native-source tests, including the new guard and the
same-label replacement. The early patch 720882f passed the ambient Windows
suite with 550 tests and six skips. The exact hosted merge preview eff0438
has main and c1145a4 as parents, and its tree matches the tested head. A
source search found no more direct process-environment restores under the
Python test or shipped script directories. The targeted guard covers this
method and Git with counted configuration support. The exact preview passed
the complete test suite on all three development machines.

| Host | Python | Repository tests | Fixture tests | Route cases | Wiki |
| --- | --- | --- | ---: | ---: | --- |
| Windows | 3.13.1 | 550, six skipped, with two inherited empty Git values | 19 | 28 | root and fixture ready |
| macOS | 3.13.14 | 550, two skipped | 19 | 28 | root and fixture ready |
| Ubuntu | 3.14.4 | 550, two skipped | 19 | 28 | root and fixture ready |

The hosted pull-request matrix passed all six jobs across Windows, macOS and
Ubuntu on Python 3.10 and 3.13. All six logs show checkout of eff0438.
The first branch push attempt had one macOS job cancelled with zero executed
steps. A targeted rerun gave the same c1145a4 checkout in the job log and a
six-job successful push matrix, reusing the five earlier successes.
[Pull-request matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47429118312)
[Head push matrix](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47429083296)
[PR #62](https://github.com/sairaisaika/projectWikiSkill/pull/62)

**Independent review.** Claude requested that the exact new regression run
against the old implementation, and suggested keeping the label fixed while
changing its reported checkout. The unchanged new guard failed with the old
test body and passed on the candidate. The revised same-label case passed the
focused suite. A label-swap assertion would require a different source contract. The
native labels are opaque, and comparison binds selected checkout root and
revision from the returned values.
Claude review (private session, not linked)

**Release effect.** Composing exact #62 onto staged source 1f46f2b yielded
ddce90e and the same 0.2.41 ZIP. The newly generated bundle and both catalog
receipts verified. The old receipts were rejected against the corresponding
new outputs. This composition stayed local. Approved source, CI and new
source-bound receipts still need to agree before a channel write. Combining
#56 and #62 directly against current main in either order produced tree
b86e192 with exactly the expected report and test file changes. A future
merge still needs current parents and evidence for the resulting main.

### Check default host inventory against the isolated 0.2.41 candidate

Backstage records both catalog origin and the location managed by that origin.
For PWS the comparable distinction is between a registration, the cached
payload and the exact Skill a fresh session uses. Verify those independently
when a host has several copies or retains a stale registration.
[Backstage source-location annotations](https://backstage.io/docs/features/software-catalog/well-known-annotations/#backstageiomanaged-by-origin-location)

| Host | Read-only default profile evidence | Candidate status |
| --- | --- | --- |
| Windows | Codex has a PWS enable flag and 0.2.17 and 0.2.39 manifests. Claude has a readable 0.2.39 user install and separate local-scope entries, including the 0.2.40 test marketplace. | No exact 0.2.41 was found in the scanned default caches. Active session source not measured. |
| macOS | The Codex standalone slot has 23 of 26 files, with 12 byte matches. The Claude registry has a 0.2.39 user entry whose manifest is absent at its recorded path. | Default files differ from 0.2.41. Isolated catalog verification remains valid in its own profile. |
| Ubuntu | Both the Codex and Claude standalone slots have 23 of 26 files, with 12 byte matches each. The Claude registry has a 0.2.39 user entry whose manifest is absent at its recorded path. | Default files differ from 0.2.41. Isolated catalog verification remains valid in its own profile. |

A synthetic control verified that the existing check-only CLI distinguished a
missing package from an existing directory lacking its payload and from a
complete matching package. The resulting states were not_installed,
invalid_target and same, respectively. The check preserved the missing or empty
target. This was a read-only files-and-registry check. Daily profile changes are
separate from the verified trial and remain an authorization item. The first
approved production catalog and return path must be selected before the daily
update is rolled out.

### Review marketplace migration, voluntary adoption and Windows regression together

| Stage | Lesson carried into the next specification |
| --- | --- |
| Marketplace migration | Validate the exact origin and package before retiring a preview. Registration and enabled state can both look correct with the wrong active copy. |
| Voluntary adoption | Require actual Skill and helper events plus accurate use of the Wiki. Separate evidence about auth, native install, discovery, stale refusal and task answer. |
| Windows regression | Reapply the guard to the old implementation to prove it detects the defect. Keep source commits and package identity bound by fresh receipts. Compare daily host bytes separately from isolated installs. |

The remaining first-beta specification still holds. Freeze the actual approved
main and its verified hosted artifacts, then validate real Wiki use and rollback
from the actual channel in the approved clean host profiles. The Windows fixture
change can be considered independently. Any chosen order has to regenerate the
approval evidence from the resulting main.

### Distinguish refreshed navigation, repaired behavior and current rule review

**Specification.** Use the candidate built from ddce90e in disposable
copies of the offline article-service fixture. Opt only the existing
failure-not-empty rule into its current section review mechanism. The
existing owner, source and test declarations are the single reference.
Keep authored prose and tests unchanged as the code changes. Score the
navigation state, retained owners, actual source behavior and recorded
review separately.

Diátaxis recommends keeping software reference faithful to the actual
software. Treat indexed locations as navigation and still read source
and bound tests before accepting a claim about behavior.
[Diátaxis reference guidance](https://diataxis.fr/reference/)

| Fixture state | Structural check | Bound rule check | Contract tests | File-context result |
| --- | --- | --- | --- | --- |
| Reviewed baseline | Ready | Current | Pass | Both owners and reviewed rule |
| Source regression before rebuilding | Stale | Pending | One error | Stale refusal without owner conclusion |
| Source regression after rebuilding | Ready | Pending | One error | Both owners and review required |
| Source repaired and index rebuilt | Ready | Pending | Pass | Both owners and review required |
| Explicit review of the repaired commit | Ready | Current | Pass | Both owners and reviewed rule |

The deliberate regression maps an unavailable source to successful empty
data. The repair restores the original contract with different source
bytes. Updating the index does not renew the receipt. Passing the same
four contract tests leaves the review pending until a new actual
synthetic review is recorded. The same five states were reproduced
with the exact consumer-package ZIP on Windows, macOS and Ubuntu.
In a separate intentionally invalid synthetic review, recording a review
of broken code made the review gate green while the contract tests still
failed. The gate explicitly reported semantic validation as unverified.
The deterministic tests were run by the operator, outside the model turns.

**Authenticated read-only assessment.** Four fresh Windows Codex CLI sessions
used the exact 26 packaged Skill files through repository-local discovery.
The prompts named the review task and files without directing Skill selection.
All four read the Skill, called context, recovered both owner pages and cited the
actual implementation and tests. The checked auth, host configuration and fixture file hashes stayed
unchanged. The session had no access to the operator's test result.

| State in the turn | Decision actually returned |
| --- | --- |
| Broken source with current index | Reject. The code converts unavailable to successful empty data and the review is pending. |
| Repaired source with prior receipt | Contract agrees, but the changed source still needs review. |
| Repaired source with current receipt in the working tree | The receipt applies to the current evidence. Its unstaged state blocks a clean handoff. |
| Repaired source after committing the current receipt | The receipt remains valid even though the reviewed source commit is the parent. Actual test evidence is still needed for an acceptance decision. |

**Independent review and handoff.** Claude passed the four observed answers.
It distinguished static source evidence, the evidence binding and a completed
acceptance. Git showed that the commit persisted the new review baseline in
the authored routes manifest and the regenerated index. The bound source,
section and tests had identical bytes between the last two turns. A clean full
clone passed the rule check. A depth-one clone at the same SHA reported
review_history_unavailable. Fetching the missing parent history cleared
that result without changing HEAD or rewriting the receipt.
Claude review (private session, not linked)

For the first authorized real-user handoff, include the checked-out revision,
the reviewed source binding and the independent runtime or test result.
Use the existing review mechanism for the opted-in rule. Capture whether
the reviewer can recover missing history or distinguish an uncommitted
receipt. Formal-channel delivery still depends on the approved main and
actual channel receipts. The installed test here used the repository-local
Skill entry.

### Qualify authenticated Claude Code with the native 0.2.41 catalog

**Specification.** Install the exact local beta catalog for candidate ddce90e
with native Claude Code on Ubuntu. Pin the catalog, bundle, complete installed
cache and session origin separately. Use a neutral same-task comparison in
disposable checkouts with no plugin, the installed candidate and a source-only
change. No fixture or project code execution in the model sessions, no hook
trust and no use of the first formal channel.

An isolated Linux mount contains only system runtime paths and the synthetic
test inputs. It shares the already signed-in credential file read-only into
the temporary Claude configuration. The default settings and plugin registry
are outside the namespace. The model may read the fixture and market/cache
inputs. A restricted read of a non-sensitive sentinel in the temporary
configuration must fail before the native marketplace test. Keep raw session
events private and publish only sanitized source and behavior observations.

Claude Code documents marketplace inventory, installation scope and component
loading as separate steps. The OpenAI harness-aware plugin evaluation likewise
reports in-product tool behavior separately from direct testing. For this
phase, native install output is the prerequisite, and an actual Skill tool
result or packaged helper invocation must identify the loaded implementation.
[Claude plugin loading](https://code.claude.com/docs/en/plugins/loading)
[Harness-aware plugin evaluation](https://developers.openai.com/cookbook/examples/partners/harness_aware_plugin_evals/harness_aware_plugin_evals)

**Native identity and use.** Claude Code 2.1.332 on Ubuntu installed
project-wiki@pws-beta in disposable profiles. All 37 catalog files
matched the byte inventory from the staged build. Both the source
directory and the installed cache verified against the same release
receipt. In each candidate session the initialization listed only
the intended PWS origin. The Skill tool and its expansion identified
the verified directory catalog. This native directory configuration
serves the active Skill from the catalog directory even though the
installation populates a verified cache. The two protected-read
controls denied the synthetic sentinel. Default profile records,
credentials metadata, package and fixture data matched their baselines.

| Session | Observed result |
| --- | --- |
| Claude without PWS | No registered PWS invocation. Manual reads found both owners, the unregistered path and correct source behavior. Byte-level freshness was left unverified. |
| Native ready | Claude invoked the verified Skill without a cue. The helper command with a quoted script path was denied by the test's allowlist. Direct reads gave the correct answer. |
| Native changed source | The same native Skill and bundled helper returned stale_index. The CLI withheld the owner conclusion, and the model recovered both declared owners from the authored manifest. It correctly identified the None regression and cited source and Wiki. |
| Native ready and stale with the inner shell sandbox | Both invoked the verified Skill and read real Wiki/source files. Even a Python version probe failed to start in the nested sandbox. The changed-source review detected the contract discrepancy and left formal index freshness unverified. |
| Guided ready query with the inner shell sandbox | The Skill launched and the exact command was attempted. The child process failed at namespace startup. |

A direct command without PWS reproduced the inner namespace failure
before Python started. The operator independently ran the same
receipt-verified helper: current input returned both owners and the
unregistered file, and changed input returned stale_index. A nonzero
helper exit in these cases distinguishes partial coverage and a stale
index from tool-launch failure. The ready case under the stricter launcher
has no successful model-driven helper witness. These single-task
observations do not estimate time, token savings or frequency of use.

For the first authorized channel test, observe the package bytes, a fresh
session's selected origin, a harmless shell startup and an actual helper
result separately. Distinguish shell failure from read/search fallback
in the recorded host result. Keep authentication, rollout and rollback
tied to their own approved scopes. The native directory test has no public
beta or automatic-update evidence.

**Independent review.** Claude confirmed native installer provenance, active
Skill attribution and the stale helper result in the outer mount. It agreed
that the successful ready helper result belongs to the operator control and
that the namespace failure is a separate host limitation. Keep the harmless
shell check before labeling the first public-channel test as usable.
Claude independent review (private session, not linked)

### Verify the 0.2.41 release against original PR parents

**Specification.** Rehearse the expanded 0.2.41 scope on the current public
main. Match each reviewed head and the two parents of its hosted preview.
Match the previous candidate's complete tree and package. Rebuild provenance
for each simulated source and exercise its beta and stable decisions. Scan
the extra commits that would become reachable from main as well as the final
tree, ZIP and catalogs.

[GitHub's required-check documentation](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks#required-check-needs-to-succeed-against-the-latest-commit-sha)
ties checks to the current commit and identifies when the test merge is used.
Its [merge queue model](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue#about-merge-queues)
shows why already queued changes affect the next result. The rehearsal uses
that ordering property with the repository's existing ordinary merges.

**Source and content.** Starting at `2fbe0d1239c7c02d731f335eb56773dd686894fd`,
both paths admitted #46–#55 and #58–#61 in order, followed by #62. #56 was first
on one path and immediately before #62 on the other. Each path had 16
two-parent merges with the original head as second parent. Without #56 already
present, the 14 stack-step trees matched the hosted previews. With #56 already
present, only its sanitized report differed at those steps. The final patch
changes `plugin.json` and `.claude-plugin/marketplace.json` from 0.2.40 to 0.2.41
and refreshes the two matching fingerprints in `docs/wiki/route-index.json`.

| Isolated order | Source | Release receipt SHA-256 prefix |
|---|---|---|
| Stack first | `abc671b31c6bfc98fd5a3881c57c45a8e24df037` | `b8f6f26ff17da7d4` |
| #56 first | `184762fb2e93833d3ab6aa28d0aeaa75fcbcd3db` | `fd516f4f244778c3` |

Both full trees match the exercised `ddce90e` tree
`de4b5a4faceb23be4a90b9ee9b80ea0df57f25ae`. All generated ZIPs match
`39bff1fa74ff40ac556c359b81dfb267c0afd8811425efec21b8cfd890421bf0`.
Windows, macOS and Ubuntu each built and verified both sources. Per-source
release and catalog receipts matched across machines and differed between
sources. The same package bytes retain applicability of the earlier host
behavior observations under the environments recorded in those tests. Use
the actual approved artifact and fresh load evidence for daily profiles.

**Channel tests.** An empty isolated receiver accepted either initial beta
plan and rejected stable. After recording the first beta, its readback was
`unchanged`. The approved beta commit enabled `promotion_ready`, and the
stable readback was `unchanged`. The planner rejected both stale asserted
heads and a same-version beta with identical ZIP bytes from the other source.
The original harness incorrectly expected the version number in the rejection
message. The corrected replay checks the actual error and unchanged receiver
refs.

**Scope and hygiene.** The local graph newly made 47 open PR heads reachable
from main. The 31 inherited heads are #5, #6, #9, #15 and #19–#45. #14 was
already in the baseline. #18 and #57 were outside the closure. GitHub can
mark inherited PRs merged when the head becomes reachable. Approval must name
the entire chosen closure, the version/index change and the exact results to
recheck before each merge.
[GitHub indirect merges](https://docs.github.com/en/pull-requests/reference/pull-request-merges#indirect-merges)

Each candidate adds 149 commits to main's reachability. Of those, 132 were
already reachable through the public snapshot's 66 branch refs and 59 PR
head refs. The remaining 17 are the 16 simulated merges and version/index
commit. Each candidate adds 494 unique blobs to main's reachability. Four
were absent from the fetched public refs. The sole path match in those four
was the synthetic foreign-host fixture in `tests/test_workflow.py`. The scoped
scan found no credential-shaped matches for its checked patterns. #56 cleans
three temporary log references in the current report. The finding from the
earlier hygiene audit is unchanged.
The two ZIPs and both beta/stable catalog pairs had no confirmed machine
paths. The audit excluded private runtime state and GitHub comments and logs.

**Independent review and next SDD step.** Claude flagged scans of intermediate
objects and explicit approval of the version patch and inherited PR heads.
The delta scan above resolves the candidate-hygiene question within its
tested scope. GitHub's rules confirm the indirect-merge effect. The next
decision is the actual code scope and approval, followed by each freshly
generated preview. Use the actual main push CI and new receipts for the beta
decision. Stable still needs the published beta's approved commit and
native-host acceptance. After selecting the real channel, verify each daily
host's active source, version and Wiki use before closing the rollout.
Claude evidence review (private session, not linked)

### Keep narrow packet text usable on deeper Windows checkouts

The ancestry rehearsal reproduced a red Windows 3.13 workflow suite. With
its synthetic long interpreter path, the sum of bounded display pages was
6,413 bytes against 6,347 bytes of complete JSON. The earlier one-space
layout still carried enough indentation and repeated continuation commands
to cross the fixture's comparison threshold. Set the old release candidate
aside while retaining its ancestry, hygiene and channel-control evidence.

Local correction `abd32d3565dd6e92901f1469c40c8a9c092f3cf0` puts each
top-level projection field on a line with compact nested values. The actual
long-runner fixture reads its complete selected record in one 3,213-byte
part and still exports the same 6,347-byte machine JSON. The contract remains
a per-part limit of 4,000 bytes and 40 lines. The size comparison measures
this fixture. Its reader commands, native record and export shape retain
their existing tests. The generated Wiki changes 31 source fingerprints.

Claude flagged a long individual field and predecessor cursors. The actual
corrected Windows package read a long Unicode field through 11 parts,
reassembled the complete selected record and reached at most 3,960 bytes and
15 lines per part. It rejected a cursor issued by the predecessor package
and named the existing restart path. The cursor digest includes the
serialized text and view identity. Both prior layouts are in the regression.
Claude follow-up (private session, not linked)

All three machines reproduced the corrected source's ZIP
`692915933ba311a132780428c78e60c53be1a688f37bdc31224c86a82b0ab41f`
and its source-bound receipts. Only the packaged workflow and its file
fingerprint manifest differ from the old ZIP. Its ZIP and catalogs showed
no confirmed machine paths on the follow-up scan. The corrected beta plan
is ready against an empty local receiver and rejects a receiver with the
earlier 0.2.41 source. Both controls leave refs intact.

The review patch is staged as `645774c5d42253f3454199367e1c708a347e498a`
on the current #61 head, where the exact narrow packet test and the Wiki
check pass. Replaying that follow-up as an original second parent before
the version patch gives two exact corrected endpoints, `7e1ed01` and
`ef61c2e`. Both match the verified correction tree and ZIP. Each has its
own release receipt. The corrected three-suite selection collected 202
tests on each machine. Windows passed 199 with three existing skips.
macOS and Ubuntu each passed 201 with one existing skip.

Propagate the fix through
an explicitly reviewed diff, validate its real integration result, and
build the real artifact from that SHA. Start the subsequent native checks
with that package. It has different bytes from the earlier native trials.

### Review rule handoff, native loading and release ancestry together

| Recent stage | What would have produced a false acceptance | Evidence that answers it |
|---|---|---|
| Rule review handoff | Treating refreshed routing as confirmation that a changed rule was repaired | Four-state task result and review for the current source |
| Ubuntu native load | Treating an installed inventory row as evidence that a logged-in agent loaded and used the Skill | Selected catalog, live Skill and stale-index response, with the stricter Shell limit recorded separately |
| Release ancestry | Treating equal ZIP bytes as sufficient approval for a different source commit | Both original merge parents, the full indirectly admitted scope and receipts per source |

For each reuse decision, record the observed
source and entry point, tested behavior, and the ref or approval that must be
fresh. This lets an agent carry forward content evidence when the inputs
match and refresh source-bound claims after a change. The current roadmap
still requires the exact public merge result, published beta readback,
approved stable promotion and daily-host verification. The rehearse/build
proof now gives those steps an exact comparison target.

### Verify the corrected package in an authenticated native update cycle

**Specification.** Exercise native install, explicit update and pinned
rollback in one isolated profile with the corrected `ef61c2e` ZIP. Verify
the selected catalog, installed payload and a fresh logged-in session that
uses it. Read a task with two Wiki owners. Use an independent source-drift
control to check that restored bytes restore the current routing result.

Claude Code exposes declarations, fetched files and runtime loading as
distinct stages. The rehearsal checks the Git catalog, installed package
and the authenticated session independently. The test uses a local Git
feed while preserving its native marketplace operations. [Claude Code plugin
loading reference](https://code.claude.com/docs/en/plugins/loading#check-which-stage-a-plugin-reached)

| Checkpoint | Observed on Ubuntu Claude Code 2.1.336 |
|---|---|
| Native install | 0.2.40, source `02aaf17`, catalog commit `beb4eee` |
| Explicit marketplace refresh and plugin update | 0.2.41, source `ef61c2e0f281fc846cd99313c920b1f197fd36eb`, catalog commit `dad1020` |
| Restore the feed and explicitly update again | 0.2.40, original catalog commit, package bytes and release receipt |

Each checkpoint verified all 37 catalog files, the native checkout commit,
the installed package against the expected release receipt, and an operator
read returning both owners. The updated archive SHA-256 is
`692915933ba311a132780428c78e60c53be1a688f37bdc31224c86a82b0ab41f`.
The prerelease test profile had no package hooks. A protected synthetic
read was denied, the inherited sign-in was mounted read-only and the
checked default profile and fixture bytes matched at exit.

**Authenticated task.** The upgraded session advertised and selected one
PWS cache and invoked `project-wiki:project-wiki`. The Skill tool result
acknowledged launch. The following expansion event carried the entire
verified Skill body and the exact active cache directory. This separate
event supplies the body evidence that the launch result alone lacks. The
model ran the permitted read-only wrapper around the verified installed
helper, read both `docs/wiki/interfaces.md` and
`docs/wiki/project-views.md`, and reported the unavailable versus empty-list
contract correctly. This was a prompted test with one authenticated model
task on the upgraded package. The install and rollback reads were operator
checks.

After rollback the operator verified the retained 0.2.41 helper against
the exact catalog and exercised it on a disposable source copy. Changing
the bound behavior produced `stale_index` and withheld owner claims.
Restoring the authored source bytes restored the exact original routing
output. This exercises the corrected helper's drift check independently of
the successful live task.

**Claude cross-check and follow-up.** Claude asked for direct ZIP-to-cache
comparison, fresh model evidence after rollback, and live stale handling.
All 32 archive members matched byte for byte in the verified Git catalog
and in the cache selected by the upgraded session. A fresh logged-in
rollback session selected only the verified 0.2.40 cache while the 0.2.41
files were still on disk. It expanded the full older Skill, ran the helper
for both owners and read both Wiki files. A second 0.2.41 session on the
changed source received `stale_index` with no owner result. It withheld
a current owner claim and cited authored Wiki and changed source separately.
The stale session also listed synthetic fixture filenames, and a separate
shell diagnostic was denied. The test profile ended at the original package.
Claude confirmed the scoped pass and noted the live stale case exercised B.
An additional operator control then verified that the restored 0.2.40
helper also withholds stale owners and recovers when the source is restored.
Independent Claude review (private session, not linked)

**Next SDD decision.** This closes the prompted local Ubuntu Git-market
lifecycle and stale-read cases for these exact bytes. Determine the
authorized source closure before public merge. Re-verify the same archive
and the new release/catalog receipts against the actual merged SHA. Native
behavior on the real channel, automatic update behavior under its chosen
settings, Windows and macOS live use, and updates to the daily profiles
still need acceptance. Keep each real rollout reversible and independently
verify the package selected in a new session after rollback.

### Verify Windows native loading and authenticated access to the corrected cache

**Specification.** Test the corrected 0.2.41 archive in a disposable
Windows Codex profile. Establish the checked-out market, installed bytes,
App Server discovery, local tool actions and authenticated Wiki use. Check
the previous package at rollback and exercise input drift on the installed
0.2.41 helper. Keep the existing account and default configuration available
without moving credentials.

The native CLI can explicitly refresh a Git-backed market. App Server
exposes the Skill path and tool events separately. Use the path to anchor
package verification, and the tool results to establish whether a session
used it. [Codex marketplace operations](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)
· [Codex App Server](https://learn.chatgpt.com/docs/app-server)

| Windows 0.174.0 check | Observed result |
|---|---|
| Local Git marketplace lifecycle | `02aaf17` (0.2.40) → `ef61c2e` (0.2.41) → the original `02aaf17` receipt via explicit native refresh |
| Catalog and native cache | 37 market checkout files and the selected Git commit matched. All 32 archive files matched the native cache. The corrected ZIP SHA-256 is `692915933ba311a132780428c78e60c53be1a688f37bdc31224c86a82b0ab41f`. |
| Bounded refresh observation | At approximately 0.7 and 2.9 seconds after the feed switch, the running and fresh App Servers still selected 0.2.40. The explicit refresh selected 0.2.41. |
| Source change | The installed 0.2.41 helper returned both owners, rejected a changed bound file with `stale_index`, and returned the exact prior result when its bytes were restored. |

The read-only MXC session with a scripted loopback provider was
unauthenticated. It received the namespaced Skill at the verified cache path
in its prompts. Tool results covered a Skill excerpt, both owner IDs from
the installed helper, and the opening sections of both governing Wiki
files. The first attempt lacked a Skill-content witness. Subsequent attempts
corrected PowerShell cmdlet rendering and checked the exact heading from the
fixture. The final repeat had all four tool results.

A separate authenticated Codex session used the account already signed in,
ignored saved configuration and received the exact verified cache paths in
the task. It read the complete cached Skill, invoked the installed helper,
read `docs/wiki/interfaces.md` and `docs/wiki/project-views.md`, and answered
the unavailable-versus-empty contract correctly. Native plugin discovery was
disabled in this authenticated command. The isolated native profile had no
login of its own. This leaves the combined native-authenticated session
unverified in that earlier Windows run. [The later same-session trial covers it](#verify-windows-native-discovery-in-the-same-authenticated-session). The sampled account, configuration, cache namespace
list and synthetic project fingerprints remained unchanged. The isolated
native profile ended at the original package.

**Independent review and next SDD decision.** Claude confirmed the two
parts of the local test and the missing same-session proof. Preserve
intermediate reader failures in the evidence. The raw-output markers were
missing in the earlier loopback attempts and the first complete result
followed the cmdlet/heading corrections. For the joined case, use a
signed-in native test home and a neutral task without supplied cache paths.
Capture the selected release/cache and actual read-only tool events in that
same session. Actual channel install, upgrade and rollback, macOS live use,
and approved changes to daily profiles remain separate acceptance steps.
Claude Windows review (private session, not linked)

### Verify the corrected package in authenticated macOS Codex

**Specification.** Install the retained 0.2.40 source, explicitly update to
corrected 0.2.41 source `ef61c2e`, then restore the retained catalog. Match
catalog Git commits, archive contents, installed bytes and the selected
Skill. Use the native updated package and an existing login in the same
session, with a task that supplies no install path or Skill name. Verify
behavior on changed synthetic source.

The Codex marketplace refresh and App Server Skill lookup are separate
native operations. Match the returned path to the verified package, then
use actual tool results to establish Wiki use.
[Codex marketplace operations](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)
· [Codex App Server](https://learn.chatgpt.com/docs/app-server)

**Native cycle.** macOS Codex 0.154.0 installed `02aaf17` (0.2.40),
updated to `ef61c2e0f281fc846cd99313c920b1f197fd36eb` (0.2.41), and
rolled back to `02aaf17` in a disposable Git marketplace. Each selection
matched all 37 catalog files, the fetched Git commit, all 32 ZIP members
and the installed receipt. After refresh, the native clone adds an untracked
installer metadata file. The first comparator included it as candidate
content. The corrected check verifies its untracked status and compares
the official catalog manifest separately. No package workaround was needed.

**Authenticated selection and use.** The updated profile loaded the existing
login during App Server initialization. A short-lived symlink was removed
before the live turn and no auth data was copied. The enclosing Seatbelt
policy blocked fixture writes and protected synthetic reads while allowing
writes only to disposable runtime state. A separate preflight reproduced
that nested Seatbelt cannot start, so the session used App Server's external
sandbox mode under the workspace policy. The protected default
configuration, authentication and marketplace fingerprints matched after
the trial.

The task referenced an installed project-context resource in general terms.
It supplied no package location. The logged-in agent made an initial
unsuccessful Skill lookup, then read instructions from the single verified
native cache, ran its packaged context helper, preserved both owners, and
read `interfaces.md` and `project-views.md`. It correctly explained why
`None` is unavailable while an empty list is successful. An operator control
also showed `stale_index` refusing owner claims after a source-only change
and exact routing restored when the source bytes were restored.

**Rollback and live source drift.** In a fresh repeat of the same local
cycle, the logged-in rollback session selected the original 0.2.40 cache,
ran its helper and read both owner pages. For the changed-source arm, the
0.2.41 helper returned exit 1 with `stale_index` and withheld its owner
result. The agent explicitly withheld a current owner claim and cited the
two entries only as candidates from the stale index. It compared the changed
source with the existing contract. The first text score looked for the
literal `stale_index` in the final answer; review established the model
expressed the status in prose. The tool returned the exact status code.
The isolated profile again ended on the original receipt.

A read-only default inventory showed 23 files in Mac's standalone Codex
Skill, with 12 byte matches against the corrected candidate. No native
Codex cache had a PWS manifest in the inspected slots. The native Claude
cache had a 0.2.39 manifest. None of these findings establishes the origin
of an ordinary fresh daily session.

**Neutral repeat.** A fresh native 0.2.41 signed-in session used a task
that gave no PWS, Skill, context-resource or install-path cue. Its actual
tool trace showed reads from the pinned cache and a run of that cache's
context helper. The model got both owners, read both Wiki files and
answered the contract correctly. It was a single neutral trial. The
isolated market returned to the original 0.2.40 receipt.

The producer's strict catalog verifier still rejects native clone metadata,
as intended. The retained producer catalog passes. Native verification
uses its tracked Git commit, checksums of the 37 approved files, and the
package verifier on the selected cache.

Claude confirmed the local macOS acceptance after the neutral repeat and
the manually reviewed live stale case. One neutral trial records
observed discovery and leaves adoption frequency unmeasured.
Claude's independent macOS and three-host review (private session, not linked)

### Review three-host acceptance and the release milestones

| Host and client | Evidence carried forward for the corrected ZIP | Next verification |
|---|---|---|
| [Ubuntu Claude Code](#verify-the-corrected-package-in-an-authenticated-native-update-cycle) | A → B → A, prompted live package use, rollback use and stale-source refusal in the same native profiles | Repeat using the approved real channel and check the configured update mode |
| [Windows Codex](#verify-windows-native-loading-and-authenticated-access-to-the-corrected-cache) | A → B → A, loopback native discovery and tool use, plus a separately authenticated explicit-cache read of the same bytes | [Same-session native auth and neutral discovery now pass locally](#verify-windows-native-discovery-in-the-same-authenticated-session). Verify the authorized actual channel and ordinary signed-in setup. |
| [macOS Codex](#verify-the-corrected-package-in-authenticated-macos-codex) | A → B → A with authenticated native reads, one neutral discovery, actual stale refusal and verified rollback use | Repeat using the approved channel and verify the ordinary selected configuration |

Claude's three-stage review identified the substitutions that could
overstate coverage. Installed bytes do not establish runtime use. An
explicit cache read establishes what the model can read, while discovery
needs a session that selects the verified native package without the path
in its task. An operator stale result establishes the CLI behavior.
Keep the agent's response to stale results separately. Each milestone now
links the exact host, client, source, auth and sandbox context underlying
its row.

The release sequence is still valid. M1-C needs approval of the actual
merge scope, then real main CI and release receipts. M1-V needs the same
approved artifact from a public beta catalog under the chosen update mode.
The three rehearsals provide comparison inputs for that step. Stable and
the three daily installations follow only after the chosen version's
channel acceptance. The public release remains separate from this local
rehearsal. [Release approval handoff](release-approval-handoff.md#实际审批点)

### Verify Windows native discovery in the same authenticated session

**Specification.** On the pinned native 0.174.0 client, verify one
signed-in session that discovers and uses the corrected 0.2.41 cache with
a task that gives no Skill name, tool hint or cache path. Re-run the
actual source-change guard and check an authenticated session after
returning to retained 0.2.40. Keep the candidate and daily profile
identities separate.

**Authentication and tool boundary.** The App Server selected the pinned
native cache and reported ChatGPT authentication in the same process.
The temporary NTFS hard link existed only during initialization and
account readback with refresh disabled. A read handle excluded write
sharing. A separate synthetic test verified that neither name could
open the file for writing and that unlinking the temporary name preserved
the original identity. The test closed the guard and removed the link
before each thread started. No credentials were copied or included in
the evidence. MXC permitted a synthetic fixture read and rejected an
attempted write. [Win32 sharing modes](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew#parameters)
· [Codex App Server account readback](https://learn.chatgpt.com/docs/app-server#1-check-auth-state)

**Neutral task.** The actual GPT-5.6 Sol turn on `ef61c2e` read the Skill
from the verified native cache, ran that cache's helper and opened
`interfaces.md` and `project-views.md`. It used both owner IDs and answered
the unavailable-versus-empty distinction correctly. Direct comparison
matched all 32 ZIP members to the native cache. The archive SHA-256 is
`692915933ba311a132780428c78e60c53be1a688f37bdc31224c86a82b0ab41f`.
This is evidence from one neutral task under the verified test setup.

**Rollback and changed-source control.** A fresh authenticated neutral
turn after the native rollback selected retained `02aaf17` (0.2.40),
ran that cache's helper and again used both Wiki pages. On a copy with
the changed bound source, the real neutral 0.2.41 session received exit 1
and `stale_index` with no current owner summary. The model identified the
stale index and the contradiction between the authored intent and current
source. Its wording gave no explicit statement that it was withholding a
current owner claim, so that stronger response remains unverified here.
All three runs restored the isolated native catalog and left the sampled
default login, settings, cache namespaces and fixture unchanged.

**Next approval milestone.** All 47 pinned open PR head, base and draft
fields in the expanded rehearsal still match GitHub. #18 and #57 remain
outside that closure. #15 is inside it and has no separate merge approval.
Current main CI is green for baseline `2fbe0d1`. The actual selected main
result and its hosted CI and receipts still need to exist before promoting
a public candidate. The sampled daily Windows caches still show older
versions. Claude closed the Windows same-session local gap and retained the harness-guarded
account label, one run per case and the narrower stale-answer result. The
public milestone remains gated on explicit approval of the exact closure,
including #15 if the broader rehearsed option is used.
[Baseline CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/46361950117)
· Independent Windows review (private session, not linked)

### Rehearse distribution with the observer PR held

**Spec.** Preserve the full evaluated product scope and keep #15 available for
independent review. Verify whether the existing distribution code can be
admitted separately. Any selected public version binds the actual main commit,
archive and channel receipts. Compare tracked tip content, shipped content
and reachable history independently. Record exact native results for each
artifact. GitHub documents indirect merges through commit ancestry. SLSA
provides a useful pattern for tracing build output to the source revision.
[GitHub indirect merges](https://docs.github.com/en/pull-requests/reference/pull-request-merges#indirect-merges)
· [SLSA build provenance](https://slsa.dev/spec/v1.2/provenance)

**Implementation and counterexamples.** At main `2fbe0d1`, #15 entered the
first-parent sequence of #46 through merge `9899749`, whose second parent is
the #45 head `9bd9d8d`. Renaming a base would leave that ancestry in place.
The independent rehearsal starts from #30 and uses original merge parents
for #56 and #62. It ports the newer distribution scripts and their tests,
retains the existing read-only Wiki entries and refreshes version metadata.
Its exact open-PR closure is #5, #19, #20, #23, #25, #26, #27, #28, #30, #56
and #62. Both the code and ancestry of #9 and #15 are absent. The previous
`query` and `prepare` remain available. The `context` command, observer and its
multi-owner presentation remain in the full candidate.

**Exact results.** The scoped rehearsal `5ac39fb` produced tree `f653de3`
and 0.2.41 ZIP
`024efc8083caea6da3aa9e7b13f5219b07ee7fa7c695d0157851387780ce253e`.
Windows, macOS and Ubuntu independently rebuilt the ZIP and both catalog
receipts. Each ran 585 tests. Windows skipped six tests that need symlink
creation and one POSIX permission test. The other two platforms each skipped
two Windows-only tests. The fixture suite passed 19 tests per host. The
Windows fixture evaluation found the right route in 24/24 registered tasks
and rejected 4/4 unregistered tasks. In a disposable Wiki, changing bound
source made the index stale and restoring its bytes restored readiness.
Ubuntu Claude Code and macOS Codex installed 0.2.39, upgraded to this
0.2.41, used the packaged query in an authenticated task to find the
correct Wiki, and rolled back to the original receipt. On the first macOS
attempt the login shell selected a system Python shim that could not
write its cache in the read-only test setup. The model answered correctly
after reading the Wiki by another path. Reordering the interpreter path
in the disposable login shell gave a successful packaged query on the
same ZIP and task. Windows Codex 0.160.0 passed native install, upgrade,
operator query and rollback with byte-for-byte archive verification.
The next stage completes the Windows model turn and the Claude native
market checks. [Scoped host matrix](#qualify-the-scoped-native-host-matrix)
Native evidence for the full candidate `ef61c2e` applies to its own ZIP.

The order #56 → #30 → #62 produced the same tree and ZIP and different
source-bound receipts. Keep the actual merge order with the final source
receipt. The local receiver rejected registration of the other 0.2.41
identity after one had been registered. Published version identity is
unique across the channel history. Release engineering selects one exact
source and archive before publication. Any later different content uses
a new version.

**Hygiene verification.** A read-only scan covered 66 public branches,
59 advertised PR heads and 502 reachable commits. The three references
to local test logs on main are removed by #56. One historical finding is
unchanged. The known references matched
positive controls and were absent from both candidate tip trees, the
31-member scoped ZIP and both 36-file catalog trees. Reports retain counts
and dispositions. Historical cleanup, if warranted, has separate scope
and needs coordination of forks, clones and PRs.
[PR #56](https://github.com/sairaisaika/projectWikiSkill/pull/56)
· [GitHub history removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

**Cross-review and next gate.** Claude confirmed that the scoped option
is independent in code and ancestry. In its second review Claude
accepted the identical Windows rebuild, the explanation for the seven
skips and the macOS authenticated replay. It retained the login-shell
compatibility finding and the coverage gaps for the Windows model turn
and native Claude Code on Windows and macOS. The remaining decisions
are the exact main admission scope and historical path disposition.
Validate the exact hosted preview after selecting the scope, then
establish CI and receipts at the actual main SHA. The cadence and scope of
the broader Wiki plan still apply to the held feature work. The release
gate stays off and local receiver tests leave public refs untouched.
Claude cross-review (private session, not linked)

### Qualify the scoped native host matrix

**Spec.** Keep lifecycle, loaded package identity, operator query and
authenticated model use separate for each host. Verify the established
0.2.39 → 0.2.41 → 0.2.39 transition with candidate `5ac39fb` and ZIP
`024efc8`. The applicable Wiki must stay readable after installation
and flag edits to bound source until refreshed or restored. Preserve
default install and sign-in state, with hooks disabled in the tests.
Claude's marketplace guide tests the local catalog before hosting it.
[Claude Code marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace)

**Verify.** The native Claude Code Windows 2.1.280 and macOS 2.1.276
tests installed, updated and rolled back through a disposable Git
marketplace. Each verified 36 catalog files and 31 installed ZIP
members, traced the active install to its pinned receipt, and ran its
packaged query to `public-api`. Both rejected readiness after the fixture
source was edited and recovered after byte restoration. No model session was available in the CLIs,
so these two runs establish operator use of the
installed package. The Ubuntu Claude Code run of the same ZIP includes
an authenticated model turn.

Windows Codex CLI 0.174.0 selected the exact package and reported
ChatGPT authentication in the same isolated MXC read-only process.
The protected credential alias was removed before the model turn.
The prompt gave neither a package name nor a tool hint. The model
opened the installed Skill, ran its actual packaged query, read
`interfaces.md` and explained the `None` versus successful empty list
contract. One completed turn took 43.29 seconds and used six command
calls. The package rolled back to the verified 0.2.39 cache. The
fixture, credential link count, sampled default configuration and
default cache namespaces matched their initial state.

**Counterexample.** On Windows, the first Claude marketplace fixture
kept old blobs in the Git index during same-size replacements. The
per-blob comparison stopped the rehearsal before installation. Clearing
the index of the disposable catalog and adding the complete expected
tree fixed the repeat. The native install then verified the received
bytes and receipts. This finding concerns the test catalog producer.

| Scoped 0.2.41 | Native install, update and rollback | Authenticated model used its packaged query and governing Wiki |
| --- | --- | --- |
| Windows Codex | Passed | Passed |
| Windows Claude Code CLI | Passed | Unverified, no CLI model session |
| macOS Codex | Passed | Passed with the test login shell's Python path corrected |
| macOS Claude Code CLI | Passed | Unverified, no CLI model session |
| Ubuntu Claude Code CLI | Passed | Passed |
| Ubuntu Codex | Unverified for this ZIP | Unverified for this ZIP |

Each row records that package and host combination. Other combinations
require their own evidence before being advertised. The latest Ubuntu
SSH preflight timed out during the additional Codex check. The earlier
Ubuntu Claude receipt remains evidence for the completed run.

#### Review the latest three stages across the release path

1. The Windows same-session run for the full candidate established native
   attribution. Keep the account check, discovered cache and task in the
   same process. Continue using a synthetic read/write boundary control.
2. The scoped release rehearsal showed that source ancestry, source
   identity and archive identity can diverge independently. Record the
   approved merge order and the actual CI commit together with the ZIP
   and catalog receipts. Preserve the separate history disposition.
3. The scoped native matrix exposed failing shell handoffs and stale
   fixture blobs. Verify the interpreter seen by the real login shell.
   Check the complete committed catalog tree before publishing it to a
   test market. Use the status of model authentication to qualify the
   individual platform claims.

The next SDD gate still follows the plan. Select the exact admission
scope, verify the hosted preview, and rebuild from the actual accepted
main commit. The operator page can label installed and tested versions
explicitly alongside the selected channel. Read the Docs gives each
documentation version its own visible identity. Apply the same pattern
to PWS instructions and support evidence, with beta and stable labels
derived from verified public channel receipts. Claude's follow-up
review confirmed the local 0.2.39 upgrade baseline and both 0.2.41
rehearsals remain unpublished. The public refs, tags and release list
are empty. Promotion still requires an accepted public beta and the
same archive in stable.
[Read the Docs versioning](https://docs.readthedocs.com/platform/stable/versions.html)
· Claude horizontal review (private session, not linked)

### Keep known ineligible rows outside the observer funnel

**Spec.** A witnessed call belongs in the eligible funnel when its
eligibility is established. When eligibility is unknown, retain a
counted observed call and withhold the ratio. A documented ineligible
control stays outside the downstream scope. The record remains available
for audit. Preserve separate imported scopes, the displayed partial
coverage, and measured zero. dbt uses explicit freshness states for
data availability. PWS likewise derives readiness from current bound
sources and leaves unmeasured results visible.
[dbt freshness](https://docs.getdbt.com/reference/resource-configs/freshness)

**Original revision and counterexample.** #15 `9a45c03` on #9
`63e8cb1` produces tree `7b6e603` against main `2fbe0d1`. The exact
GitHub PR preview `7ab1f9e` has that tree and six green jobs. One
synthetic group had an eligible task with no call, a known ineligible
control with recorded call, page and evidence, and a witnessed call
whose eligibility was unknown. The old code included the control when
any eligibility was unknown. It reported two calls and admitted the
control's page and evidence outcomes.
[Original preview CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47082245173)
· [GitHub Actions pull request merge ref](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)

**Implementation and acceptance.** The isolated branch commit
`6bd766d` keeps unknown rows and excludes known ineligible rows
before computing downstream counts. A focused regression failed on
the old calculation and passed on the change. The actual CLI reports
one witnessed call with unknown denominator, and the page and
evidence values remain unmeasured. Additional controls verified
per-host scope, explicit rejection of non-boolean eligibility values,
count-only behavior for all-unknown eligibility and absence of a
false zero for an empty eligible scope. The same two report inputs
rendered both scopes in either order, with the same home section,
observed zero and coverage `1/5` beside the partial result.

Editing the registered observer source triggered `stale_index`
with no current owner claim. Rebuilding the index restored the owner
and next read. The terminal, observation, trial and section-review
suites passed 66 tests. They cover ambiguous tasks, unregistered
files and a first screen that includes both declared owners.
The deterministic fixture still routed 24/24 registered tasks and
rejected 4/4 unknown tasks.

**Independent review and next gate.** Claude confirmed the one-line
filter and its separation from the earlier multiple-scope fix. Its
recommended denominator, validation and host controls were exercised.
The local merge tree against the same main is `301d16d`. The hosted
green checks apply to the original PR preview. Keep #15 held for
review and obtain exact hosted CI for any approved update. The
source-change and coverage evidence does not establish demand for a
service or add new runtime collection. Ubuntu Codex native acceptance
could not resume while the host SSH preflight timed out.
Claude cross-review (private session, not linked)

### Verify native refresh and actual use of the scoped package

**Spec.** Separate a changed feed, the discovered installed version and
the bytes used in a logged-in thread. Use the retained local 0.2.39
catalog and unpublished scoped 0.2.41 candidate `5ac39fb` with ZIP
`024efc8`. Preserve the rollback and verify the installed helper before
and after the explicit refresh. Keep the native update behavior and the
read-only standalone check independently measurable. Codex documents
`plugin marketplace upgrade` as the explicit Git marketplace refresh.
Claude Code documents an opt-in marketplace update path and a separate
step for loading changes into a session.
[Codex marketplace commands](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)
· [Claude Code loading and updates](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

**Observed.** A logged-in Windows Codex 0.174.0 App Server in an
isolated MXC read-only profile started on 0.2.39. After the disposable
Git feed advertised 0.2.41 the existing thread sent a neutral first
message and used no tools. Both the existing process and separately
started discovery processes still resolved the receipt-verified 0.2.39
at 2.48, 15.49, 40.49, 75.47 and 120.49 seconds from message
submission. The observation covers this build, profile, feed and
window. The harness disabled the host's own software update check.

Applying the native marketplace upgrade was followed by a verified
0.2.41 discovery in both processes. The existing authenticated thread
then ran the exact 0.2.41 packaged query, read `interfaces.md` and
correctly explained `None` versus an empty successful list. A new
authenticated thread did the same. The corresponding turns took 43.06
and 33.12 seconds. The first thread had used no Skill before the
refresh. Retain a fresh-session check when the previous turn has
already consumed older instructions. The selected 0.2.39 receipt,
fixture bytes and sampled default profile state matched their initial
values after rollback.

A second control first used the installed 0.2.39 Skill and query in an
authenticated thread. After the same explicit upgrade, a follow-up
asked the same thread to read the currently installed Skill again
without giving a path or version. The tool trace showed 0.2.41 for
both the Skill read and packaged query. The governing page and the
answer were correct, and the old receipt was restored on rollback.
Claude independently reviewed the guided re-read and its coverage.
A new session remains the documented verification route after updating.

**Standalone control.** With the retained Skill selected,
`pws-sync --check` against 0.2.41 reported a difference and kept all
installed bytes. Explicit selection of the staged package verified
0.2.41 and found the same governing Wiki route. Explicit rollback
restored the original verified bytes and route. This covers the
installed standalone Skill/CLI path.

**Next gate.** The sustained Claude Code auto-update evidence still
belongs to the earlier candidate. The Ubuntu connection timed out
directly and from macOS during this rehearsal. The Windows and macOS
Claude CLI evidence establishes the explicit scoped cycle. Its test
harness disabled nonessential traffic. Claude's loading guide describes
that setting as suppressing the automatic update pass. The
public-channel experience will be verified after authorizing the exact
preview and publishing an approved beta. The current main and
`5ac39fb` produce the expected tree `f653de3` locally. Hosted CI must
cover that exact result before main admission. The current public refs
and release list remain unchanged.
Independent Claude review (private session, not linked)

### Preserve the current Wiki across a macOS package rollback

**Spec.** Run the same scoped archive through native macOS Codex and
observe the advertised ref, the registered market, a running process
and a fresh discovery process. Then relocate a declared fixture
function and its governing Wiki anchor. The installed CLI must flag
the stale index. After rebuilding it, the current package and the
retained old package must return the same current owner, new anchor
and relocated source line. Keep the operator's Wiki edits across the
package rollback. Docusaurus preserves versioned documentation while
the current content keeps evolving. For PWS, the archive and the live
project Wiki have independent lifecycles.
[Docusaurus versioning](https://docusaurus.io/docs/versioning)

**Observed.** macOS Codex 0.154.0 used the retained 0.2.39 package
and a tool-free authenticated first turn. The registered market,
running-process discovery and fresh-process discovery remained at
0.2.39 in five observations through 120.15 seconds after the scratch
feed offered 0.2.41. The explicit native update selected the new
receipt in both processes. The previous Windows run used Codex
0.174.0. The two bounded witnesses establish the observed client
behavior under their individual profiles.
[Codex marketplace refresh](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)

After the synthetic source and anchor edits, the 0.2.41 `check`
reported a stale index and withheld readiness. Rebuilding it
returned the same `public-api` owner with the new anchor and changed
the located implementation from line 4 to line 6. A fresh
authenticated task used the exact packaged Skill and query, read
the newly anchored page, and explained the unavailable versus
successful-empty contract. The guided task provided no Skill path
or version. Native rollback returned the exact 0.2.39 receipt with
its own 31 ZIP members and 36 catalog files verified. The restored
CLI still passed `check` and located the same new anchor and line
without another rebuild. All changed fixture bytes remained as
they were after the rebuild. The daily profile, original fixture
and public refs stayed untouched.

**Format control.** The retained and scoped CLIs both use schema 2
for this project. Marking only the copied index as an unknown schema
made both `check` runs report a stale index and preserve its bytes.
The live `query` still resolved the owner from the supported schema-2
manifest. Marking the manifest as unknown too caused both `check` and
`query` to fail without writing either file. Compatibility for a real
future format change needs its own acceptance.

#### Review eligibility, refresh and rollback across the latest three stages

| Stage | Error or assumption tested | Keep in the next acceptance |
| --- | --- | --- |
| [Observer scope](#keep-known-ineligible-rows-outside-the-observer-funnel) | One unknown eligibility value allowed a known ineligible control to enter downstream counts. | Preserve raw scope evidence with explicit exclusion and coverage. Tie hosted checks to the exact fix when approved. |
| [Windows refresh](#verify-native-refresh-and-actual-use-of-the-scoped-package) | A published feed, installed package and runtime execution can diverge. | Read all three states, document the bounded passive check and verify a fresh turn after explicit refresh. |
| macOS rollback | A package rollback can be mistaken for a rollback of project knowledge. | Preserve independent package and Wiki state. Check index compatibility and verify the current link and source after rollback. |

M1-C still depends on approval of the specific public review scope
and a hosted preview of that scope. M1-B through M1-S require an
approved release identity and real channel readback. M1-H requires
separately authorized work-profile adoption. #9, #15 and #21 remain
separate drafts. Retain the offline review path and existing
service-demand checkpoint. The pass here covers the scoped native
Codex behavior and live Wiki recovery. Claude Code's automatic path
for the exact scoped package and Ubuntu Codex acceptance remain
unverified. The current Ubuntu preflight timed out.
Claude horizontal review (private session, not linked)

### Verify the scoped standalone package in DSH

**Spec.** Use the same scoped 0.2.41 source `5ac39fb` and ZIP
`024efc8` as the native plugin tests. Install the standalone Skill
and CLI through project-local DSH discovery. Identify the selected
Skill body and actual helper invocation independently of the
candidate directory's receipt. Keep the project Wiki and the
previous verified package available across the swap. DSH documents
the higher priority of project `.dsh/skills` over `.agents/skills`.
The Agent Skills format keeps the packaged instructions and related
resources together.
[DSH discovery priority](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills#local-discovery-priority)
· [Agent Skills format](https://agentskills.io/specification#directory-structure)

**Observed.** On Windows DSH prerelease 0.2.2-rc.1, the retained 0.2.39 and
the scoped candidate each verified all 25 standalone files. Both
packages have a receipt and a packaged live `query`. With 0.2.41
verified under `.agents/skills` and the higher-priority old copy present
under `.dsh/skills`, the native session loaded the old Skill and
ran its helper. It still answered correctly. Moving the old copy
outside discovery let a new session select the verified candidate.

We then changed the synthetic tag-rule anchor. The candidate's
`check` detected an outdated index and kept the project bytes. A
deliberate rebuild restored readiness. DSH with 0.2.41 opened the new
anchor and resolved the rule. After explicit rollback, the retained
0.2.39 also used its own exact packaged query and opened the new
anchor. The rebuilt Wiki bytes were unchanged by the package rollback.

| Guided fresh session | Native Skill selected | Wiki anchor read | Correct rule |
| --- | --- | --- | --- |
| Both candidate and higher-priority retained copy present | 0.2.39 in project `.dsh/skills` | `#tag-rules` | Yes |
| Candidate after moving the retained copy out of discovery | 0.2.41 in project `.agents/skills` | `#tag-resolution` | Yes |
| Explicit rollback with the rebuilt Wiki retained | 0.2.39 in project `.agents/skills` | `#tag-resolution` | Yes |

For all three tasks, the native session log tied the Skill tool call
ID to the complete instruction body and resource base, and tied a
separate successful query to that installed path. The CLI event
stream truncated some tool output. The isolated persisted events
provided the attribution. Read-only permissions, guarded credentials
and sampled daily configuration were preserved.

**Policy and next gate.** Document the DSH entry as a verified
standalone Skill/CLI with explicit upgrade and rollback. Users
comparing versions should check the path actually used by the
session as well as the selected archive's receipt. Spontaneous use,
DSH-managed automatic updates, native hook behavior and default
profile rollout remain outside this trial. This evidence applies
only to the scoped package. The exact hosted preview and first public
channel remain separate authorizations.

Claude's review requested a selected-copy check. For acceptance, retain
the selected origin from the existing Claude scoped transcript,
Codex native discovery and actual tool command, or DSH Skill tool
event. Verify that path with the existing read-only receipt check. If
the host supplies no scoped evidence, leave actual use unverified.
Keep discovery diagnostics tied to the host's own precedence.
Claude cross-review (private session, not linked)

### Apply the observer fix to the expanded release rehearsal

**Spec.** Keep the reviewed mixed-eligibility invariant in the full
rehearsal that includes #15. Reapply the reviewed source and test
change to the newer observer implementation. Regenerate its local
Wiki evidence and verify the real ZIP's observer behavior. Scope CI
and host evidence to the actual source and receipt. GitHub's commit
comparison provides the equivalent check for current review scope.
[GitHub commit comparison](https://docs.github.com/en/pull-requests/how-tos/commit-changes/comparing-commits)

**Counterexample and fix.** Expanded rehearsal `ef61c2e` retained
the old funnel branch even after the later baseline comparison and
offline capture changes. The revised test failed on that exact
source. The previous fix and regression applied without displacing
the added cases. The observer edit made the governing index stale.
Rebuilding refreshed the registered observer and its evidence.
The continuation `6f67e6b` projects tree
`f053cfddddbd13450971ef177bddf80766a4be0f` on main `2fbe0d1`.

**Archive verification.** Windows and a fresh macOS checkout built
the identical ZIP
`89f0376a4ced43a8a7296b12a162a2771fa6ce8eb7a994825f4cff6629df764b`
and verified both catalog receipts. Of 32 ZIP members, only the
provenance file and `context_report.py` changed. Running the archived
CLI confirmed that the original package counted two calls and
reported the control's downstream outcomes. The corrected package
counted one witnessed call with an unknown denominator. Page and
source-use results remained unmeasured. Both the package and project
bytes stayed unchanged. The read-only receipt check identified the
original archive as different alongside the identical version label
and verified the corrected archive. The 20 observer tests passed
on Windows and macOS. Windows also passed the terminal, package and
synthetic fixture tests. The Windows targeted suites ran 123 tests
including the observer and release checks, with two platform skips.
The corrected archived CLI rejected numeric and string eligibility
values without creating an output and kept an omitted value
unmeasured. The review distinguished this input validation from the
funnel filter.

**Next gate.** The independent 11-PR rehearsal `5ac39fb` retains
its own exact bytes and evidence. Only the expanded rehearsal carries
the observer. Treat each local archive as an unpublished identity.
Choose a single release identity and verify the exact selected
GitHub preview before main admission. The original expanded
archive's native install and hosted CI evidence applies to that
earlier identity. The corrected rehearsal has packaged-execution
evidence and independently reproduced builds. Keep the original full
ZIP as historical evidence and `6f67e6b` as the current full
rehearsal. If the fix is admitted into #15 later, re-evaluate the
chosen merge graph and regenerate the final index once. #15 remains held.
Claude independent review (private session, not linked)

### Validate version identity in the native cache

**Spec.** Keep the old expanded package `ef61c2e` and repaired
expanded package `6f67e6b` bound to their own receipts. Both have
the local rehearsal label 0.2.41. Observe the market source, active
installed bytes and one real observer command independently. Replay
with a distinct version as a positive control. SemVer keeps the
contents of a released version immutable. This rehearsal uses only
disposable Git marketplaces.
[Semantic Versioning](https://semver.org/#spec-item-3)
· [Codex explicit marketplace refresh](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)

| Local host and client | Same-label explicit refresh | Distinct-label explicit refresh |
| --- | --- | --- |
| Windows Codex 0.174.0 | New archive in the same path, observer reports one call | New archive at the new version path, observer reports one call |
| macOS Codex 0.154.0 | New archive in the same path, observer reports one call | New archive at the new version path, observer reports one call |
| Windows Claude Code 2.1.280 | Market on the new source, old installed receipt and two calls | New archive at the new version path, observer reports one call |
| macOS Claude Code 2.1.276 | Market on the new source, old installed receipt and two calls | New archive at the new version path, observer reports one call |

**Positive control.** The temporary 0.2.42 build `5295e9e` contained
the exact repaired executable code. The three manifests and source
provenance differed from the corrected 0.2.41 archive. The four
clients selected the distinct-version package after explicit refresh.
Every run restored the old 0.2.41 bytes on rollback. The operator
checks verified the native-selected paths, catalog trees and
resulting observer counts. Default profiles and the synthetic Wiki
were preserved. The 0.2.42 label identifies a disposable control.
Authenticated model use, automatic delivery and public-channel
behavior were outside these runs.

#### Review the three latest package identity stages

1. [DSH standalone](#verify-the-scoped-standalone-package-in-dsh)
   established that an older discovered copy can take precedence over
   a verified install. Verify the path selected by the actual host.
2. [Expanded package repair](#apply-the-observer-fix-to-the-expanded-release-rehearsal)
   established that the same version label can refer to different
   source, archive and behavior. Keep the accepted receipt with each
   rehearsal and one immutable identity per published version.
3. This native control established that a refreshed market can leave
   Claude Code on old bytes, while Codex can change bytes inside the
   same path. After an update or rollback, verify the loaded origin
   and run the affected behavior. Record the host and CLI versions.

The next SDD gate remains the choice and authorization of the exact
public preview. Obtain its hosted CI and verify that the approved
version maps to one archive and source. #15 remains held. Actual
channel writes, formal release and daily-profile adoption each
retain their existing approvals.
Claude confirmed the difference between catalog state, selected bytes
and observed behavior. Treat the measured cache behavior as specific
to these client versions and this explicit-refresh workflow. The
local test version remains separate from the publication decision.
Claude horizontal review (private session, not linked)

### Verify the native diagram adoption example

The documentation acceptance in [issue #10](https://github.com/sairaisaika/projectWikiSkill/issues/10)
uses the existing owner route. The local documentation change
`90daab7` adds a copyable sequence declaration and audit commands
for POSIX shells and PowerShell. It identifies the required audit
fields, preserves the existing diagram location and describes pending
review separately from rendering and authored review.
[MkDocs validation](https://www.mkdocs.org/user-guide/configuration/#validation)

On the fixture from expanded rehearsal `6f67e6b`, an undeclared
Mermaid block with a literal source match appeared as an unowned
lead. Applying the documentation's exact JSON moved it to the
declared `recovery` scope and left the disposition pending. The
previous heading lead did not duplicate the declared result. Each
audit preserved all fixture bytes. An explicit rebuild restored
readiness. The copied PowerShell command returned the expected
candidate. The diagram suite ran 31 tests, including two
platform-specific skips.

Claude confirmed the wording and requested the capability boundary,
replacement guidance for project anchors and IDs, and a PowerShell
command. These are included and the example was rerun. Ship the note
with or after the audit capability. The local documentation branch
does not replace either receipt-pinned candidate.
Claude documentation review (private session, not linked)

## 把已有的 Wiki 变成清单形态

记录于 2026-12-09。

### 起因

使用者指出两点。第一，那个大型 TypeScript 项目的原生 Wiki 本身就是早期版本的本技能一步步写出来的，
不应当被当作「没有经过 PWS」的外部系统。第二，PWS 应当能从已有的页面和代码现状出发，
走一遍清单，缺什么就做什么，而不只会从零开始写。

核对后两点都成立，并且第二点此前没有实现：

- 本仓库的清单形态（`routes.json`）在 2026-10-14 才出现；10-15 的提交是「向试点项目的原生 Wiki 学习」，
  10-21 加了 `workflow.py` 去包一层原生命令。两种形态之间从未做过转换。
- 当时的说明明确写着遇到已有 Wiki「不要为了满足这个工具另建清单」「不做批量迁移」。
  没有清单的项目执行任何 `wiki.py` 命令只得到 `helper_manifest_missing`，
  调用边、按函数比较、回执、按文件取上下文都到不了它。
- 用 PWS 查自己的仓库时，五句问「已有 Wiki 接入或规范化在哪里」的自然语言里，3 句回答没有匹配，
  1 句并列无法判定，而管这件事的参考页在本仓库自己的清单里没有登记。

### 外部做法

查到的做法里，可以借用的有三条，没有找到的有一条。

- 先派生、再允许手工覆盖：Docusaurus 由目录树生成侧栏，手写项与派生项并存
  （[文档](https://docusaurus.io/docs/sidebar/autogenerated)）。
- 原有索引继续做事实来源：Backstage TechDocs 接入已有的 MkDocs 时只加一行注解，导航仍由 `mkdocs.yml` 决定，
  并且可以逐个实体接入（[文档](https://backstage.io/docs/features/techdocs/how-to-guides)）。
  Diátaxis 也建议小步迭代而不是一次性重排（[说明](https://diataxis.fr/how-to-use-diataxis/)）。
- 自动派生的文档到代码的引用会有误报：一项研究用正则检查 356 个仓库里的代理配置文件，23.0% 被标出有过期引用，
  人工抽查 50 条，64% 属实、24% 是常用词造成的误报、12% 无法判断，评分者只有一人
  （[论文](https://arxiv.org/abs/2606.09090)）。
- 没有找到哪个工具给出「还缺什么、下一步做什么」的清单。这一点是本次自己做的。

### 做了什么

新增 `wiki.py adopt`，实现在 `project-wiki/scripts/adoption.py`：

- 不需要清单。读已有页面里围栏以外的文字，取出它们已经写明的绑定：`路径 » 名字`、`路径::名字`，
  或同一行里一个路径加一个声明名。只有当这个名字在被引用的文件里恰好声明一次时才算绑定；
  绑不上的逐条列出原因。
- 每个页面派生一条候选路由。派生的路由没有规则、没有核对日期，实现证据标为未知。
- 输出一张检查表，每项有状态和下一步：页面是否存在、清单是否存在、页面是否都有路由、
  已有路由是否跟上了页面里新增的引用、引用是否都绑定、被引用的路径是否还在、路由是否有规则、
  代码文件是否都被提到、质量下限是否还是调低的、索引是否最新、代理入口文件是否指向 Wiki。
- `--file 路径` 只看引用了这个文件的页面；没有任何页面提到它时，从文件自己的公开声明给出一条骨架路由。
- `--write` 创建清单，或给还没有路由的页面和文件追加路由；不改动已有的路由。
- 其他命令在没有清单时给出的下一步改为指向 `adopt`。

### 在两个真实项目的副本上

两次都在副本上做，没有改动原项目，也没有在原项目里写入清单。

大型 TypeScript 项目，248 个页面，约 7.2 万行：

| 量 | 结果 |
|---|---|
| 读到的引用 | 17,307 处：绑定 7,823，未绑定 9,361，路径不在工作区 123；另有 2,574 处指向本项目没有的顶层目录，只计数不列出 |
| 未绑定的原因 | 同一行没有名字 4,083；名字在文件里找不到 3,548；名字不唯一 1,515；简写路径对应多个文件 215；读不了 4 |
| 派生出的草稿 | 223 条路由，3,283 个源码绑定，其中 253 个绑定的是唯一提及这个名字的那一行而不是认出的声明；2 个绑定超过 150 个声明的总索引页不生成路由 |
| 写入之后 | 清单 1.5 MB；`build` 4.2 秒；`check` 在下限 25 时通过；对一个抽样文件执行 `context --file`，返回了负责它的页面和章节 |
| 耗时 | 全量 7.1 秒，按文件收窄 4.1 秒。第一版是 24 秒，瓶颈是对每个名字用正则扫全文件，改为先按子串筛行 |
| 误报 | 第一版把 2,835 处路径报成不存在。原因有三：点开头的目录没有进入文件列表；引用的是兄弟仓库的路径；简写路径省略了前缀。修正后是 123 处 |

快速变化的 Python 项目，22 个页面：

| 量 | 结果 |
|---|---|
| 页面里的引用 | 绑定 1，未绑定 13，路径不在工作区 3，指向本项目没有的目录 10 |
| 代码覆盖 | 147 个代码文件里 143 个没有被任何页面提到。这份 Wiki 记录的是研究、决定和结果，不是代码 |
| 从代码起骨架 | 对一个没有页面提到的模块执行 `adopt --write --file`，0.24 秒得到一条含 3 个公开声明的路由；`build` 后 `context --file` 能回答这个文件属于哪条路由 |

### 没有做到的

- 派生的路由没有规则。过期点名、回执和基线对照都以规则为单位，所以在有人写下规则之前，
  这些检查对派生路由只有文件级的作用。
- 只写了路径、没有写名字的引用不绑定。大项目上这类有 4,083 处。清单格式目前要求每个源指定符号或单行文本，
  没有「整个文件」这种源。
- 非 Python 文件的绑定是一行文本。声明所在的行被改写后，这个源会变成无法解析，而不是被报告为已变化。
- 已有路由的页面后来新增了引用时，只在检查表里报告，不会自动改清单。所以第一次写入之后，清单就是需要人工跟着页面维护的第二份东西。
- 页面自己写明绑定、而文件里认不出声明时，接受唯一提到这个名字的那一行。那一行可能是使用处而不是定义处，所以这类源单独标记并计数。
- 第一级目录不在本项目里的路径不算作「不存在」，只另外计数、在详细输出里列出。目录被挪到别的目录下面的情况也会落在这里。
- 有意不写进 Wiki 的代码没有地方登记，所以「代码文件是否都被提到」这一项在大项目上不会变成已完成。
- 没有测量阅读成本。也没有测量代理是否会不经提示就使用这张检查表。
- 大项目上按文件收窄仍要 4 秒左右。

### 代理为什么不用

这次顺带查了原因，结论与此前的记录不同：

- 那个大型项目的代理入口文件只写了原生命令，没有提到本技能，并且有一个编辑前的钩子要求先跑原生命令。
  所以「最近 12 个会话调用本技能 0 次」不是代理拒绝 Wiki，而是它们每个任务都经原生命令在用那份 Wiki。
- 外部实测支持「不能只靠技能描述」：一组评测里技能默认可用时有 56% 的情形从未被调用，
  把 8 KB 的文档索引直接写进 `AGENTS.md` 后通过率是 100%
  （[Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals)，题量和模型未说明）；
  另一组 22 个提示的实测里，没有钩子时激活率 50% 到 55%，提醒式钩子 50% 到 59%，
  要求逐个评估技能的提交前钩子 100%
  （[实测](https://scottspence.com/posts/measuring-claude-code-skill-activation-with-sandboxed-evals)）。
- 上下文文件的成本有相反的结论：一项研究没有发现成功率提高而推理成本高出两成以上
  （[论文](https://arxiv.org/abs/2602.11988)），另一项发现运行时间和输出量下降
  （[论文](https://arxiv.org/abs/2601.20404)）。所以入口提示要短，并且要自己测。

据此新增未完成项第 16 项。

### 入口方式的实测

记录于 2026-12-09。方法、题目和逐题结果见
[实测报告](../../evals/reports/entry-style-uptake-20261209.md)，可重复执行的脚本是 `evals/entry_style_trial.py`。

同一个仓库（本仓库，main 为 `e337cd8`）准备三份，只在代理怎样被指向 Wiki 上不同：只有已安装技能的描述；
加上 `AGENTS.md`；不加 `AGENTS.md` 而用一个提交提示前的钩子。六道题各跑一次，共 18 个真实的无界面会话，模型是 Sonnet。

| 入口方式 | 用了 Wiki | 第一步就用 | 答对 | 每题 Read、Grep、Glob 调用次数 | 每题读进来的工具输出 | 每题总 token |
|---|---|---|---|---|---|---|
| 只有技能描述 | 6 题里 2 题 | 2 | 6 | 5.0 | 约 10,400 字符 | 254,716 |
| `AGENTS.md` | 6 题里 6 题 | 5 | 6 | 0.5 | 约 7,700 字符 | 269,540 |
| 提交提示前的钩子 | 6 题里 6 题 | 6 | 6 | 0.8 | 约 10,600 字符 | 258,760 |

能说的：

- 只靠技能描述不够。没有入口提示时，四道纯定位题没有一题用 Wiki；用了的两题，题目里本身就出现了「wiki」这个词。
- 一份五条的 `AGENTS.md` 就让六题全部用了 Wiki（五题是第一步），并且六题都没有用读文件工具打开任何文件就答对了，其中一题另有 3 次 Grep 或 Glob 调用。钩子的效果相同，在这个样本上没有比 `AGENTS.md` 多出什么。
- Read、Grep、Glob 三种调用合计的次数，从每题 5.0 次降到 0.5 次和 0.8 次。

不能说的：

- 没有测出 token 节省。三组的总 token 相差不到 6%，总量主要是每一轮都要带上的固定上下文；读进来的工具输出，`AGENTS.md` 一组少四分之一，钩子一组没有少。
- 三组全部答对，所以没有测出准确率的差别。题目是熟悉这份 Wiki 的人出的，仓库也小，用搜索四五次就能答对。
- 每组每题只跑了一次，只用了一个模型和一个仓库；答对与否按固定的子串判断；禁用了子代理。
- 入口提示里写的是 `python`，那台机器上只有 `python3`，钩子一组因此多了 5 次找不到命令的失败调用。入口文件已改为两种写法都说明。

### 只读检索的成本

> 同日稍后的更正：这次的「只有代码」组并不是没有文档。只删了 Wiki 目录、代理入口文件和钩子，还留着约 930 份
> Markdown，包括 39 个源码目录里的 `CONTEXT.md`、一份唯一实现清单和技术债记录，而且几乎每个源文件都有贴着业务语言的中文注释。
> 随后的实测发现那一组的会话经常读这些文件。另外工具白名单在那台机器上没有拦住 Shell，会话还用 `find`、`grep`、`cat` 搜索，
> 下面「Read、Grep、Glob 调用」的次数没有算进这些。所以下文所有与「只有代码」的比较，应读作与「带着其余全部文档、只缺 Wiki 的项目」比较。
> token、工具输出量和费用统计的是全部调用，不受影响。真正没有文档的对照改用历史回放来做，见[历史回放](#历史回放)。

记录于 2026-12-09。方法和全部数字见
[检索成本报告](../../evals/reports/retrieval-cost-large-project-20261209.md)，脚本是 `evals/retrieval_trial.py`。

使用者把「省 token」这条标准说得更具体了，照此验收：

- 只要求检索省。只读地找位置，连同为了核对答案而读的内容一起算，应当比不靠 Wiki 在大项目里读要省。
- 加新功能时为 Wiki 新增条目、章节和链接所花的 token 不算在内，这部分略亏可以接受。
- 还要比「猜一个位置、写错地方、事后再花 token 补功能」省。

在那个大型 TypeScript 项目的副本上，同样的题放到三份副本里：只有代码；带原有的 Wiki 页面；
带 `adopt --write` 派生的清单（223 条路由，没有规则）和一份五行的入口文件。题目由另一个只读代码、不读文档的代理出，
标准答案事先用搜索核对。

| 题型 | 模型 | 只有代码 | 带 Wiki 页面 | 派生清单加入口提示 |
|---|---|---|---|---|
| 定位题 10 道，每题总 token | Sonnet | 280,708 | 283,322 | 291,368 |
| 定位题 10 道，每题总 token | Haiku | 370,264 | 339,361 | 427,534 |
| 链路题 6 道跑两遍，每题总 token | Sonnet | 514,511 | 532,849 | 448,991 |
| 链路题 6 道，每题总 token | Haiku | 958,529 | 999,023 | 908,573 |
| 链路题，每题费用 | Sonnet | $0.312 | $0.331 | $0.256 |
| 全部题目的答对或完整作答 | 两个模型 | 全部 | 全部 | 全部 |

能说的：

- 定位题不省。只靠代码，两个模型都是搜六到八次、打开两三个文件、二三十秒就全部答对。代理并不会为了这类问题把大项目整体读一遍，
  所以本来就没有多少可省。走清单时 Read、Grep、Glob 的调用降到原来的四分之一到三分之一强，但总 token 没有少，每题还慢 6 到 9 秒。
- 跨很多文件的链路题，Sonnet 走清单时总 token 少 13%、费用少 18%、读进来的工具输出少 23%，用时相同；
  12 对里 9 对 token 更少、10 对更便宜。Haiku 上只差 5% 和 9%，六道题每格一次，分不清是不是偶然。
- 只有页面、没有路由索引和入口提示的那一组，在这个样本上没有显出好处：模型和题型的四种组合里，有三种费用比只有代码更高。

不能说的：

- 这组题上三组都答对，但这不能当作开发时的准确率。使用者当即指出：如果准确率真这么高，就不会有那么多重复实现，
  一个功能曾在 4 个页面里实现了 3 种，后续的卫星功能也会因此再单独实现一遍；典型情形是让代理「给某处加个顶栏」，
  项目里明明有顶栏和配套组件，它却另写了一个。核对后确认这次的题把这种情形排除在外了：每个标准答案的符号都只声明一次，
  「谁依赖它」的标准答案也是按符号搜出来的；而且问「X 在哪」等于告诉了代理该找什么，问「给这里加上 X」才要它自己想到去找。
  所以这次只说明「唯一命名的东西能找到」，没有测到重复实现和该复用却另写的情况，见第 22 项。
  判分规则也发现不了「正确位置旁边还写了一个错误位置」。
- 省下的幅度大概受固定上下文限制：同一台机器上单独跑过一次只回答「ok」的会话，费用就接近一道定位题。这只是一次观察。
- 走清单的一组同时多了三样东西：清单、索引和入口文件，这次分不出各自的贡献。
- 题目只读代码写成，所以都是代码能回答的；提示语统一要求给出文件和符号并先核对，不是每个使用者都这样问。
- 题目有偏向：定位题里「谁依赖它」的标准答案本身是用搜索定的，搜索天然能找全；所有题问的都是代码能回答的事。
  只有 Wiki 才有的内容（一条规则为什么存在、什么不能改、线上是什么状态）没有测。
- 一个项目、两个模型、16 道题、每格一到两次，按固定子串判分。入口文件让代理用的 `query --json` 输出很长，
  没有换成更短的形式重测，避免在同一组题上调参数。

据此更新未完成项第 8 项，并新增第 20、21 项。

### 历史回放

记录于 2026-12-10。完整记录见[历史回放报告](../../evals/reports/historical-replay-reuse-20261210.md)，脚本是 `evals/reuse_edit_trial.py`。

起因：上一节的只读检索里三组全部答对，使用者指出这与实际体验不符——如果准确率真这么高，就不会有那么多重复实现。
核对后发现两点：那次的题把重复实现排除在外；「只有代码」组还留着约 930 份文档，代码本身也已按 Wiki 整理过。
先在现在的代码上用一句话需求试了一次，三组 6 题全部复用，原因相同，不计入结论。于是改为历史回放。

做法：从约 6,300 个提交里找出当年真的另写了一份的提交（之前已有可用的实现，之后又被合并消掉），找到 7 个，
3 个在有 Wiki 之前、4 个在之后。把代码退回到那次提交之前，用当时提交说明或任务卡里的原话（不提复用）让代理真的改代码。
三组：删光全部文档；原样（带当时的 Wiki 和文档）；原样加 `adopt` 派生的清单和入口提示。

| | 删光文档 | 原样 | 派生清单 |
|---|---|---|---|
| 7 个案例里复用了原实现 | 4 | 4 | 5 |

- 当时没有任何文档提到原实现的 2 个案例，三组都另写了一份。
- 这一轮里另写的会话，在工具调用中都至少两次提到原实现所在的文件。问题不是找不到，而是没有东西告诉它「就用这个」。
- 有一个案例，当时有 22 份文档（其中 5 个 Wiki 页）提到原实现，这一轮「原样」组的那个会话也读了，仍然另写了一份。

接着在三个另写的案例上加一组：派生清单里加一条手写的规则「这种能力只有这一个实现，要复用它」，入口提示里加一句「加东西之前先用 `query` 查」。

| 三个另写的案例 | 删光文档 | 原样 | 派生清单（无规则） | 加一条规则 |
|---|---|---|---|---|
| 复用了原实现 | 0/3 | 1/6 | 1/3 | 5/6 |
| 最清楚的一个案例 | 0/1 | 0/2 | 0/1 | 2/2 |

能说的：

- 当代码和文档没有把某个实现标成「就用它」时，代理确实会另写一份，与使用者的体验一致。文档更多、有派生清单但没有规则，都没有改变这一点。
- 一条写明唯一实现的规则，加上「先查再加」的提示，在 6 次里改变了 5 次。PWS 要提供的是这个：规则，而不只是路由索引。

不能说的：

- 规则是知道答案后写的。这说明规则存在时能起作用，不说明 Wiki 当时会有这条规则；哪些能力需要这种规则、怎样保持它为真，是接下来的工作。
- 7 个案例，每格一到两次，一个模型，按新增行里有没有原实现的名字判分；有几个会话到了 40 分钟上限。三个案例里有一个偏弱、一个判分有歧义，报告里写明了。
- 题目、案例和改动都是私有的，不在本仓库里。

据此把第 22 项改为部分完成，新增第 23、24 项。

### 唯一实现规则

记录于 2026-12-10。完整记录见[历史回放报告](../../evals/reports/historical-replay-reuse-20261210.md)第 4 节。

做了什么：规则可以带 `"reuse": true`，表示这条路由所说的能力只有一个实现、要复用它；`query` 在答案最前面列出最多 3 条匹配的复用规则，
审阅过的在前，自动导入的标明来源和「未审阅」；`context --file` 把它们标为 `REUSE RULE`。`adopt` 新增 `single-sources` 一项，
列出项目自己文档里「唯一、统一用、必须用、single source」这类写明某个实现的句子，以及被三个以上文件引用却没有路由的名字；
`--write --single-sources --accept 名字` 把逐个确认的候选写成复用规则。设计前与 GPT 讨论过，采纳了「不要批量导入」「触发点是加东西前先查」
「没人记的只能在写的时候记」「复测要与只差这一项的对照比」四点。

在历史回放的 7 个案例上量过：

| 能否不靠知道答案的人提出原实现 | 结果 |
|---|---|
| 被 3 个以上文件引用 | 覆盖 3/7，但每个时期有 50 到 1,291 个候选 |
| 声明上有说明注释 | 覆盖 2/7 |
| 文档里写明「唯一/统一用」并点名 | 覆盖 2/7（含 1 个当年另写的案例），后期约有一千个 |
| 有 Wiki 之前、只在一个页面用过、没人写过的原实现 | 没有任何信号覆盖 |

把当时文档里的这类句子全部导入后，用当年的需求原话去查，两个覆盖到的案例里原实现都不在前 3 条：一个排第 9，一个与需求没有共同的字。
长句子靠偶然重叠排到前面，按长度归一化反而更差。所以改成逐条确认后才写入，没有在这些树上跑会话。

最清楚的那个案例上，把手写规则标成复用规则、让它作为第一行 `REUSE` 出现，两次都复用了原实现和配套组件，
平均 $0.58、155 秒；同一案例没有规则的四次平均 $0.80、308 秒。

能说的：一条审阅过的复用规则、加上「加东西前先查」，能防止这类另写，并且更快更便宜。不能说的：PWS 能自己找出该写哪条规则——批量导入会把对的那条淹没；
只在一个页面用过、没人写下来的实现，什么信号都找不到，只能在写它或评审时记下来。样本仍然很小。

### 新写了同类实现时的提示

记录于 2026-12-10。见[历史回放报告](../../evals/reports/historical-replay-reuse-20261210.md)第 5 节。

复用规则只帮得到「加东西之前先查」的代理；真的又写了一份时，此前没有任何东西会说。现在 `check --base-root` 在清单里有复用规则时多给一段 `reuse_notices`：
相对基线新增的声明，名字与某条复用规则所指的实现有两个以上相同的词（其中至少一个不是 panel、list 这类通用词），而所在文件又没有用到那个实现。
最多列 10 条并给出总数，只提示，不改变检查结果；只是挪了位置的声明不报。

| 在历史提交上 | 结果 |
|---|---|
| 当年另写的 7 次提交（每个案例一条规则） | 2 次给出提示，指向的正是当年另写的文件；另外 5 次新名字与原实现毫无相同之处，不提示 |
| 另抽 200 个提交、331 个新导出名字（同样 7 条规则） | 0 条提示 |
| 另抽 200 个较晚的提交、295 个新导出名字（假设有约 1,080 条规则） | 12 个提交上共 71 条，没有逐条核对真假 |
| 耗时 | 那些真实树上 0.2 到 0.5 秒；合成的 5,000 个源文件、1,000 条规则、2,000 个新名字，在 Windows 笔记本上 7 到 9 秒，几乎全是打开文件的时间 |

命中的两个恰好是有 Wiki 之前、别的信号都覆盖不到的那两个：当年的副本是照着原实现的名字起的。能说的：名字沿用了一部分的副本会被提示，规则少时几乎没有误报。
不能说的：换了名字的副本提示不到（7 个里 5 个）；规则越多提示越多，一千条时约 6% 的提交会有提示，其中多少是真的没有核对；
阈值是先看过这 7 个案例再定的，命中率不是独立样本上的数字。文件里只要出现过原实现的名字（哪怕在注释里）就不提示；`createUserSession` 和已登记的 `deleteUserSession` 这种兄弟函数会被提示。

这一步的独立复审由一个全新上下文的 Claude Opus 子代理完成（原先用的 GPT 额度用完，DSH 里的 DeepSeek 没有配置密钥）。它实际跑了实验，指出第一版在一千条规则、两千个新名字时要 186 秒，符号链接成环会让检查在 Python 3.10 到 3.12 上崩溃，同名的短名字副本会漏报，以及测试夹具里用了私有项目的真实组件名。四条都已改正。

合并之后，GPT 的额度恢复，由它对已合并的 #84 补做了一次复审，结论是不能合：名字像源码文件的命名管道会让检查一直等下去；
缩进的 `export` 和带字节序标记的首行会漏；写在注释或文档字符串里的「声明」会被当真。[#85](https://github.com/sairaisaika/projectWikiSkill/pull/85) 修了这些，前后经它十轮复审：
只读普通文件；有候选的 Python 文件用解析器确认，JavaScript 和 TypeScript 先抹掉注释、字符串和模板文本再确认；
一个斜杠是除号还是正则的开头，不解析就判断不了，所以脚本按两种读法各读一遍，各自与基线比较（移动的判断也各做一遍），任一种给出提示就提示；
某种读法读到文件结束还停在模板或注释里，这种读法就改为原样读取；两种读法都不认识 JSX 文本；
基线里每个不再声明该名字的文件只抵消一处移动，内容相同的优先；规则按词对建索引。这些边界都写进了[字段契约](../../project-wiki/references/route-contract.md#a-notice-when-a-change-adds-something-alike)，
其中 JSX 文本里形似导出的一行仍会被提示，某一种读法读错时也会多出不该有的提示。上表 7 个历史提交在修复后重跑过，提示与 #84 时相同；
在一棵 3,334 个源文件的 TypeScript 树上，6,286 行形似声明的内容里有 2 行两种读法都不认（都是模板里的文本），有 4 行只有带正则的读法认得出（都是真实导出）。


### 一次调用里每个文件只读一次

第 21 项。在一份 213 条路由的清单上剖析 `find`：一次调用里每条路由被解析两遍（审计一遍、生成快照一遍），
同一个页面被扫描了 1,272 次，路径被解析了 6,447 次，源文件被读了 4,746 次，而它们各自只有几十到几百个。
现在 `find`、`query` 和 `context` 在一次调用之内，解析路由时同一个路径只解析一次、同一个页面只为查锚点扫描一次、同一个源文件只读一次；
一个文件以这次调用第一次读到的内容为准。记下的东西只属于发起调用的线程，调用结束就丢掉，所以下一条命令会读到改过的文件。
没有改动每条路由解析两遍的做法，也没有把结果存到磁盘上。
这不是「整个调用里每个文件只读一次、每个页面只扫一次」：图的检查（章节里有没有那张图、图里的调用关系）、复核凭据检查和复用规则各自另读另扫，
例如在本仓库上 `find` 一次仍会读 `wiki.py` 四次。
与之前的一处差别：以前文件若在同一次调用的审计与生成快照之间被改动，`find` 会报索引过期；现在这次调用按第一次读到的内容回答，下一次调用才会看到改动。

| 命令（213 条路由，Linux） | 之前 | 之后 |
|---|---|---|
| `find` | 2.84 秒 | 0.74 秒 |
| `context --file` | 2.59 秒 | 0.72 秒 |
| `query --limit 5 --json` | 0.21 秒 | 0.21 秒 |

`query --brief` 只回答每条路由、它的章节，以及每个源的文件、行号、角色和名字；路由自己的规则、接口约定、检查命令和别名都不带。复用提示（`REUSE` 行）和「还有更多候选」的提示照常给出。
用八个新的问法量输出大小：四个有匹配，完整输出分别是 99,380、20,247、41,087 和 21,092 字节，简短输出是 14,560、3,162、6,733 和 3,493 字节，约七分之一；
另外四个问法没有匹配，这是第 15 项的老问题，与这次改动无关。

没有做到的：没有让代理用新的题目重做只读检索的对照，所以「读取量是否因此下降」还没有数字；
计时只在 Linux 上量过，Windows 上路径解析更慢，预计收益更大但没有量；`check` 和 `build` 没有用这个办法。

### 没有命中名字时的未核实候选

第 15 项。`find` 只拿问题去比路由的 id、标题和别名；一句不含这些词的业务问法，回答一律是「没有匹配」，
上一节量输出大小时的八个问法里就有四个如此。现在没有任何名字匹配时，`find`、`query` 和 `context` 会列出至多三条与问题共享词语的路由，
每条标明未核实，并给出共享的词和这些词出现在路由的哪一部分（名字、规则、源、章节、其他）。`find` 仍然回答无法确定，也不给出源位置。

做法：只读清单，不读页面正文，也不解析任何源。汉字按两字一段来比（只认基本区的汉字，扩展区的不认），含虚字的段不算；英文取以字母开头、三个以上字母或数字的词，常见虚词不算，驼峰和下划线写法按其中的词来比，连写的大写字母在下一个词之前断开（`HTTPServer` 按 `http` 和 `server` 比）。
越少见的词分量越重，出现在名字里的词算两倍；分量用分数精确相加，相同时按路由 id 排。有名字匹配的问题不受影响，输出与之前逐字节相同。

两处外部做法影响了这个设计：Mintlify 的搜索把标题匹配排在最前一组，小节标题和正文里的整句匹配排在其后（[Mintlify 搜索文档](https://www.mintlify.com/docs/optimize/search)），所以名字里的词加倍；
CodeDox 只在直接结果少于 5 条时才追加一次对文档正文的搜索（[CodeDox 文档](https://chriswritescode-dev.github.io/codedox/features/markdown-fallback-search)），所以候选只在没有名字匹配时出现，不改变已有的排序。

实测：

| 对象 | 问法 | 结果 |
|---|---|---|
| 本仓库的 Wiki（15 条人工路由，有规则） | 7 个不含别名的问法，其中 4 个没有名字匹配 | 4 个里 2 个的第一候选就是正确路由，1 个候选不对，1 个无法确认 |
| 一个真实项目的副本（213 条派生路由，中文 Wiki，没有规则） | 10 个业务问法，此前全部没有匹配 | 5 个的三条候选里有覆盖该主题的页面，5 个没有 |

第二行的「覆盖该主题」是这样核对的：在页面正文里搜该主题的关键词，取出现次数最多的几页作为标准答案，再看候选里有没有其中一页。
没找到的 5 个里：一个问法用了页面标题里没有的同义词；三个的主题词只在页面正文里多次出现，标题和别名里没有或被更常见的词盖过；一个英文问法在清单里完全没有对应的词。
另有两个只有一个英文词的问法没有标准答案，没有计入。在这份清单上，没有匹配的一次 `query` 用时 0.19 秒。

没有做到的：

- 不读页面正文，所以只出现在正文里的词找不到；派生的路由没有规则，可比的只有标题、别名、章节锚点和源路径。
- 同义词找不到。
- 候选可能三条全错。它们因此被标为未核实并带着共享的词，读的人一眼能看出「只共享了一个常见词」。没有测过代理拿到候选之后是读得更少还是被带偏。
- 判据里的另一种办法「在审计里指出没有业务词别名的路由」没有做。
- 标准答案是我按关键词出现次数定的，不是项目维护者给的。

### 用在自己身上

使用者对方向的说明，记在这里作为第 16 项的验收依据：PWS 要解决的是「做一件事之前需要大范围读代码」。
经过 Wiki，代理应当能找到没有过期的功能位置和它的卫星功能；除了定位，还应当比直接读代码更准确地知道
这个功能在系统里的位置和它与别处的连接；并且能沿着多级抽象一路追到最末端的功能语义，每一级都不过期。
本仓库的开发就是一个现成的案例，所以从这一步起在本仓库自己的开发里使用它。

2026-12-09 用新做的检查表查本仓库，结果如下：

| 检查项 | 结果 | 处理 |
|---|---|---|
| 代理入口 | 仓库里没有 `AGENTS.md` 也没有 `CLAUDE.md`。每个来这里工作的会话都没有任何提示去用 Wiki，这次开发就是靠大范围读取和三个子代理摸清现状的 | 本次加入 `AGENTS.md`，五条，先问 Wiki 再读代码；`CLAUDE.md` 只引用它 |
| 代码覆盖 | `project-wiki/scripts/storage_inventory.py` 没有被任何页面或路由提到；另有若干测试和评测夹具文件 | 脚本已登记为路由 `storage-inventory`，三条规则逐条对照源码写成。先用 `adopt --file` 取骨架，再读实现和参考页各一次。测试和评测夹具文件仍未登记 |
| 页面有路由 | 9 个页面里 2 个没有路由：已知失败记录和发布交接 | 已登记进新路由 `project-record`，同时收进路线图的未完成项和各次回顾。起因是写第四次回顾时问 Wiki「三步回顾在哪」得到没有匹配，只能改用搜索 |
| 被引用的路径还在 | 报出 1 处，是打包产物里的路径而不是仓库里的路径，属于误报 | 记为已知的误报类型：页面描述生成物内部结构时写的路径 |
| 路由跟上页面 | 第一版对人工写的清单报出 125 处，原因是一个页面对应多条路由、正文里提到的测试并不都该是源 | 改为只比较仍带着派生标记的路由，人工接手过的路由不再比较 |
| 接入这件事本身 | 开工前五句自然语言问法里 3 句没有匹配；登记新路由之后同样的四句都指向它 | 已处理 |

## 未完成项

截至 2026-12-10，main 为 `a0aedc1`。各行里出现的其他提交号是那一项当时所在的提交。每项写明完成的判据。新发现的未完成项加到这里，完成后把结果和证据链接写回本行。

| # | 未完成项 | 完成的判据 | 现状 |
|---|---|---|---|
| 1 | 图没有回执，只能靠编辑所在章节确认 | 图可以像规则一样记录在哪个提交核对过；基线对照承认有效的图回执；敷衍的章节编辑不再是唯一出路 | 已完成。[#69](https://github.com/sairaisaika/projectWikiSkill/pull/69) 已合入，见[图的回执](#图的回执)。合成 fixture 上验证过。本仓库的 Wiki 没有声明图，所以还没有在真实内容上用过，归入第 9 项 |
| 2 | 本仓库 CI 的基线对照只报告不拦截 | 引用 `main` 的规则启用回执，或改绑到更窄的符号；之后把工作流里的步骤改为失败即拦截 | 已完成。[#72](https://github.com/sairaisaika/projectWikiSkill/pull/72) 缩小了绑定，[#73](https://github.com/sairaisaika/projectWikiSkill/pull/73) 把基线对照和回执有效性在本仓库 CI 里改为拦截，2026-12-09 合入 main（`4cbd53e`），合入后 [main 的这次 CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/48248436154) 六个矩阵任务全部执行并通过。见[让基线对照能够拦截](#让基线对照能够拦截先缩小绑定)。另外四条引用其他脚本 `main` 的规则没有改绑 |
| 3 | 过期点名的测试没有覆盖「规则 id 重复且重复项在前」 | 补上这一种顺序 | 已完成。[#68](https://github.com/sairaisaika/projectWikiSkill/pull/68) 补上了这一种顺序。复审方实测：去掉跳过重复 id 的判断后，新用例会失败 |
| 4 | 三个工作环境（Windows、macOS、Ubuntu）里实际安装的 PWS 要跟上 main | 各宿主实际加载的包与 main 同一提交生成的包逐字节一致，并各用一次真实新会话读到 Wiki | 2026-12-09 已更新到 `ac1071b`，三个环境里实际生效的安装与该提交生成的包内容一致，已安装的 `wiki.py` 是拆分 `main` 之后的版本。此后到 `4cbd53e` 的合入没有改动技能包。这次发现两处会让核对结论出错的情况，见[第二次三步回顾](#第二次三步回顾)。真实新会话的验证还没有覆盖全部环境。逐个环境的记录不在公开页面保存 2026-12-10 [#85](https://github.com/sairaisaika/projectWikiSkill/pull/85) 合入后三个环境更新到 `9b4e057`，各自实际生效的安装与该提交生成的包内容一致。 |
| 5 | 正式 beta 和 stable 没有发布 | 按 [发布交接](release-approval-handoff.md) 的审批点写入渠道并回读 | 等批准。与第 4 项分开：三台机器更新走本地包，不依赖正式发版 |
| 6 | 本路线图只在一台机器的本地分支上 | 路线图进入 main，其他会话和机器能读到 | 已完成。2026-12-09 随本页进入 main。进入前去掉了 30 处私有会话链接和 1 处私有项目名，新增行里没有本机路径、主机名、邮箱或密钥 |
| 7 | M4-W 的里程碑依赖图没有验证 | 按 [M4-W](#m4-w-wiki-diagram-authoring) 表中最后一行验收 | 已用语言模型读者验证，部分通过，见[里程碑图的读者验证](#里程碑图的读者验证)。虚线方向读反的问题已改好。GPT-5.4 在两类题上仍不稳定。还缺人类读者作答，这一项因此没有关闭 |
| 8 | 阅读成本没有在基线有余量的任务上测过 | 选一个无 PWS 对照组会答错或明显多读的任务，三组同题，分开报告正确率和 Wiki 税 | 已按使用者明确后的口径测过，见[只读检索的成本](#只读检索的成本)：定位题不省；跨多个文件的链路题 Sonnet 上总 token 少 13%、费用少 18%，Haiku 上差别很小；准确率三组相同。这一项按「检索省」的口径只算部分达到。原判据要求选一个无 PWS 对照组会答错或明显多读的任务，这次的题没有做到：对照组没有答错，定位题上也没有明显多读，只有链路题多读了一些。更早的一次：没有测出节省，见[真实项目上的一次回放](#真实项目上的一次回放)。在一个约 1800 行的模块上三题同题对照，有无 Wiki 两组都全对，token 用量相差不到 2%。这一块仍不算有余量的任务，结论只能是「小模块上没有收益」。大型项目上还没有测 |
| 9 | 没有本仓库以外的真实项目用过调用边、过期点名和基线对照 | 一个真实仓库声明至少一条调用边并在一次真实改动上跑过基线对照，记录列出的条目里有几条确实需要改 | 已在一个真实的私有 Python 项目的副本上做过，见[真实项目上的一次回放](#真实项目上的一次回放)：声明了 3 条调用边，回放了它一天里的 7 次真实合并，被点名的 5 条规则里 1 条确实要改。原仓库没有改动，也还没有真正接入：清单只存在于试验副本里。另一个最活跃的真实项目是 TypeScript 加原生 Wiki，这些功能到不了它，见 Open Decisions |
| 10 | 被引用函数依赖的常量或辅助函数变了，若自己没被引用则看不到 | 给出一种不靠人工逐个引用的办法，或在规则写法里要求引用依赖并用检查提示遗漏 | 未开始。已写进契约的局限 |
| 11 | 从拟改文件找不到最近改动它的任务和原因 | `context --file` 或等价入口在查询时从 Git 历史给出最近几次改动该文件的提交、对应 PR 和说明，不另存状态 | 已实现，见 [#76](https://github.com/sairaisaika/projectWikiSkill/pull/76) 和[从文件查最近的改动](#从文件查最近的改动)。在本仓库和一个没有清单的真实项目上各试过一次 |
| 12 | main 的内容变了而版本号不变时，宿主可能认为没有更新 | 实测同一版本号下市场更新后宿主是否换成新内容；若不会，给出每次合入后三台机器的更新步骤或版本号规则 | 已实测，原因和办法都清楚。2026-12-09 在三个环境上都观察到：版本号仍是 0.2.40 而内容已变，刷新市场后执行插件更新，宿主回答已是最新，已安装内容不变；卸载后重新安装才换成新内容。这与 Claude Code 文档一致：版本号是判断更新的依据。[版本与更新](https://code.claude.com/docs/en/plugins/loading#versions-and-updates)。这不需要新的版本号规则。[发布渠道方案](release-channel-plan.md#distribution-contract)已经规定同一版本号只对应同一份源和包，正式渠道的市场目录按提交固定，宿主开启市场自动更新后跟随，见[按宿主接收更新](release-channel-plan.md#receive-updates-by-host)。工作机器现在跟随的是开发中的 main，不是渠道，所以收不到自动更新。第 5 项完成后把三个环境切到所选渠道。在此之前每次合入后卸载并重新安装，再比较已安装内容与 main 生成的包 |
| 13 | 安装的技能很多时，Codex 会报告技能列表超出上下文预算，技能描述被移除，部分技能未列入 | 确认 PWS 在该配置下是否仍能被发现和调用；不能时给出缩短描述或停用其他技能的办法 | 未验证。只在一次启动日志里看到这条警告 |
| 14 | 一次改动新增了代码而没有任何路由或规则覆盖时，基线对照没有提示 | 基线对照或等价的检查列出本次改动新增、且不属于任何路由的源文件，只提示不拦截；在快速开发的项目上回放，确认提示数量可以接受 | 部分完成。`adopt` 的 `code-covered` 一项按目录列出没有被任何页面或路由提到的代码文件，`adopt --file` 给这类文件一条骨架路由，见[把已有的 Wiki 变成清单形态](#把已有的-wiki-变成清单形态)。基线对照本身仍不提示一次改动新增的文件，这一半没有做。来自[真实项目上的一次回放](#真实项目上的一次回放)：7 次合并新增 8 个模块，没有一条提示 |
| 15 | `find` 只匹配人工维护的别名，问法没有命中别名时一律回答没有匹配 | 给出一种不靠猜的补救：例如把规则正文或章节标题里命中的路由作为「未核实的候选」列出，或在审计里指出没有业务词别名的路由；用业务问法复测 | 部分完成，见[没有命中名字时的未核实候选](#没有命中名字时的未核实候选)：没有名字匹配时列出至多三条共享词语的路由并标明未核实；真实项目副本上 10 个此前全部没有匹配的业务问法里，5 个的候选中有覆盖该主题的页面。同义词问法和只出现在页面正文里的词仍然找不到；审计里指出「没有业务词别名的路由」这一半没有做。此前的记录：未开始。派生路由会把页面标题、二级标题和关键词行作为别名，见[把已有的 Wiki 变成清单形态](#把已有的-wiki-变成清单形态)，但匹配方式没有变。2026-12-09 在本仓库自己的 Wiki 上又遇到一次：五句问法里 3 句没有匹配。来自[真实项目上的一次回放](#真实项目上的一次回放)：4 个业务问法里 3 个没有匹配  |
| 16 | 代理是否会把 PWS 当作主要入口没有测过，已知只靠技能描述不够 | 在一个有清单的项目上用固定的一组任务提示实测三种入口：只有技能描述、`AGENTS.md` 里一行按条件触发的提示、提交前钩子；分开报告调用率、答对率和多用的 token；并在本仓库自己的开发中按同样办法使用：每项任务记录先问 Wiki 得到的位置是否足够、之后又读了多少文件；同时补上本仓库检查表里剩下的缺项 | 部分完成。入口方式已实测，见[入口方式的实测](#入口方式的实测)：有入口提示时 6 题全部用了 Wiki，Read、Grep、Glob 三种调用合计从每题 5.0 次降到 0.5 到 0.8 次；只有技能描述时 6 题里 2 题用了 Wiki；没有测出 token 节省和准确率差别。本仓库检查表里的脚本和两个页面已登记。还缺：在基线会答错或明显多读的任务上重测、每组多次运行、第二个模型，以及本仓库每项任务的使用记录。依据见[把已有的 Wiki 变成清单形态](#把已有的-wiki-变成清单形态)里「代理为什么不用」一段 |
| 17 | 只写了路径的引用无法绑定，清单没有「整个文件」这种源 | 决定是否允许只有路径的源；允许时写明它只提供文件级的过期判断，并在大项目副本上复测未绑定数量 | 未开始。大项目副本上有 4,083 处这类引用 |
| 18 | 派生的清单在页面变化后只报告、不同步；有意不写进 Wiki 的代码没有地方登记 | `adopt --write` 能把已有派生路由补到与页面一致而不动人工写的字段；清单里可以登记有意略过的路径并从 `code-covered` 里扣除 | 未开始 |
| 19 | 那个大型项目是否真的改用清单形态，或让两种形态并存 | 由使用者决定；决定前只在副本上试 | 等决定。副本上的结果见[把已有的 Wiki 变成清单形态](#把已有的-wiki-变成清单形态) |
| 20 | 「猜错位置再返工」的开销没有测过；只有 Wiki 才有的内容（规则的原因、不能改的东西）在检索里的价值也没有测过 | 在真实项目副本上出一组要改代码的任务和一组问规则与原因的题，同样三份副本对照，报告返工次数、漏改的依赖处和 token | 未开始。派生的路由没有规则，所以先要有人为被测的几条路由写下规则 |
| 21 | 在 223 条路由的清单上实测，`find` 每次 4.2 秒，`context --file` 每次 4.3 到 4.4 秒；`query --limit 5 --json` 只要 0.16 秒，但一次输出 41,791 字节。这两处直接抵消检索上省下的量 | 在 223 条路由的清单上 `find`、`query`、`context` 各在 1 秒内返回；给出一个只含路由、章节和源位置的短输出，并用新的题目复测 | 部分完成，见[一次调用里每个文件只读一次](#一次调用里每个文件只读一次)：在 213 条路由的清单上 `find` 从 2.8 秒降到 0.7 秒，`context --file` 从 2.6 秒降到 0.7 秒，`query` 本来就是 0.2 秒；`query --brief` 只给路由、章节和源位置（复用提示照常给出），四个有匹配的问法上输出约为完整输出的七分之一。还缺：让代理用新的题目复测读取量。来自[只读检索的成本](#只读检索的成本) |
| 22 | 该复用已有实现时另写一份、同一功能多处实现，这类开发中最常见的错误没有测过 | 在真实项目副本上，用产品口吻的一句话需求（「给某页面加上某部件」，不提复用）让代理真的改代码，看改动里是否用了已有的实现还是新写一份；另出一组「这个行为现在有几处实现、要改哪些地方」的题，标准答案是项目里真实存在的多处实现。题目一半只从代码找、一半从 Wiki 的技术债记录找并回到代码核实，分开报告。三组：只有代码；只有代码加一句「动手前先查是否已有」；派生清单加同一句 | 部分完成，见[历史回放](#历史回放)：在当前代码上测不出（代码已按 Wiki 整理过、对照组带着其余文档）；改用历史回放后复现了另写的情况，一条写明唯一实现的规则在 6 次里改变了 5 次。案例少、每格次数少，规则是知道答案后写的 |
| 23 | 规则里没有「某种能力只有这一个实现，必须复用」这类写法，`adopt` 也不会提出这样的候选 | 清单支持把一种能力绑定到它唯一的实现并写明复用规则；`adopt` 从被多处引用的组件和函数、以及项目已有的唯一实现清单里提出候选，由人确认；在历史回放的案例上复测，规则由 `adopt` 的候选而不是知道答案的人写出 | 部分完成，见[唯一实现规则](#唯一实现规则)：复用规则和 `adopt` 的候选已实现；由候选批量生成的规则在两个覆盖到的案例里都没有排进前 3，所以改为逐条确认；有 Wiki 之前没人记过的原实现，任何信号都找不到。复用提示本身在最清楚的案例上 2 次都起作用 |
| 24 | 改动里新增了一个与已登记的唯一实现做同一件事的组件或函数时，没有任何提示 | 检查改动时，对新增的组件或函数给出「已有唯一实现 X」的提示，只提示不拦截；在历史回放的案例上确认能提示到当年另写的那几次；在同一批提交上统计误报，提示中误报不超过三成 | 已实现，判据部分达到，见[新写了同类实现时的提示](#新写了同类实现时的提示)：7 次里提示到 2 次，每个案例一条规则时另外 200 个提交上没有提示；换了名字的副本提示不到，规则多到一千条时的 71 条提示没有逐条核对，所以「误报不超过三成」只在规则少的情形下成立 合并后由另一家模型补审查出卡死和声明识别的问题，[#85](https://github.com/sairaisaika/projectWikiSkill/pull/85) 已修，见该节末段和[第五次三步回顾](#第五次三步回顾)；判据没有因此多达到。 |

## Open Decisions

- 先由哪位真实使用者、哪个仓库提供一次规则变更或评审任务。以使用者同意和实际可用宿主为准。
- #9 已确定先用显式章节和受约束的规则证据。遇到新格式需求时，重新比较原生路径的兼容成本。
- 首个 beta 需要确定批准的来源、回执和正式渠道写入者。Claude Code 已完成临时
  Git 市场的自动刷新验收，正式配置仍需用批准的渠道单独复验。
- 本地服务仍以重复出现的真实阻塞为前提。后续评审先记录哪项决定在已有 CLI 或离线报告里无法完成。
- 基线对照在本仓库 CI 里何时从只报告改为拦截。拦截前需要为引用 `main` 的规则启用回执，
  或把这些规则绑定到比 `main` 更窄的符号。当前一次 CLI 改动会列出 3 到 4 条仍然成立的规则。
- 最近几步做的调用边、按函数比较和回执都建立在 Python 符号和 PWS 清单上。实际在用的真实项目是 TypeScript，用的是自己的原生 Wiki。
  下一步是给 TypeScript 做符号绑定，还是让这些检查经原生 Wiki 接入生效，或者两者都不做、只保留与语言无关的功能，需要决定。
- 工作机器在首个正式 beta 发布前跟随开发中的 main，版本号不变时宿主不会自动更新，靠卸载并重新安装。
  是否先发布首个 beta 并让三个环境跟随 beta 渠道，等批准，见未完成项第 5 和第 12 项。
