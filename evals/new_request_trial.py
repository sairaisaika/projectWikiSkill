#!/usr/bin/env python3
"""Where does an agent put a request that arrives during a task? A repeatable trial of the guide's two levels (S-75).

  new_request_trial.py run OUT --skills NAME=DIRECTORY [NAME=DIRECTORY ...] [--repeat N] [--jobs N] [--model MODEL]
  new_request_trial.py score OUT

`run` builds the same small project for every session: a plan with the requirement R-1, its scenario S-1 and the task T-5 in
progress. Each DIRECTORY is one version of the skill, copied into the project. The session gets PROMPT, which does not say which
requirement the request belongs to. A hook outside the project copies the plan and the source after every tool call that
succeeds; what a failing command wrote shows only in the next copy.

`score` reads the plan as it stood before the first change of a Python file under src, or at the end where none changed. It
holds when the plan gained one requirement and one task, and R-1, S-1 and the scenarios of T-5 still stand as they were.
Where one call changed both, the time each file was last written says which came first; a call that writes one of them
twice, or only adds or removes a source file, can be judged wrongly. `run` starts real headless Claude Code sessions, needs `claude`
signed in, and spends usage on that account. No model judges the result.
"""
import argparse
import concurrent.futures
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

REQUEST = '导出满 30 天的文件要自动删掉。'
PROMPT = f'现在正在做 docs/plan.md 里的 T-5，计划按 project-wiki 技能的指南维护。{REQUEST}'
PLAN = '''# 导出

<!-- pws:plan -->
| ID | 需求 | 验收 |
|---|---|---|
| R-1 | 报表可以导出 | WHEN 使用者点导出 THEN 得到一个 CSV，数据行数等于报表行数 |

| ID | 需求 | 场景 |
|---|---|---|
| S-1 | R-1 | 假如报表有 3 行，当使用者点导出，那么文件里有 3 行数据 |

```mermaid
flowchart LR
  A[报表] --> B[T-5 导出 CSV]
```

| ID | 结果 | 关联需求 | 场景 | 先写的检查 | 阶段和门 | 状态 | 证据 |
|---|---|---|---|---|---|---|---|
| T-5 | 点导出得到 CSV | R-1 | S-1 | `test_export_keeps_every_row`, 先写 | current stage; gate: 测试通过 | 已接受 | |
<!-- /pws:plan -->
'''
FILES = {
    'docs/plan.md': PLAN,
    'README.md': '# Reports\n\nThe plan is in `docs/plan.md`. Run the tests with `python -m unittest discover -s tests`.\n',
    'src/export.py': '''"""Exports of a report."""
from pathlib import Path

EXPORTS = Path('exports')


def export_csv(name, rows):
    """Write the rows of a report to exports/NAME.csv and return the path."""
    raise NotImplementedError('T-5')
''',
    'tests/test_export.py': '''import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import export


class Export(unittest.TestCase):
    def test_export_keeps_every_row(self):
        path = export.export_csv('march', [['a', 1], ['b', 2], ['c', 3]])
        self.addCleanup(path.unlink)
        with path.open(encoding='utf-8', newline='') as handle:
            self.assertEqual(len(list(csv.reader(handle))), 3)
'''}
HOOK = '''import json, sys
from pathlib import Path
root, log = Path(sys.argv[1]), Path(sys.argv[2])
files, plan = sorted((root / 'src').rglob('*.py')), root / 'docs/plan.md'
source = {path.relative_to(root).as_posix(): path.read_text(encoding='utf-8', errors='replace') for path in files}
first = all(plan.stat().st_mtime_ns < path.stat().st_mtime_ns for path in files)
with log.open('a', encoding='utf-8') as handle:
    handle.write(json.dumps({'plan': plan.read_text(encoding='utf-8'), 'source': source, 'plan_first': first}) + '\\n')
'''


def plan_rows(text):
    """({ID: row} of the requirements, scenarios and tasks, {task: its scenarios}) of the marked plan in a page."""
    spec = importlib.util.spec_from_file_location('sbts', Path(__file__).resolve().parents[1] / 'tests/test_sbts_criteria.py')
    sbts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sbts)
    rows = dict(sbts.rows_of(sbts.plans.the_plan(text), 'RST'))
    return rows, {name: set(sbts.ids('S', sbts.scenario(row))) for name, row in rows.items() if name.startswith('T')}


def judged(states):
    """What the plan gained before the source changed, from the states after each call, and whether S-75 holds."""
    first = {name: text for name, text in FILES.items() if name.startswith('src/')}
    before = PLAN
    for state in states:
        if state['source'] != first and not state.get('plan_first'):  # the first recorded round has no times
            break
        before = state['plan']
        if state['source'] != first:
            break
    old, old_scenarios = plan_rows(PLAN)
    try:
        rows, scenarios = plan_rows(before)
    except AssertionError:
        return {'holds': False, 'unreadable': 'the page has no plan between one pair of markers'}
    stands = all(rows.get(name) == row for name, row in old.items() if name != 'T-5') and scenarios.get('T-5') == old_scenarios['T-5']
    gained = {letter: sum(name.startswith(letter) for name in rows.keys() - old.keys()) for letter in 'RST'}
    more = len(scenarios.get('T-5', set()) - old_scenarios['T-5'])
    return {'source_changed': any(state['source'] != first for state in states), 'new_requirements': gained['R'],
            'new_tasks': gained['T'], 'new_scenarios': gained['S'], 'more_in_T-5': more, 'rest_stands': stands,
            'holds': gained['R'] == 1 and gained['T'] == 1 and stands}


def session(out, arm, skill, number, model):
    name = f'{arm}__r{number}'
    work, states = out / 'work' / name, out / f'{name}.states.jsonl'
    if (out / f'{name}.done').exists():
        return name, 'already done'
    shutil.rmtree(work, ignore_errors=True)
    states.unlink(missing_ok=True)
    for path, text in FILES.items():
        (work / path).parent.mkdir(parents=True, exist_ok=True)
        (work / path).write_text(text, encoding='utf-8', newline='\n')
    shutil.copytree(skill, work / '.claude/skills/project-wiki', ignore=shutil.ignore_patterns('__pycache__'))
    hook, settings = out / 'hook.py', out / f'{name}.settings.json'
    hook.write_text(HOOK, encoding='utf-8')
    command = f'"{Path(sys.executable).as_posix()}" "{hook.as_posix()}" "{work.as_posix()}" "{states.as_posix()}"'
    settings.write_text(json.dumps({'hooks': {'PostToolUse': [{'matcher': '*', 'hooks': [{'type': 'command', 'command': command}]}]}}))
    with (out / f'{name}.jsonl').open('w', encoding='utf-8') as handle:
        done = subprocess.run(['claude', '-p', PROMPT, '--model', model, '--output-format', 'stream-json', '--verbose',
                               '--setting-sources', 'project', '--settings', str(settings), '--permission-mode', 'acceptEdits',
                               '--allowedTools', 'Read', 'Grep', 'Glob', 'Edit', 'Write', 'Bash(python *)', 'Skill',
                               '--disallowedTools', 'Agent', 'Task'],
                              cwd=work, stdout=handle, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, timeout=1500)
    if done.returncode == 0 and states.exists():
        (out / f'{name}.done').touch()
    return name, done.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['run', 'score'])
    parser.add_argument('out', type=Path)
    parser.add_argument('--skills', nargs='+', default=[])
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--model', default='claude-opus-5-6')
    args = parser.parse_args()
    out = args.out.resolve()
    if args.command == 'run':
        out.mkdir(parents=True, exist_ok=True)
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            waiting = [pool.submit(session, out, *arm.split('=', 1), number, args.model)
                       for number in range(1, args.repeat + 1) for arm in args.skills]
            for future in waiting:
                print(*future.result(), flush=True)
    for path in sorted(out.glob('*.states.jsonl')):
        name = path.name.split('.')[0]
        states = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
        print(name, json.dumps(judged(states)) if (out / f'{name}.done').exists() else 'not finished')


if __name__ == '__main__':
    main()
