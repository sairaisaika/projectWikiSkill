# PWS 0.2.40 合入与验收交接

## 验收规格

原演练以 #46 为整合入口，#47–#51 为后续变更。记录每个 PR 的实时
head、目标和预览树。在隔离仓从当前 main 依序创建合并提交，验证每个
中间状态的文件树等同于对应的已审候选，并确认最终包含各来源 PR 的
确切提交。用一次压缩合并作对照，检查树相等是否足以保留来源祖先关系。

首版审批需要分别看到 PR head、预览、实际 main 和产物身份。以本地模拟
的 main 重新打包，对照 #51 预览 ZIP 和回执。初次 beta、当前 beta 读取、
stable 晋级、版本冲突拒绝和回退均使用隔离 Git 目录及已验证副本。任何
树偏差、来源变化或通道身份变化都必须留下可复验的证据。

参照 Kubernetes 的版本化文档流程，把同一候选的功能、成熟度与文档归到
同一发布记录。参照 GitHub 的分层合入顺序，逐层确认目标对应的审查和 CI。
当前 PR 用普通 base/head 关系叠放。实际启用 GitHub 原生 Stack 需要另有
明确证据。
[Kubernetes 版本化文档](https://kubernetes.io/docs/contribute/new-content/new-features/)
· [GitHub 分层合入](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-stacked-pull-requests)

## 演练结果

隔离仓以实际远端 `main` 的 `2fbe0d1239c7c02d731f335eb56773dd686894fd` 为起点。#46–#51 目前均为草稿，每项
在原 base 上均为 14 项检查通过、2 项发布跳过。最后的候选包含
37 个现有草稿的确切 head，包含 #5、#9、#15。#18 的本地资源账本不在
这批候选中。#5 单独对当前 main 的合入状态为 DIRTY，#46 已纳入其
当前 head 和所需整合。处理单项 PR 前仍需核对其最新状态。

七层的 head、原 base、原预览和预期树见[逐层 pins](#当前逐层批准所用的原始-pins)。

隔离仓按顺序使用六个合并提交。每一步的文件树与对应 GitHub 原预览
一致。末端为 `da8e6a851d915b37c7d662f0636f60b4ba93cef5`，只存在于演练仓；
最终完整树为 `36c66f05422affa77eb2cb1e0d24f2e373444d42`。反向逐步 revert 将文件树恢复到
当前 main。压缩合并也产生同一最终树，但 #51 原 head 不在它的祖先
链上。这一反例支持用普通合并提交保留已审来源与逐层对照关系。

| 发布证据 | #51 GitHub 原预览 | 隔离仓合入末端 |
| --- | --- | --- |
| 源提交 | `ca19f4d48f29485f1f195ca73be04723e19d5ac4` | `da8e6a851d915b37c7d662f0636f60b4ba93cef5` |
| ZIP SHA-256 | `b0eaa9db47b0764f3a0ec75e65db75173d7e0e2cefa5d6353993e3da65ab0de1` | 同一字节 |
| 发布回执 SHA-256 | `7df9ee5bbd023e7fb53a4119e6dfd3727ddb517b3a7b15b0d2e111be328717d1` | `38d7407d91dbd8717963c58afe560dda53f9c37dcd509c85b4a641d6952d801a` |
| CI | GitHub 原预览矩阵及打包通过 | 隔离仓重建和宿主验证 |

用 #51 原回执检查隔离仓合入末端的包时被拒绝，绑定末端提交的回执
通过。生产审批应绑定实际合入最终 `main` 的 push CI 和产物。演练的
ZIP 及回执只用于复验这一差异。
[最终预览 CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47303899619)

在无远端的 Git 历史里，验证同一个候选的 beta、stable Catalog 和
归档包后，空历史给出 `beta_ready`，提前要求 stable 会被拒绝。将
隔离 beta 读回并明确选择该提交后，同一候选给出
`promotion_ready`。建立隔离 stable 后重跑返回 `unchanged`。
规划命令本身每次都保持 refs 一致。 以 #51 原预览作为已保留 beta 作对照时，
规划器拒绝用同为 0.2.40 的新提交替换它，尽管两个 ZIP 完全相同。

| 工作机器 | 隔离 CLI 版本切换 | Wiki 持续性及回退 |
| --- | --- | --- |
| Windows Python 3.13.1 | 0.2.39 → 0.2.40 → 0.2.39 | 通过 |
| macOS Python 3.13.14 | 0.2.39 → 0.2.40 → 0.2.39 | 通过 |
| Ubuntu Python 3.14.4 | 0.2.39 → 0.2.40 → 0.2.39 | 通过 |

三台机器的独立 CLI 都定位到 `docs/wiki/interfaces.md#public-api`，
回退后逐个文件的字节与先前快照一致。只改 Wiki 的行为叙述时，
结构检查仍为 green，已保存上下文则进入历史状态。恢复文件后，
上下文重新通过当前性检查，整个 Wiki fixture 的字节也恢复。结构
检查无法判定叙述的语义准确性。变更后先看保存上下文的当前性，再结合
源码和测试人工复核，并重新采集。三台机器的 Claude 用户级注册和已装
清单均报告 0.2.39，默认会话仍需要单独验收。

## 两个候选终点

两条路径共享 #46–#51，**候选范围尚未选定**。如批准纳入 #52，按第七层
单独核对。#52 的差异限于观察台实现、相应测试、Wiki 说明和两份生成索引。
两套隔离末端都包含本轮查询所得的 #5、#9、#15 最新 head，均未包含 #18。

| 选择 | 原预览及 CI | 原预览和隔离末端的共同树 | 托管 ZIP SHA-256 | 托管发布回执 SHA-256 |
| --- | --- | --- | --- | --- |
| #46–#51 | [原 #51 CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47303899619) · `ca19f4d48f29485f1f195ca73be04723e19d5ac4` | `36c66f05422affa77eb2cb1e0d24f2e373444d42` | `b0eaa9db47b0764f3a0ec75e65db75173d7e0e2cefa5d6353993e3da65ab0de1` | `7df9ee5bbd023e7fb53a4119e6dfd3727ddb517b3a7b15b0d2e111be328717d1` |
| #46–#52 | [原 #52 CI](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47312670993) · `7c7c86617179ab478d022ae9dd94aa8e2a73dd5c` | `6b749653a1aa6fe48c92c8d35bcf05a15224153a` | `cab9a4faddf8a19f92ffb1b74205403dc229c02e3bce917ed0da986bfc155456` | `f65687b6a04d0a580986a9c6d6f0ff84c31a927667d9d3732d718e5eec0a8969` |

[#52](https://github.com/sairaisaika/projectWikiSkill/pull/52) 的 head 是
`d41d6d13c51485ddd76ba60021ee5910a1be4208`，原 base 是 #51 的
`0061db31432110981a646a20797db684767234af`。本轮七层普通合入重新
核对了远端 main、各层 head、base 和预览的两位父提交。每一步的完整树
与对应原预览一致。七个 head 都在末端祖先链里。各层的 head 和原预览
CI 合计 14 项通过、2 项发布跳过。

从 GitHub 下载两个预览归档，分别重建两个隔离末端。各自的 ZIP 与托管
预览逐字节相同，发布和两条 Catalog 回执按各自的提交重新校验。托管
预览的 Catalog 回执搭配对应隔离末端的包时，规划器拒绝混用。
反向撤销 #52 后，文件树和 ZIP 恢复到 #51 的字节。撤销提交仍包含
#52 的 head 祖先，且回执绑定到新提交。再撤销其余六层，文件树
恢复到原 main。

两个独立的临时接收仓分别为所选终点给出 `beta_ready`、匹配 beta
读回的 `unchanged` 和同产物 stable 晋级的 `promotion_ready`。
任一终点的 beta 历史都会拒绝另一个终点的 0.2.40，beta 更新和
stable 晋级都拒绝。恢复 #51 字节的撤销提交也不能以同版本替换
已保留的 #51 beta。规划器检查前后的本地 refs 完全一致。

### 当前逐层批准所用的原始 pins

| PR | 原 base commit | 锁定 head | 原 GitHub 预览 | 共同完整树 |
| --- | --- | --- | --- | --- |
| [#46](https://github.com/sairaisaika/projectWikiSkill/pull/46) | `2fbe0d1239c7c02d731f335eb56773dd686894fd` | `5d1fbc533f6ee3c5b11d0111e38dbae7883a5517` | `efe87ba6df7d6137ba08e5763eca7a1d8919bf9e` | `d9504180b0910352bc8deaa02aeda997a17bfb3b` |
| [#47](https://github.com/sairaisaika/projectWikiSkill/pull/47) | `5d1fbc533f6ee3c5b11d0111e38dbae7883a5517` | `e37a16399ce708fc1da4e7401a72d889f14696a8` | `eeffe6e8729d09e3439c23a912965631868f6e75` | `bd6434e774094e3e8820d547dc2f26302a926d5c` |
| [#48](https://github.com/sairaisaika/projectWikiSkill/pull/48) | `e37a16399ce708fc1da4e7401a72d889f14696a8` | `4b66258f070fce858e5534f9a2af6607de4614ee` | `47daddd71b719e48c3fefeec7de9a2db8b96807a` | `2518ee6b693a58a3d2b6652a0872cc0586aecab6` |
| [#49](https://github.com/sairaisaika/projectWikiSkill/pull/49) | `4b66258f070fce858e5534f9a2af6607de4614ee` | `743373b38255305356f94f6aa432f9799cfe3324` | `767e1cac4380a94b27a59abeb0fb961479c90058` | `a05227e23780051a203df1d64b1df67d8e8e59fa` |
| [#50](https://github.com/sairaisaika/projectWikiSkill/pull/50) | `743373b38255305356f94f6aa432f9799cfe3324` | `9fa480df3de867d9bcfbe7e2876e687e9e1a7280` | `30bfd79a64d9b59df04dc86cf00b2648f39b6319` | `45975337aac6efb5146a6f656a38f8aa35ad20db` |
| [#51](https://github.com/sairaisaika/projectWikiSkill/pull/51) | `9fa480df3de867d9bcfbe7e2876e687e9e1a7280` | `0061db31432110981a646a20797db684767234af` | `ca19f4d48f29485f1f195ca73be04723e19d5ac4` | `36c66f05422affa77eb2cb1e0d24f2e373444d42` |
| [#52](https://github.com/sairaisaika/projectWikiSkill/pull/52) | `0061db31432110981a646a20797db684767234af` | `d41d6d13c51485ddd76ba60021ee5910a1be4208` | `7c7c86617179ab478d022ae9dd94aa8e2a73dd5c` | `6b749653a1aa6fe48c92c8d35bcf05a15224153a` |

共同批准范围包括尚不在实际 main 祖先链中的 #5 `912b656c32871d977f7bd5bf3dd7f1093b77dc8b`、
#9 `63e8cb1bd7a042a3eef85e4e4c345fb8806a873e` 和 #15 `9a45c03900d86c7c511af1fcbd94de1623aaa467`。
三个 head 都在两条模拟整合路径中。上表的旧 base 用于复验原预览。
正式重设目标后，以读回的新 base 和新预览做下一层审核。

### 公开仓卫生与产物范围

[公开仓与分发包卫生记录](plan-history/native-documentation-lifecycle.md#public-repository-and-distribution-hygiene-checkpoint)
核对了两个精确候选的 ZIP、四份目录、当前 Git 树和公开可达历史。当前
树和包在已执行规则下没有确认的凭据或原始会话文件。历史中一处本机
路径已从当前文件删除，但旧 blob 仍然可达。发布审批记录分别保留产物
和源码身份、当前内容卫生与历史残留三个结论。GitHub 零告警是当前账号
可见的工具状态。

后续路径专项审计在 `main` 的旧报告确认三处本机测试日志位置。
[#56](https://github.com/sairaisaika/projectWikiSkill/pull/56) 的候选树已清理，两个
旧发行候选的本地组合重建得到各自原 ZIP。若 #56 先进入 `main`，用变化后的基点
重新核对精确预览和回执。历史对象仍可读。
[路径专项验收](plan-history/native-documentation-lifecycle.md#remove-machine-local-log-locations-from-the-published-report)
最新公开镜像复查在 48 个开放 PR 中找到 47 个继承同一报告。#56 的 head
和 GitHub 合入预览树均已移除这三处，PR 的六个作业均检出 e3e25d7 并通过。
更早的一处卫生发现在当前文件中已清理。
[公开分支和历史复查](plan-history/release-and-hosts.md#rescan-public-git-history-and-open-prs-for-machine-paths)

最新导航候选与 #56 的组合在本地矩阵发现 Windows 3.10 长路径下的文本预算
回归。修正后的组合树需要独立的三平台回归、新 ZIP 和绑定来源提交的回执。
原两个发布候选的托管 CI 仍各自对应自己的树。
[组合树与同包不同回执的验收](plan-history/native-documentation-lifecycle.md#validate-the-exact-integration-tree-on-all-three-platforms)

修正后的验证分支固定在 `ca8cbea`，组合树为 `79cf6f6`。这一轮只验证
依赖齐全的导航与诊断候选。若正式选择它，重新锁定合入范围、真实目标、
合入 SHA 和对应回执，并重做所选版本的宿主验收。
[托管预览与宿主诊断](plan-history/native-documentation-lifecycle.md#verify-the-candidate-on-its-hosted-push-sha)

应用导航修正的草稿 [#58](https://github.com/sairaisaika/projectWikiSkill/pull/58)
直接叠在 #55 上。#56 的清理独立审查。发布范围若纳入这两项，先按所选顺序
锁定两者和依赖在当前 main 上的真实合入，再从那个提交读取回执。
演练从当前 main 顺序整合 #46–#55 和 #58，十一处树与各自的远端预览一致。
#56 放在两端所得的最终树一致，合入提交和回执不同。
[草稿边界与实测](plan-history/native-documentation-lifecycle.md#check-the-actual-navigation-pr-and-a-live-wrong-section)

最新 #59 与 #56 的两种组合顺序得到相同源码树和 ZIP，各自的发布回执不同。
演练提交的谱系包含当前 44 个开放 PR 的 head，包括 #9 和 #15。批准范围需
覆盖完整依赖栈。
实际渠道 CLI 已验证首个 beta 的准备结果、同回执重试和同版本异源拒绝。
验证分支 `60b714e` 的六项托管矩阵和候选构建已通过。下载的 110 个文件
与本地重建一致。 [托管组合验收](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47390680253/attempts/2)
先选定正式合入提交并读回其 CI 回执，再把同一身份用于 beta 和 stable。
如果该版本已在渠道以另一来源登记，换用新版本并重验。工作环境验收还需确认
实际来源和单一宿主归属。 [精确组合与渠道演练](plan-history/release-and-hosts.md#verify-hygiene-and-doctor-together-before-choosing-a-release-identity)
· [三阶段横查](plan-history/release-and-hosts.md#review-the-three-latest-evidence-boundaries)

[#57](https://github.com/sairaisaika/projectWikiSkill/pull/57) 单独对当前 `main`
的精确预览通过 CI。与 #51、#52 和 #55 的预览组合时，`CHANGELOG.md`
需要解决冲突。#51 和 #52 的本地重建均因随包交付的 Skill 指南变更产生
新 ZIP。若纳入 #57，重新确认范围、CI、产物和回执。
[Runbook 入口复核](plan-history/native-documentation-lifecycle.md#review-operational-artifact-and-runbook-consumers-against-the-current-guide)

判断时以实际对象为准。文件归属以当前输入和 owner 摘要为证，单看分页
状态会漏证据。发布批准绑定提交、回执和 CI，回退树及 ZIP 相同仍可能
是另一提交。仓库卫生覆盖的 refs、当前树和归档各自有范围，目前的
产物结论不替代历史问题的单独处置。

[PR #62](https://github.com/sairaisaika/projectWikiSkill/pull/62) 修复 Windows 测试
进程丢掉空 Git 配置的反例。它只改测试，可独立审查。把 #62 与 0.2.41
本地组合后，ZIP 字节相同，新源码的发布和渠道回执均需生成，旧回执会被拒绝。
[测试反例与组合证据](plan-history/release-and-hosts.md#keep-native-peer-selection-regression-independent-of-the-windows-process-environment)

#62 的分支 push 作业曾有一项在执行步骤前被取消。定向重跑仍检出 c1145a4，
现在分支 push 和精确合入预览各六项通过。规则交接另做了四个登录只读会话，
能区分路由更新、行为修复、待审回执及已提交回执。正式验收需让使用者
分别拿到当前源码的规则复审记录和实际测试结果。
[分支重跑](https://github.com/sairaisaika/projectWikiSkill/actions/runs/47429083296/attempts/2)
[规则复审与交接验收](plan-history/release-and-hosts.md#distinguish-refreshed-navigation-repaired-behavior-and-current-rule-review)

三台机器的日常入口已只读复核。Windows 默认缓存没有验过的 0.2.41，macOS
和 Ubuntu 的独立 Skill 字节与候选不同，Claude 还分别存在目标清单缺失的
旧记录。正式更新仍以批准的渠道和使用范围为准。
[三端日常入口盘点](plan-history/release-and-hosts.md#check-default-host-inventory-against-the-isolated-0241-candidate)

Ubuntu 的登录 Claude Code 已从隔离的本地目录市场原生选中 0.2.41，并实际
调用同一目录的 Skill。源码变化时，真实会话中的包内命令返回 stale_index。
加严为双层 Shell 隔离后，已复现无 PWS 时也无法启动 Python，真实会话仍能
读 Wiki 和源码。正式环境先核对实际加载来源和只读 Shell，再记录包内命令结果。
[Ubuntu 原生登录验收](plan-history/release-and-hosts.md#qualify-authenticated-claude-code-with-the-native-0241-catalog)

### 扩展至 #62 的 0.2.41 演练

两种顺序各用 16 个原 PR head 作第二父提交。#56 可在最前或跟在 #61 后，
然后纳入 #62，并单独审查两个清单版本值和两处生成索引指纹。基点是
`2fbe0d1`，模拟终点 `abc671b` 和 `184762f` 的完整树同为 `de4b5a4`。
Windows、macOS、Ubuntu 重建得到相同的已验 ZIP 和各自来源绑定的回执。
同版本异源替换已在隔离接收仓被拒绝。

这两个终点的合入范围是 **47 个开放 PR head**。直接步骤是 #46–#56、
#58–#62，继承的 head 是 #5、#6、#9、#15 和 #19–#45。#14 已在当前 main。
#18、#57 在范围之外。GitHub 可能把随栈进入 main 的 PR 标为已合入，
因此批准范围同时覆盖直接和继承的 head。
[GitHub 间接合入规则](https://docs.github.com/en/pull-requests/reference/pull-request-merges#indirect-merges)

Claude 复核后已扫描将进入 main 的 149 个提交及 494 个 blob。快照中
有 4 个 blob 未见于已读取的公开 refs，唯一的路径命中属于合成测试。
这次产物和提交范围内没有确认的实际本机路径。旧日志由 #56 清理，
更早的一处卫生发现没有变化。照现有审批流程核对正式合入范围及
版本改动，写入后用实际 main 的 CI、包和回执推进 beta。
[原父提交、卫生和渠道证据](plan-history/release-and-hosts.md#verify-the-0241-release-against-original-pr-parents)
· Claude 复核（私有会话，未链接）

**当前候选待修正后接续。** 深目录 Windows 测试让旧候选的短文本超出
同题完整 JSON 的字节数。本地修正 `abd32d3` 的结果是 3,213 对 6,347，
并在真实 ZIP 上验了长 Unicode 翻页和旧游标拒绝。修正改变了包字节。
正式合入时将三文件修复纳入范围并重新核对实际树、CI 和回执。
[Windows 反例、修正和包验收](plan-history/release-and-hosts.md#keep-narrow-packet-text-usable-on-deeper-windows-checkouts)

### 修正版的 Ubuntu 原生升降级

登录 Claude Code 2.1.336 在隔离配置中，从同一个本地 Git 市场装入
0.2.40，显式升级到 `ef61c2e` 的 0.2.41，再回到原 0.2.40 回执。
三步的市场提交、37 个目录文件、安装包和操作者读取均匹配。升级后的
登录会话实际展开了匹配缓存的 Skill，运行内置路由，读到两个并列 owner。
回退后的新会话只选中 0.2.40，仍能读到两份 Wiki。再次升级后用合成源码
复现 `stale_index`，模型据此暂停当前 owner 判断。已核对新 ZIP 的 32 个
文件与目录市场和实际加载的缓存逐字节一致。
[原生升降级验收](plan-history/release-and-hosts.md#verify-the-corrected-package-in-an-authenticated-native-update-cycle)

### 修正版的 Windows 市场与登录读取证据

隔离的 Codex CLI 0.174.0 通过本地 Git 市场装入 0.2.40，显式升级到
`ef61c2e` 的 0.2.41 并回退到原回执。原生市场和缓存分别核对了 37 个
目录文件和 32 个 ZIP 成员。脚本化只读会话验证了原生 Skill 定位和两份
Wiki 的读取。另一个登录会话按明确路径读取同一个已验缓存、运行内置
路由并完成同题。该次登录读取未启用原生插件发现。后续本地同会话已验收，
正式投放仍需验收用户从实际渠道的安装、更新和回退。
[Windows 证据与边界](plan-history/release-and-hosts.md#verify-windows-native-loading-and-authenticated-access-to-the-corrected-cache)

### 修正版的 macOS 原生市场与登录会话

macOS Codex CLI 0.154.0 用隔离 Git 市场装入 0.2.40，显式升级到
`ef61c2e` 的 0.2.41 后回到原回执。升级后的同一个登录会话从原生市场
缓存读取已验证的 Skill，实际调用路由并使用两份 owner Wiki。题目没有给
安装路径。37 个目录文件、32 个 ZIP 成员和安装回执均已核对。操作者另
确认源码改变触发 `stale_index`，恢复字节后恢复原路由。
[macOS 验收记录](plan-history/release-and-hosts.md#verify-the-corrected-package-in-authenticated-macos-codex)

回退后的登录会话实际加载 0.2.40，仍能从包内工具定位并阅读两份 Wiki。
单独受控更改源码后，0.2.41 模型会话收到过时拒绝，把旧索引中的记录标为
候选，暂停当前 owner 结论。一条完全不提工具的题也触发了原生缓存调用。
三宿主本地证据见横查，正式渠道仍待验收。 [三宿主证据与下一里程碑](plan-history/release-and-hosts.md#review-three-host-acceptance-and-the-release-milestones)

### Windows 同会话缺口已补齐

同一个 Windows Codex 登录进程选中隔离市场的 `ef61c2e` 原生缓存。
不提 PWS 或路径的题里，模型实际调用包内工具，读了两份并列 owner 的
Wiki，并答对 `None` 与空列表。合成 MXC 对照验证了允许读和拒绝写。
凭据临时链接在模型开始前移除，默认账户文件和配置指纹匹配。
[Windows 同会话验收](plan-history/release-and-hosts.md#verify-windows-native-discovery-in-the-same-authenticated-session)

### 保留 #15 独立审查的发行选项

扩展候选 `ef61c2e` 含 47 个开放 PR 的 head，#15 通过 #45 进入
#46 的合并谱系。沿现有发行线另行演练，候选 `5ac39fb` 只包含 #5、
#19、#20、#23、#25、#26、#27、#28、#30、#56、#62。这个选项保留
`query` 和 `prepare`，可继续单独审查 #9、#15 和观察台。

三台机器从同一提交重建了相同 ZIP，校验发布回执和两份市场回执。
隔离的 Ubuntu Claude Code、macOS Codex 和 Windows Codex 通过首次安装、
升级、登录模型调用包内查询、读取实际 Wiki 和回退。Windows 和 macOS 的
Claude Code CLI 也通过同包的原生安装、升级、查询和回退。两处 Claude CLI
均未登录，登录模型实际使用仍标未验证。以实际合入后的 main 和托管 CI
重新锁定回执。 [宿主矩阵和三阶段横查](plan-history/release-and-hosts.md#qualify-the-scoped-native-host-matrix)

Windows Codex 的本地市场在新版可见后观察了 120 秒，原进程和新进程仍发现
旧版。执行原生市场刷新后，两个登录会话都实际使用了新版包内查询并读对 Wiki。
追加对照先在同一会话里使用旧 Skill，然后显式更新并要求重读，当场核实该会话
读取了新 Skill 并运行了新包里的查询。用户验收仍建议开新会话。独立工具的
`pws-sync --check` 只读报告差异，实际换版和回退由操作者执行。
[刷新与会话复验](plan-history/release-and-hosts.md#verify-native-refresh-and-actual-use-of-the-scoped-package)

macOS Codex 同样在两分钟内仍选中旧版，显式刷新后选中新版。变更测试项目的
Wiki 锚点和函数位置后，新版先识别索引过时，再通过重建定位当前证据。回退
到经校验的旧包后，仍能读到新锚点和第 6 行，项目 Wiki 保持重建后的字节。
[macOS 回退验收](plan-history/release-and-hosts.md#preserve-the-current-wiki-across-a-macos-package-rollback)

Windows DSH 对同包的独立 Skill/CLI 已完成显式换版和回退。原生事件显示，
高优先级的 `.dsh/skills` 旧副本可以遮挡已验包的 `.agents/skills` 新副本。
移走遮挡后，登录会话实际运行新版包内查询。回退的旧版仍读到新 Wiki 锚点。
[DSH 独立验收](plan-history/release-and-hosts.md#verify-the-scoped-standalone-package-in-dsh)

包含观察台的完整候选另有本地续作 `6f67e6b`，补齐了 #15 的资格漏斗修复。
Windows 和 macOS 对新 ZIP 与两份市场回执重建一致，包内 CLI 已复现修复结果。
该续作需要自己的托管 CI 和所承诺宿主的精确包验收。独立发行候选的包和证据仍对应
`5ac39fb`。 [完整候选回归及产物差异](plan-history/release-and-hosts.md#apply-the-observer-fix-to-the-expanded-release-rehearsal)

同版换包反例已在 Windows 和 macOS 验证。Codex 刷新后在同一安装路径选中新
回执，Claude Code 的市场已更新而活动包仍是原回执。不同版本号的本地对照
让四组宿主都选中新包，回退均恢复旧包。正式渠道只登记一个版本身份，验收同时
读回市场、实际选中路径和包回执。 [原生缓存与版本身份](plan-history/release-and-hosts.md#validate-version-identity-in-the-native-cache)

两条演练线都用了 `0.2.41`。首次公开渠道只登记一个精确身份，后续不同
内容使用新版本。#56 可优先合入的顺序已在本地实跑，最终源码提交仍须读回。

最新卫生检查确认 #56 处理当前 main 的三处本机日志引用。两份候选源码树、
独立发行的 ZIP 和两份市场目录均无本次确认的路径命中。
[完整验收、反例和 Claude 复核](plan-history/release-and-hosts.md#rehearse-distribution-with-the-observer-pr-held)

## 实际审批点

1. **批准代码整合。** 先批准具体候选范围及写入者，并包含将所选草稿改为
   Ready for review 和必要时重设 base。共享顺序为 #46 → #47 → #48 →
   #49 → #50 → #51。选择第二条路径时再纳入 #52。若选择扩展至 #58，
   在 #52 后依次纳入 #53、#54、#55 和 #58。若选择验证过的 Claude 归因修复，
   在 #58 后纳入 #59。#56 的卫生修复独立批准顺序。
   若纳入 macOS 路径别名的归因修复，在 #59 后审查 [#60](https://github.com/sairaisaika/projectWikiSkill/pull/60)。
   该改动会产生新的 ZIP 和发布回执。
   纳入 #60 时，两种顺序各按 14 个步骤实跑并得到同一源码树 `03065ca`。
   优先清理路径时，#56 可先按当前精确预览审查，
   后续每步都根据当时的 `main` 重新验收。首个整合 PR #46 的祖先包含另外
   31 个开放 PR 的 head，纳入批准范围。 [逐层整合演练](plan-history/release-and-hosts.md#rehearse-each-approved-main-admission-with-its-actual-parents)
   选择使用 #46 的路线时，批准范围包含其复用的 #5、#9、#15 内容。
   若选择先保留 #15，按独立发行演练的 11 个 PR head 复核范围和最终兼容修改。
   核对仓库仍允许 merge commit，且自动删分支仍关闭。
   只用普通合并提交，保留堆叠所需的分支。每层写入前重新读取 `main`，
   第一步与记录的起点比对，其后与上一层读回的合并提交比对。校验 PR
   的锁定 head、实际 base、预览父提交、预期树及该预览的 CI。变更
   Ready 或 base 后重新核对这些证据。若换底后的预览没有对应 run，按
   已授权的范围重新打开未合入的草稿，保留 head、base 和分支。重新
   打开也可能生成新的预览 SHA。用最终预览的归档源提交核对 CI。
   如果绿灯对应旧预览，先确认发布闸关闭，再用获授权的验证分支固定
   当前精确 SHA 并跑现有 push 检查。归档校验通过后再次读回 PR 预览。
   将结果记为该 SHA 的 push CI，PR 事件专属要求仍按各自规则核对。
   [换底实测](plan-history/native-documentation-lifecycle.md#exact-merge-preview-ci-after-a-stacked-pr-changes-base)
   重跑旧 run 会使用旧的源码 SHA。
   [GitHub Actions 重跑规则](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs)

   `gh pr merge --merge --match-head-commit` 只原子校验 head。执行期间主分支
   仍可能变动。隔离反例中插入一个空提交后，head 和预期树均匹配，
   第一父提交却已变化。写前发现任何预期偏差，或 #18 等其他改动先行
   合入时，停止并对新 main 重做整合对照。写后立即读回两位父提交、
   完整树和原 head 祖先关系。如果第一父提交偏差在写后才发现，停止
   后续合入和任何渠道写入，由维护者按实际 main 重新判断恢复范围。
   [GitHub CLI 合并参数](https://cli.github.com/manual/gh_pr_merge)
2. **批准首个 beta。** 读回所选范围合入后的实际 `main`，确认该 SHA
   的 push CI 中六项平台与 Python 矩阵及 `channel-candidates` 均通过。
   `release` 作业仍因硬关闭条件跳过。核对下载的 ZIP、发布回执和 beta
   Catalog 回执都来自该 push run。对照所选终点的原预览树和 ZIP，
   预览回执只用于核对原预览。若字节不同，先验收新包再沿用结论。
   本轮远端查询成功，`beta`、`stable`、tag 和 GitHub Release 均为空。
   在批准渠道写入前重新读回实际 refs 和 tag，并用完整本地接收仓按
   刚读到的 head 或空 ref 重跑 `plan-promotion`，记录结果和包回执。
   正式写入授权包含写入者、所选源码、包回执、预期 refs 和 beta Catalog
   提交。按首次发布规程写入后独立读回确切 beta 提交，状态不明时先读回。
   [首次 beta 写入与恢复](https://github.com/sairaisaika/projectWikiSkill/blob/d41d6d13c51485ddd76ba60021ee5910a1be4208/docs/wiki/release-channel-plan.md#reconcile-an-uncertain-first-beta-push)
   #60 和 #61 的演练包同为 `0.2.40`，各有独立回执。Windows Codex
   显式市场升级实测可将新内容写入同一缓存位置。首次正式 beta 应先锁定
   一份源码和回执。若已有同版本记录留在渠道历史中，换用不同的源码或
   包内容需要新版本，既有规划器会拒绝同版替换。
   [市场回退和版本身份实测](plan-history/release-and-hosts.md#verify-native-market-installation-and-same-version-replacement)
   两份演练包都曾作为 Actions 工件托管，其他使用者的下载和安装状态未知。
   若正式范围包含 #61，并且有用户以同版安装了其他候选，则选用新的版本号。
   Ubuntu 两份保留现场的混合内容来自测试市场的 Git 提交。宿主镜像和
   安装文件与该提交完全一致。修正后按实际提交的 37 个文件逐一校验，
   两个 Ubuntu CLI 版本各两轮均通过。后续验收记录实际提供的 Git 树和
   宿主已验收据。渠道沿用同一版本绑定唯一源码和产物的规则。
   [市场提交完整性复验](plan-history/release-and-hosts.md#verify-the-git-market-fixture-before-attributing-cache-corruption)
   如果选 #61 与 #56 的组合，可参考隔离候选 `1f46f2b`（0.2.41）。版本
   声明变更后已重新生成 JSON 路由索引，并重新绑定实际源码回执。两
   份 0.2.40 草稿都已分别升到该候选，并回到自己的旧回执。正式选择仍
   绑定实际合入后的源码、CI 和包；切换不同名称或来源的市场另验。
   [可选首版与双旧包迁移](plan-history/release-and-hosts.md#rehearse-a-unique-successor-for-both-hosted-0240-drafts)
   同一实际合入提交上，复查公开源码的本机路径及下载工件的内容，含候选清单、
   两个市场和安装 ZIP 内文件。记录仍可达的历史路径及处理决定。当前三个
   #60 演练工件均已检查，只命中通用的 Homebrew 安装说明。
   [公开源码、工件与通知复核](plan-history/release-and-hosts.md#check-release-artifact-hygiene-and-delivery-separately)
3. **验收正式 beta。** 在授权的干净宿主配置中通过原生入口从实际 beta
   安装或升级。核对实际选择的 Skill 路径和包回执，新开会话完成 Wiki
   任务，演练回到已验旧版。记录实际覆盖的宿主和未验证组合。只有批准
   的 beta 经真实加载、使用和回退后才进入 stable 晋级。
   Claude 的项目级 beta 回退已有双项目对照。用独立检出、配置和插件缓存
   安装已核验的本地旧市场，并按项目匹配安装记录。共享配置里另一个项目
   即使仍显示启用，也可能已失去安装记录。
   [项目级回退实测](plan-history/native-documentation-lifecycle.md#roll-back-a-project-local-claude-beta-without-affecting-a-second-project)
4. **晋级 stable。** 用同一已验 beta 源码和 ZIP，独立核对 stable
   Catalog 回执及保留的 beta 历史。读回目标状态后按单独授权写入并
   复核。GitHub tag/release 和启用发布作业保留各自的批准点。
   GitHub 发行批准后，分别读回 tag 所指提交、发行状态以及两份资产的
   SHA-256。若发行说明要承诺通知，按正式版或预发行分别验证获授权的订阅者
   实际收到了对应版本的通知，记录接收渠道和时间。市场分支变动和发行列表
   可见各有独立验收。
5. **工作配置验收。** 分别授权三台机器的默认配置变更。核对实际
   Skill 路径、包回执、新会话的 Wiki 使用并保留已验旧版。
   原生市场刷新、实际加载、hook 信任和主动调用各有独立证据。
   #58 隔离迁移已覆盖 Claude 和 Codex 在三台机器上的安装、显式升级和回退。
   正式迁移先记录本机现有入口与候选收到的回执。在授权的新会话中确认
   实际执行的 Skill 路径及包文件，再核对 Wiki 结果。旧安装的版本号或
   找对页的回答都不足以确认加载来源。
   [#58 隔离迁移证据](plan-history/native-documentation-lifecycle.md#rehearse-the-exact-approved-preview-package-through-native-catalogs)
   Windows DSH CLI 已用同一 #58 产物做独立包更新和回退。工作配置验收时，
   同时读取核验回执和新会话实际载入的 Skill 路径、正文与 CLI 路径。
   同名旧副本能优先加载并给出正确答案。更新 Wiki 后的回退需要保留新索引
   或以旧版重新构建，再验证新会话能定位当前页面。
   [DSH 独立迁移实测](plan-history/release-and-hosts.md#rehearse-the-exact-preview-in-dsh-standalone)
   [旧链接可打开时的拒绝与恢复实测](plan-history/release-and-hosts.md#verify-live-recovery-when-an-old-wiki-link-still-opens)
   三台工作配置已经按实际 Skill 文件清点，Claude 用户级的 0.2.39 分别
   对应不同的旧源码。Windows 当前检出还配置了本地 beta 覆盖。按宿主保存
   实际旧目录和作用域，逐台检查新会话的确切路径及 Wiki 调用。
   [三台工作配置清点](plan-history/release-and-hosts.md#audit-the-three-working-profiles-before-migration)
   #59 的 doctor 在同名市场并存时保留包身份，单独报告 Skill 调用归因歧义。
   实际宿主验收以初始化记录报告的路径为准。若发布范围纳入 #59，使用它的
   精确合入提交和新回执。
   [Claude 归因实测](plan-history/release-and-hosts.md#withhold-skill-attribution-when-claude-reports-competing-origins)
   `60b714e` 的 Claude 原生安装、升级、回退在三个实机的隔离环境已跑通。
   实际 Wiki 工具调用由回环脚本驱动。Windows DSH 的登录会话另外验证了
   当前 Wiki 和实际 Skill。 [原生回退与路径诊断](plan-history/release-and-hosts.md#accept-native-round-trips-and-explain-a-reported-path-mismatch)
   #60 托管预览 `85442bf` 的六项 CI 和候选构建已通过。三个实机的隔离
   Claude 与 Codex 都核对了原生更新和回退。Codex 在 macOS、Ubuntu
   及 Windows 回环会话核对了简写路径和实际 Wiki 读取。Windows 测试用
   `0.173.0-alpha.4.1` 和官方稳定版 `0.174.0` 单进程启用只读 MXC，
   默认沙箱的读文件探针仍失败。
   迁移工作配置时先核对实际启动器和只读探针，再验证登录会话使用正式包。
   [Windows 只读会话实测](plan-history/release-and-hosts.md#verify-windows-model-session-reads-with-the-native-mxc-sandbox)
   Windows 登录会话另在合成项目中主动调用了字节相同的候选 Skill。
   对照组和候选组都找对了两个 owner。只改源码后，候选明确报告索引过时，
   再查当前登记、Wiki 和源码。此试验走仓库内 Skill 入口，其工作配置路径
   和正式市场仍分别验收。
   [Windows 登录会话同题对照](plan-history/release-and-hosts.md#compare-authenticated-windows-wiki-routing-with-and-without-the-candidate-skill)
   #60 独立 head push 六项及候选构建
   也已通过，ZIP 字节相同，回执绑定各自产物的来源。 [最终候选原生验收](plan-history/release-and-hosts.md#verify-the-hosted-60-candidate-through-both-native-consumers)

   #61 同一候选包已在三机使用便携 Codex CLI 0.174.0 通过原生市场演练，每次
   市场变更都校验 Git 提交的实际内容。安装回执、Skill 文件读取、Wiki
   使用和过时输入拒绝各自留证。Windows 首轮读取断言仍记录为未完成。
   [三机市场树与回退验收](plan-history/release-and-hosts.md#verify-committed-catalog-trees-across-the-three-hosts)

   从草稿市场切到不同 ID 的 beta 市场时，仅登记新市场不会更换已装插件。
   安装后先校验新市场的 Git 提交、渠道回执和本机包，再按原作用域移除
   旧入口。新开会话前确认只启用一个 PWS，并用实际 Skill 路径复验 Wiki。
   两份草稿均已在 Ubuntu Codex 和 Windows Claude Code 的隔离市场通过。
   若草稿与正式 stable 同名，B 对照中两家宿主都拒绝覆盖旧来源，并保留
   旧安装。先核验新来源并保留已验回退包，再移除旧插件和旧市场，
   最后用同名正式来源重新登记和安装。验收时同时核对来源提交和整包回执。
   [跨市场来源切换实测](plan-history/release-and-hosts.md#verify-replacement-across-marketplace-origins)
   macOS Codex 也完成两个隔离市场切换，构建产物与 Windows 一致。
   Windows 登录状态下用仓库范围的精确 Skill 做了实际模型对照。Claude
   为三组各评 4/4。Windows 和 macOS 的精确候选回归已通过。
   [实际模型和回归证据](plan-history/release-and-hosts.md#verify-real-model-wiki-use-and-the-windows-git-test-environment)

### 回退与渠道修复

- 用户或单机回退通过固定的旧本地 Catalog 快照或已验证的离线包完成。
  0.2.39 的隔离回退有证据。本轮远端没有 0.2.39 的公开 stable 快照。
  本地回退不移动正式 beta 或 stable refs。
- 遇到 `invalid_target`，先记录实际 Skill 路径、包回执和文件摘要并停止使用
  该缓存。按实际发布提交、市场镜像、安装目录逐层比对文件。修正测试市场
  后，两份受影响配置的副本通过原生刷新恢复精确 A，整包与新会话均通过。
  新建隔离配置从保留的 A 市场安装也有独立证据。
  [回退与市场提交证据](plan-history/release-and-hosts.md#verify-the-git-market-fixture-before-attributing-cache-corruption)
- 如果已发布的版本需要恢复旧行为，沿既有前向修复流程从对应源码创建
  更高的唯一版本。若渠道的最高版本仍是 0.2.40，可用 0.2.41。先验证
  新版包并推进 beta，在实测后将 stable 晋级到同一个产物。保留原 refs
  的历史。将公开渠道回指 0.2.39 或以回退提交再次发布 0.2.40，都与
  已验证的版本规则冲突。
  [前向恢复实测](plan-history/milestones-m1-m4.md#m1-forward-recovery-trial)

## 原 #51 模拟 main 的完整回归

Windows 上在隔离合入末端运行了 667 个仓库测试，其中 10 个平台或条件
用例跳过，测试进程退出 0。19 个 fixture 测试、项目 Wiki 检查以及 28
个路由评估也通过。评估覆盖路由调用，语义判断使用上节的实际 Wiki 任务
与当前性反例。此处的本地测试记录与正式 main 的 push CI 分开保留。

## 独立复核

Claude 网页版首轮要求补齐逐层 pin、演练基线与真 main 区分、ZIP
对照标准和回退范围。补齐后，Claude 确认交接可进入审批审查。最后
提示已写入合入步骤，重设目标时比对新预览树和锁定的 head，并等待
新预览 CI。复核基于脱敏的结果与记录，生产操作另需相应授权。

### 两条候选交接复核

Claude 在 Edge 临时会话复核脱敏资料后，同意将修订版提交审批审查。
已将正式 beta 的原生加载、Wiki 使用和回退放到 stable 晋级之前。逐层
记录原 base、head、预览和树，执行前记录本次批准的草稿范围、写入者
及后续 beta 的授权责任人。

后续只用实际 main 的源码和 push run 绑定生产包和回执，并将 beta
规程链接固定到该版本。选定过的 0.2.40 beta 确立后，另一候选只保留
历史证据。两条候选的精确预览和隔离合入树均已检查到 `release` 硬关闭
条件。实际 push CI 仍需核对同一条件及共有七项验证作业的结果。
先前的前向恢复真实宿主测试限于 Ubuntu。正式恢复版本按支持范围
重新验收。以上复核只覆盖进入审批审查的证据。
