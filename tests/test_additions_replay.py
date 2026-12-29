"""S-745: the replay of a history says what `check` would have said of every commit."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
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
        self.assertEqual((said['from'], said['until']), (first, fourth))
        self.assertEqual([item['beside'] for item in said['items']], [{'files': 0, 'folders': 2}, {'files': 1, 'folders': 1}, {'files': 2, 'folders': 2}])
        out = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'evals/additions_replay.py'), '--repository', str(self.root), '--until', fourth,
                              '--commits', '4', '--agreement', str(self.agreement)], check=True, capture_output=True, text=True, encoding='utf-8').stdout
        self.assertEqual(json.loads(out), said)

    def test_what_only_moved_and_what_moves_later(self):
        self.commit(**{'src/a/1.py': 'same', 'src/a/2.py': 'same', '.github/y.sh': 'y', 'README.md': ''})
        self.commit(gone=['src/a/1.py', 'src/a/2.py'], **{'src/b/3.py': 'same', 'src/b/4.py': 'same', 'src/b/5.py': 'same'})  # one is new
        first = self.commit(gone=['.github/y.sh'], **{'src/y.sh': 'y', 'tools/build': 'x', '.ignored': 'x', 'src/é.txt': 'x', 'src/a/x.py': 'x\n' * 9, 'src/a/z.py': 'z\n' * 9})
        self.commit(gone=['src/a/x.py', 'src/a/z.py'], **{'src/b/x.py': 'x\n' * 9, 'src/b/w.py': 'z\n' * 9})
        self.commit(gone=['src/b/x.py', 'src/b/5.py', 'tools/build'], **{'src/a/x.py': 'x\n' * 9, 'src/b/6.py': 'same'})  # back, and renamed in its folder
        self.commit(**{'tools/in/y.sh': 'new'})
        self.git('checkout', '-qb', 'side')
        self.commit(gone=['src/a/x.py'], **{'src/c/x.py': 'x\n' * 9})
        self.git('checkout', '-q', '-')
        self.git('merge', '-q', '--no-ff', '-m', 'side', 'side')
        said = replay.replay(self.root, 'HEAD', 6, self.agreement)
        self.assertEqual([(item['folder'], item['files'], item['examples']) for item in said['items']],
                         [('.', 1, ['.ignored']), ('src', 2, ['src/y.sh', 'src/é.txt']), ('tools', 1, ['tools/build']), ('tools', 1, ['tools/in/y.sh'])])
        self.assertEqual(said['added_files'], 1 + 6 + 1)
        self.assertEqual(said['moved_later'], [{'commit': first, 'path': f'src/a/{old}.py', 'to': f'src/b/{new}.py'} for old, new in (('x', 'x'), ('z', 'w'))])

    def test_what_cannot_be_replayed_is_said_in_one_line(self):
        self.commit(**{'src/a/one.py': 'one'})
        self.commit(**{'src/a/two.py': 'two'})
        self.git('checkout', '-qb', 'side')
        self.commit(**{'src/a/side.py': 'side'})
        self.git('checkout', '-q', '-')
        for repository, until, commits, agreement, said in (
                (self.root, 'HEAD', 2, self.agreement, '1 commit'), (self.root, 'HEAD', 0, self.agreement, 'at least 1'), (self.root, 'HEAD', 1, self.root, 'no agreement'),
                (self.root, 'side', 1, self.agreement, 'first-parent history of HEAD'), (self.root / 'src', 'HEAD', 1, self.agreement, 'top')):
            with self.subTest(said=said), self.assertRaisesRegex(SystemExit, said):
                replay.replay(repository, until, commits, agreement)


if __name__ == '__main__':
    unittest.main()
