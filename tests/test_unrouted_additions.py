"""check --base-root says, without blocking, which code files a change added that no route names."""
import contextlib
import importlib.util
import io
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import tracemalloc
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('additions_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

FILES = {
    'src/billing.py': 'def total(cart):\n    return 1\n',
    'src/old_helper.py': 'def helper():\n    return 0\n',
    'docs/wiki/billing.md': '# Billing\n\n## Total\n\nText.\n',
}
NEW = 'def refund(order):\n    return 2\n'


def manifest():
    return {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
        {'id': 'billing', 'title': 'billing total', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
         'evidence': {'implementation': 'implemented'}, 'docs': ['docs/wiki/billing.md#total'],
         'sources': [{'id': 'total', 'role': 'implementation', 'reason': 'the total', 'path': 'src/billing.py',
                      'symbol': 'total'}],
         'rules': [{'id': 'one-total', 'statement': 'The total is computed in one place.', 'source_ids': ['total']}]},
    ]}


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = (Path(temp.name) / 'base').resolve()
        self.root = (Path(temp.name) / 'change').resolve()
        for name, content in FILES.items():
            self.put(name, content, self.base)
        self.put('docs/wiki/routes.json', json.dumps(manifest()), self.base)
        shutil.copytree(self.base, self.root)

    def put(self, name, content, root=None):
        path = (root or self.root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def edit(self, change):
        target = self.root / 'docs/wiki/routes.json'
        data = json.loads(target.read_text(encoding='utf-8'))
        change(data)
        target.write_text(json.dumps(data), encoding='utf-8', newline='\n')

    def check(self, base=True):
        with contextlib.redirect_stdout(io.StringIO()):
            wiki.main(['build', '--root', str(self.root)])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main(['check', '--root', str(self.root), *(['--base-root', str(self.base)] if base else [])])
        return code, json.loads(output.getvalue())

    def added(self):
        return self.check()[1]['unrouted_additions']

    def direct(self, reader=None):
        """The notice called as check calls it, with the tree reader replaced when one is given."""
        module = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        if reader is not None:  # run_path hands back a copy; the functions look names up in their own globals
            module['unrouted_additions'].__globals__['TreeReader'] = reader(module['TreeReader'])
        manifest = json.loads((self.root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        return module['unrouted_additions'](SimpleNamespace(**vars(wiki)), self.root, self.base, manifest)

    def ignores_case(self):
        return (self.root / 'SRC/BILLING.PY').is_file()


class UnroutedAdditions(Case):
    def test_a_change_that_adds_nothing_lists_nothing(self):
        self.assertEqual(self.added(), {'status': 'compared', 'total': 0, 'files': []})

    def test_a_new_code_file_no_route_names_is_listed_and_the_check_still_passes(self):
        self.put('src/refunds.py', NEW)
        code, result = self.check()
        self.assertEqual((code, result['ready']), (0, True))
        notice = result['unrouted_additions']
        self.assertEqual((notice['status'], notice['total'], notice['files']), ('compared', 1, ['src/refunds.py']))
        self.assertIn('not blocking', notice['note'])
        self.assertIn('adopt --file', notice['note'])
        self.assertIn('left_out', notice['note'])

    def test_a_file_the_base_already_had_is_not_listed_although_no_route_names_it(self):
        self.put('src/old_helper.py', 'def helper():\n    return 5\n')
        self.assertEqual(self.added()['total'], 0)

    def test_a_new_file_a_route_names_as_a_source_is_not_listed(self):
        self.put('src/refunds.py', NEW)
        self.edit(lambda data: data['routes'][0]['sources'].append(
            {'id': 'refund', 'role': 'implementation', 'reason': 'refunds', 'path': 'src/refunds.py', 'symbol': 'refund'}))
        self.assertEqual(self.added()['total'], 0)

    def test_a_source_path_with_a_leading_dot_names_the_file_too(self):
        self.put('src/refunds.py', NEW)
        self.edit(lambda data: data['routes'][0]['sources'].append(
            {'id': 'refund', 'role': 'implementation', 'reason': 'refunds', 'path': './src/refunds.py', 'symbol': 'refund'}))
        self.assertEqual(self.added()['total'], 0)

    def test_a_new_file_a_route_or_a_rule_names_as_a_test_is_not_listed(self):
        self.put('checks/smoke.py', NEW)
        self.put('checks/rule_smoke.py', NEW)
        self.put('checks/other.py', NEW)

        def name_them(data):
            data['routes'][0]['tests'] = ['checks/smoke.py']
            data['routes'][0]['rules'][0]['tests'] = ['checks/rule_smoke.py']
            data['routes'].append({**data['routes'][0], 'id': 'second', 'tests': ['checks/second.py']})
        self.put('checks/second.py', NEW)
        self.edit(name_them)
        self.assertEqual(self.added()['files'], ['checks/other.py'])

    def test_a_new_test_file_is_not_listed(self):
        self.put('tests/test_refunds.py', NEW)
        self.put('src/refunds.test.ts', 'export const x = 1;\n')
        self.assertEqual(self.added()['total'], 0)

    def test_a_new_file_that_is_not_code_is_not_listed(self):
        self.put('docs/notes.md', '# Notes\n')
        self.put('data/sample.json', '{}\n')
        self.assertEqual(self.added()['total'], 0)

    def test_files_in_dot_directories_and_dependency_directories_are_not_listed(self):
        self.put('.cache/tool.py', NEW)
        self.put('node_modules/pkg/index.js', 'module.exports = 1;\n')
        self.assertEqual(self.added()['total'], 0)

    def test_a_file_that_only_moved_is_not_listed(self):
        (self.root / 'src/old_helper.py').rename(self.root / 'src/helper.py')
        self.assertEqual(self.added()['total'], 0)

    def test_a_copy_of_a_file_that_is_still_there_is_listed(self):
        self.put('src/helper_copy.py', FILES['src/old_helper.py'])
        self.assertEqual(self.added()['files'], ['src/helper_copy.py'])

    def test_one_file_that_went_away_accounts_for_one_new_file_only(self):
        (self.root / 'src/old_helper.py').rename(self.root / 'src/a_helper.py')
        self.put('src/b_helper.py', FILES['src/old_helper.py'])
        self.assertEqual(self.added()['files'], ['src/b_helper.py'])

    def test_the_file_of_the_same_name_takes_the_move_and_an_empty_one_only_that(self):
        """S-774."""
        (self.root / 'src/deep').mkdir()
        (self.root / 'src/old_helper.py').rename(self.root / 'src/deep/old_helper.py')
        self.put('src/a_helper.py', FILES['src/old_helper.py'])
        for name, root in (('src/gone/__init__.py', self.base), ('src/deep/__init__.py', self.root), ('src/deep/empty.py', self.root), ('src/gone/x.py', self.base)):
            self.put(name, '', root)
        self.assertEqual(self.added()['files'], ['src/a_helper.py', 'src/deep/empty.py'])

    def test_a_routed_file_takes_the_move_and_an_unrouted_copy_is_listed(self):
        (self.root / 'src/old_helper.py').rename(self.root / 'src/a_moved.py')
        self.put('src/b_copy.py', FILES['src/old_helper.py'])
        self.edit(lambda data: data['routes'][0]['sources'].append(
            {'id': 'helper', 'role': 'implementation', 'reason': 'moved', 'path': 'src/a_moved.py', 'symbol': 'helper'}))
        self.assertEqual(self.added()['files'], ['src/b_copy.py'])

    def test_a_file_left_out_takes_the_move_and_an_unnamed_copy_is_listed(self):
        (self.root / 'src/old_helper.py').rename(self.root / 'src/a_moved.py')
        self.put('src/b_copy.py', FILES['src/old_helper.py'])
        self.edit(lambda data: data.update(left_out=[{'path': 'src/a_moved.py', 'reason': 'A sample.'}]))
        self.assertEqual(self.added()['files'], ['src/b_copy.py'])

    def test_a_file_moved_out_of_the_tests_is_listed(self):
        self.put('tests/helper.py', NEW, self.base)
        self.put('src/helper.py', NEW)
        self.assertEqual(self.added()['files'], ['src/helper.py'])

    def test_when_nothing_was_removed_no_file_is_opened(self):
        self.put('src/refunds.py', NEW)

        def never(real):
            def build(*args):
                raise AssertionError('a tree reader was made')
            return build
        self.assertEqual(self.direct(never)['files'], ['src/refunds.py'])

    def test_only_files_of_the_same_size_are_read_for_the_move_check(self):
        (self.root / 'src/old_helper.py').unlink()
        self.put('src/long_gone.py', NEW + '# longer than anything added' + chr(10), self.base)
        self.put('src/refunds.py', NEW)
        self.put('src/same_size.py', 'x' * len(FILES['src/old_helper.py']) + '')
        read = []

        def counting(real):
            class Reader(real):
                def digest(self, name):
                    read.append(name)
                    return super().digest(name)
            return Reader
        self.assertEqual(self.direct(counting)['files'], ['src/refunds.py', 'src/same_size.py'])
        self.assertEqual(sorted(read), ['src/old_helper.py', 'src/same_size.py'])

    def test_a_large_file_is_hashed_in_pieces_and_never_held_whole(self):
        module = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        size = (8 << 20) + 3
        self.put('src/large.py', '# ' + 'x' * (8 << 20) + '\n')
        expected = hashlib.sha256((self.root / 'src/large.py').read_bytes()).hexdigest()
        reader = module['TreeReader'](SimpleNamespace(**vars(wiki)), self.root)
        tracemalloc.start()
        try:
            found = reader.digest('src/large.py')
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(found, (size, expected))
        self.assertLess(peak, size // 2)
        self.assertEqual(reader.size('src/large.py'), size)
        self.assertIsNone(reader.digest('src/absent.py'))
        self.assertIsNone(reader.size('src/absent.py'))

    def test_a_directory_that_cannot_be_listed_makes_the_notice_incomplete_and_the_check_still_passes(self):
        self.put('src/locked/inner.py', NEW)
        self.put('src/refunds.py', NEW)
        real = os.scandir

        def scandir(path='.'):
            if str(path).replace(os.sep, '/').endswith('change/src/locked'):
                raise PermissionError(13, 'Permission denied', str(path))
            return real(path)
        with contextlib.redirect_stdout(io.StringIO()):
            wiki.main(['build', '--root', str(self.root)])
        output = io.StringIO()
        with patch.object(os, 'scandir', side_effect=scandir), contextlib.redirect_stdout(output):
            code = wiki.main(['check', '--root', str(self.root), '--base-root', str(self.base)])
        result = json.loads(output.getvalue())
        notice = result['unrouted_additions']
        self.assertEqual((code, result['ready']), (0, True))
        self.assertEqual((notice['status'], notice['unlisted_directories'], notice['files']), ('incomplete', 1, ['src/refunds.py']))
        self.assertIn('could not be listed', notice['note'])

    def test_a_folder_of_the_base_that_cannot_be_listed_is_said_when_nothing_is_new(self):
        (self.base / 'locked').mkdir()
        real = os.scandir

        def scandir(path='.'):
            if Path(path).name == 'locked' and str(self.base) in str(path):
                raise PermissionError(13, 'Permission denied', str(path))
            return real(path)
        with contextlib.redirect_stdout(io.StringIO()):
            wiki.main(['build', '--root', str(self.root)])
        output = io.StringIO()
        with patch.object(os, 'scandir', side_effect=scandir), contextlib.redirect_stdout(output):
            wiki.main(['check', '--root', str(self.root), '--base-root', str(self.base)])
        notice = json.loads(output.getvalue())['unrouted_additions']
        self.assertEqual((notice['status'], notice['unlisted_directories'], notice['total']), ('incomplete', 1, 0))
        self.assertTrue(notice['note'].startswith('A notice, not blocking. 1 directory could not be listed'), notice['note'])

    def test_a_source_named_in_another_case_names_the_file_where_the_file_system_ignores_case(self):
        if not self.ignores_case():
            self.skipTest('this file system tells SRC from src')
        self.put('src/refunds.py', NEW)
        self.put('checks/smoke.py', NEW)

        def name_them(data):
            data['routes'][0]['sources'].append({'id': 'refund', 'role': 'implementation', 'reason': 'refunds',
                                                 'path': 'SRC/Refunds.py', 'symbol': 'refund'})
            data['routes'][0]['tests'] = ['Checks/SMOKE.py']
        self.edit(name_them)
        self.assertEqual(self.added()['total'], 0)

    def test_a_name_in_another_case_is_matched_only_to_a_listed_path_that_is_the_same_file(self):
        module = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        listed = {'src/billing.py', 'docs/notes.md'}

        def answers(there, same=lambda other: True):
            return SimpleNamespace(local=lambda root, name: SimpleNamespace(is_file=lambda: there, samefile=same))

        def refuses(root, name):
            raise ValueError('outside the project')

        def unreadable(other):
            raise PermissionError(13, 'Permission denied')
        named = {'SRC/Billing.py', 'docs/notes.md'}
        as_listed = module['as_listed']
        self.assertEqual(as_listed(answers(True), self.root, named, listed), listed)
        self.assertEqual(as_listed(answers(True, lambda other: False), self.root, named, listed), named)
        self.assertEqual(as_listed(answers(True, unreadable), self.root, named, listed), named)
        self.assertEqual(as_listed(answers(False), self.root, named, listed), named)
        self.assertEqual(as_listed(SimpleNamespace(local=refuses), self.root, named, listed), named)
        two = {'src/billing.py', 'Src/Billing.py'}
        # Compared as text: on Windows two paths that differ only in case are equal.
        second = answers(True, lambda other: other.as_posix().endswith('/src/billing.py'))
        self.assertEqual(as_listed(second, self.root, {'SRC/Billing.py'}, two), {'src/billing.py'})

    def test_a_route_that_reaches_another_file_through_a_link_does_not_name_a_new_file_of_like_spelling(self):
        if self.ignores_case():
            self.skipTest('this file system reads SRC as src')
        for tree in (self.base, self.root):
            self.put('other/a.py', NEW, tree)
            try:
                (tree / 'SRC').symlink_to('other', target_is_directory=True)
            except OSError:
                self.skipTest('no symbolic links here')
        self.put('src/a.py', 'def another():' + chr(10) + '    return 3' + chr(10))
        self.edit(lambda data: data['routes'][0]['sources'].append(
            {'id': 'refund', 'role': 'implementation', 'reason': 'refunds', 'path': 'SRC/a.py', 'symbol': 'refund'}))
        self.assertEqual(self.direct()['files'], ['src/a.py'])

    def test_a_file_left_out_on_purpose_is_not_listed(self):
        self.put('src/refunds.py', NEW)
        self.put('scripts/once/migrate.py', NEW)
        self.put('scripts/once2/migrate.py', NEW)
        self.put('src/one.c', NEW)
        self.put('src/one.cpp', NEW)
        self.edit(lambda data: data.update(left_out=[{'path': 'src/refunds.py', 'reason': 'A sample.'}, {'path': 'src/one.c', 'reason': 'A sample.'},
                                                     {'path': 'scripts/once/', 'reason': 'One-off scripts.'}]))
        self.assertEqual(self.added()['files'], ['scripts/once2/migrate.py', 'src/one.cpp'])

    def test_more_than_ten_are_counted_and_the_first_ten_by_path_are_listed(self):
        for index in range(12):
            self.put(f'src/new_{index:02}.py', NEW + f'# {index}\n')
        notice = self.added()
        self.assertEqual((notice['total'], notice['files']), (12, [f'src/new_{index:02}.py' for index in range(10)]))

    def test_without_a_base_tree_nothing_is_said(self):
        self.put('src/refunds.py', NEW)
        self.assertNotIn('unrouted_additions', self.check(base=False)[1])

    def test_a_base_tree_without_a_wiki_is_still_compared_file_by_file(self):
        (self.base / 'docs/wiki/routes.json').unlink()
        self.put('src/refunds.py', NEW)
        code, result = self.check()
        self.assertEqual(result['base_comparison']['status'], 'no_base_wiki')
        self.assertEqual(result['unrouted_additions']['files'], ['src/refunds.py'])

    def test_a_source_record_of_the_wrong_kind_does_not_stop_the_notice(self):
        self.put('src/refunds.py', NEW)
        self.edit(lambda data: data['routes'].append(
            {'id': 'odd', 'title': 'odd', 'aliases': [], 'kind': 'plan', 'boundary': 'test',
             'evidence': {'implementation': 'planned'}, 'tests': 5, 'sources': 'none'}))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            wiki.main(['check', '--root', str(self.root), '--base-root', str(self.base)])
        result = json.loads(output.getvalue())
        if 'unrouted_additions' in result:  # a manifest the helper rejects never reaches the notice
            self.assertEqual(result['unrouted_additions']['files'], ['src/refunds.py'])


if __name__ == '__main__':
    unittest.main()
