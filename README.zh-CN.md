# ProjectWikiSkill

### 改代码前，先知道你在改什么。

你问一个功能，或给出一个文件。这个 Skill（简称 PWS）告诉编程 Agent：哪一节文档、哪段代码、哪些测试管着它；项目里没有记录时，也会直说。它用你现有的文档，也能帮 Agent 编写和维护文档。

[English](README.md) · **简体中文**

<a name="install"></a>
## 安装

需要 Python 3.10 或更高版本。不安装其他东西，也不运行 hook。

**Claude Code** 2.1.292 或更高版本：

```sh
claude plugin install project-wiki --marketplace "https://github.com/sairaisaika/projectWikiSkill.git#stable"
```

**Codex：**

```sh
codex plugin marketplace add https://github.com/sairaisaika/projectWikiSkill.git --ref stable
codex plugin add project-wiki@pws-stable
```

**其他 Agent：** 把整个 [`project-wiki/`](project-wiki/SKILL.md) 目录复制到 Agent 能读到的位置，让它先读 `SKILL.md`。较旧的 Claude Code、只装进一个项目、装开发版，见[其他安装方式](docs/wiki/release-channel-plan.md#其他安装方式)。

<a name="first-use"></a>
## 第一次使用

在你的项目里开一个新会话，换成自己的功能或文件来问：

> 用 project-wiki 这个 Skill。退款由哪些文档、代码和测试管？

你会得到该读的页面、源码位置和该跑的检查。如果项目没用过 PWS，Agent 会先只读地查一遍现有的 Markdown 页面，列出它们已经写明了什么。这次查看不写任何文件。

<a name="what-it-prevents"></a>
## 它能避免什么

「服务失败了，直接返回空列表行不行？」在[样例项目](evals/fixture-project/docs/wiki/interfaces.md#public-api)里，`None` 表示不可用，`[]` 表示成功但没有结果。返回列表会把失败藏起来。

<img src="docs/assets/question-to-evidence.zh-CN.svg" width="640" alt="先问失败是否等于空结果；再读契约；核对 service.py 与 client.py；用 test_contracts.py 验证。" />

不用 Agent 也能看到这个答案。在本仓库的检出目录运行：

```sh
python project-wiki/scripts/wiki.py query --root evals/fixture-project "How are service client failures handled?" --limit 1
```

它负责找到检查，不会执行检查。

<a name="more"></a>
## 更多

- [这个 Skill 能做什么](project-wiki/SKILL.md#choose-the-work)，以及[和已有 Wiki 一起用](project-wiki/references/native-wiki-adoption.md)
- 想早用新版本，把安装命令里的 `stable` 换成 `beta`
- [更新](docs/wiki/release-channel-plan.md#按宿主接收更新)、[核对装好的文件](docs/wiki/release-channel-plan.md#verify-the-selected-package)和[回退](docs/wiki/release-channel-plan.md#roll-back-from-a-verified-local-snapshot)
- [可选的 hook](project-wiki/references/collaboration-workflow.md#optional-lifecycle-delivery)
- [参与开发](AGENTS.md) · [更新记录](CHANGELOG.md) · [发行版](https://github.com/sairaisaika/projectWikiSkill/releases)
