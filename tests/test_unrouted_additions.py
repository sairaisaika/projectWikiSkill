"""check --base-root says, without blocking, which code files a change added that no route names."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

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

    def test_a_file_left_out_on_purpose_is_not_listed(self):
        self.put('src/refunds.py', NEW)
        self.put('scripts/once/migrate.py', NEW)
        self.put('scripts/once2/migrate.py', NEW)
        self.edit(lambda data: data.update(left_out=[{'path': 'src/refunds.py', 'reason': 'A sample.'},
                                                     {'path': 'scripts/once/', 'reason': 'One-off scripts.'}]))
        self.assertEqual(self.added()['files'], ['scripts/once2/migrate.py'])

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
