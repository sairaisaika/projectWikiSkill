"""Record what GitHub shows of a task label, task heading or task ID written among random inline marks.

The fragments of native_plan_renderings.py are forms someone thought of. Here backticks, brackets, quotes, tags,
comments, escapes and bare addresses are strung together at random: on the line above a **First check:** label and on
the line after it, around Task N in a heading, and around T-N in a table row's first cell. Text that may be a link
reference definition is strung together the same way above a label and above an underlined Task N. GitHub's Markdown API (mode
markdown) renders 120 cases at a time, each under a heading of its own. The result is written to
tests/data/native_plan_inline_renderings.json as [kind, text, whether GitHub shows the label, heading or ID].

Run: python evals/native_plan_inline.py [--calls N] [--seed S] [--check]. With --check nothing is written: the plan
reader is compared with the fresh renderings, so that other seeds can be tried. It needs the GitHub CLI, signed in, and
waits between calls.
"""
from __future__ import annotations

import argparse
import html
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
DEFINED = ['/u', '/u', '<a>', '<a b>', '<', '>', ' "t"', " 't'", ' (t)', '"', '"', "'", '(', ')', '\\', '\\', '\n', '\n', ' ',
           '\u00a0', '\u2003', '\x7f', '\t', 'x', '`', '[b]: ', ']', '[', '\\"', ':', '*']
TOKEN = 7  # every case is about Task 7, T-7 or `v7`


def cases(rng, count):
    """count random cases as (kind, text), kind 'label', 'task' or 'row', or 'defined label' or 'defined task'."""
    def marks(low, high, among=MARKS):
        return ''.join(rng.choice(among) for _ in range(rng.randint(low, high)))

    for _ in range(count):
        kind = rng.choice(('label', 'label', 'label', 'task', 'row', 'defined label', 'defined task'))
        if kind.startswith('defined'):
            above = rng.choice(('[a]: ', '[a]: /u', '[a]: /u "', '[a]:', '[a')) + marks(1, 6, DEFINED)
            below = marks(0, 4, DEFINED)
            text = f'{above}\n**First check:** `v{TOKEN}`\n{below}' if kind == 'defined label' else \
                f'{above}\nTask {TOKEN}: t\n====='
            yield kind, re.sub(r'\n[ \t]*(?=\n)', '', text).rstrip('\n')  # no blank line, which ends the paragraph
        elif kind == 'label':
            yield kind, f'w {marks(1, 6)}\n**First check:** `v{TOKEN}`\nw{marks(0, 5)}'
        elif kind == 'task':
            yield kind, rng.choice((f'#### {marks(0, 3)}Task {TOKEN}{marks(0, 4)}', f'#### [Task {TOKEN}{marks(1, 5)}'))
        else:
            cell = rng.choice((f'{marks(0, 3)}T-{TOKEN}{marks(0, 4)}', f'[T{marks(1, 3)}-{TOKEN}{marks(0, 3)}',
                               f'[T-{TOKEN}{marks(1, 5)}'))
            yield kind, f'| ID | Outcome |\n|---|---|\n| {cell} | r |'


def render(texts, wait=3):
    """The HTML GitHub gives each text. Where one takes in the texts after it, they are rendered again in halves."""
    page = '\n\n'.join(f'### Case {at}\n\n{text}' for at, text in enumerate(texts)) + '\n\n### Case end\n\n[r]: /u\n'
    time.sleep(wait)
    done = subprocess.run(['gh', 'api', 'markdown', '--input', '-'], capture_output=True, check=True,
                          input=json.dumps({'text': page, 'mode': 'markdown'}).encode('utf-8'))
    parts = re.split(r'<h3 class="heading-element">Case (?:\d+|end)</h3>', done.stdout.decode('utf-8'))[1:-1]
    if len(parts) == len(texts):
        return parts
    if len(texts) == 1:
        return [done.stdout.decode('utf-8')]
    return render(texts[:len(texts) // 2], wait) + render(texts[len(texts) // 2:], wait)


def shows(kind, part):
    """Whether the HTML of one case shows its label as a label, its heading as Task N or its first cell as the ID."""
    def text(found):
        return ' '.join(html.unescape(re.sub(r'<[^>]*>', '', found.group(1))).split()) if found else ''
    if kind.endswith('label'):
        return re.search(rf'<strong>First check:</strong> <code[^>]*>v{TOKEN}</code>', part) is not None
    if kind.endswith('task'):
        title = text(re.search(r'<h[14] class="heading-element">(.*?)</h[14]>', part, re.S))
        return re.match(rf'(?i)task[ \t]*{TOKEN}(?=$|[\s:：.。,，)）(（-])', title) is not None
    return text(re.search(r'<tbody>\s*<tr>\s*<td>(.*?)</td>', part, re.S)) == f'T-{TOKEN}'


def compare(wiki, kind, text, shown):
    """(how the reader takes the case: 'read', 'named' or 'left out'; what is wrong with that, or None)."""
    page = f'### Task 1\n\n{text}\n\n[r]: /u\n'
    with tempfile.TemporaryDirectory() as temp:
        (Path(temp) / 'p.md').write_text(page, encoding='utf-8', newline='\n')
        plan = wiki.declared_plan(Path(temp).resolve(), 'p.md')
    headed = wiki.plan_task_sections(page)[0]
    what = kind.split()[-1]
    if what == 'task':  # an underlined one may end Task 1, as it is of a higher level
        read = any(name == f'Task {TOKEN}' for name, _, _ in headed)
    else:
        read = bool(headed[0][1]) if what == 'label' else f'T-{TOKEN}' in plan['trace']['untraced']
    mark = {'label': '**First check:**', 'task': f'Task {TOKEN}', 'row': '|'}[what]
    at = max(number for number, line in enumerate(page.split('\n'), 1) if mark in line)
    lines = range(3, at + 1) if kind == 'defined task' else [at]  # a heading over lines is named on its first
    named = any(note.startswith(f'line {line}: ') for note in plan['notes'] for line in lines)
    wrong = 'reads what GitHub does not show' if read and not shown else \
        'leaves out what GitHub shows and does not name it' if shown and not read and not named else None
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
