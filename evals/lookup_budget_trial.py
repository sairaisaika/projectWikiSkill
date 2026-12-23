#!/usr/bin/env python3
"""What does one wiki lookup per requirement sentence cost, and does it find the implementation to reuse?

A host hook that asks the wiki with the user's own sentence before the agent starts searching needs a budget: how long
one lookup takes, how many bytes it would attach, and how often the answer holds the right place. This measures that
for sentences whose expected answer is known, on project trees that already carry a wiki manifest. No model takes part.

  lookup_budget_trial.py run OUT --questions FILE --tree ARM=DIR [--tree ARM=DIR] [--repeat N] [--wiki WIKI_PY]

FILE is a JSON list of {"id", "prompt", "file", "symbol"}, the form `reuse_edit_trial.py` reads: `file`, written as
the manifest writes paths, and `symbol` name the implementation the sentence should lead to. DIR is one tree for every
sentence, or holds `{id}` where each sentence has its own tree. Per sentence and tree the helper is started as its own
process, as a hook would start it:

  query --brief --json   once, before anything else on that tree: its answer is scored, and its seconds are kept as
                         the first lookup
  query --brief          the text this measurement takes as what a hook would attach; timed
  find                   the lookup that names one route or none, for comparison; timed

Each timed form runs N + 1 times (N is 5 unless told otherwise), the sentences taking turns within a round, and an
empty interpreter is started in every round. The first run of each is left out of the median and the slowest run.
Reported per sentence:
  rule hit      a REUSE line names the expected file and symbol
  route hit     a matched route has a location in the expected file that names the symbol
  same file     no route hit, and a matched route has some other location in the expected file
  elsewhere     something would be attached, and none of the three holds
  attach bytes  UTF-8 bytes of the `query --brief` text with LF line ends; 0 when the answer has no matched route and
                no REUSE line, since then nothing is attached
These four are unknown, not 0, when the expected file is not in the tree or the lookup failed; a lookup failed when
its output is not the answer object, whatever its exit code. A known sentence with neither a rule hit nor a route hit
is a miss, and misses are split by whether a route of the manifest has a source naming the expected symbol in the
expected file. A `find` that was refused before it looked (a stale index, a wiki that is not ready) and a failed
lookup are counted and left out of the timing. A sentence whose tree is missing is listed as not measured.
OUT/rows.json and OUT/report.md hold case ids, arm names and numbers only: no sentence, no route id and no path from
the measured trees is written, so the two files can leave the machine the trees are on.
"""
import argparse
import json
from pathlib import Path
import posixpath
import re
import statistics
import subprocess
import sys
import time

LINE = 1.0  # seconds; above it a faster file structure may be considered (D-9 in docs/wiki/sdd-roadmap.md)
FORMS = {'query': ['--brief'], 'find': []}
UNDECIDED = {'unknown', 'ambiguous'}  # `find` looked and names no single route; any other reason is a refusal
LOCATION = re.compile(r'(.+?)(?::[0-9]+| \(whole file\))? \[[^\]]*\](?: (.*))?$')
CASE_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*$')


def run_command(arguments, cwd=None):
    """Start one Python process without writing bytecode; return its exit code, decoded output and wall seconds."""
    started = time.perf_counter()
    done = subprocess.run([sys.executable, '-B', *arguments], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True)
    seconds = time.perf_counter() - started
    return done.returncode, done.stdout.decode('utf-8', errors='replace'), seconds


def lf_bytes(text):
    return len(text.replace('\r\n', '\n').encode('utf-8'))


def attach_size(brief):
    return lf_bytes(brief)


def expected_place(task):
    """The expected file as the helper writes paths, and the symbol as it prints one: the part after the last dot."""
    symbol = task.get('symbol') or ''
    return posixpath.normpath(task['file'].replace('\\', '/')), symbol.rsplit('.', 1)[-1]


def names(symbol, text):
    return re.search(r'(?<!\w)' + re.escape(symbol) + r'(?!\w)', text or '') is not None


def covering_routes(task, manifest):
    """How many routes of a manifest have a source in the expected file that names the expected symbol."""
    expected, symbol = expected_place(task)
    count = 0
    for route in manifest.get('routes', []) if isinstance(manifest, dict) else []:
        sources = route.get('sources') if isinstance(route, dict) else None
        count += any(isinstance(source, dict) and source.get('path') == expected and not source.get('whole_file')
                     and (not symbol or names(symbol, str(source.get('symbol') or source.get('needle') or '')))
                     for source in (sources if isinstance(sources, list) else []))
    return count


def score(task, root, code, answer, brief):
    """What one `query --brief --json` answer holds for a task, and how many bytes its text form would attach."""
    unknown = {'rule_hit': None, 'route_hit': None, 'same_file': None, 'elsewhere': None}
    try:
        found = json.loads(answer)
    except ValueError:
        found = None
    if not isinstance(found, dict) or not isinstance(found.get('matches'), list) or not isinstance(found.get('reuse'), list):
        return {**unknown, 'attach_bytes': 0, 'failed': True, 'reuse_lines': None, 'matched_routes': None}
    attached = bool(found['matches'] or found['reuse'])
    result = {'attach_bytes': attach_size(brief) if attached else 0, 'failed': False,
              'reuse_lines': len(found['reuse']), 'matched_routes': len(found['matches'])}
    expected, symbol = expected_place(task)
    if not (Path(root) / expected).is_file():
        return {**unknown, **result}
    rule = any(item.get('path') == expected and (not symbol or names(symbol, str(item.get('symbol') or '')))
               for item in found['reuse'] if isinstance(item, dict))
    places = [LOCATION.match(location) for match in found['matches'] if isinstance(match, dict)
              for location in match.get('locations', []) if isinstance(location, str)]
    here = [place.group(2) or '' for place in places if place and place.group(1) == expected]
    route = any(not symbol or names(symbol, named) for named in here)
    same = bool(here) and not route
    return {'rule_hit': int(rule), 'route_hit': int(route), 'same_file': int(same),
            'elsewhere': int(attached and not rule and not route and not same), **result}


def timing(seconds):
    """Median and maximum of the runs after the first, which only warms the file cache."""
    kept = seconds[1:]
    if not kept:
        return {'median': None, 'max': None, 'timed': 0}
    return {'median': round(statistics.median(kept), 3), 'max': round(max(kept), 3), 'timed': len(kept)}


def read_manifest(root):
    """The manifest as the helper reads it, or None when the tree has none that can be read."""
    try:
        manifest = json.loads((root / 'docs/wiki/routes.json').read_text(encoding='utf-8-sig'))
        return manifest if isinstance(manifest['routes'], list) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def measure(tasks, trees, wiki, repeat=5, call=run_command):
    """Rows per tree and task, and the seconds an empty interpreter took in each round."""
    rows, measured = [], []
    for arm, template in trees.items():
        for task in tasks:
            root = Path(template.replace('{id}', task['id']))
            manifest = read_manifest(root) if root.is_dir() else None
            row = {'arm': arm, 'id': task['id'], 'measured': manifest is not None}
            rows.append(row)
            if manifest is None:
                continue
            present = (root / expected_place(task)[0]).is_file()
            row.update(routes=len(manifest['routes']), covering_routes=covering_routes(task, manifest) if present else None)
            code, answer, seconds = call([str(wiki), 'query', '--root', str(root), '--brief', '--json', '--', task['prompt']], None)
            row.update(first_seconds=round(seconds, 4), json_bytes=lf_bytes(answer))
            for form in FORMS:
                row[form] = {'seconds': [], 'code': None, 'bytes': None}
            row['find']['reason'] = None
            measured.append((row, root, task, code, answer))
    interpreter, brief = [], {}
    for _ in range(repeat + 1):
        interpreter.append(round(call(['-c', 'pass'], None)[2], 4))
        for number, (row, root, task, _, _) in enumerate(measured):
            for form, options in FORMS.items():
                code, text, seconds = call([str(wiki), form, '--root', str(root), *options, '--', task['prompt']], None)
                row[form]['seconds'].append(round(seconds, 4))
                row[form].update(code=code, bytes=lf_bytes(text))
                if form == 'query':
                    brief[number] = text
                else:
                    refusal = re.match(r'NOT DETERMINABLE \(([a-z_]+)\)', text)
                    row[form]['reason'] = refusal.group(1) if refusal else None
    for number, (row, root, task, code, answer) in enumerate(measured):
        row.update(score(task, root, code, answer, brief[number]))
    return {'repeat': repeat, 'platform': sys.platform, 'python': '.'.join(map(str, sys.version_info[:3])),
            'interpreter': interpreter, 'rows': rows}


def middle(values):
    value = statistics.median(values)
    return int(value) if float(value).is_integer() else value


def summary(result, line=LINE):
    arms = {}
    for row in result['rows']:
        arm = arms.setdefault(row['arm'], {
            'cases': 0, 'not_measured': [], 'routes': [], 'failed': 0, 'answered': 0, 'attached': 0, 'unjudged': 0,
            'rule_hits': [0, 0], 'route_hits': [0, 0], 'same_file': [0, 0], 'elsewhere': [0, 0],
            'misses': {'uncovered': 0, 'covered': 0}, 'reuse_lines': {'sentences': 0, 'lines': 0}, 'sizes': [],
            'query': {'medians': {}, 'maxima': {}, 'first': []},
            'find': {'medians': {}, 'maxima': {}, 'first': [], 'refused': {}, 'undetermined': 0}})
        if not row['measured']:
            arm['not_measured'].append(row['id'])
            continue
        arm['cases'] += 1
        arm['routes'].append(row['routes'])
        arm['failed'] += row['failed']
        arm['answered'] += not row['failed']
        if row['attach_bytes']:
            arm['attached'] += 1
            arm['sizes'].append(row['attach_bytes'])
            arm['unjudged'] += row['rule_hit'] is None
        for key, kind in (('rule_hits', 'rule_hit'), ('route_hits', 'route_hit'), ('same_file', 'same_file'), ('elsewhere', 'elsewhere')):
            if row[kind] is not None:
                arm[key][0] += row[kind]
                arm[key][1] += 1
        if row['rule_hit'] == 0 and row['route_hit'] == 0:
            arm['misses']['covered' if row['covering_routes'] else 'uncovered'] += 1
        if row['reuse_lines']:
            arm['reuse_lines']['sentences'] += 1
            arm['reuse_lines']['lines'] += row['reuse_lines']
        reason = row['find']['reason']
        refused = reason is not None and reason not in UNDECIDED
        if refused:
            arm['find']['refused'][reason] = arm['find']['refused'].get(reason, 0) + 1
        arm['find']['undetermined'] += reason in UNDECIDED
        for form, left_out in (('query', row['failed']), ('find', refused)):
            took = {'median': None, 'max': None} if left_out else timing(row[form]['seconds'])
            arm[form]['medians'][row['id']] = took['median']
            arm[form]['maxima'][row['id']] = took['max']
        if not row['failed']:
            arm['query']['first'].append(row['first_seconds'])
        if not refused and row['find']['seconds']:
            arm['find']['first'].append(row['find']['seconds'][0])
    for arm in arms.values():
        arm['routes'] = [min(arm['routes']), max(arm['routes'])] if arm['routes'] else None
        sizes = arm.pop('sizes')
        arm['attach_bytes'] = {'median': middle(sizes), 'max': max(sizes)} if sizes else None
        for form in FORMS:
            medians = [value for value in arm[form]['medians'].values() if value is not None]
            first = arm[form].pop('first')
            arm[form].update(counted=len(medians), slowest=max(medians) if medians else None,
                             over_line=sum(value > line for value in medians), first_slowest=max(first) if first else None)
    return {'repeat': result['repeat'], 'platform': result['platform'], 'python': result['python'], 'line': line,
            'interpreter': timing(result['interpreter']), 'arms': arms}


def report(found):
    line = f"{found['line']:g} second" + ('' if found['line'] == 1 else 's')
    lines = ['# One lookup per requirement sentence', '',
             f"Platform {found['platform']}, Python {found['python']}; each form {found['repeat'] + 1} times, the first run "
             'left out of the median and the slowest run.', f"interpreter start: median {found['interpreter']['median']} s", '']
    for name, arm in found['arms'].items():
        routes = arm['routes']
        span = '' if routes is None else f', {routes[0]} routes' if routes[0] == routes[1] else f', {routes[0]} to {routes[1]} routes'
        lines += [f'## {name}', '', f"{arm['cases']} sentences measured{span}"
                  + (f"; not measured: {', '.join(arm['not_measured'])}" if arm['not_measured'] else ''), '']
        if not arm['cases']:
            continue
        for form in FORMS:
            took = arm[form]
            lines.append(f"- `{form}`: slowest median {took['slowest']} s; {took['over_line']} of {took['counted']} sentences "
                         f"above {line}; slowest first lookup {took['first_slowest']} s")
        refused = arm['find']['refused']
        lines.append(f"- `find` gave no single route for {arm['find']['undetermined']} of {arm['find']['counted']}"
                     + (f"; `find` refused {sum(refused.values())} ("
                        + ', '.join(f'{reason} {count}' for reason, count in sorted(refused.items())) + ')' if refused else ''))
        kinds = (('rule hits', 'rule_hits'), ('route hits', 'route_hits'), ('same file only', 'same_file'), ('attached elsewhere', 'elsewhere'))
        size, misses = arm['attach_bytes'], arm['misses']
        lines += ['- ' + '; '.join(f'{label} {arm[key][0]} of {arm[key][1]} known' for label, key in kinds)
                  + f"; attached but not judged {arm['unjudged']}; failed lookups {arm['failed']}",
                  f"- of {misses['uncovered'] + misses['covered']} known misses: {misses['uncovered']} with no route for the function "
                  f"in the manifest, {misses['covered']} with such a route that was not returned",
                  f"- something to attach for {arm['attached']} of {arm['answered']} answered"
                  + (f": median {size['median']} bytes, largest {size['max']}" if size else ''),
                  f"- REUSE lines: {arm['reuse_lines']['lines']} in {arm['reuse_lines']['sentences']} sentences", '',
                  '| case | `query --brief` median s | slowest run s | `find` median s | slowest run s |',
                  '| --- | --- | --- | --- | --- |']
        for case in arm['query']['medians']:
            cells = []
            for form, word in (('query', 'failed'), ('find', 'refused')):
                median, slowest = arm[form]['medians'][case], arm[form]['maxima'][case]
                cells += [word, word] if median is None else [str(median), str(slowest)]
            lines.append(f"| {case} | {' | '.join(cells)} |")
        lines.append('')
    return '\n'.join(lines)


def questions(path):
    """The tasks of a questions file, or the reason it cannot be measured."""
    try:
        tasks = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as error:
        return None, f'cannot read the questions: {error}'
    if not isinstance(tasks, list) or not tasks:
        return None, 'the questions file is a non-empty JSON list'
    for task in tasks:
        if not isinstance(task, dict) or not all(isinstance(task.get(key), str) and task[key] for key in ('id', 'prompt', 'file')) \
                or not isinstance(task.get('symbol', ''), str):
            return None, 'each question has a text id, prompt and file, and a text symbol when it has one'
        if not CASE_ID.match(task['id']):
            return None, f'a case id is letters, digits, dot, dash and underscore: {task["id"]!r}'
    ids = [task['id'] for task in tasks]
    twice = sorted({case for case in ids if ids.count(case) > 1})
    return (None, f'case ids are used once: {", ".join(twice)}') if twice else (tasks, None)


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
    pairs = [tree.split('=', 1) for tree in args.tree]
    if args.repeat < 1 or any(len(pair) != 2 or not pair[0] or not pair[1] for pair in pairs):
        parser.error('--repeat is at least 1 and each --tree is ARM=DIR')
    if len({arm for arm, _ in pairs}) != len(pairs):
        parser.error('each arm is named once')
    if not args.wiki.is_file():
        parser.error(f'no helper at {args.wiki}')
    tasks, problem = questions(args.questions)
    if problem:
        parser.error(problem)
    result = measure(tasks, dict(pairs), args.wiki.resolve(), repeat=args.repeat)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'rows.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8', newline='\n')
    text = report(summary(result))
    (args.out / 'report.md').write_text(text + '\n', encoding='utf-8', newline='\n')
    print(text)
    return 0 if any(row['measured'] and not row['failed'] for row in result['rows']) else 1


if __name__ == '__main__':
    sys.exit(main())
