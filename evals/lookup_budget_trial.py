#!/usr/bin/env python3
"""What does one wiki lookup per requirement sentence cost, and does it find the implementation to reuse?

A host hook that asks the wiki with the user's own sentence before the agent starts searching needs a budget: how long
one lookup takes, how many bytes it would attach, and how often the answer holds the right place. This measures that
for sentences whose expected answer is known, on project trees that already carry a wiki manifest. No model takes part.

  lookup_budget_trial.py run OUT --questions FILE --tree ARM=DIR [--tree ARM=DIR] [--repeat N] [--wiki WIKI_PY]

FILE is a JSON list of objects with a text `id`, `prompt` and `file` and, when the implementation is one function, a
`symbol`; every object in it is measured. `file` and `symbol` name the implementation the sentence should lead to. DIR
is one tree for every sentence, or holds `{id}` where each sentence has its own tree. Per sentence and tree the helper
is started as its own process, as a hook would start it:

  query --brief --json   once per sentence, before any timed run: its answer is scored and its seconds are kept as
                         that sentence's single lookup. For the first sentence asked on a tree, they are also
                         that tree's first lookup
  query --brief          the text this measurement takes as what a hook would attach; timed
  find                   the lookup that names one route or none, for comparison; timed, its answer is not scored.
                         The seconds of its first run are kept as that sentence's single `find` lookup
A sentence has no single lookup of a form when that `query --brief --json` lookup failed, or when that first run of
`find` did not look; what later runs did takes no single lookup away.

Each timed form runs N + 1 times (N is 5 unless told otherwise), the sentences taking turns within a round, and an
empty interpreter is started in every round. The first run of each is left out of the median and the slowest run.
Reported per sentence:
  rule hit      a REUSE line names the expected file and symbol
  route hit     a matched route has a location in the expected file that names the symbol
  same file     no route hit, and a matched route has some other location in the expected file
  elsewhere     something would be attached, and none of the three holds
  attach bytes  UTF-8 bytes of the `query --brief` text with LF line ends, taken from the last of the N + 1 runs
                that printed an answer; 0 when the answer has no matched route and no REUSE line, since then nothing
                is attached; unknown when something would be attached and none of those runs printed an answer. Such
                a sentence still counts as one with something to attach
The expected symbol is the whole name as the manifest writes it: `matte` is not `Painter.matte`, and `Painter.matte` is
not `Outer.Painter.matte`. A name is letters, digits, `_` and `$`, its parts joined by dots. A REUSE line prints a
short form of its source: the last part of a symbol, the name a needle declares, or the whole needle. So where the
manifest holds the rule of the line, the line is judged by the source that rule is bound to, the first one where the
rule lists several; the rule is found by its route, its id and, where the route repeats that id, the statement on
the line. Only rules marked for reuse are read, and a source id the route repeats is its first source, as in the
helper. Where the route and the id still stand for several rules, the helper prints one line for each rule it shows,
so the lines of that id together are no rule hit when no such rule is bound to the expected symbol, and a rule hit
when one is and the lines outnumber the rules bound elsewhere; otherwise which rule a line stands for cannot be
told, those lines are counted, and without a rule hit by another line the four kinds of hit of that sentence are
unknown. Where the manifest does not hold the rule, only the printed text can be compared. A REUSE line the helper
could not resolve in the tree still names its file and function; such lines are counted apart. Paths are compared
after `./`, doubled separators and backslashes are removed; a path spelled in another case is the same file only
where the tree's file system opens it as that file.
The four kinds of hit are also unknown, not 0, when the tree does not hold the expected file under exactly that
spelling or the lookup failed. A lookup failed when its output is not the answer object, whatever its exit code. A known sentence
with neither a rule hit nor a route hit is a miss, and misses are split three ways: no route of the manifest has a
source naming the expected symbol in the expected file; such a route exists and the answer did not return it; the
answer returned such a route without that place. A sentence counts as above the line when the median of its runs
after the first, before any rounding, is more than 1 second, and its median is then marked * in the table; the single
lookups are held against the line in the same way, and a slowest median or slowest single lookup above the line is
marked * too. Every run of a timed form, the first one too, is classified by what it printed, whatever its exit code.
A sentence is left out of the timing of `query --brief`, and counted, when its single lookup failed or any of its runs
printed no answer, and out of the timing of `find` when any of its runs printed neither a route nor a reason, or was
refused before it looked (a stale index, a wiki that is not ready). Where every run of `find` looked, the last one
says whether it named a route. An output place that cannot be made, or in which rows.json or report.md cannot be
opened for writing as the run will open it (a directory of that name, a file that may not be changed, a folder that
takes no new file), is refused before any lookup. If a file still cannot be written once the lookups are done, the
report is printed all the same, the name of the file goes to the error stream and the run ends with 1.
A sentence whose tree is missing is listed as not measured.
OUT/rows.json and OUT/report.md hold the case ids, the arm names given with --tree, the platform, the Python version,
the reason word of a `find` that named no route, and numbers. No sentence, route id or path from the measured trees
is written, so the two files can leave the machine the trees are on.
"""
import argparse
import json
import os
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
PLACE = re.compile(r'(?::[0-9]+| \(whole file\)) \[[^\]]*\](?: (.*))?$', re.S)
LOCATION = re.compile(r'(.+?)(?::[0-9]+| \(whole file\))? \[[^\]]*\](?: (.*))?$', re.S)
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*')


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


def same_path(path):
    """A relative path without `./`, doubled separators or backslashes, or None when it is not a path."""
    return posixpath.normpath(path.replace('\\', '/')) if isinstance(path, str) and path else None


def expected_place(task):
    return same_path(task['file']), task.get('symbol') or ''


def leads_to(path, expected, root=None):
    """Whether a path a manifest or an answer writes is the expected file: the same spelling, or another case of it
    that this tree's file system opens as the same file."""
    path = same_path(path)
    if path is None or path == expected:
        return path is not None
    if root is None or path.lower() != expected.lower():
        return False
    try:
        return os.path.samefile(Path(root) / path, Path(root) / expected)
    except OSError:
        return False


def names(symbol, text):
    """Whether a text holds this symbol as a whole name: not as part of a longer word or of a longer dotted name."""
    return re.search(r'(?<![\w.$])' + re.escape(symbol) + r'(?![\w.$])', text or '') is not None


def in_tree(root, expected):
    """Whether the tree holds this file under exactly this spelling, also where the file system ignores case."""
    parts = expected.split('/')
    if expected.startswith('/') or '..' in parts or ':' in parts[0]:
        return False
    here = Path(root)
    for part in parts:
        try:
            if part not in os.listdir(here):
                return False
        except OSError:
            return False
        here = here / part
    return here.is_file()


def routes_of(manifest):
    routes = manifest.get('routes') if isinstance(manifest, dict) else None
    return [route for route in routes if isinstance(route, dict)] if isinstance(routes, list) else []


def sources_of(route):
    sources = route.get('sources')
    return [source for source in sources if isinstance(source, dict)] if isinstance(sources, list) else []


def source_names(source, expected, symbol, root=None):
    """Whether a manifest source is the expected file and, when a symbol is expected, names it."""
    if not leads_to(source.get('path'), expected, root):
        return False
    return not symbol or not source.get('whole_file') and names(symbol, str(source.get('symbol') or source.get('needle') or ''))


def covering(task, manifest, root=None):
    """The routes of a manifest that have a source in the expected file naming the expected symbol."""
    expected, symbol = expected_place(task)
    return [route for route in routes_of(manifest) if any(source_names(source, expected, symbol, root) for source in sources_of(route))]


def covering_routes(task, manifest, root=None):
    """How many routes of a manifest have a source in the expected file that names the expected symbol."""
    return len(covering(task, manifest, root))


def bound_sources(manifest, item):
    """For each rule a REUSE line may stand for, the source that rule names as the helper reads it: the first source
    of the first id it is bound to, or None when the route holds no such source. The rules are those of the line's
    route that carry its id and are marked for reuse, and of these the ones with the line's statement where any has
    it. Where a rule writes its sources as one string, the helper takes the first character for the id, and so does
    this. None when the manifest holds no such rule."""
    for route in routes_of(manifest):
        rules = route.get('rules') if route.get('id') == item.get('route_id') else None
        held = [rule for rule in (rules if isinstance(rules, list) else [])
                if isinstance(rule, dict) and rule.get('id') == item.get('rule_id') and rule.get('reuse') is True
                and isinstance(rule.get('source_ids'), (list, str))]
        held = [rule for rule in held if rule.get('statement') == item.get('statement')] or held
        if held:
            return [next((source for source in sources_of(route) if [source.get('id')] == list(rule['source_ids'][:1])), None)
                    for rule in held]
    return None


def printed_names(item, expected, symbol, root=None):
    """Whether the text of a REUSE line names the expected file and symbol; used where the manifest does not hold
    the rule of the line. The helper prints the last part of a symbol, or a needle or the name it declares."""
    if not leads_to(item.get('path'), expected, root):
        return False
    printed = str(item.get('symbol') or '')
    return not symbol or names(symbol, printed) or names(symbol.rsplit('.', 1)[-1], printed)


def reuse_verdict(lines, expected, symbol, manifest, root=None):
    """Whether the REUSE lines of an answer name the expected file and symbol, and how many of them stand for a rule
    that cannot be told: (True, False or None for unknown, that number). Lines of one route, rule id and statement
    are judged together, since the helper prints one line for each rule it shows."""
    groups = {}
    for item in lines:
        key = json.dumps([item.get(part) for part in ('route_id', 'rule_id', 'statement')], sort_keys=True)
        groups.setdefault(key, []).append(item)
    hit, untold = False, 0
    for items in groups.values():
        sources = bound_sources(manifest, items[0])
        if sources is None:
            hit = hit or any(printed_names(item, expected, symbol, root) for item in items)
            continue
        naming = sum(1 for source in sources if source and source_names(source, expected, symbol, root))
        if naming and len(sources) - naming < len(items):
            hit = True
        elif naming:
            untold += len(items)
    return (True if hit else None if untold else False), untold


def located(location, paths):
    """The path and the name of one location of a brief answer. The path is the longest manifest path the location
    starts with, since a path may itself hold spaces and brackets; otherwise the shortest text before the role."""
    for path in paths:
        found = PLACE.match(location[len(path):]) if location.startswith(path) else None
        if found:
            return path, found.group(1) or ''
    found = LOCATION.match(location)
    return (found.group(1), found.group(2) or '') if found else None


def read_manifest(root):
    """The manifest as the helper reads it, or None when the tree has none that can be read."""
    try:
        manifest = json.loads((Path(root) / 'docs/wiki/routes.json').read_text(encoding='utf-8-sig'))
        return manifest if isinstance(manifest['routes'], list) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def score(task, root, code, answer, brief, manifest=None):
    """What one `query --brief --json` answer holds for a task, and how many bytes its text form `brief` would attach;
    `brief` is None when no run printed that text."""
    unknown = {'rule_hit': None, 'route_hit': None, 'same_file': None, 'elsewhere': None, 'covering_returned': None}
    try:
        found = json.loads(answer)
    except ValueError:
        found = None
    if not isinstance(found, dict) or not isinstance(found.get('matches'), list) or not isinstance(found.get('reuse'), list):
        return {**unknown, 'attach_bytes': 0, 'failed': True, 'reuse_lines': None, 'reuse_unresolved': None, 'reuse_ambiguous': None,
                'matched_routes': None}  # nothing to size
    attached = bool(found['matches'] or found['reuse'])
    result = {'attach_bytes': (None if brief is None else attach_size(brief)) if attached else 0, 'failed': False,
              'reuse_lines': len(found['reuse']), 'matched_routes': len(found['matches']),
              'reuse_unresolved': sum(1 for item in found['reuse'] if isinstance(item, dict) and item.get('warning')),
              'reuse_ambiguous': 0}
    expected, symbol = expected_place(task)
    if not in_tree(root, expected):
        return {**unknown, **result}
    manifest = read_manifest(root) if manifest is None else manifest
    rule, result['reuse_ambiguous'] = reuse_verdict([item for item in found['reuse'] if isinstance(item, dict)],
                                                    expected, symbol, manifest, root)
    if rule is None:
        return {**unknown, **result}
    paths = sorted({source['path'] for route in routes_of(manifest) for source in sources_of(route)
                    if isinstance(source.get('path'), str) and source['path']}, key=len, reverse=True)
    places = [located(location, paths) for match in found['matches'] if isinstance(match, dict)
              for location in (match['locations'] if isinstance(match.get('locations'), list) else []) if isinstance(location, str)]
    here = [place[1] for place in places if place and leads_to(place[0], expected, root)]
    route = any(not symbol or names(symbol, named) for named in here)
    same = bool(here) and not route
    matched = [match.get('id') for match in found['matches'] if isinstance(match, dict)]
    returned = sum(1 for known in covering(task, manifest, root) if known.get('id') in matched)
    return {'rule_hit': int(rule), 'route_hit': int(route), 'same_file': int(same),
            'elsewhere': int(attached and not rule and not route and not same), 'covering_returned': returned, **result}


def timing(seconds):
    """Median and maximum of the runs after the first, which only warms the file cache."""
    kept = seconds[1:]
    if not kept:
        return {'median': None, 'max': None, 'timed': 0}
    return {'median': round(statistics.median(kept), 3), 'max': round(max(kept), 3), 'timed': len(kept)}


def measure(tasks, trees, wiki, repeat=5, call=run_command):
    """Rows per tree and task, and the seconds an empty interpreter took in each round."""
    rows, measured, asked = [], [], set()
    for arm, template in trees.items():
        for task in tasks:
            root = Path(template.replace('{id}', task['id']))
            manifest = read_manifest(root) if root.is_dir() else None
            row = {'arm': arm, 'id': task['id'], 'measured': manifest is not None}
            rows.append(row)
            if manifest is None:
                continue
            place = os.path.normcase(os.path.abspath(root))
            present = in_tree(root, expected_place(task)[0])
            row.update(routes=len(manifest['routes']), covering_routes=covering_routes(task, manifest, root) if present else None)
            code, answer, seconds = call([str(wiki), 'query', '--root', str(root), '--brief', '--json', '--', task['prompt']], None)
            row.update(first_seconds=seconds, first_on_tree=place not in asked, json_bytes=lf_bytes(answer))
            asked.add(place)
            row['query'] = {'seconds': [], 'outcomes': [], 'code': None, 'bytes': None}
            row['find'] = {'seconds': [], 'outcomes': [], 'code': None, 'bytes': None, 'reason': None, 'named': False}
            measured.append((row, root, task, code, answer, manifest))
    interpreter, brief = [], {}
    for _ in range(repeat + 1):
        interpreter.append(call(['-c', 'pass'], None)[2])
        for number, (row, root, task, _, _, _) in enumerate(measured):
            for form, options in FORMS.items():
                code, text, seconds = call([str(wiki), form, '--root', str(root), *options, '--', task['prompt']], None)
                row[form]['seconds'].append(seconds)
                row[form].update(code=code, bytes=lf_bytes(text))
                if form == 'query':
                    row[form]['outcomes'].append(brief_outcome(text))
                    if row[form]['outcomes'][-1] == 'answered':
                        brief[number] = text
                else:
                    refusal = re.match(r'NOT DETERMINABLE \(([a-z_]+)\)', text)
                    row[form].update(reason=refusal.group(1) if refusal else None, named=text.startswith('OWNER '))
                    row[form]['outcomes'].append('named' if row[form]['named'] else row[form]['reason'] or 'failed')
    for number, (row, root, task, code, answer, manifest) in enumerate(measured):
        row.update(score(task, root, code, answer, brief.get(number), manifest))
    return {'repeat': repeat, 'platform': sys.platform, 'python': '.'.join(map(str, sys.version_info[:3])),
            'interpreter': interpreter, 'rows': rows}


def brief_outcome(text):
    """Whether one `query --brief` run printed an answer: the helper prints an error as a JSON object or prints nothing."""
    return 'answered' if text.strip() and not text.lstrip().startswith('{') else 'failed'


def middle(values):
    value = statistics.median(values)
    return int(value) if float(value).is_integer() else value


def find_state(found):
    """What the runs of one `find` did, and the reason word of a refusal: a run failed, a run was refused before it
    looked, or every run looked and the last one named a route or named none."""
    outcomes = found['outcomes']
    refusals = [outcome for outcome in outcomes if outcome not in ('named', 'failed') and outcome not in UNDECIDED]
    if 'failed' in outcomes:
        return 'failed', None
    if refusals:
        return 'refused', refusals[0]
    return ('named' if outcomes[-1] == 'named' else 'undetermined'), None


def summary(result, line=LINE):
    arms = {}
    for row in result['rows']:
        arm = arms.setdefault(row['arm'], {
            'cases': 0, 'not_measured': [], 'routes': [], 'failed': 0, 'answered': 0, 'attached': 0, 'unsized': 0, 'unjudged': 0,
            'rule_hits': [0, 0], 'route_hits': [0, 0], 'same_file': [0, 0], 'elsewhere': [0, 0],
            'misses': {'uncovered': 0, 'covered': 0, 'returned': 0}, 'reuse_lines': {'sentences': 0, 'lines': 0, 'unresolved': 0, 'ambiguous': 0},
            'sizes': [],
            'first': [], 'once': {'query': [], 'find': []},
            'query': {'medians': {}, 'maxima': {}, 'left_out': {}, 'over_line': 0, 'above': []},
            'find': {'medians': {}, 'maxima': {}, 'left_out': {}, 'over_line': 0, 'above': [], 'named': 0, 'undetermined': 0,
                     'refused': {}, 'failed': 0}})
        if not row['measured']:
            arm['not_measured'].append(row['id'])
            continue
        arm['cases'] += 1
        arm['routes'].append(row['routes'])
        arm['failed'] += row['failed']
        arm['answered'] += not row['failed']
        if row['attach_bytes'] is None or row['attach_bytes']:
            arm['attached'] += 1
            arm['unjudged'] += row['rule_hit'] is None
            if row['attach_bytes'] is None:
                arm['unsized'] += 1
            else:
                arm['sizes'].append(row['attach_bytes'])
        for key, kind in (('rule_hits', 'rule_hit'), ('route_hits', 'route_hit'), ('same_file', 'same_file'), ('elsewhere', 'elsewhere')):
            if row[kind] is not None:
                arm[key][0] += row[kind]
                arm[key][1] += 1
        if row['rule_hit'] == 0 and row['route_hit'] == 0:
            arm['misses']['uncovered' if not row['covering_routes'] else 'returned' if row['covering_returned'] else 'covered'] += 1
        if row['reuse_lines']:
            arm['reuse_lines']['sentences'] += 1
            arm['reuse_lines']['lines'] += row['reuse_lines']
            arm['reuse_lines']['unresolved'] += row['reuse_unresolved']
            arm['reuse_lines']['ambiguous'] += row['reuse_ambiguous']
        state, reason = find_state(row['find'])
        if state == 'refused':
            arm['find']['refused'][reason] = arm['find']['refused'].get(reason, 0) + 1
        else:
            arm['find'][state] += 1
        asked = 'failed' if row['failed'] or 'failed' in row['query']['outcomes'] else None
        for form, left_out in (('query', asked), ('find', state if state in ('refused', 'failed') else None)):
            runs = row[form]['seconds']
            took = {'median': None, 'max': None} if left_out else timing(runs)
            arm[form]['medians'][row['id']] = took['median']
            arm[form]['maxima'][row['id']] = took['max']
            arm[form]['left_out'][row['id']] = left_out
            if took['median'] is not None and statistics.median(runs[1:]) > line:
                arm[form]['over_line'] += 1
                arm[form]['above'].append(row['id'])
        if row['first_on_tree'] and not row['failed']:
            arm['first'].append(row['first_seconds'])
        if not row['failed']:
            arm['once']['query'].append(row['first_seconds'])
        if row['find']['outcomes'][0] == 'named' or row['find']['outcomes'][0] in UNDECIDED:
            arm['once']['find'].append(row['find']['seconds'][0])
    for arm in arms.values():
        arm['routes'] = [min(arm['routes']), max(arm['routes'])] if arm['routes'] else None
        sizes, first = arm.pop('sizes'), arm.pop('first')
        arm['attach_bytes'] = {'median': middle(sizes), 'max': max(sizes)} if sizes else None
        arm['query'].update(first_slowest=round(max(first), 3) if first else None, first_trees=len(first))
        once = arm.pop('once')
        for form in FORMS:
            arm[form].update(once_slowest=round(max(once[form]), 3) if once[form] else None, once_count=len(once[form]),
                             once_over=sum(1 for seconds in once[form] if seconds > line))
            medians = [value for value in arm[form]['medians'].values() if value is not None]
            arm[form].update(counted=len(medians), slowest=max(medians) if medians else None)
    return {'repeat': result['repeat'], 'platform': result['platform'], 'python': result['python'], 'line': line,
            'interpreter': timing(result['interpreter']), 'arms': arms}


def report(found):
    line = f"{found['line']:g} second" + ('' if found['line'] == 1 else 's')
    lines = ['# One lookup per requirement sentence', '',
             f"Platform {found['platform']}, Python {found['python']}; each form {found['repeat'] + 1} times, the first run "
             f'left out of the median and the slowest run. A number of seconds followed by * is above {line}.',
             f"interpreter start: median {found['interpreter']['median']} s", '']
    for name, arm in found['arms'].items():
        routes = arm['routes']
        span = '' if routes is None else f', {routes[0]} routes' if routes[0] == routes[1] else f', {routes[0]} to {routes[1]} routes'
        lines += [f'## {name}', '', f"{arm['cases']} sentences measured{span}"
                  + (f"; not measured: {', '.join(arm['not_measured'])}" if arm['not_measured'] else ''), '']
        if not arm['cases']:
            continue
        for form in FORMS:
            took = arm[form]
            timed = (f"slowest median {took['slowest']}{'*' if took['over_line'] else ''} s; "
                     f"{took['over_line']} of {took['counted']} sentences above {line}"
                     if took['counted'] else '0 sentences timed')
            first = f"; slowest first lookup on a tree {took['first_slowest']} s, of {took['first_trees']} trees" if took.get('first_trees') else ''
            gone = sum(1 for word in took['left_out'].values() if word) if form == 'query' else 0
            lines.append(f"- `{form}`: {timed}{first}"
                         + (f'; {gone} sentences not timed because the single lookup or a run failed' if gone else ''))
        singles = [f"`{label}` slowest {arm[form]['once_slowest']}{'*' if arm[form]['once_over'] else ''} s, "
                   f"{arm[form]['once_over']} of {arm[form]['once_count']} above {line}"
                   for form, label in (('query', 'query --brief --json'), ('find', 'find')) if arm[form]['once_count']]
        if singles:
            lines.append('- single lookups: ' + '; '.join(singles))
        looked, refused = arm['find'], arm['find']['refused']
        detail = ' (' + ', '.join(f'{reason} {count}' for reason, count in sorted(refused.items())) + ')' if refused else ''
        lines.append(f"- `find` of {arm['cases']}: named 1 route for {looked['named']}, gave no single route for "
                     f"{looked['undetermined']}, refused {sum(refused.values())}{detail}, failed {looked['failed']}")
        kinds = (('rule hits', 'rule_hits'), ('route hits', 'route_hits'), ('same file only', 'same_file'), ('attached elsewhere', 'elsewhere'))
        size, misses = arm['attach_bytes'], arm['misses']
        lines += ['- ' + '; '.join(f'{label} {arm[key][0]} of {arm[key][1]} known' for label, key in kinds)
                  + f"; attached but not judged {arm['unjudged']}; failed lookups {arm['failed']}",
                  f"- of {sum(misses.values())} known misses: {misses['uncovered']} with no route for the function "
                  f"in the manifest, {misses['covered']} with such a route that was not returned, "
                  f"{misses['returned']} with such a route returned without that place",
                  f"- something to attach for {arm['attached']} of {arm['answered']} answered"
                  + (f": median {size['median']} bytes, largest {size['max']}" if size else '')
                  + (f"; size unknown for {arm['unsized']}" if arm['unsized'] else ''),
                  f"- REUSE lines: {arm['reuse_lines']['lines']} in {arm['reuse_lines']['sentences']} sentences; "
                  f"{arm['reuse_lines']['unresolved']} marked unresolved by the helper; "
                  f"{arm['reuse_lines']['ambiguous']} whose rule cannot be told among several of one id", '',
                  '| case | `query --brief` median s | slowest run s | `find` median s | slowest run s |',
                  '| --- | --- | --- | --- | --- |']
        for case in arm['query']['medians']:
            cells = []
            for form in FORMS:
                word = arm[form]['left_out'][case]
                star = '*' if case in arm[form]['above'] else ''
                cells += [word, word] if word else [f"{arm[form]['medians'][case]}{star}", str(arm[form]['maxima'][case])]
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
        if not NAME.fullmatch(task['id']):
            return None, f'a case id is letters, digits, dot, dash and underscore: {task["id"]!r}'
        if any('\x00' in task.get(key, '') for key in ('prompt', 'file', 'symbol')):
            return None, f'a question holds no NUL character: {task["id"]}'
    ids = [task['id'] for task in tasks]
    twice = sorted({case for case in ids if ids.count(case) > 1})
    return (None, f'case ids are used once: {", ".join(twice)}') if twice else (tasks, None)


def opened(path):
    """A file of the output place, open for writing as the run writes it: an earlier one in place and not yet
    emptied, a new one only where no file of that name is there."""
    flags = os.O_WRONLY | getattr(os, 'O_BINARY', 0) | (0 if path.exists() else os.O_CREAT | os.O_EXCL)
    return os.fdopen(os.open(path, flags), 'wb')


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
    if args.repeat < 1 or any(len(pair) != 2 or not pair[1] or not NAME.fullmatch(pair[0]) for pair in pairs):
        parser.error('--repeat is at least 1 and each --tree is ARM=DIR, the arm in letters, digits, dot, dash and underscore')
    if len({arm for arm, _ in pairs}) != len(pairs):
        parser.error('each arm is named once')
    if not args.wiki.is_file():
        parser.error(f'no helper at {args.wiki}')
    tasks, problem = questions(args.questions)
    if problem:
        parser.error(problem)
    try:
        args.out.mkdir(parents=True, exist_ok=True)
    except OSError:
        parser.error(f'the output place cannot be made: {args.out}')
    for name in ('rows.json', 'report.md'):
        try:
            new = not (args.out / name).exists()
            opened(args.out / name).close()
        except OSError:
            parser.error(f'{name} in the output place cannot be written: {args.out}')
        try:
            if new:
                (args.out / name).unlink()
        except OSError:
            pass  # the empty file stays and is written over at the end
    result = measure(tasks, dict(pairs), args.wiki.resolve(), repeat=args.repeat)
    text = report(summary(result))
    written = True
    for name, content in (('rows.json', json.dumps(result, indent=1)), ('report.md', text)):
        try:
            with opened(args.out / name) as handle:
                handle.truncate()
                handle.write((content + '\n').encode('utf-8'))
        except OSError as error:
            written = False
            print(f'{name} could not be written to the output place: {type(error).__name__}', file=sys.stderr)
    print(text)
    return 0 if written and any(row['measured'] and not row['failed'] for row in result['rows']) else 1


if __name__ == '__main__':
    sys.exit(main())
