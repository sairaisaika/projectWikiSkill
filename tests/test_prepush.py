"""The one pre-push command is what CI's check job runs, so the two reach the same result."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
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


class RetrospectiveReminderTests(unittest.TestCase):
    """The last line of the pre-push command counts what main took in since the last three-step retrospective."""
    PAGE = 'docs/wiki/plan-history/reviews-and-retrospectives.md'

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.git('init', '-q')
        self.write('# Record\n\n### 第一次三步回顾\n\nText.\n')
        self.merge('a retrospective')

    def git(self, *args):
        done = subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid',
                               '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=', *args], stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr.decode(errors='replace'))
        return done.stdout.decode().strip()

    def write(self, content):
        page = self.root / self.PAGE
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(content, encoding='utf-8')

    def merge(self, title):
        """One pull request that holds what the working tree holds, merged into origin/main."""
        if not self.git('for-each-ref', 'refs/remotes/origin/main'):
            self.git('commit', '-q', '--allow-empty', '-m', 'start')
        before = self.git('rev-parse', 'HEAD')
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', title)
        tree = self.git('rev-parse', 'HEAD^{tree}')
        merged = self.git('commit-tree', tree, '-p', before, '-p', 'HEAD', '-m', 'Merge ' + title)
        self.git('reset', '-q', '--hard', merged)
        self.git('update-ref', 'refs/remotes/origin/main', merged)

    def last_line(self):
        """The last line of a run in which every step passes, and its exit code."""
        output = io.StringIO()
        with unittest.mock.patch.object(prepush, 'ROOT', self.root), contextlib.redirect_stdout(output), \
                unittest.mock.patch.object(prepush, 'steps', return_value=[('one', lambda: ('PASS', ''))]):
            code = prepush.main(['--no-tests'])
        return output.getvalue().strip().splitlines()[-1], code

    def test_two_merges_are_counted_and_nothing_is_due(self):
        # S-658
        self.merge('one')
        self.merge('two')
        self.assertEqual(self.last_line(), ('Retrospective: 2 merges into main since the last one; due at 3.', 0))

    def test_the_last_line_says_a_retrospective_is_due(self):
        # S-659
        for title in ('one', 'two', 'three'):
            self.merge(title)
        self.assertEqual(self.last_line(), ('Retrospective due: 3 merges into main since the last one. '
                                            'Write it before starting the next task.', 0))

    def test_a_branch_that_adds_a_retrospective_is_not_told_to_write_one(self):
        # S-660
        for title in ('one', 'two', 'three'):
            self.merge(title)
        self.write('# Record\n\n### 第一次三步回顾\n\nText.\n\n### 第二次三步回顾\n\nText.\n')
        self.assertEqual(self.last_line(), ('Retrospective: this branch adds 1.', 0))

    def test_without_main_the_count_is_said_to_be_unknown(self):
        # S-661
        self.git('update-ref', '-d', 'refs/remotes/origin/main')
        self.assertEqual(self.last_line(), ('Retrospective: cannot count the merges since the last one '
                                            '(origin/main or its history is not in this checkout).', 0))

    def test_an_edit_of_an_old_retrospective_does_not_restart_the_count(self):
        # S-662
        self.merge('one')
        self.write('# Record\n\n### 第一次三步回顾\n\nBetter text.\n')
        self.merge('an edit')
        self.merge('three')
        self.assertTrue(self.last_line()[0].startswith('Retrospective due: 3 merges '), self.last_line()[0])

    def test_a_failed_step_still_fails_the_command(self):
        for title in ('one', 'two', 'three'):
            self.merge(title)
        with unittest.mock.patch.object(prepush, 'ROOT', self.root), contextlib.redirect_stdout(io.StringIO()), \
                unittest.mock.patch.object(prepush, 'steps', return_value=[('one', lambda: ('FAIL', 'x'))]):
            self.assertEqual(prepush.main(['--no-tests']), 1)


if __name__ == '__main__':
    unittest.main()
