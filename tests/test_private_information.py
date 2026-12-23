"""R-24 and T-80: `check` lists private information in the commits of a branch, by the visibility the manifest states
for the repository (S-34 to S-70 in docs/wiki/sdd-roadmap.md)."""
import contextlib
from datetime import date
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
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


if __name__ == '__main__':
    unittest.main()
