"""Opt-in diagram presence and declared-file suggestions, not semantic enforcement."""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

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

    def test_retry_sequence_reviews_changes_to_its_bound_test(self):
        report = wiki.diagram_review(self.root, self.manifest, ['tests/test_engineering_contracts.py'])
        recovery = [item for item in report['candidates'] if item['route_id'] == 'recovery']
        self.assertEqual([item['path'] for item in recovery],
                         ['docs/wiki/engineering-contracts.md#recovery-sequence'])
        self.assertEqual(recovery[0]['disposition'], 'pending')

    def retry_call(self, calls=None, source_ids=None, **edge):
        row = next(item for item in self.manifest['routes'] if item['id'] == 'recovery')
        diagram = next(item for item in row['diagrams'] if item['path'].endswith('#recovery-sequence'))
        diagram['calls'] = [edge or {'from': 'handler', 'to': 'delay'}] if calls is None else calls
        if source_ids is not None:
            diagram['source_ids'] = source_ids
        return row

    def resolved_retry_call(self, row):
        resolved = wiki.resolve_route(self.root, row, 2)
        diagram = next(item for item in resolved['diagrams'] if item['path'].endswith('#recovery-sequence'))
        return diagram['calls'][0]

    def edit_recovery(self, old, new):
        path = self.root / 'src/recovery.py'
        content = path.read_text(encoding='utf-8')
        self.assertIn(old, content)
        path.write_text(content.replace(old, new, 1), encoding='utf-8', newline='\n')

    def recovery_audit(self):
        report = wiki.audit(self.root, self.manifest)
        return report, next(item for item in report['routes'] if item['id'] == 'recovery')

    def test_fixture_retry_sequence_declares_its_highlighted_call(self):
        row = next(item for item in self.manifest['routes'] if item['id'] == 'recovery')
        declared = {item['path'].partition('#')[2]: item.get('calls') for item in row['diagrams']}
        self.assertEqual(declared, {'recovery-state': None, 'recovery-sequence': [{'from': 'handler', 'to': 'delay'}]})
        index = json.loads((self.root / 'docs/wiki/route-index.json').read_text(encoding='utf-8'))
        built = next(item for item in index['routes'] if item['id'] == 'recovery')
        self.assertEqual([item.get('calls') for item in built['diagrams']],
                         [None, [{'from': 'handler', 'to': 'delay', 'status': 'resolved', 'path': 'src/recovery.py', 'line': 26}]])

    def test_declared_call_edge_resolves_to_its_call_site(self):
        self.assertEqual(self.resolved_retry_call(self.retry_call()),
                         {'from': 'handler', 'to': 'delay', 'status': 'resolved', 'path': 'src/recovery.py', 'line': 26})

    def test_line_move_updates_the_call_site_and_keeps_the_edge(self):
        row = self.retry_call()
        self.edit_recovery('\n\ndef retry_delay', '\n\n# moved down by two lines\n\ndef retry_delay')
        self.assertEqual(self.resolved_retry_call(row)['line'], 28)
        self.assertTrue(wiki.audit(self.root, self.manifest)['ready'])

    MOVED = [('def next_action(', 'def _exhausted(attempt):\n    return retry_delay(attempt) is None\n\n\ndef next_action('),
             ("event == 'retry' and retry_delay(attempt) is None", "event == 'retry' and _exhausted(attempt)")]
    REMOVED = [("event == 'retry' and retry_delay(attempt) is None", "event == 'retry' and attempt >= MAX_RETRIES")]
    UNRESOLVED = {'route_id': 'recovery', 'diagram': 'docs/wiki/engineering-contracts.md#recovery-sequence',
                  'from': 'handler', 'to': 'delay',
                  'detail': 'Expected a direct call, got 0: src/recovery.py::next_action -> retry_delay'}

    def test_call_moved_into_a_helper_is_an_unresolved_edge_on_a_valid_route(self):
        row = self.retry_call()
        for edit in self.MOVED:
            self.edit_recovery(*edit)
        self.assertEqual(self.resolved_retry_call(row),
                         {'from': 'handler', 'to': 'delay', 'status': 'unresolved', 'detail': self.UNRESOLVED['detail']})
        report, recovery = self.recovery_audit()
        self.assertTrue(recovery['valid'])
        self.assertTrue(report['ready'])
        self.assertEqual(report['diagram_calls'], {'declared': 1, 'unresolved': [self.UNRESOLVED]})

    def test_call_removed_from_the_caller_is_an_unresolved_edge(self):
        self.retry_call()
        self.edit_recovery(*self.REMOVED[0])
        self.assertEqual(self.recovery_audit()[0]['diagram_calls']['unresolved'], [self.UNRESOLVED])

    def test_audit_counts_resolved_call_edges_and_omits_the_field_without_any(self):
        self.retry_call()
        self.assertEqual(wiki.audit(self.root, self.manifest)['diagram_calls'], {'declared': 1, 'unresolved': []})
        for row in self.manifest['routes']:
            for diagram in row.get('diagrams', []):
                diagram.pop('calls', None)
        self.assertNotIn('diagram_calls', wiki.audit(self.root, self.manifest))

    def cli(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.root)])
        return code, output.getvalue()

    def test_intact_call_edge_keeps_check_green_and_find_shows_the_call_site(self):
        code, output = self.cli('check')
        self.assertEqual(code, 0, output)
        self.assertEqual(json.loads(output)['diagram_calls'], {'declared': 1, 'unresolved': []})
        code, output = self.cli('find', 'retry bound', '--json')
        self.assertEqual(code, 0, output)
        self.assertEqual(json.loads(output)['diagram_calls'],
                         [{'diagram': self.UNRESOLVED['diagram'], 'call': 'next_action -> retry_delay',
                           'from': 'handler', 'to': 'delay', 'status': 'resolved', 'path': 'src/recovery.py', 'line': 26}])
        self.assertIn('  call: next_action -> retry_delay at src/recovery.py:26', self.cli('find', 'retry bound')[1])

    def test_unresolved_call_edge_fails_check_only_while_build_and_find_stay_open(self):
        for edit in self.MOVED:
            self.edit_recovery(*edit)
        code, output = self.cli('build')
        self.assertEqual(code, 0, output)
        index = json.loads((self.root / 'docs/wiki/route-index.json').read_text(encoding='utf-8'))
        built = next(item for item in index['routes'] if item['id'] == 'recovery')
        self.assertEqual(built['diagrams'][1]['calls'],
                         [{'from': 'handler', 'to': 'delay', 'status': 'unresolved', 'detail': self.UNRESOLVED['detail']}])

        code, output = self.cli('check')
        report = json.loads(output)
        self.assertEqual(code, 1, output)
        self.assertFalse(report['ready'])
        self.assertFalse(report['snapshot_stale'])
        self.assertEqual(report['diagram_calls']['unresolved'], [self.UNRESOLVED])
        self.assertIn('docs/wiki/routes.json', report['diagram_calls']['next'])

        code, output = self.cli('find', 'retry bound', '--json')
        found = json.loads(output)
        self.assertEqual(code, 0, output)
        self.assertTrue(found['determinable'])
        self.assertEqual(found['diagram_calls'], [{'diagram': self.UNRESOLVED['diagram'], 'call': 'next_action -> retry_delay',
                                                   'from': 'handler', 'to': 'delay', 'status': 'unresolved',
                                                   'detail': self.UNRESOLVED['detail']}])
        self.assertIn('  call UNRESOLVED: next_action -> retry_delay', self.cli('find', 'retry bound')[1])

        code, output = self.cli('find', 'heartbeat wire format', '--json')
        self.assertEqual(code, 0, output)
        self.assertNotIn('diagram_calls', json.loads(output))

    def test_renamed_symbol_still_closes_find_for_the_whole_wiki(self):
        path = self.root / 'src/recovery.py'
        path.write_text(path.read_text(encoding='utf-8').replace('retry_delay', 'retry_backoff'), encoding='utf-8', newline='\n')
        code, output = self.cli('find', 'heartbeat wire format', '--json')
        self.assertEqual(code, 1, output)
        self.assertEqual(json.loads(output)['reason'], 'invalid_wiki')

    def assert_invalid_calls(self, **declaration):
        with self.assertRaises(wiki.Invalid) as raised:
            wiki.resolve_route(self.root, self.retry_call(**declaration), 2)
        self.assertNotIsInstance(raised.exception, wiki.SourceUnavailable)

    def test_call_edge_ids_must_be_in_that_diagrams_source_ids(self):
        # `caller` is a located Python symbol of the route, but this diagram no longer lists it.
        self.assert_invalid_calls(source_ids=['handler', 'delay'], **{'from': 'caller', 'to': 'handler'})

    def test_call_edge_ids_must_be_python_symbol_sources(self):
        # `limit` is listed by the diagram, but it is a needle source with no definition to inspect.
        self.assert_invalid_calls(source_ids=['handler', 'delay', 'limit'], **{'from': 'handler', 'to': 'limit'})

    def test_malformed_call_edge_declarations_are_invalid(self):
        valid = {'from': 'handler', 'to': 'delay'}
        for calls in [[], {}, 'handler->delay', [None], [{'from': 'handler'}],
                      [{'from': 'handler', 'to': 'handler'}],
                      [{'from': ['handler'], 'to': 'delay'}],
                      [dict(valid, line=1)], [dict(valid, label='retry')],
                      [valid, {'from': 'handler', 'to': 'missing'}]]:
            with self.subTest(calls=calls):
                self.assert_invalid_calls(calls=calls)

    def test_every_declared_call_edge_is_checked(self):
        row = self.retry_call(calls=[{'from': 'handler', 'to': 'delay'}, {'from': 'delay', 'to': 'handler'}])
        resolved = wiki.resolve_route(self.root, row, 2)
        calls = next(item for item in resolved['diagrams'] if 'calls' in item)['calls']
        self.assertEqual([item['status'] for item in calls], ['resolved', 'unresolved'])
        self.assertIn('retry_delay -> next_action', calls[1]['detail'])

    def test_call_edge_from_another_file_reports_the_callers_file(self):
        self.assertEqual(self.resolved_retry_call(self.retry_call(**{'from': 'caller', 'to': 'handler'})),
                         {'from': 'caller', 'to': 'handler', 'status': 'resolved',
                          'path': 'tests/test_engineering_contracts.py', 'line': 26})

    def test_call_site_is_the_first_of_several_calls(self):
        row = self.retry_call()
        self.edit_recovery("    return TRANSITIONS.get((state, event), (state, 'ignored'))",
                           "    retry_delay(attempt)\n    return TRANSITIONS.get((state, event), (state, 'ignored'))")
        self.assertEqual(self.resolved_retry_call(row)['line'], 26)

    def test_call_site_line_is_where_a_wrapped_call_names_the_callee(self):
        row = self.retry_call()
        self.edit_recovery("event == 'retry' and retry_delay(attempt) is None",
                           "event == 'retry' and (sys.modules[__name__]\n            .retry_delay(attempt)) is None")
        self.assertEqual(self.resolved_retry_call(row)['line'], 27)

    def test_method_callee_matches_an_attribute_call_by_its_last_name(self):
        row = self.retry_call(**{'from': 'handler', 'to': 'method'})
        row['sources'].append({'id': 'method', 'role': 'contract', 'path': 'src/recovery.py',
                               'reason': 'Synthetic method callee', 'symbol': 'Policy.delay'})
        next(item for item in row['diagrams'] if 'calls' in item)['source_ids'].append('method')
        path = self.root / 'src/recovery.py'
        path.write_text(path.read_text(encoding='utf-8') +
                        '\n\nclass Policy:\n    def delay(self, attempt):\n        return retry_delay(attempt)\n',
                        encoding='utf-8', newline='\n')
        self.edit_recovery("event == 'retry' and retry_delay(attempt) is None",
                           "event == 'retry' and Policy().delay(attempt) is None")
        self.assertEqual(self.resolved_retry_call(row)['line'], 26)

    def test_callee_name_shared_by_another_definition_is_refused_as_ambiguous(self):
        row = self.retry_call()
        path = self.root / 'src/recovery.py'
        path.write_text(path.read_text(encoding='utf-8') +
                        '\n\nclass Other:\n    def retry_delay(self, attempt):\n        return attempt\n',
                        encoding='utf-8', newline='\n')
        with self.assertRaises(wiki.Invalid) as raised:
            wiki.resolve_route(self.root, row, 2)
        self.assertNotIsInstance(raised.exception, wiki.SourceUnavailable)
        self.assertIn('Other.retry_delay', str(raised.exception))

    def test_caller_definition_gone_at_edge_resolution_is_an_unresolved_source(self):
        row = self.retry_call()
        diagram = next(item for item in row['diagrams'] if 'calls' in item)
        locations = [dict(item, symbol='removed_handler') if item['id'] == 'handler' else item
                     for item in wiki.resolve_route(self.root, row, 2)['locations']]
        with self.assertRaises(wiki.SourceUnavailable):
            wiki.resolve_diagram_calls(self.root, diagram, locations)

    def test_routes_without_call_edges_resolve_their_diagrams_unchanged(self):
        for row in self.manifest['routes']:
            for diagram in row.get('diagrams', []):
                diagram.pop('calls', None)
            resolved = wiki.resolve_route(self.root, row, 2)
            with self.subTest(route=row['id']):
                self.assertEqual('diagrams' in resolved, 'diagrams' in row)
                self.assertEqual(resolved.get('diagrams'), row.get('diagrams'))

    def test_only_a_call_in_the_callers_body_satisfies_the_edge(self):
        removed = ("event == 'retry' and retry_delay(attempt) is None", "event == 'retry' and attempt >= MAX_RETRIES")
        for label, old, new in [
                ('reference without a call', removed[1], removed[1] + ' and retry_delay'),
                ('default argument', 'def next_action(state, event, attempt=0):',
                 'def next_action(state, event, attempt=0, first=retry_delay(0)):'),
                ('decorator', 'def next_action(', 'def keep(value):\n    return lambda function: function\n\n\n'
                                                  '@keep(retry_delay(0))\ndef next_action(')]:
            with self.subTest(label):
                self.setUp()
                row = self.retry_call()
                self.edit_recovery(*removed)
                self.edit_recovery(old, new)
                self.assertEqual(self.resolved_retry_call(row)['status'], 'unresolved')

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
        self.assertIn('not semantic', report['scope'])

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
                             '--root', str(self.root), '--changed-file', 'src/service.py', '--diagram-limit', '1'],
                            capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(cp.returncode, 0, cp.stderr)
        review = json.loads(cp.stdout)['diagram_review']
        self.assertEqual(len(review['candidates']), 1)
        self.assertTrue(review['truncated'])
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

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

    def test_a_declared_diagram_section_is_not_suggested_twice(self):
        declared = self.manifest['routes'][0]['diagrams'][0]['path']
        name, _, fragment = declared.partition('#')
        page = self.root / name
        page.write_text(page.read_text(encoding='utf-8').replace('```mermaid\n', '```mermaid\n%% service.py\n'),
                        encoding='utf-8')
        _, rows = self.native('src/service.py')
        self.assertNotIn(declared, [item['path'] for item in rows])

    def test_an_oversized_page_is_skipped_and_counted(self):
        self.page.write_text('# Big\n```mermaid\nflowchart LR\n  A["service.py"]\n```\n' + 'x' * (1024 * 1024),
                             encoding='utf-8')
        report, rows = self.native('src/service.py')
        self.assertEqual(rows, [])
        self.assertEqual(report['undeclared_pages_skipped'], 1)

    def test_the_review_is_deterministic_and_reads_only(self):
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        first, _ = self.native('src/service.py', 'src/recovery.py')
        second, _ = self.native('src/recovery.py', 'src/service.py')
        self.assertEqual(first, second)
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
