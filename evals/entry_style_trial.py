#!/usr/bin/env python3
"""Does an agent use the project wiki, and what changes that? A repeatable trial.

Three checkouts of one repository differ only in how an agent is pointed at the wiki:

  description   no AGENTS.md or CLAUDE.md; the installed skill's description is the only cue
  agents        the repository's own AGENTS.md and CLAUDE.md
  hook          no AGENTS.md or CLAUDE.md; a UserPromptSubmit hook prints HOOK_TEXT

Two more compare two versions of the skill's text, and run only when `--arms skill-before,skill-after` names them:

  skill-before  no AGENTS.md or CLAUDE.md; `.claude/skills/project-wiki` holds the earlier copy of the skill
  skill-after   the same with the later copy. Both load project settings only, so an installed copy takes no part

Prepare a base directory with those three sub-directories yourself: clone the repository three times at the
same commit, delete AGENTS.md and CLAUDE.md in `description` and `hook`, and in `hook` add
`.claude/settings.json` with a UserPromptSubmit command hook that prints HOOK_TEXT (`print-hook` writes the
text to stdout). Then:

  entry_style_trial.py run BASE OUT [--model MODEL] [--jobs N] [--only ARM:TASK] [--arms A,B] [--set NAME]
                                    [--repeat N]
  entry_style_trial.py score OUT [--rows] [--set NAME]

Either command takes `--questions FILE` instead of `--set`: a JSON list of questions kept outside this repository,
for a private project. A question there may give `groups` instead of `all` and `any`: a list of places the answer
must name, each a list of accepted spellings. Its `recall` is the share of groups named, and it is correct when all
are. `other_shell` counts shell commands that are not the wiki helper, since some hosts' settings allow them.

`--set` picks a question set: `first` (the default, the 2026-12-09 questions) or `second` (questions whose
answers sit in places a search finds less directly: reuse and notice paths, rules, owners and tests). `--repeat`
runs each question and arm N times into `ARM__TASK__rK.jsonl`; a run whose transcript already holds a result
is not started again, so an interrupted `run` can be repeated. A transcript named `ARM__TASK.jsonl`, from before
repeats, is read as run 1.

`run` starts one real headless Claude Code session per question and arm and stores its event stream. It needs
the `claude` command on the path, signed in, and spends usage on that account. `score` reads the stored streams. Nothing is judged by a model: use of the wiki is
read from the recorded tool calls and correctness from fixed substrings of the final answer.
"""
import concurrent.futures
import json
import re
import shlex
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
SKILL_ARMS = ['skill-before', 'skill-after']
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
BASE_OPTION = ['--base-root', 'base-root', 'base_root']
SECOND = [
    {'id': 's1-reuse-notice',
     'prompt': 'In this repository, when a change adds a new function that looks like the one a wiki rule names as '
               'the only implementation to reuse, where is that noticed? Give the function that finds it, the '
               'command option that turns it on, and the output key it appears under.',
     'all': ['duplicate_notices', 'reuse_notices'], 'any': BASE_OPTION},
    {'id': 's2-unrouted-additions',
     'prompt': 'Which function reports code files that a change adds but no wiki route covers, and which command '
               'and option produce that report?',
     'all': ['unrouted_additions'], 'any': BASE_OPTION},
    {'id': 's3-file-history',
     'prompt': 'Is there already a way to see which recent commits changed a given file and why? Name the command, '
               'its option and the function that collects the commits.',
     'all': ['--history', 'file_history'], 'any': ['context']},
    {'id': 's4-unverified-candidates',
     'prompt': 'When `wiki.py find` gets a question that matches no route name or alias, what does it print '
               'instead, and which function chooses those routes?',
     'all': ['unnamed_candidates'], 'any': ['unverified', 'not verified']},
    {'id': 's5-term-rename',
     'prompt': 'Does renaming a glossary term with the helper change any files? Name the file that implements term '
               'bindings and the test file that covers it.',
     'all': ['term_bindings.py', 'test_term_bindings'],
     'any': ['writes nothing', 'no file', 'not write', "n't write", 'not modify', "n't modify", 'not change',
             "n't change", 'preview', 'read-only', 'only lists']},
    {'id': 's6-left-out',
     'prompt': 'How do I tell the adoption survey that a file is deliberately undocumented, so that citations of it '
               'stop being reported as gaps? Name the manifest field and the function that decides whether an '
               'entry names a file.',
     'all': ['left_out', 'left_out_names'], 'any': ['routes.json', 'manifest']},
    {'id': 's7-adoption-rules',
     'prompt': 'I am about to change project-wiki/scripts/adoption.py. Which wiki route owns it, and which of that '
               "route's rules are about left_out entries?",
     'all': ['existing-wiki-adoption', 'left-out-needs-a-reason'],
     'any': ['follow-adds-sources-only', 'path-only-citations-name-the-file']},
    {'id': 's8-saved-reports',
     'prompt': 'Which saved report files must stay equal to what the fixture evaluation produces now, and which '
               'test file enforces that?',
     'all': ['test_skill_package'], 'any': ['fixture-routing.json', 'fixture-structure.json']},
    {'id': 's9-python-floor',
     'prompt': 'What is the oldest Python version the helper accepts, what does it do on an older one, and which '
               'test proves it?',
     'all': ['3.10', 'test_python_floor'], 'any': ['exit', 'stops', 'refuses', 'needs python']},
    {'id': 's10-skill-links',
     'prompt': 'Which test checks that every local link and anchor in SKILL.md and the references resolves, and '
               'which wiki route owns SKILL.md?',
     'all': ['test_skill_package', 'skill-entry'], 'any': ['link', 'anchor']},
]
TASK_SETS = {'first': TASKS, 'second': SECOND}


def load_tasks(task_set, questions):
    """A built-in set, or a JSON list of questions kept outside this repository (for a private project)."""
    if questions:
        return json.loads(Path(questions).read_text(encoding='utf-8'))
    return TASK_SETS[task_set or 'first']


# A shell command uses the wiki when it runs the helper with Python, not when it only names the file (grep, cat, a
# `python -c` one-liner, text passed to echo, or a line of a here-document). Outside quotes and escapes, the command is
# split at separators and newlines, comments and here-document bodies are skipped, and each simple command is read as
# shell words: after variable assignments and a `timeout` or `env` prefix, its program must be Python and, after
# interpreter flags, its script the helper's path, written out or as a variable holding it. A run started from
# Python code inside the command (subprocess in a here-document) is not seen, so it is not counted.
ASSIGNMENT = re.compile(r'^(\w+)=(.*)$')
VARIABLE = re.compile(r'^\$\{?(\w+)\}?$')


def heredoc_word(command, at):
    """The here-document delimiter that starts at `at` as the shell reads it, whether any part was quoted (an empty
    quoted delimiter still opens a body, and a quoted one keeps its body's backslashes), and the index after it."""
    word, quote, quoted = [], None, False
    while at < len(command):
        char = command[at]
        if quote == "'":
            if char == "'":
                quote = None
            else:
                word.append(char)
        elif char == '\\' and at + 1 < len(command):
            at += 1
            following = command[at]
            if following == '\n':
                pass  # a line continuation
            elif quote == '"' and following not in '$`"\\':
                word.extend(('\\', following))
            else:
                word.append(following)
                quoted = True  # an escaped character quotes the delimiter, as `\EOF` does
        elif quote == '"':
            if char == '"':
                quote = None
            else:
                word.append(char)
        elif char in '\'"':
            quote, quoted = char, True
        elif char.isspace() or char in ';&|()<>':
            break
        else:
            word.append(char)
        at += 1
    return ''.join(word), quoted, at


def past_continuations(command, at):
    """The index after any backslash-newline pairs that start at `at`."""
    while command.startswith('\\\n', at):
        at += 2
    return at


def skip_bodies(command, at, bodies):
    """The index of the newline that ends the last pending here-document body, given the newline at `at`. In a body
    whose delimiter was not quoted, a backslash-newline pair joins two lines, as the shell reads them."""
    for dash, word, quoted in bodies:
        line = ''
        while at < len(command):
            end = command.find('\n', at + 1)
            end = len(command) if end < 0 else end
            line += command[at + 1:end]
            at = end
            if not quoted and line.endswith('\\') and (len(line) - len(line.rstrip('\\'))) % 2:
                line = line[:-1]
                continue
            if (line.lstrip('\t') if dash else line) == word:
                break
            line = ''
    return at


def simple_commands(command):
    """The command's simple commands as shell words, read the way the shell reads them: a backslash-newline pair is
    removed outside single quotes; separators, `#` comments and `<<` count only outside quotes and escapes; a comment
    ends at its newline; and here-document bodies are skipped."""
    segment, pieces, bodies = [], [], []
    single = double = False
    word_start = True
    at = 0
    while at < len(command):
        char = command[at]
        if single:
            single = char != "'"
            segment.append(char)
            at += 1
            continue
        if char == '\\' and at + 1 < len(command):
            if command[at + 1] != '\n':
                segment.append(command[at:at + 2])
                word_start = False
            at += 2
            continue
        if double:
            double = char != '"'
            segment.append(char)
            at += 1
            continue
        if char == "'" or char == '"':
            single, double = char == "'", char == '"'
        elif char == '#' and word_start:
            end = command.find('\n', at)
            at = len(command) if end < 0 else end
            continue
        elif char == '<' and command.startswith('<', past_continuations(command, at + 1)):
            # `<<`, possibly split by line continuations; a here-string `<<<` leaves an empty delimiter and no body
            at = past_continuations(command, past_continuations(command, at + 1) + 1)
            dash = command.startswith('-', at)
            at += dash  # blanks and continuations after it are skipped next
            while at < len(command) and (command[at] in ' \t' or command.startswith('\\\n', at)):
                at += 2 if command[at] == '\\' else 1
            word, quoted, at = heredoc_word(command, at)
            if word or quoted:
                bodies.append((dash, word, quoted))
            word_start = True
            continue
        elif char in ';&|()\n':
            pieces.append(''.join(segment))
            segment = []
            if char == '\n' and bodies:
                at = skip_bodies(command, at, bodies)
                bodies = []
            word_start = True
            at += 1
            continue
        segment.append(char)
        word_start = char in ' \t'
        at += 1
    pieces.append(''.join(segment))
    for piece in pieces:
        try:
            words = shlex.split(piece)
        except ValueError:  # unbalanced quotes
            continue
        if words:
            yield words


def script_of(arguments):
    """What Python runs given its arguments: the script path, or '' for code (-c), a module (-m) or none."""
    rest = list(arguments)
    while rest and rest[0].startswith('-') and rest[0] != '-':
        flag = rest.pop(0)
        if flag.startswith('--'):
            continue
        for place, letter in enumerate(flag[1:], 1):
            if letter in 'cm':
                return ''
            if letter in 'XW':  # takes a value: the rest of this word, or the next word
                if place == len(flag) - 1 and rest:
                    rest.pop(0)
                break
    return rest[0] if rest else ''


def runs_helper(command):
    """Whether a shell command runs the helper, directly or through a variable holding its path."""
    commands = list(simple_commands(command or ''))
    held = {match.group(1) for words in commands for word in words
            for match in [ASSIGNMENT.match(word)] if match and match.group(2).endswith('wiki.py')}
    for words in commands:
        words = list(words)
        while words and (ASSIGNMENT.match(words[0]) or words[0] in ('env', 'timeout')):
            if words.pop(0) == 'timeout':
                while words and words[0].startswith('-'):
                    del words[:2 if words[0] in ('-s', '-k') else 1]  # these two take a value
                del words[:1]  # the duration
        if not words or not re.fullmatch(r'(?:\S*/)?python[0-9.]*', words[0]):
            continue
        script = script_of(words[1:])
        variable = VARIABLE.match(script)
        if script.endswith('wiki.py') or (variable and variable.group(1) in held):
            return True
    return False


def run_file(out, arm, task, run):
    return out / f'{arm}__{task["id"]}__r{run}.jsonl'


def finished(path):
    """Whether a stored transcript holds the session's result event. A hook may log a line after it."""
    if not path.is_file():
        return False
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            if json.loads(line).get('type') == 'result':
                return True
        except (ValueError, AttributeError):
            continue
    return False


def plan(out, arms, tasks, repeat):
    """Every (arm, task, run) still to do; a run with a finished transcript is done."""
    done = {(arm, task['id'], run) for task in tasks for arm in arms
            for run, path in transcripts(out, arm, task) if finished(path)}
    return [(arm, task, run) for run in range(1, repeat + 1) for task in tasks for arm in arms
            if (arm, task['id'], run) not in done]


def command_line(arm, task, model):
    return ['claude', '-p', task['prompt'] + SUFFIX, '--model', model, '--output-format', 'stream-json', '--verbose',
            *(['--setting-sources', 'project'] if arm in SKILL_ARMS else []),
            '--allowedTools', *ALLOWED, '--disallowedTools', *DISALLOWED]


def run_one(base, out, arm, task, run, model, command=command_line):
    command = command(arm, task, model)
    started = time.monotonic()
    with run_file(out, arm, task, run).open('w', encoding='utf-8') as handle:
        done = subprocess.run(command, cwd=base / arm, stdout=handle, stderr=subprocess.PIPE, text=True,
                              stdin=subprocess.DEVNULL, encoding='utf-8', errors='replace', timeout=900)
    return arm, task['id'], run, done.returncode, round(time.monotonic() - started, 1)


def run(base, out, model, jobs, only, arms=ARMS, tasks=TASKS, repeat=1, command=command_line):
    out.mkdir(parents=True, exist_ok=True)
    todo = [(arm, task, run) for arm, task, run in plan(out, arms, tasks, repeat)
            if only is None or only == f'{arm}:{task["id"]}']
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        for result in pool.map(lambda item: run_one(base, out, *item, model, command), todo):
            print(*result, flush=True)


def read_session(path, task):
    tools, wiki_calls, skill, first_wiki, final, usage, cost = [], 0, False, None, '', {}, None
    opened, output_chars, missing_command, other_shell = set(), 0, 0, 0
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
                # A host whose own settings allow the shell runs grep or cat here; count them apart from reads.
                helper = name == 'Bash' and runs_helper(block.get('input', {}).get('command'))
                other_shell += name == 'Bash' and not helper
                if helper or (name == 'Skill' and 'project-wiki' in text):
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
    if task.get('groups'):
        # Each group is one place the answer must name, in any of several spellings.
        named = sum(any(word.lower() in low for word in group) for group in task['groups'])
        recall, correct = named / len(task['groups']), named == len(task['groups'])
    else:
        recall = None
        correct = all(w.lower() in low for w in task['all']) and any(w.lower() in low for w in task['any'])
    return {'task': task['id'], 'used_wiki': bool(wiki_calls or skill), 'through_skill': skill,
            'wiki_first_at': first_wiki, 'tool_calls': len(tools),
            'reads': sum(name in ('Read', 'Grep', 'Glob') for name in tools), 'files_opened': len(opened),
            'tool_output_chars': output_chars, 'command_not_found': missing_command, 'other_shell': other_shell,
            'correct': correct, 'recall': recall,
            'tokens': sum(usage.get(key, 0) or 0 for key in (
                'input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')),
            'cost': cost}


def transcripts(out, arm, task):
    """(run, path) for every stored run of one arm and task; a name without a run number is run 1."""
    found = {1: out / f'{arm}__{task["id"]}.jsonl'} if (out / f'{arm}__{task["id"]}.jsonl').is_file() else {}
    for path in out.glob(f'{arm}__{task["id"]}__r*.jsonl'):
        number = path.stem.rsplit('__r', 1)[1]
        # Both names for run 1 happen when a run from before repeats was started again; a finished one wins.
        if number.isdigit() and not (int(number) in found and finished(found[int(number)]) and not finished(path)):
            found[int(number)] = path
    return sorted(found.items())


def score(out, show_rows, tasks='first'):
    tasks = TASK_SETS[tasks] if isinstance(tasks, str) else tasks
    stored = [(task, arm, run, path) for task in tasks for arm in ARMS + SKILL_ARMS for run, path in transcripts(out, arm, task)]
    # An unfinished run has no answer and no cost yet; scoring it would count it wrong and lower every mean.
    unfinished = [path.name for _, _, _, path in stored if not finished(path)]
    rows = [dict(read_session(path, task), arm=arm, run=run) for task, arm, run, path in stored if finished(path)]
    if show_rows:
        for row in rows:
            print(json.dumps(row))
    print('arm          runs used_wiki wiki_first correct reads/run tools/run output_chars/run tokens/run cost/run')
    for arm in ARMS + SKILL_ARMS:
        mine = [row for row in rows if row['arm'] == arm]
        if mine:
            n = len(mine)
            mean = lambda key: sum(row[key] or 0 for row in mine) / n  # noqa: E731
            print(f'{arm:12} {n:4} {sum(r["used_wiki"] for r in mine):9} {sum(r["wiki_first_at"] == 1 for r in mine):10} '
                  f'{sum(r["correct"] for r in mine):7} {mean("reads"):9.1f} {mean("tool_calls"):9.1f} '
                  f'{mean("tool_output_chars"):16.0f} {mean("tokens"):10.0f} {mean("cost"):8.3f}')
    for arm in ARMS + SKILL_ARMS:
        recalls = [row['recall'] for row in rows if row['arm'] == arm and row['recall'] is not None]
        if recalls:
            print(f'mean recall {arm} {sum(recalls) / len(recalls):.2f}; other shell commands per run '
                  f'{sum(r["other_shell"] for r in rows if r["arm"] == arm) / len([r for r in rows if r["arm"] == arm]):.1f}')
    if unfinished:
        print(f'unfinished runs left out: {len(unfinished)} ({", ".join(sorted(unfinished))})')
    print('correct runs per question')
    for task in tasks:
        parts = [f'{arm} {sum(r["correct"] for r in mine)}/{len(mine)}' for arm in ARMS + SKILL_ARMS
                 for mine in [[r for r in rows if r['arm'] == arm and r['task'] == task['id']]] if mine]
        if parts:
            print(f'{task["id"]}: ' + ' '.join(parts))
    return rows


def main(argv):
    if len(argv) >= 1 and argv[0] == 'print-hook':
        print(HOOK_TEXT)
        return 0
    if len(argv) >= 3 and argv[0] == 'run':
        rest = argv[3:]
        option = lambda name, default: rest[rest.index(name) + 1] if name in rest else default  # noqa: E731
        arms = option('--arms', ','.join(ARMS)).split(',')
        if not set(arms) <= {*ARMS, *SKILL_ARMS}:
            print(f'unknown arm in {arms}; choose from {ARMS + SKILL_ARMS}')
            return 2
        run(Path(argv[1]), Path(argv[2]), option('--model', 'sonnet'), int(option('--jobs', '3')), option('--only', None),
            arms, load_tasks(option('--set', None), option('--questions', None)), int(option('--repeat', '1')))
        return 0
    if len(argv) >= 2 and argv[0] == 'score':
        rest = argv[2:]
        pick = lambda name: rest[rest.index(name) + 1] if name in rest else None  # noqa: E731
        score(Path(argv[1]), '--rows' in rest, load_tasks(pick('--set'), pick('--questions')))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
