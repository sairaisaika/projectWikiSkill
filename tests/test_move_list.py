"""R-32, T-100: `moves` lists, before files are moved, the old and new addresses, the lines to change, those a person must
look at and the branches that touch the files (S-717 to S-724 and S-850 to S-879 in docs/wiki/sdd-roadmap.md)."""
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
            self.code = wiki.main(['moves', '--root', str(self.root / 'now'), '--plan', str(plan), *([f'--target={target}'] if target else [])])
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
        self.assertEqual(said['not_checked'], ['addresses put together while the program runs, and one name alone, such as a folder in a setting or a command',
                                               'users outside the project folder, in this repository or in others', 'branches that are only on a remote'])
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
        for number, branch in enumerate(('renames', 'apart')):
            self.git('checkout', '-q', *(('--orphan', branch) if number else ('-b', branch, 'main')))
            self.git('mv', 'a/y.py', 'z.py')
            self.git('commit', '-qm', 'x')
            self.git('checkout', '-q', 'main')
        said = self.asked({'a': 'c'}, target='main')['branches']
        self.assertEqual((said['not_compared'], said['unmerged'][1]), (['apart'], {'branch': 'renames', 'files': ['a/y.py']}))
        self.assertEqual(self.asked({'a': 'c'}, target='--output=x')['branches']['status'], 'not_checked')
        self.git('checkout', '-qb', 'adds', 'main')
        (self.root / 'now/a/new.py').write_text('')
        self.git('add', 'a/new.py')
        self.git('commit', '-qm', 'x')
        self.git('checkout', '-q', 'main')
        self.assertIn({'branch': 'adds', 'files': ['a/new.py']}, self.asked({'a': 'c'}, target='main')['branches']['unmerged'])
        plan, output = self.root / 'plan.json', io.StringIO()  # S-874: a project that is a folder of the repository
        plan.write_text(json.dumps({'gain': GAIN, 'moves': [{'from': 'x.py', 'to': 'in/x.py'}]}))
        with contextlib.redirect_stdout(output):
            wiki.main(['moves', '--root', str(self.root / 'now/a'), '--plan', str(plan), '--target', 'main'])
        self.assertEqual(json.loads(output.getvalue())['branches']['unmerged'], [{'branch': 'one', 'files': ['x.py']}])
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
                ('d.txt', 'core/payment.py score/pay.py core/pay.pyc core/pay.test.ts x_core/pay.py score.pay core.payment pay\n', []), ('core/README.md', 'run pay.py\n', [1]),
                ('e.py', '# import core.pay\nname = "core.pay"\n', [1, 2]), ('web/package.json', '{"main": "./src/net/pay.ts"}\n', [1]), ('web/tsconfig.json', '{"a": "src/net/pay"}\n', [1]),
                ('f.py', 'def (:\n    from core import pay\n    import core.pay\n', [2, 3]), ('g.txt', b'\xe9 core/pay.py\n', [1]), ('h.bin', b'\0\0 core/pay.py\n', []),
                ('i.py', 'A = ROOT / "core" / "pay.py"\nB = join(ROOT, \'core\', \'pay.py\')\nC = "core", "pays.py"\nD = (A, "core.pay", "the rest")\n', [1, 2, 4]), ('j.txt', 'net/pay.ts and\nsrc/net/pay\npay.ts\n', [1, 2])):
            with self.subTest(file=name):
                said = self.moves({**files, name: text}, {'core/pay.py': 'core/in/pay.py', 'web/src/net/pay.ts': 'web/src/in/pay.ts'})
                self.assertEqual((self.lines(said, 'to_look_at'), said['to_change']), ([(name, line) for line in lines], []))
        self.assertEqual(self.moves({**files, 'f.py': 'def (:\n'}, {'core/pay.py': 'core/in/pay.py'})['files_not_read'], 1)

    def listed(self, *cases):
        """Each case: its name, the files, the moves, the lines to change and those to look at."""
        for name, files, moves, change, look in cases:
            with self.subTest(case=name):
                said = self.moves(files, moves)
                self.assertEqual((self.lines(said, 'to_change'), self.lines(said, 'to_look_at')), (change, look))

    def test_an_import_that_still_leads_there(self):
        """S-862 and S-863: what counts is where it leads once the files lie there."""
        project = {'svc/pyproject.toml': '[tool.setuptools.packages.find]\nwhere = ["src"]\n', 'svc/src/app/__init__.py': '', 'svc/src/app/pay.py': 'x = 1\n', 'svc/tests/test_a.py': 'from app.pay import x\nimport app.pay\n'}
        self.listed(
            ('its folder of source moves with it', project, {'svc': 'services/svc'}, [], []),
            ('and only the source', project, {'svc/src': 'svc/lib'}, [], [('svc/pyproject.toml', 2)]),
            ('scripts of one folder', {'tools/a.py': 'import b\n', 'tools/b.py': ''}, {'tools': 'dev/tools'}, [], []),
            ('one of them leaves', {'tools/a.py': 'import b\n', 'tools/b.py': ''}, {'tools/a.py': 'tools/in/a.py'}, [], [('tools/a.py', 1)]),
            ('and its neighbour cannot be found', {'tools/a.py': 'import b\n', 'tools/b.py': ''}, {'tools/a.py': 'other/a.py'}, [('tools/a.py', 1)], []),
            ('one of them at the top leaves', {'a.py': 'import b\n', 'b.py': ''}, {'a.py': 'in/a.py'}, [], [('a.py', 1)]),
            ('a package that is found from the root goes deeper', {'app/__init__.py': '', 'app/a.py': 'from app.b import x\nfrom .b import x\n', 'app/b.py': ''}, {'app': 'lib/deep/app'}, [('app/a.py', 1)], []),
            ('or below a folder named src', {'app/__init__.py': '', 'app/a.py': 'from app.b import x\n', 'app/b.py': ''}, {'app': 'src/app'}, [], []),
            ('a module from the root comes beside its user', {'b.py': '', 'tools/a.py': 'import b\n', 'c.py': 'import b\n'}, {'b.py': 'tools/b.py'}, [('c.py', 1)], [('tools/a.py', 1)]),
            ('a module goes up to the root', {'b.py': '', 'tools/a.py': 'import c\n', 'tools/c.py': ''}, {'tools/c.py': 'c.py'}, [], [('tools/a.py', 1)]),
            ('a package becomes the one around it', {'app/in/__init__.py': '', 'app/a.py': 'from . import in_\nfrom .in_ import x\n', 'app/in_/__init__.py': ''}, {'app/in_/__init__.py': 'app/__init__.py'}, [('app/a.py', 1), ('app/a.py', 2)], []),
            ('a file becomes a package', {'app/__init__.py': '', 'app/pay.py': '', 'm.py': 'from app.pay import x\nfrom app import pay\n'}, {'app/pay.py': 'app/pay/__init__.py'}, [], []),
            ('a script becomes a folder', {'w/a.ts': "import './b'\n", 'w/b.ts': ''}, {'w/b.ts': 'w/b/index.ts'}, [], []),
            ('or another kind of script', {'w/a.ts': "import './b'\n", 'w/b.js': ''}, {'w/b.js': 'w/b.ts'}, [], []),
            ('a made file in the folder that moves', {'w/a.ts': "import './.next/types'\nimport './gen/client'\n"}, {'w': 'apps/w'}, [], []),
            ('a relative one that keeps its way', {'app/__init__.py': '', 'app/a.py': 'from .b import x\n', 'app/b.py': ''}, {'app': 'lib/app'}, [], []))

    def test_every_place_where_an_import_stands(self):
        """S-864 and S-865."""
        package = {'app/__init__.py': '', 'app/pay.py': 'x = 1\n', 'app/build/__init__.py': '', 'app/build/a.py': 'from ..pay import x\nfrom app.pay import x\n', '.github/scripts/a.py': 'from app import pay\n', 'a.txt': '\n'}
        self.listed(('below a folder named build, and one with a dot', package, {'app/pay.py': 'app/in/pay.py'}, [('.github/scripts/a.py', 1), ('app/build/a.py', 1), ('app/build/a.py', 2)], []),
                    ('a name Python has too', {'queue.py': '', 'n.py': 'import os\nimport queue\n', 'tools/token.py': '', 'tools/run.py': 'from token import x\n', 'other/run.py': 'import token\n'},
                     {'queue.py': 'lib/queue.py', 'tools/token.py': 'tools/in/token.py'}, [], [('n.py', 2), ('tools/run.py', 1)]))

    def test_a_line_that_says_more_than_its_link(self):
        """S-866."""
        self.listed(('a link that stays and an address', {'docs/a.md': 'Read [it](b.md), then run docs/run.sh.\n[docs/b.md](b.md)\n', 'docs/b.md': '', 'docs/run.sh': ''}, {'docs': 'guide'}, [], [('docs/a.md', 1), ('docs/a.md', 2)]),
                    ('a link that changes and an address', {'a.md': '| [pay](app/pay.py) | app/cli.py |\n', 'app/pay.py': '', 'app/cli.py': ''}, {'app/pay.py': 'lib/pay.py', 'app/cli.py': 'lib/cli.py'}, [('a.md', 1)], [('a.md', 1)]),
                    ('an import and a text', {'app/pay/__init__.py': '', 'app/pay/a.py': '', 'app/pay/b.py': 'from .a import x; P = "app/pay/a.py"\n'}, {'app/pay': 'app/in'}, [], [('app/pay/b.py', 1)]),
                    ('an import and a comment', {'w/a.ts': "import './b' // see w/b.ts\n", 'w/b.ts': ''}, {'w': 'v'}, [], [('w/a.ts', 1)]))

    def test_how_a_text_may_write_an_address(self):
        """S-867 to S-869."""
        files = {'app/pay.py': '', 'app/__init__.py': '', 'app/s p/a+b (1).csv': '', 'app/[id]/page.tsx': '', 'Dockerfile': '', 'w/b.ts': '', 'w/old/x.json': '', 'w/old/y.json': ''}
        moves = {'app/pay.py': 'lib/pay.py', 'app/s p/a+b (1).csv': 'lib/a.csv', 'app/[id]/page.tsx': 'lib/[id]/page.tsx', 'Dockerfile': 'deploy/Dockerfile', 'w/b.ts': 'w/in/b.ts', 'w/old': 'w/new'}
        for name, text, lines in (
                ('d.md', '见app/pay.py。\n运行app/pay.py即可\n入口是app.pay\n放在w/old目录\n', [1, 2, 3, 4]), ('e.json', json.dumps({'a': '字' * 9000 + '见app/pay.py，'}) + '\n', [1]),
                ('f.txt', 'app/s p/a+b (1).csv\napp/s%20p/a%2Bb%20%281%29.csv\napp/[id]/page.tsx\n', [1, 2, 3]), ('g.ps1', '\ufeffpy app/pay.py\n'.encode('utf-16-le'), [1]),
                ('h.py', 'A = Path("app") / "pay.py"\nB = os.path.join(ROOT,\n    "app",\n    "pay.py")\nC = Path("app").joinpath("pay.py")\nD = (ROOT / "app") / "pay.py"\nE = ROOT / "app" / f"pay.py"\n', [1, 3, 5, 6, 7]),
                ('i.yml', 'file: ./Dockerfile\nx: a/Dockerfile\ny: "$ROOT/Dockerfile"\nz: Dockerfile\n', [1, 3]), ('j.sh', 'X="$D/w/old${P:+:$P}"\ncd w/old$X\ncp $(PWD)/w/old:/out\n', [1, 2, 3]),
                ('w/a.test.ts', "jest.mock('./b')\nvi.mock('./b', x)\n// copied from ./b\n// not ./bc or ./b/c\n", [1, 2, 3]), ('w/A.vue', "import { x } from './b'\n", [1]),
                ('k.md', 'as in `app/pay.charge` and z.app.pay.a()\n```\nfrom app import pay\n```\n', [1, 3]), ('l.ipynb', '"from app import pay, x\\n"\n', [1])):
            with self.subTest(file=name):
                said = self.moves({**files, name: text}, moves)
                self.assertEqual((self.lines(said, 'to_look_at'), said['to_change']), ([(name, line) for line in lines], []))

    def test_a_folder_inside_one_that_moves(self):
        self.listed(('by its end', {'tests/fix/apple/a.json': '', 'tests/unit/t.py': 'D = HERE / "fix" / "apple"\nF = "fix/apple"\n', 'Makefile': 'x:\n\tdocker -v $(PWD)/fix/apple:/out\n'}, {'tests/fix': 'tests/data'}, [], [('Makefile', 2), ('tests/unit/t.py', 1), ('tests/unit/t.py', 2)]),
                    ('at the top', {'c/schema/a.json': '', 'a.sh': 'cp a "$ROOT/c/schema"\ncp a "${ROOT}/c"\ncp a https://x.org/c/\n'}, {'c': 'p/c'}, [], [('a.sh', 1), ('a.sh', 2)]))

    def test_a_folder_that_is_split(self):
        """S-870."""
        files = {'p/core/a.py': '', 'p/core/b.py': '', 'README.md': '[core](p/core/)\n[p](p)\n', 'c.yml': 'dir: p/core\n- p/core/**\n- p/\n'}
        self.listed(('all of it goes', files, {'p/core/a.py': 'p/one/a.py', 'p/core/b.py': 'p/two/b.py'}, [('README.md', 1)], [('c.yml', 1), ('c.yml', 2)]),
                    ('one file stays', files, {'p/core/a.py': 'p/one/a.py'}, [], []), ('only the first file of a package goes', {'app/__init__.py': '', 'app/a.py': '', 'a.md': '[app](app/)\n'}, {'app/__init__.py': 'lib/__init__.py'}, [], []))

    def test_links_that_are_text_and_links_of_a_page_in_html(self):
        """S-871 and S-872."""
        page = '[a](app/pay.py)\n\n```\n[a](app/pay.py)\n```\n`[a](app/pay.py)` <!--\n[a](app/pay.py) -->\n[a](app/pay.py)\n'
        self.listed(('in code or in a comment', {'app/pay.py': '', 'a.md': page}, {'app/pay.py': 'lib/pay.py'}, [('a.md', 1), ('a.md', 8)], [('a.md', 4), ('a.md', 6), ('a.md', 7)]),
                    ('of a page that moves', {'docs/a.md': '<img width="3" src="p.png">\n<a href=\'b.md#x\'>b</a>\n<a href="https://x.org/b.md">c</a>\n<source srcset="q.png 1x, p.png 2x">\n', 'docs/p.png': '', 'docs/b.md': ''}, {'docs/a.md': 'docs/in/a.md'}, [('docs/a.md', 1), ('docs/a.md', 2), ('docs/a.md', 4)], []))

    def test_what_a_moved_page_or_setting_counts_from_itself(self):
        """S-882: an address without `./` too, unless it is one from the root."""
        files = {'web/js/app.js': '', 'web/b.css': '', 'data/x.csv': ''}
        self.listed(*((name, {**files, name: text}, {name: 'web/in/' + name[4:]}, [], [(name, line) for line in lines]) for name, text, lines in (
            ('web/index.html', '<script src="js/app.js"></script>\n<a href="b.css">\n<a href="data/x.csv">\n<a href="js/none.js">\n', [1]), ('web/a.c', '#include "js/app.js"\n', [1]),
            ('web/a.md', '[a](js/app)\n', [1]))))

    def test_a_sign_before_or_behind_an_address(self):
        files = {'docs/rules.md': '', 'inc/a/b.h': '', 'inc/c.h': '', 'app/pay.py': ''}
        self.listed(('a mention, options and a version', {**files, 'CLAUDE.md': 'See @docs/rules.md.\n@./docs/rules.md\n@docs/rule.md\n', 'Makefile': 'F=-Iinc/a\nG=-Linc/ab\n', 'a.yml': 'uses: app/pay.py@v1\n'},
                     {'docs/rules.md': 'g/rules.md', 'inc/a': 'include/a', 'app/pay.py': 'lib/pay.py'}, [], [('CLAUDE.md', 1), ('CLAUDE.md', 2), ('Makefile', 1), ('a.yml', 1)]))

    def test_letters_other_than_latin_ones(self):
        files = {'文档/说明.md': '', '文档/a.md': '', '资料/图.png': '', 'n/a b/c.md': ''}
        self.listed(('written with a backslash', {**files, 't.bat': 'type 文档\\说明.md\ntype "文档\\\\说明.md"\ntype D:\\p\\文档\\a.md\ntype n\\a b\\c.md\ntype 文档\\说.md\n'},
                     {'文档': '档案', 'n': 'm'}, [], [('t.bat', line) for line in (1, 2, 3, 4, 4)]),
                    ('counted from the folder', {**files, '文档/u.yml': 'a: ./说明.md\nb: ./说.md\n'}, {'文档/说明.md': 'x/说明.md'}, [], [('文档/u.yml', 1)]),
                    ('by a file that moves', {**files, '文档/u.yml': 'a: ../资料/图.png\n'}, {'文档/u.yml': 'x/y/u.yml'}, [], [('文档/u.yml', 1)]))

    def test_a_link_to_the_root(self):
        self.listed(('of a page that goes deeper', {'docs/a.md': '[a](..)\n[a](../)\n[a](../..)\n', 'b.md': '[a](.)\n'}, {'docs/a.md': 'guide/x/a.md'}, [('docs/a.md', 1), ('docs/a.md', 2)], []))

    def test_what_the_list_leaves_out_and_cannot_read(self):
        """S-887: a submodule is named, and an error names the file it is about."""
        self.tree('now', {'vendor/own.py': '', 'other/a.txt': ''})
        self.git('init', '-q')
        self.git('init', '-q', 'vendor/sub')
        subprocess.run(['git', '-C', str(self.root / 'now/vendor/sub'), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-q', '--allow-empty', '-m', 'x'], check=True)
        self.git('add', '-A')
        self.assertIn('vendor/sub', self.asked({'vendor': 'third'})['incomplete'])
        self.assertIn('submodule', self.asked({'vendor/sub': 'third/sub'}, wrong=True)['error'])
        self.assertIn('plan', self.asked_raw('').lower())
        self.tree('now', {'a.py': '', '.project-wiki/structure.json': '{"areas": [{'})
        self.assertIn('structure.json', self.asked({'a.py': 'b.py'}, wrong=True)['error'])

    def asked_raw(self, text):
        (self.root / 'plan.json').write_text(text)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            wiki.main(['moves', '--root', str(self.root / 'now'), '--plan', str(self.root / 'plan.json')])
        return json.loads(output.getvalue())['error']

    def test_many_links_in_one_file(self):
        files = {'app/pay.py': '', 'a.md': '[a](app/pay.py)\n' * 80000, 'b.js': 'a=require("./app/x.js");\n' * 50000, 'app/x.js': '', 'c.py': 'from app.pay import x\n' * 50000}
        started = time.monotonic()
        said = self.moves(files, {'app/pay.py': 'lib/pay.py', 'app/x.js': 'lib/x.js'})
        self.assertEqual(len(said['to_change']), 180000)
        self.assertLess(time.monotonic() - started, 40)

    def test_long_lines(self):
        """S-875: a list of words, a path without an end, and text that a program wrote with escapes."""
        words = json.dumps([f'w{n}' for n in range(20000)] + ['app', 'pay.py'])
        files = {'app/pay.py': '', 'a.json': words, 'b.txt': 'app/' * 100000 + 'pay.py\n', 'c.json': json.dumps('字' * 30000 + 'app/pay.py'), 'd.md': '`' * 3 + 'a ' * 20000 + '` <!-' * 5000 + '[a](' * 5000, 'e.js': 'a.b(c)/d;' * 50000}
        started = time.monotonic()
        said = self.moves(files, {'app/pay.py': 'lib/pay.py'})
        self.assertLess(time.monotonic() - started, 15)
        self.assertEqual(self.lines(said, 'to_look_at'), [('a.json', 1), ('b.txt', 1), ('c.json', 1)])

    def test_what_a_moved_file_counts_from_its_own_place(self):
        """S-873."""
        self.listed(('Python and scripts', {'t/a.py': 'import os\nR = Path(__file__).parents[1]\n', 't/b.ts': 'const d = __dirname\nconst u = import.meta.url\n', 't/c.ts': "vi.mock('../w/theme')\n", 'w/theme.ts': '', 'd.py': '__file__\n'},
                     {'t': 'x/t'}, [], [('t/a.py', 2), ('t/b.ts', 1), ('t/b.ts', 2), ('t/c.ts', 1)]))

    def test_an_address_of_a_file_that_stays(self):
        files = {'app/pay.py': '', 'old/app/pay.py': '', 'old/app/core.py': '', 'a.md': 'run app/pay.py\nand app/core.py\n', 'a.toml': 'r = "app.pay:main"\n'}
        self.listed(('a longer one ends the same', files, {'old/app': 'third/app'}, [], [('a.md', 2)]))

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
                ('a folder goes one deeper', {'docs/a.md': '[a](./)\n[a](.)\n[a](../README.md)\n', 'README.md': '[a](docs/)\n[a](docs/a.md)\n'}, {'docs': 'docs/v1'}, [('README.md', 2), ('docs/a.md', 3)]),
                ('a page that moves', {'docs/a.md': '[a](b.md) [b](c%20d.md)\n', 'docs/b.md': '', 'docs/c d.md': ''}, {'docs/a.md': 'docs/in/a.md', 'docs/b.md': 'docs/in/b.md'}, [('docs/a.md', 1)])):
            with self.subTest(case=title):
                self.assertEqual(self.lines(self.moves({**package, **files}, moves), 'to_change'), lines)

    def test_a_reference_in_a_comment_is_for_a_person(self):
        said = self.moves({'w/a.ts': "// import './b'\n", 'w/b.ts': ''}, {'w/b.ts': 'w/in/b.ts'})
        self.assertEqual((self.lines(said, 'to_change'), self.lines(said, 'to_look_at')), ([], [('w/a.ts', 1)]))

    def test_new_addresses_that_clash(self):
        files = {'a/x.py': '', 'b/x.py': '', 'c/x.py': ''}
        for title, moves, problems in (('two to one', {'a/x.py': 'd/x.py', 'b/x.py': 'd/x.py'}, ['d/x.py']), ('on one that stays', {'a/x.py': 'c/x.py'}, ['c/x.py']),
                                       ('on one that goes', {'a/x.py': 'c/x.py', 'c/x.py': 'd/x.py'}, []), ('two change places', {'a/x.py': 'b/x.py', 'b/x.py': 'a/x.py'}, []),
                                       ('a folder is there', {'a/x.py': 'c'}, ['c']), ('only the case differs', {'a/x.py': 'c/X.py'}, ['c/X.py']), ('or that of a folder', {'a/x.py': 'C'}, ['C']), ('or of a file in the way', {'a/x.py': 'c/X.py/x.py'}, ['c/X.py/x.py']), ('below a file', {'a/x.py': 'c/x.py/x.py'}, ['c/x.py/x.py']), ('below a file that goes', {'a/x.py': 'c/x.py/x.py', 'c/x.py': 'd/x.py'}, [])):
            with self.subTest(case=title):
                said = self.moves(files, moves)
                self.assertEqual([one['path'] for one in said['problems'] if one['kind'] == 'address_taken'], problems)

    def test_an_address_that_git_leaves_out_is_taken(self):
        self.tree('now', {'.gitignore': 'local.py\n', 'local.py': '', 'a/x.py': ''})
        self.git('init', '-q')
        self.assertEqual(self.asked({'a/x.py': 'local.py'})['problems'], [{'kind': 'address_taken', 'path': 'local.py'}])
        self.assertEqual(self.asked({'a/x.py': 'a/X.py'})['problems'], [])

    def test_a_folder_that_packages_start_from(self):
        """S-880 and S-881: every import holds, but the setting must name the new folder."""
        package = {'app/__init__.py': '', 'app/pay.py': 'x = 1\n'}
        users = {'tests/test_t.py': 'from app.pay import x\nimport app.pay\n'}
        inside = {'src/' + name: text for name, text in package.items()}
        for name, text, lines in (('pytest.ini', '[pytest]\npythonpath = src\n', [2]), ('pyproject.toml', '[tool.setuptools.packages.find]\nwhere = ["src"]\n[tool.x]\nsrc = 1\ny = "src"\n', [2]),
                                  ('setup.py', 'setup(package_dir={"": "src"},\n packages=find_packages("src"))\n', [1, 2])):
            for moves, now in (({'src': 'lib'}, 'lib'), ({'src/app': 'app'}, '.'), ({'src': 'src/python'}, 'src/python')):
                with self.subTest(setting=name, moves=moves):
                    said = self.moves({**inside, **users, name: text}, moves)
                    self.assertEqual((self.lines(said, 'to_look_at'), said['to_change']), ([(name, line) for line in lines], []))
                    self.assertEqual(said['starts'], [{'from': 'src', 'to': now, 'imports': 2, 'named_in': [name]}])
        said = self.moves({**package, **users, 'pytest.ini': '[pytest]\npythonpath = .\n'}, {'app': 'src/app'})
        self.assertEqual((said['starts'], said['to_look_at'], said['to_change']), ([{'from': '.', 'to': 'src', 'imports': 2, 'named_in': ['pytest.ini']}], [], []))
        for title, files, moves in (('the setting goes too', {**{'p/' + name: text for name, text in {**inside, **users}.items()}, 'p/pytest.ini': '[pytest]\npythonpath = src\n'}, {'p': 'q/p'}),
                                    ('it names the new one already', {**inside, **users, 'pytest.ini': '[pytest]\npythonpath = src lib\n'}, {'src/app': 'lib/app'})):
            with self.subTest(case=title):
                self.assertEqual(self.moves(files, moves)['starts'], [])

    def test_a_file_goes_before_its_folder(self):
        for order in (1, -1):
            said = self.moves({'app/pay.py': '', 'app/in/x.py': '', 'app/in/y.py': '', 'a.txt': 'app/in/x.py\napp/in\napp/pay.py\n'}, dict([('app', 'lib'), ('app/in', 'deep'), ('app/in/y.py', 'y.py')][::order]))
            self.assertEqual({one['from']: one['to'] for one in said['moves']}, {'app/pay.py': 'lib/pay.py', 'app/in/x.py': 'deep/x.py', 'app/in/y.py': 'y.py'})
            self.assertEqual(self.lines(said, 'to_look_at'), [('a.txt', 1), ('a.txt', 2), ('a.txt', 3)])
            self.assertEqual(said['folders'], [{'from': 'app', 'to': 'lib', 'references': 0, 'mentions': 0}, {'from': 'app/in', 'to': 'deep', 'references': 0, 'mentions': 1}])

    def test_without_git(self):
        files = {'app/pay.py': '', '.x/a.py': 'import app.pay\n', 'node_modules/a.py': 'import app.pay\n', 'b.py': 'import app.pay\n'}
        said = self.moves(files, {'app/pay.py': 'lib/pay.py'})
        self.assertEqual((self.lines(said, 'to_change'), 'incomplete' in said), ([('b.py', 1)], True))
        self.git('init', '-q')
        said = self.asked({'app/pay.py': 'lib/pay.py'})
        self.assertEqual((self.lines(said, 'to_change'), 'incomplete' in said), ([('.x/a.py', 1), ('b.py', 1), ('node_modules/a.py', 1)], False))

    def test_which_files_are_read(self):
        old = 'app/pay.py\n'
        said = self.moves({'app/pay.py': '', 'a.txt': old + ' ' * 1900000, 'b.txt': old + ' ' * 2100000, 'c.bin': '\0' + old, 'd.txt': 'x\r' + old, 'e.txt': 'x\u2028' + old}, {'app/pay.py': 'lib/pay.py'})
        self.assertEqual((self.lines(said, 'to_look_at'), said['files_not_read']), ([('a.txt', 1), ('d.txt', 2), ('e.txt', 1)], 1))

    def test_how_a_page_may_write_a_link(self):
        files = {'docs/b.md': '', 'docs/c (1).md': '', 'docs/d e.md': '', 'root.md': ''}
        page = '[a](b.md?x=1#y)\n[a](c%20(1).md)\n[a](<d e.md>)\n[a]: b.md\n[a](/root.md)\n[a](/docs/b.md)\n[a](#x) [b](?x) [c](https://b.md)\n'
        for name in ('docs/a.md', 'docs/a.markdown', 'docs/a.mdx'):
            with self.subTest(page=name):
                said = self.moves({**files, name: page}, {name: 'x/in/' + name})
                self.assertEqual((self.lines(said, 'to_change'), said['to_look_at']), ([(name, line) for line in (1, 2, 3, 4)], []))

    def test_an_import_that_may_lead_to_two_files(self):
        self.listed(('two folders of source', {'p/src/pay.py': '', 'p/src/x.py': '', 'q/src/pay.py': '', 'm.py': 'import pay\n'}, {'p/src/pay.py': 'p/src/in/pay.py'}, [], [('m.py', 1)]),
                    ('one hides the other afterwards', {'w/utils/index.ts': '', 'w/help.ts': '', 'w/a.ts': "import './utils'\n"}, {'w/help.ts': 'w/utils.ts'}, [('w/a.ts', 1)], []))

    def test_a_folder_by_its_dotted_name(self):
        self.listed(('of two names', {'a/app/pay/x.py': '', 'a.toml': 'p = "app.pay"\nq = "app.payer"\nr = "z.app.pay.x:main"\n', 'b.ts': "// a/app/x.mjs a/app/x.jsx a/app/x.py\n", 'a/app/x.ts': '', 'a/app/stays.txt': ''}, {'a/app/pay': 'a/lib', 'a/app/x.ts': 'a/x.ts'}, [], [('a.toml', 1), ('a.toml', 3), ('b.ts', 1)]))

    def test_a_plan_that_cannot_be_read(self):
        for title, moves, more, word in (('nothing there', {'a/y.py': 'b/y.py'}, {}, 'a/y.py'), ('out of the project', {'a/x.py': '../x.py'}, {}, 'project root'), ('to itself', {'a/x.py': 'a/x.py'}, {}, 'a/x.py'),
                                         ('nothing to move', {}, {}, 'moves'), ('a word it does not know', {'a/x.py': 'b/x.py'}, {'why': 'x'}, 'why'), ('a folder into itself', {'a': 'a/b'}, {}, None)):
            with self.subTest(case=title):
                said = self.moves({'a/x.py': ''}, moves, wrong=word is not None, **more)
                self.assertEqual('moves' in said, word is None)
                self.assertIn(word or 'a/b/x.py', json.dumps(said))
        same, plan = {'from': 'a/x.py', 'to': 'b.py'}, self.root / 'plan.json'
        for text in ('{', '[' * 100000, json.dumps({'gain': GAIN, 'moves': [same, {**same, 'to': 'c.py'}]}), '\ufeff' + json.dumps({'gain': GAIN, 'moves': [same]})):
            with self.subTest(plan=text[:50]), contextlib.redirect_stdout(io.StringIO()) as output:
                plan.write_text(text, encoding='utf-8')
                right = text[0] == '\ufeff'
                self.assertEqual(wiki.main(['moves', '--root', str(self.root / 'now'), '--plan', str(plan)]) == 0, right)
                self.assertEqual(json.loads(output.getvalue()).get('valid'), None if right else False)

    def test_a_large_project(self):
        files = {f'app/p{n // 100}/m{n}.py': f'from app.p{(n + 100) % 3000 // 100} import m{(n + 100) % 3000}\nX = "a/b.c"\n' * 20 for n in range(3000)}
        self.tree('now', files)
        started = time.monotonic()
        said = self.asked({'app/p3': 'lib/p3'})
        self.assertEqual((len(said['moves']), len(said['to_change'])), (100, 2000))
        self.assertLess(time.monotonic() - started, 30)
