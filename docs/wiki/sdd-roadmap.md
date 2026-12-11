# PWS 规格驱动开发计划

本页是计划本身：原则、需求、设计、任务。每一阶段的工作记录、试验数据和回顾不在本页，
在[计划记录](plan-history/README.md)里，由各条需求和任务链接过去。
[当前架构](architecture.md) · [已验证的版本和宿主](status.md) · [发布交接](release-approval-handoff.md)

<!-- pws:plan -->

## 0 原则

**方向。** 把 PWS 做成既有仓库的规格与证据入口：开发者和代理从任务或拟改文件出发，
找到全部责任页、有效规则、对应源码和检查；维护者看出哪些声明已经复核、哪些因为改动要重审。
项目自己的 Wiki、规范、源码和测试各自保持权威，PWS 只做入口和绑定。
完整的需求编排工具、常驻服务和迁移原生 Wiki 不在范围内。

**使用者给的判据。** 每项交付都按这几条衡量：

1. 检索要省：在大项目上，用 Wiki 找位置比通读源码花的 token 少。
2. 要胜过「先猜位置、写错、再返工」：改代码时少返工、少漏改。
3. 已有的 Wiki 按清单规范化，而不是另起一套。
4. PWS 先用在 PWS 自己身上。
5. 用历史回放做测试：在真实项目的历史提交上重放，而不是只看当前代码。

**阶段循环。** 每个阶段：先看外部做得好的项目 Wiki 和规格做法；在本仓库和真实项目副本上测
对更新和改动的适应性；交付前由另一家模型独立复审，复审通过、CI 在同一提交上通过才合入；
合入后三台工作机器（Windows、macOS、Ubuntu）上的 PWS 更新到 main；做完一个阶段后回看后面的计划；
每三个阶段回顾一次遇到的错误，做一项整体改进。回顾记录见
[计划记录](plan-history/README.md#三步回顾)。

**记录的分类。** 源码、测试和 Git 历史是原始记录。能从原始记录推出的内容（位置、调用关系、索引、报告）
绑定到原始记录并可重建；原始记录里没有的内容（取舍、被否决的方案、适用边界）作为第一手记录留在责任页。
两者不一致时以原始记录为准。

**公开仓库。** 不写本机路径、主机名、邮箱、私有会话链接、私有项目名和账户状态。
私有项目只在副本上试，名字和内容不进公开仓库。

## 1 需求

状态用 提议 → 已接受 → 已入源码 → 已部署 → 已验证；放弃的写明原因。依据指向记录或 PR。

| ID | 需求 | 验收 | 状态 | 依据 |
|---|---|---|---|---|
| R-1 | 改动前找到约束这次改动的全部规则 | WHEN 给出任务或拟改文件 THEN `find`、`query`、`context` 列出全部责任路由、规则、源码位置和下一步阅读；索引过时、有歧义、未登记各有明确结果 | 已验证 | [架构](architecture.md) · [从文件查最近的改动](plan-history/reviews-and-retrospectives.md#从文件查最近的改动) |
| R-2 | 改动后知道哪些规则要重审 | WHEN 规则绑定的正文、实现或测试变了 THEN `check --base-root` 把它列为待复核，重建索引后仍在，直到改写正文或记下回执；本仓库 CI 因此失败 | 已验证 | [#72](https://github.com/sairaisaika/projectWikiSkill/pull/72) · [#73](https://github.com/sairaisaika/projectWikiSkill/pull/73) · [让基线对照能够拦截](plan-history/reviews-and-retrospectives.md#让基线对照能够拦截先缩小绑定) |
| R-3 | 失败时知道原因和恢复办法 | WHEN 入口或检查失败 THEN 输出给出发生层、原因、下一步和复验办法；错误、未观察、证据过时、语义未知分开报告 | 已验证 | [M1 恢复试验](plan-history/milestones-m1-m4.md#m1-forward-recovery-trial) |
| R-4 | 看到插件真正加载并参与了工作 | WHEN 在一个宿主上配对试验 THEN 分开记录发现、调用、读取和答案正确率，附计数和未测原因 | 已验证 | [宿主验证记录](plan-history/release-and-hosts.md) |
| R-5 | 安装、升级、回退的版本与源码一致 | WHEN 在一台机器上安装、升级或回退 THEN 实际加载的包与同一提交生成的包逐字节一致；正式渠道发布后宿主自动跟随 | 已部署 | [发布渠道方案](release-channel-plan.md) · T-4、T-5、T-12、T-36 |
| R-6 | 数据与项目边界受使用者控制 | WHEN 在没有配置的项目或旧版项目上运行 THEN 行为与原来相同；诊断只读，执行和钩子信任要显式授权；采集默认关闭、只在本地 | 已验证 | [架构](architecture.md) |
| R-7 | 在 Wiki 正文里看懂关键关系，并能从图追到证据 | WHEN 读者看一张登记过的图 THEN 能找到图上调用对应的函数和测试；图引用的源码变了时 `check` 点名这张图，直到改图或记下回执 | 已入源码 | [图的回执](plan-history/reviews-and-retrospectives.md#图的回执) · T-7 |
| R-8 | 已有的 Wiki 能按清单规范化 | WHEN 对一个有原生 Wiki 的项目运行 `adopt` THEN 得到可审的清单草稿和缺项清单，不改原页面；页面变化后清单能跟上 | 已入源码 | [把已有的 Wiki 变成清单形态](plan-history/adoption-and-trials.md#把已有的-wiki-变成清单形态) · T-17、T-18、T-25 |
| R-9 | 检索比通读省 | WHEN 代理在大项目上回答定位题 THEN 有 Wiki 入口的会话总 token 少于没有的，答对率不降 | 已入源码 | [只读检索的成本](plan-history/adoption-and-trials.md#只读检索的成本) · T-8、T-21 |
| R-10 | 胜过猜错位置再返工 | WHEN 代理在真实项目副本上按需求改代码 THEN 有 Wiki 时返工次数和漏改的依赖处少于没有 | 已接受 | T-20 |
| R-11 | 已有唯一实现时复用而不是另写 | WHEN 改动新增与已登记唯一实现做同一件事的代码 THEN `query` 给出 REUSE，`check --base-root` 提示已有实现，只提示不拦截 | 已入源码 | [唯一实现规则](plan-history/adoption-and-trials.md#唯一实现规则) · T-22、T-23、T-24 |
| R-12 | 代理把 PWS 当作入口 | WHEN 代理在有清单的项目上接到任务 THEN 它先问 Wiki；在大项目上因此少读 | 已入源码 | [入口方式的重测](plan-history/adoption-and-trials.md#入口方式的重测) · T-16 |
| R-13 | PWS 用在自己身上 | WHEN 本仓库有改动 THEN 每个文件都有路由或登记为略过，`check --reviews --base-root` 在 CI 里拦截，开发中按任务记下 Wiki 给的位置是否够用 | 已入源码 | [本仓库自己的覆盖](plan-history/adoption-and-trials.md#本仓库自己的覆盖) · T-16 |
| R-14 | 计划按规格驱动的形态写，并配图 | WHEN 页面上有计划 THEN 需求带验收、有至少一张图、每个任务对应需求；标记过的计划由 `check` 检查 | 已入源码 | [计划章节](../../project-wiki/references/page-status.md#plan-section-requirements-design-and-tasks-on-the-owning-page) · T-26、T-27、T-33、T-35 |
| R-15 | 并行开发不被生成文件拖住 | WHEN 两个分支各自改了源码和清单 THEN 合并时生成的索引不需要手工解决冲突，推送前一条命令就能完成重建、检查和回执 | 提议 | T-28、T-34 |

## 2 设计

### 组件

```mermaid
flowchart LR
  reader["代理或工程师"] --> entry["SKILL.md / AGENTS.md 入口"]
  entry --> cli["wiki.py: find · query · context"]
  manifest["routes.json（手写清单）"] -->|build| index["route-index（生成，可重建）"]
  index --> cli
  manifest -.绑定.-> code["源码 · 测试 · Wiki 页面"]
  cli --> code
  change["一次改动"] --> check["wiki.py check --reviews --base-root"]
  base["main 的检出"] --> check
  manifest --> check
  check -->|待复核的规则和图| review["wiki.py review：回执"]
  review --> manifest
  check --> ci["CI 拦截"]
  adopt["wiki.py adopt"] -->|草稿| manifest
  native["项目原有 Wiki"] --> adopt
  manifest --> package["package_plugin.py"]
  package --> hosts["Claude Code · Codex · Claude Desktop（三台机器）"]
```

读法：实线是数据或调用的方向；虚线是清单把每条规则绑定到原始记录。只有 `routes.json` 是手写的，
索引、报告和插件包都能从原始记录重建。

### 一次改动怎样经过 PWS

```mermaid
sequenceDiagram
  participant D as 开发者或代理
  participant W as wiki.py
  participant G as Git 与 main 检出
  participant R as 复审与 CI
  D->>W: context --file 拟改文件 --history
  W-->>D: 责任路由、规则、要读的章节、最近改动
  D->>W: query "要加的东西"
  W-->>D: REUSE 已有实现（如有）
  D->>D: 改代码和 Wiki，wiki.py build
  D->>W: check --reviews --base-root main
  W->>G: 比较本次改动与 main
  W-->>D: 待复核的规则和图、没有路由的新文件、计划形态
  D->>W: review 路由 规则 --revision 提交
  D->>R: 推送；另一家模型复审，CI 运行同一个 check
  R-->>D: 通过才合入；合入后三台机器更新
```

### 决策

| ID | 决定 | 没有选的 | 原因 |
|---|---|---|---|
| D-1 | 一个手写清单加生成的索引，绑定到符号、测试和章节 | 向量库或全文索引 | 原始记录是唯一真源；索引只排序，可随时重建 |
| D-2 | 规则可以记回执；基线对照在 CI 里拦截 | 只看索引是否新鲜 | 重建索引会把没复核的规则原样带过，见 [#8](https://github.com/sairaisaika/projectWikiSkill/issues/8) |
| D-3 | 允许整个文件作为源 | 只允许符号或行 | 大项目上大量引用只写了路径 |
| D-4 | 用历史回放测试 | 只在当前代码上测 | 当前代码已按 Wiki 整理过，测不出另写和返工 |
| D-5 | 入口靠 `AGENTS.md` 里的一段，不只靠技能描述 | 只靠技能描述；提交前钩子 | 只靠描述时代理很少调用，见[入口方式的实测](plan-history/adoption-and-trials.md#入口方式的实测) |
| D-6 | 正式渠道发布前，三台机器跟随 main，用本地包卸载后重装 | 等正式渠道 | 版本号不变时宿主不更新，见 T-12 |
| D-7 | 计划写成需求、设计、任务三段并配图，用标记让 `check` 读 | 按时间顺序的阶段日志 | 日志没有验收和依赖，读者要自己拼出计划 |
| D-8 | 不做完整的规格编排，只链接项目已有的规范 | 内置需求到任务的编排 | 会与已有工具重叠，扩大适配和迁移，见[调研](plan-history/research-and-early-spec.md) |

## 3 任务

任务编号沿用原「未完成项」的编号：T-1 到 T-25 是原第 1 到 25 项。完成的任务保留一行和依据，
详细过程在记录页。

| ID | 结果 | 需求 | 依赖 | 状态 | 依据 | 还缺 |
|---|---|---|---|---|---|---|
| T-1 | 图可以记回执，基线对照承认有效的图回执 | R-7 | 无 | 已验证 | [#69](https://github.com/sairaisaika/projectWikiSkill/pull/69) · [图的回执](plan-history/reviews-and-retrospectives.md#图的回执) | 本仓库的 Wiki 还没有登记的图，真实内容上的使用归入 T-9 |
| T-2 | 本仓库 CI 的基线对照失败即拦截 | R-2、R-13 | 无 | 已验证 | [#72](https://github.com/sairaisaika/projectWikiSkill/pull/72) · [#73](https://github.com/sairaisaika/projectWikiSkill/pull/73) | 四条引用其他脚本 `main` 的规则没有改绑 |
| T-3 | 过期点名覆盖「规则 id 重复且重复项在前」 | R-2 | 无 | 已验证 | [#68](https://github.com/sairaisaika/projectWikiSkill/pull/68) | — |
| T-4 | 三台机器实际加载的 PWS 与 main 生成的包一致 | R-5 | 每次合入 | 已部署 | 每次合入后核对，最近一次见 PR 记录 | 真实新会话的验证没有覆盖全部机器 |
| T-5 | 正式 beta 和 stable 发布 | R-5 | 使用者批准 | 提议 | [发布交接](release-approval-handoff.md) | 等批准 |
| T-6 | 路线图进入 main | R-13 | 无 | 已验证 | 2026-12-09 进入 main | — |
| T-7 | M4-W 的里程碑依赖图通过读者验证 | R-7 | 无 | 已入源码 | [里程碑图的读者验证](plan-history/reviews-and-retrospectives.md#里程碑图的读者验证) | 人类读者作答 |
| T-8 | 在基线有余量的任务上测出阅读成本 | R-9 | T-21、T-15 | 已入源码 | [只读检索的成本](plan-history/adoption-and-trials.md#只读检索的成本) · [大项目上的入口实测](plan-history/adoption-and-trials.md#大项目上的入口实测) | 基线会答错的任务没有出现 |
| T-9 | 本仓库以外的真实项目用过调用边、过期点名和基线对照 | R-2、R-8 | 无 | 已验证 | [真实项目上的一次回放](plan-history/reviews-and-retrospectives.md#真实项目上的一次回放) | 只在副本上；TypeScript 项目用不到，见未决决策 |
| T-10 | 被引用函数依赖的常量或辅助函数变了也能看到 | R-2 | 无 | 已接受 | 契约里写明的局限 | 未开始 |
| T-11 | 从拟改文件查到最近改动它的提交和原因 | R-1 | 无 | 已验证 | [#76](https://github.com/sairaisaika/projectWikiSkill/pull/76) · [从文件查最近的改动](plan-history/reviews-and-retrospectives.md#从文件查最近的改动) | — |
| T-12 | 版本号不变时三台机器也能拿到新内容 | R-5 | T-5 | 已验证 | [发布渠道方案](release-channel-plan.md#receive-updates-by-host) | T-5 发布后把三台机器切到渠道 |
| T-13 | 技能很多时 Codex 仍能发现和调用 PWS | R-4 | 无 | 提议 | 一次启动日志里的警告 | 未验证 |
| T-14 | 新增代码没有路由时提示 | R-2、R-13 | 无 | 已验证 | [改动新增的代码没有路由时的提示](plan-history/adoption-and-trials.md#改动新增的代码没有路由时的提示) | 已有文件里新增的函数看不到 |
| T-15 | 没有命中名字时列出未核实的候选 | R-1 | 无 | 已入源码 | [没有命中名字时的未核实候选](plan-history/adoption-and-trials.md#没有命中名字时的未核实候选) | 同义词问法；审计里指出没有业务词别名的路由 |
| T-16 | 代理把 PWS 当作主要入口，并在本仓库开发中记录使用 | R-12、R-13 | 无 | 已入源码 | [入口方式的重测](plan-history/adoption-and-trials.md#入口方式的重测) · [大项目上的入口实测](plan-history/adoption-and-trials.md#大项目上的入口实测) | 本仓库开发中逐项记录 Wiki 给的位置是否够用、之后又读了几个文件 |
| T-17 | 只写了路径的引用可以绑定为整个文件 | R-8 | 无 | 已验证 | [整个文件作为源](plan-history/adoption-and-trials.md#整个文件作为源) | — |
| T-18 | 派生清单在页面变化后跟上；有意略过的路径可登记 | R-8 | 无 | 已入源码 | [页面变了以后清单跟上](plan-history/adoption-and-trials.md#页面变了以后清单跟上) | 页面不再绑定的源、改名的章节；`check` 不报告未使用的略过条目 |
| T-19 | 大型项目是否改用清单形态 | R-8 | T-18、T-25、使用者决定 | 提议 | [把已有的 Wiki 变成清单形态](plan-history/adoption-and-trials.md#把已有的-wiki-变成清单形态) | 等使用者决定 |
| T-20 | 测出「猜错位置再返工」的开销和只有 Wiki 才有的内容的价值 | R-10 | T-22、T-23、T-16 | 已接受 | [大项目上的入口实测](plan-history/adoption-and-trials.md#大项目上的入口实测) | 未开始；先要为被测路由写下规则 |
| T-21 | `find`、`query`、`context` 在大清单上 1 秒内返回，并有短输出 | R-9 | 无 | 已入源码 | [一次调用里每个文件只读一次](plan-history/adoption-and-trials.md#一次调用里每个文件只读一次) | 用新题让代理复测读取量 |
| T-22 | 测出该复用时另写一份的情况 | R-11 | 无 | 已入源码 | [历史回放](plan-history/adoption-and-trials.md#历史回放) | 案例少、每格次数少 |
| T-23 | 清单支持唯一实现的复用规则，`adopt` 提出候选 | R-11 | 无 | 已入源码 | [唯一实现规则](plan-history/adoption-and-trials.md#唯一实现规则) | 候选批量生成的规则排不进前 3 |
| T-24 | 新增与唯一实现同类的代码时提示 | R-11 | T-23 | 已入源码 | [新写了同类实现时的提示](plan-history/adoption-and-trials.md#新写了同类实现时的提示) | 换了名字的副本提示不到；规则多时的误报没有逐条核对 |
| T-25 | 只在索引页面上被提到的文件有归属，或记下不做的依据 | R-8 | T-17、T-22 | 已接受 | [第七次三步回顾](plan-history/reviews-and-retrospectives.md#第七次三步回顾) | 未开始 |
| T-26 | 计划章节的形态写进技能指南，`check` 读标记过的计划 | R-14 | 无 | 已入源码 | [#97](https://github.com/sairaisaika/projectWikiSkill/pull/97) | 合入后三台机器同步 |
| T-27 | 本计划改成需求、设计、任务三段并配图，阶段记录移到记录页 | R-14 | T-26 | 已入源码 | 本页和 [计划记录](plan-history/README.md) | 合入后由 `check` 在 CI 里检查 |
| T-28 | 并行的改动不在生成的索引上冲突；推送前一条命令完成 build、check、测试和回执 | R-15 | 无 | 提议 | 一次改动里 `route-index.json` 有 205 处行号；本轮多个 PR 在它上面冲突 | 未开始。验收：两个分支各改不同的源页后合并，生成文件没有冲突，`check` 直接通过；新克隆里只跑那一条命令，结论与 CI 相同。先比较两种做法：行号不进提交（只留在本地缓存），或在清单里声明哪些文件是生成物、用合并驱动在合并时重建（也可用于下游项目自己生成的页面） |
| T-29 | 索引过期时查询仍给出位置并标明过期，`check` 照旧失败 | R-1、R-3 | 无 | 提议 | 索引过期时 `context`、`find` 只回答不可用 | 未开始。要先决定与规则 `stale-fails-no-repair` 的边界：只放宽查询，不放宽 `check`。另一做法是按路由算新鲜度：一个源文件变了，只让引用它的路由过期，改一个无关页面后其他路由照常回答 |
| T-30 | 未登记的检查覆盖文档文件，并按文件类型说明 | R-13 | 无 | 提议 | `docs/` 顶层 5 个旧计划文件 `context --file` 都是 UNREGISTERED，而 `adopt` 的 `code-covered` 是 0，因为它只数代码 | 未开始。5 个旧计划文件同时要决定是并入计划记录还是登记为略过 |
| T-31 | 输入先规范化，部分失败时返回部分结果 | R-3 | 无 | 提议 | `review --revision` 不接受大写或短的提交号；`context --file` 把 `path:line` 和末尾带斜杠的目录当作未登记的文件 | 未开始。浅克隆里一个错误让整次 `context` 失败的说法还没有复现 |
| T-32 | `check` 报告两个路由共用的别名和没有代码支撑的关联 | R-1 | 无 | 提议 | 本仓库和公开 fixture 里现在没有共用的别名；建议来自旁观会话的记录，没有在仓库里复现 | 未开始，优先级低 |
| T-33 | 计划的验证依据带结构化的种类（实测、截图、只有测试、没有），计划页有长度上限 | R-14 | T-26 | 提议 | 现在的依据列是自由文本 | 未开始 |
| T-34 | `build` 先写临时文件再整体替换，中途中断或并发读取时不出现半个索引 | R-15 | 无 | 提议 | 现在两个索引文件逐个直接写入。#97 的一次自检退出 1 是因为套件运行时改了 `wiki.py`，那是索引确实过期，靠每次套件在单独的工作树里运行解决，原子写入解决的是另一种情况 | 未开始，优先级低 |
| T-35 | `check` 或 `status` 列出验证欠账：已入源码、已部署但还没验证的任务，按依据种类和停留时间分组；需要维护者亲手验证的项目单列，写明验证什么、在哪里、通过是什么样 | R-14 | T-33 | 提议 | 状态列已有六个值，但没有地方汇总还没验证的行，会话常在测试通过后停下 | 未开始。停留时间需要 T-33 的结构化依据带日期 |
| T-36 | `pws-sync --check` 把下游对已安装技能的本地改动列为上游候选，供评估是否吸收 | R-5 | 无 | 提议 | 下游项目曾在本地修补技能行为，修法没有回到本仓库 | 未开始。验收：在一个改过技能文件的下游副本上运行，改动出现在候选清单里 |

### 里程碑

```mermaid
flowchart TB
  T26["T-26 计划形态与检查"] --> T27["T-27 本计划改成规格驱动形态"]
  T22["T-22 复用的历史回放"] --> T20["T-20 猜错再返工的开销"]
  T23["T-23 唯一实现规则"] --> T20
  T16["T-16 代理把 PWS 当入口"] --> T20
  T21["T-21 检索输出更短更快"] --> T8["T-8 阅读成本"]
  T15["T-15 没有命中名字时的候选"] --> T8
  T17["T-17 整个文件作为源"] --> T25["T-25 只在索引页上的文件"]
  T18["T-18 清单跟上页面"] --> T19["T-19 大项目是否改用清单（使用者决定）"]
  T25 --> T19
  T5["T-5 正式 beta / stable（等批准）"] --> T12["T-12 三台机器切到渠道"]
  T4["T-4 三台机器跟上 main"] -.T-5 发布后改为跟随渠道.-> T12
  T26 --> T33["T-33 依据种类与页长上限"]
  T33 --> T35["T-35 验证欠账视图"]
  T7["T-7 里程碑图的人类读者"]
  T28["T-28 索引不在合并时冲突"]
  T29["T-29 索引过期时降级"]
  T30["T-30 文档文件的未登记检查"]
  T31["T-31 输入规范化"]
  T32["T-32 别名冲突"]
  T34["T-34 原子写入索引"]
  T36["T-36 下游改动的上游候选"]
  T10["T-10 依赖的常量变了看不到"]
  T13["T-13 Codex 技能列表超预算"]
```

读法：实线从前置指向依赖它的任务；虚线标的是发生某个变化后要复查的地方，箭头从变化的一方指向复查的一方。
没有连线的任务可以随时并行做。

<!-- /pws:plan -->

## 4 未决决策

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

## 5 记录

| 记录页 | 内容 |
|---|---|
| [调研和最初的规格](plan-history/research-and-early-spec.md) | 外部做法对照、最初的 SDD-01 到 SDD-07、第一个切片和交付顺序 |
| [复核、图和三步回顾](plan-history/reviews-and-retrospectives.md) | 阶段收尾规则、旧的里程碑图、规则和图的复核信号、回执、七次三步回顾 |
| [M1 到 M4 的里程碑记录](plan-history/milestones-m1-m4.md) | 观察台、宿主安装与更新、规则复核和上下文的试验 |
| [原生文档的生命周期](plan-history/native-documentation-lifecycle.md) | 外部原生文档的接入与回退 |
| [发布与宿主验证](plan-history/release-and-hosts.md) | 预览、渠道、三台宿主的安装、更新和回退验证 |
| [清单形态与试验](plan-history/adoption-and-trials.md) | 已有 Wiki 规范化、历史回放、复用、入口实测、检索成本 |
