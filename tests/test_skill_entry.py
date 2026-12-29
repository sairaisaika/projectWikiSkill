"""SKILL.md is what a host reads on every use: its size, and that shortening it lost nothing."""
import importlib.util
from pathlib import Path
import re
import shlex
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'project-wiki'
LINES, BYTES = 500, 20000
# The last revision with the long entry, and the one that shortened it. Later edits of a page are not this test's.
LONG = '249e2cf453acf3620aa0ce937940925a0cfa4325'
SHORT = '8606133eeceb5149615286ed63cc2cc6a66da3fa'


def helper(name):
    spec = importlib.util.spec_from_file_location('entry_' + name, SKILL / f'scripts/{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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

    def test_the_entry_says_what_to_do_for_every_answer_that_is_not_current(self):
        source = (SKILL / 'scripts' / 'wiki.py').read_text(encoding='utf-8')
        states = set(re.findall(r"'reason': '(\w+)'", source))
        states |= set(re.findall(r'CONTEXT UNAVAILABLE \((\w+)\)', source))
        states |= {'unregistered', 'helper_manifest_missing'}
        # no_wiki stands beside helper_manifest_missing; invalid_input says itself what to correct
        states -= {'no_wiki', 'invalid_input', 'needs_review'}
        self.assertGreaterEqual(len(states), 7)
        table = (SKILL / 'SKILL.md').read_text(encoding='utf-8').split('| Answer | Do |')[1].split('\n\n')[0]
        told = {word for row in table.splitlines()[2:] for word in re.findall(r'`([^`]+)`', row.split(' | ')[0])}
        # needs_review is shown as this line, beside an owner
        self.assertEqual(sorted((states | {'RULE REVIEW REQUIRED'}) - told), [])

    def test_the_entry_says_an_answer_without_a_manifest_looked_up_nothing(self):
        entry = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        row = next(line for line in entry.splitlines() if line.startswith('| `helper_manifest_missing` |'))
        self.assertIn('Existing implementations were not looked up: unknown, not absent. Before writing your own, read the '
                      "project's list of shared implementations, if any, then search the source by name", row)

    def test_the_entry_says_how_a_lookup_is_handed_on(self):
        entry = plain((SKILL / 'SKILL.md').read_text(encoding='utf-8'))
        rules = plain((SKILL / 'references/working-rules.md').read_text(encoding='utf-8'))
        # whole sentences: a part of one still stands when the sentence is turned round
        for said in ('A brief for another agent carries what the lookup returned and says to call the shared implementation; '
                     'copying it needs a stated reason.',
                     'When a worker reports "not looked up", look it up yourself before the next round.',
                     '`query`, `context`, `find` and `locate` write no file.'):
            with self.subTest(said=said):
                self.assertIn(said, entry)
        section = rules.split('Hand work to another agent', 1)[-1].split('Evolve the Wiki through each task', 1)[0]
        for said in ('Tell the worker to call or extend that implementation. Copying it needs a reason written in the brief',
                     'A worker\'s "not looked up" is a question for whoever wrote the brief. Run the lookup or read the source '
                     'yourself before the next round, and put the answer in the next brief.',
                     '`wiki.py query`, `context`, `find` and `locate` write no file in the project or the skill',
                     "With `--allow-native-execution`, `workflow.py prepare` runs the project's own router and writes the file "
                     'named by `--output`. Without that option it refuses and does neither. When the file already holds the '
                     'same request and is still current, it runs nothing and leaves the file as it is.'):
            with self.subTest(said=said):
                self.assertIn(said, section)

    def test_the_helper_accepts_every_command_the_entry_shows(self):
        parser, seen = helper('wiki').build_parser(), []
        for name in ('SKILL.md', 'references/helper-commands.md'):
            for line in re.findall(r'(?m)^PYTHON "?<skill(?:-dir)?>/scripts/wiki\.py"? (.+)$', (SKILL / name).read_text(encoding='utf-8')):
                line = re.sub(r'\[|\]', '', line)
                with self.subTest(line=line):
                    seen.append(parser.parse_args(shlex.split(line)).command)
        self.assertGreaterEqual(len(seen), 15)


if __name__ == '__main__':
    unittest.main()
