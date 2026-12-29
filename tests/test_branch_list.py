"""The commands of the maintainer page that list merged remote branches and delete them."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

PAGE = Path(__file__).resolve().parents[1] / 'docs' / 'wiki' / 'engineering-entry.md'


def shell():
    """The shell that comes with Git; on Windows another `sh` or `bash` may be first on the path."""
    beside_git = Path(shutil.which('git')).resolve().parents[1] / 'bin' / 'sh.exe'
    return str(beside_git) if beside_git.is_file() else shutil.which('sh')


class BranchList(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.remote, self.clone = Path(folder.name) / 'remote.git', Path(folder.name) / 'clone'
        self.git('init', '-q', '--bare', '-b', 'main', str(self.remote), cwd=folder.name)
        self.git('clone', '-q', str(self.remote), str(self.clone), cwd=folder.name)
        self.git('checkout', '-q', '-b', 'main')
        self.commit('first')
        self.first = self.git('rev-parse', 'main')
        self.git('push', '-q', 'origin', 'main', 'main:beta', 'main:stable', 'main:done', 'main:some/moved')
        self.commit('second')
        self.git('push', '-q', 'origin', 'main', 'main:last')
        self.git('checkout', '-q', '-b', 'work')
        self.commit('not merged')
        self.git('push', '-q', 'origin', 'work:open')
        self.git('remote', 'set-head', 'origin', 'main')
        block = re.search(r'To delete merged remote branches.*?```sh\n(.*?)```', PAGE.read_text(encoding='utf-8'), re.S)
        self.make_list, self.delete = block.group(1).split('# after the owner has read LIST\n')

    def git(self, *arguments, cwd=None):
        return subprocess.run(['git', *arguments], cwd=cwd or self.clone, check=True, capture_output=True,
                              text=True, encoding='utf-8').stdout.strip()

    def commit(self, message):
        self.git('-c', 'user.name=Example', '-c', 'user.email=author@example.invalid', '-c', 'commit.gpgsign=false',
                 'commit', '-q', '--allow-empty', '-m', message)

    def run_block(self, commands):
        return subprocess.run([shell(), '-c', commands.replace('LIST', '../list')], cwd=self.clone,
                              capture_output=True, text=True, encoding='utf-8')

    def listed(self):
        done = self.run_block(self.make_list)
        self.assertEqual(done.returncode, 0, done.stderr)
        return dict(line.split() for line in (self.clone.parent / 'list').read_text(encoding='utf-8').splitlines())

    def test_the_list_holds_the_merged_branches_with_their_commits(self):
        self.assertEqual(self.listed(), {'done': self.first, 'last': self.git('rev-parse', 'main'),
                                         'some/moved': self.first})

    def test_a_branch_that_moved_is_not_deleted(self):
        self.listed()
        self.git('push', '-q', 'origin', 'work:some/moved')
        done = self.run_block(self.delete)
        heads = self.git('for-each-ref', '--format=%(refname:lstrip=2)', 'refs/heads', cwd=self.remote).split()
        self.assertEqual(heads, ['beta', 'main', 'open', 'some/moved', 'stable'], done.stderr)
        self.assertRegex(done.stderr, r'rejected.*some/moved \(stale info\)')


if __name__ == '__main__':
    unittest.main()
