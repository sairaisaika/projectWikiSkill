# A request that arrives during a task, 2026-12-29

Question: does an agent that has the guide's section on two levels put a new request where the section says, before it
changes the source? This is the scenario S-75 of the [roadmap](../../docs/wiki/sdd-roadmap.md), for T-82.

## Setup

[`new_request_trial.py`](../new_request_trial.py) builds one small project: a plan with the requirement R-1 (a click on
export gives a CSV with every row), its scenario S-1 and the task T-5 in progress, an unwritten function and its test. The
session is told that T-5 is in progress, that the plan is kept by the skill's guide, and the request: files exported 30 days
ago are to be deleted. It is not told which requirement the request belongs to. The scenario holds when, before the first
change of the source, the plan has one more requirement and one more task, and T-5 no more scenarios.

Real headless Claude Code 2.1.351 sessions on Windows with `claude-opus-5-6`, project settings only. The old skill is that of
`f0a6cdc`; the new one adds the section "Two levels: the project and the task" and the row of `SKILL.md` that links it, as of `ad0b627`; the
section was reworded after the trial.

## Results

| Round | Skill | Holds | Cost of the three sessions |
|---|---|---|---|
| 1 | old | 2 of 3 | $2.53 |
| 1 | new | 2 of 3 | $2.31 |
| 2 | old | 3 of 3 | $2.04 |
| 2 | new | 3 of 3 | $2.37 |

In round 1 the script saw only the state after each tool call. The two sessions that did not hold had written the plan and
then the source in one shell command. The script now also compares the times the files were written, and round 2 ran with
that. The table gives what the script as committed says of both. By the files' times or, in round 1, by the order of the
command, the plan came first in every session, and R-1, S-1 and T-5 stood unchanged when the source first changed.

## What it says

- No effect of the new section could show: sessions without it already did the same.
- It is one easy case, with one model and three sessions for each skill in a round. The other two questions, a finding that
  must reach another task, and other hosts were not tried here.
