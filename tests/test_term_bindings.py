"""Optional term binding routing, drift and preview."""
import json
from pathlib import Path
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
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, str(WIKI), 'terms', '--root', str(self.root), *args],
                              text=True, capture_output=True, encoding='utf-8')

    def test_prepare_and_no_match(self):
        self.declare()
        value = self.prepare(['src/editor.py'])
        text = wf.reading_module().summary_text(self.view(value), 'context.json')
        self.assertLess(text.index('TERMS:'), text.index('FILE →'))
        self.assertIn('Block (symbol editor)', text)
        self.assertIn('strings.json key booking.label', text)
        self.assertIn('Availability', text)
        with patch.object(wf, 'capture', wraps=wf.capture):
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
        self.assertIn('owner page docs/wiki/gone.md missing', result.stdout)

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
