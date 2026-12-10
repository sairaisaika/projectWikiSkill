"""A question that matches no route name gets the routes that share its words, marked as not verified."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('unverified_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

ROUTES = [
    ('packaging', 'Plugin package build', ['package'], 'The zip for the marketplace is written here.', 'build_package', 'test'),
    ('booking', '预约与改期', ['预约'], '时段保留十分钟。', 'hold_slot', 'test'),
    ('diary', 'Diary entries', ['diary'], 'Uploaded pictures stay private to the writer.', 'save_entry', 'test'),
    ('flow', '日记的流转', [], 'Entries move between states.', 'move_entry', 'test'),
    ('archive', 'Archive of finished jobs', [], 'Nothing is archived twice.', 'archive_job', 'The marketplace listing is out of scope.'),
]


def manifest():
    return {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
        {'id': route_id, 'title': title, 'aliases': aliases, 'kind': 'behavior', 'boundary': boundary,
         'evidence': {'implementation': 'implemented'}, 'docs': [f'docs/wiki/app.md#{route_id}'],
         'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the implementation', 'path': 'src/app.py',
                      'symbol': symbol}],
         'rules': [{'id': 'one', 'statement': statement, 'source_ids': ['impl']}]}
        for route_id, title, aliases, statement, symbol, boundary in ROUTES]}


class Candidates(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.put('src/app.py', ''.join(f'def {route[4]}():\n    return None\n\n\n' for route in ROUTES))
        self.put('docs/wiki/app.md', '# App\n\n' + ''.join(f'## {route[0]}\n\nText.\n\n' for route in ROUTES))
        self.save(manifest())

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def save(self, routes):
        self.put('docs/wiki/routes.json', json.dumps(routes, ensure_ascii=False))
        self.run_command('build')

    def run_command(self, command, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([command, '--root', str(self.root), *arguments])
        return code, output.getvalue()

    def found(self, question):
        code, output = self.run_command('find', question, '--json')
        answer = json.loads(output)
        self.assertEqual((code, answer['determinable'], answer['reason'], answer['candidate_count']), (1, False, 'unknown', 0))
        return answer['unverified_candidates']

    def test_words_shared_with_a_rule_or_a_boundary_name_the_route_and_where_they_were_found(self):
        self.assertEqual(self.found('where is the zip for the marketplace made'), [
            {'route_id': 'packaging', 'title': 'Plugin package build', 'sections': ['docs/wiki/app.md#packaging'],
             'shared': ['marketplace', 'zip'], 'found_in': ['rule']},
            {'route_id': 'archive', 'title': 'Archive of finished jobs', 'sections': ['docs/wiki/app.md#archive'],
             'shared': ['marketplace'], 'found_in': ['other']}])

    def test_two_characters_shared_with_a_title_name_the_route(self):
        self.assertEqual([(row['route_id'], row['shared'], row['found_in']) for row in self.found('怎么改期')],
                         [('booking', ['改期'], ['name'])])

    def test_a_piece_with_a_function_character_does_not_count(self):
        # 日记的流程 and 日记的流转 share 记的 and 的流 as well; only 日记 says anything.
        self.assertEqual([(row['route_id'], row['shared']) for row in self.found('日记的流程')], [('flow', ['日记'])])

    def test_a_piece_too_common_to_name_a_capability_does_not_count(self):
        routes = manifest()
        routes['routes'][3]['title'] = '日记组件'
        self.save(routes)
        self.assertEqual(self.found('另一组件'), [])

    def test_common_words_alone_give_no_candidate(self):
        routes = manifest()
        routes['routes'][2]['rules'][0]['statement'] = 'Where they are when it is there.'
        self.save(routes)
        self.assertEqual(self.found('where are they when it is there'), [])

    def test_a_word_in_a_name_counts_for_more_than_one_elsewhere(self):
        self.assertEqual([(row['route_id'], row['shared'], row['found_in']) for row in self.found('保留和流转')],
                         [('flow', ['流转'], ['name']), ('booking', ['保留'], ['rule'])])

    def test_one_rare_word_comes_before_two_common_ones_and_at_most_three_are_shown(self):
        routes = manifest()
        for row in routes['routes']:
            row['boundary'] = 'Kept in the ledger book.'
        routes['routes'][2].update(boundary='test')
        routes['routes'][2]['rules'][0]['statement'] = 'Rewound on refund.'
        self.save(routes)
        self.assertEqual([(row['route_id'], row['shared']) for row in self.found('refund in the ledger book')],
                         [('diary', ['refund']), ('archive', ['book', 'ledger']), ('booking', ['book', 'ledger'])])

    def test_names_written_in_camel_or_snake_case_are_compared_by_their_words(self):
        self.assertEqual([(row['route_id'], row['shared'], row['found_in']) for row in self.found('who may hold a slot')],
                         [('booking', ['hold', 'slot'], ['source'])])
        routes = manifest()
        routes['routes'][2]['aliases'] = ['diary', 'EntryVault']
        self.save(routes)
        self.assertEqual([(row['route_id'], row['shared'], row['found_in']) for row in self.found('what is in the vault')],
                         [('diary', ['vault'], ['name'])])

    def test_a_question_that_matches_a_name_gets_no_candidates(self):
        code, output = self.run_command('find', 'package', '--json')
        answer = json.loads(output)
        self.assertEqual((code, answer['determinable'], 'unverified_candidates' in answer), (0, True, False))
        self.assertEqual(set(json.loads(self.run_command('query', 'package', '--json')[1])),
                         {'query', 'candidate_count', 'truncated', 'reuse', 'matches'})

    def test_find_as_text_lists_each_candidate_with_its_section_and_shared_words(self):
        code, output = self.run_command('find', 'where is the zip for the marketplace made')
        self.assertEqual((code, output.splitlines()), (1, [
            'NOT DETERMINABLE (unknown): No curated route matches; repair the route instead of guessing',
            '  Not matched by name. These routes share words with the question and are NOT verified: '
            'open the section before relying on one, then add an alias to the right route.',
            '  unverified: packaging — Plugin package build | shares marketplace, zip (rule) | docs/wiki/app.md#packaging',
            '  unverified: archive — Archive of finished jobs | shares marketplace (other) | docs/wiki/app.md#archive']))

    def test_query_lists_the_candidates_after_saying_that_nothing_matched(self):
        code, output = self.run_command('query', 'where is the zip for the marketplace made')
        lines = output.splitlines()
        self.assertEqual((code, len(lines), lines[0].startswith('No curated route.'), lines[2].startswith('  unverified: packaging — ')),
                         (0, 4, True, True))
        for form in (['--json'], ['--brief', '--json']):
            answer = json.loads(self.run_command('query', 'where is the zip for the marketplace made', *form)[1])
            self.assertEqual((answer['matches'], [row['route_id'] for row in answer['unverified_candidates']]),
                             ([], ['packaging', 'archive']))
        self.assertEqual(self.run_command('query', 'where is the zip for the marketplace made', '--brief')[1], output)

    def test_context_lists_the_candidates_when_no_route_matches_the_task(self):
        code, output = self.run_command('context', 'where is the zip for the marketplace made')
        self.assertEqual(code, 1)
        self.assertIn('CONTEXT UNAVAILABLE (unknown)', output)
        self.assertIn('  unverified: packaging — Plugin package build | shares marketplace, zip (rule) | docs/wiki/app.md#packaging',
                      output.splitlines())

    def test_a_long_answer_for_a_task_no_route_matches_can_be_continued(self):
        routes = manifest()
        routes['routes'][4]['title'] = 'Archive ' + 'details ' * 700
        routes['routes'][4]['boundary'] = 'Kept in the vault.'
        self.save(routes)
        pages, cursor = [], None
        for _ in range(40):
            code, output = self.run_command('context', 'vault', *(['--cursor', cursor] if cursor else []))
            pages.append(output)
            found = re.search(r"--cursor'?\s+'?([A-Za-z0-9_=-]+)", output.splitlines()[1])
            cursor = found.group(1) if found else None
            if cursor is None:
                break
        self.assertGreater(len(pages), 1)
        self.assertEqual(len(set(pages)), len(pages), 'a continuation repeated a page')
        self.assertIn('docs/wiki/app.md#archive', pages[-1])

    def test_routes_whose_shares_add_up_to_the_same_are_ordered_by_id(self):
        # a and c share three words worth 1/2, 1/3 and 1/6; b and d one word worth 1. Added as floats, 1/2 + 1/3 + 1/6
        # is not always 1, and which way it falls depended on the order the words happened to be taken in.
        words = {'a': 'alpha beta gamma', 'c': 'alpha beta gamma', 'b': 'delta', 'd': 'epsilon', 'e': 'beta gamma',
                 'f': 'gamma', 'g': 'gamma', 'h': 'gamma'}
        routes = {'routes': [{'id': name, 'title': 'Thing', 'boundary': said} for name, said in sorted(words.items())]}
        for question in ('alpha beta gamma delta epsilon', 'epsilon delta gamma beta alpha', 'gamma alpha delta beta epsilon'):
            self.assertEqual([row['route_id'] for row in wiki.unnamed_candidates(routes, question)], ['a', 'b', 'c'])
        # m shares 1/2 and, in its name, 2/3; z shares 1 and 1/6: both 7/6. As floats z comes out larger on any Python.
        said = {'m': ('Quince', 'papaya'), 'z': ('Thing', 'raisin sesame'), 'f1': ('Thing', 'papaya'),
                **{f'f{number}': ('Thing', 'quince') for number in (2, 3)}, **{f'f{number}': ('Thing', 'sesame') for number in range(4, 9)}}
        routes = {'routes': [{'id': name, 'title': title, 'boundary': boundary} for name, (title, boundary) in said.items()]}
        self.assertEqual([row['route_id'] for row in wiki.unnamed_candidates(routes, 'papaya quince raisin sesame')], ['m', 'z', 'f1'])

    def test_capitals_that_run_together_end_before_the_next_word(self):
        self.assertEqual(wiki.candidate_terms('getHTTPServer and XMLHttpRequest'), {'get', 'http', 'server', 'xml', 'request'})

    def test_a_route_with_fields_of_the_wrong_kind_is_still_compared(self):
        routes = manifest()
        # The loader refuses a title or aliases of the wrong kind; these reach a query.
        routes['routes'][0].update(docs=None, impact=[3, 'zip uploads'], unknowns='zip')
        routes['routes'][4].update(rules=['not a rule'], sources=None, docs=[5, 'docs/wiki/app.md#archive'])
        routes['routes'][1].update(impact=7, boundary=7, unknowns={'zip': 1})
        self.put('docs/wiki/routes.json', json.dumps(routes, ensure_ascii=False))
        answer = json.loads(self.run_command('query', 'where is the zip for the marketplace made', '--json')[1])
        self.assertEqual([(row['route_id'], row['sections'], row['found_in']) for row in answer['unverified_candidates']],
                         [('packaging', [], ['other', 'rule']), ('archive', ['docs/wiki/app.md#archive'], ['other'])])


if __name__ == '__main__':
    unittest.main()
