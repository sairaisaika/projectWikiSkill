"""The two front pages: short enough to follow, the same commands in both languages, no version number to go stale."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORDS = 450


def commands(page):
    return [line for block in re.findall(r'^```sh\n(.*?)^```$', page, re.MULTILINE | re.DOTALL)
            for line in block.splitlines() if line.strip()]


def front_page_problems(english, chinese):
    """What is wrong with the pages, one line each. A word is what stands between spaces."""
    problems = []
    if len(english.split()) > WORDS:
        problems.append(f'README.md: {len(english.split())} words, at most {WORDS}')
    if commands(english) != commands(chinese):
        problems.append('README.zh-CN.md: other commands than README.md')
    if len(re.findall('^## ', english, re.MULTILINE)) != len(re.findall('^## ', chinese, re.MULTILINE)):
        problems.append('README.zh-CN.md: another number of sections than README.md')
    for name, page in (('README.md', english), ('README.zh-CN.md', chinese)):
        problems += [f'{name}: version {found}' for found in re.findall(r'(?<![\d.])0\.\d+\.\d+(?![\d.]*\d)', page)]
    return problems


class FrontPage(unittest.TestCase):
    def pages(self):
        return [(ROOT / name).read_text(encoding='utf-8') for name in ('README.md', 'README.zh-CN.md')]

    def test_the_front_pages_are_short_and_agree(self):
        # S-609, S-628
        english, chinese = self.pages()
        self.assertEqual(front_page_problems(english, chinese), [])
        before_the_question = english[:re.search('^> ', english, re.MULTILINE).start()]
        installs = commands(before_the_question)
        self.assertEqual([sum(line.startswith(host) for line in installs) for host in ('claude ', 'codex ')], [1, 2])
        self.assertEqual(len(installs), 3)

    def test_each_problem_of_a_front_page_is_listed(self):
        # S-610, S-611, S-612
        page = '# T\n\n## Install\n\n```sh\none\ntwo\n```\n'
        self.assertEqual(front_page_problems(page, page), [])
        self.assertEqual(front_page_problems('word ' * 450, ''), [])
        self.assertEqual(front_page_problems('word ' * 451, ''), ['README.md: 451 words, at most 450'])
        self.assertEqual(front_page_problems(page, page.replace('two\n', '')),
                         ['README.zh-CN.md: other commands than README.md'])
        self.assertEqual(front_page_problems(page, page + '## More\n'),
                         ['README.zh-CN.md: another number of sections than README.md'])
        self.assertEqual(front_page_problems(page + 'both carry 0.2.42.\n', page), ['README.md: version 0.2.42'])
        self.assertEqual(front_page_problems(page + 'Claude Code 2.1.292\n', page), [])


if __name__ == '__main__':
    unittest.main()
