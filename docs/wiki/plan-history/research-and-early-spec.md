# 调研和最初的规格

2026-12-01 到 2026-12-10 路线图的开头部分，原样移出。现行的需求、设计和任务见[计划](../sdd-roadmap.md)。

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
观察台继续沿用[真实任务需求检查](../architecture.md#validate-demand-before-implementation)。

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
 [#8](https://github.com/sairaisaika/projectWikiSkill/issues/8) · [基线复现记录](../../../evals/reports/sdd-baseline-20261201.md)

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
| SDD-07 | 在 Wiki 正文看懂关键关系，并能从图追到工程证据 | 按 [M4-W](reviews-and-retrospectives.md#m4-w-wiki-diagram-authoring) 验收一张已有时序图。人和 agent 能找到调用处、函数和测试，报告分开记录布局缺陷、绑定失效和行为待复核。试点通过后再用同样的方法验证里程碑图。 |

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
[改动后的规则与图复核信号](reviews-and-retrospectives.md#改动后的规则与图复核信号)处理到可见，第三条靠接手时回到原始记录核对。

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
| 4 | Wiki 正文图表、可选查看器和按需本地服务 | 正文图表先按 [M4-W](reviews-and-retrospectives.md#m4-w-wiki-diagram-authoring) 验收，可与现有评审需求验证并行。查看器与服务仍以真实评审中的阻塞为依据，已有 CLI 或报告足以完成时优先改它们。 |
