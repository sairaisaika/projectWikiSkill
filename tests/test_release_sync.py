"""Offline release state machine and read-only package checks; never publishes."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import release_plugin as release
import pws_sync as sync


class ReleaseSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.source = self.home / 'source'
        self.source.mkdir()
        for name in ('project-wiki', 'scripts', '.claude-plugin'):
            shutil.copytree(ROOT / name, self.source / name,
                            ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache'))
        for name in ('plugin.json', 'LICENSE'):
            shutil.copyfile(ROOT / name, self.source / name)
        # Fix the synthetic baseline independently of future real release versions.
        for name in ('plugin.json', '.claude-plugin/marketplace.json'):
            path = self.source / name
            data = json.loads(path.read_text())
            (data['plugins'][0] if 'plugins' in data else data)['version'] = '0.2.39'
            path.write_text(json.dumps(data))
        self.git('init', '-q')
        self.git('add', '.')
        self.git('-c', 'user.name=Synthetic', '-c', 'user.email=fixture@users.noreply.github.com',
                 'commit', '-qm', 'synthetic base')
        self.base = self.git('rev-parse', 'HEAD')

    def git(self, *args):
        return release.git(self.source, *args)

    def commit(self):
        self.git('add', '.')
        self.git('-c', 'user.name=Synthetic', '-c', 'user.email=fixture@users.noreply.github.com',
                 'commit', '-qm', 'synthetic change')
        return self.git('rev-parse', 'HEAD')

    def bundle(self):
        output = self.home / 'bundle'
        receipt = release.bundle(self.source, output, self.base)
        pin = sync.sha256((output / 'release-receipt.json').read_bytes())
        return output, receipt, pin

    def metadata(self, commit):
        env = {'GITHUB_REPOSITORY': sync.REPOSITORY, 'GITHUB_REPOSITORY_ID': str(sync.REPOSITORY_ID),
               'GITHUB_EVENT_NAME': 'push', 'GITHUB_REF': 'refs/heads/main', 'GITHUB_SHA': commit,
               'GITHUB_RUN_ID': '42', 'PWS_RELEASE_ENABLED': 'true'}
        event = {'after': commit, 'before': self.base, 'ref': 'refs/heads/main',
                 'forced': False, 'deleted': False, 'repository': {'id': sync.REPOSITORY_ID}}
        return env, event

    def publication_metadata(self, commit):
        env, event = self.metadata(commit)
        output = self.home / 'ci-candidate'
        release.bundle(self.source, output, commit)
        env['PWS_CI_RECEIPT_SHA256'] = sync.sha256((output / 'release-receipt.json').read_bytes())
        return env, event

    def test_offline_same_different_missing_untrusted_and_no_writes(self):
        output, receipt, pin = self.bundle()
        target = self.home / 'installed'
        shutil.copytree(output / 'package', target)
        before = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.home.rglob('*') if p.is_file()}
        for candidate in (output, output / 'release-receipt.json'):
            self.assertEqual(sync.check(target, candidate, pin)['status'], 'same')
        self.assertEqual(sync.check(self.home / 'absent', output, pin)['status'], 'not_installed')
        self.assertEqual(sync.check(target, output, None)['status'], 'no_trusted_input')
        self.assertEqual(sync.check(target, output, '0' * 64)['status'], 'invalid_candidate')
        after = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.home.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        # Same version, different canonical bytes is different, never "up to date".
        (self.source / 'project-wiki/SKILL.md').write_text('Synthetic different skill\n')
        other = self.home / 'other'
        release.builder.build(other, self.source)
        self.assertEqual(sync.check(other, output, pin)['status'], 'different')

    def test_damage_partial_coverage_and_missing_archive_cannot_be_same(self):
        output, receipt, pin = self.bundle()
        target = self.home / 'installed'
        shutil.copytree(output / 'package', target)
        (output / 'package/skills/project-wiki/SKILL.md').unlink()
        self.assertEqual(sync.check(target, output, pin)['status'], 'invalid_candidate')
        shutil.copyfile(target / 'skills/project-wiki/SKILL.md', output / 'package/skills/project-wiki/SKILL.md')
        (output / 'package.zip').unlink()
        self.assertEqual(sync.check(target, output, pin)['status'], 'invalid_candidate')
        receipt['package_receipt']['files'].pop('skills/project-wiki/SKILL.md')
        path = output / 'release-receipt.json'
        path.write_bytes(release.builder.json_bytes(receipt))
        # Even an explicitly pinned incomplete receipt cannot equal a valid target.
        self.assertNotEqual(sync.check(target, path, sync.sha256(path.read_bytes()))['status'], 'same')
        (target / 'LICENSE').unlink()
        self.assertEqual(sync.check(target, path, sync.sha256(path.read_bytes()))['status'], 'invalid_candidate')

    def test_standalone_invalid_targets_keep_scope_and_refuse_unreadable_entries(self):
        output, _, pin = self.bundle()
        receipt = output / 'release-receipt.json'
        target = self.home / 'standalone'
        target.write_text('Synthetic input', encoding='utf-8')
        result = sync.check(target, receipt, pin, 'standalone-skill')
        self.assertEqual(result.get('target_diagnostic'), {'reason': 'target_not_directory'})
        self.assertEqual(result.get('ignored_existing_cache_names'), ['.pytest_cache'])
        self.assertEqual(result.get('byte_policy'), sync.plugin_doctor.SOURCE_BYTE_POLICY)
        native = sync.check(target, receipt, pin)
        self.assertNotIn('byte_policy', native)
        self.assertNotIn('ignored_existing_cache_names', native)
        target.unlink()
        missing = sync.check(target, receipt, pin, 'standalone-skill')
        self.assertEqual(missing['status'], 'not_installed')
        self.assertNotIn('byte_policy', missing)
        self.assertNotIn('ignored_existing_cache_names', missing)
        shutil.copytree(output / 'package/skills/project-wiki', target)
        actual_lstat = Path.lstat

        def deny_target(path, *args, **kwargs):
            if path == target:
                raise PermissionError('Synthetic private directory')
            return actual_lstat(path, *args, **kwargs)

        with patch.object(Path, 'lstat', deny_target):
            for kind in ('standalone-skill', 'package'):
                result = sync.check(target, receipt, pin, kind)
                self.assertEqual(result['status'], 'invalid_target')
                self.assertEqual(result.get('target_diagnostic'), {'reason': 'target_unreadable'})
                self.assertEqual('byte_policy' in result, kind == 'standalone-skill')
                self.assertEqual('ignored_existing_cache_names' in result, kind == 'standalone-skill')
        with patch.object(Path, 'iterdir', side_effect=PermissionError('Synthetic private directory')):
            result = sync.check(target, receipt, pin, 'standalone-skill')
        self.assertEqual(result.get('target_diagnostic'), {'reason': 'target_unreadable'})
        with patch.object(sync.plugin_doctor, 'canonical_source_bytes', side_effect=ValueError('Private input')):
            result = sync.check(target, receipt, pin, 'standalone-skill')
        self.assertEqual(result.get('target_diagnostic'), {'reason': 'standalone_validation_failed'})
        self.assertNotIn('Private input', json.dumps(result))

    def test_native_target_reports_missing_or_invalid_receipt_without_exposing_paths(self):
        output, _, pin = self.bundle()
        target = self.home / 'installed'
        shutil.copytree(output / 'package', target)
        target_receipt = target / 'PACKAGE-SOURCES.json'
        target_receipt.unlink()
        result = sync.check(target, output, pin)
        self.assertEqual(result['status'], 'invalid_target')
        self.assertEqual(result.get('target_diagnostic'), {'reason': 'package_receipt_missing'})
        target_receipt.write_text('Synthetic private content', encoding='utf-8')
        result = sync.check(target, output, pin)
        self.assertEqual(result['status'], 'invalid_target')
        self.assertEqual(result.get('target_diagnostic'), {'reason': 'package_validation_failed'})
        self.assertNotIn(str(target), json.dumps(result))
        self.assertNotIn('Synthetic private content', json.dumps(result))

    def test_claude_cache_marker_explains_invalid_target_without_loosening_checks(self):
        output, _, pin = self.bundle()
        target = self.home / 'installed'
        shutil.copytree(output / 'package', target)
        marker = target / '.in_use/4242'
        marker.parent.mkdir()
        marker.write_bytes(b'')
        result = sync.check(target, output, pin)
        self.assertEqual(result['status'], 'invalid_target')
        self.assertEqual(result['target_diagnostic'], {
            'reason': 'claude_cache_markers_present', 'runtime_marker_count': 1,
        })
        self.assertNotIn('.in_use/4242', json.dumps(result))
        unexpected = marker.parent / 'unknown'
        unexpected.write_bytes(b'')
        self.assertEqual(sync.check(target, output, pin)['target_diagnostic'],
                         {'reason': 'package_validation_failed'})
        unexpected.unlink()
        (target / 'LICENSE').write_bytes(b'modified')
        self.assertEqual(sync.check(target, output, pin)['target_diagnostic'],
                         {'reason': 'package_validation_failed'})
        shutil.copyfile(output / 'package/LICENSE', target / 'LICENSE')
        marker.unlink()
        self.assertEqual(sync.check(target, output, pin)['status'], 'same')
        if os.name != 'nt':
            marker.symlink_to(target / 'LICENSE')
            self.assertEqual(sync.check(target, output, pin)['target_diagnostic'],
                             {'reason': 'package_validation_failed'})
            marker.unlink()
        candidate_marker = output / 'package/.in_use/4242'
        candidate_marker.parent.mkdir()
        candidate_marker.write_bytes(b'')
        self.assertEqual(sync.check(target, output, pin)['status'], 'invalid_candidate')

    def test_candidate_python_is_never_executed_and_cli_does_not_write_cache(self):
        marker = self.home / 'must-not-exist'
        (self.source / 'project-wiki/scripts/wiki.py').write_text('raise RuntimeError("never execute candidate")\n')
        self.base = self.commit()
        output, receipt, pin = self.bundle()
        code = subprocess.run([sys.executable, str(ROOT / 'scripts/pws-sync'), '--check',
                               '--target', str(output / 'package'), '--candidate', str(output),
                               '--trusted-receipt-sha256', pin], capture_output=True, text=True)
        self.assertEqual(code.returncode, 0, code.stdout + code.stderr)
        self.assertEqual(json.loads(code.stdout)['status'], 'same')
        self.assertFalse(marker.exists())
        self.assertFalse(list(output.rglob('__pycache__')))

    def test_bundle_is_reproducible_no_hooks_and_new_only(self):
        output, receipt, pin = self.bundle()
        other = self.home / 'second'
        self.assertEqual(release.bundle(self.source, other, self.base), receipt)
        self.assertEqual((other / 'package.zip').read_bytes(), (output / 'package.zip').read_bytes())
        skill_files = list(receipt['package_receipt']['canonical_skill_files'])
        self.assertEqual(skill_files, sorted(skill_files, key=lambda name: name.split('/')))
        with zipfile.ZipFile(output / 'package.zip') as archive:
            names = archive.namelist()
            self.assertEqual(names, sorted(names, key=lambda name: name.split('/')))
            self.assertEqual(
                {name: sync.sha256(archive.read(name)) for name in names if name != 'PACKAGE-SOURCES.json'},
                receipt['package_receipt']['files'],
            )
            for entry in archive.infolist():
                self.assertEqual(entry.create_system, 3)
                self.assertEqual(entry.external_attr, 0o100644 << 16)
                self.assertEqual(entry.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(entry.date_time, (1980, 1, 1, 0, 0, 0))
        self.assertFalse(receipt['package_receipt']['lifecycle_hooks'])
        self.assertNotIn('hooks/claude.json', receipt['package_receipt']['files'])
        with self.assertRaises(ValueError):
            release.bundle(self.source, output, self.base)

    def test_compressed_archive_from_an_earlier_builder_is_still_readable(self):
        output, receipt, _ = self.bundle()
        archive_path = output / 'package.zip'
        with zipfile.ZipFile(archive_path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in files.items():
                archive.writestr(name, data)
        receipt['archive_sha256'] = sync.sha256(archive_path.read_bytes())
        receipt_bytes = release.builder.json_bytes(receipt)
        (output / 'release-receipt.json').write_bytes(receipt_bytes)
        pin = sync.sha256(receipt_bytes)
        package = output / 'package'
        self.assertEqual(sync.check(package, output, pin)['status'], 'same')
        self.assertEqual(sync.check(package / 'skills/project-wiki', output, pin, 'standalone-skill')['status'], 'same')

    def test_actual_wiki_test_only_inputs_do_not_release_or_bump(self):
        before = release.describe_commit(self.source, self.base)
        (self.source / 'docs').mkdir()
        (self.source / 'docs/wiki.md').write_text('Synthetic maintainer wiki')
        (self.source / 'tests').mkdir()
        (self.source / 'tests/test_example.py').write_text('# synthetic test')
        current = release.describe_commit(self.source, self.commit())
        self.assertEqual(release.decision(current, before, before), 'no_distribution_change')
        self.assertEqual(release.decision(current, None, before), 'bootstrap_required')

    def test_numeric_version_real_changes_and_no_backfill(self):
        previous = {'version': '0.2.9', 'inputs_sha256': 'old'}
        current = {'version': '0.2.10', 'inputs_sha256': 'new'}
        self.assertEqual(release.decision(current, previous, previous), 'release')
        for version in ('0.2.9', '0.2.8', '00.2.10', '0.2.10-rc1'):
            with self.subTest(version=version), self.assertRaises(ValueError):
                release.decision({**current, 'version': version}, previous, previous)
        with self.assertRaisesRegex(ValueError, 'backfill'):
            release.decision(current, previous, current)
        with self.assertRaisesRegex(ValueError, 'Version-only'):
            release.decision({**current, 'inputs_sha256': 'old'}, previous, previous)

    def test_actual_input_change_requires_both_manifest_versions(self):
        old = release.describe_commit(self.source, self.base)
        (self.source / 'project-wiki/SKILL.md').write_text('Synthetic changed distribution')
        current = release.describe_commit(self.source, self.commit())
        with self.assertRaisesRegex(ValueError, 'increasing'):
            release.decision(current, old, old)
        path = self.source / 'plugin.json'
        identity = json.loads(path.read_text())
        identity['version'] = '0.2.40'
        path.write_text(json.dumps(identity))
        with self.assertRaisesRegex(ValueError, 'Marketplace'):
            release.describe_commit(self.source, self.commit())
        path = self.source / '.claude-plugin/marketplace.json'
        catalog = json.loads(path.read_text())
        catalog['plugins'][0]['version'] = identity['version']
        path.write_text(json.dumps(catalog))
        new = release.describe_commit(self.source, self.commit())
        self.assertEqual(release.decision(new, old, old), 'release')

    def test_live_guard_refuses_external_pr_stale_unmerged_and_failed_matrix(self):
        env, event = self.metadata(self.base)
        api = FakeGitHub(self.base)
        self.assertEqual(release.guard(api, self.source, env, event), self.base)
        for update in ({'GITHUB_EVENT_NAME': 'pull_request'}, {'GITHUB_REF': 'refs/heads/feature'},
                       {'GITHUB_REPOSITORY_ID': '1420071963'}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                release.guard(api, self.source, {**env, **update}, event)
        for mutation in ('stale', 'unmerged', 'failed', 'missing', 'workflow', 'private',
                         'candidate_failed', 'candidate_missing', 'candidate_duplicate'):
            api.mutation = mutation
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                release.guard(api, self.source, env, event)
        self.assertEqual(api.writes, [])

    def test_no_release_record_and_complete_duplicate_never_write(self):
        env, event = self.metadata(self.base)
        api = FakeGitHub(self.base)
        self.assertEqual(release.run_github(api, self.source, env, event, True)['status'], 'bootstrap_required')
        _, receipt, _ = self.bundle()
        tag = 'v' + receipt['version']
        api.tags[tag] = self.base
        self.assertEqual(release.run_github(api, self.source, env, event, True)['status'], 'bootstrap_required')
        api.releases = [{'tag_name': tag, 'draft': True, 'prerelease': False,
                         'assets': [{'name': 'package.zip'}]}]
        self.assertEqual(release.run_github(api, self.source, env, event, True)['status'], 'bootstrap_required')

        api.seed(receipt)
        self.assertEqual(release.run_github(api, self.source, env, event, True)['status'], 'already_released')
        self.assertEqual(api.writes, [])
        api.assets[2] = b'corrupt'
        with self.assertRaises(ValueError):
            release.run_github(api, self.source, env, event, True)

    def test_release_identity_uses_tag_even_with_a_branch_target_commitish(self):
        _, receipt, pin = self.bundle()
        api = FakeGitHub(self.base)
        api.seed(receipt)
        record = api.releases[0]
        record['target_commitish'] = 'main'
        record['assets'][1]['digest'] = 'sha256:' + pin

        self.assertEqual(release.released_receipt(api, record, expected_digest=pin), receipt)
        env, event = self.metadata(self.base)
        self.assertEqual(release.run_github(api, self.source, env, event, True)['status'], 'already_released')

        record['target_commitish'] = self.base
        api.tags[record['tag_name']] = '0' * 40
        with self.assertRaisesRegex(ValueError, 'Release/tag/asset identity mismatch'):
            release.released_receipt(api, record, expected_digest=pin)
        self.assertEqual(api.writes, [])

    def test_disabled_dry_run_dangling_tag_draft_and_failed_upload(self):
        output, baseline, pin = self.bundle()
        (self.source / 'project-wiki/SKILL.md').write_text('Synthetic changed distribution')
        for name in ('plugin.json', '.claude-plugin/marketplace.json'):
            path = self.source / name
            data = json.loads(path.read_text())
            (data['plugins'][0] if 'plugins' in data else data)['version'] = '0.2.40'
            path.write_text(json.dumps(data))
        commit = self.commit()
        env, event = self.publication_metadata(commit)
        api = FakeGitHub(commit)
        api.seed(baseline)
        pinless = {key: value for key, value in env.items() if key != 'PWS_CI_RECEIPT_SHA256'}
        self.assertEqual(release.run_github(api, self.source, pinless, event)['status'], 'ready_dry_run')
        self.assertEqual(
            release.run_github(api, self.source, {**pinless, 'PWS_RELEASE_ENABLED': 'false'}, event, True)['status'],
            'publication_disabled',
        )
        self.assertEqual(api.writes, [])
        api.tags['v0.2.40'] = commit
        with self.assertRaisesRegex(ValueError, 'tag'):
            release.run_github(api, self.source, env, event, True)
        del api.tags['v0.2.40']
        api.releases.append({'tag_name': 'v0.2.40', 'draft': True, 'prerelease': False})
        with self.assertRaisesRegex(ValueError, 'draft'):
            release.run_github(api, self.source, env, event, True)
        api.releases.pop()
        api.fail_upload = True
        with self.assertRaisesRegex(ValueError, 'Upload'):
            release.run_github(api, self.source, env, event, True)
        self.assertFalse(any(method == 'PATCH' for method, path in api.writes))
        self.assertTrue(api.releases[-1]['draft'])
        with self.assertRaises(ValueError):
            release.run_github(api, self.source, env, event, True)

    def test_synthetic_publication_completes_then_duplicate_has_no_new_writes(self):
        output, baseline, pin = self.bundle()
        (self.source / 'project-wiki/SKILL.md').write_text('Synthetic next payload')
        self.commit()  # Multi-commit push: payload and version land in separate commits.
        for name in ('plugin.json', '.claude-plugin/marketplace.json'):
            path = self.source / name
            data = json.loads(path.read_text())
            (data['plugins'][0] if 'plugins' in data else data)['version'] = '0.2.40'
            path.write_text(json.dumps(data))
        commit = self.commit()
        env, event = self.publication_metadata(commit)
        api = FakeGitHub(commit)
        api.seed(baseline)
        for pin in ('', 'not-a-digest', '0' * 64):
            with self.subTest(pin=pin), self.assertRaisesRegex(ValueError, 'CI.*receipt'):
                release.run_github(api, self.source, {**env, 'PWS_CI_RECEIPT_SHA256': pin}, event, True)
            self.assertEqual(api.writes, [])
        original_bundle = release.bundle

        def altered_archive(source, output, commit):
            receipt = original_bundle(source, output, commit)
            archive = output / 'package.zip'
            archive.write_bytes(archive.read_bytes() + b'changed')
            return receipt

        with patch.object(release, 'bundle', altered_archive), self.assertRaisesRegex(ValueError, 'archive'):
            release.run_github(api, self.source, env, event, True)
        self.assertEqual(api.writes, [])

        def altered_receipt(source, output, commit):
            receipt = original_bundle(source, output, commit)
            path = output / 'release-receipt.json'
            path.write_bytes(path.read_bytes() + b' ')
            return receipt

        with patch.object(release, 'bundle', altered_receipt), self.assertRaisesRegex(ValueError, 'Serialized'):
            release.run_github(api, self.source, env, event, True)
        self.assertEqual(api.writes, [])
        self.assertEqual(release.run_github(api, self.source, env, event, True)['status'], 'released')
        self.assertFalse(api.releases[-1]['draft'])
        assets = {asset['name']: api.assets[asset['id']] for asset in api.releases[-1]['assets']}
        self.assertEqual(sync.sha256(assets['release-receipt.json']), env['PWS_CI_RECEIPT_SHA256'])
        self.assertEqual(sync.sha256(assets['package.zip']), json.loads(assets['release-receipt.json'])['archive_sha256'])
        writes = list(api.writes)
        self.assertEqual(release.run_github(api, self.source, env, event, True)['status'], 'already_released')
        self.assertEqual(api.writes, writes)

    def test_asset_redirect_drops_token_and_rejects_other_origins(self):
        req = release.urllib.request.Request('https://api.github.com/synthetic',
                                             headers={'Authorization': 'Bearer SYNTHETIC'})
        redirect = release.AssetRedirect()
        result = redirect.redirect_request(req, None, 302, 'redirect', {},
                                            'https://release-assets.githubusercontent.com/synthetic')
        self.assertIsNone(result.get_header('Authorization'))
        with self.assertRaises(ValueError):
            redirect.redirect_request(req, None, 302, 'redirect', {}, 'https://example.com/synthetic')

    def test_standalone_two_explicit_copies_and_canonical_byte_policy(self):
        output, receipt, pin = self.bundle()
        first, second = self.home / 'first-skill', self.home / 'second-skill'
        for target in (first, second):
            shutil.copytree(output / 'package/skills/project-wiki', target)
        path = first / 'SKILL.md'
        path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        (first / '__pycache__').mkdir()
        cache = first / '.pytest_cache'
        cache.mkdir()
        (cache / 'README.md').write_bytes(b'ordinary test cache metadata')
        (second / 'SKILL.md').write_text('Synthetic divergent skill')
        before = {p: p.read_bytes() for p in first.rglob('*') if p.is_file()}
        for candidate in (output, output / 'release-receipt.json'):
            self.assertEqual(sync.check(first, candidate, pin, 'standalone-skill')['status'], 'same')
            self.assertEqual(sync.check(second, candidate, pin, 'standalone-skill')['status'], 'different')
        self.assertEqual(before, {p: p.read_bytes() for p in first.rglob('*') if p.is_file()})
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/pws-sync'), '--check',
                                 '--target-kind', 'standalone-skill', '--target', str(first),
                                 '--candidate', str(output / 'release-receipt.json'),
                                 '--trusted-receipt-sha256', pin], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)['session_loading'], 'unverified')

    def test_standalone_bytecode_is_reported_without_executing_or_removing_it(self):
        output, _, pin = self.bundle()
        target = self.home / 'skill'
        shutil.copytree(output / 'package/skills/project-wiki', target)
        paths = (
            target / 'scripts/__pycache__/fixture.cpython-313.pyc',
            target / '.pytest_cache/fixture.PYC',
            target / 'scripts/standalone.pyc',
        )
        for path in paths[:2]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'inert test data')
        before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in paths[:2]}
        code = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/pws-sync'), '--check',
                               '--target-kind', 'standalone-skill', '--target', str(target),
                               '--candidate', str(output / 'release-receipt.json'),
                               '--trusted-receipt-sha256', pin], capture_output=True, text=True)
        self.assertEqual(code.returncode, 2, code.stdout + code.stderr)
        result = json.loads(code.stdout)
        self.assertEqual(result['status'], 'invalid_target')
        self.assertEqual(result['target_diagnostic'], {
            'reason': 'python_bytecode_present', 'bytecode_file_count': 2,
        })
        self.assertEqual(result['session_loading'], 'unverified')
        for path in before:
            self.assertNotIn(path.name, code.stdout)
        self.assertEqual(before, {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in before})
        paths[2].write_bytes(b'inert test data')
        self.assertEqual(sync.check(target, output, pin, 'standalone-skill')['target_diagnostic'],
                         {'reason': 'python_bytecode_present', 'bytecode_file_count': 3})

        # Source mismatch is still actionable when runtime cache files coexist.
        skill = target / 'SKILL.md'
        original = skill.read_bytes()
        skill.write_bytes(original + b'\nchanged\n')
        self.assertEqual(sync.check(target, output, pin, 'standalone-skill')['target_diagnostic'],
                         {'reason': 'file_content_mismatch', 'changed_files': 1})
        skill.write_bytes(original)
        for path in paths:
            path.unlink()
        self.assertEqual(sync.check(target, output, pin, 'standalone-skill')['status'], 'same')

    def test_standalone_exact_coverage_missing_extra_and_bad_receipt(self):
        output, receipt, pin = self.bundle()
        target = self.home / 'skill'
        shutil.copytree(output / 'package/skills/project-wiki', target)
        extra = target / 'unexpected.txt'
        extra.write_text('Synthetic extra')
        result = sync.check(target, output, pin, 'standalone-skill')
        self.assertEqual(result['status'], 'invalid_target')
        self.assertEqual(result.get('target_diagnostic'),
                         {'reason': 'inventory_mismatch', 'missing_files': 0, 'unexpected_files': 1})
        self.assertNotIn(extra.name, json.dumps(result))
        extra.unlink()
        skill = target / 'SKILL.md'
        skill.write_bytes(skill.read_bytes() + b'\nSynthetic drift\n')
        result = sync.check(target, output, pin, 'standalone-skill')
        self.assertEqual(result['status'], 'different')
        self.assertEqual(result.get('target_diagnostic'),
                         {'reason': 'file_content_mismatch', 'changed_files': 1})
        skill.unlink()
        result = sync.check(target, output, pin, 'standalone-skill')
        self.assertEqual(result['status'], 'invalid_target')
        self.assertEqual(result.get('target_diagnostic'),
                         {'reason': 'inventory_mismatch', 'missing_files': 1, 'unexpected_files': 0})
        receipt['package_receipt']['canonical_skill_files']['../escape'] = '0' * 64
        path = self.home / 'bad-receipt.json'
        path.write_bytes(release.builder.json_bytes(receipt))
        self.assertEqual(sync.check(target, path, sync.sha256(path.read_bytes()), 'standalone-skill')['status'], 'invalid_candidate')

    def test_standalone_symlink_and_cache_alias_are_refused(self):
        output, receipt, pin = self.bundle()
        target = self.home / 'skill'
        shutil.copytree(output / 'package/skills/project-wiki', target)
        cache = target / '__pycache__'
        cache.mkdir()
        try:
            (cache / 'alias').symlink_to(output / 'package/LICENSE')
        except OSError:
            self.skipTest('Symlink creation unavailable on this host')
        result = sync.check(target, output, pin, 'standalone-skill')
        self.assertEqual(result['status'], 'invalid_target')
        self.assertEqual(result.get('target_diagnostic'), {'reason': 'aliased_target_entry'})
        alias = self.home / 'alias'
        alias.symlink_to(target, target_is_directory=True)
        result = sync.check(alias, output, pin, 'standalone-skill')
        self.assertEqual(result['status'], 'invalid_target')
        self.assertEqual(result.get('target_diagnostic'), {'reason': 'aliased_target'})
        self.assertEqual(result.get('byte_policy'), sync.plugin_doctor.SOURCE_BYTE_POLICY)
        self.assertEqual(result.get('ignored_existing_cache_names'), ['.pytest_cache'])

    def test_exact_git_blobs_exclude_ignored_checkout_and_ignore_export_attributes(self):
        (self.source / '.gitattributes').write_text('/project-wiki/SKILL.md export-ignore\n')
        self.base = self.commit()
        (self.source / '.git/info/exclude').write_text('project-wiki/ignored.md\n')
        (self.source / 'project-wiki/ignored.md').write_text('Synthetic ignored checkout-only payload')
        self.assertEqual(self.git('status', '--porcelain'), '')
        output, receipt, pin = self.bundle()
        self.assertTrue((output / 'package/skills/project-wiki/SKILL.md').is_file())
        self.assertFalse((output / 'package/skills/project-wiki/ignored.md').exists())
        self.assertEqual(receipt['package_receipt'], release.describe_commit(self.source, self.base)['package_receipt'])

    def test_descriptor_mismatch_and_external_baseline_change_stop_before_publish(self):
        output, baseline, pin = self.bundle()
        (self.source / 'project-wiki/SKILL.md').write_text('Synthetic next payload')
        for name in ('plugin.json', '.claude-plugin/marketplace.json'):
            path = self.source / name
            data = json.loads(path.read_text())
            (data['plugins'][0] if 'plugins' in data else data)['version'] = '0.2.40'
            path.write_text(json.dumps(data))
        commit = self.commit()
        env, event = self.publication_metadata(commit)
        api = FakeGitHub(commit)
        api.seed(baseline)
        original_bundle = release.bundle
        def mismatched(*args):
            result = original_bundle(*args)
            result['inputs_sha256'] = '0' * 64
            return result
        with patch.object(release, 'bundle', mismatched), self.assertRaisesRegex(ValueError, 'descriptor'):
            release.run_github(api, self.source, env, event, True)
        self.assertEqual(api.writes, [])
        original_request = api.request
        reads = 0
        def altered(path, *args, **kwargs):
            nonlocal reads
            if path.startswith('/releases?'):
                reads += 1
                if reads == 2:
                    api.releases[0]['target_commitish'] = '0' * 40
            return original_request(path, *args, **kwargs)
        with patch.object(api, 'request', altered), self.assertRaisesRegex(ValueError, 'baseline'):
            release.run_github(api, self.source, env, event, True)
        self.assertEqual(api.writes, [])

    def test_external_baseline_change_before_publication_and_failed_readback(self):
        output, baseline, pin = self.bundle()
        (self.source / 'project-wiki/SKILL.md').write_text('Synthetic next payload')
        for name in ('plugin.json', '.claude-plugin/marketplace.json'):
            path = self.source / name
            data = json.loads(path.read_text())
            (data['plugins'][0] if 'plugins' in data else data)['version'] = '0.2.40'
            path.write_text(json.dumps(data))
        commit = self.commit()
        env, event = self.publication_metadata(commit)
        for failure in ('baseline', 'readback', 'draft_receipt_bytes', 'published_receipt_bytes'):
            api = FakeGitHub(commit)
            api.seed(baseline)
            original = api.request
            reads = 0
            def changed(path, method='GET', *args, **kwargs):
                nonlocal reads
                if path.startswith('/releases?'):
                    reads += 1
                    if failure == 'baseline' and reads == 3:
                        api.releases[0]['target_commitish'] = '0' * 40
                result = original(path, method, *args, **kwargs)
                if failure == 'readback' and method == 'PATCH':
                    api.releases[-1]['draft'] = True
                change_draft = failure == 'draft_receipt_bytes' and path == '/releases/3' and method == 'GET'
                change_published = failure == 'published_receipt_bytes' and method == 'PATCH'
                if change_draft or change_published:
                    asset = next(a for a in result['assets'] if a['name'] == 'release-receipt.json')
                    api.assets[asset['id']] += b'\n'
                    asset['digest'] = 'sha256:' + sync.sha256(api.assets[asset['id']])
                return result
            with self.subTest(failure=failure), patch.object(api, 'request', changed):
                with self.assertRaises(ValueError) as failure_result:
                    release.run_github(api, self.source, env, event, True)
                if failure in ('draft_receipt_bytes', 'published_receipt_bytes'):
                    self.assertIn('differs from the CI digest', str(failure_result.exception))
                self.assertEqual(any(method == 'PATCH' for method, path in api.writes),
                                 failure in ('readback', 'published_receipt_bytes'))

    def test_workflow_gates_are_local_main_only_and_disabled(self):
        workflow = (ROOT / '.github/workflows/check.yml').read_text()
        for required in ('needs: [check, channel-candidates]', "github.event_name == 'push'", "github.ref == 'refs/heads/main'",
                         "github.repository_id == '1466210381'", "needs.check.result == 'success'",
                         "needs.channel-candidates.result == 'success'",
                         '${{ steps.build.outputs.release_receipt_sha256 }}',
                         'PWS_CI_RECEIPT_SHA256: ${{ needs.channel-candidates.outputs.release_receipt_sha256 }}',
                         "if: >-\n      false &&", 'cancel-in-progress: false', 'persist-credentials: false'):
            self.assertIn(required, workflow)
        self.assertNotIn('workflow_run:', workflow)
        self.assertNotIn('download-artifact', workflow)
        self.assertNotIn('secrets.', workflow)
        self.assertEqual(workflow.count('contents: write'), 1)


class FakeGitHub:
    """Synthetic API adapter; every publication call stays in memory."""
    def __init__(self, commit):
        self.commit = commit
        self.mutation = ''
        self.writes = []
        self.releases = []
        self.tags = {}
        self.assets = {}
        self.fail_upload = False

    def seed(self, receipt):
        tag = 'v' + receipt['version']
        self.tags[tag] = receipt['source_commit']
        self.assets[2] = release.builder.json_bytes(receipt)
        self.releases = [{'id': 1, 'tag_name': tag, 'target_commitish': receipt['source_commit'],
                          'draft': False, 'prerelease': False, 'assets': [
                              {'name': 'package.zip', 'id': 1, 'digest': 'sha256:' + receipt['archive_sha256']},
                              {'name': 'release-receipt.json', 'id': 2}]}]

    def request(self, path, method='GET', data=None, binary=False):
        if method != 'GET':
            self.writes.append((method, path))
            if path == '/git/refs':
                self.tags[data['ref'].removeprefix('refs/tags/')] = data['sha']
                return {}
            if path == '/releases':
                record = {**data, 'id': 3, 'assets': []}
                self.releases.append(record)
                return record
            if method == 'PATCH' and path == '/releases/3':
                self.releases[-1].update(data)
                return self.releases[-1]
            raise AssertionError('Unexpected mutation')
        if path == '':
            return {'id': sync.REPOSITORY_ID, 'full_name': sync.REPOSITORY,
                    'visibility': 'private' if self.mutation == 'private' else 'public', 'default_branch': 'main'}
        if path == '/git/ref/heads/main':
            return {'object': {'sha': '0' * 40 if self.mutation == 'stale' else self.commit}}
        if path.startswith('/commits/'):
            return [] if self.mutation == 'unmerged' else [{'merged_at': 'synthetic', 'merge_commit_sha': self.commit,
                    'base': {'ref': 'main', 'repo': {'id': sync.REPOSITORY_ID}}}]
        if path == '/actions/runs/42':
            return {'event': 'push', 'head_sha': self.commit, 'head_branch': 'main',
                    'path': 'other' if self.mutation == 'workflow' else '.github/workflows/check.yml',
                    'repository': {'id': sync.REPOSITORY_ID}}
        if path.startswith('/actions/runs/42/jobs'):
            jobs = [{'name': n, 'conclusion': 'failure' if self.mutation == 'failed' else 'success'} for n in release.EXPECTED_JOBS]
            if self.mutation == 'missing':
                jobs.pop()
            if self.mutation != 'candidate_missing':
                job = {'name': 'channel-candidates',
                       'conclusion': 'failure' if self.mutation == 'candidate_failed' else 'success'}
                jobs.append(job)
                if self.mutation == 'candidate_duplicate':
                    jobs.append(job)
            return {'total_count': len(jobs), 'jobs': jobs}
        if path == '/releases/3':
            return self.releases[-1]
        if path.startswith('/releases?'):
            return copy.deepcopy(self.releases)
        if path.startswith('/git/ref/tags/'):
            tag = path.removeprefix('/git/ref/tags/')
            if tag not in self.tags:
                raise urllib.error.HTTPError('synthetic', 404, 'absent', {}, None)
            return {'object': {'type': 'commit', 'sha': self.tags[tag]}}
        if path.startswith('/releases/assets/'):
            return self.assets[int(path.rsplit('/', 1)[1])]
        raise AssertionError('Unexpected read: ' + path)

    def upload(self, release_id, name, data):
        self.writes.append(('UPLOAD', name))
        asset = {'state': 'failed' if self.fail_upload else 'uploaded',
                 'digest': 'sha256:' + hashlib.sha256(data).hexdigest(),
                 'name': name, 'id': len(self.assets) + 10}
        self.assets[asset['id']] = data
        self.releases[-1]['assets'].append(asset)
        return asset
