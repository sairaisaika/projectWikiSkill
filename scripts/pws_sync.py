"""pws-sync --check: offline package comparison, never an installer.

Run this checker from a reviewed checkout, never from the candidate package.
A caller-pinned release receipt is the trust input; hashes alone prove no origin.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from stat import S_ISDIR, S_ISREG
import sys

# Checking must not even create Python's import cache beside this trusted tool.
sys.dont_write_bytecode = True
import plugin_doctor

REPOSITORY = 'sairaisaika/projectWikiSkill'
REPOSITORY_ID = 1466210381
SHA = re.compile(r'[0-9a-f]{40}')
DIGEST = re.compile(r'[0-9a-f]{64}')


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_receipt(path: Path, trusted_digest: str) -> dict:
    if not DIGEST.fullmatch(trusted_digest) or path.is_symlink():
        raise ValueError('Invalid trust pin or aliased receipt')
    raw = path.read_bytes()
    if sha256(raw) != trusted_digest:
        raise ValueError('Receipt differs from independently trusted digest')
    receipt = json.loads(raw)
    if (receipt['schema_version'] != 1 or receipt['repository'] != REPOSITORY
            or receipt['repository_id'] != REPOSITORY_ID
            or not SHA.fullmatch(receipt['source_commit'])
            or not re.fullmatch(r'\d+\.\d+\.\d+', receipt['version'])
            or receipt['profile'] != 'no-hooks'
            or not DIGEST.fullmatch(receipt['archive_sha256'])):
        raise ValueError('Unsupported release receipt')
    package = receipt['package_receipt']
    if (package['schema_version'] != 2 or package['name'] != 'project-wiki'
            or package['version'] != receipt['version']
            or package['lifecycle_hooks'] is not False
            or package['root_manifest_projection'] != 'canonical-identity-v1'
            or not package['files']):
        raise ValueError('Incomplete package receipt')
    # Identity/closure are not invented here: doctor validates actual package bytes.
    return receipt


def standalone_inventory(receipt: dict) -> dict:
    """Project the authenticated builder inventory; no alternate source manifest."""
    expected = {}
    for name, digest in receipt['package_receipt']['canonical_skill_files'].items():
        relative = PurePosixPath(name)
        if (relative.parts[:1] != ('project-wiki',) or len(relative.parts) < 2
                or '..' in relative.parts or '\\' in name or relative.as_posix() != name
                or not DIGEST.fullmatch(digest)):
            raise ValueError('Invalid canonical skill inventory')
        target = '/'.join(relative.parts[1:])
        if receipt['package_receipt']['files'].get('skills/project-wiki/' + target) != digest:
            raise ValueError('Unbound skill projection')
        expected[target] = digest
    projected = {name.removeprefix('skills/project-wiki/'): digest
                 for name, digest in receipt['package_receipt']['files'].items()
                 if name.startswith('skills/project-wiki/')}
    if not expected or 'SKILL.md' not in expected or projected != expected:
        raise ValueError('Incomplete skill projection')
    if receipt['package_receipt']['source_byte_policy'] != plugin_doctor.SOURCE_BYTE_POLICY:
        raise ValueError('Unsupported canonical byte policy')
    return expected


def target_problem(reason: str, *, status: str = 'invalid_target', **counts: int) -> dict:
    return {'status': status, 'target_diagnostic': {'reason': reason, **counts}}


def standalone_check(root: Path, expected: dict) -> dict:
    actual = {}
    bytecode_count = 0
    directories = [root]
    while directories:
        # iterdir propagates permission errors that rglob may silently skip.
        for path in directories.pop().iterdir():
            # Refuse aliases even within ignored cache directories.
            if path.is_symlink() or path.resolve() != path.absolute():
                return target_problem('aliased_target_entry')
            relative = path.relative_to(root)
            mode = path.stat().st_mode
            if S_ISDIR(mode):
                directories.append(path)
                continue
            if not S_ISREG(mode):
                return target_problem('unsupported_target_entry')
            # The receipt covers source files. Python's bytecode caches are
            # outside that receipt, even inside an ignored test-cache directory.
            if path.suffix.casefold() == '.pyc':
                bytecode_count += 1
                continue
            if '.pytest_cache' in relative.parts[:-1]:
                continue
            actual[relative.as_posix()] = path
    missing = expected.keys() - actual.keys()
    unexpected = actual.keys() - expected.keys()
    if missing or unexpected:
        return target_problem('inventory_mismatch', missing_files=len(missing),
                              unexpected_files=len(unexpected))
    hashes = {name: sha256(plugin_doctor.canonical_source_bytes(path.read_bytes()))
              for name, path in actual.items()}
    changed = sum(digest != expected[name] for name, digest in hashes.items())
    if changed:
        return target_problem('file_content_mismatch', status='different', changed_files=changed)
    if bytecode_count:
        return target_problem('python_bytecode_present', bytecode_file_count=bytecode_count)
    return {'status': 'same'}


def check(target: Path, candidate: Path | None, trusted_digest: str | None,
          target_kind: str = 'package') -> dict:
    result = {'status': 'no_trusted_input', 'installation': 'not performed',
              'session_loading': 'unverified', 'network': 'not used',
              'trust': 'caller must independently authenticate the pinned receipt',
              'target_kind': target_kind, 'comparison': 'files only; host loading is not observed'}
    if candidate is None or trusted_digest is None:
        return result
    try:
        if candidate.is_symlink() or candidate.resolve() != candidate.absolute().parent.resolve() / candidate.name:
            raise ValueError('Aliased candidate')
        directory = candidate.is_dir()
        receipt = read_receipt(candidate / 'release-receipt.json' if directory else candidate,
                               trusted_digest)
        expected = receipt['package_receipt']
        skill_expected = standalone_inventory(receipt)
        if target_kind not in ('package', 'standalone-skill'):
            raise ValueError('Unsupported target kind')
        result.update(version=receipt['version'], source_commit=receipt['source_commit'],
                      candidate_verification='package bytes' if directory else 'pinned receipt only')
        if directory:
            package = candidate / 'package'
            if package.is_symlink() or not plugin_doctor.inspect(package)['package_valid']:
                raise ValueError('Candidate package invalid')
            if json.loads((package / 'PACKAGE-SOURCES.json').read_text(encoding='utf-8')) != expected:
                raise ValueError('Candidate receipt differs')
            archive = candidate / 'package.zip'
            if not archive.is_file() or archive.is_symlink() or sha256(archive.read_bytes()) != receipt['archive_sha256']:
                raise ValueError('Candidate archive differs')
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {**result, 'status': 'invalid_candidate'}
    not_installed = {**result, 'status': 'not_installed'}
    standalone = target_kind == 'standalone-skill'
    if standalone:
        result.update(ignored_existing_cache_names=['.pytest_cache'],
                      byte_policy=plugin_doctor.SOURCE_BYTE_POLICY)
    try:
        try:
            mode = target.lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            return not_installed
        if target.is_symlink() or target.resolve() != target.absolute().parent.resolve() / target.name:
            return {**result, **target_problem('aliased_target')}
        if not S_ISDIR(mode):
            return {**result, **target_problem('target_not_directory')}
        if standalone:
            return {**result, **standalone_check(target.resolve(), skill_expected)}
        receipt_path = target / 'PACKAGE-SOURCES.json'
        try:
            receipt_path.lstat()
        except FileNotFoundError:
            return {**result, **target_problem('package_receipt_missing')}
        inspection = plugin_doctor.inspect(target)
        if not inspection['package_valid']:
            issues = inspection['issues']
            if issues and all(re.fullmatch(r'unexpected_file:\.in_use/[1-9][0-9]*', issue) for issue in issues):
                return {**result, **target_problem('claude_cache_markers_present', runtime_marker_count=len(issues))}
            return {**result, **target_problem('package_validation_failed')}
        actual = json.loads(receipt_path.read_text(encoding='utf-8'))
    except OSError:
        return {**result, **target_problem('target_unreadable')}
    except (ValueError, KeyError, TypeError):
        reason = 'standalone_validation_failed' if target_kind == 'standalone-skill' else 'package_validation_failed'
        return {**result, **target_problem(reason)}
    # Full receipt equality includes complete inventories and source provenance;
    # equal version strings alone can never mean equal bytes.
    if actual != expected:
        return {**result, **target_problem('package_receipt_mismatch', status='different')}
    return {**result, 'status': 'same'}


def main() -> int:
    parser = argparse.ArgumentParser(prog='pws-sync', description=__doc__)
    parser.add_argument('--check', required=True, action='store_true')
    parser.add_argument('--target', required=True, type=Path, help='Explicit local target directory')
    parser.add_argument('--target-kind', choices=('package', 'standalone-skill'), default='package')
    parser.add_argument('--candidate', type=Path, help='Offline bundle directory or release-receipt.json')
    parser.add_argument('--trusted-receipt-sha256', help='Digest obtained through an independently trusted channel')
    args = parser.parse_args()
    result = check(args.target, args.candidate, args.trusted_receipt_sha256, args.target_kind)
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result['status'] == 'same' else 1 if result['status'] in ('different', 'not_installed') else 2


if __name__ == '__main__':
    sys.exit(main())
