"""Record what GitHub shows of a task label, task heading or task ID written among random inline marks.

The fragments of native_plan_renderings.py are forms someone thought of. Here backticks, brackets, quotes, tags,
comments, escapes and bare addresses are strung together at random: on the line above a **First check:** label and on
the line after it, around Task N in a heading, and around T-N in a table row's first cell. Text that may be a link
reference definition, or a footnote, is strung together the same way above a label and above an underlined Task N, and T-N is
written in the first cell of an HTML table with tags, comments and character references in it, as a block and after
text in a paragraph, heading or table row; so is Task N in an HTML heading. The label itself is written with marks
between its words. Steps to check off, code and HTML that show none, quotes, list items and footnotes are nested at random. GitHub's Markdown API (mode markdown) renders 120 cases at a time, each under a heading of its own. The result is written to
tests/data/native_plan_inline_renderings.json as [kind, text, whether GitHub shows the label, heading, ID or a step].

Run: python evals/native_plan_inline.py [--calls N] [--seed S] [--check]. With --check nothing is written: the plan
reader is compared with the fresh renderings, so that other seeds can be tried. It needs the GitHub CLI, signed in, and
waits between calls.
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'tests/data/native_plan_inline_renderings.json'
MARKS = ['`', '`', '``', '[', '[', ']', ']', '](', '](/a', ')', '(', '<a)b>', '<', '>', '"', "'", ' "t', '<b', '<b>',
         '</b>', '<!--', '-->', '\\', '!', '![', 'x', ' ', ' ', '][r]', '[r]', '<https://a.b', 'https://a.b', 'www.a.b',
         'https://a.b/_(c', '&#91;', '&#45;', '<?', '?>', '<!A', '=', ':']
NOTE = '[^n]:'  # starts a footnote, which GitHub shows at the page's end; render gives each a name of its own
DEFINED = ['/u', '/u', '<a>', '<a b>', '<', '>', ' "t"', " 't'", ' (t)', '"', '"', "'", '(', ')', '\\', '\\', '\n', '\n', ' ',
           '\u00a0', '\u2003', '\x7f', '\t', 'x', '`', '[b]: ', ']', '[', '\\"', ':', '*', f'{NOTE} ', '[^a b]: ']
CELL = ['<em>', '</em>', '<em\n>', '<b title=">">', '</b>', '<!-- x -->', '<!-- > -->', '<br>', '&nbsp;', '&#8203;', ' ', '\n', 'x', '.',
        '&amp;', '<a href="#T-1">', '</a>', '<!---->', '<!-- <h4> -->', '<b title="<h4>">', "<b title='</h4>'>"]
LABEL = ['**', '**', '**', '*', '__', '_', '~~', '[', '](/u)', '](#c)', '][r]', '`', '<b>', '</b>', '<em>', '</em>', '<!-- x -->',
         '&nbsp;', ' ', '\n', '\\', '![', '<br>', '[a [b]', '<b\n>']
WRAPS = [('**', '**'), ('**', '**'), ('*', '*'), ('__', '__'), ('_', '_'), ('~~', '~~'), ('`', '`'), ('[', '](/u)'), ('[', '][r]'),
         ('[', '](<a b> "t")'), ('<b>', '</b>'), ('<a href="#x">', '</a>'), ('<!-- x -->', ''), ('', '<!-- > -->'), ('<br>', '')]
NEST = ['', '', '', '- ', '- ', '1. ', '  ', '  ', '   ', '    ', '    ', '     ', '      ', '> ', '> ', '- > ', '> - ', '- - ', '2. ',
        '\t', '-\t', '        ', f'{NOTE} ', f'{NOTE} ']
BLOCKS = ['- [ ] s', '- [ ] s', '- [x] s', '* [ ] s', 'text', '', '', '- a', '#### h', '-     - [ ] s', '***', '<!--\n- [ ] s\n-->\n',
          '<!--\n\n- [ ] s\n-->\n', '<pre>\n- [ ] s\n</pre>\n', '<div>\n- [ ] s\n</div>\n', '```\n- [ ] s\n```',
          '~~~\n\n- [ ] s\n~~~', '<pre>\n</\u017ftyle>\n\n- [ ] s\n</pre>\n', '<\u017ftyle>\n\n- [ ] s\n', '<lin\u212a>\n- [ ] s\n',
          '```\n- [ ] s\n```\f\n- [ ] s\n```', '~~~\n~~~\u00a0\n- [ ] s\n~~~', '- [ ]', '- [x] ', '- [x]\ts', '- [ ]\u00a0s',
          '- \u00a0[ ] s', '- [ ]&nbsp;s', '- [\u00a0] s', '- [ ]**s**', '- **[ ] s**', '- \\[ ] s', '- [ ](/u) s', '- [ ]\n  s']
DELIMITERS = ['|---|---|'] * 8 + ['|\f---|---|', '|---\v|---|', '| --- | --- |\f', '\t|:-:|---']
SPACES = [' '] * 12 + ['&nbsp;', '\u00a0', '\u3000', '&#8195;', '', '&#8203; ', '\u200b', '&shy;']  # between Task and N
ENDS = ['', '', '', ': t', ';t', '!', '/2', '?', '\u3001t', '\u5b9e\u73b0', '\u2014t', 'a', '_t', '**2**', '&#50;', '\u200b2', '"t',
        '\u1ea1', '\uff41', '\xb2', '\u0301', '\u0431']  # what follows N
TOKEN = 7  # every case is about Task 7, T-7 or `v7`


LOADED = {}
WORDS = {'nested task': 'a task heading', 'html task': 'a task heading', 'inline task': 'a task heading', 'html row': f'T-{TOKEN} row',
         'inline row': f'T-{TOKEN} row', 'marked label': 'label'}  # what the note says, since adopt goes by it


def cases(rng, count):
    """count random cases as (kind, text), kind 'label', 'task', 'row', 'defined label', 'defined task', 'html row', 'inline row',
    'html task', 'inline task', 'marked label', 'nested task' or 'step'."""
    def marks(low, high, among=MARKS):
        return ''.join(rng.choice(among) for _ in range(rng.randint(low, high)))

    for _ in range(count):
        kind = rng.choice(('label', 'label', 'label', 'task', 'row', 'defined label', 'defined task', 'html row',
                           'inline row', 'html task', 'inline task', 'marked label', 'marked label', 'step', 'step', 'nested task'))
        if kind.startswith('defined'):
            above = rng.choice(('[a]: ', '[a]: /u', '[a]: /u "', '[a]:', '[a', f'{NOTE} ', '[^a b]: /u "')) + marks(1, 6, DEFINED)
            below = marks(0, 4, DEFINED)
            text = f'{above}\n**First check:** `v{TOKEN}`\n{below}' if kind == 'defined label' else \
                f'{above}\nTask{rng.choice(SPACES)}{TOKEN}{rng.choice(ENDS)}\n====='
            yield kind, re.sub(r'\n[ \t]*(?=\n)', '', text).rstrip('\n')  # no blank line, which ends the paragraph
        elif kind == 'step':
            first, rest = rng.choice((('> ', '> '), ('> ', '> '), ('- ', '  '), ('- > ', '  > '), ('> > ', '> > '), ('> - ', '>   '), ('', ''),
                                      (f'{NOTE} ', '    '), (f'> {NOTE} ', '>     '), (f'- {NOTE} ', '      ')))
            lines = []
            for _ in range(rng.randint(1, 5)):
                nest, block = rng.choice(NEST), rng.choice(BLOCKS).split('\n')
                under = '    ' if nest.startswith(NOTE) else ''.join(mark if mark in '>\t' else ' ' for mark in nest)
                lines += [(nest if at == 0 else under) + line for at, line in enumerate(block)]
            lines = [(first if at == 0 else rest) + line for at, line in enumerate(lines)]
            yield kind, '\n'.join(line if line.strip() else rng.choice((line, '', '  ')) for line in lines)
        elif kind == 'marked label':
            colon = rng.choice((':', ':', ':', '&#58;', '\\:', '：'))
            if rng.random() < .3:
                first, between, after, last = (marks(low, 2, LABEL) for low in (1, 0, 0, 0))
                text = f'{first}First{between or " "}check{after}{colon}{last} v{TOKEN}'
            else:  # each part, and what is made of parts, between marks that close
                def wrapped(piece, chance):
                    while rng.random() < chance:
                        opening, closing = rng.choice(WRAPS)
                        piece = opening + piece + closing
                    return piece
                words = wrapped('First', .15) + rng.choice((' ', ' ', ' ', '\n', '&nbsp;', '  ')) + wrapped('check', .15)
                text = wrapped(wrapped(words, .5) + colon, .5) + rng.choice((' ', ' ', '')) + f'v{TOKEN}'
            yield kind, rng.choice(('w\n', 'w\n', 'w\n', f'{NOTE} ', f'{NOTE} w\n')) + re.sub(r'\n[ \t]*(?=\n)', '', text).strip('\n ')
        elif kind == 'nested task':  # an underlined heading over lines in a quote or list item
            first, rest = rng.choice((('> ', '> '), ('> ', '> '), ('- ', '  '), ('- > ', '  > '), ('> > ', '> > '), ('> - ', '>   '),
                                      (f'{NOTE} ', '    '), (f'{NOTE} ', ''), (f'> {NOTE} ', '>     ')))
            title = rng.choice(('', '', '', 'w\n', '# h\n', '\n')) + rng.choice((f'Task {TOKEN}', f'Task\n{TOKEN}', f'`Task` {TOKEN}', f'**Task\n{TOKEN}**', f'[Task {TOKEN}](/u)'))
            title = title.replace('Task 7', f'Task{rng.choice(SPACES)}7')
            lines = (title + rng.choice((rng.choice(ENDS), ': t', ' t\nmore', ': t\nmore\n*text*', '\n\nw')) + '\n' + rng.choice(('===', '---', '  ===', '***'))).split('\n')
            yield kind, '\n'.join((first if at == 0 else rest) + line for at, line in enumerate(lines))
        elif kind.endswith(' task'):
            number = rng.choice((f'{TOKEN}', f'&#{48 + TOKEN};', f'&#{48 + TOKEN}'))
            title = f'{marks(0, 2, CELL)}Task{rng.choice((" ", " ", "&nbsp;", "&#32", ""))}{marks(0, 1, CELL)}' \
                    f'{number}{rng.choice(ENDS)}{marks(0, 2, CELL)}'
            if kind == 'inline task' and rng.random() < .3:
                title = rng.choice((f'`Task {TOKEN}`', f'`Task` {TOKEN}', f'Task `{TOKEN}`: t'))
            # a comment at a line's start would end the paragraph and leave the heading open
            yield kind, 'w <h4>' + title.replace('\n', ' ') + '</h4>' if kind == 'inline task' else f'<h4>{title}</h4>'
        elif kind.endswith(' row'):
            parts = [rng.choice(('T', 'T', '&#84;', '&#x54', '&#84')), rng.choice(('-', '-', '&#45;', '&#45', '&#x2d;')),
                     rng.choice((f'{TOKEN}', f'{TOKEN}', f'&#{48 + TOKEN};', f'&#{48 + TOKEN}'))]
            cell = ''.join((marks(0, 2, CELL) if rng.random() < .4 else '') + piece for piece in parts + [''])
            if kind == 'html row':
                yield kind, f'<table>\n<tr><td>{cell}</td><td>r</td></tr>\n</table>'
                continue
            cell = cell.replace('T', rng.choice(('T', 'T', '**T**', '[T](/u)', '\\T', '`T`')), 1)
            if rng.random() < .3:
                cell = rng.choice((f'`T-{TOKEN}`', f'T-`{TOKEN}`', f'**`T-{TOKEN}`**', f'`` T-{TOKEN} ``'))
            cell, where = f'<table><tr><td>{cell}</td><td>r</td></tr></table>', rng.choice(('text', 'heading', 'row'))
            yield kind, f'w {cell}' if where == 'text' else f'#### w {cell}'.replace('\n', ' ') if where == 'heading' else \
                '| w | v |\n|---|---|\n| ' + cell.replace('\n', ' ') + ' | r |'
        elif kind == 'label':
            yield kind, f'{rng.choice(("w", "w", "w", "w", f"{NOTE} w"))} {marks(1, 6)}\n**First check:** `v{TOKEN}`\nw{marks(0, 5)}'
        elif kind == 'task':
            word = rng.choice(('Task',) * 7 + ('Ta\u017fk',)) + rng.choice(SPACES)
            few = rng.choice((0, 1))  # fewer marks, so that more of the headings show
            yield kind, rng.choice((f'#### {marks(0, 3 * few)}{word}{TOKEN}{rng.choice(ENDS)}{marks(0, 4 * few)}', f'#### [{word}{TOKEN}{marks(1, 5)}'))
        else:
            cell = rng.choice((f'{marks(0, 3)}T-{TOKEN}{marks(0, 4)}', f'T-{TOKEN}', f'**T-{TOKEN}**', f'[T{marks(1, 3)}-{TOKEN}{marks(0, 3)}',
                               f'[T-{TOKEN}{marks(1, 5)}'))
            row, header = f'| {cell} | r |', rng.choice(('| ID | Outcome |',) * 6 + (None,))
            yield kind, f'{header}\n{rng.choice(DELIMITERS)}\n{row}' if header else f'{row}\n{rng.choice(DELIMITERS)}\n| a | b |'


def render(texts, wait=3):
    """The HTML GitHub gives each text. Where one takes in the texts after it, they are rendered again in halves."""
    of, named = [], []  # GitHub moves a footnote to the page's end: each gets a number, the case it is of, and a reference
    for at, text in enumerate(texts):  # four characters longer than [^n], so that tabs after it reach as far
        named.append(re.sub(re.escape(NOTE), lambda _: of.append(at) or f'[^n{len(of) - 1:04}]:', text))
    page = '\n\n'.join(f'### Case {at}\n\n{text}' for at, text in enumerate(named)) + \
        '\n\n### Case end\n\n[r]: /u\n\n' + ' '.join(f'[^n{number:04}]' for number in range(len(of))) + '\n'
    time.sleep(wait)
    done = subprocess.run(['gh', 'api', 'markdown', '--input', '-'], capture_output=True, check=True,
                          input=json.dumps({'text': page, 'mode': 'markdown'}).encode('utf-8'))
    shown, _, notes = done.stdout.decode('utf-8').partition('<section data-footnotes')
    parts = re.split(r'<h3 class="heading-element">Case (?:\d+|end)</h3>', shown)[1:-1]
    notes = re.split(r'<li id="user-content-fn-', notes)[1:]
    held = [note for note in notes if note.count('data-footnote-backref') == 1]  # no HTML left open took in the next
    if len(parts) == len(texts) and len(held) == len(set(re.findall(r'href="#fn-(n[0-9]{4})"', done.stdout.decode('utf-8')))):
        for note in notes:
            parts[of[int(note[1:5])]] += '\n' + note.partition('>')[2]
        return parts
    if len(texts) == 1:
        return [shown + ''.join('\n' + note.partition('>')[2] for note in notes)]
    return render(texts[:len(texts) // 2], wait) + render(texts[len(texts) // 2:], wait)


def shows(kind, part):
    """Whether the HTML of one case shows its label as a label, its heading as Task N or its first cell as the ID."""
    def text(found):
        shown = html.unescape(re.sub(r'<[^>]*>', '', found.group(1).replace('<br>', ' '))) if found else ''
        return ' '.join(re.sub('[\u00ad\u200b]', '', shown).split())  # these two take no room
    if kind == 'step':  # the API leaves the box as text
        # in mode gfm it gives a checkbox, for these and also for a form feed after the box, which this mode drops
        return re.search(r'<li>(?:\n<p>)?[^\S\n]*\[(?:[^\S\n]|[xX])\][^\S\n]+(?:\S|\n(?!<))', part) is not None
    if kind == 'marked label':  # at the start of a line, in any formatting; written plainly it is text
        blank = r'(?:<(?!/?p>)[^>]*>|\s|\u00a0)'
        for found in re.finditer(rf'(?:\n|<br>|<p>)({blank}*First(?=(?:<[^>]*>)*[\s\u00a0]){blank}+check{blank}*[:：])', part):
            coded = found.group(1).count('<code') > found.group(1).count('</code')  # code that goes on is no label
            if re.search(r'<(?!br>|/?(?:li|[uo]l|blockquote)>)', found.group(1)) and not (coded and not re.match(r'\s*</code>', part[found.end():])):
                return True
        return False
    if kind.endswith('label'):
        return re.search(rf'<strong>First check:</strong> <code[^>]*>v{TOKEN}</code>', part) is not None
    if kind.endswith('task'):
        title = text(re.search(r'<h[124] class="heading-element">(.*?)</h[124]>', part, re.S))
        return re.match(rf'[Tt][Aa][Ss][Kk][ \t]*{TOKEN}(?![0-9])', title) is not None
    cells = re.finditer(r'<tr>\s*(?:<td>\s*<table>\s*<tbody>\s*<tr>\s*)?<t[dh]>(.*?)</t[dh]>', part, re.S)
    return any(text(cell) == f'T-{TOKEN}' for cell in cells)


def adoption_of(wiki):
    """The adoption module beside this copy of the helper."""
    path = Path(wiki.__file__).with_name('adoption.py')
    if path not in LOADED:
        spec = importlib.util.spec_from_file_location('adoption_beside', path)
        LOADED[path] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(LOADED[path])
    return LOADED[path]


def compare(wiki, kind, text, shown):
    """(how the reader takes the case: 'read', 'named' or 'left out'; what is wrong with that, or None)."""
    page = f'### Task 1\n\n{text}\n\n[r]: /u\n'
    with tempfile.TemporaryDirectory() as temp:
        (Path(temp) / 'p.md').write_text(page, encoding='utf-8', newline='\n')
        if kind == 'step':  # adopt lists a page with a step under a task heading, and no other here
            read = adoption_of(wiki).unmarked_plan(wiki, Path(temp).resolve(), 'p.md') is not None
            return 'read' if read else 'left out', None if read == shown else \
                'counts a step GitHub does not show' if read else 'misses a step GitHub shows'
        plan = wiki.part('plan').declared_plan(Path(temp).resolve(), 'p.md')
    headed = wiki.part('plan').plan_task_sections(page)[0]
    what = kind.split()[-1]
    if what == 'task':  # an underlined one may end Task 1, as it is of a higher level
        read = any(name == f'Task {TOKEN}' for name, _, _ in headed)
    else:
        read = kind != 'marked label' and bool(headed[0][1]) if what == 'label' else f'T-{TOKEN}' in plan['trace']['untraced']
    last = page.rstrip('\n').count('\n') - 1  # of the case's own lines
    mark = {'label': '**First check:**', 'task': 'Task', 'row': str(TOKEN)}[what]
    at = max((number for number, line in enumerate(page.split('\n'), 1) if mark in line), default=0)
    # a heading over lines is named on its first; an ID in an HTML cell over lines where its first character stands
    lines = range(3, at + 1) if kind == 'defined task' else \
        range(3, last + 1) if kind.startswith(('html', 'inline', 'marked', 'nested')) else [at]
    named = any(note.startswith(f'line {line}: ') and (kind not in WORDS or WORDS[kind] in note)
                for note in plan['notes'] for line in lines)
    wrong = 'reads what GitHub does not show' if read and not shown else \
        'leaves out what GitHub shows and does not name it' if shown and not read and not named else None
    if kind == 'marked label' and read is False and headed[0][1]:
        wrong = None  # the plain form came out, which is read
    return 'read' if read else 'named' if named else 'left out', wrong


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    parser.add_argument('--calls', type=int, default=20)
    parser.add_argument('--seed', type=int, default=70)
    parser.add_argument('--check', action='store_true', help='compare the reader with the renderings, write nothing')
    args = parser.parse_args(argv)
    rng, kept = random.Random(args.seed), []
    for _ in range(args.calls):
        batch = list(cases(rng, 120))
        kept += [[kind, text, shows(kind, part)] for (kind, text), part in zip(batch, render([t for _, t in batch]))]
    if not args.check:
        OUT.write_text('{"seed": %d, "cases": [\n%s\n]}\n' % (args.seed, ',\n'.join(
            json.dumps(case, ensure_ascii=False) for case in kept)), encoding='utf-8', newline='\n')
        print(f'{len(kept)} cases written')
        return 0
    sys.path.insert(0, str(ROOT / 'project-wiki/scripts'))
    import wiki
    wrong = [(case, problem) for case in kept for problem in [compare(wiki, *case)[1]] if problem]
    for (kind, text, _), problem in wrong[:20]:
        print(f'{kind} {text!r}: {problem}')
    print(f'{len(kept)} cases, {len(wrong)} wrong')
    return 1 if wrong else 0


if __name__ == '__main__':
    raise SystemExit(main())
