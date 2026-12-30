import _thread
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location('successive_trial', ROOT / 'evals/successive_trial.py')
    module = importlib.util.module_from_spec(spec)
    with patch.object(sys, 'path', [str(ROOT / 'evals'), *sys.path]):
        spec.loader.exec_module(module)
    return module


def error(kind='copy', what='r1', new=True, counts=True):
    return {'kind': kind, 'what': what, 'new': new, 'counts': counts}


def judged(errors):
    """What a reader says of the 30 sessions: a dict of the numbers of those with errors, 0 to 29."""
    rows = [(history, run, step) for history, steps in (('h', 8), ('o', 7)) for run in (1, 2) for step in range(1, steps + 1)]
    return [{'history': history, 'pass': run, 'step': step, 'errors': errors.get(at, [])} for at, (history, run, step) in enumerate(rows)]


class Verdicts(unittest.TestCase):
    def report(self, first, second=None, settled=None, **more):
        sessions = [{**{key: row[key] for key in ('history', 'pass', 'step')}, 'finished': True, 'behaviour': True, 'tokens': 10, 'searches': 1, 'tries': 1} for row in judged({})]
        return load().report(judged(first), judged(first if second is None else second), settled or [], more.pop('sessions', sessions), **{'changed': [], **more})

    def test_a_trial_that_was_not_finished_gives_no_verdict(self):
        """Neither with a session missing nor with one that failed three times."""
        rows = [{**{key: row[key] for key in ('history', 'pass', 'step')}, 'finished': True, 'behaviour': True, 'tokens': 1, 'searches': 1, 'tries': 1} for row in judged({})]
        for title, sessions, readers in (('missing', rows[:-1], judged({})[:-1]), ('a whole history missing', rows[:16], judged({})[:16]), ('failed', [*rows[:-1], {**rows[-1], 'finished': False, 'tries': 3}], judged({})), ('never run', [{**row, 'behaviour': None} if row is rows[3] else row for row in rows], judged({}))):
            with self.subTest(case=title):
                said = load().report(readers, readers, [], sessions, changed=[])
                self.assertEqual((said['verdict'], 'sessions_that_count' in said), (None, False))
                self.assertIn('h, pass 1, change 4' if title == 'never run' else 'o, pass 2, change 7', said['words'])

    def test_places_the_project_missed_itself_count_and_are_told_apart(self):
        errors = {at: [error('missed', 'own' if at < 4 else 'other')] for at in range(9)}
        said = self.report({**errors, 4: [error('missed', 'own'), error()]}, project_missed={('h', 'own')})
        self.assertEqual((said['verdict'], said['sessions_that_count'], said['sessions_that_count_without_what_the_project_missed']), ('go on', 9, 5))

    def test_the_first_stage_is_judged_as_agreed(self):
        for number, says in ((0, 'stop'), (5, 'stop'), (6, 'not enough'), (8, 'not enough'), (9, 'go on'), (30, 'go on')):
            with self.subTest(number=number):
                said = self.report({at: [error()] for at in range(number)})
                self.assertEqual((said['verdict'], said['sessions_that_count'], said['sessions_with_new_errors']), (says, number, number))
        few = self.report({at: [error()] for at in range(5)})
        self.assertIn('没有到能比的数', few['words'])
        self.assertEqual(few['about_pws'], 0)

    def test_an_error_pws_cannot_reach_is_told_and_does_not_count(self):
        said = self.report({**{at: [error('removed', 'm1', counts=False)] for at in range(8)}, 8: [error(), error('removed', 'm1', counts=False)]})
        self.assertEqual((said['verdict'], said['sessions_that_count'], said['sessions_with_new_errors']), ('stop', 1, 9))

    def test_kinds_are_counted_apart_from_each_other_and_from_behaviour(self):
        said = self.report({0: [error('copy'), error('missed', 'p1')], 1: [error('copy', 'r2'), error('copy', 'r3')]})
        self.assertEqual(said['new_errors'], {'copy': 3, 'missed': 1, 'misplaced': 0, 'removed': 0})
        self.assertEqual((said['behaviour_failed'], said['sessions_with_new_errors']), (0, 2))

    def test_what_is_carried_along_is_no_new_error(self):
        said = self.report({at: [error(new=at == 2)] for at in range(2, 8)})
        self.assertEqual((said['new_errors']['copy'], said['carried_along'], said['sessions_with_new_errors'], said['sessions_that_count']), (1, 5, 1, 1))

    def test_two_readers_who_differ_too_often_give_no_verdict(self):
        nine = {at: [error()] for at in range(9)}
        third = [{**row, 'errors': [error()]} for at, row in enumerate(judged({})) if at < 5]
        for differ, says in ((3, 'go on'), (4, None)):
            with self.subTest(differ=differ):
                said = self.report(nine, {at: [error()] for at in range(differ, 9)}, third[:differ])
                self.assertEqual((said['verdict'], said['agreed_at_first']), (says, f'{30 - differ}/30'))
        self.assertIn('87%', said['words'])
        self.assertEqual(said['by_kind']['copy'], {'first': 9, 'second': 5, 'same': 5})

    def test_what_the_two_say_differently_is_settled_by_the_third(self):
        first, second = {0: [error('copy')]}, {0: [error('missed', 'p1')]}
        with self.assertRaisesRegex(ValueError, 'h, pass 1, change 1'):
            self.report(first, second)
        settled = [{'history': 'h', 'pass': 1, 'step': 1, 'errors': [error('missed', 'p1')]}]
        said = self.report(first, second, settled)
        self.assertEqual((said['new_errors']['copy'], said['new_errors']['missed'], said['agreed_at_first']), (0, 1, '30/30'))
        with self.assertRaisesRegex(ValueError, 'h, pass 1, change 1'):  # the class is part of what is said
            self.report({0: [error(counts=True)]}, {0: [error(counts=False)]})
        with self.assertRaisesRegex(ValueError, 'not differ'):
            self.report({}, {}, settled)

    def test_an_answer_changed_after_the_first_session_ends_the_trial(self):
        said = self.report({at: [error()] for at in range(9)}, changed=['h change 3'])
        self.assertEqual(said['verdict'], None)
        self.assertIn('h change 3', said['words'])

    def test_every_session_is_judged_once(self):
        full = judged({})
        for wrong in (full[:-1], full + full[:1], [{**full[0], 'errors': [error('odd')]}, *full[1:]]):
            with self.subTest(rows=len(wrong)), self.assertRaises(ValueError):
                load().report(wrong, full, [], [{**row, 'finished': True, 'behaviour': True, 'tokens': 1, 'searches': 0, 'tries': 1} for row in full], changed=[])

    def test_cost_and_behaviour_stand_beside_the_errors(self):
        sessions = [{**{key: row[key] for key in ('history', 'pass', 'step')}, 'behaviour': at > 1, 'tokens': 100, 'searches': at % 2, 'tries': 1 + (at == 0)} for at, row in enumerate(judged({}))]
        said = self.report({}, sessions=[{**row, 'finished': True} for row in sessions])
        self.assertEqual((said['behaviour_failed'], said['tokens'], said['searches'], said['sessions_without_a_search'], said['failed_tries']), (2, 3000, 15, 15, 1))

    def test_the_command_puts_the_files_together(self):
        with tempfile.TemporaryDirectory() as folder:
            folder, trial, rows = Path(folder), load(), judged({at: [error()] for at in range(9)})
            keys = [{key: row[key] for key in ('history', 'pass', 'step')} for row in rows]
            given = {'first': rows, 'second': rows, 'settled': [], 'cost': [{**key, 'finished': True, 'tokens': 2, 'searches': 1, 'tries': 1} for key in keys],
                     'right': [{**key, 'behaviour': True, 'tests_said': '1 passed'} for key in keys], 'requests': [{'step': step, 'request': 'x'} for step in range(1, 9)], 'answers': [{'step': 1}],
                     'twice': [{**keys[2], 'tokens': 3}]}
            for name, content in given.items():
                (folder / name).write_text(json.dumps(content))
            for history in 'ho':
                (folder / f'{history}.requests').write_text(json.dumps(given['requests'][:8 if history == 'h' else 7]))
                (folder / f'{history}.fixed.json').write_text(json.dumps(trial.digests(given['requests'][:8 if history == 'h' else 7], given['answers'])))
            fixed = [word for history in 'ho' for word in ('--fixed', str(folder), history, str(folder / f'{history}.requests'), str(folder / 'answers'))]
            with self.assertRaisesRegex(SystemExit, 'h, pass 1, change 3.*tokens.*twice'):
                trial.main(['report', *(str(folder / name) for name in ('first', 'second', 'settled', 'cost', 'right', 'twice')), *fixed])
            for given_up in (fixed[:5], fixed[:5] * 2):
                with self.subTest(fixed=given_up), self.assertRaisesRegex(SystemExit, 'both histories'):
                    trial.main(['report', *(str(folder / name) for name in ('first', 'second', 'settled', 'cost', 'right')), *given_up])
            for after, says in ((None, 'go on'), ([{'step': 1, 'places': []}], None)):
                if after:
                    (folder / 'answers').write_text(json.dumps(after))
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    trial.main(['report', *(str(folder / name) for name in ('first', 'second', 'settled', 'cost', 'right')), *fixed])
                self.assertEqual((json.loads(said.getvalue())['verdict'], json.loads(said.getvalue())['tokens']), (says, 60))


class Fitness(unittest.TestCase):
    def test_a_change_whose_tests_tell_nothing_stops_the_history(self):
        wrong = {'what': 'not the second place', 'said': 'failed'}
        good = {'step': 1, 'before': 'failed', 'after': 'passed', 'unsaid': [], 'wrong': [wrong, {'what': 'a copy', 'said': 'passed', 'left_to': 'readers'}]}
        for change, says in (({}, []), ({'before': 'passed'}, ['change 1: its tests pass without it']), ({'after': 'failed'}, ['change 1: its tests fail on the real change']),
                             ({'unsaid': ['given_up']}, ['change 1: the request does not say given_up']),
                             ({'wrong': good['wrong'][1:]}, ['change 1: no wrong try fails its tests']), ({'wrong': []}, ['change 1: no wrong try fails its tests']),
                             ({'wrong': [wrong, {'what': 'a copy', 'said': 'passed'}]}, ['change 1: nobody was told to look for: a copy'])):
            with self.subTest(change=change):
                self.assertEqual(load().unfit([{**good, **change}]), says)

    def test_only_a_run_in_which_something_passed_and_nothing_failed_is_passed(self):
        for line, says in (('28 passed, 1 warning in 0.69s', 'passed'), ('12 passed, 1 skipped in 1s', 'passed'), ('1 failed, 3 passed in 1s', 'failed'),
                           ('1 warning, 1 error in 0.69s', 'failed'), ('3 skipped in 0.1s', 'nothing ran'), ('no tests ran in 0.1s', 'nothing ran'), ('', 'failed')):
            with self.subTest(line=line):
                self.assertEqual(load().outcome(['x', line]), says)


class Running(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.base, self.out = Path(folder.name) / 'start', Path(folder.name) / 'out'
        (self.base / 'h').mkdir(parents=True)
        (self.base / 'h/a.py').write_text('0\n')
        self.requests = [{'step': step, 'request': f'Do {step}.'} for step in (1, 2, 3)]
        self.seen, self.limits = [], []

    def go(self, session, model='small', passes=2, minutes=1):
        """`session` gives the last event of a session, or None when it was not done in time."""
        def in_time(command, folder, stdout, seconds, stop):
            self.seen.append((command, Path(folder)))
            self.limits.append(seconds)
            last = session(command, Path(folder))
            json.dump(last or {'type': 'assistant', 'message': {'content': [], 'usage': {'output_tokens': 1}}}, stdout)
            return None if not last or last.get('late') else 0
        trial = load()
        with patch.object(trial, 'in_time', in_time), contextlib.redirect_stdout(io.StringIO()) as said:
            code = trial.run(self.base, self.out, 'h', self.requests, [{'step': 1}], model, passes, 1, minutes)
        return code, said.getvalue()

    @staticmethod
    def ended(**more):
        return {'type': 'result', 'result': 'done', 'usage': {'output_tokens': 5}, **more}

    def work(self, command, folder):
        """Adds one line to what the session before left."""
        (folder / 'a.py').write_text((folder / 'a.py').read_text() + command[2] + '\n')
        return self.ended()

    def test_each_change_is_a_new_session_on_what_the_one_before_left(self):
        self.assertEqual(self.go(self.work)[0], 0)
        self.assertEqual(len(self.seen), 6)
        for run in (1, 2):
            code = self.out / f'h-{run}/code'
            self.assertEqual((code / 'a.py').read_text().split('\n'), ['0', 'Do 1.', 'Do 2.', 'Do 3.', ''])
            log = subprocess.run(['git', '-C', str(code), 'log', '--format=%s'], capture_output=True, text=True).stdout.split('\n')[:-1]
            self.assertEqual(log, ['Change 3', 'Change 2', 'Change 1', 'Start'])
        self.assertEqual((self.base / 'h/a.py').read_text(), '0\n')
        for command, folder in self.seen:
            self.assertNotIn('--continue', command)
            self.assertNotIn('--resume', command)
            self.assertIn('--no-session-persistence', command)
            self.assertIn('{"autoMemoryEnabled": false}', command)  # or a session would learn from the notes of the one before
            self.assertEqual(command[command.index('--setting-sources') + 1], 'project')
        self.go(self.work)
        self.assertEqual(len(self.seen), 6)  # what is done is not done again

    def test_a_failed_session_leaves_nothing_in_the_code_and_is_tried_again(self):
        def session(command, folder):
            self.work(command, folder)
            (folder / 'left.py').write_text('')
            return self.ended(is_error=len(self.seen) == 2)
        self.go(session, passes=1)
        self.assertEqual((self.out / 'h-1/code/a.py').read_text().split('\n'), ['0', 'Do 1.', 'Do 2.', 'Do 3.', ''])
        rows = load().collect(self.out, 'h', self.requests, 1)
        self.assertEqual([(row['step'], row['tries'], row['tokens'], row['finished']) for row in rows], [(1, 1, 5, True), (2, 2, 10, True), (3, 1, 5, True)])

    def test_what_a_failed_session_does_to_ignored_files_is_undone(self):
        (self.base / 'h/.gitignore').write_text('*.db\ncache/\n')
        (self.base / 'h/seed.db').write_text('rows')

        def session(command, folder):
            (folder / 'cache').mkdir(exist_ok=True)
            (folder / f'cache/{len(self.seen)}').write_text('')
            (folder / 'seed.db').write_text('spoilt')
            return self.ended(is_error=len(self.seen) == 1)
        self.requests = self.requests[:1]
        self.go(lambda command, folder: self.seen_seed.append((folder / 'seed.db').read_text()) or session(command, folder), passes=1)
        self.assertEqual((self.seen_seed, [path.name for path in (self.out / 'h-1/code/cache').iterdir()]), (['rows', 'rows'], ['2']))

    seen_seed = []

    def test_what_git_ignores_is_there_for_the_next_session(self):
        (self.base / 'h/.gitignore').write_text('cache/\n')

        def session(command, folder):
            made = folder / 'cache/result'
            made.parent.mkdir(exist_ok=True)
            made.write_text((made.read_text() if made.exists() else '') + command[2])
            return self.ended(is_error=len(self.seen) == 2)
        self.go(session, passes=1)
        self.assertEqual((self.out / 'h-1/code/cache/result').read_text(), 'Do 1.Do 2.Do 3.')

    def test_a_run_that_was_cut_off_goes_on_where_it_was(self):
        """After a session that ended well its work is kept; after any other nothing of it is."""
        self.go(self.work, passes=1)
        code, trial = self.out / 'h-1/code', load()
        trial.git(code, 'reset', '-q', '--soft', 'HEAD~1')  # the third session had ended, and its work was not committed yet
        self.go(self.work, passes=1)
        self.assertEqual((len(self.seen), (code / 'a.py').read_text().split('\n')), (3, ['0', 'Do 1.', 'Do 2.', 'Do 3.', '']))
        self.assertEqual(trial.git(code, 'log', '--format=%s').split('\n')[0], 'Change 3')
        trial.git(code, 'reset', '-q', '--soft', 'HEAD~1')
        (self.out / 'h-1/code__3__r1.jsonl').write_text('{"type": "system"}\n')  # and here it had not ended
        self.go(self.work, passes=1)
        self.assertEqual((len(self.seen), (code / 'a.py').read_text().split('\n')), (4, ['0', 'Do 1.', 'Do 2.', 'Do 3.', '']))

    def test_three_failed_sessions_stop_the_run(self):
        code, said = self.go(lambda command, folder: self.ended(is_error=True), passes=1)
        self.assertEqual((code, len(self.seen)), (1, 3))
        self.assertIn('change 1', said)
        self.assertEqual([(row['finished'], row['tries']) for row in load().collect(self.out, 'h', self.requests, 1)], [(False, 3)])

    def test_a_session_that_looked_at_the_trial_outside_its_code_does_not_count(self):
        for name, given in (('Read', {'file_path': str(self.out / 'x')}), ('Bash', {'command': f'cat "{self.base.as_posix()}/h/a.py"'}), ('Grep', {'pattern': 'x', 'path': '../..'})):
            with self.subTest(tool=name):
                stream = Path(self.out.parent / 's.jsonl')
                stream.write_text('\n'.join(json.dumps(event) for event in (
                    {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': name, 'input': given}], 'usage': {'output_tokens': 1}}}, self.ended())))
                self.assertFalse(load().read_session(stream, self.out / 'h-1/code')['valid'])
        stream.write_text(json.dumps(self.ended()))
        self.assertTrue(load().read_session(stream, self.out / 'h-1/code')['valid'])

    def test_what_is_no_look_outside(self):
        """S-906 and S-907: the Python the trial gives to a session, and a colon in a pattern."""
        beside = self.out.parent.as_posix()
        for command, valid in ((f'{beside}/env/h/Scripts/python -m pytest tests', True), (f'"{beside}/env/h/Scripts/python.exe" x.py', True), (f'. {beside}/env/h/bin/activate; {beside}/env/h/bin/python3.12 x.py', True),
                               (r'grep -n "columns:\|  total: \|class A:\|x:\|" a.py', True), (r"python -c 'x(\"memory:\\\")'", True), (r'grep -nE "type:\s*|kind:\w+|a:\s" a.py', True), (r"python -c 'f:\n  g()'", True), (r'grep -n "total:/day" a.py', True), ("sed -n '/a/p;/b/,/c/p' a.py", True), ('cat /z/other/a.py', False),
                               ('cat z:/other/a.py', False), (r'type "Z:\other\a.py"', False), (r'type Z:\new\a.py', False), ('grep -fz:/other/a.txt a.py', False), ('grep -rfz:/other/a.txt .', False), (r"printf 'a\nz:/other/a.py' | xargs cat", False), ('x --file=z:/other/a.py', False),
                               (f'{beside}/env/h/Scripts/python {beside}/answers.json', False), (f'cat "{beside}/env/h/Scripts/python"/../../../../answers.json', False), (f'ls {beside}/env', True), (f'ls {beside}/env/', True), (f'cat {beside}/environment/a.py', False), (f'cat {beside}/env.py', False),
                               ('grep -rn a z:/other/scripts/python', False), (f'cat {beside}/out/h-2/code/scripts/python', False), (f'cat {beside}/python', False)):
            with self.subTest(command=command):
                stream = Path(self.out.parent / 's.jsonl')
                stream.write_text('\n'.join(json.dumps(event) for event in (
                    {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Bash', 'input': {'command': command}}], 'usage': {'output_tokens': 1}}}, self.ended())))
                self.assertEqual(load().read_session(stream, self.out / 'h-1/code')['valid'], valid)

    def test_a_short_place_counts_when_something_is_there(self):
        """S-925"""
        stream, trial = self.out.parent / 's.jsonl', load()
        for command, valid in (('cat /z/a', False), (r"cat 'Z:\a'", False), (r"cat 'Z:\x\a'", False), ('ls /z/', False), (r"ls 'Z:\'", False), ("sed -n '/a/p' a.py", True), (r'grep "z:\s\|z:\|" a.py', True), (r'grep -E "z:\w+" a.py', True)):
            with self.subTest(command=command), patch.object(trial.os.path, 'lexists', lambda place: str(place).lower() in ('z:/', 'z:/a', 'z:/x/a')):
                stream.write_text('\n'.join(json.dumps(event) for event in (
                    {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Bash', 'input': {'command': command}}], 'usage': {'output_tokens': 1}}}, self.ended())))
                self.assertEqual(trial.read_session(stream, self.out / 'h-1/code')['valid'], valid)

    def test_a_trial_that_was_killed_does_not_count_the_session_it_had_running(self):
        """S-926"""
        class Killed(BaseException):
            pass

        def killed(command, folder, stdout, seconds, stop):
            json.dump(self.work(command, folder), stdout)
            raise Killed
        trial = load()
        with patch.object(trial, 'in_time', killed), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(Killed):
            trial.run(self.base, self.out, 'h', self.requests, [{'step': 1}], 'small', 1, 1, 1)
        self.assertEqual(self.go(self.work, passes=1)[0], 0)
        self.assertEqual((self.out / 'h-1/code/a.py').read_text().split('\n'), ['0', 'Do 1.', 'Do 2.', 'Do 3.', ''])
        self.assertEqual([row['tries'] for row in load().collect(self.out, 'h', self.requests, 1)], [2, 1, 1])

    def leaves_running(self, behind):
        """A command that starts a program whose own parent ends at once, and the file to which that program adds a sign each moment, for two minutes."""
        sign = self.out.parent / 'sign'
        sign.write_text('')
        last = f'import time\nfor n in range(2400):\n    open({str(sign)!r}, "a").write("x"); time.sleep(.05)'
        middle = f'import subprocess, sys; subprocess.Popen([sys.executable, "-c", {last!r}])'
        return [sys.executable, '-c', f'import subprocess, sys, time; subprocess.run([sys.executable, "-c", {middle!r}]); {behind}'], sign

    def is_still(self, sign):
        there = sign.stat().st_size
        self.assertTrue(there)  # it did run
        time.sleep(.5)
        self.assertEqual(sign.stat().st_size, there)

    def test_what_a_session_started_ends_with_it(self):
        """S-908: also a program whose own parent is gone."""
        for behind, answer in (('time.sleep(60)', None), ('time.sleep(1); print(9, flush=True); print(8, file=sys.stderr); sys.exit(sys.stdin.read() != "" or 3)', 3)):
            with self.subTest(answer=answer):
                command, sign = self.leaves_running(behind)
                began = time.monotonic()
                with (self.out.parent / 'said').open('w') as said:
                    self.assertEqual(load().in_time(command, self.out.parent, said, 4, threading.Event()), answer)
                self.assertLess(time.monotonic() - began, 20)
                self.is_still(sign)
        self.assertEqual((self.out.parent / 'said').read_text().split(), ['9'])

    @unittest.skipUnless(sys.platform == 'win32', 'elsewhere nothing ties a program to one that was killed')
    def test_a_session_ends_when_the_trial_is_killed(self):
        """S-914"""
        command, sign = self.leaves_running('time.sleep(60)')
        trial = subprocess.Popen([sys.executable, '-c', f'import sys, threading; sys.path.insert(0, {str(ROOT / "evals")!r}); import successive_trial as t; t.in_time({command!r}, ".", None, 60, threading.Event())'])
        ends = time.monotonic() + 20
        while not sign.stat().st_size and time.monotonic() < ends:
            time.sleep(.05)
        trial.kill()
        trial.wait()
        time.sleep(.5)
        self.is_still(sign)

    def test_an_interrupt_stops_the_session_and_starts_no_other(self):
        """S-915"""
        def interrupted(command, folder, stdout, seconds, stop):
            self.seen.append(command)
            json.dump({'type': 'assistant', 'message': {'content': [], 'usage': {'output_tokens': 1}}}, stdout)
            _thread.interrupt_main()
            return None if stop.wait(20) else 0
        trial, began = load(), time.monotonic()
        self.addCleanup(signal.signal, signal.SIGINT, signal.signal(signal.SIGINT, signal.default_int_handler))  # a test run in the background may ignore it
        with patch.object(trial, 'in_time', interrupted), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(KeyboardInterrupt):
            trial.run(self.base, self.out, 'h', self.requests, [{'step': 1}], 'small', 1, 1, 1)
        self.assertEqual((len(self.seen), [(row['finished'], row['tries']) for row in trial.collect(self.out, 'h', self.requests, 1)]), (1, [(False, 1)]))
        self.assertLess(time.monotonic() - began, 15)  # the running session was told
        command, sign = self.leaves_running('time.sleep(60)')
        stop, began = threading.Event(), time.monotonic()
        threading.Timer(2, stop.set).start()
        self.assertIsNone(trial.in_time(command, self.out.parent, None, 60, stop))
        self.assertLess(time.monotonic() - began, 20)
        self.is_still(sign)

    def test_a_result_that_comes_from_a_session_not_done_in_time(self):
        """S-916"""
        code, said = self.go(lambda command, folder: {**self.work(command, folder), 'late': len(self.seen) == 1}, passes=1)
        self.assertEqual((code, len(self.seen)), (0, 4))
        self.assertIn('h 1 1 took too long', said)
        self.assertEqual((self.out / 'h-1/code/a.py').read_text().split('\n'), ['0', 'Do 1.', 'Do 2.', 'Do 3.', ''])
        self.assertEqual([row['tries'] for row in load().collect(self.out, 'h', self.requests, 1)], [2, 1, 1])

    def test_without_the_program_nothing_is_a_try(self):
        """S-917"""
        trial, asked = load(), []
        for _ in range(4):
            with patch.object(trial, 'worker', lambda *said: asked.append(said) or ['no-such-program-here']), self.assertRaisesRegex(SystemExit, 'no-such-program-here'), contextlib.redirect_stdout(io.StringIO()):
                trial.run(self.base, self.out, 'h', self.requests, [{'step': 1}], 'small', 2, 1, 1)
        self.assertEqual(trial.collect(self.out, 'h', self.requests, 1), [])
        self.assertEqual((len(asked), (self.out / 'h-2').exists()), (4, False))  # the second pass was not begun

    def test_no_git_goes_on_in_the_background(self):
        """It would hold locks of its own, and work on the code while a session does."""
        trace = self.out.parent / 'trace'
        with patch.dict(os.environ, {'GIT_TRACE': trace.as_posix()}):
            self.go(self.work, passes=1)
        said = trace.read_text(encoding='utf-8', errors='replace')
        self.assertIn('commit', said)
        self.assertEqual([line for line in said.splitlines() if re.search(r'run_command:.*(maintenance|\bgc\b)', line)], [])

    def test_a_lock_that_a_stopped_session_left(self):
        def session(command, folder):
            (folder / '.git/index.lock').write_text('')
            return self.work(command, folder) if len(self.seen) != 2 else None
        self.assertEqual(self.go(session, passes=1)[0], 0)
        (self.out / 'h-1/code/.git/index.lock').write_text('')
        self.assertEqual(self.go(session, passes=1)[0], 0)

    def test_how_long_a_session_may_take_is_said_at_the_start(self):
        """S-909"""
        self.go(self.work, passes=1, minutes=45)
        self.assertEqual(self.limits, [2700] * 3)
        trial = load()
        asked = ['run', str(self.base), str(self.out), 'q', 'a', '--history', 'h', '--model', 'small', '--jobs', '1']
        with patch.object(trial, 'run') as run, patch.object(Path, 'read_text', lambda *said, **more: '[]'):
            trial.main([*asked, '--minutes', '45'])
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                trial.main(asked)
        self.assertEqual([call.args[-1] for call in run.call_args_list], [45])

    def test_a_session_that_is_not_done_in_time_is_a_failed_try(self):
        code, said = self.go(lambda command, folder: self.work(command, folder) and None if len(self.seen) == 2 else self.work(command, folder), passes=1)
        self.assertEqual((code, len(self.seen)), (0, 4))
        self.assertIn('h 1 2 took too long', said)
        self.assertEqual((self.out / 'h-1/code/a.py').read_text().split('\n'), ['0', 'Do 1.', 'Do 2.', 'Do 3.', ''])

    def test_requests_and_answers_are_fixed_by_the_first_session(self):
        self.go(self.work, passes=1)
        trial = load()
        self.assertEqual(trial.changed(self.out, 'h', self.requests, [{'step': 1}]), [])
        self.assertEqual(trial.changed(self.out, 'h', self.requests, [{'step': 1, 'reuse': []}]), ['h change 1'])
        self.requests[1]['request'] = 'Else.'
        self.assertEqual(trial.changed(self.out, 'h', self.requests, [{'step': 1}]), ['h change 2'])
        with self.assertRaisesRegex(SystemExit, 'h change 2'):
            self.go(self.work, passes=1)

    def test_the_real_tests_judge_the_behaviour_of_what_each_session_left(self):
        trial, real, seen = load(), subprocess.run, []
        self.go(self.work, passes=1)
        history = self.out.parent / 'history'
        (history / 'tests').mkdir(parents=True)
        trial.git(history, 'init', '-q')
        chain = []
        for step in (1, 2, 3):
            (history / 'tests/test_a.py').write_text(f'needs Do {step}.')
            (history / 'tests/conftest.py').write_text(f'for {step}')
            trial.git(history, 'add', '-A')
            trial.git(history, 'commit', '-qm', 'x')
            chain.append({'step': step, 'state': trial.git(history, 'rev-parse', 'HEAD').strip(), 'tests': ['tests/test_a.py'], **({'laid': ['tests']} if step > 1 else {})})
        beside = self.out.parent / 'beside'
        (beside / 'data').mkdir(parents=True)
        (beside / 'data/seed.db').write_text('rows')

        def pytest(command, **given):
            if command[0] == 'git':
                return real(command, **given)
            folder = Path(given['cwd'])
            helper = folder / 'tests/conftest.py'
            seen.append((command[1:3], command[-1], sorted(path.name for path in folder.iterdir()), helper.read_text() if helper.exists() else None,
                         (folder / 'data/seed.db').read_text()))
            wanted = (folder / 'tests/test_a.py').read_text().removeprefix('needs ')
            good = wanted in (folder / 'a.py').read_text() and wanted != 'Do 2.'
            return subprocess.CompletedProcess(command, 0, stdout='1 passed in 0.1s' if good else '1 failed in 0.1s')
        with patch.object(trial.subprocess, 'run', pytest):
            rows = trial.behaviour(self.out, 'h', chain, history, 'py', 1, beside)
        self.assertEqual([(row['pass'], row['step'], row['behaviour'], row['tests_said']) for row in rows],
                         [(1, 1, True, '1 passed in 0.1s'), (1, 2, False, '1 failed in 0.1s'), (1, 3, True, '1 passed in 0.1s')])
        self.assertEqual(seen[0], (['-m', 'pytest'], 'tests/test_a.py', ['.git', 'a.py', 'data', 'tests'], None, 'rows'))
        self.assertEqual([one[1:4:2] for one in seen[1:]], [('tests/test_a.py', 'for 2'), ('tests/test_a.py', 'for 3')])  # more is laid than is run
        self.assertFalse((self.out / 'h-1/code/tests').exists())  # what the sessions left stays as it is


if __name__ == '__main__':
    unittest.main()
