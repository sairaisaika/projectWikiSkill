"""T-97: do the real folders of a project save an agent searching? The check of the trial's own tools: how a project is
mixed up, who may read it, and how answers become a verdict (S-735 to S-743, S-746 and S-747 in docs/wiki/sdd-roadmap.md)."""
import ast
import collections
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location('folder_trial', ROOT / 'evals/folder_trial.py')
    sys.path.insert(0, str(ROOT / 'evals'))  # as when the script is run: it uses the runner beside it
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def folder(path):
    return path.rpartition('/')[0]


def name(path):
    return path.rpartition('/')[2]


class Projects(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root, self.kept, self.mixed = (Path(temporary.name).resolve() / part for part in ('project', 'one', 'two'))

    def put(self, files):
        for path, text in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding='utf-8', newline='\n')

    def mix(self, seed=7):
        self.trial = load()
        return self.trial.mix(self.root, self.kept, self.mixed, seed)

    def listed(self, root):
        return sorted(path.relative_to(root).as_posix() for path in root.rglob('*') if path.is_file())

    def read(self, root, path):
        return (root / path).read_text(encoding='utf-8')


class Mixing(Projects):
    def test_files_change_places_only_inside_their_range(self):
        """S-735: 1,000 source files, 40 of them entry files, in 2 build ranges and 2 languages."""
        files = {'py/pyproject.toml': '[project]\nname = "p"\n', 'web/package.json': '{"name": "w"}\n'}
        for part in range(20):
            files[f'py/p{part}/__init__.py'] = files[f'web/src/w{part}/index.ts'] = ''
            files |= {f'py/p{part}/a{part}_{n}.py': f'A = {n}\n' for n in range(24)}
            files |= {f'web/src/w{part}/b{part}_{n}.ts': f'export const b = {n}\n' for n in range(24)}
        self.put(files)
        report = self.mix()
        self.assertEqual((report['files'], report['pinned'], len(report['moves'])), (1000, 40, 960))
        self.assertEqual(self.listed(self.kept), sorted(files))
        after = self.listed(self.mixed)
        count = lambda paths: collections.Counter(map(folder, paths))
        self.assertEqual(count(after), count(files))
        for old, new in report['moves'].items():
            self.assertEqual((name(old), old.split('/')[0], old.endswith('.py')), (name(new), new.split('/')[0], new.endswith('.py')))
            self.assertEqual(self.read(self.mixed, new), files[old])
        self.assertFalse([path for path in report['moves'] if name(path) in ('__init__.py', 'index.ts')])
        self.assertGreater(report['share_moved'], 0.9)
        self.assertEqual(self.trial.mix(self.root, self.kept / 'x', self.mixed / 'x', 7)['moves'], report['moves'])
        self.assertNotEqual(self.trial.mix(self.root, self.kept / 'y', self.mixed / 'y', 8)['moves'], report['moves'])

    def test_every_import_follows_its_file(self):
        """S-736: 3 imports of 1 file in Python, and the ways a TypeScript project names a file."""
        self.put({
            'pyproject.toml': '[project]\nname = "p"\n', 'app/__init__.py': '', 'app/core/__init__.py': '', 'app/web/__init__.py': '',
            'app/core/money.py': 'import json\nfrom .rates import RATE\n\n\ndef pay():\n    return RATE\n',
            'app/core/rates.py': 'RATE = 1\n', 'app/web/page.py': 'from app.core.money import pay\nimport app.core.rates\n\nX = app.core.rates.RATE\n',
            'app/web/form.py': 'from app.core import money, rates as r\nfrom ..core import money as m\n',
            'app/web/list.py': 'import missing_package\nfrom app.core.money import (\n    pay,  # the sum\n)\n',
            'lib/pyproject.toml': '', 'lib/auth/__init__.py': 'KEY = 1\n', 'lib/auth/keys.py': 'K = 1\n', 'app/core/auth.py': 'A = 1\n',
            'svc/agents/keep.py': 'K = 1\n', 'svc/agents/more.py': 'M = 1\n', 'app/web/agents.py': 'A = 1\n', 'app/web/use.py': 'from agents import keep\nfrom agents.more import M\n',
            'app/web/login.py': 'from auth import KEY\nfrom auth.keys import K\n', 'app/tool.py': 'import helper\n', 'app/helper.py': '',
            'docs/how.toml': 'See app/core/money.py and core/money.py, started as `app.core.money:pay`.\n',
            'ui/package.json': '{"name": "ui"}\n', 'ui/tsconfig.json': '{"compilerOptions": {"paths": {"@/*": ["./src/*"]}}} // paths\n',
            'ui/src/right/index.ts': '', 'ui/src/left/index.ts': "export * from '.'\n", 'ui/src/main.ts': "import { a } from './left/a'\nimport B from '@/right/b.svelte'\nimport './left/look.css'\n",
            'ui/src/left/a.ts': "import type { C } from '../right/c.js'\nexport const a = () => import('@/right/d')\n", 'ui/src/left/look.css': '',
            'ui/src/right/b.svelte': "<script>\n  import { a } from '../left/a'\n</script>\n", 'ui/src/right/c.ts': 'export type C = 1\n',
            'ui/src/right/d.ts': "export * from './c'\nimport x from 'react'\nconst parts = 'a.b'.split('.')\n", 'ui/src/left/e.ts': "import look from './look.css'\n"})
        for seed in range(12):
            with self.subTest(seed=seed):
                target = self.mixed / str(seed)
                report = load().mix(self.root, self.kept / str(seed), target, seed)
                self.assertEqual((report['unresolved_before'], report['unresolved_after'], report['old_in_imports']), (0, 0, 0))
                where = {old: report['moves'].get(old, old) for old in self.listed(self.root)}
                dotted = lambda path: where[path][:-3].removeprefix('svc/').removeprefix('lib/').replace('/', '.')
                page, form, listed = (self.read(target, where[f'app/web/{part}.py']) for part in ('page', 'form', 'list'))
                money, rates = dotted('app/core/money.py'), dotted('app/core/rates.py')
                self.assertIn(f'from {money} import pay', page)
                self.assertIn(f'import {rates}\n\nX = {rates}.RATE', page)
                self.assertIn(f'from {money} import (', listed)
                bound = {alias.asname or alias.name: f'{node.module}.{alias.name}' for node in ast.parse(form).body for alias in node.names if not node.level}
                self.assertLessEqual({'money': money, 'r': rates}.items(), bound.items(), form)
                self.assertIn('from auth import KEY\n', self.read(target, where['app/web/login.py']))
                self.assertIn('helper', self.read(target, where['app/tool.py']))
                self.assertEqual(self.read(target, 'docs/how.toml').split()[1], where['app/core/money.py'])
                self.assertIn(f'`{money}:pay`', self.read(target, 'docs/how.toml'))
                self.assertEqual(self.read(self.kept / str(seed), 'docs/how.toml'), self.read(self.root, 'docs/how.toml'))

    def test_what_is_left_out_and_what_stays(self):
        """Tests would tell the old places and documentation would be wrong about the new ones, so neither layout has them;
        framework files stay where the framework looks."""
        self.put({'package.json': '{"name": "x", "main": "src/one/start.ts"}\n', 'src/one/start.ts': '', 'src/one/a.test.ts': '', 'tests/b.ts': '',
                  'AGENTS.md': 'src/one holds the shop', 'docs/map.mdx': '', '.cursor/rules/a.txt': '', 'docs/notes.txt': '', '.oxlintrc.json': '{}', 'eslint.config.js': '',
                  'py/habit_test.py': 'A = 1\n', 'py/pay_test.py': 'import habit_test\n\n\ndef test_pay():\n    pass\n',
                  'app/shop/page.tsx': '', 'app/shop/layout.tsx': '', 'src/two/+page.svelte': '', 'vite.config.ts': '', 'db/migrations/m1.ts': '', 'src/two/route.ts': '', 'src/two/x.d.ts': '', 'src/two/loading.tsx': '',
                  'src/one/a.spec.ts': '', 'src/one/__tests__/c.ts': '', 'e2e/d.ts': '', 'py/conftest.py': '', 'py/test_it.py': '', 'src/one/b.stories.ts': '',
                  **{f'src/{part}/f{part}{n}.ts': '' for part in ('one', 'two') for n in range(9)}})
        report = self.mix()
        self.assertEqual(self.listed(self.kept), [path for path in self.listed(self.root) if path not in (
            'src/one/a.spec.ts', 'src/one/__tests__/c.ts', 'e2e/d.ts', 'py/conftest.py', 'py/test_it.py', 'src/one/b.stories.ts', 'src/one/a.test.ts', 'tests/b.ts', 'AGENTS.md', 'docs/map.mdx', '.cursor/rules/a.txt', 'py/pay_test.py', '.oxlintrc.json', 'eslint.config.js')])
        moved = [old for old, new in report['moves'].items() if old != new]
        self.assertEqual({name(old)[0] for old in report['moves']}, {'f', 'h'})
        self.assertEqual(len(moved), 18)

    @unittest.skipIf(sys.version_info < (3, 11), 'pyproject.toml is read with Python 3.11 or later')
    def test_python_is_named_from_the_roots_the_project_gives(self):
        """No file imports `worker.x`, but pyproject.toml says that names start there. A split import keeps the line ends."""
        for name, setting in (('found', '[tool.setuptools.packages.find]\nwhere = ["apps/worker"]\n'), ('tested', '[tool.pytest.ini_options]\npythonpath = [".", "./apps/worker/"]\n'),
                              ('escaped', '[tool.setuptools.packages.find]\n"\\u0077here" = ["apps/worker"]\n')):
            with self.subTest(name=name):
                self.root = self.kept.parent / name
                self.put({'pyproject.toml': setting, 'apps/worker/worker/a.py': '', 'core/b.py': '', 'core/c.py': '', 'core/__init__.py': '', 'main.py': 'from core import b, c\r\nimport os\r\n'})
                report = load().mix(self.root, self.kept / name, self.mixed / name, 3)
                moved = next(part for part in 'bc' if report['moves'][f'core/{part}.py'].startswith('apps/'))
                text = (self.mixed / name / 'main.py').read_bytes().decode()
                self.assertIn(f'from worker import {moved}\r\n', text)
                self.assertEqual(text.count('\n'), text.count('\r\n'))

    def test_without_a_reader_of_the_settings_only_a_project_that_needs_it_stops(self):
        """Python 3.10 cannot read pyproject.toml. A layout made without its import roots would differ, so there is none."""
        trial = load()
        with patch.object(trial, 'tomllib', None):
            for n, setting in enumerate(('[tool.setuptools.packages.find]\nwhere = ["lib"]\n', '[tool.pytest.ini_options]\npythonpath = "."\n',
                                         '[tool.setuptools.packages.find]\n"\\u0077here" = ["lib"]\n')):
                with self.subTest(setting=setting):
                    self.put({'pyproject.toml': setting, 'app/a.py': '', 'lib/b.py': ''})
                    with self.assertRaisesRegex(ValueError, 'pyproject.toml.*Python 3.11'):
                        trial.mix(self.root, self.kept / str(n), self.mixed / str(n), 1)
            self.put({'pyproject.toml': '[project]\nname = "p"\n'})
            self.assertEqual(trial.mix(self.root, self.kept / 'plain', self.mixed / 'plain', 1)['moves']['app/a.py'], 'lib/a.py')

    def test_half_addresses_in_comments_and_strings_follow(self):
        """A comment or the name of a log often gives only the end of an address; a web address is none."""
        code = "# as in core.pay, app.core.pay.total and app/core/pay\nimport shop\nlog = f('shop.app.core.pay')  # {x}\nurl = '/api/core/pay'\ny = core.pay(1)\n"
        self.put({'setup.py': '', 'app/core/pay.py': '', 'app/web/zip.py': '', 'app/read.py': code, 'package.json': '{}',
                  'ui/lib/i18n.ts': '', 'ui/view/chart.ts': '', 'ui/main.ts': '/* see lib/i18n */\n// lib/i18n.ts\nconst a = lib/i18n\n'})
        report = self.mix()
        self.assertEqual((report['moves']['app/core/pay.py'], report['moves']['ui/lib/i18n.ts']), ('app/web/pay.py', 'ui/view/i18n.ts'))
        self.assertEqual(self.read(self.mixed, report['moves'].get('app/read.py', 'app/read.py')), code.replace('in core.', 'in web.').replace('app.core.', 'app.web.').replace('app/core/', 'app/web/'))
        self.assertEqual(self.read(self.mixed, 'ui/main.ts'), '/* see view/i18n */\n// view/i18n.ts\nconst a = lib/i18n\n')

    def test_an_address_follows_once_when_two_files_of_one_name_change_places(self):
        """Whole addresses follow first, then their ends: the second pass must not lead the new address back."""
        self.put({'setup.py': '', 'app/core/pay.py': '', 'app/web/pay.py': '', 'main.py': '# app.core.pay, app/core/pay.py and core.pay\n'})
        report = self.mix()
        self.assertEqual((report['moves']['app/core/pay.py'], report['old_in_text']), ('app/web/pay.py', 0))
        self.assertEqual(self.read(self.mixed, 'main.py'), '# app.web.pay, app/web/pay.py and web.pay\n')

    @unittest.skipIf(sys.version_info < (3, 11), 'pyproject.toml is read with Python 3.11 or later')
    def test_the_name_of_a_folder_is_no_address_of_a_file(self):
        """apps/api and app/core are folders here, whatever files are called api.py and core.py."""
        settings = '[tool.setuptools.packages.find]\nwhere = ["apps/api", "lib"]\n# app.core and app/core, not app/core.py\n'
        self.put({'pyproject.toml': settings, 'apps/api/main.py': '', 'apps/web/api.py': '', 'apps/web/core.py': '', 'app/core/pay.py': '', 'lib/one.py': '', 'app/web/zip.py': ''})
        for seed in range(6):
            with self.subTest(seed=seed):
                load().mix(self.root, self.kept / str(seed), self.mixed / str(seed), seed)
                self.assertEqual((self.mixed / str(seed) / 'pyproject.toml').read_text(), settings)

    def test_a_file_that_looks_beside_itself_stays(self):
        """Its folder is part of what it does: moved, it would be broken code in the mixed layout only."""
        beside = {'a.py': 'ROOT = Path(__file__).parent\n', 'b.ts': 'const here = import.meta.url\n', 'c.js': 'join(__dirname, "x")\n', 'd.ts': "import.meta.glob('./*.ts')\n"}
        self.put({'package.json': '{}', **{f'one/{path}': text for path, text in beside.items()},
                  **{f'{part}/{part}{n}.{kind}': '' for part in ('one', 'two') for n in range(6) for kind in ('py', 'ts', 'js')}})
        for seed in range(4):
            report = load().mix(self.root, self.kept / str(seed), self.mixed / str(seed), seed)
            self.assertEqual(({name(old) for old in report['moves']} & set(beside), report['pinned']), (set(), 4))

    def test_a_log_named_after_its_file_has_no_name_in_either_layout(self):
        """The name is no reference: following the file would change what the program does, staying would tell the old place."""
        self.put({'setup.py': '', 'app/core/pay.py': "log = logging.getLogger('app.core.pay')\nroot = getLogger(\"shop\")\nimport os\n", 'app/web/zip.py': ''})
        report = self.mix()
        for text in (self.read(self.kept, 'app/core/pay.py'), self.read(self.mixed, report['moves']['app/core/pay.py'])):
            self.assertEqual(text, 'log = logging.getLogger(__name__)\nroot = getLogger("shop")\nimport os\n')

    def test_the_file_that_fits_most_of_an_address_is_the_one_it_names(self):
        self.put({'setup.py': '', 'app/core/pay.py': '', 'app/main.py': '# shop.app.core.pay and core.pay\n', 'lib/core/pay.py': '', 'app/web/zip.py': '', 'lib/net/tip.py': ''})
        for seed in range(30):
            report = load().mix(self.root, self.kept / str(seed), self.mixed / str(seed), seed)
            if '/core/' not in report['moves']['app/core/pay.py'] + report['moves']['lib/core/pay.py']:
                break
        now = report['moves']['app/core/pay.py'].removesuffix('.py').split('/')
        self.assertEqual((self.mixed / str(seed) / 'app/main.py').read_text(), f"# shop.{'.'.join(now)} and core.pay\n")
        self.assertEqual(report['old_in_text'], 1)

    def test_a_package_that_imports_what_now_lies_in_it(self):
        self.put({'setup.py': '', 'app/one/__init__.py': 'from app.two import b\n', 'app/two/__init__.py': '', 'app/two/b.py': 'B = 1\n', 'app/one/a.py': 'A = 1\n'})
        report = self.mix()
        self.assertEqual(report['moves']['app/two/b.py'], 'app/one/b.py')
        self.assertEqual(self.read(self.mixed, 'app/one/__init__.py'), 'from app.one import b\n')
        self.assertEqual((report['old_in_imports'], report['wrong']), (0, {}))

    def test_how_a_script_names_a_file_stays_its_way(self):
        """Two folders with one file each: they change places, so every line is known in advance."""
        lines = {"import a from './a'": "import a from '../right/a'", "import c from './a.js'": "import c from '../right/a.js'", "import d from '@/left/a?raw'": "import d from '@/right/a?raw'",
                 "import e from '#in/right/b'": "import e from '#in/left/b'", "const f = require('../right/b.ts')": "const f = require('./b.ts')"}
        self.put({'package.json': '{}', 'tsconfig.json': '{"compilerOptions": {"paths": {"@/*": ["./nowhere/*"]}}}', 'ui/tsconfig.json': '{"compilerOptions": {"paths": {"@/*": ["./*"], "#in/*": ["./*"]}}}',
                  'ui/left/a.ts': "import { b } from '../right/b'\n", 'ui/right/b.ts': '', 'ui/left/index.ts': '\n'.join(lines)})
        (self.root / 'ui/pic.bin').write_bytes(b'\xff\xfe\x00')
        report = self.mix()
        self.assertEqual(report['moves'], {'ui/left/a.ts': 'ui/right/a.ts', 'ui/right/b.ts': 'ui/left/b.ts'})
        self.assertEqual(self.read(self.mixed, 'ui/left/index.ts').splitlines(), [*lines.values()])
        self.assertEqual(self.read(self.mixed, 'ui/right/a.ts'), "import { b } from '../left/b'\n")
        self.assertEqual([(root / 'ui/pic.bin').read_bytes() for root in (self.kept, self.mixed)], [b'\xff\xfe\x00'] * 2)
        self.assertEqual((report['share_moved'], report['files']), (0.667, 3))

    def test_the_counts_can_be_other_than_nothing(self):
        """An import of a file that is not there counts before and after; one that is led astray counts as old."""
        self.put({'package.json': '{}', 'left/a.ts': "import './gone'\n", 'right/b.ts': "import '../left/a'\n"})
        report = self.mix()
        self.assertEqual((report['unresolved_before'], report['unresolved_after'], report['old_in_imports']), (1, 1, 0))
        trial = load()
        with patch.object(trial.Follow, 'quoted', lambda self, path, spec: spec):
            report = trial.mix(self.root, self.kept / 'x', self.mixed / 'x', 7)
        self.assertEqual((report['unresolved_after'], report['old_in_imports']), (2, 1))

    def test_a_big_folder_does_not_keep_its_files(self):
        """Half of the files lie in one folder: chance alone leaves about half of them there."""
        self.put({'package.json': '{"name": "x"}\n', **{f'src/{"big" if n < 40 else "small"}/f{n}.ts': '' for n in range(80)}})
        for seed in range(5):
            with self.subTest(seed=seed):
                report = load().mix(self.root, self.kept / str(seed), self.mixed / str(seed), seed)
                self.assertEqual([old for old, new in report['moves'].items() if old == new], [])

    def test_old_places_left_in_words_are_counted(self):
        self.put({'package.json': '{"name": "x"}\n', 'a/one/same.ts': '', 'b/one/same.ts': '', 'c/two/k.ts': '', 'c/three/l.ts': '', 'read.txt': 'one/same.ts is old, so is one/same\n'})
        for seed in range(20):
            report = load().mix(self.root, self.kept / str(seed), self.mixed / str(seed), seed)
            if {'a/one/same.ts', 'b/one/same.ts'} & {old for old, new in report['moves'].items() if old != new}:
                break
        self.assertEqual(report['old_in_text'], 2)


class Preparing(Projects):
    def git(self, *arguments):
        return subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'commit.gpgsign=false',
                               '-c', 'core.autocrlf=false', *arguments], check=True, capture_output=True, text=True).stdout.strip()

    def test_only_ordinary_files_inside_the_folder_are_unpacked(self):
        """The projects are other people's: a link or an address that leads out stops, in the same way on every Python and system."""
        def pack(name, kind=tarfile.REGTYPE):
            held, member = io.BytesIO(), tarfile.TarInfo(name)
            member.type, member.size, member.linkname = kind, 3 if kind == tarfile.REGTYPE else 0, '../out' if kind == tarfile.SYMTYPE else ''
            with tarfile.open(fileobj=held, mode='w') as packed:
                packed.addfile(tarfile.TarInfo('pax'), None)
                packed.addfile(member, io.BytesIO(b'a\r\n'))
            return held.getvalue()
        into = self.kept.parent / 'into'
        for name in ('a/b.py', '.env', 'app/[id]/(shop)/+page.ts', 'console/nullable.py', 'com10/x.con', 'a b/é$.py', 'COM0.py', 'lpt0', 'CON\u0130N$', 'conx/aux-1.py', 'CONIN$.txt', 'conout$ .py'):
            load().unpack(pack(name), into)
            self.assertEqual((into / name).read_bytes(), b'a\r\n')
        load().unpack(pack('empty', tarfile.DIRTYPE), into)
        for name, kind in (('link', tarfile.SYMTYPE), ('hard', tarfile.LNKTYPE), ('../out.py', tarfile.REGTYPE), ('a/../../out.py', tarfile.REGTYPE),
                           ('/out.py', tarfile.REGTYPE), ('C:/out.py', tarfile.REGTYPE), ('a\\..\\..\\out.py', tarfile.REGTYPE),
                           *((name, tarfile.REGTYPE) for name in ('NUL', 'a/nul.txt', 'con/a.py', 'Com1', 'lpt9.tar.gz', 'COM¹', 'aux .py', 'CONIN$', 'a/.. /out.py', 'out.', 'out ', 'a/out?', 'out*.py'))):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, re.escape(name)):
                load().unpack(pack(name, kind), into)
        self.assertEqual([path.name for path in into.parent.iterdir() if path.name.startswith('out')], [])

    def test_every_question_gets_the_project_as_it_was_before_its_change(self):
        """S-751: the 2nd of 3 commits is the change, so readers get the 1st: neither what it brought nor what came later."""
        self.put({'package.json': '{"name": "x"}\n', **{f'{part}/f{part}{n}.ts': 'one\n' for part in 'abc' for n in range(4)}, 'a/index.ts': 'one\n'})
        self.git('init', '-q')
        commits = []
        for text in ('one', 'two', 'three'):
            self.put({'a/fa0.ts': 'x\n' * len(commits) + text + '\n', 'b/fb0.ts': text + '\n', 'a/look.css': text, 'tests/t.ts': text, **({} if text == 'one' else {f'c/{text}.ts': ''})})
            self.git('add', '-A')
            self.git('commit', '-qm', text)
            commits.append(self.git('rev-parse', 'HEAD'))
        self.put({'a/index.ts': 'two\n'})
        self.git('add', '-A')
        self.git('commit', '-qm', 'entry')
        question = {'id': 'q1', 'repository': 'someone/project', 'need': 'n', 'commit': commits[1], 'main': 'a/fa0.ts', 'others': ['b/fb0.ts']}
        base = self.kept.parent / 'base'
        said = load().prepare(self.root.parent, [question, {**question, 'id': 'q2', 'commit': self.git('rev-parse', 'HEAD'), 'main': 'a/index.ts', 'others': []}], base, ('k', 'm'), 5)
        self.assertEqual({one['id']: one['asked'] for one in said}, {'q1': True, 'q2': False})
        trial = load()
        with patch.object(trial, 'mixed_enough', lambda report: False):
            self.assertFalse(trial.prepare(self.root.parent, [question], base.parent / 'few', ('k', 'm'), 5)[0]['asked'])
        self.assertEqual([path.name for path in (base.parent / 'few').iterdir()], ['q1.json'])
        for wrong in ({'others': []}, {'others': ['b/fb0.ts', 'b/fb1.ts']}, {'main': 'b/fb0.ts', 'others': ['a/fa0.ts']}):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, 'q1.*a/fa0.ts'):
                load().prepare(self.root.parent, [{**question, **wrong}], base.parent / 'never', ('k', 'm'), 5)
        self.assertEqual(self.read(base / 'q1/k', 'a/fa0.ts'), 'one\n')
        self.assertEqual([path for path in self.listed(base) if path.endswith(('two.ts', 'three.ts'))], [])
        moves, seed = (json.loads((base / 'q1.json').read_text(encoding='utf-8'))[part] for part in ('moves', 'seed'))
        self.assertEqual(seed, 5)
        self.assertEqual(self.read(base / 'q1/m', moves['a/fa0.ts']), 'one\n')
        self.assertEqual(sorted(path.name for path in base.iterdir()), ['q1', 'q1.json', 'q2.json'])
        self.assertEqual(len({path.stat().st_mtime for path in (base / 'q1').rglob('*') if path.is_file()}), 1, 'finding by name lists by time: it would tell the old order')


class Verdicts(unittest.TestCase):
    def test_a_project_the_reader_knows_is_not_used(self):
        """S-737."""
        trial = load()
        names = [f'src/f{n}/n{n}.py' for n in range(10)]
        right = lambda count: [{'name': f'n{n}.py', 'folder': f'src/f{n}/' if n < count else 'src'} for n in range(10)]
        self.assertEqual([trial.known(names, right(count)) for count in (0, 1, 2)],
                         [{'right': 0, 'usable': True}, {'right': 1, 'usable': True}, {'right': 2, 'usable': False}])
        self.assertTrue(trial.tells_its_folder('src/invoices/InvoiceList.tsx'))
        self.assertFalse(trial.tells_its_folder('src/billing/Total.tsx'))

    def test_the_trial_report_is_scored_as_agreed(self):
        """S-738 to S-743, S-746 and S-747, with the borders of the table 怎么下结论."""
        trial = load()
        key = {'main': 'a.py', 'others': ['b.py', 'c.py', 'd.py']}
        self.assertEqual(trial.missed(key, {'main': 'x.py', 'others': ['d.py', 'y.py']}), {'main': 1, 'others': 2, 'extra': 2, 'places': 4})
        self.assertEqual(trial.missed(key, {'main': 'b.py', 'others': ['a.py', 'c.py', 'd.py']}), {'main': 0, 'others': 0, 'extra': 0, 'places': 4})
        stop = trial.against_search({'main': 18, 'others_missed': 23, 'tokens': 574474}, {'main': 18, 'others_missed': 22, 'tokens': 704936})
        self.assertEqual(stop, {'go_on': False, 'tokens_more_percent': 23})
        self.assertTrue(trial.against_search({'main': 18, 'others_missed': 23, 'tokens': 100}, {'main': 18, 'others_missed': 23, 'tokens': 80})['go_on'])
        self.assertFalse(trial.against_search({'main': 18, 'others_missed': 23, 'tokens': 100}, {'main': 18, 'others_missed': 24, 'tokens': 80})['go_on'])
        self.assertFalse(trial.against_search({'main': 18, 'others_missed': 23, 'tokens': 100}, {'main': 17, 'others_missed': 23, 'tokens': 80})['go_on'])
        # saving, its interval, fewer misses in points, its interval
        for numbers, verdict in (((30, 12, 44, -1, -4, 2), 'useful'), ((3, -5, 10, 0, -2, 9), 'not useful'), ((10, 5, 15, 0, -2, 9), 'not useful'),
                                 ((20, -10, 45, 0, -5, 5), 'not enough evidence'), ((30, 12, 44, -6, -9, -2), 'more missed'),
                                 ((30, 12, 44, -5, -9, 0), 'useful'), ((0, -9, 9, 14, 3, 25), 'useful'), ((-1, -9, 9, 14, 3, 25), 'not enough evidence'),
                                 ((20, 0.1, 40, 0, -2, 2), 'useful'), ((20, 0, 40, 0, -2, 2), 'not enough evidence'), ((19, 1, 20, 0, -2, 2), 'not enough evidence'),
                                 ((19, 1, 19.9, 0, -2, 10), 'not enough evidence'), ((30, 12, 44, -5.1, -9, 0), 'more missed'), ((0, -5, 5, 10, 0, 20), 'not enough evidence'), ((0, -5, 5, 10, 0.1, 20), 'useful'), ((0, -5, 5, 9, 1, 20), 'not enough evidence')):
            with self.subTest(numbers=numbers):
                self.assertEqual(trial.verdict(*numbers), verdict)
        no, open_, yes, worse = 'not useful', 'not enough evidence', 'useful', 'more missed'
        for verdicts, again, said in (((no, no), False, ('premise fails', [])), ((no, open_), False, ('ask once more', [])), ((no, open_), True, ('stop', [])),
                                      ((no, yes), False, ('blind test of T-98', ['weak'])), ((yes, open_), False, ('blind test of T-98', ['strong'])),
                                      ((worse, no), False, ('premise fails', [])), ((worse, open_), False, ('ask once more', [])), ((worse, yes), True, ('blind test of T-98', ['weak']))):
            with self.subTest(verdicts=verdicts, again=again):
                self.assertEqual(trial.decide(dict(zip(('strong', 'weak'), verdicts)), again), said)

    def test_the_numbers_are_ratios_of_totals(self):
        """The example of the section 怎么下结论: 100 and 900 against 50 and 900 is 5 percent, not 25."""
        trial = load()
        row = lambda question, layout, tokens, missed=0: {'question': question, 'layout': layout, 'tokens': tokens, 'missed': missed, 'places': 4}
        rows = [row('q1', 'mixed', 100), row('q2', 'mixed', 900), row('q1', 'kept', 50), row('q2', 'kept', 900)]
        self.assertEqual(trial.estimate(rows)['saving'][0], 5)
        twice = [row('q1', 'mixed', 100, 4), row('q1', 'mixed', 300, 0), row('q1', 'kept', 100, 1)]
        self.assertEqual([trial.estimate(twice)[part] for part in ('saving', 'fewer_missed')], [(50, 50, 50), (25, 25, 25)])
        many = [row(f'q{n}', layout, *given) for n in range(24) for layout, given in (('mixed', (100 + n, n % 3)), ('kept', ((100 + n) * (0.6 if n % 2 else 0.8), n % 2)))]
        self.assertEqual(trial.estimate(many), {'saving': (30.044843, 26.661721, 33.39835), 'fewer_missed': (12.5, 4.166667, 20.833333)})  # worked out apart from this script
        self.assertEqual(trial.estimate(many), trial.estimate(many))
        with self.assertRaisesRegex(ValueError, 'q9'):
            trial.estimate(rows + [row('q9', 'kept', 1)])

    def test_the_report_puts_the_numbers_of_every_model_together(self):
        trial = load()
        key = {q: {'main': 'a.py', 'others': ['b.py']} for q in ('q1', 'q2')}
        row = lambda model, question, layout, tokens, main='a.py', others=('b.py',): {'model': model, 'question': question, 'layout': layout, 'main': main, 'others': [*others], 'tokens': tokens, 'searches': 1}
        rows = [row('strong', q, 'kept', 50) for q in key] + [row('strong', q, 'mixed', 100, others=('x.py', 'y.py')) for q in key]
        rows += [row('weak', q, 'kept', 100, main='x.py', others=()) for q in key] + [row('weak', q, 'mixed', 100, others=()) for q in key]
        said = trial.report(rows, key, False)
        strong, weak = said['models']['strong'], said['models']['weak']
        self.assertEqual((strong['saving'], strong['fewer_missed'], strong['verdict']), ((50, 50, 50), (50, 50, 50), 'useful'))
        self.assertEqual((weak['saving'], weak['fewer_missed'], weak['verdict']), ((0, 0, 0), (-50, -50, -50), 'more missed'))
        self.assertEqual(said['decision'], ('blind test of T-98', ['strong']))
        self.assertEqual(strong['mixed'], {'main': 0, 'others': 2, 'extra': 4, 'places': 4, 'tokens': 200, 'answers': 2, 'searches': 2, 'without_a_search': 0})
        unsure = [{**one, 'tokens': tokens} for one, tokens in zip([row('m', q, layout, 0) for q in key for layout in ('kept', 'mixed')], (100, 200, 200, 100))]
        self.assertEqual([trial.report(unsure, key, again)['decision'][0] for again in (False, True)], ['ask once more', 'stop'])
        for wrong, words in (([], 'no answers'), (rows + rows[:1], 'strong.*q1.*kept.*twice'), ([{**one, 'valid': False, 'tries': 3} for one in rows], 'strong.*no question')):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                trial.report(wrong, key, False)

    def test_the_names_for_the_question_whether_a_reader_knows_the_project(self):
        with tempfile.TemporaryDirectory() as root:
            for n in range(14):
                for path in (f'src/part{n}/n{n}.py', f'src/part{n}/twice.py', f'src/billing{n}/Billing{n}.py'):
                    (Path(root) / path).parent.mkdir(parents=True, exist_ok=True)
                    (Path(root) / path).write_text('')
            drawn = load().draw(Path(root), 5)
            self.assertEqual((len(drawn), len(set(drawn)), {name(path)[0] for path in drawn}), (10, 10, {'n'}))

    def test_only_questions_whose_places_moved_are_asked(self):
        """S-749: the main place and half of all places have moved; a project of which less than 70 percent moved is not used."""
        trial = load()
        key, moved = {'main': 'a/m.py', 'others': ['a/b.py', 'a/c.py', 'a/d.py']}, {f'a/{n}.py': f'a/{n}.py' for n in 'mbcd'}
        self.assertFalse(trial.asked(key, moved | {'a/m.py': 'z/m.py'}))
        self.assertTrue(trial.asked(key, moved | {'a/m.py': 'z/m.py', 'a/c.py': 'z/c.py'}))
        self.assertFalse(trial.asked(key, moved | {'a/b.py': 'z/b.py', 'a/c.py': 'z/c.py', 'a/d.py': 'z/d.py'}))
        self.assertFalse(trial.asked({**key, 'others': key['others'] + ['a/e.py']}, moved | {'a/m.py': 'z/m.py', 'a/c.py': 'z/c.py'}))
        self.assertFalse(trial.asked(key, {'a/m.py': 'z/m.py'}))  # the others are entry files, which never move
        self.assertEqual([trial.mixed_enough({'share_moved': share}) for share in (0.699, 0.7)], [False, True])


class Sessions(unittest.TestCase):
    """What is read from the stored event stream of one reader (S-750)."""
    def stream(self, *, warm=0, path='/r/k/src/a.py', more=None, error=False, final='I looked.\n{"main": "z/m.py", "others": ["./b.py", "/r/k/z/c.py"]}', result=True, folder='/r/k', told=None):
        usage = lambda new, held: {'input_tokens': 10, 'cache_creation_input_tokens': new, 'cache_read_input_tokens': held, 'output_tokens': 1}
        call = lambda n, tool, given, use: {'type': 'assistant', 'message': {'id': f'm{n}', 'usage': use, 'content': [{'type': 'tool_use', 'id': f't{n}', 'name': tool, 'input': given}]}}
        events = [call(1, 'Grep', {'pattern': 'x'}, usage(6000 - warm, warm)), call(1, 'Glob', {'pattern': '*.py', 'path': 'src'}, usage(6000 - warm, warm)),
                  call(2, 'Read', {'file_path': path}, usage(2000, 6000))]
        if more:
            events.append(call(3, *more, usage(0, 0)))
        if told:
            at, of, words = told
            events.insert(at, {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': of, 'content': words}]}})
        if result:
            events.append({'type': 'result', 'is_error': error, 'result': final, 'usage': {
                'input_tokens': 20, 'cache_creation_input_tokens': 8000 - warm, 'cache_read_input_tokens': 6000 + warm, 'output_tokens': 300}})
        with tempfile.TemporaryDirectory() as temporary:
            stored = Path(temporary) / 's.jsonl'
            stored.write_text('\n'.join(map(json.dumps, events)) + '\nnot json\n', encoding='utf-8')
            return load().read_session(stored, folder, {'src/m.py': 'z/m.py', 'src/c.py': 'z/c.py', 'b.py': 'b.py'})

    def test_every_token_counts_once_whatever_was_in_the_cache(self):
        cold, warm = self.stream(), self.stream(warm=6000)
        self.assertEqual(cold['tokens'], 8320)
        self.assertEqual(warm, cold)

    def test_the_answer_is_given_in_the_places_of_the_kept_layout(self):
        said = self.stream()
        self.assertEqual((said['main'], said['others'], said['searches'], said['reads'], said['valid']), ('src/m.py', ['b.py', 'src/c.py'], 2, 1, True))
        self.assertEqual(self.stream(final='```json\n{"main": "q.py", "others": []}\n```')['main'], 'q.py')

    def test_a_session_that_does_not_count(self):
        for name, given in (('outside', {'path': '/r/other/src/a.py'}), ('above', {'path': '../other/a.py'}), ('drive', {'path': 'C:/r/k/a.py'}),
                            ('back out', {'path': '/r/k/../m/a.py'}), ('begins alike', {'path': '/r/kk/a.py'}), ('no answer', {'final': 'I do not know'}), ('home', {'path': '~/a.py'}), ('refused', {'error': True}),
                            ('looks outside', {'more': ('Grep', {'pattern': 'x', 'path': '/r/m'})}), ('names outside', {'more': ('Glob', {'pattern': '/r/m/**/*.py'})}),
                            ('names above', {'more': ('Glob', {'pattern': '../../m/*.py', 'path': 'src'})}), ('empty main', {'final': '{"main": " ", "others": []}'}),
                            ('no others', {'final': '{"main": "a.py"}'}), ('main is no name', {'final': '{"main": 1, "others": []}'}), ('cut off', {'result': False})):
            with self.subTest(name=name):
                self.assertFalse(self.stream(**given)['valid'])

    def test_what_stays_inside_counts(self):
        for more in (('Grep', {'pattern': '../x'}), ('Glob', {'pattern': '../b/*.py', 'path': 'src'}), ('Glob', {'pattern': '/r/k/**/*.py'})):
            with self.subTest(more=more):
                self.assertTrue(self.stream(more=more)['valid'])
        self.assertEqual(self.stream(final='{"main": "b.py", "others": []} no:\n{"main": "q.py", "others": []}')['main'], 'q.py')

    def test_the_long_result_of_an_own_search_is_inside(self):
        """S-761: the host stores a long result in a file and names it in the answer to that search; only this very file is inside."""
        own = 'C:\\Users\\x\\.claude\\projects\\D--r-k-1\\s-1\\tool-results\\t1.txt'
        words = f'<persisted-output>\nOutput too large (28.1KB). Full output saved to: {own}\n\nPreview (first 2KB):\nsrc/a.py'
        for name, path, told, valid in (
                ('named by the search', own, (1, 't1', words), True),
                ('parts of the answer', own, (1, 't1', [{'type': 'text', 'text': words}]), True),
                ('named by nothing', own, None, False), ('named afterwards', own, (3, 't1', words), False),
                ('only quoted in a search', own, (1, 't1', 'src/a.py: ' + words), False),
                ('another session', own.replace('s-1', 's-2'), (1, 't1', words), False), ('another call', own.replace('t1', 't2'), (1, 't1', words), False),
                ('another layout', own.replace('k-1', 'm-1'), (1, 't1', words), False), ('up from there', own.replace('t1', '..\\t1'), (1, 't1', words), False)):
            with self.subTest(name=name):
                self.assertEqual(self.stream(path=path, folder='D:\\r\\k_1', final='{"main": "b.py", "others": []}', told=told)['valid'], valid)
        for tool, valid in (('Grep', True), ('Read', False)):
            with self.subTest(named_by=tool):
                told = (3, 't2', words) if tool == 'Read' else (3, 't1', words)
                self.assertEqual(self.stream(path='src/a.py', more=('Read', {'file_path': own}), folder='D:\\r\\k_1', final='{"main": "b.py", "others": []}', told=told)['valid'], valid)

    def test_the_first_try_that_counts_is_the_answer(self):
        with tempfile.TemporaryDirectory() as folder:
            for n, words in enumerate(('no', '{"main": "a.py", "others": []}', '{"main": "b.py", "others": []}'), 1):
                (Path(folder) / f'k__q1__r{n}.jsonl').write_text(json.dumps({'type': 'result', 'result': words, 'usage': {}}))
            said = load().tried(Path(folder), Path(folder), {'id': 'q1'}, 'k', {})
        self.assertEqual([one['main'] for one in said], ['', 'a.py'])

    def test_an_old_place_is_no_hit_in_the_mixed_layout(self):
        """A reader that answers from memory names a file that is not there; the key is written with these very places."""
        said = self.stream(final='{"main": "src/m.py", "others": ["src/c.py", "b.py"]}')
        self.assertEqual(load().missed({'main': 'src/m.py', 'others': ['src/c.py', 'b.py']}, said), {'main': 1, 'others': 1, 'extra': 2, 'places': 3})

    def test_places_on_windows(self):
        for given, valid in (('D:\\r\\k\\src\\a.py', True), ('d:/R/k/src/a.py', True), ('src\\a.py', True), ('D:/r/k/../m/src/a.py', False),
                             ('D:\\r\\m\\a.py', False), ('C:/r/k/src/a.py', False), ('/r/k/src/a.py', False), ('..\\m\\a.py', False)):
            with self.subTest(given=given):
                self.assertEqual(self.stream(path=given, folder='D:\\r\\k', final='{"main": "D:\\\\r\\\\k\\\\b.py", "others": []}')['valid'], valid)
        self.assertEqual(self.stream(path='a.py', folder='D:\\r\\k', final='{"main": "d:\\\\r\\\\k\\\\z\\\\m.py", "others": []}')['main'], 'src/m.py')

    def test_a_session_that_does_not_count_is_tried_twice_more_and_every_try_is_kept(self):
        trial, started = load(), []

        def session(command, *, cwd, stdout, **_):
            started.append((command[command.index('--model') + 1], Path(cwd).name))
            good = Path(cwd).name == 'k' or len([1 for one in started if one[1] == 'm']) >= 3
            place = 'a.py' if Path(cwd).name == 'k' else 'z/a.py'
            json.dump({'type': 'result', 'result': json.dumps({'main': place, 'others': []}) if good else 'no', 'usage': {}}, stdout)
            return subprocess.CompletedProcess(command, 0)
        with tempfile.TemporaryDirectory() as folder:
            base, out = Path(folder) / 'base', Path(folder) / 'out'
            for layout in 'km':
                (base / 'q1' / layout).mkdir(parents=True)
            (base / 'q1.json').write_text('{"moves": {"a.py": "z/a.py"}}')
            questions = [{'id': 'q1', 'need': 'n', 'main': 'a.py', 'others': []}]
            with patch('entry_style_trial.subprocess.run', session), contextlib.redirect_stdout(io.StringIO()):
                for model in ('strong', 'strong', 'weak'):  # the second run finds all done; the other model starts its own
                    trial.run(base, out, questions, ('k', 'm'), model, 2)
                self.assertEqual(collections.Counter(started), {('strong', 'k'): 1, ('strong', 'm'): 3, ('weak', 'k'): 1, ('weak', 'm'): 1})
                self.assertEqual([(row['layout'], row['tries'], row['valid'], row['main']) for row in trial.collect(base, out, questions, ('k', 'm'), 'strong')],
                                 [('kept', 1, True, 'a.py'), ('mixed', 3, True, 'a.py')])
                self.assertEqual(len(list((out / 'strong').iterdir())), 4)

    def test_half_of_the_questions_begin_with_the_mixed_layout(self):
        trial, started = load(), []

        def session(command, *, cwd, stdout, **_):
            started.append((Path(cwd).parent.name, Path(cwd).name))
            json.dump({'type': 'result', 'result': '{"main": "a.py", "others": []}', 'usage': {}}, stdout)
            return subprocess.CompletedProcess(command, 0)
        with tempfile.TemporaryDirectory() as folder, patch('entry_style_trial.subprocess.run', session), contextlib.redirect_stdout(io.StringIO()):
            base = Path(folder) / 'base'
            questions = [{'id': f'q{n}', 'need': 'n', 'main': 'a.py', 'others': []} for n in range(12)]
            for question in questions:
                (base / question['id']).mkdir(parents=True)
                (base / (question['id'] + '.json')).write_text('{"moves": {}}')
            orders = []
            for out, model in (('x', 'strong'), ('y', 'strong'), ('x', 'weak')):
                trial.run(base, Path(folder) / out, questions, ('k', 'm'), model, 1)
                orders.append(started[:])
                started.clear()
        first = [layout for _, layout in orders[0][::2]]
        self.assertEqual((first.count('k'), first.count('m')), (6, 6))
        self.assertEqual({(orders[0][at][0], *sorted((orders[0][at][1], orders[0][at + 1][1]))) for at in range(0, 24, 2)}, {(f'q{n}', 'k', 'm') for n in range(12)})
        self.assertEqual(orders[0], orders[1])
        self.assertNotEqual(orders[0], orders[2])
        self.assertNotEqual([question for question, _ in orders[0][::2]], [question['id'] for question in questions])

    def test_a_session_that_the_host_refuses_stops_the_run_and_is_no_try(self):
        trial, started = load(), []

        def session(command, *, stdout, **_):
            started.append(1)
            json.dump({'type': 'result', 'is_error': len(started) == 1, 'result': '{"main": "a.py", "others": []}', 'usage': {}}, stdout)
            return subprocess.CompletedProcess(command, 0)
        with tempfile.TemporaryDirectory() as folder, patch('entry_style_trial.subprocess.run', session), contextlib.redirect_stdout(io.StringIO()) as said:
            base, out = Path(folder) / 'base', Path(folder) / 'out'
            (base / 'q1').mkdir(parents=True)
            (base / 'q1.json').write_text('{"moves": {}}')
            questions = [{'id': 'q1', 'need': 'n', 'main': 'a.py', 'others': []}]
            self.assertEqual((trial.run(base, out, questions, ('k', 'm'), 'x', 1), len(started)), (1, 1))
            self.assertIn('refused', said.getvalue())
            self.assertEqual((trial.run(base, out, questions, ('k', 'm'), 'x', 1), len(started)), (0, 3))
            self.assertEqual([row['tries'] for row in trial.collect(base, out, questions, ('k', 'm'), 'x')], [1, 1])

    def test_a_started_session_that_breaks_off_is_a_try_and_no_record_is_written_over(self):
        """The host refuses the first session, the next three break off after their first request."""
        trial, started = load(), []

        def session(command, *, stdout, **_):
            started.append(1)
            if len(started) > 1:
                stdout.write(json.dumps({'type': 'assistant', 'message': {'model': 'm-1', 'usage': {'input_tokens': 9, 'output_tokens': 1}, 'content': []}}) + '\n')
            else:
                stdout.write(json.dumps({'type': 'assistant', 'message': {'model': '<synthetic>', 'usage': {'input_tokens': 0, 'output_tokens': 0}, 'content': []}}) + '\n')
            json.dump({'type': 'result', 'is_error': True, 'result': f'number {len(started)}', 'usage': {}}, stdout)
            return subprocess.CompletedProcess(command, 1)
        with tempfile.TemporaryDirectory() as folder, patch('entry_style_trial.subprocess.run', session), contextlib.redirect_stdout(io.StringIO()):
            base, out = Path(folder) / 'base', Path(folder) / 'out'
            (base / 'q1').mkdir(parents=True)
            (base / 'q1.json').write_text('{"moves": {}}')
            questions = [{'id': 'q1', 'need': 'n', 'main': 'a.py', 'others': []}]
            self.assertEqual([trial.run(base, out, questions, ('k',), 'x', 1) for _ in range(3)], [1, 0, 0])
            self.assertEqual(sorted(re.search(r'number \d', path.read_text()).group() for path in (out / 'x').iterdir()), [f'number {n}' for n in (1, 2, 3, 4)])
            self.assertEqual([(row['tries'], row['valid']) for row in trial.collect(base, out, questions, ('k',), 'x')], [(3, False)])

    def test_a_question_that_failed_in_one_layout_is_left_out_in_both(self):
        trial = load()
        row = lambda question, layout, valid=True: {'model': 'm', 'question': question, 'layout': layout, 'main': 'a.py', 'others': [], 'tokens': 100, 'searches': 1, 'valid': valid, 'tries': 3}
        rows = [row('q1', 'kept'), row('q1', 'mixed'), row('q2', 'kept'), row('q2', 'mixed', False)]
        key = {q: {'main': 'a.py', 'others': []} for q in ('q1', 'q2')}
        said = trial.report(rows, key, False)['models']['m']
        self.assertEqual((said['left_out'], said['kept']['answers'], said['mixed']['answers'], said['sessions_again']), (['q2'], 1, 1, 8))
        with self.assertRaisesRegex(ValueError, 'q2'):
            trial.report(rows[:2], key, False)
        with self.assertRaisesRegex(ValueError, 'q2.*run'):
            trial.report(rows[:3] + [{**rows[3], 'tries': 2}], key, False)

    def test_the_questions_of_the_trial_can_be_read(self):
        questions = json.loads((ROOT / 'evals/folder-trial-questions.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(questions), 24)
        self.assertEqual(len({question['id'] for question in questions}), len(questions))
        for question in questions:
            self.assertTrue({'id', 'repository', 'need', 'commit', 'main', 'others'} <= set(question))
            self.assertTrue(2 <= len({question['main'], *question['others']}) == 1 + len(question['others']) <= 8, question['id'])

    def test_the_reader_is_told_nothing_of_a_trial(self):
        trial = load()
        command = trial.reader('kept', {'id': 'q1', 'prompt': trial.prompt('Do this.')}, 'opus')
        words = ' '.join(command)
        self.assertNotRegex(words.lower(), r'\b(trial|test|experiment|layout|kept|mixed|shuffl\w*|benchmark)\b')
        for option in ('--safe-mode', '--strict-mcp-config', '--no-session-persistence'):
            self.assertIn(option, command)
        self.assertEqual(command[command.index('--tools') + 1], 'Read,Grep,Glob')
        self.assertRegex(words, '--allowedTools "?Read[ ,]Grep[ ,]Glob')

    def test_the_report_tells_searches_and_questions_without_a_search(self):
        trial = load()
        row = lambda question, layout, searches: {'model': 'm', 'question': question, 'layout': layout, 'main': 'a.py', 'others': [], 'tokens': 100, 'searches': searches}
        said = trial.report([row('q1', 'kept', 0), row('q1', 'mixed', 3), row('q2', 'kept', 2), row('q2', 'mixed', 1)], {q: {'main': 'a.py', 'others': []} for q in ('q1', 'q2')}, False)
        self.assertEqual([(said['models']['m'][layout]['searches'], said['models']['m'][layout]['without_a_search']) for layout in ('kept', 'mixed')], [(2, 1), (4, 0)])


if __name__ == '__main__':
    unittest.main()
