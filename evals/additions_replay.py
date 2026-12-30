#!/usr/bin/env python3
"""What would `check` have said of the files each commit of a project's history added, with one agreement?

  additions_replay.py --repository DIR --until REVISION --commits N --agreement DIR

Goes over the last N first-parent commits up to REVISION, each held against its first parent, with the code `check`
uses. DIR holds the agreement as a project does, in `.project-wiki/structure.json`. Nothing is checked out and nothing in
the repository is written. The answer is JSON: the listed items with their commit, and `moved_later`, the added files
that were not listed and that a later commit of HEAD's first-parent history moved to another folder. What counts as moved
is what Git calls a rename at its own limit, contents 50% alike; two files that change places in one commit are not seen.
A file is followed when it is renamed in its folder; one that is deleted and made again is another file. Bytes are
compared as Git stores them, so `check` can answer otherwise where a checkout changes line ends or writes links as files.
Whether an item should have been listed is for a reader; whether the agreement stays the same over so many commits is the
choice of whoever runs this."""
import argparse
import json
from pathlib import Path
import posixpath
import runpy
import subprocess
import sys

SCRIPTS = Path(__file__).resolve().parents[1] / 'project-wiki/scripts'
structure = runpy.run_path(str(SCRIPTS / 'structure.py'))
adoption = runpy.run_path(str(SCRIPTS / 'adoption.py'))
SUBMODULE, NOTHING = '160000', '000000'  # what Git calls the kind of an entry


def git(repository, *arguments):
    said = subprocess.run(['git', '-C', str(repository), *arguments], input=b'', capture_output=True)
    if said.returncode:
        sys.exit(f'git {arguments[0]}: ' + said.stderr.decode('utf-8', 'replace').partition('\n')[0])
    return said.stdout.decode('utf-8', 'surrogateescape')


def changes(repository, commit):
    """({path: blob} added, {path: blob} removed) against the first parent; None for the blob of what is no regular file."""
    added, gone = {}, {}
    fields = git(repository, 'diff-tree', '-r', '-z', '--no-renames', '--no-abbrev', commit + '^1', commit).split('\0')
    for said, name in zip(fields[::2], fields[1::2]):
        old_mode, new_mode, old, new, _ = said[1:].split(' ')
        was, is_now = (mode not in (SUBMODULE, NOTHING) for mode in (old_mode, new_mode))
        if was != is_now and adoption['looked_at'](name):
            mode, blob = (new_mode, new) if is_now else (old_mode, old)
            (added if is_now else gone)[name] = blob if mode.startswith('100') else None
    return added, gone


def departures(repository, since):
    """{commit: {path: new path, or None}} of what each later commit renamed, deleted or put a submodule in the place of."""
    found, commit = {}, None
    # The settings of whoever runs this may not decide which merges are read or after how many files Git gives up.
    fields = iter(git(repository, 'log', '--first-parent', '--diff-merges=first-parent', '-z', '-M', '-l0', '--diff-filter=DRT', '--raw',
                      '--format=commit %H', f'{since}..HEAD').split('\0'))
    for field in fields:
        field = field.strip('\n')
        if field.startswith('commit '):
            commit = field[7:]
        elif field:
            _, new_mode, _, _, kind = field.split(' ')
            old, new = next(fields), next(fields) if kind.startswith('R') else None
            if kind != 'T' or new_mode == SUBMODULE:
                found.setdefault(commit, {})[old] = new
    return found


def replay(repository, until, commits, agreement):
    agreed = structure['read'](Path(agreement))
    if agreed is None:
        sys.exit(f'There is no agreement: {structure["DECLARATION"]} is not in {agreement}.')
    if git(repository, 'rev-parse', '--show-prefix').strip():
        sys.exit('Give the top folder of the repository.')
    if commits < 1:
        sys.exit('Replay at least 1 commit.')
    areas = agreed['areas']
    main = git(repository, 'rev-list', '--first-parent', '--reverse', 'HEAD').split()
    order = {commit: number for number, commit in enumerate(main)}
    last = order.get(git(repository, 'rev-parse', until + '^{commit}').strip())
    if last is None:
        sys.exit(f'{until} is not in the first-parent history of HEAD.')
    if last < commits:
        sys.exit(f'Only {last} commit{"s" * (last != 1)} up to {until} have a parent to be held against.')
    span = main[last - commits + 1:last + 1]
    entries = (entry.partition('\t') for entry in git(repository, 'ls-tree', '-r', '-z', span[0] + '^1').split('\0') if entry)
    before = {name for kind, _, name in entries if not kind.startswith(SUBMODULE) and adoption['looked_at'](name)}
    empty = git(repository, 'hash-object', '--stdin').strip()  # what an empty file is called in this repository
    items, quiet, files, touched = [], {}, 0, 0  # quiet: by commit, the added files that fit
    for commit in span:
        added, gone = changes(repository, commit)
        fresh = sorted(set(added) - adoption['only_moved'](added, gone, empty))
        items += [{'commit': commit, **item} for item in structure['additions'](areas, fresh, before)]
        quiet[commit] = [name for name in fresh if structure['fits'](structure['area_of'](areas, name), name)]
        files, touched = files + len(fresh), touched + bool(fresh)
        before = before - set(gone) | set(added)
    later, followed, left = [], {}, departures(repository, span[0])  # followed: by its name now, where a file was added
    for commit in main[order[span[0]]:]:
        names = left.get(commit, {})
        came = {name: followed.pop(name) for name in sorted(names) if name in followed}
        for old, added in came.items():
            if names[old] and posixpath.dirname(names[old]) != posixpath.dirname(old):
                later.append({**added, 'to': names[old]})
            elif names[old]:
                followed[names[old]] = added
        for name in quiet.get(commit, []):
            followed.setdefault(name, {'commit': commit, 'path': name})
    return {'from': span[0], 'until': span[-1], 'commits': len(span), 'with_additions': touched, 'added_files': files,
            'items': items, 'moved_later': later}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--until', required=True)
    parser.add_argument('--commits', type=int, required=True)
    parser.add_argument('--agreement', type=Path, required=True)
    args = parser.parse_args()
    json.dump(replay(args.repository, args.until, args.commits, args.agreement), sys.stdout, ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
