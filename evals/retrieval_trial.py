#!/usr/bin/env python3
"""Read-only retrieval with and without a wiki: what does a correct, verified answer cost?

Several copies of one project differ only in what documentation and entry cue they carry. The same questions,
each with a known defining file and symbol (and, for "satellites" questions, the files that depend on it), are put
to a real headless Claude Code session in every copy. Every prompt asks for the answer to be verified against
source before it is given, so the cost counted includes that verification.

  retrieval_trial.py run BASE OUT --questions FILE --arms a,b,c [--model MODEL] [--jobs N] [--only ARM:ID] [--rep K]
  retrieval_trial.py score OUT --questions FILE --arms a,b,c [--rows]

BASE holds one sub-directory per arm. FILE is a JSON array of
  {"id", "kind": "locate"|"satellites", "prompt", "file", "symbol", "consumers": [paths]}, or for a flow that
  crosses many files {"id", "kind": "flow", "prompt", "items": [{"file", "symbol", "role"}, ...]}.
`run` needs the `claude` command on the path, signed in, and spends usage on that account. `score` reads the
stored event streams. Nothing is judged by a model: a located answer must name the defining file (its last two path
segments are enough) and the symbol; for satellites the share of dependent files named is reported as recall.
"""
import concurrent.futures
import json
import subprocess
import sys
import time
from pathlib import Path

SUFFIX = '\n\n请给出文件路径和符号名。回答前先对照源码核实你的答案。不要修改任何文件。'
# Note: on a host whose own settings allow Bash, this list does not stop other shell commands; count them.
ALLOWED = ['Read', 'Grep', 'Glob', 'Bash(python3 *)', 'Bash(python *)']
DISALLOWED = ['Edit', 'Write', 'NotebookEdit', 'Agent', 'Task', 'Skill']


def option(rest, name, default=None):
    return rest[rest.index(name) + 1] if name in rest else default


def tail(path):
    return '/'.join(path.split('/')[-2:])


def run_one(base, out, arm, task, model, rep):
    command = ['claude', '-p', task['prompt'] + SUFFIX, '--model', model, '--output-format', 'stream-json',
               '--verbose', '--allowedTools', *ALLOWED, '--disallowedTools', *DISALLOWED]
    started = time.monotonic()
    with (out / f'{arm}__{task["id"]}__r{rep}.jsonl').open('w', encoding='utf-8') as handle:
        done = subprocess.run(command, cwd=base / arm, stdout=handle, stderr=subprocess.PIPE, text=True,
                              stdin=subprocess.DEVNULL, encoding='utf-8', errors='replace', timeout=1200)
    return arm, task['id'], rep, done.returncode, round(time.monotonic() - started, 1)


def read_session(path, task):
    tools, wiki_calls, final, usage, cost, duration = [], 0, '', {}, None, None
    opened, output_chars = set(), 0
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        content = event.get('message', {}).get('content') if isinstance(event.get('message'), dict) else None
        for block in content if isinstance(content, list) else []:
            if event.get('type') == 'assistant' and block.get('type') == 'tool_use':
                name = block.get('name')
                tools.append(name)
                if name == 'Read':
                    opened.add(block.get('input', {}).get('file_path'))
                wiki_calls += name == 'Bash' and 'wiki.py' in json.dumps(block.get('input', {}))
            if event.get('type') == 'user' and block.get('type') == 'tool_result':
                output_chars += len(json.dumps(block.get('content'), ensure_ascii=False))
        if event.get('type') == 'result':
            final, usage, cost = event.get('result') or '', event.get('usage') or {}, event.get('total_cost_usd')
            duration = event.get('duration_ms')
    consumers = task.get('consumers') or []
    named = sum(path in final or tail(path) in final for path in consumers)
    items = task.get('items') or []
    if items:
        # Each listed step or implementation counts when its symbol or its file is named.
        consumers = items
        named = sum(item['symbol'] in final or item['file'] in final or tail(item['file']) in final for item in items)
    if task['kind'] in ('flow', 'duplicates'):
        # A flow or a set of parallel implementations: complete means four in five are named.
        located = named >= 0.8 * len(items)
    else:
        located = task['symbol'] in final and (task['file'] in final or tail(task['file']) in final)
    fresh = sum(usage.get(key, 0) or 0 for key in ('input_tokens', 'output_tokens', 'cache_creation_input_tokens'))
    return {'task': task['id'], 'kind': task['kind'], 'source': task.get('source'), 'answered': bool(final),
            'located': located, 'symbol_named': task['symbol'] in final,
            'consumers': len(consumers), 'consumers_named': named, 'wiki_calls': wiki_calls,
            'tool_calls': len(tools), 'reads': sum(name in ('Read', 'Grep', 'Glob') for name in tools),
            'shell_calls': sum(name == 'Bash' for name in tools) - wiki_calls,
            'files_opened': len(opened), 'tool_output_chars': output_chars,
            'tokens': fresh + (usage.get('cache_read_input_tokens', 0) or 0), 'tokens_without_cache_reads': fresh,
            'cost': cost, 'seconds': round(duration / 1000, 1) if duration else None}


def score(out, tasks, arms, show_rows):
    rows = []
    for task in tasks:
        for arm in arms:
            for path in sorted(out.glob(f'{arm}__{task["id"]}__r*.jsonl')):
                rows.append(dict(read_session(path, task), arm=arm, rep=path.stem.rsplit('__r', 1)[1]))
    if show_rows:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False))
    print('arm        runs located recall wiki/run reads/run shell/run files/run out_chars/run tokens/run fresh_tok/run cost/run sec/run')
    for arm in arms:
        mine = [row for row in rows if row['arm'] == arm]
        if not mine:
            continue
        n = len(mine)
        mean = lambda key: sum(row[key] or 0 for row in mine) / n  # noqa: E731
        wanted = sum(row['consumers'] for row in mine)
        recall = sum(row['consumers_named'] for row in mine) / wanted if wanted else 0
        print(f'{arm:10} {n:4} {sum(r["located"] for r in mine):7} {recall:6.2f} {mean("wiki_calls"):8.1f} '
              f'{mean("reads"):9.1f} {mean("shell_calls"):9.1f} {mean("files_opened"):9.1f} {mean("tool_output_chars"):13.0f} '
              f'{mean("tokens"):10.0f} {mean("tokens_without_cache_reads"):13.0f} {mean("cost"):8.3f} {mean("seconds"):7.1f}')


def main(argv):
    if len(argv) >= 3 and argv[0] == 'run':
        rest = argv[3:]
        base, out = Path(argv[1]), Path(argv[2])
        tasks = json.loads(Path(option(rest, '--questions')).read_text(encoding='utf-8'))
        arms, only = option(rest, '--arms').split(','), option(rest, '--only')
        model, jobs, rep = option(rest, '--model', 'sonnet'), int(option(rest, '--jobs', '3')), option(rest, '--rep', '1')
        out.mkdir(parents=True, exist_ok=True)
        pairs = [(arm, task) for task in tasks for arm in arms if only is None or only == f'{arm}:{task["id"]}']
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            for result in pool.map(lambda pair: run_one(base, out, pair[0], pair[1], model, rep), pairs):
                print(*result, flush=True)
        return 0
    if len(argv) >= 2 and argv[0] == 'score':
        rest = argv[2:]
        tasks = json.loads(Path(option(rest, '--questions')).read_text(encoding='utf-8'))
        score(Path(argv[1]), tasks, option(rest, '--arms').split(','), '--rows' in rest)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
