"""A source may name a whole file: it has no line, it is fingerprinted, compared and reviewed as the whole file."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki_whole_file', REPO / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

SCHEMA = 'create table articles (\n  id int,\n  title text\n);\n'
SOURCE = {'id': 'schema', 'role': 'contract', 'path': 'src/schema.sql', 'whole_file': True,
          'reason': 'The table the service reads.'}


def prepare(root):
    shutil.copytree(REPO / 'evals/fixture-project', root, ignore=shutil.ignore_patterns('__pycache__'))
    (root / 'src/schema.sql').write_text(SCHEMA, encoding='utf-8', newline='\n')
    target = root / 'docs/wiki/routes.json'
    manifest = json.loads(target.read_text(encoding='utf-8'))
    route = next(row for row in manifest['routes'] if row['id'] == 'public-api')
    route['sources'].append(dict(SOURCE))
    target.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = (Path(temp.name) / 'project').resolve()
        prepare(self.root)

    def call(self, *args, root=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = wiki.main([*args, '--root', str(root or self.root)])
        return code, output.getvalue()

    def manifest(self):
        return json.loads((self.root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))

    def save(self, manifest):
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8',
                                                         newline='\n')

    def change_source(self, **fields):
        manifest = self.manifest()
        source = next(s for row in manifest['routes'] for s in row['sources'] if s['id'] == 'schema')
        for key, value in fields.items():
            if value is ...:
                source.pop(key, None)
            else:
                source[key] = value
        self.save(manifest)

    def index_location(self):
        index = json.loads((self.root / 'docs/wiki/route-index.json').read_text(encoding='utf-8'))
        route = next(row for row in index['routes'] if row['id'] == 'public-api')
        return next(item for item in route['locations'] if item['id'] == 'schema')


class WholeFileSources(Case):
    def test_a_whole_file_source_builds_and_the_index_keeps_it_without_a_line(self):
        code, output = self.call('build')
        self.assertEqual(code, 0, output)
        location = self.index_location()
        self.assertIs(location['whole_file'], True)
        self.assertIsNone(location['line'])
        self.assertNotIn('symbol', location)
        self.assertNotIn('needle', location)
        self.assertEqual(location['sha256'], hashlib.sha256(SCHEMA.encode('utf-8')).hexdigest())

    def test_whole_file_must_be_the_literal_true(self):
        for value in (False, 'true', 1, None, []):
            with self.subTest(value=value):
                self.change_source(whole_file=value)
                code, output = self.call('build')
                self.assertNotEqual(code, 0)
                self.assertIn('whole_file must be true when present: src/schema.sql', output)

    def test_a_whole_file_source_with_a_selector_key_is_refused(self):
        for extra in ({'symbol': 'articles'}, {'needle': 'create table'}, {'symbol': None}, {'needle': ''}):
            with self.subTest(extra=extra):
                self.change_source(**{'symbol': ..., 'needle': ...})
                self.change_source(**extra)
                code, output = self.call('build')
                self.assertNotEqual(code, 0)
                self.assertIn('A whole_file source names no symbol or needle: src/schema.sql', output)

    def test_a_source_with_no_selector_and_no_flag_is_still_refused(self):
        self.change_source(whole_file=...)
        code, output = self.call('build')
        self.assertNotEqual(code, 0)
        self.assertIn('Choose exactly one symbol or needle', output)

    def test_a_python_file_that_is_empty_or_does_not_parse_resolves_as_a_whole_file(self):
        (self.root / 'src/empty.py').write_text('', encoding='utf-8')
        (self.root / 'src/broken.py').write_text('def (:\n', encoding='utf-8')
        manifest = self.manifest()
        route = next(row for row in manifest['routes'] if row['id'] == 'public-api')
        route['sources'] += [{'id': 'empty', 'role': 'contract', 'path': 'src/empty.py', 'whole_file': True,
                              'reason': 'Empty.'},
                             {'id': 'broken', 'role': 'contract', 'path': 'src/broken.py', 'whole_file': True,
                              'reason': 'Not Python yet.'}]
        self.save(manifest)
        code, output = self.call('build')
        self.assertEqual(code, 0, output)

    def test_a_file_that_is_not_utf8_text_is_refused(self):
        (self.root / 'src/schema.sql').write_bytes(b'\xff\xfe\x00create')
        code, output = self.call('build')
        self.assertNotEqual(code, 0)
        self.assertIn('UTF-8', output)

    def test_a_missing_file_is_refused(self):
        (self.root / 'src/schema.sql').unlink()
        code, output = self.call('build')
        self.assertNotEqual(code, 0)
        self.assertIn('src/schema.sql', output)

    def test_outputs_mark_the_whole_file_and_print_no_line(self):
        self.assertEqual(self.call('build')[0], 0)
        outputs = {
            'brief': self.call('query', 'public request failures', '--brief')[1],
            'query': self.call('query', 'public request failures')[1],
            'context': self.call('context', '--file', 'src/schema.sql')[1],
            'index': (self.root / 'docs/wiki/route-index.md').read_text(encoding='utf-8'),
        }
        for name, text in outputs.items():
            with self.subTest(output=name):
                self.assertIn('src/schema.sql (whole file)', text)
                self.assertNotIn('src/schema.sql:None', text)
                self.assertNotIn('src/schema.sql:1', text)
        self.assertIn('SOURCE schema: src/schema.sql (whole file)', outputs['context'])
        self.assertIn('WIKI REGISTRATION public-api / schema: src/schema.sql (whole file)', outputs['context'])

    def test_context_names_the_route_that_registers_the_file(self):
        self.assertEqual(self.call('build')[0], 0)
        code, output = self.call('context', '--file', 'src/schema.sql')
        self.assertEqual(code, 0, output)
        self.assertIn('OWNER public-api', output)
        self.assertNotIn('UNREGISTERED', output)

    def test_find_json_keeps_the_whole_file_mark(self):
        self.assertEqual(self.call('build')[0], 0)
        code, output = self.call('find', 'public request failures', '--json')
        self.assertEqual(code, 0, output)
        self.assertIn('"whole_file": true', output)

    def test_a_reuse_rule_cannot_name_a_whole_file(self):
        manifest = self.manifest()
        route = next(row for row in manifest['routes'] if row['id'] == 'public-api')
        route['rules'].append({'id': 'one-schema', 'statement': 'Read articles from this table only.',
                               'source_ids': ['schema'], 'reuse': True})
        self.save(manifest)
        code, output = self.call('build')
        self.assertNotEqual(code, 0)
        self.assertIn('reuse', output)
        self.assertIn('whole_file', output)

    def test_query_keeps_the_refusal_of_a_reuse_rule_that_names_a_whole_file(self):
        manifest = self.manifest()
        route = next(row for row in manifest['routes'] if row['id'] == 'public-api')
        route['rules'].append({'id': 'one-schema', 'statement': 'Read articles from this schema table only.',
                               'source_ids': ['schema'], 'reuse': True})
        self.save(manifest)
        for args in (('query', 'schema table articles'), ('query', 'schema table articles', '--brief')):
            with self.subTest(args=args):
                code, output = self.call(*args)
                self.assertNotIn("'warning'", output)
                self.assertIn('src/schema.sql (UNRESOLVED: a reuse rule names a declaration to reuse, not a whole_file '
                              'source)', output)
        code, output = self.call('query', 'schema table articles', '--json')
        reuse = json.loads(output)['reuse']
        self.assertEqual([(item['line'], item['warning']) for item in reuse],
                         [(None, 'a reuse rule names a declaration to reuse, not a whole_file source')])

    def test_a_malformed_flag_is_refused_before_the_file_is_read(self):
        (self.root / 'src/schema.sql').unlink()
        for fields in ({'whole_file': False}, {'symbol': 'articles'}):
            with self.subTest(fields=fields):
                self.change_source(**fields)
                code, output = self.call('build')
                self.assertNotEqual(code, 0)
                self.assertIn('whole_file', output)
                self.assertNotIn('Missing source', output)
                self.change_source(whole_file=True, symbol=...)

    def test_a_diagram_call_cannot_start_at_a_whole_file(self):
        manifest = self.manifest()
        route = next(row for row in manifest['routes'] if row['id'] == 'recovery')
        handler = next(s for s in route['sources'] if s['id'] == 'handler')
        handler.pop('symbol')
        handler['whole_file'] = True
        self.save(manifest)
        code, output = self.call('build')
        self.assertNotEqual(code, 0)
        self.assertIn('Python symbols', output)

    def test_schema_1_refuses_a_whole_file_source(self):
        row = {'id': 'legacy', 'title': 'Legacy', 'boundary': 'b', 'docs': [], 'sources': [dict(SOURCE)]}
        with self.assertRaisesRegex(wiki.Invalid, 'schema 2'):
            wiki.resolve_route(self.root, row, 1)

    def test_audit_counts_whole_file_sources_apart(self):
        self.assertEqual(self.call('build')[0], 0)
        code, output = self.call('audit')
        report = json.loads(output)
        route = next(row for row in report['routes'] if row['id'] == 'public-api')
        self.assertEqual((route['locations'], route['whole_file_locations']), (4, 1))
        other = next(row for row in report['routes'] if row['id'] == 'recovery')
        self.assertEqual(other['whole_file_locations'], 0)


class WholeFileComparisonAndReceipts(unittest.TestCase):
    """A rule cites the whole file; the head tree changes its indentation."""

    def setUp(self):
        try:
            capability = subprocess.run(['git', '--no-lazy-fetch', '--version'], capture_output=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            self.skipTest('Receipt tests require Git 2.45+ with --no-lazy-fetch support')
        if capability.returncode:
            self.skipTest('Receipt tests require Git 2.45+ with --no-lazy-fetch support')
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        top = Path(temp.name).resolve()
        self.base, self.head = top / 'base', top / 'head'
        for root in (self.base, self.head):
            prepare(root)
            target = root / 'docs/wiki/routes.json'
            manifest = json.loads(target.read_text(encoding='utf-8'))
            rule = next(row for row in manifest['routes'] if row['id'] == 'public-api')['rules'][0]
            rule['source_ids'].append('schema')
            rule['review'] = {'section': 'docs/wiki/interfaces.md#public-api'}
            target.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')
        (self.head / 'src/schema.sql').write_text(SCHEMA.replace('  id int', '    id int'), encoding='utf-8',
                                                  newline='\n')
        self.git('init', '-q')
        self.git('config', 'user.name', 'Synthetic reviewer')
        self.git('config', 'user.email', 'review@example.invalid')
        self.commit()

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.head), *args], capture_output=True, text=True, check=True).stdout

    def commit(self):
        self.git('add', '--all')
        self.git('commit', '-qm', 'Synthetic change')
        return self.git('rev-parse', 'HEAD').strip()

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.head)])
        return code, json.loads(output.getvalue())

    def comparison(self):
        self.assertEqual(self.call('build')[0], 0)
        return self.call('check', '--base-root', str(self.base))[1]['base_comparison']

    def test_an_indentation_change_inside_the_file_lists_the_rule(self):
        listed = self.comparison()['rules_to_review']
        self.assertEqual([(row['route_id'], row['rule_id']) for row in listed], [('public-api', 'failure-not-empty')])
        self.assertIn('schema', json.dumps(listed))
        self.assertIn('"file"', json.dumps(listed))

    def test_a_receipt_on_the_whole_file_acknowledges_the_change(self):
        revision = self.git('rev-parse', 'HEAD').strip()
        code, result = self.call('review', 'public-api', 'failure-not-empty', '--revision', revision)
        self.assertEqual(code, 0, result)
        self.assertEqual(self.comparison()['rules_to_review'], [])
        manifest = json.loads((self.head / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        rule = next(row for row in manifest['routes'] if row['id'] == 'public-api')['rules'][0]
        target = next(t for t in rule['review']['baseline']['targets'] if t['key'] == 'source:schema')
        self.assertEqual((target['kind'], target['selector'], target['line']), ('file', '', 1))

    def test_changing_a_whole_file_source_into_a_needle_needs_a_new_review(self):
        revision = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', revision)[0], 0)
        self.assertEqual(self.call('build')[0], 0)
        self.commit()
        target = self.head / 'docs/wiki/routes.json'
        manifest = json.loads(target.read_text(encoding='utf-8'))
        source = next(s for row in manifest['routes'] for s in row['sources'] if s['id'] == 'schema')
        del source['whole_file']
        source['needle'] = 'create table articles'
        target.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')
        self.assertEqual(self.call('build')[0], 0)
        self.commit()
        reviews = self.call('check', '--reviews')[1]['section_reviews']['rules']
        state = next(row for row in reviews if row['rule_id'] == 'failure-not-empty')
        self.assertNotEqual(state['status'], 'reviewed')


if __name__ == '__main__':
    unittest.main()
