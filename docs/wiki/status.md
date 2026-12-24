# Version status

What is released and what has been checked, now. Earlier states are in the
[version status log](plan-history/version-status-log.md).

## Current state

To check a selected plugin's files and installation source, see
[Verify the selected package](release-channel-plan.md#verify-the-selected-package).

| Surface | Version | State | Evidence |
|---|---|---|---|
| `stable` | 0.2.42 | Released 2026-12-13 with tag `v0.2.42` and a GitHub release, after three test rounds on `beta` | [Release record](plan-history/release-and-hosts.md#release-0242-through-beta-three-test-rounds-and-stable) |
| `beta` | 0.2.43 | Written 2026-12-23. Three test rounds are done on Windows and Ubuntu; on macOS the installed files matched but no session ran | [Changes](../../CHANGELOG.md); the release record follows with the `stable` decision |
| `main` | 0.2.43 | The source of that beta. Changes after it stand under Unreleased | [Changes](../../CHANGELOG.md) |

Not shown yet: that sessions use the wiki unprompted on every host, a general saving in tokens or time, and that a
page the checks accept is also true. The trials that measured parts of this are in the
[report index](../../evals/reports/README.md).
