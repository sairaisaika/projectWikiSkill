"""A project that sets route_index to live commits a view without positions; queries compute positions when asked.

T-28: branches that edit different sources, or different routes, merge without a conflict in a generated file,
and check passes on the merge without a rebuild.
"""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki_live_index', REPO / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

trial_spec = importlib.util.spec_from_file_location('index_merge_trial', REPO / 'evals/index_merge_trial.py')
trial = importlib.util.module_from_spec(trial_spec)
trial_spec.loader.exec_module(trial)

VIEW = 'docs/wiki/route-index.md'
MACHINE = 'docs/wiki/route-index.json'
SHIFT = '# one\n# two\n# three\n# four\n# five\n'


class LiveIndexCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = (Path(self.temporary.name) / 'project').resolve()
        shutil.copytree(REPO / 'evals/fixture-project', self.root, ignore=shutil.ignore_patterns('__pycache__'))

    def call(self, *args, root=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(root or self.root)])
        return code, output.getvalue()

    def call_json(self, *args, root=None):
        code, output = self.call(*args, root=root)
        return code, json.loads(output)

    def set_mode(self, mode, root=None):
        path = (root or self.root) / 'docs/wiki/routes.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['route_index'] = mode
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

    def go_live(self, root=None):
        self.set_mode('live', root)
        code, built = self.call_json('build', root=root)
        self.assertEqual(code, 0, built)
        return built

    def edit(self, name, old, new, root=None):
        path = (root or self.root) / name
        content = path.read_text(encoding='utf-8')
        self.assertIn(old, content)
        path.write_text(content.replace(old, new, 1), encoding='utf-8', newline='\n')

    def shift(self, name, root=None):
        path = (root or self.root) / name
        path.write_text(SHIFT + path.read_text(encoding='utf-8'), encoding='utf-8', newline='\n')

    def recovery_line(self, result):
        return next(item['line'] for item in result['evidence']['locations']
                    if item['path'] == 'src/recovery.py' and item['role'] == 'implementation')


class LiveIndexTests(LiveIndexCase):
    def test_build_writes_only_the_view_and_removes_the_committed_index(self):
        built = self.go_live()
        self.assertEqual(built['outputs'], [VIEW])
        self.assertEqual(built['removed'], [MACHINE])
        self.assertFalse((self.root / MACHINE).exists())
        view = (self.root / VIEW).read_text(encoding='utf-8')
        self.assertIsNone(re.search(r'`[^`\s]+:\d+`', view), 'the view names no line')
        self.assertIn('`src/recovery.py` `next_action` (implementation)', view)
        self.assertIn('`src/recovery.py` line with `MAX_RETRIES = 2` (contract)', view)
        self.assertIn('Planned; no implementation asserted', view)
        self.assertEqual(self.call_json('build')[1].get('removed'), None)

    def test_a_line_shift_changes_no_generated_file_and_check_still_passes(self):
        self.go_live()
        before = (self.root / VIEW).read_bytes()
        self.shift('src/recovery.py')
        code, report = self.call_json('check')
        self.assertEqual((code, report['snapshot_stale']), (0, False), report)
        self.call_json('build')
        self.assertEqual((self.root / VIEW).read_bytes(), before)

    def test_queries_give_current_lines_without_a_rebuild(self):
        self.go_live()
        code, result = self.call_json('find', 'retry bound', '--json')
        self.assertTrue(result['determinable'], result)
        line = self.recovery_line(result)
        self.shift('src/recovery.py')
        code, result = self.call_json('find', 'retry bound', '--json')
        self.assertEqual(code, 0, result)
        self.assertEqual(self.recovery_line(result), line + 5)
        self.assertTrue(result['authority'].startswith('positions computed from current sources;'))
        code, output = self.call('context', '--file', 'src/recovery.py')
        # The next part is a shell command, quoted for PowerShell on Windows and for sh elsewhere.
        while (more := re.search(r"--cursor'?\s+'?([A-Za-z0-9+/=_-]+)", output.split('--- END CONTENT ---')[-1])):
            output += self.call('context', '--file', 'src/recovery.py', '--cursor', more.group(1))[1]
        self.assertNotIn('stale_index', output)
        self.assertIn(f'src/recovery.py:{line + 5}', output)
        self.assertIn('Freshness: positions were computed from current sources for this answer.', output)

    def test_check_fails_and_writes_nothing_when_the_view_is_missing_stale_or_beside_a_left_over_index(self):
        self.go_live()
        view = self.root / VIEW
        good = view.read_bytes()
        cases = [
            ('missing', lambda: view.unlink(), 'docs/wiki/route-index.md is missing; run build'),
            ('stale', lambda: self.edit('docs/wiki/routes.json', 'Timeout and bounded recovery decisions',
                                        'Timeout and bounded retry decisions'),
             'docs/wiki/route-index.md differs from routes.json; run build'),
            ('left over', lambda: (self.root / MACHINE).write_text('{}\n', encoding='utf-8'),
             'docs/wiki/route-index.json is not used when route_index is live; run build to remove it'),
        ]
        for name, damage, problem in cases:
            with self.subTest(name):
                manifest = (self.root / 'docs/wiki/routes.json').read_bytes()
                damage()
                files = {path: path.read_bytes() for path in (self.root / 'docs/wiki').glob('route-index.*')}
                code, report = self.call_json('check')
                self.assertEqual((code, report['snapshot_stale'], report['view_problems']), (1, True, [problem]))
                self.assertEqual({path: path.read_bytes() for path in (self.root / 'docs/wiki').glob('route-index.*')},
                                 files, 'check writes nothing')
                code, result = self.call_json('find', 'retry bound', '--json')
                self.assertTrue(result['determinable'], 'a query does not wait for the view')
                (self.root / 'docs/wiki/routes.json').write_bytes(manifest)
                (self.root / MACHINE).unlink(missing_ok=True)
                view.write_bytes(good)
        self.assertEqual(self.call_json('check')[0], 0)

    def test_a_changed_bound_source_is_found_by_the_base_comparison_not_by_build(self):
        base = self.root.with_name('base')
        self.go_live()
        shutil.copytree(self.root, base)
        self.edit('src/recovery.py', 'return None if attempt >= MAX_RETRIES else', 'return None if attempt >= 5 else')
        code, built = self.call_json('build')
        self.assertNotIn('rules_to_review', built)
        code, report = self.call_json('check', '--base-root', str(base))
        self.assertEqual(code, 1)
        self.assertEqual([(row['route_id'], row['rule_id']) for row in report['base_comparison']['rules_to_review']],
                         [('recovery', 'bounded-retry')])

    def test_the_mode_is_declared_never_inferred_from_a_missing_index(self):
        (self.root / MACHINE).unlink()
        code, result = self.call_json('find', 'retry bound', '--json')
        self.assertEqual((code, result['reason']), (1, 'stale_index'))
        self.set_mode('committed')
        self.assertEqual(self.call_json('find', 'retry bound', '--json')[1]['reason'], 'stale_index')

    def test_an_unknown_mode_is_refused(self):
        self.set_mode('cache')
        code, report = self.call_json('check')
        self.assertEqual(code, 1)
        self.assertIn('route_index must be committed or live', report['error'])


@unittest.skipUnless(shutil.which('git'), 'git is not available')
class LiveIndexMergeTests(LiveIndexCase):
    """Real branches, merged by git without a rebuild."""

    def git(self, *args, check=True):
        return subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid',
                               '-c', 'commit.gpgsign=false', '-c', 'core.autocrlf=false', *args],
                              capture_output=True, text=True, check=check)

    def start(self):
        self.git('init', '-q', '-b', 'main')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'start')

    def branch(self, name, change):
        self.git('checkout', '-q', '-b', name, 'main')
        change()
        code, built = self.call_json('build')
        self.assertEqual(code, 0, built)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', name)

    def merge(self, first, second):
        self.git('checkout', '-q', first)
        merged = self.git('merge', '--no-edit', '-q', second, check=False)
        conflicted = self.git('diff', '--name-only', '--diff-filter=U').stdout.split()
        return merged.returncode, conflicted

    def test_branches_editing_different_sources_merge_cleanly_and_check_passes(self):
        self.go_live()
        self.start()
        self.branch('heartbeat', lambda: self.shift('src/heartbeat.py'))
        self.branch('tagging', lambda: self.shift('src/tagging.py'))
        self.assertEqual(self.merge('heartbeat', 'tagging'), (0, []))
        code, report = self.call_json('check')
        self.assertEqual((code, report['snapshot_stale']), (0, False), report)

    def test_the_merge_trial_counts_these_merges(self):
        self.go_live()
        self.start()
        self.branch('heartbeat', lambda: self.shift('src/heartbeat.py'))
        self.branch('tagging', lambda: self.edit('docs/wiki/routes.json', 'Model suggestion interface',
                                                 'Model suggestion port'))
        self.assertEqual(self.merge('heartbeat', 'tagging'), (0, []))
        rows = trial.replay(self.root, wiki, 'HEAD')
        self.assertEqual(rows, [{'merge': rows[0]['merge'], 'committed_conflict': False, 'manifest_conflict': False,
                                 'live_conflict': False, 'live_equals_rebuild': True}])
        self.assertEqual(trial.summary(rows)['clean_live_merges_equal_to_rebuild'], 1)

    def test_branches_editing_neighbouring_routes_merge_cleanly_and_check_passes(self):
        self.go_live()
        self.start()
        self.branch('tagger', lambda: self.edit('docs/wiki/routes.json', 'Model suggestion interface',
                                                'Model suggestion port'))
        self.branch('rules', lambda: self.edit('docs/wiki/routes.json', 'Effective tags and trust policy',
                                               'Effective tags and the trust policy'))
        self.assertEqual(self.merge('tagger', 'rules'), (0, []))
        code, report = self.call_json('check')
        self.assertEqual((code, report['snapshot_stale']), (0, False), report)

    def test_the_committed_index_conflicts_on_the_same_branches(self):
        """The contrast that motivated the live mode: the committed index records lines and file hashes."""
        self.start()
        self.branch('heartbeat', lambda: self.shift('src/heartbeat.py'))
        self.branch('tagging', lambda: self.shift('src/tagging.py'))
        code, conflicted = self.merge('heartbeat', 'tagging')
        self.assertNotEqual(code, 0)
        self.assertIn(VIEW, conflicted)


if __name__ == '__main__':
    unittest.main()
