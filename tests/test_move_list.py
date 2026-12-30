"""R-32, T-100: `moves` lists, before files are moved, the old and new addresses, the lines to change, those a person must
look at and the branches that touch the files (S-717 to S-724 and S-850 to S-861 in docs/wiki/sdd-roadmap.md)."""
import contextlib
import io
import json
import subprocess
import time

from two_trees import TwoTrees, wiki

GAIN = 'built apart: it becomes its own wheel'
AGREED = {'areas': [{'name': 'client', 'path': 'client', 'holds': 'what others import', 'public': True}]}


class Moves(TwoTrees):
    def moves(self, files, moves, target=None, **said):
        """What `moves` says of a project: `moves` is {old address: new address}."""
        self.tree('now', files)
        if any(name.startswith('.github') for name in files):
            self.git('init', '-q')  # without Git nobody knows which files below .github are the project's
        return self.asked(moves, target, **said)

    def asked(self, moves, target=None, wrong=False, **said):
        plan, output = self.root / 'plan.json', io.StringIO()
        plan.write_text(json.dumps({'gain': GAIN, 'moves': [{'from': old, 'to': new} for old, new in moves.items()], **said}))
        with contextlib.redirect_stdout(output):
            self.code = wiki.main(['moves', '--root', str(self.root / 'now'), '--plan', str(plan), *(['--target', target] if target else [])])
        said = json.loads(output.getvalue())
        self.assertEqual(said.get('error'), said['error'] if wrong else None)
        return said

    def lines(self, said, part):
        return [(one['path'], one['line']) for one in said[part]]

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.root / 'now'), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'core.autocrlf=false', *args],
                       check=True, capture_output=True)

    def test_a_move_list_names_old_and_new_addresses(self):
        files = {f'app/pay/m{n}.py': 'x = 1\n' for n in range(8)}
        users = {'app/main.py': 'import os\nfrom app.pay import m0\nimport app.pay.m1\n', 'app/__init__.py': '', 'web/a.ts': "import { x } from './b'\n", 'web/b.ts': 'export const x = 1\n'}
        said = self.moves({**files, **users}, {**{f'app/pay/m{n}.py': f'app/pay/in/m{n}.py' for n in range(8)}, 'web/b.ts': 'web/in/b.ts'})
        self.assertEqual([(one['from'], one['to'], one['references']) for one in said['moves']],
                         [*((f'app/pay/m{n}.py', f'app/pay/in/m{n}.py', int(n < 2)) for n in range(8)), ('web/b.ts', 'web/in/b.ts', 1)])
        self.assertEqual(self.lines(said, 'to_change'), [('app/main.py', 2), ('app/main.py', 3), ('web/a.ts', 1)])
        self.assertEqual((said['to_change'][0]['leads_to'], said['gain'], said['problems'], self.code), ('app/pay/m0.py', GAIN, [], 0))
        there = {path.relative_to(self.root / 'now').as_posix(): path.read_bytes() for path in (self.root / 'now').rglob('*') if path.is_file()}
        self.assertEqual({name: content.encode() for name, content in {**files, **users}.items()}, {name: there[name] for name in {**files, **users}})
        self.assertEqual(len(there), len(files) + len(users) + 1)

    def test_nothing_is_cut_off(self):
        files = {f'app/m{n}.py': 'x = 1\n' for n in range(12)}
        said = self.moves({**files, 'main.py': ''.join(f'from app import m{n % 12}\n' for n in range(30))}, {name: 'lib/' + name for name in files})
        self.assertEqual((len(said['moves']), len(said['to_change'])), (12, 30))

    def test_what_is_not_looked_for_is_always_said(self):
        said = self.moves({'app/a.py': 'x = 1\n'}, {'app/a.py': 'app/in/a.py'})
        self.assertEqual([(one['references'], one['mentions']) for one in said['moves']], [(0, 0)])
        self.assertEqual(said['not_checked'], ['addresses put together while the program runs', 'users outside this repository', 'branches that are only on a remote'])
        self.assertNotIn('unused', json.dumps(said))

    def test_branches_that_touch_the_files(self):
        self.tree('now', {'a/x.py': 'x = 1\n', 'a/y.py': 'y = 1\n', 'b/z.py': 'z = 1\n'})
        self.git('init', '-qb', 'main')
        self.git('add', '-A')
        self.git('commit', '-qm', 'x')
        for branch, name in (('one', 'a/x.py'), ('two', 'a/y.py'), ('other', 'b/z.py'), ('merged', 'a/x.py')):
            self.git('checkout', '-qb', branch, 'main')
            (self.root / 'now' / name).write_text(branch)
            self.git('commit', '-qam', 'x')
            self.git('checkout', '-q', 'main')
        self.git('merge', '-q', '--ff-only', 'merged')
        said = self.asked({'a': 'c'}, target='main')['branches']
        self.assertEqual([(one['branch'], one['files']) for one in said['unmerged']], [('one', ['a/x.py']), ('two', ['a/y.py'])])
        self.assertIn('on this computer', said['note'])
        for target in (None, 'nowhere'):
            with self.subTest(target=target):
                said = self.asked({'a': 'c'}, target=target)['branches']
                self.assertEqual((said['status'], 'unmerged' in said), ('not_checked', False))
        self.assertEqual(self.moves({'a/x.py': 'x = 1\n'}, {'a': 'c'}, target='main')['branches']['status'], 'not_checked')

    def test_without_what_it_gains_there_is_no_list(self):
        for said in ({'gain': ''}, {'gain': '  '}, {'gain': None}):
            with self.subTest(said=said):
                found = self.moves({'a/x.py': 'x = 1\n', 'a/y.py': 'y = 1\n'}, {'a/x.py': 'a/x/x.py', 'a/y.py': 'a/y/y.py'}, **said)
                self.assertEqual(([one['kind'] for one in found['problems']], 'moves' in found, 'to_change' in found, self.code), (['gain_missing'], False, False, 1))

    def test_an_old_address_others_may_use(self):
        files = {'client/a.py': 'x = 1\n', 'core/b.py': 'x = 1\n', '.project-wiki/structure.json': json.dumps(AGREED)}
        said = self.moves(files, {'client/a.py': 'client/in/a.py', 'core/b.py': 'core/in/b.py'})
        self.assertEqual([(one['kind'], one['path']) for one in said['problems']], [('old_address_not_said', 'client/a.py')])
        self.assertEqual((len(said['moves']), self.code), (2, 1))
        said = self.moves(files, {'client/a.py': 'client/in/a.py'}, old_addresses='client/a.py imports it from the new place until 3.0')
        self.assertEqual((said['problems'], self.code), ([], 0))

    def test_an_address_as_text_is_for_a_person(self):
        files = {'core/pay.py': 'x = 1\n', 'core/__init__.py': '', 'web/src/net/pay.ts': 'export {}\n'}
        for name, text, lines in (
                ('conf/app.yaml', 'a: 1\nrun: core/pay.py\n', [2]), ('conf/app.toml', 'run = "core.pay:main"\n', [1]), ('a.txt', 'see core.pay.charge\n', [1]),
                ('.github/workflows/ci.yml', 'x\ny: ./core/pay.py --fast\n', [2]), ('a.ps1', 'py core\\pay.py\n', [1]), ('a.json', '{"a": "core\\\\pay.py"}\n', [1]),
                ('a.md', 'https://example.org/blob/main/core/pay.py#L3 and\n`core/pay.py`.\n', [1, 2]), ('b.ts', "import x from '@/net/pay'\n", [1]), ('c.txt', 'src/net/pay.js\n', [1]),
                ('d.txt', 'core/payment.py score/pay.py core/pay.pyc my.core.pay core/pay.test.ts core.payment pay\n', []), ('core/README.md', 'run pay.py\n', [1]),
                ('e.py', '# import core.pay\nname = "core.pay"\n', [1, 2]), ('web/package.json', '{"main": "./src/net/pay.ts"}\n', [1]), ('web/tsconfig.json', '{"a": "src/net/pay"}\n', [1]),
                ('f.py', 'def (:\n    from core import pay\n    import core.pay\n', [3]), ('g.txt', b'\xe9 core/pay.py\n', [1]), ('h.bin', b'\0\0 core/pay.py\n', []),
                ('i.py', 'A = ROOT / "core" / "pay.py"\nB = join(ROOT, \'core\', \'pay.py\')\nC = "core", "pays.py"\nD = (A, "core.pay", "the rest")\n', [1, 2, 4]), ('j.txt', 'net/pay.ts and\nsrc/net/pay\npay.ts\n', [1, 2])):
            with self.subTest(file=name):
                said = self.moves({**files, name: text}, {'core/pay.py': 'core/in/pay.py', 'web/src/net/pay.ts': 'web/src/in/pay.ts'})
                self.assertEqual((self.lines(said, 'to_look_at'), said['to_change']), ([(name, line) for line in lines], []))
        self.assertEqual(self.moves({**files, 'f.py': 'def (:\n'}, {'core/pay.py': 'core/in/pay.py'})['files_not_read'], 1)

    def test_the_end_of_an_address_that_others_have_too(self):
        files = {'a/net/pay.ts': '', 'b/net/pay.ts': '', 'c.txt': 'net/pay.ts\na/net/pay.ts\n'}
        self.assertEqual(self.lines(self.moves(files, {'a/net/pay.ts': 'a/pay.ts'}), 'to_look_at'), [('c.txt', 2)])
        self.assertEqual(len(self.moves(files, {'a/net/pay.ts': 'a/pay.ts', 'b/net/pay.ts': 'b/pay.ts'})['to_look_at']), 2)

    def test_a_folder_as_text(self):
        files = {'packages/core/a.py': '', 'packages/core/b/c.py': '', 'packages/other/d.py': '', 'top/e.py': ''}
        for text, listed in (('packages/core', 1), ('path: packages/core/', 1), ('packages/core/b/c.py', 1), ('packages/core2', 0), ('packages', 0), ('packages/other', 0),
                             ('top', 0), ('on top of', 0), ('top/', 1), ('top/e.py', 1), ('a/top/', 0), ('a/top/e.py', 1)):
            with self.subTest(text=text):
                said = self.moves({**files, '.github/workflows/ci.yml': text + '\n'}, {'packages/core': 'libs/core', 'top': 'libs/top'})
                self.assertEqual(len(said['to_look_at']), listed)
        self.assertEqual([(one['from'], one['to']) for one in said['moves']], [('packages/core/a.py', 'libs/core/a.py'), ('packages/core/b/c.py', 'libs/core/b/c.py'), ('top/e.py', 'libs/top/e.py')])

    def test_which_references_must_change(self):
        package = {'app/__init__.py': '', 'app/pay/__init__.py': '', 'app/pay/a.py': 'x = 1\n', 'app/pay/b.py': '', 'app/core.py': 'x = 1\n'}
        for title, files, moves, lines in (
                ('its own relative one', {'app/pay/a.py': 'from ..core import x\n'}, {'app/pay/a.py': 'app/pay/in/a.py'}, [('app/pay/a.py', 1)]),
                ('its own absolute one', {'app/pay/a.py': 'from app.core import x\n'}, {'app/pay/a.py': 'app/pay/in/a.py'}, []),
                ('two that move together', {'app/pay/b.py': 'from .a import x\n'}, {'app/pay/a.py': 'app/in/a.py', 'app/pay/b.py': 'app/in/b.py'}, []),
                ('two that part', {'app/pay/b.py': 'from .a import x\n'}, {'app/pay/a.py': 'app/in/a.py', 'app/pay/b.py': 'app/out/b.py'}, [('app/pay/b.py', 1)]),
                ('two that move together, by the whole address', {'app/pay/b.py': 'from app.pay.a import x\n'}, {'app/pay': 'app/in'}, [('app/pay/b.py', 1)]),
                ('the package itself', {'c.py': 'import app.pay\nfrom app import pay\n'}, {'app/pay': 'app/in'}, [('c.py', 1), ('c.py', 2)]),
                ('another part of the package', {'c.py': 'import app.pay\nfrom app.pay import b, a\n'}, {'app/pay/a.py': 'app/in/a.py'}, [('c.py', 2)]),
                ('from its folder', {'app/pay/b.py': 'from . import a\n'}, {'app/pay/a.py': 'app/in/a.py'}, [('app/pay/b.py', 1)]),
                ('a script', {'w/a.ts': "import './b'\nimport './c'\n", 'w/b.ts': '', 'w/c.ts': "import './b'\n"}, {'w/a.ts': 'w/in/a.ts', 'w/b.ts': 'w/in/b.ts'}, [('w/a.ts', 2), ('w/c.ts', 1)]),
                ('a folder of scripts', {'w/a.ts': "import './p'\n", 'w/p/index.ts': "import './q'\n", 'w/p/q.ts': ''}, {'w/p': 'w/r'}, [('w/a.ts', 1)]),
                ('pages', {'docs/a.md': '[a](../app/core.py#x "t") ![b](p.png)\n\n[c]: <../app/core.py>\n[d](https://example.org/app/core.py) [e](#x) [f](/app/core.py)\n', 'docs/p.png': b'\0'},
                 {'app/core.py': 'app/in/core.py', 'docs/p.png': 'docs/in/p.png'}, [('docs/a.md', 1), ('docs/a.md', 1), ('docs/a.md', 3), ('docs/a.md', 4)]),
                ('a page that moves', {'docs/a.md': '[a](b.md) [b](c%20d.md)\n', 'docs/b.md': '', 'docs/c d.md': ''}, {'docs/a.md': 'docs/in/a.md', 'docs/b.md': 'docs/in/b.md'}, [('docs/a.md', 1)])):
            with self.subTest(case=title):
                self.assertEqual(self.lines(self.moves({**package, **files}, moves), 'to_change'), lines)

    def test_a_reference_in_a_comment_is_for_a_person(self):
        said = self.moves({'w/a.ts': "// import './b'\n", 'w/b.ts': ''}, {'w/b.ts': 'w/in/b.ts'})
        self.assertEqual((self.lines(said, 'to_change'), self.lines(said, 'to_look_at')), ([], [('w/a.ts', 1)]))

    def test_new_addresses_that_clash(self):
        files = {'a/x.py': '', 'b/x.py': '', 'c/x.py': ''}
        for title, moves, problems in (('two to one', {'a/x.py': 'd/x.py', 'b/x.py': 'd/x.py'}, ['d/x.py']), ('on one that stays', {'a/x.py': 'c/x.py'}, ['c/x.py']),
                                       ('on one that goes', {'a/x.py': 'c/x.py', 'c/x.py': 'd/x.py'}, []), ('two change places', {'a/x.py': 'b/x.py', 'b/x.py': 'a/x.py'}, [])):
            with self.subTest(case=title):
                said = self.moves(files, moves)
                self.assertEqual([one['path'] for one in said['problems'] if one['kind'] == 'address_taken'], problems)

    def test_a_plan_that_cannot_be_read(self):
        for title, moves, more, word in (('nothing there', {'a/y.py': 'b/y.py'}, {}, 'a/y.py'), ('out of the project', {'a/x.py': '../x.py'}, {}, 'project root'), ('to itself', {'a/x.py': 'a/x.py'}, {}, 'a/x.py'),
                                         ('nothing to move', {}, {}, 'moves'), ('a word it does not know', {'a/x.py': 'b/x.py'}, {'why': 'x'}, 'why'), ('a folder into itself', {'a': 'a/b'}, {}, None)):
            with self.subTest(case=title):
                said = self.moves({'a/x.py': ''}, moves, wrong=word is not None, **more)
                self.assertEqual('moves' in said, word is None)
                self.assertIn(word or 'a/b/x.py', json.dumps(said))
        (self.root / 'plan.json').write_text('{')
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertNotEqual(wiki.main(['moves', '--root', str(self.root / 'now'), '--plan', str(self.root / 'plan.json')]), 0)
        self.assertFalse(json.loads(output.getvalue())['valid'])

    def test_a_large_project(self):
        files = {f'app/p{n // 100}/m{n}.py': f'from app.p{(n + 100) % 3000 // 100} import m{(n + 100) % 3000}\nX = "a/b.c"\n' * 20 for n in range(3000)}
        self.tree('now', files)
        started = time.monotonic()
        said = self.asked({'app/p3': 'lib/p3'})
        self.assertEqual((len(said['moves']), len(said['to_change'])), (100, 2000))
        self.assertLess(time.monotonic() - started, 30)
