"""A rule can say that its one source is the implementation to reuse, and query puts such rules first."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('reuse_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

FILES = {
    'src/composer.ts': 'export function PostComposer() {\n  return null;\n}\n',
    'src/topbar.ts': 'export function SharedTopBar() {\n  return null;\n}\n\nexport function TopBarTitle() {}\n',
    'src/feed.ts': 'import { PostComposer } from "./composer";\nexport function Feed() { return PostComposer(); }\n',
    'docs/wiki/social.md': '# Social\n\n## Composer\n\nText.\n',
}


def route(route_id, title, path, needle, rules, aliases=()):
    return {'id': route_id, 'title': title, 'aliases': list(aliases), 'kind': 'behavior', 'boundary': 'test',
            'evidence': {'implementation': 'implemented'}, 'docs': ['docs/wiki/social.md#composer'],
            'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the implementation', 'path': path,
                         'needle': needle}],
            'rules': rules}


class ReuseCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = (Path(temp.name) / 'project').resolve()
        for name, content in FILES.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8', newline='\n')
        self.routes = [
            route('composer', '写帖子的输入框', 'src/composer.ts', 'export function PostComposer(',
                  [{'id': 'one-composer', 'statement': '发帖输入框统一用 PostComposer，不要另写输入组件。',
                    'source_ids': ['impl'], 'reuse': True}], aliases=['composer']),
            route('topbar', '页面顶栏', 'src/topbar.ts', 'export function SharedTopBar(',
                  [{'id': 'one-topbar', 'statement': '页面顶栏统一用 SharedTopBar。', 'source_ids': ['impl'],
                    'reuse': True, 'derived_from': 'docs/wiki/social.md:5'},
                   {'id': 'plain', 'statement': 'The bar keeps its height.', 'source_ids': ['impl']}],
                  aliases=['top bar']),
        ]
        self.save()

    def save(self, routes=None):
        manifest = {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0},
                    'routes': self.routes if routes is None else routes}
        target = self.root / 'docs/wiki/routes.json'
        target.write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.root)])
        return code, output.getvalue()


class Validation(ReuseCase):
    def test_a_reuse_rule_with_one_source_loads_and_builds(self):
        self.assertEqual(self.call('build')[0], 0)
        self.assertEqual(self.call('check')[0], 0)

    def test_a_reuse_rule_must_name_exactly_one_source(self):
        self.routes[0]['sources'].append({'id': 'feed', 'role': 'consumer', 'reason': 'uses it', 'path': 'src/feed.ts',
                                          'needle': 'export function Feed('})
        self.routes[0]['rules'][0]['source_ids'] = ['impl', 'feed']
        self.save()
        code, output = self.call('check')
        self.assertEqual(code, 1)
        self.assertIn('exactly one source', output)

    def test_reuse_must_be_true_when_present(self):
        self.routes[0]['rules'][0]['reuse'] = 'yes'
        self.save()
        code, output = self.call('check')
        self.assertEqual(code, 1)
        self.assertIn('reuse must be true', output)

    def test_derived_from_must_name_a_page_line(self):
        self.routes[1]['rules'][0]['derived_from'] = 'somewhere'
        self.save()
        code, output = self.call('check')
        self.assertEqual(code, 1)
        self.assertIn('derived_from', output)


class QueryShowsReuseFirst(ReuseCase):
    def setUp(self):
        super().setUp()
        self.call('build')

    def test_a_matched_route_puts_its_reuse_rule_above_everything_else(self):
        code, output = self.call('query', 'composer')
        lines = output.splitlines()
        self.assertTrue(lines[0].startswith('REUSE src/composer.ts:1 PostComposer'), output)
        self.assertIn('发帖输入框统一用 PostComposer', lines[0])

    def test_a_chinese_request_finds_a_reuse_rule_by_shared_words_even_without_an_alias(self):
        code, output = self.call('query', '在发现页加快捷菜单，我要发帖')
        self.assertIn('REUSE src/composer.ts:1 PostComposer', output)
        self.assertNotIn('SharedTopBar', output)

    def test_a_derived_rule_says_where_it_came_from_and_that_it_was_not_reviewed(self):
        code, output = self.call('query', '给设置页加一个页面顶栏')
        line = next(line for line in output.splitlines() if line.startswith('REUSE'))
        self.assertIn('SharedTopBar', line)
        self.assertIn('derived from docs/wiki/social.md:5, not reviewed', line)

    def test_reviewed_reuse_rules_come_before_derived_ones(self):
        self.routes[0]['rules'][0]['statement'] = '页面顶栏旁的发帖输入框统一用 PostComposer。'
        self.save()
        self.call('build')
        code, output = self.call('query', '页面顶栏和发帖')
        reuse = [line for line in output.splitlines() if line.startswith('REUSE')]
        self.assertEqual([line.split()[2] for line in reuse], ['PostComposer', 'SharedTopBar'])

    def test_at_most_three_reuse_lines(self):
        extra = []
        for number in range(6):
            name = f'src/bar{number}.ts'
            (self.root / name).write_text(f'export function BarPiece{number}() {{}}\n', encoding='utf-8')
            extra.append(route(f'bar{number}', f'顶栏部件{number}', name, f'export function BarPiece{number}(',
                               [{'id': 'one', 'statement': f'页面顶栏部件{number}统一用这个。', 'source_ids': ['impl'],
                                 'reuse': True}]))
        self.save(self.routes + extra)
        self.call('build')
        code, output = self.call('query', '页面顶栏')
        self.assertEqual(sum(line.startswith('REUSE') for line in output.splitlines()), 3)

    def test_a_question_sharing_nothing_with_any_reuse_rule_shows_none(self):
        code, output = self.call('query', 'export a report as csv')
        self.assertNotIn('REUSE', output)

    def test_a_rule_bound_to_a_python_symbol_names_that_symbol(self):
        (self.root / 'tools.py').write_text('class Report:\n    def build_table(self):\n        return []\n', encoding='utf-8')
        extra = route('table', 'summary table', 'tools.py', 'unused',
                      [{'id': 'one', 'statement': 'Every summary table comes from build_table.', 'source_ids': ['impl'],
                        'reuse': True}])
        del extra['sources'][0]['needle']
        extra['sources'][0]['symbol'] = 'Report.build_table'
        self.save(self.routes + [extra])
        self.call('build')
        code, output = self.call('query', 'add a summary table to the page')
        self.assertIn('REUSE tools.py:2 build_table — Every summary table', output)

    def test_a_rule_whose_source_no_longer_resolves_is_still_shown_and_says_so(self):
        (self.root / 'src/composer.ts').write_text('export function Renamed() {}\n', encoding='utf-8')
        code, output = self.call('query', '我要发帖')
        line = next(line for line in output.splitlines() if line.startswith('REUSE'))
        self.assertIn('src/composer.ts (UNRESOLVED:', line)
        (self.root / 'src/composer.ts').unlink()
        code, output = self.call('query', '我要发帖', '--json')
        item = json.loads(output)['reuse'][0]
        self.assertIsNone(item['line'])
        self.assertIn('warning', item)

    def test_han_pieces_do_not_join_across_punctuation_or_other_scripts(self):
        self.assertEqual(wiki.reuse_terms('发帖，输入post框'), {'发帖', '输入', 'post'})

    def test_reuse_rules_leave_route_ranking_and_find_unchanged(self):
        before = self.call('find', 'composer')
        ranked = [row['id'] for row in wiki.rank('页面顶栏', wiki.load(self.root)['routes'])]
        for row in self.routes:
            for rule in row['rules']:
                rule.pop('reuse', None)
                rule.pop('derived_from', None)
        self.save()
        self.call('build')
        self.assertEqual(self.call('find', 'composer'), before)
        self.assertEqual([row['id'] for row in wiki.rank('页面顶栏', wiki.load(self.root)['routes'])], ranked)

    def test_sharing_only_common_wording_is_not_a_match(self):
        code, output = self.call('query', '统一一个组件')
        self.assertNotIn('REUSE', output)

    def test_plain_rules_are_still_listed_as_rules(self):
        code, output = self.call('query', 'top bar')
        self.assertIn('  rule: The bar keeps its height.', output)

    def test_json_lists_the_reuse_matches(self):
        code, output = self.call('query', '我要发帖', '--json')
        result = json.loads(output)
        self.assertEqual([item['symbol'] for item in result['reuse']], ['PostComposer'])
        self.assertEqual(result['reuse'][0]['path'], 'src/composer.ts')
        self.assertFalse(result['reuse'][0]['derived'])


class ContextLabelsReuse(ReuseCase):
    def test_the_owning_file_shows_its_reuse_rule_as_such(self):
        self.call('build')
        code, output = self.call('context', '--file', 'src/topbar.ts')
        self.assertIn('REUSE RULE one-topbar [impl]: 页面顶栏统一用 SharedTopBar。', output)
        self.assertIn('RULE plain [impl]: The bar keeps its height.', output)


if __name__ == '__main__':
    unittest.main()
