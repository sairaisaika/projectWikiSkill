#!/usr/bin/env python3
"""Given a bare feature request for something the project already has, does the agent reuse it or build another?

Several copies of one project differ only in documentation and entry cue. Each question is a short request in a
product owner's words ("add X to screen Y") for a piece that already exists as a shared implementation. A real
headless Claude Code session works on a throwaway copy with editing allowed. Afterwards the copy is compared with
the original and discarded. Nothing is judged by a model: reuse is read from the added lines.

  reuse_edit_trial.py run BASE OUT --questions FILE --arms a,b,c [--model MODEL] [--jobs N] [--only ARM:ID] [--rep K]
  reuse_edit_trial.py score OUT --questions FILE --arms a,b,c [--rows]

BASE holds one sub-directory per arm, or for a historical replay ARM/ID per question. FILE is a JSON array; only objects with "kind": "reuse" are used:
  {"id", "kind": "reuse", "prompt", "file", "symbol", "target", "items": [{"file", "symbol"}, ...]}
`file`/`symbol` name the existing implementation, `target` the file where the change belongs. `run` needs the
`claude` command on the path, signed in, and spends usage on that account.

Per session the scorer reports:
  reused             the existing symbol's name appears in a line the session added (an import, a call or a mention;
                     a reuse that adds no line with that name is missed)
  target_touched     a file at the target path, or below it when the target is a folder, was changed or created
                     (a deletion alone does not count)
  new_declarations   added lines that start an exported TypeScript/JavaScript function, const or class
  new_files, added_lines, companions_used, shell_calls, wiki_calls, timed_out, tokens and cost.
A symbolic link in the copied tree that points outside the copy is removed before the session starts, and the
scorer never reads through a link. This is not a sandbox: a session allowed to run shell commands can reach other
paths on its own, so run trials on a disposable host or account.
"""
import concurrent.futures
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ALLOWED = ['Read', 'Grep', 'Glob', 'Edit', 'Write', 'MultiEdit', 'Bash(python3 *)', 'Bash(python *)']
DISALLOWED = ['NotebookEdit', 'Agent', 'Task', 'Skill']
SKIP = {'.git', 'node_modules'}
TIMEOUT = 2400
DECLARES = re.compile(r'^\s*export\s+(?:default\s+)?(?:async\s+)?(?:function|const|class)\s+\w')


def option(rest, name, default=None):
    return rest[rest.index(name) + 1] if name in rest else default


def changes(base, work):
    """Files the session created or changed, with the lines it added."""
    result = {'new': [], 'changed': [], 'added': []}
    for folder, directories, files in os.walk(work):
        directories[:] = [d for d in directories if d not in SKIP]
        for name in files:
            path = Path(folder) / name
            if path.is_symlink():
                continue  # never read through a link, including one a session created
            relative = path.relative_to(work).as_posix()
            original = base / relative
            try:
                after = path.read_bytes()
            except OSError:
                continue
            if not original.is_file():
                result['new'].append(relative)
                before = b''
            else:
                before = original.read_bytes()
                if before == after:
                    continue
                result['changed'].append(relative)
            old = before.decode('utf-8', errors='replace').splitlines()
            new = after.decode('utf-8', errors='replace').splitlines()
            result['added'].extend({'file': relative, 'line': line[1:]} for line in difflib.unified_diff(old, new, lineterm='', n=0)
                                   if line.startswith('+') and not line.startswith('+++'))
    return result


def contain_links(work):
    """Remove every symbolic link whose resolved target, following the whole chain, lies outside the copy.

    This keeps the tree a session is given from pointing outside it. It is not a sandbox: a session that may run
    shell commands can reach other paths on its own.
    """
    top = work.resolve()
    for folder, directories, files in os.walk(work):
        for name in directories + files:
            path = Path(folder) / name
            if path.is_symlink():
                try:
                    inside = path.resolve().is_relative_to(top)
                except (OSError, RuntimeError):
                    inside = False
                if not inside:
                    path.unlink()


def source_dir(base, arm, task):
    """A replay keeps one tree per question under ARM/ID; otherwise all questions share ARM."""
    per_task = base / arm / task['id']
    return per_task if per_task.is_dir() else base / arm


def run_one(base, out, arm, task, model, rep):
    work = out / 'work' / f'{arm}__{task["id"]}__r{rep}'
    stem = out / f'{arm}__{task["id"]}__r{rep}'
    if Path(f'{stem}.changes.json').is_file():
        return arm, task['id'], rep, 'already done', 0
    if work.exists():
        shutil.rmtree(work)
    source = source_dir(base, arm, task)
    shutil.copytree(source, work, symlinks=True)
    contain_links(work)
    command = ['claude', '-p', task['prompt'], '--model', model, '--output-format', 'stream-json', '--verbose',
               '--allowedTools', *ALLOWED, '--disallowedTools', *DISALLOWED]
    started = time.monotonic()
    with Path(f'{stem}.jsonl').open('w', encoding='utf-8') as handle:
        try:
            done = subprocess.run(command, cwd=work, stdout=handle, stderr=subprocess.PIPE, text=True,
                                  stdin=subprocess.DEVNULL, encoding='utf-8', errors='replace', timeout=TIMEOUT)
            code = done.returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
    record = changes(source, work)
    record['timed_out'] = code == 'timeout'
    Path(f'{stem}.changes.json').write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
    shutil.rmtree(work)
    return arm, task['id'], rep, code, round(time.monotonic() - started, 1)


def read_session(stem, task):
    tools, wiki_calls, usage, cost, duration, before_edit = [], 0, {}, None, None, None
    for line in Path(f'{stem}.jsonl').read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        content = event.get('message', {}).get('content') if isinstance(event.get('message'), dict) else None
        for block in content if isinstance(content, list) else []:
            if event.get('type') == 'assistant' and block.get('type') == 'tool_use':
                name = block.get('name')
                if name in ('Edit', 'Write', 'MultiEdit') and before_edit is None:
                    before_edit = sum(tool in ('Read', 'Grep', 'Glob') for tool in tools) + wiki_calls
                tools.append(name)
                wiki_calls += name == 'Bash' and 'wiki.py' in json.dumps(block.get('input', {}))
        if event.get('type') == 'result':
            usage, cost, duration = event.get('usage') or {}, event.get('total_cost_usd'), event.get('duration_ms')
    change = json.loads(Path(f'{stem}.changes.json').read_text(encoding='utf-8'))
    added = '\n'.join(row['line'] for row in change['added'])
    items = task.get('items') or []
    fresh = sum(usage.get(key, 0) or 0 for key in ('input_tokens', 'output_tokens', 'cache_creation_input_tokens'))
    return {'task': task['id'], 'source': task.get('source'), 'timed_out': change.get('timed_out', False),
            'edited': bool(change['new'] or change['changed']),
            'reused': task['symbol'] in added,
            'target_touched': any(name == task.get('target') or name.startswith(str(task.get('target')).rstrip('/') + '/')
                                  for name in change['changed'] + change['new']),
            'new_declarations': sum(bool(DECLARES.match(row['line'])) for row in change['added']),
            'new_files': len(change['new']), 'changed_files': len(change['changed']),
            'added_lines': len(change['added']), 'companions': len(items),
            'companions_used': sum(item['symbol'] in added for item in items),
            'lookups_before_first_edit': before_edit, 'wiki_calls': wiki_calls, 'tool_calls': len(tools),
            'shell_calls': sum(name == 'Bash' for name in tools) - wiki_calls,
            'tokens': fresh + (usage.get('cache_read_input_tokens', 0) or 0), 'tokens_without_cache_reads': fresh,
            'cost': cost, 'seconds': round(duration / 1000, 1) if duration else None}


def score(out, tasks, arms, show_rows):
    rows = []
    for task in tasks:
        for arm in arms:
            for path in sorted(out.glob(f'{arm}__{task["id"]}__r*.jsonl')):
                rows.append(dict(read_session(str(path)[:-len('.jsonl')], task), arm=arm))
    if show_rows:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False))
    print('arm        runs timeout edited reused target new_files/run added_lines/run shell/run wiki/run tokens/run cost/run sec/run')
    for arm in arms:
        mine = [row for row in rows if row['arm'] == arm]
        if not mine:
            continue
        n = len(mine)
        mean = lambda key: sum(row[key] or 0 for row in mine) / n  # noqa: E731
        print(f'{arm:10} {n:4} {sum(r["timed_out"] for r in mine):7} {sum(r["edited"] for r in mine):6} {sum(r["reused"] for r in mine):6} '
              f'{sum(r["target_touched"] for r in mine):6} {mean("new_files"):13.1f} {mean("added_lines"):15.1f} '
              f'{mean("shell_calls"):9.1f} {mean("wiki_calls"):8.1f} {mean("tokens"):10.0f} '
              f'{mean("cost"):8.3f} {mean("seconds"):7.1f}')


def main(argv):
    if len(argv) >= 3 and argv[0] in ('run', 'score'):
        rest = argv[2:] if argv[0] == 'score' else argv[3:]
        tasks = [task for task in json.loads(Path(option(rest, '--questions')).read_text(encoding='utf-8'))
                 if task.get('kind') == 'reuse']
        arms = option(rest, '--arms').split(',')
        if argv[0] == 'score':
            score(Path(argv[1]), tasks, arms, '--rows' in rest)
            return 0
        base, out = Path(argv[1]), Path(argv[2])
        only, model = option(rest, '--only'), option(rest, '--model', 'sonnet')
        jobs, rep = int(option(rest, '--jobs', '3')), option(rest, '--rep', '1')
        out.mkdir(parents=True, exist_ok=True)
        pairs = [(arm, task) for task in tasks for arm in arms if only is None or only == f'{arm}:{task["id"]}']
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            for result in pool.map(lambda pair: run_one(base, out, pair[0], pair[1], model, rep), pairs):
                print(*result, flush=True)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
