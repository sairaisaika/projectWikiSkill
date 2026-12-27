# ProjectWikiSkill

### Know what you're changing before you change it.

You ask about a feature or name a file. This skill (PWS) shows your coding agent the documentation section, the code and the tests that govern it, and says so when the project has no such record. It works from the documentation you already have, and also helps an agent write and maintain it.

**English** · [简体中文](README.zh-CN.md)

## Install

You need Python 3.10 or later. Nothing else is installed, and no hook runs.

**Claude Code** 2.1.292 or later:

```sh
claude plugin install project-wiki --marketplace "https://github.com/sairaisaika/projectWikiSkill.git#stable"
```

**Codex:**

```sh
codex plugin marketplace add https://github.com/sairaisaika/projectWikiSkill.git --ref stable
codex plugin add project-wiki@pws-stable
```

**Any other agent:** copy the whole [`project-wiki/`](project-wiki/SKILL.md) directory to where the agent can read it, and tell it to read `SKILL.md` first. There are [other ways to install](docs/wiki/release-channel-plan.md#other-ways-to-install) for older Claude Code versions, one project only, or the development version.

## First use

Open a new session in your project and ask, with your own feature or file:

> Use the project-wiki skill. Which documentation, code and tests govern refunds?

You get the page to read, the source location and the checks to run. If the project has never used PWS, the agent runs a read-only survey of your Markdown pages first and lists what they already describe. That survey writes no file.

## What it prevents

"The service failed. Can I return an empty list?" In the [example project](evals/fixture-project/docs/wiki/interfaces.md#public-api), `None` means unavailable and `[]` means a successful empty result, so returning a list would hide the failure.

<img src="docs/assets/question-to-evidence.svg" width="640" alt="Ask whether failure means empty; read the contract; inspect service.py and client.py; verify with test_contracts.py." />

To see that answer without an agent, run this in a checkout of this repository:

```sh
python project-wiki/scripts/wiki.py query --root evals/fixture-project "How are service client failures handled?" --limit 1
```

It finds the checks; it does not run them.

## More

- [What the skill can do](project-wiki/SKILL.md#choose-the-work), and [using it beside an existing wiki](project-wiki/references/native-wiki-adoption.md)
- For early versions, replace `stable` with `beta` in the install commands
- [Updates](docs/wiki/release-channel-plan.md#receive-updates-by-host), [verifying the installed files](docs/wiki/release-channel-plan.md#verify-the-selected-package) and [rollback](docs/wiki/release-channel-plan.md#roll-back-from-a-verified-local-snapshot)
- [Optional hooks](project-wiki/references/collaboration-workflow.md#optional-lifecycle-delivery)
- [Contributing](AGENTS.md) · [Changelog](CHANGELOG.md) · [Releases](https://github.com/sairaisaika/projectWikiSkill/releases)
