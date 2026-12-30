"""R-32, T-100: the ways to write an import, a link or an address that `moves` tells apart. Each line below was missing when
somebody who had not written the command changed copies of it and no check noticed."""
import json
from pathlib import Path
import sys
import unittest

from two_trees import MoveLists

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'project-wiki/scripts'))
import move_list  # noqa: E402

FENCE, P = '`' * 3, {'docs/p.png': 'x', 'docs/q.png': 'x'}
TO_IMG = {'docs/p.png': 'img/p.png'}
PAY = {'app/pay.py': 'lib/pay.py'}


def link(before, behind='', text='[x](docs/p.png)'):
    return before + text + behind


class Forms(MoveLists):
    """`cases` are (files, moves, lines to change, lines to look at), a line being `path:line` or `path:line>where it leads`."""

    def check(self, *cases):
        # Each also with the line ends of Windows, which say the same.
        cases = [(at, ends, case) for at, case in enumerate(cases) for ends in ('\n', '\r\n') if ends == '\n' or any('\n' in text for text in case[0].values())]
        for at, ends, (files, moves, change, look) in cases:
            files = {name: text.replace('\r\n', '\n').replace('\n', ends) for name, text in files.items()}
            with self.subTest(case=at, ends=ends, files=[name for name, text in files.items() if text and text != 'x'], moves=moves):
                said = self.moves(files, moves)
                for part, wanted in (('to_change', change), ('to_look_at', look)):
                    found = [(f"{one['path']}:{one['line']}", one['leads_to']) for one in said[part]]
                    self.assertEqual([line + '>' + to if '>' in want else line for (line, to), want in zip(found, wanted)] + [f'{line}>{to}' for line, to in found[len(wanted):]], wanted, part)

    def test_python_imports(self):
        app, two = {'app/__init__.py': '', 'app/pay.py': ''}, {'p/src/pay.py': '', 'p/src/x.py': '', 'q/src/pay.py': '', 'q/src/x.py': ''}
        self.check(
            ({'docker/build.py': '', 'run.py': 'import docker\n'}, {'docker': 'deploy/docker'}, [], []),  # the installed one is meant
            ({'app/pay/__init__.py': '', 'app/pay/a.py': '', 'app/pay/b.py': 'from .a import x\n', 'app/in/__init__.py': ''}, {f'app/pay/{one}.py': f'app/in/{one}.py' for one in 'ab'}, [], []),
            ({'pay.py': '', 'k/__init__.py': '', 'k/n.py': 'import pay\n'}, {'pay.py': 'k/pay.py'}, ['k/n.py:1'], []),
            ({'config/__init__.py': '', 'config/config.py': '', 'config/load.py': 'from config.config import x\n'}, {'config': 'lib/deep/config'}, ['config/load.py:1>config/config.py'], []),
            ({'app.py': '', 'm.py': 'from app import pay\n'}, {'app.py': 'app/pay.py'}, ['m.py:1>app.py'], []),
            ({'app/__init__.py': '', 'app/n.py': 'from . import pay\n'}, {'app/__init__.py': 'app/pay.py'}, ['app/n.py:1>app'], []),
            ({**app, 'm.py': 'from app import pay  # the app\n'}, PAY, ['m.py:1>app/pay.py'], []),
            ({**app, 'old/app/pay.py': '', 'm.py': 'import old.app.pay, app.pay\n'}, PAY, ['m.py:1'], []),
            ({**app, 'app/pays.py': '', 'm.py': 'import app.pays, app.pay\n'}, PAY, ['m.py:1'], []),
            ({**two, 'm.py': 'import pay\n'}, {'p/src/pay.py': 'p/a/pay.py', 'q/src/pay.py': 'q/a/pay.py'}, [], ['m.py:1>p/src/pay.py', 'm.py:1>q/src/pay.py']),
            ({**two, 'n/m.py': 'import pay\n'}, {'n/m.py': 'p/src/m.py'}, [], ['n/m.py:1>p/src/pay.py', 'n/m.py:1>q/src/pay.py']),
            ({'b.pyi': '', 'a.py': 'import b\n'}, {'b.pyi': 'src/b.pyi'}, [], []),
            ({'setup.cfg': '', 'pay.py': '', 'm.py': 'import pay\n'}, {'m.py': 'k/m.py'}, [], []),
            ({'app/__init__.py': '', 'app/json.py': '', 'app/z.py': 'import json\n'}, {'app/json.py': 'app/in/json.py'}, [], []),
            ({'tools/run.py': 'import queue\n'}, {'tools/run.py': 'dev/run.py'}, [], []),
            ({'app/__init__.py': '', 'app/in_/__init__.py': '', 'm.py': 'import app.in_\n'}, {'app/in_': 'app/out'}, ['m.py:1>app/in_'], []),
            ({'app/__init__.py': '', 'app/p.pyi': '', 'm.py': 'from app import p\n'}, {'app/p.pyi': 'app/p/__init__.pyi'}, [], []),
            ({'k/__init__.py': '', 'k/a/__init__.py': '', 'k/b.py': '', 'k/a/m.py': 'from ..b import x\n'}, {'k/a': 'k/c'}, [], []),
            ({'conf/pyproject.toml': '[tool.pytest.ini_options]\npythonpath = ["lib"]\n', 'conf/lib/x.py': '', 'pay.py': '', 't/m.py': 'import pay\n'},
             {'conf/pyproject.toml': 'k/pyproject.toml', 'pay.py': 'k/lib/pay.py'}, [], []),
        )

    def test_script_imports(self):
        self.check(
            ({'web/a.ts': "import './gen/client'\n", 'web/b.ts': ''}, {'web': 'website'}, [], []),
            ({'w/a.vue': "import './lib'\n", 'w/lib/x.ts': ''}, {'w/lib': 'w/lib.old'}, [], ['w/a.vue:1>w/lib']),
            ({'w/a.ts': "// import './b'\n", 'w/b.ts': ''}, {'w/a.ts': 'w/in/a.ts'}, [], ['w/a.ts:1>w/b.ts']),
            ({'w/a.tsx': "export const A = () => <p>\n  Don't {lazy(() => import('./b'))}\n</p>\n", 'w/b.ts': ''}, {'w/b.ts': 'v/b.ts'}, [], ['w/a.tsx:2>w/b.ts']),
            ({'w/utils/index.ts': '', 'w/help.ts': '', 'w/a.ts': "// import './utils'\n"}, {'w/help.ts': 'w/utils.ts'}, [], []),
            ({'w/a.ts': "import x from './b.svg?raw'\nimport './c?worker'\n", 'w/b.svg': '', 'w/c.ts': ''}, {'w': 'v'}, [], []),
            ({'a.ts': "import '.'\n", 'b.ts': '', 'index.ts': ''}, {'a.ts': 'w/a.ts', 'b.ts': 'w/b.ts'}, ['a.ts:1>index.ts'], []),
            ({'w/a.vue': "import './b'\n", 'w/b.ts': '', 'w/b.css': ''}, {'w/b.css': 'w/in/b.css'}, [], ['w/a.vue:1>w/b.css']),
            ({'w/a.vue': "import './b'\n", 'w/b.ts': '', 'w/b.css': ''}, {'w/b.ts': 'w/in/b.ts'}, [], []),
        )

    def test_an_address_is_given_as_it_is_written(self):
        """S-928; Windows has no file of that name."""
        for text, address in (('<img src="docs/<!--p.png">\n', 'docs/<!--p.png'), ('[x](docs/<!--p.png)\n', 'docs/<!--p.png'), ('[x](docs/<!--p.png) <!-- a -->\n', 'docs/<!--p.png'), ("a <!-- b <img src='<!--.png'>\n", '<!--.png')):
            with self.subTest(text=text):
                self.assertEqual([(text[start:end], said) for start, end, said in move_list.links(text)], [(address, address)])

    def test_links_of_a_page(self):
        change, look = lambda text: ({**P, 'a.md': text}, TO_IMG, ['a.md:' + str(1 + text[:text.index('docs/p.png')].count('\n'))], []), \
            lambda text: ({**P, 'a.md': text}, TO_IMG, [], ['a.md:' + str(1 + text[:text.index('docs/p.png')].count('\n'))])
        self.check(
            *map(change, ('[x]( docs/p.png )\n', '   [c]: docs/p.png\n', '[e]:\tdocs/p.png\n', '<IMG src="docs/p.png">\n', '<img\n  src="docs/p.png"\n>\n', '<video poster="docs/p.png">\n',
                          '<img src = "docs/p.png">\n', '<img srcset="docs/q.png 1x,docs/p.png 2x">\n', '<img srcset="docs/p.png, docs/q.png 2x">\n', '<img SRC="docs/p.png">\n', '<img SrcSet="docs/p.png 2x">\n',
                          link(f'    {FENCE}\n'), link(f'   {FENCE}\ny\n   {FENCE}\n'), link(f'{FENCE}\ny\n`````\n'), link(f'{FENCE}\ny\n{FENCE}  \n'),
                          link('a ` b\n\n', '\n\n` c\n'), link('a ` b\n  \n', '\n  \n` c\n'), link('a ``` ', ' `` b\n'))),
            # Four spaces make code of a line, but not in a paragraph or in an item of a list.
            *map(change, (link('a\n    '), link('- a\n\n    '), link('12. a\n\n    b\n\n    '), link('- a\n\n  b\n\n    '), link('\n   '), link('\n   \n   '), link('- a\nb\n\n    '), link('    a\nb\n    '),
                          link('#a\n    '), link('####### a\n    '), link('===\n    '), link('--\n    '), link('- - a\n\n    '), link('<p>\n    '), link('a <!-- b -->\n    '), link('> a\n    '), link(f'- {FENCE}\n  b\n  {FENCE}\n\n    '))),
            *map(look, (link('    '), link('\t'), link('  \t'), link('a\n\n    '), link('a\n \t \n    '), link('a\n\n    b\n    '), link('a\n\n    b\n\n      '), link('- a\n\nb\n\n    '), link('# a\n    '),
                        link('- a\n# b\n    '), link('-a\n\n    '), '    <img src="docs/p.png">\n',
                        link('   # a\n    '), link('#\n    '), link('---\n    '), link(' * * *\n    '), link('a\n===\n    '), link('a\n---\n    '), link('- a\n\n---\n    '), link(f'{FENCE}\n- a\n{FENCE}\n    '), link('~~~\n#a\n~~~~\n    '),
                        link('<!-- a -->\n    '), link('<!--\n- a\n-->\n    '))),
            *map(change, ('<img src=docs/p.png>\n', '<img alt=a src=docs/p.png />\n', '<use xlink:href="docs/p.png"/>\n', '- [k]: docs/p.png\n', '> 1. [k]: docs/p.png\n', link(f'{FENCE} x`y\n'), link('- a ` b\n- ', '\n- c ` d\n'), link('a ` b\n# c ` d\n'))),
            *map(look, ('<img data-src="docs/p.png">\n', '<img alt="src=\'docs/p.png\'">\n', '<img alt="a src=docs/p.png">\n', '<img x.src="docs/p.png">\n')),
            *map(change, (r'\\[x](docs/p.png)' + '\n', r'[a\]b](docs/p.png)' + '\n', '[a [b] c](docs/p.png)\n', '![a](docs/p.png)\n', '[x](docs/p.png "t")\n', "[x](docs/p.png\n't')\n", '[x](<docs/p.png> (t))\n', '[a\nb](docs/p.png)\n', '> [a\n> b](docs/p.png)\n',
                          '[k]: docs/p.png "t"\n', 'a\n\n[k]: docs/p.png\n', '[j]: b\n[k]: docs/p.png\n', '# a\n[k]: docs/p.png\n', '1. a\n\n    [k]: docs/p.png\n', r'\`[x](docs/p.png)\`' + '\n')),
            *map(look, (r'\[x](docs/p.png)' + '\n', '[x](docs/p.png\n', r'[x\](docs/p.png)' + '\n', 'x](docs/p.png)\n', '[x](docs/p.png y)\n', '[x](docs/p.png "t)\n', '[x\n\ny](docs/p.png)\n', '[x\n- y](docs/p.png)\n', '[a [b](c) d](docs/p.png)\n', r'\<img src="docs/p.png">' + '\n',
                        'a\n[k]: docs/p.png\n', '[k]: docs/p.png b\n')),
            ({**P, 'a.md': r'[x](docs\/p.png)' + '\n'}, TO_IMG, ['a.md:1'], []),
            # Links and paragraphs: a bracket is closed in the paragraph that opened it, and a title has no empty line.
            *map(look, ('[x\n---\n](docs/p.png)\n', '[x\n> q\n](docs/p.png)\n', '[x\n***\n](docs/p.png)\n', '> [x\n> > y](docs/p.png)\n', '- a\n    - [x\n    - y](docs/p.png)\n', '[x](docs/p.png "a\n\nb")\n', '[k]: docs/p.png "a\n\nb"\n', '[k]: docs/p.png)\n', '[k]: docs/p.png(\n', '[](<docs/p.png\n>)\n',
                        '[x`](docs/p.png)`\n', '[x<b a="](docs/p.png)">\n')),
            *map(change, ('[x](docs/p.png "a\nb")\n', '[k]:\n  docs/p.png\n', '[k]: docs/p.png\n"t"\n', '[k]: <docs/p.png>\n', '1. ---\n[k]: docs/p.png\n', '> a\n>\n> [k]:\n> docs/p.png\n', '[x\\\\](docs/p.png)\n', '\\\\[x](docs/p.png)\n', '[x](\ndocs/p.png)\n')),
            *map(change, ('[x\n2. y](docs/p.png)\n', '[x\n*\n](docs/p.png)\n', '[x\n1.\n](docs/p.png)\n', '> [x\n> 2) y](docs/p.png)\n', '- [x\n  2. y](docs/p.png)\n')),
            *map(look, ('[x\n1. y](docs/p.png)\n', '1. [x\n2. y](docs/p.png)\n', '- [x\n-\n](docs/p.png)\n', '- a\n  - [x\n  -\n  y](docs/p.png)\n')),
            *(({**P, 'a.md': f'<img src="{said}">\n'}, TO_IMG, ['a.md:1'], []) for said in ('docs/p&#46png', 'docs/p&#x2E&#112;ng', 'docs&#47p.png', f'docs/p&#{"0" * 5000}46png', f'docs/p&#x{"0" * 5000}2E;png')),
            *map(change, ('<img title=">" src="docs/p.png">\n', "<img title='<b>' src=docs/p.png />\n", '<img alt="`" src="docs/p.png"> `a`\n', '<img alt="<!--" src="docs/p.png">\n', r'\\\\<img src="docs/p.png">' + '\n', 'a <!-- b <img src="docs/p.png">\n', '<Img style={{width: 1}} src="docs/p.png" />\n')),
            *map(look, ('<img src="docs/p.png\n', '<img title="a src=docs/p.png>\n', 'a <!-- <img src="docs/p.png"> -->\n', '`<img title=">" src="docs/p.png">`\n')),
            *map(look, (f'a <!-- {"x" * 5000} <img src="docs/p.png"> -->\n', f'a <!-- {"x" * 5000} [x](docs/p.png) -->\n', 'a <!--\n' + 'x\n' * 100 + '[x](docs/p.png) -->\n')),
            *map(change, ('a <!-- [x](docs/p.png)\n\n-->\n', 'a --> <!-- [x](docs/p.png)\n', 'a <!-- <img src="docs/p.png">\n- b -->\n')),
            ({**P, 'a.mdx': '<Img on={() => { a() }} src="docs/p.png" />\n'}, TO_IMG, ['a.mdx:1'], []),
            *(({'docs/a\u00a9_f.png': '', 'a.md': text}, {'docs/a\u00a9_f.png': 'img/a.png'}, ['a.md:1'], []) for text in ('<img src="docs/a&copy_f.png">\n', '<img src="docs/a&copy;_f.png">\n', '[x](docs/a&copy;_f.png)\n')),
            ({'docs/a&copy=b.md': '', 'a.md': '<a href="docs/a&copy=b.md">x</a>\n\n[x](docs/a&copy=b.md)\n'}, {'docs/a&copy=b.md': 'img/a.md'}, ['a.md:1', 'a.md:3'], []),
            *(({**P, 'a.md': text}, TO_IMG, ['a.md:1'], []) for text in ('[x](docs/p&#46;png)\n', '[x](docs/p&#x2E;png)\n', '[k]: docs&sol;p.png\n', '<img src="docs/p&#46;png">\n')),
            *(({'docs/p((1)).png': '', 'a.md': text}, {'docs/p((1)).png': 'img/p.png'}, ['a.md:1'], []) for text in ('[x](docs/p((1)).png)\n', '[k]: docs/p((1)).png\n', '[x](<docs/p((1)).png>)\n')),
            # Windows line ends.
            *(({**P, 'a.md': text.replace('\n', '\r\n')}, *said) for text, *said in ((f'{FENCE}\na\n{FENCE}\n[x](docs/p.png)\n', TO_IMG, ['a.md:4'], []), ('a ` b\n\n[x](docs/p.png)\n\nc ` d\n', TO_IMG, ['a.md:3'], []), ('---\n    [x](docs/p.png)\n', TO_IMG, [], ['a.md:2']),
                                                                              ('[k]: docs/p.png\n[x](docs/p.png)\n', TO_IMG, ['a.md:1', 'a.md:2'], []), ('[a\n\nb](docs/p.png)\n', TO_IMG, [], ['a.md:3']))),
            ({**P, 'a.mdx': link('    ')}, TO_IMG, ['a.mdx:1'], []),  # that kind of page has no such code
            *map(look, ('    [d]: docs/p.png\n', '<img mysrc="docs/p.png">\n', link('~~~\n', '\n~~~\n'), link('- y\n\n   ~~~\n   ', '\n   ~~~\n'), link(f'{FENCE}\n'), link(f'{FENCE}\n{FENCE}js\n', f'\n{FENCE}\n'),
                        link('``', '``\n'), link('`a\n', '`\n'), link('``a ` ', ' ` c``\n'), link('`a `` ', ' b `\n'), link('<!-- '), '[x](//docs/p.png)\n')),
            ({**P, 'a.md': '<img src="">\n'}, TO_IMG, [], []),
            ({**P, 'a.md': '<img src="docs/p.png" srcset="docs/q.png 1x"> [![a](docs/p.png)](docs/q.png)\n'}, {name: 'i/' + name for name in P}, ['a.md:1>docs/p.png', 'a.md:1>docs/q.png'], []),
            ({'a.md': '[y](d)\n', 'd/x.md': '', 'e/y.md': ''}, {'d/x.md': 'f/x.md', 'e/y.md': 'd/y.md'}, ['a.md:1>d'], []),
            ({'docs/a.md': '[z](.)\n', 'docs/b.md': ''}, {'docs/a.md': 'x/y/a.md'}, ['docs/a.md:1>docs'], []),
            ({'docs/c d.md': '', 'docs/a.md': '[x](c%20d.md)\n[x](c%20d.md?q)\n'}, {'docs': 'guide'}, [], []),
            ({'docs/A.MD': '[y](../b.md)\n', 'b.md': ''}, {'b.md': 'x/y/b.md'}, ['docs/A.MD:1'], []),
            ({'a.txt': '[x](app/pay.py)\n', 'app/pay.py': ''}, PAY, [], ['a.txt:1']),
            ({'a.md': '[y](x-y:/../b.md)\n', 'b.md': ''}, {'b.md': 'c/b.md'}, [], []),
            ({**P, 'a.md': '[`docs/p.png`](docs/p.png)\n'}, TO_IMG, ['a.md:1'], ['a.md:1']),
        )

    def test_addresses_in_a_text(self):
        pay = {'app/pay.py': '', 'app/z.py': ''}
        seen, silent = (lambda name, *texts: [({**pay, name: text + '\n'}, PAY, [], [name + ':1>app/pay.py']) for text in texts]), (lambda name, *texts: [({**pay, name: text + '\n'}, PAY, [], []) for text in texts])
        self.check(
            *silent('a.txt', 'my-app/pay.py', 'x@app/pay.py', 'xfrom app import pay'),
            *seen('a.txt', 'see app/pay.py.', 'app/pay.charge.x', 'from app import (pay, x)', 'from app import x, pay as q', 'from app import pay as p'),
            *seen('z.py', '"\\u5B57app/pay.py"', '"\\rapp/pay.py"', '"\\tapp/pay.py"', '"app/pay.py\\n"', 'Path("app" ) / "pay.py"', '"app" / F"pay.py"', '"app" / rb"pay.py"', '"app/" / "pay.py"'),
            *silent('ops/a.sh', 'P="a", "b"\ncp $app/pay.py x'),
            ({'w/s p.csv': '', 'c.py': '"w" / "s p.csv"\n'}, {'w/s p.csv': 'v/s p.csv'}, [], ['c.py:1']),
            *(({'run.sh': '', 'Dockerfile': '', 'c/a.py': '', name: text}, {'run.sh': 'o/run.sh', 'Dockerfile': 'o/Dockerfile', 'c': 'o/c'}, [], look) for name, text, look in (
                ('w/a.txt', './run.sh\n', ['w/a.txt:1>run.sh']), ('w/a.txt', './c\n', ['w/a.txt:1>c']), ('a.txt', '../c/\n', ['a.txt:1>c']), ('a.txt', '$(pwd)/Dockerfile\n', ['a.txt:1>Dockerfile']),
                ('a.txt', '/c/new.txt\n', []), ('a.txt', '../../c\n', []), ('a.txt', 'c/new.txt\n', ['a.txt:1>c']), ('w/a.txt', 'see Dockerfile.\n', []), ('a.txt', '$X/Dockerfile/y\n', []), ('a.txt', '$/Dockerfile\n', []),
                ('a.txt', '/Dockerfile\n', []))),
            *(({'setup.py': '', name: text}, {'setup.py': 'o/setup.py'}, [], look) for name, text, look in (('w/a.txt', 'python setup.py x\n', ['w/a.txt:1>setup.py']), ('a.txt', '../../setup.py\n', []))),
            ({'w/net/pay.ts': '', 'a.txt': 'net/pay.charge\n'}, {'w/net/pay.ts': 'w/pay.ts'}, [], []),
        )

    def test_which_file_an_address_belongs_to(self):
        self.check(
            ({'w/a.txt': './x\n', 'w/x.txt': ''}, {'w': 'v/u'}, [], []),
            ({'w/a.txt': 'x.txt\n', 'w/x.txt': ''}, {'w/a.txt': 'v/a.txt'}, [], []),
            ({'c/x.txt': './deep\n', 'c/deep/y.txt': ''}, {'c': 'p/c'}, [], []),
            ({'w/a.txt': '../c\n', 'c/x.txt': ''}, {'c': 'p/c'}, [], ['w/a.txt:1>c']),
            ({'w/sub/b.ts': '', 'v/sub/b.ts': '', 'w/a.yml': 'sub/b\n'}, {'w/sub/b.ts': 'w/b.ts'}, [], []),
            ({'a/pay.ts': '', 'a/pay/x.ts': '', 'c.txt': 'a/pay\n'}, {'a/pay.ts': 'b/pay.ts', 'a/pay/x.ts': 'b/pay/x.ts'}, [], ['c.txt:1>a/pay.ts']),
            ({'w/k/a.sh': 'cd ../\ncp x ./\n', 'w/b.txt': '', 'w/k/c.txt': ''}, {'w/k/a.sh': 'v/a.sh'}, [], []),
            ({'x/a.txt': 'js/app.js\njs/app\n', 'x/js/app.js': '', 'js/app.js': ''}, {'x/a.txt': 'y/z/a.txt'}, [], []),  # there is one at the root
            ({'x/a.txt': 'js/app.js\njs/app\n', 'x/js/app.js': ''}, {'x/a.txt': 'y/z/a.txt'}, [], ['x/a.txt:1>x/js/app.js', 'x/a.txt:2>x/js/app.js']),
            ({'src/index.py': '', 'z/a/src/index.py': '', 'a.txt': 'src.index\nz.a.src.index\n'}, {'src/index.py': 'n/index.py', 'z/a/src/index.py': 'n/a.py'}, [], ['a.txt:1>src/index.py', 'a.txt:2>z/a/src/index.py']),
            ({'q/a/core/x.txt': '', 'z/a/core/x.txt': '', 'a.txt': 'a/core\n'}, {'q/a/core': 'q/b'}, [], []),
            ({'a/core/x.txt': '', 'z/a/core/x.txt': '', 'a.txt': 'a/core\n'}, {'a/core': 'q/b'}, [], ['a.txt:1>a/core']),
            ({'app/v1.0/x.txt': '', 'a.txt': 'app/v1\napp.v1.0\n'}, {'app/v1.0': 'app/v2'}, [], ['a.txt:2>app/v1.0']),
            ({'app/__init__.py': '', 'app/x.py': '', 'a.txt': 'app.x\n'}, {'app/__init__.py': 'lib/__init__.py'}, [], []),
            ({'app/in/__init__.py': '', 'a.txt': 'app.in.x\n'}, {'app/in/__init__.py': 'lib/__init__.py'}, [], ['a.txt:1>app/in/__init__.py']),
            ({'w/b.ts': '', 'c.txt': 'w/b.cjs\nw/b.jsx\n'}, {'w/b.ts': 'v/b.ts'}, [], ['c.txt:1>w/b.ts', 'c.txt:2>w/b.ts']),
            ({'w/b.pyw': '', 'w/c.pyi': '', 'c.txt': 'w.b\nw.c\n'}, {'w/b.pyw': 'v/b.pyw', 'w/c.pyi': 'v/c.pyi'}, [], ['c.txt:1>w/b.pyw', 'c.txt:2>w/c.pyi']),
            ({'w/k.css': '', 'w/z.txt': '', 'd.txt': 'w/k.js\n'}, {'w/k.css': 'v/k.css'}, [], []),
            ({'app/[id]/x y.txt': '', 'app/z.txt': '', 'w/s p.csv': '', 'w/z.txt': '', 'c.py': '# app/[id]/x y.txt\n# w/s p.csv2\n# app/[id]x\n'}, {'app/[id]': 'lib/[id]', 'w/s p.csv': 'v/s p.csv'}, [], ['c.py:1>app/[id]/x y.txt']),
        )

    def test_what_a_script_counts_from_its_own_place(self):
        move = {'t/a.sh': 'u/v/a.sh'}
        self.check(*(({'t/a.sh': text + '\n'}, move, [], ['t/a.sh:1']) for text in ('cd "${BASH_SOURCE[0]}"', 'cd $(dirname "$0")', 'cd $(dirname -- "$0")', 'cd $(dirname $0)', 'import.meta.dirname')),
                   ({'t/a.sh': 'x__file__\n'}, move, [], []), ({'t/a.sh': 'cd $(dirname "$0")\n'}, {'t/a.sh': 't/b.sh'}, [], []))

    def test_what_kind_of_file_is_read(self):
        big, two_mb = 'app/pay.py\n', 2 * 1024 * 1024
        for size in (2_020_000, two_mb):
            with self.subTest(size=size):
                said = self.moves({'app/pay.py': '', 'a.txt': big + 'x' * (size - len(big))}, PAY)
                self.assertEqual((self.lines(said, 'to_look_at'), said['files_not_read']), ([('a.txt', 1)], 0))
        for title, content, look in (('two bytes a letter', b'\xfe\xff' + big.encode('utf-16-be'), [('a.txt', 1)]), ('no text', b'app/pay.py\n' + b'y' * 480 + b'\0', []),
                                     ('text at its start', b'app/pay.py\n' + b'y' * 1500 + b'\0', [('a.txt', 1)])):
            with self.subTest(case=title):
                self.tree('now', {'app/pay.py': '', 'a.txt': ''})
                (self.root / 'now/a.txt').write_bytes(content)
                self.assertEqual(self.lines(self.asked(PAY), 'to_look_at'), look)
        self.tree('now', {'app/__init__.py': '', 'app/pay.py': '', 'a.txt': '', 'b.md': '', 'c.py': ''})
        for name, text in (('a.txt', b'a\r\nb\r\nsee app/pay.py\r\n'), ('b.md', b'a\r\nb\r\n[x](app/pay.py)\r\n'), ('c.py', b'x = 1\r\n\r\nfrom app import pay\r\n')):
            (self.root / 'now' / name).write_bytes(text)
        said = self.asked(PAY)
        self.assertEqual((self.lines(said, 'to_look_at'), self.lines(said, 'to_change')), ([('a.txt', 3)], [('b.md', 3), ('c.py', 3)]))

    def test_the_numbers_beside_each_address(self):
        said = self.moves({'app/__init__.py': '', 'app/pay.py': '', 'm.py': 'from app.pay import x, y\n', 'a.md': '[y](app/pay.py) and [z](app/pay.py)\n', 'b.py': 'from app import pay\n'}, PAY)
        self.assertEqual((said['moves'][0]['references'], said['moves'][0]['mentions'], said['to_change'][1]['written']), (3, 0, 'from app import pay'))
        said = self.moves({'t/a.sh': 'cd "$(dirname "$0")"\n'}, {'t/a.sh': 'u/v/a.sh'})
        self.assertEqual(said['moves'][0]['mentions'], 0)
        said = self.moves({'tools/token.py': '', 'tools/run.py': 'from token import x\n'}, {'tools/token.py': 'lib/token.py'})
        self.assertEqual((said['moves'][0]['mentions'], self.lines(said, 'to_look_at')), (1, [('tools/run.py', 1)]))
        two = {f'{one}/src/{name}.py': '' for one in 'pq' for name in ('pay', 'x')}
        self.assertEqual({one['references'] for one in self.moves({**two, 'm.py': 'import pay\n'}, {'p': 'x/p', 'q': 'x/q'})['moves']}, {0})

    def test_the_starts_of_the_list(self):
        two = {f'{one}/src/{name}.py': '' for one in 'pq' for name in ('pay', 'x')}
        said = self.moves({**two, 'm.py': 'import pay\n'}, {'p': 'x/p', 'q': 'x/q'})
        self.assertEqual([(one['from'], one['to'], one['imports']) for one in said['starts']], [('p/src', 'x/p/src', 1), ('q/src', 'x/q/src', 1)])
        said = self.moves({'k/__init__.py': '', 'k/a.py': 'from . import b\nfrom .b import x\n', 'k/b.py': ''}, {'k': 'z/k'})
        self.assertEqual(said['starts'], [])  # they count from the file
        said = self.moves({'s/setup.py': '', 's/k/__init__.py': '', 's/k/a.py': '', 's/tests/t.py': 'import k.a\n'}, {'s': 'v'})
        self.assertEqual(said['starts'], [])  # the file that says where packages start moves too

    def test_what_stands_written_in_a_line(self):
        for name, text, moves, files, written in (('c.py', '"xapp/[id]/page.tsx"', {'app/[id]': 'lib/[id]'}, {'app/[id]/page.tsx': ''}, '[id]/page.tsx'),
                                                  ('w.yml', 'uses: ./app/pay.py@v1', PAY, {'app/pay.py': '', 'app/z.py': ''}, './app/pay.py@v1'),
                                                  ('run.bat', 'type 文\\说明.md', {'文/说明.md': 'x/说明.md'}, {'文/说明.md': '', '文/b.md': ''}, '文\\说明.md')):
            with self.subTest(text=text):
                found = self.moves({**files, name: text + '\n'}, moves)['to_look_at']
                self.assertEqual([(one['written'], one['leads_to']) for one in found], [(written, next(iter(files)))])

    def test_the_folders_of_the_list(self):
        said = self.moves({'d/s/a.x': '', 'd/t/b.x': '', 'n.md': '[a](d/s)\n'}, {'d': 'e'})
        self.assertIn({'from': 'd/s', 'to': 'e/s', 'references': 1, 'mentions': 0}, said['folders'])
        said = self.moves({'c/a.py': '', 'c/deep/b.py': '', 'a.txt': 'c/deep/new.py\n'}, {'c': 'p/c'})
        self.assertIn(('c/deep', 'p/c/deep'), [(one['from'], one['to']) for one in said['folders']])
        said = self.moves({f'{one}/x.txt': '' for one in 'bfcaed'}, {one: 'z/' + one for one in 'fbdaec'})
        self.assertEqual([one['from'] for one in said['folders']], list('abcdef'))

    def test_what_a_plan_and_an_agreement_say(self):
        self.assertEqual(self.moves({'a.py': ''}, {'a.py': 'b.py'}, old_addresses='k')['old_addresses'], 'k')
        said = self.moves({'c/a.py': '', '.project-wiki/structure.json': json.dumps({'areas': [{'name': 'c', 'path': 'c', 'holds': 'x'}]})}, {'c/a.py': 'd/a.py'})
        self.assertEqual((said['problems'], self.code), ([], 0))
        self.assertIn('zzz.py', self.asked({'zz/longer.py': 'x.py', 'zzz.py': 'y.py'}, wrong=True)['error'])
        good = '{"from": "c/a.py", "to": "b.py"}'
        for plan, named in (('[1]', 'moves'), ('{"gain": "x", "moves": {"a": 1}}', 'moves'), ('{"gain": "x"}', 'moves'), (f'{{"gain": "x", "note": 1, "moves": [{good}]}}', 'note'), ('{"gain": "x", "moves": [null]}', '1'),
                            (f'{{"gain": "x", "moves": [{good[:-1]}, "why": 1}}]}}', '1'), (f'{{"gain": "x", "gain": "y", "moves": [{good}]}}', 'gain'), (f'{{"gain": "x", "moves": [{good}, null]}}', '2')):
            with self.subTest(plan=plan):
                self.assertRegex(self.asked_raw(plan), rf'\b{named}\b')

    def test_what_git_knows(self):
        self.tree('now', {'.gitignore': 'i.py\n', 'i.py': 'import app.pay\n', 'app/__init__.py': '', 'app/pay.py': '', 'gone.py': 'import app.pay\n'})
        self.git('init', '-qb', 'main')
        self.git('add', '-A')
        self.git('commit', '-qm', 'x')
        self.git('tag', 'v1')
        for branch in ('feat/one', 'far'):
            self.git('checkout', '-qb', branch, 'main')
            (self.root / 'now/app/pay.py').write_text(branch)
            self.git('commit', '-qam', 'x')
            self.git('checkout', '-q', 'main')
        self.git('update-ref', 'refs/remotes/origin/far', 'far')
        self.git('branch', '-qD', 'far')
        (self.root / 'now/gone.py').unlink()
        said = self.asked(PAY, target='main')
        self.assertEqual((self.lines(said, 'to_change'), said['files_not_read'], 'not_compared' in said['branches']), ([], 0, False))
        self.assertEqual([one['branch'] for one in said['branches']['unmerged']], ['feat/one'])
        self.assertIn('gone.py', self.asked({'gone.py': 'x.py'}, wrong=True)['error'])
        for target, why in (('main:app', 'no revision'), ('--branches', 'no revision'), ('^main', 'Git did not list')):
            with self.subTest(target=target):
                said = self.asked(PAY, target=target)['branches']
                self.assertEqual((said['status'], why in said['why']), ('not_checked', True), said)
        self.git('update-index', '--skip-worktree', 'app/__init__.py')
        (self.root / 'now/app/__init__.py').unlink()
        self.assertEqual(self.asked(PAY)['files_not_read'], 1)


if __name__ == '__main__':
    unittest.main()
