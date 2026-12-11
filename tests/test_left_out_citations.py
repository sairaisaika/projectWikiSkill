"""A left_out entry may name any file: a citation that names only such a file is counted apart, not listed as a gap."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('left_out_citations_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

FILES = {
    'wiki/billing.md': '# Billing\n\nThe total is computed in `src/billing.py` by `total`.\n',
    'wiki/shipping.md': '# Shipping\n\nThe fee comes from `src/shipping.py` by `fee`.\n',
    'src/billing.py': 'def total(cart):\n    return 1\n',
    'src/shipping.py': 'def fee(parcel):\n    return 1\n',
    'tools/one.py': 'def one():\n    return 1\n',
    'fixtures/sample.json': '{"currency": "EUR"}\n',
    'reports/old.json': '{"passed": 3}\n',
    'reports/kept.json': '{"passed": 4}\n',
    'checks/test_billing.py': 'def test_total():\n    assert True\n',
}
# Added after the routes are derived, so that no route holds these files.
LATER = ('\nSettings: `fixtures/sample.json`.\n\nOld numbers: `reports/old.json`.\n\n'
         'The script `tools/one.py`.\n')
WHY_CITED = 'a page or a route refers to every file it names'
WHY_NOTHING = 'names no code file, and a route holds every file it names that a page cites by path alone'
WHY_MIXED = ('a page or a route refers to every code file it names, and a route holds every other file it names '
             'that a page cites by path alone')


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = (Path(temp.name) / 'project').resolve()
        for name, content in FILES.items():
            self.put(name, content)
        self.target = self.root / 'docs/wiki/routes.json'
        self.assertEqual(self.adopt('--write')[0], 0)
        self.append('wiki/billing.md', LATER)

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def append(self, name, text):
        self.put(name, (self.root / name).read_text(encoding='utf-8') + text)

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.root)])
        return code, output.getvalue()

    def adopt(self, *args):
        code, output = self.call('adopt', *args)
        return code, json.loads(output)

    def manifest(self):
        return json.loads(self.target.read_text(encoding='utf-8'))

    def save(self, manifest):
        self.target.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')

    def leave_out(self, *entries):
        manifest = self.manifest()
        manifest['left_out'] = [{'path': path, 'reason': reason} for path, reason in entries]
        self.save(manifest)

    def item(self, name, *args):
        _, report = self.adopt('--detail', *args)
        return next(row for row in report['checklist'] if row['id'] == name)

    def listed(self, row):
        return sorted((entry['path'], entry['reason']) for entry in row['items'])


class Citations(Case):
    def test_before_anything_is_left_out_each_path_only_citation_is_listed(self):
        row = self.item('citations-bound')
        self.assertEqual(self.listed(row), [('fixtures/sample.json', 'path_only_not_routed'),
                                            ('reports/old.json', 'path_only_not_routed'),
                                            ('tools/one.py', 'path_only_not_routed')])
        self.assertEqual(row['left_out'], {'total': 0, 'items': []})
        self.assertNotIn('left out on purpose', row['summary'])

    def test_a_left_out_file_and_directory_hide_their_citations_and_the_summary_counts_them(self):
        self.leave_out(('fixtures/sample.json', 'Sample data.'), ('reports/', 'Dated evidence.'))
        row = self.item('citations-bound')
        self.assertEqual(self.listed(row), [('tools/one.py', 'path_only_not_routed')])
        self.assertEqual(row['left_out']['total'], 2)
        self.assertEqual(sorted(entry['path'] for entry in row['left_out']['items']),
                         ['fixtures/sample.json', 'reports/old.json'])
        self.assertIn('1 citations name no declaration', row['summary'])
        self.assertIn('2 more name a file left out on purpose', row['summary'])

    def test_when_every_path_only_citation_is_left_out_the_item_is_done(self):
        self.leave_out(('fixtures/', 'Sample data.'), ('reports/', 'Dated evidence.'), ('tools/', 'Scripts.'))
        row = self.item('citations-bound')
        self.assertEqual((row['state'], row['items'], row['left_out']['total']), ('done', [], 3))

    def test_a_name_that_is_not_found_stays_listed_even_when_its_file_is_left_out(self):
        self.append('wiki/billing.md', '\nThe helper is `tools/one.py » missing`.\n')
        self.leave_out(('tools/', 'Scripts.'))
        row = self.item('citations-bound')
        self.assertIn(('tools/one.py', 'name_not_found'), self.listed(row))
        self.assertNotIn(('tools/one.py', 'path_only_not_routed'), self.listed(row))

    def test_a_file_a_route_lists_as_a_test_is_neither_listed_nor_counted_as_left_out(self):
        manifest = self.manifest()
        manifest['routes'][0]['tests'] = ['checks/test_billing.py']
        self.save(manifest)
        self.append('wiki/billing.md', '\nThe check is `checks/test_billing.py`.\n')
        self.leave_out(('checks/', 'Tests.'), ('fixtures/', 'Sample data.'))
        row = self.item('citations-bound')
        self.assertNotIn('checks/test_billing.py', [entry['path'] for entry in row['items']])
        self.assertEqual([entry['path'] for entry in row['left_out']['items']], ['fixtures/sample.json'])

    def test_a_name_not_found_in_a_file_a_route_lists_as_a_test_is_not_listed(self):
        # The same judgment as for a path-only citation: a file a route holds, as a source or a test, is not a gap.
        manifest = self.manifest()
        manifest['routes'][0]['tests'] = ['checks/test_billing.py']
        self.save(manifest)
        self.append('wiki/billing.md', '\nThe check is `checks/test_billing.py » nothere`.\n')
        row = self.item('citations-bound')
        self.assertNotIn('checks/test_billing.py', [entry['path'] for entry in row['items']])

    def test_a_test_a_route_lists_is_routed_when_surveyed_alone_and_gets_no_skeleton(self):
        manifest = self.manifest()
        manifest['routes'][0]['tests'] = ['checks/test_billing.py']
        self.save(manifest)
        _, report = self.adopt('--detail', '--file', 'checks/test_billing.py')
        self.assertEqual([(row['state'], row['routes']) for row in report['files']],
                         [('routed', [manifest['routes'][0]['id']])])
        drafted = [source['path'] for route in report.get('draft_routes', []) for source in route['sources']]
        self.assertNotIn('checks/test_billing.py', drafted)

    def test_a_survey_of_one_file_counts_its_left_out_citation_apart(self):
        self.leave_out(('reports/', 'Dated evidence.'))
        row = self.item('citations-bound', '--file', 'reports/old.json')
        # The survey reads every page that cites the file; only that file's citation is set apart.
        self.assertNotIn('reports/old.json', [entry['path'] for entry in row['items']])
        self.assertEqual([entry['path'] for entry in row['left_out']['items']], ['reports/old.json'])


class Writes(Case):
    def sources(self, route):
        return sorted(source['path'] for source in route['sources'] if source.get('whole_file'))

    def billing(self):
        return next(row for row in self.manifest()['routes'] if 'wiki/billing.md' in row.get('docs', [])[:1])

    def test_without_an_entry_following_the_page_adds_every_file_it_names_by_path(self):
        code, _ = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0)
        self.assertEqual(self.sources(self.billing()), ['fixtures/sample.json', 'reports/old.json', 'tools/one.py'])

    def test_following_the_page_does_not_add_a_file_a_left_out_entry_names(self):
        self.leave_out(('fixtures/', 'Sample data.'))
        _, survey = self.adopt()
        self.assertEqual(survey['follow']['sources'], 2)
        code, _ = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0)
        self.assertEqual(self.sources(self.billing()), ['reports/old.json', 'tools/one.py'])

    def test_a_route_derived_for_a_new_page_has_no_source_for_a_left_out_file(self):
        self.put('wiki/extras.md', '# Extras\n\nThe fee is `src/shipping.py` by `fee`.\n\n'
                                   'Sample data: `fixtures/sample.json`.\n\nOld: `reports/old.json`.\n')
        self.leave_out(('fixtures/', 'Sample data.'))
        code, _ = self.adopt('--write')
        self.assertEqual(code, 0)
        extras = next(row for row in self.manifest()['routes'] if 'wiki/extras.md' in row.get('docs', [])[:1])
        self.assertEqual(self.sources(extras), ['reports/old.json'])


class Unused(Case):
    def unused(self):
        return self.item('code-covered')['left_out']['unused']

    def test_an_entry_for_a_file_a_page_cites_by_path_alone_is_used_through_the_citation(self):
        self.leave_out(('fixtures/sample.json', 'Sample data.'))
        self.assertEqual(self.unused(), [])

    def test_a_directory_whose_code_a_page_cites_by_path_alone_is_used_through_the_citation(self):
        # tools/one.py is cited, so code-covered counts it as covered; the entry still hides that citation.
        self.leave_out(('tools/', 'Scripts.'))
        self.assertEqual(self.unused(), [])

    def test_an_entry_for_a_file_nobody_cites_and_no_code_is_unused(self):
        self.leave_out(('reports/kept.json', 'Not cited anywhere.'))
        self.assertEqual(self.unused(), [{'path': 'reports/kept.json', 'why': WHY_NOTHING}])

    def test_an_entry_that_matches_no_file_says_so(self):
        self.leave_out(('gone/', 'Was here once.'))
        self.assertEqual(self.unused(), [{'path': 'gone/', 'why': 'matches no file'}])

    def test_an_entry_for_cited_code_and_an_uncited_other_file_says_both(self):
        self.put('src/notes.txt', 'Read me.\n')
        self.leave_out(('src/', 'Samples.'))
        self.assertEqual(self.unused(), [{'path': 'src/', 'why': WHY_MIXED}])

    def test_an_entry_for_a_file_a_page_cites_by_path_and_a_route_holds_is_unused_and_says_why(self):
        # The citation exists, but the route wins over the entry, so the entry hides nothing.
        manifest = self.manifest()
        manifest['routes'][0]['sources'].append({'id': 'sample', 'role': 'declaration', 'reason': 'By hand.',
                                                 'path': 'fixtures/sample.json', 'whole_file': True})
        self.save(manifest)
        self.leave_out(('fixtures/sample.json', 'Sample data.'))
        self.assertEqual(self.unused(), [{'path': 'fixtures/sample.json', 'why': WHY_NOTHING}])

    def test_an_entry_for_code_a_page_names_by_declaration_keeps_its_reason(self):
        self.leave_out(('src/billing.py', 'Wrongly left out.'))
        self.assertEqual(self.unused(), [{'path': 'src/billing.py', 'why': WHY_CITED}])


if __name__ == '__main__':
    unittest.main()
