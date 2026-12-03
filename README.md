# projectWikiSkill

Use [$project-wiki](project-wiki/SKILL.md) to connect a project task to its rules,
implementation, knowledge structure and verified return. Keep the project's native
Wiki as the fact owner; the skill supplies the working method.

- Start a real task: [skill entry](project-wiki/SKILL.md#choose-the-work).
- Decide where new knowledge belongs, diagnose a missed rule, or migrate a page:
  [Wiki evolution](project-wiki/references/wiki-evolution.md).
- Capture and return work across agents: [collaboration workflow](project-wiki/references/collaboration-workflow.md).
- [Claude Code](README.md#在-claude-code-安装插件) · [Codex candidate](docs/wiki/release-channel-plan.md#install-update-and-roll-back-in-a-disposable-profile) · [DSH and standalone Skill/CLI](README.md#独立-skill-与-python-工具).
- Maintain this repository: [engineering entry](docs/wiki/engineering-entry.md).

The version identity is [`plugin.json`](plugin.json). What is verified for each version
(CI, main, package, installed hosts, hooks, delivery, use) is one table in
[docs/wiki/status.md](docs/wiki/status.md). Version history is in
[CHANGELOG.md](CHANGELOG.md); measured evidence is in
[evals/reports/](evals/reports/README.md).

让项目 Wiki 成为比猜文件名、全仓搜索更省事的工程入口。

可安装 skill 在 [`project-wiki/`](project-wiki/SKILL.md)，名称为 `$project-wiki`。它将问题、精确源码位置、接口契约、规则、影响面、检查与证据边界连接起来；分别量化结构完整度、任务路由表现、语义核验和实际使用效果，避免一个总分掩盖未知。

- [了解项目与导读](project-wiki/references/learning-and-orientation.md)：从产品、角色和跨域例子建立理解；区分全文阅读与导语巡读，理解验收与任务定位分别评价。
- [功能闭环规则](project-wiki/references/feature-completeness.md)：所有功能按用户结果核必要能力与八维证据；文档结构、实现接通、运行验收分别判，缺口不能当完成。
- [结构契约](project-wiki/references/route-contract.md)：接口声明、实现、消费者、规则来源、失败与兼容、精确定位。
- [量化模型](project-wiki/references/quality-model.md)：100 分结构量表、任务命中率与独立演练指标。
- [持续维护](project-wiki/references/maintenance.md)：改动触发、计划交付、漂移检查、CI 与交接。
- [页面状态、计划与回收](project-wiki/references/page-status.md)：每页一行由记录推出的状态（完成度、技术债回收、计划、待回收，带分子分母，不手填分数）；计划写在所属页；旧实现的回收清单带可核对的退出条件。
- [既有 Wiki 接入](project-wiki/references/native-wiki-adoption.md)：复用原生索引与闸，恢复中断审阅，沿生产者、消费者、部署证据核验事实；不强制迁移到第二套 manifest。
- [六图框架](project-wiki/references/diagram-framework.md)：架构、流程、时序、数据模型、部署、状态六种视角的职责与项目级覆盖检查。
- [工程深度](project-wiki/references/engineering-depth.md)：字段/单位/字节布局、状态守卫与上下文、重试和资源边界、轻量决策记录。
- [复合改动定位](project-wiki/references/change-navigation.md)：任务地图、内部编辑接缝、捕获范围、共用规则与完整工作面验收。

## 使用

### Stable / Beta 渠道与更新 / Release channels and updates

Maintainers can build and verify both candidate catalogs from one reviewed source
commit. For host-specific progress, checksums, upgrade and rollback procedures,
see the [release channel plan](docs/wiki/release-channel-plan.md#operating-a-candidate).

目前 stable 和 beta 是待发布的候选渠道。现有 Claude Code 入口继续提供开发版本。
候选包的来源、安装、验版本、升级、回退和支持范围可见
[发布渠道与验收](docs/wiki/release-channel-plan.md#operating-a-candidate)。

### 先拿项目上下文 / Get project context

在项目根目录运行。Claude Code、Codex、dsh 和终端使用同一个 Skill 脚本。
Run from the project root and use the installed Skill's script path.

```sh
python "<skill-dir>/scripts/wiki.py" context "What governs this interface change?"
python "<skill-dir>/scripts/wiki.py" context --file src/service.py
```

可重复传入 `--file`。打开 `NEXT READ` 指向的页面，按 `NEXT PART` 读完超出首屏的
责任页和证据。过时、歧义和未登记会明确返回。项目仅有自己的原生 Wiki 接口时，
沿该项目的原生入口继续。[上下文契约 / Context contract](docs/wiki/architecture.md#read-only-project-context)

[本地观察台](evals/reports/project-context-20261129.md#local-report)可将显式提供的试跑记录
生成离线 HTML 和 JSON。

### 在 Claude Code 安装插件

在终端运行：

```sh
claude plugin marketplace add sairaisaika/projectWikiSkill
claude plugin install project-wiki@project-wiki
```

在新会话中使用 `/project-wiki:project-wiki`。用 `claude plugin details project-wiki@project-wiki`
核对组件。此入口加载仓库中的 `project-wiki/`，包含一个 skill。可选 hooks 使用下文的独立打包方式。
已安装同名本地市场版本时，先查看 `claude plugin list`，再选择要保留的安装来源。

### 独立 Skill 与 Python 工具

将整个 `project-wiki` 文件夹放入目标工具支持的 skills 目录，或通过支持 GitHub 子目录的 skill 安装器从本仓 `project-wiki` 子目录安装。安装位置由用户决定，仓库内容不自动修改本机配置。

Python 3.10+ 即可运行工具，无第三方依赖。macOS 自带的 `/usr/bin/python3` 可能是 3.9；先用 `python3 --version` 确认，必要时改用 `python3.12` 等较新解释器（旧版本会直接报错并退出）：

```sh
python project-wiki/scripts/wiki.py query --root <project> "外部源端口"
python project-wiki/scripts/wiki.py task --root <project>
python project-wiki/scripts/wiki.py task <task-id> --root <project>
python project-wiki/scripts/wiki.py list --root <project>
python project-wiki/scripts/wiki.py audit --root <project>
python project-wiki/scripts/wiki.py build --root <project>
python project-wiki/scripts/wiki.py check --root <project>
python project-wiki/scripts/wiki.py evaluate --root <project> --tasks <tasks.json>
```

`wiki.py` reads a schema 1 or 2 manifest at `docs/wiki/routes.json`. Entry points:

| Script | Commands | Boundary |
|---|---|---|
| `project-wiki/scripts/wiki.py` | `query`, `task`, `list`, `audit`, `build`, `check`, `evaluate` | Route-manifest navigation, structural audit and routing evaluation |
| `project-wiki/scripts/workflow.py` | `capture`, `capture-return`, `start`, `delegate`, `show` (`--snapshot-only`), `review-template`, `finish` | Revision-bound native Wiki context, delegation and diff reconciliation; `capture` and `capture-return` run only an explicit caller-supplied native argv. See [collaboration workflow](project-wiki/references/collaboration-workflow.md) |
| `project-wiki/scripts/edit_gate.py` | none: reads one Claude `PreToolUse` event on stdin | Optional pre-edit gate, active only in a checkout holding `.project-wiki/edit-gate.json`. See [pre-edit gate](project-wiki/references/maintenance.md#pre-edit-gate-host-delivery-of-wiki-first) |
| `scripts/package_plugin.py` | `--output <new-directory>` `[--with-lifecycle-hooks [--hook-layout legacy\|portable]]` | Builds a package from the canonical skill; default is skill-only; writes no host configuration |
| `scripts/plugin_doctor.py` | `--package <package>` `[--source <checkout>]`, optional saved `--codex-inventory`/`--codex-marketplace`/`--codex-version-file`/`--codex-hooks`/`--codex-hooks-cwd`, `--claude-transcript` | Inspects package/source closure and caller-saved host snapshots; never enables, trusts or runs hooks |

The hook profile (`--with-lifecycle-hooks`) adds `hooks/codex.json` and
`hooks/claude.json`: `SessionStart` saved-task delivery through `lifecycle.py`, plus
the Claude-only `PreToolUse` edit gate. See
[optional lifecycle delivery](project-wiki/references/collaboration-workflow.md#optional-lifecycle-delivery).

可以先在本仓完整样例上运行：

```sh
python project-wiki/scripts/wiki.py build --root evals/fixture-project
python project-wiki/scripts/wiki.py evaluate --root evals/fixture-project --tasks evals/tasks.json
python -m unittest discover -s tests -v
```

六图样例的可选渲染验收使用 `node evals/render-diagrams.mjs`，需要可用的 Playwright 与 Chrome；可用 `WIKI_PLAYWRIGHT_MODULE` 指向已有模块、`WIKI_BROWSER_CHANNEL` 选择浏览器。工具不自动安装依赖，默认输出到临时目录；Mermaid CDN 可由 `WIKI_MERMAID_URL` 指定固定版本。核心 Python 工具仍无第三方依赖。

各类分数与采用证据分层报告，见 [量化模型](project-wiki/references/quality-model.md) 与 [docs/wiki/status.md](docs/wiki/status.md)。仅 `build` 写生成索引；其余命令不执行目标项目或清单中的检查命令。

项目起源于两个共用 Wiki 的开源仓库的接口改进演练；skill 是通用工程方法，不要求固定技术栈、固定页数或每个功能画六张图。

[验证记录](evals/reports/README.md)：结构评分、任务自测、独立试用与真实项目采用记录；逐版本状态见 [docs/wiki/status.md](docs/wiki/status.md)。
