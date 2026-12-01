'''Build or verify stable/beta candidate catalogs without publishing or installing.'''
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
import package_plugin as builder
from pws_sync import DIGEST, REPOSITORY, REPOSITORY_ID, check, read_receipt, sha256
from release_plugin import ROOT, bundle, semver


CHANNELS = ('stable', 'beta')
PACKAGE = 'plugins/project-wiki'
RECEIPT = 'release-receipt.json'
CHANNEL_RECEIPT = 'channel-receipt.json'
CLAUDE = '.claude-plugin/marketplace.json'
CODEX = '.agents/plugins/marketplace.json'
LAYOUT = {CLAUDE, CODEX, '.gitattributes', RECEIPT, CHANNEL_RECEIPT}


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
    args = parser.parse_args()
    try:
        if args.command == 'build':
            result = build(ROOT, args.output, args.commit)
        elif args.command == 'verify':
            result = verify_catalog(args.catalog, args.receipt_sha256)
        else:
            def checked(pair):
                return verify_catalog(Path(pair[0]), pair[1]) if pair else None
            candidate = checked(args.candidate)
            status = transition(candidate, checked(args.current), checked(args.approved_beta),
                                [checked(pair) for pair in args.known])
            result = {'status': status, 'candidate': candidate, 'ref_written': False}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=True))
        return 1
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
