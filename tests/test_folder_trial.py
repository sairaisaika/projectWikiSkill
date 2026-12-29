"""T-97: do the real folders of a project save an agent searching? The check of the trial's own tools: how a project is
mixed up, who may read it, and how answers become a verdict (S-735 to S-743, S-746 and S-747 in docs/wiki/sdd-roadmap.md)."""
import ast
import collections
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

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
                  'AGENTS.md': 'src/one holds the shop', 'docs/map.mdx': '', '.cursor/rules/a.txt': '', 'docs/notes.txt': '',
                  'py/habit_test.py': 'A = 1\n', 'py/pay_test.py': 'import habit_test\n\n\ndef test_pay():\n    pass\n',
                  'app/shop/page.tsx': '', 'app/shop/layout.tsx': '', 'src/two/+page.svelte': '', 'vite.config.ts': '', 'db/migrations/m1.ts': '',
                  **{f'src/{part}/f{part}{n}.ts': '' for part in ('one', 'two') for n in range(9)}})
        report = self.mix()
        self.assertEqual(self.listed(self.kept), [path for path in self.listed(self.root) if path not in ('src/one/a.test.ts', 'tests/b.ts', 'AGENTS.md', 'docs/map.mdx', '.cursor/rules/a.txt', 'py/pay_test.py')])
        moved = [old for old, new in report['moves'].items() if old != new]
        self.assertEqual({name(old)[0] for old in moved}, {'f'})
        self.assertEqual(len(moved), 18)

    def test_a_package_that_imports_what_now_lies_in_it(self):
        self.put({'setup.py': '', 'app/one/__init__.py': 'from app.two import b\n', 'app/two/__init__.py': '', 'app/two/b.py': 'B = 1\n', 'app/one/a.py': 'A = 1\n'})
        report = self.mix()
        self.assertEqual(report['moves']['app/two/b.py'], 'app/one/b.py')
        self.assertEqual(self.read(self.mixed, 'app/one/__init__.py'), 'from app.one import b\n')
        self.assertEqual((report['old_in_imports'], report['wrong']), (0, {}))

    def test_a_big_folder_does_not_keep_its_files(self):
        """Half of the files lie in one folder: chance alone leaves about half of them there."""
        self.put({'package.json': '{"name": "x"}\n', **{f'src/{"big" if n < 40 else "small"}/f{n}.ts': '' for n in range(80)}})
        for seed in range(5):
            with self.subTest(seed=seed):
                report = load().mix(self.root, self.kept / str(seed), self.mixed / str(seed), seed)
                self.assertEqual([old for old, new in report['moves'].items() if old == new], [])

    def test_old_places_left_in_words_are_counted(self):
        self.put({'package.json': '{"name": "x"}\n', 'a/one/same.ts': '', 'b/one/same.ts': '', 'c/two/k.ts': '', 'c/three/l.ts': '', 'read.txt': 'one/same.ts is old\n'})
        for seed in range(20):
            report = load().mix(self.root, self.kept / str(seed), self.mixed / str(seed), seed)
            if {'a/one/same.ts', 'b/one/same.ts'} & {old for old, new in report['moves'].items() if old != new}:
                break
        self.assertEqual(report['old_in_text'], 1)


class Preparing(Projects):
    def git(self, *arguments):
        return subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'commit.gpgsign=false',
                               '-c', 'core.autocrlf=false', *arguments], check=True, capture_output=True, text=True).stdout.strip()

    def test_every_question_gets_the_project_as_it_was_before_its_change(self):
        """S-751: the 2nd of 3 commits is the change, so readers get the 1st: neither what it brought nor what came later."""
        self.put({'package.json': '{"name": "x"}\n', **{f'{part}/f{part}{n}.ts': 'one\n' for part in 'abc' for n in range(4)}, 'a/index.ts': 'one\n'})
        self.git('init', '-q')
        commits = []
        for text in ('one', 'two', 'three'):
            self.put({'a/fa0.ts': text + '\n', **({} if text == 'one' else {f'c/{text}.ts': ''})})
            self.git('add', '-A')
            self.git('commit', '-qm', text)
            commits.append(self.git('rev-parse', 'HEAD'))
        questions = [{'id': 'q1', 'need': 'n', 'commit': commits[1], 'main': 'a/fa0.ts', 'others': ['b/fb0.ts']},
                     {'id': 'q2', 'need': 'n', 'commit': commits[1], 'main': 'a/index.ts', 'others': []}]
        base = self.kept.parent / 'base'
        said = load().prepare(self.root, questions, base, ('k', 'm'), 5)
        self.assertEqual({one['id']: one['asked'] for one in said}, {'q1': True, 'q2': False})
        self.assertEqual(self.read(base / 'q1/k', 'a/fa0.ts'), 'one\n')
        self.assertEqual([path for path in self.listed(base) if path.endswith(('two.ts', 'three.ts'))], [])
        moves = json.loads((base / 'q1.json').read_text(encoding='utf-8'))['moves']
        self.assertEqual(self.read(base / 'q1/m', moves['a/fa0.ts']), 'one\n')
        self.assertEqual(sorted(path.name for path in base.iterdir()), ['q1', 'q1.json', 'q2.json'])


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
        # saving, its interval, fewer misses in points, its interval
        for numbers, verdict in (((30, 12, 44, -1, -4, 2), 'useful'), ((3, -5, 10, 0, -2, 9), 'not useful'), ((10, 5, 15, 0, -2, 9), 'not useful'),
                                 ((20, -10, 45, 0, -5, 5), 'not enough evidence'), ((30, 12, 44, -6, -9, -2), 'more missed'),
                                 ((30, 12, 44, -5, -9, 0), 'useful'), ((0, -9, 9, 14, 3, 25), 'useful'), ((-1, -9, 9, 14, 3, 25), 'not enough evidence'),
                                 ((20, 0.1, 40, 0, -2, 2), 'useful'), ((20, 0, 40, 0, -2, 2), 'not enough evidence'), ((19, 1, 20, 0, -2, 2), 'not enough evidence'),
                                 ((19, 1, 19.9, 0, -2, 10), 'not enough evidence'), ((0, -5, 5, 10, 0.1, 20), 'useful'), ((0, -5, 5, 9, 1, 20), 'not enough evidence')):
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
        many = [row(f'q{n}', layout, tokens) for n in range(24) for layout, tokens in (('mixed', 100 + n), ('kept', (100 + n) * (0.6 if n % 2 else 0.8)))]
        saving, low, high = trial.estimate(many)['saving']
        self.assertTrue(20 < low < saving < high < 40, (low, saving, high))
        self.assertEqual(trial.estimate(many), trial.estimate(many))
        with self.assertRaisesRegex(ValueError, 'q9'):
            trial.estimate(rows + [row('q9', 'kept', 1)])

    def test_only_questions_whose_places_moved_are_asked(self):
        """S-749: the main place and half of all places have moved; a project of which less than 70 percent moved is not used."""
        trial = load()
        key, moved = {'main': 'a/m.py', 'others': ['a/b.py', 'a/c.py', 'a/d.py']}, {f'a/{n}.py': f'a/{n}.py' for n in 'mbcd'}
        self.assertFalse(trial.asked(key, moved | {'a/m.py': 'z/m.py'}))
        self.assertTrue(trial.asked(key, moved | {'a/m.py': 'z/m.py', 'a/c.py': 'z/c.py'}))
        self.assertFalse(trial.asked(key, moved | {'a/b.py': 'z/b.py', 'a/c.py': 'z/c.py', 'a/d.py': 'z/d.py'}))
        self.assertFalse(trial.asked(key, {'a/m.py': 'z/m.py'}))  # the others are entry files, which never move
        self.assertEqual([trial.mixed_enough({'share_moved': share}) for share in (0.69, 0.7)], [False, True])


class Sessions(unittest.TestCase):
    """What is read from the stored event stream of one reader (S-750)."""
    def stream(self, *, warm=0, path='/r/k/src/a.py', final='I looked.\n{"main": "z/m.py", "others": ["./b.py", "/r/k/z/c.py"]}', result=True):
        usage = lambda new, held: {'input_tokens': 10, 'cache_creation_input_tokens': new, 'cache_read_input_tokens': held, 'output_tokens': 1}
        call = lambda n, tool, given, use: {'type': 'assistant', 'message': {'id': f'm{n}', 'usage': use, 'content': [{'type': 'tool_use', 'name': tool, 'input': given}]}}
        events = [call(1, 'Grep', {'pattern': 'x'}, usage(6000 - warm, warm)), call(1, 'Glob', {'pattern': '*.py', 'path': 'src'}, usage(6000 - warm, warm)),
                  call(2, 'Read', {'file_path': path}, usage(2000, 6000))]
        if result:
            events.append({'type': 'result', 'is_error': False, 'result': final, 'usage': {
                'input_tokens': 20, 'cache_creation_input_tokens': 8000 - warm, 'cache_read_input_tokens': 6000 + warm, 'output_tokens': 300}})
        with tempfile.TemporaryDirectory() as folder:
            stored = Path(folder) / 's.jsonl'
            stored.write_text('\n'.join(map(json.dumps, events)) + '\nnot json\n', encoding='utf-8')
            return load().read_session(stored, '/r/k', {'src/m.py': 'z/m.py', 'src/c.py': 'z/c.py', 'b.py': 'b.py'})

    def test_every_token_counts_once_whatever_was_in_the_cache(self):
        cold, warm = self.stream(), self.stream(warm=6000)
        self.assertEqual(cold['tokens'], 8320)
        self.assertEqual(warm, cold)

    def test_the_answer_is_given_in_the_places_of_the_kept_layout(self):
        said = self.stream()
        self.assertEqual((said['main'], said['others'], said['searches'], said['reads'], said['valid']), ('src/m.py', ['b.py', 'src/c.py'], 2, 1, True))
        self.assertEqual(self.stream(final='```json\n{"main": "q.py", "others": []}\n```')['main'], 'q.py')

    def test_a_session_that_does_not_count(self):
        for name, given in (('outside', {'path': '/r/other/src/a.py'}), ('above', {'path': '../other/a.py'}), ('no answer', {'final': 'I do not know'}), ('cut off', {'result': False})):
            with self.subTest(name=name):
                self.assertFalse(self.stream(**given)['valid'])

    def test_the_reader_is_told_nothing_of_a_trial(self):
        trial = load()
        command = trial.reader('kept', {'id': 'q1', 'prompt': trial.prompt('Do this.')}, 'opus')
        words = ' '.join(command)
        self.assertNotRegex(words.lower(), r'\b(trial|test|experiment|layout|kept|mixed|shuffl\w*|benchmark)\b')
        for option in ('--safe-mode', '--strict-mcp-config', '--no-session-persistence'):
            self.assertIn(option, command)
        self.assertEqual(command[command.index('--tools') + 1], 'Read,Grep,Glob')

    def test_the_report_tells_searches_and_questions_without_a_search(self):
        trial = load()
        row = lambda question, layout, searches: {'model': 'm', 'question': question, 'layout': layout, 'main': 'a.py', 'others': [], 'tokens': 100, 'searches': searches}
        said = trial.report([row('q1', 'kept', 0), row('q1', 'mixed', 3), row('q2', 'kept', 2), row('q2', 'mixed', 1)], {q: {'main': 'a.py', 'others': []} for q in ('q1', 'q2')}, False)
        self.assertEqual([(said['models']['m'][layout]['searches'], said['models']['m'][layout]['without_a_search']) for layout in ('kept', 'mixed')], [(2, 1), (4, 0)])


if __name__ == '__main__':
    unittest.main()
