#!/usr/bin/env python3
"""What does one wiki lookup per requirement sentence cost, and does it find the implementation to reuse?

A host hook that asks the wiki with the user's own sentence before the agent starts searching needs a budget: how long
one lookup takes, how many bytes it would attach, and how often the answer holds the right place. This measures that
for sentences whose expected answer is known, on project trees that already carry a wiki manifest. No model takes part.

  lookup_budget_trial.py run OUT --questions FILE --tree ARM=DIR [--tree ARM=DIR] [--repeat N] [--wiki WIKI_PY]

FILE is a JSON list of {"id", "prompt", "file", "symbol"}, the form `reuse_edit_trial.py` reads: `file` and `symbol`
name the implementation the sentence should lead to. DIR is one tree for every sentence, or holds `{id}` where each
sentence has its own tree. Per sentence and tree the helper is started as its own process, as a hook would start it:

  query --brief --json   once, not timed, to read what the answer holds
  query --brief          the text a hook would attach; timed
  find                   the fail-closed lookup, for comparison; timed

Each timed form runs once unrecorded and then N times (5 unless told otherwise), the sentences taking turns within a
round, and an empty interpreter is timed in every round. Reported per sentence:
  rule hit      a REUSE line names the expected file and symbol
  route hit     a matched route has a location in the expected file
  elsewhere     something would be attached, and neither hit holds
  attach bytes  UTF-8 bytes of the `query --brief` text with LF line ends; 0 when the answer has no matched route and
                no REUSE line, since then nothing is attached
Hits are unknown, not 0, when the expected file is not in the tree or the lookup failed. A sentence whose tree is
missing is listed as not measured. OUT/rows.json and OUT/report.md hold case ids and numbers only: no sentence, no
route id and no path from the measured trees is written, so the two files can leave the machine the trees are on.
"""
import argparse
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time

LINE = 1.0  # seconds; above it a faster file structure may be considered (D-9 in docs/wiki/sdd-roadmap.md)
FORMS = {'query': ['--brief'], 'find': []}


def run_command(arguments, cwd=None):
    """Start one Python process without writing bytecode; return its exit code, decoded output and wall seconds."""
    started = time.perf_counter()
    done = subprocess.run([sys.executable, '-B', *arguments], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True)
    return done.returncode, done.stdout.decode('utf-8', errors='replace'), time.perf_counter() - started


def location_path(location):
    """The file of a location as `query --json` prints it: `path:line [role] symbol` or `path (whole file) [role]`."""
    place = location.split(' [', 1)[0]
    if place.endswith(' (whole file)'):
        return place[:-len(' (whole file)')]
    return re.sub(r':[0-9]+$', '', place)


def names(symbol, text):
    return re.search(r'(?<![A-Za-z0-9_])' + re.escape(symbol) + r'(?![A-Za-z0-9_])', text or '') is not None


def score(task, root, code, answer, brief):
    """What one `query --brief --json` answer holds for a task, and how many bytes its text form would attach."""
    unknown = {'rule_hit': None, 'route_hit': None, 'elsewhere': None}
    try:
        found = json.loads(answer) if code == 0 else None
    except ValueError:
        found = None
    if not isinstance(found, dict) or not isinstance(found.get('matches'), list) or not isinstance(found.get('reuse'), list):
        return {**unknown, 'attach_bytes': 0, 'failed': True}
    attached = bool(found['matches'] or found['reuse'])
    result = {'attach_bytes': len(brief.replace('\r\n', '\n').encode('utf-8')) if attached else 0, 'failed': False}
    expected = task['file'].replace('\\', '/')
    if not (Path(root) / expected).is_file():
        return {**unknown, **result}
    symbol = task.get('symbol')
    rule = any(item.get('path') == expected and (not symbol or names(symbol, item.get('symbol')))
               for item in found['reuse'] if isinstance(item, dict))
    route = any(location_path(location) == expected for match in found['matches'] if isinstance(match, dict)
                for location in match.get('locations', []) if isinstance(location, str))
    return {'rule_hit': int(rule), 'route_hit': int(route), 'elsewhere': int(attached and not rule and not route), **result}


def timing(seconds):
    """Median and maximum of the runs after the first, which only warms the file cache."""
    kept = seconds[1:]
    if not kept:
        return {'median': None, 'max': None, 'timed': 0}
    return {'median': round(statistics.median(kept), 3), 'max': round(max(kept), 3), 'timed': len(kept)}


def route_count(root):
    try:
        return len(json.loads((root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))['routes'])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def measure(tasks, trees, wiki, repeat=5, call=run_command):
    """Rows per tree and task, and the seconds an empty interpreter took in each round."""
    rows, measured = [], []
    for arm, template in trees.items():
        for task in tasks:
            root = Path(template.replace('{id}', task['id']))
            row = {'arm': arm, 'id': task['id'], 'measured': root.is_dir() and route_count(root) is not None}
            rows.append(row)
            if not row['measured']:
                continue
            row['routes'] = route_count(root)
            lookup = [str(wiki), 'query', '--root', str(root), task['prompt'], '--brief']
            code, answer, _ = call([*lookup, '--json'], None)
            row['json_bytes'] = len(answer.replace('\r\n', '\n').encode('utf-8'))
            for form in FORMS:
                row[form] = {'seconds': [], 'code': None, 'bytes': None}
            measured.append((row, root, task, code, answer))
    interpreter = []
    for _ in range(repeat + 1):
        interpreter.append(round(call(['-c', 'pass'], None)[2], 4))
        for row, root, task, _, _ in measured:
            for form, options in FORMS.items():
                code, text, seconds = call([str(wiki), form, '--root', str(root), task['prompt'], *options], None)
                row[form]['seconds'].append(round(seconds, 4))
                row[form]['code'] = code
                row[form]['bytes'] = len(text.replace('\r\n', '\n').encode('utf-8'))
                if form == 'query':
                    row['brief'] = text
    for row, root, task, code, answer in measured:
        row.update(score(task, root, code, answer, row.pop('brief')))
    return {'repeat': repeat, 'platform': sys.platform, 'python': '.'.join(map(str, sys.version_info[:3])),
            'interpreter': interpreter, 'rows': rows}


def summary(result, line=LINE):
    arms = {}
    for row in result['rows']:
        arm = arms.setdefault(row['arm'], {'cases': 0, 'not_measured': [], 'routes': [], 'rule_hits': [0, 0],
                                           'route_hits': [0, 0], 'elsewhere': 0, 'failed': 0, 'attached': 0,
                                           'attach_bytes': [], **{form: {'medians': {}} for form in FORMS}})
        if not row['measured']:
            arm['not_measured'].append(row['id'])
            continue
        arm['cases'] += 1
        arm['routes'].append(row['routes'])
        for key in ('rule_hit', 'route_hit'):
            if row[key] is not None:
                arm[key + 's'][0] += row[key]
                arm[key + 's'][1] += 1
        arm['elsewhere'] += row['elsewhere'] or 0
        arm['failed'] += row['failed']
        arm['attached'] += row['attach_bytes'] > 0
        arm['attach_bytes'].append(row['attach_bytes'])
        for form in FORMS:
            arm[form]['medians'][row['id']] = timing(row[form]['seconds'])['median']
    for arm in arms.values():
        arm['routes'] = [min(arm['routes']), max(arm['routes'])] if arm['routes'] else None
        sizes = [size for size in arm.pop('attach_bytes') if size]
        arm['attach_bytes'] = {'median': int(statistics.median(sizes)), 'max': max(sizes)} if sizes else None
        for form in FORMS:
            medians = [value for value in arm[form]['medians'].values() if value is not None]
            arm[form]['slowest'] = max(medians) if medians else None
            arm[form]['over_line'] = sum(value > line for value in medians)
    return {'repeat': result['repeat'], 'platform': result['platform'], 'python': result['python'], 'line': line,
            'interpreter': timing(result['interpreter']), 'arms': arms}


def report(found):
    line = f"{found['line']:g} second" + ('' if found['line'] == 1 else 's')
    lines = ['# One lookup per requirement sentence', '',
             f"Platform {found['platform']}, Python {found['python']}; each form once unrecorded, then {found['repeat']} timed runs.",
             f"interpreter start: median {found['interpreter']['median']} s", '']
    for name, arm in found['arms'].items():
        routes = arm['routes']
        span = 'no tree' if routes is None else f'{routes[0]} routes' if routes[0] == routes[1] else f'{routes[0]} to {routes[1]} routes'
        lines += [f'## {name}', '', f"{arm['cases']} sentences measured, {span}"
                  + (f"; not measured: {', '.join(arm['not_measured'])}" if arm['not_measured'] else ''), '']
        if not arm['cases']:
            continue
        for form in FORMS:
            took = arm[form]
            lines.append(f"- `{form}`: slowest median {took['slowest']} s; {took['over_line']} of {arm['cases']} sentences above {line}")
        size = arm['attach_bytes']
        lines += [f"- rule hits {arm['rule_hits'][0]} of {arm['rule_hits'][1]} known; route hits {arm['route_hits'][0]} of "
                  f"{arm['route_hits'][1]} known; attached elsewhere {arm['elsewhere']}; failed lookups {arm['failed']}",
                  f"- something to attach for {arm['attached']} of {arm['cases']}"
                  + (f": median {size['median']} bytes, largest {size['max']}" if size else ''), '',
                  '| case | `query --brief` median s | `find` median s |', '| --- | --- | --- |',
                  *(f"| {case} | {arm['query']['medians'][case]} | {arm['find']['medians'][case]} |"
                    for case in arm['query']['medians']), '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)
    run = commands.add_parser('run')
    run.add_argument('out', type=Path)
    run.add_argument('--questions', type=Path, required=True)
    run.add_argument('--tree', action='append', required=True, metavar='ARM=DIR')
    run.add_argument('--repeat', type=int, default=5)
    run.add_argument('--wiki', type=Path, default=Path(__file__).resolve().parents[1] / 'project-wiki/scripts/wiki.py')
    args = parser.parse_args()
    if args.repeat < 1 or any('=' not in tree for tree in args.tree):
        parser.error('--repeat is at least 1 and each --tree is ARM=DIR')
    tasks = json.loads(args.questions.read_text(encoding='utf-8'))
    trees = dict(tree.split('=', 1) for tree in args.tree)
    result = measure(tasks, trees, args.wiki.resolve(), repeat=args.repeat)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'rows.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8', newline='\n')
    text = report(summary(result))
    (args.out / 'report.md').write_text(text + '\n', encoding='utf-8', newline='\n')
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
