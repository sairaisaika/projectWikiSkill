'''Offline verified candidates and independent channel transition checks.'''
import json
from pathlib import Path
import shutil
import unittest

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
