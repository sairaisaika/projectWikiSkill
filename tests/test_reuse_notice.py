"""check --base-root says, without blocking, when a change adds something that resembles a registered single implementation."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('notice_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

CARD = 'export function OrderSummaryCard() {\n  return null;\n}\n'
FILES = {
    'src/orders/OrderSummaryCard.tsx': CARD,
    'tools/report.py': 'def build_summary_table(rows):\n    return rows\n',
    'docs/wiki/orders.md': '# Orders\n\n## Card\n\nText.\n',
}


def manifest(reuse=True):
    flag = {'reuse': True} if reuse else {}
    return {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
        {'id': 'summary-card', 'title': 'order summary card', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
         'evidence': {'implementation': 'implemented'}, 'docs': ['docs/wiki/orders.md#card'],
         'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the card',
                      'path': 'src/orders/OrderSummaryCard.tsx', 'needle': 'export function OrderSummaryCard('}],
         'rules': [{'id': 'one-card', 'statement': 'The order summary card has one implementation.',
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
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {\n  return null;\n}\n')
        report = self.notices()
        self.assertEqual(report['total'], 1)
        notice = report['notices'][0]
        self.assertEqual((notice['path'], notice['symbol'], notice['line']), ('src/invoices/InvoiceSummaryCard.tsx', 'InvoiceSummaryCard', 1))
        self.assertEqual(notice['resembles'], {'route_id': 'summary-card', 'rule_id': 'one-card',
                                               'path': 'src/orders/OrderSummaryCard.tsx', 'symbol': 'OrderSummaryCard'})
        self.assertEqual(notice['shared'], ['card', 'summary'])
        self.assertIn('one implementation', notice['statement'])

    def test_a_notice_does_not_fail_the_check(self):
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n')
        code, report = self.check()
        self.assertEqual(code, 0)
        self.assertTrue(report['ready'])
        self.assertIn('not blocking', report['reuse_notices']['note'])

    def test_a_new_file_that_uses_the_original_is_not_a_duplicate(self):
        self.put('src/invoices/InvoiceSummaryCard.tsx',
                 'import { OrderSummaryCard } from "../orders/OrderSummaryCard";\n'
                 'export function InvoiceSummaryCard() {\n  return OrderSummaryCard();\n}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_sharing_one_word_or_only_generic_words_is_not_enough(self):
        self.put('src/a/SettingsCard.tsx', 'export function SettingsCard() {}\n')
        self.put('src/a/SummaryBadge.tsx', 'export function SummaryBadge() {}\n')
        self.put('src/a/ListView.tsx', 'export function OrderListView() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_a_moved_declaration_is_not_new(self):
        self.put('src/old/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n', self.base)
        self.put('src/new/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_test_files_are_not_looked_at(self):
        self.put('src/__tests__/InvoiceSummaryCard.test.tsx', 'export function InvoiceSummaryCard() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_an_export_added_to_an_existing_file_is_noticed_with_its_line(self):
        self.put('src/invoices/page.tsx', 'export function Page() {}\n', self.base)
        self.put('src/invoices/page.tsx', 'export function Page() {}\n\nexport const AdminSummaryCard = () => null;\n')
        notice = self.notices()['notices'][0]
        self.assertEqual((notice['symbol'], notice['line']), ('AdminSummaryCard', 3))

    def test_a_resembling_export_that_was_already_there_is_not_reported_again(self):
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n', self.base)
        self.put('src/invoices/InvoiceSummaryCard.tsx', '// touched\nexport function InvoiceSummaryCard() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_a_new_export_in_the_originals_own_file_is_not_a_duplicate(self):
        self.put('src/orders/OrderSummaryCard.tsx', CARD + '\nexport function OrderSummaryCardHeader() {}\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_a_second_declaration_of_the_same_name_elsewhere_is_noticed(self):
        self.put('src/copy/OrderSummaryCard.tsx', CARD)
        notice = self.notices()['notices'][0]
        self.assertEqual(notice['path'], 'src/copy/OrderSummaryCard.tsx')

    def test_python_functions_are_compared_too(self):
        self.put('tools/other.py', 'def build_summary_grid(rows):\n    return rows\n\n\ndef _private_summary_table():\n    return 1\n'
                                   '\n\ndef build_data_table(rows):\n    return rows\n')
        report = self.notices()
        self.assertEqual([(n['symbol'], n['resembles']['symbol']) for n in report['notices']],
                         [('build_summary_grid', 'build_summary_table')])

    def test_at_most_ten_are_listed_and_the_total_is_given(self):
        for number in range(12):
            self.put(f'src/many/Role{number}SummaryCard.tsx', f'export function Role{number}xSummaryCard() {{}}\n')
        report = self.notices()
        self.assertEqual((report['total'], len(report['notices'])), (12, 10))

    def test_a_second_declaration_of_a_short_name_is_noticed_too(self):
        for root in (self.base, self.root):
            self.put('src/lib/cn.ts', 'export function cn() {}\n', root)
            data = manifest()
            data['routes'][0]['sources'][0].update(path='src/lib/cn.ts', needle='export function cn(')
            self.put('docs/wiki/routes.json', json.dumps(data), root)
        self.put('src/other/cn.ts', 'export function cn() {}\n')
        notice = self.notices()['notices'][0]
        self.assertEqual((notice['path'], notice['symbol'], notice['shared']), ('src/other/cn.ts', 'cn', ['cn']))

    def test_a_move_plus_a_further_copy_gives_one_notice(self):
        self.put('src/old/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n', self.base)
        self.put('src/a/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {\n  return 1;\n}\n')
        self.put('src/b/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {\n  return 2;\n}\n')
        report = self.notices()
        self.assertEqual([n['path'] for n in report['notices']], ['src/b/InvoiceSummaryCard.tsx'])

    def test_when_a_file_moved_unchanged_the_copy_is_the_one_reported(self):
        same = 'export function InvoiceSummaryCard() {}\n'
        self.put('src/old/InvoiceSummaryCard.tsx', same, self.base)
        self.put('src/z/InvoiceSummaryCard.tsx', same)
        self.put('src/b/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {\n  return 1;\n}\n')
        report = self.notices()
        self.assertEqual([n['path'] for n in report['notices']], ['src/b/InvoiceSummaryCard.tsx'])

    def test_a_rule_added_together_with_its_implementation_does_not_report_itself(self):
        (self.base / 'src/orders/OrderSummaryCard.tsx').unlink()
        self.assertEqual(self.notices()['total'], 0)

    def test_a_declaration_inside_a_block_comment_or_a_docstring_is_not_one(self):
        self.put('src/invoices/notes.ts', '/*\nexport function InvoiceSummaryCard() {}\n*/\nexport const unrelated = 1;\n')
        self.put('tools/notes.py', '"""Example:\n\ndef build_summary_grid(rows):\n    return rows\n"""\n\n\ndef unrelated():\n    return 1\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_a_declaration_after_a_comment_keeps_its_line_number(self):
        self.put('src/invoices/card.ts', '/* one\n   two */\nexport function InvoiceSummaryCard() {}\n')
        notice = self.notices()['notices'][0]
        self.assertEqual((notice['path'], notice['line']), ('src/invoices/card.ts', 3))

    def test_an_indented_export_and_a_file_that_starts_with_a_byte_order_mark_are_seen(self):
        (self.root / 'src/invoices').mkdir(parents=True)
        (self.root / 'src/invoices/bom.ts').write_bytes(b'\xef\xbb\xbfexport function InvoiceSummaryCard() {}\n')
        self.put('src/invoices/ns.ts', 'declare namespace Billing {\n  export function AdminSummaryCard(): void;\n}\n')
        self.assertEqual([(n['path'], n['symbol']) for n in self.notices()['notices']],
                         [('src/invoices/bom.ts', 'InvoiceSummaryCard'), ('src/invoices/ns.ts', 'AdminSummaryCard')])

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'named pipes are not available here')
    def test_a_named_pipe_with_a_source_suffix_does_not_hang_the_check(self):
        (self.root / 'src/invoices').mkdir(parents=True)
        os.mkfifo(self.root / 'src/invoices/pipe.ts')
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n')
        self.assertEqual(self.notices()['total'], 1)

    def test_only_regular_files_are_read(self):
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        reader = adoption['TreeReader'](wiki, self.root)
        self.assertIsNotNone(reader.read('src/orders/OrderSummaryCard.tsx'))
        with patch.object(adoption['stat'], 'S_ISREG', return_value=False):
            self.assertIsNone(reader.read('src/orders/OrderSummaryCard.tsx'))

    def test_invalid_bytes_are_read_leniently_and_a_folder_that_cannot_be_resolved_is_skipped(self):
        (self.root / 'src/bin').mkdir(parents=True)
        (self.root / 'src/bin/blob.ts').write_bytes(b'\xff\xfe\x00\nexport function InvoiceSummaryCard() {}\n')
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n')
        real = wiki.local

        def local(root, name):
            if name == 'src/loop':
                raise RuntimeError('Symlink loop')
            return real(root, name)
        self.put('src/loop/copy.ts', 'export function InvoiceSummaryCard() {}\n')
        with patch.object(wiki, 'local', side_effect=local):
            code, report = self.check()
        self.assertEqual(code, 0)
        self.assertEqual([n['path'] for n in report['reuse_notices']['notices']],
                         ['src/bin/blob.ts', 'src/invoices/InvoiceSummaryCard.tsx'])

    def test_a_thousand_rules_do_not_make_the_scan_slow(self):
        data = manifest()

        def word(number):  # a different word for every rule, as real names have
            return 'Q' + ''.join(chr(97 + (number // 26 ** place) % 26) for place in range(3))
        for number in range(1000):
            symbol = f'{word(number)}Widget'
            name = f'src/gen/{symbol}.ts'
            for root in (self.base, self.root):
                self.put(name, f'export function {symbol}() {{}}\n', root)
            data['routes'].append({
                'id': f'gen-{number}', 'title': f'thing {number}', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
                'evidence': {'implementation': 'implemented'},
                'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'x', 'path': name,
                             'needle': f'export function {symbol}('}],
                'rules': [{'id': 'one', 'statement': 'One implementation.', 'source_ids': ['impl'], 'reuse': True}]})
        for root in (self.base, self.root):
            self.put('docs/wiki/routes.json', json.dumps(data), root)
        for number in range(40):
            self.put(f'src/new/New{number}.ts', ''.join(f'export function Fresh{number}Maker{i}() {{}}\n' for i in range(40)))
        self.put('src/new/QhaaWidgetFrame.ts',
                 'import { QhaaWidget } from "../gen/QhaaWidget";\nexport function QhaaWidgetFrame() {}\n')
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        compared = []
        real_alike = adoption['alike']

        def counting(words, other):
            compared.append(1)
            return real_alike(words, other)
        adoption['duplicate_notices'].__globals__['alike'] = counting
        helper = wiki.SimpleNamespace(**vars(wiki))
        report = adoption['duplicate_notices'](helper, self.root, self.base, wiki.load(self.root))
        self.assertEqual(report['total'], 0)
        # 1,601 new names against 1,000 rules would be 1.6 million comparisons if every pair were tried, and a
        # million if rules were looked up by one shared word, since every rule name here ends in Widget.
        self.assertEqual(len(compared), 1)


class WhenItDoesNotRun(NoticeCase):
    def test_without_a_base_tree_there_is_no_notice_section(self):
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n')
        code, report = self.check(base=False)
        self.assertNotIn('reuse_notices', report)

    def test_without_reuse_rules_the_tree_is_not_walked(self):
        for root in (self.base, self.root):
            self.put('docs/wiki/routes.json', json.dumps(manifest(reuse=False)), root)
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n')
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
