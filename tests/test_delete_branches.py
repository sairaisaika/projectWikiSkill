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

    def test_a_repository_without_the_checked_main_loses_nothing(self):
        # settings that make reading reach `self.remote` and pushing reach another repository
        checked, here = self.remote.as_posix(), self.git('remote', 'get-url', 'origin')
        settings = {
            'a push address': [('remote.origin.pushurl', '{other}')],
            'rewriting': [('remote.origin.url', 'short:x'), (f'url.{checked}.insteadOf', 'short:x'),
                          ('url.{other}.pushInsteadOf', 'short:x')],
            'the name of another remote': [('remote.origin.url', 'alias'), ('remote.alias.url', checked),
                                           ('remote.alias.pushurl', '{other}')],
        }
        self.git('checkout', '-q', '--orphan', 'elsewhere')
        self.commit('another history')
        for main in ('elsewhere:main', None):
            for name, pairs in settings.items():
                with self.subTest(name, main=main):
                    other = self.remote.parent / f'{len(list(self.remote.parent.iterdir()))}.git'
                    self.git('init', '-q', '--bare', '-b', 'main', str(other))
                    self.git('push', '-q', str(other), 'main:done', 'main:moved', *([main] if main else []))
                    before = self.git('ls-remote', other.as_uri())
                    pairs = [(key.format(other=other.as_posix()), value.format(other=other.as_posix()))
                             for key, value in pairs]
                    for key, value in pairs:
                        self.git('config', key, value)
                    done = self.run_list(self.listed, '--delete')
                    for key, _ in pairs:
                        self.git('config', '--unset', key)
                    self.git('config', 'remote.origin.url', here)
                    # Git does not look the address of a remote up as a name, so there is nothing to read
                    expected = (2, []) if name == 'the name of another remote' else (
                        1, ['kept done: the push failed', 'kept moved: the push failed'])
                    self.assertEqual((done.returncode, done.stdout.splitlines()), expected, done.stderr)
                    self.assertEqual(self.git('ls-remote', other.as_uri()), before)
        self.assertEqual(self.heads(), {'main', 'done', 'moved', 'kept'})

    def test_several_push_addresses_are_refused(self):
        for address in ('one', 'two'):
            self.git('remote', 'set-url', '--push', '--add', 'origin', address)
        done = self.run_list(self.listed, '--delete')
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertIn('2 push addresses', done.stderr)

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
        address = f'http://someone:{word}@127.0.0.1:1/none.git'
        del self.listed['moved']
        for options, expected in ((['--push'], (1, 'kept done: the push failed\n')), ([], (2, ''))):
            with self.subTest(options):
                self.git('remote', 'set-url', *options, 'origin', address)
                done = self.run_list(self.listed, '--delete')
                self.assertEqual((done.returncode, done.stdout), expected)
                self.assertIn('127.0.0.1', done.stderr)
                self.assertNotIn(word, done.stderr)
        self.assertIn('nothing deleted: git fetch failed', done.stderr)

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
