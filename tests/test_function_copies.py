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
                ('decorated', '@cache\n' + NET, 1), ('said to return a number', NET.replace('scale=1)', 'scale=1) -> int'), 1),
                ('all other parameters', NET.replace('scale=1)', 'scale=1, *rest)'), 0), ('the type of a parameter', NET.replace('(lines', '(lines: list'), 0), ('in a class', 'class A:\n' + ''.join('    ' + line for line in NET.splitlines(True)), 1)):
            with self.subTest(case=name):
                self.assertEqual(self.said({'b/x.py': other})['total'], total)
        cases, orders = 'def net(x):\n    match x:\n        case 1:\n            return 2\n', 'def net(x):\n    a = 1\n    b = 2\n    return x\n'
        self.cases(('a case is no statement', {'b/x.py': cases}, {'a/x.py': cases}, 0), ('in another order', {'b/x.py': orders.replace('a = 1\n    b = 2', 'b = 2\n    a = 1')}, {'a/x.py': orders}, 0),
                   ('a first call is no description', {'b/x.py': orders.replace('a = 1', 'g(1)')}, {'a/x.py': orders.replace('a = 1', 'g(2)')}, 0), ('two statements', {'b/x.py': short}, {'a/x.py': short}, 0),
                   ('three, one inside another', {'b/x.py': 'def f(x):\n    if x:\n        y = 1\n        return y\n'}, {'a/x.py': 'def f(x):\n    if x:\n        y = 1\n        return y\n'}, 1))

    def test_only_what_the_branch_added_is_listed(self):
        self.cases(('both were there', {'c/z.py': 'x = 1\n'}, {'b/x.py': SAME}, 0), ('a line above changed', {'b/x.py': 'import os\n' + SAME}, {'b/x.py': SAME}, 0),
                   ('moved to another folder', {'a/x.py': None, 'b/x.py': NET}, {}, 0), ('one of two moved', {'b/x.py': None, 'c/x.py': SAME}, {'b/x.py': SAME}, 0),
                   ('moved and written again', {'a/x.py': None, 'b/x.py': NET, 'c/x.py': NET}, {}, 1), ('taken out and written elsewhere', {'a/x.py': 'x = 1\n', 'b/x.py': NET}, {}, 0),
                   ('changed until it is the same', {'b/x.py': SAME}, {'b/x.py': NET.replace('total = 0', 'total = 1')}, 1),
                   ('a second one in a file that has it', {'b/x.py': SAME + '\n\n' + SAME}, {'b/x.py': SAME}, 1))
        self.assertEqual(self.said({'a/x.py': None, 'b/x.py': NET, 'c/x.py': NET})['items'][0]['places'], 2)

    def test_a_function_that_stood_in_two_places_before_is_not_written_a_second_time(self):
        other = NET.replace('total = 0', 'total = 1')
        old = {'b/x.py': SAME}
        self.cases(('both changed alike', {'a/x.py': other, 'b/x.py': other}, old, 0), ('changed alike and one moved', {'a/x.py': other, 'b/x.py': None, 'c/x.py': other}, old, 0),
                   ('both moved', {'a/x.py': None, 'b/x.py': None, 'c/x.py': NET, 'd/x.py': NET}, old, 0), ('made like a third', {'a/x.py': other, 'b/x.py': other}, {**old, 'c/x.py': other}, 1),
                   ('one changed', {'a/x.py': other}, old, 0))
        said = self.said({'a/x.py': other, 'b/x.py': other, 'c/x.py': other}, old)['items']
        self.assertEqual([(item['places'], item['new'], item['examples'][0]['path']) for item in said], [(3, 1, 'c/x.py')])

    def test_which_place_is_new_when_others_only_moved(self):
        for name, now, before, apart, wanted in (
                ('its folder got another name', {'a/x.py': None, 'price/x.py': NET, 'bill/tax.py': NET}, {}, (), ['bill/tax.py']),
                ('and that place is agreed', {'a/x.py': None, 'price/x.py': NET, 'bill/tax.py': NET}, {}, [{**APART, 'paths': ['price', 'web']}], ['bill/tax.py']),
                ('to another file', {'a/x.py': None, 'c/y.py': NET, 'd/y.py': NET}, {}, (), ['d/y.py']),
                ('a second one below the old one', {'b/x.py': SAME + '\n\n' + SAME}, {'b/x.py': SAME}, (), ['b/x.py'])):
            with self.subTest(case=name):
                (item,) = self.said(now, before, apart)['items']
                self.assertEqual([place['path'] for place in item['examples'] if place.get('new')], wanted)

    def test_functions_the_branch_did_not_write(self):
        close = 'class {}:\n    def close(self):\n        self.lock.acquire()\n        self.file.flush()\n        self.file.close()\n'
        more = close.format('A') + '\n\nclass B:\n    def close(self):\n        self.pool.shutdown()\n'
        elsewhere = close.format('C') + '\n\npool = None\n\n\ndef shutdown():\n    pass\n'
        self.cases(('another of its name in the file', {'d/r.py': more}, {'d/r.py': close.format('A'), 'e/p.py': elsewhere}, 0),
                   ('its file can be parsed again', {'b/x.py': SAME + 'x = 1\n'}, {'b/x.py': SAME + 'print "x"\n'}, 0),
                   ('the old one is in a file that cannot be parsed now', {'a/x.py': 'def (:\n', 'b/x.py': NET}, {'c/x.py': NET}, 1))

    def test_a_copy_is_found_however_it_came(self):
        inside = ('if a:\n    pass\nelse:\n{}', 'try:\n    import a\nexcept ImportError:\n{}', 'try:\n    pass\nfinally:\n{}', 'match a:\n  case 1:\n{}', 'with a:\n  for b in c:\n{}')
        deeper = ''.join('    ' + line for line in NET.splitlines(True))
        self.cases(('its end went', {'b/x.py': NET}, {'b/x.py': NET + '    log(total)\n'}, 1), ('the end of a line went', {'b/x.py': NET}, {'b/x.py': NET.replace('return total', 'return total + 1')}, 1),
                   ('no longer async', {'b/x.py': NET}, {'b/x.py': 'async ' + NET}, 1), ('both async', {'b/x.py': 'async ' + NET}, {'a/x.py': 'async ' + NET}, 1),
                   *((text, {'b/x.py': text.format(deeper)}, {}, 1) for text in inside), ('in a stub', {'b/x.pyi': NET}, {}, 1), ('in a window program', {'b/x.pyw': NET}, {}, 1),
                   ('tabs', {'b/x.py': 'class A:\n' + ''.join('\t' + line.replace('    ', '\t') for line in NET.splitlines(True))}, {}, 1),
                   ('a comment at the edge', {'b/x.py': 'class A:\n' + deeper.replace('    # what is paid', '# what')}, {}, 1), ('a form feed', {'b/x.py': 'q = 1\n\f' + NET}, {}, 1), ('a line that goes on to an empty one', {'b/x.py': NET.rstrip('\n') + ' \\\n\n\ny = 1\n'}, {}, 1),
                   ('or to a comment', {'b/x.py': NET.rstrip('\n') + ' \\\n# next\ny = 1\n'}, {}, 1),
                   ('a separator in a text above', {'b/x.py': 'q = "\u2028"\n' + NET}, {}, 1), ('old line ends', {'b/x.py': NET.replace('\n', '\r').encode()}, {}, 1),
                   ('a byte order mark', {'b/x.py': b'\xef\xbb\xbf' + NET.encode()}, {}, 1), ('a comment nobody can decode', {'b/x.py': NET.encode() + b'# \xe9\n'}, {}, 1),
                   ('two spaces', {'b/x.py': NET.replace('def net', 'def  net')}, {}, 1), ('a name with other letters', {'b/x.py': NET.replace('net(', 'gro\u0308\u00dfe(')}, {'a/x.py': NET.replace('net(', 'gr\u00f6\u00dfe(')}, 1))
        latin = '# coding: latin-1\ndef net(x):\n    a = 1\n    b = "{}"\n    return a, b, x\n'
        self.cases(('declared as Latin-1, other letters', {'b/x.py': latin.format('\u00e9').encode('latin-1')}, {'a/x.py': latin.format('\u00fc').encode('latin-1')}, 0),
                   ('declared as Latin-1, the same', {'b/x.py': latin.format('\u00e9').encode('latin-1')}, {'a/x.py': latin.format('\u00e9').partition('\n')[2]}, 1))

    def test_two_of_one_name_in_a_file(self):
        first, second = NET.replace('total = 0', 'total = 5'), NET.replace('total = 0', 'total = 6')
        said = self.said({'b/x.py': first + '\n\n' + second}, {'a/x.py': first, 'd/x.py': second})
        self.assertEqual([(item['places'], item['examples'][0]['line']) for item in said['items']], [(2, 1), (2, 12)])
        said = self.said({'b/x.py': NET + '\n\n' + NET})
        self.assertEqual([(item['places'], item['new']) for item in said['items']], [(3, 2)])

    def test_the_same_folder_is_no_other_place(self):
        """S-710."""
        self.cases(('two files of one folder', {'b/x.py': NET, 'b/y.py': NET}, {'a/x.py': ''}, 0), ('beside the old one', {'a/y.py': NET}, {}, 0),
                   ('a folder in the folder', {'a/b/y.py': NET}, {}, 1), ('and another function of its name elsewhere', {'a/y.py': NET}, {'c/x.py': NET.replace('total = 0', 'total = 5')}, 0), ('a new one beside one of two', {'a/y.py': NET}, {'b/x.py': SAME}, 1))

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
        folders, method = {**together, 'paths': ['a', 'b']}, '\n\nclass Z:\n    def net(self):\n        return 1\n'
        self.cases(('below the folder', {'a/x.py': other}, {'b/x.py': SAME}, 1, folders), ('taken away with its file', {'a/x.py': None}, {'b/x.py': SAME}, 1, together),
                   ('another function', {'a/x.py': NET + '\n\ndef gross():\n    pass\n'}, {'b/x.py': SAME}, 0, together), ('one more of its name', {'a/x.py': NET + method}, {'b/x.py': SAME}, 0, together),
                   ('one more file with it', {'a/n.py': NET}, {'b/x.py': SAME}, 0, folders), ('two files changed places', {'a/x.py': other, 'a/y.py': NET}, {'a/y.py': other, 'b/x.py': SAME}, 0, folders),
                   ('nobody knows what it holds now', {'a/x.py': NET + 'def (:\n'}, {'b/x.py': SAME}, 0, together), ('the other place never had it', {'a/x.py': other}, {'b/x.py': 'x = 1\n'}, 0, together),
                   ('beside a script', {'a/x.py': other}, {'a/a.ts': '1', 'b/x.py': SAME}, 1, folders))
        for ending in ('lua', 'ps1', 'dart'):  # languages `check` does not know as code
            self.cases((ending, {f'a/x.{ending}': '2'}, {f'a/x.{ending}': '1', f'b/x.{ending}': '1'}, 1, {**together, 'paths': [f'a/x.{ending}', f'b/x.{ending}']}),
                       (ending + ' taken away', {f'a/x.{ending}': None}, {f'a/x.{ending}': '1', f'b/x.{ending}': '1'}, 1, {**together, 'paths': [f'a/x.{ending}', f'b/x.{ending}']}))
        script = {'name': 'net', 'paths': ['a/x.ts', 'b/x.ts'], 'reason': 'x', 'together': True}
        self.cases(('another language goes by the file', {'a/x.ts': '1'}, {'a/x.ts': '', 'b/x.ts': ''}, 1, script), ('both files', {'a/x.ts': '1', 'b/x.ts': '1'}, {'a/x.ts': '', 'b/x.ts': ''}, 0, script))

    def test_what_is_not_compared_is_counted(self):
        """S-716."""
        said = self.said({f'b/{n}.go': 'package b\n' for n in range(3)}, {'b/old.go': ''})
        self.assertEqual((said['total'], said['files_not_compared']), (0, 3))
        self.assertIn('3', said['note'])
        self.assertEqual(self.said({'b/x.py': 'def (:\n', 'b/old.go': 'x', 'b/words.md': 'x'}, {'b/old.go': ''})['files_not_compared'], 2)

    def test_a_function_that_is_too_deep_to_compare(self):
        deep = 'def pick(x):\n    if x == 0:\n        return 0\n' + ''.join(f'    elif x == {n}:\n        return {n}\n' for n in range(1, 900))
        said = self.said({'b/x.py': deep + '\n\n' + NET}, {'a/y.py': deep})
        self.assertEqual(([item['name'] for item in said['items']], said['files_not_compared']), (['net'], 1))
        self.assertEqual(self.said({'a/y.py': deep + 'x = 1\n'}, {'a/y.py': deep, 'b/y.py': deep}, [{**APART, 'name': 'pick', 'paths': ['a/y.py', 'b/y.py'], 'together': True}])['total'], 0)

    def test_the_answer_without_a_whole_comparison(self):
        self.assertEqual([key in self.said({'b/x.py': 'x = 1\n'}) for key in ('ask', 'note')], [False, False])
        self.assertIn('1', self.said({'b/x.go': 'x'})['note'])
        self.assertEqual(self.said({'b/x.rs': 'x'})['files_not_compared'], 1)
        said = self.said({'.git': 'gitdir: nowhere\n'})
        self.assertEqual((said['status'], 'note' in said), ('incomplete', False))
        apart = {**APART, 'paths': ['a', 'c']}
        self.cases(('the start of a name is no folder', {'ab/x.py': SAME}, {}, 1, apart))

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
