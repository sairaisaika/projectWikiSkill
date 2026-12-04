"""Optional term binding routing, drift and preview."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_context_reading as fixture

wf = fixture.wf
WIKI = Path(wf.__file__).with_name('wiki.py')


class TermBindingTests(unittest.TestCase):
    setUp = fixture.ContextReadingTests.setUp
    git = fixture.ContextReadingTests.git
    prepare = fixture.ContextReadingTests.prepare
    view = fixture.ContextReadingTests.view

    def declare(self):
        path = self.root / '.project-wiki/terms.json'
        path.parent.mkdir(exist_ok=True)
        data = {'bindings': [
            {'term': 'Block', 'forms': {'fr': 'Bloc'},
             'implementation': {'path': 'src/editor.py', 'symbol': 'editor'},
             'surfaces': [{'path': 'strings.json', 'key': 'booking.label'},
                          {'path': 'copy.txt', 'anchor': 'Bloc', 'locale': 'fr'}],
             'owner': 'docs/wiki/feature.md#booking'},
            {'term': 'Availability', 'implementation': {'path': 'src/editor.py', 'symbol': 'editor'},
             'surfaces': [{'path': 'copy.txt', 'anchor': 'Availability'}],
             'owner': 'docs/wiki/feature.md#availability'}]}
        path.write_text(json.dumps(data), encoding='utf-8')
        (self.root / 'strings.json').write_text('{"booking": {"label": "Block"}}\n', encoding='utf-8')
        (self.root / 'copy.txt').write_text('Bloc\nAvailability\n', encoding='utf-8')
        (self.root / 'src/editor.py').write_text('def editor(): pass\n', encoding='utf-8')
        page = self.root / 'docs/wiki/feature.md'
        page.write_text(page.read_text(encoding='utf-8') + '\n## Booking\n\n## Availability\n', encoding='utf-8')
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, str(WIKI), 'terms', '--root', str(self.root), *args],
                              text=True, capture_output=True, encoding='utf-8')

    def test_prepare_and_no_match(self):
        self.declare()
        value = self.prepare(['src/editor.py'])
        text = wf.reading_module().summary_text(self.view(value), 'context.json')
        self.assertLess(text.index('FILE →'), text.index('TERMS:'))
        self.assertIn('Block (symbol editor)', text)
        self.assertIn('strings.json key booking.label', text)
        self.assertIn('Availability', text)
        value = self.prepare(['src/unknown.py'])
        self.assertNotIn('TERMS:', wf.reading_module().summary_text(self.view(value), 'context.json'))

    def test_no_declaration_byte_identical(self):
        value = self.prepare()
        reading = wf.reading_module()
        before = reading.summary_text(reading.summary(value), 'context.json').encode()
        (self.root / '.project-wiki').mkdir(exist_ok=True)
        (self.root / '.project-wiki/terms.json').write_text('{"bindings": []}', encoding='utf-8')
        after = reading.summary_text(reading.summary(self.prepare()), 'context.json').encode()
        self.assertEqual(before, after)

    def test_installed_cli_reads_do_not_leave_bytecode(self):
        self.declare()
        capture = Path(self.tmp.name) / 'prepared.json'
        env = os.environ.copy()
        env.pop('PYTHONDONTWRITEBYTECODE', None)
        env.pop('PYTHONPYCACHEPREFIX', None)
        calls = (
            ('workflow.py', ['prepare', '--root', str(self.root), '--query', 'editor',
                             '--files', 'src/editor.py', '--native-argv',
                             json.dumps([sys.executable, '-B', 'native.py']),
                             '--runtime-input', 'native.py', '--allow-native-execution', '--output', str(capture)],
             ['feature.md', 'consumer.md']),
            ('workflow.py', ['show', '--capture', str(capture), '--view', 'page', '--path', 'feature.md'],
             ['One writer serves the reader.']),
            ('wiki.py', ['terms', '--root', str(self.root), '--check'], ['No declared term drift found.']),
        )
        for script, args, expected in calls:
            with self.subTest(command=args[0]):
                install = Path(self.tmp.name) / (args[0] + '-skill')
                shutil.copytree(WIKI.parent.parent, install, ignore=shutil.ignore_patterns('__pycache__'))
                launcher = install / 'scripts' / script
                result = subprocess.run([sys.executable, str(launcher), *args], cwd=self.root, env=env,
                                        text=True, capture_output=True, encoding='utf-8', timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for text in expected:
                    self.assertIn(text, result.stdout)
                self.assertEqual(list(install.rglob('*.pyc')), [])

    def test_lookup_check_drift_and_preview(self):
        self.declare()
        self.assertEqual(self.cli('--check').returncode, 0)
        result = self.cli('--path', 'strings.json', '--key', 'booking.label')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Block', result.stdout)
        self.assertNotIn('Availability', result.stdout)
        before = (self.root / 'strings.json').read_bytes()
        preview = self.cli('Block', '--rename', 'Reservation')
        self.assertIn('copy.txt', preview.stdout)
        self.assertIn('src/editor.py', preview.stdout)
        self.assertIn('docs/wiki/feature.md#booking', preview.stdout)
        self.assertEqual(before, (self.root / 'strings.json').read_bytes())
        (self.root / 'strings.json').write_text('{"booking": {"label": "Other"}}', encoding='utf-8')
        (self.root / 'src/editor.py').write_text('pass\n', encoding='utf-8')
        result = self.cli('--check')
        self.assertEqual(result.returncode, 1)
        self.assertIn("expected 'Block'", result.stdout)
        self.assertIn('symbol editor missing', result.stdout)

    def test_object_literal_key_paths(self):
        self.declare()
        (self.root / 'strings.ts').write_text(
            "export const en = {\n"
            "  // booking: { label: 'Comment' }\n"
            "  booking: {\n"
            "    hint: 'label: not a key',\n"
            "    label: 'Block',\n"
            "    nested: { label: 'Other' },\n"
            "  },\n"
            "}\n", encoding='utf-8')
        path = self.root / '.project-wiki/terms.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['bindings'][0]['surfaces'].append({'path': 'strings.ts', 'key': 'booking.label'})
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertEqual(self.cli('--check').returncode, 0, self.cli('--check').stdout)
        text = (self.root / 'strings.ts').read_text(encoding='utf-8').replace("label: 'Block'", "label: 'Hold'")
        (self.root / 'strings.ts').write_text(text, encoding='utf-8')
        result = self.cli('--check')
        self.assertEqual(result.returncode, 1)
        self.assertIn("strings.ts key booking.label expected 'Block'", result.stdout)
        data['bindings'][0]['surfaces'][-1]['key'] = 'label'
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertIn('key missing or ambiguous', self.cli('--check').stdout)

    def test_missing_owner_page_is_drift(self):
        self.declare()
        path = self.root / '.project-wiki/terms.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['bindings'][1]['owner'] = 'docs/wiki/gone.md#availability'
        path.write_text(json.dumps(data), encoding='utf-8')
        result = self.cli('--check')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Missing reference: docs/wiki/gone.md#availability', result.stdout)

    def test_json_checks_decoded_leaf_and_rejects_duplicate_parent_keys(self):
        declaration = self.declare()
        source = self.root / 'strings.json'
        for content, diagnostic in (
            ('{"booking":{"label":"Changed","hint":"Block"}}', 'expected form absent'),
            ('{"booking":{"label":"Block"},"booking":{"hint":"Other"}}', 'duplicate JSON key'),
        ):
            with self.subTest(content=content):
                source.write_text(content, encoding='utf-8')
                result = self.cli('--check')
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(diagnostic, result.stdout)

        data = json.loads(declaration.read_text(encoding='utf-8'))
        data['bindings'][0]['forms']['fr'] = 'Bloc réservé'
        data['bindings'][0]['surfaces'] = [{'path': 'strings.json', 'key': 'booking.label', 'locale': 'fr'}]
        declaration.write_text(json.dumps(data), encoding='utf-8')
        source.write_text(json.dumps({'booking': {'label': 'Bloc réservé'}}), encoding='utf-8')
        result = self.cli('--check')
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_code_dictionary_does_not_use_nearby_values(self):
        declaration = self.declare()
        data = json.loads(declaration.read_text(encoding='utf-8'))
        data['bindings'][0]['surfaces'] = [{'path': 'strings.ts', 'key': 'booking.label'}]
        declaration.write_text(json.dumps(data), encoding='utf-8')
        (self.root / 'strings.ts').write_text(
            "export const en = {booking:{label:'Changed', hint:'Block'}}", encoding='utf-8')
        result = self.cli('--check')
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("strings.ts key booking.label expected 'Block'", result.stdout)

    def test_missing_owner_anchor_is_drift(self):
        declaration = self.declare()
        data = json.loads(declaration.read_text(encoding='utf-8'))
        data['bindings'][0]['owner'] = 'docs/wiki/feature.md#missing-owner'
        declaration.write_text(json.dumps(data), encoding='utf-8')
        result = self.cli('--check')
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn('Missing Markdown anchor: docs/wiki/feature.md#missing-owner', result.stdout)

    def test_terms_do_not_supply_the_native_runtime_input(self):
        self.declare()
        with patch.object(wf.subprocess, 'run', side_effect=AssertionError('native router ran')):
            with self.assertRaisesRegex(ValueError, 'runtime-input'):
                wf.prepare(self.root, 'editor', ['src/editor.py'], [sys.executable, 'native.py'], [],
                           allow_execution=True)

    def test_terms_created_after_capture_make_it_historical(self):
        capture = self.prepare()
        self.assertTrue(self.view(capture)['current_inputs_checked'])
        declaration = self.root / '.project-wiki/terms.json'
        declaration.parent.mkdir()
        declaration.write_text('{"bindings":[]}', encoding='utf-8')
        self.assertFalse(self.view(capture)['current_inputs_checked'])
        self.assertIn('historical projection', self.view(capture)['freshness'])
        self.assertIn('saved snapshot only', self.view(capture, snapshot_only=True)['freshness'])

    def test_capture_rejects_changed_declaration_during_prepare(self):
        declaration = self.declare()
        real_capture = wf.capture

        def replace_before_snapshot(*args, **kwargs):
            declaration.write_text('{"bindings":[]}', encoding='utf-8')
            return real_capture(*args, **kwargs)

        with patch.object(wf, 'capture', side_effect=replace_before_snapshot):
            with self.assertRaisesRegex(ValueError, 'terms.json'):
                self.prepare()

    def test_existing_declaration_is_bound_to_capture(self):
        declaration = self.declare()
        capture = self.prepare()
        self.assertTrue(self.view(capture)['current_inputs_checked'])
        self.assertIn('Block', [row['term'] for row in self.view(capture)['terms']])
        declaration.write_text('{"bindings":[]}', encoding='utf-8')
        self.assertFalse(self.view(capture)['current_inputs_checked'])
        self.assertIn('Block', [row['term'] for row in self.view(capture, snapshot_only=True)['terms']])

    def test_long_terms_keep_all_file_owners_on_the_first_cli_page(self):
        declaration = self.declare()
        data = json.loads(declaration.read_text(encoding='utf-8'))
        data['bindings'][0]['surfaces'] += [
            {'path': f'copy/surface-{i}.json', 'key': 'booking.label'} for i in range(120)]
        declaration.write_text(json.dumps(data), encoding='utf-8')
        artifact = Path(self.tmp.name) / 'context.json'
        command = [sys.executable, wf.__file__, 'prepare', '--root', str(self.root), '--query', 'editor',
                   '--files', 'src/editor.py', '--native-argv', json.dumps([sys.executable, 'native.py']),
                   '--runtime-input', 'native.py', '--allow-native-execution', '--output', str(artifact)]
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('src/editor.py → feature.md, consumer.md', result.stdout)
        self.assertIn('NEXT PART:', result.stdout)
        saved = json.loads(artifact.read_bytes())
        self.assertIn('copy/surface-119.json key booking.label', self.view(saved)['terms'][0]['surfaces'])

    def test_malformed_fails_closed(self):
        path = self.declare()
        for text in ('{', '{}', '{"bindings":[{"term":"Block"}]}'):
            path.write_text(text, encoding='utf-8')
            result = self.cli('--check')
            self.assertEqual(result.returncode, 1)
            self.assertIn('.project-wiki/terms.json', result.stdout)
            with self.assertRaisesRegex(ValueError, 'terms.json'):
                self.prepare()


if __name__ == '__main__':
    unittest.main()
