"""T-37: what one lookup per requirement sentence costs and finds (S-277 to S-344 in docs/wiki/sdd-roadmap.md)."""
import contextlib
import importlib.util
import io
import json
import os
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
NO_ROUTE = 'NOT DETERMINABLE (unknown): No curated route matches; repair the route instead of guessing\n'
STALE = 'NOT DETERMINABLE (stale_index): docs/wiki/route-index.* does not match current sources\n'
OWNER = 'OWNER backdrop: Remove the backdrop [behavior/implemented] reviewed unknown\n'
REFUSED = '{"valid": false, "error": "Expected schema_version 1 (legacy) or 2"}\n'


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

    def bound(self, source, printed, task, locations=(), rule='one'):
        """The score of an answer whose one REUSE line prints `printed` and names a rule bound to the symbol `source`."""
        routes = {'routes': [{'id': 'backdrop', 'sources': [{'id': 'impl', 'path': 'src/a.py', 'symbol': source}],
                              'rules': [{'id': 'one', 'statement': 's', 'source_ids': ['impl'], 'reuse': True}]}]}
        root = self.tree(f'bound-{source}-{rule}', 'src/a.py', routes=routes)
        found = json.loads(answer(reuse=[('src/a.py', printed)], locations=locations))
        found['reuse'][0].update(route_id='backdrop', rule_id=rule)
        return self.kinds(self.trial.score(task, root, 0, json.dumps(found), BRIEF)), self.trial.covering_routes(task, routes)

    def kinds(self, scored):
        return scored['rule_hit'], scored['route_hit'], scored['same_file'], scored['elsewhere']

    def ruled(self, name, routes, printed, task=TASK, route='backdrop', rule='one'):
        """The kinds of hit of an answer whose one REUSE line prints `printed` and names this route and rule."""
        root = self.tree(name, 'src/a.py', routes={'routes': routes})
        found = json.loads(answer(reuse=[('src/a.py', printed)]))
        found['reuse'][0].update(route_id=route, rule_id=rule)
        return self.kinds(self.trial.score(task, root, 0, json.dumps(found), BRIEF))

    def route(self, ident, sources, bound, path='src/a.py'):
        return {'id': ident, 'sources': [{'id': key, 'path': path, **source} for key, source in sources.items()],
                'rules': [{'id': 'one', 'statement': 's', 'source_ids': bound, 'reuse': True}]}

    def cased(self, name):
        """A tree holding `src/a.py` whose manifest, REUSE line and location all write `SRC/a.py`, and that answer."""
        routes = {'routes': [self.route('backdrop', {'impl': {'symbol': 'f'}}, ['impl'], path='SRC/a.py')]}
        root = self.tree(name, 'src/a.py', routes=routes)
        found = json.loads(answer(reuse=[('SRC/a.py', 'f')], locations=['SRC/a.py:1 [implementation] f']))
        found['reuse'][0].update(route_id='backdrop', rule_id='one')
        return root, routes, json.dumps(found)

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
        self.assertEqual(self.bound('Painter.matte', 'matte', task, ['src/a.py:2 [implementation] Painter.matte']), ((1, 1, 0, 0), 1))

    def test_a_longer_qualified_name_is_another_function(self):
        # S-317
        task = {**TASK, 'symbol': 'Painter.matte'}
        for other in ('Outer.Painter.matte', 'Painter.matte.extra', 'xPainter.matte'):
            found = self.bound(other, 'matte' if other.endswith('matte') else 'extra', task, [f'src/a.py:2 [implementation] {other}'])
            self.assertEqual(found, ((0, 0, 1, 0), 0), other)

    def test_a_rule_bound_to_a_method_of_the_same_name_is_no_hit_for_a_function(self):
        # S-318
        self.assertEqual(self.bound('Painter.f', 'f', TASK), ((0, 0, 0, 1), 0))
        self.assertEqual(self.bound('f', 'f', TASK), ((1, 0, 0, 0), 1))

    def test_a_reuse_line_whose_rule_the_manifest_does_not_hold_is_compared_by_its_printed_name(self):
        # S-321
        self.assertEqual(self.bound('Painter.f', 'f', TASK, rule='gone')[0], (1, 0, 0, 0))
        self.assertEqual(self.bound('Painter.f', 'g', TASK, rule='gone')[0], (0, 0, 0, 1))

    def test_a_rule_is_held_against_the_source_it_is_bound_to_and_not_another_of_its_route(self):
        both = {'impl': {'symbol': 'f'}, 'method': {'symbol': 'Painter.f'}}
        self.assertEqual(self.ruled('other-source', [self.route('backdrop', both, ['method'])], 'f'), (0, 0, 0, 1))
        self.assertEqual(self.ruled('own-source', [self.route('backdrop', both, ['impl'])], 'f'), (1, 0, 0, 0))

    def test_a_rule_is_looked_up_in_the_route_the_reuse_line_names(self):
        routes = [self.route('first', {'impl': {'symbol': 'f'}}, ['impl']), self.route('second', {'impl': {'symbol': 'Painter.f'}}, ['impl'])]
        self.assertEqual(self.ruled('two-routes-a', routes, 'f', route='second'), (0, 0, 0, 1))
        self.assertEqual(self.ruled('two-routes-b', routes, 'f', route='first'), (1, 0, 0, 0))

    def test_a_reuse_line_that_prints_a_whole_needle_is_held_against_the_whole_name(self):
        # S-327
        needle = 'Painter.matte = function (image) {'
        task = {**TASK, 'symbol': 'Painter.matte'}
        self.assertEqual(self.ruled('needle', [self.route('backdrop', {'impl': {'needle': needle}}, ['impl'])], needle, task), (1, 0, 0, 0))
        other = 'Other.matte = function (image) {'
        self.assertEqual(self.ruled('needle-other', [self.route('backdrop', {'impl': {'needle': other}}, ['impl'])], other, task),
                         (0, 0, 0, 1))

    def test_a_dollar_sign_is_part_of_a_name(self):
        # S-328
        place = 'src/a.py:1 [implementation] function $emit(name) {'
        self.assertEqual(self.kinds(self.score(answer(locations=[place]), task={**TASK, 'symbol': 'emit'})), (0, 0, 1, 0))
        self.assertEqual(self.kinds(self.score(answer(locations=[place]), task={**TASK, 'symbol': '$emit'})), (0, 1, 0, 0))
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', '$emit')]), task={**TASK, 'symbol': 'emit'})), (0, 0, 0, 1))
        self.assertEqual(self.kinds(self.score(answer(locations=['src/a.py:1 [implementation] emit$ = of(1)']),
                                               task={**TASK, 'symbol': 'emit'})), (0, 0, 1, 0))

    def test_a_rule_with_two_sources_is_held_against_its_first_as_the_line_names_it(self):
        # S-329
        both = {'method': {'symbol': 'Painter.f'}, 'plain': {'symbol': 'f'}}
        self.assertEqual(self.ruled('first-method', [self.route('backdrop', both, ['method', 'plain'])], 'f'), (0, 0, 0, 1))
        self.assertEqual(self.ruled('first-plain', [self.route('backdrop', both, ['plain', 'method'])], 'f'), (1, 0, 0, 0))

    def test_a_path_in_another_case_is_the_same_file_where_the_file_system_ignores_case(self):
        # S-330
        root, routes, found = self.cased('cased')
        if not (root / 'SRC/a.py').is_file():
            self.skipTest('this file system tells SRC from src')
        self.assertEqual(self.kinds(self.trial.score(TASK, root, 0, found, BRIEF)), (1, 1, 0, 0))
        self.assertEqual(self.trial.covering_routes(TASK, routes, root), 1)
        self.assertEqual(self.trial.covering_routes(TASK, routes), 0)
        elsewhere = answer(reuse=[('SRC/b.py', 'f')], locations=['SRC/b.py:1 [implementation] f'])
        self.assertEqual(self.kinds(self.trial.score(TASK, root, 0, elsewhere, BRIEF)), (0, 0, 0, 1))

    def test_a_path_in_another_case_is_judged_by_what_the_file_system_opens(self):
        # S-330 on any file system: the answer of the file system is put in its place
        root, routes, found = self.cased('cased-any')
        asked = []

        def same(first, second, opens):
            asked.append((Path(first).relative_to(root).as_posix(), Path(second).relative_to(root).as_posix()))
            return opens

        with patch.object(self.trial.os.path, 'samefile', lambda first, second: same(first, second, True)):
            self.assertEqual(self.kinds(self.trial.score(TASK, root, 0, found, BRIEF)), (1, 1, 0, 0))
            self.assertEqual(self.trial.covering_routes(TASK, routes, root), 1)
        self.assertEqual(set(asked), {('SRC/a.py', 'src/a.py')})
        with patch.object(self.trial.os.path, 'samefile', lambda first, second: same(first, second, False)):
            self.assertEqual(self.kinds(self.trial.score(TASK, root, 0, found, BRIEF)), (0, 0, 0, 1))
            self.assertEqual(self.trial.covering_routes(TASK, routes, root), 0)
        with patch.object(self.trial.os.path, 'samefile', side_effect=OSError('no such file')):
            self.assertEqual(self.kinds(self.trial.score(TASK, root, 0, found, BRIEF)), (0, 0, 0, 1))

    def test_a_reuse_line_is_judged_by_its_bound_source_whatever_name_the_helper_prints(self):
        # S-333: the helper prints the name a needle declares, `inner`, `enum`, `fn`
        task = {**TASK, 'symbol': 'Painter.matte'}
        needle = 'Painter.matte = function inner(image) {'
        self.assertEqual(self.ruled('declared', [self.route('backdrop', {'impl': {'needle': needle}}, ['impl'])], 'inner', task), (1, 0, 0, 0))
        other = 'Other.matte = function inner(image) {'
        self.assertEqual(self.ruled('declared-other', [self.route('backdrop', {'impl': {'needle': other}}, ['impl'])], 'inner', task),
                         (0, 0, 0, 1))
        plain = [self.route('backdrop', {'impl': {'needle': 'pub const fn f(image: u8) -> u8 {'}}, ['impl'])]
        self.assertEqual(self.ruled('declared-fn', plain, 'fn'), (1, 0, 0, 0))

    def test_a_whole_needle_printed_for_a_rule_the_manifest_does_not_hold_is_compared_as_text(self):
        task = {**TASK, 'symbol': 'Painter.matte'}
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', 'Painter.matte = function (image) {')]), task=task)), (1, 0, 0, 0))
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', 'Other.matte = function (image) {')]), task=task)), (0, 0, 0, 1))
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', 'inner')]), task=task)), (0, 0, 0, 1))

    def test_a_repeated_rule_id_is_told_apart_by_the_statement_of_the_line(self):
        # S-338
        both = {'method': {'symbol': 'Painter.f'}, 'plain': {'symbol': 'f'}}
        route = {'id': 'backdrop', 'sources': [{'id': key, 'path': 'src/a.py', **source} for key, source in both.items()],
                 'rules': [{'id': 'one', 'statement': 'Methods paint.', 'source_ids': ['method'], 'reuse': True},
                           {'id': 'one', 'statement': 'Functions paint too.', 'source_ids': ['plain'], 'reuse': True}]}
        root = self.tree('twice', 'src/a.py', routes={'routes': [route]})

        def kinds(statement):
            found = json.loads(answer(reuse=[('src/a.py', 'f')]))
            found['reuse'][0].update(route_id='backdrop', rule_id='one', statement=statement)
            return self.kinds(self.trial.score(TASK, root, 0, json.dumps(found), BRIEF))

        self.assertEqual(kinds('Functions paint too.'), (1, 0, 0, 0))
        self.assertEqual(kinds('Methods paint.'), (0, 0, 0, 1))
        self.assertEqual(kinds('Neither statement.'), (None, None, None, None))  # then it may be either rule of that id
        found = json.loads(answer(reuse=[('src/a.py', 'f'), ('src/a.py', 'f')]))
        for item, statement in zip(found['reuse'], ('Methods paint.', 'Functions paint too.')):
            item.update(route_id='backdrop', rule_id='one', statement=statement)
        scored = self.trial.score(TASK, root, 0, json.dumps(found), BRIEF)  # each line is judged with the rules of its own statement
        self.assertEqual((self.kinds(scored), scored['reuse_ambiguous']), ((1, 0, 0, 0), 0))

    def twins(self, name, bound, lines, task=TASK, marked=None):
        """The score where one route holds a rule of one id and one statement for each symbol of `bound`, and the
        answer has `lines` REUSE lines of that id; `marked` says which of the rules are marked for reuse."""
        marked = marked or [True] * len(bound)
        route = {'id': 'backdrop', 'sources': [{'id': f's{number}', 'path': 'src/a.py', 'symbol': symbol}
                                               for number, symbol in enumerate(bound)],
                 'rules': [{'id': 'one', 'statement': 's', 'source_ids': [f's{number}'], **({'reuse': True} if marked[number] else {})}
                           for number in range(len(bound))]}
        root = self.tree(name, 'src/a.py', routes={'routes': [route]})
        found = json.loads(answer(reuse=[('src/a.py', 'f')] * lines))
        for item in found['reuse']:
            item.update(route_id='backdrop', rule_id='one')
        scored = self.trial.score(task, root, 0, json.dumps(found), BRIEF)
        return self.kinds(scored), scored['reuse_ambiguous']

    def test_a_rule_whose_sources_are_written_as_one_string_is_read_as_the_helper_reads_it(self):
        # the helper takes the first character of such a string for the id of the source
        def scored(name, rules, lines, symbol):
            route = {'id': 'backdrop', 'sources': [{'id': 'a', 'path': 'src/a.py', 'symbol': 'gloss'},
                                                   {'id': 's', 'path': 'src/a.py', 'symbol': 'shine'}],
                     'rules': [{'id': 'one', 'statement': 's', 'source_ids': bound, 'reuse': True} for bound in rules]}
            root = self.tree(name, 'src/a.py', routes={'routes': [route]})
            found = json.loads(answer(reuse=[('src/a.py', printed) for printed in lines]))
            for item in found['reuse']:
                item.update(route_id='backdrop', rule_id='one', statement='s')
            result = self.trial.score({**TASK, 'file': 'src/a.py', 'symbol': symbol}, root, 0, json.dumps(found), BRIEF)
            return self.kinds(result)[0], result['reuse_ambiguous']
        self.assertEqual(scored('string-one', ['a'], ['other'], 'gloss'), (1, 0))  # judged by the source, not by what is printed
        self.assertEqual(scored('string-one-miss', ['a'], ['shine'], 'shine'), (0, 0))
        self.assertEqual(scored('string-long', ['say'], ['x'], 'shine'), (1, 0))
        self.assertEqual(scored('string-twin', ['a', ['s']], ['gloss', 'shine'], 'gloss'), (1, 0))
        self.assertEqual(scored('string-twin-far', ['a', ['s']], ['gloss', 'shine'], 'far'), (0, 0))
        self.assertEqual(scored('string-twin-cut', ['a', ['s']], ['gloss'], 'gloss'), (None, 1))
        self.assertEqual(scored('string-empty', ['', ['s']], ['shine'], 'shine'), (1, 0))  # the helper prints no line for a rule bound to nothing

    def test_rules_of_one_id_and_one_statement_whose_lines_are_all_there_are_scored(self):
        # S-339: one of the two lines is the line of the rule bound to `f`, whatever each prints
        self.assertEqual(self.twins('twins', ['g', 'f'], 2), ((1, 0, 0, 0), 0))
        self.assertEqual(self.twins('twins-turned', ['f', 'g'], 2), ((1, 0, 0, 0), 0))
        self.assertEqual(self.twins('twins-three', ['g', 'h', 'f'], 3), ((1, 0, 0, 0), 0))
        self.assertEqual(self.twins('twins-two-of-three', ['g', 'f', 'f'], 2), ((1, 0, 0, 0), 0))

    def test_a_line_that_may_be_the_line_of_either_such_rule_leaves_the_hits_unknown(self):
        # S-340
        other = {**TASK, 'symbol': 'Other.f'}
        unknown = (None, None, None, None)
        self.assertEqual(self.twins('either', ['Painter.f', 'Other.f'], 1, other), (unknown, 1))
        self.assertEqual(self.twins('either-first', ['Painter.f', 'Other.f'], 1, {**TASK, 'symbol': 'Painter.f'}), (unknown, 1))
        self.assertEqual(self.twins('either-two-of-three', ['g', 'h', 'f'], 2), (unknown, 2))
        scored = self.trial.score(other, self.base / 'either', 0, answer(), BRIEF)
        self.assertEqual((scored['rule_hit'], scored['reuse_ambiguous']), (0, 0))

    def test_such_rules_that_agree_about_the_function_need_no_telling_apart(self):
        self.assertEqual(self.twins('agree-none', ['g', 'h'], 1), ((0, 0, 0, 1), 0))
        self.assertEqual(self.twins('agree-all', ['f', 'f'], 1), ((1, 0, 0, 0), 0))
        self.assertEqual(self.twins('more-lines-than-rules', ['g'], 2), ((0, 0, 0, 1), 0))  # however many lines there are
        self.assertEqual(self.twins('more-lines-than-twins', ['g', 'h'], 3), ((0, 0, 0, 1), 0))

    def test_an_unknown_rule_hit_does_not_hide_a_hit_by_another_line(self):
        route = {'id': 'backdrop', 'sources': [{'id': key, 'path': 'src/a.py', 'symbol': key} for key in ('g', 'f')],
                 'rules': [{'id': 'one', 'statement': 's', 'source_ids': ['g'], 'reuse': True},
                           {'id': 'one', 'statement': 's', 'source_ids': ['f'], 'reuse': True},
                           {'id': 'two', 'statement': 's', 'source_ids': ['f'], 'reuse': True}]}
        root = self.tree('beside', 'src/a.py', routes={'routes': [route]})
        found = json.loads(answer(reuse=[('src/a.py', 'f'), ('src/a.py', 'f')]))
        found['reuse'][0].update(route_id='backdrop', rule_id='one')
        found['reuse'][1].update(route_id='backdrop', rule_id='two')
        scored = self.trial.score(TASK, root, 0, json.dumps(found), BRIEF)
        self.assertEqual((self.kinds(scored), scored['reuse_ambiguous']), ((1, 0, 0, 0), 1))

    def test_a_later_line_that_names_nothing_does_not_take_a_rule_hit_away(self):
        plain = {'routes': [self.route('backdrop', {'impl': {'symbol': 'f'}}, ['impl'])]}
        root = self.tree('then-unheld', 'src/a.py', routes=plain)
        found = json.loads(answer(reuse=[('src/a.py', 'f'), ('src/a.py', 'g')]))
        found['reuse'][0].update(route_id='backdrop', rule_id='one')  # the second line names a rule the manifest does not hold
        self.assertEqual(self.kinds(self.trial.score(TASK, root, 0, json.dumps(found), BRIEF)), (1, 0, 0, 0))

    def test_lines_that_cannot_be_told_are_added_up_over_the_rule_ids_of_an_answer(self):
        routes = [{'id': name, 'sources': [{'id': key, 'path': 'src/a.py', 'symbol': key} for key in ('g', 'f')],
                   'rules': [{'id': 'one', 'statement': 's', 'source_ids': [key], 'reuse': True} for key in ('g', 'f')]}
                  for name in ('backdrop', 'frame')]
        root = self.tree('two-ids', 'src/a.py', routes={'routes': routes})
        found = json.loads(answer(reuse=[('src/a.py', 'f'), ('src/a.py', 'f')]))
        for item, name in zip(found['reuse'], ('backdrop', 'frame')):
            item.update(route_id=name, rule_id='one')
        scored = self.trial.score(TASK, root, 0, json.dumps(found), BRIEF)
        self.assertEqual((self.kinds(scored), scored['reuse_ambiguous']), ((None, None, None, None), 2))

    def test_a_rule_that_is_not_marked_for_reuse_is_not_the_rule_of_a_reuse_line(self):
        other = {**TASK, 'symbol': 'Other.f'}
        self.assertEqual(self.twins('unmarked', ['Painter.f', 'Other.f'], 1, other, marked=[False, True]), ((1, 0, 0, 0), 0))
        self.assertEqual(self.twins('unmarked-first', ['Painter.f', 'Other.f'], 1, {**TASK, 'symbol': 'Painter.f'}, marked=[False, True]),
                         ((0, 0, 0, 1), 0))

    def test_a_line_is_judged_by_its_bound_source_whatever_it_prints(self):
        plain = [self.route('backdrop', {'impl': {'symbol': 'f'}}, ['impl'])]
        self.assertEqual(self.ruled('renamed', plain, 'renamed'), (1, 0, 0, 0))
        self.assertEqual(self.ruled('renamed-g', plain, 'renamed', {**TASK, 'symbol': 'g'}), (0, 0, 0, 1))

    def test_a_repeated_source_id_is_read_as_the_first_source_of_that_id(self):
        # S-341
        route = {'id': 'backdrop', 'sources': [{'id': 'impl', 'path': 'src/a.py', 'symbol': 'g'},
                                               {'id': 'impl', 'path': 'src/a.py', 'symbol': 'f'}],
                 'rules': [{'id': 'one', 'statement': 's', 'source_ids': ['impl'], 'reuse': True}]}
        self.assertEqual(self.ruled('same-source-id', [route], 'g'), (0, 0, 0, 1))
        self.assertEqual(self.ruled('same-source-id-g', [route], 'g', {**TASK, 'symbol': 'g'}), (1, 0, 0, 0))
        self.assertEqual(self.ruled('same-source-id-f', [route], 'f'), (0, 0, 0, 1))  # whatever the line prints

    def test_a_rule_bound_to_a_source_the_route_does_not_hold_names_nothing(self):
        route = {'id': 'backdrop', 'sources': [{'id': 'impl', 'path': 'src/a.py', 'symbol': 'f'}],
                 'rules': [{'id': 'one', 'statement': 's', 'source_ids': ['gone'], 'reuse': True}]}
        self.assertEqual(self.ruled('no-such-source', [route], 'f'), (0, 0, 0, 1))
        route['rules'][0]['source_ids'] = []
        self.assertEqual(self.ruled('no-source-ids', [route], 'f'), (0, 0, 0, 1))

    def test_a_reuse_line_the_helper_could_not_resolve_is_counted_apart(self):
        # S-335
        found = json.loads(answer(reuse=[('src/a.py', 'f'), ('src/a.py', 'g')]))
        found['reuse'][0].update(line=None, warning='Expected one source match, got 0: src/a.py::f')
        scored = self.score(json.dumps(found))
        self.assertEqual((self.kinds(scored), scored['reuse_lines'], scored['reuse_unresolved']), ((1, 0, 0, 0), 2, 1))
        self.assertEqual(self.score(answer(reuse=[('src/a.py', 'f')]))['reuse_unresolved'], 0)
        self.assertIsNone(self.score('usage: wiki.py', code=2)['reuse_unresolved'])
        self.assertIsNone(self.score('usage: wiki.py', code=2)['reuse_ambiguous'])

    def test_a_match_whose_locations_are_not_a_list_has_no_location(self):
        found = json.loads(answer(locations=[HIT]))
        found['matches'][0]['locations'] = None
        self.assertEqual(self.kinds(self.score(json.dumps(found))), (0, 0, 0, 1))

    def test_another_name_for_the_same_file_is_not_the_expected_file(self):
        root = self.tree('linked', 'src/a.py')
        try:
            os.link(root / 'src/a.py', root / 'src/b.py')
        except OSError:
            self.skipTest('this file system makes no hard links')
        found = answer(reuse=[('src/b.py', 'f')], locations=['src/b.py:1 [implementation] f'])
        self.assertEqual(self.kinds(self.trial.score(TASK, root, 0, found, BRIEF)), (0, 0, 0, 1))

    def test_bytes_are_unknown_when_no_text_of_the_answer_was_kept(self):
        scored = self.trial.score(TASK, self.tree('one', 'src/a.py'), 0, answer(reuse=[('src/a.py', 'f')]), None)
        self.assertEqual((scored['attach_bytes'], scored['rule_hit']), (None, 1))
        nothing = self.trial.score(TASK, self.tree('one', 'src/a.py'), 0, answer(candidates=2), None)
        self.assertEqual(nothing['attach_bytes'], 0)

    def test_a_symbol_of_three_parts_is_named_by_its_last_part_in_a_reuse_line(self):
        task = {**TASK, 'symbol': 'Outer.Painter.matte'}
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', 'matte')]), task=task)), (1, 0, 0, 0))
        self.assertEqual(self.kinds(self.score(answer(reuse=[('src/a.py', 'Painter')]), task=task)), (0, 0, 0, 1))

    def test_a_method_of_the_same_name_in_another_class_is_no_hit(self):
        # S-303
        routes = {'routes': [{'id': 'backdrop', 'sources': [{'id': 'impl', 'path': 'src/a.py', 'symbol': 'Alpha.run'}],
                              'rules': [{'id': 'one', 'statement': 's', 'source_ids': ['impl'], 'reuse': True}]}]}
        root = self.tree('classes', 'src/a.py', routes=routes)
        found = json.loads(answer(reuse=[('src/a.py', 'run')], locations=['src/a.py:2 [implementation] Alpha.run']))
        found['reuse'][0].update(route_id='backdrop', rule_id='one')
        scored = self.trial.score({**TASK, 'symbol': 'Beta.run'}, root, 0, json.dumps(found), BRIEF)
        self.assertEqual(self.kinds(scored), (0, 0, 1, 0))
        scored = self.trial.score({**TASK, 'symbol': 'Alpha.run'}, root, 0, json.dumps(found), BRIEF)
        self.assertEqual(self.kinds(scored), (1, 1, 0, 0))
        self.assertEqual(self.trial.covering_routes({**TASK, 'symbol': 'Beta.run'}, routes), 0)
        self.assertEqual(self.trial.covering_routes({**TASK, 'symbol': 'Alpha.run'}, routes), 1)

    def test_a_path_the_manifest_writes_with_a_leading_dot_is_the_same_file(self):
        # S-304
        routes = manifest(('./src/a.py', 'f'))
        root = self.tree('dotted', 'src/a.py', routes=routes)
        text = answer(reuse=[('./src/a.py', 'f')], locations=['./src/a.py:1 [implementation] f'])
        self.assertEqual(self.kinds(self.trial.score(TASK, root, 0, text, BRIEF)), (1, 1, 0, 0))
        self.assertEqual(self.trial.covering_routes(TASK, routes), 1)

    def test_a_file_written_in_another_case_is_not_in_the_tree(self):
        # S-313
        scored = self.score(answer(locations=[HIT]), task={**TASK, 'file': 'SRC/A.py'})
        self.assertEqual(self.kinds(scored), (None, None, None, None))
        outside = self.score(answer(locations=[HIT]), task={**TASK, 'file': '../one/src/a.py'})
        self.assertEqual(self.kinds(outside), (None, None, None, None))

    def test_a_path_with_a_space_and_brackets_is_read_whole(self):
        # S-314
        file = 'a [b] c/x.py'
        root = self.tree('brackets', file, routes=manifest((file, 'f'), ('a', 'f')))
        task = {**TASK, 'file': file}
        scored = self.trial.score(task, root, 0, answer(locations=[f'{file}:1 [implementation] f']), BRIEF)
        self.assertEqual(self.kinds(scored), (0, 1, 0, 0))
        whole = self.trial.score(task, root, 0, answer(locations=[f'{file} (whole file) [declaration]']), BRIEF)
        self.assertEqual(self.kinds(whole), (0, 0, 1, 0))

    def test_the_function_is_read_from_the_name_of_a_location_only(self):
        task = {**TASK, 'symbol': 'a'}
        self.assertEqual(self.kinds(self.score(answer(locations=['src/a.py:5 [implementation] g']), task=task)), (0, 0, 1, 0))

    def test_an_answer_without_a_reuse_list_is_a_failed_lookup(self):
        self.assertTrue(self.score('{"matches": []}')['failed'])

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

    def test_routes_are_counted_and_not_their_sources(self):
        routes = {'routes': [{'id': 'r', 'sources': [{'id': 'a', 'path': 'src/a.py', 'symbol': 'f'},
                                                     {'id': 'b', 'path': 'src/a.py', 'needle': 'f()'}]}]}
        self.assertEqual(self.trial.covering_routes(TASK, routes), 1)

    def test_a_task_without_a_symbol_is_covered_by_a_whole_file_source(self):
        task = {'id': 'h01', 'prompt': 'p', 'file': 'src/a.py'}
        self.assertEqual(self.covering(('src/a.py', None), task=task), 1)
        self.assertEqual(self.covering(('src/b.py', None), task=task), 0)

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

    def __init__(self, seconds=None, query=None, find=None, default=None, brief=None):
        self.seconds, self.query, self.find, self.brief = seconds or {}, query or {}, find or {}, brief or {}
        self.default = default or answer(reuse=[('src/a.py', 'f')])
        self.calls, self.count, self.runs = [], {}, {}

    def run(self, kind, sentence, value):
        """What this run of a sentence returns: `value` itself, or its next item when it lists one per run."""
        self.runs[kind, sentence] = number = self.runs.get((kind, sentence), 0) + 1
        return value[min(number, len(value)) - 1] if isinstance(value, list) else value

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
            code, text = self.run('find', sentence, self.find.get(sentence, self.find.get('*', (1, AMBIGUOUS))))
            return code, text, self.took((sentence, 'find'), sentence, 'find')
        if '--json' in arguments:
            code, text = self.query.get(sentence, (0, self.default))
            return code, text, self.took((sentence, 'first'), sentence, 'first')
        code = self.query.get(sentence, (0, ''))[0]
        code, text = self.run('brief', sentence, self.brief.get(sentence, (code, BRIEF if code in (0, 1) else '')))
        return code, text, self.took((sentence, 'query'), sentence, 'query')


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
        self.assertEqual([row['first_on_tree'] for row in result['rows']], [True, True])
        self.assertEqual((row['query']['outcomes'], row['find']['outcomes']), (['answered'] * 3, ['ambiguous'] * 3))
        self.assertEqual((len(row['query']['seconds']), len(row['find']['seconds']), len(result['interpreter'])), (3, 3, 3))
        self.assertEqual((row['rule_hit'], row['attach_bytes'], row['query']['bytes'], row['json_bytes']),
                         (1, len(BRIEF.encode()), len(BRIEF.encode()), len(helper.default.encode())))
        self.assertEqual((row['find']['code'], row['find']['reason'], row['find']['bytes'], row['find']['named']),
                         (1, 'ambiguous', len(AMBIGUOUS), False))
        self.assertIn('each form 3 times', self.trial.report(self.trial.summary(result)))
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
            'arm', 'id', 'measured', 'routes', 'covering_routes', 'first_seconds', 'first_on_tree', 'json_bytes', 'query', 'find',
            'failed', 'covering_returned', 'reuse_unresolved', 'reuse_ambiguous',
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

    def test_a_case_whose_file_is_not_in_its_tree_has_no_coverage_count(self):
        self.tree('own/h01', 'src/b.py')
        self.assertIsNone(self.measure([TASK], FakeHelper())['rows'][0]['covering_routes'])

    def test_two_trees_are_measured_and_reported_apart(self):
        # S-316
        self.tree('own/h01', 'src/a.py')
        other = self.tree('second', 'src/a.py', routes={'routes': [{'id': f'r{number}'} for number in range(5)]})
        helper = FakeHelper(query={TASK['prompt']: (0, answer(locations=['src/b.py:1 [implementation] f']))})
        result = self.measure([TASK], helper, trees={'own': str(self.base / 'own' / '{id}'), 'second': str(other)})
        self.assertEqual([(row['arm'], row['routes']) for row in result['rows']], [('own', 2), ('second', 5)])
        found = self.trial.summary(result)
        self.assertEqual({name: (arm['cases'], arm['routes']) for name, arm in found['arms'].items()},
                         {'own': (1, [2, 2]), 'second': (1, [5, 5])})
        report = self.trial.report(found)
        self.assertEqual((report.count('## own'), report.count('## second'), report.count('1 sentences measured')), (1, 1, 2))
        self.assertLess(report.index('## own'), report.index('## second'))

    def test_trees_of_different_sizes_are_given_as_a_range(self):
        tasks = self.tasks(2)
        self.tree('own/h02', 'src/a.py', routes={'routes': [{'id': f'r{number}'} for number in range(9)]})
        arm, report = self.arm(tasks, FakeHelper())
        self.assertEqual(arm['routes'], [2, 9])
        self.assertIn('2 sentences measured, 2 to 9 routes', report)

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
        self.assertIn('- `query`: slowest median 1.2* s; 1 of 7 sentences above 1 second', report)

    def test_the_line_is_held_against_the_median_and_not_the_slowest_run(self):
        seconds = {('sentence 1', 'query'): [0.4, 0.4, 0.4, 0.4, 0.4, 3.0], ('sentence 2', 'query'): [0.4, 0.4, 1.5, 1.5, 1.5, 0.4],
                   'query': 0.4, ('sentence 3', 'find'): 1.3, ('sentence 4', 'find'): 1.4, 'find': 0.4}
        arm, report = self.arm(self.tasks(7), FakeHelper(seconds=seconds))
        self.assertEqual((arm['query']['over_line'], arm['find']['over_line']), (1, 2))
        self.assertEqual((arm['query']['maxima']['h01'], arm['query']['medians']['h01']), (3.0, 0.4))
        self.assertIn('- `query`: slowest median 1.5* s; 1 of 7 sentences above 1 second', report)
        self.assertIn('- `find`: slowest median 1.4* s; 2 of 7 sentences above 1 second', report)
        # the star of each sentence above the line, in the column of its form
        self.assertEqual((arm['query']['above'], arm['find']['above']), (['h02'], ['h03', 'h04']))
        self.assertIn('| h02 | 1.5* | 1.5 | 0.4 | 0.4 |\n', report)
        self.assertIn('| h03 | 0.4 | 0.4 | 1.3* | 1.3 |\n', report)
        self.assertIn('| h04 | 0.4 | 0.4 | 1.4* | 1.4 |\n', report)
        self.assertIn('| h01 | 0.4 | 3.0 | 0.4 | 0.4 |\n', report)

    def test_a_median_just_above_the_line_is_above_it(self):
        # S-308
        arm, report = self.arm(self.tasks(1), FakeHelper(seconds={'query': 1.00004, 'find': 0.4}))
        self.assertEqual(arm['query']['over_line'], 1)
        self.assertIn('1 of 1 sentences above 1 second', report)

    def test_a_median_that_rounds_to_the_line_is_marked_when_it_is_above(self):
        # S-332
        seconds = {('sentence 1', 'query'): 1.0004, ('sentence 2', 'query'): 0.9996, 'find': 0.4}
        arm, report = self.arm(self.tasks(2), FakeHelper(seconds=seconds))
        self.assertEqual((arm['query']['medians'], arm['query']['above'], arm['find']['above']), ({'h01': 1.0, 'h02': 1.0}, ['h01'], []))
        self.assertIn('| h01 | 1.0* | 1.0 | 0.4 | 0.4 |\n', report)
        self.assertIn('| h02 | 1.0 | 1.0 | 0.4 | 0.4 |\n', report)
        self.assertIn('A number of seconds followed by * is above 1 second.', report)
        # S-337
        self.assertIn('- `query`: slowest median 1.0* s; 1 of 2 sentences above 1 second; ', report)
        self.assertIn('- `find`: slowest median 0.4 s; 0 of 2 sentences above 1 second\n', report)

    def test_a_median_of_exactly_the_line_is_not_above_it(self):
        # S-292
        arm, report = self.arm(self.tasks(7), FakeHelper(seconds={'sentence 3': 1.0, 'query': 0.4, 'find': 0.4}))
        self.assertEqual((arm['query']['over_line'], arm['query']['slowest']), (0, 1.0))
        self.assertIn('0 of 7 sentences above 1 second', report)

    def test_the_first_lookup_on_a_tree_is_reported_apart(self):
        # S-295
        seconds = {('sentence 1', 'first'): 0.7, ('sentence 2', 'first'): 2.0, ('sentence 3', 'first'): 0.9, 'query': 0.3,
                   'find': [1.5, 0.3]}
        arm, report = self.arm(self.tasks(3), FakeHelper(seconds=seconds))
        self.assertEqual((arm['query']['medians']['h01'], arm['query']['first_slowest'], arm['query']['first_trees']), (0.3, 2.0, 3))
        self.assertIn('- `query`: slowest median 0.3 s; 0 of 3 sentences above 1 second; slowest first lookup on a tree 2.0 s, of 3 trees\n',
                      report)
        self.assertIn('- `find`: slowest median 0.3 s; 0 of 3 sentences above 1 second\n', report)

    def test_only_the_first_sentence_asked_on_a_shared_tree_is_its_first_lookup(self):
        # S-306
        root = self.tree('large', 'src/a.py')
        tasks = [{**TASK, 'id': f'h0{number}', 'prompt': f'sentence {number}'} for number in (1, 2)]
        helper = FakeHelper(seconds={('sentence 1', 'first'): 0.5, ('sentence 2', 'first'): 2.0})
        result = self.measure(tasks, helper, trees={'large': str(root), 'again': str(root)})
        self.assertEqual([row['first_on_tree'] for row in result['rows']], [True, False, False, False])
        found = self.trial.summary(result)
        self.assertEqual((found['arms']['large']['query']['first_slowest'], found['arms']['large']['query']['first_trees']), (0.5, 1))
        self.assertEqual((found['arms']['again']['query']['first_slowest'], found['arms']['again']['query']['first_trees']), (None, 0))
        self.assertEqual([(found['arms'][arm]['query']['once_slowest'], found['arms'][arm]['query']['once_count']) for arm in ('large', 'again')],
                         [(2.0, 2), (2.0, 2)])
        report = self.trial.report(found)
        self.assertIn('; slowest first lookup on a tree 0.5 s, of 1 trees\n', report)
        self.assertEqual(report.count('first lookup'), 1)

    def test_a_failed_first_lookup_is_not_a_first_lookup_time(self):
        tasks = self.tasks(2)
        helper = FakeHelper(seconds={('sentence 1', 'first'): 5.0, ('sentence 2', 'first'): 0.6},
                            query={'sentence 1': (2, 'usage: wiki.py')})
        arm, report = self.arm(tasks, helper)
        self.assertEqual((arm['query']['first_slowest'], arm['query']['first_trees']), (0.6, 1))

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
        tasks = self.tasks(2)
        helper = FakeHelper(seconds={('sentence 1', 'find'): 0.6, ('sentence 2', 'find'): 0.2}, find={'sentence 1': (1, STALE)})
        arm, report = self.arm(tasks, helper)
        self.assertEqual((arm['find']['slowest'], arm['find']['counted'], arm['find']['refused'], arm['find']['medians']['h01']),
                         (0.2, 1, {'stale_index': 1}, None))
        self.assertIn('- `find`: slowest median 0.2 s; 0 of 1 sentences above 1 second\n', report)
        self.assertIn('- `find` of 2: named 1 route for 0, gave no single route for 1, refused 1 (stale_index 1), failed 0\n', report)
        self.assertIn('| h01 | 0.3 | 0.3 | refused | refused |', report)

    def test_refusals_of_two_kinds_are_added_up(self):
        tasks = self.tasks(4)
        find = {'sentence 1': (1, STALE), 'sentence 2': (1, STALE),
                'sentence 3': (1, 'NOT DETERMINABLE (invalid_wiki): audit is not ready\n'), 'sentence 4': (0, OWNER)}
        arm, report = self.arm(tasks, FakeHelper(find=find))
        self.assertEqual((arm['find']['refused'], arm['find']['named'], arm['find']['counted']), ({'stale_index': 2, 'invalid_wiki': 1}, 1, 1))
        self.assertIn('- `find` of 4: named 1 route for 1, gave no single route for 0, refused 3 (invalid_wiki 1, stale_index 2), '
                      'failed 0\n', report)

    def test_a_find_that_found_no_route_looked_and_is_timed(self):
        tasks = self.tasks(3)
        helper = FakeHelper(seconds={('sentence 1', 'find'): 0.8, 'find': 0.2},
                            find={'sentence 1': (1, NO_ROUTE), 'sentence 2': (0, OWNER)})
        arm, report = self.arm(tasks, helper)
        self.assertEqual((arm['find']['slowest'], arm['find']['counted'], arm['find']['refused'], arm['find']['undetermined'],
                          arm['find']['named']), (0.8, 3, {}, 2, 1))
        self.assertIn('- `find` of 3: named 1 route for 1, gave no single route for 2, refused 0, failed 0\n', report)

    def test_a_find_that_failed_is_left_out_of_its_timing(self):
        # S-305
        tasks = self.tasks(2)
        broken = (1, '{"valid": false, "error": "Manifest needs project and routes"}\n')
        helper = FakeHelper(seconds={('sentence 1', 'find'): 0.6, ('sentence 2', 'find'): 0.2}, find={'sentence 1': broken})
        arm, report = self.arm(tasks, helper)
        self.assertEqual((arm['find']['slowest'], arm['find']['counted'], arm['find']['failed'], arm['find']['medians']['h01']),
                         (0.2, 1, 1, None))
        self.assertIn('- `find`: slowest median 0.2 s; 0 of 1 sentences above 1 second\n', report)
        self.assertIn('- `find` of 2: named 1 route for 0, gave no single route for 1, refused 0, failed 1\n', report)
        self.assertIn('| h01 | 0.3 | 0.3 | failed | failed |', report)

    def test_a_find_that_ends_well_without_naming_a_route_failed(self):
        tasks = self.tasks(2)
        arm, report = self.arm(tasks, FakeHelper(find={'sentence 1': (0, ''), 'sentence 2': (0, OWNER)}))
        self.assertEqual((arm['find']['failed'], arm['find']['named'], arm['find']['counted']), (1, 1, 1))

    def test_one_failed_run_among_the_timed_ones_leaves_the_sentence_out_of_the_timing(self):
        # S-319
        tasks = self.tasks(4)
        brief = {'sentence 1': (2, ''), 'sentence 2': [(0, BRIEF)] * 3 + [(2, '')] + [(0, BRIEF)] * 2, 'sentence 3': (1, REFUSED)}
        helper = FakeHelper(seconds={('sentence 1', 'query'): 1.5, ('sentence 2', 'query'): 1.6, ('sentence 3', 'query'): 1.7},
                            brief=brief)
        result = self.measure(tasks, helper)
        self.assertEqual([row['query']['outcomes'] for row in result['rows']][:2],
                         [['failed'] * 6, ['answered'] * 3 + ['failed'] + ['answered'] * 2])
        arm = self.trial.summary(result)['arms']['own']
        self.assertEqual((arm['query']['slowest'], arm['query']['counted'], arm['query']['over_line'], arm['failed'], arm['rule_hits']),
                         (0.3, 1, 0, 0, [4, 4]))
        self.assertEqual(arm['query']['left_out'], {'h01': 'failed', 'h02': 'failed', 'h03': 'failed', 'h04': None})
        report = self.trial.report(self.trial.summary(result))
        self.assertIn('- `query`: slowest median 0.3 s; 0 of 1 sentences above 1 second; slowest first lookup on a tree 0.3 s, of 4 trees; '
                      '3 sentences not timed because the single lookup or a run failed\n', report)
        self.assertIn('| h02 | failed | failed | 0.3 | 0.3 |', report)
        # S-326: no timed run of sentences 1 and 3 printed the answer, so its size is not known
        size = len(BRIEF.encode())
        self.assertEqual([row['attach_bytes'] for row in result['rows']], [None, size, None, size])
        self.assertEqual((arm['attached'], arm['unsized'], arm['attach_bytes']), (4, 2, {'median': size, 'max': size}))
        self.assertIn(f'- something to attach for 4 of 4 answered: median {size} bytes, largest {size}; size unknown for 2\n', report)
        # a sentence left out of the timing keeps its single lookup
        self.assertEqual((arm['query']['once_count'], arm['query']['once_slowest'], arm['find']['once_count']), (4, 0.3, 4))

    def test_bytes_come_from_a_run_that_answered(self):
        # S-325
        self.assertEqual((len(BRIEF.encode()), len(REFUSED.encode())), (81, 69))
        result = self.measure(self.tasks(1), FakeHelper(brief={'sentence 1': [(0, BRIEF)] * 5 + [(1, REFUSED)]}))
        row = result['rows'][0]
        self.assertEqual((row['attach_bytes'], row['query']['outcomes'][-1], row['query']['bytes']), (81, 'failed', 69))
        early = self.measure(self.tasks(1), FakeHelper(brief={'sentence 1': [(1, REFUSED)] + [(0, 'x' * 40 + '\n')] * 5}))
        self.assertEqual(early['rows'][0]['attach_bytes'], 41)
        later = self.measure(self.tasks(1), FakeHelper(brief={'sentence 1': [(0, 'x' * 40 + '\n')] * 5 + [(0, 'y' * 50 + '\n')]}))
        self.assertEqual(later['rows'][0]['attach_bytes'], 51)
        shorter = self.measure(self.tasks(1), FakeHelper(brief={'sentence 1': [(0, 'y' * 50 + '\n')] * 5 + [(0, 'x' * 40 + '\n')]}))
        self.assertEqual(shorter['rows'][0]['attach_bytes'], 41)
        only_first = self.measure(self.tasks(1), FakeHelper(brief={'sentence 1': [(0, 'x' * 40 + '\n')] + [(0, '')] * 5}))
        self.assertEqual(only_first['rows'][0]['attach_bytes'], 41)

    def test_bytes_are_those_of_the_sentence_on_its_own_tree(self):
        tasks = self.tasks(2)
        for task in tasks:
            self.tree(f'again/{task["id"]}', 'src/a.py')

        class Sized(FakeHelper):
            def __call__(self, arguments, cwd):
                code, text, seconds = super().__call__(arguments, cwd)
                root = arguments[arguments.index('--root') + 1] if '--root' in arguments else ''
                if arguments[1:2] == ['query'] and '--json' not in arguments:
                    text = 'x' * ((10 if Path(root).parent.name == 'own' else 20) + int(Path(root).name[-1])) + '\n'
                return code, text, seconds

        trees = {'own': str(self.base / 'own' / '{id}'), 'again': str(self.base / 'again' / '{id}')}
        result = self.measure(tasks, Sized(), trees=trees)
        self.assertEqual([(row['arm'], row['id'], row['attach_bytes']) for row in result['rows']],
                         [('own', 'h01', 12), ('own', 'h02', 13), ('again', 'h01', 22), ('again', 'h02', 23)])

    def test_a_sentence_whose_timed_runs_printed_nothing_has_no_known_size(self):
        # S-326
        arm, report = self.arm(self.tasks(1), FakeHelper(brief={'sentence 1': (0, '')}))
        self.assertEqual((arm['attached'], arm['unsized'], arm['attach_bytes'], arm['rule_hits'], arm['query']['left_out']),
                         (1, 1, None, [1, 1], {'h01': 'failed'}))
        self.assertIn('- something to attach for 1 of 1 answered; size unknown for 1\n', report)

    def test_a_sentence_of_unknown_size_is_counted_as_having_something_to_attach(self):
        tasks = self.tasks(2)
        self.tree('own/h02', 'src/b.py')
        (self.base / 'own/h02/src/a.py').unlink()
        helper = FakeHelper(query={'sentence 1': (0, answer(locations=['src/b.py:1 [implementation] f'])),
                                   'sentence 2': (0, answer(locations=['src/b.py:1 [implementation] f']))},
                            brief={'sentence 1': (0, ''), 'sentence 2': (0, '')})
        arm, report = self.arm(tasks, helper)
        self.assertEqual((arm['elsewhere'], arm['attached'], arm['unsized'], arm['unjudged']), ([1, 1], 2, 2, 1))
        self.assertIn('attached elsewhere 1 of 1 known; attached but not judged 1; failed lookups 0\n', report)
        self.assertIn('- something to attach for 2 of 2 answered; size unknown for 2\n', report)

    def test_a_run_is_classified_by_what_it_printed_whatever_its_exit_code(self):
        for code in (1, 3):
            helper = FakeHelper(query={'sentence 1': (code, answer(locations=[HIT], warning='w'))}, brief={'sentence 1': (code, BRIEF)},
                                find={'sentence 1': (code, OWNER)})
            result = self.measure(self.tasks(1), helper)
            self.assertEqual((result['rows'][0]['query']['outcomes'], result['rows'][0]['find']['outcomes']),
                             (['answered'] * 6, ['named'] * 6), code)
            arm = self.trial.summary(result)['arms']['own']
            self.assertEqual((arm['query']['left_out'], arm['query']['counted'], arm['find']['named'], arm['find']['counted']),
                             ({'h01': None}, 1, 1, 1), code)
            self.assertEqual(result['rows'][0]['attach_bytes'], 81, code)

    def test_six_runs_that_end_with_another_exit_code_and_print_the_answer_are_timed(self):
        # S-334
        self.assertEqual(len(BRIEF.encode()), 81)
        arm, report = self.arm(self.tasks(1), FakeHelper(brief={'sentence 1': (3, BRIEF)}))
        self.assertEqual((arm['query']['counted'], arm['query']['left_out'], arm['query']['slowest']), (1, {'h01': None}, 0.3))
        self.assertIn('- `query`: slowest median 0.3 s; 0 of 1 sentences above 1 second; slowest first lookup on a tree 0.3 s, of 1 trees\n',
                      report)

    def test_a_failed_single_lookup_leaves_the_sentence_out_even_when_its_timed_runs_answered(self):
        helper = FakeHelper(query={'sentence 1': (2, 'usage: wiki.py')}, brief={'sentence 1': (0, BRIEF)})
        result = self.measure(self.tasks(1), helper)
        self.assertEqual(result['rows'][0]['query']['outcomes'], ['answered'] * 6)
        arm = self.trial.summary(result)['arms']['own']
        self.assertEqual((arm['query']['left_out'], arm['query']['counted'], arm['failed']), ({'h01': 'failed'}, 0, 1))

    def test_the_run_that_is_not_timed_is_classified_too(self):
        helper = FakeHelper(brief={'sentence 1': [(2, '')] + [(0, BRIEF)] * 5},
                            find={'sentence 1': [(0, '')] + [(0, OWNER)] * 5, 'sentence 2': [(1, STALE)] + [(0, OWNER)] * 5})
        arm, _ = self.arm(self.tasks(2), helper)
        self.assertEqual((arm['query']['left_out'], arm['find']['left_out']),
                         ({'h01': 'failed', 'h02': None}, {'h01': 'failed', 'h02': 'refused'}))

    def test_the_last_run_says_whether_a_find_that_looked_named_a_route(self):
        find = {'sentence 1': [(0, OWNER)] * 5 + [(1, AMBIGUOUS)], 'sentence 2': [(0, OWNER)] * 5 + [(1, NO_ROUTE)],
                'sentence 3': [(1, AMBIGUOUS)] * 5 + [(0, OWNER)]}
        arm, _ = self.arm(self.tasks(3), FakeHelper(find=find))
        self.assertEqual((arm['find']['named'], arm['find']['undetermined'], arm['find']['counted']), (1, 2, 3))
        self.assertEqual(arm['find']['left_out'], {'h01': None, 'h02': None, 'h03': None})
        middle = {'sentence 1': [(1, AMBIGUOUS)] * 2 + [(0, OWNER)] + [(1, AMBIGUOUS)] * 3}
        arm, _ = self.arm(self.tasks(1), FakeHelper(find=middle))
        self.assertEqual((arm['find']['named'], arm['find']['undetermined']), (0, 1))

    def test_one_refused_run_makes_a_refused_find(self):
        # S-320
        tasks = self.tasks(5)
        find = {'sentence 1': [(0, OWNER)] * 2 + [(1, STALE)] + [(0, OWNER)] * 3, 'sentence 2': (0, OWNER),
                'sentence 3': [(0, OWNER)] * 2 + [(0, '')] + [(0, OWNER)] * 3, 'sentence 4': [(0, OWNER)] * 5 + [(1, STALE)],
                'sentence 5': [(0, OWNER)] + [(1, STALE)] * 2 + [(0, OWNER)] * 3}
        seconds = {('sentence 1', 'find'): 1.5, ('sentence 3', 'find'): 1.6, ('sentence 4', 'find'): 1.7, ('sentence 5', 'find'): 1.8,
                   'find': 0.2}
        result = self.measure(tasks, FakeHelper(seconds=seconds, find=find))
        self.assertEqual(result['rows'][0]['find']['outcomes'], ['named'] * 2 + ['stale_index'] + ['named'] * 3)
        arm = self.trial.summary(result)['arms']['own']
        self.assertEqual((arm['find']['refused'], arm['find']['failed'], arm['find']['named'], arm['find']['counted'], arm['find']['slowest'],
                          arm['find']['over_line']), ({'stale_index': 3}, 1, 1, 1, 0.2, 0))
        self.assertEqual(arm['find']['left_out'], {'h01': 'refused', 'h02': None, 'h03': 'failed', 'h04': 'refused', 'h05': 'refused'})
        # the first run of each looked, so each has its single lookup, whatever a later run did
        self.assertEqual((arm['find']['once_count'], arm['find']['once_slowest'], arm['find']['once_over']), (5, 1.8, 4))
        self.assertEqual((arm['query']['once_count'], arm['query']['once_over']), (5, 0))

    def test_the_single_lookup_of_each_sentence_is_reported(self):
        # S-322
        helper = FakeHelper(seconds={('sentence 1', 'first'): 0.40, ('sentence 2', 'first'): 0.25, 'query': 0.20})
        found = self.trial.summary(self.measure(self.tasks(2), helper))
        took = found['arms']['own']['query']
        self.assertEqual((took['once_slowest'], took['once_count'], took['once_over'], took['slowest']), (0.4, 2, 0, 0.2))
        self.assertIn('- single lookups: `query --brief --json` slowest 0.4 s, 0 of 2 above 1 second; '
                      '`find` slowest 0.3 s, 0 of 2 above 1 second\n', self.trial.report(found))

    def test_a_single_lookup_just_above_the_line_is_counted_above_it(self):
        # S-323
        helper = FakeHelper(seconds={('sentence 1', 'first'): 1.00004, ('sentence 2', 'first'): 0.25, 'query': 0.20})
        found = self.trial.summary(self.measure(self.tasks(2), helper))
        took = found['arms']['own']['query']
        self.assertEqual((took['once_slowest'], took['once_count'], took['once_over'], took['over_line']), (1.0, 2, 1, 0))
        self.assertIn('- single lookups: `query --brief --json` slowest 1.0* s, 1 of 2 above 1 second; `find` slowest 0.3 s, ',
                      self.trial.report(found))

    def test_every_single_lookup_above_the_line_is_counted(self):
        seconds = {('sentence 1', 'first'): 1.2, ('sentence 2', 'first'): 1.3, ('sentence 3', 'first'): 0.25, 'query': 0.20,
                   ('sentence 1', 'find'): [1.4, 0.2], ('sentence 2', 'find'): [1.5, 0.2], ('sentence 3', 'find'): [1.00004, 0.2]}
        find = {'sentence 1': (0, OWNER), 'sentence 2': (0, OWNER)}
        found = self.trial.summary(self.measure(self.tasks(3), FakeHelper(seconds=seconds, find=find)))
        arm = found['arms']['own']
        self.assertEqual((arm['query']['once_slowest'], arm['query']['once_count'], arm['query']['once_over']), (1.3, 3, 2))
        self.assertEqual((arm['find']['once_slowest'], arm['find']['once_count'], arm['find']['once_over']), (1.5, 3, 3))
        self.assertIn('- single lookups: `query --brief --json` slowest 1.3* s, 2 of 3 above 1 second; '
                      '`find` slowest 1.5* s, 3 of 3 above 1 second\n', self.trial.report(found))

    def test_single_lookups_are_reported_for_the_form_that_has_them(self):
        found = self.trial.summary(self.measure(self.tasks(2), FakeHelper(find={'sentence 1': (1, STALE), 'sentence 2': (1, STALE)})))
        self.assertEqual((found['arms']['own']['find']['once_count'], found['arms']['own']['query']['once_count']), (0, 2))
        self.assertIn('- single lookups: `query --brief --json` slowest 0.3 s, 0 of 2 above 1 second\n', self.trial.report(found))
        helper = FakeHelper(query={'sentence 1': (2, ''), 'sentence 2': (2, '')}, brief={'sentence 1': (0, BRIEF), 'sentence 2': (0, BRIEF)})
        found = self.trial.summary(self.measure(self.tasks(2), helper))
        self.assertIn('- single lookups: `find` slowest 0.3 s, 0 of 2 above 1 second\n', self.trial.report(found))

    def test_a_single_lookup_of_exactly_the_line_is_not_above_it(self):
        helper = FakeHelper(seconds={('sentence 1', 'first'): 1.0, ('sentence 1', 'find'): [1.0, 0.2]})
        arm = self.trial.summary(self.measure(self.tasks(1), helper))['arms']['own']
        self.assertEqual((arm['query']['once_over'], arm['find']['once_over'], arm['query']['once_slowest']), (0, 0, 1.0))

    def test_the_first_run_of_find_is_its_single_lookup(self):
        # S-324
        seconds = {('sentence 1', 'find'): [1.20, 0.20], ('sentence 2', 'find'): [0.30, 0.20]}
        found = self.trial.summary(self.measure(self.tasks(2), FakeHelper(seconds=seconds)))
        took = found['arms']['own']['find']
        self.assertEqual((took['once_slowest'], took['once_count'], took['once_over'], took['over_line'], took['slowest']),
                         (1.2, 2, 1, 0, 0.2))
        self.assertIn('; `find` slowest 1.2* s, 1 of 2 above 1 second\n', self.trial.report(found))

    def test_a_first_find_run_that_did_not_look_is_no_single_lookup(self):
        seconds = {('sentence 1', 'find'): [5.0, 0.2], ('sentence 2', 'find'): [4.0, 0.2], ('sentence 3', 'find'): [0.3, 0.2]}
        find = {'sentence 1': [(1, STALE)] + [(0, OWNER)] * 5, 'sentence 2': [(0, '')] + [(0, OWNER)] * 5}
        took = self.trial.summary(self.measure(self.tasks(3), FakeHelper(seconds=seconds, find=find)))['arms']['own']['find']
        self.assertEqual((took['once_slowest'], took['once_count'], took['once_over']), (0.3, 1, 0))

    def test_a_failed_single_lookup_is_not_among_the_single_lookups(self):
        helper = FakeHelper(seconds={('sentence 1', 'first'): 0.9, ('sentence 2', 'first'): 0.25}, query={'sentence 1': (2, '')})
        took = self.trial.summary(self.measure(self.tasks(2), helper))['arms']['own']['query']
        self.assertEqual((took['once_slowest'], took['once_count']), (0.25, 1))

    def test_a_form_with_no_timed_sentence_says_so(self):
        # S-309
        helper = FakeHelper(query={'sentence 1': (2, 'usage: wiki.py')}, find={'sentence 1': (1, STALE)})
        arm, report = self.arm(self.tasks(1), helper)
        self.assertEqual((arm['query']['counted'], arm['find']['counted']), (0, 0))
        self.assertIn('- `query`: 0 sentences timed; 1 sentences not timed because the single lookup or a run failed\n', report)
        self.assertIn('- `find`: 0 sentences timed\n', report)
        self.assertEqual(report.count('None'), 0)

    def test_a_find_that_cannot_decide_is_still_timed(self):
        arm, report = self.arm(self.tasks(1), FakeHelper())
        self.assertEqual((arm['find']['counted'], arm['find']['refused'], arm['find']['undetermined']), (1, {}, 1))
        self.assertIn('- `find` of 1: named 1 route for 0, gave no single route for 1, refused 0, failed 0\n', report)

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
        tasks = [*self.tasks(4), {**TASK, 'id': 'h05', 'prompt': 'sentence 5'}]
        for case in ('h01', 'h02'):
            self.tree(f'own/{case}', 'src/a.py', routes=manifest(('src/a.py', 'g')))
        self.tree('own/h05', 'src/b.py')
        miss = (0, answer(locations=['src/b.py:1 [implementation] f']))
        helper = FakeHelper(query={'sentence 1': miss, 'sentence 2': miss, 'sentence 3': miss, 'sentence 4': (0, answer(locations=[HIT])),
                                   'sentence 5': miss})
        arm, report = self.arm(tasks, helper)
        self.assertEqual(arm['misses'], {'uncovered': 2, 'covered': 1, 'returned': 0})
        self.assertIn('- of 3 known misses: 2 with no route for the function in the manifest, 1 with such a route that was not returned, '
                      '0 with such a route returned without that place\n', report)

    def test_a_covering_route_that_came_back_without_the_place_is_counted_apart(self):
        # S-331
        routes = {'routes': [{'id': 'backdrop', 'sources': [{'id': 'impl', 'path': 'src/a.py', 'symbol': 'f'}]},
                             {'id': 'other', 'sources': [{'id': 'impl', 'path': 'src/a.py', 'symbol': 'f'}]}]}
        tasks = self.tasks(2)
        for task in tasks:
            self.tree(f'own/{task["id"]}', 'src/a.py', routes=routes)
        back = (1, answer(warning='Expected one source match, got 0'))
        away = json.loads(answer(locations=['src/b.py:1 [implementation] f']))
        away['matches'][0]['id'] = 'elsewhere'
        helper = FakeHelper(query={'sentence 1': back, 'sentence 2': (0, json.dumps(away))})
        result = self.measure(tasks, helper)
        self.assertEqual([(row['covering_routes'], row['covering_returned']) for row in result['rows']], [(2, 1), (2, 0)])
        found = self.trial.summary(result)
        self.assertEqual(found['arms']['own']['misses'], {'uncovered': 0, 'covered': 1, 'returned': 1})
        self.assertIn('- of 2 known misses: 0 with no route for the function in the manifest, 1 with such a route that was not returned, '
                      '1 with such a route returned without that place\n', self.trial.report(found))
        both = json.loads(answer(warning='Expected one source match, got 0'))
        both['matches'] += [{**both['matches'][0], 'id': 'other'}, {**both['matches'][0], 'id': 'elsewhere'}]
        result = self.measure(tasks[:1], FakeHelper(query={'sentence 1': (1, json.dumps(both))}))
        self.assertEqual((result['rows'][0]['covering_routes'], result['rows'][0]['covering_returned']), (2, 2))

    def test_misses_are_split_for_a_manifest_path_in_another_case(self):
        routes = {'routes': [{'id': 'backdrop', 'sources': [{'id': 'impl', 'path': 'SRC/a.py', 'symbol': 'f'}]}]}
        tasks = self.tasks(2)
        for task in tasks:
            self.tree(f'own/{task["id"]}', 'src/a.py', routes=routes)
        away = json.loads(answer(locations=['src/b.py:1 [implementation] f']))
        away['matches'][0]['id'] = 'elsewhere'
        helper = FakeHelper(query={'sentence 1': (0, json.dumps(away)), 'sentence 2': (1, answer(warning='Expected one source match, got 0'))})
        with patch.object(self.trial.os.path, 'samefile', lambda first, second: True):
            result = self.measure(tasks, helper)
        self.assertEqual([(row['covering_routes'], row['covering_returned']) for row in result['rows']], [(1, 0), (1, 1)])
        self.assertEqual(self.trial.summary(result)['arms']['own']['misses'], {'uncovered': 0, 'covered': 1, 'returned': 1})

    def test_a_miss_without_a_function_is_covered_by_a_whole_file_source(self):
        # S-307
        task = {'id': 'h01', 'prompt': 'sentence 1', 'file': 'src/a.py'}
        self.tree('own/h01', 'src/a.py', 'src/b.py', routes=manifest(('src/a.py', None)))
        helper = FakeHelper(query={'sentence 1': (0, answer(locations=['src/b.py:1 [implementation] f']))})
        arm, _ = self.arm([task], helper)
        self.assertEqual(arm['misses'], {'uncovered': 0, 'covered': 1, 'returned': 0})

    def test_the_report_gives_hits_and_bytes_with_their_denominators(self):
        tasks = self.tasks(5)
        gone = {**TASK, 'id': 'h06', 'prompt': 'sentence 6'}
        empty = {**TASK, 'id': 'h07', 'prompt': 'sentence 7'}
        self.tree('own/h06', 'src/b.py')
        self.tree('own/h07', 'src/b.py')
        helper = FakeHelper(query={'sentence 2': (0, answer(locations=[HIT])),
                                   'sentence 7': (0, answer(candidates=2)),
                                   'sentence 3': (0, answer(locations=['src/a.py:5 [implementation] g'])),
                                   'sentence 4': (0, answer(reuse=[('src/b.py', 'f'), ('src/b.py', 'g'), ('src/a.py', 'g')])),
                                   'sentence 5': (0, answer(candidates=3)),
                                   'sentence 6': (0, answer(locations=['src/b.py:1 [implementation] f']))})
        arm, report = self.arm([*tasks, gone, empty], helper)
        size = len(BRIEF.encode())
        self.assertEqual((arm['rule_hits'], arm['route_hits'], arm['same_file'], arm['elsewhere']), ([1, 5], [1, 5], [1, 5], [1, 5]))
        # S-302
        self.assertEqual((arm['unjudged'], arm['attached'], arm['answered'], arm['attach_bytes']), (1, 5, 7, {'median': size, 'max': size}))
        self.assertEqual(arm['reuse_lines'], {'sentences': 2, 'lines': 4, 'unresolved': 0, 'ambiguous': 0})
        self.assertEqual(arm['misses'], {'uncovered': 0, 'covered': 3, 'returned': 0})
        self.assertIn('- rule hits 1 of 5 known; route hits 1 of 5 known; same file only 1 of 5 known; attached elsewhere 1 of 5 known; '
                      'attached but not judged 1; failed lookups 0', report)
        self.assertIn(f'- something to attach for 5 of 7 answered: median {size} bytes, largest {size}', report)
        self.assertIn('- REUSE lines: 4 in 2 sentences; 0 marked unresolved by the helper; 0 whose rule cannot be told among several of one id\n', report)
        self.assertIn('of 3 known misses: 0 with no route for the function in the manifest, 3 with such a route', report)

    def test_a_sentence_whose_reuse_line_names_the_function_is_no_miss(self):
        # S-344, and the same for S-294: a route that came back without the place, or did not come back
        routes = {'routes': [{'id': 'backdrop', 'sources': [{'id': 'impl', 'path': 'src/a.py', 'symbol': 'f'}],
                              'rules': [{'id': 'one', 'statement': 's', 'source_ids': ['impl'], 'reuse': True}]}]}
        tasks = self.tasks(2)
        for task in tasks:
            self.tree(f'own/{task["id"]}', 'src/a.py', routes=routes)
        back = json.loads(answer(reuse=[('src/a.py', 'f')], warning='Expected one source match, got 0'))
        away = json.loads(answer(reuse=[('src/a.py', 'f')], locations=['src/b.py:1 [implementation] f']))
        away['matches'][0]['id'] = 'elsewhere'
        for found in (back, away):
            found['reuse'][0].update(route_id='backdrop', rule_id='one')
        helper = FakeHelper(query={'sentence 1': (1, json.dumps(back)), 'sentence 2': (0, json.dumps(away))})
        result = self.measure(tasks, helper)
        self.assertEqual([(row['rule_hit'], row['route_hit'], row['covering_returned']) for row in result['rows']], [(1, 0, 1), (1, 0, 0)])
        arm = self.trial.summary(result)['arms']['own']
        self.assertEqual((arm['rule_hits'], arm['misses']), ([2, 2], {'uncovered': 0, 'covered': 0, 'returned': 0}))

    def test_lines_of_a_rule_id_that_stands_for_several_rules_are_added_up_and_the_sentence_is_not_judged(self):
        # S-340, in the summary
        route = {'id': 'backdrop', 'sources': [{'id': key, 'path': 'src/a.py', 'symbol': key} for key in ('g', 'h', 'f')],
                 'rules': [{'id': 'one', 'statement': 's', 'source_ids': [key], 'reuse': True} for key in ('g', 'h', 'f')]}
        tasks = self.tasks(3)
        for task in tasks:
            self.tree(f'own/{task["id"]}', 'src/a.py', routes={'routes': [route]})

        def lines(count):
            found = json.loads(answer(reuse=[('src/a.py', 'f')] * count))
            for item in found['reuse']:
                item.update(route_id='backdrop', rule_id='one')
            return 0, json.dumps(found)

        helper = FakeHelper(query={'sentence 1': lines(2), 'sentence 2': lines(1), 'sentence 3': lines(3)})
        arm, report = self.arm(tasks, helper)
        self.assertEqual((arm['reuse_lines'], arm['rule_hits'], arm['unjudged'], sum(arm['misses'].values())),
                         ({'sentences': 3, 'lines': 6, 'unresolved': 0, 'ambiguous': 3}, [1, 1], 2, 0))
        self.assertIn('- rule hits 1 of 1 known; ', report)
        self.assertIn('attached but not judged 2; ', report)
        self.assertIn('- REUSE lines: 6 in 3 sentences; 0 marked unresolved by the helper; 3 whose rule cannot be told among several of one id\n', report)

    def test_unresolved_reuse_lines_are_added_up_over_the_sentences(self):
        # S-335
        def lines(*unresolved):
            found = json.loads(answer(reuse=[('src/a.py', 'f')] * len(unresolved)))
            for item, missing in zip(found['reuse'], unresolved):
                item.update({'line': None, 'warning': 'Expected one source match, got 0'} if missing else {})
            return 0, json.dumps(found)

        helper = FakeHelper(query={'sentence 1': lines(True, True, False), 'sentence 2': lines(True), 'sentence 3': lines(False)})
        arm, report = self.arm(self.tasks(3), helper)
        self.assertEqual((arm['reuse_lines'], arm['rule_hits']), ({'sentences': 3, 'lines': 5, 'unresolved': 3, 'ambiguous': 0}, [3, 3]))
        self.assertIn('- REUSE lines: 5 in 3 sentences; 3 marked unresolved by the helper; 0 whose rule cannot be told among several of one id\n', report)

    def test_a_median_between_two_sizes_is_not_cut(self):
        tasks = [*self.tasks(3), {**TASK, 'id': 'h04', 'prompt': 'sentence 4'}]
        self.tree('own/h04', 'src/b.py')
        helper = FakeHelper(query={'sentence 2': (1, answer(locations=[HIT], warning='w'))})
        with patch.object(self.trial, 'attach_size', side_effect=[10, 13, 40, 41]):
            arm, report = self.arm(tasks, helper)
        self.assertEqual(arm['attach_bytes'], {'median': 26.5, 'max': 41})
        self.assertIn(': median 26.5 bytes, largest 41', report)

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
        self.assertEqual((first['find']['code'], first['find']['reason'], first['find']['named']), (0, None, True))
        self.assertIn('- `find` of 2: named 1 route for 2, gave no single route for 0, refused 0, failed 0\n', report)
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
        # S-310 and S-312 are the two with a line break and a NUL character
        for questions in ([], {'tasks': [task]}, ['h01'], [{**task, 'id': 1}], [{**task, 'id': '../h01'}], [{**task, 'id': 'a|b'}],
                          [{'id': 'h01', 'prompt': 'one'}], [{**task, 'prompt': ''}], [{**task, 'symbol': 3}],
                          [{**task, 'id': 'h01\n'}], [{**task, 'prompt': 'remove\x00backdrop'}]):
            path = self.base / 'bad.json'
            path.write_text(json.dumps(questions), encoding='utf-8')
            self.assertEqual(self.run_main('run', out, '--questions', path, '--tree', tree, '--wiki', WIKI)[0], 2, questions)
        good = self.questions(task)
        # S-315 is the arm with a space
        for arguments in (['--tree', tree, '--tree', tree], ['--tree', 'own'], ['--tree', 'own='], ['--tree', tree, '--repeat', 0],
                          ['--tree', 'my project/v2' + tree[3:]], ['--tree', 'own\n' + tree[3:]],
                          ['--tree', tree, '--wiki', self.base / 'no-such-wiki.py']):
            self.assertEqual(self.run_main('run', out, '--questions', good, *arguments)[0], 2, arguments)
        self.assertFalse(out.exists())

    def test_an_output_place_that_is_a_file_is_refused_before_any_lookup(self):
        # S-311
        self.project()
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'taken'
        out.write_text('kept', encoding='utf-8')
        with patch.object(self.trial, 'measure') as measure:
            code, _, _ = self.run_main('run', out, '--questions', self.questions(task),
                                       '--tree', f'own={self.base / "own" / "{id}"}', '--wiki', WIKI)
        self.assertEqual((code, measure.call_count, out.read_text(encoding='utf-8')), (2, 0, 'kept'))

    def test_an_output_place_under_a_file_is_refused_before_any_lookup(self):
        # S-336
        self.project()
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        taken = self.base / 'taken'
        taken.write_text('kept', encoding='utf-8')
        with patch.object(self.trial, 'measure') as measure:
            code, printed, _ = self.run_main('run', taken / 'sub', '--questions', self.questions(task),
                                             '--tree', f'own={self.base / "own" / "{id}"}', '--wiki', WIKI)
        self.assertEqual((code, measure.call_count, taken.read_text(encoding='utf-8'), printed), (2, 0, 'kept', ''))

    def test_an_output_file_that_is_a_directory_is_refused_before_any_lookup(self):
        # S-342
        self.project()
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        for number, (name, other) in enumerate((('rows.json', 'report.md'), ('report.md', 'rows.json'))):
            out = self.base / f'out{number}'
            (out / name).mkdir(parents=True)
            (out / other).write_text('kept', encoding='utf-8')
            with patch.object(self.trial, 'measure') as measure:
                code, printed, errors = self.run_main('run', out, '--questions', self.questions(task),
                                                      '--tree', f'own={self.base / "own" / "{id}"}', '--wiki', WIKI)
            self.assertEqual((code, measure.call_count, printed, (out / name).is_dir()), (2, 0, '', True))
            self.assertIn(name, errors)
            self.assertEqual((out / other).read_text(encoding='utf-8'), 'kept')  # an earlier result is not emptied by the check
            (out / other).unlink()

    def test_an_output_file_that_cannot_be_written_is_refused_before_any_lookup(self):
        if hasattr(os, 'geteuid') and os.geteuid() == 0:
            self.skipTest('the administrator may write a read-only file')
        self.project()
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        out.mkdir()
        kept = out / 'report.md'
        kept.write_text('kept', encoding='utf-8')
        kept.chmod(0o444)
        self.addCleanup(kept.chmod, 0o644)
        with patch.object(self.trial, 'measure') as measure:
            code, printed, _ = self.run_main('run', out, '--questions', self.questions(task),
                                             '--tree', f'own={self.base / "own" / "{id}"}', '--wiki', WIKI)
        self.assertEqual((code, measure.call_count, printed, kept.read_text(encoding='utf-8')), (2, 0, '', 'kept'))
        self.assertFalse((out / 'rows.json').exists())  # the check left no file of its own

    def test_a_file_the_check_made_and_cannot_take_away_does_not_stop_the_run(self):
        self.project()
        task = {'id': 'h01', 'prompt': 'remove the backdrop', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        with patch.object(Path, 'unlink', side_effect=PermissionError('kept by another program')):
            code, printed, errors = self.run_main('run', out, '--questions', self.questions(task),
                                                  '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual((code, errors), (0, ''))
        self.assertEqual((out / 'report.md').read_bytes(), printed.encode('utf-8'))
        self.assertEqual(json.loads((out / 'rows.json').read_bytes())['rows'][0]['id'], 'h01')

    def test_an_earlier_result_that_may_be_written_and_not_read_is_replaced(self):
        if sys.platform == 'win32' or os.geteuid() == 0:
            self.skipTest('needs a file that its mode lets be written and not read')
        self.project()
        task = {'id': 'h01', 'prompt': 'remove the backdrop', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        out.mkdir()
        for name in ('rows.json', 'report.md'):
            (out / name).write_text('earlier ' * 2000, encoding='utf-8')
            (out / name).chmod(0o200)
            self.addCleanup((out / name).chmod, 0o644)
        code, printed, errors = self.run_main('run', out, '--questions', self.questions(task),
                                              '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual((code, errors), (0, ''))
        for name in ('rows.json', 'report.md'):
            (out / name).chmod(0o644)
        self.assertEqual((out / 'report.md').read_bytes(), printed.encode('utf-8'))
        self.assertEqual(json.loads((out / 'rows.json').read_bytes())['rows'][0]['id'], 'h01')

    def test_an_output_folder_that_takes_no_new_file_is_refused_before_any_lookup(self):
        if sys.platform == 'win32' or os.geteuid() == 0:
            self.skipTest('needs a folder that refuses a new file by its mode')
        self.project()
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        out.mkdir()
        out.chmod(0o555)
        self.addCleanup(out.chmod, 0o755)
        with patch.object(self.trial, 'measure') as measure:
            code, printed, _ = self.run_main('run', out, '--questions', self.questions(task),
                                             '--tree', f'own={self.base / "own" / "{id}"}', '--wiki', WIKI)
        self.assertEqual((code, measure.call_count, printed, list(out.iterdir())), (2, 0, '', []))

    def test_earlier_results_in_the_output_place_are_replaced_whole(self):
        self.project()
        task = {'id': 'h01', 'prompt': 'remove the backdrop', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        out.mkdir()
        for name in ('rows.json', 'report.md'):
            (out / name).write_text('earlier ' * 20000, encoding='utf-8')
        code, printed, errors = self.run_main('run', out, '--questions', self.questions(task),
                                              '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual((code, errors), (0, ''))
        self.assertEqual((out / 'report.md').read_bytes(), printed.encode('utf-8'))
        raw = (out / 'rows.json').read_bytes()
        self.assertEqual((json.loads(raw)['rows'][0]['id'], raw[-2:], raw.count(b'\r')), ('h01', b'}\n', 0))

    def test_a_result_that_cannot_be_written_is_still_printed(self):
        # S-343: the place is taken while the lookups run
        self.project()
        task = {'id': 'h01', 'prompt': 'remove the backdrop', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        real = self.trial.measure

        def then_taken(*arguments, **options):
            result = real(*arguments, **options)
            (out / 'rows.json').mkdir()
            return result

        with patch.object(self.trial, 'measure', side_effect=then_taken):
            code, printed, errors = self.run_main('run', out, '--questions', self.questions(task),
                                                  '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual((code, printed.count('# One lookup per requirement sentence'), printed.count('| h01 |')), (1, 1, 1))
        self.assertEqual(errors.count('rows.json'), 1)
        self.assertNotIn('Traceback', errors)
        self.assertEqual((out / 'report.md').read_text(encoding='utf-8'), printed)

    def test_rules_of_one_id_and_one_statement_as_the_real_helper_prints_them(self):
        # S-339, against the helper: it prints one REUSE line for each of the two rules
        root = self.project()
        (root / 'src/art.py').write_text('def matte_from_backdrop(image):\n    return image\n\n\ndef paint(image):\n    return image\n',
                                         encoding='utf-8', newline='\n')
        path = root / 'docs/wiki/routes.json'
        routes = json.loads(path.read_text(encoding='utf-8'))
        route = routes['routes'][0]
        route['sources'].insert(0, {**route['sources'][0], 'id': 'paint', 'symbol': 'paint'})
        route['rules'].insert(0, {**route['rules'][0], 'source_ids': ['paint']})
        path.write_text(json.dumps(routes), encoding='utf-8')
        task = {'id': 'h01', 'prompt': 'remove the backdrop of a painted image', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        code, _, errors = self.run_main('run', out, '--questions', self.questions(task, {**task, 'id': 'h02'}),
                                        '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        row = json.loads((out / 'rows.json').read_text(encoding='utf-8'))['rows'][0]
        self.assertEqual((code, errors, row['rule_hit'], row['reuse_lines']), (0, '', 1, 2))

    def test_a_reuse_line_the_real_helper_cannot_resolve_is_reported(self):
        # S-335, against the helper: the function is gone from the file the rule points to
        root = self.project()
        (root / 'src/art.py').write_text('def other(image):\n    return image\n', encoding='utf-8', newline='\n')
        task = {'id': 'h01', 'prompt': 'remove the backdrop of a painted image', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        out = self.base / 'out'
        code, printed, errors = self.run_main('run', out, '--questions', self.questions(task),
                                              '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', '1', '--wiki', WIKI)
        self.assertEqual((code, errors), (0, ''))
        row = json.loads((out / 'rows.json').read_text(encoding='utf-8'))['rows'][0]
        self.assertEqual((row['rule_hit'], row['reuse_lines'], row['reuse_unresolved']), (1, 1, 1))
        self.assertIn('- rule hits 1 of 1 known; ', printed)
        self.assertIn('- REUSE lines: 1 in 1 sentences; 1 marked unresolved by the helper; 0 whose rule cannot be told among several of one id\n', printed)

    def test_a_questions_file_with_a_byte_order_mark_is_read(self):
        self.project()
        task = {'id': 'h01', 'prompt': 'remove the backdrop', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        path = self.base / 'questions.json'
        path.write_text(json.dumps([task]), encoding='utf-8-sig')
        code, _, _ = self.run_main('run', self.base / 'out', '--questions', path,
                                   '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual(code, 0)

    def test_a_run_with_one_answer_among_failures_ends_as_a_success(self):
        self.project()
        broken = self.project('own/h02')
        (broken / 'docs/wiki/routes.json').write_text(json.dumps({'routes': [{'id': 'Bad Id'}]}), encoding='utf-8')
        task = {'id': 'h01', 'prompt': 'remove the backdrop', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        code, printed, _ = self.run_main('run', self.base / 'out', '--questions', self.questions(task, {**task, 'id': 'h02'}),
                                         '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual(code, 0)
        self.assertIn('failed lookups 1', printed)
        self.assertIn('- `find` of 2: named 1 route for 1, gave no single route for 0, refused 0, failed 1\n', printed)
        self.assertIn('| h02 | failed | failed | failed | failed |', printed)

    def test_a_run_in_which_nothing_was_measured_does_not_end_as_a_success(self):
        task = {'id': 'h01', 'prompt': 'one', 'file': 'src/art.py', 'symbol': 'matte_from_backdrop'}
        code, printed, _ = self.run_main('run', self.base / 'out', '--questions', self.questions(task),
                                         '--tree', f'own={self.base / "own" / "{id}"}', '--repeat', 1, '--wiki', WIKI)
        self.assertEqual(code, 1)
        self.assertIn('0 sentences measured; not measured: h01', printed)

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
