"""check reads marked plan sections on cited Wiki pages: requirements with acceptance, a diagram, traced task rows."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('plan_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

GOOD = '''# Orders

## Plan
<!-- pws:plan -->
| ID | Requirement | Acceptance |
|---|---|---|
| R-1 | Customers see a summary card | WHEN an order has items THE card SHALL list each item |
| R-2 | The card loads fast | WHEN the page opens THEN the card renders within 200 ms |

```mermaid
flowchart LR
  T-1 --> T-2
```

| ID | Outcome | Requirements | Depends on | State | Evidence |
|---|---|---|---|---|---|
| T-1 | Card component | R-1 | none | verified | abc1234 |
| T-2 | Cached totals | R-2 | T-1 | proposed | |
<!-- /pws:plan -->
'''


def manifest(pages=('docs/wiki/orders.md',)):
    return {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
        {'id': 'orders', 'title': 'orders', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
         'evidence': {'implementation': 'implemented'}, 'docs': list(pages),
         'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the code', 'path': 'src/orders.py',
                      'symbol': 'total'}]}]}


class PlanCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.put('src/orders.py', 'def total(items):\n    return sum(items)\n')
        self.put('docs/wiki/routes.json', json.dumps(manifest()))

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def check(self, page):
        self.put('docs/wiki/orders.md', page)
        with contextlib.redirect_stdout(io.StringIO()):
            wiki.main(['build', '--root', str(self.root)])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main(['check', '--root', str(self.root)])
        return code, json.loads(output.getvalue())

    def problems(self, page):
        code, report = self.check(page)
        self.assertEqual(code, 1, report)
        self.assertFalse(report['ready'])
        return report['plan_sections']['plans'][0]['problems']


class Plans(PlanCase):
    def test_a_complete_plan_passes_and_is_counted(self):
        code, report = self.check(GOOD)
        self.assertEqual(code, 0, report)
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((plan['page'], plan['requirements'], plan['tasks'], plan['diagrams'], plan['problems']),
                         ('docs/wiki/orders.md', 2, 2, 1, []))
        self.assertTrue(report['plan_sections']['ready'])
        self.assertEqual(report['plan_sections']['unmarked'], [])

    def test_a_plan_without_a_diagram_fails(self):
        page = GOOD.replace('```mermaid\nflowchart LR\n  T-1 --> T-2\n```\n', '')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_an_image_counts_as_a_diagram(self):
        page = GOOD.replace('```mermaid\nflowchart LR\n  T-1 --> T-2\n```\n', '![milestones](plan.svg)\n')
        self.assertEqual(self.check(page)[0], 0)

    def test_a_requirement_needs_acceptance_criteria(self):
        page = GOOD.replace('| WHEN the page opens THEN the card renders within 200 ms |', '| |')
        self.assertEqual(self.problems(page), ['R-2 has no acceptance criteria'])

    def test_a_requirement_table_needs_an_acceptance_column(self):
        page = GOOD.replace('| ID | Requirement | Acceptance |', '| ID | Requirement | Notes |')
        self.assertEqual(self.problems(page), ['requirement table has no acceptance column'])

    def test_a_task_must_trace_to_a_requirement_in_the_plan(self):
        page = GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | R-9 |')
        self.assertEqual(self.problems(page), ['T-2 names no requirement of this plan'])

    def test_a_task_state_must_be_known(self):
        page = GOOD.replace('| T-1 | proposed |', '| T-1 | done |')
        self.assertEqual(self.problems(page), ["T-2 state 'done' is not proposed, accepted, in source, deployed, "
                                               "verified or dropped"])

    def test_a_verified_task_needs_evidence(self):
        page = GOOD.replace('| verified | abc1234 |', '| verified | |')
        self.assertEqual(self.problems(page), ['T-1 is verified without evidence'])

    def test_a_plan_needs_requirements_and_tasks(self):
        page = '# Orders\n\n<!-- pws:plan -->\n![m](m.svg)\n<!-- /pws:plan -->\n'
        self.assertEqual(self.problems(page), ['no requirement rows (R-n)', 'no task rows (T-n)'])

    def test_an_unclosed_marker_is_reported(self):
        page = GOOD.replace('<!-- /pws:plan -->\n', '')
        self.assertIn('plan marker is not closed', self.problems(page))

    def test_chinese_headers_and_states_are_read(self):
        page = (GOOD.replace('| ID | Requirement | Acceptance |', '| ID | 需求 | 验收标准 |')
                .replace('| ID | Outcome | Requirements | Depends on | State | Evidence |',
                         '| ID | 结果 | 需求 | 依赖 | 状态 | 依据 |')
                .replace('| verified | abc1234 |', '| 已验证 | abc1234 |').replace('| proposed | |', '| 提议 | |'))
        self.assertEqual(self.check(page)[0], 0)

    def test_rows_and_images_inside_other_code_blocks_are_not_read(self):
        page = GOOD.replace('```mermaid\nflowchart LR\n  T-1 --> T-2\n```\n',
                            '```text\n![x](y.svg)\n| T-3 | Fake | R-9 | | bogus | |\n```\n')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_an_unmarked_plan_heading_is_listed_without_failing(self):
        code, report = self.check('# Orders\n\n## Plan\n\n| ID | Outcome |\n|---|---|\n| P1 | x |\n')
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['unmarked'], [{'page': 'docs/wiki/orders.md', 'line': 3, 'heading': 'Plan'}])
        self.assertEqual(report['plan_sections']['plans'], [])

    def test_a_marker_under_a_subheading_marks_the_plan_heading(self):
        page = GOOD.replace('## Plan\n<!-- pws:plan -->', '## Plan\n\n### Rows\n<!-- pws:plan -->') + '\n## Roadmap\n'
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['unmarked'], [{'page': 'docs/wiki/orders.md', 'line': 23, 'heading': 'Roadmap'}])

    def test_a_page_no_route_cites_is_not_read(self):
        self.put('docs/wiki/other.md', GOOD.replace('| abc1234 |', '| |'))
        code, report = self.check('# Orders\n')
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)


if __name__ == '__main__':
    unittest.main()
