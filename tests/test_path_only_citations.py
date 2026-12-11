"""A citation that names only a file becomes a whole-file source when adopt writes or follows a derived route."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('path_only_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

FILES = {
    'wiki/billing.md': ('# Billing\n\nThe total is computed in `src/billing.py` by `total`.\n\n'
                        'Settings live in `config/billing.json`.\n\nThe nightly job is `scripts/rollup.sh`.\n'),
    'wiki/shipping.md': ('# Shipping\n\nThe fee comes from `src/shipping.py` by `fee`.\n\n'
                         'Tracking was `src/shipping.py » vanished`.\n\n'
                         'Labels are printed by `src/labels.py` in `nothere`.\n'),
    'src/billing.py': 'def total(cart):\n    return 1\n',
    'src/shipping.py': 'def fee(parcel):\n    return 1\n',
    'src/labels.py': 'def label(parcel):\n    return 1\n',
    'config/billing.json': '{"currency": "EUR"}\n',
    'scripts/rollup.sh': '#!/bin/sh\necho rollup\n',
}
WHOLE = 'the whole file, named by path only, not a declaration; '


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = (Path(temp.name) / 'project').resolve()
        for name, content in FILES.items():
            self.put(name, content)

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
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

    def item(self, report, name):
        return next(row for row in report['checklist'] if row['id'] == name)

    def manifest(self):
        return json.loads((self.root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))

    def route(self, name):
        return next(row for row in self.manifest()['routes'] if row['id'] == name)

    def sources(self, route):
        return [(s['path'], s.get('symbol') or s.get('needle') or ('whole file' if s.get('whole_file') else None))
                for s in route['sources']]


class Survey(Case):
    def test_counts_keep_named_bindings_apart_from_whole_files(self):
        _, report = self.adopt('--detail')
        self.assertEqual(report['page_counts'], {'count': 2, 'bound': 2, 'whole_file': 2, 'unbound': 2, 'gone': 0})

    def test_a_path_only_citation_no_route_holds_stays_listed_and_a_failed_name_keeps_its_reason(self):
        _, report = self.adopt('--detail')
        rows = self.item(report, 'citations-bound')['items']
        self.assertEqual(sorted((row['path'], row['reason']) for row in rows), [
            ('config/billing.json', 'path_only_not_routed'), ('scripts/rollup.sh', 'path_only_not_routed'),
            ('src/labels.py', 'name_not_found'), ('src/shipping.py', 'name_not_found')])
        self.assertIn('whole-file source', self.item(report, 'citations-bound')['next'])

    def test_a_draft_holds_the_files_a_page_names_by_path_only(self):
        _, report = self.adopt('--detail')
        draft = next(row for row in report['draft_routes'] if row['id'] == 'wiki-billing')
        self.assertEqual(self.sources(draft), [('src/billing.py', 'total'), ('config/billing.json', 'whole file'),
                                               ('scripts/rollup.sh', 'whole file')])
        whole = draft['sources'][1]
        self.assertEqual((whole['id'], whole['role'], whole['whole_file']), ('billing-json-file', 'implementation', True))
        self.assertNotIn('symbol', whole)
        self.assertNotIn('needle', whole)
        self.assertEqual(whole['reason'], f'Cited by wiki/billing.md line 5; {WHOLE}derived by adopt, not reviewed')
        self.assertEqual(report['draft']['whole_file_sources'], 2)

    def test_a_failed_named_citation_never_becomes_the_whole_file(self):
        _, report = self.adopt('--detail')
        draft = next(row for row in report['draft_routes'] if row['id'] == 'wiki-shipping')
        self.assertEqual(self.sources(draft), [('src/shipping.py', 'fee')])

    def test_a_file_the_page_also_binds_by_name_gets_no_whole_file_source(self):
        self.append('wiki/billing.md', '\nAll of billing is in `src/billing.py`.\n')
        _, report = self.adopt('--detail')
        draft = next(row for row in report['draft_routes'] if row['id'] == 'wiki-billing')
        self.assertNotIn(('src/billing.py', 'whole file'), self.sources(draft))

    def test_a_bare_file_name_at_the_root_is_a_path_not_a_declaration(self):
        self.put('settings.json', '{"debug": false}\n')
        self.append('wiki/billing.md', '\nConfiguration: `settings.json`.\n')
        _, report = self.adopt('--detail')
        draft = next(row for row in report['draft_routes'] if row['id'] == 'wiki-billing')
        self.assertIn(('settings.json', 'whole file'), self.sources(draft))
        rows = self.item(report, 'citations-bound')['items']
        self.assertEqual([row['reason'] for row in rows if row['path'] == 'settings.json'], ['path_only_not_routed'])

    def test_a_bare_file_name_beside_a_declaration_still_binds_the_declaration(self):
        self.put('rates.py', 'def rate():\n    return 1\n')
        self.append('wiki/billing.md', '\nThe rate is `rate` in `rates.py`.\n')
        _, report = self.adopt('--detail')
        draft = next(row for row in report['draft_routes'] if row['id'] == 'wiki-billing')
        self.assertIn(('rates.py', 'rate'), self.sources(draft))
        self.assertNotIn(('rates.py', 'whole file'), self.sources(draft))

    def test_a_file_name_that_matches_several_files_stays_a_name(self):
        self.put('src/http.py', 'class Response:\n    def json(self):\n        return {}\n')
        self.put('a/Response.json', '{}\n')
        self.put('b/Response.json', '{}\n')
        self.put('wiki/http.md', '# HTTP\n\nThe body is read by `Response.json` in `src/http.py`.\n')
        _, report = self.adopt('--detail')
        draft = next(row for row in report['draft_routes'] if row['id'] == 'wiki-http')
        self.assertEqual(self.sources(draft), [('src/http.py', 'Response.json')])

    def test_a_link_to_a_file_does_not_erase_a_name_written_in_its_own_span(self):
        self.put('src/http.py', 'class Response:\n    def json(self):\n        return {}\n')
        self.put('wiki/Response.json', '{}\n')
        self.put('wiki/http.md', '# HTTP\n\nThe body is read by `Response.json()` in `src/http.py`; '
                                 'see [payload](Response.json).\n')
        _, report = self.adopt('--detail')
        draft = next(row for row in report['draft_routes'] if row['id'] == 'wiki-http')
        self.assertIn(('src/http.py', 'Response.json'), self.sources(draft))
        self.assertNotIn(('src/http.py', 'whole file'), self.sources(draft))

    def test_a_path_only_citation_of_a_file_that_is_not_utf8_stays_unbound(self):
        self.put('config/billing.json', b'\xff\xfe{}')
        _, report = self.adopt('--detail')
        rows = self.item(report, 'citations-bound')['items']
        self.assertIn(('config/billing.json', 'unreadable'), [(row['path'], row['reason']) for row in rows])
        draft = next(row for row in report['draft_routes'] if row['id'] == 'wiki-billing')
        self.assertNotIn(('config/billing.json', 'whole file'), self.sources(draft))


class Limit(Case):
    def page(self, named, files):
        self.put('src/many.py', ''.join(f'def f{n}():\n    return {n}\n\n\n' for n in range(named)))
        lines = [f'Step {n} is `src/many.py » f{n}`.\n' for n in range(named)]
        for n in range(files):
            self.put(f'data/part{n}.sql', f'select {n};\n')
            lines.append(f'Part {n} is `data/part{n}.sql`.\n')
        self.put('wiki/many.md', '# Many\n\n' + '\n'.join(lines))

    def draft(self, report):
        return next((row for row in report['draft_routes'] if row['id'] == 'wiki-many'), None)

    def test_whole_files_fill_the_room_the_declarations_leave_and_the_rest_is_counted(self):
        self.page(149, 3)
        _, report = self.adopt('--detail')
        draft = self.draft(report)
        self.assertEqual(len(draft['sources']), 150)
        self.assertEqual(sum(bool(s.get('whole_file')) for s in draft['sources']), 1)
        self.assertEqual(report['whole_file_omitted'], [{'page': 'wiki/many.md', 'files': 2}])

    def test_a_page_with_the_most_declarations_keeps_its_draft_without_whole_files(self):
        self.page(150, 1)
        _, report = self.adopt('--detail')
        self.assertEqual(len(self.draft(report)['sources']), 150)
        self.assertEqual(report['whole_file_omitted'], [{'page': 'wiki/many.md', 'files': 1}])

    def test_more_declarations_than_the_limit_is_still_an_index(self):
        self.page(151, 1)
        _, report = self.adopt('--detail')
        self.assertIsNone(self.draft(report))
        unrouted = self.item(report, 'pages-routed')['items']
        self.assertIn({'page': 'wiki/many.md', 'reason': 'index_page'}, unrouted)
        # An index gets no route at all, so nothing was left out of one; its whole files stay under citations-bound.
        self.assertEqual(report['whole_file_omitted'], [])
        listed = [row['path'] for row in self.item(report, 'citations-bound')['items']]
        self.assertIn('data/part0.sql', listed)

    def test_following_keeps_a_route_within_the_limit_and_counts_what_it_left_out(self):
        self.page(149, 1)
        code, result = self.adopt('--write')
        self.assertEqual(code, 0, result)
        page = self.root / 'wiki/many.md'
        page.write_text(page.read_text(encoding='utf-8').replace('`data/part0.sql`', '`data/other.sql`'),
                        encoding='utf-8', newline='\n')
        self.put('data/other.sql', 'select 9;\n')
        _, report = self.adopt('--detail')
        self.assertEqual(report['follow']['sources'], 0)
        self.assertEqual(report['whole_file_omitted'], [{'page': 'wiki/many.md', 'route': 'wiki-many', 'files': 1}])
        self.assertEqual(self.item(report, 'routes-follow-pages')['state'], 'done')

    def test_whole_files_alone_never_make_a_page_an_index(self):
        self.page(0, 3)
        _, report = self.adopt('--detail')
        self.assertEqual(len(self.draft(report)['sources']), 3)
        self.assertEqual(report['whole_file_omitted'], [])


class Written(Case):
    def setUp(self):
        super().setUp()
        code, result = self.adopt('--write')
        self.assertEqual(code, 0, result)
        self.assertEqual(self.call('build')[0], 0)

    def test_context_names_the_route_for_a_file_named_by_path_only(self):
        code, output = self.call('context', '--file', 'config/billing.json')
        self.assertEqual(code, 0, output)
        self.assertIn('OWNER wiki-billing', output)
        self.assertIn('SOURCE billing-json-file: config/billing.json (whole file)', output)

    def test_after_the_write_only_failed_names_stay_listed(self):
        _, report = self.adopt('--detail')
        rows = self.item(report, 'citations-bound')['items']
        # src/shipping.py is held by a route now, so its failed name is no longer listed either.
        self.assertEqual(sorted(row['path'] for row in rows), ['src/labels.py'])

    def test_following_adds_a_newly_cited_file_once(self):
        self.put('config/tax.json', '{"rate": 0}\n')
        self.append('wiki/billing.md', '\nTax rates are in `config/tax.json`.\n')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual(result['routes_followed'], [{'route': 'wiki-billing', 'sources_added': ['tax-json-file']}])
        self.assertIn(('config/tax.json', 'whole file'), self.sources(self.route('wiki-billing')))
        self.assertEqual(self.call('build')[0], 0)
        _, again = self.adopt()
        self.assertEqual(again['follow']['sources'], 0)

    def test_following_adds_no_whole_file_for_a_file_the_route_already_names(self):
        # The page stops naming `total` and keeps only the path: the route still names src/billing.py by its
        # declaration, so no whole-file source is added; the declaration is reported as no longer bound.
        page = self.root / 'wiki/billing.md'
        page.write_text(page.read_text(encoding='utf-8').replace(
            'The total is computed in `src/billing.py` by `total`.', 'Billing lives in `src/billing.py`.'),
            encoding='utf-8', newline='\n')
        _, report = self.adopt('--detail')
        self.assertEqual(report['follow']['sources'], 0)
        follow = self.item(report, 'routes-follow-pages')
        self.assertEqual(follow['state'], 'done')
        self.assertEqual([row['source'] for row in follow['no_longer_bound']['items']], ['billing-py-total'])

    def test_following_adds_no_whole_file_for_a_file_the_route_names_as_a_test(self):
        self.put('tests/test_bill.py', 'def test_total():\n    assert True\n')
        manifest = self.manifest()
        next(row for row in manifest['routes'] if row['id'] == 'wiki-billing')['tests'] = ['tests/test_bill.py']
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        self.append('wiki/billing.md', '\nThe checks are in `tests/test_bill.py`.\n')
        _, report = self.adopt('--detail')
        self.assertEqual(report['follow']['sources'], 0)
        self.assertEqual(self.item(report, 'routes-follow-pages')['state'], 'done')

    def test_a_test_file_a_route_names_is_not_listed(self):
        self.put('tests/test_ship.py', 'def test_fee():\n    assert True\n')
        manifest = self.manifest()
        next(row for row in manifest['routes'] if row['id'] == 'wiki-shipping')['tests'] = ['tests/test_ship.py']
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        self.put('wiki/notes.md', '# Notes\n\nThe checks are in `tests/test_ship.py` and `tests/test_other.py`.\n')
        self.put('tests/test_other.py', 'def test_other():\n    assert True\n')
        _, report = self.adopt('--detail')
        listed = [row['path'] for row in self.item(report, 'citations-bound')['items']]
        self.assertIn('tests/test_other.py', listed)
        self.assertNotIn('tests/test_ship.py', listed)

    def test_a_file_no_longer_cited_is_reported_and_kept(self):
        page = self.root / 'wiki/billing.md'
        page.write_text(page.read_text(encoding='utf-8').replace('Settings live in `config/billing.json`.\n', ''),
                        encoding='utf-8', newline='\n')
        _, report = self.adopt('--detail')
        dropped = self.item(report, 'routes-follow-pages')['no_longer_bound']['items']
        self.assertEqual([(row['source'], row['path'], row.get('whole_file')) for row in dropped],
                         [('billing-json-file', 'config/billing.json', True)])
        self.assertIn(('config/billing.json', 'whole file'), self.sources(self.route('wiki-billing')))


if __name__ == '__main__':
    unittest.main()
