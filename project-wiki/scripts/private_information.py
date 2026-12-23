"""List private information in what a branch adds, by the visibility a project states for its repository.

The rules read one line of text and answer with fixed words for the kinds it holds: a machine path, a private
session link, a secret-looking string, a private name. No function here gives back any part of the text it read,
so a report built from the answers cannot print what was found. Under a valid `private` statement only
secret-looking strings are named. This is a supplement to the publication review of the guide, not a replacement:
it knows a few fixed shapes and a list of names, and nothing else.

The report is built from a reading of commits that holds plain values only, so it can be made by hand: which files
each commit changed, their added lines, and whether a file is new, binary or had bytes replaced. An entry names a
kind, a commit, a file and a line; a file whose own name would be listed is named by its number among the files the
commit changed.
"""
from collections import namedtuple
from datetime import date
import re

MACHINE_PATH, SESSION_LINK, SECRET, PRIVATE_NAME = 'machine_path', 'session_link', 'secret', 'private_name'

# A segment ends before a blank, a quote, a backtick, an angle, round or square bracket, or the end of the line.
END = r'\s"\'`<>()\[\]\u2018\u2019\u201c\u201d'
NAME = rf'[^\\/{END}]+'
WORD = 'A-Za-z0-9_'
# A rooted form is the start of a path only where no longer path or word runs into it.
ROOTED = rf'(?:(?<![{WORD}.~\\/-])|(?<=file:/{{2}}))'
MACHINE_PATHS = re.compile(
    rf'(?:(?<![{WORD}])[A-Za-z]:(?:\\{{1,2}}|/)(?i:users)(?:\\{{1,2}}|/){NAME}(?:\\{{1,2}}|/)'
    rf'|{ROOTED}/(?:home|(?i:users))/{NAME}/'
    rf'|(?<![{WORD}.~\\/-])\\{{2}}{NAME}\\{NAME}\\'
    rf')[^{END}]*')
SESSION_LINKS = re.compile(
    rf'(?<![^{END}])[^{END}]*?(?:claude\.ai/(?:chat|code)/|chatgpt\.com/(?:c|share)/|codex:/{{2}}threads/)[A-Za-z0-9_-]'
    rf'[^{END}]*')
SECRETS = re.compile(
    r'(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}'
    r'|(?:xox[abp]-|sk-ant-)[A-Za-z0-9_-]{20,}'
    r'|AKIA[A-Z0-9]{16}'
    r'|^-----BEGIN.*PRIVATE KEY-----$'
    r'|-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----')

Rules = namedtuple('Rules', 'strict names allowed')
Rules.__doc__ = """What is looked for: `strict` is false only under a valid `private` statement, `names` is the pattern of
the private names or None, and `allowed` holds the strings the project allows."""


def names_pattern(names):
    """The pattern of the listed names as whole words in any case, or None when there is no name."""
    listed = sorted({name for name in names if name}, key=lambda name: (-len(name), name))
    if not listed:
        return None
    return re.compile(rf'(?<![{WORD}])(?:' + '|'.join(map(re.escape, listed)) + rf')(?![{WORD}])', re.IGNORECASE)


def categories(line, rules):
    """The kinds of private information one line holds, as fixed words in a fixed order.

    A machine path or a session link is dropped only when its whole segment equals an allowed string; a
    secret-looking string and a private name are named whatever is allowed."""
    found = set()
    if SECRETS.search(line):
        found.add(SECRET)
    if rules.strict:
        if any(match.group() not in rules.allowed for match in MACHINE_PATHS.finditer(line)):
            found.add(MACHINE_PATH)
        if any(match.group() not in rules.allowed for match in SESSION_LINKS.finditer(line)):
            found.add(SESSION_LINK)
        if rules.names is not None and rules.names.search(line):
            found.add(PRIVATE_NAME)
    return tuple(sorted(found))


RANK = {'private': 0, 'unknown': 1, 'internal': 2, 'public': 3}


def effective_visibility(statement, today, option=None):
    """The visibility in force: what the manifest states while its observation is at most 30 days old, otherwise
    `unknown` with the reason, and the destination the command line names where that is the stricter side."""
    stated = (statement or {}).get('visibility')
    effective, reason, source = stated, None, 'manifest'
    if stated is None:
        effective, reason = 'unknown', 'not_stated'
    elif (today - date.fromisoformat(statement['observed_at'])).days > 30:
        effective, reason = 'unknown', 'observation_expired'
    if option is not None and RANK[option] > RANK[effective]:
        effective, reason, source = option, None, 'option'
    return {'stated': stated, 'effective': effective, 'strict': effective != 'private', 'source': source, 'reason': reason}


FileChange = namedtuple('FileChange', 'number path new_path lines binary replaced', defaults=(True, (), False, False))
FileChange.__doc__ = """One file a commit changed: its number among the changed files as Git lists them, its path,
whether the path is new, its added lines as pairs of number and text, whether Git takes it as binary and whether
bytes that are not UTF-8 were replaced."""
Commit = namedtuple('Commit', 'id message files', defaults=('', ()))
Reading = namedtuple('Reading', 'mode commits base head incomplete', defaults=((), None, None, None))
Reading.__doc__ = """What was read: the commits of a branch in their order, or for a snapshot one commit without an
id that holds every tracked file. `incomplete` is a key of INCOMPLETE when the history could not be read whole."""

INCOMPLETE = {
    'no_repository': 'the project is not in a Git repository that can be read',
    'no_base': 'the base revision cannot be read',
    'shallow': 'the checkout is shallow',
    'missing_objects': 'objects of the history are missing',
    'unanswered': 'Git did not give the history in time',
}
NOTES = {
    'not_stated': 'the manifest states no visibility for the repository, so it is checked as unknown',
    'observation_expired': 'the visibility was observed more than 30 days ago, so the repository is checked as unknown',
    'invalid_utf8': 'bytes that are not UTF-8 were replaced before this file was checked',
}
NAMES_UNREADABLE = 'the names list is there but cannot be read as UTF-8 text'
SCOPE = ('fixed patterns for machine paths, private session links, secret-looking strings and listed names; '
         'a supplement to the publication review, not a replacement')


def scan(reading, visibility, names=(), allowed=(), names_state='absent'):
    """The report of a reading under the visibility in force. `names_state` says whether the names list was `read`,
    is `absent` or is `unreadable`; names are looked for only when it was read and the visibility is not private."""
    rules = Rules(visibility['strict'], names_pattern(names) if names_state == 'read' else None, frozenset(allowed))
    naming = rules._replace(strict=True)  # a file name that would be listed anywhere is printed nowhere
    entries, binary, replaced = [], set(), {}
    notes = [{'note': visibility['reason'], 'text': NOTES[visibility['reason']]}] if visibility['reason'] else []
    for commit in () if reading.incomplete else reading.commits:
        at = {'commit': commit.id} if commit.id else {}
        kinds = sorted({kind for line in commit.message.split('\n') for kind in categories(line, rules)})
        if kinds:
            entries.append({'place': 'message', 'categories': kinds, **at})
        for change in commit.files:
            where = {**at, 'file_number': change.number} if categories(change.path, naming) else {**at, 'file': change.path}
            kinds = categories(change.path, rules) if change.new_path else ()
            if kinds:
                entries.append({'place': 'path', 'categories': list(kinds), **where})
            if change.binary:
                binary.add(change.path)
                continue
            if change.replaced:
                replaced.setdefault(change.path, where if 'file_number' in where else {'file': change.path})
            for number, line in sorted(change.lines):
                kinds = categories(line, rules)
                if kinds:
                    entries.append({'place': 'content', 'categories': list(kinds), **where, 'line': number})
    if reading.incomplete:
        entries.append({'place': 'history', 'categories': ['history_incomplete'], 'reason': INCOMPLETE[reading.incomplete]})
    notes += [{'note': 'invalid_utf8', 'text': NOTES['invalid_utf8'], **where} for where in replaced.values()]
    reasons = [NAMES_UNREADABLE] if names_state == 'unreadable' else []
    return {'ready': not entries and not reasons, 'mode': reading.mode,
            'visibility': {key: visibility[key] for key in ('stated', 'effective', 'source')},
            'base': reading.base, 'head': reading.head,
            'commits': 0 if reading.incomplete or reading.mode != 'branch' else len(reading.commits),
            'entries': entries, 'names_checked': rules.names is not None and rules.strict, 'binary_files': len(binary),
            'notes': notes, 'reasons': reasons, 'scope': SCOPE}
