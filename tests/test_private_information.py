"""R-24 and T-80: `check` lists private information in the commits of a branch, by the visibility the manifest states
for the repository (S-34 to S-70 in docs/wiki/sdd-roadmap.md)."""
import contextlib
from datetime import date, timedelta
import importlib.util
import io
import json
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
import unittest.mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('private_information_plans', ROOT / 'tests/test_plan_sections.py')
plans = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plans)
wiki = plans.wiki

# Every example is put together when the test runs, so that no line of this file holds one.
WINDOWS_PATH = 'C:/Us' + 'ers/alice/notes.md'


class BranchCase(unittest.TestCase):
    """A temporary repository whose manifest states a visibility, with `origin/HEAD` at its first commit."""
    top = None
    put, git = plans.PlanCase.put, plans.AcceptanceGaps.git

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        outside = {name: value for name, value in os.environ.items() if name != 'PROJECT_WIKI_PRIVATE_NAMES'}
        # Git asks no folder above the fixture, and no names list of the machine is read
        environment = unittest.mock.patch.dict(os.environ, {**outside, 'GIT_CEILING_DIRECTORIES': str(self.root.parent)}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def start(self, visibility, **statement):
        """The first commit, which `origin/HEAD` names: the manifest with its statement, one source and one page."""
        stated = {'visibility': visibility, 'observed_at': date.today().isoformat(), 'basis': 'a synthetic observation', **statement}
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

    def commit(self, name=None, content=None, message='change'):
        """One more commit, with one file written when a name is given; its full id."""
        if name:
            self.put(name, content)
        self.git('add', '--all')
        self.git('commit', '-q', '--allow-empty', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def check(self, *options):
        """The exit code, the report and everything printed, by a `check` of the root as a user starts it."""
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = wiki.main(['check', '--root', str(self.root), *options])
        return code, json.loads(output.getvalue()), output.getvalue() + errors.getvalue()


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


def rules_module():
    """The module under test, loaded when a test asks, so that a missing module fails that test and no other."""
    return SimpleNamespace(**runpy.run_path(str(ROOT / 'project-wiki/scripts/private_information.py')))  # as the helper loads it


HOME = '/ho' + 'me/alice/x.md'
MAC = '/Us' + 'ers/alice/x.md'
SHARE = '\\\\' + 'fileserver\\share\\a.txt'
LINK = 'https://claude' + '.ai/chat/abc-123'
NAMES = ('acme-internal',)


def token(prefix, count, letter='a'):
    return prefix + letter * count


class Categories(unittest.TestCase):
    """What one line of text holds, by the definitions of R-24; the answer is a tuple of fixed words."""

    def setUp(self):
        self.rules = rules_module()

    def found(self, line, strict=True, names=(), allowed=()):
        rules = self.rules.Rules(strict=strict, names=self.rules.names_pattern(names), allowed=frozenset(allowed))
        return self.rules.categories(line, rules)

    def test_a_machine_path_starts_with_one_of_the_five_forms(self):
        for line in (WINDOWS_PATH, 'c:\\us' + 'ers\\alice\\notes.md', 'X:\\US' + 'ERS\\alice\\', HOME, MAC, '/us' + 'ers/alice/x', SHARE,
                     'see ' + HOME + ' for more', 'dir=' + HOME, 'root: ' + MAC, 'file://' + HOME, '(' + HOME + ')', '\u7528' + HOME):
            self.assertEqual(self.found(line), ('machine_path',), line)

    def test_a_windows_path_written_with_doubled_backslashes_is_a_machine_path(self):
        self.assertEqual(self.found('"C:\\\\Us' + 'ers\\\\alice\\\\notes.md"'), ('machine_path',))
        self.assertEqual(self.found("re.compile('" + '\\\\d+' + '\\\\s' + '\\\\w' + "')"), ())  # a share is read by the letter only

    def test_what_only_resembles_a_machine_path_is_not_one(self):
        for line in ('/ho' + 'me/alice', '/HO' + 'ME/alice/x.md', '/ho' + 'me/<user>/x.md', 'https://example.com' + HOME,
                     'src' + HOME, '~' + HOME, '.' + HOME, 'abC:\\Us' + 'ers\\alice\\x', 'C:/Us' + 'ers/alice', 'C:/Us' + 'ers/ alice/x',
                     '/ho' + 'me//x', '\\\\' + 'fileserver\\share', 'a\\\\' + 'fileserver\\share\\a.txt'):
            self.assertEqual(self.found(line), (), line)

    def test_a_secret_looking_string_has_one_of_the_listed_shapes(self):
        for prefix in ('ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_', 'github_pat_', 'xoxa-', 'xoxb-', 'xoxp-', 'sk-ant-'):
            self.assertEqual(self.found(token(prefix, 20)), ('secret',), prefix)
            self.assertEqual(self.found(token(prefix, 19)), (), prefix)
            self.assertEqual(self.found('key = "' + token(prefix, 36, 'Z') + '"'), ('secret',), prefix)
        self.assertEqual(self.found(token('AKIA', 16, 'A')), ('secret',))
        self.assertEqual(self.found(token('AKIA', 12, '7') + 'ABCD'), ('secret',))
        self.assertEqual(self.found(token('AKIA', 15, 'A')), ())
        self.assertEqual(self.found(token('AKIA', 16, 'a')), ())
        begin, end = '-----BEGIN', 'PRIVATE KEY-----'
        self.assertEqual(self.found(begin + ' RSA ' + end), ('secret',))
        self.assertEqual(self.found(begin + ' ' + end), ('secret',))
        self.assertEqual(self.found(begin + ' anything at all ' + end), ('secret',))
        self.assertEqual(self.found(begin + ' CERTIFICATE-----'), ())

    def test_a_key_block_marker_is_found_inside_a_line_too(self):
        begin, end = '-----BEGIN', 'PRIVATE KEY-----'
        for line in ('    ' + begin + ' RSA ' + end, '"private_key": "' + begin + ' ' + end + '\\nMIIE"', begin + ' OPENSSH ' + end + ' and more'):
            self.assertEqual(self.found(line), ('secret',), line)
        self.assertEqual(self.found('a line that starts with `' + begin + '` and ends with `' + end + '`'), ())

    def test_a_dash_counts_in_the_shapes_whose_prefix_ends_in_one(self):
        for prefix in ('xoxa-', 'xoxb-', 'xoxp-', 'sk-ant-'):
            self.assertEqual(self.found(prefix + 'api03-' + 'a' * 14), ('secret',), prefix)
            self.assertEqual(self.found(prefix + 'api03-' + 'a' * 13), (), prefix)
        self.assertEqual(self.found('ghp_' + 'a' * 10 + '-' + 'a' * 10), ())

    def test_a_private_session_link_is_one_of_five_prefixes_and_something_after_it(self):
        for prefix in ('claude' + '.ai/chat/', 'claude' + '.ai/code/', 'chatgpt' + '.com/c/', 'chatgpt' + '.com/share/', 'codex:' + '//threads/'):
            self.assertEqual(self.found('see https://' + prefix + 'abc-123_x'), ('session_link',), prefix)
            self.assertEqual(self.found(prefix + 'a'), ('session_link',), prefix)
            self.assertEqual(self.found('`' + prefix + '` and a name after it'), (), prefix)
            self.assertEqual(self.found(prefix), (), prefix)
        self.assertEqual(self.found('claude' + '.ai/settings/abc'), ())
        self.assertEqual(self.found('notclaude' + '.ai/chat/abc'), ('session_link',))  # whatever stands before the prefix

    def test_a_private_name_is_matched_as_a_whole_word_in_any_case(self):
        for line in ('ACME-Internal', 'the acme-internal project', 'notes-acme-internal.md', '(Acme-Internal)', '\u7528acme-internal\u7684'):
            self.assertEqual(self.found(line, names=NAMES), ('private_name',), line)
        for line in ('acme-internals', 'xacme-internal', 'acme-internal_2', '_acme-internal', '7acme-internal', 'acme internal'):
            self.assertEqual(self.found(line, names=NAMES), (), line)
        self.assertEqual(self.found('ACME-Internal'), ())  # without a list no name is looked for

    def test_a_name_is_read_as_text_and_no_name_gives_no_pattern(self):
        self.assertEqual(self.found('a.c', names=('a.c',)), ('private_name',))
        self.assertEqual(self.found('abc', names=('a.c',)), ())
        self.assertIsNone(self.rules.names_pattern(()))
        self.assertIsNone(self.rules.names_pattern(('',)))

    def test_a_line_with_several_kinds_names_each_once_in_a_fixed_order(self):
        line = ' '.join([token('ghp_', 36), HOME, MAC, LINK, 'acme-internal'])
        self.assertEqual(self.found(line, names=NAMES), ('machine_path', 'private_name', 'secret', 'session_link'))

    def test_under_a_valid_private_statement_only_secret_looking_strings_are_named(self):
        line = ' '.join([token('ghp_', 36), HOME, LINK, 'acme-internal'])
        self.assertEqual(self.found(line, strict=False, names=NAMES), ('secret',))
        self.assertEqual(self.found(HOME, strict=False), ())

    def test_an_allowed_string_is_dropped_only_where_the_whole_segment_equals_it(self):
        allowed = (WINDOWS_PATH,)
        self.assertEqual(self.found(WINDOWS_PATH, allowed=allowed), ())
        self.assertEqual(self.found('open "' + WINDOWS_PATH + '" first', allowed=allowed), ())
        self.assertEqual(self.found('\u201c' + WINDOWS_PATH + '\u201d', allowed=allowed), ())
        self.assertEqual(self.found(WINDOWS_PATH + 's', allowed=allowed), ('machine_path',))
        self.assertEqual(self.found(WINDOWS_PATH[:-1], allowed=allowed), ('machine_path',))
        self.assertEqual(self.found(WINDOWS_PATH + ' ' + HOME, allowed=allowed), ('machine_path',))

    def test_an_allowed_link_is_dropped_only_where_the_whole_word_around_it_equals_it(self):
        self.assertEqual(self.found(LINK, allowed=(LINK,)), ())
        self.assertEqual(self.found('see (' + LINK + ') first', allowed=(LINK,)), ())
        self.assertEqual(self.found(LINK + 'x', allowed=(LINK,)), ('session_link',))
        self.assertEqual(self.found(LINK + '.', allowed=(LINK,)), ('session_link',))
        self.assertEqual(self.found(LINK, allowed=(LINK[len('https://'):],)), ('session_link',))
        self.assertEqual(self.found(LINK + ' ' + LINK + '2', allowed=(LINK,)), ('session_link',))

    def test_a_secret_looking_string_and_a_private_name_are_listed_though_allowed(self):
        secret = token('ghp_', 36)
        self.assertEqual(self.found(secret, allowed=(secret,)), ('secret',))
        self.assertEqual(self.found('acme-internal', names=NAMES, allowed=NAMES), ('private_name',))

    def test_the_module_lists_none_of_its_own_lines(self):
        source = (ROOT / 'project-wiki/scripts/private_information.py').read_text(encoding='utf-8')
        hits = [number for number, line in enumerate(source.split('\n'), 1) if self.found(line)]
        self.assertEqual(hits, [])

    def test_this_file_lists_none_of_its_own_lines(self):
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

    def test_a_statement_in_force_is_taken_as_written(self):
        for visibility, strict in (('public', True), ('internal', True), ('private', False)):
            self.assertEqual(self.effective(visibility), {'stated': visibility, 'effective': visibility, 'strict': strict,
                                                          'source': 'manifest', 'reason': None})

    def test_no_statement_is_unknown_and_strict(self):
        self.assertEqual(self.effective(), {'stated': None, 'effective': 'unknown', 'strict': True, 'source': 'manifest',
                                            'reason': 'not_stated'})
        self.assertEqual(self.rules.effective_visibility({}, self.TODAY, None)['reason'], 'not_stated')

    def test_an_observation_older_than_30_days_is_unknown_and_exactly_30_days_still_holds(self):
        # S-45 and S-54
        self.assertEqual(self.effective('private', days=31), {'stated': 'private', 'effective': 'unknown', 'strict': True,
                                                              'source': 'manifest', 'reason': 'observation_expired'})
        self.assertEqual((self.effective('private', days=30)['effective'], self.effective('private', days=30)['strict']), ('private', False))
        self.assertEqual(self.effective('public', days=400)['reason'], 'observation_expired')

    def test_the_stricter_of_the_statement_and_the_option_is_in_force(self):
        # S-46
        self.assertEqual(self.effective('private', option='public'), {'stated': 'private', 'effective': 'public', 'strict': True,
                                                                      'source': 'option', 'reason': None})
        self.assertEqual(self.effective('private', option='internal')['effective'], 'internal')
        self.assertEqual(self.effective(option='public'), {'stated': None, 'effective': 'public', 'strict': True, 'source': 'option',
                                                           'reason': None})
        self.assertEqual(self.effective('private', option='private')['strict'], False)

    def test_an_option_never_relaxes_what_the_manifest_gives(self):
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
        line = WINDOWS_PATH + ' ' + token('ghp_', 36)
        found = self.scan(self.reading(('change', [self.change('notes.md', (7, line), (9, HOME))])))
        self.assertEqual([(entry['line'], entry['categories']) for entry in found['entries']],
                         [(7, ['machine_path', 'secret']), (9, ['machine_path'])])

    def test_a_commit_message_is_one_entry_for_the_commit_whatever_its_lines_hold(self):
        # S-43
        message = 'Subject\n\nsee ' + LINK + '\nand ' + HOME + '\nand ' + LINK + '\n'
        found = self.scan(self.reading((message, [])))
        self.assertEqual(found['entries'], [{'place': 'message', 'categories': ['machine_path', 'session_link'], 'commit': f'{1:040x}'}])

    def test_entries_follow_the_commits_and_in_a_commit_the_message_then_each_file(self):
        first = (HOME, [self.change('b.md', (2, HOME), (1, HOME)), self.change('a.md', (5, HOME), number=2)])
        second = ('fine', [self.change('b.md', (4, HOME))])
        found = self.scan(self.reading(first, second))
        self.assertEqual([(entry['commit'][-1], entry['place'], entry.get('file'), entry.get('line')) for entry in found['entries']],
                         [('1', 'message', None, None), ('1', 'content', 'b.md', 1), ('1', 'content', 'b.md', 2),
                          ('1', 'content', 'a.md', 5), ('2', 'content', 'b.md', 4)])
        self.assertEqual(found['commits'], 2)

    def test_a_new_file_whose_name_holds_a_private_name_is_one_path_entry_under_its_number(self):
        # S-48
        files = [self.change('notes-ACME-internal.md', number=1)]
        found = self.scan(self.reading(('change', files)), names=NAMES, names_state='read')
        self.assertEqual(found['entries'], [{'place': 'path', 'categories': ['private_name'], 'commit': f'{1:040x}', 'file_number': 1}])
        self.assertNotIn('acme', json.dumps(found).lower())

    def test_a_file_that_is_not_new_has_no_path_entry_and_its_lines_are_listed_under_its_number(self):
        files = [self.change('plain.md', number=1), self.change('notes-acme-internal.md', (4, HOME), number=2, new_path=False)]
        found = self.scan(self.reading(('change', files)), names=NAMES, names_state='read')
        self.assertEqual(found['entries'], [{'place': 'content', 'categories': ['machine_path'], 'commit': f'{1:040x}', 'file_number': 2, 'line': 4}])
        self.assertNotIn('acme', json.dumps(found).lower())

    def test_a_file_name_that_holds_a_name_is_kept_back_under_a_private_statement_too(self):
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


if __name__ == '__main__':
    unittest.main()
