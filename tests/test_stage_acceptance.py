"""Checks that span several tasks of the plan (R-25). Each is written before the tasks of its stage and is an expected
failure until all of them have landed; from then on it passes, and the suite fails until the mark is taken off."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki_stage', REPO / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

PLAN = '''# Export

| ID | Requirement | Acceptance |
|---|---|---|
| R-1 | A report can be exported | WHEN the user clicks export THEN a CSV file with every row is written |

| ID | Requirement | Scenario |
|---|---|---|
| S-1 | R-1 | Given a report of 3 rows when it is exported then the file holds 3 rows |
| S-2 | R-1 | Given a report of 0 rows when it is exported then the file holds 1 header line |

```mermaid
flowchart LR
  T5[T-5 write the rows] --> T6[T-6 offer the file]
```

| ID | Outcome | Requirements | Scenarios | First check | Stage and gate | State | Evidence |
|---|---|---|---|---|---|---|---|
'''
OPEN = '| T-5 | The rows are written | R-1 | S-1 | `test_rows`, written first | current stage; gate: tests | accepted | |\n'
LANDED = '| T-5 | The rows are written | R-1 | S-1 | `test_rows`: failed at a1b2c3d, passed at e4f5a6b | current stage; gate: tests | in source | e4f5a6b |\n'
SECOND = '| T-6 | The file is offered | R-1 | S-2 | `test_offer`, written first | next stage; gate: tests | proposed | |\n'
FEEDBACK = '''
| ID | 任务 | 验证中发现 | 反哺 | 影响 | 使用者 |
|---|---|---|---|---|---|
| F-1 | T-5 | a report without rows | 补充 S-1 | {} | |
'''


class Stages(unittest.TestCase):
    def project(self, folder, plan):
        """A copy of the fixture project whose manifest names this plan page."""
        root = folder.resolve() / 'project'
        shutil.copytree(REPO / 'evals/fixture-project', root, ignore=shutil.ignore_patterns('__pycache__'))
        (root / 'docs/export-plan.md').write_text(plan, encoding='utf-8')
        manifest = json.loads((root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        manifest['plans'] = [{'page': 'docs/export-plan.md'}]
        (root / 'docs/wiki/routes.json').write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
        self.assertEqual(self.call('build', '--root', str(root))[0], 0)
        return root

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main(list(args))
        return code, json.loads(output.getvalue())

    def answers(self):
        """What `check` says of the impact when the feedback row of T-5 stays with its task, and when it notifies T-6."""
        answers = []
        for impact in ('留在任务', '通知 T-6（不用改）'):
            with tempfile.TemporaryDirectory() as before, tempfile.TemporaryDirectory() as now:
                base = self.project(Path(before), PLAN + OPEN + SECOND)
                root = self.project(Path(now), PLAN + LANDED + SECOND + FEEDBACK.format(impact))
                code, report = self.call('check', '--root', str(root), '--base-root', str(base))
            self.assertEqual(code, 0, report)
            plan, = report['plan_sections']['declared']
            self.assertEqual((plan['page'], plan['tasks'], plan['notes'], plan['trace']['missing']), ('docs/export-plan.md', 2, [], []))
            answers.append(plan.get('impact'))
        return answers

    def test_check_reads_the_sample_plans(self):
        """Not marked, so that a sample that no longer reads is not taken for the failure expected below."""
        self.assertEqual(len(self.answers()), 2)

    @unittest.expectedFailure  # until T-83, which lists the tasks a feedback row did not notify
    def test_stage_feedback_reaches_open_tasks(self):
        """S-88, the stage G-1 of T-82 and T-83: T-5 lands and adds a scenario of R-1 while T-6 of R-1 is still proposed."""
        self.assertEqual(self.answers(), [{'impact_checked': True, 'missing': ['F-1 does not notify T-6']},
                                          {'impact_checked': True, 'missing': []}])

class StageTwo(unittest.TestCase):
    """The stage G-2 of T-94, T-95 and T-96: the rules hold while a project grows."""
    project, call = Stages.project, Stages.call
    AGREEMENT = {'rules': [{'id': '1', 'statement': 'web uses only lib.', 'basis': ['docs/rules.md'], 'held_by': []}],
                 'areas': [{'name': name, 'path': name, 'holds': name, 'new': ['*.py'],
                            **({'may_use': {'rule': '1', 'areas': ['lib']}} if name == 'web' else {})}
                           for name in ('web', 'lib', 'billing')] + [{'name': name, 'path': name, 'holds': name, 'new': ['**']}
                                                                    for name in ('docs', 'src', 'tests')]}
    EXCEPTION = {'rule': '1', 'path': 'web/pay.py', 'may_use': 'billing', 'reason': 'Moves with the next release.', 'agreed': '2026-12-01'}

    def totals(self):
        """What `check` lists of the agreement as the branch adds a file, a reference and the exception for it."""
        with tempfile.TemporaryDirectory() as before, tempfile.TemporaryDirectory() as now:
            base, root = (self.project(Path(folder), PLAN + OPEN + SECOND) for folder in (before, now))
            for root in (base, root):
                for name in ('web/a.py', 'lib/text.py', 'billing/core.py', 'docs/rules.md'):
                    (root / name).parent.mkdir(exist_ok=True)
                    (root / name).write_text('', encoding='utf-8')
                (root / '.project-wiki').mkdir(exist_ok=True)
                (root / '.project-wiki/structure.json').write_text(json.dumps(self.AGREEMENT), encoding='utf-8')
            totals = []
            for name, content in (('web/pay.py', 'import lib.text\n'), ('web/pay.py', 'import lib.text\nimport billing.core\n'),
                                  ('.project-wiki/structure.json', json.dumps({**self.AGREEMENT, 'exceptions': [self.EXCEPTION]}))):
                (root / name).write_text(content, encoding='utf-8')
                said = self.call('check', '--root', str(root), '--base-root', str(base))[1]['structure_agreement']
                totals.append((said['total'], said['additions']['total'], said['references']['total']))
        return totals

    def test_rules_hold_as_a_project_grows(self):
        """S-725: a file where the agreement wants it, a reference it does not allow, and an exception a person agreed to."""
        self.assertEqual(self.totals(), [(0, 0, 0), (0, 0, 1), (0, 0, 0)])

if __name__ == '__main__':
    unittest.main()
