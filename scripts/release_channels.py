'''Build or verify stable/beta candidate catalogs without publishing or installing.'''
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
import package_plugin as builder
from pws_sync import DIGEST, REPOSITORY, REPOSITORY_ID, SHA, check, read_receipt, sha256
from release_plugin import ROOT, bundle, git_objects, semver, snapshot


CHANNELS = ('stable', 'beta')
PACKAGE = 'plugins/project-wiki'
RECEIPT = 'release-receipt.json'
CHANNEL_RECEIPT = 'channel-receipt.json'
CLAUDE = '.claude-plugin/marketplace.json'
CODEX = '.agents/plugins/marketplace.json'
LAYOUT = {CLAUDE, CODEX, '.gitattributes', RECEIPT, CHANNEL_RECEIPT}
CHANNEL_REFS = {f'refs/heads/{channel}': channel for channel in CHANNELS}


def projections(channel, identity):
    if channel not in CHANNELS:
        raise ValueError('Unknown distribution channel')
    market = f'pws-{channel}'
    display = f'Project Wiki ({channel})'
    return {
        CLAUDE: builder.json_bytes({
            'name': market, 'description': display, 'owner': identity['author'],
            'plugins': [{**{key: identity[key] for key in ('name', 'description', 'version')},
                         'source': './' + PACKAGE}],
        }),
        CODEX: builder.json_bytes({
            'name': market, 'interface': {'displayName': display},
            'plugins': [{'name': identity['name'], 'source': {'source': 'local', 'path': './' + PACKAGE},
                         'policy': {'installation': 'AVAILABLE', 'authentication': 'ON_INSTALL'},
                         'category': 'Productivity'}],
        }),
        '.gitattributes': b'* -text\n',
    }


def channel_record(channel, receipt, receipt_hash, files):
    package = receipt['package_receipt']
    return {'schema_version': 1, 'channel': channel, 'repository': REPOSITORY,
            'repository_id': REPOSITORY_ID, 'source_commit': receipt['source_commit'],
            'version': receipt['version'], 'plugin': package['name'], 'profile': 'no-hooks',
            'release_receipt_sha256': receipt_hash, 'archive_sha256': receipt['archive_sha256'],
            'payload_sha256': sha256(builder.json_bytes(package['files'])),
            'skill_sha256': sha256(builder.json_bytes(package['canonical_skill_files'])),
            'catalog_files': {name: sha256(raw) for name, raw in files.items()}}


def verify_catalog(root: Path, trusted_digest: str) -> dict:
    if root.is_symlink() or root.resolve() != root.absolute().parent.resolve() / root.name:
        raise ValueError('Aliased catalog root')
    root = root.resolve()
    if not root.is_dir():
        raise ValueError('Catalog directory is missing')
    record_path = root / CHANNEL_RECEIPT
    # Refuse aliases before reading any trusted metadata. Git may add its own checkout marker.
    for name in LAYOUT | {PACKAGE}:
        builder.canonical_input(root / name, root)
    raw = record_path.read_bytes()
    if not DIGEST.fullmatch(trusted_digest) or sha256(raw) != trusted_digest:
        raise ValueError('Catalog receipt differs from independently trusted digest')
    record = json.loads(raw)
    release = read_receipt(root / RECEIPT, record['release_receipt_sha256'])
    files = projections(record['channel'], release['package_receipt']['canonical_identity'])
    if record != channel_record(record['channel'], release, record['release_receipt_sha256'], files):
        raise ValueError('Catalog receipt does not match release and channel identity')
    for name, expected in files.items():
        if (root / name).read_bytes() != expected:
            raise ValueError(f'Channel projection differs: {name}')
    expected_roots = {name.split('/')[0] for name in LAYOUT | {PACKAGE}}
    if {p.name for p in root.iterdir() if p.name != '.git'} != expected_roots:
        raise ValueError('Unexpected catalog root content')
    for directory, names in (('.claude-plugin', {'marketplace.json'}),
                             ('.agents', {'plugins'}), ('.agents/plugins', {'marketplace.json'}),
                             ('plugins', {'project-wiki'})):
        if {p.name for p in (root / directory).iterdir()} != names:
            raise ValueError(f'Unexpected catalog content: {directory}')
    result = check(root / PACKAGE, root / RECEIPT, record['release_receipt_sha256'])
    if result['status'] != 'same':
        raise ValueError('Catalog package does not match verified release receipt')
    return record


def verify_promotion_bundle(catalog: Path, record: dict, bundle_path: Path) -> None:
    # The pinned catalog receipt binds the exact release receipt digest.
    result = check(catalog / PACKAGE, bundle_path, record['release_receipt_sha256'])
    if result['status'] != 'same' or result.get('candidate_verification') != 'package bytes':
        raise ValueError('Offline bundle directory and archive must match the pinned catalog receipt')


def build(source: Path, output: Path, commit: str) -> dict:
    source = source.resolve()
    if output.is_symlink() or output.resolve().is_relative_to(source):
        raise ValueError('Choose a new output directory outside the source checkout')
    output.mkdir()
    receipt = bundle(source, output / 'bundle', commit)
    release_receipt = (output / 'bundle' / RECEIPT).read_bytes()
    receipt_hash = sha256(release_receipt)
    report = {'schema_version': 1, 'source_commit': commit, 'version': receipt['version'],
              'archive_sha256': receipt['archive_sha256'], 'release_receipt_sha256': receipt_hash,
              'channels': {}}
    for channel in CHANNELS:
        root = output / 'catalogs' / channel
        (root / 'plugins').mkdir(parents=True)
        shutil.copytree(output / 'bundle/package', root / PACKAGE)
        files = projections(channel, receipt['package_receipt']['canonical_identity'])
        for name, data in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (root / RECEIPT).write_bytes(release_receipt)
        record = builder.json_bytes(channel_record(channel, receipt, receipt_hash, files))
        trusted = sha256(record)
        (root / CHANNEL_RECEIPT).write_bytes(record)
        verified = verify_catalog(root, trusted)
        report['channels'][channel] = {'receipt_sha256': trusted, 'payload_sha256': verified['payload_sha256'],
                                       'catalog_files': verified['catalog_files']}
    lines = ['## PWS distribution candidates', '',
             f'- Source: {commit}', f'- Version: {report["version"]}',
             f'- Archive SHA-256: {report["archive_sha256"]}',
             f'- Release receipt SHA-256: {receipt_hash}']
    for channel, item in report['channels'].items():
        lines.append(f'- {channel} catalog receipt SHA-256: {item["receipt_sha256"]}')
    lines.extend(['', 'These are candidate artifacts. Installation, host refresh and publication are separate.'])
    (output / 'candidate-summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    # The top-level completion record is written only after both projections pass verification.
    (output / 'candidates.json').write_bytes(builder.json_bytes(report))
    return report


def identity(record):
    return record['source_commit'], record['payload_sha256'], record['release_receipt_sha256']


def transition(candidate, current=None, approved_beta=None, known=()):
    for item in [*known, current, approved_beta]:
        if item is not None and item['version'] == candidate['version'] and identity(item) != identity(candidate):
            raise ValueError('Same plugin version refers to different source or payload')
    if current is not None:
        if current['channel'] != candidate['channel']:
            raise ValueError('Current catalog must belong to the candidate channel')
        if semver(candidate['version']) < semver(current['version']):
            raise ValueError('Channel versions cannot move backward; select a pinned rollback separately')
        if candidate['version'] == current['version']:
            return 'unchanged'
    if candidate['channel'] == 'stable':
        if (approved_beta is None or approved_beta['channel'] != 'beta'
                or approved_beta['version'] != candidate['version'] or identity(approved_beta) != identity(candidate)):
            raise ValueError('Stable candidate must match the independently approved beta catalog')
        return 'promotion_ready'
    return 'beta_ready'


def ref_heads(source: Path) -> dict[str, str | None]:
    heads = dict.fromkeys(CHANNELS)
    refs = git_objects(source, 'for-each-ref', '--format=%(refname)%09%(objectname)%09%(symref)', *CHANNEL_REFS)
    for line in refs.decode('utf-8').splitlines():
        ref, digest, target = line.split('\t')
        if ref in CHANNEL_REFS:
            if target:
                raise ValueError('Channel heads must be direct branch refs')
            heads[CHANNEL_REFS[ref]] = digest
    # Git's enumerator omits dangling symbolic refs. They cannot count as an absent channel.
    for ref, channel in CHANNEL_REFS.items():
        if heads[channel] is not None:
            continue
        try:
            git_objects(source, 'symbolic-ref', '--quiet', '--no-recurse', ref)
        except subprocess.CalledProcessError as error:
            if error.returncode != 1:
                raise ValueError(f'Cannot verify whether the {channel} branch ref is absent') from error
        else:
            raise ValueError('Channel heads must be direct branch refs')
    return heads


def retained_history(source: Path, channel: str, head: str | None) -> dict[str, dict]:
    """Walk literal parents so shallow, grafted, or substituted history cannot hide a version."""
    history = {}
    newer = None
    while head is not None:
        if not SHA.fullmatch(head) or git_objects(source, 'cat-file', '-t', head).strip() != b'commit':
            raise ValueError(f'{channel} history requires exact commit objects')
        header = git_objects(source, 'cat-file', 'commit', head).split(b'\n\n', 1)[0]
        parents = [line[7:].decode('ascii') for line in header.splitlines() if line.startswith(b'parent ')]
        if len(parents) > 1:
            raise ValueError(f'{channel} catalog history must be linear')
        try:
            with snapshot(source, head) as root:
                receipt = root / CHANNEL_RECEIPT
                record = verify_catalog(root, sha256(receipt.read_bytes()))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as error:
            raise ValueError(f'Cannot verify {channel} catalog at {head}: {error}') from error
        if record['channel'] != channel:
            raise ValueError(f'{channel} history contains a different catalog channel')
        if newer and semver(record['version']) > semver(newer['version']):
            raise ValueError(f'{channel} catalog history moved backward')
        history[head] = record
        newer = record
        head = parents[0] if parents else None
    return history


def plan_promotion(candidate: dict, source: Path, stable_head: str | None,
                   beta_head: str | None, approved_beta_commit: str | None = None) -> dict:
    expected = {'stable': stable_head, 'beta': beta_head}
    if any(head is not None and not SHA.fullmatch(head) for head in expected.values()):
        raise ValueError('Supply exact channel head SHAs or explicitly declare absent refs')
    bare = git_objects(source, 'rev-parse', '--is-bare-repository').strip() == b'true'
    root_arg = '--absolute-git-dir' if bare else '--show-toplevel'
    root = Path(git_objects(source, 'rev-parse', root_arg).decode('utf-8').rstrip('\r\n'))
    if root.resolve() != source.resolve():
        raise ValueError('Select the catalog repository root')
    if git_objects(source, 'rev-parse', '--is-shallow-repository').strip() != b'false':
        raise ValueError('Use a full local catalog repository with both channel histories')
    if ref_heads(source) != expected:
        raise ValueError('Local channel heads differ from the reviewed pins')
    histories = {channel: retained_history(source, channel, head) for channel, head in expected.items()}
    known = {}
    for channel, history in histories.items():
        for commit, record in history.items():
            version = record['version']
            first = known.setdefault(version, record)
            if identity(first) != identity(record):
                raise ValueError(f'Version {version} conflicts in retained history at {channel} commit {commit}')
    beta_identities = {identity(record) for record in histories['beta'].values()}
    if any(identity(record) not in beta_identities for record in histories['stable'].values()):
        raise ValueError('Retained stable catalog has no matching beta snapshot')
    approved = histories['beta'].get(approved_beta_commit)
    if approved_beta_commit is not None and (candidate['channel'] != 'stable' or approved is None):
        raise ValueError('Use an approved commit reachable from the pinned beta head for stable promotion')
    channel = candidate['channel']
    current = histories[channel].get(expected[channel])
    status = transition(candidate, current, approved, known.values())
    if ref_heads(source) != expected:
        raise ValueError('Local channel heads changed during review')
    return {'status': status, 'candidate': candidate, 'expected_heads': expected,
            'approved_beta_commit': approved_beta_commit,
            'history_counts': {channel: len(history) for channel, history in histories.items()},
            'ref_written': False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    make = commands.add_parser('build', help='Build both candidates outside the source checkout')
    make.add_argument('--commit', required=True)
    make.add_argument('--output', type=Path, required=True)
    verify = commands.add_parser('verify', help='Check a catalog against an independently trusted digest')
    verify.add_argument('--catalog', type=Path, required=True)
    verify.add_argument('--receipt-sha256', required=True)
    plan = commands.add_parser('check-transition', help='Check supplied catalog evidence without moving any ref')
    for name in ('candidate', 'current', 'approved-beta', 'known'):
        options = {'action': 'append', 'default': []} if name == 'known' else {}
        plan.add_argument('--' + name, nargs=2, metavar=('CATALOG', 'RECEIPT_SHA256'),
                          required=name == 'candidate', **options)
    promotion = commands.add_parser('plan-promotion', help='Check a release against both pinned Git channel histories')
    promotion.add_argument('--candidate', nargs=2, metavar=('CATALOG', 'RECEIPT_SHA256'), required=True)
    promotion.add_argument('--history-repo', type=Path, required=True)
    promotion.add_argument('--bundle', type=Path, help='Also verify the archived offline bundle against the pinned catalog')
    for channel in CHANNELS:
        promotion.add_argument(f'--{channel}-head', metavar='SHA_OR_ABSENT', required=True)
    promotion.add_argument('--approved-beta-commit', metavar='SHA')
    args = parser.parse_args()
    try:
        if args.command == 'build':
            result = build(ROOT, args.output, args.commit)
        elif args.command == 'verify':
            result = verify_catalog(args.catalog, args.receipt_sha256)
        elif args.command == 'plan-promotion':
            catalog, pin = args.candidate
            catalog = Path(catalog)
            record = verify_catalog(catalog, pin)
            if args.bundle is not None:
                verify_promotion_bundle(catalog, record, args.bundle.absolute())
            result = plan_promotion(record, args.history_repo,
                                    None if args.stable_head == 'absent' else args.stable_head,
                                    None if args.beta_head == 'absent' else args.beta_head,
                                    args.approved_beta_commit)
            result['bundle_verification'] = 'verified' if args.bundle is not None else 'not_supplied'
        else:
            def checked(pair):
                return verify_catalog(Path(pair[0]), pair[1]) if pair else None
            candidate = checked(args.candidate)
            status = transition(candidate, checked(args.current), checked(args.approved_beta),
                                [checked(pair) for pair in args.known])
            result = {'status': status, 'candidate': candidate, 'ref_written': False}
    except subprocess.CalledProcessError:
        print(json.dumps({'ok': False, 'error': 'Could not read the required local Git objects'}))
        return 1
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=True))
        return 1
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
