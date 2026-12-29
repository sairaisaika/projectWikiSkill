#!/usr/bin/env python3
"""Delete remote branches from a list the owner has read: one `NAME<tab>FULL_COMMIT` per line.

A branch stays, with the reason, when the remote now holds another commit than the listed one, when the listed
commit is not in the remote's main, or when it is main, beta or stable. The list itself is the record that can
restore a branch. Nothing is deleted without `--delete`. A push deletes only where it finds main at the commit that was
read, whatever repository the remote pushes to; a main that is rewritten while a push runs is not noticed. Exit code 1
when a listed branch stays or its state is unknown; 2, with nothing deleted, when the list or the remote cannot be read.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

LONG_LIVED = ('main', 'beta', 'stable')
# replaced or grafted commits exist in this clone only; a path that cannot exist stands for no graft file
ENVIRONMENT = {**os.environ, 'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_GRAFT_FILE': str(Path(__file__) / 'none')}


def git(*arguments, check=True):
    """The output lines. Git prints its own message for a failure; the one raised here leaves the address out."""
    done = subprocess.run(['git', '-c', 'protocol.version=2', *arguments], env=ENVIRONMENT, stdout=subprocess.PIPE,
                          encoding='utf-8', errors='replace')
    if check and done.returncode:
        raise ValueError(f'git {arguments[0]} failed')
    return [line for line in done.stdout.split('\n') if line]


def read_heads(remote):
    """Each branch of the remote with its commit, or with `ref: OTHER` when it is only another name."""
    heads = {}
    for line in git('ls-remote', '--symref', '--heads', remote):
        value, ref = line.split('\t')
        heads.setdefault(ref.removeprefix('refs/heads/'), value)  # Git prints the `ref:` line first
    return heads


def reason_to_keep(name, commit, heads, merged):
    if name in LONG_LIVED:
        return 'a long-lived branch'
    if name not in heads:
        return 'not on the remote'
    if heads[name].startswith('ref: '):
        return 'another name of ' + heads[name][5:]
    if heads[name] != commit:
        return 'its commit is not the listed one'
    return None if commit in merged else 'its commit is not in main'


def read(path, remote):
    """The commit of the remote's main, and each listed branch with its commit and the reason to keep it."""
    rows = [line.split('\t') for line in path.read_text(encoding='utf-8-sig').split('\n') if line.strip()]
    if any(len(row) != 2 for row in rows) or len({row[0] for row in rows}) != len(rows):
        raise ValueError('the list needs one NAME<tab>FULL_COMMIT per line and each name once')
    addresses = len(git('remote', 'get-url', '--push', '--all', remote))
    if addresses != 1:
        raise ValueError(f'{remote} has {addresses} push addresses; name a remote with one')
    if git('rev-parse', '--is-shallow-repository') != ['false']:
        raise ValueError('a shallow clone does not hold all of main')
    git('fetch', '-q', remote, 'refs/heads/main')
    heads = read_heads(remote)
    merged = set(git('rev-list', heads['main'], '--'))
    return heads['main'], [(name, commit, reason_to_keep(name, commit, heads, merged)) for name, commit in rows]


def delete(name, commit, main, remote):
    """Push the deletion so that it holds only if the push finds both main and the branch as they were read.

    The push names main at the commit it must already have, so it cannot move main: with any other main the lease
    fails, and `--atomic` then refuses the deletion too. Git compares main once, with what the remote reports when
    the push begins; the remote itself compares only the deleted branch again. `^{commit}` keeps Git from taking the
    commit for the name of a tag.
    """
    git('push', '-q', '--atomic', '--no-follow-tags', '--recurse-submodules=no',
        f'--force-with-lease=refs/heads/main:{main}', f'--force-with-lease=refs/heads/{name}:{commit}', remote,
        f'{main}^{{commit}}:refs/heads/main', f':refs/heads/{name}', check=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('list', type=Path)
    parser.add_argument('--remote', default='origin', help='the name of a remote with one push address')
    parser.add_argument('--delete', action='store_true')
    args = parser.parse_args()
    sys.stdout.reconfigure(errors='backslashreplace')
    try:
        main_commit, rows = read(args.list, args.remote)
    except (OSError, ValueError) as error:
        print(f'nothing deleted: {error}', file=sys.stderr)
        return 2
    chosen = [row for row in rows if args.delete and not row[2]]
    for name, commit, _ in chosen:
        delete(name, commit, main_commit, args.remote)
    try:
        left = read_heads(args.remote) if chosen else {}
    except ValueError:
        left = None
    for name, _, reason in rows:
        if reason:
            print(f'kept {name}: {reason}')
        elif left is None:
            print(f'unknown {name}: the remote could not be read after the push')
        elif name in left:
            print(f'kept {name}: the push did not delete it')
        else:
            print(f'{"deleted" if args.delete else "would delete"} {name}')
    return 1 if left is None or any(reason or name in left for name, _, reason in rows) else 0


if __name__ == '__main__':
    sys.exit(main())
