#!/usr/bin/env python3
"""Does an agent use the project wiki, and what changes that? A repeatable trial.

Three checkouts of one repository differ only in how an agent is pointed at the wiki:

  description   no AGENTS.md or CLAUDE.md; the installed skill's description is the only cue
  agents        the repository's own AGENTS.md and CLAUDE.md
  hook          no AGENTS.md or CLAUDE.md; a UserPromptSubmit hook prints HOOK_TEXT

Prepare a base directory with those three sub-directories yourself: clone the repository three times at the
same commit, delete AGENTS.md and CLAUDE.md in `description` and `hook`, and in `hook` add
`.claude/settings.json` with a UserPromptSubmit command hook that prints HOOK_TEXT (`print-hook` writes the
text to stdout). Then:

  entry_style_trial.py run BASE OUT [--model MODEL] [--jobs N] [--only ARM:TASK]
  entry_style_trial.py score OUT [--rows]

`run` starts one real headless Claude Code session per question and arm and stores its event stream. It needs
the `claude` command on the path, signed in, and spends usage on that account. `score` reads the stored streams. Nothing is judged by a model: use of the wiki is
read from the recorded tool calls and correctness from fixed substrings of the final answer.
"""
import concurrent.futures
import json
import subprocess
import sys
import time
from pathlib import Path

HOOK_TEXT = ('Before answering: decide YES or NO whether this request is about where something lives in this '
             'project, which rule or check governs it, or about changing a file here. If YES, first run '
             '`python project-wiki/scripts/wiki.py find --root . "<the question>"` or '
             '`python project-wiki/scripts/wiki.py context --root . --file PATH`, then read what it points to. '
             'If NO, proceed normally.')
SUFFIX = ' Do not modify any file. Answer briefly with exact names.'
ARMS = ['description', 'agents', 'hook']
ALLOWED = ['Read', 'Grep', 'Glob', 'Bash(python *)', 'Bash(python3 *)', 'Skill']
DISALLOWED = ['Edit', 'Write', 'NotebookEdit', 'Agent', 'Task']
# Correct: the final answer contains every string in `all` and at least one in `any`, ignoring case.
TASKS = [
    {'id': 't1-missing-or-outside',
     'prompt': 'In this repository, where is it decided whether a path cited in a wiki page is reported as missing '
               'or only counted as outside the project? Give the file and the function.',
     'all': ['adoption.py'], 'any': ['Resolver', 'def path', '`path`', 'path()']},
    {'id': 't2-index-writer',
     'prompt': 'Which single function writes the generated route index files, and which command calls it?',
     'all': ['run_build'], 'any': ['build']},
    {'id': 't3-history-length',
     'prompt': 'I want to change how long a commit description can be when file history is shown for a file. '
               'Which file and function do I edit, and which test file covers it?',
     'all': ['wiki.py', 'test_file_history'], 'any': ['history_entry', 'quoted_author_text', 'file_history']},
    {'id': 't4-gate-error',
     'prompt': 'What happens to an edit when the optional pre-edit wiki gate itself fails with an error, '
               'and where is that implemented?',
     'all': ['edit_gate.py'], 'any': ['allow', 'pass', 'exit 0', 'exits 0', 'not block', 'proceed']},
    {'id': 't5-before-push',
     'prompt': 'I edited the section of docs/wiki/architecture.md that describes the wiki helper. '
               'What do I have to do before pushing so that CI does not block the pull request?',
     'all': ['review'], 'any': ['--revision', 'receipt']},
    {'id': 't6-rule-of-run-check',
     'prompt': 'Which wiki rule would be affected if I change the function run_check, and where is that rule stated?',
     'all': ['stale-fails-no-repair'], 'any': ['routes.json', 'architecture.md']},
]


def run_one(base, out, arm, task, model):
    command = ['claude', '-p', task['prompt'] + SUFFIX, '--model', model, '--output-format', 'stream-json',
               '--verbose', '--allowedTools', *ALLOWED, '--disallowedTools', *DISALLOWED]
    started = time.monotonic()
    with (out / f'{arm}__{task["id"]}.jsonl').open('w', encoding='utf-8') as handle:
        done = subprocess.run(command, cwd=base / arm, stdout=handle, stderr=subprocess.PIPE, text=True,
                              stdin=subprocess.DEVNULL, encoding='utf-8', errors='replace', timeout=900)
    return arm, task['id'], done.returncode, round(time.monotonic() - started, 1)


def run(base, out, model, jobs, only):
    out.mkdir(parents=True, exist_ok=True)
    pairs = [(arm, task) for task in TASKS for arm in ARMS if only is None or only == f'{arm}:{task["id"]}']
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        for result in pool.map(lambda pair: run_one(base, out, pair[0], pair[1], model), pairs):
            print(*result, flush=True)


def read_session(path, task):
    tools, wiki_calls, skill, first_wiki, final, usage, cost = [], 0, False, None, '', {}, None
    opened, output_chars, missing_command = set(), 0, 0
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        content = event.get('message', {}).get('content') if isinstance(event.get('message'), dict) else None
        for block in content if isinstance(content, list) else []:
            if event.get('type') == 'assistant' and block.get('type') == 'tool_use':
                name, text = block.get('name'), json.dumps(block.get('input', {}))
                tools.append(name)
                if name == 'Read':
                    opened.add(block.get('input', {}).get('file_path'))
                if (name == 'Bash' and 'wiki.py' in text) or (name == 'Skill' and 'project-wiki' in text):
                    wiki_calls += name == 'Bash'
                    skill = skill or name == 'Skill'
                    first_wiki = first_wiki or len(tools)
            if event.get('type') == 'user' and block.get('type') == 'tool_result':
                text = json.dumps(block.get('content'), ensure_ascii=False)
                output_chars += len(text)
                missing_command += bool(block.get('is_error')) and 'not found' in text
        if event.get('type') == 'result':
            final, usage, cost = event.get('result') or '', event.get('usage') or {}, event.get('total_cost_usd')
    low = final.lower()
    return {'task': task['id'], 'used_wiki': bool(wiki_calls or skill), 'through_skill': skill,
            'wiki_first_at': first_wiki, 'tool_calls': len(tools),
            'reads': sum(name in ('Read', 'Grep', 'Glob') for name in tools), 'files_opened': len(opened),
            'tool_output_chars': output_chars, 'command_not_found': missing_command,
            'correct': all(w.lower() in low for w in task['all']) and any(w.lower() in low for w in task['any']),
            'tokens': sum(usage.get(key, 0) or 0 for key in (
                'input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')),
            'cost': cost}


def score(out, show_rows):
    rows = [dict(read_session(path, task), arm=arm) for task in TASKS for arm in ARMS
            for path in [out / f'{arm}__{task["id"]}.jsonl'] if path.is_file()]
    if show_rows:
        for row in rows:
            print(json.dumps(row))
    print('arm          runs used_wiki wiki_first correct reads/run tools/run output_chars/run tokens/run cost/run')
    for arm in ARMS:
        mine = [row for row in rows if row['arm'] == arm]
        if mine:
            n = len(mine)
            mean = lambda key: sum(row[key] or 0 for row in mine) / n  # noqa: E731
            print(f'{arm:12} {n:4} {sum(r["used_wiki"] for r in mine):9} {sum(r["wiki_first_at"] == 1 for r in mine):10} '
                  f'{sum(r["correct"] for r in mine):7} {mean("reads"):9.1f} {mean("tool_calls"):9.1f} '
                  f'{mean("tool_output_chars"):16.0f} {mean("tokens"):10.0f} {mean("cost"):8.3f}')


def main(argv):
    if len(argv) >= 1 and argv[0] == 'print-hook':
        print(HOOK_TEXT)
        return 0
    if len(argv) >= 3 and argv[0] == 'run':
        rest = argv[3:]
        option = lambda name, default: rest[rest.index(name) + 1] if name in rest else default  # noqa: E731
        run(Path(argv[1]), Path(argv[2]), option('--model', 'sonnet'), int(option('--jobs', '3')), option('--only', None))
        return 0
    if len(argv) >= 2 and argv[0] == 'score':
        score(Path(argv[1]), '--rows' in argv)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
