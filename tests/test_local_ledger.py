import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'project-wiki/scripts/local_ledger.py'


class LocalLedgerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repo = self.base / 'repo'
        self.repo.mkdir()
        self.env = dict(os.environ, PROJECT_WIKI_LOCAL=str(self.base / 'ledger'))
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')
        (self.repo / 'file').write_text('base')
        self.git('add', 'file')
        self.git('commit', '-qm', 'initial')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
        self.tree = self.base / 'tree'
        self.git('worktree', 'add', '-qb', 'task', str(self.tree))

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *args, cwd=None):
        return subprocess.run(['git', '-C', str(cwd or self.repo), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def cli(self, *args, env=None):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], cwd=self.repo, env=env or self.env, text=True, capture_output=True)

    def register(self):
        result = self.cli('register', self.tree, '--kind', 'worktree', '--purpose', 'task work', '--retention', 'until-merged')
        self.assertEqual(result.returncode, 0, result.stderr)

    def row(self):
        result = self.cli('inventory', '--json')
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)[0]

    def old(self):
        for item in [self.tree, self.tree / 'file']:
            os.utime(item, (1, 1))

    def test_restore_and_plan(self):
        self.register(); self.old()
        row = self.row()
        self.assertEqual(row['restore']['branch'], 'task')
        self.assertEqual(row['verdict'], 'reclaimable')
        plan = self.cli('plan')
        self.assertIn('worktree remove', plan.stdout)
        self.assertTrue(self.tree.exists())

    def test_dirty_unpushed_ignored_and_recent(self):
        self.register()
        self.assertEqual(self.row()['verdict'], 'keep')
        (self.tree / 'file').write_text('changed')
        self.assertEqual(self.row()['verdict'], 'needs-owner')
        self.git('add', 'file', cwd=self.tree)
        self.git('commit', '-qm', 'change', cwd=self.tree)
        self.assertEqual(self.row()['verdict'], 'needs-owner')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD', cwd=self.tree)
        (self.tree / '.gitignore').write_text('*.tmp\n')
        self.git('add', '.gitignore', cwd=self.tree)
        self.git('commit', '-qm', 'ignore', cwd=self.tree)
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD', cwd=self.tree)
        (self.tree / 'evidence.tmp').write_text('evidence')
        self.assertEqual(self.row()['git']['ignored_non_cache_count'], 1)
        self.assertEqual(self.row()['verdict'], 'needs-owner')

    def inv(self, root):
        result = self.cli('inventory', '--root', root, '--json')
        self.assertEqual(result.returncode, 0, result.stderr)
        return {x['path']: x for x in json.loads(result.stdout)}

    def test_unregistered_and_inside_refused(self):
        # Observed on a real host: a backlog nobody registered must still be sorted by evidence, not all "needs-owner".
        (self.base / 'loose').mkdir()
        rows = self.inv(self.base)
        tree = rows[str(self.tree)]
        self.assertEqual(tree['verdict'], 'keep')                       # recent activity
        self.assertIn('unregistered: no recorded purpose or retention', tree['evidence'])
        self.assertEqual(rows[str(self.base / 'loose')]['verdict'], 'needs-owner')  # no git evidence, owner decides
        self.old()
        self.assertEqual(self.inv(self.base)[str(self.tree)]['verdict'], 'reclaimable')
        env = dict(self.env, PROJECT_WIKI_LOCAL=str(self.repo / 'ledger'))
        self.assertNotEqual(self.cli('index', env=env).returncode, 0)
        self.assertFalse((self.repo / 'ledger').exists())

    def test_build_caches_are_not_evidence_but_tmp_is(self):
        (self.tree / '.gitignore').write_text('.next/\ntmp/\n')
        self.git('add', '.gitignore', cwd=self.tree)
        self.git('commit', '-qm', 'ignore', cwd=self.tree)
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD', cwd=self.tree)
        (self.tree / '.next').mkdir(); (self.tree / '.next' / 'build.js').write_text('x')
        self.old(); os.utime(self.tree / '.gitignore', (1, 1))
        row = self.inv(self.base)[str(self.tree)]
        self.assertEqual(row['git']['ignored_non_cache_count'], 0)
        (self.tree / 'tmp').mkdir(); (self.tree / 'tmp' / 'notes.md').write_text('evidence')
        os.utime(self.tree / 'tmp' / 'notes.md', (1, 1)); os.utime(self.tree / 'tmp', (1, 1))
        row = self.inv(self.base)[str(self.tree)]
        self.assertEqual(row['verdict'], 'needs-owner')
        self.assertIn('git: 1 ignored non-cache files', row['evidence'])

    def test_landed_by_content_squash(self):
        # Work that reached the default branch through a squash/integration commit: ancestry says "not merged", but every
        # file the tree changes is byte-identical to the default branch, so it is reclaimable (with --force in the plan).
        (self.tree / 'file').write_text('feature')
        self.git('commit', '-qam', 'feature', cwd=self.tree)
        (self.tree / 'extra').write_text('more')          # uncommitted, untracked copy of something that also landed
        (self.repo / 'file').write_text('feature'); (self.repo / 'extra').write_text('more')
        self.git('add', 'file', 'extra'); self.git('commit', '-qm', 'squash of task')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.old(); os.utime(self.tree / 'extra', (1, 1))
        row = self.inv(self.base)[str(self.tree)]
        self.assertEqual((row['git']['merged'], row['git']['unlanded_files']), (False, 0))
        self.assertEqual(row['verdict'], 'reclaimable')
        plan = self.cli('plan', '--root', self.base)
        self.assertIn('worktree remove --force', plan.stdout)
        self.assertTrue(self.tree.exists())
        # The default branch moves on after the squash: still landed (the tree's content is in its history).
        (self.repo / 'file').write_text('feature v2'); self.git('commit', '-qam', 'later change by someone else')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.assertEqual(self.inv(self.base)[str(self.tree)]['verdict'], 'reclaimable')
        (self.tree / 'extra').write_text('different'); os.utime(self.tree / 'extra', (1, 1))
        row = self.inv(self.base)[str(self.tree)]
        self.assertEqual(row['verdict'], 'needs-owner')
        self.assertIn('1 files differ from the default branch', ' '.join(row['evidence']))

    def test_project_declared_regenerable_paths(self):
        (self.tree / '.gitignore').write_text('tmp/\n')
        self.git('add', '.gitignore', cwd=self.tree); self.git('commit', '-qm', 'ignore', cwd=self.tree)
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD', cwd=self.tree)
        (self.tree / 'tmp').mkdir(); (self.tree / 'tmp' / 'stamp.json').write_text('{}')
        (self.tree / 'MAP.md').write_text('generated index')
        for p in (self.tree / 'tmp' / 'stamp.json', self.tree / 'tmp', self.tree / 'MAP.md', self.tree / '.gitignore'): os.utime(p, (1, 1))
        self.old()
        self.assertEqual(self.inv(self.base)[str(self.tree)]['verdict'], 'needs-owner')
        cfg = self.tree / '.project-wiki'; cfg.mkdir()
        (cfg / 'local-ledger.json').write_text(json.dumps({'regenerable': ['tmp/stamp*.json', 'MAP.md', '.project-wiki/*']}))
        for p in (cfg / 'local-ledger.json', cfg): os.utime(p, (1, 1))
        self.old()
        row = self.inv(self.base)[str(self.tree)]
        self.assertEqual((row['git']['ignored_non_cache_count'], row['git']['unlanded_files']), (0, 0))
        self.assertEqual(row['verdict'], 'reclaimable')

    @unittest.skipUnless(sys.platform.startswith('linux'), 'process cwd inspection is Linux-only')
    def test_own_process_cwd_keeps_resource(self):
        self.old()
        proc = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'], cwd=self.tree)
        try:
            row = self.inv(self.base)[str(self.tree)]
            self.assertTrue(row['in_use'])
            self.assertEqual(row['verdict'], 'keep')
        finally:
            proc.kill(); proc.wait()


if __name__ == '__main__':
    unittest.main()
