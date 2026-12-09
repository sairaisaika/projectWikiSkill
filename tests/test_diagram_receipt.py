"""Opt-in review receipts on declared diagrams, using real temporary Git on the public fixture."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki_diagram_receipt', REPO / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

STATE = 'docs/wiki/engineering-contracts.md#recovery-state'
SEQUENCE = 'docs/wiki/engineering-contracts.md#recovery-sequence'
FLOW = 'docs/wiki/project-views.md#flow'
PAGE = 'docs/wiki/engineering-contracts.md'
MOVED = [('def next_action(', 'def _exhausted(attempt):\n    return retry_delay(attempt) is None\n\n\ndef next_action('),
         ("event == 'retry' and retry_delay(attempt) is None", "event == 'retry' and _exhausted(attempt)")]


class DiagramReceiptTests(unittest.TestCase):
    """The head tree changed `retry_delay`; the state diagram that cites it has opted in to review."""

    def setUp(self):
        try:
            capability = subprocess.run(['git', '--no-lazy-fetch', '--version'], capture_output=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            self.skipTest('Receipt tests require Git 2.45+ with --no-lazy-fetch support')
        if capability.returncode:
            self.skipTest('Receipt tests require Git 2.45+ with --no-lazy-fetch support')
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        top = Path(self.temporary.name).resolve()
        self.base, self.head = top / 'base', top / 'head'
        for root in (self.base, self.head):
            shutil.copytree(REPO / 'evals/fixture-project', root, ignore=shutil.ignore_patterns('__pycache__'))
        self.edit('src/recovery.py', 'return None if attempt >= MAX_RETRIES else', 'return None if attempt >= 5 else')
        self.opt_in(STATE)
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

    def edit(self, name, old, new):
        path = self.head / name
        content = path.read_text(encoding='utf-8')
        self.assertIn(old, content)
        path.write_text(content.replace(old, new, 1), encoding='utf-8', newline='\n')

    def manifest(self):
        return json.loads((self.head / 'docs/wiki/routes.json').read_text(encoding='utf-8'))

    def save(self, manifest):
        (self.head / 'docs/wiki/routes.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')

    def diagram(self, manifest, path):
        row = next(row for row in manifest['routes'] if row['id'] == 'recovery')
        return next(item for item in row['diagrams'] if item['path'] == path)

    def opt_in(self, path):
        manifest = self.manifest()
        self.diagram(manifest, path)['review'] = {}
        self.save(manifest)

    def record(self, path=STATE, revision=None):
        return self.call('review', 'recovery', '--diagram', path, '--revision', revision or self.git('rev-parse', 'HEAD').strip())

    def listed(self):
        """Diagrams the base comparison still names after the head index is rebuilt."""
        self.assertEqual(self.call('build')[0], 0)
        compared = self.call('check', '--base-root', str(self.base))[1]['base_comparison']
        return sorted(row['diagram'] for row in compared['diagrams_to_review'])

    def reviews(self):
        self.assertEqual(self.call('build')[0], 0)
        code, report = self.call('check', '--reviews')
        return code, report

    def state_review(self):
        code, report = self.reviews()
        records = [item for item in report['diagram_reviews']['diagrams'] if item['diagram'] == STATE]
        self.assertEqual(len(records), 1, report)
        return code, records[0]

    def test_an_opted_in_diagram_without_a_recorded_review_is_still_listed(self):
        self.assertEqual(self.listed(), [SEQUENCE, STATE])

    def test_a_current_receipt_acknowledges_the_changed_symbol_for_that_diagram_only(self):
        code, result = self.record()
        self.assertEqual(code, 0, result)
        self.assertEqual(result['recorded'], {'route_id': 'recovery', 'diagram': STATE, 'revision': self.git('rev-parse', 'HEAD').strip()})
        baseline = self.diagram(self.manifest(), STATE)['review']['baseline']
        self.assertEqual([target['key'] for target in baseline['targets']], ['diagram', 'source:handler', 'source:delay'])
        self.assertNotIn('statement_sha256', baseline)
        self.assertEqual(self.listed(), [SEQUENCE])

    def test_a_receipt_recorded_before_a_further_source_change_no_longer_acknowledges_it(self):
        self.assertEqual(self.record()[0], 0)
        self.edit('src/recovery.py', 'attempt >= 5 else', 'attempt >= 6 else')
        self.assertEqual(self.listed(), [SEQUENCE, STATE])
        code, record = self.state_review()
        self.assertEqual((code, record['status'], record['reasons']), (1, 'needs_review', ['source:delay changed']))

    def test_check_reviews_fails_until_the_opted_in_diagram_has_a_current_receipt(self):
        code, report = self.reviews()
        self.assertEqual(code, 1, report)
        self.assertFalse(report['diagram_reviews']['ready'])
        self.assertEqual([(item['diagram'], item['status'], item['diagnostics'][0]['code'])
                          for item in report['diagram_reviews']['diagrams']], [(STATE, 'needs_review', 'review_not_recorded')])
        self.assertEqual(self.record()[0], 0)
        code, report = self.reviews()
        self.assertEqual(code, 0, report)
        self.assertTrue(report['diagram_reviews']['ready'])
        self.assertEqual(report['diagram_reviews']['diagrams'][0]['status'], 'reviewed')

    def test_plain_check_does_not_read_diagram_receipts(self):
        self.assertEqual(self.call('build')[0], 0)
        code, report = self.call('check')
        self.assertEqual(code, 0, report)
        self.assertNotIn('diagram_reviews', report)

    def test_a_diagram_that_needs_review_leaves_find_open(self):
        self.assertEqual(self.call('build')[0], 0)
        self.assertEqual(self.call('check', '--reviews')[0], 1)
        code, found = self.call('find', 'retry bound', '--json')
        self.assertEqual(code, 0, found)
        self.assertTrue(found['determinable'])
        self.assertEqual(found['owner']['route_id'], 'recovery')
        self.assertEqual([item['status'] for item in found['diagram_reviews']['diagrams']], ['needs_review'])
        code, shown = self.text('find', 'retry bound')
        self.assertEqual(code, 0, shown)
        self.assertTrue(shown.startswith('OWNER recovery:'), shown)
        self.assertNotIn('NOT DETERMINABLE', shown)

    def test_check_reviews_covers_opted_in_diagrams_of_every_route_and_find_only_its_own(self):
        manifest = self.manifest()
        row = next(row for row in manifest['routes'] if row['id'] == 'public-api')
        next(item for item in row['diagrams'] if item['path'] == FLOW)['review'] = {}
        self.save(manifest)
        revision = self.commit()
        code, report = self.reviews()
        self.assertEqual(code, 1, report)
        self.assertEqual(sorted((item['route_id'], item['diagram'], item['status']) for item in report['diagram_reviews']['diagrams']),
                         [('public-api', FLOW, 'needs_review'), ('recovery', STATE, 'needs_review')])
        self.assertEqual(self.record(revision=revision)[0], 0)
        code, report = self.reviews()
        self.assertEqual(code, 1, report)
        self.assertEqual({item['diagram']: item['status'] for item in report['diagram_reviews']['diagrams']},
                         {FLOW: 'needs_review', STATE: 'reviewed'})
        self.assertEqual(self.call('review', 'public-api', '--diagram', FLOW, '--revision', revision)[0], 0)
        code, report = self.reviews()
        self.assertEqual(code, 0, report)
        found = self.call('find', 'retry bound', '--json')[1]
        self.assertEqual([item['diagram'] for item in found['diagram_reviews']['diagrams']], [STATE])

    def text(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.head)])
        return code, output.getvalue()

    def test_status_reports_opted_in_diagrams_only_and_stays_open_while_one_needs_review(self):
        self.assertEqual(self.call('build')[0], 0)
        code, status = self.call('status')
        self.assertEqual((code, status['find_gate']), (0, 'open'), status)
        self.assertEqual([(item['diagram'], item['status']) for item in status['diagram_reviews']['diagrams']],
                         [(STATE, 'needs_review')])
        self.assertEqual(self.record()[0], 0)
        self.assertEqual(self.call('build')[0], 0)
        code, status = self.call('status')
        self.assertEqual((code, status['diagram_reviews']['diagrams'][0]['status']), (0, 'reviewed'), status)
        manifest = self.manifest()
        del self.diagram(manifest, STATE)['review']
        self.save(manifest)
        self.assertEqual(self.call('build')[0], 0)
        code, status = self.call('status')
        self.assertEqual(code, 0, status)
        self.assertNotIn('diagram_reviews', status)

    def test_find_shows_the_review_state_of_the_owning_routes_diagrams_only(self):
        self.assertEqual(self.call('build')[0], 0)
        code, found = self.call('find', 'retry bound', '--json')
        self.assertEqual(code, 0, found)
        self.assertEqual([(item['diagram'], item['status']) for item in found['diagram_reviews']['diagrams']],
                         [(STATE, 'needs_review')])
        code, shown = self.text('find', 'retry bound')
        self.assertEqual(code, 0, shown)
        self.assertIn('  diagram review: ' + STATE + ' needs_review', shown)
        self.assertIn('--diagram "' + STATE + '"', shown)
        code, other = self.call('find', 'heartbeat wire format', '--json')
        self.assertEqual(code, 0, other)
        self.assertNotIn('diagram_reviews', other)
        self.assertEqual(self.record()[0], 0)
        self.assertEqual(self.call('build')[0], 0)
        self.assertIn('  diagram review: ' + STATE + ' reviewed', self.text('find', 'retry bound')[1])

    def test_context_names_a_diagram_that_needs_review_without_becoming_partial(self):
        self.assertEqual(self.call('build')[0], 0)
        code, shown = self.text('context', 'retry bound')
        self.assertEqual(code, 0, shown)
        self.assertIn('CONTEXT CURRENT:', shown)
        self.assertNotIn('CONTEXT PARTIAL', shown)
        self.assertIn('DIAGRAM REVIEW REQUIRED: recovery / ' + STATE, shown)
        self.assertIn('check --reviews', shown)
        code, by_file = self.text('context', '--file', 'src/recovery.py')
        self.assertEqual(code, 0, by_file)
        self.assertIn('DIAGRAM REVIEW REQUIRED: recovery / ' + STATE, by_file)
        self.assertEqual(self.record()[0], 0)
        self.assertEqual(self.call('build')[0], 0)
        self.assertNotIn('DIAGRAM REVIEW REQUIRED', self.text('context', 'retry bound')[1])

    def test_prose_around_the_diagram_can_change_without_staling_the_receipt(self):
        self.assertEqual(self.record()[0], 0)
        self.edit(PAGE, 'This projection omits the 19 ignored pairs;', 'This projection leaves out the 19 ignored pairs;')
        code, record = self.state_review()
        self.assertEqual((code, record['status']), (0, 'reviewed'))

    def test_an_edited_mermaid_block_stales_the_receipt(self):
        self.assertEqual(self.record()[0], 0)
        self.edit(PAGE, '  running --> done: ok / commit\n', '  running --> done: ok / commit_result\n')
        code, record = self.state_review()
        self.assertEqual((code, record['status'], record['reasons']), (1, 'needs_review', ['diagram changed']))

    def test_another_diagram_in_the_same_page_can_change_without_staling_the_receipt(self):
        self.assertEqual(self.record()[0], 0)
        self.edit(PAGE, '  participant Caller\n', '  participant Caller as Client\n')
        code, record = self.state_review()
        self.assertEqual((code, record['status']), (0, 'reviewed'))

    def test_a_diagram_without_cited_sources_cannot_record_a_receipt(self):
        manifest = self.manifest()
        del self.diagram(manifest, STATE)['source_ids']
        self.save(manifest)
        revision = self.commit()
        code, result = self.record(revision=revision)
        self.assertEqual(code, 1, result)
        self.assertIn('source_ids', result['error'])
        self.assertNotIn('baseline', self.diagram(self.manifest(), STATE)['review'])

    def test_an_opted_in_diagram_without_cited_sources_is_reported_and_never_reviewed(self):
        manifest = self.manifest()
        del self.diagram(manifest, STATE)['source_ids']
        self.save(manifest)
        self.commit()
        code, record = self.state_review()
        self.assertEqual((code, record['status'], record['diagnostics'][0]['code']),
                         (1, 'needs_review', 'current_evidence_unavailable'))
        self.assertIn('source_ids', record['reasons'][0])
        self.assertEqual(self.listed(), [SEQUENCE, STATE])

    def test_a_section_without_a_closed_mermaid_block_cannot_record_a_receipt(self):
        self.edit(PAGE, '```mermaid\nstateDiagram-v2', '```text\nstateDiagram-v2')
        revision = self.commit()
        code, result = self.record(revision=revision)
        self.assertEqual(code, 1, result)
        self.assertIn('closed nonempty Mermaid block', result['error'])
        self.assertNotIn('baseline', self.diagram(self.manifest(), STATE)['review'])

    def test_a_recorded_block_that_is_no_longer_mermaid_needs_review(self):
        self.assertEqual(self.record()[0], 0)
        self.edit(PAGE, '```mermaid\nstateDiagram-v2', '```text\nstateDiagram-v2')
        code, record = self.state_review()
        self.assertEqual((code, record['status'], record['diagnostics'][0]['code']),
                         (1, 'needs_review', 'current_evidence_unavailable'))

    def test_a_diagram_declared_on_a_whole_page_binds_every_mermaid_block_on_it(self):
        manifest = self.manifest()
        self.diagram(manifest, STATE)['path'] = PAGE
        self.save(manifest)
        revision = self.commit()
        code, result = self.call('review', 'recovery', '--diagram', PAGE, '--revision', revision)
        self.assertEqual(code, 0, result)
        target = self.diagram(self.manifest(), PAGE)['review']['baseline']['targets'][0]
        self.assertEqual((target['key'], target['kind'], target['selector']), ('diagram', 'diagram', ''))
        self.edit(PAGE, 'This projection omits the 19 ignored pairs;', 'This projection leaves out the 19 ignored pairs;')
        self.assertEqual(self.reviews()[1]['diagram_reviews']['diagrams'][0]['status'], 'reviewed')
        self.edit(PAGE, '  participant Caller\n', '  participant Caller as Client\n')
        record = self.reviews()[1]['diagram_reviews']['diagrams'][0]
        self.assertEqual((record['status'], record['reasons']), ('needs_review', ['diagram changed']))

    def test_a_receipt_whose_commit_is_not_available_needs_review(self):
        self.assertEqual(self.record()[0], 0)
        manifest = self.manifest()
        self.diagram(manifest, STATE)['review']['baseline']['revision'] = 'a' * 40
        self.save(manifest)
        code, record = self.state_review()
        self.assertEqual((code, record['status'], record['diagnostics'][0]['code']),
                         (1, 'needs_review', 'review_history_unavailable'))
        self.assertEqual(self.listed(), [SEQUENCE, STATE])

    def test_a_diagram_that_did_not_opt_in_cannot_record_a_receipt(self):
        code, result = self.record(SEQUENCE)
        self.assertEqual(code, 1, result)
        self.assertIn('opt in', result['error'])
        self.assertNotIn('review', self.diagram(self.manifest(), SEQUENCE))

    def test_two_declarations_of_one_diagram_path_cannot_record_a_receipt(self):
        manifest = self.manifest()
        row = next(row for row in manifest['routes'] if row['id'] == 'recovery')
        row['diagrams'].append(dict(self.diagram(manifest, STATE)))
        self.save(manifest)
        revision = self.commit()
        code, result = self.record(revision=revision)
        self.assertEqual(code, 1, result)
        self.assertIn('resolve uniquely', result['error'])

    def test_an_unresolved_call_edge_blocks_the_receipt(self):
        self.opt_in(SEQUENCE)
        for old, new in MOVED:
            self.edit('src/recovery.py', old, new)
        revision = self.commit()
        code, result = self.record(SEQUENCE, revision)
        self.assertEqual(code, 1, result)
        self.assertIn('call edge', result['error'])
        self.assertNotIn('baseline', self.diagram(self.manifest(), SEQUENCE)['review'])

    def test_a_resolved_call_edge_does_not_block_the_receipt(self):
        self.opt_in(SEQUENCE)
        revision = self.commit()
        self.assertEqual(self.record(SEQUENCE, revision)[0], 0)
        self.assertEqual(self.record(STATE, revision)[0], 0)
        self.assertEqual(self.listed(), [])

    def test_the_receipt_needs_the_opted_in_diagram_and_its_evidence_in_the_named_commit(self):
        first = self.git('rev-parse', 'HEAD').strip()
        self.opt_in(SEQUENCE)
        code, result = self.record(SEQUENCE, first)
        self.assertEqual(code, 1, result)
        self.assertIn('Commit', result['error'])
        self.edit('src/recovery.py', 'attempt >= 5 else', 'attempt >= 6 else')
        code, result = self.record(STATE, first)
        self.assertEqual(code, 1, result)
        self.assertIn('Commit', result['error'])

    def test_a_binding_changed_after_the_named_commit_cannot_be_recorded_under_it(self):
        manifest = self.manifest()
        self.diagram(manifest, STATE)['source_ids'].append('caller')
        self.save(manifest)
        code, result = self.record()
        self.assertEqual(code, 1, result)
        self.assertIn('Commit the reviewed rule or diagram and its selected bindings', result['error'])
        self.assertNotIn('baseline', self.diagram(self.manifest(), STATE)['review'])

    def test_a_tampered_receipt_is_invalid_and_does_not_acknowledge(self):
        self.assertEqual(self.record()[0], 0)
        manifest = self.manifest()
        target = self.diagram(manifest, STATE)['review']['baseline']['targets'][1]
        target['sha256'] = '0' * 64
        self.save(manifest)
        code, record = self.state_review()
        self.assertEqual((code, record['status'], record['diagnostics'][0]['code']), (1, 'needs_review', 'review_receipt_invalid'))
        self.assertEqual(self.listed(), [SEQUENCE, STATE])

    def test_a_source_added_to_the_diagram_after_the_receipt_needs_review(self):
        self.assertEqual(self.record()[0], 0)
        manifest = self.manifest()
        self.diagram(manifest, STATE)['source_ids'].append('caller')
        self.save(manifest)
        code, record = self.state_review()
        self.assertEqual((code, record['status']), (1, 'needs_review'))
        self.assertIn('Review evidence selection changed or is ambiguous', record['reasons'])

    def test_review_needs_exactly_one_of_a_rule_and_a_diagram(self):
        revision = self.git('rev-parse', 'HEAD').strip()
        for arguments in (['review', 'recovery', '--revision', revision],
                          ['review', 'recovery', 'bounded-retry', '--diagram', STATE, '--revision', revision]):
            code, result = self.call(*arguments)
            self.assertEqual(code, 1, result)
            self.assertIn('exactly one', result['error'])

    def test_unknown_review_keys_on_a_diagram_are_refused(self):
        manifest = self.manifest()
        self.diagram(manifest, STATE)['review'] = {'section': STATE}
        self.save(manifest)
        revision = self.commit()
        code, result = self.record(revision=revision)
        self.assertEqual(code, 1, result)
        self.assertIn('Diagram review', result['error'])


if __name__ == '__main__':
    unittest.main()
