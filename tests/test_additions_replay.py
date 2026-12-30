"""S-745 and S-780 to S-784: the replay of a history says what `check` would have said of every commit."""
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
        self.found = lambda commits, until='HEAD': replay.replay(self.root, until, commits, self.agreement)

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
                (self.root, 'side', 1, self.agreement, 'first-parent history of HEAD'), (self.root / 'src', 'HEAD', 1, self.agreement, 'top'),
                (self.root, 'nosuch', 1, self.agreement, 'nosuch'), (self.root, 'HEAD', 2, self.agreement, 'Only 1 commit up'),
                (self.root.parent, 'HEAD', 1, self.agreement, 'not a git repository')):
            with self.subTest(said=said), self.assertRaisesRegex(SystemExit, said) as refused:
                replay.replay(repository, until, commits, agreement)
            self.assertNotIn('\n', str(refused.exception))

    def test_a_submodule_and_an_empty_file(self):
        """S-780: as `check` has it, no file lies in a submodule and an empty file accounts only for one of its name."""
        self.commit(**{'src/a/x.py': '', 'src/a/k.py': ''})
        self.git('update-index', '--add', '--cacheinfo', '160000,' + self.git('rev-parse', 'HEAD') + ',src/lib')
        for name in ('x', 'k'):
            (self.root / f'src/a/{name}.py').unlink()
        for name in ('src/y.py', 'k.py'):
            (self.root / name).write_text('', encoding='utf-8')
        self.git('add', 'src/a', 'src/y.py', 'k.py')
        self.git('commit', '-qm', 'x')
        said = self.found(1)
        self.assertEqual((said['added_files'], [item['examples'] for item in said['items']]), (1, [['src/y.py']]))
        self.commit(**{'src/z.py': 'z'})
        self.assertEqual(self.found(1)['items'][0]['beside'], {'files': 1, 'folders': 0})

    def test_an_empty_file_where_names_of_contents_are_longer(self):
        self.root = self.root.parent / 'longer'
        self.root.mkdir()
        self.git('init', '-q', '--object-format=sha256')
        self.commit(**{'src/a/x.py': ''})
        self.commit(gone=['src/a/x.py'], **{'src/y.py': ''})
        self.assertEqual(self.found(1)['added_files'], 1)

    def test_the_first_commit_is_held_against_the_one_before_it(self):
        self.commit(**{'src/a/x.py': 'x', 'README.md': 'x'})
        last = self.commit(**{'src/mail/x.txt': 'x', 'src/mail/in/y.txt': 'y', 'README.md': 'changed'})
        self.git('tag', '-a', '-m', 'x', 'v1')
        said = self.found(1, 'v1')
        self.assertEqual([(item['folder'], item['files'], item['beside']) for item in said['items']], [('src/mail', 2, {'files': 0, 'folders': 1})])
        self.assertEqual(said['until'], last)

    def test_moves_among_other_changes(self):
        lines = [f'{n}\n' for n in range(10)]
        self.commit(**{'src/a/w.py': 'w\n' * 9})
        self.commit(**{'README.md': 'x'})
        self.commit(gone=['src/a/w.py'], **{'src/b/w.py': 'w\n' * 9})
        self.commit(**{'src/a/w.py': 'other\n' * 9})  # what moved before was another file
        first = self.commit(**{f'src/a/{n:02}.py': f'{n}\n' + ''.join(lines) for n in range(12)})
        self.git('config', 'diff.renames', 'false')
        self.commit(gone=['src/a/11.py'], **{'README.md': 'changed', 'src/b/11.py': '11\n' + ''.join(lines[:7]) + 'a\nb\nc\n'})
        self.assertEqual(self.found(5)['moved_later'], [{'commit': first, 'path': 'src/a/11.py', 'to': 'src/b/11.py'}])

    def test_a_file_deleted_and_made_again(self):
        """S-781: what moves later is the second file, and nothing of the replay when that one came after it."""
        self.commit(**{'README.md': 'x'})
        self.commit(**{'src/a/x.py': 'x\n' * 9})
        self.commit(gone=['src/a/x.py'])
        again = self.commit(**{'src/a/x.py': 'other\n' * 9})
        self.commit(gone=['src/a/x.py'], **{'src/b/x.py': 'other\n' * 9})
        found = [{'commit': again, 'path': 'src/a/x.py', 'to': 'src/b/x.py'}]
        for commits, until, expected in ((4, 'HEAD', found), (3, 'HEAD~1', found), (1, 'HEAD~1', found), (1, 'HEAD~3', []), (2, 'HEAD~2', [])):
            self.assertEqual(self.found(commits, until)['moved_later'], expected, (commits, until))

    def test_a_file_renamed_in_its_folder_before_it_moves(self):
        self.commit(**{'README.md': 'x'})
        first = self.commit(**{'src/a/x.py': 'x\n' * 9})
        self.commit(gone=['src/a/x.py'], **{'src/a/y.py': 'x\n' * 9 + 'more\n'})
        self.commit(gone=['src/a/y.py'], **{'src/b/y.py': 'x\n' * 9 + 'more\n'})
        for commits, until in ((1, 'HEAD~2'), (3, 'HEAD')):
            self.assertEqual(self.found(commits, until)['moved_later'], [{'commit': first, 'path': 'src/a/x.py', 'to': 'src/b/y.py'}])

    def test_a_file_whose_place_something_else_takes(self):
        """A submodule in its place ends the file; a link there is still the added entry."""
        base = self.commit(**{'README.md': 'x'})
        first = self.commit(**{'src/a/x.py': 'x', 'src/a/y.py': 'y'})
        blob = self.git('rev-parse', ':README.md')
        for step in ('a', 'b'):
            for name, entry in (('x', f'160000,{base}'), ('y', f'120000,{blob}')):
                if step == 'b':
                    self.git('update-index', '--force-remove', f'src/a/{name}.py')
                self.git('update-index', '--add', '--cacheinfo', f'{entry},src/{step}/{name}.py')
            self.git('commit', '-qm', 'x')
        self.assertEqual(self.found(1, first)['moved_later'], [{'commit': first, 'path': 'src/a/y.py', 'to': 'src/b/y.py'}])

    def test_a_link_accounts_for_no_file(self):
        """S-782: `check` reads only regular files, so a file with the text of a link that went away is new, and so is a link."""
        for name, mode in (('link', '120000'), ('file', '100644')):
            (self.root / 'text').write_text(name, encoding='utf-8', newline='\n')
            self.git('update-index', '--add', '--cacheinfo', f'{mode},{self.git("hash-object", "-w", "text")},src/a/{name}')
        self.git('commit', '-qm', 'x')
        for name, mode in (('link', '100644'), ('file', '120000')):
            blob = self.git('rev-parse', f':src/a/{name}')
            self.git('update-index', '--force-remove', f'src/a/{name}')
            self.git('update-index', '--add', '--cacheinfo', f'{mode},{blob},src/{name}')
        self.git('commit', '-qm', 'x')
        self.assertEqual([item['examples'] for item in self.found(1)['items']], [['src/file', 'src/link']])

    def test_the_replay_and_check_say_the_same(self):
        """S-783: the same commits, asked of both; a submodule and a file take each other's place."""
        self.commit(**{'.project-wiki/structure.json': json.dumps(AGREEMENT), '.github/y.yml': 'y', 'src/a/run.py': 'run', 'src/a/x.py': 'x', 'src/a/o.py': ''})
        self.git('update-index', '--chmod=+x', 'src/a/run.py')
        self.git('commit', '-qm', 'x')
        submodule = lambda path: self.git('update-index', '--add', '--cacheinfo', f'160000,{self.git("rev-parse", "HEAD")},{path}')
        steps = ((('src/a/x.py',), {'src/x.py': 'x', 'top.py': 't'}, 'src/a/x.py'), (('src/a/run.py',), {'src/run.py': 'run'}, 'src/lib'), ((), {'src/lib': 'file'}, None),
                 ((), {'src/y': 'y'}, None), (('src/lib',), {'src/kept': 'file'}, 'src/lib'), (('src/a/o.py',), {'src/z': 'z', 'src/o': '', 'src/c/d/e': 'e'}, None))
        for gone, files, place in steps:
            for name in gone:
                self.git('rm', '-q', '--cached', name)
            for name, content in files.items():
                if name in self.git('ls-files').split():
                    self.git('rm', '-q', '--cached', name)
                (self.root.parent / 'text').write_text(content, encoding='utf-8', newline='\n')
                mode = '100755' if name == 'src/run.py' else '100644'
                self.git('update-index', '--add', '--cacheinfo', f'{mode},{self.git("hash-object", "-w", "../text")},{name}')
            if place:
                submodule(place)
            self.git('commit', '-qm', 'x')
        said, wanted = self.found(len(steps) + 1)['items'], []
        commits = self.git('rev-list', '--reverse', 'HEAD').split()
        for number, (before, now) in enumerate(zip(commits, commits[1:])):
            trees = [self.root.parent / f'{number}-{side}' for side in ('before', 'now')]
            for tree, commit in zip(trees, (before, now)):
                self.git('worktree', 'add', '-q', '--detach', str(tree), commit)
            out = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'project-wiki/scripts/wiki.py'), 'check', '--root', str(trees[1]), '--base-root', str(trees[0])],
                                 capture_output=True, text=True, encoding='utf-8').stdout
            found = json.loads(out)['structure_agreement']['additions']
            self.assertEqual(found['status'], 'compared')
            wanted += [{'commit': now, **item} for item in found['items']]
        self.assertEqual(said, wanted)
        self.assertIn(['src/lib'], [item['examples'] for item in wanted])

    def test_what_moves_does_not_hang_on_the_settings_of_git(self):
        """S-784: neither the form of a merge nor the number of files Git compares, and none is lost without a word."""
        lines = ''.join(f'{n}\n' for n in range(9))
        self.commit(**{'README.md': 'x'})
        first = self.commit(**{f'src/a/{n}.py': f'{n * 111111}\n' + lines for n in range(1, 4)})
        self.git('checkout', '-qb', 'side')
        self.commit(gone=[f'src/a/{n}.py' for n in range(1, 4)], **{f'src/b/m{n}.py': f'{n * 111111}\n' + lines + 'more\n' for n in range(1, 4)})
        self.git('checkout', '-q', '-')
        self.commit(**{'src/a/3.py': 'another\n' * 9})
        self.git('merge', '-q', '--no-ff', '-s', 'ours', '-m', 'side', 'side')
        self.git('read-tree', 'side')
        self.git('commit', '-q', '--amend', '-m', 'side')
        expected = [{'commit': first, 'path': f'src/a/{n}.py', 'to': f'src/b/m{n}.py'} for n in (1, 2)]
        for name, value in ((None, None), ('log.diffMerges', 'off'), ('log.diffMerges', 'combined'), ('diff.renameLimit', '1')):
            if name:
                self.git('config', name, value)
            self.assertEqual(self.found(1, first)['moved_later'], expected, (name, value))

    def test_half_of_the_lines(self):
        line = lambda n: f'{n:09}\n'
        self.commit(**{'README.md': 'x'})
        first = self.commit(**{f'src/a/{kept}.py': ''.join(line(100 * kept + n) for n in range(10)) for kept in (4, 5)})
        self.commit(gone=['src/a/4.py', 'src/a/5.py'], **{f'src/b/m{kept}.py': ''.join(line(100 * kept + n + 50 * (n >= kept)) for n in range(10)) for kept in (4, 5)})
        self.assertEqual(self.found(1, first)['moved_later'], [{'commit': first, 'path': 'src/a/5.py', 'to': 'src/b/m5.py'}])

    def test_the_second_area_and_a_copy_beside_the_renamed_file(self):
        (self.agreement / '.project-wiki/structure.json').write_text(json.dumps({'areas': [*AGREEMENT['areas'], {'name': 'lib', 'path': 'lib', 'holds': 'code'}]}), encoding='utf-8')
        self.commit(**{'README.md': 'x'})
        first = self.commit(**{'lib/x.py': 'x\n' * 9, 'src/a/y.py': 'y\n' * 9})
        self.commit(gone=['lib/x.py', 'src/a/y.py'], **{'src/a/x.py': 'x\n' * 9, 'src/a/z.py': 'y\n' * 9, 'src/b/z.py': 'y\n' * 9})
        self.assertEqual(self.found(1, first)['moved_later'], [{'commit': first, 'path': 'lib/x.py', 'to': 'src/a/x.py'}])


if __name__ == '__main__':
    unittest.main()
