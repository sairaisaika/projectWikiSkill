"""SKILL.md is what a host reads on every use: its size, and that shortening it lost nothing."""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'project-wiki'
LINES, BYTES = 500, 20000
# The last revision with the long entry, and the one that shortened it. Later edits of a page are not this test's.
LONG = '249e2cf453acf3620aa0ce937940925a0cfa4325'
SHORT = '4398bd730f833629aa629f0da6f8e94b63956528'


def over_limits(content):
    """What is too long in the bytes of a skill entry."""
    lines = len(content.splitlines())
    return ([f'SKILL.md has {lines} lines; the limit is fewer than {LINES}'] if lines >= LINES else []) + (
        [f'SKILL.md has {len(content)} bytes; the limit is {BYTES}'] if len(content) > BYTES else [])


def committed(revision, name):
    return subprocess.run(['git', 'show', f'{revision}:{name}'], cwd=ROOT, check=True, capture_output=True).stdout


def plain(text):
    """The words of a page: link addresses, list and table marks and line breaks aside."""
    text = re.sub(r'(?m)^\s*(?:[-#|>]+\s+)?', '', re.sub(r'\]\([^)]*\)', ']', text))
    return re.sub(r'\s+', ' ', text).strip()


def sentences(page):
    """The sentences of a page, without its front matter, and the commands of its examples."""
    body = page.split('---', 2)[2]
    commands = re.findall(r'(?m)^PYTHON .+$', body)
    prose = re.sub(r'(?s)```.*?```', '\n\n', body)
    blocks = [plain(block) for block in re.split(r'\n\s*\n|\n(?=[-|#] ?)', prose)]
    return [sentence for block in blocks for sentence in re.split(r'(?<=[.:;?])\s+', block)
            if re.search(r'\w', sentence)], commands


class SkillEntry(unittest.TestCase):
    def test_the_skill_file_stays_under_the_published_limits(self):
        self.assertEqual(over_limits(b'a\n' * 499), [])
        self.assertEqual(over_limits(b'a\n' * 500), ['SKILL.md has 500 lines; the limit is fewer than 500'])
        self.assertEqual(over_limits(b'a' * 20000), [])
        self.assertEqual(over_limits(b'a' * 20001), ['SKILL.md has 20001 bytes; the limit is 20000'])
        self.assertEqual(over_limits((SKILL / 'SKILL.md').read_bytes().replace(b'\r\n', b'\n')), [])

    def test_every_sentence_of_the_long_entry_is_still_in_the_skill(self):
        self.assertEqual(over_limits(committed(SHORT, 'project-wiki/SKILL.md')), [], 'SHORT does not name the short entry')
        told, commands = sentences(committed(LONG, 'project-wiki/SKILL.md').decode('utf-8'))
        self.assertGreater(len(told), 250)
        self.assertEqual(len(commands), 16)
        names = committed(SHORT, 'project-wiki/references/').decode('utf-8').split('\n')[2:]
        pages = [committed(SHORT, name).decode('utf-8') for name in
                 ['project-wiki/SKILL.md', *(f'project-wiki/references/{name}' for name in names if name.endswith('.md'))]]
        words = ' '.join(map(plain, pages))
        self.assertEqual([sentence for sentence in told if sentence not in words], [])
        self.assertEqual([command for command in commands if not any(command in page for page in pages)], [])

    def test_the_entry_links_every_section_moved_out_of_it(self):
        entry = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        missing = []
        for name in ('working-rules.md', 'helper-commands.md'):
            page = (SKILL / 'references' / name).read_text(encoding='utf-8')
            for heading in re.findall(r'(?m)^## (.+)$', re.sub(r'(?s)```.*?```', '', page)):
                slug = re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-')
                if f'references/{name}#{slug})' not in entry:
                    missing.append(f'{name}#{slug}')
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
