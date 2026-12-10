"""check --base-root says, without blocking, when a change adds something that resembles a registered single implementation."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('notice_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

PANEL = 'export function TherapistChatPanel() {\n  return null;\n}\n'
FILES = {
    'src/chat/TherapistChatPanel.tsx': PANEL,
    'tools/report.py': 'def build_summary_table(rows):\n    return rows\n',
    'docs/wiki/chat.md': '# Chat\n\n## Panel\n\nText.\n',
}


def manifest(reuse=True):
    flag = {'reuse': True} if reuse else {}
    return {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
        {'id': 'chat-panel', 'title': 'split chat panel', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
         'evidence': {'implementation': 'implemented'}, 'docs': ['docs/wiki/chat.md#panel'],
         'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the panel',
                      'path': 'src/chat/TherapistChatPanel.tsx', 'needle': 'export function TherapistChatPanel('}],
         'rules': [{'id': 'one-panel', 'statement': 'The split chat panel has one implementation.',
                    'source_ids': ['impl'], **flag}]},
        {'id': 'summary', 'title': 'summary table', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
         'evidence': {'implementation': 'implemented'},
         'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the table', 'path': 'tools/report.py',
                      'symbol': 'build_summary_table'}],
         'rules': [{'id': 'one-table', 'statement': 'Summaries come from one function.', 'source_ids': ['impl'], **flag}]},
    ]}


class NoticeCase(unittest.TestCase):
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

    def check(self, *extra, base=True):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            wiki.main(['build', '--root', str(self.root)])
        output = io.StringIO()
        args = ['check', '--root', str(self.root), *(['--base-root', str(self.base)] if base else []), *extra]
        with contextlib.redirect_stdout(output):
            code = wiki.main(args)
        return code, json.loads(output.getvalue())

    def notices(self):
        return self.check()[1]['reuse_notices']


class Notices(NoticeCase):
    def test_a_new_export_that_resembles_the_single_implementation_is_named(self):
        self.put('src/patient/PatientChatPanel.tsx', 'export function PatientChatPanel() {\n  return null;\n}\n')
        report = self.notices()
        self.assertEqual(report['total'], 1)
        notice = report['notices'][0]
        self.assertEqual((notice['path'], notice['symbol'], notice['line']), ('src/patient/PatientChatPanel.tsx', 'PatientChatPanel', 1))
        self.assertEqual(notice['resembles'], {'route_id': 'chat-panel', 'rule_id': 'one-panel',
                                               'path': 'src/chat/TherapistChatPanel.tsx', 'symbol': 'TherapistChatPanel'})
        self.assertEqual(notice['shared'], ['chat', 'panel'])
        self.assertIn('one implementation', notice['statement'])

    def test_a_notice_does_not_fail_the_check(self):
        self.put('src/patient/PatientChatPanel.tsx', 'export function PatientChatPanel() {}\n')
        code, report = self.check()
        self.assertEqual(code, 0)
        self.assertTrue(report['ready'])
        self.assertIn('not blocking', report['reuse_notices']['note'])

    def test_a_new_file_that_uses_the_original_is_not_a_duplicate(self):
        self.put('src/patient/PatientChatPanel.tsx',
                 'import { TherapistChatPanel } from "../chat/TherapistChatPanel";\n'
                 'export function PatientChatPanel() {\n  return TherapistChatPanel();\n}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_sharing_one_word_or_only_generic_words_is_not_enough(self):
        self.put('src/a/SettingsPanel.tsx', 'export function SettingsPanel() {}\n')
        self.put('src/a/ChatBadge.tsx', 'export function ChatBadge() {}\n')
        self.put('src/a/ListPanelView.tsx', 'export function TherapistListView() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_a_moved_declaration_is_not_new(self):
        self.put('src/old/PatientChatPanel.tsx', 'export function PatientChatPanel() {}\n', self.base)
        self.put('src/new/PatientChatPanel.tsx', 'export function PatientChatPanel() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_test_files_are_not_looked_at(self):
        self.put('src/__tests__/PatientChatPanel.test.tsx', 'export function PatientChatPanel() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_an_export_added_to_an_existing_file_is_noticed_with_its_line(self):
        self.put('src/patient/page.tsx', 'export function Page() {}\n', self.base)
        self.put('src/patient/page.tsx', 'export function Page() {}\n\nexport const AdminChatPanel = () => null;\n')
        notice = self.notices()['notices'][0]
        self.assertEqual((notice['symbol'], notice['line']), ('AdminChatPanel', 3))

    def test_a_resembling_export_that_was_already_there_is_not_reported_again(self):
        self.put('src/patient/PatientChatPanel.tsx', 'export function PatientChatPanel() {}\n', self.base)
        self.put('src/patient/PatientChatPanel.tsx', '// touched\nexport function PatientChatPanel() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_a_new_export_in_the_originals_own_file_is_not_a_duplicate(self):
        self.put('src/chat/TherapistChatPanel.tsx', PANEL + '\nexport function TherapistChatPanelHeader() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_a_second_declaration_of_the_same_name_elsewhere_is_noticed(self):
        self.put('src/copy/TherapistChatPanel.tsx', PANEL)
        notice = self.notices()['notices'][0]
        self.assertEqual(notice['path'], 'src/copy/TherapistChatPanel.tsx')

    def test_python_functions_are_compared_too(self):
        self.put('tools/other.py', 'def build_summary_grid(rows):\n    return rows\n\n\ndef _private_summary_table():\n    return 1\n')
        report = self.notices()
        self.assertEqual([(n['symbol'], n['resembles']['symbol']) for n in report['notices']],
                         [('build_summary_grid', 'build_summary_table')])

    def test_at_most_ten_are_listed_and_the_total_is_given(self):
        for number in range(12):
            self.put(f'src/many/Role{number}ChatPanel.tsx', f'export function Role{number}xChatPanel() {{}}\n')
        report = self.notices()
        self.assertEqual((report['total'], len(report['notices'])), (12, 10))


class WhenItDoesNotRun(NoticeCase):
    def test_without_a_base_tree_there_is_no_notice_section(self):
        self.put('src/patient/PatientChatPanel.tsx', 'export function PatientChatPanel() {}\n')
        code, report = self.check(base=False)
        self.assertNotIn('reuse_notices', report)

    def test_without_reuse_rules_the_tree_is_not_walked(self):
        for root in (self.base, self.root):
            self.put('docs/wiki/routes.json', json.dumps(manifest(reuse=False)), root)
        self.put('src/patient/PatientChatPanel.tsx', 'export function PatientChatPanel() {}\n')
        with patch.object(wiki, 'runpy') as loader:
            loader.run_path.side_effect = AssertionError('the adoption module was loaded')
            code, report = self.check()
        self.assertEqual(report['reuse_notices'], {'status': 'no_reuse_rules'})


class NameResemblance(unittest.TestCase):
    def resembles(self, new, existing):
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        return adoption['shared_name_words'](new, existing)

    def test_words_come_from_camel_case_snake_case_and_acronyms(self):
        self.assertEqual(self.resembles('HTTPRetryQueue', 'http_retry_queue_v2'), ['http', 'queue', 'retry'])

    def test_words_shorter_than_three_letters_do_not_count(self):
        self.assertEqual(self.resembles('IdToUrlMap', 'UrlOfIdSet'), [])

    def test_two_shared_words_need_one_that_is_not_generic(self):
        self.assertEqual(self.resembles('UserListPanel', 'OrderListPanel'), [])
        self.assertEqual(self.resembles('InvoiceListPanel', 'InvoiceListView'), ['invoice', 'list'])


if __name__ == '__main__':
    unittest.main()
