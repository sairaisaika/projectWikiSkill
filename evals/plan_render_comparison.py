"""Random plan blocks, mostly inside the plan subset, compared with what GitHub's Markdown renderer shows.

usage: python -B evals/plan_render_comparison.py [--root CHECKOUT] [--count N] [--seed S] [--cache FILE] [--add-to FILE]

For each plan the check reads (it reports no 'line N:' form outside the subset), its verdict must equal the verdict
of the plan GitHub shows, judged from the rendered HTML by the same rules. Prints how many plans were read and judged
the same (must be all that were read), read and judged differently (must be 0), and reported as outside the subset,
with how many of those break no rule on GitHub (what the subset costs). Exits 1 on any difference, and when the run
uses the recorded seed and count (evals/plan-render-comparison.json) and its counts differ from the record.

Every plan is one call to GitHub's REST API (`gh api -X POST markdown`), which counts against the hourly limit of
5,000 that every tool of the account shares. The script reads `gh api rate_limit` first and skips, saying why, when
`gh` is missing, cannot reach GitHub, or the plans not in --cache need more calls than remain. An answer that says
"rate limit" is retried up to six times with growing waits; any other failure during the run stops it at once with
"SKIPPED" and how many plans were compared, and a plan read differently among those still makes it exit 1. A run
that stopped is not compared with the record. --cache keeps the
renderings in a JSON file outside the repository so a second run needs no calls. --add-to appends the plans whose
rendering breaks a rule to a verdict fixture such as tests/data/plan_github_verdicts.json.
"""
import argparse
import hashlib
import html
import importlib.util
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import time
import unicodedata

HERE = Path(__file__).resolve().parent
RECORD = HERE / 'plan-render-comparison.json'
CONTEXT = 'sairaisaika/projectWikiSkill'


def load_reader(root):
    """The plan reader of a checkout: its own file, or in a checkout from before the move, wiki.py itself."""
    spec = importlib.util.spec_from_file_location('plan_render_wiki', Path(root) / 'project-wiki/scripts/wiki.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.part('plan') if hasattr(module, 'part') else module


reader = load_reader(HERE.parent)


def shown(fragment):
    return html.unescape(re.sub(r'<[^>]+>', '', fragment))


def has_content(text):
    # the rule's own definition of an empty cell, applied to what GitHub shows
    return any(not (c.isspace() or unicodedata.category(c) in ('Cc', 'Zs', 'Zl', 'Zp') or reader.PLAN_IGNORABLE.match(c)) for c in text)


def columns(header):
    kinds = dict(reader.PLAN_COLUMNS, requirements=reader.PLAN_REQUIREMENTS_NAMES)
    found = {}
    for index, cell in enumerate(header):
        name = re.sub(r'[(（].*?[)）]', '', cell).strip().lower()
        for kind, words in kinds.items():
            if name in words:
                found.setdefault(kind, index)
    return found


def truth(page):
    """Rules broken by the plan GitHub shows, read from the rendered HTML by the check's rules."""
    tables = []
    for table in re.findall(r'<table[\s\S]*?</table>', page):
        rows = [[shown(c) for c in re.findall(r'<t[hd][^>]*>([\s\S]*?)</t[hd]>', row)]
                for row in re.findall(r'<tr>([\s\S]*?)</tr>', table)]
        tables.append((rows[0], rows[1:]))
    mermaid = [shown(b) for b in re.findall(r'<pre lang="mermaid"[^>]*>([\s\S]*?)</pre>', page)]
    alone = re.findall(r'<p[^>]*>(?:<a [^>]*>)?<img [^>]*?src="[^"]+"[^>]*>(?:</a>)?</p>', page)
    diagrams = sum(1 for b in mermaid if b.strip()) + len(alone)
    requirements, tasks, problems = set(), [], set()
    for header, rows in tables:
        at = columns(header)
        for cells in rows:
            found = re.fullmatch(r'([RT])-([0-9]+)', cells[0].strip()) if cells else None
            if not found:
                continue
            if found.group(1) == 'R':
                if 'acceptance' not in at or not has_content(cells[at['acceptance']]):
                    problems.add('acceptance')
                requirements.add(found.group(0))
            else:
                tasks.append((cells, at))
    if not requirements or not tasks or not diagrams:
        problems.add('missing part')
    for cells, at in tasks:
        named = set(re.findall(r'(?<![\w-])R-[0-9]+(?![\w-])', cells[at['requirements']])) if 'requirements' in at else set()
        if not named & requirements:
            problems.add('tracing')
        found = reader.PLAN_STATE.match(cells[at['state']].strip().lower()) if 'state' in at else None
        state = reader.PLAN_STATES[found.group(1)] if found else None
        if state is None:
            problems.add('state')
        elif state in ('deployed', 'verified') and not ('evidence' in at and has_content(cells[at['evidence']])):
            problems.add('evidence')
    return problems


KINDS = (('has no acceptance criteria', 'acceptance'), ('requirement table has no acceptance column', 'acceptance'),
         ('names no requirement', 'tracing'), ('has no requirements column', 'tracing'), ("state '", 'state'),
         ('has no state column', 'state'), ('without evidence', 'evidence'), ('no requirement rows', 'missing part'),
         ('no task rows', 'missing part'), ('no diagram', 'missing part'))


def ours(text, repo):
    """The check's verdict on one plan, or None and its problems when it reports a form outside the subset."""
    problems = reader.plan_check(*reader.plan_block(text, 'docs/p.md', repo))[2]
    if any(problem.startswith('line ') or 'twice' in problem for problem in problems):
        return None, problems
    return {kind for problem in problems for words, kind in KINDS if words in problem}, problems


GOOD_CELLS = ['x', 'WHEN a THEN b', ' ', '` `', '`x`', '``a`b``', '[x](y)', '[ ](y)', '[`  `](y)', '`*x*`', 'a \\| b',
              '提交 abc', '​', ' ', 'R&D', '5 > 3', 'x!', '#1', '\u034f', '\u00ad', '` \u034f `', '\u0301', '`<b>x</b>`', '[`x`](y)', '`&nbsp;`']
BAD_CELLS = ['*x*', '_x_', '&nbsp;', '&#32;', '<b>x</b>', '[x]', '\\*', '~~x~~', '$x$', '![m](plan.svg)', '[x][y]',
             '`x', '[a `b](c`)', '<span></span>', '[x](y z)', '[x](<y>)']
REFS = ['R-1', 'R-2', 'R-1, R-2', '[R-1](#r)', '`R-1`', 'XR-1', 'R-1x', 'R-12', 'R-1-2', 'R‐1', 'Ｒ-1', 'r-1',
        '[x](R-1)', 'R-9', ' ', 'R-1（注）', 'see R-1.', 'x` R-1 `', '` R-1 `x', '`  R-1  `', 'R-1` `', '[ `R-1` ](x)']
STATES = ['proposed', 'verified', 'deployed', 'Verified', 'verified (x)', 'verified,', 'verifiedx', '`verified`',
          '[verified](x)', 'dropped', '已验证', '已验证（等）', 'in source', 'in  source', 'done', ' verified', 'VERIFIED', '` verified `x', '`  verified  `', '` verified ` x', 'x` verified `', '`' * 81 + 'verified' + '`' * 81, '`' * 80 + 'verified' + '`' * 80]
IDS = ['T-1', '`T-1`', '[T-1](x)', 'T-01', 'T-1x', 'T‐1', 't-1', 'T-1.']
DIAGRAMS = ['```mermaid\nflowchart LR\n  A --> B\n```', '```mermaid\n\n```', '```mermaid foo\nx\n```',
            '````mermaid\nx\n````', '```Mermaid\nx\n```', '![m](plan.svg)', '![m](missing.svg)', '![m](./plan.svg)', '![m](.././docs/plan.svg)', '![m](x/../plan.svg)', 'See ![m](plan.svg) here.',
            '```text\nx\n```', '```mermaid\ttitle\nx\n```', '`' * 256 + 'mermaid\nx\n' + '`' * 255 + '\n' + '`' * 256, '`' * 255 + 'mermaid\nx\n' + '`' * 255, '``` \tmermaid\nx\n```', '```mermaid\u00a0x\ny\n```', '```mermaid\fx\ny\n```', '```mermaid\n```\n```', '```mermaid\n  \n```', '```\nmermaid\n```']
PROSE = ['**Why.** Totals are cached.', 'Text with *emphasis*, `code` and [a link](x).', 'A line\nand its second line.',
         '1. one\n2. two', '- a\n- b', '- [proof]: /receipt', '- [a link](x) first', '- `value` is a value', '- #123 is the issue', '- ``a`b`` and more', '- ~x~ text', '- ####### y', '- #\tx', '- ```x', '- `a\n<!-- pws:plan -->', '- #', '- `` ` ``', '# Heading', '### Heading', '# Heading <!-- c -->', 'Text <b>bold</b> and ![p](plan.svg).',
         '[A link](x) starts this.', 'A [bracket] and `$x$`.']
OUTSIDE = ['<pre\f>\n\nx\n\n</pre>', '<div\v>\nx', '<div>x</div>', 'Text <!-- c -->', '[x]: /y', '    code', '***', 'Text\n---', '~~~\nx\n~~~',
           '- a\n* b', '- # x', 'a | b\n--- | ---']
TAILS = ['plain text', '- item', '| T-3 | More | R-2 | bogus | |', '# T-3', '> x', '`T-3` | x']


def pick(rng, good, bad, default, p_bad=0.08):
    roll = rng.random()
    if roll < 0.5:
        return default
    return rng.choice(bad) if roll < 0.5 + p_bad else rng.choice(good)


def plan(rng):
    acc = pick(rng, GOOD_CELLS, BAD_CELLS, 'WHEN a THEN b')
    ref = pick(rng, REFS, BAD_CELLS, 'R-1')
    state = pick(rng, STATES, BAD_CELLS, 'verified')
    evidence = pick(rng, GOOD_CELLS, BAD_CELLS, 'abc1234')
    tid = pick(rng, IDS, BAD_CELLS, 'T-1')
    diagram = rng.choice(DIAGRAMS) if rng.random() < 0.5 else DIAGRAMS[0]
    blocks = ['| ID | Requirement | Acceptance |\n|---|---|---|\n'
              f'| R-1 | Card | {acc} |\n| R-2 | Fast | WHEN x THEN y |',
              diagram,
              '| ID | Outcome | Requirements | State | Evidence |\n|---|---|---|---|---|\n'
              f'| {tid} | Card | {ref} | {state} | {evidence} |\n| T-2 | Totals | R-2 | proposed | |'
              + ('\n' + rng.choice(TAILS) if rng.random() < 0.08 else '')]
    for _ in range(rng.randint(0, 2)):
        blocks.insert(rng.randint(0, len(blocks)), rng.choice(OUTSIDE if rng.random() < 0.2 else PROSE))
    text = ''
    for index, block in enumerate(blocks):
        text += block + ('\n' if rng.random() < 0.06 else '\n\n')
    return text


def plans(seed, count):
    """COUNT different plans from SEED, in the order they are made."""
    rng, made, seen = random.Random(seed), [], set()
    while len(made) < count:
        text = plan(rng)
        if text not in seen:
            seen.add(text)
            made.append(text)
    return made


def digest(texts):
    return hashlib.sha256(json.dumps(texts, ensure_ascii=False).encode('utf-8')).hexdigest()


def run_command(command):
    done = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    return done.returncode, done.stdout + ('' if done.returncode == 0 else done.stderr)


def remaining_calls(run):
    """Calls left this hour, or a reason why GitHub cannot be asked."""
    try:
        code, output = run(['gh', 'api', 'rate_limit'])
    except OSError as error:
        return None, f'gh is not available ({error})'
    if code != 0:
        return None, 'gh api rate_limit failed: ' + output.strip()[:200]
    try:
        return int(json.loads(output)['resources']['core']['remaining']), None
    except (ValueError, KeyError, TypeError):
        return None, 'gh api rate_limit gave no remaining count'


class Unreachable(Exception):
    """GitHub did not render a plan: no connection, an error other than a rate limit, or a rate limit that lasted."""


def render(text, run, cache):
    key = hashlib.sha256(text.encode('utf-8')).hexdigest()
    if key not in cache:
        with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False, encoding='utf-8', newline='\n') as handle:
            handle.write(text)
        try:
            for attempt in range(6):
                try:
                    code, output = run(['gh', 'api', '-X', 'POST', 'markdown', '-f', 'mode=gfm',
                                        '-f', 'context=' + CONTEXT, '-F', f'text=@{handle.name}'])
                except OSError as error:
                    raise Unreachable(f'gh is not available ({error})')
                if code == 0:
                    break
                if 'rate limit' not in output.lower():
                    raise Unreachable(output.strip()[:300] or f'gh exited with {code} and printed nothing')
                time.sleep(30 * (attempt + 1))  # only a rate limit is worth waiting for
            else:
                raise Unreachable('still rate limited after six tries: ' + output.strip()[:300])
        finally:
            Path(handle.name).unlink()
        cache[key] = output
    return cache[key]


def main(argv=None, run=run_command, out=sys.stdout):
    global reader
    record = json.loads(RECORD.read_text(encoding='utf-8'))
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', type=Path, default=HERE.parent)
    parser.add_argument('--count', type=int, default=record['count'])
    parser.add_argument('--seed', type=int, default=record['seed'])
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--add-to', type=Path)
    args = parser.parse_args(argv)
    reader = load_reader(args.root)
    texts = plans(args.seed, args.count)
    cache = json.loads(args.cache.read_text(encoding='utf-8')) if args.cache and args.cache.exists() else {}
    needed = sum(hashlib.sha256(text.encode('utf-8')).hexdigest() not in cache for text in texts)
    if needed:
        left, reason = remaining_calls(run)
        if reason:
            print(f'SKIPPED: {reason}; nothing was compared', file=out)
            return 0
        if left < needed:
            print(f'SKIPPED: {needed} plans need rendering and GitHub allows {left} more calls this hour; '
                  'nothing was compared', file=out)
            return 0
    with tempfile.TemporaryDirectory(prefix='pws-plan-repo-') as repo:
        repo = Path(repo)
        (repo / 'docs').mkdir()
        (repo / 'docs/plan.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding='utf-8')
        same, different, reported, reported_clean, failing, stopped = 0, [], 0, 0, [], None
        try:
            for text in texts:
                mine, problems = ours(text, repo)
                try:
                    theirs = truth(render(text, run, cache))
                except Unreachable as error:
                    stopped = str(error)
                    break
                if theirs:
                    failing.append({'text': text, 'github_problems': sorted(theirs)})
                if mine is None:
                    reported += 1
                    reported_clean += not theirs
                elif mine == theirs:
                    same += 1
                else:
                    different.append((text, sorted(mine), sorted(theirs), problems))
        finally:
            if args.cache:
                args.cache.write_text(json.dumps(cache), encoding='utf-8')
    for text, mine, theirs, problems in different:
        print('DIFFERENT ours', mine, 'github', theirs, repr(text), problems, file=out)
    compared = same + len(different) + reported
    if stopped is not None:
        print(f'SKIPPED: GitHub stopped rendering ({stopped}); {compared} of {len(texts)} plans compared', file=out)
    print(f'{compared} plans (seed {args.seed}): {same} read and same as GitHub, {len(different)} read and different, '
          f'{reported} reported outside the subset ({reported_clean} of them break no rule on GitHub)', file=out)
    counts = {'read_same': same, 'read_different': len(different), 'reported': reported,
              'reported_without_github_problem': reported_clean}
    moved = False
    if stopped is None and (args.seed, args.count) == (record['seed'], record['count']):
        moved = any(record[key] != value for key, value in counts.items())
        print('differs from the record: ' + json.dumps({key: record[key] for key in counts}) if moved
              else 'same as the record', file=out)
    if args.add_to:
        data = json.loads(args.add_to.read_text(encoding='utf-8'))
        known = {entry['text'] for entry in data['plans']}
        data['plans'] += [entry for entry in failing if entry['text'] not in known]
        args.add_to.write_text('{"source": ' + json.dumps(data['source'], ensure_ascii=False) + ',\n "plans": [\n'
                               + ',\n'.join(json.dumps(entry, ensure_ascii=False) for entry in data['plans']) + '\n]}\n',
                               encoding='utf-8', newline='\n')
        print('recorded', len(data['plans']), file=out)
    return 1 if different or moved else 0


if __name__ == '__main__':
    sys.exit(main())
