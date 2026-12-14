"""The one pre-push command is what CI's check job runs, so the two reach the same result."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest.mock
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('prepush', ROOT / 'scripts/prepush.py')
prepush = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepush)


class PrepushTests(unittest.TestCase):
    def test_ci_runs_the_pre_push_command_and_no_step_of_its_own(self):
        workflow = (ROOT / '.github/workflows/check.yml').read_text(encoding='utf-8')
        job = workflow[workflow.index('  check:'):workflow.index('  channel-candidates:')]
        self.assertIn('python -B scripts/prepush.py --base "$base" --report', job)
        for own in ('unittest discover', 'wiki.py check', 'wiki.py evaluate', 'wiki.py build'):
            self.assertNotIn(own, job)

    def test_the_command_runs_every_step_ci_ran_before_it_called_the_command(self):
        names = [name for name, _ in prepush.steps(SimpleNamespace(no_tests=False, base='none', report=None))]
        self.assertEqual(names, ['build', 'check --reviews', 'base comparison', 'fixture check', 'fixture evaluate',
                                 'tests', 'fixture tests'])
        quick = [name for name, _ in prepush.steps(SimpleNamespace(no_tests=True, base='none', report=None))]
        self.assertEqual(quick, names[:-2])

    def test_the_base_revision_of_head_itself_is_still_compared(self):
        # The working tree can hold edits that are not committed; equal commit IDs must not skip them.
        status, detail = prepush.base_step('HEAD', None)
        self.assertIn(status, ('PASS', 'FAIL'))
        self.assertTrue(detail.startswith('against HEAD ('), detail)

    def test_a_push_is_compared_with_the_commit_it_replaced(self):
        workflow = (ROOT / '.github/workflows/check.yml').read_text(encoding='utf-8')
        self.assertIn('BASE_SHA: ${{ github.event.pull_request.base.sha || github.event.before }}', workflow)

    def test_a_base_that_cannot_be_fetched_fails_the_job(self):
        workflow = (ROOT / '.github/workflows/check.yml').read_text(encoding='utf-8')
        self.assertIn('git fetch --no-tags origin "$BASE_SHA" || {', workflow)
        self.assertIn('cannot be fetched, so the Wiki comparison cannot run."\n              exit 1', workflow)

    def test_a_failing_suite_shows_its_failures_not_git_warnings(self):
        output = '\n'.join(['warning: in the working copy of \'a.py\', LF will be replaced by CRLF'] * 80
                            + ['....F', '=' * 10, 'FAIL: test_x (t.T)', 'AssertionError: 1 != 2', 'FAILED (failures=1)'])
        excerpt = prepush.failure_excerpt(output)
        self.assertTrue(excerpt.startswith('from the first failure:'))
        self.assertIn('FAIL: test_x (t.T)', excerpt)
        self.assertNotIn('warning: in the working copy', excerpt)

    def test_the_saved_report_names_new_routes(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / 'report.json'
            with unittest.mock.patch.object(prepush, 'route_ids', side_effect=[{'a', 'new'}, {'a'}]):
                prepush.base_step('HEAD', report)
            self.assertEqual(json.loads(report.read_text(encoding='utf-8'))['base_comparison']['new_routes'], ['new'])

    def test_a_question_about_the_pre_push_command_reaches_its_route(self):
        spec = importlib.util.spec_from_file_location('wiki_for_prepush', ROOT / 'project-wiki/scripts/wiki.py')
        wiki = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wiki)
        routes = json.loads((ROOT / 'docs/wiki/routes.json').read_text(encoding='utf-8'))['routes']
        for question in ('prepush', 'what does prepush run before I push', '推送前检查跑什么'):
            with self.subTest(question):
                hits = wiki.rank(question, routes)
                self.assertEqual((hits[0]['id'], wiki.leading_tie(hits)), ('wiki-helper', []))
        # The alias adds no separate word "pre" or "push": these questions keep the answers they had before it.
        hits = wiki.rank('Which script is wired to the pre-tool-use event to check edits against the wiki?', routes)
        self.assertEqual((hits[0]['id'], wiki.leading_tie(hits)), ('edit-gate', []))
        self.assertNotIn('wiki-helper', [row['id'] for row in wiki.rank("Where would I fix the mobile app's push notification sound?", routes)])

    def test_natural_questions_about_the_pre_push_command_reach_its_route(self):
        spec = importlib.util.spec_from_file_location('wiki_for_prepush_natural', ROOT / 'project-wiki/scripts/wiki.py')
        wiki = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wiki)
        routes = json.loads((ROOT / 'docs/wiki/routes.json').read_text(encoding='utf-8'))['routes']
        # The question the 0.2.42 test rounds asked, and two other ways of asking it.
        for question in ('where is the pre-push command that CI runs', 'what do I run before pushing',
                         '推送前要跑哪个命令'):
            with self.subTest(question):
                hits = wiki.rank(question, routes)
                self.assertEqual((hits[0]['id'], wiki.leading_tie(hits)), ('wiki-helper', []))

    def test_no_base_is_skipped_and_said_so(self):
        self.assertEqual(prepush.base_step('none', None), ('SKIP', 'no base revision given'))

    def test_the_comparison_lists_what_it_did_not_compare(self):
        lines = prepush.comparison_lines({'base_comparison': {
            'status': 'compared', 'compared': 3, 'diagrams_to_review': [],
            'rules_to_review': [{'route_id': 'r', 'rule_id': 'x', 'changed': [{'selector': 'f'}]}],
            'skipped_routes': [{'route_id': 'odd', 'reason': 'base route does not resolve'}]}}, ['added'])
        self.assertEqual(lines, ['status compared; compared 3', 'rule to review r / x: f',
                                 'not compared (coverage is incomplete) odd: base route does not resolve',
                                 'not compared (coverage is incomplete) added: new route, not in the base manifest'])
        self.assertEqual(prepush.comparison_lines({'valid': False, 'error': 'broken'}),
                         ['the comparison did not run: broken'])


if __name__ == '__main__':
    unittest.main()
