"""What the parts of the helper share: its errors, checked paths, what one lookup keeps, and bounded Git queries."""
from __future__ import annotations

import functools
from pathlib import Path, PureWindowsPath
import re
import subprocess
import threading


class MissingManifest(ValueError):
    """This helper's manifest format has not been adopted; no project error inferred."""


class Invalid(ValueError):
    """An actionable manifest, path or source error."""


class ReviewHistoryUnavailable(Invalid):
    """The recorded review cannot be checked against local Git objects."""


class SourceUnavailable(Invalid):
    """A declared source could not be resolved or read."""
STOP = {'a', 'an', 'the', 'to', 'of', 'for', 'and', 'or', 'is', 'it', 'in', 'on',
        'i', 'we', 'how', 'what', 'does', 'do', 'can', 'this', 'that', 'with', 'my'}


def text(value):
    return isinstance(value, str) and bool(value.strip())


def strings(value):
    return isinstance(value, list) and all(text(item) for item in value)


def local(root, name):
    if not text(name) or Path(name).is_absolute() or PureWindowsPath(name).anchor:
        raise Invalid(f'Expected a repository-relative path: {name!r}')
    if '\\' in name:
        raise Invalid(f'Use forward slashes in manifest paths: {name!r}')
    known = kept('paths')
    if (root, name) not in known:
        result = (root / name).resolve()
        if not result.is_relative_to(root):
            raise Invalid(f'Path escapes project root: {name}')
        known[root, name] = result
    return known[root, name]


READING = threading.local()  # what the lookup now running in this thread has read: see `reading_once`


def kept(kind):
    """What the lookup running in this thread keeps of one kind; outside a lookup, a new record that nothing keeps."""
    state = getattr(READING, 'state', None)
    return state[kind] if state is not None else {}


def reading_once(function):
    """For the length of one call, resolving routes resolves a cited path once, scans a page for its anchors once
    and reads a source file once, however many routes cite them: a file is taken as it was when the call first
    read it. Kept for this thread only and dropped when the call ends, so a later command sees a changed file.
    Diagram checks, review checks and reuse rules read and scan on their own."""
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        if getattr(READING, 'state', None) is not None:
            return function(*args, **kwargs)
        READING.state = {'anchors': {}, 'sources': {}, 'paths': {}}
        try:
            return function(*args, **kwargs)
        finally:
            READING.state = None
    return wrapper


def words(value):
    return set(re.findall(r'\w+', value.casefold())) - STOP


def where(item):
    """path:line of a located source, or its path marked as the whole file, which has no line."""
    return f'{item["path"]} (whole file)' if item.get('whole_file') else f'{item["path"]}:{item["line"]}'


GIT_SAFE = ('--no-optional-locks', '--no-replace-objects', '--no-lazy-fetch')


def git_environment():
    """The caller's environment without variables that would point Git at another repository or change what a fixed
    query prints, and with no grafts file in force: a graft gives a history other than the one that is pushed."""
    from os import devnull, environ

    repo_env = {'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY',
                'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_NAMESPACE', 'GIT_PREFIX', 'GIT_QUARANTINE_PATH', 'GIT_DIFF_OPTS',
                'GIT_ATTR_SOURCE', 'GIT_REDIRECT_STDIN', 'GIT_REDIRECT_STDOUT', 'GIT_REDIRECT_STDERR'}
    return {**{key: value for key, value in environ.items() if key not in repo_env}, 'GIT_GRAFT_FILE': devnull}
HISTORY_UNAVAILABLE = {
    'git_missing': 'Git is not installed or cannot be started',
    'git_too_old': 'Git 2.45 or newer is needed',
    'git_refused': 'Git refused the read-only query',
    'not_a_repository': 'not a Git repository',
    'timeout': 'Git did not answer in time',
    'invalid_input': 'the requested file paths are not valid project-relative paths',
}


def whole_path(found, windows):
    """Whether a path names its place by itself: from the root, and on Windows from a drive or a share too. A path
    that starts at the root of whatever drive the helper runs on is not whole."""
    import ntpath
    import posixpath

    if not windows:
        return posixpath.isabs(found)
    drive, rest = ntpath.splitdrive(found)
    return bool(drive) and rest[:1] in ('\\', '/')


def git_program():
    """The whole path of the Git a folder of PATH holds. A folder not given by its whole path is passed over, the one
    the helper runs in among them unless PATH names it so: a checkout must not get its own program started by being
    checked. Windows would look there first for a bare name."""
    from os import X_OK, access, get_exec_path, name, path

    for folder in get_exec_path():
        found = path.join(folder.strip('"'), 'git.exe' if name == 'nt' else 'git')
        if whole_path(found, name == 'nt') and path.isfile(found) and access(found, X_OK):
            return found
    raise FileNotFoundError('git')


def waited_for(call, seconds):
    """What call() gives or raises, waited for no longer than seconds; after that subprocess.TimeoutExpired. A program
    that only starts another leaves its output open when it is stopped, and reading that to its end would wait for
    the other program however long it runs."""
    done = []

    def work():
        try:
            done.append((call(), None))
        except BaseException as error:  # handed to the caller
            done.append((None, error))
    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(seconds)
    if not done:
        raise subprocess.TimeoutExpired('git', seconds)
    if done[0][1] is not None:
        raise done[0][1]
    return done[0][0]


def history_git(root, *args, safe=True, timeout=15, raw=False, given=None, complaints=None):
    """One fixed read-only Git query as (exit code, text), or with raw its output as bytes. A failed query is an answer,
    not an error. It is given up on a second after its time at the latest (waited_for). What is given is what Git reads
    as its input. A list of complaints gets what Git says besides its answer."""
    argv = [git_program(), *(GIT_SAFE if safe else ()), '--literal-pathspecs', '-C', str(root), *args]
    result = waited_for(lambda: subprocess.run(argv, input=given, capture_output=True, check=False, timeout=timeout,
                                               env=git_environment()), timeout + 1)
    if complaints is not None and result.stderr:
        complaints.append(result.stderr.decode('utf-8', errors='replace'))
    return result.returncode, result.stdout if raw else result.stdout.decode('utf-8', errors='replace').replace('\r\n', '\n')


def history_refusal(root, timeout=15):
    """Why Git refused the safe query that asks whether root is in a work tree, as a key of HISTORY_UNAVAILABLE. The
    time for each of its 2 questions is timeout, or what timeout() gives when it is asked."""
    left = timeout if callable(timeout) else lambda: timeout
    if history_git(root, 'rev-parse', '--is-inside-work-tree', safe=False, timeout=left())[0]:
        return 'not_a_repository'
    # The repository answers without the safe options: say "too old" only when the version says so.
    version = re.search(r'git version (\d+)\.(\d+)', history_git(root, '--version', safe=False, timeout=left())[1])
    old = version is not None and (int(version.group(1)), int(version.group(2))) < (2, 45)
    return 'git_too_old' if old else 'git_refused'
