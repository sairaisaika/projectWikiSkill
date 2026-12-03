'''Offline verified candidates and independent channel transition checks.'''
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_release_sync as fixture
import release_channels as channels


class ReleaseChannelTests(unittest.TestCase):
    setUp = fixture.ReleaseSyncTests.setUp
    git = fixture.ReleaseSyncTests.git
    commit = fixture.ReleaseSyncTests.commit

    def build(self, name):
        path = self.home / name
        report = channels.build(self.source, path, self.git('rev-parse', 'HEAD'))
        return path, report

    def catalog(self, output, channel):
        directory, report = output
        return directory / 'catalogs' / channel, report['channels'][channel]['receipt_sha256']

    def verified(self, output, channel):
        return channels.verify_catalog(*self.catalog(output, channel))

    def version(self, value):
        for name in ('plugin.json', '.claude-plugin/marketplace.json'):
            path = self.source / name
            data = json.loads(path.read_bytes())
            (data['plugins'][0] if 'plugins' in data else data)['version'] = value
            path.write_bytes(channels.builder.json_bytes(data))

    def history_repo(self):
        repo = self.home / 'catalogs'
        repo.mkdir()
        fixture.release.git(repo, 'init', '-q')
        return repo

    def commit_catalog(self, repo, output, channel, *parents):
        root, _ = self.catalog(output, channel)
        for path in repo.iterdir():
            if path.name != '.git':
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
        shutil.copytree(root, repo, dirs_exist_ok=True)
        # Each synthetic snapshot comes from the copied files, never a prior index stat cache.
        fixture.release.git(repo, 'read-tree', '--empty')
        fixture.release.git(repo, 'add', '-A')
        tree = fixture.release.git(repo, 'write-tree')
        parent_args = [part for parent in parents for part in ('-p', parent)]
        commit = fixture.release.git(repo, '-c', 'user.name=Synthetic', '-c', 'commit.gpgsign=false',
                                     '-c', 'user.email=fixture@example.invalid', 'commit-tree',
                                     tree, *parent_args, '-m', f'Synthetic {channel} snapshot')
        expected_receipt = (root / channels.CHANNEL_RECEIPT).read_bytes()
        self.assertEqual(channels.git_objects(repo, 'show', f'{commit}:{channels.CHANNEL_RECEIPT}'),
                         expected_receipt)
        fixture.release.git(repo, 'update-ref', f'refs/heads/{channel}', commit)
        return commit

    def test_determinism_and_both_native_projections_share_one_package(self):
        first, second = self.build('first'), self.build('second')
        self.assertEqual(first[1], second[1])
        self.assertEqual((first[0] / 'bundle/package.zip').read_bytes(),
                         (second[0] / 'bundle/package.zip').read_bytes())
        stable, beta = self.verified(first, 'stable'), self.verified(first, 'beta')
        self.assertEqual(channels.identity(stable), channels.identity(beta))
        for channel in channels.CHANNELS:
            root, _ = self.catalog(first, channel)
            claude = json.loads((root / channels.CLAUDE).read_bytes())
            codex = json.loads((root / channels.CODEX).read_bytes())
            self.assertEqual(claude['name'], f'pws-{channel}')
            self.assertEqual(codex['name'], claude['name'])
            self.assertEqual(claude['plugins'][0]['source'], codex['plugins'][0]['source']['path'])
            self.assertNotIn('hooks', json.loads((root / channels.PACKAGE / 'plugin.json').read_bytes()))
        with self.assertRaises(FileExistsError):
            channels.build(self.source, first[0], self.base)

    def test_verify_refuses_tamper_wrong_pin_and_extra_files(self):
        output = self.build('candidate')
        root, digest = self.catalog(output, 'beta')
        with self.assertRaisesRegex(ValueError, 'trusted digest'):
            channels.verify_catalog(root, '0' * 64)
        manifest = root / channels.CODEX
        prior = manifest.read_bytes()
        manifest.write_bytes(prior.replace(b'./plugins/project-wiki', b'./outside'))
        with self.assertRaisesRegex(ValueError, 'projection differs'):
            channels.verify_catalog(root, digest)
        manifest.write_bytes(prior)
        extra = root / 'unexpected'
        extra.write_text('unexpected')
        with self.assertRaisesRegex(ValueError, 'root content'):
            channels.verify_catalog(root, digest)
        extra.unlink()
        skill = root / channels.PACKAGE / 'skills/project-wiki/SKILL.md'
        skill.write_bytes(skill.read_bytes() + b'\nTampered example.\n')
        with self.assertRaisesRegex(ValueError, 'package does not match'):
            channels.verify_catalog(root, digest)

    def test_versions_approval_channel_independence_and_explicit_rollback(self):
        a = self.build('a')
        stable_a, beta_a = [self.verified(a, name) for name in channels.CHANNELS]
        self.assertEqual(channels.transition(stable_a, approved_beta=beta_a), 'promotion_ready')
        changed_receipt = {**stable_a, 'release_receipt_sha256': '0' * 64, 'archive_sha256': '1' * 64}
        with self.assertRaisesRegex(ValueError, 'Same plugin version'):
            channels.transition(changed_receipt, approved_beta=beta_a)
        source_skill = self.source / 'project-wiki/SKILL.md'
        original = source_skill.read_bytes()
        # Existing version cannot name a second Git source or set of package bytes.
        source_skill.write_bytes(original + b'\nSynthetic candidate behavior.\n')
        self.commit()
        collision = self.verified(self.build('collision'), 'beta')
        with self.assertRaisesRegex(ValueError, 'Same plugin version'):
            channels.transition(collision, known=[stable_a])
        self.version('0.2.40')
        self.commit()
        b = self.build('b')
        stable_b, beta_b = [self.verified(b, name) for name in channels.CHANNELS]
        self.assertEqual(channels.transition(beta_b, beta_a, known=[stable_a]), 'beta_ready')
        self.assertEqual(channels.transition(stable_a, stable_a, known=[beta_b]), 'unchanged')
        with self.assertRaisesRegex(ValueError, 'approved beta'):
            channels.transition(stable_b, stable_a, approved_beta=beta_a)
        self.assertEqual(channels.transition(stable_b, stable_a, beta_b), 'promotion_ready')
        with self.assertRaisesRegex(ValueError, 'cannot move backward'):
            channels.transition(stable_a, stable_b, beta_a)
        root_a, pin_a = self.catalog(a, 'stable')
        restored = self.home / 'pinned-rollback'
        shutil.copytree(root_a, restored)
        self.assertEqual(channels.verify_catalog(restored, pin_a), stable_a)
        # Higher-version recovery can carry the exact previous Skill/CLI bytes.
        source_skill.write_bytes(original)
        self.version('0.2.41')
        self.commit()
        c = self.build('recovery')
        stable_c, beta_c = [self.verified(c, name) for name in channels.CHANNELS]
        self.assertEqual(stable_c['skill_sha256'], stable_a['skill_sha256'])
        self.assertEqual(channels.transition(stable_c, stable_b, beta_c), 'promotion_ready')

    def test_plan_promotion_reviews_both_complete_pinned_git_histories(self):
        a = self.build('a')
        self.version('0.2.40')
        self.commit()
        b = self.build('b')
        repo = self.history_repo()
        beta_a = self.commit_catalog(repo, a, 'beta')
        stable_a = self.commit_catalog(repo, a, 'stable')
        beta_b = self.commit_catalog(repo, b, 'beta', beta_a)
        root, pin = self.catalog(b, 'stable')
        # A dirty local file must not change the evidence from the pinned tree.
        (repo / channels.CHANNEL_RECEIPT).write_text('{}')
        before = {p.relative_to(repo): p.read_bytes() for p in repo.rglob('*') if p.is_file()}
        args = [sys.executable, str(fixture.ROOT / 'scripts/release_channels.py'),
                'plan-promotion', '--history-repo', str(repo), '--stable-head', stable_a,
                '--beta-head', beta_b, '--approved-beta-commit', beta_b, '--candidate', str(root), pin]
        result = subprocess.run(args, capture_output=True, text=True, check=True)
        plan = json.loads(result.stdout)
        self.assertEqual(plan['status'], 'promotion_ready')
        self.assertEqual(plan['bundle_verification'], 'not_supplied')
        with_bundle = subprocess.run([*args, '--bundle', str(b[0] / 'bundle')],
                                     capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(with_bundle.stdout), {**plan, 'bundle_verification': 'verified'})
        self.assertEqual(plan['history_counts'], {'stable': 1, 'beta': 2})
        self.assertEqual(plan['expected_heads'], {'stable': stable_a, 'beta': beta_b})
        self.assertEqual(plan['approved_beta_commit'], beta_b)
        self.assertFalse(plan['ref_written'])
        self.assertEqual(before, {p.relative_to(repo): p.read_bytes() for p in repo.rglob('*') if p.is_file()})
        with self.assertRaisesRegex(ValueError, 'reviewed pins'):
            channels.plan_promotion(plan['candidate'], repo, None, beta_b, beta_b)
        with self.assertRaisesRegex(ValueError, 'catalog repository root'):
            channels.plan_promotion(plan['candidate'], repo / 'plugins', stable_a, beta_b, beta_b)
        with self.assertRaisesRegex(ValueError, 'reachable from the pinned beta head'):
            channels.plan_promotion(plan['candidate'], repo, stable_a, beta_b, stable_a)
        with self.assertRaisesRegex(ValueError, 'approved beta'):
            channels.plan_promotion(plan['candidate'], repo, stable_a, beta_b, beta_a)
        with patch.object(channels, 'ref_heads', side_effect=[plan['expected_heads'], {'stable': None, 'beta': beta_b}]):
            with self.assertRaisesRegex(ValueError, 'changed during review'):
                channels.plan_promotion(plan['candidate'], repo, stable_a, beta_b, beta_b)
        stable_b = self.commit_catalog(repo, b, 'stable', stable_a)
        self.assertEqual(channels.plan_promotion(plan['candidate'], repo, stable_b, beta_b)['status'], 'unchanged')
        with self.assertRaisesRegex(ValueError, 'cannot move backward'):
            channels.plan_promotion(self.verified(a, 'stable'), repo, stable_b, beta_b, beta_a)
        bare = self.home / 'bare.git'
        fixture.release.git(repo, 'clone', '-q', '--bare', str(repo), str(bare))
        self.assertEqual(channels.plan_promotion(plan['candidate'], bare, stable_b, beta_b)['status'], 'unchanged')

    def test_plan_with_bundle_refuses_missing_damaged_or_receipt_only_input(self):
        output = self.build('candidate')
        root, pin = self.catalog(output, 'beta')
        bundle = output[0] / 'bundle'
        repo = self.history_repo()
        args = [sys.executable, str(fixture.ROOT / 'scripts/release_channels.py'),
                'plan-promotion', '--history-repo', str(repo), '--stable-head', 'absent',
                '--beta-head', 'absent', '--candidate', str(root), pin]
        valid = subprocess.run([*args, '--bundle', str(bundle)], capture_output=True, text=True)
        self.assertEqual(valid.returncode, 0, valid.stderr)
        plan = json.loads(valid.stdout)
        self.assertEqual(plan['status'], 'beta_ready')
        self.assertEqual(plan['bundle_verification'], 'verified')
        self.assertFalse(plan['ref_written'])
        archive = bundle / 'package.zip'
        original = archive.read_bytes()
        receipt = bundle / 'release-receipt.json'
        self.assertTrue(receipt.is_file())
        skill = self.source / 'project-wiki/SKILL.md'
        skill.write_bytes(skill.read_bytes() + b'\nDifferent synthetic artifact.\n')
        self.commit()
        alternate = self.build('same-version')
        self.assertEqual(alternate[1]['version'], output[1]['version'])
        self.assertNotEqual(alternate[1]['archive_sha256'], output[1]['archive_sha256'])
        for condition in ('receipt_only', 'other_bundle', 'damaged_zip', 'missing_zip'):
            with self.subTest(condition=condition):
                candidate = bundle
                if condition == 'receipt_only':
                    candidate = receipt
                elif condition == 'other_bundle':
                    candidate = alternate[0] / 'bundle'
                elif condition == 'damaged_zip':
                    archive.write_bytes(original + b'damaged')
                else:
                    archive.unlink()
                rejected = subprocess.run([*args, '--bundle', str(candidate)],
                                          capture_output=True, text=True)
                self.assertEqual(rejected.returncode, 1, rejected.stderr)
                self.assertIn('Offline bundle', json.loads(rejected.stdout)['error'])
        self.assertEqual(channels.ref_heads(repo), {'stable': None, 'beta': None})

    def test_plan_refuses_historical_collisions_and_backward_or_incomplete_history(self):
        a = self.build('a')
        skill = self.source / 'project-wiki/SKILL.md'
        skill.write_bytes(skill.read_bytes() + b'\nAlternate synthetic fixture.\n')
        self.commit()
        collision = self.build('collision')
        self.version('0.2.40')
        self.commit()
        b = self.build('b')
        target = self.verified(b, 'stable')
        repo = self.history_repo()
        # Bootstrap beta explicitly on a catalog repository with two absent refs.
        self.assertEqual(channels.plan_promotion(self.verified(a, 'beta'), repo, None, None)['status'],
                         'beta_ready')
        beta_a = self.commit_catalog(repo, a, 'beta')
        beta_collision = self.commit_catalog(repo, collision, 'beta', beta_a)
        beta_b = self.commit_catalog(repo, b, 'beta', beta_collision)
        with self.assertRaisesRegex(ValueError, 'in retained history'):
            channels.plan_promotion(target, repo, None, beta_b, beta_b)
        backward = self.commit_catalog(repo, a, 'beta', beta_b)
        with self.assertRaisesRegex(ValueError, 'history moved backward'):
            channels.plan_promotion(target, repo, None, backward, backward)
        shallow = self.home / 'shallow'
        fixture.release.git(repo, 'clone', '-q', '--depth', '1', '--branch', 'beta', repo.as_uri(), str(shallow))
        with self.assertRaisesRegex(ValueError, 'full local catalog repository'):
            channels.plan_promotion(target, shallow, None, backward, backward)
        merged = self.commit_catalog(repo, b, 'beta', beta_b, beta_a)
        with self.assertRaisesRegex(ValueError, 'history must be linear'):
            channels.plan_promotion(target, repo, None, merged, merged)

    def test_plan_refuses_stable_history_without_beta_and_ignores_replacement_objects(self):
        a = self.build('a')
        self.version('0.2.40')
        self.commit()
        b = self.build('b')
        repo = self.history_repo()
        beta_b = self.commit_catalog(repo, b, 'beta')
        stable_a = self.commit_catalog(repo, a, 'stable')
        target = self.verified(b, 'stable')
        with self.assertRaisesRegex(ValueError, 'stable catalog has no matching beta snapshot'):
            channels.plan_promotion(target, repo, stable_a, beta_b, beta_b)
        beta_a = self.commit_catalog(repo, a, 'beta')
        revised_beta_b = self.commit_catalog(repo, b, 'beta', beta_a)
        fixture.release.git(repo, 'replace', revised_beta_b, beta_b)
        plan = channels.plan_promotion(target, repo, stable_a, revised_beta_b, revised_beta_b)
        self.assertEqual(plan['history_counts'], {'stable': 1, 'beta': 2})
        root, _ = self.catalog(b, 'beta')
        manifest = root / channels.CODEX
        manifest.write_bytes(manifest.read_bytes() + b' ')
        tampered = self.commit_catalog(repo, b, 'beta', revised_beta_b)
        with self.assertRaisesRegex(ValueError, f'Cannot verify beta catalog at {tampered}: Channel projection differs'):
            channels.plan_promotion(target, repo, stable_a, tampered, revised_beta_b)
        fixture.release.git(repo, 'symbolic-ref', 'refs/heads/beta', 'refs/heads/stable')
        with self.assertRaisesRegex(ValueError, 'direct branch refs'):
            channels.plan_promotion(target, repo, stable_a, stable_a)
        fixture.release.git(repo, 'symbolic-ref', 'refs/heads/beta', 'refs/heads/unborn')
        with self.assertRaisesRegex(ValueError, 'direct branch refs'):
            channels.plan_promotion(target, repo, stable_a, None)
