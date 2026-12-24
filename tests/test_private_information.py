"""R-24 and T-80: `check` lists private information in the commits of a branch, by the visibility the manifest states
for the repository (S-34 to S-70 and S-345 to S-485 in docs/wiki/sdd-roadmap.md)."""
import contextlib
from datetime import date, timedelta
import importlib.util
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
import unittest.mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('private_information_plans', ROOT / 'tests/test_plan_sections.py')
plans = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plans)
wiki = plans.wiki

# Every example of a path, a link or a secret-looking string is put together when the test runs, so that no line
# of this file holds one. The listed name is the example the plan gives and is written whole.
WINDOWS_PATH = 'C:/Us' + 'ers/alice/notes.md'
HOME = '/ho' + 'me/alice/x.md'
MAC = '/Us' + 'ers/alice/x.md'
SHARE = '\\\\' + 'fileserver\\share\\a.txt'
RUNNER = 'C:/Us' + 'ers/runneradmin/Temp/x.json'
LINK = 'https://claude' + '.ai/chat/abc-123'
NAMES = ('acme-internal',)
TODAY = date(2026, 12, 23)
THE_DAY = wiki.visibility_today  # the helper's own, which the fixtures replace with TODAY
UNREADABLE = 'the names list is named but cannot be opened or read as UTF-8 text of at most 1 MiB'


def git_is_new_enough(found=[]):
    """Whether the Git of this machine knows the options the helper always gives, asked once."""
    if not found:
        try:
            found.append(subprocess.run(['git', '--no-lazy-fetch', '--version'], capture_output=True, timeout=15).returncode == 0)
        except (OSError, subprocess.TimeoutExpired):
            found.append(False)
    return found[0]


def token(prefix, count, letter='a'):
    return prefix + letter * count


class BranchCase(unittest.TestCase):
    """A temporary repository whose manifest states a visibility, with `origin/HEAD` at its first commit."""
    top = None
    put, git = plans.PlanCase.put, plans.AcceptanceGaps.git

    def setUp(self):
        if not git_is_new_enough():
            self.skipTest('These tests need Git 2.45 or newer, which knows --no-lazy-fetch')
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        outside = {name: value for name, value in os.environ.items() if name != 'PROJECT_WIKI_PRIVATE_NAMES'}
        # Git asks no folder above the fixture, and no names list of the machine is read
        environment = unittest.mock.patch.dict(os.environ, {**outside, 'GIT_CEILING_DIRECTORIES': str(self.root.parent)}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def start(self, visibility, days=0, **statement):
        """The first commit, which `origin/HEAD` names: the manifest with its statement, one source and one page. The
        helper's day is TODAY from here on, and the statement was observed that many days before it."""
        clock = unittest.mock.patch.object(wiki, 'visibility_today', return_value=TODAY, create=True)
        clock.start()
        self.addCleanup(clock.stop)
        observed = {'observed_at': (TODAY - timedelta(days=days)).isoformat(), 'basis': 'a synthetic observation'}
        stated = {'visibility': visibility, **observed, **statement} if visibility else statement
        self.put('src/orders.py', 'def total(items):\n    return sum(items)\n')
        self.put('docs/wiki/orders.md', '# Orders\n\nText.\n')
        self.put('docs/wiki/routes.json', json.dumps({**plans.manifest(), 'repository': stated}))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(wiki.main(['build', '--root', str(self.root)]), 0)
        self.git('init', '-q')
        first = self.commit()
        self.git('update-ref', 'refs/remotes/origin/main', first)
        self.git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
        return first

    def state(self, **repository):
        """The manifest of the work tree with this statement in place of the one it has; nothing is committed."""
        self.put('docs/wiki/routes.json', json.dumps({**plans.manifest(), 'repository': repository}))

    def names(self, content=b'acme-internal\n'):
        """A names list outside the repository, which the helper is told of the way a user tells it."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'private-names.txt'
        if content is not None:
            path.write_bytes(content)
        os.environ['PROJECT_WIKI_PRIVATE_NAMES'] = str(path)
        return path

    def merge(self, branch):
        """A merge of the branch into what is checked out, left open when it conflicts; whether it conflicted."""
        options = ('-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=')
        done = subprocess.run(['git', '-C', str(self.root), *options, 'merge', '-q', '--no-ff', '--no-edit', branch],
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=60, env=wiki.git_environment())
        return done.returncode != 0

    def commit(self, name=None, content=None, message='change'):
        """One more commit, with one file written when a name is given; its full id."""
        if name:
            self.put(name, content)
        self.git('add', '--all')
        self.git('commit', '-q', '--allow-empty', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def check(self, *options, root=None):
        """The exit code, the report and everything printed, by a `check` of the root as a user starts it. The report
        is None when what was printed is not one."""
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            try:
                code = wiki.main(['check', '--root', str(root or self.root), *options])
            except SystemExit as stopped:
                code = stopped.code
        try:
            report = json.loads(output.getvalue())
        except ValueError:
            report = None
        return code, report, output.getvalue() + errors.getvalue()

    def listed(self, *options, root=None):
        """What `check` lists as private information, as pairs of place and kinds, and that part of its report."""
        code, report, printed = self.check(*options, root=root)
        self.assertIsNotNone(report, printed)
        self.assertIn('private_information', report)
        found = report['private_information']
        self.assertEqual((code, report['ready']), (0 if found['ready'] else 1, found['ready']))
        self.assertEqual(found['ready'], not found['entries'] and not found['reasons'])
        return [(entry['place'], entry['categories']) for entry in found['entries']], found


class ByVisibility(BranchCase):
    def test_check_lists_private_information_by_visibility(self):
        """S-34: under `public`, 1 added line holding a machine path is listed with its file and line, and the
        repository is not ready."""
        self.start('public')
        added = self.commit('notes.md', 'one\ntwo\n' + WINDOWS_PATH + '\n')
        code, report, printed = self.check()
        self.assertEqual(self.git('rev-list', '--count', 'refs/remotes/origin/HEAD..HEAD'), '1')
        self.assertIn('private_information', report)
        found = report['private_information']
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': added,
                                             'file': 'notes.md', 'line': 3}])
        self.assertEqual((code, report['ready'], found['ready']), (1, False, False))
        self.assertNotIn(WINDOWS_PATH, printed)

    def test_a_valid_private_statement_lists_no_machine_path(self):
        """S-35: under a valid `private`, the same line is not listed and the repository is ready."""
        self.start('private')
        self.commit('notes.md', 'one\ntwo\n' + WINDOWS_PATH + '\n')
        code, report, _ = self.check()
        self.assertIn('private_information', report)
        found = report['private_information']
        self.assertEqual((found['entries'], found['ready'], report['ready'], code), ([], True, True, 0))

    def test_a_secret_looking_string_is_listed_under_a_valid_private_statement(self):
        # S-36
        self.start('private')
        added = self.commit('notes.md', token('ghp_', 36) + '\n')
        entries, found = self.listed()
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['secret'], 'commit': added, 'file': 'notes.md', 'line': 1}])
        self.assertEqual(found['visibility'], {'stated': 'private', 'effective': 'private', 'source': 'manifest'})

    def test_a_listed_name_is_one_entry_and_is_printed_nowhere(self):
        # S-37 and S-60
        self.start('public')
        self.names()
        self.commit('notes.md', 'about ACME-Internal\nand acme-internals\n')
        code, report, printed = self.check()
        found = report['private_information']
        self.assertEqual([(entry['categories'], entry['line']) for entry in found['entries']], [(['private_name'], 1)])
        self.assertEqual((found['names_checked'], code, printed.lower().count('acme')), (True, 1, 0))

    def test_a_statement_without_a_visibility_is_checked_as_unknown_with_one_note(self):
        # S-38
        self.start(None)
        self.commit('notes.md', HOME + '\n')
        entries, found = self.listed()
        self.assertEqual((entries, [note['note'] for note in found['notes']]), ([('content', ['machine_path'])], ['not_stated']))
        self.assertEqual(found['visibility'], {'stated': None, 'effective': 'unknown', 'source': 'manifest'})
        # a stricter destination named on the command line is in force, and then nothing is left to explain
        entries, found = self.listed('--visibility', 'public')
        self.assertEqual((entries, found['notes'], found['visibility']['source']), ([('content', ['machine_path'])], [], 'option'))

    def test_an_internal_repository_is_checked_like_a_public_one(self):
        # S-39 and S-59
        self.start('internal')
        self.commit('notes.md', MAC + '\n\n' + SHARE + '\n')
        entries, found = self.listed()
        self.assertEqual([(entry['categories'], entry['line']) for entry in found['entries']], [(['machine_path'], 1), (['machine_path'], 3)])

    def test_a_statement_that_is_not_valid_makes_the_manifest_invalid_with_one_reason(self):
        # S-40, S-53 and S-55
        self.start('public')
        self.commit('notes.md', HOME + '\n')
        good = {'visibility': 'private', 'observed_at': TODAY.isoformat(), 'basis': 'seen'}
        future = (TODAY + timedelta(days=1)).isoformat()
        for change, reason in (({'visibility': 'secret'}, 'repository.visibility must be public, private or internal'),
                               ({'visibility': 'unknown'}, 'repository.visibility must be public, private or internal'),
                               ({'visibility': ['public']}, 'repository.visibility must be public, private or internal'),
                               ({'observed_at': None}, 'repository.observed_at must be a date YYYY-MM-DD that is not later than today'),
                               ({'observed_at': future}, 'repository.observed_at must be a date YYYY-MM-DD that is not later than today'),
                               ({'observed_at': '2026-2-3'}, 'repository.observed_at must be a date YYYY-MM-DD that is not later than today'),
                               ({'observed_at': 20261223}, 'repository.observed_at must be a date YYYY-MM-DD that is not later than today'),
                               ({'basis': None}, 'repository.basis must say where the visibility was observed'),
                               ({'basis': ' \n'}, 'repository.basis must say where the visibility was observed'),
                               ({'allowed': 'x'}, 'repository.allowed must be an array of different non-empty strings'),
                               ({'allowed': ['a', 'a']}, 'repository.allowed must be an array of different non-empty strings'),
                               ({'allowed': ['']}, 'repository.allowed must be an array of different non-empty strings')):
            stated = {key: value for key, value in {**good, **change}.items() if value is not None}
            self.state(**stated)
            code, report, printed = self.check()
            self.assertNotEqual(code, 0, change)
            self.assertEqual(printed.count(reason), 1, (change, printed[:300]))
            self.assertEqual(printed.count('repository.'), 1, (change, printed[:300]))
            self.assertNotIn('private_information', report or {})
        self.put('docs/wiki/routes.json', json.dumps({**plans.manifest(), 'repository': 'public'}))
        code, _, printed = self.check()
        self.assertEqual((code != 0, printed.count('repository must be an object')), (True, 1))
        self.state(**{**good, 'observed_at': TODAY.isoformat(), 'allowed': [RUNNER], 'more': 1})  # the day itself, and a key not known
        self.assertEqual(self.listed()[0], [])

    def test_an_allowed_string_is_not_listed_and_one_character_more_is(self):
        # S-41 and S-68
        self.start('public', allowed=[RUNNER])
        self.commit('notes.md', RUNNER + '\n')
        self.assertEqual(self.listed()[0], [])
        self.commit('notes.md', RUNNER + '\n' + RUNNER + '.bak\n')
        entries, found = self.listed()
        self.assertEqual([(entry['categories'], entry['line']) for entry in found['entries']], [(['machine_path'], 2)])

    def test_an_allowed_secret_looking_string_is_still_listed(self):
        # S-42
        self.start('public', allowed=[token('ghp_', 36)])
        self.commit('notes.md', token('ghp_', 36) + '\n')
        self.assertEqual(self.listed()[0], [('content', ['secret'])])

    def test_a_link_in_a_commit_message_is_one_entry_that_names_the_commit(self):
        # S-43
        self.start('public')
        added = self.commit(message='Notes\n\nfrom ' + LINK + '\n')
        code, report, printed = self.check()
        self.assertEqual(report['private_information']['entries'], [{'place': 'message', 'categories': ['session_link'], 'commit': added}])
        self.assertEqual((code, printed.count('abc-123'), printed.count('claude' + '.ai')), (1, 0, 0))

    def test_a_line_added_and_then_deleted_is_listed_at_the_commit_that_added_it(self):
        # S-44
        self.start('public')
        first = self.commit('notes.md', 'one\n' + HOME + '\n')
        self.commit('notes.md', 'one\n')
        entries, found = self.listed()
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': first, 'file': 'notes.md', 'line': 2}])
        self.assertEqual(found['commits'], 2)

    def test_an_observation_older_than_30_days_is_checked_as_unknown_with_one_note(self):
        # S-45 and S-54
        self.start('private', days=31)
        self.commit('notes.md', HOME + '\n')
        entries, found = self.listed()
        self.assertEqual((entries, [note['note'] for note in found['notes']], found['visibility']['effective']),
                         ([('content', ['machine_path'])], ['observation_expired'], 'unknown'))
        self.state(visibility='private', observed_at=(TODAY - timedelta(days=30)).isoformat(), basis='seen')
        entries, found = self.listed()
        self.assertEqual((entries, found['notes'], found['visibility']['effective']), ([], [], 'private'))

    def test_a_date_of_tomorrow_is_valid_once_that_day_has_begun_somewhere(self):
        # S-454, S-455
        import datetime as real
        self.start('public')
        self.state(visibility='public', observed_at='2026-12-24', basis='seen')

        class At(real.datetime):
            minutes = 0

            @classmethod
            def now(cls, zone=None):
                return cls(2026, 12, 23, cls.minutes // 60, cls.minutes % 60, tzinfo=zone)
        with unittest.mock.patch.object(wiki, 'visibility_today', THE_DAY), unittest.mock.patch.object(real, 'datetime', At):
            for At.minutes, valid, reasons in ((9 * 60 + 59, False, 1), (10 * 60, True, 0)):
                code, report, printed = self.check()
                self.assertEqual((code, report['valid'], 'observed_at' in report.get('error', '')), (reasons, valid, not valid), printed[:300])

    def test_the_destination_named_on_the_command_line_is_checked_when_it_is_stricter(self):
        # S-46
        self.start('private')
        self.commit('notes.md', HOME + '\n')
        entries, found = self.listed('--visibility', 'public')
        self.assertEqual((entries, found['visibility']), ([('content', ['machine_path'])],
                                                          {'stated': 'private', 'effective': 'public', 'source': 'option'}))
        self.assertEqual(self.listed('--visibility', 'private')[0], [])
        self.state(visibility='public', observed_at=TODAY.isoformat(), basis='seen')
        self.assertEqual(self.listed('--visibility', 'private')[0], [('content', ['machine_path'])])

    def test_without_a_names_list_names_are_not_checked_and_the_rest_is(self):
        # S-47
        self.start('public')
        self.commit('notes.md', HOME + '\nacme-internal\n')
        for told in (False, True):
            if told:
                self.names(None)  # the helper is told of a file that is not there
            entries, found = self.listed()
            self.assertEqual((entries, found['names_checked'], found['notes'], found['reasons']), ([('content', ['machine_path'])], False, [], []))

    def test_a_new_file_whose_name_is_listed_is_named_by_its_number(self):
        # S-48
        self.start('public')
        self.names()
        added = self.commit('notes-acme-internal.md', '')
        code, report, printed = self.check()
        self.assertEqual(report['private_information']['entries'], [{'place': 'path', 'categories': ['private_name'], 'commit': added, 'file_number': 1}])
        self.assertEqual(printed.lower().count('acme'), 0)

    def test_a_file_number_counts_the_files_of_the_commit_as_git_lists_them(self):
        # S-345
        self.start('public')
        self.names()
        self.put('a.md', 'fine\n')
        self.put('zz.md', 'fine\n')
        self.commit('notes-acme-internal.md', HOME + '\n')
        entries, found = self.listed()
        self.assertEqual([(entry['place'], entry['file_number'], entry.get('line')) for entry in found['entries']],
                         [('path', 2, None), ('content', 2, 1)])
        self.assertEqual(self.git('diff-tree', '--no-commit-id', '-r', '--name-only', 'HEAD').split('\n')[1], 'notes-acme-internal.md')

    def test_a_shallow_checkout_is_one_entry_that_says_the_history_is_not_whole(self):
        # S-49
        self.start('public')
        self.commit('notes.md', HOME + '\n')
        clone = self.root.parent / (self.root.name + '-shallow')
        self.addCleanup(plans.shutil.rmtree, clone, True)
        self.git('clone', '-q', '--depth', '1', self.root.as_uri(), str(clone))
        for options in ((), ('--base', 'HEAD'), ('--visibility', 'private')):
            entries, found = self.listed(*options, root=clone)
            self.assertEqual(found['entries'], [{'place': 'history', 'categories': ['history_incomplete'],
                                                 'reason': 'the checkout is shallow'}], options)
            self.assertEqual((found['ready'], found['commits']), (False, 0))

    def test_a_base_that_cannot_be_read_is_one_entry_under_any_visibility(self):
        # S-346, S-347, S-348, S-349, S-350
        self.start('private')
        self.commit('notes.md', 'fine\n')
        for base in ('no-such-revision', '--output=written.txt', '-h', 'HEAD^{tree}', ''):
            entries, found = self.listed('--base=' + base)
            self.assertEqual(found['entries'], [{'place': 'history', 'categories': ['history_incomplete'],
                                                 'reason': 'the base revision cannot be read'}], base)
        self.assertFalse((self.root / 'written.txt').exists())
        self.git('symbolic-ref', '--delete', 'refs/remotes/origin/HEAD')
        self.assertEqual(self.listed()[1]['entries'][0]['reason'], 'the base revision cannot be read')
        self.assertEqual(self.listed('--base', 'HEAD~1')[0], [])
        observed = {'observed_at': TODAY.isoformat(), 'basis': 'seen'}
        for stated in ({'visibility': 'public', **observed}, {'visibility': 'internal', **observed}, {}):
            self.state(**stated)
            entries, found = self.listed()
            self.assertEqual((entries, found['ready'], found['commits']), ([('history', ['history_incomplete'])], False, 0), stated)

    def test_a_project_that_is_in_no_repository_is_one_entry(self):
        # S-351
        self.start('public')
        plans.shutil.rmtree(self.root / '.git', onerror=lambda call, path, _: (os.chmod(path, 0o700), call(path)))
        entries, found = self.listed()
        self.assertEqual(found['entries'], [{'place': 'history', 'categories': ['history_incomplete'],
                                             'reason': 'the project is not in a Git repository that can be read'}])

    def test_a_base_given_on_the_command_line_is_where_the_branch_starts(self):
        # S-352, S-353
        self.start('public')
        first = self.commit('notes.md', HOME + '\n')
        second = self.commit('more.md', MAC + '\n')
        entries, found = self.listed('--base', first)
        self.assertEqual(([entry['file'] for entry in found['entries']], found['base'], found['head'], found['commits']),
                         (['more.md'], first, second, 1))
        self.assertEqual(self.listed('--base', second)[1]['commits'], 0)
        self.assertEqual([entry['file'] for entry in self.listed()[1]['entries']], ['notes.md', 'more.md'])

    def test_a_line_a_merge_took_from_a_parent_is_listed_at_its_own_commit_only(self):
        # S-56
        self.start('private')
        main = self.git('branch', '--show-current')
        self.git('checkout', '-q', '-b', 'side')
        added = self.commit('notes.md', token('ghp_', 36) + '\n')
        self.git('checkout', '-q', main)
        self.commit('other.md', 'fine\n')
        self.assertFalse(self.merge('side'))
        merged = self.git('rev-parse', 'HEAD')
        self.assertEqual(self.git('rev-list', '--parents', '-n', '1', 'HEAD').split()[2], added)
        entries, found = self.listed()
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['secret'], 'commit': added, 'file': 'notes.md', 'line': 1}])
        self.assertEqual((found['commits'], found['head']), (3, merged))

    def test_a_line_written_while_a_merge_was_resolved_is_listed_at_the_merge(self):
        # S-69
        self.start('private')
        main = self.git('branch', '--show-current')
        self.commit('notes.md', 'start\n')
        self.git('checkout', '-q', '-b', 'side')
        self.commit('notes.md', 'side\n')
        self.git('checkout', '-q', main)
        self.commit('notes.md', 'main\n')
        self.assertTrue(self.merge('side'))
        merged = self.commit('notes.md', 'main\nside\n' + token('ghp_', 36) + '\n')
        self.assertEqual(len(self.git('rev-list', '--parents', '-n', '1', 'HEAD').split()), 3)
        entries, found = self.listed()
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['secret'], 'commit': merged, 'file': 'notes.md', 'line': 3}])

    def test_the_length_after_a_prefix_decides_whether_a_string_looks_like_a_secret(self):
        # S-57, S-58 and S-61
        self.start('public')
        self.commit('notes.md', token('ghp_', 19) + '\n')
        self.assertEqual(self.listed()[0], [])
        self.commit('notes.md', token('ghp_', 19) + '\n' + token('ghp_', 20) + '\n')
        self.assertEqual(self.listed()[0], [('content', ['secret'])])
        self.commit('notes.md', token('ghp_', 36) + '\n')
        code, report, printed = self.check()
        self.assertEqual((code, len(report['private_information']['entries']), printed.count('ghp_'), printed.count('a' * 19)), (1, 2, 0, 0))

    def test_a_names_list_that_cannot_be_read_is_one_reason_and_not_ready(self):
        # S-62
        self.start('public')
        self.commit('notes.md', 'fine\n')
        path = self.names(b'acme-internal\nbroken \xff line\n')
        code, report, printed = self.check()
        found = report['private_information']
        self.assertEqual((found['entries'], found['names_checked'], found['ready'], report['ready'], code), ([], False, False, False, 1))
        self.assertEqual(found['reasons'], [UNREADABLE])
        for part in ('acme', 'broken', path.name, path.parent.name):
            self.assertNotIn(part, printed)
        self.state(visibility='private', observed_at=TODAY.isoformat(), basis='seen')
        self.assertEqual(self.listed()[1]['reasons'], [UNREADABLE])
        path.unlink()
        path.mkdir()
        self.assertEqual(self.listed()[1]['reasons'], [UNREADABLE])

    def test_a_snapshot_reads_every_tracked_file_and_no_commit(self):
        # S-64
        self.put('docs/notes.md', 'one\n' + HOME + '\n')
        self.start('public')
        self.assertEqual(self.listed()[0], [])
        entries, found = self.listed('--snapshot')
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'file': 'docs/notes.md', 'line': 2}])
        self.assertEqual((found['mode'], found['commits'], found['base'], found['head']), ('snapshot', 0, None, self.git('rev-parse', 'HEAD')))
        self.put('untracked.md', MAC + '\n')
        self.assertEqual(len(self.listed('--snapshot')[0]), 1)

    def test_a_snapshot_names_a_listed_file_name_by_its_place_among_the_tracked_files(self):
        # S-354, S-355
        self.put('acme-internal.md', 'fine\n')
        self.put('blob.bin', b'\0'.decode() + HOME + '\n')
        self.start('public')
        self.names()
        entries, found = self.listed('--snapshot')
        self.assertEqual(found['entries'], [{'place': 'path', 'categories': ['private_name'], 'file_number': 1}])
        self.assertEqual((self.git('ls-tree', '-r', '--name-only', 'HEAD').split('\n')[0], found['binary_files']), ('acme-internal.md', 1))

    def test_a_snapshot_and_a_base_are_not_given_together(self):
        # S-356
        self.start('public')
        code, report, printed = self.check('--snapshot', '--base', 'HEAD')
        self.assertEqual((code, report), (2, None))

    def test_a_renamed_file_is_a_new_path(self):
        # S-65
        self.put('notes.md', 'fine\nmore\n')
        self.start('public')
        self.names()
        self.git('mv', 'notes.md', 'notes-acme-internal.md')
        self.commit()
        entries, found = self.listed()
        self.assertEqual([(entry['place'], entry['categories'], entry['file_number']) for entry in found['entries']], [('path', ['private_name'], 1)])

    def test_a_text_file_with_a_byte_that_is_not_utf8_is_still_checked_and_gets_one_note(self):
        # S-66
        self.start('public')
        (self.root / 'odd.txt').write_bytes(b'caf\xe9\n' + HOME.encode() + b'\n')
        self.commit()
        (self.root / 'odd.txt').write_bytes(b'caf\xe9\n' + HOME.encode() + b'\nmore\n')
        self.commit()
        entries, found = self.listed()
        self.assertEqual([(entry['categories'], entry['file'], entry['line']) for entry in found['entries']], [(['machine_path'], 'odd.txt', 2)])
        self.assertEqual([(note['note'], note['file']) for note in found['notes']], [('invalid_utf8', 'odd.txt')])
        self.assertEqual(found['ready'], False)

    def test_a_binary_file_is_not_read_and_is_counted_once_however_often_it_changes(self):
        # S-67 and S-70
        self.start('public')
        (self.root / 'a.bin').write_bytes(b'\0' + HOME.encode() + b'\n')
        (self.root / 'late.txt').write_bytes(b'x' * 8000 + b'\0\n' + HOME.encode() + b'\n')
        self.commit()
        (self.root / 'a.bin').write_bytes(b'\0' + HOME.encode() + b'\n' + MAC.encode() + b'\n')
        self.commit()
        entries, found = self.listed()
        self.assertEqual(([(entry['file'], entry['line']) for entry in found['entries']], found['binary_files']), ([('late.txt', 2)], 1))

    def test_lines_end_where_git_ends_them(self):
        # S-357, S-358
        self.start('public')
        (self.root / 'crlf.txt').write_bytes(b'one\r\n' + ('-----BEGIN RSA ' + 'PRIVATE KEY-----').encode() + b'\r\nthree')
        (self.root / 'odd.txt').write_bytes(b'one\x0cstill one\rstill one\n' + HOME.encode())
        self.commit()
        entries, found = self.listed()
        self.assertEqual([(entry['file'], entry['line'], entry['categories']) for entry in found['entries']],
                         [('crlf.txt', 2, ['secret']), ('odd.txt', 2, ['machine_path'])])

    def test_a_changed_file_is_listed_by_the_lines_the_commit_added(self):
        # S-359
        self.put('notes.md', ''.join(f'line {number}\n' for number in range(1, 41)) + HOME + '\n')
        self.start('public')
        lines = (self.root / 'notes.md').read_text(encoding='utf-8').split('\n')
        lines[4:4] = [MAC]
        lines[30] = WINDOWS_PATH
        added = self.commit('notes.md', '\n'.join(lines))
        entries, found = self.listed()
        self.assertEqual([(entry['commit'], entry['line']) for entry in found['entries']], [(added, 5), (added, 31)])

    def test_a_file_name_git_would_quote_is_read_as_it_is(self):
        # S-360
        self.start('public')
        name = '-a b \u8bf4\u660e = c.md'
        added = self.commit(name, HOME + '\n')
        self.assertEqual(self.listed()[1]['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': added, 'file': name, 'line': 1}])

    def test_a_project_below_the_top_of_its_repository_is_checked_with_the_whole_repository(self):
        # S-361
        self.top = self.root
        self.root = self.top / 'packages/app'
        self.start('public')
        (self.top / 'elsewhere.md').write_text(HOME + '\n', encoding='utf-8')
        added = self.commit()
        self.assertEqual(self.listed()[1]['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': added,
                                                        'file': 'elsewhere.md', 'line': 1}])

    def test_a_manifest_with_no_statement_and_no_option_is_not_checked_and_starts_no_program(self):
        # no scenario: this is the first of the points that wait for the owner under the open decisions of the plan
        self.start('public')
        self.commit('notes.md', HOME + '\n')
        self.put('docs/wiki/routes.json', json.dumps(plans.manifest()))
        with unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=AssertionError('no program is started')):
            code, report, printed = self.check()
        self.assertEqual((code, 'private_information' in report), (0, False))
        self.assertEqual(self.listed('--base', 'refs/remotes/origin/HEAD')[0], [('content', ['machine_path'])])
        self.assertEqual(self.listed('--visibility', 'internal')[1]['visibility'], {'stated': None, 'effective': 'internal', 'source': 'option'})
        self.assertEqual(self.listed('--snapshot')[0], [('content', ['machine_path'])])

    def test_git_that_does_not_answer_is_one_entry_and_the_check_still_ends(self):
        # S-362, S-363, S-483
        self.start('public')
        self.commit('notes.md', HOME + '\n')
        with unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=subprocess.TimeoutExpired('git', 1)):
            entries, found = self.listed()
        self.assertEqual(found['entries'], [{'place': 'history', 'categories': ['history_incomplete'],
                                             'reason': 'Git did not give the history in time'}])
        with unittest.mock.patch.object(wiki, 'git_program', side_effect=FileNotFoundError('git')):
            entries, found = self.listed()
        self.assertEqual(found['entries'][0]['reason'], 'Git is not installed or cannot be started')
        with unittest.mock.patch.object(wiki, 'history_git', side_effect=RuntimeError('an error nobody foresaw')):
            entries, found = self.listed()
        self.assertEqual((found['entries'], found['commits']), ([{'place': 'history', 'categories': ['history_incomplete'],
                                                                 'reason': 'Git gave an answer this check cannot read'}], 0))

    def test_a_file_name_that_is_kept_back_is_printed_by_no_other_list_of_check(self):
        # S-48: with the tree of the base given, check also lists the code files the branch added
        self.start('public')
        before = self.root.parent / (self.root.name + '-base')
        self.addCleanup(plans.shutil.rmtree, before, True)
        plans.shutil.copytree(self.root, before, ignore=plans.shutil.ignore_patterns('.git'))
        self.names()
        secret = token('ghp_', 36)
        self.commit('src/acme-internal.py', 'def one():\n    return 1\n')
        self.commit('src/' + secret + '.py', 'def two():\n    return 2\n')
        self.commit('src/plain.py', 'def three():\n    return 3\n')
        code, report, printed = self.check('--base-root', str(before))
        self.assertEqual((report['unrouted_additions']['total'], len(report['unrouted_additions']['files'])), (3, 3))
        self.assertIn('src/plain.py', report['unrouted_additions']['files'])
        self.assertEqual([entry['place'] for entry in report['private_information']['entries']], ['path', 'path'])
        self.assertEqual((printed.lower().count('acme-internal'), printed.count(secret)), (0, 0))

    def test_a_text_the_section_lists_by_place_is_printed_by_no_other_part_of_check(self):
        # S-475, S-476
        # the plan check quotes the state of a row, and a manifest that is not valid quotes what it looked for
        self.start('public')
        stated = json.loads((self.root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))['repository']
        self.names()
        self.commit('docs/wiki/orders.md', plans.GOOD.replace('| proposed | |', '| waiting for Acme-Internal | |'))
        code, report, printed = self.check()
        self.assertEqual([entry['place'] for entry in report['private_information']['entries']], ['content'])
        self.assertEqual(printed.lower().count('acme-internal'), 0, printed)
        self.assertIn(rules_module().KEPT_BACK, json.dumps(report['plan_sections']))
        changed = {**plans.manifest(), 'repository': stated}
        changed['routes'][0]['sources'][0] = {'id': 'impl', 'role': 'implementation', 'reason': 'the code',
                                              'path': 'src/orders.py', 'needle': 'call acme-internal now'}
        self.commit('docs/wiki/routes.json', json.dumps(changed))
        code, report, printed = self.check()
        self.assertEqual((code, report['ready'], 'private_information' in report), (1, False, True))
        self.assertEqual(printed.lower().count('acme-internal'), 0, printed)

    def test_what_is_kept_back_is_the_same_under_any_statement_and_an_allowed_string_is_printed(self):
        # S-477, S-478
        allowed, other = 'src/claude' + '.ai/chat/abc-123.py', 'src/claude' + '.ai/chat/abd-124.py'
        self.start('private', allowed=[allowed])
        before = self.root.parent / (self.root.name + '-base')
        self.addCleanup(plans.shutil.rmtree, before, True)
        plans.shutil.copytree(self.root, before, ignore=plans.shutil.ignore_patterns('.git'))
        self.names()
        self.commit('src/acme-internal.py', 'def one():\n    return 1\n')
        self.commit(allowed, 'def two():\n    return 2\n')
        self.commit(other, 'def three():\n    return 3\n')
        code, report, printed = self.check('--base-root', str(before))
        self.assertEqual((report['private_information']['ready'], report['private_information']['entries']), (True, []))
        files = report['unrouted_additions']['files']
        self.assertEqual((len(files), allowed in files, files.count(rules_module().KEPT_BACK)), (3, True, 2))
        self.assertEqual((printed.lower().count('acme-internal'), printed.count('abd-124')), (0, 0))

    def test_the_section_is_reported_when_the_wiki_itself_is_not_ready(self):
        # S-443
        self.start('public')
        self.commit('notes.md', HOME + '\n')
        stated = {'visibility': 'public', 'observed_at': TODAY.isoformat(), 'basis': 'seen'}
        self.put('docs/wiki/routes.json', json.dumps({**plans.manifest(), 'quality': {'min_structural_score': 100}, 'repository': stated}))
        code, report, printed = self.check()
        self.assertEqual((code, report['ready'], report['structural_minimum'] < 100, 'snapshot_stale' in report), (1, False, True, False))
        self.assertEqual([(entry['place'], entry['categories']) for entry in report['private_information']['entries']],
                         [('content', ['machine_path'])])

    def test_a_names_list_is_read_past_a_mark_at_its_start_and_blanks_around_a_name(self):
        # S-444, S-445
        self.start('public')
        self.commit('notes.md', 'by acme-internal\nand Other Name here\n')
        self.names(b'\xef\xbb\xbfacme-internal\r\n  Other Name \t\r\n\r\n')
        entries, found = self.listed()
        self.assertEqual((entries, found['names_checked']), ([('content', ['private_name'])] * 2, True))

    def test_a_names_list_that_starts_with_a_byte_order_mark_gives_its_first_name(self):
        # S-444
        self.start('public')
        self.commit('notes.md', 'by acme-internal\n')
        self.names(b'\xef\xbb\xbfacme-internal\r\n')
        entries, found = self.listed()
        self.assertEqual((entries, found['names_checked']), ([('content', ['private_name'])], True))

    def test_a_name_with_blanks_around_it_and_an_empty_line_after_it_is_one_name(self):
        # S-445
        self.start('public')
        self.commit('notes.md', 'and Other Name here\n')
        self.names(b'  Other Name \t\n\n')
        self.assertEqual(self.listed()[0], [('content', ['private_name'])])

    def test_a_line_of_the_names_list_that_starts_with_a_hash_is_a_name_too(self):
        # S-446
        self.start('public')
        self.commit('notes.md', 'see # internal for more\n')
        self.names(b'# internal\n')
        self.assertEqual(self.listed()[0], [('content', ['private_name'])])

    def test_a_names_list_of_more_than_1_mib_is_not_read(self):
        # S-447, S-448
        self.start('public')
        self.commit('notes.md', 'by acme-internal\n')
        self.names(b'acme-internal\n' + b'\n' * ((1 << 20) - 14))
        self.assertEqual(self.listed()[0], [('content', ['private_name'])])
        self.names(b'acme-internal\n' + b'\n' * ((1 << 20) - 13))
        entries, found = self.listed()
        self.assertEqual((entries, found['names_checked'], found['reasons']), ([], False, [UNREADABLE]))

    def test_a_git_that_does_not_know_the_fixed_options_is_said_to_be_too_old(self):
        # S-449
        self.start('public')
        self.commit('notes.md', 'fine\n')
        real = wiki.subprocess.run

        def old_git(argv, *args, **kwargs):
            if '--no-lazy-fetch' in argv:
                return subprocess.CompletedProcess(argv, 129, b'', b'unknown option: --no-lazy-fetch')
            if '--version' in argv:
                return subprocess.CompletedProcess(argv, 0, b'git version 2.39.2\n', b'')
            return real(argv, *args, **kwargs)
        with unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=old_git):
            self.assertEqual(self.listed()[1]['entries'], [{'place': 'history', 'categories': ['history_incomplete'],
                                                            'reason': 'Git 2.45 or newer is needed'}])
        # simulated: the options are given one that no Git knows, and the question about the version is answered for it
        with unittest.mock.patch.object(wiki, 'GIT_SAFE', wiki.GIT_SAFE + ('--no-such-option',)):
            with unittest.mock.patch.object(wiki, 'history_refusal', return_value='git_too_old'):
                self.assertEqual(self.listed()[1]['entries'], [{'place': 'history', 'categories': ['history_incomplete'],
                                                                'reason': 'Git 2.45 or newer is needed'}])
            self.assertEqual(self.listed()[1]['entries'][0]['reason'], 'the project is not in a Git repository that can be read')


class History(BranchCase):
    """What a local setting, a rare shape of history or an odd byte must not hide from the reading."""

    def raw(self, *args, given=None):
        """What Git prints for a query that takes or gives bytes."""
        done = subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *args],
                              input=given, capture_output=True, timeout=60, env=wiki.git_environment())
        self.assertEqual(done.returncode, 0, done.stderr.decode(errors='replace'))
        return done.stdout.strip()

    def test_a_grafts_file_does_not_shorten_the_branch(self):
        # S-434
        base = self.start('public')
        self.commit('n.txt', 'one\n' + HOME + '\n')
        self.commit('n.txt', 'one\n')
        head = self.commit('m.txt', 'fine\n')
        self.assertEqual((self.listed()[1]['commits'], self.listed()[0]), (3, [('content', ['machine_path'])]))
        inside = self.root / '.git/info/grafts'
        inside.parent.mkdir(exist_ok=True)
        inside.write_bytes((head + ' ' + base + '\n').encode())
        entries, found = self.listed()
        self.assertEqual((found['commits'], entries), (3, [('content', ['machine_path'])]))
        outside = self.root.parent / (self.root.name + '-grafts')
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        inside.replace(outside)
        os.environ['GIT_GRAFT_FILE'] = str(outside)
        entries, found = self.listed()
        self.assertEqual((found['commits'], entries), (3, [('content', ['machine_path'])]))

    def test_a_file_that_was_binary_is_read_whole_at_the_commit_that_makes_it_text(self):
        # S-435
        self.start('public')
        (self.root / 'data.txt').write_bytes(b'head\0\n' + HOME.encode() + b'\ntail\n')
        self.commit()
        (self.root / 'data.txt').write_bytes(b'head\n' + HOME.encode() + b'\ntail\n')
        second = self.commit()
        entries, found = self.listed()
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': second,
                                             'file': 'data.txt', 'line': 2}])
        self.assertEqual(found['binary_files'], 1)
        (self.root / 'data.txt').write_bytes(b'head\nplain\ntail\n')
        self.commit()
        self.assertEqual(len(self.listed()[1]['entries']), 1)  # a later change of the text file is read by its added lines

    def test_with_two_common_ancestors_no_commit_the_remote_holds_is_read(self):
        # S-436
        self.start('public')
        self.git('config', 'core.autocrlf', 'false')  # a merge writes the files out, and the next commit adds them all
        self.git('checkout', '-q', '-b', 'a')
        first = self.commit('a.txt', HOME + '\n')
        self.git('checkout', '-q', '-b', 'b', 'HEAD~1')
        self.commit('b.txt', MAC + '\n')
        self.git('checkout', '-q', 'a')
        self.assertFalse(self.merge('b'))
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.git('checkout', '-q', 'b')
        self.assertFalse(self.merge(first))
        self.commit('c.txt', 'fine\n')
        self.assertEqual(len(self.git('merge-base', '--all', 'HEAD', 'refs/remotes/origin/HEAD').split()), 2)
        entries, found = self.listed()
        self.assertEqual((found['commits'], entries), (int(self.git('rev-list', '--count', 'refs/remotes/origin/HEAD..HEAD')), []))
        self.assertEqual(found['commits'], 2)
        self.assertEqual((found['base'], sorted(found['bases'])),
                         (None, sorted(self.git('merge-base', '--all', 'HEAD', 'refs/remotes/origin/HEAD').split())))

    def test_a_diff_setting_of_the_callers_shell_does_not_change_the_reading(self):
        # S-437
        self.start('public')
        self.commit('f.txt', 'a\nb\nc\n')
        os.environ['GIT_DIFF_OPTS'] = '-u3'
        second = self.commit('f.txt', 'a\nb\nc\n' + HOME + '\n')
        entries, found = self.listed()
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': second,
                                             'file': 'f.txt', 'line': 4}])
        self.assertEqual(found['commits'], 2)

    def loose(self, name):
        """The file of a loose object, made writable so that it can be taken away."""
        path = self.root / '.git/objects' / name[:2] / name[2:]
        os.chmod(path, 0o700)
        return path

    def test_a_missing_object_is_said_to_be_what_may_be_wrong(self):
        # S-438
        self.start('public')
        self.commit('notes.md', 'one\n')
        middle = self.commit('notes.md', 'one\ntwo\n')
        self.commit('other.md', 'fine\n')
        self.assertEqual(self.listed()[0], [])
        # which query notices it first depends on the Git at hand: one that fails, or the one that asks for the objects
        words = ('Git could not give the history whole; objects may be missing', 'objects of the history are missing')
        for name in (middle + ':notes.md', middle + '^{tree}', middle):
            gone = self.loose(self.git('rev-parse', name))
            kept = gone.read_bytes()
            gone.unlink()
            entries, found = self.listed()
            self.assertEqual((entries, found['ready']), ([('history', ['history_incomplete'])], False), name)
            self.assertIn(found['entries'][0]['reason'], words, name)
            gone.write_bytes(kept)
            self.assertEqual(self.listed()[0], [], name)

    def test_paths_that_differ_only_in_bytes_that_are_not_utf8_are_counted_apart(self):
        # S-439
        self.start('public')
        binary = self.raw('hash-object', '-w', '--stdin', given=b'a\0b').decode()
        text = self.raw('hash-object', '-w', '--stdin', given=b'\xff line\n').decode()
        added = b''.join(b'100644 blob ' + blob.encode() + b'\t' + name + b'\0'
                         for blob, name in ((binary, b'b\xfe.bin'), (binary, b'b\xff.bin'), (text, b't\xfe.txt'), (text, b't\xff.txt')))
        tree = self.raw('mktree', '-z', given=self.raw('ls-tree', '-z', 'HEAD') + added).decode()
        self.git('update-ref', 'HEAD', self.raw('commit-tree', tree, '-p', 'HEAD', '-m', 'bytes').decode())
        for options in ((), ('--snapshot',)):
            entries, found = self.listed(*options)
            self.assertEqual((entries, found['binary_files'], [note['note'] for note in found['notes']]),
                             ([], 2, ['invalid_utf8', 'invalid_utf8']), options)

    def test_a_message_is_read_as_its_bytes_too_whatever_encoding_the_commit_names(self):
        # S-440
        self.start('public')
        for encoding in ('cp037', 'UTF-16', 'ISO-8859-1'):
            self.put('m.txt', encoding + '\n')
            self.git('add', '--all')
            self.git('-c', 'i18n.commitEncoding=' + encoding, 'commit', '-q', '-m', 'see ' + HOME)
            self.assertIn(b'encoding ' + encoding.encode(), self.raw('cat-file', 'commit', 'HEAD'))
            self.assertEqual(self.listed('--base', 'HEAD~1')[0], [('message', ['machine_path'])], encoding)

    def test_a_base_named_by_the_words_of_a_commit_message_is_read(self):
        # S-441
        self.start('public')
        self.commit('a.md', 'fine\n', message='first step')
        self.commit('notes.md', HOME + '\n', message='second')
        entries, found = self.listed('--base=:/first step')
        self.assertEqual((found['commits'], entries), (1, [('content', ['machine_path'])]))
        self.assertEqual(self.listed('--base=:/no such words')[1]['entries'][0]['reason'], 'the base revision cannot be read')


    def test_a_line_a_merge_moved_while_it_was_resolved_is_listed_at_the_merge_as_well(self):
        # S-442
        # a stated limit: the lines of a merge are told apart by their numbers against each parent
        self.start('public')
        self.git('config', 'core.autocrlf', 'false')
        self.commit('f.txt', 'a\nb\nc\nd\ne\n')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.git('checkout', '-q', '-b', 'side')
        side = self.commit('f.txt', 'a\n' + HOME + '\nb\nc\nd\ne\n')
        self.git('checkout', '-q', '-')
        self.commit('g.txt', 'fine\n')
        self.git('merge', '-q', '--no-ff', '--no-commit', 'side')
        merged = self.commit('f.txt', 'a\nb\nc\nd\ne\n' + HOME + '\n')
        entries, found = self.listed()
        self.assertEqual([(entry['commit'], entry['file'], entry['line']) for entry in found['entries']],
                         [(side, 'f.txt', 2), (merged, 'f.txt', 6)])
    def blob(self, content):
        return self.raw('hash-object', '-w', '--stdin', given=content).decode()

    def child(self, tree, *parents, message='made by hand'):
        """A commit of a tree on the given parents, which HEAD then names; its id."""
        made = self.raw('commit-tree', tree, *(part for parent in parents for part in ('-p', parent)), '-m', message).decode()
        self.git('update-ref', 'HEAD', made)
        return made

    def with_files(self, *rows):
        """The tree of HEAD with these (mode, blob, name) rows added or put in place of the ones of that name."""
        names = {name for _, _, name in rows}
        kept = b''.join(row + b'\0' for row in self.raw('ls-tree', '-z', 'HEAD').split(b'\0')
                        if row and row.partition(b'\t')[2] not in names)
        added = b''.join(mode + b' blob ' + blob.encode() + b'\t' + name + b'\0' for mode, blob, name in rows)
        return self.raw('mktree', '-z', given=kept + added).decode()

    def test_a_tree_that_holds_one_name_twice_is_not_taken_for_a_clean_history(self):
        # S-457, S-458
        # Git compares such a tree entry by entry, so the lines of the second entry cannot be told from the first's
        self.start('public')
        plain, changed, found = self.blob(b'one\ntwo\n'), self.blob(b'one\ntwo\nthree\n'), self.blob((HOME + '\nx\n').encode())

        def tree(*blobs):
            body = b''.join(b'100644 f\0' + bytes.fromhex(blob) for blob in blobs)
            return self.raw('hash-object', '-w', '-t', 'tree', '--literally', '--stdin', given=body).decode()
        first = self.child(tree(plain), 'HEAD')
        self.child(tree(changed, found), first)
        entries, report = self.listed('--base', first)
        self.assertEqual(report['entries'], [{'place': 'history', 'categories': ['history_incomplete'],
                                              'reason': 'a tree of the history holds one name twice'}])
        self.assertEqual(self.listed('--snapshot')[0], [('content', ['machine_path'])])

    def test_a_message_is_read_in_the_encoding_the_commit_names_and_says_when_bytes_were_replaced(self):
        # S-459, S-460, S-461
        self.start('public')
        self.names('z\u00e9lande-interne\n'.encode())
        parent, tree = self.git('rev-parse', 'HEAD'), self.git('rev-parse', 'HEAD^{tree}')

        def read_as(encoding, said):
            head = f'tree {tree}\nparent {parent}\nauthor t <t@example.invalid> 0 +0000\ncommitter t <t@example.invalid> 0 +0000\n'
            body = head.encode() + (b'encoding ' + encoding + b'\n' if encoding else b'') + b'\n' + said + b'\n'
            made = self.raw('hash-object', '-w', '-t', 'commit', '--literally', '--stdin', given=body).decode()
            self.git('update-ref', 'HEAD', made)
            entries, found = self.listed('--base', parent)
            return entries, [(note['note'], note.get('commit') == made) for note in found['notes']]
        named = 'ask z\u00e9lande-interne first'.encode('iso-8859-1')
        self.assertEqual(read_as(b'ISO-8859-1', named), ([('message', ['private_name'])], []))
        self.assertEqual(read_as(None, named), ([], [('message_invalid_utf8', True)]))
        self.assertEqual(read_as(b'UTF-8', named), ([], [('message_invalid_utf8', True)]))
        # a codec this Python lacks, or one that refuses the bytes, leaves the reading as UTF-8
        for encoding in (b'x-no-such', b'hex', b'idna', b'undefined'):
            self.assertEqual(read_as(encoding, ('see ' + HOME).encode()), ([('message', ['machine_path'])], []), encoding)
        self.assertEqual(read_as(b'idna', named), ([], [('message_invalid_utf8', True)]))

    def alone(self, form):
        """A branch that shares no commit with the remote, in a repository whose ids have this form."""
        self.git('init', '-q', '--object-format=' + form)
        self.start('public')
        self.git('checkout', '-q', '--orphan', 'alone')
        first = self.commit('notes.md', HOME + '\n')
        self.assertEqual(len(first), 40 if form == 'sha1' else 64)
        self.assertEqual(self.listed()[1]['entries'], [{
            'place': 'history', 'categories': ['history_incomplete'],
            'reason': 'HEAD shares no commit with refs/remotes/origin/HEAD; name the base with --base'}])
        # the first commit of a history is read whole, against a tree that holds nothing
        entries, found = self.listed('--base', 'refs/remotes/origin/HEAD')
        self.assertEqual((found['commits'], found['entries']), (1, [
            {'place': 'content', 'categories': ['machine_path'], 'commit': first, 'file': 'notes.md', 'line': 1}]))

    def test_a_branch_that_shares_no_commit_with_the_remote_says_so_and_is_read_from_a_named_base(self):
        # S-462, S-463
        self.alone('sha1')

    def test_ids_of_the_longer_form_are_read_the_same_way(self):
        # S-464
        self.alone('sha256')

    def test_a_link_a_mode_and_a_type_change_are_read_as_git_gives_them(self):
        # S-465, S-466, S-467
        self.start('public')
        path = self.blob(HOME.encode())
        first = self.child(self.with_files((b'120000', path, b'link'), (b'100644', self.blob(b'fine\n'), b'z.txt')), 'HEAD',
                           message='a link whose target is a path')
        self.assertEqual([(entry['commit'], entry['file'], entry['line']) for entry in self.listed()[1]['entries']], [(first, 'link', 1)])
        file = self.blob((HOME + '\nmore\n').encode())
        # the patch of a pair is asked for where it changes a file, and a type change stands in it as two blocks
        second = self.child(self.with_files((b'100644', file, b'link'), (b'100644', self.blob(b'fine\nmore\n'), b'z.txt')), first,
                            message='the link becomes a file')
        third = self.child(self.with_files((b'100755', file, b'link')), second, message='only the mode changes')
        entries, found = self.listed()
        # a stated limit: a file whose type changes is read whole, so a line it held before is listed again
        self.assertEqual(([(entry['commit'], entry['file'], entry['line']) for entry in found['entries']], found['commits']),
                         ([(first, 'link', 1), (second, 'link', 1)], 3))
        self.assertNotEqual(third, second)

    def test_a_file_without_a_final_newline_is_read_past_the_mark_git_prints_for_it(self):
        # S-468, S-469
        self.start('public')
        first = self.child(self.with_files((b'100644', self.blob(('a\n' + HOME).encode()), b'n.txt')), 'HEAD')
        second = self.child(self.with_files((b'100644', self.blob(('a\n' + HOME + '\n').encode()), b'n.txt')), first)
        self.child(self.with_files((b'100644', self.blob(('a\n' + HOME + '\nb').encode()), b'n.txt')), second)
        entries, found = self.listed()
        # a stated limit: the commit that only adds the missing newline lists the last line again
        self.assertEqual(([(entry['commit'], entry['file'], entry['line']) for entry in found['entries']], found['commits']),
                         ([(first, 'n.txt', 2), (second, 'n.txt', 2)], 3))

    def test_a_merge_of_three_lists_nothing_one_of_its_parents_holds(self):
        # S-470
        self.start('public')
        self.git('checkout', '-q', '-b', 'one')
        self.commit('a.txt', 'fine\n')
        self.git('checkout', '-q', '-b', 'two', 'HEAD~1')
        self.commit('b.txt', 'fine\n')
        self.git('checkout', '-q', '-b', 'three', 'HEAD~1')
        third = self.commit('c.txt', HOME + '\n')
        self.git('checkout', '-q', 'one')
        self.git('merge', '-q', '--no-ff', '--no-edit', 'two', 'three')
        self.assertEqual(len(self.git('rev-list', '--parents', '-1', 'HEAD').split()), 4)
        entries, found = self.listed()
        self.assertEqual(([(entry['commit'], entry['file'], entry['line']) for entry in found['entries']], found['commits']),
                         ([(third, 'c.txt', 1)], 4))

    def test_a_merge_with_a_parent_that_held_the_file_as_binary_lists_only_what_the_merge_wrote(self):
        # S-471
        self.start('public')
        self.git('checkout', '-q', '-b', 'text')
        text = self.commit('d.bin', 'x\n' + HOME + '\n')
        self.git('checkout', '-q', '-b', 'binary', 'HEAD~1')
        (self.root / 'd.bin').write_bytes(b'a\0b')
        self.commit()
        self.assertTrue(self.merge('text'))
        self.commit('d.bin', 'x\n' + HOME + '\nmore\n')
        self.assertEqual(len(self.git('rev-list', '--parents', '-1', 'HEAD').split()), 3)
        entries, found = self.listed()
        self.assertEqual(([(entry['commit'], entry['file'], entry['line']) for entry in found['entries']], found['commits'], found['binary_files']),
                         ([(text, 'd.bin', 2)], 3, 1))

    def test_a_file_is_binary_by_a_nul_among_its_first_8000_bytes(self):
        # S-472, S-473
        self.start('public')
        start = (HOME + '\n').encode()
        inside = start + b'a' * (7999 - len(start)) + b'\0\n'
        self.assertEqual((inside.index(b'\0'), len(inside)), (7999, 8001))
        self.child(self.with_files((b'100644', self.blob(inside), b'inside.dat'), (b'100644', self.blob(b'\n' + inside), b'after.dat')), 'HEAD')
        entries, found = self.listed()
        self.assertEqual(([(entry['file'], entry['line']) for entry in found['entries']], found['binary_files']), ([('after.dat', 2)], 1))

    def test_a_variable_that_redirects_git_or_names_other_attributes_does_not_change_the_reading(self):
        # S-474
        self.start('public')
        self.commit('f.txt', 'a\n')
        self.commit('f.txt', 'a\n' + HOME + '\n')  # a changed file is read with the attributes Git has for it
        plain = self.listed()[1]
        self.assertEqual(len(plain['entries']), 1)
        kept = self.root.parent / (self.root.name + '-redirected')
        self.addCleanup(lambda: kept.unlink(missing_ok=True))
        os.environ.update(GIT_ATTR_SOURCE='no-such-revision', GIT_REDIRECT_STDOUT=str(kept), GIT_REDIRECT_STDERR=str(kept))
        self.assertEqual((self.listed()[1], kept.exists()), (plain, False))
        self.assertEqual((self.listed('--snapshot')[0], kept.exists()), ([('content', ['machine_path'])], False))


class Gate(unittest.TestCase):
    """The pre-push command, which CI runs too, tells each `check` of this repository where the branch starts, so the
    commits that are read do not depend on whether a checkout has `origin/HEAD`."""

    def setUp(self):
        if not (ROOT / '.git').exists():
            self.skipTest('These tests read the Git checkout of this repository')
        spec = importlib.util.spec_from_file_location('private_information_prepush', ROOT / 'scripts/prepush.py')
        self.prepush = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.prepush)

    def checks(self, base, on_main=True):
        """The arguments of every `check` of this repository that the steps start for a base, by step name, on main
        itself or on a branch that holds commits main does not; with None the repository of the script is asked."""
        started = []

        def run(*args, **more):
            started.append(args)
            return SimpleNamespace(returncode=0, stdout='{}', stderr='')
        found = {}
        with contextlib.ExitStack() as replaced:
            replaced.enter_context(unittest.mock.patch.object(self.prepush, 'run', run))
            replaced.enter_context(unittest.mock.patch.object(self.prepush, 'base_tree'))
            replaced.enter_context(unittest.mock.patch.object(self.prepush, 'route_ids', return_value=set()))
            if on_main is not None:
                replaced.enter_context(unittest.mock.patch.object(self.prepush, 'on_main', return_value=on_main, create=True))
            for name, step in self.prepush.steps(SimpleNamespace(no_tests=True, base=base, report=None)):
                if name in ('check --reviews', 'base comparison', 'fixture check'):
                    del started[:]
                    step()
                    found[name] = [args[1:] for args in started if 'check' in args]
        return found

    def test_on_a_branch_both_checks_read_every_commit_main_does_not_hold(self):
        # S-364, S-450
        # a push is compared with the commit it replaced, and a line an earlier push added must still be read
        for base in ('HEAD', 'HEAD~1', 'none'):
            found = self.checks(base, on_main=False)
            self.assertEqual(found['check --reviews'], [('check', '--root', '.', '--reviews', '--base', 'refs/remotes/origin/main')], base)
            self.assertEqual([compared[5:] for compared in found['base comparison']], [] if base == 'none' else [('--base', 'refs/remotes/origin/main')], base)

    def test_a_check_that_fails_for_private_information_says_so_before_anything_else(self):
        # S-451, S-452, S-453
        entries = [{'place': 'content', 'categories': ['machine_path'], 'commit': 'c' * 40, 'file': 'a.md', 'line': 3},
                   {'place': 'path', 'categories': ['private_name', 'secret'], 'commit': 'c' * 40, 'file_number': 2},
                   {'place': 'content', 'categories': ['machine_path'], 'commit': 'c' * 40, 'file': 'b.md', 'line': 1}]
        words = 'private information: 3 entries (machine_path 2, private_name 1, secret 1)'
        for private, expected in (({'ready': False, 'entries': entries, 'reasons': []}, True),
                                  ({'ready': False, 'entries': [], 'reasons': ['why']}, 'private information: not ready (why)'),
                                  ({'ready': True, 'entries': [], 'reasons': []}, False), (None, False)):
            report = {'ready': False, 'filler': ['line'] * 200, **({'private_information': private} if private is not None else {})}

            def run(*args, **more):
                return SimpleNamespace(returncode=1, stdout=json.dumps(report, indent=2), stderr='')
            with unittest.mock.patch.object(self.prepush, 'run', run), unittest.mock.patch.object(self.prepush, 'base_tree'), \
                    unittest.mock.patch.object(self.prepush, 'route_ids', return_value=set()):
                for name, step in self.prepush.steps(SimpleNamespace(no_tests=True, base='HEAD', report=None)):
                    if name in ('check --reviews', 'base comparison'):
                        status, detail = step()
                        self.assertEqual(status, 'FAIL')
                        self.assertEqual('private information' in detail, bool(expected), (name, private))
                        if expected:
                            self.assertIn(words if expected is True else expected, detail)
                            self.assertNotIn('a.md', detail.split('last lines')[0])

    def test_both_checks_of_this_repository_are_told_the_base_of_the_branch(self):
        # S-365
        head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, check=True).stdout.decode().strip()
        found = self.checks('HEAD')
        self.assertEqual(found['check --reviews'], [('check', '--root', '.', '--reviews', '--base', 'HEAD')])
        compared, = found['base comparison']
        self.assertEqual((compared[:4], compared[5:]), (('check', '--root', '.', '--base-root'), ('--base', head)))
        self.assertEqual(found['fixture check'], [('check', '--root', self.prepush.FIXTURE)])

    def test_a_first_push_without_a_base_is_read_from_where_it_left_main(self):
        # S-364
        found = self.checks('none', on_main=False)
        self.assertEqual(found['check --reviews'], [('check', '--root', '.', '--reviews', '--base', 'refs/remotes/origin/main')])
        self.assertEqual(found['base comparison'], [])


    def test_main_is_the_branch_of_the_remote_whatever_else_has_its_short_name(self):
        # S-364, S-365, S-450, S-479, S-480
        if not git_is_new_enough():
            self.skipTest('This test needs Git 2.45 or newer')
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()

        def git(*args):
            done = subprocess.run(['git', '-C', str(root), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid',
                                   '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=', *args], stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=60, env=wiki.git_environment())
            self.assertEqual(done.returncode, 0, done.stderr.decode(errors='replace'))
            return done.stdout.decode().strip()
        git('init', '-q')
        git('commit', '-q', '--allow-empty', '-m', 'on main')
        main = git('rev-parse', 'HEAD')
        git('update-ref', 'refs/remotes/origin/main', main)
        git('commit', '-q', '--allow-empty', '-m', 'on the branch')
        with unittest.mock.patch.object(self.prepush, 'ROOT', root):
            self.assertEqual((self.prepush.on_main(), self.prepush.private_base('HEAD~1')), (False, 'refs/remotes/origin/main'))
            found = self.checks('HEAD~1', on_main=None)  # the steps themselves, in this state of the names
            self.assertEqual(found['check --reviews'], [('check', '--root', '.', '--reviews', '--base', 'refs/remotes/origin/main')])
            self.assertEqual([compared[5:] for compared in found['base comparison']], [('--base', 'refs/remotes/origin/main')])
            # a tag or a local branch of the short name is what Git would take first
            git('tag', 'origin/main', 'HEAD')
            git('branch', 'origin/main', 'HEAD')
            self.assertEqual((self.prepush.on_main(), self.prepush.private_base('HEAD~1')), (False, 'refs/remotes/origin/main'))
            found = self.checks('HEAD~1', on_main=None)  # the steps themselves, in this state of the names
            self.assertEqual(found['check --reviews'], [('check', '--root', '.', '--reviews', '--base', 'refs/remotes/origin/main')])
            self.assertEqual([compared[5:] for compared in found['base comparison']], [('--base', 'refs/remotes/origin/main')])
            git('update-ref', 'refs/remotes/origin/main', 'HEAD')
            self.assertEqual((self.prepush.on_main(), self.prepush.private_base(main), self.prepush.private_base('none')),
                             (True, main, 'refs/remotes/origin/main'))
            git('update-ref', '-d', 'refs/remotes/origin/main')
            self.assertEqual((self.prepush.on_main(), self.prepush.private_base(main)), (False, 'refs/remotes/origin/main'))


class ThisRepository(unittest.TestCase):
    """This repository states its own visibility, and what it holds lists nothing under the stricter rules."""

    def setUp(self):
        if not (ROOT / '.git').exists():
            self.skipTest('These tests read the Git checkout of this repository')
        if not git_is_new_enough():
            self.skipTest('These tests need Git 2.45 or newer, which knows --no-lazy-fetch')

    def test_the_manifest_states_public_with_the_day_and_place_of_the_observation(self):
        # S-366
        stated = json.loads((ROOT / 'docs/wiki/routes.json').read_text(encoding='utf-8')).get('repository', {})
        self.assertEqual(stated.get('visibility'), 'public')
        self.assertRegex(stated.get('observed_at', ''), r'^\d{4}-\d{2}-\d{2}$')
        self.assertTrue(stated.get('basis', '').strip())

    def test_every_tracked_file_of_the_commit_lists_nothing(self):
        # S-367
        # the section alone, as check builds it for --snapshot; no test runs the whole `check --snapshot` on this repository
        manifest = json.loads((ROOT / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        with unittest.mock.patch.dict(os.environ, {'PROJECT_WIKI_PRIVATE_NAMES': ''}):
            found = wiki.private_information(ROOT, manifest, SimpleNamespace(base=None, snapshot=True, visibility=None))
        self.assertEqual((found['mode'], found['visibility']['effective'] in ('public', 'unknown'), found['entries'], found['reasons']),
                         ('snapshot', True, [], []))


def rules_module():
    """The module under test, loaded when a test asks, so that a missing module fails that test and no other."""
    return SimpleNamespace(**runpy.run_path(str(ROOT / 'project-wiki/scripts/private_information.py')))  # as the helper loads it


class Categories(unittest.TestCase):
    """What one line of text holds, by the definitions of R-24; the answer is a tuple of fixed words."""

    def setUp(self):
        self.rules = rules_module()

    def found(self, line, strict=True, names=(), allowed=()):
        rules = self.rules.Rules(strict=strict, names=self.rules.names_pattern(names), allowed=frozenset(allowed))
        return self.rules.categories(line, rules)

    def test_a_machine_path_starts_with_one_of_the_five_forms(self):
        # S-378, S-379
        for line in (WINDOWS_PATH, 'c:\\us' + 'ers\\alice\\notes.md', 'X:\\US' + 'ERS\\alice\\', HOME, MAC, '/us' + 'ers/alice/x', SHARE,
                     'see ' + HOME + ' for more', 'dir=' + HOME, 'root: ' + MAC, 'file://' + HOME, '(' + HOME + ')', '\u7528' + HOME):
            self.assertEqual(self.found(line), ('machine_path',), line)

    def test_a_windows_path_written_with_doubled_backslashes_is_a_machine_path(self):
        # S-380, S-381
        self.assertEqual(self.found('"C:\\\\Us' + 'ers\\\\alice\\\\notes.md"'), ('machine_path',))
        self.assertEqual(self.found("re.compile('" + '\\\\d+' + '\\\\s' + '\\\\w' + "')"), ())  # a share is read by the letter only

    def test_the_name_of_a_drive_form_may_hold_single_blanks_inside(self):
        # S-382, S-421, S-422, S-423, S-424, S-425
        # a Windows profile folder is often named with a blank; an account of the other systems is not, and a share
        # form with blanks would read runs of escapes in ordinary text as paths
        named = 'C:/Us' + 'ers/alice b/notes.md'
        for line in (named, 'C:\\Us' + 'ers\\alice b\\notes.md', '"' + named + '"', 'see ' + named + ' there',
                     'C:/Us' + 'ers/alice b c/x'):
            self.assertEqual(self.found(line), ('machine_path',), line)
        for line in ('C:/Us' + 'ers/ alice/x', 'C:/Us' + 'ers/alice /x', 'C:/Us' + 'ers/alice  b/x', '/Us' + 'ers/alice b/notes.md',
                     '/ho' + 'me/alice b/x', '\\\\' + 'fileserver\\share name', '\\\\' + 'fileserver\\Shared Documents\\a.txt',
                     '"a\\\\' + '&#0; |' + '\\n| T-2 | Totals |' + '\\n"'):
            self.assertEqual(self.found(line), (), line)
        self.assertEqual(self.found('see ' + named + ' there', allowed=(named,)), ())
        self.assertEqual(self.found('C:/Us' + 'ers/alice b/My Documents/a.txt', allowed=('C:/Us' + 'ers/alice b/My',)), ())
        self.assertEqual(self.found(named, allowed=('C:/Us' + 'ers/alice',)), ('machine_path',))

    def test_a_path_right_after_an_escape_a_flag_letter_or_a_colour_code_is_read(self):
        # S-383, S-426, S-427, S-428, S-429
        doubled = 'C:\\\\Us' + 'ers\\\\alice\\\\a.py'
        for line in ('"trace": "failed at\\n' + HOME + '"', 'a\\t' + MAC, 'x\\r' + HOME, '"at\\n' + doubled + '"', 'b\\n' + WINDOWS_PATH,
                     'gcc -I' + HOME + ' -o a', '-L' + MAC, 'cl -I' + WINDOWS_PATH,
                     '\x1b[0m' + HOME, '\x1b[1;31m' + WINDOWS_PATH, '\x1b[m' + MAC):
            self.assertEqual(self.found(line), ('machine_path',), line)
        for line in ('src' + HOME, 'item' + HOME, 'x-I' + HOME, 'a-b' + HOME, 'in' + HOME, '10m' + 'C:\\Us' + 'ers\\alice\\x'):
            self.assertEqual(self.found(line), (), line)

    def test_a_drive_form_with_doubled_backslashes_is_allowed_by_the_string_with_single_ones(self):
        # S-430, S-431
        single, doubled = 'C:\\Us' + 'ers\\alice\\notes.md', 'C:\\\\Us' + 'ers\\\\alice\\\\notes.md'
        self.assertEqual(self.found('"' + doubled + '"', allowed=(single,)), ())
        self.assertEqual(self.found('"' + doubled + '"', allowed=(doubled,)), ())
        self.assertEqual(self.found(single, allowed=(doubled,)), ('machine_path',))
        self.assertEqual(self.found('"' + doubled + 'x"', allowed=(single,)), ('machine_path',))

    def test_what_only_resembles_a_machine_path_is_not_one(self):
        # S-382, S-383, S-384, S-385, S-386
        for line in ('/ho' + 'me/alice', '/HO' + 'ME/alice/x.md', '/ho' + 'me/<user>/x.md', 'https://example.com' + HOME,
                     'src' + HOME, '~' + HOME, '.' + HOME, 'abC:\\Us' + 'ers\\alice\\x', 'C:/Us' + 'ers/alice', 'C:/Us' + 'ers/ alice/x',
                     '/ho' + 'me//x', '\\\\' + 'fileserver\\share', 'a\\\\' + 'fileserver\\share\\a.txt'):
            self.assertEqual(self.found(line), (), line)

    def test_a_secret_looking_string_has_one_of_the_listed_shapes(self):
        # S-387, S-388, S-389, S-390, S-391, S-392, S-393, S-394
        for prefix in ('ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_', 'github_pat_', 'xoxa-', 'xoxb-', 'xoxp-', 'sk-ant-'):
            self.assertEqual(self.found(token(prefix, 20)), ('secret',), prefix)
            self.assertEqual(self.found(token(prefix, 19)), (), prefix)
            self.assertEqual(self.found('key = "' + token(prefix, 36, 'Z') + '"'), ('secret',), prefix)
        self.assertEqual(self.found(token('AKIA', 16, 'A')), ('secret',))
        self.assertEqual(self.found(token('AKIA', 12, '7') + 'ABCD'), ('secret',))
        self.assertEqual(self.found(token('AKIA', 15, 'A')), ())
        self.assertEqual(self.found(token('AKIA', 17, 'A')), ('secret',))  # 16 or more
        self.assertEqual(self.found(token('AKIA', 16, 'a')), ())
        begin, end = '-----BEGIN', 'PRIVATE KEY-----'
        self.assertEqual(self.found(begin + ' RSA ' + end), ('secret',))
        self.assertEqual(self.found(begin + ' ' + end), ('secret',))
        self.assertEqual(self.found(begin + ' anything at all ' + end), ('secret',))
        self.assertEqual(self.found(begin + ' CERTIFICATE-----'), ())
        self.assertEqual(self.found(begin + ' rsa ' + end + '\r'), ('secret',))  # a line Git ended with LF keeps its CR
        self.assertEqual(self.found('\ufeff' + begin + ' rsa ' + end), ('secret',))  # the first line of a file with a mark
        self.assertEqual(self.found('\ufeff' + begin + ' rsa ' + end + '\r', strict=False), ('secret',))

    def test_a_key_block_marker_is_found_inside_a_line_too(self):
        # S-395, S-396
        begin, end = '-----BEGIN', 'PRIVATE KEY-----'
        for line in ('    ' + begin + ' RSA ' + end, '"private_key": "' + begin + ' ' + end + '\\nMIIE"', begin + ' OPENSSH ' + end + ' and more'):
            self.assertEqual(self.found(line), ('secret',), line)
        self.assertEqual(self.found('a line that starts with `' + begin + '` and ends with `' + end + '`'), ())

    def test_a_dash_counts_in_the_shapes_whose_prefix_ends_in_one(self):
        # S-397, S-398, S-399
        for prefix in ('xoxa-', 'xoxb-', 'xoxp-', 'sk-ant-'):
            self.assertEqual(self.found(prefix + 'api03-' + 'a' * 14), ('secret',), prefix)
            self.assertEqual(self.found(prefix + 'api03-' + 'a' * 13), (), prefix)
        self.assertEqual(self.found('ghp_' + 'a' * 10 + '-' + 'a' * 10), ())

    def test_a_private_session_link_is_one_of_five_prefixes_and_something_after_it(self):
        # S-400, S-401, S-402, S-403, S-404
        for prefix in ('claude' + '.ai/chat/', 'claude' + '.ai/code/', 'chatgpt' + '.com/c/', 'chatgpt' + '.com/share/', 'codex:' + '//threads/'):
            self.assertEqual(self.found('see https://' + prefix + 'abc-123_x'), ('session_link',), prefix)
            self.assertEqual(self.found(prefix + 'a'), ('session_link',), prefix)
            self.assertEqual(self.found('`' + prefix + '` and a name after it'), (), prefix)
            self.assertEqual(self.found(prefix), (), prefix)
        self.assertEqual(self.found('claude' + '.ai/settings/abc'), ())
        self.assertEqual(self.found('notclaude' + '.ai/chat/abc'), ('session_link',))  # whatever stands before the prefix

    def test_a_private_name_is_matched_as_a_whole_word_in_any_case(self):
        # S-405, S-406, S-407, S-408
        for line in ('ACME-Internal', 'the acme-internal project', 'notes-acme-internal.md', '(Acme-Internal)', '\u7528acme-internal\u7684',
                     '\u00e9acme-internal', 'acme-internal\u00e9', 'acme-internal\uff19'):
            self.assertEqual(self.found(line, names=NAMES), ('private_name',), line)
        for line in ('acme-internals', 'xacme-internal', 'acme-internal_2', '_acme-internal', '7acme-internal', 'acme internal'):
            self.assertEqual(self.found(line, names=NAMES), (), line)
        self.assertEqual(self.found('ACME-Internal'), ())  # without a list no name is looked for

    def test_a_name_is_found_whichever_way_its_accents_are_written(self):
        # S-432, S-433
        composed, apart = 'Jos\u00e9 Mu\u00f1oz', 'Jose\u0301 Mun\u0303oz'
        self.assertEqual(self.found('by ' + apart + ' today', names=(composed,)), ('private_name',))
        self.assertEqual(self.found('by ' + composed + ' today', names=(apart,)), ('private_name',))
        self.assertEqual(self.found('by Jose Munoz today', names=(composed,)), ())
        composed, apart = 'acm\u00e9-internal', 'acme\u0301-internal'
        self.assertEqual(self.found('by ' + apart + ' today', names=(composed,)), ('private_name',))
        self.assertEqual(self.found('by acme-internal today', names=(composed,)), ())

    def test_a_name_is_read_as_text_and_no_name_gives_no_pattern(self):
        # S-409
        self.assertEqual(self.found('a.c', names=('a.c',)), ('private_name',))
        self.assertEqual(self.found('abc', names=('a.c',)), ())
        self.assertIsNone(self.rules.names_pattern(()))
        self.assertIsNone(self.rules.names_pattern(('',)))

    def test_a_line_with_several_kinds_names_each_once_in_a_fixed_order(self):
        # S-410
        line = ' '.join([token('ghp_', 36), HOME, MAC, LINK, 'acme-internal'])
        self.assertEqual(self.found(line, names=NAMES), ('machine_path', 'private_name', 'secret', 'session_link'))

    def test_under_a_valid_private_statement_only_secret_looking_strings_are_named(self):
        # S-411
        line = ' '.join([token('ghp_', 36), HOME, LINK, 'acme-internal'])
        self.assertEqual(self.found(line, strict=False, names=NAMES), ('secret',))
        self.assertEqual(self.found(HOME, strict=False), ())

    def test_an_allowed_string_is_dropped_only_where_the_whole_segment_equals_it(self):
        # S-412, S-413, S-414
        allowed = (WINDOWS_PATH,)
        self.assertEqual(self.found(WINDOWS_PATH, allowed=allowed), ())
        self.assertEqual(self.found('open "' + WINDOWS_PATH + '" first', allowed=allowed), ())
        self.assertEqual(self.found('\u201c' + WINDOWS_PATH + '\u201d', allowed=allowed), ())
        self.assertEqual(self.found(WINDOWS_PATH + 's', allowed=allowed), ('machine_path',))
        self.assertEqual(self.found(WINDOWS_PATH[:-1], allowed=allowed), ('machine_path',))
        self.assertEqual(self.found(WINDOWS_PATH + ' ' + HOME, allowed=allowed), ('machine_path',))

    def test_an_allowed_link_is_dropped_only_where_the_whole_word_around_it_equals_it(self):
        # S-415, S-416, S-417
        self.assertEqual(self.found(LINK, allowed=(LINK,)), ())
        self.assertEqual(self.found('see (' + LINK + ') first', allowed=(LINK,)), ())
        self.assertEqual(self.found(LINK + 'x', allowed=(LINK,)), ('session_link',))
        self.assertEqual(self.found(LINK + '.', allowed=(LINK,)), ('session_link',))
        self.assertEqual(self.found(LINK, allowed=(LINK[len('https://'):],)), ('session_link',))
        self.assertEqual(self.found(LINK + ' ' + LINK + '2', allowed=(LINK,)), ('session_link',))

    def test_a_secret_looking_string_and_a_private_name_are_listed_though_allowed(self):
        # S-418
        secret = token('ghp_', 36)
        self.assertEqual(self.found(secret, allowed=(secret,)), ('secret',))
        self.assertEqual(self.found('acme-internal', names=NAMES, allowed=NAMES), ('private_name',))

    def test_the_module_lists_none_of_its_own_lines(self):
        # S-419
        source = (ROOT / 'project-wiki/scripts/private_information.py').read_text(encoding='utf-8')
        hits = [number for number, line in enumerate(source.split('\n'), 1) if self.found(line)]
        self.assertEqual(hits, [])

    def test_this_file_lists_none_of_its_own_lines(self):
        # S-419
        hits = [number for number, line in enumerate(Path(__file__).read_text(encoding='utf-8').split('\n'), 1) if self.found(line)]
        self.assertEqual(hits, [])


class Statement(unittest.TestCase):
    """Which visibility is in force: what the manifest states, how old the observation is, what the command line asks."""
    TODAY = date(2026, 12, 23)

    def setUp(self):
        self.rules = rules_module()

    def effective(self, visibility=None, days=0, option=None):
        stated = visibility and {'visibility': visibility, 'observed_at': (self.TODAY - timedelta(days=days)).isoformat(), 'basis': 'seen'}
        return self.rules.effective_visibility(stated, self.TODAY, option)

    def test_the_day_is_the_latest_calendar_date_in_use_anywhere(self):
        # S-454, S-455
        import datetime as real

        class At(real.datetime):
            hour = 0

            @classmethod
            def now(cls, zone=None):
                return cls(2026, 12, 23, cls.hour, 59 if cls.hour == 9 else 0, tzinfo=zone)
        with unittest.mock.patch.object(real, 'datetime', At):
            for At.hour, day in ((0, 23), (9, 23), (10, 24), (23, 24)):
                self.assertEqual(wiki.visibility_today(), date(2026, 12, day), At.hour)

    def test_all_questions_to_git_share_one_time(self):
        # S-456
        clock, asked = [1000.0], []

        def history_git(root, *args, timeout, raw, given=None):
            asked.append(timeout)
            clock[0] += 20
            return 0, b'false\n' if '--is-shallow-repository' in args else b'a' * 40 + b'\n'
        helper = SimpleNamespace(time=SimpleNamespace(monotonic=lambda: clock[0]), history_git=history_git,
                                 visibility_today=lambda: self.TODAY, history_refusal=lambda *args, **more: 'not_a_repository')
        with unittest.mock.patch.dict(os.environ, {'PROJECT_WIKI_PRIVATE_NAMES': ''}):
            found = self.rules.section(helper, ROOT, {})
        self.assertEqual((asked, self.rules.SECONDS), ([30, 10], 30))
        self.assertEqual(found['entries'], [{'place': 'history', 'categories': ['history_incomplete'],
                                             'reason': 'Git did not give the history in time'}])

    def test_a_statement_in_force_is_taken_as_written(self):
        # S-368
        for visibility, strict in (('public', True), ('internal', True), ('private', False)):
            self.assertEqual(self.effective(visibility), {'stated': visibility, 'effective': visibility, 'strict': strict,
                                                          'source': 'manifest', 'reason': None})

    def test_no_statement_is_unknown_and_strict(self):
        # S-38
        self.assertEqual(self.effective(), {'stated': None, 'effective': 'unknown', 'strict': True, 'source': 'manifest',
                                            'reason': 'not_stated'})
        self.assertEqual(self.rules.effective_visibility({}, self.TODAY, None)['reason'], 'not_stated')

    def test_an_observation_older_than_30_days_is_unknown_and_exactly_30_days_still_holds(self):
        # S-369
        # S-45 and S-54
        self.assertEqual(self.effective('private', days=31), {'stated': 'private', 'effective': 'unknown', 'strict': True,
                                                              'source': 'manifest', 'reason': 'observation_expired'})
        self.assertEqual((self.effective('private', days=30)['effective'], self.effective('private', days=30)['strict']), ('private', False))
        self.assertEqual(self.effective('public', days=400)['reason'], 'observation_expired')

    def test_the_stricter_of_the_statement_and_the_option_is_in_force(self):
        # S-370, S-371
        # S-46
        self.assertEqual(self.effective('private', option='public'), {'stated': 'private', 'effective': 'public', 'strict': True,
                                                                      'source': 'option', 'reason': None})
        self.assertEqual(self.effective('private', option='internal')['effective'], 'internal')
        self.assertEqual(self.effective(option='public'), {'stated': None, 'effective': 'public', 'strict': True, 'source': 'option',
                                                           'reason': None})
        self.assertEqual(self.effective('private', option='private')['strict'], False)

    def test_an_option_never_relaxes_what_the_manifest_gives(self):
        # S-372, S-373
        for visibility, days, effective in (('public', 0, 'public'), ('internal', 0, 'internal'), (None, 0, 'unknown'), ('private', 31, 'unknown')):
            found = self.effective(visibility, days=days, option='private')
            self.assertEqual((found['effective'], found['strict'], found['source']), (effective, True, 'manifest'), visibility)


class Report(unittest.TestCase):
    """What is listed for a reading of commits that a test builds by hand: no repository is needed."""

    def setUp(self):
        self.rules = rules_module()

    def reading(self, *commits, mode='branch', **more):
        made = [self.rules.Commit(f'{number:040x}', message, tuple(files)) for number, (message, files) in enumerate(commits, 1)]
        return self.rules.Reading(mode, tuple(made), **{'base': '0' * 40, 'head': f'{len(made):040x}', **more})

    def change(self, path, *lines, number=1, **more):
        return self.rules.FileChange(number, path, lines=tuple(lines), **more)

    def scan(self, reading, visibility='public', days=0, **more):
        today = date(2026, 12, 23)
        stated = visibility and {'visibility': visibility, 'observed_at': (today - timedelta(days=days)).isoformat(), 'basis': 'seen'}
        return self.rules.scan(reading, self.rules.effective_visibility(stated, today, None), **more)

    def test_an_added_line_with_a_machine_path_is_one_entry_with_its_commit_file_and_line(self):
        # S-34
        found = self.scan(self.reading(('change', [self.change('notes.md', (3, WINDOWS_PATH))])))
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': f'{1:040x}', 'file': 'notes.md', 'line': 3}])
        self.assertEqual((found['ready'], found['mode'], found['commits'], found['base'], found['head']),
                         (False, 'branch', 1, '0' * 40, f'{1:040x}'))
        self.assertEqual(found['visibility'], {'stated': 'public', 'effective': 'public', 'source': 'manifest'})
        self.assertIn('not a replacement', found['scope'])

    def test_a_reading_with_nothing_to_list_is_ready(self):
        # S-374
        found = self.scan(self.reading(('change', [self.change('notes.md', (1, 'plain text'))])))
        self.assertEqual((found['entries'], found['ready'], found['notes'], found['reasons'], found['binary_files']), ([], True, [], [], 0))

    def test_under_a_valid_private_statement_only_a_secret_looking_string_is_listed(self):
        # S-35 and S-36
        files = [self.change('notes.md', (1, WINDOWS_PATH), (2, token('ghp_', 36)), (3, LINK))]
        found = self.scan(self.reading(('change', files)), 'private')
        self.assertEqual([(entry['line'], entry['categories']) for entry in found['entries']], [(2, ['secret'])])
        self.assertEqual(self.scan(self.reading(('change', files[:1])), 'internal')['ready'], False)  # S-39
        self.assertEqual(self.scan(self.reading(('change', [self.change('notes.md', (1, HOME))])), 'private')['ready'], True)

    def test_each_place_is_one_entry_that_names_all_its_kinds(self):
        # S-410
        line = WINDOWS_PATH + ' ' + token('ghp_', 36)
        found = self.scan(self.reading(('change', [self.change('notes.md', (7, line), (9, HOME))])))
        self.assertEqual([(entry['line'], entry['categories']) for entry in found['entries']],
                         [(7, ['machine_path', 'secret']), (9, ['machine_path'])])

    def test_an_allowed_string_the_rules_never_read_as_one_segment_is_noted_by_its_number(self):
        # S-420
        allowed = (HOME, 'C:/Us' + 'ers/alice/My Documents', token('ghp_', 30), 'just words', LINK, SHARE, 'see ' + MAC)
        found = self.scan(self.reading(('fine', [self.change('a.md', (1, 'fine'))])), allowed=allowed)
        self.assertEqual((found['ready'], found['entries']), (True, []))
        self.assertEqual(found['notes'], [{'note': 'allowed_never_read', 'text': self.rules.NOTES['allowed_never_read'], 'allowed': [2, 3, 4, 7]}])
        self.assertEqual(self.scan(self.reading(('fine', [])), allowed=(HOME, LINK))['notes'], [])
        self.assertEqual(self.scan(self.reading(('fine', [])), 'private', allowed=('just words',))['notes'][0]['allowed'], [1])

    def test_a_commit_message_is_one_entry_for_the_commit_whatever_its_lines_hold(self):
        # S-43
        message = 'Subject\n\nsee ' + LINK + '\nand ' + HOME + '\nand ' + LINK + '\n'
        found = self.scan(self.reading((message, [])))
        self.assertEqual(found['entries'], [{'place': 'message', 'categories': ['machine_path', 'session_link'], 'commit': f'{1:040x}'}])

    def test_entries_follow_the_commits_and_in_a_commit_the_message_then_each_file(self):
        # S-375
        first = (HOME, [self.change('a.md', (2, HOME), (1, HOME)), self.change('b.md', (5, HOME), number=2)])
        second = ('fine', [self.change('a.md', (4, HOME))])
        found = self.scan(self.reading(first, second))
        self.assertEqual([(entry['commit'][-1], entry['place'], entry.get('file'), entry.get('line')) for entry in found['entries']],
                         [('1', 'message', None, None), ('1', 'content', 'a.md', 1), ('1', 'content', 'a.md', 2),
                          ('1', 'content', 'b.md', 5), ('2', 'content', 'a.md', 4)])
        self.assertEqual(found['commits'], 2)

    def test_a_new_file_whose_name_holds_a_private_name_is_one_path_entry_under_its_number(self):
        # S-48
        files = [self.change('notes-ACME-internal.md', number=1)]
        found = self.scan(self.reading(('change', files)), names=NAMES, names_state='read')
        self.assertEqual(found['entries'], [{'place': 'path', 'categories': ['private_name'], 'commit': f'{1:040x}', 'file_number': 1}])
        self.assertNotIn('acme', json.dumps(found).lower())

    def test_a_file_that_is_not_new_has_no_path_entry_and_its_lines_are_listed_under_its_number(self):
        # S-376
        files = [self.change('a.md', number=1), self.change('notes-acme-internal.md', (4, HOME), number=2, new_path=False)]
        found = self.scan(self.reading(('change', files)), names=NAMES, names_state='read')
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': f'{1:040x}', 'file_number': 2, 'line': 4}])
        self.assertNotIn('acme', json.dumps(found).lower())

    def test_a_file_name_that_holds_a_name_is_kept_back_under_a_private_statement_too(self):
        # S-377
        files = [self.change('notes-acme-internal.md', (4, token('ghp_', 36)), number=3)]
        found = self.scan(self.reading(('change', files)), 'private', names=NAMES, names_state='read')
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['secret'], 'commit': f'{1:040x}', 'file_number': 3, 'line': 4}])

    def test_a_binary_file_is_counted_once_by_path_and_only_its_path_is_read(self):
        # S-67 and S-70
        first = ('change', [self.change('a.bin', (1, HOME), binary=True), self.change('b.bin', number=2, binary=True)])
        second = ('change', [self.change('a.bin', binary=True, new_path=False)])
        found = self.scan(self.reading(first, second))
        self.assertEqual((found['entries'], found['binary_files'], found['ready']), ([], 2, True))
        named = self.scan(self.reading(('change', [self.change('acme-internal.bin', binary=True)])), names=NAMES, names_state='read')
        self.assertEqual(([entry['place'] for entry in named['entries']], named['binary_files']), (['path'], 1))

    def test_a_file_with_bytes_that_are_not_utf8_gets_one_note_by_path_and_stays_checked(self):
        # S-66
        first = ('change', [self.change('odd.txt', (2, HOME), replaced=True)])
        second = ('change', [self.change('odd.txt', replaced=True, new_path=False)])
        found = self.scan(self.reading(first, second))
        self.assertEqual([entry['line'] for entry in found['entries']], [2])
        self.assertEqual(found['notes'], [{'note': 'invalid_utf8', 'text': self.rules.NOTES['invalid_utf8'], 'file': 'odd.txt'}])
        clean = self.scan(self.reading(('change', [self.change('odd.txt', replaced=True)])))
        self.assertEqual((clean['ready'], len(clean['notes'])), (True, 1))
        hidden = self.scan(self.reading(('change', [self.change('acme-internal.txt', number=4, replaced=True, new_path=False)])),
                           names=NAMES, names_state='read')
        self.assertEqual(hidden['notes'], [{'note': 'invalid_utf8', 'text': self.rules.NOTES['invalid_utf8'], 'commit': f'{1:040x}', 'file_number': 4}])

    def test_an_incomplete_history_is_exactly_one_entry_and_nothing_else(self):
        # S-49
        for key, text in self.rules.INCOMPLETE.items():
            reading = self.reading(('change', [self.change('notes.md', (1, HOME))]), incomplete=key)
            for visibility in ('public', 'private'):
                found = self.scan(reading, visibility)
                self.assertEqual(found['entries'], [{'place': 'history', 'categories': ['history_incomplete'], 'reason': text}], key)
                self.assertEqual((found['ready'], found['commits'], found['binary_files']), (False, 0, 0))
        self.assertGreaterEqual(len(self.rules.INCOMPLETE), 4)

    def test_an_unknown_visibility_is_checked_strictly_and_says_why_in_one_note(self):
        # S-38 and S-45
        reading = self.reading(('change', [self.change('notes.md', (1, HOME))]))
        found = self.scan(reading, None)
        self.assertEqual((len(found['entries']), found['visibility']), (1, {'stated': None, 'effective': 'unknown', 'source': 'manifest'}))
        self.assertEqual(found['notes'], [{'note': 'not_stated', 'text': self.rules.NOTES['not_stated']}])
        expired = self.scan(reading, 'private', days=31)
        self.assertEqual((len(expired['entries']), expired['visibility']['effective']), (1, 'unknown'))
        self.assertEqual(expired['notes'], [{'note': 'observation_expired', 'text': self.rules.NOTES['observation_expired']}])
        self.assertEqual(self.scan(reading, 'private', days=30)['entries'], [])  # S-54

    def test_a_private_name_is_listed_when_the_list_was_read_and_the_statement_is_not_private(self):
        # S-37 and S-60
        reading = self.reading(('change', [self.change('notes.md', (1, 'about ACME-Internal'), (2, 'acme-internals'))]))
        found = self.scan(reading, names=NAMES, names_state='read')
        self.assertEqual(([(entry['line'], entry['categories']) for entry in found['entries']], found['names_checked']), ([(1, ['private_name'])], True))
        self.assertNotIn('acme', json.dumps(found).lower())
        private = self.scan(reading, 'private', names=NAMES, names_state='read')
        self.assertEqual((private['entries'], private['names_checked'], private['ready']), ([], False, True))

    def test_without_a_list_names_are_not_checked_and_nothing_else_changes(self):
        # S-47
        found = self.scan(self.reading(('change', [self.change('notes.md', (1, HOME), (2, 'acme-internal'))])))
        self.assertEqual(([entry['line'] for entry in found['entries']], found['names_checked'], found['notes'], found['reasons']), ([1], False, [], []))

    def test_a_list_that_cannot_be_read_is_one_reason_and_not_ready(self):
        # S-62
        found = self.scan(self.reading(('change', [self.change('notes.md', (1, 'plain'))])), names_state='unreadable')
        self.assertEqual((found['entries'], found['names_checked'], found['reasons'], found['ready']),
                         ([], False, [self.rules.NAMES_UNREADABLE], False))
        private = self.scan(self.reading(('change', [])), 'private', names_state='unreadable')
        self.assertEqual((private['reasons'], private['ready']), ([self.rules.NAMES_UNREADABLE], False))

    def test_an_allowed_path_is_not_listed_and_an_allowed_secret_looking_string_is(self):
        # S-41, S-42 and S-68
        runner = 'C:/Us' + 'ers/runneradmin/Temp/x.json'
        files = [self.change('notes.md', (1, runner), (2, runner + '.bak'), (3, token('ghp_', 36)))]
        found = self.scan(self.reading(('change', files)), allowed=(runner, token('ghp_', 36)))
        self.assertEqual([(entry['line'], entry['categories']) for entry in found['entries']], [(2, ['machine_path']), (3, ['secret'])])

    def test_a_snapshot_lists_by_file_and_line_and_names_no_commit(self):
        # S-64
        reading = self.rules.Reading('snapshot', (self.rules.Commit(None, '', (self.change('docs/a.md', (12, HOME)),
                                                                          self.change('acme-internal.md', number=2))),), head='f' * 40)
        found = self.scan(reading, names=NAMES, names_state='read')
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'file': 'docs/a.md', 'line': 12},
                                            {'place': 'path', 'categories': ['private_name'], 'file_number': 2}])
        self.assertEqual((found['mode'], found['commits'], found['base'], found['head']), ('snapshot', 0, None, 'f' * 40))

    def test_every_text_of_a_report_that_would_be_listed_is_replaced_by_one_fixed_text(self):
        # S-481, S-482
        fixed, secret = self.rules.KEPT_BACK, '-----BEGIN my PRIV' + 'ATE KEY-----'  # a shape that fills its line
        self.assertEqual(fixed, 'text that is not printed: it holds what private_information lists for a repository that is not private')
        with unittest.mock.patch.dict(os.environ, {'PROJECT_WIKI_PRIVATE_NAMES': ''}):
            shown = wiki.without_kept_back_text({'repository': {'visibility': 'private', 'allowed': [HOME]}})
        section = {'entries': [{'file': MAC}]}
        report = {'private_information': section, 'plain': 'src/orders.py', 'count': 3, 'none': None, 'yes': True,
                  'reuse_notices': {'notices': [{'file': MAC, 'like': [HOME, 'see ' + LINK, 'two lines\n' + secret]}]},
                  MAC: [WINDOWS_PATH], secret: 1}
        self.assertEqual(shown(report), {
            'private_information': section, 'plain': 'src/orders.py', 'count': 3, 'none': None, 'yes': True,
            'reuse_notices': {'notices': [{'file': fixed, 'like': [HOME, fixed, fixed]}]},
            fixed + ' (1)': [fixed], fixed + ' (2)': 1})

    def test_an_answer_nobody_foresaw_is_an_incomplete_history_and_so_is_an_object_git_calls_missing(self):
        # S-483
        def ask(*args, given=None):
            raise RuntimeError('an error that could hold what was read')
        for snapshot in (False, True):
            reading = self.rules.read(ask, snapshot=snapshot)
            self.assertEqual((reading.incomplete, reading.commits), ('unexpected', ()))
        name = 'a' * 40
        with self.assertRaises(self.rules.Incomplete) as raised:
            self.rules.objects(lambda *args, given=None: (0, name.encode() + b' missing\n'), [name])
        self.assertEqual(self.rules.INCOMPLETE[raised.exception.args[0]], 'objects of the history are missing')

    def test_a_commit_message_whose_bytes_were_replaced_gets_one_note_that_names_the_commit(self):
        # S-460
        reading = self.reading(('fine', ()), ('fine too', ()))
        reading = reading._replace(commits=(reading.commits[0]._replace(replaced=True), reading.commits[1]))
        found = self.scan(reading)
        self.assertEqual((found['ready'], found['notes']), (True, [{
            'note': 'message_invalid_utf8', 'commit': reading.commits[0].id,
            'text': 'bytes that are not UTF-8 were replaced before this commit message was checked'}]))

    def test_the_report_names_every_base_and_one_base_only_when_there_is_one(self):
        # S-484, S-485
        one = self.scan(self.reading(('fine', ())))
        self.assertEqual((one['base'], one['bases']), ('0' * 40, ['0' * 40]))
        several = self.scan(self.reading(('fine', ()), base=None, bases=('1' * 40, '2' * 40)))
        self.assertEqual((several['base'], several['bases']), (None, ['1' * 40, '2' * 40]))
        self.assertEqual(self.scan(self.reading(mode='snapshot', base=None))['bases'], [])

    def test_nothing_that_was_found_is_in_the_report(self):
        # S-61
        secret = token('ghp_', 36)
        texts = (WINDOWS_PATH, HOME, SHARE, LINK, secret, 'ACME-Internal')
        files = [self.change('notes.md', *enumerate(texts, 1), replaced=True), self.change(secret + '.md', (1, HOME), number=2),
                 self.change('acme-internal/x.md', number=3, binary=True)]
        found = self.scan(self.reading(('\n'.join(texts), files)), names=NAMES, names_state='read')
        self.assertEqual(len(found['entries']), 1 + 6 + 2 + 1)
        printed = json.dumps(found, ensure_ascii=False).lower()
        for text in (*texts, 'alice', 'fileserver', 'abc-123', 'acme', 'a' * 20):
            self.assertNotIn(text.lower(), printed, text)
            self.assertNotIn(json.dumps(text).strip('"').lower(), printed, text)


def each(count, kind):
    """One entry of that kind on each of the first lines."""
    return [(line, [kind]) for line in range(1, count + 1)]


def row_cases():
    """Scenarios S-368 to S-415 of the plan as (scenario, visibility, lines, options, fixture, entries, report): the
    lines one commit of a branch adds, and what `check` then lists as (line, kinds) and writes in its report."""
    back, begin, end = chr(92), '-----BEGIN', 'PRIVATE KEY-----'
    drive = 'C:/Us' + 'ers/'
    prefixes = ['gho_', 'ghu_', 'ghs_', 'ghr_', 'github_pat_', 'xoxa-', 'xoxb-', 'xoxp-', 'sk-ant-']
    dashed = ['xoxa-', 'xoxb-', 'xoxp-', 'sk-ant-']
    links = ['claude' + '.ai/chat/', 'claude' + '.ai/code/', 'chatgpt' + '.com/c/', 'chatgpt' + '.com/share/', 'codex:' + '//threads/']
    named = {'names': ['acme-internal']}
    private = {'stated': 'private', 'effective': 'private', 'source': 'manifest'}
    several = ['machine_path', 'private_name', 'secret', 'session_link']
    return [
        ('S-368', 'private', ['fine'], (), {}, [], {'visibility': private, 'notes': []}),
        ('S-369', 'public', ['fine'], (), {'days': 400}, [], {'notes': ['observation_expired']}),
        ('S-370', 'private', ['fine'], ('--visibility', 'internal'), {}, [],
         {'visibility': {'stated': 'private', 'effective': 'internal', 'source': 'option'}}),
        ('S-371', None, ['fine'], ('--visibility', 'public'), {}, [],
         {'visibility': {'stated': None, 'effective': 'public', 'source': 'option'}, 'notes': []}),
        ('S-372', 'public', [HOME], ('--visibility', 'private'), {}, each(1, 'machine_path'),
         {'visibility': {'stated': 'public', 'effective': 'public', 'source': 'manifest'}}),
        ('S-373', 'private', [HOME], ('--visibility', 'private'), {'days': 31}, each(1, 'machine_path'),
         {'visibility': {'stated': 'private', 'effective': 'unknown', 'source': 'manifest'}}),
        ('S-374', 'public', ['plain text'], (), {}, [], {'ready': True, 'notes': [], 'reasons': [], 'binary_files': 0}),
        ('S-378', 'public', ['c:' + back + 'us' + 'ers' + back + 'alice' + back + 'notes.md', 'X:' + back + 'US' + 'ERS' + back + 'alice' + back,
                             '/us' + 'ers/alice/x'], (), {}, each(3, 'machine_path'), {}),
        ('S-379', 'public', ['see ' + HOME + ' for more', 'dir=' + HOME, 'root: ' + MAC, 'file://' + HOME, '(' + HOME + ')', '\u7528' + HOME],
         (), {}, each(6, 'machine_path'), {}),
        ('S-380', 'public', ['"C:' + back * 2 + 'Us' + 'ers' + back * 2 + 'alice' + back * 2 + 'notes.md"'], (), {}, each(1, 'machine_path'), {}),
        ('S-381', 'public', ["re.compile('" + back * 2 + 'd+' + back * 2 + 's' + back * 2 + "w')"], (), {}, [], {}),
        ('S-382', 'public', [drive + ' alice/x', drive + 'alice /x', drive + 'alice  b/x'], (), {}, [], {}),
        ('S-383', 'public', ['src' + HOME, 'item' + HOME, 'in' + HOME, '~' + HOME, '.' + HOME, 'https://example.com' + HOME,
                             'abC:' + back + 'Us' + 'ers' + back + 'alice' + back + 'x', 'a' + SHARE], (), {}, [], {}),
        ('S-384', 'public', ['/ho' + 'me/alice', drive + 'alice', '/ho' + 'me//x', back * 2 + 'fileserver' + back + 'share'], (), {}, [], {}),
        ('S-385', 'public', ['/HO' + 'ME/alice/x.md'], (), {}, [], {}),
        ('S-386', 'public', ['/ho' + 'me/<user>/x.md'], (), {}, [], {}),
        ('S-387', 'public', [token(prefix, 20) for prefix in prefixes], (), {}, each(9, 'secret'), {}),
        ('S-388', 'public', [token(prefix, 19) for prefix in prefixes], (), {}, [], {}),
        ('S-389', 'public', [token('AKIA', 16, 'A'), token('AKIA', 12, '7') + 'ABCD'], (), {}, each(2, 'secret'), {}),
        ('S-390', 'public', [token('AKIA', 15, 'A'), token('AKIA', 16, 'a')], (), {}, [], {}),
        ('S-391', 'public', [token('AKIA', 17, 'A')], (), {}, each(1, 'secret'), {}),
        ('S-392', 'public', [begin + ' RSA ' + end, begin + ' ' + end, begin + ' anything at all ' + end], (), {}, each(3, 'secret'), {}),
        ('S-393', 'public', [begin + ' CERTIFICATE-----'], (), {}, [], {}),
        ('S-394', 'public', ['\ufeff' + begin + ' rsa ' + end], (), {}, each(1, 'secret'), {}),
        ('S-395', 'public', ['    ' + begin + ' RSA ' + end, '"private_key": "' + begin + ' ' + end + back + 'nMIIE"',
                             begin + ' OPENSSH ' + end + ' and more'], (), {}, each(3, 'secret'), {}),
        ('S-396', 'public', ['a line that starts with `' + begin + '` and ends with `' + end + '`'], (), {}, [], {}),
        ('S-397', 'public', [prefix + 'api03-' + 'a' * 14 for prefix in dashed], (), {}, each(4, 'secret'), {}),
        ('S-398', 'public', [prefix + 'api03-' + 'a' * 13 for prefix in dashed], (), {}, [], {}),
        ('S-399', 'public', ['ghp_' + 'a' * 10 + '-' + 'a' * 10], (), {}, [], {}),
        ('S-400', 'public', ['see https://' + link + 'abc-123_x' for link in links], (), {}, each(5, 'session_link'), {}),
        ('S-401', 'public', [link + 'a' for link in links], (), {}, each(5, 'session_link'), {}),
        ('S-402', 'public', links + ['`' + link + '` and a name after it' for link in links], (), {}, [], {}),
        ('S-403', 'public', ['claude' + '.ai/settings/abc'], (), {}, [], {}),
        ('S-404', 'public', ['notclaude' + '.ai/chat/abc'], (), {}, each(1, 'session_link'), {}),
        ('S-405', 'public', ['the acme-internal project', 'notes-acme-internal.md', '(Acme-Internal)'], (), named, each(3, 'private_name'), {}),
        ('S-406', 'public', ['\u7528acme-internal\u7684', '\u00e9acme-internal', 'acme-internal\u00e9', 'acme-internal\uff19'], (), named,
         each(4, 'private_name'), {}),
        ('S-407', 'public', ['xacme-internal', 'acme-internal_2', '_acme-internal', '7acme-internal'], (), named, [], {}),
        ('S-408', 'public', ['acme internal'], (), named, [], {}),
        ('S-409', 'public', ['a.c', 'abc'], (), {'names': ['a.c']}, each(1, 'private_name'), {}),
        ('S-410', 'public', [' '.join([token('ghp_', 36), HOME, MAC, LINK, 'acme-internal'])], (), named, [(1, several)], {}),
        ('S-411', 'private', [' '.join([token('ghp_', 36), HOME, LINK, 'acme-internal'])], (), named, each(1, 'secret'), {}),
        ('S-412', 'public', ['open "' + WINDOWS_PATH + '" first', '\u201c' + WINDOWS_PATH + '\u201d'], (), {'allowed': [WINDOWS_PATH]}, [], {}),
        ('S-413', 'public', [WINDOWS_PATH[:-1]], (), {'allowed': [WINDOWS_PATH]}, each(1, 'machine_path'), {}),
        ('S-414', 'public', [WINDOWS_PATH + ' ' + HOME], (), {'allowed': [WINDOWS_PATH]}, each(1, 'machine_path'), {}),
        ('S-415', 'public', [LINK, 'see (' + LINK + ') first'], (), {'allowed': [LINK]}, [], {}),
    ]


class EachRow(BranchCase):
    """Scenarios S-368 to S-415 as a person meets them: a branch whose one commit adds the lines of the row, `check`
    run on it, and what its report lists. The classes above hold the same rules one function at a time."""

    def test_each_row_lists_what_it_says(self):
        for scenario, visibility, lines, options, fixture, entries, report in row_cases():
            with self.subTest(scenario=scenario):
                self.setUp()  # a repository of its own for every row
                fixture = dict(fixture)
                names, days = fixture.pop('names', None), fixture.pop('days', 0)
                self.start(visibility, days=days, **fixture)
                if names:
                    self.names(('\n'.join(names) + '\n').encode('utf-8'))
                (self.root / 'notes.md').write_bytes(('\n'.join(lines) + '\n').encode('utf-8'))
                self.commit()
                found = self.listed(*options)[1]
                self.assertEqual([(entry['place'], entry['line'], entry['categories']) for entry in found['entries']],
                                 [('content', line, kinds) for line, kinds in entries])
                found['notes'] = [note['note'] for note in found['notes']]
                self.assertEqual({key: found[key] for key in report}, report)
                self.doCleanups()

    def test_entries_follow_the_commits_and_in_a_commit_the_message_then_each_file(self):
        # S-375
        self.put('b.md', 'one\ntwo\nthree\nfour\n')
        self.start('public')
        self.put('a.md', HOME + '\n' + HOME + '\n')
        self.put('b.md', 'one\ntwo\nthree\nfour\n' + HOME + '\n')
        first = self.commit(message=HOME)
        self.put('a.md', HOME + '\n' + HOME + '\nthree\n' + HOME + '\n')
        second = self.commit(message='fine')
        found = self.listed()[1]
        self.assertEqual([(entry['commit'], entry['place'], entry.get('file'), entry.get('line')) for entry in found['entries']],
                         [(first, 'message', None, None), (first, 'content', 'a.md', 1), (first, 'content', 'a.md', 2),
                          (first, 'content', 'b.md', 5), (second, 'content', 'a.md', 4)])
        self.assertEqual(found['commits'], 2)

    def test_a_file_whose_name_is_kept_back_is_named_by_its_number_where_its_lines_are_listed(self):
        # S-376, S-377
        self.put('notes-acme-internal.md', 'one\ntwo\nthree\n')
        self.start('public')
        self.names()
        self.put('a.md', 'fine\n')
        self.put('notes-acme-internal.md', 'one\ntwo\nthree\n' + HOME + '\n')
        change = self.commit()
        found = self.listed()[1]
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': change, 'file_number': 2, 'line': 4}])
        self.assertNotIn('acme', json.dumps(found).lower())
        self.setUp()
        self.start('private')
        self.names()
        self.put('a.md', 'fine\n')
        self.put('b.md', 'fine\n')
        self.put('notes-acme-internal.md', 'one\ntwo\nthree\n' + token('ghp_', 36) + '\n')
        change = self.commit()
        self.assertEqual(self.listed()[1]['entries'],
                         [{'place': 'content', 'categories': ['secret'], 'commit': change, 'file_number': 3, 'line': 4}])


if __name__ == '__main__':
    unittest.main()
