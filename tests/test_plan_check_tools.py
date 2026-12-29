"""The plan check's mutation list and its random comparison with GitHub's rendering stay runnable from the repository."""

import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import unittest.mock

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mutations = load('plan_check_mutations', 'evals/plan_check_mutations.py')
comparison = load('plan_render_comparison', 'evals/plan_render_comparison.py')
RECORD = json.loads((ROOT / 'evals/plan-render-comparison.json').read_text(encoding='utf-8'))


class MutationListTest(unittest.TestCase):
    def test_every_mutation_still_applies_once_to_the_plan_reader(self):
        self.assertEqual(len(mutations.MUTATIONS), 735)
        self.assertEqual(len({name for name, _, _ in mutations.MUTATIONS}), 735)
        self.assertEqual(mutations.stale(mutations.sources(ROOT)), [])
        for name, old, new in mutations.MUTATIONS:
            self.assertNotEqual(old, new, name)

    def test_a_mutation_the_tests_miss_is_reported_and_fails(self):
        source = (ROOT / 'project-wiki/scripts/pws/plan.py').read_text(encoding='utf-8')
        line = 'def plan_check('
        self.assertEqual(source.count(line), 1)
        found = mutations.run(ROOT, [('caught', 'def plan_check(', 'def plan_check_gone('),
                                     ('missed', 'def plan_check(', '# a comment the tests cannot see\ndef plan_check(')],
                              workers=1)
        self.assertEqual((found['caught'], found['survived'], found['stale']), (['caught'], ['missed'], []),
                         found['output'].get('missed'))
        self.assertEqual(mutations.verdict(found), 1)

    def test_what_the_tests_printed_is_kept_for_a_mutation_they_catch(self):
        """A failure for another reason than the mutation can be told apart only by its output."""
        with unittest.mock.patch.object(mutations, '_plan_tests', side_effect=[(0, ''), (1, 'FAIL: why'), (0, 'OK')]):
            found = mutations.run(ROOT, [('caught', 'def plan_check(', 'def plan_check_gone('),
                                         ('missed', 'def plan_check(', '# a comment\ndef plan_check(')], workers=1)
        self.assertEqual((found['caught'], found['output']), (['caught'], {'caught': 'FAIL: why'}))

    def test_plan_tests_that_fail_without_any_mutation_stop_the_run(self):
        with tempfile.TemporaryDirectory() as scratch:
            broken = Path(scratch) / 'checkout'
            shutil.copytree(ROOT, broken, ignore=shutil.ignore_patterns('.git', '__pycache__', '.pytest_cache'))
            (broken / 'tests/test_plan_sections.py').write_text(
                'import unittest\n\n\nclass Broken(unittest.TestCase):\n    def test_it(self):\n        self.fail("broken")\n',
                encoding='utf-8')
            found = mutations.run(broken, [('comment', 'def plan_check(', '# a comment\ndef plan_check(')], workers=1)
        self.assertEqual((found['caught'], found['survived']), ([], []))
        self.assertIn('broken', found['baseline_failure'])
        self.assertEqual(mutations.verdict(found), 1)

    def test_a_baseline_that_fails_without_output_still_stops_the_run(self):
        with unittest.mock.patch.object(mutations, '_plan_tests', return_value=(1, '')):
            found = mutations.run(ROOT, [('comment', 'def plan_check(', '# a comment\ndef plan_check(')], workers=1)
        self.assertEqual(found['caught'], [])
        self.assertIsNotNone(found['baseline_failure'])
        self.assertEqual(mutations.verdict(found), 1)

    def test_a_mutation_that_is_no_python_is_reported_and_not_caught(self):
        with unittest.mock.patch.object(mutations, '_plan_tests', return_value=(0, '')):
            found = mutations.run(ROOT, [('broken', 'def plan_check(', 'def plan_check(:'),
                                         ('missed', 'def plan_check(', '# a comment\ndef plan_check(')], workers=1)
        self.assertEqual((found['broken'], found['caught'], found['survived']), (['broken'], [], ['missed']))
        self.assertEqual(mutations.verdict({**found, 'survived': []}), 1)
        self.assertEqual(mutations.verdict({**found, 'survived': [], 'broken': []}), 0)

    def test_a_mutation_that_no_longer_applies_is_reported(self):
        found = mutations.run(ROOT, [('gone', 'text that is in none of the files', 'x')], workers=1)
        self.assertEqual(found['stale'], ['gone'])
        self.assertEqual(mutations.verdict(found), 1)


class RenderComparisonTest(unittest.TestCase):
    def test_the_generator_makes_the_recorded_plans(self):
        plans = comparison.plans(RECORD['seed'], RECORD['count'])
        self.assertEqual(len(set(plans)), RECORD['count'])
        self.assertEqual(comparison.digest(plans), RECORD['plans_sha256'])

    def test_without_github_the_comparison_skips_and_says_so(self):
        def offline(command):
            raise FileNotFoundError('gh')
        out = io.StringIO()
        self.assertEqual(comparison.main(['--count', '3'], run=offline, out=out), 0)
        self.assertIn('SKIPPED', out.getvalue())
        self.assertIn('gh', out.getvalue())

    def test_too_little_quota_skips_before_rendering(self):
        rendered = []

        def runner(command):
            if command[:3] == ['gh', 'api', 'rate_limit']:
                return 0, json.dumps({'resources': {'core': {'remaining': 2, 'limit': 5000, 'reset': 0}}})
            rendered.append(command)
            return 0, ''
        out = io.StringIO()
        self.assertEqual(comparison.main(['--count', '3'], run=runner, out=out), 0)
        self.assertIn('SKIPPED', out.getvalue())
        self.assertEqual(rendered, [])

    def test_losing_github_during_the_run_skips_at_once_and_says_what_was_compared(self):
        calls = []

        def runner(command):
            if command[:3] == ['gh', 'api', 'rate_limit']:
                return 0, json.dumps({'resources': {'core': {'remaining': 5000, 'limit': 5000, 'reset': 0}}})
            calls.append(command)
            return 1, 'error connecting to api.github.com'
        out = io.StringIO()
        with unittest.mock.patch.object(comparison.time, 'sleep') as sleep:
            self.assertEqual(comparison.main(['--count', '5', '--seed', '1213'], run=runner, out=out), 0)
        self.assertEqual((len(calls), sleep.call_count), (1, 0))
        self.assertIn('SKIPPED', out.getvalue())
        self.assertIn('0 of 5 plans compared', out.getvalue())
        self.assertNotIn('record', out.getvalue())

    def test_a_failure_without_output_still_stops_the_run(self):
        def runner(command):
            if command[:3] == ['gh', 'api', 'rate_limit']:
                return 0, json.dumps({'resources': {'core': {'remaining': 5000, 'limit': 5000, 'reset': 0}}})
            return 1, '  '
        out = io.StringIO()
        self.assertEqual(comparison.main(['--count', '1500', '--seed', '1213'], run=runner, out=out), 0)
        self.assertIn('SKIPPED', out.getvalue())
        self.assertNotIn('record', out.getvalue())

    def test_a_rate_limit_answer_is_retried(self):
        answers = [(1, 'gh: API rate limit exceeded (HTTP 403)'), (0, '<p>x</p>')]

        def runner(command):
            if command[:3] == ['gh', 'api', 'rate_limit']:
                return 0, json.dumps({'resources': {'core': {'remaining': 5000, 'limit': 5000, 'reset': 0}}})
            return answers.pop(0) if answers else (0, '<p>x</p>')
        out = io.StringIO()
        with unittest.mock.patch.object(comparison.time, 'sleep') as sleep:
            comparison.main(['--count', '2', '--seed', '1213'], run=runner, out=out)
        self.assertEqual(sleep.call_count, 1)
        self.assertNotIn('SKIPPED', out.getvalue())

    def test_a_plan_read_differently_from_github_fails(self):
        def runner(command):
            if command[:3] == ['gh', 'api', 'rate_limit']:
                return 0, json.dumps({'resources': {'core': {'remaining': 5000, 'limit': 5000, 'reset': 0}}})
            return 0, '<p>nothing GitHub would show as a plan</p>'
        out = io.StringIO()
        self.assertEqual(comparison.main(['--count', '20', '--seed', '1213'], run=runner, out=out), 1)
        self.assertIn('read and different', out.getvalue())

    def test_the_rules_read_from_a_rendering(self):
        page = ('<table><tr><th>ID</th><th>Acceptance</th></tr><tr><td>R-1</td><td>WHEN a THEN b</td></tr></table>'
                '<pre lang="mermaid">flowchart LR</pre>'
                '<table><tr><th>ID</th><th>Requirements</th><th>State</th><th>Evidence</th></tr>'
                '<tr><td>T-1</td><td>R-1</td><td>verified</td><td></td></tr></table>')
        self.assertEqual(comparison.truth(page), {'evidence'})
        self.assertEqual(comparison.truth(page.replace('<td></td>', '<td>abc1234</td>')), set())

    def test_the_record_matches_its_counts(self):
        self.assertEqual(RECORD['read_same'] + RECORD['read_different'] + RECORD['reported'], RECORD['count'])
        self.assertEqual(RECORD['read_different'], 0)


class QuestionTest(unittest.TestCase):
    def test_questions_about_the_tools_reach_the_plan_route(self):
        wiki = load('plan_tools_wiki', 'project-wiki/scripts/wiki.py')
        routes = json.loads((ROOT / 'docs/wiki/routes.json').read_text(encoding='utf-8'))['routes']
        for question in ('where is the plan check mutation list', 'how do I rerun the GitHub rendering comparison',
                         '计划检查的变异怎么重跑', 'which mutations must the plan tests catch'):
            with self.subTest(question):
                hits = wiki.rank(question, routes)
                self.assertEqual((hits[0]['id'], wiki.leading_tie(hits)), ('plan-sections', []))


if __name__ == '__main__':
    unittest.main()
