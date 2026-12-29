"""The plan reader moved out of wiki.py: every command answers as before, and how the helper loads its parts."""
import ast
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'project-wiki/scripts'
spec = importlib.util.spec_from_file_location('command_comparison', ROOT / 'evals/command_comparison.py')
comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)
# The last revision before the move and the one that moved the code. Later changes to an answer are not this test's.
BEFORE = '249e2cf453acf3620aa0ce937940925a0cfa4325'
AFTER = 'dab5a9814af7a4fa995b01adb19e135277327a88'


def names_of(source):
    """The names a module's own statements define."""
    return {name for node in ast.parse(source).body for name in (
        [node.name] if isinstance(node, (ast.FunctionDef, ast.ClassDef)) else
        [item.id for target in node.targets for item in ast.walk(target) if isinstance(item, ast.Name)]
        if isinstance(node, ast.Assign) else [])}


class Move(unittest.TestCase):
    def test_every_command_answers_as_before_the_move(self):
        moved = comparison.git('show', f'{AFTER}:project-wiki/scripts/wiki.py').decode('utf-8')
        self.assertNotIn('plan_sections', names_of(moved), 'AFTER does not name the revision that moved the plan reader')
        report = comparison.compare(BEFORE, AFTER, trees_wanted=('plan', 'pages', 'fixture', 'bare', None))
        self.assertGreater(report['compared'], 35)
        self.assertEqual(report['different'], [])

    def test_a_changed_answer_is_listed(self):
        def change(helper):
            path = helper / 'scripts/wiki.py'
            source = path.read_text(encoding='utf-8')
            self.assertEqual(source.count('Source-backed wiki navigation'), 1)
            path.write_text(source.replace('Source-backed wiki navigation', 'Wiki navigation'), encoding='utf-8')
        report = comparison.compare(BEFORE, BEFORE, change=change, trees_wanted=(None,))
        self.assertEqual([(row['command'], row['in']) for row in report['different']], [(['-h'], ['output'])])

    def test_wiki_py_defines_no_name_of_the_plan_reader(self):
        left, moved = (names_of((SCRIPTS / name).read_text(encoding='utf-8')) for name in ('wiki.py', 'pws/plan.py'))
        self.assertIn('declared_plan', moved)
        self.assertEqual(sorted(left & moved), [])


class Parts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        shutil.copytree(ROOT / 'evals/fixture-project', self.root / 'project')
        shutil.copytree(SCRIPTS, self.root / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
        self.assertTrue((self.root / 'scripts/pws').is_dir(), 'the helper has no pws folder')

    def run_helper(self, *line):
        env = {key: value for key, value in os.environ.items() if key != 'PYTHONDONTWRITEBYTECODE'}
        return subprocess.run([sys.executable, str(self.root / 'scripts/wiki.py'), *line], capture_output=True,
                              cwd=self.root / 'project', env={**env, 'PYTHONPATH': str(self.root / 'project')})

    def test_a_projects_own_pws_module_is_not_loaded(self):
        first = self.run_helper('check')
        for name in ('pws/__init__.py', 'pws/base.py', 'pws/plan.py', 'base.py', 'plan.py'):
            path = self.root / 'project' / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("raise SystemExit('the project ran')\n", encoding='utf-8')
        second = self.run_helper('check')
        self.assertEqual((first.returncode, first.stdout, first.stderr), (0, second.stdout, second.stderr))
        self.assertEqual(second.returncode, 0)

    def test_no_bytecode_is_written_beside_the_helper(self):
        for line in (['find', 'heartbeat'], ['check']):
            self.assertEqual(self.run_helper(*line).returncode, 0)
        self.assertEqual([str(path) for path in (self.root / 'scripts').rglob('*.pyc')], [])

    def test_the_parts_are_read_beside_a_helper_whose_files_are_links(self):
        store = self.root / 'store'
        store.mkdir()
        for number, path in enumerate(sorted((self.root / 'scripts').rglob('*.py'))):
            path.rename(store / str(number))
            try:
                path.symlink_to(store / str(number))
            except OSError:
                self.skipTest('this account may not make links')
        for line in (['find', 'heartbeat'], ['check']):
            done = self.run_helper(*line)
            self.assertEqual((done.returncode, done.stderr), (0, b''), line)

    def test_an_unforeseen_error_in_the_plan_reader_is_placed_there(self):
        with open(self.root / 'scripts/pws/plan.py', 'a', encoding='utf-8') as file:
            file.write("\n\ndef plan_sections(root, manifest):\n    raise RuntimeError('boom')\n")
        done = self.run_helper('check', '--visibility', 'public')
        self.assertEqual((done.returncode, done.stderr), (1, b''))
        report = json.loads(done.stdout)
        self.assertRegex(report.pop('raised_at'), r'^plan\.py:[0-9]+ in plan_sections$')
        self.assertEqual(report, {'valid': False, 'error_code': 'unexpected_error', 'error': 'boom', 'error_type': 'RuntimeError'})


if __name__ == '__main__':
    unittest.main()
