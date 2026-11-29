"""A committed native router declaration shortens file-first prepare without granting execution."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_context_reading as fixture

wf = fixture.wf
SCRIPT = str(Path(wf.__file__).resolve())
DECLARATION = '.project-wiki/native-router.json'


class NativeRouterDeclarationTests(unittest.TestCase):
    setUp = fixture.ContextReadingTests.setUp
    git = fixture.ContextReadingTests.git

    def declare(self, value):
        path = self.root / DECLARATION
        path.parent.mkdir(exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding='utf-8')

    def commit_declaration(self):
        self.git('add', DECLARATION)
        self.git('commit', '-m', 'Review router declaration')

    def run_prepare(self, *extra, out='context.json'):
        args = [sys.executable, SCRIPT, 'prepare', '--root', str(self.root), '--query', 'editor',
                '--files', 'src/editor.py', *extra, '--output', str(Path(self.tmp.name) / out)]
        return subprocess.run(args, text=True, capture_output=True, encoding='utf-8')

    def test_short_prepare_uses_declared_prefix_and_tracks_the_declaration(self):
        self.declare({'argv': [sys.executable, 'native.py'], 'runtime_inputs': ['native.py'], 'note': 'reviewed'})
        self.commit_declaration()
        cp = self.run_prepare('--allow-native-execution')
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
        self.assertIn(f'NATIVE PREFIX: {DECLARATION}', cp.stdout)
        self.assertIn('src/editor.py', cp.stdout)
        saved = json.loads((Path(self.tmp.name) / 'context.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['native_argv'], [sys.executable, 'native.py'])
        self.assertEqual(saved['runtime_inputs'], ['native.py', DECLARATION])
        again = self.run_prepare('--allow-native-execution')
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertIn('REUSED', again.stdout)
        # Editing the declaration is a changed runtime input: the saved capture is no longer current.
        self.declare({'argv': [sys.executable, 'native.py', '--other'], 'runtime_inputs': ['native.py']})
        with self.assertRaises(ValueError):
            wf.check_capture(saved)

    def test_declaration_grants_no_execution(self):
        self.declare({'argv': [sys.executable, 'native.py'], 'runtime_inputs': ['native.py']})
        self.commit_declaration()
        program, runtime = wf.declared_native_router(self.root)
        with patch.object(wf.subprocess, 'run', side_effect=AssertionError('native ran')):
            with self.assertRaisesRegex(ValueError, 'opt-in'):
                wf.prepare(self.root, 'editor', ['src/editor.py'], program, runtime)
        cp = self.run_prepare()
        self.assertNotEqual(cp.returncode, 0)
        self.assertIn('opt-in', cp.stdout + cp.stderr)
        self.assertFalse((Path(self.tmp.name) / 'context.json').exists())

    def test_explicit_argv_still_wins_and_absence_names_both_ways_in(self):
        cp = self.run_prepare('--allow-native-execution')
        self.assertNotEqual(cp.returncode, 0)
        self.assertIn('--native-argv', cp.stdout + cp.stderr)
        self.assertIn(DECLARATION, cp.stdout + cp.stderr)
        self.declare({'argv': ['definitely-not-a-program'], 'runtime_inputs': ['native.py']})
        cp = self.run_prepare('--runtime-input', 'native.py', '--native-argv', json.dumps([sys.executable, 'native.py']),
                              '--allow-native-execution')
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
        self.assertNotIn('NATIVE PREFIX', cp.stdout)

    def test_default_requires_committed_unchanged_declaration(self):
        self.declare({'argv': [sys.executable, 'native.py'], 'runtime_inputs': ['native.py']})
        with self.assertRaisesRegex(ValueError, 'commit a reviewed'):
            wf.declared_native_router(self.root)
        self.commit_declaration()
        self.assertEqual(wf.declared_native_router(self.root)[0], [sys.executable, 'native.py'])
        self.declare({'argv': [sys.executable, 'native.py'], 'runtime_inputs': ['native.py'], 'note': 'local edit'})
        with self.assertRaisesRegex(ValueError, 'differs from HEAD'):
            wf.declared_native_router(self.root)

    def test_malformed_declarations_fail_closed(self):
        for value in ['{broken', [], {'argv': [], 'runtime_inputs': ['native.py']},
                      {'argv': [sys.executable], 'runtime_inputs': []},
                      {'argv': [sys.executable], 'runtime_inputs': ['/etc/passwd']},
                      {'argv': [sys.executable], 'runtime_inputs': ['../outside.py']},
                      {'argv': [sys.executable], 'runtime_inputs': ['native.py'], 'command': 'rm -rf /'}]:
            with self.subTest(value=value):
                self.declare(value)
                self.commit_declaration()
                with self.assertRaises(ValueError):
                    wf.declared_native_router(self.root)


if __name__ == '__main__':
    unittest.main()
