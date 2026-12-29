"""S-745: the replay of a history says what `check` would have said of every commit."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('additions_replay', ROOT / 'evals/additions_replay.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

AGREEMENT = {'areas': [{'name': 'src', 'path': 'src', 'holds': 'code', 'new': ['*/*.py']}]}


class Replay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'project'
        self.agreement = self.root.parent / 'agreed'
        (self.agreement / '.project-wiki').mkdir(parents=True)
        (self.agreement / '.project-wiki/structure.json').write_text(json.dumps(AGREEMENT), encoding='utf-8')
        self.root.mkdir()
        self.git('init', '-q')

    def git(self, *arguments):
        return subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'commit.gpgsign=false',
                               '-c', 'core.autocrlf=false', *arguments], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, gone=(), **files):
        for name in gone:
            (self.root / name).unlink()
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8', newline='\n')
        self.git('add', '-A')
        self.git('commit', '-qm', 'x')
        return self.git('rev-parse', 'HEAD')

    def test_a_replay_says_what_check_would_have_said(self):
        self.commit(**{'src/a/one.py': 'one\n' * 9, 'README.md': 'x'})
        first = self.commit(**{'src/a/two.py': 'two\n' * 9, 'src/b/é.py': 'b\n', '.github/x.yml': 'x', 'node_modules/m/a.js': 'x'})
        second = self.commit(**{'src/three.py': 'three\n', 'tools/x.sh': 'x', 'tools/y.sh': 'y'})
        third = self.commit(gone=['src/a/one.py'], **{'src/one.py': 'one\n' * 9})  # only moved
        self.git('checkout', '-qb', 'side')
        self.commit(**{'src/four.py': 'four\n'})
        self.git('checkout', '-q', '-')
        self.git('merge', '-q', '--no-ff', '-m', 'side', 'side')
        fourth = self.git('rev-parse', 'HEAD')
        self.commit(gone=['src/a/two.py', 'src/three.py'], **{'src/c/two.py': 'two\n' * 9 + 'more\n', 'src/a/three.py': 'three\n'})
        said = replay.replay(self.root, fourth, 4, self.agreement)
        self.assertEqual((said['commits'], said['with_additions'], said['added_files']), (4, 3, 6))
        self.assertEqual([(item['commit'], item['kind'], item['folder'], item['files']) for item in said['items']],
                         [(second, 'form_not_agreed', 'src', 1), (second, 'no_area', 'tools', 2), (fourth, 'form_not_agreed', 'src', 1)])
        self.assertEqual(said['moved_later'], [{'commit': first, 'path': 'src/a/two.py', 'to': 'src/c/two.py'}])  # three.py was listed
        self.assertNotIn(third, [item['commit'] for item in said['items']])


if __name__ == '__main__':
    unittest.main()
