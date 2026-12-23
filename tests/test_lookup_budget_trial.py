"""T-37: what one lookup per requirement sentence costs and finds (S-277 to S-289 in docs/wiki/sdd-roadmap.md)."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location('lookup_budget_trial', ROOT / 'evals/lookup_budget_trial.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TASK = {'id': 'h01', 'prompt': 'PRIVATE SENTENCE about the backdrop', 'file': 'src/a.py', 'symbol': 'f'}
BRIEF = 'REUSE src/a.py:1 f — Every image goes through f.\nbackdrop: Remove the backdrop\n'


def answer(reuse=(), locations=(), candidates=0):
    return json.dumps({'query': 'q', 'candidate_count': len(locations), 'truncated': False,
                       'reuse': [{'path': path, 'line': 1, 'symbol': symbol, 'statement': 's', 'derived': False}
                                 for path, symbol in reuse],
                       'matches': [{'id': 'backdrop', 'title': 'Remove the backdrop', 'match_score': 3.0, 'docs': [],
                                    'locations': list(locations)}] if locations else [],
                       **({'unverified_candidates': [{'id': f'c{number}'} for number in range(candidates)]}
                          if candidates else {})})


class TreeCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.trial = load()

    def tree(self, name, *files):
        root = self.base / name
        for file in files:
            path = root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('def f():\n    return 1\n\n\ndef g():\n    return 2\n', encoding='utf-8', newline='\n')
        (root / 'docs/wiki').mkdir(parents=True, exist_ok=True)
        (root / 'docs/wiki/routes.json').write_text(json.dumps({'routes': [{'id': 'backdrop'}, {'id': 'other'}]}),
                                                    encoding='utf-8')
        return root


class Scoring(TreeCase):
    def score(self, text, brief=BRIEF, code=0, files=('src/a.py', 'src/b.py')):
        return self.trial.score(TASK, self.tree('one', *files), code, text, brief)

    def test_a_reuse_line_for_the_expected_function_is_a_rule_hit(self):
        # S-277
        scored = self.score(answer(reuse=[('src/a.py', 'f')]))
        self.assertEqual((scored['rule_hit'], scored['elsewhere'], scored['failed']), (1, 0, False))

    def test_a_route_located_in_the_expected_file_is_a_route_hit_only(self):
        # S-278
        scored = self.score(answer(locations=['src/a.py:1 [implementation] f']))
        self.assertEqual((scored['rule_hit'], scored['route_hit'], scored['elsewhere']), (0, 1, 0))

    def test_a_whole_file_location_in_the_expected_file_is_a_route_hit(self):
        scored = self.score(answer(locations=['src/a.py (whole file) [declaration]']))
        self.assertEqual(scored['route_hit'], 1)

    def test_a_route_located_in_another_file_is_attached_elsewhere(self):
        # S-279
        scored = self.score(answer(locations=['src/b.py:1 [implementation] f', 'src/b.py:5 [consumer] g']))
        self.assertEqual((scored['rule_hit'], scored['route_hit'], scored['elsewhere']), (0, 0, 1))

    def test_a_reuse_line_for_another_function_of_the_file_is_no_rule_hit(self):
        # S-289
        scored = self.score(answer(reuse=[('src/a.py', 'g')]))
        self.assertEqual((scored['rule_hit'], scored['route_hit'], scored['elsewhere']), (0, 0, 1))

    def test_a_longer_name_that_contains_the_expected_one_is_no_rule_hit(self):
        scored = self.score(answer(reuse=[('src/a.py', 'half')]))
        self.assertEqual(scored['rule_hit'], 0)

    def test_nothing_is_attached_when_only_unverified_candidates_come_back(self):
        # S-280
        scored = self.score(answer(candidates=3), brief='No verified route.\nc0\nc1\nc2\n')
        self.assertEqual((scored['attach_bytes'], scored['rule_hit'], scored['route_hit'], scored['elsewhere']), (0, 0, 0, 0))

    def test_attached_bytes_do_not_count_the_carriage_returns_of_windows(self):
        # S-281
        lines = ['x' * 59, 'y' * 59]
        self.assertEqual(len(('\n'.join(lines) + '\n').encode()), 120)
        scored = self.score(answer(locations=['src/a.py:1 [implementation] f']), brief='\r\n'.join(lines) + '\r\n')
        self.assertEqual(scored['attach_bytes'], 120)

    def test_attached_bytes_are_utf8_bytes(self):
        scored = self.score(answer(locations=['src/a.py:1 [implementation] f']), brief='备注\n')
        self.assertEqual(scored['attach_bytes'], 7)

    def test_a_file_missing_from_the_tree_leaves_both_hits_unknown(self):
        # S-286
        scored = self.score(answer(locations=['src/b.py:1 [implementation] f']), files=('src/b.py',))
        self.assertEqual((scored['rule_hit'], scored['route_hit'], scored['elsewhere']), (None, None, None))
        self.assertEqual(scored['attach_bytes'], len(BRIEF.encode()))

    def test_a_failed_lookup_is_unknown_and_attaches_nothing(self):
        # S-287
        scored = self.score('Traceback (most recent call last):', code=2)
        self.assertEqual((scored['rule_hit'], scored['route_hit'], scored['attach_bytes'], scored['failed']),
                         (None, None, 0, True))

    def test_an_answer_that_is_not_json_is_a_failed_lookup(self):
        self.assertTrue(self.score('not json')['failed'])
        self.assertTrue(self.score('[1, 2]')['failed'])


class Timing(TreeCase):
    def test_the_first_run_is_dropped_and_the_median_and_maximum_reported(self):
        # S-282
        self.assertEqual(self.trial.timing([3.0, 0.5, 0.7, 0.6, 0.9, 0.8]), {'median': 0.7, 'max': 0.9, 'timed': 5})

    def test_a_single_run_has_no_timing(self):
        self.assertEqual(self.trial.timing([3.0]), {'median': None, 'max': None, 'timed': 0})


class FakeHelper:
    """Stands in for the helper process: answers by command, and takes the seconds each command is said to need."""

    def __init__(self, seconds=None, query=None):
        self.seconds = seconds or {}
        self.query = query or answer(reuse=[('src/a.py', 'f')])
        self.calls = []

    def __call__(self, arguments, cwd):
        self.calls.append((list(arguments), cwd))
        if arguments[:2] == ['-c', 'pass']:
            return 0, '', self.seconds.get('start', 0.05)
        command = arguments[1]
        sentence = next(item for item in arguments if item.startswith('PRIVATE') or item.startswith('sentence'))
        took = self.seconds.get(sentence, self.seconds.get(command, 0.3))
        if command == 'find':
            return 1, 'NOT DETERMINABLE: ambiguous\n', took
        return (0, self.query, took) if '--json' in arguments else (0, BRIEF, took)


class Measuring(TreeCase):
    def measure(self, tasks, helper, trees=None, repeat=5):
        trees = trees or {'own': str(self.base / 'own' / '{id}')}
        return self.trial.measure(tasks, trees, Path('wiki.py'), repeat=repeat, call=helper)

    def test_each_sentence_is_looked_up_once_unrecorded_and_then_timed(self):
        self.tree('own/h01', 'src/a.py')
        helper = FakeHelper()
        result = self.measure([TASK], helper, repeat=5)
        row = result['rows'][0]
        self.assertEqual((row['arm'], row['id'], row['measured'], row['routes']), ('own', 'h01', True, 2))
        self.assertEqual((len(row['query']['seconds']), len(row['find']['seconds']), len(result['interpreter'])), (6, 6, 6))
        self.assertEqual((row['rule_hit'], row['attach_bytes'], row['find']['code']), (1, len(BRIEF.encode()), 1))
        timed = [arguments for arguments, _ in helper.calls if arguments[:2] != ['-c', 'pass'] and '--json' not in arguments]
        self.assertEqual([arguments[1:3] for arguments in timed[:2]], [['query', '--root'], ['find', '--root']])
        self.assertTrue(all('--brief' in arguments for arguments in timed if arguments[1] == 'query'))
        self.assertEqual({cwd for _, cwd in helper.calls}, {None})

    def test_the_sentence_never_reaches_the_rows_or_the_report(self):
        # S-284
        self.tree('own/h01', 'src/a.py')
        result = self.measure([TASK], FakeHelper())
        written = json.dumps(result, ensure_ascii=False) + self.trial.report(self.trial.summary(result))
        self.assertEqual(written.count('PRIVATE'), 0)
        self.assertEqual(written.count('backdrop'), 0)
        self.assertIn('h01', written)

    def test_a_case_without_its_tree_is_listed_as_not_measured(self):
        # S-285
        self.tree('own/h01', 'src/a.py')
        other = {**TASK, 'id': 'h02', 'prompt': 'sentence two'}
        result = self.measure([TASK, other], FakeHelper())
        self.assertEqual([(row['id'], row['measured']) for row in result['rows']], [('h01', True), ('h02', False)])
        arm = self.trial.summary(result)['arms']['own']
        self.assertEqual((arm['not_measured'], arm['rule_hits'], arm['route_hits']), (['h02'], [1, 1], [0, 1]))
        self.assertIn('not measured: h02', self.trial.report(self.trial.summary(result)))

    def test_a_tree_shared_by_every_case_needs_no_case_folder(self):
        root = self.tree('large', 'src/a.py')
        result = self.measure([TASK], FakeHelper(), trees={'large': str(root)})
        self.assertTrue(result['rows'][0]['measured'])

    def test_sentences_above_the_line_are_counted(self):
        # S-283
        tasks = [{**TASK, 'id': f'h0{number}', 'prompt': f'sentence {number}'} for number in range(1, 8)]
        for task in tasks:
            self.tree(f'own/{task["id"]}', 'src/a.py')
        helper = FakeHelper(seconds={'sentence 3': 1.2, 'query': 0.4, 'find': 0.4})
        arm = self.trial.summary(self.measure(tasks, helper))['arms']['own']
        self.assertEqual((arm['query']['over_line'], arm['query']['slowest'], arm['find']['over_line']), (1, 1.2, 1))
        self.assertEqual(arm['query']['medians']['h01'], 0.4)
        self.assertIn('1 of 7 sentences above 1 second', self.trial.report(self.trial.summary(self.measure(tasks, helper))))

    def test_interpreter_start_is_reported_on_its_own(self):
        # S-288
        self.tree('own/h01', 'src/a.py')
        summary = self.trial.summary(self.measure([TASK], FakeHelper(seconds={'start': 0.05, 'query': 0.30})))
        self.assertEqual((summary['interpreter']['median'], summary['arms']['own']['query']['medians']['h01']), (0.05, 0.3))
        self.assertIn('interpreter start: median 0.05 s', self.trial.report(summary))

    def test_failed_and_unknown_lookups_are_counted_apart_from_misses(self):
        self.tree('own/h01', 'src/a.py')
        self.tree('own/h02', 'src/b.py')
        other = {**TASK, 'id': 'h02', 'prompt': 'sentence two'}
        arm = self.trial.summary(self.measure([TASK, other], FakeHelper(query='boom')))['arms']['own']
        self.assertEqual((arm['failed'], arm['rule_hits'], arm['route_hits'], arm['attached']), (2, [0, 0], [0, 0], 0))


class RealHelper(TreeCase):
    """One run against the real helper, so that the fields the scorer reads are the ones `query` prints."""

    def test_a_registered_function_is_found_by_the_real_query(self):
        root = self.base / 'own' / 'h01'
        files = {'src/art.py': 'def matte_from_backdrop(image):\n    return image\n',
                 'docs/wiki/art.md': '# Art\n\n## Backdrop\n\nText.\n'}
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8', newline='\n')
        manifest = {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
            {'id': 'backdrop', 'title': 'Remove the backdrop of a painted image', 'aliases': ['matte'], 'kind': 'behavior',
             'boundary': 'test', 'evidence': {'implementation': 'implemented'}, 'docs': ['docs/wiki/art.md#backdrop'],
             'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the function', 'path': 'src/art.py',
                          'symbol': 'matte_from_backdrop'}],
             'rules': [{'id': 'one', 'statement': 'Every painted image loses its backdrop through matte_from_backdrop.',
                        'source_ids': ['impl'], 'reuse': True}]}]}
        (root / 'docs/wiki/routes.json').write_text(json.dumps(manifest), encoding='utf-8')
        task = {'id': 'h01', 'prompt': 'remove the backdrop of the painted image', 'file': 'src/art.py',
                'symbol': 'matte_from_backdrop'}
        result = self.trial.measure([task], {'own': str(self.base / 'own' / '{id}')},
                                    ROOT / 'project-wiki/scripts/wiki.py', repeat=1)
        row = result['rows'][0]
        self.assertEqual((row['rule_hit'], row['route_hit'], row['failed'], row['routes']), (1, 1, False, 1))
        self.assertGreater(row['attach_bytes'], 0)
        self.assertEqual(len(row['query']['seconds']), 2)
        self.assertFalse((root / 'docs/wiki/__pycache__').exists())
        self.assertEqual(sorted(path.name for path in (root / 'docs/wiki').iterdir()), ['art.md', 'routes.json'])


if __name__ == '__main__':
    unittest.main()
