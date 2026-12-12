"""Checks on this repository's own tracked text that review rounds found by hand.

A merge of main into a branch once committed CHANGELOG.md with conflict markers; the suite
and `check` both passed and only a reviewer noticed (eighth three-step retrospective).

What counts: Git's default markers, seven characters wide (`merge.conflictMarkerSize` and the
`conflict-marker-size` attribute are not set in this repository), in any tracked text file.
The check does not read Markdown or any other format. A conflict shown on purpose goes between
two lines that say only `conflict-example` and `/conflict-example`, written as a comment of the
file's format: `<!-- conflict-example -->`, `# conflict-example` or `// conflict-example`.
An opening line without its closing line is reported too.
"""
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
# A < or > marker is seven characters, then a space and a label (Git writes the space even when
# the label is empty) or the line end; the = separator stands alone.
# Setext headings also underline with = runs, so a file needs a < or > marker to count.
OPEN = re.compile(r'^<{7}(?: |$)', re.M)
SPLIT = re.compile(r'^={7}$', re.M)
CLOSE = re.compile(r'^>{7}(?: |$)', re.M)
EXAMPLE = re.compile(r'[ \t]*(?:<!--|#|//)[ \t]*(/?)conflict-example[ \t]*(?:-->)?[ \t]*')


def without_examples(text):
    """The text with lines between example markers blanked, line numbers kept; and an unclosed opener."""
    kept, opened = [], None
    for number, line in enumerate(text.split('\n'), 1):
        found = EXAMPLE.fullmatch(line)
        if found and not found.group(1) and opened is None:
            opened = number
            kept.append('')
        elif found and found.group(1) and opened is not None:
            opened = None
            kept.append('')
        else:
            kept.append('' if opened is not None else line)
    return '\n'.join(kept), opened


def conflict_lines(text):
    """Line numbers of conflict markers, or [] when the text holds none."""
    text = text.removeprefix('\ufeff').replace('\r\n', '\n').replace('\r', '\n')  # a BOM would hide line 1
    text, unclosed = without_examples(text)
    if unclosed is not None:
        return [unclosed]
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
        text = text_of(path.read_bytes())
        if text is not None:
            yield name, text


def text_of(data):
    """The text of a file's bytes, or None for a binary file (a NUL byte in the first 8 KiB).

    Bytes that are not UTF-8 become replacement characters: the markers are ASCII, so a file
    in another encoding is still read for them.
    """
    if b'\0' in data[:8192]:
        return None
    return data.decode('utf-8', errors='replace')


class ConflictMarkers(unittest.TestCase):
    def test_no_tracked_text_file_holds_conflict_markers(self):
        if shutil.which('git') is None or not (ROOT / '.git').exists():
            self.skipTest('needs Git and a clone: a source archive has no list of tracked files')
        found = {name: lines for name, text in tracked_text_files() if (lines := conflict_lines(text))}
        self.assertEqual(found, {}, 'resolve these merge conflicts before committing')

    def test_a_file_in_another_encoding_is_still_read(self):
        data = '\u201cquoted\u201d\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> main\n'.encode('cp1252')
        self.assertRaises(UnicodeDecodeError, data.decode, 'utf-8')
        self.assertEqual(conflict_lines(text_of(data)), [2, 4, 6])
        self.assertIsNone(text_of(b'PNG\0' + data))
        self.assertEqual(conflict_lines(text_of('\ufeff<<<<<<< HEAD\n'.encode('utf-8'))), [1])

    def test_the_marker_reader_finds_a_conflict_and_ignores_headings(self):
        conflict = 'a\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> origin/main\nb\n'
        self.assertEqual(conflict_lines(conflict), [2, 4, 6])
        self.assertEqual(conflict_lines(conflict.replace('\n', '\r\n')), [2, 4, 6])
        self.assertEqual(conflict_lines('<<<<<<< \nours\n=======\ntheirs\n>>>>>>> \n'), [1, 3, 5])  # empty labels
        self.assertEqual(conflict_lines('<<<<<<<\nours\n=======\ntheirs\n>>>>>>>\n'), [1, 3, 5])
        self.assertEqual(conflict_lines('<<<<<<<< eight\n>>>>>>>>\n'), [])
        heading = 'Title\n=======\n\ntext with <<<<<<< inside a line\n'
        self.assertEqual(conflict_lines(heading), [])

    def test_code_blocks_and_comments_do_not_hide_a_conflict(self):
        conflict = '<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> main\n'
        for before in ('```text\n', '<!--\n```\n-->\n', '```example``` inline\n'):
            with self.subTest(before=before):
                start = before.count('\n') + 1
                self.assertEqual(conflict_lines(before + conflict), [start, start + 2, start + 4])

    def test_a_conflict_between_example_markers_is_allowed(self):
        conflict = '<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> main\n'
        for opener, closer in (('<!-- conflict-example -->', '<!-- /conflict-example -->'),
                               ('# conflict-example', '# /conflict-example'),
                               ('// conflict-example', '// /conflict-example')):
            with self.subTest(opener=opener):
                self.assertEqual(conflict_lines(f'Example:\n{opener}\n{conflict}{closer}\n'), [])
        shown = f'Example:\n<!-- conflict-example -->\n{conflict}<!-- /conflict-example -->\n'
        self.assertEqual(conflict_lines(shown + '<<<<<<< HEAD\n'), [9])
        self.assertEqual(conflict_lines(f'<!-- conflict-example -->\n{conflict}'), [1])  # never closed
        self.assertEqual(conflict_lines(f'see <!-- conflict-example --> here\n{conflict}'), [2, 4, 6])


if __name__ == '__main__':
    unittest.main()
