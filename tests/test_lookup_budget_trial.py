"""T-37: what one lookup per requirement sentence costs and finds (S-277 to S-302 in docs/wiki/sdd-roadmap.md)."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / 'project-wiki/scripts/wiki.py'


def load():
    spec = importlib.util.spec_from_file_location('lookup_budget_trial', ROOT / 'evals/lookup_budget_trial.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TASK = {'id': 'h01', 'prompt': 'PRIVATE SENTENCE about the backdrop', 'file': 'src/a.py', 'symbol': 'f'}
BRIEF = 'REUSE src/a.py:1 f — Every image goes through f.\nbackdrop: Remove the backdrop\n'
HIT = 'src/a.py:1 [implementation] f'
AMBIGUOUS = 'NOT DETERMINABLE (ambiguous): Top candidates tie\n'


def answer(reuse=(), locations=(), candidates=0, warning=None):
    match = {'id': 'backdrop', 'title': 'Remove the backdrop', 'match_score': 3.0, 'docs': [], 'locations': list(locations),
             **({'warning': warning} if warning else {})}
    return json.dumps({'query': 'q', 'candidate_count': len(locations), 'truncated': False,
                       'reuse': [{'path': path, 'line': 1, 'symbol': symbol, 'statement': 's', 'derived': False}
                                 for path, symbol in reuse],
                       'matches': [match] if locations or warning else [],
                       **({'unverified_candidates': [{'id': f'c{number}'} for number in range(candidates)]}
                          if candidates else {})})


def manifest(*sources):
    """A manifest with one route per given (path, symbol) source, and one route elsewhere."""
    routes = [{'id': f'r{number}', 'sources': [{'id': 'impl', 'path': path, **({'symbol': symbol} if symbol else {'whole_file': True})}]}
              for number, (path, symbol) in enumerate(sources)]
    return {'routes': [*routes, {'id': 'other', 'sources': [{'id': 'impl', 'path': 'src/z.py', 'symbol': 'z'}]}]}


class TreeCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.trial = load()

    def tree(self, name, *files, routes=None):
        root = self.base / name
        for file in files:
            path = root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('def f():\n    return 1\n\n\ndef g():\n    return 2\n', encoding='utf-8', newline='\n')
        (root / 'docs/wiki').mkdir(parents=True, exist_ok=True)
        (root / 'docs/wiki/routes.json').write_text(json.dumps(routes or manifest(('src/a.py', 'f'))), encoding='utf-8')
        return root


class Scoring(TreeCase):
    def score(self, text, brief=BRIEF, code=0, files=('src/a.py', 'src/b.py'), task=TASK):
        return self.trial.score(task, self.tree('one', *files), code, text, brief)

    def kinds(self, scored):
        return scored['rule_hit'], scored['route_hit'], scored['same_file'], scored['elsewhere']

    def test_a_reuse_line_for_the_expected_function_is_a_rule_hit(self):
        # S-277
        scored = self.score(answer(reuse=[('src/a.py', 'f')]))
        self.assertEqual((self.kinds(scored), scored['failed'], scored['reuse_lines']), ((1, 0, 0, 0), False, 1))

    def test_a_route_located_at_the_expected_function_is_a_route_hit_only(self):
        # S-278
        self.assertEqual(self.kinds(self.score(answer(locations=[HIT, 'src/b.py:5 [consumer] g']))), (0, 1, 0, 0))

    def test_a_route_located_in_another_file_is_attached_elsewhere(self):
        # S-279
        scored = self.score(answer(locations=['src/b.py:1 [implementation] f', 'src/b.py:5 [consumer] g']))
        self.assertEqual(self.kinds(scored), (0, 0, 0, 1))

    def test_a_route_located_at_another_function_of_the_file_is_same_file_only(self):
        # S-290
        self.assertEqual(self.kinds(self.score(answer(locations=['src/a.py:5 [implementation] g']))), (0, 0, 1, 0))

    def test_a_whole_file_location_names_no_function(self):
        self.assertEqual(self.kinds(self.score(answer(locations=['src/a.py (whole file) [declaration]']))), (0, 0, 1, 0))

    def test_a_task_without_a_symbol_is_hit_by_any_location_in_its_file(self):
        task = {'id': 'h01', 'prompt': 'p', 'file': 'src/a.py'}
        self.assertEqual(self.kinds(self.score(answer(locations=['src/a.py (whole file) [declaration]']), task=task)),
                         (0, 1, 0, 0))
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', 'g')]), task=task)), (1, 0, 0, 0))

    def test_a_reuse_line_for_another_function_of_the_file_is_no_rule_hit(self):
        # S-289
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', 'g')]))), (0, 0, 0, 1))

    def test_a_reuse_line_for_the_same_name_in_another_file_is_no_rule_hit(self):
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/b.py', 'f')]))), (0, 0, 0, 1))

    def test_a_name_that_only_contains_the_expected_one_is_no_hit(self):
        for other in ('half', 'f2', 'fx', 'af', 'f_'):
            scored = self.score(answer(reuse=[('src/a.py', other)], locations=[f'src/a.py:1 [implementation] {other}']))
            self.assertEqual(self.kinds(scored), (0, 0, 1, 0), other)

    def test_a_symbol_with_regex_characters_is_compared_as_text(self):
        task = {**TASK, 'symbol': 'f+'}
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', 'ff')]), task=task)), (0, 0, 0, 1))

    def test_a_location_is_compared_by_its_whole_path(self):
        for location in ('src/a.pyc:1 [implementation] f', 'lib/src/a.py:1 [implementation] f', 'src/a.py.old:1 [implementation] f'):
            self.assertEqual(self.kinds(self.score(answer(locations=[location]))), (0, 0, 0, 1), location)
        spaced = {**TASK, 'file': 'src/my a.py'}
        scored = self.score(answer(locations=['src/my a.py:1 [implementation] f']), files=('src/my a.py',), task=spaced)
        self.assertEqual(self.kinds(scored), (0, 1, 0, 0))

    def test_the_expected_file_may_be_written_with_backslashes_or_a_leading_dot(self):
        for file in ('src\\a.py', './src/a.py'):
            self.assertEqual(self.kinds(self.score(answer(locations=[HIT]), task={**TASK, 'file': file})), (0, 1, 0, 0), file)

    def test_three_reuse_lines_for_other_functions_are_counted(self):
        # S-300
        scored = self.score(answer(reuse=[('src/b.py', 'f'), ('src/b.py', 'g'), ('src/a.py', 'g')]))
        self.assertEqual((scored['reuse_lines'], scored['rule_hit'], scored['matched_routes']), (3, 0, 0))

    def test_a_method_is_named_by_its_last_part_as_the_helper_prints_it(self):
        # S-301
        task = {**TASK, 'symbol': 'Painter.matte'}
        scored = self.score(answer(reuse=[('src/a.py', 'matte')], locations=['src/a.py:2 [implementation] Painter.matte']), task=task)
        self.assertEqual(self.kinds(scored), (1, 1, 0, 0))

    def test_nothing_is_attached_when_only_unverified_candidates_come_back(self):
        # S-280
        scored = self.score(answer(candidates=3), brief='No verified route.\nc0\nc1\nc2\n')
        self.assertEqual((scored['attach_bytes'], self.kinds(scored)), (0, (0, 0, 0, 0)))

    def test_attached_bytes_do_not_count_the_carriage_returns_of_windows(self):
        # S-281
        lines = ['x' * 59, 'y' * 59]
        self.assertEqual(len(('\n'.join(lines) + '\n').encode()), 120)
        self.assertEqual(self.score(answer(locations=[HIT]), brief='\r\n'.join(lines) + '\r\n')['attach_bytes'], 120)

    def test_attached_bytes_are_utf8_bytes(self):
        self.assertEqual(self.score(answer(locations=[HIT]), brief='备注\n')['attach_bytes'], 7)

    def test_a_file_missing_from_the_tree_leaves_the_hits_unknown(self):
        # S-286
        scored = self.score(answer(locations=['src/b.py:1 [implementation] f']), files=('src/b.py',))
        self.assertEqual((self.kinds(scored), scored['failed']), ((None, None, None, None), False))
        self.assertEqual((scored['attach_bytes'], scored['matched_routes']), (len(BRIEF.encode()), 1))

    def test_a_failed_lookup_is_unknown_and_attaches_nothing(self):
        # S-287
        scored = self.score('Traceback (most recent call last):', code=2)
        self.assertEqual((self.kinds(scored), scored['attach_bytes'], scored['failed'], scored['reuse_lines']),
                         ((None, None, None, None), 0, True, None))

    def test_an_answer_that_is_not_the_expected_object_is_a_failed_lookup(self):
        for text in ('not json', '[1, 2]', '{"valid": false, "error": "refused"}', '{"matches": {}, "reuse": []}'):
            self.assertTrue(self.score(text)['failed'], text)
            self.assertTrue(self.score(text, code=1)['failed'], text)

    def test_exit_code_1_with_a_complete_answer_is_scored(self):
        # S-291
        scored = self.score(answer(locations=[HIT], warning='Expected one source match, got 0'), code=1)
        self.assertEqual((scored['route_hit'], scored['failed'], scored['attach_bytes']), (1, False, len(BRIEF.encode())))


class Coverage(TreeCase):
    def covering(self, *sources, task=TASK):
        return self.trial.covering_routes(task, manifest(*sources))

    def test_routes_whose_source_names_the_function_are_counted(self):
        self.assertEqual(self.covering(('src/a.py', 'f'), ('src/a.py', 'g'), ('src/b.py', 'f'), ('src/a.py', None)), 1)
        self.assertEqual(self.covering(('src/a.py', 'g')), 0)
        self.assertEqual(self.covering(('src/a.py', 'Painter.matte'), task={**TASK, 'symbol': 'Painter.matte'}), 1)

    def test_a_source_given_by_a_needle_counts_when_the_needle_names_the_function(self):
        routes = {'routes': [{'id': 'r', 'sources': [{'id': 'impl', 'path': 'src/a.py', 'needle': 'def f('}]}]}
        self.assertEqual(self.trial.covering_routes(TASK, routes), 1)

    def test_a_manifest_of_another_shape_covers_nothing(self):
        self.assertEqual(self.trial.covering_routes(TASK, {'routes': [1, {'sources': 'x'}, {'sources': [2]}]}), 0)


class Timing(TreeCase):
    def test_the_first_run_is_dropped_and_the_median_and_maximum_reported(self):
        self.assertEqual(self.trial.timing([3.0, 0.5, 0.7, 0.6, 0.9, 2.0]), {'median': 0.7, 'max': 2.0, 'timed': 5})

    def test_a_single_run_has_no_timing(self):
        self.assertEqual(self.trial.timing([3.0]), {'median': None, 'max': None, 'timed': 0})


class FakeHelper:
    """Stands in for the helper process. `seconds` maps a sentence, or a command name, to the seconds of each of its
    calls in turn (the last value repeats); `query` and `find` map a sentence to what the command returns."""

    def __init__(self, seconds=None, query=None, find=None, default=None):
        self.seconds, self.query, self.find = seconds or {}, query or {}, find or {}
        self.default = default or answer(reuse=[('src/a.py', 'f')])
        self.calls, self.count = [], {}

    def took(self, *keys):
        key = next((key for key in keys if key in self.seconds), None)
        values = self.seconds.get(key, [0.3])
        values = values if isinstance(values, list) else [values]
        self.count[key] = self.count.get(key, 0) + 1
        return values[min(self.count[key], len(values)) - 1]

    def __call__(self, arguments, cwd):
        self.calls.append((list(arguments), cwd))
        if arguments[:2] == ['-c', 'pass']:
            return 0, '', self.took('start')
        command, sentence = arguments[1], arguments[-1]
        if command == 'find':
            code, text = self.find.get(sentence, (1, AMBIGUOUS))
            return code, text, self.took((sentence, 'find'), sentence, 'find')
        if '--json' in arguments:
            code, text = self.query.get(sentence, (0, self.default))
            return code, text, self.took((sentence, 'first'), sentence, 'first')
        code = self.query.get(sentence, (0, ''))[0]
        return code, BRIEF if code in (0, 1) else '', self.took((sentence, 'query'), sentence, 'query')


class Measuring(TreeCase):
    def tasks(self, count):
        tasks = [{**TASK, 'id': f'h0{number}', 'prompt': f'sentence {number}'} for number in range(1, count + 1)]
        for task in tasks:
            self.tree(f'own/{task["id"]}', 'src/a.py')
        return tasks

    def measure(self, tasks, helper, trees=None, repeat=5):
        trees = trees or {'own': str(self.base / 'own' / '{id}')}
        return self.trial.measure(tasks, trees, Path('wiki.py'), repeat=repeat, call=helper)

    def arm(self, tasks, helper, **options):
        found = self.trial.summary(self.measure(tasks, helper, **options))
        return found['arms']['own'], self.trial.report(found)

    def test_each_sentence_is_asked_first_and_then_timed_in_turn_with_the_interpreter(self):
        tasks = self.tasks(2)
        helper = FakeHelper()
        result = self.measure(tasks, helper, repeat=2)
        roots = [str(self.base / 'own' / task['id']) for task in tasks]
        first = [['wiki.py', 'query', '--root', root, '--brief', '--json', '--', task['prompt']] for root, task in zip(roots, tasks)]
        one_round = [['-c', 'pass']] + [['wiki.py', form, '--root', root, *options, '--', task['prompt']]
                                        for root, task in zip(roots, tasks) for form, options in (('query', ['--brief']), ('find', []))]
        self.assertEqual([arguments for arguments, _ in helper.calls], first + one_round * 3)
        self.assertEqual({cwd for _, cwd in helper.calls}, {None})
        row = result['rows'][0]
        self.assertEqual((row['arm'], row['id'], row['measured'], row['routes'], row['covering_routes']), ('own', 'h01', True, 2, 1))
        self.assertEqual((len(row['query']['seconds']), len(row['find']['seconds']), len(result['interpreter'])), (3, 3, 3))
        self.assertEqual((row['rule_hit'], row['attach_bytes'], row['query']['bytes'], row['json_bytes']),
                         (1, len(BRIEF.encode()), len(BRIEF.encode()), len(helper.default.encode())))
        self.assertEqual((row['find']['code'], row['find']['reason'], row['find']['bytes']), (1, 'ambiguous', len(AMBIGUOUS)))
        self.assertEqual((result['repeat'], sorted(result)), (2, ['interpreter', 'platform', 'python', 'repeat', 'rows']))

    def test_the_sentence_and_the_tree_never_reach_the_rows_or_the_report(self):
        # S-284
        self.tree('own/h01', 'src/a.py')
        result = self.measure([TASK], FakeHelper())
        written = json.dumps(result, ensure_ascii=False) + self.trial.report(self.trial.summary(result))
        for private in ('PRIVATE', 'backdrop', 'src/a.py', str(self.base), self.base.name, 'Every image'):
            self.assertEqual(written.count(private), 0, private)
        self.assertIn('h01', written)
        self.assertEqual(sorted(result['rows'][0]), sorted([
            'arm', 'id', 'measured', 'routes', 'covering_routes', 'first_seconds', 'json_bytes', 'query', 'find', 'failed',
            'attach_bytes', 'reuse_lines', 'matched_routes', 'rule_hit', 'route_hit', 'same_file', 'elsewhere']))

    def test_a_case_without_its_tree_is_listed_as_not_measured(self):
        # S-285
        self.tree('own/h01', 'src/a.py')
        other = {**TASK, 'id': 'h02', 'prompt': 'sentence two'}
        (self.base / 'own/h03').mkdir()
        third = {**TASK, 'id': 'h03', 'prompt': 'sentence three'}
        result = self.measure([TASK, other, third], FakeHelper())
        self.assertEqual([(row['id'], row['measured']) for row in result['rows']], [('h01', True), ('h02', False), ('h03', False)])
        arm = self.trial.summary(result)['arms']['own']
        self.assertEqual((arm['cases'], arm['not_measured'], arm['rule_hits'], arm['route_hits']), (1, ['h02', 'h03'], [1, 1], [0, 1]))
        self.assertIn('1 sentences measured, 2 routes; not measured: h02, h03', self.trial.report(self.trial.summary(result)))

    def test_a_manifest_with_a_byte_order_mark_is_read_as_the_helper_reads_it(self):
        root = self.tree('own/h01', 'src/a.py')
        (root / 'docs/wiki/routes.json').write_text(json.dumps(manifest(('src/a.py', 'f'))), encoding='utf-8-sig')
        self.assertTrue(self.measure([TASK], FakeHelper())['rows'][0]['measured'])

    def test_a_tree_shared_by_every_case_needs_no_case_folder(self):
        root = self.tree('large', 'src/a.py')
        result = self.measure([TASK], FakeHelper(), trees={'large': str(root)})
        self.assertTrue(result['rows'][0]['measured'])
        self.assertIn('## large', self.trial.report(self.trial.summary(result)))

    def test_the_report_gives_each_sentence_its_median_and_slowest_run(self):
        # S-282
        arm, report = self.arm(self.tasks(1), FakeHelper(seconds={'query': [3.0, 0.5, 0.7, 0.6, 0.9, 2.0], 'find': 0.2}))
        self.assertEqual((arm['query']['medians']['h01'], arm['query']['maxima']['h01']), (0.7, 2.0))
        self.assertIn('| h01 | 0.7 | 2.0 | 0.2 | 0.2 |', report)

    def test_sentences_above_the_line_are_counted(self):
        # S-283
        arm, report = self.arm(self.tasks(7), FakeHelper(seconds={'sentence 3': 1.2, 'query': 0.4, 'find': 0.4}))
        self.assertEqual((arm['query']['over_line'], arm['query']['slowest'], arm['find']['over_line']), (1, 1.2, 1))
        self.assertEqual(arm['query']['medians']['h01'], 0.4)
        self.assertIn('- `query`: slowest median 1.2 s; 1 of 7 sentences above 1 second', report)

    def test_a_median_of_exactly_the_line_is_not_above_it(self):
        # S-292
        arm, report = self.arm(self.tasks(7), FakeHelper(seconds={'sentence 3': 1.0, 'query': 0.4, 'find': 0.4}))
        self.assertEqual((arm['query']['over_line'], arm['query']['slowest']), (0, 1.0))
        self.assertIn('0 of 7 sentences above 1 second', report)

    def test_the_first_lookup_on_a_tree_is_reported_apart(self):
        # S-295
        arm, report = self.arm(self.tasks(1), FakeHelper(seconds={'first': 2.0, 'query': 0.3, 'find': [1.5, 0.3]}))
        self.assertEqual((arm['query']['medians']['h01'], arm['query']['first_slowest'], arm['find']['first_slowest']), (0.3, 2.0, 1.5))
        self.assertIn('- `query`: slowest median 0.3 s; 0 of 1 sentences above 1 second; slowest first lookup 2.0 s', report)
        self.assertIn('- `find`: slowest median 0.3 s; 0 of 1 sentences above 1 second; slowest first lookup 1.5 s', report)

    def test_interpreter_start_is_reported_on_its_own(self):
        # S-288
        helper = FakeHelper(seconds={'start': [0.9, 0.05, 0.07, 0.05, 0.05, 0.06], 'query': 0.30})
        result = self.measure(self.tasks(1), helper)
        summary = self.trial.summary(result)
        self.assertEqual(result['interpreter'], [0.9, 0.05, 0.07, 0.05, 0.05, 0.06])
        self.assertEqual((summary['interpreter']['median'], summary['arms']['own']['query']['medians']['h01']), (0.05, 0.3))
        self.assertIn('interpreter start: median 0.05 s', self.trial.report(summary))

    def test_a_find_that_was_refused_is_left_out_of_its_timing(self):
        # S-296
        stale = (1, 'NOT DETERMINABLE (stale_index): docs/wiki/route-index.* does not match current sources\n')
        tasks = self.tasks(2)
        helper = FakeHelper(seconds={('sentence 1', 'find'): 0.6, ('sentence 2', 'find'): 0.2}, find={'sentence 1': stale})
        arm, report = self.arm(tasks, helper)
        self.assertEqual((arm['find']['slowest'], arm['find']['counted'], arm['find']['refused'], arm['find']['medians']['h01']),
                         (0.2, 1, {'stale_index': 1}, None))
        self.assertIn('- `find`: slowest median 0.2 s; 0 of 1 sentences above 1 second', report)
        self.assertIn('`find` refused 1 (stale_index 1)', report)
        self.assertIn('| h01 | 0.3 | 0.3 | refused | refused |', report)

    def test_a_find_that_cannot_decide_is_still_timed(self):
        arm, report = self.arm(self.tasks(1), FakeHelper())
        self.assertEqual((arm['find']['counted'], arm['find']['refused'], arm['find']['undetermined']), (1, {}, 1))
        self.assertIn('`find` gave no single route for 1 of 1', report)

    def test_a_failed_lookup_is_left_out_of_the_timing_and_counted(self):
        # S-297, and the report line of S-287
        tasks = self.tasks(2)
        helper = FakeHelper(seconds={('sentence 1', 'query'): 0.06, ('sentence 2', 'query'): 0.30},
                            query={'sentence 1': (2, 'usage: wiki.py')})
        arm, report = self.arm(tasks, helper)
        self.assertEqual((arm['query']['slowest'], arm['query']['counted'], arm['failed'], arm['answered']), (0.3, 1, 1, 1))
        self.assertEqual((arm['rule_hits'], arm['attached']), ([1, 1], 1))
        self.assertIn('- `query`: slowest median 0.3 s; 0 of 1 sentences above 1 second', report)
        self.assertIn('failed lookups 1', report)
        self.assertIn('| h01 | failed | failed |', report)

    def test_misses_are_split_by_whether_the_manifest_has_a_route_for_the_function(self):
        # S-293 and S-294
        tasks = self.tasks(3)
        self.tree('own/h01', 'src/a.py', routes=manifest(('src/a.py', 'g')))
        miss = (0, answer(locations=['src/b.py:1 [implementation] f']))
        arm, report = self.arm(tasks, FakeHelper(query={'sentence 1': miss, 'sentence 2': miss}))
        self.assertEqual(arm['misses'], {'uncovered': 1, 'covered': 1})
        self.assertIn('of 2 known misses: 1 with no route for the function in the manifest, 1 with such a route that was not returned',
                      report)

    def test_the_report_gives_hits_and_bytes_with_their_denominators(self):
        tasks = self.tasks(5)
        gone = {**TASK, 'id': 'h06', 'prompt': 'sentence 6'}
        self.tree('own/h06', 'src/b.py')
        helper = FakeHelper(query={'sentence 2': (0, answer(locations=[HIT])),
                                   'sentence 3': (0, answer(locations=['src/a.py:5 [implementation] g'])),
                                   'sentence 4': (0, answer(locations=['src/b.py:1 [implementation] f'])),
                                   'sentence 5': (0, answer(candidates=3)),
                                   'sentence 6': (0, answer(locations=['src/b.py:1 [implementation] f']))})
        arm, report = self.arm([*tasks, gone], helper)
        size = len(BRIEF.encode())
        self.assertEqual((arm['rule_hits'], arm['route_hits'], arm['same_file'], arm['elsewhere']), ([1, 5], [1, 5], [1, 5], [1, 5]))
        # S-302
        self.assertEqual((arm['unjudged'], arm['attached'], arm['answered'], arm['attach_bytes']), (1, 5, 6, {'median': size, 'max': size}))
        self.assertEqual(arm['reuse_lines'], {'sentences': 1, 'lines': 1})
        self.assertIn('- rule hits 1 of 5 known; route hits 1 of 5 known; same file only 1 of 5 known; attached elsewhere 1 of 5 known; '
                      'attached but not judged 1; failed lookups 0', report)
        self.assertIn(f'- something to attach for 5 of 6 answered: median {size} bytes, largest {size}', report)
        self.assertIn('- REUSE lines: 1 in 1 sentences', report)

    def test_a_median_between_two_sizes_is_not_cut(self):
        tasks = self.tasks(2)
        helper = FakeHelper(query={'sentence 2': (1, answer(locations=[HIT], warning='w'))})
        with patch.object(self.trial, 'attach_size', side_effect=[10, 13]):
            arm, _ = self.arm(tasks, helper)
        self.assertEqual(arm['attach_bytes'], {'median': 11.5, 'max': 13})

    def test_an_arm_with_nothing_measured_is_still_listed(self):
        found = self.trial.summary(self.measure([TASK], FakeHelper()))
        self.assertIn('## own\n\n0 sentences measured; not measured: h01', self.trial.report(found))


class CommandLine(TreeCase):
    """The command as a user starts it, against the real helper, so that the fields read are the ones it prints."""

    def project(self, name='own/h01'):
        root = self.base / name
        files = {'src/art.py': 'def matte_from_backdrop(image):\n    return image\n',
                 'docs/wiki/art.md': '# Art\n\n## Backdrop\n\nText.\n'}
        for file, content in files.items():
            path = root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8', newline='\n')
        routes = {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
            {'id': 'backdrop', 'title': 'Remove the backdrop of a painted image', 'aliases': ['matte'], 'kind': 'behavior',
             'boundary': 'test', 'evidence': {'implementation': 'implemented'}, 'docs': ['docs/wiki/art.md#backdrop'],
             'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the function', 'path': 'src/art.py',
                          'symbol': 'matte_from_backdrop'}],
             'rules': [{'id': 'one', 'statement': 'Every painted image loses its backdrop through matte_from_backdrop.',
                        'source_ids': ['impl'], 'reuse': True}]}]}
        (root / 'docs/wiki/routes.json').write_text(json.dumps(routes), encoding='utf-8')
        built = subprocess.run([sys.executable, '-B', str(WIKI), 'build', '--root', str(root)], capture_output=True)
        self.assertEqual(built.returncode, 0, built.stdout)  # `find` refuses a tree whose generated index is not current
        return root

    def questions(self, *tasks):
        path = self.base / 'questions.json'
        path.write_text(json.dumps(list(tasks)), encoding='utf-8')
        return path

    def run_main(self, *arguments):
        output, errors = io.StringIO(), io.StringIO()
        with patch('sys.argv', ['lookup_budget_trial.py', *map(str, arguments)]), contextlib.redirect_stdout(output), \
                contextlib.redirect_stderr(errors):
            try:
                code = self.trial.main()
            except SystemExit as stopped:
                code = stopped.code
        return code, output.getvalue(), errors.getvalue()

    def before(self, root):
        return sorted((str(path.relative_to(root)), path.stat().st_size) for path in root.rglob('*') if path.is_file())

    def test_a_run_writes_ids_and_numbers_only(self):
        root = self.project()
        kept = self.before(root)
        task = {'id': 'h01', 'prompt': 'remove the backdrop of the painted image', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        dashed = {**task, 'id': 'h02', 'prompt': '-remove the backdrop of the painted image'}
        self.project('own/h02')
        out = self.base / 'out'
        code, printed, _ = self.run_main('run', out, '--questions', self.questions(task, dashed),
                                         '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual(code, 0)
        self.assertEqual(sorted(path.name for path in out.iterdir()), ['report.md', 'rows.json'])
        rows, report = (out / 'rows.json').read_text(encoding='utf-8'), (out / 'report.md').read_text(encoding='utf-8')
        self.assertEqual(report, printed)
        for private in ('backdrop', 'painted', 'src/art.py', 'matte', str(self.base), self.base.name, 'Every'):
            self.assertEqual((rows + report).count(private), 0, private)
        result = json.loads(rows)
        first, second = result['rows']
        self.assertEqual((first['rule_hit'], first['route_hit'], first['failed'], first['routes'], first['covering_routes'],
                          first['reuse_lines'], first['matched_routes']), (1, 1, False, 1, 1, 1, 1))
        self.assertGreater(first['attach_bytes'], 0)
        self.assertEqual((len(first['query']['seconds']), len(first['find']['seconds']), result['repeat']), (2, 2, 1))
        self.assertEqual((first['find']['code'], first['find']['reason']), (0, None))
        # S-299: a sentence that starts with a dash is measured like any other
        self.assertEqual((second['failed'], second['rule_hit'], second['query']['code']), (False, 1, 0))
        self.assertIn('2 sentences measured, 1 routes', report)
        self.assertEqual(self.before(root), kept)

    def test_two_cases_with_one_id_are_refused_before_anything_is_written(self):
        # S-298
        self.project()
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        code, _, errors = self.run_main('run', out, '--questions', self.questions(task, {**task, 'prompt': 'two'}),
                                        '--tree', f'own={self.base / "own" / "{id}"}', '--wiki', WIKI)
        self.assertEqual((code, out.exists()), (2, False))
        self.assertIn('h01', errors)

    def test_input_that_cannot_be_measured_is_refused_before_anything_is_written(self):
        self.project()
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        tree = f'own={self.base / "own" / "{id}"}'
        out = self.base / 'out'
        for questions in ([], {'tasks': [task]}, ['h01'], [{**task, 'id': 1}], [{**task, 'id': '../h01'}], [{**task, 'id': 'a|b'}],
                          [{'id': 'h01', 'prompt': 'one'}], [{**task, 'prompt': ''}], [{**task, 'symbol': 3}]):
            path = self.base / 'bad.json'
            path.write_text(json.dumps(questions), encoding='utf-8')
            self.assertEqual(self.run_main('run', out, '--questions', path, '--tree', tree, '--wiki', WIKI)[0], 2, questions)
        good = self.questions(task)
        for arguments in (['--tree', tree, '--tree', tree], ['--tree', 'own'], ['--tree', 'own='], ['--tree', tree, '--repeat', 0],
                          ['--tree', tree, '--wiki', self.base / 'no-such-wiki.py']):
            self.assertEqual(self.run_main('run', out, '--questions', good, *arguments)[0], 2, arguments)
        self.assertFalse(out.exists())

    def test_a_run_in_which_no_lookup_answered_does_not_end_as_a_success(self):
        root = self.project()
        (root / 'docs/wiki/routes.json').write_text(json.dumps({'routes': [{'id': 'Bad Id'}]}), encoding='utf-8')
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        code, printed, _ = self.run_main('run', out, '--questions', self.questions(task),
                                         '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual(code, 1)
        self.assertIn('failed lookups 1', printed)
        self.assertIn('| h01 | failed | failed |', printed)


if __name__ == '__main__':
    unittest.main()
