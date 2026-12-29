"""Deleting remote branches from a list the owner has read: what moved or is not merged stays."""
import os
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

    def commit(self, message, cwd=None):
        self.git('-c', 'user.name=Example', '-c', 'user.email=author@example.invalid', '-c', 'commit.gpgsign=false',
                 'commit', '-q', '--allow-empty', '-m', message, cwd=cwd)

    def heads(self, remote=None):
        """What a repository holds, read in the repository itself."""
        rows = self.git('for-each-ref', '--format=%(refname:short) %(objectname)', 'refs/heads',
                        cwd=remote or self.remote)
        return dict(row.split() for row in rows.splitlines())

    def run_list(self, rows, *options, cwd=None, encoding='utf-8'):
        path = self.clone.parent / 'list.tsv'
        text = rows if isinstance(rows, str) else ''.join(f'{name}\t{commit}\n' for name, commit in rows.items())
        path.write_text(text, encoding='utf-8')
        return subprocess.run([sys.executable, '-B', str(SCRIPT), str(path), *options], cwd=cwd or self.clone,
                              capture_output=True, encoding='utf-8', env={**os.environ, 'PYTHONIOENCODING': encoding})

    def assert_result(self, done, code, *lines):
        self.assertEqual((done.returncode, done.stdout.splitlines()), (code, list(lines)), done.stderr)

    def another_repository(self, *pushed):
        other = self.clone.parent / f'other-{len(list(self.clone.parent.iterdir()))}.git'
        self.git('init', '-q', '--bare', '-b', 'main', str(other))
        self.git('push', '-q', str(other), *pushed)
        return other

    def unmerged(self, name):
        """Push a commit that only the remote has to a branch, and return it."""
        elsewhere = self.clone.parent / 'elsewhere'
        self.git('clone', '-q', str(self.remote), str(elsewhere))
        self.commit('later work', cwd=elsewhere)
        self.git('push', '-q', 'origin', f'HEAD:{name}', cwd=elsewhere)
        return self.git('rev-parse', 'HEAD', cwd=elsewhere)

    def test_a_branch_that_moved_is_not_deleted(self):
        self.unmerged('moved')
        done = self.run_list(self.listed, '--delete')
        self.assert_result(done, 1, 'deleted done', 'kept moved: its commit is not the listed one')
        self.assertEqual(set(self.heads()), {'main', 'moved', 'kept'})

    def test_a_branch_whose_commit_is_not_in_main_is_not_deleted(self):
        self.listed['moved'] = self.unmerged('moved')
        done = self.run_list(self.listed, '--delete')
        self.assert_result(done, 1, 'deleted done', 'kept moved: its commit is not in main')
        self.assertEqual(set(self.heads()), {'main', 'moved', 'kept'})

    def test_without_delete_it_only_says_what_it_would_do(self):
        done = self.run_list({**self.listed, 'main': self.listed['done'], 'gone': self.listed['done']})
        self.assert_result(done, 1, 'would delete done', 'would delete moved', 'kept main: a long-lived branch',
                           'kept gone: not on the remote')
        self.assertEqual(set(self.heads()), {'main', 'done', 'moved', 'kept'})
        self.assert_result(self.run_list(self.listed), 0, 'would delete done', 'would delete moved')

    def test_beta_and_stable_stay(self):
        self.git('push', '-q', 'origin', 'main:beta', 'main:stable')
        done = self.run_list(dict.fromkeys(('beta', 'stable'), self.listed['done']), '--delete')
        self.assert_result(done, 1, 'kept beta: a long-lived branch', 'kept stable: a long-lived branch')
        self.assertLessEqual({'beta', 'stable'}, set(self.heads()))

    def test_another_repository_without_the_checked_main_loses_nothing(self):
        # settings that make reading reach `self.remote` and pushing reach another repository
        checked, here = self.remote.as_posix(), self.git('remote', 'get-url', 'origin')
        self.git('checkout', '-q', '--orphan', 'elsewhere')
        self.commit('another history')
        for main in (['elsewhere:main'], []):
            for name in ('a push address', 'rewriting', 'the name of another remote'):
                with self.subTest(name, main=main):
                    other = self.another_repository('main:done', 'main:moved', *main)
                    before, address = self.heads(other), other.as_posix()
                    settings = {
                        'a push address': {'remote.origin.pushurl': address},
                        'rewriting': {'remote.origin.url': 'short:x', f'url.{checked}.insteadOf': 'short:x',
                                      f'url.{address}.pushInsteadOf': 'short:x'},
                        'the name of another remote': {'remote.origin.url': 'alias', 'remote.alias.url': checked,
                                                       'remote.alias.pushurl': address},
                    }[name]
                    for key, value in settings.items():
                        self.git('config', key, value)
                    done = self.run_list(self.listed, '--delete')
                    for key in settings:
                        self.git('config', '--unset', key)
                    self.git('config', 'remote.origin.url', here)
                    if name == 'the name of another remote':
                        self.assert_result(done, 2)  # Git does not look the address of a remote up as a name
                    else:
                        self.assert_result(done, 1, 'kept done: the push did not delete it',
                                           'kept moved: the push did not delete it')
                    self.assertEqual(self.heads(other), before)
        self.assertEqual(set(self.heads()), {'main', 'done', 'moved', 'kept'})

    def test_a_branch_with_another_commit_where_the_push_arrives_stays_there(self):
        self.git('checkout', '-q', '-b', 'work')
        self.commit('unmerged there')
        other = self.another_repository('main:main', 'main:done', 'work:moved')
        self.git('remote', 'set-url', '--push', 'origin', str(other))
        self.run_list(self.listed, '--delete')
        self.assertEqual(self.heads(other), {'main': self.listed['done'], 'moved': self.git('rev-parse', 'work')})

    def test_several_push_addresses_are_refused(self):
        for address in ('one', 'two'):
            self.git('remote', 'set-url', '--push', '--add', 'origin', address)
        done = self.run_list(self.listed, '--delete')
        self.assert_result(done, 2)
        self.assertIn('2 push addresses', done.stderr)

    def test_another_name_of_a_branch_is_not_deleted(self):
        self.git('symbolic-ref', 'refs/heads/master', 'refs/heads/main', cwd=self.remote)
        self.git('config', 'protocol.version', '0')  # which does not tell such names apart
        done = self.run_list({'master': self.listed['done']}, '--delete')
        self.assert_result(done, 1, 'kept master: another name of refs/heads/main')
        self.assertIn('main', self.heads())

    def test_names_and_replacements_of_the_clone_do_not_count(self):
        first = self.listed['done']
        with self.subTest('a tag named like the commit of main'):
            self.commit('second')
            second = self.git('rev-parse', 'main')
            self.git('push', '-q', 'origin', 'main')
            self.git('tag', second, first)
            self.assert_result(self.run_list({'done': first}, '--delete'), 0, 'deleted done')
            self.assertEqual(self.heads()['main'], second)
            self.git('tag', '-d', second)
        with self.subTest('a replacement that joins another history to main'):
            self.git('checkout', '-q', '--orphan', 'old')
            self.commit('old history')
            old = self.git('rev-parse', 'old')
            self.git('push', '-q', 'origin', 'old')
            self.git('replace', '--graft', first, old)
            done = self.run_list({'old': old}, '--delete')
            self.assert_result(done, 1, 'kept old: its commit is not in main')
            self.git('replace', '-d', first)
            (self.clone / '.git' / 'info').mkdir(exist_ok=True)
            (self.clone / '.git' / 'info' / 'grafts').write_text(f'{first} {old}\n', encoding='utf-8', newline='\n')
            done = self.run_list({'old': old}, '--delete')
            self.assert_result(done, 1, 'kept old: its commit is not in main')
            self.assertEqual((self.heads()['old'], done.stderr), (old, ''))

    def test_no_tag_goes_with_the_push(self):
        self.git('-c', 'user.name=Example', '-c', 'user.email=author@example.invalid', '-c', 'tag.gpgsign=false',
                 'tag', '-a', '-m', 'local', 'local-tag', 'main')
        self.git('config', 'push.followTags', 'true')
        self.assert_result(self.run_list(self.listed, '--delete'), 0, 'deleted done', 'deleted moved')
        self.assertEqual(self.git('tag', '--list', cwd=self.remote), '')

    def test_a_git_failure_while_reading_deletes_nothing(self):
        self.commit('second')
        second = self.git('rev-parse', 'main')
        self.commit('third')
        self.git('push', '-q', 'origin', 'main')
        broken = self.clone / '.git' / 'objects' / second[:2] / second[2:]
        broken.chmod(0o644)
        broken.write_bytes(b'not an object')
        done = self.run_list(self.listed, '--delete')
        self.assert_result(done, 2)
        self.assertRegex(done.stderr, 'nothing deleted: git (fetch|rev-list) failed')
        self.assertEqual(set(self.heads()), {'main', 'done', 'moved', 'kept'})

    def test_a_list_or_clone_that_cannot_answer_is_refused(self):
        commit = self.listed['done']
        shallow = self.clone.parent / 'shallow'
        self.git('clone', '-q', '--depth', '1', self.remote.as_uri(), str(shallow))
        for name, text, cwd in (('a name twice', f'done\t{commit}\n' * 2, None), ('no tab', f'done {commit}\n', None),
                                ('a shallow clone', f'done\t{commit}\n', shallow)):
            with self.subTest(name):
                done = self.run_list(text, '--delete', cwd=cwd)
                self.assert_result(done, 2)
                self.assertIn('nothing deleted', done.stderr)
        self.assertEqual(set(self.heads()), {'main', 'done', 'moved', 'kept'})

    def test_a_failure_does_not_print_a_password_of_the_address(self):
        word = 'made-up-word'
        address = f'http://someone:{word}@127.0.0.1:1/none.git'
        del self.listed['moved']
        for options, code, lines in ((['--push'], 1, ['kept done: the push did not delete it']), ([], 2, [])):
            with self.subTest(options):
                self.git('remote', 'set-url', *options, 'origin', address)
                done = self.run_list(self.listed, '--delete')
                self.assert_result(done, code, *lines)
                self.assertIn('127.0.0.1', done.stderr)
                self.assertNotIn(word, done.stderr)

    def test_one_refused_push_keeps_that_branch_and_the_others_go_on(self):
        hook = self.remote / 'hooks' / 'update'
        hook.parent.mkdir(exist_ok=True)
        hook.write_text('#!/bin/sh\n[ "$1" != refs/heads/done ]\n', encoding='utf-8', newline='\n')
        hook.chmod(0o755)
        done = self.run_list(self.listed, '--delete')
        self.assert_result(done, 1, 'kept done: the push did not delete it', 'deleted moved')
        hook.unlink()
        done = self.run_list(self.listed, '--delete')
        self.assert_result(done, 1, 'deleted done', 'kept moved: not on the remote')

    def test_the_report_is_what_the_remote_holds_afterwards(self):
        with self.subTest('the answer of the remote is lost'):
            cut = self.clone.parent / 'cut.sh'
            cut.write_text('git receive-pack "$@" | head -c $(git receive-pack --advertise-refs "$@" | wc -c)\n',
                           encoding='utf-8', newline='\n')
            self.git('config', 'remote.origin.receivepack', f"sh '{cut.as_posix()}'")
            self.assert_result(self.run_list({'done': self.listed['done']}, '--delete'), 0, 'deleted done')
            self.assertNotIn('done', self.heads())
            self.git('config', '--unset', 'remote.origin.receivepack')
        with self.subTest('the remote cannot be read again'):
            # the hook of the first push puts an address that does not exist
            hook = self.clone / '.git' / 'hooks' / 'pre-push'
            hook.parent.mkdir(exist_ok=True)
            hook.write_text('#!/bin/sh\ngit config remote.origin.url none\n', encoding='utf-8', newline='\n')
            hook.chmod(0o755)
            here = self.git('remote', 'get-url', 'origin')
            done = self.run_list({'kept': self.listed['done']}, '--delete')
            self.assert_result(done, 1, 'unknown kept: the remote could not be read after the push')
            hook.unlink()
            self.git('config', 'remote.origin.url', here)
        with self.subTest('Git is set to push submodules only'):
            self.git('config', 'push.recurseSubmodules', 'only')
            self.assert_result(self.run_list({'moved': self.listed['moved']}, '--delete'), 0, 'deleted moved')
            self.assertNotIn('moved', self.heads())

    def test_a_name_that_the_output_cannot_show_does_not_stop_the_run(self):
        name = '\u4fee'
        self.git('push', '-q', 'origin', f'main:refs/heads/{name}', 'main:refs/heads/a\u2028b')
        rows = ''.join(f'{row}\t{commit}\n' for row, commit in {name: self.listed['done'], **self.listed}.items())
        done = self.run_list('\ufeff' + rows, '--delete', encoding='cp1252')
        self.assert_result(done, 0, 'deleted \\u4fee', 'deleted done', 'deleted moved')


if __name__ == '__main__':
    unittest.main()
