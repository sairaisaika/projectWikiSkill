"""A derived route follows its page when asked to, and code left out on purpose is recorded."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('follow_pages_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

FILES = {
    'wiki/billing.md': '# Billing\n\nThe total is computed in `src/billing.py` by `total`.\n',
    'wiki/shipping.md': '# Shipping\n\nThe fee comes from `src/shipping.py` by `fee`.\n',
    'src/billing.py': 'def total(cart):\n    return 1\n\n\ndef refund(order):\n    return 2\n',
    'src/shipping.py': 'def fee(parcel):\n    return 1\n\n\ndef track(parcel):\n    return 2\n',
    'src/orphan.py': 'def lonely():\n    return 0\n',
    'src/cart.ts': 'export function addItem(cart: Cart) {\n  return cart;\n}\n',
    'tools/legacy/one.py': 'def one():\n    return 1\n',
    'tools/legacy/two.py': 'def two():\n    return 2\n',
    'tools/legacy2/three.py': 'def three():\n    return 3\n',
}
REFUND = '\nRefunds go through `src/billing.py » refund`.\n'
TRACK = '\nTracking is `src/shipping.py » track`.\n'


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = (Path(temp.name) / 'project').resolve()
        for name, content in FILES.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8', newline='\n')
        self.target = self.root / 'docs/wiki/routes.json'
        self.assertEqual(self.adopt('--write')[0], 0)
        self.assertEqual(self.call('build')[0], 0)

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
        return json.loads(self.target.read_text(encoding='utf-8'))

    def save(self, manifest):
        self.target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

    def route(self, name):
        return next(row for row in self.manifest()['routes'] if row['id'] == name)

    def append(self, page, text):
        path = self.root / page
        path.write_text(path.read_text(encoding='utf-8') + text, encoding='utf-8', newline='\n')

    def names(self, route):
        return [(source['path'], source.get('symbol')) for source in self.route(route)['sources']]


class FollowingPages(Case):
    def test_a_citation_added_to_a_page_becomes_a_source_of_its_route(self):
        self.append('wiki/billing.md', REFUND)
        before = self.route('wiki-billing')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual(result['routes_followed'], [{'route': 'wiki-billing', 'sources_added': ['billing-py-refund']}])
        after = self.route('wiki-billing')
        self.assertEqual(after['sources'][:-1], before['sources'])
        self.assertEqual({key: value for key, value in after.items() if key != 'sources'},
                         {key: value for key, value in before.items() if key != 'sources'})
        added = after['sources'][-1]
        self.assertEqual((added['id'], added['path'], added['symbol'], added['role']),
                         ('billing-py-refund', 'src/billing.py', 'refund', 'implementation'))
        self.assertIn('Cited by wiki/billing.md line 5', added['reason'])
        self.assertEqual(self.call('build')[0], 0)
        _, report = self.adopt()
        self.assertEqual(self.item(report, 'routes-follow-pages')['state'], 'done')

    def test_without_the_option_a_write_leaves_the_route_as_it_was(self):
        self.append('wiki/billing.md', REFUND)
        before = self.target.read_bytes()
        code, result = self.adopt('--write')
        self.assertEqual((code, result['error_code']), (1, 'nothing_to_write'))
        self.assertEqual(self.target.read_bytes(), before)

    def test_the_option_needs_write(self):
        self.append('wiki/billing.md', REFUND)
        before = self.target.read_bytes()
        code, result = self.adopt('--follow-pages')
        self.assertEqual((code, result['error_code']), (1, 'invalid_input'))
        self.assertEqual(self.target.read_bytes(), before)

    def test_the_survey_says_what_following_would_add(self):
        self.append('wiki/billing.md', REFUND)
        self.append('wiki/shipping.md', TRACK)
        _, report = self.adopt()
        self.assertEqual(report['follow'], {'routes': 2, 'sources': 2, 'not_followed': []})

    def test_a_route_a_reviewer_took_over_is_not_followed(self):
        self.append('wiki/billing.md', REFUND)
        manifest = self.manifest()
        manifest['routes'][0]['boundary'] = 'Totals only.'
        self.save(manifest)
        before = self.target.read_bytes()
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual((code, result['error_code']), (1, 'nothing_to_write'))
        self.assertEqual(self.target.read_bytes(), before)

    def test_a_route_with_a_review_date_is_named_and_not_followed(self):
        self.append('wiki/billing.md', REFUND)
        self.append('wiki/shipping.md', TRACK)
        manifest = self.manifest()
        self.assertEqual(manifest['routes'][0]['id'], 'wiki-billing')
        manifest['routes'][0]['reviewed_at'] = '2026-12-01'
        self.save(manifest)
        _, report = self.adopt()
        self.assertEqual(report['follow'], {'routes': 1, 'sources': 1,
                                            'not_followed': [{'route': 'wiki-billing', 'reason': 'reviewed_at is set'}]})
        billing = self.route('wiki-billing')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual([row['route'] for row in result['routes_followed']], ['wiki-shipping'])
        self.assertEqual(result['not_followed'], [{'route': 'wiki-billing', 'reason': 'reviewed_at is set'}])
        self.assertEqual(self.route('wiki-billing'), billing)

    def test_a_new_source_never_takes_an_id_the_route_already_uses(self):
        self.append('wiki/billing.md', REFUND)
        manifest = self.manifest()
        manifest['routes'][0]['sources'][0]['id'] = 'billing-py-refund'
        self.save(manifest)
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual([source['id'] for source in self.route('wiki-billing')['sources']],
                         ['billing-py-refund', 'billing-py-refund-2'])

    def test_new_pages_and_followed_routes_are_written_together(self):
        self.append('wiki/billing.md', REFUND)
        (self.root / 'wiki/orphan.md').write_text('# Orphan\n\n`src/orphan.py » lonely` waits.\n', encoding='utf-8', newline='\n')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual(result['routes_added'], ['wiki-orphan'])
        self.assertEqual([row['route'] for row in result['routes_followed']], ['wiki-billing'])
        self.assertEqual([row['id'] for row in self.manifest()['routes']], ['wiki-billing', 'wiki-shipping', 'wiki-orphan'])

    def test_a_route_that_no_longer_resolves_is_named_and_the_others_are_followed(self):
        self.append('wiki/billing.md', REFUND)
        self.append('wiki/shipping.md', TRACK)
        manifest = self.manifest()
        manifest['routes'][1]['sources'].append({'id': 'gone', 'role': 'implementation', 'reason': 'By hand.',
                                                 'path': 'src/shipping.py', 'symbol': 'absent'})
        self.save(manifest)
        shipping = self.route('wiki-shipping')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual([row['route'] for row in result['routes_followed']], ['wiki-billing'])
        self.assertEqual([row['route'] for row in result['not_followed']], ['wiki-shipping'])
        self.assertTrue(result['not_followed'][0]['reason'].startswith('does not resolve: '), result['not_followed'])
        self.assertEqual(self.route('wiki-shipping'), shipping)
        self.assertEqual(self.names('wiki-billing')[-1], ('src/billing.py', 'refund'))

    def test_after_a_rename_the_old_source_is_named_and_following_works_once_it_is_removed(self):
        (self.root / 'src/billing.py').write_text(FILES['src/billing.py'].replace('def total(', 'def grand_total('),
                                                  encoding='utf-8', newline='\n')
        (self.root / 'wiki/billing.md').write_text(FILES['wiki/billing.md'].replace('`total`', '`grand_total`'),
                                                   encoding='utf-8', newline='\n')
        before = self.target.read_bytes()
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual((code, result['error_code']), (1, 'nothing_to_write'))
        self.assertEqual([(row['route'], row['no_longer_bound']) for row in result['not_followed']],
                         [('wiki-billing', ['billing-py-total'])])
        self.assertIn('does not resolve', result['not_followed'][0]['reason'])
        self.assertEqual(self.target.read_bytes(), before)
        manifest = self.manifest()
        manifest['routes'][0]['sources'] = []
        self.save(manifest)
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual(self.names('wiki-billing'), [('src/billing.py', 'grand_total')])
        self.assertEqual(self.call('build')[0], 0)
        self.assertEqual(self.call('check')[0], 0)

    def test_a_route_whose_sources_are_not_a_list_is_left_alone(self):
        self.append('wiki/billing.md', REFUND)
        manifest = self.manifest()
        manifest['routes'][0]['sources'] = 'src/billing.py'
        self.save(manifest)
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 1, result)
        self.assertNotIn('Traceback', json.dumps(result))
        self.assertEqual(self.manifest()['routes'][0]['sources'], 'src/billing.py')

    def test_a_boundary_with_words_added_counts_as_taken_over(self):
        self.append('wiki/billing.md', REFUND)
        manifest = self.manifest()
        manifest['routes'][0]['boundary'] += ' Refunds are intentionally outside this route.'
        self.save(manifest)
        before = self.target.read_bytes()
        _, report = self.adopt()
        self.assertEqual(report['follow'], {'routes': 0, 'sources': 0, 'not_followed': []})
        self.assertEqual(self.item(report, 'routes-follow-pages')['state'], 'done')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual((code, result['error_code']), (1, 'nothing_to_write'))
        self.assertEqual(self.target.read_bytes(), before)

    def test_a_route_moved_to_another_page_is_not_followed_from_that_page(self):
        self.append('wiki/shipping.md', TRACK)
        manifest = self.manifest()
        manifest['routes'][0]['docs'] = ['wiki/shipping.md']
        self.save(manifest)
        billing = self.route('wiki-billing')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual([row['route'] for row in result['routes_followed']], ['wiki-shipping'])
        self.assertEqual(self.route('wiki-billing'), billing)

    def test_two_routes_derived_from_one_page_are_both_followed(self):
        manifest = self.manifest()
        manifest['routes'].append(dict(manifest['routes'][0], id='wiki-billing-copy'))
        self.save(manifest)
        self.append('wiki/billing.md', REFUND)
        _, report = self.adopt()
        self.assertEqual(report['follow'], {'routes': 2, 'sources': 2, 'not_followed': []})
        self.assertEqual(self.item(report, 'routes-follow-pages')['total'], 2)
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual([row['route'] for row in result['routes_followed']], ['wiki-billing', 'wiki-billing-copy'])
        self.assertEqual(self.names('wiki-billing-copy')[-1], ('src/billing.py', 'refund'))

    def test_a_source_id_of_the_wrong_kind_names_its_route_and_the_others_are_followed(self):
        self.append('wiki/billing.md', REFUND)
        self.append('wiki/shipping.md', TRACK)
        manifest = self.manifest()
        manifest['routes'][0]['sources'][0]['id'] = []
        self.save(manifest)
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual([row['route'] for row in result['routes_followed']], ['wiki-shipping'])
        self.assertEqual([row['route'] for row in result['not_followed']], ['wiki-billing'])
        self.assertEqual(self.manifest()['routes'][0]['sources'][0]['id'], [])

    def test_a_selector_or_path_of_the_wrong_kind_does_not_stop_the_survey(self):
        self.append('wiki/shipping.md', TRACK)
        original = self.manifest()
        for odd in ({'path': 'src/billing.py', 'symbol': ['refund']}, {'path': 'src/billing.py', 'needle': []},
                    {'path': 'src/billing.py', 'symbol': '', 'needle': []}, {'path': [], 'symbol': 'refund'}):
            with self.subTest(odd=odd):
                manifest = json.loads(json.dumps(original))
                manifest['routes'][0]['sources'].append({'id': 'odd', 'role': 'implementation', 'reason': 'By hand.', **odd})
                self.save(manifest)
                code, report = self.adopt()
                self.assertEqual(code, 0, report)
                self.assertEqual((report['follow']['routes'], report['follow']['sources']), (1, 1))

    def test_a_reuse_rule_whose_source_ids_are_of_the_wrong_kind_does_not_stop_the_survey(self):
        manifest = self.manifest()
        manifest['routes'][0]['rules'] = [{'id': 'one', 'statement': 'One.', 'reuse': True, 'source_ids': None}]
        self.save(manifest)
        code, report = self.adopt()
        self.assertEqual(code, 0, report)
        self.assertIn('checklist', report)

    def test_a_citation_spelled_with_a_dot_segment_is_followed_once(self):
        self.append('wiki/billing.md', '\nRefunds go through `src/./billing.py » refund`.\n')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        self.assertEqual(self.names('wiki-billing'), [('src/billing.py', 'total'), ('src/billing.py', 'refund')])
        _, report = self.adopt()
        self.assertEqual(report['follow'], {'routes': 0, 'sources': 0, 'not_followed': []})
        follow = self.item(report, 'routes-follow-pages')
        self.assertEqual((follow['state'], follow['no_longer_bound']['total']), ('done', 0))

    def test_a_source_stored_with_a_dot_segment_is_the_one_its_page_cites(self):
        manifest = self.manifest()
        manifest['routes'][0]['sources'][0]['path'] = 'src/./billing.py'
        self.save(manifest)
        _, report = self.adopt()
        follow = self.item(report, 'routes-follow-pages')
        self.assertEqual((follow['state'], follow['no_longer_bound']['total']), ('done', 0))

    def test_planning_reads_a_source_file_once_however_many_sources_name_it(self):
        # Binding the citations and comparing the index list each file's symbols too, the same number of times
        # whatever a page cites; what the plan adds on top is one listing for a candidate route with two sources.
        with patch.object(wiki, 'py_symbols', wraps=wiki.py_symbols) as before:
            self.adopt()
        self.append('wiki/billing.md', REFUND)
        with patch.object(wiki, 'py_symbols', wraps=wiki.py_symbols) as listed:
            _, report = self.adopt()
        self.assertEqual(report['follow']['sources'], 1)
        self.assertEqual(listed.call_count - before.call_count, 1)

    def test_a_write_refused_as_a_whole_follows_nothing_and_a_file_narrows_it(self):
        self.append('wiki/billing.md', REFUND)
        (self.root / 'wiki/sample.md').write_text('# Sample' + '\n\n' + 'See `src/orphan.py » lonely`.' + '\n',
                                                  encoding='utf-8', newline='\n')
        manifest = self.manifest()
        manifest['quality'] = {'min_structural_score': 85}
        self.save(manifest)
        before = self.target.read_bytes()
        _, report = self.adopt()
        self.assertEqual((report['follow']['routes'], report['follow']['sources']), (1, 1))
        self.assertIn('refused as a whole', self.item(report, 'routes-follow-pages')['next'])
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual((code, result['error_code']), (1, 'below_quality_floor'))
        self.assertEqual(self.target.read_bytes(), before)
        code, result = self.adopt('--write', '--follow-pages', '--file', 'src/billing.py')
        self.assertEqual(code, 0, result)
        self.assertEqual((result['routes_added'], [row['route'] for row in result['routes_followed']]), ([], ['wiki-billing']))

    def test_the_survey_counts_only_what_a_write_would_add(self):
        self.append('wiki/billing.md', REFUND)
        self.append('wiki/shipping.md', TRACK)
        manifest = self.manifest()
        manifest['routes'][1]['sources'].append({'id': 'gone', 'role': 'implementation', 'reason': 'By hand.',
                                                 'path': 'src/shipping.py', 'symbol': 'absent'})
        self.save(manifest)
        _, report = self.adopt()
        self.assertEqual((report['follow']['routes'], report['follow']['sources']), (1, 1))
        self.assertEqual([row['route'] for row in report['follow']['not_followed']], ['wiki-shipping'])
        self.assertTrue(report['follow']['not_followed'][0]['reason'].startswith('does not resolve: '))
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(result['not_followed'], report['follow']['not_followed'])
        self.assertEqual(len(result['routes_followed']), report['follow']['routes'])

    def test_a_declaration_in_a_script_is_followed_by_its_line(self):
        self.append('wiki/billing.md', '\nThe cart: `src/cart.ts » addItem`.\n')
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual(code, 0, result)
        added = self.route('wiki-billing')['sources'][-1]
        self.assertEqual((added['path'], added['needle']), ('src/cart.ts', 'function addItem('))
        self.assertEqual(self.call('build')[0], 0)

    def test_a_source_whose_declaring_line_was_rewritten_is_listed_as_no_longer_bound(self):
        self.append('wiki/billing.md', '\nThe cart: `src/cart.ts » addItem`.\n')
        self.adopt('--write', '--follow-pages')
        (self.root / 'src/cart.ts').write_text(FILES['src/cart.ts'].replace('addItem(', 'addItem ('), encoding='utf-8', newline='\n')
        _, report = self.adopt()
        follow = self.item(report, 'routes-follow-pages')
        self.assertEqual([(row['source'], row['needle']) for row in follow['no_longer_bound']['items']],
                         [('cart-ts-function-additem', 'function addItem(')])
        self.assertEqual([row['route'] for row in report['follow']['not_followed']], ['wiki-billing'])

    def test_a_followed_manifest_the_helper_would_reject_is_put_back_byte_for_byte(self):
        self.append('wiki/billing.md', REFUND)
        before = self.target.read_bytes()
        real, calls = wiki.load, []

        def load(root):
            calls.append(root)
            if len(calls) > 1:
                raise wiki.Invalid('Duplicate route id: wiki-billing')
            return real(root)
        with patch.object(wiki, 'load', side_effect=load):
            code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual((code, result['error_code']), (1, 'write_rejected'))
        self.assertEqual(self.target.read_bytes(), before)

    def test_with_a_file_only_the_routes_of_pages_that_cite_it_are_followed(self):
        self.append('wiki/billing.md', REFUND)
        self.append('wiki/shipping.md', TRACK)
        shipping = self.route('wiki-shipping')
        code, result = self.adopt('--write', '--follow-pages', '--file', 'src/billing.py')
        self.assertEqual(code, 0, result)
        self.assertEqual([row['route'] for row in result['routes_followed']], ['wiki-billing'])
        self.assertEqual(self.route('wiki-shipping'), shipping)

    def test_a_source_the_page_no_longer_cites_is_listed_and_kept(self):
        self.append('wiki/billing.md', REFUND)
        self.adopt('--write', '--follow-pages')
        (self.root / 'wiki/billing.md').write_text(FILES['wiki/billing.md'], encoding='utf-8', newline='\n')
        _, report = self.adopt()
        follow = self.item(report, 'routes-follow-pages')
        self.assertEqual(follow['state'], 'done')
        self.assertEqual(follow['no_longer_bound'], {'total': 1, 'items': [
            {'route': 'wiki-billing', 'page': 'wiki/billing.md', 'source': 'billing-py-refund',
             'path': 'src/billing.py', 'symbol': 'refund'}]})
        self.assertIn('; 1 source adopt derived is no longer bound by its page', follow['summary'])
        before = self.target.read_bytes()
        code, result = self.adopt('--write', '--follow-pages')
        self.assertEqual((code, result['error_code']), (1, 'nothing_to_write'))
        self.assertEqual(self.target.read_bytes(), before)

    def test_a_source_added_or_reworded_by_hand_is_not_listed_as_no_longer_bound(self):
        manifest = self.manifest()
        manifest['routes'][0]['sources'] += [
            {'id': 'refund', 'role': 'implementation', 'reason': 'Added by hand.', 'path': 'src/billing.py', 'symbol': 'refund'},
            {'id': 'refund-kept', 'role': 'implementation', 'reason': 'Cited by wiki/billing.md line 9; kept on purpose.',
             'path': 'src/billing.py', 'symbol': 'refund'}]
        self.save(manifest)
        _, report = self.adopt()
        self.assertEqual(self.item(report, 'routes-follow-pages')['no_longer_bound'], {'total': 0, 'items': []})

    def test_one_route_that_lacks_two_declarations_is_one_route_and_two_sources(self):
        self.append('wiki/billing.md', REFUND + '\nTotals again: `src/shipping.py » track`.\n')
        _, report = self.adopt()
        self.assertEqual(report['follow'], {'routes': 1, 'sources': 2, 'not_followed': []})

    def test_a_route_without_a_list_of_sources_does_not_stop_the_survey(self):
        manifest = self.manifest()
        manifest['routes'][0]['sources'] = None
        self.save(manifest)
        code, report = self.adopt()
        self.assertEqual(code, 0, report)
        self.assertEqual(report['follow'], {'routes': 0, 'sources': 0, 'not_followed': []})

    def test_following_cannot_be_combined_with_single_sources(self):
        code, result = self.adopt('--write', '--follow-pages', '--single-sources', '--accept', 'total')
        self.assertEqual((code, result['error_code']), (1, 'invalid_input'))


class LeftOut(Case):
    def leave_out(self, *entries):
        manifest = self.manifest()
        manifest['left_out'] = [{'path': path, 'reason': reason} for path, reason in entries]
        self.save(manifest)

    def covered(self):
        _, report = self.adopt()
        return self.item(report, 'code-covered')

    def test_before_anything_is_left_out_four_files_are_uncovered(self):
        row = self.covered()
        self.assertEqual(row['state'], 'missing')
        self.assertIn('5 of 7 code files', row['summary'])
        self.assertEqual(row['left_out'], {'entries': 0, 'files': 0, 'unused': []})

    def test_a_file_and_a_directory_left_out_are_subtracted(self):
        self.leave_out(('src/orphan.py', 'A sample.'), ('tools/legacy/', 'One-off scripts.'))
        row = self.covered()
        self.assertIn('2 of 7 code files', row['summary'])
        self.assertIn('3 left out on purpose', row['summary'])
        self.assertEqual([(group['directory'], group['uncited']) for group in row['items']], [('src', 1), ('tools/legacy2', 1)])
        self.assertEqual(row['left_out'], {'entries': 2, 'files': 3, 'unused': []})

    def test_when_everything_else_is_left_out_the_item_is_done(self):
        self.leave_out(('src/orphan.py', 'A sample.'), ('src/cart.ts', 'A sample.'), ('tools/', 'Scripts.'))
        row = self.covered()
        self.assertEqual(row['state'], 'done')
        self.assertIn('5 left out on purpose', row['summary'])

    def test_an_entry_that_leaves_nothing_out_does_not_reopen_the_item(self):
        self.leave_out(('src/', 'Samples.'), ('tools/', 'Scripts.'), ('tools/removed/', 'Gone.'))
        row = self.covered()
        self.assertEqual((row['state'], len(row['left_out']['unused'])), ('done', 1))

    def test_overlapping_entries_count_each_file_once(self):
        self.leave_out(('tools/legacy/', 'Scripts.'), ('tools/legacy/one.py', 'Also named alone.'))
        self.assertEqual(self.covered()['left_out']['files'], 2)

    def test_an_entry_that_matches_no_code_file_is_listed_as_unused(self):
        self.leave_out(('tools/removed/', 'Was here once.'), ('src/orphan.py', 'A sample.'))
        row = self.covered()
        self.assertEqual(row['left_out']['unused'], [{'path': 'tools/removed/', 'why': 'matches no code file'}])
        self.assertIn('1 left_out entry leaves nothing out', row['summary'])
        self.assertEqual(row['state'], 'missing')

    def test_a_file_a_page_cites_stays_covered_and_an_entry_for_it_alone_is_listed(self):
        self.leave_out(('src/billing.py', 'Wrongly left out.'), ('tools/', 'Scripts.'))
        row = self.covered()
        self.assertEqual(row['left_out']['unused'],
                         [{'path': 'src/billing.py', 'why': 'a page or a route refers to every file it names'}])
        self.assertEqual(row['left_out']['files'], 3)
        self.assertIn('1 left_out entry leaves nothing out', row['summary'])

    def test_a_directory_with_some_files_a_page_cites_leaves_out_the_rest_and_is_not_listed(self):
        self.leave_out(('src/', 'Everything here.'))
        row = self.covered()
        self.assertEqual(row['left_out'], {'entries': 1, 'files': 2, 'unused': []})
        self.assertIn('3 of 7 code files', row['summary'])

    def test_a_path_without_a_slash_at_the_end_names_one_file_and_not_what_starts_with_it(self):
        self.leave_out(('src/orphan', 'Meant the file, wrote less.'))
        row = self.covered()
        self.assertEqual(row['left_out'], {'entries': 1, 'files': 0, 'unused': [{'path': 'src/orphan', 'why': 'matches no code file'}]})

    def test_a_file_a_route_names_with_a_leading_dot_stays_covered(self):
        manifest = self.manifest()
        manifest['routes'][0]['sources'].append({'id': 'lonely', 'role': 'implementation', 'reason': 'By hand.',
                                                 'path': './src/orphan.py', 'symbol': 'lonely'})
        manifest['routes'][0]['tests'] = ['./tools/legacy/one.py']
        self.save(manifest)
        self.leave_out(('src/orphan.py', 'A sample.'), ('tools/legacy/one.py', 'A script.'), ('tools/legacy/two.py', 'A script.'))
        row = self.covered()
        why = 'a page or a route refers to every file it names'
        self.assertEqual(row['left_out'], {'entries': 3, 'files': 1, 'unused': [
            {'path': 'src/orphan.py', 'why': why}, {'path': 'tools/legacy/one.py', 'why': why}]})

    def test_a_file_a_page_cites_with_a_dot_segment_stays_covered(self):
        self.append('wiki/billing.md', '\nA sample: `src/./orphan.py » lonely`.\n')
        self.leave_out(('src/orphan.py', 'A sample.'))
        self.assertEqual(self.covered()['left_out'], {'entries': 1, 'files': 0, 'unused': [
            {'path': 'src/orphan.py', 'why': 'a page or a route refers to every file it names'}]})

    def test_a_file_a_route_names_in_another_case_stays_covered_where_the_file_system_ignores_case(self):
        if not (self.root / 'SRC/ORPHAN.PY').is_file():
            self.skipTest('this file system tells SRC from src')
        manifest = self.manifest()
        manifest['routes'][0]['sources'].append({'id': 'lonely', 'role': 'implementation', 'reason': 'By hand.',
                                                 'path': 'SRC/Orphan.py', 'symbol': 'lonely'})
        self.save(manifest)
        self.leave_out(('src/orphan.py', 'A sample.'))
        self.assertEqual(self.covered()['left_out'], {'entries': 1, 'files': 0, 'unused': [
            {'path': 'src/orphan.py', 'why': 'a page or a route refers to every file it names'}]})

    def test_two_entries_that_leave_nothing_out_are_counted_in_the_plural(self):
        self.leave_out(('src/billing.py', 'Cited.'), ('tools/removed/', 'Gone.'))
        self.assertIn('2 left_out entries leave nothing out', self.covered()['summary'])

    def test_the_index_stays_current_when_an_entry_is_added(self):
        self.leave_out(('src/orphan.py', 'A sample.'))
        code, output = self.call('check')
        self.assertEqual(code, 0, output)

    def test_a_malformed_entry_makes_the_manifest_invalid(self):
        good = self.manifest()
        for value in ({'path': 'src/orphan.py'}, 'src/orphan.py', 7, {}, '', None,
                      [{'path': 'src/orphan.py'}], [{'path': 'src/orphan.py', 'reason': ' '}],
                      [{'path': '/src/orphan.py', 'reason': 'r'}], [{'path': 'src/../orphan.py', 'reason': 'r'}],
                      [{'path': 'src\\orphan.py', 'reason': 'r'}], [{'path': 'C:/src/orphan.py', 'reason': 'r'}],
                      [{'path': './src/orphan.py', 'reason': 'r'}], [{'path': 'src//orphan.py', 'reason': 'r'}],
                      [{'path': '', 'reason': 'r'}], [{'path': '/', 'reason': 'r'}], [{'path': 7, 'reason': 'r'}],
                      [{'path': 'src/orphan.py', 'reason': 'r'}, {'path': 'src/orphan.py', 'reason': 'again'}]):
            with self.subTest(value=value):
                self.save(dict(good, left_out=value))
                with self.assertRaises(wiki.Invalid) as raised:
                    wiki.load(self.root)
                self.assertIn('left_out', str(raised.exception))
        self.save(dict(good, left_out=[{'path': 'src/orphan.py', 'reason': 'r'}, {'path': 'tools/legacy/', 'reason': 'r'}]))
        self.assertEqual(len(wiki.load(self.root)['left_out']), 2)


if __name__ == '__main__':
    unittest.main()
