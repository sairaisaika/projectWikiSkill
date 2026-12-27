"""This repository's own pages: local links that lead nowhere, reports their index does not link, and finished
documents that stand among the current ones.

Reads the working files Git tracks. Links to pages are read by the helper's own reader of authored pages and the
others with its pattern, so one that spans lines or stands in code or a comment is not read. A line indented by four
spaces counts as code, also where Markdown joins it to the paragraph above."""
import contextlib
import hashlib
import importlib.util
import json
import posixpath
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)
REPORTS = 'evals/reports/'
SESSION = re.compile(r'\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b')

# Taken from the seven documents where they stood before the move, at c2d8833.
ARCHIVED = {
    'doctor-hook-observation-plan.md': '75ae91bf8ab0b130',
    'evidence-selection-diagnostics-plan.md': '1e37b678020f6f97',
    'plugin-plan.md': 'e10553dc48c8d5ce',
    'release-0.2.40-handoff.md': '2d80c561569349d7',
    'session-log.md': '64026519cf764d93',
    'wiki-evolution-claude-plan.md': '3eff21cae03b4faa',
    'wiki-evolution-pipeline-plan.md': 'c16204b170bf0299',
}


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


def link_tokens(content, quoted=False):
    """Each link of a text as its line, its destination and whether it stands in a quote. A quote is read as a text of
    its own, so code and comments count there as they do outside."""
    lines, count = {}, len(content.splitlines())
    wiki.markdown_scan(content, on_prose=lambda index, line: lines.update({index: line}))
    inner = {index: re.sub(r'^ {0,3}> ?', '', line) for index, line in lines.items() if re.match(r' {0,3}>', line)}
    read = '\n'.join('' if index in inner or lines.get(index, '').startswith(('    ', '\t')) else lines.get(index, '')
                     for index in range(count)) + '\n.'  # so that a comment nothing closes reaches the last line
    found = []
    for token in wiki.AUTHORED_LINK_TOKEN.finditer(read):
        first, last = (read.count('\n', 0, end) for end in token.span())
        if token['destination']:
            found.append((first + 1, token['destination'].strip('<>'), quoted))
        for index in range(first, last + 1):  # a comment around a quote hides it
            inner.pop(index, None)
    for index in sorted(inner):
        if index - 1 not in inner:
            block = []
            while index + len(block) in inner:
                block.append(inner[index + len(block)])
            found += [(index + line, target, True) for line, target, _ in link_tokens('\n'.join(block), True)]
    return found


def file_links(root, page):
    """The local single-line links of a page: line, path from the root, heading, and whether it stands in a quote."""
    found = []
    for line, destination, quoted in link_tokens((root / page).read_text(encoding='utf-8-sig')):
        url = urlsplit(destination)
        if (url.path or url.fragment) and not url.scheme and not url.netloc:
            folder = '' if url.path.startswith('/') else posixpath.dirname(page)
            target = posixpath.normpath(posixpath.join(folder, unquote(url.path).lstrip('/'))) if url.path else page
            found.append((line, target, unquote(url.fragment), quoted))
    return found


def leads_nowhere(root, target, heading):
    """Whether a link finds no file or folder, or no such heading in a page."""
    if (root / target).is_dir():
        return False
    try:
        wiki.verify_ref(root, target + ('#' + heading if heading and target.lower().endswith('.md') else ''))
    except (wiki.Invalid, OSError):
        return True
    return False


def untidy(root, tracked):
    """Every broken local link as page, line and target, and every report its index does not link."""
    pages = [name for name in tracked if name.endswith('.md')]
    broken = [f"{link['source']}:{link['line']} -> {link['target']}" for link in wiki.authored_link_report(root, pages)['issues']]
    # the helper's reader takes neither links in quotes nor links to other files than pages
    broken += [f'{page}:{line} -> {target}' for page in pages for line, target, heading, quoted in file_links(root, page)
               if (quoted or not target.lower().endswith('.md')) and leads_nowhere(root, target, heading)]
    linked = {target for _, target, _, _ in file_links(root, REPORTS + 'README.md')}
    return (broken,
            [name for name in tracked if name.startswith(REPORTS) and name != REPORTS + 'README.md' and name not in linked])


def out_of_place(root, tracked):
    """Finished documents outside the history, a status page that is not about now, and session numbers in reports."""
    found = [name for name in tracked if name == 'PROJECT.md' or re.fullmatch(r'docs/[^/]+\.md', name)]
    status = (root / 'docs/wiki/status.md').read_text(encoding='utf-8')
    sections = re.split(r'^## Current state$', status, flags=re.MULTILINE)[1:]
    if len(sections) != 1:
        found.append(f'docs/wiki/status.md: {len(sections)} sections named Current state')
    version = json.loads((root / 'plugin.json').read_text(encoding='utf-8'))['version']
    current = [re.split(r'^#{1,2} ', section, flags=re.MULTILINE)[0] for section in sections]
    if not any(re.search(rf'(?<![\d.]){re.escape(version)}(?![\d.]*\d)', section) for section in current):
        found.append(f'docs/wiki/status.md: {version} is missing')
    for name in tracked:
        if name.startswith(REPORTS):
            for number, line in enumerate((root / name).read_text(encoding='utf-8').splitlines(), 1):
                if SESSION.search(line):
                    found.append(f'{name}:{number}: a session number')
    return found


def fingerprint(content):
    """The first 16 digits of the hash of a text without its link targets, which may change when a file moves."""
    return hashlib.sha256(re.sub(r'\]\([^)\n]*\)', ']()', content).encode('utf-8')).hexdigest()[:16]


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

    def test_a_link_shown_as_code_links_no_report_and_a_link_to_a_missing_file_of_any_kind_is_listed(self):
        # S-622, S-623
        pages = {REPORTS + 'README.md': '# Reports\n\n`[First](first.json)`\n\n```\n[First](first.json)\n```\n',
                 REPORTS + 'first.json': '{}\n',
                 'page.md': '# Page\n\n[code](src/gone.py#L3), [here](evals/reports/first.json), [out](https://example.invalid/x.py)\n'}
        with project(pages) as root:
            self.assertEqual(untidy(root, list(pages)), (['page.md:3 -> src/gone.py'], [REPORTS + 'first.json']))

    def test_a_broken_link_in_a_quote_is_listed(self):
        # S-635
        pages = {REPORTS + 'README.md': '# Reports\n', 'other.md': '# Other\n',
                 'page.md': '# Page\n\n> [rule](gone.md)\n> [code](gone.py)\n> [here](other.md#other)\n> `[no](x.md)`\n'}
        with project(pages) as root:
            self.assertEqual(untidy(root, list(pages)), (['page.md:3 -> gone.md', 'page.md:4 -> gone.py'], []))

    def test_a_quote_is_read_as_a_page_of_its_own(self):
        # S-637
        pages = {REPORTS + 'README.md': '# Reports\n', 'page.md': '# Page\n\n> ```\n> [rule](gone.md)\n> ```\n>\n>     [code](gone.md)\n>\n'
                 '> <!-- [note](gone.md) -->\n>\n> > ~~~\n> > [deep](gone.md)\n> > ~~~\n> > [last](gone.md)\n\n```\n> [shown](gone.md)\n```\n\n<!--\n> [hidden](gone.md)\n-->\n\n<!--\n> [open](gone.md)\n'}
        with project(pages) as root:
            self.assertEqual(untidy(root, list(pages)), (['page.md:14 -> gone.md'], []))

    def test_a_link_that_starts_with_a_slash_is_read_from_the_root_of_the_repository(self):
        # S-632
        pages = {REPORTS + 'README.md': '# Reports\n\n[First](/evals/reports/first.json), [gone](/src/gone.py)\n', REPORTS + 'first.json': '{}\n'}
        with project(pages) as root:
            self.assertEqual(untidy(root, list(pages)), ([REPORTS + 'README.md:3 -> src/gone.py'], []))

    def test_only_current_documents_stand_outside_the_history(self):
        # S-608
        self.assertEqual(out_of_place(ROOT, tracked_files()), [])

    def test_the_archived_documents_hold_the_text_they_had_before_the_move(self):
        # S-608, S-627, S-631
        kept = {name: fingerprint((ROOT / 'docs/wiki/plan-history' / name).read_text(encoding='utf-8')) for name in ARCHIVED}
        self.assertEqual(kept, ARCHIVED)
        states = (ROOT / 'docs/wiki/plan-history/version-status-log.md').read_text(encoding='utf-8')
        # newer states are added above this one, so the old page stands from here to the end of the file
        self.assertEqual(fingerprint(states.split('\n## State at 0.2.39, 2026-11-17\n', 1)[1]), '7c610a72123d1e88')
        self.assertEqual(fingerprint('# T\n[a](b.md)\n'), fingerprint('# T\n[a](../c.md)\n'))
        self.assertNotEqual(fingerprint('# T\n[a](b.md)\n'), fingerprint('# T\n[b](b.md)\n'))

    def test_each_document_out_of_place_is_listed(self):
        # S-603, S-604, S-605, S-606, S-607, S-624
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
            'a version in another section': ({'docs/wiki/status.md': state.replace('0.2.43', '0.2.42') + '\n## History\n\n0.2.43\n'},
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
