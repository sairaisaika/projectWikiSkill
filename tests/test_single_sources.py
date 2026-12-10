"""adopt turns the project's own single-source statements into reuse rules, and lists shared code with no route."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('single_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

NOTES = """# Shared pieces

- 备注输入框统一用 `NoteEditor`，不要另写输入组件。
- 这里也可以复用 `FeedListView`，看情况。
- 顶栏唯一实现：`src/ui/topbar.ts » SharedTopBar`。
- 两份同名的 `DuplicatedName` 是唯一入口。

```text
示例：唯一实现 `FencedExample`
```
"""

FILES = {
    'docs/notes.md': NOTES,
    'src/notes/editor.ts': 'export function NoteEditor() {\n  return null;\n}\n',
    'src/social/feed.ts': 'export function FeedListView() {}\n',
    'src/ui/topbar.ts': 'export function SharedTopBar() {}\n',
    'src/other/topbar.ts': 'export function SharedTopBar() {}\n',
    'src/a/dup.ts': 'export const DuplicatedName = 1;\n',
    'src/b/dup.ts': 'export const DuplicatedName = 2;\n',
    'src/fenced.ts': 'export function FencedExample() {}\n',
    'src/lib/format.ts': 'export function formatAmount(value) { return value; }\nexport function rarelyUsedHelper() {}\n',
    'src/pages/one.ts': 'import { formatAmount, rarelyUsedHelper } from "../lib/format";\n',
    'src/pages/two.ts': 'import { formatAmount } from "../lib/format";\nimport { rarelyUsedHelper } from "../lib/format";\n',
    'src/pages/three.ts': 'import { formatAmount } from "../lib/format";\n',
    'src/__tests__/format.test.ts': 'import { formatAmount } from "../lib/format";\n',
    'tools/report.py': 'def build_summary_table(rows):\n    return rows\n',
    'docs/tools.md': '# Tools\n\nSummaries always come from `build_summary_table`; it is the single source.\n',
}


class SingleSourceCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = (Path(temp.name) / 'project').resolve()
        for name, content in FILES.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8', newline='\n')

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.root)])
        return code, output.getvalue()

    def adopt(self, *args):
        code, output = self.call('adopt', *args)
        return code, json.loads(output)

    def item(self, report):
        return next(row for row in report['checklist'] if row['id'] == 'single-sources')


class Candidates(SingleSourceCase):
    def test_strong_statements_that_name_one_implementation_become_candidates(self):
        _, report = self.adopt('--detail')
        found = {(row['path'], row['symbol']) for row in self.item(report)['items']}
        self.assertEqual(found, {('src/notes/editor.ts', 'NoteEditor'), ('src/ui/topbar.ts', 'SharedTopBar'),
                                 ('tools/report.py', 'build_summary_table')})

    def test_each_candidate_says_which_page_line_states_it(self):
        _, report = self.adopt('--detail')
        editor = next(row for row in self.item(report)['items'] if row['symbol'] == 'NoteEditor')
        self.assertEqual((editor['page'], editor['line']), ('docs/notes.md', 3))
        self.assertIn('备注输入框统一用', editor['statement'])

    def test_a_weak_word_a_name_declared_twice_and_fenced_text_are_not_candidates(self):
        _, report = self.adopt('--detail')
        names = {row['symbol'] for row in self.item(report)['items']}
        self.assertNotIn('FeedListView', names)
        self.assertNotIn('DuplicatedName', names)
        self.assertNotIn('FencedExample', names)

    def test_shared_code_without_a_route_is_listed_by_how_many_files_import_it(self):
        _, report = self.adopt('--detail')
        shared = self.item(report)['shared_exports']
        self.assertEqual(shared['items'], [{'path': 'src/lib/format.ts', 'symbol': 'formatAmount', 'importers': 3}])

    def shared(self):
        _, report = self.adopt('--detail')
        return {(row['symbol'], row['importers']) for row in self.item(report)['shared_exports']['items']}

    def test_an_aliased_or_multi_line_import_counts_as_an_importer(self):
        (self.root / 'src/lib/money.ts').write_text('export function roundAmount(v) { return v; }\n', encoding='utf-8')
        (self.root / 'src/pages/a.ts').write_text('import { roundAmount as round } from "../lib/money";\n', encoding='utf-8')
        (self.root / 'src/pages/b.ts').write_text('import {\n  formatAmount,\n  roundAmount,\n} from "../lib/money";\n', encoding='utf-8')
        (self.root / 'src/pages/c.ts').write_text('import type { Other }, { roundAmount } from "../lib/money";\n'
                                                  'import Thing, { type Shape, roundAmount as r2 } from "../lib/money";\n', encoding='utf-8')
        self.assertIn(('roundAmount', 3), self.shared())
        self.assertIn(('formatAmount', 4), self.shared())

    def test_python_imports_count_including_aliases_and_parentheses(self):
        (self.root / 'tools/a.py').write_text('from tools.report import build_summary_table as table\n', encoding='utf-8')
        (self.root / 'tools/b.py').write_text('from tools.report import (\n    build_summary_table,  # the table\n    other,\n)\n', encoding='utf-8')
        (self.root / 'tools/c.py').write_text('from .report import build_summary_table, other\nimport tools.report\n', encoding='utf-8')
        (self.root / 'docs/tools.md').unlink()
        self.assertIn(('build_summary_table', 3), self.shared())

    def test_a_comma_inside_an_import_comment_does_not_hide_the_next_name(self):
        for name in ('a', 'b', 'c'):
            (self.root / f'tools/{name}.py').write_text(
                'from tools.report import (\n    first,  # one, two\n    build_summary_table,\n)\n', encoding='utf-8')
        (self.root / 'docs/tools.md').unlink()
        self.assertIn(('build_summary_table', 3), self.shared())

    def test_a_re_export_is_not_an_importer(self):
        (self.root / 'src/lib/money.ts').write_text('export function roundAmount(v) { return v; }\n', encoding='utf-8')
        for name in ('a', 'b', 'c'):
            (self.root / f'src/pages/{name}.ts').write_text(
                'export { roundAmount } from "../lib/money";\nexport type { Shape } from "../lib/money";\n', encoding='utf-8')
        self.assertNotIn('roundAmount', {symbol for symbol, _ in self.shared()})

    def test_a_module_import_alone_is_not_counted(self):
        for name in ('a', 'b', 'c'):
            (self.root / f'tools/{name}.py').write_text('import tools.report\n', encoding='utf-8')
        (self.root / 'docs/tools.md').unlink()
        self.assertNotIn('build_summary_table', {symbol for symbol, _ in self.shared()})

    def test_the_plain_survey_drafts_page_routes_not_single_source_routes(self):
        _, report = self.adopt('--detail')
        self.assertFalse(any(rule.get('reuse') for route in report['draft_routes'] for rule in route.get('rules', [])))


class Writing(SingleSourceCase):
    def test_writing_needs_each_candidate_named(self):
        code, report = self.adopt('--write', '--single-sources')
        self.assertEqual((code, report['error_code']), (1, 'accept_required'))
        self.assertFalse((self.root / 'docs/wiki/routes.json').exists())

    def test_accept_without_single_sources_is_refused(self):
        code, report = self.adopt('--accept', 'NoteEditor')
        self.assertEqual((code, report['error_code']), (1, 'invalid_input'))

    def test_only_the_named_candidates_are_written(self):
        code, report = self.adopt('--write', '--single-sources', '--accept', 'NoteEditor')
        self.assertEqual((code, report['routes_added']), (0, ['single-source-noteeditor']))

    def test_write_single_sources_creates_derived_reuse_rules_the_helper_accepts(self):
        code, report = self.adopt('--write', '--single-sources', '--accept', 'NoteEditor', '--accept', 'SharedTopBar',
                                  '--accept', 'build_summary_table')
        self.assertEqual(code, 0, report)
        self.assertEqual(len(report['routes_added']), 3)
        manifest = wiki.load(self.root)
        rule = next(row for row in manifest['routes'] if row['sources'][0]['path'] == 'src/notes/editor.ts')['rules'][0]
        self.assertTrue(rule['reuse'])
        self.assertEqual(rule['derived_from'], 'docs/notes.md:3')
        self.assertEqual(self.call('build')[0], 0)
        self.assertEqual(self.call('check')[0], 0)

    def test_a_chinese_request_then_finds_the_derived_rule(self):
        self.adopt('--write', '--single-sources', '--accept', 'NoteEditor')
        self.call('build')
        code, output = self.call('query', '给首页加一个备注的入口')
        self.assertIn('REUSE src/notes/editor.ts:1 NoteEditor', output)
        self.assertIn('derived from docs/notes.md:3, not reviewed', output)

    def test_running_it_again_adds_nothing(self):
        names = ('--accept', 'NoteEditor', '--accept', 'SharedTopBar', '--accept', 'build_summary_table')
        self.adopt('--write', '--single-sources', *names)
        code, report = self.adopt('--write', '--single-sources', *names)
        self.assertEqual((code, report['error_code']), (1, 'nothing_to_write'))
        self.assertEqual(self.item(self.adopt()[1])['state'], 'done')

    def test_an_implementation_already_covered_by_a_reuse_rule_is_not_proposed_again(self):
        self.adopt('--write', '--single-sources', '--accept', 'NoteEditor', '--accept', 'SharedTopBar',
                   '--accept', 'build_summary_table')
        target = self.root / 'docs/wiki/routes.json'
        manifest = json.loads(target.read_text(encoding='utf-8'))
        manifest['routes'] = [row for row in manifest['routes'] if row['sources'][0]['path'] != 'src/ui/topbar.ts']
        target.write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
        _, report = self.adopt('--detail')
        self.assertEqual([row['symbol'] for row in self.item(report)['items']], ['SharedTopBar'])


if __name__ == '__main__':
    unittest.main()
