"""List private information in what a branch adds, by the visibility a project states for its repository.

The rules read one line of text and answer with fixed words for the kinds it holds: a machine path, a private
session link, a secret-looking string, a private name. They give back no part of the text they read, and the report
is built from their answers and from places, so it cannot print what was found. Under a valid `private` statement only
secret-looking strings are named. This is a supplement to the publication review of the guide, not a replacement:
it knows a few fixed shapes and a list of names, and nothing else.

The report is built from a reading of commits that holds plain values only, so it can be made by hand: which files
each commit changed, their added lines, and whether a file is new, binary or had bytes replaced. An entry names a
kind, a commit, a file and a line; a file whose own name would be listed is named by its number among the files the
commit changed. A name that holds line feeds is read line by line.

The reading comes from Git by a few fixed read-only queries that name objects by their ids: the commits of the
range, the trees of each commit and of its parents compared pair by pair, the numbers of the lines each pair adds,
and the blobs. No file of the work tree or the index is asked for; Git itself still reads the attributes of the
work tree, which change nothing the reading takes. Whatever Git cannot give whole, a shallow checkout or a base that
names no commit where commits are read, a missing object, an answer that is not understood or none in time, makes
the reading incomplete, which is listed and never taken for nothing found.
"""
from collections import namedtuple
from datetime import date
import re
import subprocess
from unicodedata import normalize

MACHINE_PATH, SESSION_LINK, SECRET, PRIVATE_NAME = 'machine_path', 'session_link', 'secret', 'private_name'

# A segment ends before a blank, a quote, a backtick, an angle, round or square bracket, or the end of the line.
END = r'\s"\'`<>()\[\]\u2018\u2019\u201c\u201d'
NAME = rf'[^\\/{END}]+'
# A Windows profile folder may be named with single blanks inside. An account of the other systems is not, and a
# share form with blanks would read runs of escapes in ordinary text as paths.
SPACED = rf'{NAME}(?: {NAME})*'
WORD = 'A-Za-z0-9_'
# A letter right before a path is no part of a longer word where it ends an escape for a line end or a tab, is the
# letter of a command-line flag, or ends a colour code.
AFTER = r'(?<=\\[nrt])|(?<=(?<![^\s])-[A-Za-z])|' + '|'.join(rf'(?<=\[[0-9;]{{{count}}}m)' for count in range(9))
# A slash form is the start of a path only where no longer path or word runs into it.
# The other systems write their folder one way, and a web route may well start with the same word in small letters.
ROOTED = rf'(?:(?<![{WORD}.~\\/-])|(?<=file:/{{2}})|{AFTER})'
MACHINE_PATHS = re.compile(
    rf'(?:(?:(?:(?<![{WORD}])|{AFTER})[A-Za-z]:(?:\\{{1,2}}|/)(?i:users)(?:\\{{1,2}}|/){SPACED}(?:\\{{1,2}}|/))'
    rf'|{ROOTED}/(?:home|Users)/{NAME}/'
    rf'|(?<![{WORD}.~\\/-])\\{{2}}{NAME}\\{NAME}\\'
    rf')[^{END}]*')
SESSION_LINKS = re.compile(
    rf'(?<![^{END}])[^{END}]*?(?:claude\.ai/(?:chat|code)/|chatgpt\.com/(?:c|share)/|codex:/{{2}}threads/)[A-Za-z0-9_-]'
    rf'[^{END}]*')
# A prefix inside a longer word starts no secret. No word is what ends a written escape of a string or an address, a
# colour or erase code of a terminal, or is the letter of a command-line flag: a secret right after it is read.
HEX = '[0-9A-Fa-f]'
APART = (rf'(?:(?<![{WORD}])|\\(?:[abfnrtv]|[0-7]{{1,3}}|x{HEX}{{2}}|u{HEX}{{4}}|U{HEX}{{8}})|%(?:25)*{HEX}{{2}}'
         rf'|\[[0-9;]*[mK]|(?<![{WORD}-])-[A-Za-z])')
SECRETS = re.compile(
    rf'{APART}(?:(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{{20,}}'
    r'|(?:xox[abp]-|sk-ant-)[A-Za-z0-9_-]{20,}'
    r'|AKIA[A-Z0-9]{16})'
    r'|^\ufeff?-----BEGIN.*PRIVATE KEY-----\r?$'
    r'|-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----')

Rules = namedtuple('Rules', 'strict names allowed')
Rules.__doc__ = """What is looked for: `strict` is false only under a valid `private` statement, `names` is the pattern of
the private names or None, and `allowed` holds the strings the project allows."""


def names_pattern(names):
    """The pattern of the listed names as whole words in any case, or None when there is no name. Names are kept in
    their composed form, as the lines they are looked for in are. Only the names are read in any case: beside a name
    the letters stay the ASCII ones as written, where any case would add four letters that are not ASCII."""
    listed = sorted({normalize('NFC', name) for name in names if name}, key=lambda name: (-len(name), name))
    if not listed:
        return None
    return re.compile(rf'(?<![{WORD}])(?i:' + '|'.join(map(re.escape, listed)) + rf')(?![{WORD}])')


def categories(line, rules):
    """The kinds of private information one line holds, as fixed words in a fixed order.

    A machine path or a session link is dropped only when its whole segment equals an allowed string, letter for
    letter; a secret-looking string and a private name are named whatever is allowed."""
    found = set()
    if SECRETS.search(line):
        found.add(SECRET)
    if rules.strict:
        if any(match.group() not in rules.allowed for match in MACHINE_PATHS.finditer(line)):
            found.add(MACHINE_PATH)
        if any(match.group() not in rules.allowed for match in SESSION_LINKS.finditer(line)):
            found.add(SESSION_LINK)
        if rules.names is not None and rules.names.search(line if line.isascii() else normalize('NFC', line)):
            found.add(PRIVATE_NAME)
    return tuple(sorted(found))


def kinds_of(text, rules):
    """The kinds a text holds in any of its lines, each once in the fixed order. The rules read one line, and a
    commit message or a file name may hold several: a line feed ends a line, as in a file; a carriage return before
    it stays on the line, where a line of a file loses one."""
    return sorted({kind for line in text.split('\n') for kind in categories(line, rules)})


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


FileChange = namedtuple('FileChange', 'number path new_path lines binary replaced same',
                        defaults=(True, (), False, False, None))
FileChange.__doc__ = """One file a commit changed: its number among the changed files as Git lists them, its path,
whether the path is new, its added lines as pairs of number and text, whether Git takes it as binary and whether
bytes that are not UTF-8 were replaced. `same` is given when the path itself held such bytes: whatever tells it
from another path that reads the same after they were replaced."""
Commit = namedtuple('Commit', 'id message files replaced', defaults=('', (), False))
Commit.__doc__ = """One commit: its id, its message as text, the files it changed, and whether the message held bytes
that no reading of it gives whole, so that some were replaced."""
Reading = namedtuple('Reading', 'mode commits base head incomplete bases', defaults=((), None, None, None, ()))
Reading.__doc__ = """What was read: the commits of a branch in their order, or for a snapshot one commit without an
id that holds every tracked file. `base` is the commit the branch starts after when there is one such commit, and
`bases` holds every one. `incomplete` is a key of INCOMPLETE when the history could not be read whole."""

INCOMPLETE = {
    'no_repository': 'the project is not in a Git repository that can be read',
    'git_missing': 'Git is not installed or cannot be started',
    'no_base': 'the base revision cannot be read',
    'unrelated': 'HEAD shares no commit with refs/remotes/origin/HEAD; name the base with --base',
    'twice': 'a tree of the history holds one name twice',
    'shallow': 'the checkout is shallow',
    'no_head': 'HEAD names no commit',
    'missing_objects': 'objects of the history are missing',
    'failed': 'Git could not give the history whole; objects may be missing',
    'git_too_old': 'Git 2.45 or newer is needed',
    'unanswered': 'Git did not give the history in time',
    'unexpected': 'Git gave an answer this check cannot read',
}
NOTES = {
    'not_stated': 'the manifest states no visibility for the repository, so it is checked as unknown',
    'observation_expired': 'the visibility was observed more than 30 days ago, so the repository is checked as unknown',
    'invalid_utf8': 'bytes that are not UTF-8 were replaced before this file was checked',
    'message_invalid_utf8': 'bytes that are not UTF-8 were replaced before this commit message was checked',
    'allowed_never_read': 'allowed strings, by their place in the list, that are never read as one whole machine path '
                          'or session link and so allow nothing',
}
NAMES_UNREADABLE = 'the names list is named but cannot be opened or read as UTF-8 text of at most 1 MiB'
KEPT_BACK = 'text that is not printed: it holds what private_information lists for a repository that is not private'
SCOPE = ('fixed patterns for machine paths, private session links, secret-looking strings and listed names; '
         'a supplement to the publication review, not a replacement')


# What Python writes in a quoted value for a character it does not write as itself, and a key line with text around it.
ESCAPE = re.compile(r'''\\(?:(?P<one>[\\'"nrt])|x(?P<x>[0-9A-Fa-f]{2})|u(?P<u>[0-9A-Fa-f]{4})|U(?P<U>00(?:0[0-9A-Fa-f]|10)[0-9A-Fa-f]{4}))''')
KEY_LINE_INSIDE = re.compile(r'-----BEGIN.*PRIVATE KEY-----')


def unescaped(text):
    """A text with the escapes undone that Python writes in a quoted value: a backslash before a backslash, a quote
    or one of n, r and t, and the forms with x, u and U and their hexadecimal digits. What the text as written
    already holds as a machine path or a session link is left as it is: a path with single backslashes may hold a
    folder whose name starts with one of these letters, and the reading of the text as written has judged it."""
    if chr(92) not in text:
        return text
    read = [found.span() for shapes in (MACHINE_PATHS, SESSION_LINKS) for found in shapes.finditer(text)]

    def undone(found):
        if any(start <= found.start() < end for start, end in read):
            return found.group()
        return ({'n': '\n', 'r': '\r', 't': '\t'}.get(found['one'], found['one']) if found['one']
                else chr(int(found['x'] or found['u'] or found['U'], 16)))
    return ESCAPE.sub(undone, text)


def hiding(names, allowed):
    """The test for a text `check` prints nowhere, given the pattern of the private names or None:
    one with a line that would be listed anywhere, so under the strict rules and with the names list when it can be
    read. It keeps back more than the section lists, because a text
    is printed in other writings than the one a file holds. A text is read three times: as it is; with each pair
    of backslashes as one, since an error that names a file writes each backslash of its path twice and a share
    path is only listed with single ones; and with the escapes undone that Python writes in a quoted value, since
    a letter or digit of an escape right before a path or a name hides it. A line with the marker of a key block
    anywhere in it is kept back too, where the section lists some of these lines only when the marker fills them.
    So a text with doubled escapes that is no path, and a sentence that quotes both ends of a key line, are
    replaced with the rest. For the second and third reading an allowed string that is itself read as one whole
    path or link also allows the same text with each pair of backslashes as one; a string that is never read
    whole allows nothing, as its note says."""
    naming = Rules(True, names, frozenset(allowed))
    pair, one = chr(92) * 2, chr(92)
    whole = [said for said in naming.allowed if isinstance(said, str) and (MACHINE_PATHS.fullmatch(said) or SESSION_LINKS.fullmatch(said))]
    halved = naming._replace(allowed=naming.allowed | {said.replace(pair, one) for said in whole})
    return lambda text: any(categories(line, rules) or KEY_LINE_INSIDE.search(line)
                            for form, rules in ((text, naming), (text.replace(pair, one), halved), (unescaped(text), halved))
                            for line in form.split('\n'))


def kept_back(stated):
    """The test of `hiding` with the names list of this machine and the strings the manifest allows."""
    from os import environ

    state, names = read_names(environ.get(NAMES_VARIABLE))
    return hiding(names_pattern(names) if state == 'read' else None, stated.get('allowed', ()))


def scan(reading, visibility, names=(), allowed=(), names_state='absent'):
    """The report of a reading under the visibility in force. `names_state` says whether the names list was `read`,
    is `absent` or is `unreadable`; names are looked for only when it was read and the visibility is not private."""
    rules = Rules(visibility['strict'], names_pattern(names) if names_state == 'read' else None, frozenset(allowed))
    hidden = hiding(rules.names, allowed)  # a file name no other part of the output prints is not printed here
    entries, binary, replaced = [], set(), {}
    notes = [{'note': visibility['reason'], 'text': NOTES[visibility['reason']]}] if visibility['reason'] else []
    unread = [place for place, text in enumerate(allowed, 1)
              if not isinstance(text, str) or not (MACHINE_PATHS.fullmatch(text) or SESSION_LINKS.fullmatch(text))]
    if unread:
        notes.append({'note': 'allowed_never_read', 'text': NOTES['allowed_never_read'], 'allowed': unread})
    for commit in () if reading.incomplete else reading.commits:
        at = {'commit': commit.id} if commit.id else {}
        kinds = kinds_of(commit.message, rules)
        if kinds:
            entries.append({'place': 'message', 'categories': kinds, **at})
        if commit.replaced:
            notes.append({'note': 'message_invalid_utf8', 'text': NOTES['message_invalid_utf8'], **at})
        for change in commit.files:
            where = {**at, 'file_number': change.number} if hidden(change.path) else {**at, 'file': change.path}
            kinds = kinds_of(change.path, rules) if change.new_path else ()
            if kinds:
                entries.append({'place': 'path', 'categories': kinds, **where})
            one = change.path if change.same is None else change.same
            if change.binary:
                binary.add(one)
                continue
            if change.replaced:
                replaced.setdefault(one, where if 'file_number' in where else {'file': change.path})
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
            'base': reading.base, 'bases': list(reading.bases) or [name for name in [reading.base] if name],
            'head': reading.head,
            'commits': 0 if reading.incomplete or reading.mode != 'branch' else len(reading.commits),
            'entries': entries, 'names_checked': rules.names is not None and rules.strict, 'binary_files': len(binary),
            'notes': notes, 'reasons': reasons, 'scope': SCOPE}


class Incomplete(Exception):
    """The history could not be read whole. The one argument is a key of INCOMPLETE and never anything Git said."""


SECONDS = 30
NAMES_VARIABLE = 'PROJECT_WIKI_PRIVATE_NAMES'
NAMES_LIMIT = 1 << 20
TEXT_MODES = (b'100644', b'100755', b'120000')
EMPTY_TREE = {40: '4b825dc642cb6eb9a060e54bf8d69288fbee4904',
              64: '6ef19b41225c5369f1c104d45d8d85efa9b057b53b14b4b9b939dd74decc5321'}
# Renames are not looked for, so a renamed file is a deleted and a new one; the other options pin what a
# repository's or a user's configuration could change.
RAW = ('diff-tree', '--stdin', '-r', '--no-renames', '--ignore-submodules=none', '--raw', '-z', '--no-abbrev')
PATCH = ('diff-tree', '--stdin', '-r', '--no-renames', '--ignore-submodules=none', '--text', '--indent-heuristic',
         '--diff-algorithm=myers', '--full-index', '--no-ext-diff', '--no-textconv', '--no-color', '--submodule=short',
         '--src-prefix=a/', '--dst-prefix=b/', '--no-relative', '-p', '-U0')
OBJECT_ID = re.compile(rb'[0-9a-f]{40}(?:[0-9a-f]{24})?')
HUNK = re.compile(rb'@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')
BLOCK_HEAD = (b'index ', b'--- ', b'+++ ', b'old mode ', b'new mode ', b'new file mode ', b'deleted file mode ')


def read_names(path):
    """The names list at a path as its state and names: `absent` when no file is there, `unreadable` when it is
    there and is not UTF-8 text of a sensible size, otherwise `read` with one name for each line that is not blank."""
    if not path:
        return 'absent', ()
    try:
        with open(path, 'rb') as handle:
            data = handle.read(NAMES_LIMIT + 1)
        listed = data.decode('utf-8-sig')
    except (FileNotFoundError, NotADirectoryError):
        return 'absent', ()
    except (OSError, ValueError):
        return 'unreadable', ()
    if len(data) > NAMES_LIMIT:
        return 'unreadable', ()
    return 'read', tuple(name for name in (line.strip() for line in listed.split('\n')) if name)


def answered(ask, *args, given=None, key='failed'):
    """What Git printed for a query that must succeed."""
    code, out = ask(*args, given=given)
    if code:
        raise Incomplete(key)
    return out


def commit_id(ask, revision):
    """The id of the commit a revision names, or None. The revision is handed to Git as a revision and nothing else,
    with nothing put after it that Git could read as part of it; what it names is then asked for as a commit."""
    if '\0' in revision:
        return None
    for asked in (revision, '^{commit}'):
        code, out = ask('rev-parse', '--verify', '--quiet', '--end-of-options', asked if asked == revision else named + asked)
        named = out.strip().decode('ascii', 'replace')
        if code or not OBJECT_ID.fullmatch(out.strip()):
            return None
    return named


def objects(ask, ids):
    """The type and the bytes of each object, asked for in one query. Git says `missing` with exit code 0."""
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        return {}
    out = answered(ask, 'cat-file', '--batch', '--buffer', given=''.join(name + '\n' for name in wanted).encode(),
                   key='missing_objects')
    found, at = {}, 0
    for name in wanted:
        end = out.find(b'\n', at)
        head = out[at:end].split(b' ') if end >= 0 else []
        if len(head) != 3 or head[0] != name.encode() or not head[2].isdigit():
            raise Incomplete('missing_objects')
        size = int(head[2])
        found[name] = (head[1], out[end + 1:end + 1 + size])
        at = end + size + 2
        if at > len(out):
            raise Incomplete('missing_objects')
    return found


def file_blobs(ask, ids):
    """The blobs of files. A tree may name another kind of object as a file, and that is no history to read."""
    found = objects(ask, ids)
    if any(kind != b'blob' for kind, _ in found.values()):
        raise Incomplete('unexpected')
    return found


def commit_fields(body):
    """The tree of a commit, its message as text, and whether bytes of the message were replaced. The message is read
    in the encoding the commit names and, where that gives other text, as UTF-8 as well, so that no named encoding
    hides what the bytes hold. A codec this Python lacks, or one that refuses these bytes, gives no reading; bytes
    were replaced when no reading takes the message whole."""
    head, _, message = body.partition(b'\n\n')
    fields = {}
    for line in head.split(b'\n'):
        name, _, value = line.partition(b' ')
        fields.setdefault(name, value)
    readings, whole = [], False
    for codec in dict.fromkeys((fields.get(b'encoding', b'utf-8').decode('ascii', 'replace'), 'utf-8')):
        try:
            readings.append(message.decode(codec, 'replace'))
            message.decode(codec)
            whole = True
        except Exception:  # whatever a codec does with these bytes other than give text
            pass
    return fields.get(b'tree', b'').decode('ascii', 'replace'), '\n'.join(dict.fromkeys(readings)), not whole


def raw_entries(out, pairs):
    """For each pair of trees fed to RAW, the entries that differ as (status, new mode, new id, path in bytes, old
    mode, old id), in Git's order. Each pair answers with its own line, also when nothing differs; a path is read up
    to its NUL."""
    found, at = [], 0
    for pair in pairs:
        head = pair.encode() + b'\n'
        if not out.startswith(head, at):  # Git says nothing for a pair when it cannot read one of its trees
            raise Incomplete('failed')
        at, entries = at + len(head), []
        while out.startswith(b':', at):
            end = out.find(b'\0', at)
            stop = out.find(b'\0', end + 1)
            parts = out[at + 1:end].split(b' ')
            if end < 0 or stop < 0 or len(parts) != 5 or parts[4][:1] not in (b'A', b'M', b'D', b'T'):
                raise Incomplete('unexpected')
            entries.append((parts[4][:1].decode(), parts[1], parts[3].decode(), out[end + 1:stop], parts[0], parts[2].decode()))
            at = stop + 1
        found.append(entries)
    if at != len(out):
        raise Incomplete('unexpected')
    return found


def added_numbers(out, pairs, entries):
    """For each pair of trees fed to PATCH, the numbers of the lines it adds to each entry, by the entry's place.
    Only the head of each hunk is read and its lines are passed over by their count, so no content is taken for
    structure; a path is never read from here."""
    lines, at, found = out.split(b'\n'), 0, []
    for pair, listed in zip(pairs, entries):
        if at >= len(lines) or lines[at] != pair.encode():
            raise Incomplete('failed')
        at, numbers = at + 1, []
        for status, _, blob, *_ in listed:
            added = set()
            for _ in range(2 if status == 'T' else 1):
                if at >= len(lines) or not lines[at].startswith(b'diff --git '):
                    raise Incomplete('unexpected')
                at += 1
                while at < len(lines) and lines[at].startswith(BLOCK_HEAD):
                    if lines[at].startswith(b'index ') and status == 'M' and b'..' + blob.encode() not in lines[at]:
                        raise Incomplete('unexpected')
                    at += 1
                while at < len(lines) and lines[at].startswith(b'@@ '):
                    hunk = HUNK.match(lines[at])
                    if not hunk:
                        raise Incomplete('unexpected')
                    removed, first, count = (int(part) if part is not None else 1 for part in hunk.groups())
                    added.update(range(first, first + count))
                    at, left = at + 1, removed + count
                    while left or (at < len(lines) and lines[at].startswith(b'\\')):
                        if at >= len(lines) or lines[at][:1] not in (b'+', b'-', b'\\'):
                            raise Incomplete('unexpected')
                        left -= lines[at][:1] != b'\\'
                        at += 1
            numbers.append(added)
        found.append(numbers)
    if lines[at:] != [b'']:
        raise Incomplete('unexpected')
    return found


def is_binary(content):
    """Git's own test for a binary file."""
    return b'\0' in content[:8000]


def file_change(number, entry, blobs, wanted=None, new_path=True):
    """One changed file as the report reads it. Without wanted numbers every line of the file is an added line."""
    _, mode, blob, raw_path, *_ = entry
    path = raw_path.decode('utf-8', 'replace')
    same = None if path.encode() == raw_path else raw_path
    if mode not in TEXT_MODES:  # a submodule has a path and nothing to read
        return FileChange(number, path, new_path, same=same)
    content = blobs[blob][1]
    if is_binary(content):
        return FileChange(number, path, new_path, binary=True, same=same)
    rows = content.split(b'\n')  # only LF ends a line for Git
    if rows[-1] == b'':
        rows.pop()
    try:
        content.decode('utf-8')
        replaced = False
    except UnicodeDecodeError:
        replaced = True
    numbers = range(1, len(rows) + 1) if wanted is None else sorted(number for number in wanted if 0 < number <= len(rows))
    lines = tuple((line, rows[line - 1].removesuffix(b'\r').decode('utf-8', 'replace')) for line in numbers)
    return FileChange(number, path, new_path, lines, replaced=replaced, same=same)


def read_branch(ask, base=None):
    """The commits after the base up to HEAD, each with what it adds. A commit with one parent is compared with it; a
    merge keeps only the lines that differ from every parent, which are the lines written while it was resolved."""
    if answered(ask, 'rev-parse', '--is-shallow-repository', key='no_repository').strip() != b'false':
        raise Incomplete('shallow')
    head = commit_id(ask, 'HEAD')
    if head is None:
        raise Incomplete('no_head')
    if base is None:  # every common ancestor is left out, so that no commit the remote holds is read
        remote = commit_id(ask, 'refs/remotes/origin/HEAD')
        code, out = ask('merge-base', '--all', head, remote) if remote else (1, b'')
        if code > 1:
            raise Incomplete('failed')
        starts = [name.decode() for name in out.split() if OBJECT_ID.fullmatch(name)] if not code else []
        if len(starts) != len(out.split()):
            raise Incomplete('unexpected')
        if remote and not starts:
            raise Incomplete('unrelated')
    else:
        starts = [name for name in [commit_id(ask, base)] if name]
    if not starts:
        raise Incomplete('no_base')
    listing = [row.decode().split(' ') for row in
               answered(ask, 'rev-list', '--topo-order', '--reverse', '--parents', head, *('^' + name for name in starts),
                        '--').split(b'\n') if row]
    commits = objects(ask, [name for row in listing for name in row])
    trees, messages, replaced = {}, {}, {}
    for name, (kind, body) in commits.items():
        trees[name], messages[name], replaced[name] = commit_fields(body)
        if kind != b'commit' or not OBJECT_ID.fullmatch(trees[name].encode()):
            raise Incomplete('unexpected')
    sections = {row[0]: [(trees[parent] if parent else EMPTY_TREE[len(head)]) + ' ' + trees[row[0]] for parent in row[1:] or [None]]
                for row in listing}
    pairs = list(dict.fromkeys(pair for found in sections.values() for pair in found))
    entries = dict(zip(pairs, raw_entries(answered(ask, *RAW, given=''.join(pair + '\n' for pair in pairs).encode()), pairs)
                       if pairs else []))
    # Each path of a pair with its place and its entry. Git compares a tree that holds one name twice entry by
    # entry, so nothing tells the lines of the second entry from those of the first.
    placed = {pair: {entry[3]: (place, entry) for place, entry in enumerate(found)} for pair, found in entries.items()}
    if any(len(placed[pair]) != len(found) for pair, found in entries.items()):
        raise Incomplete('twice')
    # A merge is read only where a path differs from every parent, and a patch only where a pair changes a file.
    shared = {name: set.intersection(*({entry[3] for entry in entries[pair] if entry[0] != 'D'} for pair in found))
              for name, found in sections.items()}
    patched = list(dict.fromkeys(pair for name, found in sections.items() if shared[name] for pair in found
                                 if any(entry[0] == 'M' for entry in entries[pair])))
    added = dict(zip(patched, added_numbers(answered(ask, *PATCH, given=''.join(pair + '\n' for pair in patched).encode()),
                                            patched, [entries[pair] for pair in patched]) if patched else []))
    # The blob a file had before is read too where a pair changes it: one Git takes as binary was never checked.
    blobs = file_blobs(ask, [blob for name, found in sections.items() for pair in found for entry in entries[pair]
                               if entry[3] in shared[name]
                               for mode, blob in ((entry[1], entry[2]), *([(entry[4], entry[5])] if entry[0] == 'M' else []))
                               if mode in TEXT_MODES])
    read = []
    for name in sections:
        files = []
        for number, entry in enumerate(entries[sections[name][0]], 1):
            if entry[3] not in shared[name]:
                continue
            sides = [placed[pair][entry[3]] for pair in sections[name]]
            wanted = [None if other[0] != 'M' or (other[4] in TEXT_MODES and is_binary(blobs[other[5]][1])) else added[pair][place]
                      for pair, (place, other) in zip(sections[name], sides)]
            own = None if all(lines is None for lines in wanted) else set.intersection(*(lines for lines in wanted if lines is not None))
            files.append(file_change(number, entry, blobs, own, all(other[0] == 'A' for _, other in sides)))
        read.append(Commit(name, messages[name], tuple(files), replaced[name]))
    return Reading('branch', tuple(read), starts[0] if len(starts) == 1 else None, head, bases=tuple(starts))


def read_snapshot(ask):
    """Every file HEAD tracks, whole, as one commit without an id. No commit before HEAD is asked for, so a shallow
    checkout is read like any other, and a tree that holds one name twice gives each of its entries as a file."""
    answered(ask, 'rev-parse', '--is-shallow-repository', key='no_repository')  # asked for the repository alone
    head = commit_id(ask, 'HEAD')
    if head is None:
        raise Incomplete('no_head')
    entries = []
    for row in answered(ask, 'ls-tree', '-r', '-z', '--full-tree', head).split(b'\0'):
        about, tab, path = row.partition(b'\t')
        if row and (not tab or len(about.split(b' ')) != 3):
            raise Incomplete('unexpected')
        if row:
            entries.append(('A', about.split(b' ')[0], about.split(b' ')[2].decode(), path))
    blobs = file_blobs(ask, [entry[2] for entry in entries if entry[1] in TEXT_MODES])
    files = tuple(file_change(number, entry, blobs) for number, entry in enumerate(entries, 1))
    return Reading('snapshot', (Commit(None, '', files),), None, head)


def read(ask, base=None, snapshot=False):
    """The reading of a branch or of a snapshot. Whatever goes wrong on the way is an incomplete reading with a fixed
    reason: nothing an error carries is kept, since it could hold what was read."""
    mode = 'snapshot' if snapshot else 'branch'
    try:
        return read_snapshot(ask) if snapshot else read_branch(ask, base)
    except Incomplete as error:
        return Reading(mode, incomplete=error.args[0])
    except subprocess.TimeoutExpired:
        return Reading(mode, incomplete='unanswered')
    except OSError:
        return Reading(mode, incomplete='no_repository')
    except Exception:  # an answer in a shape nobody foresaw is not a clean history
        return Reading(mode, incomplete='unexpected')


def section(wiki, root, stated, base=None, snapshot=False, option=None):
    """What `check` reports about private information for the project at root. All questions to Git share one time."""
    from os import environ

    visibility = effective_visibility(stated, wiki.visibility_today(), option)
    state, names = read_names(environ.get(NAMES_VARIABLE))
    deadline = wiki.time.monotonic() + SECONDS

    def ask(*args, given=None):
        left = deadline - wiki.time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired('git', SECONDS)
        return wiki.history_git(root, *args, timeout=left, raw=True, given=given)
    reading = read(ask, base, snapshot)
    if reading.incomplete == 'no_repository':  # a Git that does not know the fixed options refuses every question
        try:
            why = wiki.history_refusal(root, timeout=lambda: max(deadline - wiki.time.monotonic(), 1))
        except subprocess.TimeoutExpired:
            why = 'unanswered'
        except OSError:
            why = 'git_missing'
        reading = reading._replace(incomplete=why if why in ('git_too_old', 'git_missing', 'unanswered') else 'no_repository')
    return scan(reading, visibility, names, stated.get('allowed', ()), state)
