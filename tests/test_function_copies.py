"""R-32, T-99: `check` lists functions a branch wrote a second time without a reason, and those that are kept apart on
purpose and of which it changed only one (S-705 to S-716 in docs/wiki/sdd-roadmap.md)."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

from two_trees import ROOT, TwoTrees, wiki

BODY = '''    """Net."""
    # what is paid
    total = 0
    for line in lines:
        total += line.net
    if total < 0:
        raise ValueError('negative')
    return total
'''
NET = 'def net(lines, scale=1):\n' + BODY
SAME = NET.replace('# what is paid', '# other words')
APART = {'name': 'net', 'paths': ['a/x.py', 'b/x.py'], 'reason': 'The law asks for two ways.'}


def agreement(*apart):
    return {'rules': [], 'areas': [], 'kept_apart': list(apart)}


class Copies(TwoTrees):
    def said(self, now, before=None, apart=()):
        return self.section(now, {'a/x.py': NET, 'README.md': '', **(before or {})}, agreement(*apart))['copies']

    def cases(self, *cases):
        for name, now, before, total, *apart in cases:
            with self.subTest(case=name):
                self.assertEqual(self.said(now, before, apart)['total'], total)

    def test_a_same_named_copy_needs_a_reason(self):
        """S-705."""
        said = self.said({'b/y.py': 'import os\n\n\n' + SAME})
        self.assertEqual((said['status'], said['total'], said['files_not_compared']), ('compared', 1, 0))
        self.assertEqual(said['items'], [{'kind': 'same_function_elsewhere', 'name': 'net', 'places': 2, 'new': 1, 'examples': [
            {'path': 'b/y.py', 'line': 4, 'new': True}, {'path': 'a/x.py', 'line': 1}]}])
        self.assertIn('kept_apart', said['ask'])

    def test_what_makes_two_functions_the_same(self):
        """S-706 to S-709."""
        short = 'def net(lines):\n    """Net."""\n    x = 1\n    return x\n'
        for name, other, total in (
                ('one number', NET.replace('total = 0', 'total = 1'), 0), ('one space in a string', NET.replace("'negative'", "'negative '"), 0),
                ('other words about it', NET.replace('"""Net."""', '"""The sum."""'), 1), ('no words about it', NET.replace('    """Net."""\n', ''), 1),
                ('another name', NET.replace('def net', 'def gross'), 0), ('another parameter', NET.replace('scale=1', 'scale=2'), 0),
                ('laid out otherwise', NET.replace('scale=1', 'scale = 1').replace('total < 0', '(total < 0)'), 1), ('async', 'async ' + NET, 0),
                ('decorated', '@cache\n' + NET, 1), ('in a class', 'class A:\n' + ''.join('    ' + line for line in NET.splitlines(True)), 1)):
            with self.subTest(case=name):
                self.assertEqual(self.said({'b/x.py': other})['total'], total)
        self.cases(('two statements', {'b/x.py': short}, {'a/x.py': short}, 0),
                   ('three, one inside another', {'b/x.py': 'def f(x):\n    if x:\n        y = 1\n        return y\n'}, {'a/x.py': 'def f(x):\n    if x:\n        y = 1\n        return y\n'}, 1))

    def test_only_what_the_branch_added_is_listed(self):
        self.cases(('both were there', {'c/z.py': 'x = 1\n'}, {'b/x.py': SAME}, 0), ('a line above changed', {'b/x.py': 'import os\n' + SAME}, {'b/x.py': SAME}, 0),
                   ('moved to another folder', {'a/x.py': None, 'b/x.py': NET}, {}, 0), ('one of two moved', {'b/x.py': None, 'c/x.py': SAME}, {'b/x.py': SAME}, 0),
                   ('moved and written again', {'a/x.py': None, 'b/x.py': NET, 'c/x.py': NET}, {}, 1), ('taken out and written elsewhere', {'a/x.py': 'x = 1\n', 'b/x.py': NET}, {}, 0),
                   ('changed until it is the same', {'b/x.py': SAME}, {'b/x.py': NET.replace('total = 0', 'total = 1')}, 1),
                   ('a second one in a file that has it', {'b/x.py': SAME + '\n\n' + SAME}, {'b/x.py': SAME}, 1))
        self.assertEqual(self.said({'a/x.py': None, 'b/x.py': NET, 'c/x.py': NET})['items'][0]['places'], 2)

    def test_the_same_folder_is_no_other_place(self):
        """S-710."""
        self.cases(('two files of one folder', {'b/x.py': NET, 'b/y.py': NET}, {'a/x.py': ''}, 0), ('beside the old one', {'a/y.py': NET}, {}, 0),
                   ('a folder in the folder', {'a/b/y.py': NET}, {}, 1), ('a new one beside one of two', {'a/y.py': NET}, {'b/x.py': SAME}, 1))

    def test_many_copies_are_one_item(self):
        """S-711."""
        said = self.said({f'n{n:02}/x.py': NET for n in range(20)}, {'a/x.py': ''})
        self.assertEqual((said['total'], said['items'][0]['places'], said['items'][0]['new']), (1, 20, 20))
        self.assertEqual(said['items'][0]['examples'], [{'path': f'n0{n}/x.py', 'line': 1, 'new': True} for n in range(3)])
        many = {f'b/m{n:02}.py': NET.replace('def net', f'def net{n:02}') for n in range(12)}
        said = self.said(many, {f'c/{name[2:]}': content for name, content in many.items()})
        self.assertEqual((said['total'], len(said['items'])), (12, 10))

    def test_a_written_reason_answers_for_the_places_it_names(self):
        """S-712 and S-713."""
        self.cases(('both named', {'b/x.py': SAME}, {}, 0, APART), ('a folder is named', {'b/x.py': SAME}, {}, 0, {**APART, 'paths': ['a', 'b']}),
                   ('another function', {'b/x.py': SAME}, {}, 1, {**APART, 'name': 'gross'}), ('only the new place is named', {'b/x.py': SAME}, {}, 0, {**APART, 'paths': ['b/x.py', 'c/x.py']}),
                   ('only the old place is named', {'b/x.py': SAME}, {}, 1, {**APART, 'paths': ['a/x.py', 'c/x.py']}), ('two reasons', {'b/x.py': SAME, 'c/x.py': SAME}, {}, 0, APART, {**APART, 'paths': ['c']}))
        third = self.said({'c/x.py': SAME}, {'b/x.py': SAME}, [APART])
        self.assertEqual((third['total'], third['items'][0]['places'], third['items'][0]['examples'][0]), (1, 3, {'path': 'c/x.py', 'line': 1, 'new': True}))

    def test_one_changed_and_the_others_not(self):
        """S-714 and S-715."""
        other, together = NET.replace('total = 0', 'total = 1'), {**APART, 'together': True}
        said = self.said({'a/x.py': other}, {'b/x.py': SAME}, [together])
        self.assertEqual((said['total'], said['items']), (1, [{'kind': 'changed_alone', 'name': 'net', 'number': 1, 'changed': ['a/x.py'], 'not_changed': ['b/x.py']}]))
        self.cases(('not asked for', {'a/x.py': other}, {'b/x.py': SAME}, 0, APART), ('both', {'a/x.py': other, 'b/x.py': other}, {'b/x.py': SAME}, 0, together),
                   ('something else in the file', {'a/x.py': NET + 'x = 1\n'}, {'b/x.py': SAME}, 0, together), ('only a comment', {'a/x.py': SAME}, {'b/x.py': SAME}, 0, together),
                   ('taken out', {'a/x.py': 'x = 1\n'}, {'b/x.py': SAME}, 1, together), ('newly written both', {'a/x.py': NET, 'b/x.py': other}, {'a/x.py': ''}, 0, together),
                   ('one newly written', {'b/x.py': other}, {}, 0, together), ('moved below the folder', {'a/x.py': None, 'a/y.py': NET}, {'b/x.py': SAME}, 0, {**together, 'paths': ['a', 'b']}))
        script = {'name': 'net', 'paths': ['a/x.ts', 'b/x.ts'], 'reason': 'x', 'together': True}
        self.cases(('another language goes by the file', {'a/x.ts': '1'}, {'a/x.ts': '', 'b/x.ts': ''}, 1, script), ('both files', {'a/x.ts': '1', 'b/x.ts': '1'}, {'a/x.ts': '', 'b/x.ts': ''}, 0, script))

    def test_what_is_not_compared_is_counted(self):
        """S-716."""
        said = self.said({f'b/{n}.go': 'package b\n' for n in range(3)}, {'b/old.go': ''})
        self.assertEqual((said['total'], said['files_not_compared']), (0, 3))
        self.assertIn('3', said['note'])
        self.assertEqual(self.said({'b/x.py': 'def (:\n', 'b/old.go': 'x', 'b/words.md': 'x'}, {'b/old.go': ''})['files_not_compared'], 2)

    def test_the_result_of_check_stays(self):
        self.said({'b/x.py': SAME})
        codes = []
        for base in ('before', 'now'):
            with contextlib.redirect_stdout(io.StringIO()):
                codes.append(wiki.main(['check', '--root', str(self.root / 'now'), '--base-root', str(self.root / base)]))
        self.assertEqual(codes[0], codes[1])

    def test_only_files_that_may_hold_a_copy_are_read(self):
        """One added function in a project of 3,000 files: those without its name are not parsed."""
        reading = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/function_copies.py'))
        files = {**{f'p{n % 50}/m{n}.py': f'def f{n}():\n    pass\n' for n in range(3000)}, 'a/x.py': NET}
        parsed, parse = [], reading['functions'].__globals__['ast'].parse

        class Reader:
            def __init__(self, held):
                self.held = held

            def read(self, name):
                return self.held[name].encode()

            def size(self, name):
                return len(self.held[name])
        with patch.object(reading['functions'].__globals__['ast'], 'parse', lambda *given, **more: parsed.append(1) or parse(*given, **more)):
            now = {**files, 'b/x.py': NET}
            said = reading['answer'](agreement(), (set(now), Reader(now)), (set(files), Reader(files)), {'.go'}, lambda folder, path: path.startswith(folder), lambda data: data.decode())
        self.assertEqual((len(said['items']), len(parsed)), (1, 3))  # two files, and the function by itself


if __name__ == '__main__':
    unittest.main()
