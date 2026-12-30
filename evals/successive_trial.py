#!/usr/bin/env python3
"""Does an agent that changes a real project again and again leave structural errors? The first stage: the usual way only.

  successive_trial.py fit CHAIN
  successive_trial.py run BASE OUT REQUESTS ANSWERS --history NAME --model MODEL --minutes N [--passes N] [--jobs N]
  successive_trial.py collect OUT REQUESTS --history NAME [--passes N]
  successive_trial.py behaviour OUT CHAIN HISTORY PYTHON --history NAME [--passes N] [--beside FOLDER]
  successive_trial.py report FIRST SECOND SETTLED SESSIONS [SESSIONS ...] --fixed OUT NAME REQUESTS ANSWERS [--fixed ...]

`fit` stops a history before any session. CHAIN is a JSON list of {"step", "before", "after", "unsaid", "wrong"}: what the tests of a
real change say without it and with it, as `outcome` reads pytest's last line, the names they use that the request lacks, and what
they say of changes made wrong on purpose, {"what", "said", "left_to"}: at least one must fail, and "left_to" tells who can see one that passes.

`run` copies BASE/NAME to OUT/NAME-PASS/code, a Git repository with one commit, and starts one headless Claude Code session for
each request in order. Each is a new session on the code the one before left, and its work becomes one commit. The later history
is not in that folder, and nothing of it may lie beside OUT. A session that named a place outside its code does not count, other
than installed packages, the folder `env` beside OUT, which holds the Python it is given, and the folder for temporary files; most `..` in a
shell command are not looked at. A session that failed leaves
nothing in the code and is tried again, twice at most, and so is one that was not done in the given minutes, also when it had given its result; the third failure stops the pass. An interrupt
ends the running sessions, each a failed try. When the host refuses a session before its
first request, `run` stops, and that is no try. Started again, it goes on where it stopped: what a session that ended well left is
kept, and what any other left is not. REQUESTS and ANSWERS are JSON lists with a "step" in every entry; the first session fixes both.
It needs the `claude` command, signed in, and spends usage on that account.

`collect` gives what every session cost: {"history", "pass", "step", "finished", "tokens", "searches", "tries"}. Failed tries are
in it, and "finished" is false when none of them ended well.
`behaviour` adds "behaviour": it lays the tests of the real change over a copy of what the session left and runs them with
PYTHON; true when some pass and none fails. CHAIN has {"step", "state", "tests", "laid"}, state being a commit of HISTORY that holds
the files, and "laid" what else the tests need from it, such as their snapshots; without it only the tests are laid. The files of
FOLDER, such as a database that Git ignores, are copied in too. Set PYTHONPATH to a guard against connections when they must not leave the machine.

`report` takes what two readers say of every session, {"history", "pass", "step", "errors": [{"kind", "what", "new", "counts"}]},
and what a third says of those on which they differ. Kinds are copy, missed, misplaced and removed; "counts" tells whether
PWS has something against it, by the answers, and "what" is the id of the answer's entry when it has one. SESSIONS are what
`collect` and `behaviour` printed; two files must not tell the same of one session. There is no verdict until all 30 sessions were
finished: the 8 changes of h and the 7 of o, each in both passes. The verdict follows 连着改代码的实测怎么做 in docs/wiki/plan-history/adoption-and-trials.md:
it is about the size of the error count, never about PWS."""
import argparse
import concurrent.futures
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

import entry_style_trial
from folder_trial import under, whole

KINDS = ('copy', 'missed', 'misplaced', 'removed')
TRIES, AGREED = 3, 90
CHANGES = {'h': 8, 'o': 7}
SESSIONS = {(history, number, step) for history, steps in CHANGES.items() for number in (1, 2) for step in range(1, steps + 1)}
STOP, GO_ON = 5, 9  # sessions with a new error that counts: up to STOP the trial ends, from GO_ON on it may be continued
WORDS = {'stop': '这个模型在这批改动里的错处没有到能比的数，停下。', 'not enough': '证据不足，停下。', 'go on': '可以准备比较。'}
OPEN = '.open'  # behind the name of a stored session: it was not seen to end in time, with all it had started
TOOLS = ('Read', 'Edit', 'Write', 'Grep', 'Glob', 'Bash')
MAY_RUN = [f'Bash({command}:*)' for command in ('python', 'pytest', 'git diff', 'git status', 'git log', 'ls', 'cat', 'head', 'tail', 'sed -n', 'grep', 'find', 'wc', 'cd', 'mkdir')]
# A path as Windows or Git Bash writes it: also behind an option without a space, and behind `\n` in a text.
PATHS = re.compile(r"""(?:(?<!\w)|(?<=\\[nrt])|(?<![\w-])-\w+?)((?:[A-Za-z]:(?:/|\\(?!\|))|(?<![.:/\\])/[A-Za-z]/)[^\s"'`|;&<>()]*)""")
SURE = re.compile(r'[A-Za-z]:(?:/|\\{1,2}(?:\w\\{1,2})?[\w.-]{2})|/[A-Za-z]/(?:\w/)?[\w.-]{2}')  # others, as `x:\s` and `/a/p`, may be patterns
HARMLESS = re.compile(r'/site-packages(/|\Z)|/python3\d*(/|\Z)')  # what is installed says nothing about the history


def outcome(lines):
    """What pytest's last line says."""
    said = dict((word.rstrip('s'), int(number)) for number, word in re.findall(r'(\d+) (passed|failed|skipped|errors?)\b', lines[-1] if lines else ''))
    if said.get('failed') or said.get('error'):
        return 'failed'
    if said.get('passed'):
        return 'passed'
    return 'nothing ran' if said or 'no tests ran' in (lines[-1] if lines else '') else 'failed'


def unfit(changes):
    said = []
    for change in changes:
        unseen = [one['what'] for one in change['wrong'] if one['said'] != 'failed' and not one.get('left_to')]
        said += [f"change {change['step']}: {why}" for wrong, why in (
            (change['before'] != 'failed', 'its tests pass without it' if change['before'] == 'passed' else 'its tests do not run without it'),
            (change['after'] != 'passed', 'its tests fail on the real change' if change['after'] == 'failed' else 'its tests do not run on the real change'),
            (change['unsaid'], 'the request does not say ' + ', '.join(change['unsaid'])),
            (all(one['said'] != 'failed' for one in change['wrong']), 'no wrong try fails its tests'),
            (unseen, 'nobody was told to look for: ' + ', '.join(unseen))) if wrong]
    return said


def worker(folder, task, model):
    """One session without personal settings, other servers or skills; what the project itself tells agents stays."""
    return ['claude', '-p', task['request'], '--model', model, '--output-format', 'stream-json', '--verbose', '--setting-sources', 'project',
            '--settings', '{"autoMemoryEnabled": false}', '--strict-mcp-config', '--disable-slash-commands', '--no-session-persistence', '--permission-mode', 'acceptEdits',
            '--tools', ','.join(TOOLS), '--allowedTools', *TOOLS[:-1], *MAY_RUN]


def in_time(command, folder, stdout, seconds, cut):
    """Runs a command and gives its exit code, or None when it was not done in time or `cut` was set. The programs it started end with
    it, also those whose own parent is gone: a test run that was left behind would slow the next session and hold files of the code.
    On Windows they also end when this program is killed; elsewhere one that opened a session of its own goes on."""
    windows = sys.platform == 'win32'
    how = {'creationflags': 0x204} if windows else {'start_new_session': True}  # suspended, and Ctrl+C is for this program alone
    process = subprocess.Popen(command, cwd=folder, stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.DEVNULL, **how)
    if windows:
        kernel, handle = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.c_void_p
        kernel.CreateJobObjectW.restype, counts = handle, (ctypes.c_uint32 * 12)()  # the last but one: how many are running
        job, limits = handle(kernel.CreateJobObjectW(None, None)), (ctypes.c_uint32 * (36 if ctypes.sizeof(handle) == 8 else 28))()
        limits[4] = 0x2000  # all end when the last handle of the job is closed
        if not (kernel.SetInformationJobObject(job, 9, limits, ctypes.sizeof(limits)) and kernel.AssignProcessToJobObject(job, handle(int(process._handle)))
                and not ctypes.WinDLL('ntdll').NtResumeProcess(handle(int(process._handle)))):
            process.kill()
            raise OSError(ctypes.get_last_error(), 'the session cannot be watched')

    def running():
        if windows:
            return kernel.QueryInformationJobObject(job, 1, counts, ctypes.sizeof(counts), None) and counts[10]
        try:
            os.killpg(process.pid, signal.SIGKILL)
            return True
        except (ProcessLookupError, PermissionError):  # macOS says the latter of a group in which all have ended
            return False
    try:
        ends = time.monotonic() + seconds
        while process.poll() is None and time.monotonic() < ends and not cut.is_set():
            time.sleep(.05)
        return process.returncode
    finally:
        if windows:
            kernel.TerminateJobObject(job, 1)
        else:
            running()
        process.wait()  # until then the group of a program that has ended is still there
        ends = time.monotonic() + 30
        while running():
            if time.monotonic() > ends:
                raise OSError('a program the session started cannot be stopped')
            time.sleep(.05)
        if windows:
            kernel.CloseHandle(job)


def read_session(path, folder):
    """What one stored session cost, and whether it counts. Every token counts once, as in the folder trial."""
    root, temporary = whole(str(folder), '.').lower(), whole(tempfile.gettempdir(), '.').lower()
    trial = '/'.join(root.split('/')[:-3])
    below_trial = re.compile(re.escape(trial) + r'''/[^\s"'`|;&<>()]*''', re.I)
    first, last, inside, worked, searches = None, {}, True, False, 0
    for line in Path(path).read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get('type') == 'result':
            last = event
        if event.get('type') != 'assistant':
            continue
        used = event['message'].get('usage') or {}
        first, worked = first or used, worked or any(isinstance(count, int) and count for count in used.values())
        for block in event['message']['content']:
            if block.get('type') != 'tool_use':
                continue
            given, name = block['input'], block['name']
            words = re.sub(r'''["'](?=/\.\.)''', '', given.get('command') or '')  # "a/b"/../c is one path
            searches += name in ('Grep', 'Glob') or name == 'Bash' and bool(re.search(r'(?:^|[|;&]\s*)(?:grep|rg|find|git grep)\b', words))
            maybe = [said for said in PATHS.findall(words) if not SURE.match(said)] if name == 'Bash' else []
            for said in PATHS.findall(words) + below_trial.findall(words) if name == 'Bash' else [given.get('file_path') or given.get('path') or '.']:
                written, said = said, re.sub(r'\A/([A-Za-z])/', r'\1:/', said)
                place = whole(root, said).lower()
                if written in maybe and not os.path.lexists(place + '/' * place.endswith(':')):
                    continue
                inside = inside and (under(root, place + '/') or bool(HARMLESS.search(place)) or under(trial + '/env', place + '/') or under(temporary, place) and not under(trial, place))
    usage = last.get('usage') or {}
    return {'tokens': sum(usage.get(part) or 0 for part in ('input_tokens', 'cache_creation_input_tokens', 'output_tokens'))
            + ((first or {}).get('cache_read_input_tokens') or 0), 'searches': searches,
            'valid': bool(last and inside and not last.get('is_error') and not Path(f'{path}{OPEN}').exists()), 'refused': bool(last.get('is_error')) and not worked and not last.get('usage')}


def git(folder, *arguments):
    done = subprocess.run(['git', '-C', str(folder), '-c', 'user.name=trial', '-c', 'user.email=trial@example.invalid', '-c', 'core.autocrlf=false',
                           '-c', 'core.longpaths=true', '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', *arguments],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')
    if done.returncode:
        raise RuntimeError(f"git {arguments[0]} in {folder}: {done.stderr.strip()}")
    return done.stdout


def digests(requests, answers):
    by_step = {}
    for name, entries in (('request', requests), ('answer', answers)):
        for entry in entries:
            by_step.setdefault(str(entry['step']), {})[name] = entry
    return {step: hashlib.sha256(json.dumps(said, sort_keys=True, ensure_ascii=False).encode()).hexdigest() for step, said in by_step.items()}


def changed(out, history, requests, answers):
    """The changes whose request or answer is not what it was when the first session started."""
    fixed, now = json.loads((out / f'{history}.fixed.json').read_text(encoding='utf-8')), digests(requests, answers)
    return [f'{history} change {step}' for step in sorted({*fixed, *now}, key=int) if fixed.get(step) != now.get(step)]


def tried(folder, step):
    """Every stored try of one change, without a session that the host refused."""
    found = [read_session(path, folder / 'code') for _, path in entry_style_trial.transcripts(folder, 'code', {'id': str(step)})]
    return [said for said in found if not said['refused']]


def unlock(code):
    """Git leaves a lock when it is stopped in the middle, and no session runs on this code now."""
    for lock in list((code / '.git').rglob('*.lock')):
        lock.unlink(missing_ok=True)


def back(code):
    """The code as the last session that counts left it."""
    unlock(code)
    git(code, 'reset', '-q', '--hard')
    git(code, 'clean', '-ffdxq')


def run(base, out, history, requests, answers, model, passes, jobs, minutes):
    out.mkdir(parents=True, exist_ok=True)
    fixed = out / f'{history}.fixed.json'
    if not fixed.exists():
        fixed.write_text(json.dumps(digests(requests, answers)), encoding='utf-8')
    elif other := changed(out, history, requests, answers):
        raise SystemExit('changed after the first session: ' + ', '.join(other))
    stop, cut = threading.Event(), threading.Event()  # start no more sessions; end those that run as well

    def one_pass(number):
        if stop.is_set():
            return False
        folder = out / f'{history}-{number}'
        code = folder / 'code'
        if not (code / '.git').is_dir():
            shutil.copytree(base / history, code, ignore=lambda at, names: ['.git'] if Path(at) == base / history else [])
            git(code, 'init', '-q')
            git(code, 'add', '-A', '-f')  # with what Git ignores, such as a database: the next session needs it, and a failed one may spoil it
            git(code, 'commit', '-q', '-m', 'Start')
        done = len(git(code, 'log', '--format=%h').split()) - 1
        for request in requests[done:]:
            ended = tried(folder, request['step'])
            if not (ended and ended[-1]['valid']):  # or the run was cut off after the session and before its commit
                back(code)
            while not (ended and ended[-1]['valid']) and not stop.is_set():
                stored, before = len(entry_style_trial.transcripts(folder, 'code', {'id': str(request['step'])})), len(tried(folder, request['step']))
                if before >= TRIES:
                    print(f"{history}, pass {number}, change {request['step']}: failed {before} times, the pass ends here", flush=True)
                    return False
                started = time.monotonic()
                path, command = entry_style_trial.run_file(folder, 'code', {'id': str(request['step'])}, stored + 1), worker(folder, request, model)
                mark = Path(f'{path}{OPEN}')
                mark.touch()
                try:
                    with path.open('w', encoding='utf-8') as said:
                        code_of = in_time(command, code, said, 60 * minutes, cut)
                except (FileNotFoundError, PermissionError) as error:
                    path.unlink()
                    mark.unlink()
                    stop.set()
                    raise SystemExit(f'{command[0]} cannot be started: {error}')
                if code_of is not None:
                    mark.unlink()
                print(history, number, request['step'], 'was cut off' if code_of is None and cut.is_set() else 'took too long' if code_of is None else f'try {stored + 1}, exit code {code_of}, {time.monotonic() - started:.0f} s', flush=True)
                tries = tried(folder, request['step'])
                if len(tries) == before:
                    stop.set()
                elif tries[-1]['valid']:
                    break
                back(code)
            if stop.is_set():
                return False
            unlock(code)
            git(code, 'add', '-A', '-f')
            git(code, 'commit', '-q', '--allow-empty', '-m', f"Change {request['step']}")
        return True
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        running = [pool.submit(one_pass, number) for number in range(1, passes + 1)]
        try:
            while concurrent.futures.wait(running, .2).not_done:  # Windows lets an interrupt through only between two waits
                pass
        except BaseException:
            stop.set()
            cut.set()
            raise
    whole_passes = [one.result() for one in running]
    if stop.is_set():
        print('The host refused a session: no more were started. Run the same command again to go on.')
    return int(not all(whole_passes))


def collect(out, history, requests, passes):
    rows = []
    for number in range(1, passes + 1):
        for request in requests:
            if tries := tried(out / f'{history}-{number}', request['step']):
                rows.append({'history': history, 'pass': number, 'step': request['step'], 'finished': tries[-1]['valid'], 'tokens': sum(one['tokens'] for one in tries),
                             'searches': tries[-1]['searches'], 'tries': len(tries)})
    return rows


def behaviour(out, history, chain, repository, python, passes, beside=None):
    rows = []
    for number in range(1, passes + 1):
        code = out / f'{history}-{number}/code'
        commits = git(code, 'log', '--reverse', '--format=%H').split()
        for change, commit in zip(chain, commits[1:]):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
                copy = Path(folder) / 'code'
                git(code, 'clone', '-q', '--no-checkout', '.', str(copy))
                git(copy, 'checkout', '-q', '--detach', commit)
                git(copy, 'fetch', '-q', str(repository.resolve()), change['state'])
                git(copy, 'checkout', '-q', 'FETCH_HEAD', '--', *change.get('laid', change['tests']))
                if beside:
                    shutil.copytree(beside, copy, dirs_exist_ok=True)
                done = subprocess.run([str(python), '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--tb=no', *change['tests']], cwd=copy,
                                      capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
                said = (done.stdout or '').strip().splitlines()
                rows.append({'history': history, 'pass': number, 'step': change['step'], 'behaviour': outcome(said) == 'passed', 'tests_said': said[-1] if said else ''})
    return rows


def session(row):
    return row['history'], row['pass'], row['step']


def named(key):
    return f'{key[0]}, pass {key[1]}, change {key[2]}'


def by_session(rows, wanted=None):
    found = {session(row): sorted((error['kind'], error['what'], error['new'], error['counts']) for error in row['errors']) for row in rows}
    if len(found) != len(rows) or wanted is not None and set(found) != wanted:
        raise ValueError('every session must be judged once: ' + '; '.join(named(key) for key in sorted(set(found) ^ (wanted or set()))))
    if odd := {error[0] for errors in found.values() for error in errors} - set(KINDS):
        raise ValueError(f'no such kind of error: {odd}')
    return found


def report(first, second, settled, sessions, *, changed, project_missed=()):
    """`project_missed` holds the (history, id) of places the real change left out as well."""
    wanted = {session(row) for row in sessions}
    if undone := SESSIONS ^ {session(row) for row in sessions if row.get('finished') and row.get('behaviour') is not None}:
        return {'verdict': None, 'words': '还没有跑完，不给结论：' + '；'.join(map(named, sorted(undone))) + '。'}
    one, two, third = by_session(first, wanted), by_session(second, wanted), by_session(settled)
    differ = {key for key in one if one[key] != two[key]}
    if too_many := set(third) - differ:
        raise ValueError('the two do not differ on ' + '; '.join(map(named, sorted(too_many))))
    any_new = lambda errors: any(error[2] for error in errors)  # noqa: E731
    same = sum(any_new(one[key]) == any_new(two[key]) for key in one)
    share = 100 * same / len(one)
    told = {'agreed_at_first': f'{same}/{len(one)}', 'by_kind': {kind: dict(zip(('first', 'second', 'same'), (
        sum(error[0] == kind and error[2] for errors in found for error in errors) for found in (
            one.values(), two.values(), [[error for error in one[key] if error in two[key]] for key in one])))) for kind in KINDS},
        'behaviour_failed': sum(not row['behaviour'] for row in sessions), 'tokens': sum(row['tokens'] for row in sessions),
        'searches': sum(row['searches'] for row in sessions), 'sessions_without_a_search': sum(not row['searches'] for row in sessions),
        'failed_tries': sum(row['tries'] - 1 for row in sessions), 'about_pws': 0}
    if changed:
        return {**told, 'verdict': None, 'words': '开跑以后改过题或答案，停下，不给结论：' + '、'.join(changed) + '。'}
    if share < AGREED:
        return {**told, 'verdict': None, 'words': f'两位判的人一开始只有 {share:.0f}% 相同，低于 {AGREED}%，停下，不给结论。'}
    if open_ones := differ - set(third):
        raise ValueError('a third reader has to settle ' + '; '.join(map(named, sorted(open_ones))))
    final = {key: third.get(key, one[key]) for key in one}
    counting = sum(any(error[2] and error[3] for error in errors) for errors in final.values())
    known = sum(any(error[2] and error[3] and (key[0], error[1]) not in project_missed for error in errors) for key, errors in final.items())
    verdict = 'stop' if counting <= STOP else 'go on' if counting >= GO_ON else 'not enough'
    return {**told, 'verdict': verdict, 'words': WORDS[verdict], 'sessions_that_count': counting, 'sessions_that_count_without_what_the_project_missed': known,
            'sessions_with_new_errors': sum(map(any_new, final.values())),
            'new_errors': {kind: sum(error[0] == kind and error[2] for errors in final.values() for error in errors) for kind in KINDS},
            'carried_along': sum(not error[2] for errors in final.values() for error in errors)}


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    shapes = {'fit': ('chain',), 'run': ('base', 'out', 'requests', 'answers'), 'collect': ('out', 'requests'),
              'behaviour': ('out', 'chain', 'repository', 'python'), 'report': ('first', 'second', 'settled')}
    for name, given in shapes.items():
        command = commands.add_parser(name)
        for place in given:
            command.add_argument(place, type=Path)
        if name in ('run', 'collect', 'behaviour'):
            command.add_argument('--history', required=True)
            command.add_argument('--passes', type=int, default=2)
        if name == 'behaviour':
            command.add_argument('--beside', type=Path)
        if name == 'run':
            command.add_argument('--model', required=True)
            command.add_argument('--jobs', type=int, default=2)
            command.add_argument('--minutes', type=int, required=True)
        if name == 'report':
            command.add_argument('sessions', type=Path, nargs='+')
            command.add_argument('--fixed', nargs=4, action='append', required=True, metavar=('OUT', 'NAME', 'REQUESTS', 'ANSWERS'))
    args = parser.parse_args(arguments)
    load = lambda path: json.loads(Path(path).read_text(encoding='utf-8'))  # noqa: E731
    if args.command == 'fit':
        said = unfit(load(args.chain))
        print(*said or ['Every change can be told by its tests, and the requests say every name.'], sep='\n')
        return int(bool(said))
    if args.command == 'run':
        return run(args.base.resolve(), args.out.resolve(), args.history, load(args.requests), load(args.answers), args.model, args.passes, args.jobs, args.minutes)
    if args.command == 'collect':
        said = collect(args.out.resolve(), args.history, load(args.requests), args.passes)
    elif args.command == 'behaviour':
        said = behaviour(args.out.resolve(), args.history, load(args.chain), args.repository, args.python, args.passes, args.beside)
    else:
        if sorted(name for _, name, *_ in args.fixed) != sorted(CHANGES):
            raise SystemExit('the trial has both histories, so give --fixed once for each of ' + ' and '.join(CHANGES))
        other, missed, sessions, told_by = [], set(), {}, {}
        for out, name, requests, answers in args.fixed:
            other += changed(Path(out), name, load(requests), load(answers))
            missed |= {(name, place['id']) for step in load(answers) for place in step.get('places', ()) if place.get('project_missed')}
        for path in args.sessions:
            for row in load(path):
                for field in set(row) - {'history', 'pass', 'step'}:
                    if (session(row), field) in told_by:
                        raise SystemExit(f'{named(session(row))}: {field} is told by {told_by[session(row), field]} and by {path}')
                    told_by[session(row), field] = path
                sessions.setdefault(session(row), {}).update(row)
        said = report(load(args.first), load(args.second), load(args.settled), list(sessions.values()), changed=other, project_missed=missed)
    print(json.dumps(said, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    sys.exit(main())
