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

    def test_the_repository_that_loses_the_branches_is_the_one_that_was_checked(self):
        other = self.remote.parent / 'other.git'
        self.git('init', '-q', '--bare', '-b', 'main', str(other))
        self.git('checkout', '-q', '--orphan', 'elsewhere')
        self.commit('another history')
        # the other repository has the listed branches at the listed commits, and a main without them
        self.git('push', '-q', str(other), 'elsewhere:main', 'main:done', 'main:moved')
        self.git('remote', 'set-url', '--push', 'origin', str(other))
        done = self.run_list(self.listed, '--delete')
        self.assertEqual(done.stdout.splitlines(), ['kept done: its commit is not in main',
                                                    'kept moved: its commit is not in main'], done.stderr)
        self.git('remote', 'set-url', '--push', '--add', 'origin', str(self.remote))
        done = self.run_list(self.listed, '--delete')
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertIn('2 push addresses', done.stderr)
        for remote in (other, self.remote):
            self.assertIn('refs/heads/done', self.git('ls-remote', '--heads', str(remote)))

    def test_an_address_that_git_would_rewrite_again_is_refused(self):
        other = self.remote.parent / 'other.git'
        self.git('init', '-q', '--bare', '-b', 'main', str(other))
        self.git('push', '-q', str(other), 'main:done', 'main:moved')
        # reading and pushing the same text would reach two repositories
        self.git('config', f'url.{self.remote.as_posix()}.insteadOf', 'short:remote')
        self.git('config', f'url.{other.as_posix()}.pushInsteadOf', 'short:remote')
        self.git('remote', 'set-url', 'origin', 'first:remote')
        self.git('config', 'url.short:.pushInsteadOf', 'first:')
        done = self.run_list(self.listed, '--delete')
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertIn('rewrite', done.stderr)
        self.assertIn('refs/heads/done', self.git('ls-remote', '--heads', other.as_uri()))

    def test_a_git_failure_during_the_checks_deletes_nothing(self):
        self.move('moved')
        self.listed['moved'] = self.git('rev-parse', 'work')
        # an unreadable object: the first branch can be deleted, the check of the second fails
        broken = self.clone / '.git' / 'objects' / self.listed['moved'][:2] / self.listed['moved'][2:]
        broken.chmod(0o644)
        broken.write_bytes(b'not an object')
        done = self.run_list(self.listed, '--delete')
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertEqual(self.heads(), {'main', 'done', 'moved', 'kept'})

    def test_a_failure_does_not_print_a_password_of_the_address(self):
        word = 'made-up-word'
        self.git('remote', 'set-url', 'origin', f'http://someone:{word}@127.0.0.1:1/none.git')
        done = self.run_list(self.listed, '--delete')
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertIn('nothing deleted', done.stderr)
        self.assertNotIn(word, done.stderr)

    def test_one_refused_push_keeps_that_branch_and_the_others_go_on(self):
        hook = self.remote / 'hooks' / 'update'
        hook.parent.mkdir(exist_ok=True)
        hook.write_text('#!/bin/sh\n[ "$1" != refs/heads/done ]\n', encoding='utf-8', newline='\n')
        hook.chmod(0o755)
        done = self.run_list(self.listed, '--delete')
        self.assertEqual((done.returncode, done.stdout.splitlines()),
                         (1, ['kept done: the push failed', 'deleted moved']), done.stderr)
        hook.unlink()
        done = self.run_list(self.listed, '--delete')
        self.assertEqual(done.stdout.splitlines(), ['deleted done', 'kept moved: not on the remote'], done.stderr)


if __name__ == '__main__':
    unittest.main()
