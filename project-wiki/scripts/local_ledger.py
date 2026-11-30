#!/usr/bin/env python3
"""Machine-local resource ledger. Inventory and plan never remove resources."""
import argparse
from datetime import date, datetime, timedelta, timezone
import hashlib
import fnmatch
import json
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys

KINDS = ('worktree', 'scratch', 'handoff', 'log', 'backup', 'download', 'cache', 'other')
LIMIT = 10000


def git(path, *args, check=True):
    result = subprocess.run(['git', '--no-pager', '-c', 'core.fsmonitor=false', '-C', str(path), *args],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30,
                            env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    if check and result.returncode:
        raise ValueError('Git information unavailable')
    return result


def repository():
    return Path(os.fsdecode(git(Path.cwd(), 'rev-parse', '--show-toplevel').stdout).strip()).resolve()


def ledger_dir(repo):
    override = os.environ.get('PROJECT_WIKI_LOCAL')
    if override:
        path = Path(override).expanduser().resolve()
    else:
        commits = git(repo, 'rev-list', '--max-parents=0', 'HEAD').stdout.splitlines()
        if not commits:
            raise ValueError('Repository needs an initial commit')
        ident = hashlib.sha256(b'\n'.join(sorted(commits))).hexdigest()[:16]
        base = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share').expanduser()
        path = (base / 'project-wiki' / ident).resolve()
    if path == repo or path.is_relative_to(repo):
        raise ValueError('Ledger directory must be outside the repository')
    return path


def load(directory):
    rows = {}
    file = directory / 'ledger.jsonl'
    if file.exists():
        with file.open(encoding='utf-8') as stream:
            for line in stream:
                record = json.loads(line)
                rows[record['path']] = record
    return rows


def append(directory, row):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (directory / 'ledger.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(row, ensure_ascii=True) + '\n')


def one_line(value):
    if not value.strip() or '\n' in value or '\r' in value:
        raise ValueError('Text must be a nonempty single line')
    return value


def retention(value):
    if value in ('keep', 'until-merged'):
        return value
    if value.startswith('days:') and value[5:].isdigit() and int(value[5:]) > 0:
        return value
    if value.startswith('until:'):
        try:
            if date.fromisoformat(value[6:]).isoformat() == value[6:]:
                return value
        except ValueError:
            pass
    raise ValueError('Invalid retention')


def worktree(path, repo):
    result = git(repo, 'worktree', 'list', '--porcelain', '-z')
    locations = [os.fsdecode(part[9:]) for part in result.stdout.split(b'\0') if part.startswith(b'worktree ')]
    return str(path) in locations


def restore(path):
    branch = git(path, 'symbolic-ref', '--quiet', '--short', 'HEAD', check=False)
    return {'branch': os.fsdecode(branch.stdout).strip() if branch.returncode == 0 else None,
            'head': os.fsdecode(git(path, 'rev-parse', 'HEAD').stdout).strip()}


def scan(path):
    """Return bounded apparent size and activity, with incomplete coverage explicit."""
    size, newest, count, incomplete = 0, 0.0, 0, False
    try:
        root = path.lstat()
        if stat.S_ISLNK(root.st_mode):
            return None, None, False
        device = root.st_dev
        stack = [(path, 0, True)]
        while stack:
            item, depth, activity = stack.pop()
            info = item.lstat()
            if stat.S_ISLNK(info.st_mode) or info.st_dev != device:
                continue
            if activity:
                newest = max(newest, info.st_mtime)
            if stat.S_ISREG(info.st_mode):
                size += info.st_size
            elif stat.S_ISDIR(info.st_mode):
                if depth >= 32:
                    incomplete = True
                    continue
                with os.scandir(item) as entries:
                    for entry in entries:
                        count += 1
                        if count > LIMIT:
                            incomplete = True
                            break
                        stack.append((Path(entry.path), depth + 1, activity and entry.name not in ('.git', 'node_modules')))
                if count > LIMIT:
                    break
            else:
                incomplete = True
    except OSError:
        incomplete = True
    return size, newest or None, not incomplete


# Well-known regenerable build/test caches. Anything else ignored (tmp/, notes, .env…) counts as possible evidence.
CACHE_DIRS = ('node_modules', '__pycache__', '.cache', '.pytest_cache', '.next', '.turbo', '.swc', '.expo',
              'test-results', 'playwright-report', 'blob-report', 'coverage', '.eslintcache', '.jest-cache')


def in_use(path):
    """True when a process of this user has its cwd inside `path`; False when none does.

    Only the current user's processes are inspected: another user's process (e.g. root) cannot be read, and treating
    every unreadable entry as "unknown" made every resource unknowable on a normal host. The limit is reported as
    evidence instead. None only when process inspection is unavailable on this platform."""
    if not sys.platform.startswith('linux') or not Path('/proc').is_dir():
        return None
    uid = os.getuid()
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        try:
            if proc.stat().st_uid != uid:
                continue
            cwd = (proc / 'cwd').resolve(strict=True)
            if cwd == path or cwd.is_relative_to(path):
                return True
        except (FileNotFoundError, PermissionError, OSError):
            continue
    return False


def facts(path, repo):
    try:
        default = git(repo, 'symbolic-ref', '--quiet', 'refs/remotes/origin/HEAD', check=False)
        ref = os.fsdecode(default.stdout).strip() if default.returncode == 0 else ''
        merged = (git(path, 'merge-base', '--is-ancestor', 'HEAD', ref, check=False).returncode if ref else 2)
        dirty = git(path, 'status', '--porcelain=v1', '-z', '--untracked-files=all').stdout.split(b'\0')
        unpushed = git(path, 'rev-list', 'HEAD', '--not', '--remotes').stdout.splitlines()
        ignored = git(path, 'ls-files', '--others', '--ignored', '--exclude-standard', '-z').stdout.split(b'\0')
        # Only well-known disposable cache directories are excluded; tmp is evidence.
        regen = regenerable(path)
        ignored = [os.fsdecode(p) for p in ignored if p and not regen(os.fsdecode(p)) and not any(
            part in CACHE_DIRS for part in os.fsdecode(p).split('/')) and not os.fsdecode(p).endswith('.tsbuildinfo')]
        return {'default_branch': ref or None, 'merged': True if merged == 0 else False if merged == 1 else None,
                'dirty_count': len([x for x in dirty if x]), 'unpushed_count': len(unpushed),
                'ignored_non_cache_count': len(ignored), 'unlanded_files': unlanded(path, ref) if ref else None}
    except (ValueError, OSError, subprocess.SubprocessError):
        return None


_HISTORY = {}
_REGEN = {}


def regenerable(path):
    """Project-declared regenerable paths (generated indexes, tool stamps) from the checkout's committed
    `.project-wiki/local-ledger.json` → {"regenerable": ["docs/MAP.md", "build/**"]}. Matching files are neither evidence
    nor unlanded work. Only the project knows which of its files are regenerated; nothing is assumed."""
    root = os.fsdecode(git(path, 'rev-parse', '--show-toplevel').stdout).strip()
    if root not in _REGEN:
        patterns = []
        cfg = Path(root) / '.project-wiki' / 'local-ledger.json'
        if cfg.is_file():
            data = json.loads(cfg.read_text(encoding='utf-8'))
            patterns = [p for p in data.get('regenerable', []) if isinstance(p, str) and p and not p.startswith('/') and '..' not in p]
        _REGEN[root] = patterns
    pats = _REGEN[root]
    return lambda name: any(fnmatch.fnmatchcase(name, p) for p in pats)


def history_blobs(path, ref):
    """Every object id reachable from the default branch (cached per repository + ref for one run)."""
    common = os.fsdecode(git(path, 'rev-parse', '--git-common-dir').stdout).strip()
    key = (str((Path(path) / common).resolve()), os.fsdecode(git(path, 'rev-parse', ref).stdout).strip())
    if key not in _HISTORY:
        out = git(path, 'rev-list', '--objects', ref).stdout
        _HISTORY[key] = {line.split(b' ', 1)[0].decode() for line in out.splitlines() if line}
    return _HISTORY[key]


def unlanded(path, ref, limit=2000):
    """How many files this worktree changes (committed since the merge base, uncommitted, or untracked) whose content
    is NOT byte-identical to the default branch now or at some point in its history. 0 = everything here already
    landed, even through a squash, rebase or integration commit that ancestry cannot see, or was later changed by others. None = could not decide (too many files, errors)."""
    try:
        base = os.fsdecode(git(path, 'merge-base', 'HEAD', ref).stdout).strip()
        changed = set(os.fsdecode(git(path, 'diff', '--name-only', '-z', base).stdout).split('\0'))
        changed |= set(os.fsdecode(git(path, 'ls-files', '--others', '--exclude-standard', '-z').stdout).split('\0'))
        changed.discard('')
        regen = regenerable(path)
        changed = {c for c in changed if not regen(c)}
        if len(changed) > limit:
            return None
        count = 0
        history = None
        for name in changed:
            target = Path(path) / name
            want = git(path, 'rev-parse', '--verify', '--quiet', f'{ref}:{name}', check=False)
            want = os.fsdecode(want.stdout).strip() if want.returncode == 0 else None
            have = os.fsdecode(git(path, 'hash-object', '--', name).stdout).strip() if target.is_file() else None
            if have == want:
                continue
            # Landed earlier and changed since by others: this exact content was in the default branch at some point.
            if have is not None:
                if history is None:
                    history = history_blobs(path, ref)
                if have in history:
                    continue
            count += 1
        return count
    except (ValueError, OSError, subprocess.SubprocessError):
        return None


def inventory(directory, repo, roots):
    rows = load(directory)
    for root in roots:
        root = Path(root).expanduser().resolve(strict=True)
        for count, child in enumerate(root.iterdir(), 1):
            if count > LIMIT:
                raise ValueError('Root exceeds entry limit; choose a narrower root')
            name = str(child.absolute())
            rows.setdefault(name, {'path': name, 'status': 'unregistered'})
    output = []
    for name, record in sorted(rows.items()):
        path = Path(name)
        row = dict(record)
        row['exists'] = path.exists() or path.is_symlink()
        row['size_bytes'], row['newest_mtime'], row['scan_complete'] = scan(path) if row['exists'] else (None, None, True)
        row['in_use'] = in_use(path) if row['exists'] else False
        row['worktree'] = worktree(path, repo) if row['exists'] and path.is_dir() else False
        row['git'] = facts(path, repo) if row['worktree'] else None
        evidence = []
        unregistered = record.get('status') == 'unregistered'
        if unregistered:
            evidence.append('unregistered: no recorded purpose or retention')
        if record.get('status', 'active') not in ('active', 'unregistered'):
            verdict = 'needs-owner'
            evidence.append('inactive ledger record')
        elif unregistered and not row['worktree']:
            # Without a git worktree there is no landed/unlanded evidence; only the owner knows what it is for.
            verdict = 'needs-owner'
        elif not row['exists']:
            verdict = 'needs-owner'; evidence.append('resource missing')
        elif not row['scan_complete'] or row['in_use'] is None:
            verdict = 'needs-owner'; evidence.append('scan or process use unknown')
        elif row['in_use']:
            verdict = 'keep'; evidence.append("in use by one of this user's processes")
        elif row['worktree'] and row['git'] and row['git']['merged'] is not None and not row['git']['ignored_non_cache_count'] \
                and row['git']['unlanded_files'] == 0 and (row['git']['dirty_count'] or row['git']['unpushed_count'] or not row['git']['merged']) \
                and not row['in_use'] and not (row['newest_mtime'] and datetime.now(timezone.utc).timestamp() - row['newest_mtime'] < 86400):
            verdict = 'reclaimable'
            evidence.append('landed by content: every changed and untracked file is byte-identical to the default branch now or in its history')
            row['landed_by_content'] = True
        elif row['worktree'] and (row['git'] is None or row['git']['merged'] is not True or
                row['git']['dirty_count'] or row['git']['unpushed_count'] or row['git']['ignored_non_cache_count']):
            g = row['git'] or {}
            verdict = 'needs-owner'; evidence.append('git: ' + (', '.join(f for f in (
                'evidence incomplete' if not g or g.get('merged') is None else '',
                f"{g['dirty_count']} uncommitted" if g.get('dirty_count') else '',
                f"{g['unpushed_count']} commits on no remote" if g.get('unpushed_count') else '',
                f"{g['ignored_non_cache_count']} ignored non-cache files" if g.get('ignored_non_cache_count') else '',
                f"{g['unlanded_files']} files differ from the default branch" if g.get('unlanded_files') else '') if f) or 'not merged'))
        elif record.get('kind') == 'worktree' and not row['worktree']:
            verdict = 'needs-owner'; evidence.append('registered worktree not found in repository')
        elif row['newest_mtime'] and datetime.now(timezone.utc).timestamp() - row['newest_mtime'] < 86400:
            verdict = 'keep'; evidence.append('activity within the last day')
        else:
            # An unregistered worktree has no declared retention; treat it as until-merged (the facts above already proved
            # it clean, pushed and evidence-free), so a backlog nobody registered can still be sorted by evidence.
            policy = record.get('retention') or 'until-merged'
            expired = (policy.startswith('days:') and date.today() >= date.fromisoformat(record['created'][:10]) + timedelta(days=int(policy[5:]))) or (policy.startswith('until:') and date.today() >= date.fromisoformat(policy[6:]))
            if policy == 'keep':
                verdict = 'keep'; evidence.append('retention is keep')
            elif row['worktree'] and row['git']['merged'] and (policy == 'until-merged' or expired):
                verdict = 'reclaimable'; evidence.append('merged, clean, inactive and retention met')
            elif expired and not row['worktree']:
                verdict = 'needs-owner'; evidence.append('expired non-worktree content needs owner review')
            else:
                verdict = 'keep'; evidence.append('retention not yet met')
        if row['in_use'] is False:
            evidence.append("other users' processes not inspected")
        row.update(verdict=verdict, evidence=evidence)
        output.append(row)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    reg = sub.add_parser('register')
    reg.add_argument('path'); reg.add_argument('--kind', choices=KINDS, required=True)
    reg.add_argument('--purpose', required=True); reg.add_argument('--task', default='')
    reg.add_argument('--retention', default='keep')
    for command in ('inventory', 'plan'):
        p = sub.add_parser(command); p.add_argument('--root', action='append', default=[]); p.add_argument('--json', action='store_true')
    note = sub.add_parser('note'); note.add_argument('path'); note.add_argument('text')
    status = sub.add_parser('status'); status.add_argument('path'); status.add_argument('value', choices=('active', 'removed'))
    sub.add_parser('index')
    args = parser.parse_args(argv)
    try:
        repo = repository(); directory = ledger_dir(repo)
        if args.command == 'register':
            path = Path(args.path).expanduser().absolute()
            row = {'path': str(path), 'kind': args.kind, 'purpose': one_line(args.purpose),
                   'task': one_line(args.task) if args.task else '', 'created': datetime.now(timezone.utc).isoformat(),
                   'retention': retention(args.retention), 'status': 'active', 'notes': []}
            if worktree(path, repo): row['restore'] = restore(path)
            append(directory, row); print('Registered:', path)
        elif args.command in ('note', 'status'):
            path = str(Path(args.path).expanduser().absolute()); rows = load(directory)
            if path not in rows: raise ValueError('Resource is not registered')
            row = rows[path]
            if args.command == 'note': row.setdefault('notes', []).append(one_line(args.text))
            else: row['status'] = args.value
            append(directory, row); print('Recorded:', path)
        elif args.command == 'index':
            rows = load(directory); lines = ['# Local resource ledger', '']
            for kind in KINDS:
                selected = [r for r in rows.values() if r.get('kind') == kind]
                if selected:
                    lines.extend(['## ' + kind, ''])
                    for row in selected:
                        lines.extend(['- ' + row['path'], '  - Purpose: ' + row['purpose'], '  - Task: ' + (row['task'] or '(none)'), '  - Retention: ' + row['retention'], '  - Status: ' + row.get('status', 'active')])
                        lines.extend('  - Note: ' + n for n in row.get('notes', []))
                    lines.append('')
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            (directory / 'LOCAL.md').write_text('\n'.join(lines) + '\n', encoding='utf-8'); print(directory / 'LOCAL.md')
        else:
            rows = inventory(directory, repo, args.root)
            if args.command == 'plan':
                plans = []
                for row in rows:
                    if row['verdict'] != 'reclaimable': continue
                    path = row['path']
                    # A tree that landed by content still has uncommitted copies of those files, so plain `remove` refuses;
                    # --force is only offered when every changed and untracked file is byte-identical to the default branch.
                    force = ['--force'] if row.get('landed_by_content') else []
                    removal = ['git', '-C', str(repo), 'worktree', 'remove', *force, '--', path] if row['worktree'] else ['rm', '-r', '--', path]
                    saved = restore(Path(path)) if row['worktree'] else row.get('restore')
                    restore_cmd = ['git', '-C', str(repo), 'worktree', 'add', '--detach', '--', path, saved['head']] if saved else None
                    plans.append({'path': path, 'remove': shlex.join(removal), 'restore': shlex.join(restore_cmd) if restore_cmd else None, 'restore_info': saved,
                                  'basis': '; '.join(row['evidence'])})
                if args.json: print(json.dumps(plans, indent=2))
                else:
                    for plan in plans: print('REMOVE (not executed):', plan['remove'], '\nRESTORE:', plan['restore'] or 'not recorded', '\nBASIS:', plan['basis'])
            elif args.json: print(json.dumps(rows, indent=2))
            else:
                for row in rows[:200]: print(f"{row['verdict']}: {row['path']} — {', '.join(row['evidence'])}; exists={row['exists']} size={row['size_bytes']} newest={row['newest_mtime']} in_use={row['in_use']} git={row['git']}")
                if len(rows) > 200: print(f'{len(rows) - 200} more rows; use --json for all')
        return 0
    except (ValueError, OSError, KeyError, json.JSONDecodeError, subprocess.SubprocessError) as exc:
        print('local ledger:', exc, file=sys.stderr); return 1


if __name__ == '__main__':
    sys.exit(main())
