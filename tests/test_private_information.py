"""R-24 and T-80: `check` lists private information in the commits of a branch, by the visibility the manifest states
for the repository (S-34 to S-70 in docs/wiki/sdd-roadmap.md)."""
import contextlib
from datetime import date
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


if __name__ == '__main__':
    unittest.main()
