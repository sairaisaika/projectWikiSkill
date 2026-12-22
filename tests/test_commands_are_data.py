"""Recorded check commands are data: no helper command runs them."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki_commands_are_data', REPO / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)


class CommandsAreDataTests(unittest.TestCase):
    """Every route records a check command that would leave a marker file if anything ran it."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        top = Path(self.temporary.name).resolve()
        self.root, self.base = top / 'project', top / 'base'
        for root in (self.root, self.base):
            shutil.copytree(REPO / 'evals/fixture-project', root, ignore=shutil.ignore_patterns('__pycache__'))
        self.marker = top / 'a-recorded-command-ran'
        self.canary = f'"{sys.executable}" -c "open(\'{self.marker.as_posix()}\', \'w\').close()"'
        manifest = json.loads((self.root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        for row in manifest['routes']:
            row['checks'] = [{'command': self.canary, 'scope': 'Synthetic canary; it must never run.'}]
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(manifest), encoding='utf-8')

    def run_helper(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*arguments, '--root', str(self.root)])
        return code, output.getvalue()

    def test_the_canary_itself_works_when_run(self):
        # The canary is a fixed synthetic string built in setUp, run through a shell on purpose:
        # a recorded command is a shell line, and this shows the marker would appear if one ran.
        self.assertEqual(subprocess.run(self.canary, shell=True, check=False).returncode, 0)
        self.assertTrue(self.marker.exists())

    def test_no_helper_command_runs_a_recorded_check_command(self):
        spawned = []
        real_run = wiki.subprocess.run

        def recording_run(argv, *args, **kwargs):
            spawned.append(argv)
            return real_run(argv, *args, **kwargs)

        real_popen = wiki.subprocess.Popen

        def recording_popen(argv, *args, **kwargs):
            # subprocess.run starts its process through Popen, so a real Git query passes here too.
            spawned.append(argv)
            return real_popen(argv, *args, **kwargs)

        refused = AssertionError('the helper started a process outside its fixed Git queries')
        tasks = str(REPO / 'evals/tasks.json')
        invocations = [
            ('audit',), ('build',), ('check',), ('check', '--reviews'), ('check', '--base-root', str(self.base)),
            ('status',), ('find', 'retry bound'), ('find', 'retry bound', '--json'), ('query', 'retry bound'),
            ('list',), ('task',), ('context', 'retry bound'), ('context', '--file', 'src/recovery.py'),
            ('evaluate', '--tasks', tasks), ('eval', '--tasks', tasks), ('terms',),
            ('locate', '--file', 'src/recovery.py', '--symbol', 'retry_delay'),
            ('context', '--file', 'src/recovery.py', '--history'),
            ('review', 'recovery', 'bounded-retry', '--revision', 'a' * 40),
        ]
        scripts = str(REPO / 'project-wiki/scripts')  # `terms` imports its sibling module, as it does when run as a script
        with mock.patch.object(wiki.subprocess, 'run', side_effect=recording_run), \
                mock.patch.object(wiki.subprocess, 'Popen', side_effect=recording_popen), \
                mock.patch('os.system', side_effect=refused), mock.patch('os.popen', side_effect=refused), \
                mock.patch.object(sys, 'path', [scripts, *sys.path]):
            for arguments in invocations:
                with self.subTest(command=' '.join(arguments[:2])):
                    self.run_helper(*arguments)
        # The marker does not depend on which API started a process: if the canary ran by any
        # route, the file exists. The patches above additionally catch a start that failed to run it.
        self.assertFalse(self.marker.exists(), 'a recorded check command was executed')
        # Git by its whole path, as PATH gives it: a program of that name in the folder the helper runs in is not started.
        self.assertTrue(all(isinstance(argv, list) and os.path.isabs(argv[0]) and Path(argv[0]).stem == 'git'
                            for argv in spawned), spawned)
        # Only the helper's fixed read-only queries: each call names exactly one of these Git commands.
        queries = {'rev-parse', 'log', 'ls-files', 'show', 'cat-file'}
        self.assertTrue(all(len([part for part in argv if part in queries]) == 1 for argv in spawned), spawned)

    def test_the_recorded_command_is_still_reported_as_text(self):
        self.assertEqual(self.run_helper('build')[0], 0)
        code, output = self.run_helper('find', 'retry bound', '--json')
        self.assertEqual(code, 0, output)
        self.assertEqual(json.loads(output)['evidence']['checks'], [self.canary])
        self.assertFalse(self.marker.exists())


if __name__ == '__main__':
    unittest.main()
