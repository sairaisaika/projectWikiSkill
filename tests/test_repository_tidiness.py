"""This repository's own pages: local links that lead nowhere and reports their index does not link.

Reads the working files Git tracks. The links are read by the helper's own reader of authored pages, so one that
spans lines or stands in a code block is not read."""
import importlib.util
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


def untidy(root, tracked):
    """Every broken local link as page, line and target, and every report its index does not link."""
    broken = wiki.authored_link_report(root, [name for name in tracked if name.endswith('.md')])['issues']
    index = (root / REPORTS / 'README.md').read_text(encoding='utf-8')
    linked = {REPORTS + target for target in re.findall(r'\]\(([^)#]+)', index)}
    return ([f"{link['source']}:{link['line']} -> {link['target']}" for link in broken],
            [name for name in tracked if name.startswith(REPORTS) and name != REPORTS + 'README.md' and name not in linked])


class RepositoryTidiness(unittest.TestCase):
    def test_every_local_link_resolves_and_every_report_is_in_the_index(self):
        # S-602
        listed = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z'], capture_output=True, check=True)
        tracked = [name for name in listed.stdout.decode('utf-8').split('\0') if name and (ROOT / name).is_file()]
        self.assertGreaterEqual(len([name for name in tracked if name.startswith(REPORTS)]), 98)
        self.assertEqual(untidy(ROOT, tracked), ([], []))

    def test_a_broken_link_and_a_report_that_is_only_named_are_listed(self):
        # S-600, S-601
        pages = {'page.md': '# Page\n\nSee [the rule](other.md#gone) and [the page](other.md#other).\n', 'other.md': '# Other\n',
                 REPORTS + 'README.md': '# Reports\n\n[First](first.md), second.json\n', REPORTS + 'first.md': '# First\n',
                 REPORTS + 'second.json': '{}\n'}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for name, content in pages.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(content, encoding='utf-8')
            self.assertEqual(untidy(root, list(pages)), (['page.md:3 -> other.md#gone'], [REPORTS + 'second.json']))


if __name__ == '__main__':
    unittest.main()
