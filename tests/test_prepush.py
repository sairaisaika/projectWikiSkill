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
        self.assertEqual(quick, [*names[:-2], 'plan tests'])

    def test_a_quick_run_reads_the_plan(self):
        # S-896
        with unittest.mock.patch.object(prepush, 'command_step', return_value=('FAIL', '')) as ran:
            step = dict(prepush.steps(SimpleNamespace(no_tests=True, base='none', report=None)))['plan tests']
            self.assertEqual(step(), ('FAIL', ''))
        self.assertEqual(ran.call_args.args[-1], 'test_sbts_criteria.py')

    def test_a_quick_run_says_which_tests_it_left_out(self):
        # S-898
        for options, said in ((['--no-tests'], 'No step failed, but the two test suites did not run here.'),
                              ([], "Ready to push: every step of CI's check job passed here.")):
            output = io.StringIO()
            with contextlib.redirect_stdout(output), unittest.mock.patch.object(prepush, 'steps', return_value=[('one', lambda: ('PASS', ''))]):
                self.assertEqual(prepush.main(options), 0)
            self.assertIn(said, output.getvalue().splitlines())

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
    UNKNOWN = ('Retrospective: cannot count the merges since the last one '
               '(origin/main, its history or the page of retrospectives cannot be read here).')

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.git('init', '-q')
        self.git('commit', '-q', '--allow-empty', '-m', 'start')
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
        """One pull request that holds what the working tree holds, merged into origin/main. It has two commits and a
        merge of its own, so commits and merges off main's own line are there to be miscounted."""
        before = self.git('rev-parse', 'HEAD')
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', title)
        tree = self.git('rev-parse', 'HEAD^{tree}')
        side = self.git('commit-tree', tree, '-p', before, '-m', 'side of ' + title)
        inner = self.git('commit-tree', tree, '-p', 'HEAD', '-p', side, '-m', 'a merge inside ' + title)
        merged = self.git('commit-tree', tree, '-p', before, '-p', inner, '-m', 'Merge ' + title)
        self.git('reset', '-q', '--hard', merged)
        self.git('update-ref', 'refs/remotes/origin/main', merged)
        return merged

    def branch_from(self, commit):
        """HEAD on a branch of one commit that starts at an older commit of main."""
        self.git('reset', '-q', '--hard', commit)
        self.git('commit', '-q', '--allow-empty', '-m', 'on the branch')

    def last_line(self, status='PASS'):
        """The last line of a run whose one step ends with this status, and its exit code."""
        output = io.StringIO()
        with unittest.mock.patch.object(prepush, 'ROOT', self.root), contextlib.redirect_stdout(output), \
                unittest.mock.patch.object(prepush, 'steps', return_value=[('one', lambda: (status, ''))]):
            code = prepush.main(['--no-tests'])
        return output.getvalue().strip().splitlines()[-1], code

    def test_a_pushed_branch_is_compared_with_its_last_push_too(self):
        # S-897: CI compares a push with the commit it replaced
        def bases(base=prepush.MAIN):
            with unittest.mock.patch.object(prepush, 'ROOT', self.root), unittest.mock.patch.object(prepush, 'base_step') as compared:
                for name, step in prepush.steps(SimpleNamespace(no_tests=True, base=base, report=None)):
                    if 'comparison' in name:
                        step()
                return [call.args[0] for call in compared.call_args_list]
        self.git('checkout', '-q', '-b', 'topic')
        self.assertEqual(bases(), [prepush.MAIN])
        self.git('commit', '-q', '--allow-empty', '-m', 'pushed')
        self.git('update-ref', 'refs/remotes/origin/topic', 'HEAD')
        self.git('commit', '-q', '--allow-empty', '-m', 'not pushed yet')
        self.assertEqual(bases(), [prepush.MAIN, 'refs/remotes/origin/topic'])
        self.assertEqual(bases('HEAD'), ['HEAD'])
        self.git('checkout', '-q', '--detach')
        self.assertEqual(bases(), [prepush.MAIN])

    def test_two_merges_are_counted_and_nothing_is_due(self):
        # S-658
        self.merge('one')
        self.merge('two')
        self.git('commit', '-q', '--allow-empty', '-m', 'straight onto main')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.assertEqual(self.last_line(), ('Retrospective: 2 merges into main since the last one; due at 3.', 0))

    def test_the_last_line_says_a_retrospective_is_due(self):
        # S-659
        older = self.merge('one')
        self.merge('two')
        self.merge('three')
        self.branch_from(older)
        self.assertEqual(self.last_line(), ('Retrospective due: 3 merges into main since the last one. '
                                            'Write it before starting the next task.', 0))

    def test_a_branch_that_adds_a_retrospective_is_not_told_to_write_one(self):
        # S-660
        for title in ('one', 'two', 'three'):
            self.merge(title)
        self.write('# Record\n\n### 第一次三步回顾\n\nText.\n\n### 第二次三步回顾\n\nText.\n')
        self.assertEqual(self.last_line(), ('Retrospective: this branch adds 1.', 0))
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'a new retrospective')
        self.assertEqual(self.last_line(), ('Retrospective: this branch adds 1.', 0))

    def test_without_main_the_count_is_said_to_be_unknown(self):
        # S-661
        self.git('update-ref', '-d', 'refs/remotes/origin/main')
        self.assertEqual(self.last_line(), (self.UNKNOWN, 0))

    def test_a_checkout_cut_off_after_the_last_retrospective_says_it_cannot_count(self):
        # S-663
        for title in ('one', 'two', 'three'):
            self.merge(title)
        self.assertTrue(self.last_line()[0].startswith('Retrospective due: 3 merges '), self.last_line()[0])
        (self.root / '.git/shallow').write_text(self.git('rev-parse', 'HEAD~1') + '\n', encoding='ascii')
        self.assertEqual(self.git('rev-list', '--count', '--first-parent', 'HEAD'), '2')
        self.assertEqual(self.last_line(), (self.UNKNOWN, 0))

    def test_a_page_that_is_missing_or_holds_no_retrospective_says_it_cannot_count(self):
        (self.root / self.PAGE).unlink()
        self.assertEqual(self.last_line(), (self.UNKNOWN, 0))
        with unittest.mock.patch.object(prepush, 'RETROSPECTIVES', 'other.md'):
            (self.root / 'other.md').write_text('text\n', encoding='utf-8')
            self.assertEqual(self.last_line(), (self.UNKNOWN, 0))

    def test_an_edit_of_an_old_retrospective_does_not_restart_the_count(self):
        # S-662
        self.merge('one')
        self.write('# Record\n\n### 第一次三步回顾\n\nBetter text.\n')
        self.merge('an edit')
        self.merge('three')
        self.assertTrue(self.last_line()[0].startswith('Retrospective due: 3 merges '), self.last_line()[0])

    def test_a_reworded_heading_does_not_restart_the_count(self):
        # S-664
        self.merge('one')
        self.merge('two')
        self.write('# Record\n\n### 第1次三步回顾\n\nText.\n')
        self.merge('a reworded heading')
        self.assertTrue(self.last_line()[0].startswith('Retrospective due: 3 merges '), self.last_line()[0])

    def test_a_branch_that_rewords_an_old_heading_adds_no_retrospective(self):
        # S-665
        for title in ('one', 'two', 'three'):
            self.merge(title)
        due = self.last_line()
        self.assertTrue(due[0].startswith('Retrospective due: 3 merges '), due[0])
        self.write('# Record\n\n### 第1次三步回顾\n\nText.\n')
        self.assertEqual(self.last_line(), due)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'a reworded heading')
        self.assertEqual(self.last_line(), due)
        self.write('# Record\n\nText without its heading.\n')
        self.assertEqual(self.last_line(), due)

    def test_another_heading_that_names_retrospectives_is_no_retrospective(self):
        for title in ('one', 'two', 'three'):
            self.merge(title)
        self.write('# Record\n\n### 第一次三步回顾\n\nText.\n\n### 关于三步回顾的说明\n\n### 例子 三步回顾\n\n#### 第二次三步回顾\n')
        self.assertTrue(self.last_line()[0].startswith('Retrospective due: 3 merges '), self.last_line()[0])

    def test_a_branch_without_the_newest_retrospective_of_main_still_adds_its_own(self):
        older = self.merge('one')
        self.write('# Record\n\n### 第一次三步回顾\n\nText.\n\n### 第二次三步回顾\n\nText.\n')
        self.merge('a second retrospective')
        self.branch_from(older)
        self.assertEqual(self.last_line()[0], 'Retrospective: 0 merges into main since the last one; due at 3.')
        self.write('# Record\n\n### 第一次三步回顾\n\nText.\n\n### 第三次三步回顾\n\nText.\n')
        self.assertEqual(self.last_line()[0], 'Retrospective: this branch adds 1.')

    def test_a_failed_step_still_fails_the_command_and_the_line_is_still_last(self):
        for title in ('one', 'two', 'three'):
            self.merge(title)
        self.assertEqual(self.last_line('FAIL'), ('Retrospective due: 3 merges into main since the last one. '
                                                  'Write it before starting the next task.', 1))


if __name__ == '__main__':
    unittest.main()
