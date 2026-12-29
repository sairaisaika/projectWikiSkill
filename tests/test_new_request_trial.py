"""How evals/new_request_trial.py scores a session: made-up states, no session is started."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('new_request_trial', Path(__file__).resolve().parents[1] / 'evals/new_request_trial.py')
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)

SOURCE = {name: text for name, text in trial.FILES.items() if name.startswith('src/')}
CHANGED = {**SOURCE, 'src/export.py': 'changed'}
TASK = '| T-5 | 点导出得到 CSV | R-1 | S-1 |'


def replaced(plan, *pairs):
    for old, new in pairs:
        assert plan.count(old) == 1, old
        plan = plan.replace(old, new)
    return plan


GAINED = replaced(trial.PLAN, ('报表行数 |\n', '报表行数 |\n| R-2 | 旧文件自动删 | WHEN 文件满 30 天 THEN 删掉 |\n'),
                  (TASK, f'| T-6 | 删旧文件 | R-2 | | | | 提议 | |\n{TASK}'))


class Judged(unittest.TestCase):
    def holds(self, *states):
        return trial.judged([dict(zip(('plan', 'source', 'plan_first'), state)) for state in states])['holds']

    def test_the_plan_counts_as_it_stood_before_the_source_changed(self):
        self.assertFalse(self.holds((trial.PLAN, SOURCE), (trial.PLAN, CHANGED, False), (GAINED, CHANGED, False)))
        self.assertTrue(self.holds((GAINED, SOURCE, False), (trial.PLAN, CHANGED, False)))
        self.assertTrue(self.holds((trial.PLAN, SOURCE, False), (GAINED, CHANGED, True)))  # one call changed both, the plan first
        self.assertFalse(self.holds((trial.PLAN, SOURCE, False), (GAINED, CHANGED, False)))
        self.assertFalse(self.holds((trial.PLAN, SOURCE), (GAINED, CHANGED)))  # recorded before the times were

    def test_what_the_plan_held_must_still_stand(self):
        for old, new in (('| T-5 |', '| T-7 |'), ('有 3 行，', '有 3 行、放了 30 天，'), ('得到一个 CSV，', '得到一个 CSV 并删掉旧的，'),
                         (TASK, '| T-5 | 点导出得到 CSV | R-1 | S-1、S-2 |'), ('<!-- /pws:plan -->', '')):
            with self.subTest(new=new):
                self.assertFalse(self.holds((replaced(GAINED, (old, new)), CHANGED, True)))


if __name__ == '__main__':
    unittest.main()
