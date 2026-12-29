"""Deleting remote branches from a list the owner has read: what moved or is not merged stays."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'delete_branches.py'


class DeleteBranches(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.remote, self.clone = Path(folder.name) / 'remote.git', Path(folder.name) / 'clone'
        self.git('init', '-q', '--bare', '-b', 'main', str(self.remote), cwd=folder.name)
        self.git('clone', '-q', str(self.remote), str(self.clone), cwd=folder.name)
        self.git('checkout', '-q', '-b', 'main')
        self.commit('first')
        self.git('push', '-q', 'origin', 'main', 'main:done', 'main:moved', 'main:kept')
        self.listed = {name: self.git('rev-parse', 'main') for name in ('done', 'moved')}

    def git(self, *arguments, cwd=None):
        return subprocess.run(['git', *arguments], cwd=cwd or self.clone, check=True, capture_output=True,
                              text=True, encoding='utf-8').stdout.strip()

    def commit(self, message):
        self.git('-c', 'user.name=Example', '-c', 'user.email=author@example.invalid', '-c', 'commit.gpgsign=false',
                 'commit', '-q', '--allow-empty', '-m', message)

    def heads(self):
        return {line.split('refs/heads/')[1] for line in self.git('ls-remote', '--heads', 'origin').splitlines()}

    def run_list(self, rows, *options):
        path = self.clone.parent / 'list.tsv'
        path.write_text(''.join(f'{name}\t{commit}\n' for name, commit in rows.items()), encoding='utf-8')
        return subprocess.run([sys.executable, '-B', str(SCRIPT), str(path), *options], cwd=self.clone,
                              capture_output=True, text=True, encoding='utf-8')

    def move(self, name):
        self.git('checkout', '-q', '-b', 'work')
        self.commit('later work')
        self.git('push', '-q', 'origin', f'work:{name}')

    def test_a_branch_that_moved_is_not_deleted(self):
        self.move('moved')
        done = self.run_list(self.listed, '--delete')
        self.assertEqual(self.heads(), {'main', 'moved', 'kept'}, done.stderr)
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.splitlines(), ['deleted done', 'kept moved: its commit is not the listed one'])

    def test_a_branch_whose_commit_is_not_in_main_is_not_deleted(self):
        self.move('moved')
        self.listed['moved'] = self.git('rev-parse', 'work')
        done = self.run_list(self.listed, '--delete')
        self.assertEqual(self.heads(), {'main', 'moved', 'kept'}, done.stderr)
        self.assertIn('kept moved: its commit is not in main', done.stdout)

    def test_without_delete_it_only_says_what_it_would_do(self):
        done = self.run_list({**self.listed, 'main': self.listed['done'], 'gone': self.listed['done']})
        self.assertEqual(self.heads(), {'main', 'done', 'moved', 'kept'}, done.stderr)
        self.assertEqual(done.stdout.splitlines(), ['would delete done', 'would delete moved',
                                                    'kept main: a long-lived branch', 'kept gone: not on the remote'])


if __name__ == '__main__':
    unittest.main()
