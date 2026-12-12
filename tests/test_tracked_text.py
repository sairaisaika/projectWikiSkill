"""Checks on this repository's own tracked text that review rounds found by hand.

A merge of main into a branch once committed CHANGELOG.md with conflict markers; the suite
and `check` both passed and only a reviewer noticed (eighth three-step retrospective).
"""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
# A conflict marker is a line that starts with seven of <, = or > and, for < and >, a space
# and a label; the = line stands alone. Markdown setext underlines use = runs too, so only
# a bare run of exactly seven counts, and only next to a < or > marker in the same file.
OPEN = re.compile(r'^<{7} \S', re.M)
SPLIT = re.compile(r'^={7}$', re.M)
CLOSE = re.compile(r'^>{7} \S', re.M)


def conflict_lines(text):
    """Line numbers of conflict markers, or [] when the text holds none."""
    if not (OPEN.search(text) or CLOSE.search(text)):
        return []
    lines = []
    for pattern in (OPEN, SPLIT, CLOSE):
        lines += [text.count('\n', 0, found.start()) + 1 for found in pattern.finditer(text)]
    return sorted(lines)


def tracked_text_files():
    listed = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout
    for name in listed.decode('utf-8').split('\0'):
        path = ROOT / name
        if not name or not path.is_file():
            continue
        data = path.read_bytes()
        if b'\0' in data[:8192]:
            continue  # binary
        try:
            yield name, data.decode('utf-8')
        except UnicodeDecodeError:
            continue


class ConflictMarkers(unittest.TestCase):
    def test_no_tracked_text_file_holds_conflict_markers(self):
        found = {name: lines for name, text in tracked_text_files() if (lines := conflict_lines(text))}
        self.assertEqual(found, {}, 'resolve these merge conflicts before committing')

    def test_the_marker_reader_finds_a_conflict_and_ignores_headings(self):
        conflict = 'a\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> origin/main\nb\n'
        self.assertEqual(conflict_lines(conflict), [2, 4, 6])
        heading = 'Title\n=======\n\ntext with <<<<<<< inside a line\n'
        self.assertEqual(conflict_lines(heading), [])


if __name__ == '__main__':
    unittest.main()
