"""Revision-bound native wiki context, delegation and diff reconciliation.

Capture and capture-return run an explicit caller-supplied native command, with
opt-in and no shell. Other operations inspect projections and Git, except saved-only
show views, which do not inspect live inputs. Explicit update-state --apply edits only its source-bound Wiki page; other operations never edit project sources,
installs hooks, executes wiki check commands or certifies a worker's claims.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import importlib.util
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile

MAX_REPORT = 4 * 1024 * 1024


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def report_hash(report: dict) -> str:
    return sha(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8'))


def read_json(path: Path) -> dict:
    if path.stat().st_size > MAX_REPORT:
        raise ValueError('Report exceeds the 4 MiB transport budget; nothing was truncated')
    value = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(value, dict):
        raise ValueError('Report must be an object')
    return value


def relative(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError('Expected a repository-relative path string')
    p = PurePosixPath(value)
    if not value or p.is_absolute() or '..' in p.parts or '\\' in value or ':' in value or p.as_posix() != value:
        raise ValueError('Expected a normalized repository-relative path')
    return value


def within(root: Path, name: str) -> Path:
    path = root / relative(name)
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Input escapes the selected checkout')
    return path


NATIVE_ROUTER_DECLARATION = '.project-wiki/native-router.json'
MAX_NATIVE_ROUTER_DECLARATION = 64 * 1024


def declared_native_router(root: Path) -> tuple[list[str], list[str]]:
    """The project's reviewed native router prefix, committed once instead of retyped by every worker.

    Returns (argv, runtime inputs). The declaration file is itself a runtime input, so a capture made
    through it goes stale when the declaration changes. It grants no execution: callers still pass
    --allow-native-execution, and Wiki text is still never read as a command."""
    root = Path(root).resolve()
    literal = root / NATIVE_ROUTER_DECLARATION
    path = within(root, NATIVE_ROUTER_DECLARATION)
    hint = (f'Pass --native-argv and --runtime-input, or commit a reviewed {NATIVE_ROUTER_DECLARATION} '
            'holding "argv" (program prefix) and "runtime_inputs"')
    if path != literal or literal.is_symlink() or literal.parent.is_symlink():
        raise ValueError(f'{NATIVE_ROUTER_DECLARATION} must be a regular project file')
    try:
        revision = head(root)
        record = git(root, 'ls-tree', '-l', '-z', revision, '--', NATIVE_ROUTER_DECLARATION)
        if not record or not path.is_file():
            raise ValueError(hint)
        fields, _, name = record.rstrip(b'\0').partition(b'\t')
        mode, kind, blob, size = fields.split()
        if name.decode('utf-8') != NATIVE_ROUTER_DECLARATION or kind != b'blob' or mode not in (b'100644', b'100755'):
            raise ValueError(f'{NATIVE_ROUTER_DECLARATION} must be a regular file committed in HEAD')
        if int(size) > MAX_NATIVE_ROUTER_DECLARATION:
            raise ValueError(f'{NATIVE_ROUTER_DECLARATION} exceeds 64 KiB')
        committed = git(root, 'cat-file', 'blob', blob.decode('ascii'))
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError(hint) from exc
    with path.open('rb') as stream:
        current = stream.read(MAX_NATIVE_ROUTER_DECLARATION + 1)
    # Allow Git's line-ending conversion on Windows; read the committed bytes only.
    if current.replace(b'\r\n', b'\n') != committed.replace(b'\r\n', b'\n'):
        raise ValueError(f'{NATIVE_ROUTER_DECLARATION} differs from HEAD; commit or restore it before using the default')
    value = json.loads(committed.decode('utf-8-sig'))
    if not isinstance(value, dict) or set(value) - {'argv', 'runtime_inputs', 'note'}:
        raise ValueError(f'{NATIVE_ROUTER_DECLARATION} must be an object with only "argv", "runtime_inputs" and "note"')
    argv, inputs = value.get('argv'), value.get('runtime_inputs')
    if not isinstance(argv, list) or not argv or not all(isinstance(x, str) and x for x in argv):
        raise ValueError(f'{NATIVE_ROUTER_DECLARATION} "argv" must be a non-empty list of non-empty strings')
    if not isinstance(inputs, list) or not inputs:
        raise ValueError(f'{NATIVE_ROUTER_DECLARATION} "runtime_inputs" must list the files the native router reads')
    return argv, list(dict.fromkeys([*(relative(x) for x in inputs), NATIVE_ROUTER_DECLARATION]))


def native_program(args) -> tuple[list[str], list[str], str | None]:
    """Explicit --native-argv wins; otherwise the committed declaration, plus any extra --runtime-input."""
    if args.native_argv is not None:
        return json.loads(args.native_argv), args.runtime_input, None
    argv, declared = declared_native_router(args.root)
    return argv, list(dict.fromkeys([*declared, *args.runtime_input])), NATIVE_ROUTER_DECLARATION


def file_hash(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(256 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def artifact_snapshot(paths: list[str] | None) -> dict[str, str]:
    """Hash only explicitly selected existing real files; never copy contents."""
    if paths is None:
        paths = []
    if not isinstance(paths, list) or not all(isinstance(x, str) and x and '\0' not in x for x in paths):
        raise ValueError('Preserved artifact selection must be a list of absolute file paths')
    result = {}
    # Ordinals follow this checkpoint's list, not necessarily original CLI order.
    for ordinal, name in enumerate(paths, 1):
        item = f' (selection item {ordinal})'
        path = Path(name)
        try:
            if not path.is_absolute() or '..' in path.parts or path.is_symlink():
                raise ValueError('Preserved artifact must be an absolute real file, not an alias' + item)
            resolved = path.resolve(strict=True)
            if path != resolved or not resolved.is_file():
                raise ValueError('Preserved artifact must be an existing real file' + item)
            digest = file_hash(resolved)
        except OSError as error:
            raise ValueError('Selected artifact is missing or unreadable' + item) from error
        if digest is None:
            raise ValueError('Selected artifact is not a file' + item)
        result[str(resolved)] = digest
    return dict(sorted(result.items()))


def artifact_fields(value: dict, *, native_paths: bool = True) -> tuple[list[str], dict[str, str]]:
    paths = value.get('preserve_artifacts', [])
    hashes = value.get('preserved_artifact_hashes', {})
    if (not isinstance(paths, list) or not all(isinstance(x, str) and x and '\0' not in x for x in paths)
            or paths != sorted(set(paths)) or not isinstance(hashes, dict) or set(hashes) != set(paths)):
        raise ValueError('Preserved artifact policy or saved hash record is invalid/missing')
    for name in paths:
        if native_paths and (not Path(name).is_absolute() or '..' in Path(name).parts):
            raise ValueError('Preserved artifact policy requires absolute paths')
        digest = hashes[name]
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('Preserved artifact saved hash is invalid')
    return paths, hashes


def check_artifact_return(before: dict, after: dict) -> None:
    old_paths, old_hashes = artifact_fields(before)
    paths, hashes = artifact_fields(after)
    if old_paths != paths:
        raise ValueError('Preserved artifact selection differs between start and return')
    if old_hashes != hashes:
        raise ValueError('Preserved artifact bytes changed between start and return')


def artifact_observation(value: dict, status: str = 'captured', *, native_paths: bool = True) -> dict:
    try:
        paths, hashes = artifact_fields(value, native_paths=native_paths)
    except ValueError:
        return {'status': 'unavailable', 'meaning': 'Selected artifact hash record is invalid/missing; recapture before dispatch.'}
    return {'status': status if paths else 'not_requested', 'paths': paths,
            'captured_sha256': hashes, 'continuous_monitoring': False, 'write_prevention': False,
            'limits': 'Selected bytes at observation boundaries only. Not original provenance, continuous immutability, a sandbox, semantic accuracy or business acceptance. Unselected files and changes restored between observations are not detected.'}


def git(root: Path, *args: str) -> bytes:
    # Avoid user fsmonitor hooks and diff/pager helpers. No Git write commands.
    return subprocess.check_output(['git', '--no-pager', '-c', 'core.fsmonitor=false',
                                    '-c', 'core.quotepath=false', '-C', str(root), *args],
                                   stderr=subprocess.PIPE, timeout=30)


def head(root: Path) -> str:
    return git(root, 'rev-parse', '--verify', 'HEAD').decode().strip()


def untracked(root: Path) -> list[str]:
    return [x.decode('utf-8') for x in git(root, 'ls-files', '--others', '--exclude-standard', '-z').split(b'\0') if x]


def input_snapshot(root: Path, wiki_root: str, runtime_inputs: list[str]) -> dict:
    wiki = within(root, wiki_root)
    if not wiki.is_dir():
        raise ValueError('Native wiki directory is unavailable')
    paths = set(runtime_inputs)
    for path in wiki.rglob('*.md'):
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError('Wiki input escapes checkout')
        paths.add(path.relative_to(root).as_posix())
    hashes = {}
    for name in sorted(paths):
        path = within(root, name)
        if not path.is_file():
            raise ValueError('Declared wiki/runtime input is missing')
        hashes[name] = file_hash(path)
    return {'head': head(root), 'inputs': hashes}


def peer_snapshot(peers: dict[str, str]) -> dict:
    result = {}
    for alias, folder in peers.items():
        if '/' in relative(alias):
            raise ValueError('Peer alias must be one path component')
        path = Path(folder).resolve()
        available = path.is_dir()
        result[alias] = {'root': str(path), 'available': available, 'head': head(path) if available else None}
    return result


def check_peer_namespace(root: Path, peers: dict, root_files=()) -> None:
    """Keep one physical source per existing root/alias label; never guess precedence."""
    for alias in peers:
        if '/' in relative(alias):
            raise ValueError('Peer alias must be one path component')
        path = root / alias
        if (path.exists() or path.is_symlink()
                or any(relative(name).partition('/')[0] == alias for name in root_files)):
            raise ValueError('Root/peer namespace collision; select a distinct explicit peer alias and recapture')


def source_hash(root: Path, name: str, peers: dict) -> str | None:
    relative(name)
    check_peer_namespace(root, peers)
    alias, _, rest = name.partition('/')
    if alias in peers:
        peer = peers[alias]
        return file_hash(within(Path(peer['root']), rest)) if peer['available'] and rest else None
    return file_hash(within(root, name))


def validate_native(report: dict, query: str, files: list[str], root: Path, wiki_root: str) -> None:
    if report.get('query') != query:
        raise ValueError('Native query does not match the requested task')
    for name in ('cards', 'impact', 'omitted', 'placementIssues'):
        if not isinstance(report.get(name), list):
            raise ValueError('Unsupported native task-card report')
    if not isinstance(report.get('limits'), str) or not report['limits']:
        raise ValueError('Native evidence limits are required')
    actual = [row['file'] for row in report['impact']]
    if len(actual) != len(set(actual)) or set(actual) != set(files):
        missing=sorted(set(files)-set(actual)); extra=sorted(set(actual)-set(files))
        detail=lambda items: json.dumps(items[:5],ensure_ascii=True)+(f' (+{len(items)-5} more)' if len(items)>5 else '')
        raise ValueError('Native impact omitted or substituted requested files: '
                         f'requested={len(files)}, returned={len(actual)}, '
                         f'missing={detail(missing)}, unexpected={detail(extra)}, duplicates={len(actual)-len(set(actual))}')
    wiki = within(root, wiki_root)
    for card in report['cards']:
        if not isinstance(card.get('title'), str):
            raise ValueError('Native card title is missing')
        if not within(wiki, card['path']).is_file():
            raise ValueError('Native feature page is unavailable')
    for row in report['impact']:
        relative(row['file'])
        if not isinstance(row.get('unregistered'), bool) or not isinstance(row.get('pages'), list):
            raise ValueError('Native registration state must be explicit')
        if not row['unregistered'] and not row['pages']:
            raise ValueError('Empty registered impact is not evidence of no impact')
        for page in row['pages']:
            if not within(wiki, page['path']).is_file():
                raise ValueError('Native satellite page is unavailable')


def compare_native_sources(report: dict, pointer: str | None, root: Path, head: str, peers: dict) -> dict:
    """Compare caller-selected native observations, not physical reads or deployment fitness.

    The optional JSON pointer is adapter configuration supplied by the caller, never
    a command taken from project text. Each selected record has root/revision; record
    labels are deliberately opaque so projects keep their native repository names.
    """
    if pointer is None:
        return {'status': 'not_requested', 'meaning': 'Native source observations have not been compared with declared checkouts.'}
    if not isinstance(pointer, str) or not pointer.startswith('/'):
        raise ValueError('Native source context requires a nonempty JSON pointer')
    observed = report
    for token in pointer[1:].split('/'):
        if any(not part or part[0] not in '01' for part in token.split('~')[1:]):
            raise ValueError('Native source context contains an invalid JSON pointer escape')
        token = token.replace('~1', '/').replace('~0', '~')
        if isinstance(observed, dict) and token in observed:
            observed = observed[token]
        elif (isinstance(observed, list) and token.isascii() and token.isdecimal()
              and (token == '0' or not token.startswith('0')) and int(token) < len(observed)):
            observed = observed[int(token)]
        else:
            raise ValueError('Declared native source context is unavailable')
    if not isinstance(observed, dict) or not observed:
        raise ValueError('Native source observations must be a nonempty object')
    selected = [('root', {'root': str(root.resolve()), 'head': head, 'available': True})]
    selected.extend(('peer:' + alias, row) for alias, row in peers.items())
    if any(not row['available'] for _, row in selected):
        raise ValueError('Selected checkout is unavailable for native source comparison')
    selected_roots = {str(Path(row['root']).resolve()) for _, row in selected}
    by_root = {}
    for row in observed.values():
        if not isinstance(row, dict) or not isinstance(row.get('root'), str) or not row['root']:
            continue  # Cannot satisfy a selected identity; unrelated optional context is not a gate.
        try:
            folder = str(Path(row['root']).resolve())
        except (OSError, ValueError):
            continue  # Malformed paths cannot satisfy a selected identity.
        if folder not in selected_roots:
            continue
        if not isinstance(row.get('revision'), str) or not row['revision']:
            raise ValueError('Native source identity is unavailable or malformed')
        revision = row['revision']
        if folder in by_root and by_root[folder] != revision:
            raise ValueError('Native source observations disagree about one checkout')
        by_root[folder] = revision
    matched = {}
    for alias, row in selected:
        folder = str(Path(row['root']).resolve())
        if by_root.get(folder) != row['head']:
            raise ValueError('Native source observation does not match a selected checkout')
        matched[alias] = {'root': folder, 'head': row['head']}
    return {'status': 'matched', 'pointer': pointer, 'checkouts': matched,
            'meaning': 'Reported checkout identities match selected snapshots; physical reads, correct deployment pairing, agent use and semantic accuracy remain unverified.'}


def capture(root: Path, query: str, files: list[str], program: list[str], runtime_inputs: list[str],
            *, wiki_root: str = 'docs/wiki', allow_execution: bool = False, peers: dict[str, str] | None = None,
            native_source_context: str | None = None, preserve_artifacts: list[str] | None = None,
            reviewed_runtime_inputs: dict[str, str] | None = None) -> dict:
    root = root.resolve()
    if not allow_execution:
        raise ValueError('Native execution requires explicit opt-in; wiki text is never executable configuration')
    if not isinstance(program, list) or not program or not all(isinstance(x, str) and x for x in program):
        raise ValueError('--native-argv must be a non-empty JSON program prefix; the helper appends query --json --files')
    if not runtime_inputs:
        raise ValueError('Declare native argv and its reviewed runtime inputs: missing --runtime-input')
    if not query.strip() or query.startswith('-'):
        raise ValueError('A non-option task query is required')
    files = sorted(set(relative(f) for f in files))
    before = input_snapshot(root, wiki_root, runtime_inputs)
    if (reviewed_runtime_inputs is not None
            and (set(reviewed_runtime_inputs) != set(runtime_inputs)
                 or {name: before['inputs'].get(name) for name in runtime_inputs} != reviewed_runtime_inputs)):
        raise ValueError('Declared native runtime inputs differ from the reviewed return baseline')
    peer_before = peer_snapshot(peers or {})
    check_peer_namespace(root, peer_before)
    artifact_before = artifact_snapshot(preserve_artifacts)
    source_before = {name: source_hash(root, name, peer_before) for name in files}
    if (reviewed_runtime_inputs is not None
            and any(file_hash(within(root, name)) != old for name, old in reviewed_runtime_inputs.items())):
        raise ValueError('Declared native runtime inputs changed before native execution')
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        result = subprocess.run([*program, query, '--json', '--files', *files], cwd=root,
                                stdout=stdout, stderr=stderr, timeout=60, shell=False)
        if stdout.tell() > MAX_REPORT:
            raise ValueError('Native report exceeds budget; no context was silently truncated')
        stdout.seek(0)
        raw = stdout.read()
        # Never reflect native exception text or ambient credentials into a packet.
        stderr_bytes = stderr.tell()
    after = input_snapshot(root, wiki_root, runtime_inputs)
    if artifact_before != artifact_snapshot(list(artifact_before)):
        raise ValueError('Preserved artifact changed during native capture')
    if before != after or peer_before != peer_snapshot(peers or {}):
        raise ValueError('Wiki/runtime inputs changed during native capture; retry from a stable snapshot')
    if any(source_hash(root, name, peer_before) != digest for name, digest in source_before.items()):
        raise ValueError('Selected source files changed during native capture; retry from a stable snapshot')
    report = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(report, dict):
        raise ValueError('Native report must be an object')
    validate_native(report, query, files, root, wiki_root)
    native_sources = compare_native_sources(report, native_source_context, root, before['head'], peer_before)
    return {'schema_version': 1, 'kind': 'native-wiki-capture', 'root': str(root),
            'wiki_root': wiki_root, 'query': query, 'files': files,
            'base': before, 'runtime_inputs': runtime_inputs,
            'native_argv': program, 'native_exit_code': result.returncode,
            'peers': peer_before,
            'baseline_peer_untracked': {alias: untracked(Path(row['root'])) if row['available'] else []
                                        for alias, row in peer_before.items()},
            'native_stderr_bytes': stderr_bytes, 'native_report_sha256': sha(raw),
            'native_report_canonical_sha256': report_hash(report),
            'native_report': report, 'baseline_untracked': untracked(root),
            'native_source_context': native_source_context, 'native_source_comparison': native_sources,
            'preserve_artifacts': list(artifact_before), 'preserved_artifact_hashes': artifact_before,
            'planned_source_hashes': source_before,
            'evidence': {'context_generated': True, 'context_delivered': 'unverified',
                         'agent_use': 'unverified', 'semantic_accuracy': 'unverified',
                         'runtime_acceptance': 'unverified'},
            'limits': ['native command may write its own local task stamp',
                       'declared runtime input closure, not an inferred import graph',
                       'unsigned local projection; not a trust or completion certificate']}


def check_capture(value: dict, *, require_current: bool = True) -> Path:
    if value.get('kind') != 'native-wiki-capture' or value.get('schema_version') != 1:
        raise ValueError('Expected a native wiki capture')
    root = Path(value['root']).resolve()
    artifact_paths, artifact_hashes = artifact_fields(value)
    if require_current and artifact_snapshot(artifact_paths) != artifact_hashes:
        raise ValueError('Preserved artifact changed after capture')
    if 'prepared_reading' in value and report_hash(value['prepared_reading']) != value.get('prepared_reading_sha256'):
        raise ValueError('Prepared reading was changed; prepare a new context')
    if report_hash(value['native_report']) != value.get('native_report_canonical_sha256'):
        raise ValueError('Native context was changed after capture; regenerate instead of editing its projection')
    if require_current and input_snapshot(root, value['wiki_root'], value['runtime_inputs']) != value['base']:
        raise ValueError('Capture is stale for this checkout or wiki/runtime inputs')
    reading = value.get('prepared_reading', {})
    if require_current and 'term_declaration_sha256' in reading:
        terms = terms_module()
        actual = term_declaration_digest(terms.declaration_bytes(root))
        if actual != reading['term_declaration_sha256']:
            raise ValueError(f'Capture is stale: {terms.DECLARATION} changed')
    peers = value.get('peers', {})
    if require_current:
        check_peer_namespace(root, peers)
    if require_current and peers != peer_snapshot({alias: row['root'] for alias, row in peers.items()}):
        raise ValueError('Peer checkout identity changed after capture')
    if require_current and any(source_hash(root, name, peers) != old for name, old in value['planned_source_hashes'].items()):
        raise ValueError('Captured source files changed after capture')
    validate_native(value['native_report'], value['query'], value['files'], root, value['wiki_root'])
    expected_sources = compare_native_sources(value['native_report'], value.get('native_source_context'),
                                              root, value['base']['head'], peers)
    if value.get('native_source_context') is not None and 'native_source_comparison' not in value:
        raise ValueError('Strict native source comparison is missing; recapture before dispatch')
    if value.get('native_source_comparison', expected_sources) != expected_sources:
        raise ValueError('Native source comparison changed after capture')
    return root


def start(value: dict, task_id: str, owner: str, outcome: str, allowed: list[str],
          acceptance: list[str], capabilities: list[str], *, read_only: bool = False) -> dict:
    root = check_capture(value)
    if not all(isinstance(x, str) and x.strip() for x in [task_id, owner, outcome, *acceptance, *capabilities]):
        raise ValueError('Task identity, outcome and nonempty acceptance/capability entries are required')
    if not acceptance or not capabilities:
        raise ValueError('Explicit user-visible capabilities and exit evidence are required')
    allowed = sorted(set(relative(f) for f in allowed))
    if read_only and allowed:
        raise ValueError('Read-only tasks cannot grant editing paths')
    if not read_only and not allowed:
        raise ValueError('Editing tasks require explicit allowed files; use --read-only for a review')
    if not read_only and not set(value['files']).issubset(allowed):
        raise ValueError('Allowed files cannot omit the planned files')
    packet = {'schema_version': 1, 'kind': 'wiki-work-packet', 'task_id': task_id, 'owner': owner,
            'root': str(root), 'base_sha': value['base']['head'], 'outcome': outcome,
            'access': 'read_only' if read_only else 'edit',
            'allowed_files': allowed, 'acceptance': acceptance, 'capabilities': capabilities,
            'context': value, 'dispatch': 'not performed',
            'return_requirements': [('read-only: no repository edits; findings requiring changes go to a separately scoped task'
                                     if read_only else 'actual diff and exact source revision'),
                                    'capability evidence or explicit gaps',
                                    'each satellite updated or justified in the native wiki',
                                    'preserve selected evidence files; inspect embedded probe output paths and write each new raw run to a distinct destination',
                                    'verification, remaining work and next safe action'],
            'limits': 'A created or sent packet does not establish that a worker read or applied it. Access is task scope, not a filesystem sandbox.'}
    if read_only:
        packet['read_only_baseline'] = readonly_baseline(packet, 'start')
    return packet


def delegate(packet: dict, owner: str, task_id: str, allowed: list[str], *, read_only: bool = False) -> dict:
    if packet.get('kind') != 'wiki-work-packet':
        raise ValueError('Expected a wiki work packet')
    check_capture(packet['context'])
    allowed = sorted(set(relative(f) for f in allowed))
    access = packet.get('access', 'edit')
    if access not in ('edit', 'read_only') or (access == 'read_only' and packet['allowed_files']):
        raise ValueError('Invalid task access scope')
    read_only = read_only or access == 'read_only'
    if read_only and allowed:
        raise ValueError('Read-only delegation cannot widen editing scope')
    if not owner.strip() or not task_id.strip() or (not read_only and not allowed) or not set(allowed).issubset(packet['allowed_files']):
        raise ValueError('Delegation must name an owner/task and cannot widen the editing scope')
    child = {**packet, 'task_id': task_id, 'owner': owner, 'parent_task_id': packet['task_id'],
            'access': 'read_only' if read_only else 'edit', 'allowed_files': allowed, 'dispatch': 'not performed'}
    if read_only:
        child['read_only_baseline'] = readonly_baseline(child, 'delegate')
    return child


AMENDMENT_MEANING = ('Instructions added after start, each written into a new packet by amend. Finish reconciles an added '
                     'capability like an original one and lists each added acceptance item with its amendment. '
                     'A due flag compares the saved date with today in UTC; it is a reminder, not a gate.')


def amend(packet: dict, reason: str, source: str, *, acceptance=(), capabilities=(), allowed=(),
          due: str | None = None) -> dict:
    """Record an instruction given after start in a new packet; the input packet is not changed.

    Unlike delegate, amend may widen edit scope, but only for a file that does not yet
    differ from the task base under the same collector finish uses, so an edit made
    before the instruction is not relabelled as planned.
    """
    if packet.get('kind') != 'wiki-work-packet':
        raise ValueError('Expected a wiki work packet')
    access = packet.get('access', 'edit')
    if access not in ('edit', 'read_only') or (access == 'read_only' and packet['allowed_files']):
        raise ValueError('Invalid task access scope')
    # Mid-task the planned sources have usually changed, so currentness is not
    # required here; the saved context must still be the unedited capture.
    check_capture(packet['context'], require_current=False)
    if not all(isinstance(x, str) and x.strip() for x in (reason, source)):
        raise ValueError('An amendment needs a nonempty reason and source (who gave the instruction, or where its words are)')
    acceptance, capabilities, allowed = list(acceptance), list(capabilities), list(allowed)
    if not (acceptance or capabilities or allowed):
        raise ValueError('An amendment adds at least one acceptance item, capability or allowed file')
    if not all(isinstance(x, str) and x.strip() for x in acceptance + capabilities):
        raise ValueError('Added acceptance items and capabilities must be nonempty text')
    for field, added in (('acceptance', acceptance), ('capabilities', capabilities)):
        seen = set(packet[field])
        for text in added:
            if text in seen:
                raise ValueError('This item is already required by this packet: ' + text)
            seen.add(text)
    if due is not None:
        try:
            if not isinstance(due, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', due):
                raise ValueError(due)
            date.fromisoformat(due)
        except ValueError:
            raise ValueError('Use --due YYYY-MM-DD, a calendar date') from None
    allowed = [relative(name) for name in allowed]
    observations = {}
    if allowed:
        if access == 'read_only':
            raise ValueError('Read-only packets cannot gain editing paths; start a separate edit task')
        for name in allowed:
            if name in packet['allowed_files'] or allowed.count(name) > 1:
                raise ValueError('File is already allowed or listed twice: ' + name)
        root = Path(packet['root']).resolve()
        now = {'root': str(root),
               'peers': peer_snapshot({alias: row['root'] for alias, row in packet['context'].get('peers', {}).items()})}
        actual, missing = repository_changes(packet, now)
        if missing:
            raise ValueError('Cannot observe peer checkouts ' + ', '.join(missing) + '; no file was added to the edit scope')
        context = packet['context']
        for name in allowed:
            if name in actual:
                raise ValueError(name + ' already differs from the task base; adding it now would hide an edit made '
                                 'before this instruction. Finish will report it as unplanned; scope it in a new task')
            # An untracked file outside the plan has no start hash and stays outside
            # repository_changes, so an edit since start cannot be ruled out.
            alias, _, rest = name.partition('/')
            untracked_at_base = (rest in context.get('baseline_peer_untracked', {}).get(alias, [])
                                 if alias in context.get('peers', {}) else name in context['baseline_untracked'])
            if untracked_at_base and name not in context['planned_source_hashes']:
                raise ValueError(name + ' was untracked at the task base and is not a planned file, so an edit since '
                                 'start cannot be ruled out; capture it as a planned file in a new task')
            observations[name] = {'sha256': source_hash(root, name, now['peers']), 'state': 'unchanged_from_task_base'}
    entries = packet.get('amendments', [])
    if not isinstance(entries, list):
        raise ValueError('Invalid amendments record')
    entry = {'sequence': len(entries) + 1, 'recorded_at': datetime.now(timezone.utc).isoformat(),
             'reason': reason, 'source': source,
             'added': {'acceptance': acceptance, 'capabilities': capabilities, 'allowed_files': sorted(allowed)},
             'due': due, 'parent_packet_canonical_sha256': report_hash(packet)}
    if observations:
        entry['allowed_file_observations'] = observations
    return {**packet, 'acceptance': packet['acceptance'] + acceptance,
            'capabilities': packet['capabilities'] + capabilities,
            'allowed_files': sorted(set(packet['allowed_files']) | set(allowed)),
            'amendments': [*entries, entry], 'dispatch': 'not performed'}


def amendment_record(packet: dict) -> dict | None:
    """Saved amendments with due flags for today (UTC); None for a packet never amended."""
    entries = packet.get('amendments')
    if not entries:
        return None
    if not isinstance(entries, list) or not all(isinstance(row, dict) for row in entries):
        raise ValueError('Invalid amendments record')
    today = datetime.now(timezone.utc).date()
    rows = [{**row, 'due_on_or_before_today': None if row.get('due') is None
             else date.fromisoformat(row['due']) <= today} for row in entries]
    return {'count': len(rows), 'today_utc': today.isoformat(),
            'due_on_or_before_today': [row['sequence'] for row in rows if row['due_on_or_before_today']],
            'entries': rows, 'meaning': AMENDMENT_MEANING}


def acceptance_record(packet: dict) -> list[dict]:
    """Every acceptance item with the step that added it: start or an amendment."""
    origin = {}
    for row in packet.get('amendments', []):
        for text in row['added']['acceptance']:
            origin[text] = {'added_by': f"amendment {row['sequence']}",
                            **({'due': row['due']} if row.get('due') is not None else {})}
    return [{'text': text, **origin.get(text, {'added_by': 'start'})} for text in packet['acceptance']]


def changed_files(root: Path, base: str, baseline_untracked: list[str]) -> list[str]:
    # Resolve to a commit before passing a caller value to diff; never treat it as an option.
    if not base or base.startswith('-'):
        raise ValueError('Invalid base revision')
    commit = git(root, 'rev-parse', '--verify', base + '^{commit}').decode().strip()
    # Treat a move as a deletion and an addition so both paths reach Wiki review.
    paths = git(root, 'diff', '--no-ext-diff', '--no-renames', '--name-only', '-z', commit, '--')
    names = {path.decode('utf-8') for path in paths.split(b'\0') if path}
    return sorted(names | (set(untracked(root)) - set(baseline_untracked)))


def repository_changes(packet: dict, after: dict) -> tuple[list[str], list[str]]:
    """One Git-base/planned-untracked predicate for early advice and final return."""
    root = Path(after['root']).resolve()
    actual = changed_files(root, packet['base_sha'], packet['context']['baseline_untracked'])
    peer_start = packet['context'].get('peers', {})
    peer_end = after.get('peers', {})
    check_peer_namespace(root, peer_start, actual)
    if set(peer_start) != set(peer_end):
        raise ValueError('Start/end peer scope differs')
    missing_peers = []
    for alias, peer in peer_start.items():
        if not peer['available'] or not peer_end[alias]['available']:
            missing_peers.append(alias)
            continue
        if peer['root'] != peer_end[alias]['root']:
            raise ValueError('Start/end peer checkouts differ')
        baseline = packet['context'].get('baseline_peer_untracked', {}).get(alias, [])
        actual.extend(alias + '/' + f for f in changed_files(Path(peer['root']), peer['head'], baseline))
    # Already-untracked planned files count even when present before capture.
    for name, old in packet['context']['planned_source_hashes'].items():
        alias, _, rest = name.partition('/')
        declared_untracked = name in packet['context']['baseline_untracked']
        if alias in peer_start:
            declared_untracked = rest in packet['context'].get('baseline_peer_untracked', {}).get(alias, [])
        if (source_hash(root, name, peer_end) != old or (declared_untracked and old is not None)) and name not in actual:
            actual.append(name)
    return sorted(set(actual)), sorted(missing_peers)


def capture_return(packet: dict, program: list[str], *, allow_execution: bool = False) -> dict:
    """Coordinator recapture using the existing final collector, never a planned-file subset.

    The caller supplies the reviewed argv again and explicitly permits native
    execution. No command is selected from Wiki text or silently trusted from a
    mutable packet. This prepares context; finish still independently reconciles.
    """
    if not allow_execution:
        raise ValueError('Native execution requires explicit opt-in for return capture')
    if packet.get('kind') != 'wiki-work-packet' or packet.get('schema_version') != 1:
        raise ValueError('Expected a wiki work packet')
    context = packet['context']
    if context.get('kind') != 'native-wiki-capture' or context.get('schema_version') != 1:
        raise ValueError('Expected the original native capture')
    if not program or program != context.get('native_argv'):
        raise ValueError('Explicit native argv differs from the saved reviewed command')
    root = Path(packet['root']).resolve()
    if str(root) != context['root'] or packet['base_sha'] != context['base']['head']:
        raise ValueError('Task base or checkout differs from its original capture')
    if report_hash(context['native_report']) != context.get('native_report_canonical_sha256'):
        raise ValueError('Native context changed after capture; do not edit saved projections')
    # Reusing a reviewed argv is not permission to run a replaced program body.
    # Normal Wiki/source changes are expected; changed declared runtime inputs
    # need the existing explicit manual capture/review boundary instead.
    reviewed_runtime = {}
    for name in context['runtime_inputs']:
        expected = context['base'].get('inputs', {}).get(name)
        if not expected or file_hash(within(root, name)) != expected:
            raise ValueError('Declared native runtime input changed or is unverified; review it and use a new manual capture/phase')
        reviewed_runtime[name] = expected
    pointer = context.get('native_source_context')
    saved_sources = compare_native_sources(context['native_report'], pointer, root,
                                           context['base']['head'], context.get('peers', {}))
    if ((pointer is not None and 'native_source_comparison' not in context)
            or context.get('native_source_comparison', saved_sources) != saved_sources):
        raise ValueError('Saved native source comparison is unavailable or changed')
    paths, preserved = artifact_fields(context)
    if artifact_snapshot(paths) != preserved:
        raise ValueError('Selected artifact bytes changed since task capture')
    peers = {alias: row['root'] for alias, row in context.get('peers', {}).items()}
    before = {'root': str(root), 'peers': peer_snapshot(peers)}
    before_head = head(root)
    actual, missing = repository_changes(packet, before)
    if missing:
        raise ValueError('Selected peers unavailable for return capture: ' + ', '.join(missing))
    before_hashes = {name: source_hash(root, name, before['peers']) for name in actual}
    # Reuse capture's validation, explicit source comparison and artifact/input
    # observations. No allowlist intersection: unplanned files must reach finish.
    result = capture(root, context['query'], actual, program, context['runtime_inputs'],
                     wiki_root=context['wiki_root'], allow_execution=True, peers=peers,
                     native_source_context=pointer, preserve_artifacts=paths,
                     reviewed_runtime_inputs=reviewed_runtime)
    after = {'root': str(root), 'peers': peer_snapshot(peers)}
    final, missing = repository_changes(packet, after)
    after_head = head(root)
    if (missing or final != actual or before_head != after_head
            or before['peers'] != after['peers'] or result['peers'] != after['peers']
            or result['base']['head'] != after_head
            or before_hashes != {name: source_hash(root, name, after['peers']) for name in final}
            or artifact_snapshot(paths) != preserved):
        raise ValueError('Source or diff changed during return capture; use a stable snapshot')
    result['return_scope'] = {
        'selection': 'actual_diff', 'task_id': packet['task_id'], 'base_sha': packet['base_sha'],
        'collector': 'repository_changes', 'file_count': len(actual),
        'limits': 'Coordinator Git/hash observations at boundaries, not continuous monitoring, semantic review or completion. Finish still independently rechecks actual scope.',
    }
    return result


def readonly_baseline(packet: dict, stage: str) -> dict:
    """Coordinator observation, not a new permission or an unchanged certificate."""
    actual, missing = repository_changes(packet, packet['context'])
    status = 'unavailable' if missing else 'differences' if actual else 'no_differences_observed'
    return {
        'status': status, 'observed_at': stage, 'difference_count': len(actual),
        'path_sample': actual[:8], 'path_sample_truncated': len(actual) > 8,
        'unavailable_peers': missing, 'completion_certificate': False,
        'meaning': ('Existing finish cannot accept an unchanged read-only return with these Git-base differences or unavailable peers. '
                    'Inspection is still allowed; use an honestly identified clean committed review snapshot if unchanged return is required.'
                    if actual or missing else
                    'No differences observed by the existing return predicate at this boundary; later changes still require final reconciliation.'),
        'limits': 'Saved coordinator observation only; not continuous monitoring, currentness, filesystem enforcement, provenance or semantic/runtime acceptance. No files were committed, cleaned or excluded. The path sample is not the task impact inventory.',
    }


def diagram_review_record(root: Path, packet: dict, after: dict, actual: list[str],
                          missing_peers: list[str]) -> dict:
    """Bind suggested figures to the same source and Wiki inputs as finish."""
    if after['wiki_root'] != 'docs/wiki':
        raise ValueError('Diagram review requires the docs/wiki audit scope')
    if missing_peers or any(path.partition('/')[0] in after['peers'] for path in actual):
        raise ValueError('Diagram review cannot cover a changed or unavailable peer checkout')
    if set(after['files']) != set(actual) or set(after['planned_source_hashes']) != set(actual):
        raise ValueError('Diagram review needs a final capture covering the complete actual diff; run capture-return')

    manifest_path = within(root, 'docs/wiki/routes.json')
    manifest_hash = file_hash(manifest_path)
    if manifest_hash is None:
        raise ValueError('Diagram review requires docs/wiki/routes.json (schema 1 or 2)')
    spec = importlib.util.spec_from_file_location('project_wiki_diagram_audit', Path(__file__).with_name('wiki.py'))
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    candidates, _, _, unavailable, inventory = audit.diagram_review_candidates(root, audit.load(root), actual)
    if unavailable or inventory['state'] != 'complete':
        raise ValueError('Diagram review is incomplete; resolve the audit route or Mermaid inventory gaps and recapture')

    check_capture(after)
    if manifest_hash != file_hash(manifest_path) or repository_changes(packet, after) != (actual, missing_peers):
        raise ValueError('Diagram review inputs changed during collection; recapture and retry')
    fingerprint = report_hash({
        'task_id': packet['task_id'], 'root': str(root), 'base_sha': packet['base_sha'],
        'final_inputs': after['base'], 'native_report': after['native_report_canonical_sha256'],
        'source_hashes': after['planned_source_hashes'], 'manifest_sha256': manifest_hash,
        'candidates': candidates,
    })
    return {'scope_sha256': fingerprint, 'candidates': [dict(row, reason='') for row in candidates]}


def diagram_review_issues(record: dict | None, expected: dict, actual: list[str], wiki_inputs: dict) -> list[str]:
    if not isinstance(record, dict) or record.get('scope_sha256') != expected['scope_sha256']:
        return ['Diagram review missing or stale for this diff; regenerate the review-template']
    rows = record.get('candidates')
    expected_rows = expected['candidates']
    if not isinstance(rows, list) or len(rows) != len(expected_rows):
        return ['Diagram review must retain every candidate from the review-template']
    problems = []
    for row, candidate in zip(rows, expected_rows):
        if (not isinstance(row, dict) or set(row) != set(candidate)
                or any(row[key] != candidate[key] for key in candidate if key not in {'disposition', 'reason'})):
            return ['Diagram review candidate was changed or reordered; regenerate the review-template']
        label = candidate['path'] or candidate['route_id']
        if candidate['path'] and candidate['route_id']:
            label += f" ({candidate['route_id']}, {candidate['kind']})"
        disposition = row['disposition']
        reason = row['reason']
        if disposition not in ('updated', 'reviewed_unchanged') or not isinstance(reason, str) or not reason.strip():
            problems.append('Diagram review needs an inspected disposition and reason: ' + label)
        elif disposition == 'updated':
            page = (candidate['path'] or '').partition('#')[0]
            if not page.startswith('docs/wiki/') or page not in actual or page not in wiki_inputs:
                problems.append('Diagram marked updated without a changed, existing Wiki page: ' + label)
    return problems


def review_template(packet: dict, after: dict, *, review_diagrams: bool = False) -> dict:
    """Prepare fields, never attest that a page/capability has been reviewed."""
    if packet.get('kind') != 'wiki-work-packet':
        raise ValueError('Expected a wiki work packet')
    access = packet.get('access', 'edit')
    if access not in ('edit', 'read_only') or (access == 'read_only' and packet['allowed_files']):
        raise ValueError('Invalid task access scope')
    root = check_capture(after)
    check_artifact_return(packet['context'], after)
    if str(root) != packet['root'] or after['wiki_root'] != packet['context']['wiki_root']:
        raise ValueError('Start/end captures refer to different checkouts or native wikis')
    if after.get('native_source_context') != packet['context'].get('native_source_context'):
        raise ValueError('Start/end native source comparison policy differs')
    report = after['native_report']
    pages = sorted({page['path'] for row in report['impact'] for page in row['pages']})
    result = {
        'kind': 'wiki-review-template', 'task_id': packet['task_id'],
        'artifact_preservation': artifact_observation(after, 'unchanged_at_review_preparation'),
        'pages': {p: {'status': 'unreviewed', 'reason': ''} for p in pages},
        'capabilities': {c: {'status': 'unreviewed', 'reason': '', 'references': []}
                         for c in packet['capabilities']},
        'unregistered': {r['file']: '' for r in report['impact'] if r['unregistered']},
        'handoff': {'remaining': [], 'next_safe_action': ''},
        'guidance': {
            'pages': 'Object keyed by native page path. Use updated only for a real diff, or no_update with an inspected reason.',
            'capabilities': 'Object keyed by exact task capability. Use source_verified, runtime_verified, gap or not_applicable and a nonempty reason.',
            'references': 'Verified claims require reachable repository-relative file paths, optionally prefixed by a declared peer alias. Put line ranges and symbols in reason, not in the path.',
            'limits': 'All placeholders are unreviewed. This does not establish correct final diff scope, source truth, agent use or product acceptance. Run finish after actual review.',
        },
    }

    amendments = amendment_record(packet)
    if amendments:
        result['amendments'] = amendments
    if review_diagrams:
        actual, missing_peers = repository_changes(packet, after)
        result['diagram_review'] = diagram_review_record(root, packet, after, actual, missing_peers)
        result['guidance']['diagram_review'] = ('Keep the scope hash and candidates intact. Set each disposition to '
                                                'updated or reviewed_unchanged, with an inspected reason. '
                                                'Finish checks this section whenever it is present.')
    return result


def finish(packet: dict, after: dict, review: dict, *, review_diagrams: bool = False) -> dict:
    # Reject a human-readable list even when an empty actual diff would otherwise
    # skip it. A container shape is not a semantic review or a completion stamp.
    for field in ('pages', 'capabilities', 'unregistered'):
        if field in review and not isinstance(review[field], dict):
            raise ValueError(f'Review {field} must be an object keyed by page/capability/file, not a list; use review-template to prepare unreviewed fields')
    for field in ('pages', 'capabilities'):
        if any(not isinstance(row, dict) for row in review.get(field, {}).values()):
            raise ValueError(f'Review {field} entries must be objects; use review-template')
    if packet.get('kind') != 'wiki-work-packet':
        raise ValueError('Expected a wiki work packet')
    access = packet.get('access', 'edit')
    if access not in ('edit', 'read_only') or (access == 'read_only' and packet['allowed_files']):
        raise ValueError('Invalid task access scope')
    root = check_capture(after)
    check_artifact_return(packet['context'], after)
    if str(root) != packet['root'] or after['wiki_root'] != packet['context']['wiki_root']:
        raise ValueError('Start/end captures refer to different checkouts or native wikis')
    if after.get('native_source_context') != packet['context'].get('native_source_context'):
        raise ValueError('Start/end native source comparison policy differs')
    actual, missing_peers = repository_changes(packet, after)
    peer_end = after.get('peers', {})
    problems = []
    if access == 'read_only' and actual:
        problems.append('read-only task has repository differences relative to the captured Git base; not accepted as unchanged')
    if missing_peers:
        problems.append('peer sources unavailable; not an empty diff: ' + ', '.join(missing_peers))
    if set(after['files']) != set(actual):
        problems.append('actual diff is not completely covered by the final native impact query')
    report = after['native_report']
    pages = {page['path'] for row in report['impact'] for page in row['pages']}
    wiki_paths = {after['wiki_root'] + '/' + page for page in pages}
    outside = set(actual) - set(packet['allowed_files']) - wiki_paths
    if outside:
        problems.append('unplanned files: ' + ', '.join(sorted(outside)))
    decisions = review.get('pages', {})
    for page in sorted(pages):
        decision = decisions.get(page, {})
        if decision.get('status') == 'updated':
            if after['wiki_root'] + '/' + page not in actual:
                problems.append('page marked updated without a real change: ' + page)
        elif decision.get('status') == 'no_update':
            if not isinstance(decision.get('reason'), str) or not decision['reason'].strip():
                problems.append('no-update decision needs a reason: ' + page)
        else:
            problems.append('satellite has no reconciled disposition: ' + page)
    for capability in packet['capabilities']:
        decision = review.get('capabilities', {}).get(capability, {})
        if decision.get('status') not in ('source_verified', 'runtime_verified', 'gap', 'not_applicable'):
            problems.append('required capability unreviewed: ' + capability)
        elif not isinstance(decision.get('reason'), str) or not decision['reason'].strip():
            problems.append('capability decision needs evidence or a reason: ' + capability)
        elif decision['status'] in ('source_verified', 'runtime_verified'):
            refs = decision.get('references', [])
            if not isinstance(refs, list) or not refs:
                problems.append('verified capability lacks inspectable references: ' + capability)
            else:
                for ref in refs:
                    try:
                        relative(ref)
                    except ValueError as error:
                        raise ValueError('Capability references must be repository-relative file paths; put lines/symbols in reason, not the reference path; use review-template') from error
                    if not source_hash(root, ref, peer_end):
                        problems.append('capability reference unavailable: ' + ref)
    gaps = [name for name, row in review.get('capabilities', {}).items() if row.get('status') == 'gap']
    unregistered = [row['file'] for row in report['impact'] if row['unregistered']]
    justifications = review.get('unregistered', {})
    for name in unregistered:
        if not isinstance(justifications.get(name), str) or not justifications[name].strip():
            problems.append('unregistered file needs routing repair or a justified scope explanation: ' + name)
    if report['placementIssues'] or after['native_exit_code'] != 0:
        problems.append('native navigation still reports a failure or source placement issues')
    handoff = review.get('handoff')
    if not isinstance(handoff, dict) or not isinstance(handoff.get('remaining'), list) or not handoff.get('next_safe_action'):
        problems.append('handoff requires remaining work and a next safe action')
    source_state = {'head_sha': head(root),
                    'differs_from_task_base': bool(actual),
                    'tracked_worktree_dirty': bool(git(root, 'diff', '--no-ext-diff', '--name-only', 'HEAD', '--').strip()),
                    'untracked_file_count': len(untracked(root)),
                    'file_hashes': {f: source_hash(root, f, peer_end) for f in actual},
                    'peers': peer_end}
    if review_diagrams or 'diagram_review' in review:
        expected = diagram_review_record(root, packet, after, actual, missing_peers)
        problems.extend(diagram_review_issues(review.get('diagram_review'), expected, actual, after['base']['inputs']))
    amendments = amendment_record(packet)
    return {'schema_version': 1, 'kind': 'wiki-work-reconciliation', 'task_id': packet['task_id'],
            'access': access, 'acceptance': acceptance_record(packet),
            **({'amendments': amendments} if amendments else {}),
            'artifact_preservation': artifact_observation(after, 'unchanged_at_finish'),
            'native_source_context': after.get('native_source_context'),
            'native_source_comparison': compare_native_sources(after['native_report'], after.get('native_source_context'),
                                                               root, after['base']['head'], peer_end),
            'base_sha': packet['base_sha'], 'head_sha': head(root), 'actual_files': actual,
            'structural_reconciliation': not problems, 'issues': problems, 'capability_gaps': gaps,
            'review': review, 'native_omitted_candidates': report['omitted'],
            'semantic_review': 'worker/reviewer claims preserved; not independently certified',
            'runtime_acceptance': 'not inferred', 'handoff': review.get('handoff'),
            'source_state': source_state, 'product_completion': 'not established by structural reconciliation',
            'limits': 'No project files edited or checks executed. Structural closure is not product completion.'}


def write_new(path: Path, value: dict) -> None:
    encoded = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    if len(encoded.encode('utf-8')) > MAX_REPORT:
        raise ValueError('Packet exceeds transport budget; no output was written or truncated')
    with path.open('x', encoding='utf-8', newline='\n') as out:
        out.write(encoded)


def reading_module():
    spec = importlib.util.spec_from_file_location('project_wiki_context_reading', Path(__file__).with_name('context_reading.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def terms_module():
    spec = importlib.util.spec_from_file_location('project_wiki_terms', Path(__file__).with_name('term_bindings.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def term_declaration_digest(raw):
    return sha(raw) if raw is not None else None


def prepare_request(root, query, files, program, runtime_inputs, observed_revisions, kwargs):
    if not kwargs.get('allow_execution'):
        raise ValueError('Native preparation requires explicit opt-in, including reuse')
    if not runtime_inputs:
        raise ValueError('Declare native argv and its reviewed runtime inputs: missing --runtime-input')
    root=Path(root).resolve()
    script = Path(__file__)
    reader = script.read_bytes() + b''.join(script.with_name(name).read_bytes()
                                            for name in ('context_reading.py', 'term_bindings.py'))
    return {'root':str(root),'query':query,'files':sorted(set(relative(f) for f in files)),
            'native_argv':program,'runtime_inputs':runtime_inputs,
            'wiki_root':kwargs.get('wiki_root','docs/wiki'),
            'peers':{a:str(Path(r).resolve()) for a,r in (kwargs.get('peers') or {}).items()},
            'native_source_context':kwargs.get('native_source_context'),
            'preserve_artifacts':sorted(str(Path(p).resolve()) for p in (kwargs.get('preserve_artifacts') or [])),
            'observed_revisions':observed_revisions,
            'reader_sha256':sha(reader)}


def state_update(value: dict, path: str, current: str, recorded_at: str, verification: str | None=None) -> dict:
    # Check saved evidence integrity; unrelated source edits are expected at finish.
    path=capture_view(value,'page',path,snapshot_only=True)['path']
    root=Path(value['root']).resolve()
    name=relative(value['wiki_root']+'/'+relative(path))
    source=within(root,name)
    expected=value['base']['inputs'].get(name)
    if expected is None or file_hash(source)!=expected:
        raise ValueError('Captured Wiki page changed; prepare its current bytes before updating state')
    text=source.read_bytes().decode('utf-8')
    proposed=reading_module().replace_current(text,current,recorded_at,verification)
    return {'schema_version':1,'kind':'wiki-current-state-update','root':str(root),'page':name,'wiki_root':value['wiki_root'],
            'expected_sha256':expected,'original_markdown':text,'proposed_markdown':proposed,'proposed_sha256':sha(proposed.encode('utf-8')),
            'changed':text!=proposed,'recorded_at':recorded_at,
            'limits':'Caller-authored current claims; no semantic, deployment or business inference. Previous state and older notes preserved in history; one latest recorded note remains. Apply is an optimistic source-byte check, not a concurrent writer lease.'}



def state_preview(plan: dict, view: str = 'diff') -> dict:
    """Read saved bytes only; neither live freshness nor evidence of application."""
    if plan.get('kind') != 'wiki-current-state-update' or plan.get('schema_version') != 1:
        raise ValueError('Expected a Wiki current-state update plan')
    proposed = plan.get('proposed_markdown')
    if not isinstance(proposed, str) or sha(proposed.encode('utf-8')) != plan.get('proposed_sha256'):
        raise ValueError('Saved proposed state hash differs')
    original = plan.get('original_markdown')
    if original is not None and (not isinstance(original, str) or sha(original.encode('utf-8')) != plan.get('expected_sha256')):
        raise ValueError('Saved original state hash differs')
    if view == 'diff':
        if original is None:
            raise ValueError('This older plan has no saved original; use --view proposed, not an inferred diff')
        chunks = difflib.unified_diff(original.splitlines(keepends=True), proposed.splitlines(keepends=True),
                                      fromfile=str(plan.get('page'))+' (captured)',
                                      tofile=str(plan.get('page'))+' (proposed)')
        # Explicitly mark missing final newlines rather than concatenating -old+new.
        markdown = ''.join(line if line.endswith('\n') else line+'\n\\ No newline at end of file\n'
                           for line in chunks) or '(no changes)\n'
    elif view == 'proposed':
        markdown = proposed
    else:
        raise ValueError('Select diff or proposed for a saved state preview')
    return {'kind':'wiki-state-preview-view','view':view,'page':plan.get('page'),
            'expected_sha256':plan.get('expected_sha256'),'proposed_sha256':plan['proposed_sha256'],
            'markdown':markdown,'limits':'Saved proposal only; no live inputs checked, no write performed, and application or deployment is not established.'}


def apply_state(plan: dict) -> None:
    if plan.get('kind')!='wiki-current-state-update' or plan.get('schema_version')!=1:
        raise ValueError('Expected a Wiki current-state update plan')
    root=Path(plan['root']).resolve();source=within(root,plan['page'])
    wiki=relative(plan['wiki_root']);page=relative(plan['page'])
    try: selected=PurePosixPath(page).relative_to(PurePosixPath(wiki))
    except ValueError as error:raise ValueError('State target must stay inside the selected Wiki root') from error
    if selected.suffix!='.md':raise ValueError('State target must be a Markdown Wiki page')
    parent=root
    for part in PurePosixPath(page).parts:
        parent/=part
        if parent.is_symlink():raise ValueError('State target cannot traverse a symlink')
    proposed=plan['proposed_markdown'].encode('utf-8')
    if sha(proposed)!=plan.get('proposed_sha256'):
        raise ValueError('State update plan changed; proposed hash differs')
    if file_hash(source)!=plan.get('expected_sha256'):
        raise ValueError('Wiki page changed after preview; state update is stale')
    if not plan['changed']:return
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(dir=source.parent,prefix='.wiki-state-',delete=False) as out:
            temporary=Path(out.name);out.write(proposed);out.flush();os.fsync(out.fileno())
        temporary.chmod(source.stat().st_mode)
        within(root,plan['page'])
        if file_hash(source)!=plan['expected_sha256']:
            raise ValueError('Wiki page changed before apply; update is stale')
        os.replace(temporary,source)
    finally:
        if temporary is not None and temporary.exists():temporary.unlink()


def prepare(root: Path, query: str, files: list[str], program: list[str], runtime_inputs: list[str],
            *, observed_revisions: dict[str, str] | None = None, reuse: dict | None = None, **kwargs) -> dict:
    """One explicit native capture; no task/owner/dispatch ceremony or new gate.

    Without files this saves the native query itself (cards and omissions) for
    bounded reading; file owners stay unknown until a file-scoped request."""
    request = prepare_request(root, query, files, program, runtime_inputs, observed_revisions or {}, kwargs)
    if reuse is not None:
        if reuse.get('prepare_request') != request:
            raise ValueError('Existing artifact belongs to a different prepare request; select a new output path')
        check_capture(reuse)
        for label,ref in (observed_revisions or {}).items():
            resolved=git(Path(reuse['root']), 'rev-parse', '--verify', ref+'^{commit}').decode().strip()
            if resolved != reuse['prepared_reading']['observed_revisions'][label]['resolved_sha']:
                raise ValueError('Observed revision changed; select a new output path')
        return reuse
    term_bindings = terms_module()
    declaration = term_bindings.declaration_bytes(root)
    bindings = term_bindings.parse(root, declaration)
    value = capture(root, query, files, program, runtime_inputs, **kwargs)
    value['prepare_request'] = request
    root = Path(value['root'])
    changed = set(x.decode() for x in git(root, 'diff', '--name-only', '-z', 'HEAD').split(b'\0') if x)
    changed.update(value['baseline_untracked'])
    for alias, peer in value['peers'].items():
        if peer['available']:
            changed.update(alias + '/' + x.decode() for x in git(Path(peer['root']), 'diff', '--name-only', '-z', 'HEAD').split(b'\0') if x)
            changed.update(alias + '/' + x for x in value['baseline_peer_untracked'][alias])
    def read_page(name):
        path = within(within(root, value['wiki_root']), name)
        raw = path.read_bytes()
        if sha(raw) != value['base']['inputs'].get(path.relative_to(root).as_posix()):
            raise ValueError('Wiki page changed while preparing reading views')
        return raw.decode('utf-8-sig')
    observations = {}
    for label, ref in (observed_revisions or {}).items():
        if not label or not ref or ref.startswith('-'):
            raise ValueError('Observed revisions require explicit non-option LABEL=REV values')
        observations[label] = {'declared_ref':ref, 'resolved_sha':git(root, 'rev-parse', '--verify', ref+'^{commit}').decode().strip(),
                               'provenance':'caller supplied; local Git resolution only, not deployment or capability verification'}
    # A selected Wiki document is itself readable context, even when the native
    # source-owner index has no edge for Markdown. Keep that gap unchanged.
    selected_pages = []
    for name in value['files']:
        try:
            page = PurePosixPath(name).relative_to(PurePosixPath(value['wiki_root']))
        except ValueError:
            continue
        if page.suffix != '.md':
            continue
        selected_pages.append({'file': name, 'path': page.as_posix(),
                               'status': 'captured' if name in value['base']['inputs'] else 'not present in Wiki snapshot'})
    value['prepared_reading'] = {
        'schema_version':1,
        'text_display':'bounded-v1',
        'pages':reading_module().collect_pages(value['native_report'], read_page,
                                               [row['path'] for row in selected_pages if row['status']=='captured']),
        'selected_wiki_pages':selected_pages,
        'observed_revisions':observations,
        'term_declaration_sha256':term_declaration_digest(declaration),
        'preparation':{'prepared_at':datetime.now(timezone.utc).isoformat(),
                       'selected_paths_with_changes':sorted(changed.intersection(value['files'])),
                       'reading_before_edits':'not established',
                       'meaning':'Existing selected changes are observed, not attributed. Context captured afterward cannot certify prior reading.'}}
    terms = [{'file': name, 'term': b['term'], 'locator': loc,
              'surfaces': [s['path'] + ' ' + term_bindings.locator(s) for s in b['surfaces'] if s['path'] != name or term_bindings.locator(s) != loc]}
             for name in value['files'] for b, loc in term_bindings.matches(bindings, name)]
    if terms:
        value['prepared_reading']['terms'] = terms
    value['prepared_reading_sha256'] = report_hash(value['prepared_reading'])
    if len((json.dumps(value, ensure_ascii=False, indent=2)+'\n').encode('utf-8')) > MAX_REPORT:
        raise ValueError('Prepared context exceeds saved-artifact budget; split the explicit file scope; no context was silently truncated')
    check_capture(value)
    return value


def captured_page_key(value: dict, path: str | None) -> str | None:
    """Resolve only exact saved keys; never probe paths or invent ownership."""
    if not isinstance(path,str):return path
    reading=value.get('prepared_reading',{})
    known=set(reading.get('pages',{})) | {r['path'] for r in reading.get('selected_wiki_pages',[]) if isinstance(r.get('path'),str)}
    candidates={path} if path in known else set()
    prefix=value['wiki_root'].rstrip('/')+'/'
    if path.startswith(prefix) and path[len(prefix):] in known:candidates.add(path[len(prefix):])
    if len(candidates)>1:
        raise ValueError('Ambiguous captured Wiki page path; select an unambiguous saved key or repository-relative path')
    return next(iter(candidates)) if candidates else path


def capture_view(value: dict, view: str = 'summary', path: str | None = None, *, snapshot_only: bool = False) -> dict:
    if value.get('kind') != 'native-wiki-capture' or value.get('schema_version') != 1 or report_hash(value['native_report']) != value.get('native_report_canonical_sha256'):
        raise ValueError('Native context was changed or is unavailable')
    if 'prepared_reading' in value and report_hash(value['prepared_reading']) != value.get('prepared_reading_sha256'):
        raise ValueError('Prepared reading was changed; prepare a new context')
    current=False
    freshness='saved snapshot only; current inputs not checked'
    if not snapshot_only:
        try:
            check_capture(value)
            if any(source_hash(Path(value['root']),name,value.get('peers',{})) != old
                   for name,old in value.get('planned_source_hashes',{}).items()):
                raise ValueError('Selected source baseline changed after preparation')
            current=True; freshness='current for declared inputs; runtime and reading unverified'
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            freshness='historical projection; current inputs changed or unavailable'
    native=value['native_report']
    if view in ('summary','locator','index'):
        result=reading_module().summary(value)
        if view=='locator':result=reading_module().locator_summary(result)
    elif view in ('page','history','current'):
        path=captured_page_key(value,path)
        pages=value.get('prepared_reading',{}).get('pages',{})
        if path not in pages:
            selected = value.get('prepared_reading',{}).get('selected_wiki_pages',[])
            if any(row['path']==path and row['status']!='captured' for row in selected):
                raise ValueError('Selected Wiki page is not present in the captured snapshot: '+str(path))
            if not pages:
                raise ValueError('No saved page views in this capture; use prepare before reading a page')
            raise ValueError('Requested Wiki page is not captured. Use a saved Wiki key or matching repository-relative path; list keys with show --view summary')
        result=dict(pages[path]); result['path']=path
        if view=='current':
            result['freshness']=freshness;result['current_inputs_checked']=current
            result=reading_module().current_section(result)
    elif view in ('feature','impact'):
        key,field=('cards','path') if view=='feature' else ('impact','file')
        rows=[row for row in native[key] if row[field]==path]
        if len(rows)!=1:raise ValueError('Select one exact feature or file from the context index')
        result={'native_context':{key:rows,'limits':native['limits']}}
    elif view=='all':result={'native_context':native}
    else:raise ValueError('Unsupported context view')
    result['freshness']=freshness;result['current_inputs_checked']=current
    return result


def cli_budget(prefix: str = '') -> dict:
    """Budget for one printed text part: print adds a newline; a prefix shares the part."""
    read = reading_module()
    # Text-mode stdout expands each LF on Windows; reserve for the maximum printed lines.
    newline_reserve = (len(os.linesep.encode('utf-8')) - 1) * read.CLI_TEXT_LINES
    return {'budget': read.CLI_TEXT_BYTES - 1 - len(prefix.encode('utf-8')) - newline_reserve,
            'line_budget': read.CLI_TEXT_LINES - 1 - prefix.count('\n'),
            'early_continuation': True}


def render_context_summary(view: dict, artifact: str, budget: int=6000, **kwargs) -> str:
    return reading_module().render_summary(view, artifact, budget, **kwargs)


PATH_BASES = {
    'wiki_pages': 'root / wiki_root',
    'source_files': 'root, or peers[alias].root after a declared alias/ prefix',
    'limits': 'Saved bases only; no existence or currentness claim. A missing wiki_root is unknown, not a default. Keep original native keys for --path.',
}


def captured_peer_heads(peers: dict) -> dict:
    # Capture-time peer identity; a missing head stays unknown, never re-observed here.
    return {alias: {'root': row.get('root'), 'available': row.get('available'),
                    'head': row['head'] if isinstance(row.get('head'), str) and row['head'] else 'unknown'}
            for alias, row in peers.items()}


def task_view(packet: dict, view: str = 'all', path: str | None = None, *, snapshot_only: bool = False) -> dict:
    """Expose full native records or an explicit index; never silently clip them."""
    if packet.get('kind') != 'wiki-work-packet':
        raise ValueError('Expected a wiki work packet')
    if packet.get('access', 'edit') not in ('edit', 'read_only') or (packet.get('access') == 'read_only' and packet['allowed_files']):
        raise ValueError('Invalid task access scope')
    if view in ('summary', 'page', 'history', 'current'):
        shown = capture_view(packet['context'], view, path, snapshot_only=snapshot_only)
        shown['task_scope'] = {key:packet.get(key) for key in ('task_id','owner','access','allowed_files','return_requirements')}
        if amendment_record(packet):shown['task_scope']['amendments'] = amendment_record(packet)
        if packet.get('access') == 'read_only':shown['read_only_baseline'] = packet.get('read_only_baseline', {'status':'unavailable'})
        return shown
    current = False
    if snapshot_only:
        # A constrained reader may be forbidden to invoke even read-only Git.
        # Render stored context without probing live inputs. This mode is never
        # used by capture/start/delegate/review-template/finish.
        freshness = 'saved snapshot only; current inputs not checked; coordinator must validate before new dispatch or acceptance'
    else:
        freshness = 'current for declared inputs'
        try:
            check_capture(packet['context'])
            current = True
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            freshness = 'stale or unavailable; this is a historical projection, recapture before new work'
    result = {'task_id': packet['task_id'], 'owner': packet['owner'], 'root': packet['root'],
            'wiki_root': packet['context'].get('wiki_root'),
            'path_bases': dict(PATH_BASES),
            'access': packet.get('access', 'edit'),
            'base_sha': packet['base_sha'], 'peers': packet['context'].get('peers', {}),
            'freshness': freshness, 'outcome': packet['outcome'],
            'allowed_files': packet['allowed_files'], 'capabilities': packet['capabilities'],
            'acceptance': packet['acceptance'], 'native_context': packet['context']['native_report'],
            'return_requirements': packet['return_requirements'], 'limits': packet['limits']}
    amendments = amendment_record(packet)
    if amendments:
        result['amendments'] = amendments
    if packet.get('access') == 'read_only':
        result['read_only_baseline'] = packet.get('read_only_baseline', {
            'status': 'unavailable', 'completion_certificate': False,
            'meaning': 'This older packet has no saved read-only baseline observation; no clean baseline is inferred.',
        })
    result['view_observation'] = {
        'mode': 'snapshot_only' if snapshot_only else 'live_check',
        'current_check_attempted': not snapshot_only,
        'current_inputs_checked': current,
        'limits': 'Saved source-identity and artifact records describe capture-time observations, not a new live check. Rendering is not authenticated provenance, permission, physical reading, semantic review or business acceptance.',
    }
    native = packet['context']['native_report']
    # Preserve the native project's own finish/acknowledgement vocabulary in every
    # reading view. These are quoted requirements, never commands to execute here.
    result['native_workflow'] = native.get('workflow', {
        'status': 'not_declared',
        'meaning': 'The native router did not provide its return contract; inspect its own gates before dispatch.',
    })
    result['native_source_comparison'] = packet['context'].get('native_source_comparison', {
        'status': 'unavailable' if packet['context'].get('native_source_context') is not None else 'not_requested',
        'meaning': 'Strict comparison record is missing; recapture before dispatch.'
                   if packet['context'].get('native_source_context') is not None else
                   'Native source observations have not been compared with declared checkouts.'})
    if snapshot_only:
        result['native_source_comparison_observation'] = {
            'record_time': 'capture', 'current_check_attempted': False,
            'meaning': 'native_source_comparison is preserved capture-time data, not a current match; reading does not recompute or authenticate that record.',
        }
    # Foreign-host path strings are retained as saved data in snapshot views,
    # not validated as local paths. Live dispatch/return use the original policy.
    result['artifact_preservation'] = artifact_observation(
        packet['context'], 'captured_snapshot' if snapshot_only else 'captured', native_paths=not snapshot_only)
    if snapshot_only:
        result['artifact_preservation']['local_path_validation'] = 'not performed; saved path strings only'
    result['review_preparation'] = {
        'command': 'review-template --packet <same-packet> --after-capture <current-final-capture> --output <new-review.json>',
        'meaning': 'Optional unreviewed skeleton for the actual return. Does not fill decisions or replace the native finish/commit gate.',
    }
    if view == 'index':
        result.pop('native_context')
        result['native_index'] = {
            'omitted_candidates': native['omitted'],
            'features': [{'path': row['path'], 'title': row['title']} for row in native['cards']],
            'files': [{'file': row['file'], 'satellite_count': len(row['pages']),
                       'unregistered': row['unregistered']} for row in native['impact']],
            'placementIssues': native['placementIssues'],
            'limits': native['limits']}
        result = {'native_index':result.pop('native_index'), **result}
        if amendments:
            # Instructions added after start lead the default view so a reader cannot pass them by.
            result = {'amendments': result.pop('amendments'), **result}
        mode_flag = ' --snapshot-only' if snapshot_only else ''
        result['expansion'] = {'feature': 'show --packet <same-packet>' + mode_flag + ' --view feature --path <feature-path>',
                               'impact': 'show --packet <same-packet>' + mode_flag + ' --view impact --path <file>',
                               'all': 'show --packet <same-packet>' + mode_flag + ' --view all',
                               'reading_state': 'Index only; full feature records and satellites are not delivered in this view.'}
    elif view in ('feature', 'impact'):
        key = 'cards' if view == 'feature' else 'impact'
        field = 'path' if view == 'feature' else 'file'
        rows = [row for row in native[key] if row[field] == path]
        if len(rows) != 1:
            raise ValueError('Select one exact feature or file from the index')
        result['native_context'] = {key: rows, 'limits': native['limits']}
        result['expansion'] = {'reading_state': 'Selected native record only; other records remain available from the index.'}
    elif view != 'all':
        raise ValueError('Unsupported task view')
    return result


# Text of one packet feature/impact lookup is a projection: the selected native
# record whole, plus identity, access, currentness and path bases. The task envelope
# is named, not repeated per lookup; index and --format json still hold all of it.
NARROW_TEXT_KEEP = ('task_id', 'access', 'freshness', 'native_context', 'expansion', 'path_bases', 'wiki_root', 'root', 'base_sha')
NARROW_READ_ONLY_KEEP = ('status', 'observed_at', 'difference_count', 'unavailable_peers', 'completion_certificate')


def narrow_text_projection(shown: dict, packet: dict, view: str, path: str, command: list[str], snapshot_only: bool) -> dict:
    """Text-only projection of task_view feature/impact; JSON export stays task_view.

    command is main's exact show argv (program, show, --packet, resolved source).
    """
    result = {key: shown[key] for key in NARROW_TEXT_KEEP}
    result['current_inputs_checked'] = shown['view_observation']['current_inputs_checked']
    result['peers'] = captured_peer_heads(shown['peers'])
    if 'amendments' in shown:
        result['amendments'] = shown['amendments']
    scope = {'edit_scope_file_count': len(packet['allowed_files']), 'limits': shown['limits']}
    if view == 'impact':scope['selected_file_writable'] = shown['access'] == 'edit' and path in packet['allowed_files']
    result['access_scope'] = scope
    if 'read_only_baseline' in shown:
        baseline = shown['read_only_baseline']
        result['read_only_baseline'] = {key: baseline[key] for key in NARROW_READ_ONLY_KEEP if key in baseline}
    mode = ['--snapshot-only'] if snapshot_only else []
    quote = reading_module().shell_command
    result['not_repeated'] = {
        # Keys shown only partly here are named too; packet limits are access_scope.limits.
        'keys': sorted(set(shown) - set(result) - {'limits'})
                + (['read_only_baseline (other fields)'] if 'read_only_baseline' in shown else []),
        'read': {'envelope': quote([*command, '--view', 'index', *mode, '--format', 'text']),
                 'complete_view': quote([*command, '--view', view, '--path', path, *mode, '--format', 'json'])},
        'meaning': 'Task envelope is not repeated in this text lookup; it remains in the packet and those views.'}
    return result


def capture_record_text(shown: dict, capture: dict, view: str, path: str, command: list[str], snapshot_only: bool) -> str:
    """Line text of capture_view feature/impact; JSON export stays capture_view.

    command is main's exact show argv (program, show, --capture, resolved source).
    """
    mode = ['--snapshot-only'] if snapshot_only else []
    quote = reading_module().shell_command
    readers = {'index': quote([*command, '--view', 'summary', *mode]),
               'complete_view': quote([*command, '--view', view, '--path', path, *mode, '--format', 'json'])}
    return reading_module().capture_record_text(shown, capture, view, path, captured_peer_heads(capture.get('peers', {})),
                                                PATH_BASES, readers)


def capture_arguments(parser):
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--wiki-root', default='docs/wiki')
    parser.add_argument('--query', required=True)
    parser.add_argument('--files', action='extend', nargs='*', default=[],
                     help='Planned file groups accumulate; repeating the option never replaces earlier paths')
    parser.add_argument('--runtime-input', action='append', default=[], help='Repeat for each reviewed native runtime input; required before execution')
    parser.add_argument('--native-argv', help='JSON program prefix only; helper appends query --json --files <paths>; never read from wiki text. Omit to use the committed .project-wiki/native-router.json')
    parser.add_argument('--allow-native-execution', action='store_true')
    parser.add_argument('--peer', action='append', default=[], help='Explicit alias=checkout; missing is not an empty diff')
    parser.add_argument('--native-source-context', help='Caller-selected JSON pointer to native {label: {root, revision}} observations; compare every selected checkout')
    parser.add_argument('--preserve-artifact', action='append', default=[], help='Explicit absolute existing evidence file to hash-check; no write prevention or continuous monitoring')


def require_supported_python() -> None:
    """Fail clearly instead of with a version-specific TypeError deep in a command."""
    if sys.version_info < (3, 10):
        found = '.'.join(map(str, sys.version_info[:3]))
        sys.stderr.write(
            f'project-wiki needs Python 3.10+; {sys.executable} is {found}. '
            'Rerun with an installed Python 3.10+ interpreter.\n')
        raise SystemExit(2)


def main(argv=None) -> int:
    require_supported_python()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8',newline='\n')
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    prep = subs.add_parser('prepare', help='Prepare file-level context and compact reading views without a work packet')
    cap = subs.add_parser('capture')
    capture_arguments(cap)
    capture_arguments(prep)
    prep.add_argument('--observed-revision', action='append', default=[], help='Optional LABEL=REV observation; local Git resolution is not live acceptance')
    rec = subs.add_parser('capture-return', help='Coordinator: recapture every actual diff file across the task root/peers using the original final collector')
    rec.add_argument('--packet', type=Path, required=True)
    rec.add_argument('--native-argv', required=True, help='Explicit reviewed JSON argv, must equal the original capture; never execute a command selected from Wiki text')
    rec.add_argument('--allow-native-execution', action='store_true', help='Explicit coordinator opt-in; not permitted for a worker forbidden Git/native execution')
    sta = subs.add_parser('start')
    sta.add_argument('--capture', type=Path, required=True)
    sta.add_argument('--outcome', required=True)
    sta.add_argument('--acceptance', action='append', required=True)
    sta.add_argument('--capability', action='append', required=True)
    de = subs.add_parser('delegate')
    de.add_argument('--packet', type=Path, required=True)
    am = subs.add_parser('amend', help='Record an instruction given after start in a new packet; the input packet is not changed')
    am.add_argument('--packet', type=Path, required=True)
    am.add_argument('--reason', required=True, help='Why the task changes')
    am.add_argument('--source', required=True, help='Who gave the instruction, or where its original words are')
    am.add_argument('--add-acceptance', action='append', default=[])
    am.add_argument('--add-capability', action='append', default=[], help='Finish requires a decision for it like an original capability')
    am.add_argument('--add-allow-file', action='append', default=[],
                    help='Widen edit scope; refused for read-only packets and for a file that already differs from the task base')
    am.add_argument('--due', help='Optional date YYYY-MM-DD; show flags it once today (UTC) reaches it')
    for sub in (sta, de):
        sub.add_argument('--task-id', required=True)
        sub.add_argument('--owner', required=True)
        sub.add_argument('--allow-file', action='append', default=[])
        sub.add_argument('--read-only', action='store_true', help='Review only: no editing paths; metadata is not a sandbox')
    end = subs.add_parser('finish')
    end.add_argument('--packet', type=Path, required=True)
    end.add_argument('--after-capture', type=Path, required=True)
    end.add_argument('--review', type=Path, required=True)
    template = subs.add_parser('review-template', help='Prepare unreviewed return fields from a final native capture; never mark work verified')
    template.add_argument('--packet', type=Path, required=True)
    template.add_argument('--after-capture', type=Path, required=True)
    for review_command in (end, template):
        review_command.add_argument('--review-diagrams', action='store_true',
                                    help='Review all diagram audit candidates for the exact task return')
    show = subs.add_parser('show')
    selected = show.add_mutually_exclusive_group(required=True)
    selected.add_argument('--packet', type=Path)
    selected.add_argument('--capture', type=Path)
    show.add_argument('--view', choices=('summary', 'locator', 'page', 'history', 'current', 'index', 'feature', 'impact', 'all'))
    show.add_argument('--format', choices=('text','json'))
    show.add_argument('--section', help='Exact captured body heading; avoids printing an oversized page')
    show.add_argument('--section-index', action='store_true', help='With --view page|history: list saved headings and exact --section open commands, not page text')
    show.add_argument('--path', help='Exact feature path or impacted file from the index')
    show.add_argument('--cursor', help='Exact continuation token from the previous bounded text view')
    show.add_argument('--snapshot-only', action='store_true', help='Render saved records without Git/live-input checks; never establishes currentness or authorizes new work')
    preview = subs.add_parser('show-state', help='Read a saved state proposal/diff in bounded parts; no source checks or writes')
    preview.add_argument('--plan', type=Path, required=True)
    preview.add_argument('--view', choices=('diff','proposed'), default='diff')
    preview.add_argument('--format', choices=('text','json'), default='text')
    preview.add_argument('--cursor', help='Exact continuation token from the same saved plan and view')
    apply = subs.add_parser('apply-state', help='Explicitly apply exactly a saved state plan to its unchanged source page')
    apply.add_argument('--plan', type=Path, required=True)
    state = subs.add_parser('update-state', help='Preview an authored current-state replacement; optionally apply to the unchanged Wiki page')
    state.add_argument('--capture', type=Path, required=True)
    state.add_argument('--path', required=True, help='Exact captured Wiki-relative page')
    state.add_argument('--state-file', type=Path, required=True, help='UTF-8 current-state body, not history/verification notes')
    state.add_argument('--verification', help='Optional full single line, e.g. > Verification: source reviewed (or > 核验：...); no history separator. Previous evidence is archived, not inferred')
    state.add_argument('--apply', action='store_true', help='Explicitly write only the unchanged selected Wiki page atomically')
    state.add_argument('--output',type=Path,required=True,help='New private preview JSON; never overwrite')
    for sub in (cap, prep, rec, sta, de, am, end, template):
        sub.add_argument('--output', type=Path, required=True, help=('New context path, or reuse an identical current prepare capture without rewriting' if sub is prep else 'New private projection path; never overwrite'))
    args = parser.parse_args(argv)
    try:
        if args.command == 'show':
            view=args.view or ('summary' if args.capture else 'index')
            if view=='current' and (args.section is not None or args.section_index or not args.path):
                raise ValueError('--view current reads one saved page current section: give --path PAGE, without --section or --section-index')
            if args.section_index and (view not in ('page','history') or args.section is not None):
                raise ValueError('--section-index lists one saved page or history view; omit --section and use --view page|history --path PAGE')
            source=(args.capture or args.packet).resolve()
            value=read_json(source)
            shown=(capture_view(value,view,args.path,snapshot_only=args.snapshot_only) if args.capture else
                   task_view(value,view,args.path,snapshot_only=args.snapshot_only))
            bounded_capture=args.capture and value.get('prepared_reading',{}).get('text_display')=='bounded-v1'
            fmt=args.format or ('text' if bounded_capture or view in ('summary','locator','page','history','current') or (args.capture and view=='index') else 'json')
            if args.cursor and fmt!='text':raise ValueError('--cursor is for bounded text views, not JSON export')
            command=[sys.executable,str(Path(__file__).resolve()),'show','--capture' if args.capture else '--packet',str(source),'--view',view]
            if args.path:command+=['--path',args.path]
            if args.section:command+=reading_module().section_argv(args.section)
            if args.snapshot_only:command+=['--snapshot-only']
            if fmt=='text':command+=['--format','text']
            if args.section_index:
                outline=reading_module().section_outline(shown,view=='history',command)
                if fmt=='json':print(json.dumps(outline,ensure_ascii=False,indent=2))
                else:
                    identity=json.dumps([str(source),view,args.path,'section-index'],ensure_ascii=False)
                    print(reading_module().render_outline(outline,identity,command+['--section-index'],cursor=args.cursor,**cli_budget()))
                return 0
            if view=='current':shown['readers']=reading_module().current_readers(command[:5],args.path,args.snapshot_only)
            if fmt=='json':print(json.dumps(shown,ensure_ascii=False,indent=2))
            elif view=='locator':print(reading_module().render_locator(shown,str(source),cursor=args.cursor,command=command,**cli_budget(),snapshot_only=args.snapshot_only))
            elif view=='summary' or (args.capture and view=='index'):print(render_context_summary(shown,str(source),cursor=args.cursor,command=command,**cli_budget()))
            elif view=='current':
                identity=json.dumps([str(source),'current',args.path],ensure_ascii=False)
                print(reading_module().render_current(shown,identity,command,cursor=args.cursor,**cli_budget()))
            elif view in ('page','history'):print(reading_module().render_page(shown,str(source),view=='history',args.section,cursor=args.cursor,command=command,**cli_budget()))
            else:
                if args.capture and view in ('feature','impact'):text=capture_record_text(shown,value,view,args.path,command[:5],args.snapshot_only)
                elif args.packet and view in ('feature','impact'):
                    projection = narrow_text_projection(shown, value, view, args.path, command[:5], args.snapshot_only)
                    text = json.dumps(projection, ensure_ascii=False, indent=1) + '\n'
                else:
                    text=json.dumps(shown,ensure_ascii=False,indent=2)+'\n'
                identity=json.dumps([str(source),view,args.path,args.section],ensure_ascii=False)
                print(reading_module().text_page(text,identity,command,cursor=args.cursor,**cli_budget())['text'])
            return 0
        if args.command == 'show-state':
            if args.cursor and args.format != 'text':
                raise ValueError('--cursor is for bounded text, not JSON export')
            source = args.plan.resolve()
            shown = state_preview(read_json(source), args.view)
            if args.format == 'json':
                print(json.dumps(shown,ensure_ascii=False,indent=2))
            else:
                text = 'SAVED STATE PREVIEW — '+args.view+'\n'+shown['limits']+'\n\n'+shown['markdown']
                command = [sys.executable,str(Path(__file__).resolve()),'show-state','--plan',str(source),
                           '--view',args.view,'--format','text']
                identity = json.dumps([str(source),args.view,shown['page'],shown['expected_sha256'],shown['proposed_sha256']],ensure_ascii=False)
                print(reading_module().text_page(text,identity,command,cursor=args.cursor,**cli_budget())['text'])
            return 0
        if args.command == 'apply-state':
            source = args.plan.resolve()
            result = read_json(source)
            apply_state(result)
            print(json.dumps({'ok':True,'plan':str(source),'page':result['page'],
                              'changed':result['changed'],'applied':True,
                              'proposed_sha256':result['proposed_sha256'],
                              'limits':'Exact saved proposal applied to unchanged source bytes; no native recollection, plan rewrite, semantic approval or deployment claim.'},ensure_ascii=False))
            return 0
        if args.command == 'prepare':
            if args.output.is_symlink():raise ValueError('Output cannot be a symlink')
            reuse=read_json(args.output) if args.output.exists() else None
            observations={}
            for entry in args.observed_revision:
                if '=' not in entry:raise ValueError('Use --observed-revision LABEL=REV')
                label,ref=entry.split('=',1)
                if label in observations:raise ValueError('Duplicate observed revision label')
                observations[label]=ref
            program,runtime,declared=native_program(args)
            result=prepare(args.root,args.query,args.files,program,runtime,
                           wiki_root=args.wiki_root,allow_execution=args.allow_native_execution,
                           peers=dict(entry.split('=',1) for entry in args.peer),
                           native_source_context=args.native_source_context,preserve_artifacts=args.preserve_artifact,
                           observed_revisions=observations,reuse=reuse)
            if reuse is None:write_new(args.output,result)
            prefix="REUSED CURRENT CONTEXT — no native execution, capture unchanged\n" if reuse is not None else ''
            if declared:prefix+=f"NATIVE PREFIX: {declared} (committed project file; execution still needs --allow-native-execution)\n"
            shown=capture_view(result,'locator' if reuse is not None else 'summary')
            renderer=reading_module().render_locator if reuse is not None else render_context_summary
            print(prefix+renderer(shown,str(args.output.resolve()),
                                               **cli_budget(prefix)))
            return 0
        if args.command == 'update-state':
            if args.output.exists() or args.output.is_symlink():raise ValueError('Preview output already exists; choose a new path')
            current=args.state_file.read_bytes().decode('utf-8-sig')
            result=state_update(read_json(args.capture),args.path,current,datetime.now(timezone.utc).isoformat(),args.verification)
            write_new(args.output,result)
            if args.apply:apply_state(result)
            print(json.dumps({'ok':True,'output':str(args.output),'page':result['page'],'changed':result['changed'],
                              'applied':args.apply,'limits':result['limits'],
                              'read_preview_argv':[sys.executable,str(Path(__file__).resolve()),'show-state','--plan',str(args.output.resolve()),'--view','diff'],
                              'apply_preview_argv':[sys.executable,str(Path(__file__).resolve()),'apply-state','--plan',str(args.output.resolve())]},ensure_ascii=False))
            return 0
        if args.command == 'capture':
            program, runtime, _ = native_program(args)
            result = capture(args.root, args.query, args.files, program, runtime,
                             wiki_root=args.wiki_root, allow_execution=args.allow_native_execution,
                             peers=dict(entry.split('=', 1) for entry in args.peer),
                             native_source_context=args.native_source_context, preserve_artifacts=args.preserve_artifact)
        elif args.command == 'capture-return':
            result = capture_return(read_json(args.packet), json.loads(args.native_argv),
                                    allow_execution=args.allow_native_execution)
        elif args.command == 'start':
            result = start(read_json(args.capture), args.task_id, args.owner, args.outcome, args.allow_file,
                           args.acceptance, args.capability, read_only=args.read_only)
        elif args.command == 'delegate':
            result = delegate(read_json(args.packet), args.owner, args.task_id, args.allow_file, read_only=args.read_only)
        elif args.command == 'amend':
            result = amend(read_json(args.packet), args.reason, args.source, acceptance=args.add_acceptance,
                           capabilities=args.add_capability, allowed=args.add_allow_file, due=args.due)
        elif args.command == 'review-template':
            result = review_template(read_json(args.packet), read_json(args.after_capture),
                                     review_diagrams=args.review_diagrams)
        else:
            result = finish(read_json(args.packet), read_json(args.after_capture), read_json(args.review),
                            review_diagrams=args.review_diagrams)
        write_new(args.output, result)
        print(json.dumps({'ok': True, 'kind': result['kind'], 'output': str(args.output),
                          'limits': result.get('limits', 'packet delivery/use not verified')}, ensure_ascii=False))
        return 1 if result.get('structural_reconciliation') is False else 0
    except ValueError as error:
        print(json.dumps({'ok': False, 'error': str(error), 'completion': 'not established'}, ensure_ascii=True))
        return 1
    except (OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        print(json.dumps({'ok': False, 'error': 'Declared input, native process or report unavailable/invalid; no completion claim.'}))
        return 1


if __name__ == '__main__':
    # Keep ordinary CLI use from adding bytecode to the installed Skill.
    sys.dont_write_bytecode = True
    sys.exit(main())
