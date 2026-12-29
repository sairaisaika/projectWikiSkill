#!/usr/bin/env python3
"""Delete remote branches from a list the owner has read: one `NAME<tab>FULL_COMMIT` per line.

A branch stays, with the reason, when the remote now holds another commit than the listed one, when the listed
commit is not in the remote's main, or when it is main, beta or stable. The list itself is the record that can
restore a branch. Nothing is deleted without `--delete`. Exit code 1 when a listed branch stays.
"""
import argparse
from pathlib import Path
import subprocess
import sys

LONG_LIVED = ('main', 'beta', 'stable')


def git(*arguments, check=True):
    return subprocess.run(['git', *arguments], check=check, stdout=subprocess.PIPE, text=True, encoding='utf-8')


def reason_to_keep(name, commit, heads):
    if name in LONG_LIVED:
        return 'a long-lived branch'
    if name not in heads:
        return 'not on the remote'
    if heads[name] != commit:
        return 'its commit is not the listed one'
    if git('merge-base', '--is-ancestor', commit, heads['main'], check=False).returncode:
        return 'its commit is not in main'
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('list', type=Path)
    parser.add_argument('--remote', default='origin')
    parser.add_argument('--delete', action='store_true')
    args = parser.parse_args()
    rows = [line.split('\t') for line in args.list.read_text(encoding='utf-8').splitlines() if line.strip()]
    git('fetch', '-q', args.remote, 'refs/heads/main')
    heads = {ref.removeprefix('refs/heads/'): commit for commit, ref in
             (line.split('\t') for line in git('ls-remote', '--heads', args.remote).stdout.splitlines())}
    stays = 0
    for name, commit in rows:
        reason = reason_to_keep(name, commit, heads)
        # the lease makes the remote itself refuse a branch that moved after it was read here
        if not reason and args.delete and git('push', '-q', f'--force-with-lease=refs/heads/{name}:{commit}',
                                              args.remote, f':refs/heads/{name}', check=False).returncode:
            reason = 'the remote refused'
        stays += bool(reason)
        print(f'kept {name}: {reason}' if reason else f'{"deleted" if args.delete else "would delete"} {name}')
    return 1 if stays else 0


if __name__ == '__main__':
    sys.exit(main())
