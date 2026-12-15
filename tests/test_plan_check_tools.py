"""The plan check's mutation list and its random comparison with GitHub's rendering stay runnable from the repository."""

import importlib.util
import io
import json
from pathlib import Path
import random
import unittest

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
        source = (ROOT / 'project-wiki/scripts/wiki.py').read_text(encoding='utf-8')
        self.assertEqual(len(mutations.MUTATIONS), 100)
        self.assertEqual(len({name for name, _, _ in mutations.MUTATIONS}), 100)
        self.assertEqual(mutations.stale(source), [])
        for name, old, new in mutations.MUTATIONS:
            self.assertNotEqual(old, new, name)

    def test_a_mutation_the_tests_miss_is_reported_and_fails(self):
        source = (ROOT / 'project-wiki/scripts/wiki.py').read_text(encoding='utf-8')
        line = 'def plan_check('
        self.assertEqual(source.count(line), 1)
        found = mutations.run(ROOT, [('caught', 'def plan_check(', 'def plan_check_gone('),
                                     ('missed', 'def plan_check(', '# a comment the tests cannot see\ndef plan_check(')],
                              workers=1)
        self.assertEqual((found['caught'], found['survived'], found['stale']), (['caught'], ['missed'], []))
        self.assertEqual(mutations.verdict(found), 1)

    def test_a_mutation_that_no_longer_applies_is_reported(self):
        found = mutations.run(ROOT, [('gone', 'text that is not in wiki.py', 'x')], workers=1)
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
