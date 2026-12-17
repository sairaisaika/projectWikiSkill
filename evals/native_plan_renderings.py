"""Record what GitHub shows for generated stage-plan pages, to compare the whole-page plan reader against.

Each page is built from fragments that a plan kept in a project's own wiki may hold: task headings written with # or
underlined, labels such as **First check:**, steps to check off, quotes, list items, fences, HTML, comments, indented
code, tables with and without outer pipes, code spans and inline HTML across lines, link reference definitions, task
headings and IDs written with formatting or character references, headings and rows written in HTML, and fences
inside quotes and list items, nested ones included. Every fragment carries a token of its own, so
what GitHub shows can be matched to the line that wrote it. The pages are rendered once by GitHub's Markdown API (mode
markdown, as for a file in a repository) and the result is written to tests/data/native_plan_github_renderings.json:

- events: the headings and labels GitHub shows at the top level of the page, in order, as
  ["h", level, title] and ["l", label, value];
- tasks: every heading GitHub shows whose title starts with Task N, at any depth;
- rows: the first cell of every table row GitHub shows that holds a task ID, at any depth.

Each page's HTML is kept too, so the three lists can be derived again without the network:
python evals/native_plan_renderings.py --reparse.

With --guide it records instead the page in ordinary forms that references/page-status.md shows, the same way, in
tests/data/native_plan_guide_rendering.json, and under texts a page for each entry of ORDINARY_TEXT, which holds that
text in each place an ordinary form may hold it.

Run: python evals/native_plan_renderings.py [--pages N] [--seed S]. It needs the GitHub CLI, signed in.
"""
from __future__ import annotations

import argparse
import html.parser
import json
import random
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'tests/data/native_plan_github_renderings.json'
GUIDE = ROOT / 'project-wiki/references/page-status.md'
GUIDE_OUT = ROOT / 'tests/data/native_plan_guide_rendering.json'
ORDINARY_TEXT = [  # plain text, code, links and emphasis as the guide allows them; the six before the last
    # five hold each ASCII character that may stand in a link's target, plain text, a link's text, code and emphasis,
    # and the last five hold in code what is HTML, emphasis, an image or a label outside it
    'the rows, 50% of it: done (see stage 2)', 'R&D, a -> b, x = y; the "quoted" name\'s end!', '行数：导出 2 行',
    'S-1, S-2 and T-9 | R-3', '`code`', 'ends in `code`', '`**State:** x`, `<div>` and `[x`', '`https://example.org/[a]`',
    '[the file](src/a_b-c.md#part-2)', '[`code` and text](https://example.org/a_b?c=d&e=f)', '[a](b.md) [c](d.md)`e`',
    '*one* and **two**', '***both***', '**a `b` [c](d.md)**', '[a](b.md)**c**', '1 + 1 = 2. 3) is # not - a list',
    '[it](it\'s.md) [b](a"b.md)', '[a](!"#$%&\'*+,-./:;=?@^_{|}~b.md) c', 'a !"#%&\'()+,-./:;=?@^{|}> b',
    '[a !"#%&\'()+,-./:;=?@^{|}> b](c.md)', '`a !"#$%&\'()*+,-./:;<=>?@[\\]^_{|}~ b`',
    '**a !"#%&\'()+,-./:;=?@^{|}> b**', '[`<h3>Task 9</h3>` and](a.md) b', '`<br>`', '`*`', '`![x](y.png)`',
    '[`**State**: x`](a.md)']


def fragments(k):
    """The fragments for token k: each is (kind, text)."""
    return [
        ('atx-task', f'### Task {k}: t{k}'), ('atx-task', f'## Task {k}: t{k}'), ('atx-task', f'#### Task {k}: t{k}'),
        ('atx-other', f'### Notes h{k}'), ('atx-other', f'## Review h{k}'),
        ('setext-task', f'Task {k}: t{k}\n========'), ('setext-task', f'Task {k}: t{k}\n--------'),
        ('label', f'**First check:** `v{k}`'), ('label', f'**Scenarios:** S-{k}'), ('label', f'**State:** proposed v{k}'),
        ('labels', f'**Scenarios:** S-{k}\n**First check:** `v{k}`\n**Stage and gate:** next stage v{k}'),
        ('odd-label', f'** First check:** `v{k}`'), ('odd-label', f'**First check: ** `v{k}`'),
        ('odd-label', f'**First check:**`v{k}`'), ('odd-label', f'**First check**: `v{k}`'),
        ('odd-label', f'**First check:**v{k}'), ('odd-label', f'__First check:__ `v{k}`'),
        ('step', f'- [ ] Step s{k}'), ('step', f'- [x] **Step {k}: write the test**'), ('step', f'* [ ] Step s{k}'),
        ('quote', f'> Note q{k}'), ('quote', f'> - Note q{k}'), ('quote', f'> # Q{k}'), ('quote', f'> Note q{k}\n> ====='),
        ('quote', f'> ### Task {k}: t{k}'), ('quote', f'> **First check:** `v{k}`'), ('quote', f'>\n> > Deep q{k}'),
        ('list', f'- item i{k}'), ('list', f'- ### Task {k}: t{k}'), ('list', f'1. item i{k}'), ('list', f'2. item i{k}'),
        ('list', f'- item i{k}\n\n    ### Task {k}: t{k}'), ('list', f'- item i{k}\n  **First check:** `v{k}`'),
        ('list', f'- item i{k}\n\n  Task {k}: t{k}\n  ---'), ('list', f'- item i{k}\n\n      code c{k}'),
        ('list', f'-\titem i{k}'), ('list', f'- - ### Task {k}: t{k}'),
        ('fence', f'```\n### Task {k}: t{k}\n```'), ('fence', f'~~~\n**First check:** `v{k}`\n~~~'),
        ('fence', f'````md\n```\n### Task {k}: t{k}\n````'),
        ('html', f'<div>\n**First check:** `v{k}`\n</div>'), ('html', f'<details>\n\n### Task {k}: t{k}\n\n</details>'),
        ('comment', f'<!--\n### Task {k}: t{k}\n-->'), ('comment', f'<!-- **First check:** `v{k}` -->'),
        ('indented', f'    ### Task {k}: t{k}'), ('indented', f'\t**First check:** `v{k}`'),
        ('table', f'| ID | Outcome | State |\n|---|---|---|\n| T-{k} | r{k} | proposed |'),
        ('table', f'| ID | First check |\n|---|---|\n| T-{k} | `v{k}` |'),
        ('bare-table', f'ID | Outcome\n---|---\nT-{k} | r{k}'), ('bare-table', f'| ID | Outcome\n|---|---\n| T-{k} | r{k}'),
        ('bare-table', f'ID | Outcome |\n|---|---|\n| T-{k} | r{k} |'),
        ('paragraph', f'Plain text p{k}'), ('paragraph', f'See `example\n**First check:** `v{k}`\nend` p{k}'),
        ('paragraph', f'Paragraph p{k}\n2. ### Review h{k}'), ('paragraph', f'Paragraph p{k}\n- ### Review h{k}'),
        ('paragraph', f'**First check:** `v{k}` | note\n---|---'),
        ('break', '---'), ('break', '***'), ('break', '* * *'),
        ('inline-html', f'Text p{k} <!--\n**First check:** `v{k}`\n-->'),
        ('inline-html', f'Text p{k} <span title="a\n**First check:** `v{k}`\n">x</span>'),
        ('reference', f'[r{k}]: /url\nTask {k}: t{k}\n====='),
        ('formatted', f'### `Task {k}`: t{k}'), ('formatted', f'### **Task {k}**: t{k}'),
        ('formatted', f'### [Task {k}](#t{k}): t{k}'), ('formatted', f'**Task {k}**: t{k}\n-----'),
        ('formatted-id', f'| ID | Outcome |\n|---|---|\n| **T-{k}** | r{k} |'),
        ('formatted-id', f'ID | Outcome\n---|---\n**T-{k}** | r{k}'),
        ('fence-in-block', f'- ```\n  - [ ] Step s{k}\n  ```'), ('fence-in-block', f'- ~~~\n  ### Task {k}: t{k}\n  ~~~'),
        ('fence-in-block', f'> ```\n> ### Task {k}: t{k}\n> ```'),
        ('reference', f'[r{k}]: /url\n  "title"\nTask {k}: t{k}\n====='), ('reference', f'[r{k}]:\n/url\nTask {k}: t{k}\n====='),
        ('reference', f'[r{k}]: /a(b\nTask {k}: t{k}\n====='),
        ('entity', f'### Task {k}&#58; t{k}'), ('entity', f'| ID | Outcome |\n|---|---|\n| T-{k}&#32; | r{k} |'),
        ('html-heading', f'<h3>Task {k}: t{k}</h3>'),
        ('html-heading', f'<table>\n<tr><td>T-{k}</td><td>r{k}</td></tr>\n</table>'),
        ('fence-in-block', f'> > ```\n> > ### Task {k}: t{k}\n> > ```'),
        ('fence-in-block', f'- a{k}\n  - ```\n    ### Task {k}: t{k}\n    ```'),
        ('html-heading', f'<h3\n>Task {k}: t{k}</h3>'),
        ('html-heading', f'<table>\n<tr><td>\nT-{k}\n</td><td>r{k}</td></tr>\n</table>'),
        ('formatted', f'### <!-- a > b -->Task {k}: t{k}'), ('formatted-id', f'| ID | Outcome |\n|---|---|\n| <!-- a > b -->T-{k} | r{k} |'),
        ('not-a-fence', f'Task {k}: t{k}\n``` a`b`\n====='),
        ('fence-in-block', f'> - > ```\n>   > ### Task {k}: t{k}\n>   > ```'),
        ('not-a-fence', f'> note n{k}\n> 2. ```\n>    ### Task {k}: t{k}'),
        ('html-in-block', f'> <table><tr><td>\n> T-{k}\n> </td></tr></table>'), ('html-in-block', f'- <h3\n  >Task {k}: t{k}</h3>'),
        ('html-heading', f'<h3\n>Task {k}: t{k}'),
        ('long-fence', '`' * 256 + f'\nx{k}\n' + '`' * 255),
        ('not-a-fence', f'> > note n{k}\n> > 2. ```\n> >    ### Task {k}: t{k}'),
        ('html-in-block', f'> <!--\n>\n> ```\n> -->\n> ### Task {k}: t{k}'), ('html-in-block', f'- <!--\n\n  ```\n  -->\n  ### Task {k}: t{k}'),
        ('html-heading', f'<table>\n<tr><!-- note --><td>\nT-{k}\n</td><td>r{k}</td></tr>\n</table>'),
        ('html-heading', f'<div>\n\u00a0\n### Task {k}: t{k}\n</div>'), ('html-heading', f'Text p{k} <h3>Task {k}: t{k}</h3>'),
        ('html-heading', f'<table>\n<tr><td>\nT-{k}\n</table>'), ('html-heading', f'<div title="<h3>Task {k}</h3>">\n</div>'),
        ('html-in-block', f'- <!--\n  - [ ] Step s{k}\n  -->'),
        ('html-heading', f'<table>\n<tr><td>T&#45;{k}</td><td>r{k}</td></tr>\n</table>'),
        ('html-heading', f'<table>\n<tr><td>T-<em>{k}</em></td><td>r{k}</td></tr>\n</table>'),
        ('html-heading', f'Task {k} <span title="<h3>Task {k}</h3>">x</span>\n======'),
        ('html-heading', f'### Task {k} <span title="<h3>x</h3>">t{k}</span>'), ('html-in-block', f'- item i{k}\n\n      - [ ] Step s{k}'),
        ('raw', f'<pre\f>\n\n### Task {k}: t{k}\n</pre>'), ('raw', f'<pre\v>\n\n### Task {k}: t{k}\n</pre>'),
        ('html-heading', f'<table>\n<tr><td>T-<em\n>{k}</em></td><td>r{k}</td></tr>\n</table>'),
        ('html-in-block', f'- item i{k}\n  - sub\n    - sub\n      - [ ] Step s{k}'),
        ('atx-task', f'### <span title=">">Task {k}</span>: t{k}'), ('html-heading', f'<table>\n<tr><td>T-<!-- a > b -->{k}</td></tr>\n</table>'),
        ('odd-label', f'[x{k}](https://example.com "a\n**First check:** `v{k}`\nb")'), ('html-in-block', f'- - [ ] Step s{k}'),
        ('odd-label', f'[x{k}](/a(b) "a\n**First check:** `v{k}`\nb")'), ('odd-label', f'![e{k}\n**First check:** `v{k}`\nend](p.png)'),
        ('odd-label', f'[x{k}](/a "a \\" q\n**First check:** `v{k}`\nb")'), ('quote', f'> | ID | Outcome |\n> |---|---|\n> T-{k}'),
        ('list', f'- | ID | Outcome |\n  |---|---|\n  T-{k}'),
        ('odd-label', f'![a{k} `]`\n**First check:** `v{k}`\nend](p.png)'),
        ('quote', f'> | ID | Outcome |\n> |---|---|\n> - child c{k}\n**First check:** `v{k}`'),
        ('atx-task', f'#### [Task {k}](/a "a(b)"): t{k}'), ('row', f'| ID | Outcome |\n|---|---|\n| [T-{k}](/a(b)) | r{k} |'),
    ]


def page(rng, index):
    parts = []
    for n in range(rng.randint(3, 9)):
        kind, text = rng.choice(fragments(index * 20 + n + 1))
        parts.append(text)
        parts.append(rng.choice(['\n', '\n\n', '\n\n']))
    return ''.join(parts).rstrip('\n') + '\n'


class Shown(html.parser.HTMLParser):
    """What GitHub's HTML shows: top-level headings and labels in order, task headings at any depth, ID rows."""

    CONTAINERS = {'blockquote', 'li', 'table', 'pre', 'ul', 'ol'}  # Markdown after raw HTML such as <details> is
    # still at the top level of the page

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.events, self.tasks, self.rows = [], [], [], []
        self.heading = None  # [level, text, top]
        self.paragraph = None  # pieces of a top-level paragraph: ('t', text) or ('b', bold text)
        self.bold = None
        self.cell = None
        self.first_cell = False

    def top(self):
        return not any(tag in self.CONTAINERS for tag in self.stack)

    def markdown_top(self):
        """A heading Markdown wrote (GitHub wraps it in div.markdown-heading) outside a quote or list is at the top
        level, also where raw HTML left open, such as <pre> or <table>, holds it: Markdown writes no heading inside
        its own code blocks or tables, and the page shows it as a heading."""
        return 'markdown-heading' in self.stack and not any(tag in ('blockquote', 'li', 'ul', 'ol') for tag in self.stack)

    def handle_starttag(self, tag, attrs):
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            self.heading = [int(tag[1]), '', self.top() or self.markdown_top()]
        elif tag == 'p' and self.top():
            self.paragraph = []
        elif tag == 'strong' and self.paragraph is not None:
            self.bold = ''
        elif tag == 'tr':
            self.first_cell = True
        elif tag in ('td', 'th') and self.first_cell:
            self.cell, self.first_cell = '', False
        elif tag == 'br' and self.paragraph is not None:
            self.paragraph.append(('t', '\n'))
        if tag not in ('br', 'img', 'input', 'hr'):
            self.stack.append('markdown-heading' if tag == 'div' and ('class', 'markdown-heading') in attrs else tag)

    def handle_endtag(self, tag):
        if tag == 'div' and self.stack and self.stack[-1] == 'markdown-heading':
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6') and self.heading:
            level, title, top = self.heading
            title = title.strip()
            if top:
                self.events.append(['h', level, title])
            if re.match(r'(?i)task\s*[0-9]+', title):
                self.tasks.append(title)
            self.heading = None
        elif tag == 'strong' and self.bold is not None and self.paragraph is not None:
            self.paragraph.append(('b', self.bold))
            self.bold = None
        elif tag == 'p' and self.paragraph is not None:
            self.labels(self.paragraph)
            self.paragraph = None
        elif tag in ('td', 'th') and self.cell is not None:
            if re.fullmatch(r'\s*T-[0-9]+\s*', self.cell):
                self.rows.append(self.cell.strip())
            self.cell = None

    def handle_data(self, data):
        if self.heading is not None:
            self.heading[1] += data
        if self.bold is not None:
            self.bold += data
        elif self.paragraph is not None and self.heading is None:
            self.paragraph.append(('t', data))
        if self.cell is not None:
            self.cell += data

    def labels(self, pieces):
        """A label is bold text at the start of a line of a top-level paragraph, ending with a colon or followed by
        one; its value is the rest of that line."""
        line_start = True
        for index, (kind, text) in enumerate(pieces):
            if kind == 'b' and line_start:
                rest, value = '', ''
                for _, more in pieces[index + 1:]:
                    if '\n' in more:
                        rest += more.split('\n', 1)[0]
                        break
                    rest += more
                name = text.strip()
                if name.endswith((':', '：')):
                    self.events.append(['l', name[:-1].strip(), rest.strip()])
                elif rest.lstrip().startswith((':', '：')):
                    self.events.append(['l', name, rest.lstrip()[1:].strip()])
            line_start = kind == 't' and text.endswith('\n') or (kind == 't' and not text.strip() and line_start)


def render(text):
    done = subprocess.run(['gh', 'api', 'markdown', '-f', f'text={text}', '-f', 'mode=markdown'],
                          capture_output=True, text=True, encoding='utf-8', check=True)
    return done.stdout


def recorded(text, rendered):
    """One page as the data files keep it: its text, what GitHub shows, and GitHub's HTML."""
    shown = Shown()
    shown.feed(rendered)
    return {'text': text, 'events': shown.events, 'tasks': shown.tasks, 'rows': shown.rows, 'html': rendered}


def ordinary_page(text):
    """A page in ordinary forms with the text after task numbers, around and in labels, in a heading that is no task,
    in a quote and items, and in a heading inside each, which stops labels being read up to the next heading."""
    value = 'S-2' if '*' in re.sub(r'`[^`]*`|\]\([^)]*\)', '', text) else text  # a label's value holds no emphasis
    return (f'### Task 1 {text}\n\nSee {text}\n{text}\n**First check:** `v1`\nAnd {text}\n**State:** {value}\n\n- {text}\n'
            f'- [ ] {text}\n\n### Task 2: {text}\n\n**Scenarios**: {value}\n\nTask 3\n------\n\n> {text}\n\n> #### {text}\n\n- #### {text}\n\n#### {text} Task 8\n\n{text}\n'
            '**Stage and gate:** next stage\n')


def record_guide():
    after = GUIDE.read_text(encoding='utf-8').split('**Ordinary forms.**', 1)[1]
    text = re.search(r'\n(`{3,})markdown\n([\s\S]*?)\n\1\n', after).group(2) + '\n'
    pages = [ordinary_page(text) for text in ORDINARY_TEXT]
    GUIDE_OUT.write_text(json.dumps({'renderer': 'GitHub Markdown API, mode markdown', **recorded(text, render(text)),
                                     'texts': [recorded(page, render(page)) for page in pages]},
                                    ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'the guide\'s page and {len(pages)} more written to {GUIDE_OUT.relative_to(ROOT)}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pages', type=int, default=1400)
    parser.add_argument('--seed', type=int, default=70)
    parser.add_argument('--reparse', action='store_true', help='derive the lists again from the HTML kept')
    parser.add_argument('--guide', action='store_true', help="record the guide's page in ordinary forms instead")
    args = parser.parse_args()
    if args.guide:
        return record_guide()
    rng = random.Random(args.seed)
    kept = json.loads(OUT.read_text(encoding='utf-8'))['pages'] if args.reparse else None
    cases = []
    for index in range(len(kept) if kept else args.pages):
        text = kept[index]['text'] if kept else page(rng, index)
        rendered = kept[index]['html'] if kept else render(text)
        cases.append(recorded(text, rendered))
    OUT.write_text(json.dumps({'renderer': 'GitHub Markdown API, mode markdown', 'seed': args.seed,
                               'pages': cases}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(cases)} pages written to {OUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
