"""A full natural question reaches the route that owns it: another form of an alias word still counts, and a word that
most routes name counts for less than one that few routes name."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('question_ranking_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)


def route(route_id, title, *aliases):
    return {'id': route_id, 'title': title, 'aliases': list(aliases)}


def leader(question, routes):
    hits = wiki.rank(question, routes)
    tied = wiki.leading_tie(hits)
    if tied:
        return 'tie:' + ','.join(row['id'] for row in tied)
    return hits[0]['id'] if hits else None


class WordFormTest(unittest.TestCase):
    def test_another_form_of_an_alias_word_counts(self):
        routes = [route('bundler', 'Bundle maker', 'bundle build'), route('checker', 'Bundle checker', 'bundle check')]
        self.assertEqual(leader('Which file builds the bundle?', routes), 'bundler')
        self.assertEqual(leader('Which file checks the bundle?', routes), 'checker')

    def test_word_forms(self):
        cases = {'builds': 'build', 'building': 'build', 'documented': 'document', 'classes': 'class',
                 'packaging': 'package', 'creates': 'create', 'creating': 'create', 'entries': 'entry'}
        for word, other in cases.items():
            with self.subTest(word=word):
                self.assertTrue(wiki.word_forms(word) & wiki.word_forms(other))

    def test_a_route_word_is_taken_as_written(self):
        routes = [route('booking', 'Slot booking'), route('ledger', 'Ledger')]
        self.assertEqual(leader('Where is the book kept?', routes), None)
        self.assertEqual(leader('Who is booking slots?', routes), 'booking')

    def test_short_or_unrelated_words_stay_apart(self):
        for word, other in {'notes': 'not', 'class': 'clas', 'status': 'statu', 'string': 'str', 'used': 'us'}.items():
            with self.subTest(word=word):
                self.assertFalse(wiki.word_forms(word) & wiki.word_forms(other))


class RarityTest(unittest.TestCase):
    def test_a_word_most_routes_name_counts_less_than_a_rare_one(self):
        routes = [route(f'note-{name}', f'Notes {name}', f'wiki page section {name}') for name in ('red', 'blue', 'green', 'gold')]
        routes.append(route('bundler', 'Bundle maker', 'bundle compile build'))
        self.assertEqual(leader('Which wiki page section documents the bundle build step?', routes), 'bundler')

    def test_routes_that_name_the_same_words_still_tie(self):
        routes = [route('first', 'First', 'synthetictier'), route('second', 'Second', 'synthetictier'), route('third', 'Third', 'other')]
        self.assertEqual(leader('synthetictier', routes), 'tie:first,second')

    def test_a_whole_alias_phrase_still_outranks_matching_words(self):
        routes = [route('criteria', 'Criteria', 'acceptance criteria'), route('bundler', 'Bundle maker', 'bundle compile build step')]
        self.assertEqual(leader('acceptance criteria for the bundle build step', routes), 'criteria')

    def test_common_words_count_for_nothing(self):
        routes = [route('derive', 'Derive routes from a wiki'), route('capture', 'Capture into a packet')]
        self.assertIsNone(leader('Which code reads from it into memory?', routes))

    def test_a_lead_of_half_a_point_or_less_is_a_tie(self):
        hits = [{'id': 'a', 'match_score': 3.5}, {'id': 'b', 'match_score': 3.0}, {'id': 'c', 'match_score': 2.9}]
        self.assertEqual([row['id'] for row in wiki.leading_tie(hits)], ['a', 'b'])
        self.assertEqual(wiki.leading_tie([{'id': 'a', 'match_score': 3.51}, {'id': 'b', 'match_score': 3.0}]), [])
        self.assertEqual(wiki.leading_tie([{'id': 'a', 'match_score': 3.0}]), [])

    def test_a_hyphenated_question_word_meets_an_alias_written_as_one_word(self):
        routes = [route('joined', 'Joined', 'prepush'), route('parts', 'Parts', 'pre-edit gate'),
                  route('status', 'Status', 'ci status')]
        self.assertEqual(leader('where is the pre-push command that CI runs', routes), 'joined')

    def test_joining_adds_no_separate_word(self):
        routes = [route('joined', 'Joined', 'prepush'), route('notify', 'Notify', 'push notification')]
        self.assertEqual(leader('pre-push', routes), 'joined')
        self.assertEqual(leader('push notification sound', routes), 'notify')

    def test_a_longer_whole_alias_still_wins_by_its_length(self):
        routes = [route('pair', 'Pair', 'import from'), route('single', 'Single', 'import')]
        self.assertEqual(leader('import from', routes), 'pair')
        alias = {'match_alias': True}
        self.assertEqual(wiki.leading_tie([{'id': 'a', 'match_score': 12.1, **alias}, {'id': 'b', 'match_score': 11.6, **alias}]), [])
        self.assertEqual([row['id'] for row in wiki.leading_tie([{'id': 'a', 'match_score': 12.1, **alias},
                                                                 {'id': 'b', 'match_score': 12.1, **alias}])], ['a', 'b'])

    def test_many_shared_words_without_a_whole_alias_keep_the_half_point_tie(self):
        words = 'amber birch cedar delta elm frost grove hazel'
        routes = [route('first', words + ' alpha'), route('second', words + ' beta'), route('third', words + ' beta'),
                  route('fourth', words)]
        hits = wiki.rank('hazel grove frost elm delta cedar birch amber alpha beta', routes)
        self.assertGreaterEqual(hits[0]['match_score'], 10)
        self.assertFalse(hits[0]['match_alias'])
        self.assertEqual([row['id'] for row in wiki.leading_tie(hits)], ['first', 'second', 'third'])

    def test_a_common_word_tells_routes_apart_only_inside_a_whole_alias(self):
        routes = [route('early', 'Early', 'before capture'), route('late', 'Late', 'after capture')]
        self.assertEqual(leader('What runs before the capture?', routes), 'tie:early,late')
        self.assertEqual(leader('What runs before capture?', routes), 'early')

    def test_a_single_route_still_matches(self):
        self.assertEqual(leader('bundle', [route('bundler', 'Bundle maker')]), 'bundler')


class RepositoryQuestionsTest(unittest.TestCase):
    """The question set in evals/full-questions.json against this repository's own routes."""

    # Questions that still tie: the owner is among the tied routes, so the answer stays undecided, never wrong.
    # "ranks" does not meet the alias word "ranking", because route words are taken as written.
    STILL_TIED = {'question-ranking'}

    def test_the_full_question_set(self):
        routes = json.loads((ROOT / 'docs/wiki/routes.json').read_text(encoding='utf-8'))['routes']
        tasks = json.loads((ROOT / 'evals/full-questions.json').read_text(encoding='utf-8'))['tasks']
        self.assertLessEqual(self.STILL_TIED, {task['id'] for task in tasks})
        for task in tasks:
            with self.subTest(task=task['id']):
                expected = task['expected_routes'][0] if task['expected_routes'] else None
                answer = leader(task['query'], routes)
                if task['id'] in self.STILL_TIED:
                    self.assertTrue(answer.startswith('tie:') and expected in answer[4:].split(','), answer)
                else:
                    self.assertEqual(answer, expected)

    QUESTION_SETS = ('full-questions.json', 'full-questions-heldout-1.json', 'full-questions-heldout-2.json')

    def test_every_recorded_answer_is_unchanged(self):
        """A change to the ranking or to an alias moves no question unless evals/question-answers.json is recorded
        again in the same change, so the diff shows every question it moves, held-out questions included."""
        trial_spec = importlib.util.spec_from_file_location('ranking_trial', ROOT / 'evals/question_ranking_trial.py')
        trial = importlib.util.module_from_spec(trial_spec)
        trial_spec.loader.exec_module(trial)
        routes = json.loads((ROOT / 'docs/wiki/routes.json').read_text(encoding='utf-8'))['routes']
        recorded = json.loads((ROOT / 'evals/question-answers.json').read_text(encoding='utf-8'))
        # The sets are named here, not taken from the record, so a record written from fewer sets fails.
        self.assertEqual(sorted(recorded), sorted(self.QUESTION_SETS))
        current = trial.answers(wiki, routes, [ROOT / 'evals' / name for name in self.QUESTION_SETS])
        moved = [f'{name} {qid}: recorded {recorded[name].get(qid)!r}, now {got!r}'
                 for name, questions in current.items() for qid, got in questions.items()
                 if recorded[name].get(qid, 'missing') != got]
        moved += [f'{name} {qid}: recorded but no longer asked' for name in recorded for qid in recorded[name]
                  if qid not in current[name]]
        self.assertEqual(moved, [], 'If these moves are intended, record again: python evals/question_ranking_trial.py '
                         '--wiki-py project-wiki/scripts/wiki.py --index docs/wiki/routes.json '
                         '--record evals/question-answers.json ' + ' '.join(f'evals/{name}' for name in self.QUESTION_SETS))

    def test_context_selects_packaging_for_the_release_question(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'project-wiki/scripts/wiki.py'), 'context', '--root', str(ROOT),
                                 'Which file builds the plugin package?'], capture_output=True, text=True, encoding='utf-8')
        status = next((line for line in result.stdout.splitlines() if line.startswith('CONTEXT ')), '')
        if status.startswith('CONTEXT UNAVAILABLE') and not status.startswith(('CONTEXT UNAVAILABLE (ambiguous)',
                                                                             'CONTEXT UNAVAILABLE (unknown)')):
            self.skipTest(f'this checkout stops at a gate before ranking: {status}')
        # A rule of the selected route that awaits review marks the answer partial and exits 1; the route is still chosen.
        if status.startswith('CONTEXT CURRENT'):
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('CONTEXT CURRENT: 1 selected task route.', result.stdout)
        else:
            self.assertTrue(status.startswith('CONTEXT PARTIAL (needs_review): 1 selected task route.'), status)
        self.assertIn('NEXT READ: docs/wiki/architecture.md#packaging [packaging]', result.stdout)


if __name__ == '__main__':
    unittest.main()
