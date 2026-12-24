"""This repository's own pages: local links that lead nowhere, reports their index does not link, and finished
documents that stand among the current ones.

Reads the working files Git tracks. The links are read by the helper's own reader of authored pages, so one that
spans lines or stands in a code block is not read."""
import contextlib
import importlib.util
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)
REPORTS = 'evals/reports/'
SESSION = re.compile(r'\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b')


@contextlib.contextmanager
def project(pages):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        for name, content in pages.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(content, encoding='utf-8')
        yield root


def tracked_files():
    listed = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z'], capture_output=True, check=True)
    return [name for name in listed.stdout.decode('utf-8').split('\0') if name and (ROOT / name).is_file()]


def untidy(root, tracked):
    """Every broken local link as page, line and target, and every report its index does not link."""
    broken = wiki.authored_link_report(root, [name for name in tracked if name.endswith('.md')])['issues']
    index = (root / REPORTS / 'README.md').read_text(encoding='utf-8')
    linked = {REPORTS + target for target in re.findall(r'\]\(([^)#]+)', index)}
    return ([f"{link['source']}:{link['line']} -> {link['target']}" for link in broken],
            [name for name in tracked if name.startswith(REPORTS) and name != REPORTS + 'README.md' and name not in linked])


def out_of_place(root, tracked):
    """Finished documents outside the history, a status page that is not about now, and session numbers in reports."""
    found = [name for name in tracked if name == 'PROJECT.md' or re.fullmatch(r'docs/[^/]+\.md', name)]
    status = (root / 'docs/wiki/status.md').read_text(encoding='utf-8')
    sections = re.split(r'^## Current state$', status, flags=re.MULTILINE)[1:]
    if len(sections) != 1:
        found.append(f'docs/wiki/status.md: {len(sections)} sections named Current state')
    version = json.loads((root / 'plugin.json').read_text(encoding='utf-8'))['version']
    if not any(re.search(rf'(?<![\d.]){re.escape(version)}(?![\d.]*\d)', section) for section in sections):
        found.append(f'docs/wiki/status.md: {version} is missing')
    for name in tracked:
        if name.startswith(REPORTS):
            for number, line in enumerate((root / name).read_text(encoding='utf-8').splitlines(), 1):
                if SESSION.search(line):
                    found.append(f'{name}:{number}: a session number')
    return found


class RepositoryTidiness(unittest.TestCase):
    def test_every_local_link_resolves_and_every_report_is_in_the_index(self):
        # S-602
        tracked = tracked_files()
        self.assertGreaterEqual(len([name for name in tracked if name.startswith(REPORTS)]), 98)
        self.assertEqual(untidy(ROOT, tracked), ([], []))

    def test_a_broken_link_and_a_report_that_is_only_named_are_listed(self):
        # S-600, S-601
        pages = {'page.md': '# Page\n\nSee [the rule](other.md#gone) and [the page](other.md#other).\n', 'other.md': '# Other\n',
                 REPORTS + 'README.md': '# Reports\n\n[First](first.md), second.json\n', REPORTS + 'first.md': '# First\n',
                 REPORTS + 'second.json': '{}\n'}
        with project(pages) as root:
            self.assertEqual(untidy(root, list(pages)), (['page.md:3 -> other.md#gone'], [REPORTS + 'second.json']))

    def test_only_current_documents_stand_outside_the_history(self):
        # S-608
        self.assertEqual(out_of_place(ROOT, tracked_files()), [])

    def test_each_document_out_of_place_is_listed(self):
        # S-603, S-604, S-605, S-606, S-607
        state = '# Version status\n\n## Current state\n\nstable 0.2.43\n'
        tidy = {'plugin.json': '{"version": "0.2.43"}\n', 'docs/wiki/status.md': state, REPORTS + 'one.md': '# One\n',
                'docs/wiki/plan-history/old.md': '# Old\n'}
        session = '-'.join(('0123abcd', '0123', '4567', '89ab', '0123456789ab'))
        cases = {
            'an old plan': ({'docs/OLD_PLAN.md': '# Old\n'}, ['docs/OLD_PLAN.md']),
            'a session log': ({'PROJECT.md': '# Log\n'}, ['PROJECT.md']),
            'an old state': ({'docs/wiki/status.md': state + '\n## Current state\n\nstable 0.2.42\n'},
                             ['docs/wiki/status.md: 2 sections named Current state']),
            'an old version': ({'docs/wiki/status.md': state.replace('0.2.43', '0.2.42')},
                               ['docs/wiki/status.md: 0.2.43 is missing']),
            'a longer version': ({'docs/wiki/status.md': state.replace('0.2.43', '0.2.431')},
                                 ['docs/wiki/status.md: 0.2.43 is missing']),
            'a session number': ({REPORTS + 'one.md': '# One\nsession ' + session + '\n'},
                                 [REPORTS + 'one.md:2: a session number']),
            'nothing': ({}, []),
        }
        for name, (change, expected) in cases.items():
            with self.subTest(name), project(tidy | change) as root:
                self.assertEqual(out_of_place(root, list(tidy | change)), expected)


if __name__ == '__main__':
    unittest.main()
