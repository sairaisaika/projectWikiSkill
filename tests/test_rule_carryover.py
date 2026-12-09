"""A rebuilt index does not review a rule: name the statements carried over a changed bound source."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import unittest.mock

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki_carryover', REPO / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

RETRY = {'route_id': 'recovery', 'rule_id': 'bounded-retry', 'changed_sources': ['src/recovery.py'],
         'review_opted_in': False}
RETRY_LINE = 'recovery / bounded-retry (bound source changed: src/recovery.py)'


class RuleCarryoverTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = (Path(self.temporary.name) / 'project').resolve()
        shutil.copytree(REPO / 'evals/fixture-project', self.root, ignore=shutil.ignore_patterns('__pycache__'))

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.root)])
        return code, output.getvalue()

    def call_json(self, *args):
        code, output = self.call(*args)
        return code, json.loads(output)

    def edit(self, name, old, new):
        path = self.root / name
        content = path.read_text(encoding='utf-8')
        self.assertIn(old, content)
        path.write_text(content.replace(old, new, 1), encoding='utf-8', newline='\n')

    def exhaust_at_five(self):
        """The rule says attempt 2 is exhausted; the bound policy now exhausts at 5."""
        self.edit('src/recovery.py', 'return None if attempt >= MAX_RETRIES else', 'return None if attempt >= 5 else')

    def test_stale_find_names_the_rule_whose_bound_source_changed(self):
        self.exhaust_at_five()
        code, result = self.call_json('find', 'retry bound', '--json')
        self.assertEqual((code, result['reason']), (1, 'stale_index'))
        self.assertEqual(result['rules_to_review'], [RETRY])
        self.assertIn('  rule to review: ' + RETRY_LINE, self.call('find', 'retry bound')[1])

    def test_stale_check_and_context_name_the_same_rule(self):
        self.exhaust_at_five()
        code, report = self.call_json('check')
        self.assertEqual((code, report['snapshot_stale']), (1, True))
        self.assertEqual(report['rules_to_review'], [RETRY])
        code, output = self.call('context', 'retry bound')
        self.assertEqual(code, 1)
        self.assertIn('CONTEXT UNAVAILABLE (stale_index)', output)
        self.assertIn('STATEMENT TO REVIEW: ' + RETRY_LINE, output)

    def test_build_reports_the_statements_it_carried_over_once(self):
        self.exhaust_at_five()
        code, built = self.call_json('build')
        self.assertEqual(code, 0)
        self.assertEqual(built['rules_to_review'], [RETRY])
        self.assertIn('does not review', built['rules_to_review_note'])
        code, again = self.call_json('build')
        self.assertEqual(code, 0)
        self.assertNotIn('rules_to_review', again)
        self.assertNotIn('rules_to_review_note', again)

    def test_a_statement_revised_with_its_source_is_not_listed_as_carried_over(self):
        self.exhaust_at_five()
        self.edit('docs/wiki/routes.json', 'At attempt 2, a backoff retry becomes failed/exhausted',
                  'At attempt 5, a backoff retry becomes failed/exhausted')
        code, result = self.call_json('find', 'retry bound', '--json')
        self.assertEqual((code, result['reason']), (1, 'stale_index'))
        self.assertNotIn('rules_to_review', result)
        self.assertNotIn('rules_to_review', self.call_json('build')[1])

    def test_a_change_to_an_unbound_source_names_no_rule(self):
        # src/ports.py is a located source of two routes, but no rule lists it in source_ids.
        path = self.root / 'src/ports.py'
        path.write_text(path.read_text(encoding='utf-8') + '\n# note\n', encoding='utf-8', newline='\n')
        code, result = self.call_json('find', 'retry bound', '--json')
        self.assertEqual((code, result['reason']), (1, 'stale_index'))
        self.assertNotIn('rules_to_review', result)

    def test_a_missing_or_unreadable_recorded_index_keeps_the_plain_refusal(self):
        self.exhaust_at_five()
        index = self.root / 'docs/wiki/route-index.json'
        for content in ['{not json', '[]', '{"routes": [{"id": "recovery", "rules": "x", "locations": 3}]}', None]:
            with self.subTest(content=content):
                index.unlink() if content is None else index.write_text(content, encoding='utf-8')
                code, result = self.call_json('find', 'retry bound', '--json')
                self.assertEqual((code, result['reason']), (1, 'stale_index'))
                self.assertNotIn('rules_to_review', result)
        self.assertEqual(self.call_json('build')[0], 0)

    def test_an_opted_in_rule_is_marked_so_the_reader_knows_a_receipt_exists(self):
        self.edit('docs/wiki/routes.json', '"id": "bounded-retry",',
                  '"id": "bounded-retry",\n          "review": {"section": "docs/wiki/engineering-contracts.md#recovery"},')
        self.assertEqual(self.call_json('build')[0], 0)
        self.exhaust_at_five()
        self.assertEqual(self.call_json('check')[1]['rules_to_review'], [dict(RETRY, review_opted_in=True)])

    def test_find_says_how_many_rules_have_no_recorded_review(self):
        code, result = self.call_json('find', 'retry bound', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(result['rule_reviews'], {'declared': 1, 'opted_in': 0})
        text = self.call('find', 'retry bound')[1]
        self.assertIn('  rule review: not recorded for 1 of 1 rules', text)
        self.assertIn('rebuilt index does not review', text)

    def test_after_the_rebuild_find_still_says_the_rule_has_no_recorded_review(self):
        self.exhaust_at_five()
        self.assertEqual(self.call_json('build')[0], 0)
        code, output = self.call('find', 'retry bound')
        self.assertEqual(code, 0)
        self.assertIn('  rule: At attempt 2, a backoff retry becomes failed/exhausted', output)
        self.assertIn('  rule review: not recorded for 1 of 1 rules', output)

    def test_a_proposed_rule_with_no_cited_source_is_not_counted_as_unreviewed(self):
        code, result = self.call_json('find', 'storage inventory', '--json')
        self.assertEqual((code, result['owner']['route_id']), (0, 'storage-maintenance'))
        self.assertNotIn('rule_reviews', result)
        code, output = self.call('find', 'storage inventory')
        self.assertEqual(code, 0)
        self.assertTrue(output.startswith('OWNER storage-maintenance:'), output)
        self.assertNotIn('rule review:', output)

    def forget_recorded_hashes(self):
        """Make the recorded index say every located source had other bytes."""
        index = self.root / 'docs/wiki/route-index.json'
        recorded = json.loads(index.read_text(encoding='utf-8'))
        for row in recorded['routes']:
            for item in row['locations']:
                item['sha256'] = '0' * 64
        index.write_text(json.dumps(recorded), encoding='utf-8')

    def test_every_carried_rule_and_every_changed_file_is_listed(self):
        self.forget_recorded_hashes()
        manifest = json.loads((self.root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        expected = {(row['id'], rule['id']): sorted({item['path'] for item in row['sources'] if item['id'] in rule['source_ids']})
                    for row in manifest['routes'] for rule in row.get('rules', []) if rule.get('source_ids')}
        self.assertTrue(any(len(paths) > 1 for paths in expected.values()))
        report = self.call_json('check')[1]
        self.assertEqual({(row['route_id'], row['rule_id']): row['changed_sources'] for row in report['rules_to_review']}, expected)
        self.assertIn('does not review', report['rules_to_review_note'])

    def test_stale_context_with_many_rules_still_fits_one_page(self):
        self.forget_recorded_hashes()
        for args in [('context', 'retry bound'), ('context', '--file', 'src/recovery.py')]:
            with self.subTest(args=args):
                code, output = self.call(*args)
                self.assertEqual(code, 1)
                self.assertIn('STATEMENT TO REVIEW: ' + RETRY_LINE, output)
                self.assertIn('NEXT READ:', output)
                self.assertNotIn('PARTIAL', output)

    def test_a_file_request_names_only_rules_whose_requested_file_changed(self):
        # failure-not-empty cites both files; only src/service.py changes here.
        path = self.root / 'src/service.py'
        path.write_text(path.read_text(encoding='utf-8') + '\n# changed\n', encoding='utf-8', newline='\n')
        line = 'STATEMENT TO REVIEW: public-api / failure-not-empty (bound source changed: src/service.py)'
        self.assertIn(line, self.call('context', '--file', 'src/service.py')[1])
        self.assertIn(line, self.call('context', 'client failures')[1])
        other = self.call('context', '--file', 'src/client.py')[1]
        self.assertIn('(stale_index)', other)
        self.assertNotIn('STATEMENT TO REVIEW', other)
        self.assertNotIn('src/service.py', other)

    def test_a_missing_markdown_index_does_not_hide_the_list(self):
        self.exhaust_at_five()
        (self.root / 'docs/wiki/route-index.md').unlink()
        self.assertEqual(self.call_json('find', 'retry bound', '--json')[1]['rules_to_review'], [RETRY])
        self.assertEqual(self.call_json('build')[1]['rules_to_review'], [RETRY])

    @staticmethod
    def projection(sha='a', statement='S', path='x.py', source='s', other=None):
        other = other or {'id': 'two', 'locations': [{'id': 's', 'path': 'y.py', 'sha256': 'b'}],
                          'rules': [{'id': 'r', 'statement': 'T', 'source_ids': ['s']}]}
        return {'routes': [{'id': 'one', 'locations': [{'id': source, 'path': path, 'sha256': sha}],
                            'rules': [{'id': 'r', 'statement': statement, 'source_ids': [source]}]}, other]}

    def test_rules_are_compared_inside_their_own_route(self):
        rows = wiki.carried_over_rules(self.projection(sha='old'), self.projection())
        self.assertEqual(rows, [{'route_id': 'one', 'rule_id': 'r', 'changed_sources': ['x.py'], 'review_opted_in': False}])

    def test_same_bytes_at_a_new_path_and_a_newly_cited_source_are_not_changes(self):
        self.assertEqual(wiki.carried_over_rules(self.projection(path='old/x.py'), self.projection()), [])
        self.assertEqual(wiki.carried_over_rules(self.projection(sha='old', source='was'), self.projection()), [])

    def test_one_unreadable_recorded_route_does_not_hide_another_routes_rule(self):
        broken = {'id': 'two', 'locations': 3, 'rules': 'x'}
        rows = wiki.carried_over_rules(self.projection(sha='old', other=broken), self.projection())
        self.assertEqual([row['route_id'] for row in rows], ['one'])

    def test_an_unusable_recorded_index_yields_no_rows(self):
        for recorded in [None, {}, [], 'x', {'routes': 3}, {'routes': [3]}]:
            with self.subTest(recorded=recorded):
                self.assertEqual(wiki.carried_over_rules(recorded, self.projection()), [])

    def test_a_recorded_route_with_duplicate_ids_is_skipped_not_guessed(self):
        # Without the skip, whichever duplicate comes last would decide: a differing last
        # entry would list the rule and a matching one would hide it. Both orders are skipped.
        self.assertEqual(len(wiki.carried_over_rules(self.projection(sha='old'), self.projection())), 1)
        for field, extra, position in [('locations', {'id': 's', 'path': 'x.py', 'sha256': 'a'}, 'last'),
                                       ('locations', {'id': 's', 'path': 'x.py', 'sha256': 'a'}, 'first'),
                                       ('rules', {'id': 'r', 'statement': 'S', 'source_ids': ['s']}, 'last'),
                                       ('rules', {'id': 'r', 'statement': 'S', 'source_ids': ['s']}, 'first')]:
            with self.subTest(field=field, position=position):
                recorded = self.projection(sha='old')
                records = recorded['routes'][0][field]
                records.append(extra) if position == 'last' else records.insert(0, extra)
                self.assertEqual(wiki.carried_over_rules(recorded, self.projection()), [])

    def test_a_build_that_fails_while_writing_keeps_the_list_for_the_retry(self):
        self.exhaust_at_five()
        original = Path.write_text
        for failing in ['route-index.md', 'route-index.json']:
            with self.subTest(failing=failing):
                def write_text(path, *args, **kwargs):
                    if path.name == failing:
                        raise OSError('disk full')
                    return original(path, *args, **kwargs)
                with unittest.mock.patch.object(Path, 'write_text', write_text):
                    code, report = self.call_json('build')
                self.assertEqual((code, report['valid']), (1, False))
                self.assertEqual(self.call_json('check')[1]['rules_to_review'], [RETRY])
        self.assertEqual(self.call_json('build')[1]['rules_to_review'], [RETRY])

    def test_a_fresh_index_adds_nothing_to_check_build_or_context(self):
        for args in [('check',), ('build',)]:
            code, report = self.call_json(*args)
            self.assertEqual(code, 0)
            self.assertNotIn('rules_to_review', report)
            self.assertNotIn('rules_to_review_note', report)
        code, output = self.call('context', 'retry bound')
        self.assertEqual(code, 0)
        self.assertNotIn('STATEMENT TO REVIEW', output)
        self.assertNotIn('rules_to_review', self.call_json('find', 'retry bound', '--json')[1])

    def test_text_is_bounded_in_rows_paths_and_width(self):
        rows = [{'route_id': f'route-{n}', 'rule_id': 'rule', 'review_opted_in': False,
                 'changed_sources': [f'src/packages/recovery/policies/components/deep/file_{k}.py' for k in range(12)]}
                for n in range(12)]
        lines = wiki.carried_over_text(rows, 'STATEMENT TO REVIEW: ')
        self.assertEqual(len(lines), 11)
        self.assertTrue(all(len(line) <= 240 for line in lines))
        self.assertIn('+10 more', lines[0])
        self.assertIn('2 more rules', lines[-1])
        self.assertEqual(wiki.carried_over_text(rows[:1], '')[0].count('file_'), 2)


if __name__ == '__main__':
    unittest.main()
