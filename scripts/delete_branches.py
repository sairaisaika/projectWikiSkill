#!/usr/bin/env python3
"""Delete remote branches from a list the owner has read: one `NAME<tab>FULL_COMMIT` per line.

A branch stays, with the reason, when the remote now holds another commit than the listed one, when the listed
commit is not in the remote's main, or when it is main, beta or stable. The list itself is the record that can
restore a branch. Nothing is deleted without `--delete`. Every branch is checked before the first is deleted, and
each push deletes only where it finds main at the checked commit, whatever repository the remote pushes to. A main
that is rewritten while a push runs is not noticed. Exit code 1 when a listed branch stays; 2, with nothing deleted,
when the list or the remote cannot be read.
"""
import argparse
from pathlib import Path
import subprocess
import sys

LONG_LIVED = ('main', 'beta', 'stable')


def git(*arguments, check=True, text=None):
    return subprocess.run(['git', *arguments], check=check, input=text, stdout=subprocess.PIPE, text=True,
                          encoding='utf-8')


def in_main(commit, main):
    code = git('merge-base', '--is-ancestor', commit, main, check=False).returncode
    if code > 1 and git('cat-file', '--batch-check', text=commit).stdout.endswith(' missing\n'):
        return False  # main was fetched whole, so a commit that is not here is not in it
    if code > 1:
        raise ValueError(f'Git could not compare {commit} with main')
    return code == 0


def reason_to_keep(name, commit, heads):
    if name in LONG_LIVED:
        return 'a long-lived branch'
    if name not in heads:
        return 'not on the remote'
    if heads[name] != commit:
        return 'its commit is not the listed one'
    return None if in_main(commit, heads['main']) else 'its commit is not in main'


def read(path, remote):
    """The commit of the remote's main, and each listed branch with its commit and the reason to keep it."""
    rows = [line.split('\t') for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    addresses = len(git('remote', 'get-url', '--push', '--all', remote).stdout.splitlines())
    if addresses != 1:
        raise ValueError(f'{remote} has {addresses} push addresses; name a remote with one')
    git('fetch', '-q', remote, 'refs/heads/main')
    heads = {ref.removeprefix('refs/heads/'): commit for commit, ref in
             (line.split('\t') for line in git('ls-remote', '--heads', remote).stdout.splitlines())}
    return heads['main'], [(name, commit, reason_to_keep(name, commit, heads)) for name, commit in rows]


def delete(name, commit, main, remote):
    """Whether the push deleted the branch; it does so only if it finds both main and the branch as checked.

    The push names main at the commit it must already have, so it cannot move main: with any other main the lease
    fails, and `--atomic` then refuses the deletion too. Git compares main once, with what the remote reports when
    the push begins; the remote itself compares only the deleted branch again.
    """
    return not git('push', '-q', '--atomic', '--no-follow-tags', f'--force-with-lease=refs/heads/main:{main}',
                   f'--force-with-lease=refs/heads/{name}:{commit}', remote,
                   f'{main}:refs/heads/main', f':refs/heads/{name}', check=False).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('list', type=Path)
    parser.add_argument('--remote', default='origin', help='the name of a remote with one push address')
    parser.add_argument('--delete', action='store_true')
    args = parser.parse_args()
    try:
        main_commit, rows = read(args.list, args.remote)
    except subprocess.CalledProcessError as error:
        # Git printed its own message, without a password that the address may hold
        print(f'nothing deleted: git {error.cmd[1]} failed', file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError) as error:
        print(f'nothing deleted: {error}', file=sys.stderr)
        return 2
    stays = 0
    for name, commit, reason in rows:
        if not reason and args.delete and not delete(name, commit, main_commit, args.remote):
            reason = 'the push failed'
        stays += bool(reason)
        print(f'kept {name}: {reason}' if reason else f'{"deleted" if args.delete else "would delete"} {name}')
    return 1 if stays else 0


if __name__ == '__main__':
    sys.exit(main())
