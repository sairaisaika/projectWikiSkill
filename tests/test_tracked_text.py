"""Checks on this repository's own tracked text that review rounds found by hand.

A merge of main into a branch once committed CHANGELOG.md with conflict markers; the suite
and `check` both passed and only a reviewer noticed (eighth three-step retrospective).

What counts: Git's default markers, seven characters wide (`merge.conflictMarkerSize` and the
`conflict-marker-size` attribute are not set in this repository). A conflict shown on purpose
belongs inside a fenced code block of a Markdown file, which this check skips; in other files
write it so no line starts with the markers (for example with `\\n` escapes in one string).
"""
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
# A < or > marker is seven characters, a space and a label; the = separator stands alone.
# Setext headings also underline with = runs, so a file needs a < or > marker to count.
OPEN = re.compile(r'^<{7} \S', re.M)
SPLIT = re.compile(r'^={7}$', re.M)
CLOSE = re.compile(r'^>{7} \S', re.M)
FENCE = re.compile(r' {0,3}(`{3,}|~{3,})')


def without_fenced_code(text):
    """The text with lines inside Markdown fenced code blocks blanked, line numbers kept."""
    kept, fence = [], None
    for line in text.split('\n'):
        run = FENCE.match(line)
        if fence is None and run and not (run.group(1)[0] == '`' and '`' in line[run.end():]):
            # a backtick fence's info string holds no backtick; ```x``` is inline code, not a fence
            fence = run.group(1)
            kept.append('')
        elif fence is not None:
            if run and run.group(1)[0] == fence[0] and len(run.group(1)) >= len(fence) and \
                    not line[run.end():].strip():
                fence = None
            kept.append('')
        else:
            kept.append(line)
    return '\n'.join(kept)


def conflict_lines(text, markdown=False):
    """Line numbers of conflict markers, or [] when the text holds none."""
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    if markdown:
        text = without_fenced_code(text)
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
        if shutil.which('git') is None or not (ROOT / '.git').exists():
            self.skipTest('needs Git and a clone: a source archive has no list of tracked files')
        found = {name: lines for name, text in tracked_text_files()
                 if (lines := conflict_lines(text, markdown=name.endswith('.md')))}
        self.assertEqual(found, {}, 'resolve these merge conflicts before committing')

    def test_the_marker_reader_finds_a_conflict_and_ignores_headings(self):
        conflict = 'a\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> origin/main\nb\n'
        self.assertEqual(conflict_lines(conflict), [2, 4, 6])
        self.assertEqual(conflict_lines(conflict.replace('\n', '\r\n')), [2, 4, 6])
        heading = 'Title\n=======\n\ntext with <<<<<<< inside a line\n'
        self.assertEqual(conflict_lines(heading), [])

    def test_a_conflict_shown_in_a_markdown_code_block_is_allowed(self):
        shown = 'Example:\n\n```text\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> main\n```\n'
        self.assertEqual(conflict_lines(shown, markdown=True), [])
        self.assertEqual(conflict_lines(shown), [4, 6, 8])  # outside Markdown a fence is just text
        self.assertEqual(conflict_lines(shown + '<<<<<<< HEAD\n', markdown=True), [10])
        inline = '```example``` is inline code\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> main\n'
        self.assertEqual(conflict_lines(inline, markdown=True), [2, 4, 6])


if __name__ == '__main__':
    unittest.main()
