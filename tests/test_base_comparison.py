"""check --base-root: a rule or diagram left unchanged while a symbol it cites changed since the base tree."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import unittest.mock

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki_base_comparison', REPO / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

DELAY = {'source_id': 'delay', 'path': 'src/recovery.py', 'selector': 'retry_delay', 'compared': 'symbol'}
HANDLER = {'source_id': 'handler', 'path': 'src/recovery.py', 'selector': 'next_action', 'compared': 'symbol'}
RETRY_RULE = {'route_id': 'recovery', 'rule_id': 'bounded-retry', 'changed': [DELAY]}
STATE = 'docs/wiki/engineering-contracts.md#recovery-state'
SEQUENCE = 'docs/wiki/engineering-contracts.md#recovery-sequence'


class BaselineCheckTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        top = Path(self.temporary.name).resolve()
        self.base, self.head = top / 'base', top / 'head'
        for root in (self.base, self.head):
            shutil.copytree(REPO / 'evals/fixture-project', root, ignore=shutil.ignore_patterns('__pycache__'))

    def call(self, *args, root=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(root or self.head)])
        return code, json.loads(output.getvalue())

    def compare(self):
        """Rebuild the head index as a pull request would, then compare with the base tree."""
        self.assertEqual(self.call('build')[0], 0)
        code, report = self.call('check', '--base-root', str(self.base))
        return code, report['base_comparison']

    def edit(self, name, old, new, root=None):
        path = (root or self.head) / name
        content = path.read_text(encoding='utf-8')
        self.assertIn(old, content)
        path.write_text(content.replace(old, new, 1), encoding='utf-8', newline='\n')

    def exhaust_at_five(self):
        self.edit('src/recovery.py', 'return None if attempt >= MAX_RETRIES else', 'return None if attempt >= 5 else')

    def diagrams(self, baseline):
        return {row['diagram']: row['changed'] for row in baseline['diagrams_to_review']}

    def test_identical_trees_compare_clean(self):
        code, baseline = self.compare()
        self.assertEqual(code, 0)
        self.assertEqual(baseline['status'], 'compared')
        self.assertEqual((baseline['rules_to_review'], baseline['diagrams_to_review'], baseline['skipped_routes']), ([], [], []))
        self.assertGreater(baseline['compared']['rules'], 5)
        self.assertGreater(baseline['compared']['diagrams'], 3)
        self.assertNotIn('next', baseline)

    def test_plain_check_is_unchanged_without_the_flag(self):
        self.exhaust_at_five()
        self.assertEqual(self.call('build')[0], 0)
        code, report = self.call('check')
        self.assertEqual(code, 0)
        self.assertNotIn('base_comparison', report)

    def test_changed_symbol_names_the_rule_and_diagrams_that_cite_it_after_the_rebuild(self):
        self.exhaust_at_five()
        code, baseline = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual(baseline['rules_to_review'], [RETRY_RULE])
        # The architecture view cites next_action in the same file; only retry_delay changed.
        self.assertEqual(self.diagrams(baseline), {STATE: [DELAY], SEQUENCE: [DELAY]})
        self.assertTrue(all(row['route_id'] == 'recovery' for row in baseline['diagrams_to_review']))
        self.assertIn('review', baseline['next'])

    def test_changes_outside_the_cited_symbols_name_nothing(self):
        self.edit('src/recovery.py', '\n\ndef retry_delay', '\n\n# moved down by two lines\n\ndef retry_delay')
        self.edit('src/recovery.py', 'BACKOFF_MS = 25', 'BACKOFF_MS = 25  # base delay')
        code, baseline = self.compare()
        self.assertEqual(code, 0)
        self.assertEqual((baseline['rules_to_review'], baseline['diagrams_to_review']), ([], []))

    def test_comments_and_formatting_inside_a_cited_definition_are_not_a_change(self):
        self.edit('src/recovery.py', "        return 'failed', 'exhausted'\n",
                  "        # exhausted: stop before permission to send\n\n        return ('failed',\n                'exhausted')\n")
        self.edit('src/recovery.py', 'return None if attempt >= MAX_RETRIES else BACKOFF_MS * 2 ** attempt',
                  'return None if attempt >= MAX_RETRIES else BACKOFF_MS * 2**attempt  # doubled each attempt')
        code, base = self.compare()
        self.assertEqual(code, 0)
        self.assertEqual((base['rules_to_review'], base['diagrams_to_review']), ([], []))

    def test_a_changed_decorator_or_docstring_on_a_cited_definition_is_a_change(self):
        for old, new in [('def retry_delay(attempt):\n', 'def retry_delay(attempt):\n    """Delay in ms, or None once exhausted."""\n'),
                         ('\n\ndef retry_delay(attempt):', '\n\ndef checked(function):\n    return function\n\n\n@checked\ndef retry_delay(attempt):')]:
            with self.subTest(new=new[:30]):
                self.setUp()
                self.edit('src/recovery.py', old, new)
                code, base = self.compare()
                self.assertEqual(code, 1)
                self.assertEqual(base['rules_to_review'], [RETRY_RULE])

    def test_a_changed_type_comment_in_a_cited_definition_is_a_change(self):
        for root, kind in [(self.base, 'int'), (self.head, 'str')]:
            self.edit('src/recovery.py', "    if type(attempt) is not int or attempt < 0:",
                      f"    limit = MAX_RETRIES  # type: {kind}\n    if type(attempt) is not int or attempt < 0:", root=root)
        self.assertEqual(self.call('build', root=self.base)[0], 0)
        code, base = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual(base['rules_to_review'], [RETRY_RULE])

    def test_a_misplaced_type_comment_does_not_break_the_comparison(self):
        # Valid Python that the type-comment parser rejects must still be compared.
        for root in (self.base, self.head):
            self.edit('src/recovery.py', "def retry_delay(attempt):\n",
                      "def retry_delay(attempt):\n    pass  # type: int\n", root=root)
        self.assertEqual(self.call('build', root=self.base)[0], 0)
        code, base = self.compare()
        self.assertEqual(code, 0)
        self.assertEqual(base['rules_to_review'], [])
        self.exhaust_at_five()
        self.assertEqual(self.compare()[1]['rules_to_review'], [RETRY_RULE])

    def test_a_needle_source_is_compared_by_its_own_line(self):
        self.edit('src/recovery.py', 'MAX_RETRIES = 2', 'MAX_RETRIES = 2  # cap')
        code, baseline = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual(baseline['rules_to_review'], [{'route_id': 'recovery', 'rule_id': 'bounded-retry', 'changed': [
            {'source_id': 'limit', 'path': 'src/recovery.py', 'selector': 'MAX_RETRIES = 2', 'compared': 'line'}]}])
        self.assertEqual(baseline['diagrams_to_review'], [])

    def test_a_statement_revised_in_the_same_change_is_not_listed(self):
        self.exhaust_at_five()
        self.edit('docs/wiki/routes.json', 'At attempt 2, a backoff retry becomes failed/exhausted',
                  'At attempt 5, a backoff retry becomes failed/exhausted')
        code, baseline = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual(baseline['rules_to_review'], [])
        self.assertEqual(set(self.diagrams(baseline)), {STATE, SEQUENCE})

    def test_a_diagram_section_edited_in_the_same_change_is_not_listed(self):
        self.exhaust_at_five()
        self.edit('docs/wiki/engineering-contracts.md', 'Retry-limit\nchecking precedes permission to send.',
                  'Retry-limit\nchecking precedes permission to send. Exhaustion now starts at attempt 5.')
        code, baseline = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual(set(self.diagrams(baseline)), {STATE})

    def test_two_changed_symbols_are_both_reported(self):
        self.exhaust_at_five()
        self.edit('src/recovery.py', "return 'failed', 'exhausted'", "return 'failed', 'gave-up'")
        baseline = self.compare()[1]
        self.assertEqual(baseline['rules_to_review'], [dict(RETRY_RULE, changed=[HANDLER, DELAY])])
        self.assertEqual(self.diagrams(baseline)[SEQUENCE], [HANDLER, DELAY])
        self.assertIn('docs/wiki/project-views.md#architecture', self.diagrams(baseline))

    def test_a_rule_or_route_that_is_new_in_the_head_is_not_listed(self):
        manifest = json.loads((self.base / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        recovery = next(row for row in manifest['routes'] if row['id'] == 'recovery')
        recovery['rules'], recovery['diagrams'] = [], []
        (self.base / 'docs/wiki/routes.json').write_text(json.dumps(manifest), encoding='utf-8')
        self.exhaust_at_five()
        code, baseline = self.compare()
        self.assertEqual(code, 0)
        self.assertEqual((baseline['rules_to_review'], baseline['diagrams_to_review']), ([], []))

    def test_a_cited_source_that_does_not_resolve_in_the_base_is_listed_not_skipped(self):
        self.edit('src/recovery.py', 'def retry_delay', 'def retry_backoff', root=self.base)
        code, base = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual(base['skipped_routes'], [])
        self.assertEqual(base['rules_to_review'], [dict(RETRY_RULE, changed=[dict(DELAY, compared='unresolved_in_base')])])

    def test_an_unrelated_defect_in_the_base_route_does_not_hide_a_changed_symbol(self):
        self.edit('docs/wiki/routes.json', '"docs/wiki/engineering-contracts.md#recovery"',
                  '"docs/wiki/engineering-contracts.md#no-such-anchor"', root=self.base)
        self.exhaust_at_five()
        code, base = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual((base['skipped_routes'], base['rules_to_review']), ([], [RETRY_RULE]))

    def test_a_malformed_base_route_is_skipped_and_named(self):
        manifest = json.loads((self.base / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        next(row for row in manifest['routes'] if row['id'] == 'recovery')['rules'] = 'not a list'
        (self.base / 'docs/wiki/routes.json').write_text(json.dumps(manifest), encoding='utf-8')
        self.exhaust_at_five()
        base = self.compare()[1]
        self.assertEqual([row['route_id'] for row in base['skipped_routes']], ['recovery'])
        self.assertEqual(base['rules_to_review'], [])

    def head_manifest(self):
        return json.loads((self.head / 'docs/wiki/routes.json').read_text(encoding='utf-8'))

    def save_head(self, manifest):
        (self.head / 'docs/wiki/routes.json').write_text(json.dumps(manifest), encoding='utf-8')

    def test_dropping_the_changed_source_from_a_rule_does_not_hide_it(self):
        self.exhaust_at_five()
        manifest = self.head_manifest()
        rule = next(row for row in manifest['routes'] if row['id'] == 'recovery')['rules'][0]
        rule['source_ids'] = ['handler', 'limit']
        self.save_head(manifest)
        code, base = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual(base['rules_to_review'], [RETRY_RULE])

    def test_a_cited_source_removed_from_the_route_is_listed_as_removed(self):
        manifest = self.head_manifest()
        route = next(row for row in manifest['routes'] if row['id'] == 'recovery')
        route['sources'] = [item for item in route['sources'] if item['id'] != 'limit']
        route['rules'][0]['source_ids'] = ['handler', 'delay']
        route.pop('engineering', None)
        self.save_head(manifest)
        self.assertEqual(self.call('build')[0], 0, 'fixture route should stay valid without the limit source')
        code, base = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual(base['rules_to_review'], [dict(RETRY_RULE, changed=[
            {'source_id': 'limit', 'path': 'src/recovery.py', 'selector': 'MAX_RETRIES = 2', 'compared': 'removed'}])])

    def test_a_needle_outside_python_is_compared_by_the_whole_file(self):
        self.edit('src/provider.ts', 'export interface ExternalSource', '// reviewed\nexport interface ExternalSource')
        code, base = self.compare()
        self.assertEqual(code, 1)
        compared = {item['compared'] for row in base['rules_to_review'] for item in row['changed']}
        self.assertEqual(compared, {'file'})
        self.assertIn(('project-views', 'libraries-not-services'), [(row['route_id'], row['rule_id']) for row in base['rules_to_review']])

    def test_line_endings_alone_are_not_a_change(self):
        for path in self.base.rglob('*'):
            if path.is_file() and path.suffix in ('.py', '.md', '.ts', '.json'):
                path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        code, base = self.compare()
        self.assertEqual(code, 0)
        self.assertEqual((base['rules_to_review'], base['diagrams_to_review'], base['skipped_routes']), ([], [], []))

    def test_a_statement_changed_only_in_whitespace_does_not_acknowledge(self):
        self.exhaust_at_five()
        self.edit('docs/wiki/routes.json', 'At attempt 2, a backoff retry becomes failed/exhausted',
                  'At attempt 2,  a backoff  retry becomes failed/exhausted')
        self.assertEqual(self.compare()[1]['rules_to_review'], [RETRY_RULE])

    def add_binary_diagram(self):
        for root in (self.base, self.head):
            (root / 'docs/wiki/recovery.png').write_bytes(b'\x89PNG\r\n\x1a\n' + b'\xff' * 16)
            manifest = json.loads((root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
            next(row for row in manifest['routes'] if row['id'] == 'recovery')['diagrams'].append(
                {'path': 'docs/wiki/recovery.png', 'kind': 'sequence', 'question': 'Same decision as an image?',
                 'scope': 'Synthetic binary diagram.', 'source_ids': ['delay']})
            (root / 'docs/wiki/routes.json').write_text(json.dumps(manifest), encoding='utf-8')
            self.assertEqual(self.call('build', root=root)[0], 0)

    def test_a_binary_diagram_target_is_compared_by_its_bytes(self):
        self.add_binary_diagram()
        self.exhaust_at_five()
        code, base = self.compare()
        self.assertEqual(code, 1)
        self.assertIn('docs/wiki/recovery.png', self.diagrams(base))
        (self.head / 'docs/wiki/recovery.png').write_bytes(b'\x89PNG\r\n\x1a\n' + b'\xfe' * 16)
        self.assertNotIn('docs/wiki/recovery.png', self.diagrams(self.compare()[1]))

    def test_an_unreadable_base_manifest_is_reported_and_does_not_fail(self):
        for content in ['{not json', '[' * 200000]:
            with self.subTest(size=len(content)):
                (self.base / 'docs/wiki/routes.json').write_text(content, encoding='utf-8')
                self.exhaust_at_five() if 'attempt >= 5' not in (self.head / 'src/recovery.py').read_text(encoding='utf-8') else None
                code, base = self.compare()
                self.assertEqual(code, 0)
                self.assertEqual(base['status'], 'base_wiki_invalid')
                self.assertIn('detail', base)

    def test_no_git_runs_for_rules_that_did_not_opt_in(self):
        self.exhaust_at_five()
        self.assertEqual(self.call('build')[0], 0)
        with unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=AssertionError('Git must not run')):
            code, report = self.call('check', '--base-root', str(self.base))
        self.assertEqual(code, 1)
        self.assertEqual(report['base_comparison']['rules_to_review'], [RETRY_RULE])

    def test_a_base_tree_without_a_wiki_has_nothing_to_compare(self):
        (self.base / 'docs/wiki/routes.json').unlink()
        self.exhaust_at_five()
        code, baseline = self.compare()
        self.assertEqual(code, 0)
        self.assertEqual(baseline, {'status': 'no_base_wiki', 'compared': {'rules': 0, 'diagrams': 0},
                                    'rules_to_review': [], 'diagrams_to_review': [], 'skipped_routes': []})

    def test_a_baseline_root_that_is_not_a_directory_is_an_explicit_error(self):
        self.assertEqual(self.call('build')[0], 0)
        code, report = self.call('check', '--base-root', str(self.base / 'missing'))
        self.assertEqual(code, 1)
        self.assertFalse(report['valid'])
        self.assertIn('base root', report['error'].lower())

    def test_a_stale_head_index_still_fails_and_still_reports_the_comparison(self):
        self.exhaust_at_five()
        code, report = self.call('check', '--base-root', str(self.base))
        self.assertEqual((code, report['snapshot_stale']), (1, True))
        self.assertEqual(report['base_comparison']['rules_to_review'], [RETRY_RULE])

    def test_the_base_tree_is_never_written(self):
        before = {path.relative_to(self.base).as_posix(): path.read_bytes() for path in self.base.rglob('*') if path.is_file()}
        self.exhaust_at_five()
        self.compare()
        after = {path.relative_to(self.base).as_posix(): path.read_bytes() for path in self.base.rglob('*') if path.is_file()}
        self.assertEqual(before, after)


class BaselineReceiptTests(unittest.TestCase):
    """A current review receipt is the retained acknowledgement for a rule."""

    def setUp(self):
        try:
            capability = subprocess.run(['git', '--no-lazy-fetch', '--version'], capture_output=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            self.skipTest('Receipt tests require Git 2.45+ with --no-lazy-fetch support')
        if capability.returncode:
            self.skipTest('Receipt tests require Git 2.45+ with --no-lazy-fetch support')
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        top = Path(self.temporary.name).resolve()
        self.base, self.head = top / 'base', top / 'head'
        for root in (self.base, self.head):
            shutil.copytree(REPO / 'evals/fixture-project', root, ignore=shutil.ignore_patterns('__pycache__'))
        service = self.head / 'src/service.py'
        service.write_text(service.read_text(encoding='utf-8').replace(
            "return {'ok': True, 'data': rows}", "return {'ok': True, 'data': list(rows)}"), encoding='utf-8', newline='\n')
        manifest = json.loads((self.head / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        rule = next(row for row in manifest['routes'] if row['id'] == 'public-api')['rules'][0]
        rule['review'] = {'section': 'docs/wiki/interfaces.md#public-api'}
        (self.head / 'docs/wiki/routes.json').write_text(json.dumps(manifest), encoding='utf-8')
        self.git('init', '-q')
        self.git('config', 'user.name', 'Synthetic reviewer')
        self.git('config', 'user.email', 'review@example.invalid')
        self.git('add', '--all')
        self.git('commit', '-qm', 'Synthetic change')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.head), *args], capture_output=True, text=True, check=True).stdout

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.head)])
        return code, json.loads(output.getvalue())

    def rules(self):
        self.assertEqual(self.call('build')[0], 0)
        baseline = self.call('check', '--base-root', str(self.base))[1]['base_comparison']
        return [(row['route_id'], row['rule_id']) for row in baseline['rules_to_review']]

    def test_an_opted_in_rule_without_a_recorded_review_is_listed(self):
        self.assertEqual(self.rules(), [('public-api', 'failure-not-empty')])

    def test_a_current_receipt_acknowledges_the_changed_symbol(self):
        revision = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', revision,
                                   '--repository-url', 'https://example.invalid/public-fixture')[0], 0)
        self.assertEqual(self.rules(), [])

    def test_a_receipt_recorded_before_a_further_change_no_longer_acknowledges_it(self):
        revision = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', revision,
                                   '--repository-url', 'https://example.invalid/public-fixture')[0], 0)
        service = self.head / 'src/service.py'
        service.write_text(service.read_text(encoding='utf-8').replace('list(rows)', 'tuple(rows)'), encoding='utf-8', newline='\n')
        self.assertEqual(self.rules(), [('public-api', 'failure-not-empty')])


if __name__ == '__main__':
    unittest.main()
