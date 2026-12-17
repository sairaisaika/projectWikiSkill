"""An existing wiki in its own shape becomes the manifest form, one gap at a time."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('adoption_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

OVERVIEW = """# Pricing overview

## Price calculation

The price is computed in `src/pricing.py` by `compute_price`.
See also [the cart](../src/cart.ts) where `addItem` lives.

| File | Entry |
|---|---|
| `src/tax.py` | `rate` |

## Old exporter

Lives in `src/exporter.py`, with settings in `config/app.toml`.

## Only a path

The scheduler is in `src/scheduler.py`.

```text
`src/in_fence.py` is an example and not a citation
```

Outside the project: `../../etc/passwd.txt`, [site](https://example.com/a/b.py).
"""

NOTES = """# Notes

Nothing here names any code.
"""

FILES = {
    'wiki/overview.md': OVERVIEW,
    'wiki/notes.md': NOTES,
    'src/pricing.py': 'def compute_price(cart):\n    return 1\n\n\ndef helper():\n    return 2\n',
    'src/cart.ts': 'export function addItem(cart: Cart) {\n  return cart;\n}\n\nexport function addItemBulk() {}\n',
    'src/tax.py': 'def rate():\n    return 1\n\n\nclass Table:\n    def rate(self):\n        return 2\n',
    'src/scheduler.py': 'def tick():\n    return 0\n',
    'src/orphan.py': 'def lonely():\n    return 0\n',
    'config/app.toml': 'name = "demo"\n',
}


class AdoptionCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = (Path(temp.name) / 'project').resolve()
        for name, content in FILES.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8', newline='\n')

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


class SurveyWithoutManifest(AdoptionCase):
    def test_reports_the_existing_pages_and_that_no_manifest_exists(self):
        code, report = self.adopt('--detail')
        self.assertEqual(code, 0)
        self.assertEqual(report['manifest'], 'absent')
        self.assertEqual(report['doc_roots'], ['wiki'])
        self.assertEqual([page['path'] for page in report['pages']], ['wiki/notes.md', 'wiki/overview.md'])

    def test_survey_writes_nothing(self):
        before = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob('*'))
        self.adopt('--detail')
        self.assertEqual(before, sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob('*')))

    def test_a_cited_path_that_is_gone_is_named_with_its_page_and_line(self):
        _, report = self.adopt('--detail')
        gone = self.item(report, 'cited-paths-exist')
        self.assertEqual(gone['state'], 'missing')
        self.assertEqual(gone['items'], [{'path': 'src/exporter.py', 'page': 'wiki/overview.md', 'line': 14,
                                          'section': 'wiki/overview.md#old-exporter'}])

    def test_text_inside_a_fence_and_paths_outside_the_project_are_not_citations(self):
        _, report = self.adopt('--detail')
        cited = {row['path'] for page in report['pages'] for row in page['citations']}
        self.assertEqual(cited, {'src/pricing.py', 'src/cart.ts', 'src/tax.py', 'src/exporter.py',
                                 'config/app.toml', 'src/scheduler.py'})

    def test_a_python_name_on_the_citing_line_becomes_a_symbol_binding(self):
        _, report = self.adopt('--detail')
        route = report['draft_routes'][0]
        pricing = next(s for s in route['sources'] if s['path'] == 'src/pricing.py')
        self.assertEqual(pricing['symbol'], 'compute_price')
        self.assertEqual(pricing['role'], 'implementation')
        self.assertIn('wiki/overview.md', pricing['reason'])
        self.assertEqual(wiki.resolve_source(self.root, pricing)['line'], 1)

    def test_a_name_in_another_language_becomes_a_needle_on_its_one_declaring_line(self):
        _, report = self.adopt('--detail')
        cart = next(s for s in report['draft_routes'][0]['sources'] if s['path'] == 'src/cart.ts')
        self.assertNotIn('symbol', cart)
        self.assertEqual(wiki.resolve_source(self.root, cart)['line'], 1)

    def test_a_name_declared_twice_is_left_unbound_and_says_so(self):
        _, report = self.adopt('--detail')
        self.assertNotIn('src/tax.py', [s['path'] for s in report['draft_routes'][0]['sources']])
        unbound = {row['path']: row for row in self.item(report, 'citations-bound')['items']}
        self.assertEqual(unbound['src/tax.py']['reason'], 'name_not_unique')
        # Named by path only: each becomes a whole-file source of the draft, listed until a route holds it.
        self.assertEqual(unbound['src/scheduler.py']['reason'], 'path_only_not_routed')
        self.assertEqual(unbound['config/app.toml']['reason'], 'path_only_not_routed')

    def test_a_page_becomes_one_route_that_claims_no_review_and_no_rule(self):
        _, report = self.adopt('--detail')
        self.assertEqual(len(report['draft_routes']), 1)
        route = report['draft_routes'][0]
        self.assertEqual(route['id'], 'wiki-overview')
        self.assertEqual(route['title'], 'Pricing overview')
        self.assertEqual(route['docs'], ['wiki/overview.md', 'wiki/overview.md#price-calculation', 'wiki/overview.md#old-exporter', 'wiki/overview.md#only-a-path'])
        self.assertIn('Price calculation', route['aliases'])
        self.assertEqual(route['evidence'], {'implementation': 'unknown'})
        self.assertNotIn('rules', route)
        self.assertNotIn('reviewed_at', route)

    def test_a_page_with_nothing_to_bind_is_listed_instead_of_given_an_empty_route(self):
        _, report = self.adopt('--detail')
        pages = self.item(report, 'pages-routed')
        self.assertEqual(pages['state'], 'missing')
        self.assertIn({'page': 'wiki/notes.md', 'reason': 'no_bindable_citation'}, pages['items'])

    def test_code_that_no_page_cites_is_counted_by_directory(self):
        _, report = self.adopt('--detail')
        code = self.item(report, 'code-covered')
        self.assertEqual(code['state'], 'missing')
        self.assertEqual(code['items'], [{'directory': 'src', 'files': 5, 'uncited': 1, 'examples': ['src/orphan.py']}])


class WriteTheDraft(AdoptionCase):
    def test_write_creates_a_manifest_the_helper_can_build_and_search(self):
        code, report = self.adopt('--write')
        self.assertEqual(code, 0)
        self.assertEqual(report['written'], 'docs/wiki/routes.json')
        manifest = wiki.load(self.root)
        self.assertEqual(manifest['schema_version'], 2)
        self.assertEqual(self.call('build')[0], 0)
        code, found = self.call('find', 'price calculation')
        self.assertEqual(code, 0, found)
        self.assertIn('wiki-overview', found)

    def test_write_adds_to_a_manifest_whose_floor_the_draft_meets_and_keeps_its_routes(self):
        self.adopt('--write')
        before = wiki.load(self.root)
        (self.root / 'wiki/second.md').write_text('# Second\n\n`src/scheduler.py` runs `tick`.\n', encoding='utf-8')
        code, report = self.adopt('--write')
        self.assertEqual(code, 0, report)
        self.assertEqual(report['routes_added'], ['wiki-second'])
        after = wiki.load(self.root)
        self.assertEqual(after['routes'][:-1], before['routes'])
        self.assertEqual(after['quality'], before['quality'])

    def test_write_refuses_a_manifest_that_demands_more_than_a_derived_route_has(self):
        target = self.root / 'docs/wiki/routes.json'
        target.parent.mkdir(parents=True)
        kept = '{"schema_version": 2, "project": "kept", "routes": []}\n'
        target.write_text(kept, encoding='utf-8')
        code, report = self.adopt('--write')
        self.assertEqual(code, 1)
        self.assertEqual(report['error_code'], 'below_quality_floor')
        self.assertEqual(report['draft_routes'][0]['id'], 'wiki-overview')
        self.assertEqual(target.read_text(encoding='utf-8'), kept)

    def test_the_created_manifest_sets_its_floor_to_what_a_derived_route_scores(self):
        _, report = self.adopt('--write')
        manifest = wiki.load(self.root)
        floor = manifest['quality']['min_structural_score']
        self.assertEqual(report['min_structural_score'], floor)
        self.assertLess(floor, 85)
        self.assertEqual(self.call('check')[0], 1)
        self.call('build')
        self.assertEqual(self.call('check')[0], 0)

    def test_write_refuses_a_schema_1_manifest_by_name_and_leaves_it(self):
        target = self.root / 'docs/wiki/routes.json'
        target.parent.mkdir(parents=True)
        kept = '{"schema_version": 1, "project": "old", "routes": []}\n'
        target.write_text(kept, encoding='utf-8')
        code, report = self.adopt('--write')
        self.assertEqual((code, report['error_code']), (1, 'schema_1_manifest'))
        self.assertEqual(target.read_text(encoding='utf-8'), kept)
        code, report = self.adopt()
        self.assertEqual((code, report['manifest']), (0, 'present'))

    def test_a_draft_the_helper_rejects_is_named_and_nothing_is_written(self):
        with patch.object(wiki, 'resolve_route', side_effect=wiki.Invalid('boom')):
            code, report = self.adopt('--write')
        self.assertEqual((code, report['error_code'], report['route']), (1, 'draft_rejected', 'wiki-overview'))
        self.assertIn('boom', report['error'])
        self.assertFalse((self.root / 'docs/wiki/routes.json').exists())

    def test_a_manifest_link_that_leaves_the_project_is_not_written_through(self):
        outside = self.root.parent / 'elsewhere.json'
        kept = '{"schema_version": 2, "project": "outside", "quality": {"min_structural_score": 0}, "routes": []}\n'
        outside.write_text(kept, encoding='utf-8')
        (self.root / 'docs/wiki').mkdir(parents=True)
        try:
            os.symlink(outside, self.root / 'docs/wiki/routes.json')
        except (OSError, NotImplementedError):
            self.skipTest('cannot create a symbolic link here')
        code, report = self.adopt('--write')
        self.assertEqual(code, 1, report)
        self.assertEqual(outside.read_text(encoding='utf-8'), kept)

    def test_a_page_routed_only_by_a_section_reference_gets_no_second_route(self):
        self.adopt('--write')
        target = self.root / 'docs/wiki/routes.json'
        manifest = json.loads(target.read_text(encoding='utf-8'))
        manifest['routes'][0]['docs'] = ['wiki/overview.md#price-calculation']
        manifest['routes'][0]['id'] = 'pricing'
        target.write_text(json.dumps(manifest), encoding='utf-8')
        code, report = self.adopt('--detail')
        self.assertEqual(report['draft_routes'], [])
        code, report = self.adopt('--write')
        self.assertEqual((code, report['error_code']), (1, 'nothing_to_write'))
        self.assertEqual([row['id'] for row in wiki.load(self.root)['routes']], ['pricing'])

    def fail_second_load(self):
        real, calls = wiki.load, []

        def load(root):
            calls.append(root)
            if len(calls) > 1:
                raise wiki.Invalid('Duplicate route id: wiki-overview')
            return real(root)
        return patch.object(wiki, 'load', side_effect=load)

    def test_a_new_manifest_the_helper_would_reject_is_removed_again(self):
        with self.fail_second_load():
            code, report = self.adopt('--write')
        self.assertEqual((code, report['error_code']), (1, 'write_rejected'))
        self.assertIn('Duplicate route id', report['error'])
        self.assertFalse((self.root / 'docs/wiki/routes.json').exists())

    def test_an_append_the_helper_would_reject_puts_the_manifest_back_byte_for_byte(self):
        self.adopt('--write')
        target = self.root / 'docs/wiki/routes.json'
        before = target.read_bytes()
        (self.root / 'wiki/second.md').write_text('# Second\n\n`src/scheduler.py` runs `tick`.\n', encoding='utf-8')
        with self.fail_second_load():
            code, report = self.adopt('--write')
        self.assertEqual((code, report['error_code']), (1, 'write_rejected'))
        self.assertEqual(target.read_bytes(), before)

    def test_a_draft_never_reuses_the_id_of_an_existing_route(self):
        self.adopt('--write', '--file', 'src/orphan.py')
        target = self.root / 'docs/wiki/routes.json'
        manifest = json.loads(target.read_text(encoding='utf-8'))
        manifest['routes'][0]['id'] = 'wiki-overview'
        target.write_text(json.dumps(manifest), encoding='utf-8')
        code, report = self.adopt('--write')
        self.assertEqual((code, report['routes_added']), (0, ['wiki-overview-2']))
        self.assertEqual([row['id'] for row in wiki.load(self.root)['routes']], ['wiki-overview', 'wiki-overview-2'])

    def test_write_with_nothing_to_bind_creates_no_file(self):
        (self.root / 'wiki/overview.md').unlink()
        code, report = self.adopt('--write')
        self.assertEqual(code, 1)
        self.assertEqual(report['error_code'], 'nothing_to_write')
        self.assertFalse((self.root / 'docs/wiki/routes.json').exists())

    def test_after_writing_the_checklist_moves_on_to_what_is_still_missing(self):
        self.adopt('--write')
        _, report = self.adopt('--detail')
        self.assertEqual(report['manifest'], 'present')
        self.assertEqual(self.item(report, 'manifest')['state'], 'done')
        self.assertEqual(report['draft_routes'], [])
        self.assertEqual(self.item(report, 'rules')['items'], [{'route': 'wiki-overview'}])
        self.assertEqual(self.item(report, 'index-current')['state'], 'missing')
        self.call('build')
        _, report = self.adopt('--detail')
        self.assertEqual(self.item(report, 'index-current')['state'], 'done')


class ScopedToTheTask(AdoptionCase):
    def test_a_named_file_shows_where_the_existing_wiki_talks_about_it(self):
        _, report = self.adopt('--file', 'src/pricing.py', '--file', 'src/orphan.py')
        files = {row['path']: row for row in report['files']}
        self.assertEqual(files['src/pricing.py']['cited_by'],
                         [{'page': 'wiki/overview.md', 'line': 5, 'section': 'wiki/overview.md#price-calculation'}])
        self.assertEqual(files['src/pricing.py']['routes'], [])
        self.assertEqual(files['src/orphan.py']['cited_by'], [])
        self.assertEqual(files['src/orphan.py']['state'], 'no_page_and_no_route')

    def test_a_named_file_limits_the_draft_to_the_pages_that_cite_it(self):
        (self.root / 'wiki/second.md').write_text(
            '# Second\n\n`src/scheduler.py` runs `tick`.\n', encoding='utf-8', newline='\n')
        _, everything = self.adopt('--detail')
        _, scoped = self.adopt('--file', 'src/cart.ts')
        self.assertEqual([r['id'] for r in everything['draft_routes']], ['wiki-overview', 'wiki-second'])
        self.assertEqual([r['id'] for r in scoped['draft_routes']], ['wiki-overview'])

    def test_a_routed_file_names_its_route_after_adoption(self):
        self.adopt('--write')
        _, report = self.adopt('--file', 'src/pricing.py')
        self.assertEqual(report['files'][0]['routes'], ['wiki-overview'])
        self.assertEqual(report['files'][0]['state'], 'routed')
        self.assertEqual(report['draft_routes'], [])


class OtherStartingPoints(AdoptionCase):
    def test_a_project_without_any_page_is_told_to_start_from_its_code(self):
        shutil.rmtree(self.root / 'wiki')
        code, report = self.adopt('--detail')
        self.assertEqual(code, 0)
        self.assertEqual(report['pages'], [])
        pages = self.item(report, 'pages-exist')
        self.assertEqual(pages['state'], 'missing')
        self.assertEqual(self.item(report, 'code-covered')['items'][0]['uncited'], 5)

    def test_an_explicit_docs_directory_replaces_the_search(self):
        (self.root / 'handbook').mkdir()
        (self.root / 'handbook/a.md').write_text('# A\n\n`src/scheduler.py` has `tick`.\n', encoding='utf-8')
        _, report = self.adopt('--detail', '--docs', 'handbook')
        self.assertEqual(report['doc_roots'], ['handbook'])
        self.assertEqual([r['id'] for r in report['draft_routes']], ['handbook-a'])

    def test_a_docs_directory_outside_the_project_is_refused(self):
        code, report = self.adopt('--docs', '../elsewhere')
        self.assertEqual(code, 1)
        self.assertEqual(report['error_code'], 'invalid_input')

    def test_a_manifest_that_does_not_load_is_reported_and_left_alone(self):
        target = self.root / 'docs/wiki/routes.json'
        target.parent.mkdir(parents=True)
        target.write_text('{"schema_version": 9}\n', encoding='utf-8')
        code, report = self.adopt('--write')
        self.assertEqual(code, 1)
        self.assertEqual(report['error_code'], 'invalid_manifest')
        self.assertEqual(target.read_text(encoding='utf-8'), '{"schema_version": 9}\n')

    def test_a_project_already_in_manifest_form_gets_the_same_checklist(self):
        shutil.rmtree(self.root)
        shutil.copytree(ROOT / 'evals/fixture-project', self.root)
        code, report = self.adopt('--detail')
        self.assertEqual(code, 0)
        self.assertEqual(report['manifest'], 'present')
        self.assertEqual(self.item(report, 'manifest')['state'], 'done')
        self.assertEqual(self.item(report, 'index-current')['state'], 'done')

    def test_the_missing_manifest_answer_points_at_adopt(self):
        code, output = self.call('context', '--file', 'src/pricing.py')
        self.assertEqual(code, 2)
        self.assertIn('wiki.py adopt', json.loads(output)['next_step'])


class ExistingBindingForms(AdoptionCase):
    def setUp(self):
        super().setUp()
        (self.root / 'wiki/native.md').write_text(
            '# Checkout\n\n> 关键词：下单、checkout\n\n## 章节来源\n\n'
            '- `src/cart.ts » addItem`\n- `src/pricing.py » helper`\n- `pricing.py::compute_price`\n'
            '- `src/gone.ts » nothing`\n- `cart.ts`\n- `plain.word`\n', encoding='utf-8', newline='\n')

    def route(self):
        _, report = self.adopt('--detail', '--file', 'src/cart.ts')
        return next(r for r in report['draft_routes'] if r['id'] == 'wiki-native'), report

    def test_a_path_and_name_written_as_one_binding_are_taken_together(self):
        route, _ = self.route()
        self.assertEqual([(s['path'], s.get('symbol') or 'needle') for s in route['sources']],
                         [('src/cart.ts', 'needle'), ('src/pricing.py', 'helper'), ('src/pricing.py', 'compute_price')])

    def test_a_shortened_path_resolves_when_exactly_one_file_ends_with_it(self):
        _, report = self.route()
        native = next(page for page in report['pages'] if page['path'] == 'wiki/native.md')
        short = [row for row in native['citations'] if row.get('written_as')]
        self.assertEqual([(row['written_as'], row['path']) for row in short],
                         [('pricing.py', 'src/pricing.py'), ('cart.ts', 'src/cart.ts')])

    def test_an_explicit_binding_to_a_missing_file_is_reported_gone_and_a_bare_word_is_ignored(self):
        _, report = self.route()
        native = next(page for page in report['pages'] if page['path'] == 'wiki/native.md')
        self.assertEqual([row['path'] for row in native['citations'] if row['state'] == 'gone'], ['src/gone.ts'])
        self.assertNotIn('plain.word', [row['path'] for row in native['citations']])

    def test_a_keywords_line_becomes_aliases(self):
        route, _ = self.route()
        self.assertEqual(route['aliases'][:3], ['Checkout', '下单', 'checkout'])


class CompactByDefault(AdoptionCase):
    def test_the_plain_survey_counts_instead_of_listing_every_citation(self):
        code, output = self.call('adopt')
        report = json.loads(output)
        self.assertNotIn('draft_routes', report)
        self.assertEqual(report['draft'], {'routes': 1, 'sources': 4, 'mention_bindings': 0, 'whole_file_sources': 2})
        self.assertNotIn('pages', report)
        self.assertEqual(report['page_counts'], {'count': 2, 'bound': 2, 'whole_file': 2, 'unbound': 1, 'gone': 1})

    def test_long_lists_are_cut_and_say_how_many_there_are(self):
        for number in range(30):
            (self.root / f'wiki/p{number:02}.md').write_text(f'# P{number}\n', encoding='utf-8')
        _, report = self.adopt()
        pages = self.item(report, 'pages-routed')
        self.assertEqual((pages['total'], len(pages['items'])), (32, 10))

    def test_an_excluded_page_is_not_read(self):
        _, report = self.adopt('--detail', '--exclude', 'wiki/overview.md')
        self.assertEqual([page['path'] for page in report['pages']], ['wiki/notes.md'])

    def test_the_agent_entry_item_names_the_line_that_points_at_the_wiki(self):
        _, report = self.adopt()
        self.assertEqual(self.item(report, 'agent-entry')['state'], 'missing')
        (self.root / 'AGENTS.md').write_text('# Agents\n\nKnowledge base: `wiki/index.md`\n', encoding='utf-8')
        _, report = self.adopt()
        entry = self.item(report, 'agent-entry')
        self.assertEqual(entry['state'], 'done')
        self.assertIn('AGENTS.md line 3', entry['summary'])


class ShapesSeenInRealWikis(AdoptionCase):
    def page(self, text):
        (self.root / 'wiki/real.md').write_text('# Real\n\n' + text + '\n', encoding='utf-8', newline='\n')

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def citations(self):
        _, report = self.adopt('--detail')
        return next(page for page in report['pages'] if page['path'] == 'wiki/real.md')['citations'], report

    def test_a_file_under_a_dot_directory_exists(self):
        self.put('.github/workflows/ci.yml', 'name: ci\n')
        self.page('CI is `.github/workflows/ci.yml`.')
        rows, _ = self.citations()
        self.assertEqual([(row['path'], row['state']) for row in rows], [('.github/workflows/ci.yml', 'whole_file')])

    def test_a_path_into_a_directory_this_project_lacks_is_counted_but_not_called_gone(self):
        self.page('The app reads `other-repo/app/config.ts` and `src/removed.ts`.')
        rows, report = self.citations()
        self.assertEqual([row['path'] for row in rows], ['src/removed.ts'])
        summary = self.item(report, 'cited-paths-exist')['summary']
        self.assertIn('2 cited paths', summary)
        self.assertIn('1 more start with a directory this project does not have', summary)
        gone = self.item(report, 'cited-paths-exist')
        self.assertEqual(gone['outside_project_total'], 1)
        self.assertEqual(gone['outside_project'],
                         [{'path': 'other-repo/app/config.ts', 'page': 'wiki/real.md', 'line': 3}])
        _, brief = self.adopt()
        self.assertNotIn('outside_project', self.item(brief, 'cited-paths-exist'))
        self.assertEqual(self.item(brief, 'cited-paths-exist')['outside_project_total'], 1)

    def test_a_shortened_path_that_fits_two_files_is_unbound_and_says_why(self):
        self.put('src/a/gate.ts', 'export function open() {}\n')
        self.put('src/b/gate.ts', 'export function open() {}\n')
        self.page('- `gate.ts » open`')
        rows, _ = self.citations()
        self.assertEqual([(row['path'], row['state'], row['reason'], row['name']) for row in rows],
                         [('gate.ts', 'unbound', 'path_not_unique', 'open')])

    def test_an_explicit_binding_accepts_the_single_line_that_mentions_the_name(self):
        self.put('src/server.ts', 'import { rateLimiter } from "./limits";\napp.use(rateLimiter);\n')
        self.put('src/once.ts', 'app.use(throttle);\n')
        self.page('- `src/once.ts » throttle`\n- `src/server.ts » rateLimiter`\n- `src/once.ts` uses `throttle`')
        rows, _ = self.citations()
        self.assertEqual([(row['path'], row['state'], row.get('reason')) for row in rows],
                         [('src/once.ts', 'bound', None), ('src/server.ts', 'unbound', 'name_not_unique'),
                          ('src/once.ts', 'unbound', 'name_not_found')])
        self.assertEqual(wiki.resolve_source(self.root, {'path': 'src/once.ts', 'needle': rows[0]['needle']})['line'], 1)
        self.assertEqual(rows[0]['match'], 'mention')
        _, report = self.adopt('--detail')
        self.assertEqual(report['draft']['mention_bindings'], 1)
        source = next(s for r in report['draft_routes'] for s in r['sources'] if s['path'] == 'src/once.ts')
        self.assertIn('not a recognised declaration', source['reason'])

    def test_a_declared_name_is_not_marked_as_a_mention(self):
        self.page('- `src/cart.ts » addItem`')
        rows, report = self.citations()
        self.assertNotIn('match', rows[0])
        source = next(s for r in report['draft_routes'] if r['id'] == 'wiki-real' for s in r['sources'])
        self.assertNotIn('mentions the name', source['reason'])

    def test_a_linked_picture_is_not_a_citation(self):
        self.put('wiki/img/flow.png', 'x')
        self.page('![flow](img/flow.png) and `wiki/img/flow.png` and `src/gone.svg`.')
        rows, _ = self.citations()
        self.assertEqual(rows, [])

    def test_a_heading_without_words_adds_no_empty_alias(self):
        self.page('## `` ``\n\n## ***\n\n`src/scheduler.py » tick`')
        _, report = self.citations()
        route = next(r for r in report['draft_routes'] if r['id'] == 'wiki-real')
        self.assertNotIn('', route['aliases'])
        self.assertTrue(all(alias.strip() for alias in route['aliases']))

    def test_a_table_created_in_sql_is_a_declaration(self):
        self.put('db/001.sql', 'create table if not exists public.bookings (\n  id int\n);\n'
                               'create index idx on public.bookings (id);\n')
        self.page('`db/001.sql` creates `bookings`.')
        rows, _ = self.citations()
        self.assertEqual(rows[0]['state'], 'bound')
        self.assertEqual(wiki.resolve_source(self.root, {'path': 'db/001.sql', 'needle': rows[0]['needle']})['line'], 1)


class FromTheCodeItself(AdoptionCase):
    def test_a_file_no_page_mentions_gets_a_skeleton_from_its_public_declarations(self):
        (self.root / 'src/orphan.py').write_text(
            'def lonely():\n    return 0\n\n\ndef _hidden():\n    return 1\n\n\nclass Shelf:\n    def lonely(self):\n        return 2\n',
            encoding='utf-8', newline='\n')
        _, report = self.adopt('--detail', '--file', 'src/orphan.py')
        self.assertEqual(report['files'][0]['state'], 'no_page_and_no_route')
        route = report['draft_routes'][0]
        self.assertEqual(route['id'], 'src-orphan')
        self.assertNotIn('docs', route)
        self.assertEqual([source['symbol'] for source in route['sources']], ['Shelf'])
        self.assertIn('no page describes it yet', route['boundary'])

    def test_a_path_that_does_not_exist_is_marked_with_files_of_the_same_name(self):
        (self.root / 'lib').mkdir()
        (self.root / 'lib/orphan.py').write_text('', encoding='utf-8')
        (self.root / 'src/plain.py').write_text('', encoding='utf-8')
        _, report = self.adopt('--detail', '--file', 'src/orphan.py', '--file', 'src/plain.py')
        missing, plain = report['files']
        self.assertEqual((missing['state'], missing['no_such_file'], missing['same_name']),
                         ('no_page_and_no_route', True, ['lib/orphan.py']))
        self.assertNotIn('no_such_file', plain)

    def test_exported_names_form_the_skeleton_in_typescript(self):
        (self.root / 'src/free.ts').write_text(
            'export const limit = 3;\nexport function reset() {}\nfunction internal() {}\n', encoding='utf-8', newline='\n')
        _, report = self.adopt('--detail', '--file', 'src/free.ts')
        sources = report['draft_routes'][0]['sources']
        self.assertEqual([wiki.resolve_source(self.root, source)['line'] for source in sources], [1, 2])

    def test_a_file_a_page_already_binds_gets_no_second_route(self):
        _, report = self.adopt('--file', 'src/pricing.py')
        self.assertEqual([route['id'] for route in report['draft_routes']], ['wiki-overview'])

    def test_writing_for_one_file_creates_a_manifest_that_answers_for_that_file(self):
        code, report = self.adopt('--write', '--file', 'src/orphan.py')
        self.assertEqual((code, report['routes_added']), (0, ['src-orphan']))
        self.assertEqual(self.call('build')[0], 0)
        code, output = self.call('context', '--file', 'src/orphan.py')
        self.assertEqual(code, 0, output)
        self.assertIn('src-orphan', output)

    def test_a_named_file_that_does_not_exist_gets_no_skeleton(self):
        code, report = self.adopt('--file', 'src/absent.py')
        self.assertEqual(code, 0)
        self.assertEqual(report['draft_routes'], [])


class AfterAdoption(AdoptionCase):
    def setUp(self):
        super().setUp()
        self.adopt('--write')
        self.call('build')

    def test_a_citation_added_to_a_routed_page_is_reported_until_the_route_follows(self):
        page = self.root / 'wiki/overview.md'
        page.write_text(page.read_text(encoding='utf-8') + '\n`src/scheduler.py » tick` runs each minute.\n',
                        encoding='utf-8', newline='\n')
        _, report = self.adopt()
        follow = self.item(report, 'routes-follow-pages')
        self.assertEqual(follow['state'], 'missing')
        self.assertEqual([(row['route'], row['path'], row['symbol']) for row in follow['items']],
                         [('wiki-overview', 'src/scheduler.py', 'tick')])

    def test_the_generated_index_is_not_read_as_a_page(self):
        (self.root / 'docs/wiki/guide.md').write_text('# Guide\n', encoding='utf-8')
        _, report = self.adopt('--detail')
        self.assertEqual(report['doc_roots'], ['docs/wiki', 'wiki'])
        self.assertEqual([page['path'] for page in report['pages']],
                         ['docs/wiki/guide.md', 'wiki/notes.md', 'wiki/overview.md'])

    def test_a_route_a_reviewer_took_over_is_no_longer_compared_with_its_page(self):
        page = self.root / 'wiki/overview.md'
        page.write_text(page.read_text(encoding='utf-8') + '\n`src/scheduler.py » tick` runs each minute.\n',
                        encoding='utf-8', newline='\n')
        target = self.root / 'docs/wiki/routes.json'
        manifest = json.loads(target.read_text(encoding='utf-8'))
        manifest['routes'][0]['boundary'] = 'Pricing only; taxes are out of scope.'
        target.write_text(json.dumps(manifest), encoding='utf-8')
        _, report = self.adopt()
        self.assertEqual(self.item(report, 'routes-follow-pages')['state'], 'done')

    def test_a_test_file_a_route_names_counts_as_covered(self):
        (self.root / 'src/orphan.py').unlink()
        (self.root / 'tests').mkdir()
        (self.root / 'tests/test_pricing.py').write_text('def test_price():\n    assert True\n', encoding='utf-8')
        _, report = self.adopt()
        self.assertEqual([row['directory'] for row in self.item(report, 'code-covered')['items']], ['tests'])
        target = self.root / 'docs/wiki/routes.json'
        manifest = json.loads(target.read_text(encoding='utf-8'))
        manifest['routes'][0]['tests'] = ['tests/test_pricing.py']
        target.write_text(json.dumps(manifest), encoding='utf-8')
        _, report = self.adopt()
        self.assertEqual(self.item(report, 'code-covered')['state'], 'done')

    def test_routes_that_match_their_pages_are_done(self):
        _, report = self.adopt()
        self.assertEqual(self.item(report, 'routes-follow-pages')['state'], 'done')

    def test_the_lowered_floor_stays_on_the_checklist(self):
        _, report = self.adopt()
        floor = self.item(report, 'quality-floor')
        self.assertEqual(floor['state'], 'missing')
        self.assertIn('is 25', floor['summary'])


class KeptSmall(AdoptionCase):
    def test_a_scoped_survey_names_the_draft_without_printing_every_source(self):
        _, report = self.adopt('--file', 'src/pricing.py')
        self.assertNotIn('pages', report)
        self.assertEqual(report['draft_routes'], [{'id': 'wiki-overview', 'title': 'Pricing overview',
                                                  'docs': ['wiki/overview.md', 'wiki/overview.md#price-calculation', 'wiki/overview.md#old-exporter', 'wiki/overview.md#only-a-path'],
                                                  'sources': 4}])

    def test_a_page_that_binds_a_whole_project_is_an_index_and_gets_no_route(self):
        lines = []
        for number in range(151):
            (self.root / f'src/m{number}.py').write_text(f'def f{number}():\n    return {number}\n', encoding='utf-8')
            lines.append(f'| `src/m{number}.py » f{number}` |')
        (self.root / 'wiki/MAP.md').write_text('# Map\n\n| Source |\n|---|\n' + '\n'.join(lines) + '\n', encoding='utf-8')
        _, report = self.adopt('--detail')
        self.assertNotIn('wiki-map', [route['id'] for route in report['draft_routes']])
        self.assertIn({'page': 'wiki/MAP.md', 'reason': 'index_page'}, self.item(report, 'pages-routed')['items'])


if __name__ == '__main__':
    unittest.main()
