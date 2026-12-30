#!/usr/bin/env python3
"""What would `check` have said of the files each commit of a project's history added, with one agreement?

  additions_replay.py --repository DIR --until REVISION --commits N --agreement DIR

Goes over the last N first-parent commits up to REVISION, each held against its first parent, with the code `check`
uses. DIR holds the agreement as a project does, in `.project-wiki/structure.json`. Nothing is checked out and nothing in the repository is written. The answer is JSON: the listed items with their
commit, and `moved_later`, the added files that were not listed and that a later commit of HEAD's first-parent history
moved to another folder (Git's rename detection, half of the lines alike). Whether an item should have been listed is
for a reader; whether the agreement stays the same over so many commits is the choice of whoever runs this."""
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
SUBMODULE = '160000'


def git(repository, *arguments):
    said = subprocess.run(['git', '-C', str(repository), *arguments], input=b'', capture_output=True)
    if said.returncode:
        sys.exit(f'git {arguments[0]}: ' + said.stderr.decode('utf-8', 'replace').partition('\n')[0])
    return said.stdout.decode('utf-8', 'surrogateescape')


def changes(repository, commit):
    """({path: blob} added, {path: blob} removed) against the first parent."""
    found = {'A': {}, 'D': {}}
    fields = git(repository, 'diff-tree', '-r', '-z', '--no-renames', '--no-abbrev', commit + '^1', commit).split('\0')
    for said, name in zip(fields[::2], fields[1::2]):
        old_mode, new_mode, old, new, kind = said.split(' ')
        if kind in found and SUBMODULE not in (old_mode[1:], new_mode) and adoption['looked_at'](name):
            found[kind][name] = new if kind == 'A' else old
    return found['A'], found['D']


def moves(repository, since):
    """{commit: {path: new path}} of what each later commit moved to another folder."""
    found, commit = {}, None
    fields = iter(git(repository, 'log', '--first-parent', '-m', '-z', '-M', '--diff-filter=R', '--name-status', '--format=commit %H',
                      f'{since}..HEAD').split('\0'))
    for field in fields:
        field = field.strip('\n')
        if field.startswith('commit '):
            commit = field[7:]
        elif field.startswith('R'):
            old, new = next(fields), next(fields)
            if posixpath.dirname(old) != posixpath.dirname(new):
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
    items, quiet, files, touched = [], {}, 0, 0
    for commit in span:
        added, gone = changes(repository, commit)
        fresh = sorted(set(added) - adoption['only_moved'](added, gone, empty))
        items += [{'commit': commit, **item} for item in structure['additions'](areas, fresh, before)]
        for name in fresh:
            if structure['fits'](structure['area_of'](areas, name), name):
                quiet.setdefault(name, commit)
        files, touched = files + len(fresh), touched + bool(fresh)
        before = before - set(gone) | set(added)
    later = []
    for commit, names in sorted(moves(repository, span[0]).items(), key=lambda item: order[item[0]]):
        for old, new in sorted(names.items()):
            if old in quiet and order[commit] > order[quiet[old]]:
                later.append({'commit': quiet.pop(old), 'path': old, 'to': new})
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
