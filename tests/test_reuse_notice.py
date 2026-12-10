"""check --base-root says, without blocking, when a change adds something that resembles a registered single implementation."""
import ast
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch
import warnings

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('notice_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

CARD = 'export function OrderSummaryCard() {\n  return null;\n}\n'
# Two regular expressions whose backticks pair up across the lines between them, then a commented declaration.
MARKED = ('const INLINE = /`([^`]+)`/g;' + chr(10) + 'export const unrelated = 1;' + chr(10) + 'const CODE = /[`*~]+/g;' + chr(10)
          + '/*' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10) + '*/' + chr(10))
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

    def test_an_export_that_starts_with_an_underscore_is_left_out(self):
        self.put('src/invoices/internal.ts', 'export function _InvoiceSummaryCard() {}' + chr(10))
        self.assertEqual(self.notices()['total'], 0)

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

    def test_each_vanished_file_accounts_for_one_move_only(self):
        first = 'export function InvoiceSummaryCard() {}\n'
        second = 'export function InvoiceSummaryCard() {\n  return 2;\n}\n'
        self.put('src/old1/InvoiceSummaryCard.tsx', first, self.base)
        self.put('src/old2/InvoiceSummaryCard.tsx', second, self.base)
        self.put('src/a/InvoiceSummaryCard.tsx', first)
        self.put('src/b/InvoiceSummaryCard.tsx', first)
        self.put('src/z/InvoiceSummaryCard.tsx', second)
        report = self.notices()
        self.assertEqual([n['path'] for n in report['notices']], ['src/b/InvoiceSummaryCard.tsx'])

    def test_python_declarations_are_confirmed_by_parsing(self):
        self.put('tools/tricky.py',
                 'MARK = \'"""\'\n\n\ndef build_summary_grid(rows):\n    return rows\n\n\ndef later():\n    """A docstring."""\n')
        self.put('tools/escaped.py',
                 'def other():\n    """Example with an escaped \\""" quote:\n\ndef build_summary_sheet(rows):\n    pass\n    """\n    return 1\n')
        self.assertEqual([(n['path'], n['symbol']) for n in self.notices()['notices']],
                         [('tools/tricky.py', 'build_summary_grid')])

    def test_a_python_file_that_does_not_parse_gives_no_notice_and_no_error(self):
        self.put('tools/broken.py', 'def build_summary_grid(rows):\n    return (\n')
        code, report = self.check()
        self.assertEqual((code, report['reuse_notices']['total']), (0, 0))

    def test_parsing_a_python_file_prints_no_warning(self):
        self.put('tools/escape.py', "PATTERN = '" + chr(92) + "d'" + chr(10) * 3 + 'def build_summary_grid(rows):' + chr(10) + '    return rows' + chr(10))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            report = self.notices()
        self.assertEqual(([n['symbol'] for n in report['notices']], [str(item.message) for item in caught]),
                         (['build_summary_grid'], []))

    def test_a_python_file_too_deep_for_the_parser_declares_nothing(self):
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        with patch.object(ast, 'parse', side_effect=RecursionError('too deep')):
            found = adoption['exact_declarations']('def build_summary_grid(rows):' + chr(10) + '    return rows' + chr(10), True, False)
        self.assertEqual(found, [])

    def test_text_inside_a_template_literal_or_a_string_is_not_a_declaration(self):
        self.put('src/invoices/template.ts',
                 'const help = `\n  export function InvoiceSummaryCard() {}\n  ${[1].map(x => `\n  export function AdminSummaryCard() {}\n`)}\n`;\n'
                 "const text = 'export function OtherSummaryCard() {}';\n// export function LineSummaryCard() {}\n")
        self.put('src/invoices/nested.ts',
                 'const t = `${ { a: 1 }.a + `\nexport function InvoiceSummaryCard() {}\n` }`;\n')
        self.assertEqual(self.notices()['total'], 0)

    def test_a_form_feed_or_a_line_separator_does_not_drop_or_shift_a_declaration(self):
        self.put('tools/feed.py', 'import os\n\x0c\ndef build_summary_grid(rows):\n    return rows\n')
        self.put('src/invoices/sep.ts', "const s = 'a\u2028b';\r\nexport function InvoiceSummaryCard() {}\r\n")
        self.assertEqual([(n['path'], n['line']) for n in self.notices()['notices']],
                         [('src/invoices/sep.ts', 2), ('tools/feed.py', 3)])

    def test_a_backtick_in_a_line_comment_does_not_hide_what_follows(self):
        self.put('src/invoices/commented.ts',
                 '// the `old card is gone' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10)
                 + '// and the other ` too' + chr(10))
        notice = self.notices()['notices'][0]
        self.assertEqual((notice['symbol'], notice['line']), ('InvoiceSummaryCard', 2))

    def test_an_escaped_line_end_inside_a_string_does_not_end_it(self):
        text = "const s = 'a" + chr(92) + chr(13) + chr(10) + "b `c';" + chr(13) + chr(10)
        self.put('src/invoices/continued.ts', '')
        (self.root / 'src/invoices/continued.ts').write_bytes(
            (text + 'export function InvoiceSummaryCard() {}' + chr(13) + chr(10) + "const u = '`';" + chr(13) + chr(10)).encode())
        notice = self.notices()['notices'][0]
        self.assertEqual((notice['symbol'], notice['line']), ('InvoiceSummaryCard', 3))

    def seen_after(self, first_lines):
        # Each file: one line under test, a real export, then a comment whose backtick would close a template
        # that a misread first line had opened, so the export would be hidden without any fallback.
        for name, line in first_lines.items():
            self.put(f'src/regex/{name}.tsx', line + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10)
                     + '// a stray ` in a comment' + chr(10))
        self.assertEqual(sorted((n['path'], n['line']) for n in self.notices()['notices']),
                         sorted((f'src/regex/{name}.tsx', 2) for name in first_lines))

    def test_a_backtick_in_a_regular_expression_does_not_hide_what_follows(self):
        self.seen_after({
            'after_equals': 'const INLINE = /`([^`]+)`/g;',
            'after_paren': "const strip = (s) => s.replace(/[`*~]+/g, '');",
            'after_arrow': 'const has = (s) => /`/.test(s);',
            'after_return': 'function has(s) { return /`/.test(s); }',
            'class_with_slash': 'const R = /[/`]/;',
            'escaped_slash': 'const R = /\\/`/;',
            'after_return_and_a_comment': 'function has(s) { return /* note */ /`/.test(s); }',
            'after_return_not': 'const ok = (s) => { return !/`/.test(s); };',
            'after_not': 'const ok = !/`/.test(s);',
        })

    def test_a_slash_misread_as_a_regular_expression_does_not_hide_what_follows(self):
        self.seen_after({
            'division': 'const r = a / b + `${c}/d`;',
            'closing_tag': 'const A = <b>one</b>; const t = `a/b`;',
            'after_string': 'const I = <img src="a.png"/>; const t = `x/y`;',
            'after_template': 'const n = `abc` / 2; const t = `x/y`;',
            'after_regex': 'const q = /a/ / 2; const t = `x/y`;',
            'after_increment': 'let n = 3; const x = n++ / 2 + `x/y`;',
            'after_decrement': 'let n = 3; const x = n-- / 2 + `x/y`;',
            'after_non_null': 'const x = n! / 2 + `x/y`;',
            'after_a_non_null_call': 'const x = f()! / 2 + `x/y`;',
            'an_attribute_named_like_a_keyword': 'const View = <Transition in />; const t = `x/y`;',
        })

    def test_a_long_line_of_regular_expressions_is_not_searched_again_for_each(self):
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        real = adoption['LINE_END']

        class Counting:
            searches = 0

            def search(self, *args):
                Counting.searches += 1
                return real.search(*args)

            def split(self, *args):
                return real.split(*args)
        adoption['script_code'].__globals__['LINE_END'] = Counting()
        line = 'const all = [' + ', '.join('/a`b/' for _ in range(2000)) + '];'
        code = adoption['script_code'](line + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10), True)
        self.assertEqual((Counting.searches, 'export function InvoiceSummaryCard' in code), (0, True))

    def test_a_slash_its_line_does_not_close_is_tried_once_on_that_line(self):
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        real, calls = adoption['regex_end'], []

        def counting(content, start):
            calls.append(start)
            return real(content, start)
        adoption['script_code'].__globals__['regex_end'] = counting
        text = 'const a = <pre>' + '/[ ' * 2000 + '</pre>;' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10)
        found = adoption['exact_declarations'](text, False, True)
        self.assertEqual((len(calls), found), (1, [('InvoiceSummaryCard', 2)]))

    def test_an_export_only_the_reading_with_regular_expressions_sees_is_reported(self):
        # Without regular expressions the backticks pair up across lines 1 to 3 and hide line 2.
        self.put('src/invoices/Marked.ts', 'const INLINE = /`([^`]+)`/g;' + chr(10) + 'export function AdminSummaryCard() {}' + chr(10)
                 + 'const CODE = /[`*~]+/g;' + chr(10) + '/*' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10) + '*/' + chr(10))
        self.assertEqual([(n['path'], n['line']) for n in self.notices()['notices']], [('src/invoices/Marked.ts', 2)])

    def test_a_commented_declaration_in_the_base_does_not_make_a_real_one_look_old(self):
        self.put('src/invoices/Marked.ts', MARKED, self.base)
        self.put('src/invoices/Marked.ts', MARKED + 'export function InvoiceSummaryCard() {}' + chr(10))
        self.assertEqual([(n['path'], n['line']) for n in self.notices()['notices']], [('src/invoices/Marked.ts', 7)])

    def test_a_commented_declaration_that_went_away_is_not_a_move(self):
        self.put('src/invoices/Marked.ts', MARKED, self.base)
        self.put('src/billing/Card.tsx', 'export function InvoiceSummaryCard() {}' + chr(10))
        self.assertEqual([(n['path'], n['line']) for n in self.notices()['notices']], [('src/billing/Card.tsx', 1)])

    def test_a_comment_one_reading_takes_for_code_does_not_make_a_real_declaration_a_move(self):
        # With regular expressions the slash after `in` runs to the comment's opening, so the comment reads as code.
        self.put('src/old/View.tsx', 'const View = <Transition in />; /*' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10)
                 + '*/' + chr(10), self.base)
        self.put('src/billing/Card.tsx', 'export function InvoiceSummaryCard() {}' + chr(10))
        self.assertEqual([(n['path'], n['line']) for n in self.notices()['notices']], [('src/billing/Card.tsx', 1)])

    def test_with_regular_expressions_a_slash_after_a_string_a_template_or_an_expression_divides(self):
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        for line in ('const View = <Link to="/a" />; const t = `x/y`;', 'const r = `a` / 2 + `x/y`;', 'const r = /a/ / 2 + `x/y`;'):
            code = adoption['script_code'](line + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10), True)
            self.assertIn('export function', code or '', line)

    def test_a_very_long_name_does_not_slow_the_scan(self):
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        text = 'const ' + 'a' * 1000000 + ' = 1;' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10)
        started = time.perf_counter()
        found = adoption['exact_declarations'](text, False, True)
        self.assertEqual(found, [('InvoiceSummaryCard', 2)])
        self.assertLess(time.perf_counter() - started, 5)  # 12 s here when the name was rebuilt at every letter

    def test_regular_expressions_both_scans_can_close_do_not_stop_the_blanking(self):
        self.put('src/invoices/Paired.ts', 'const INLINE = /`([^`]+)`/g;' + chr(10) + 'const CODE = /[`*~]+/g;' + chr(10)
                 + '/*' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10) + '*/' + chr(10))
        self.assertEqual(self.notices()['total'], 0)

    def test_a_regular_expression_ends_on_its_own_line(self):
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        end = adoption['regex_end']
        self.assertEqual((end('x = /ab/g;', 4), end('x = /ab' + chr(10) + 'c/', 4), end('x = /ab' + chr(92) + chr(10) + 'c/', 4)),
                         ((8, 8), (0, 7), (0, 7)))

    def test_a_file_the_scan_cannot_close_is_read_plainly(self):
        # A lone backtick in JSX text leaves the scan inside a template, and `/*` there inside a comment.
        self.put('src/invoices/Help.tsx',
                 'const Help = <p>Use the ` key</p>;' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10))
        self.put('src/invoices/Open.tsx',
                 'const Open = <p>see /* here</p>;' + chr(10) + 'export function AdminSummaryCard() {}' + chr(10))
        self.assertEqual([(n['path'], n['line']) for n in self.notices()['notices']],
                         [('src/invoices/Help.tsx', 2), ('src/invoices/Open.tsx', 2)])

    def test_a_file_read_plainly_counts_what_its_comments_hold(self):
        # A stated limit of reading plainly: nothing is blanked, in the change and in the base alike.
        commented = '/*' + chr(10) + 'export function InvoiceSummaryCard() {}' + chr(10) + '*/' + chr(10)
        self.put('src/invoices/Mixed.tsx', commented + 'const Help = <p>Use the ` key</p>;' + chr(10))
        self.put('src/admin/Mixed.tsx', commented.replace('Invoice', 'Admin') + 'const Help = <p>Use the ` key</p>;' + chr(10), self.base)
        self.put('src/admin/Mixed.tsx', commented.replace('Invoice', 'Admin') + 'const Help = <p>Use the key</p>;' + chr(10)
                 + 'export function AdminSummaryCard() {}' + chr(10))
        self.assertEqual([(n['path'], n['line']) for n in self.notices()['notices']], [('src/invoices/Mixed.tsx', 2)])

    def test_jsx_text_is_read_as_code(self):
        # A stated limit: the scan does not know JSX, so text that looks like an export is reported.
        self.put('src/invoices/Sample.tsx',
                 'const Sample = <pre>' + chr(10) + 'export const InvoiceSummaryCard = 1;' + chr(10) + '</pre>;' + chr(10))
        self.assertEqual([n['path'] for n in self.notices()['notices']], ['src/invoices/Sample.tsx'])

    def test_a_real_export_after_strings_that_look_like_comments_is_still_seen(self):
        self.put('src/invoices/real.ts',
                 "const open = '/*';\nconst tpl = `a ${ { b: `c` }.b } d`;\nexport function InvoiceSummaryCard() {}\nconst close = '*/';\n")
        notice = self.notices()['notices'][0]
        self.assertEqual((notice['symbol'], notice['line']), ('InvoiceSummaryCard', 3))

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
        self.put('src/new/QhaaOther.ts', 'export function QhaaOther() {}' + chr(10))  # shares one word with one rule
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

    def test_a_name_of_two_thousand_words_is_compared_without_pairing_its_words(self):
        middle = ''.join('Q' + ''.join(chr(97 + (number // 26 ** place) % 26) for place in range(3)) for number in range(2000))
        self.put('src/new/Long.ts', f'export function Order{middle}Summary() {{}}' + chr(10))
        adoption = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/adoption.py'))
        paired, real_pairs = [], adoption['word_pairs']

        def counting(words):
            paired.append(len(words))
            return real_pairs(words)
        adoption['duplicate_notices'].__globals__['word_pairs'] = counting
        report = adoption['duplicate_notices'](wiki.SimpleNamespace(**vars(wiki)), self.root, self.base, wiki.load(self.root))
        # Two million pairs took 123 MiB when every pair of a declared name's words was listed.
        self.assertEqual(([n['path'] for n in report['notices']], max(paired)), (['src/new/Long.ts'], 3))


class WhenItDoesNotRun(NoticeCase):
    def test_without_a_base_tree_there_is_no_notice_section(self):
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n')
        code, report = self.check(base=False)
        self.assertNotIn('reuse_notices', report)

    def test_without_reuse_rules_no_declaration_is_scanned(self):
        # The notice on added files still lists the names in both trees; what must not run is the scan of contents.
        for root in (self.base, self.root):
            self.put('docs/wiki/routes.json', json.dumps(manifest(reuse=False)), root)
        self.put('src/invoices/InvoiceSummaryCard.tsx', 'export function InvoiceSummaryCard() {}\n')
        load = wiki.runpy.run_path

        def loaded(*args, **kwargs):
            module = load(*args, **kwargs)
            module['duplicate_notices'] = None  # calling it would raise
            return module
        with patch.object(wiki.runpy, 'run_path', side_effect=loaded):
            code, report = self.check()
        self.assertEqual(report['reuse_notices'], {'status': 'no_reuse_rules'})
        self.assertEqual(report['unrouted_additions']['files'], ['src/invoices/InvoiceSummaryCard.tsx'])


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
