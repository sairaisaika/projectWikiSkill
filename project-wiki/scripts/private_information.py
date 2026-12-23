"""List private information in what a branch adds, by the visibility a project states for its repository.

The rules read one line of text and answer with fixed words for the kinds it holds: a machine path, a private
session link, a secret-looking string, a private name. No function here gives back any part of the text it read,
so a report built from the answers cannot print what was found. Under a valid `private` statement only
secret-looking strings are named. This is a supplement to the publication review of the guide, not a replacement:
it knows a few fixed shapes and a list of names, and nothing else.
"""
from collections import namedtuple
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
