"""Opt-in diagram presence and declared-file suggestions, not semantic enforcement."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('diagram_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)


class DiagramLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = (Path(self.temp.name) / 'project').resolve()
        shutil.copytree(ROOT / 'evals/fixture-project', self.root, ignore=shutil.ignore_patterns('__pycache__'))
        self.manifest = wiki.load(self.root)
        self.row = self.manifest['routes'][0]

    def test_legacy_audit_counts_closed_blocks_without_changing_readiness(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wiki_dir = root / 'docs/wiki'
            wiki_dir.mkdir(parents=True)
            manifest = {'schema_version': 1, 'project': 'Synthetic legacy Wiki', 'routes': []}
            (wiki_dir / 'routes.json').write_text(json.dumps(manifest), encoding='utf-8')
            page = wiki_dir / 'view.md'
            page.write_text('# Parent\nText.\n', encoding='utf-8')

            def audit_cli(*args):
                result = subprocess.run([sys.executable, '-B', str(ROOT / 'project-wiki/scripts/wiki.py'),
                                         'audit', '--root', str(root), *args], capture_output=True, text=True)
                self.assertEqual(result.returncode, 1, result.stderr)
                report = json.loads(result.stdout)
                self.assertFalse(report['ready'])
                self.assertEqual(report['mode'], 'legacy-gap-analysis')
                return report

            self.assertEqual(audit_cli()['native_diagram_inventory']['closed_mermaid_blocks'], 0)
            page.write_text('# Parent\n```mermaid\nA["src/service.py"] --> B\n```\n'
                            '\n# Incomplete\n```mermaid\nA --> B\n', encoding='utf-8')
            report = audit_cli('--changed-file', 'src/service.py')
            counts = report['native_diagram_inventory']
            self.assertEqual(counts['closed_mermaid_blocks'], 1)
            self.assertEqual(counts['outside_declared_scope'], 1)
            self.assertEqual(counts['state'], 'complete')
            self.assertEqual(report['diagram_review']['candidate_count'], 1)

    def test_inventory_counts_blocks_once_inside_declared_parent_or_alias(self):
        page = self.root / 'docs/wiki/inventory.md'
        block = '```mermaid\nA["src/service.py"] --> B\n```\n'
        page.write_text('<a id="marked"></a>\n# Parent\n## Child\n' + block +
                        '# Sibling\n' + block, encoding='utf-8')
        declared = ['docs/wiki/inventory.md#marked', 'docs/wiki/inventory.md#child']
        matches, inventory = wiki.scan_native_diagrams(self.root, [], ['src/service.py'])
        baseline_declared = inventory['in_declared_scope']
        self.assertIn(('docs/wiki/inventory.md#child', {'src/service.py'}, {False}), matches)
        matches, updated = wiki.scan_native_diagrams(self.root, declared, ['src/service.py'])
        self.assertEqual(updated['closed_mermaid_blocks'], inventory['closed_mermaid_blocks'])
        self.assertEqual(updated['in_declared_scope'], baseline_declared + 1)
        self.assertEqual(matches, [('docs/wiki/inventory.md#sibling', {'src/service.py'}, {False})])
        matches, parent_only = wiki.scan_native_diagrams(self.root, declared[:1], ['src/service.py'])
        self.assertEqual(parent_only, updated)
        self.assertIn(('docs/wiki/inventory.md#child', {'src/service.py'}, {True}), matches)
        _, whole_page = wiki.scan_native_diagrams(self.root, ['docs/wiki/inventory.md'])
        self.assertEqual(whole_page['in_declared_scope'], baseline_declared + 2)
        _, restored = wiki.scan_native_diagrams(self.root, [])
        self.assertEqual(restored, inventory)

    def test_inventory_bounds_report_partial_counts(self):
        (self.root / 'docs/wiki/large.md').write_bytes(b'x' * (1024 * 1024 + 1))
        _, inventory = wiki.scan_native_diagrams(self.root, [])
        self.assertEqual(inventory['state'], 'partial')
        self.assertEqual(inventory['pages_skipped'], 1)

    def test_inventory_reports_unreadable_directory_without_a_complete_zero(self):
        denied = self.root / 'docs/wiki/denied'
        denied.mkdir()
        iterdir = Path.iterdir

        def list_directory(path):
            if path == denied:
                raise PermissionError('synthetic unreadable directory')
            return iterdir(path)

        with patch.object(Path, 'iterdir', list_directory):
            _, inventory = wiki.scan_native_diagrams(self.root, [])
        self.assertEqual(inventory['state'], 'partial')
        self.assertEqual(inventory['discovery_skips'], 1)

    def test_inventory_keeps_cyclic_markdown_links_out_of_the_scan(self):
        link = self.root / 'docs/wiki/loop.md'
        try:
            link.symlink_to(link.name)
        except OSError as error:
            self.skipTest(f'Symlink creation unavailable: {error.__class__.__name__}')
        _, inventory = wiki.scan_native_diagrams(self.root, [])
        self.assertEqual(inventory['state'], 'partial')
        self.assertEqual(inventory['pages_skipped'], 1)

    def test_new_domain_missing_required_diagram_is_pending_and_not_ready(self):
        self.row['diagram_requirement'] = {'level': 'section', 'required': True, 'reason': 'New business domain boundary'}
        self.row['diagrams'] = []
        report = wiki.audit(self.root, self.manifest)
        self.assertFalse(report['ready'])
        self.assertIn('Required diagram missing', report['routes'][0]['error'])

    def test_canonical_diagram_on_other_page_satisfies_presence_only(self):
        self.row['diagram_requirement'] = {'level': 'section', 'required': True, 'reason': 'Shared canonical flow'}
        self.assertTrue(wiki.audit(self.root, self.manifest)['ready'])

    def test_faq_explicit_exemption_and_legacy_no_requirement(self):
        self.row['diagrams'] = []
        self.manifest.pop('diagram_policy')
        self.assertTrue(wiki.audit(self.root, self.manifest)['ready'])
        self.row['diagram_requirement'] = {'level': 'page', 'required': False, 'reason': 'FAQ links existing domain explanation; no new behavior'}
        self.assertTrue(wiki.audit(self.root, self.manifest)['ready'])
        self.row['diagram_requirement']['reason'] = ''
        self.assertFalse(wiki.audit(self.root, self.manifest)['ready'])

    def test_broken_canonical_anchor_and_unknown_source_id_fail(self):
        for key, value in [('path', 'docs/wiki/project-views.md#missing'), ('source_ids', ['missing'])]:
            row = copy.deepcopy(self.row)
            row['diagrams'][0][key] = value
            with self.subTest(key=key), self.assertRaises(wiki.Invalid):
                wiki.resolve_route(self.root, row, 2)

    def test_source_ids_filter_exact_diagrams_and_leave_review_pending(self):
        report = wiki.diagram_review(self.root, self.manifest, ['src/recovery.py'])
        paths = {item['path'] for item in report['candidates']}
        self.assertIn('docs/wiki/engineering-contracts.md#recovery-state', paths)
        self.assertNotIn('docs/wiki/project-views.md#deployment', paths)
        self.assertTrue(all(item['disposition'] == 'pending' for item in report['candidates']))

    def test_behavior_and_copy_changes_have_same_candidates_not_forced_redraw(self):
        path = self.root / 'src/service.py'
        before = wiki.diagram_review(self.root, self.manifest, ['src/service.py'])
        path.write_text('# Copy-only change', encoding='utf-8')
        self.assertEqual(before, wiki.diagram_review(self.root, self.manifest, ['src/service.py']))
        path.write_text('raise RuntimeError("Changed behavior")', encoding='utf-8')
        self.assertEqual(before, wiki.diagram_review(self.root, self.manifest, ['src/service.py']))
        path.unlink()
        self.assertEqual(before, wiki.diagram_review(self.root, self.manifest, ['src/service.py']))
        self.assertIn('reviewed unchanged', before['finish'])

    def test_docs_page_and_unknown_paths_are_not_claimed_semantically_complete(self):
        report = wiki.diagram_review(self.root, self.manifest, ['docs/wiki/project-views.md', 'new/unknown.py'])
        self.assertGreater(report['candidate_count'], 0)
        self.assertEqual(report['unmapped_file_count'], 1)
        self.assertEqual(report['unmapped_files'], ['new/unknown.py'])
        self.assertEqual(report['unmapped_files_omitted'], 0)
        self.assertIn('Wiki owner', report['unmapped_next_step'])
        self.assertIn('not semantic', report['scope'])

    def test_unmapped_paths_are_bounded_and_stable_across_candidate_pages(self):
        paths = [f'new/{i:02d}/new.py' for i in range(40)]
        first = wiki.diagram_review(self.root, self.manifest, ['src/service.py', *paths], limit=1)
        second = wiki.diagram_review(self.root, self.manifest, [*reversed(paths), 'src/service.py'],
                                     offset=first['next_offset'], limit=1)
        self.assertEqual(first['unmapped_file_count'], 40)
        self.assertEqual(first['unmapped_files'], paths[:20])
        self.assertEqual(first['unmapped_files_omitted'], 20)
        for key in ('unmapped_file_count', 'unmapped_files', 'unmapped_files_omitted', 'unmapped_next_step'):
            self.assertEqual(first[key], second[key])

        long_paths = [f'new/{i:02d}/' + '界' * 150 + '/' + '図' * 150 + '/new.py' for i in range(20)]
        bounded = wiki.diagram_review(self.root, self.manifest, long_paths)
        visible = bounded['unmapped_files']
        self.assertTrue(visible)
        self.assertGreater(bounded['unmapped_files_omitted'], 0)
        self.assertEqual(visible, long_paths[:len(visible)])
        self.assertEqual(len(visible) + bounded['unmapped_files_omitted'], 20)
        self.assertLessEqual(len(json.dumps(visible, ensure_ascii=False, indent=2).encode('utf-8')), 8192)
        self.assertGreater(len(json.dumps(long_paths[:len(visible) + 1], ensure_ascii=False,
                                          indent=2).encode('utf-8')), 8192)
        self.assertIn('smaller groups', bounded['unmapped_next_step'])

    def test_route_ownership_and_diagram_review_coverage_change_independently(self):
        source = dict(self.row['sources'][1], id='retry-policy', path='src/retry_policy.py', symbol='retry_delay')
        (self.root / source['path']).write_text('def retry_delay():\n    return 2\n', encoding='utf-8')
        paths = [source['path']]
        declared = self.row['diagrams'][0]['source_ids']
        self.assertEqual(wiki.diagram_review(self.root, self.manifest, paths)['unmapped_files'], paths)
        self.row['sources'].append(source)
        self.assertEqual(wiki.diagram_review(self.root, self.manifest, paths)['unmapped_files'], paths)
        declared.append(source['id'])
        connected = wiki.diagram_review(self.root, self.manifest, paths)
        self.assertEqual(connected['unmapped_files'], [])
        self.assertIsNone(connected['unmapped_next_step'])
        self.assertEqual([row['path'] for row in connected['candidates']], [self.row['diagrams'][0]['path']])
        declared.remove(source['id'])
        (self.root / source['path']).unlink()
        self.assertEqual(wiki.diagram_review(self.root, self.manifest, paths)['unmapped_files'], paths)

    def test_deterministic_pagination_and_byte_budget(self):
        diagram = self.row['diagrams'][0]
        self.row['diagrams'] = [dict(diagram, path=diagram['path'] + str(i)) for i in range(100)]
        whole = wiki.diagram_review(self.root, self.manifest, ['src/service.py'])
        rows, offset = [], 0
        while True:
            report = wiki.diagram_review(self.root, self.manifest, ['src/service.py'], offset, 3)
            self.assertLess(len(json.dumps(report).encode()), 12000)
            rows.extend(report['candidates'])
            if report['next_offset'] is None:
                break
            self.assertGreater(report['next_offset'], offset)
            offset = report['next_offset']
        self.assertEqual(len(rows), whole['candidate_count'])
        self.assertEqual(len({(r['route_id'], r['path']) for r in rows}), len(rows))

    def test_invalid_input_limits_and_traversal_are_rejected(self):
        for paths in [['../outside.py'], ['src/a.py'] * 257, ['x' * 1025]]:
            with self.subTest(paths=paths[:1]), self.assertRaises(wiki.Invalid):
                wiki.diagram_review(self.root, self.manifest, paths)

    def test_other_section_mermaid_does_not_satisfy_empty_target(self):
        page = self.root / 'docs/wiki/empty-scope.md'
        page.write_text('# Empty scope\nNo diagram here.\n# Other scope\n```mermaid\nflowchart LR\n A-->B\n```\n', encoding='utf-8')
        self.row['diagrams'][0]['path'] = 'docs/wiki/empty-scope.md#empty-scope'
        self.row['diagram_requirement'] = {'level': 'section', 'required': True, 'reason': 'Declared boundary view'}
        report = wiki.audit(self.root, self.manifest)
        self.assertFalse(report['ready'])
        self.assertIn('selected section', report['routes'][0]['error'])
        self.assertEqual(report['diagram_coverage']['renderer_verification'], 'not performed by helper')

    def test_audit_cli_exposes_paginated_review_without_mutation(self):
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        cp = subprocess.run([sys.executable, '-B', str(ROOT / 'project-wiki/scripts/wiki.py'), 'audit',
                             '--root', str(self.root), '--changed-file', 'src/service.py',
                             '--changed-file', 'src/new_file.py', '--changed-file', 'src/新增.py',
                             '--diagram-limit', '1'],
                            capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(cp.returncode, 0, cp.stderr)
        review = json.loads(cp.stdout)['diagram_review']
        self.assertEqual(len(review['candidates']), 1)
        self.assertTrue(review['truncated'])
        self.assertIn('src/新增.py', cp.stdout)
        self.assertEqual(review['unmapped_files'], ['src/new_file.py', 'src/新增.py'])
        self.assertEqual(review['unmapped_files_omitted'], 0)
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Use a Linux filename with a raw non-UTF-8 byte')
    def test_audit_cli_keeps_an_undecodable_path_round_trippable_in_json(self):
        name = os.fsdecode(b'src/raw_\xff.py')
        (self.root / name).touch()
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'project-wiki/scripts/wiki.py'), 'audit',
                                 '--root', str(self.root), '--changed-file', name], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout.decode('utf-8'))['diagram_review']['unmapped_files'], [name])

    def test_required_presence_rejects_empty_unclosed_and_wrong_duplicate_section(self):
        self.row['diagram_requirement'] = {'level': 'page', 'required': True, 'reason': 'Behavior view'}
        self.row['diagrams'][0]['path'] = 'docs/wiki/presence.md#view-1'
        page = self.root / 'docs/wiki/presence.md'
        for body in ['```mermaid\n```', '```mermaid\nflowchart LR\n A-->B', 'Only text']:
            page.write_text('# View\n```mermaid\nflowchart LR\n A-->B\n```\n# View\n' + body, encoding='utf-8')
            with self.subTest(body=body), self.assertRaises(wiki.Invalid):
                wiki.resolve_route(self.root, self.row, 2)
        page.write_text('# View\nText\n# View\n## Nested\n```mermaid\nflowchart LR\n A-->B\n```\n', encoding='utf-8')
        wiki.resolve_route(self.root, self.row, 2)

    def test_audit_cli_retains_invalid_route_report_instead_of_traceback(self):
        for malformed in ('source', 'diagram'):
            manifest = copy.deepcopy(self.manifest)
            if malformed == 'source':
                manifest['routes'][0]['sources'] = ['not a source record']
            else:
                manifest['routes'][0]['diagrams'][0]['path'] = None
            (self.root / 'docs/wiki/routes.json').write_text(json.dumps(manifest), encoding='utf-8')
            cp = subprocess.run([sys.executable, '-B', str(ROOT / 'project-wiki/scripts/wiki.py'), 'audit',
                                 '--root', str(self.root), '--changed-file', 'src/service.py'],
                                capture_output=True, text=True, encoding='utf-8')
            with self.subTest(malformed=malformed):
                self.assertEqual(cp.returncode, 1)
                self.assertNotIn('Traceback', cp.stderr)
                result = json.loads(cp.stdout)
                self.assertFalse(result['routes'][0]['valid'])
                self.assertEqual(result['diagram_review']['unavailable_route_count'], 1)


class UndeclaredMermaidReviewTests(unittest.TestCase):
    """Mermaid drawn directly in Wiki pages is reachable from a changed file by its literal name."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = (Path(self.temp.name) / 'project').resolve()
        shutil.copytree(ROOT / 'evals/fixture-project', self.root, ignore=shutil.ignore_patterns('__pycache__'))
        self.manifest = wiki.load(self.root)
        self.page = self.root / 'docs/wiki/native-architecture.md'
        self.page.write_text(
            '# Architecture\nProse naming src/recovery.py outside any drawing.\n'
            '## Module graph\n```mermaid\nflowchart LR\n  A["service.py"] --> B["src/recovery.py"]\n```\n'
            '## Unrelated\n```mermaid\nflowchart LR\n  X["myservice.py"] --> Y["other"]\n```\n'
            '## Listing\n```text\nservice.py\n```\n', encoding='utf-8')

    def native(self, *paths):
        report = wiki.diagram_review(self.root, self.manifest, list(paths), 0, 50)
        return report, [item for item in report['candidates'] if item['route_id'] is None]

    def test_a_drawing_that_names_the_changed_file_is_suggested_by_section(self):
        report, rows = self.native('src/service.py')
        self.assertEqual([item['path'] for item in rows], ['docs/wiki/native-architecture.md#module-graph'])
        self.assertEqual(rows[0]['disposition'], 'pending')
        self.assertIn('undeclared Mermaid', rows[0]['basis'])
        self.assertIn('undeclared Mermaid', report['scope'])
        self.assertEqual(report['undeclared_pages_skipped'], 0)

    def test_the_full_path_matches_and_a_longer_name_does_not(self):
        _, rows = self.native('src/recovery.py')
        self.assertEqual([item['path'] for item in rows], ['docs/wiki/native-architecture.md#module-graph'])
        _, rows = self.native('lib/myservice.py')
        self.assertEqual([item['path'] for item in rows], ['docs/wiki/native-architecture.md#unrelated'])

    def test_prose_and_other_fences_are_not_drawings(self):
        self.page.write_text('# Architecture\nservice.py is described here.\n```text\nservice.py\n```\n', encoding='utf-8')
        _, rows = self.native('src/service.py')
        self.assertEqual(rows, [])

    def test_a_file_only_a_drawing_names_is_mapped_not_unmapped(self):
        self.page.write_text('# Architecture\n```mermaid\nflowchart LR\n  A["brand_new.py"] --> B\n```\n', encoding='utf-8')
        report, rows = self.native('src/brand_new.py', 'src/never_mentioned.py')
        self.assertEqual([item['path'] for item in rows], ['docs/wiki/native-architecture.md#architecture'])
        self.assertEqual(report['unmapped_file_count'], 1)
        self.assertEqual(report['unmapped_files'], ['src/never_mentioned.py'])

    def test_a_declared_diagram_section_is_not_suggested_twice(self):
        declared = self.manifest['routes'][0]['diagrams'][0]['path']
        name, _, fragment = declared.partition('#')
        page = self.root / name
        page.write_text(page.read_text(encoding='utf-8').replace('```mermaid\n', '```mermaid\n%% service.py\n'),
                        encoding='utf-8')
        _, rows = self.native('src/service.py')
        self.assertNotIn(declared, [item['path'] for item in rows])

    def test_heading_alias_keeps_the_same_rename_review_as_its_canonical_heading(self):
        old, new, other = 'src/old/shared.py', 'src/new/shared.py', 'src/unbound.py'
        content = (
            '<a id="layout-alias"></a>\n## Layout\n'
            f'```mermaid\nflowchart LR\nA["{old}"] --> B\n```\n'
            f'### Detail\n```mermaid\nflowchart LR\nC["{new}"] --> D\n```\n'
            f'## Other\n```mermaid\nflowchart LR\nE["{other}"] --> F\n```\n')
        path = self.page.relative_to(self.root).as_posix()
        declaration = {'kind': 'flow', 'source_ids': ['worker']}
        manifest = {'routes': [{'id': 'layout', 'sources': [{'id': 'worker', 'path': new}],
                                'diagrams': [declaration]}]}
        for anchor in ('layout', 'layout-alias'):
            with self.subTest(anchor=anchor):
                newline = '\r\n' if anchor == 'layout-alias' else '\n'
                self.page.write_bytes(content.replace('\n', newline).encode('utf-8'))
                declaration['path'] = f'{path}#{anchor}'
                report = wiki.diagram_review(self.root, manifest, [old, new, other])
                self.assertEqual(report['unmapped_files'], [old])
                self.assertEqual(report['native_diagram_inventory']['in_declared_scope'], 2)
                declared, child, outside = report['candidates']
                self.assertEqual(declared['path'], declaration['path'])
                self.assertEqual(child['path'], f'{path}#detail')
                self.assertIn('declared parent section', child['basis'])
                self.assertEqual(outside['path'], f'{path}#other')
                self.assertIn('undeclared Mermaid', outside['basis'])

    def test_inline_html_anchor_does_not_hide_a_literal_lead(self):
        self.page.write_text('## Layout <a id="inline-layout"></a>\n'
                             '```mermaid\nflowchart LR\nA["src/service.py"] --> B\n```\n', encoding='utf-8')
        reference = self.page.relative_to(self.root).as_posix() + '#inline-layout'
        matches, inventory = wiki.scan_native_diagrams(self.root, [reference], ['src/service.py'])
        self.assertEqual(inventory['in_declared_scope'], 0)
        self.assertEqual([(paths, scopes) for _, paths, scopes in matches], [({'src/service.py'}, {False})])
        with self.assertRaisesRegex(wiki.Invalid, 'ATX heading anchor'):
            wiki.verify_diagram_content(self.root, reference)

    def test_colliding_heading_slugs_keep_literal_leads_visible(self):
        inside, outside = 'src/nested.py', 'src/separate.py'
        self.page.write_text(
            '## Parent\n### Notes\nText.\n### Notes\n'
            f'```mermaid\nflowchart LR\nA["{inside}"] --> B\n```\n'
            '## Separate\n### Notes-1\n'
            f'```mermaid\nflowchart LR\nC["{outside}"] --> D\n```\n', encoding='utf-8')
        path = self.page.relative_to(self.root).as_posix()
        declaration = {'kind': 'flow', 'path': f'{path}#parent'}
        manifest = {'routes': [{'id': 'layout', 'sources': [], 'diagrams': [declaration]}]}
        report = wiki.diagram_review(self.root, manifest, [inside, outside])
        self.assertEqual(report['native_diagram_inventory']['in_declared_scope'], 1)
        candidate, = report['candidates']
        self.assertEqual(candidate['path'], f'{path}#notes-1')
        self.assertIn('inside and outside declared scope', candidate['basis'])
        self.assertEqual(report['unmapped_files'], [])

        declaration['path'] = candidate['path']
        report = wiki.diagram_review(self.root, manifest, [inside, outside])
        self.assertEqual(report['native_diagram_inventory']['in_declared_scope'], 0)
        self.assertEqual(report['candidate_count'], 1)
        self.assertEqual(report['unmapped_files'], [])
        with self.assertRaisesRegex(wiki.Invalid, 'unique ATX heading anchor'):
            wiki.verify_diagram_content(self.root, declaration['path'])

    def test_an_oversized_page_is_skipped_and_counted(self):
        diagram = '# Big\n```mermaid\nflowchart LR\n  A["src/only_here.py"]\n```\n'
        self.page.write_text(diagram + 'x' * (1024 * 1024), encoding='utf-8')
        report, rows = self.native('src/only_here.py')
        self.assertEqual(rows, [])
        self.assertEqual(report['undeclared_pages_skipped'], 1)
        self.assertEqual(report['unmapped_files'], ['src/only_here.py'])
        self.assertTrue(report['unmapped_next_step'].startswith('Resolve the reported route or inventory gaps'))
        self.page.write_text(diagram, encoding='utf-8')
        repaired, rows = self.native('src/only_here.py')
        self.assertEqual(len(rows), 1)
        self.assertEqual(repaired['undeclared_pages_skipped'], 0)
        self.assertEqual(repaired['unmapped_files'], [])

    def test_the_review_is_deterministic_and_reads_only(self):
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        first, _ = self.native('src/service.py', 'src/recovery.py')
        second, _ = self.native('src/recovery.py', 'src/service.py')
        self.assertEqual(first, second)
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
