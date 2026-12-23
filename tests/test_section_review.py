"""Opt-in review receipts on the public offline fixture, using real temporary Git."""
import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('review_wiki', REPO / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)


class SectionReviewTests(unittest.TestCase):
    def setUp(self):
        try:
            capability = subprocess.run(['git', '--no-lazy-fetch', '--version'], capture_output=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            self.skipTest('Opt-in tests require Git 2.45+ with --no-lazy-fetch support')
        if capability.returncode:
            self.skipTest('Opt-in tests require Git 2.45+ with --no-lazy-fetch support')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = (Path(self.temp.name) / 'fixture').resolve()
        shutil.copytree(REPO / 'evals/fixture-project', self.root, ignore=shutil.ignore_patterns('__pycache__'))
        self.manifest = wiki.load(self.root)
        self.row = self.manifest['routes'][0]
        self.rule = self.row['rules'][0]
        self.rule['review'] = {'section': 'docs/wiki/interfaces.md#public-api'}
        self.save()
        self.git('init', '-q')
        self.git('config', 'user.name', 'Synthetic reviewer')
        self.git('config', 'user.email', 'review@example.invalid')
        self.commit()
        self.initial = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial,
                                   '--repository-url', 'https://example.invalid/public-fixture')[0], 0)
        self.reload()
        self.assertEqual(self.call('build')[0], 0)

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], capture_output=True, text=True, check=True).stdout

    def commit(self):
        self.git('add', '--all')
        self.git('commit', '-qm', 'Synthetic fixture revision')

    def call(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = wiki.main([*args, '--root', str(self.root)])
        return code, json.loads(out.getvalue())

    def save(self):
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(self.manifest), encoding='utf-8')

    def reload(self):
        self.manifest = wiki.load(self.root)
        self.row = self.manifest['routes'][0]
        self.rule = self.row['rules'][0]

    def edit(self, path, before, after):
        p = self.root / path
        data = p.read_text(encoding='utf-8')
        self.assertIn(before, data)
        p.write_text(data.replace(before, after), encoding='utf-8')

    def find(self):
        return self.call('find', 'client failures', '--json')

    def context(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = wiki.main(['context', '--root', str(self.root), *args])
        return code, out.getvalue()

    def test_context_keeps_current_owners_and_labels_pending_review_after_rebuild(self):
        self.assertEqual(self.context('client failures')[0], 0)
        self.edit('src/service.py', "{'ok': False, 'error': 'unavailable'}", "{'ok': True, 'data': []}")
        self.assertIn('stale_index', self.context('client failures')[1])
        self.assertEqual(self.call('build')[0], 0)
        code, task = self.context('client failures')
        self.assertEqual(code, 1)
        self.assertIn('CONTEXT PARTIAL (needs_review)', task)
        self.assertIn('RULE REVIEW REQUIRED: public-api / failure-not-empty', task)
        self.assertIn('docs/wiki/interfaces.md#public-api', task)
        self.assertIn('check --reviews', task)
        self.assertNotIn('RULE failure-not-empty [', task)
        code, files = self.context('--file', 'src/service.py', '--file', 'src/unregistered.py')
        self.assertEqual(code, 1)
        self.assertIn('FILE src/service.py: public-api, project-views', files)
        self.assertIn('FILE src/unregistered.py: UNREGISTERED', files)
        self.assertIn('RULE REVIEW REQUIRED: public-api / failure-not-empty', files)
        self.assertTrue(files.splitlines()[0].endswith(' | FILE OWNER SUMMARY COMPLETE'), files)
        self.edit('src/service.py', "{'ok': True, 'data': []}", "{'ok': False, 'error': 'unavailable'}")
        self.assertEqual(self.call('build')[0], 0)
        self.assertEqual(self.context('client failures')[0], 0)

    def test_context_does_not_read_review_history_for_unselected_routes(self):
        with mock.patch.object(wiki, 'review_git', side_effect=AssertionError('unexpected review Git lookup')):
            code, report = self.context('--file', 'src/heartbeat.py')
        self.assertEqual(code, 0)
        self.assertNotIn('RULE REVIEW REQUIRED', report)

    def test_reviewed_locators_and_non_mutating_reads(self):
        before = (self.root / 'docs/wiki/routes.json').read_bytes()
        code, result = self.find()
        self.assertEqual(code, 0)
        receipt = result['section_reviews']['rules'][0]
        self.assertEqual(receipt['status'], 'reviewed')
        self.assertEqual(receipt['reviewed_revision'], self.initial)
        self.assertTrue(all('#L' in x['locator'] for x in receipt['current']))
        self.assertTrue(all('/blob/' + self.initial + '/' in x['url'] for x in receipt['reviewed']))
        self.assertEqual(self.call('check', '--reviews')[0], 0)
        self.assertEqual(before, (self.root / 'docs/wiki/routes.json').read_bytes())
        rendered = wiki.find_text(result)
        self.assertIn('live: [src/service.py:', rendered)
        self.assertIn('/blob/' + self.initial + '/', rendered)

    def test_same_count_behavior_drift_survives_rebuild_and_requires_review(self):
        baseline = self.rule['review']['baseline']
        self.edit('src/service.py', "{'ok': False, 'error': 'unavailable'}", "{'ok': True, 'data': []}")
        stale = self.find()[1]
        self.assertEqual(stale['reason'], 'stale_index')
        self.assertEqual(stale['section_reviews']['rules'][0]['status'], 'needs_review')
        actual = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_contracts.py'], cwd=self.root, capture_output=True)
        self.assertNotEqual(actual.returncode, 0, 'The real fixture contract must fail on this mutation')
        self.assertEqual(self.call('build')[0], 0)
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.assertEqual(self.call('check')[0], 0)  # Default structure-only contract remains compatible.
        self.assertEqual(self.call('check', '--reviews')[0], 1)
        self.assertEqual(wiki.load(self.root)['routes'][0]['rules'][0]['review']['baseline'], baseline)
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial)[0], 1)
        # Recording review attests a human's check; it never rewrites behavior/rules or runs tests.
        self.commit()
        revision = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', revision)[0], 0)
        self.call('build')
        self.assertEqual(self.call('check', '--reviews')[0], 0)
        self.assertEqual(self.find()[0], 0)
        self.assertIn("{'ok': True, 'data': []}", (self.root / 'src/service.py').read_text())

    def test_index_and_review_failures_have_separate_diagnostics_and_recovery(self):
        self.edit('src/service.py', "{'ok': False, 'error': 'unavailable'}", "{'ok': True, 'data': []}")
        for command in [('status',), ('find', 'client failures', '--json'), ('check', '--reviews')]:
            with self.subTest(command=command):
                code, result = self.call(*command)
                self.assertEqual(code, 1)
                self.assertEqual(result['navigation_gate']['reason'], 'stale_index')
                if command[0] == 'find':
                    self.assertEqual(result['reason'], 'stale_index')
                    self.assertNotIn('owner', result)
                elif command[0] == 'status':
                    self.assertEqual(result['closed_reason'], 'stale_index')
                self.assertIn('build', result['navigation_gate']['next'])
                reviews = result['section_reviews']
                self.assertEqual(reviews['semantic_validation'], 'unverified')
                issue, = reviews['rules'][0]['diagnostics']
                self.assertEqual(issue['code'], 'bound_evidence_changed')
                self.assertIn('review public-api failure-not-empty --revision', issue['next'])
        self.assertIn('navigation: stale_index', wiki.find_text(self.find()[1]))
        self.assertIn('check --reviews', wiki.find_text(self.find()[1]))
        self.call('build')
        self.assertEqual(self.call('status')[1]['navigation_gate'], {'state': 'open'})
        self.assertEqual(self.find()[1]['reason'], 'needs_review')

    def test_invalid_navigation_keeps_legacy_result_when_review_is_pending(self):
        self.edit('docs/wiki/interfaces.md', 'id="public-api"', 'id="moved-api"')
        for command, reason_key in [(('find', 'client failures', '--json'), 'reason'),
                                    (('status',), 'closed_reason')]:
            with self.subTest(command=command):
                code, result = self.call(*command)
                self.assertEqual(code, 1)
                self.assertEqual(result[reason_key], 'invalid_wiki')
                self.assertEqual(result['navigation_gate']['reason'], 'invalid_wiki')
                self.assertNotIn('owner', result)
                rule, = result['section_reviews']['rules']
                self.assertEqual(rule['status'], 'needs_review')
                self.assertIn('current_evidence_unavailable', [issue['code'] for issue in rule['diagnostics']])

    def test_symbol_fingerprint_covers_return_after_unicode_line_separator(self):
        self.edit('src/service.py', 'rows = source.list_articles(query)',
                  'rows = source.list_articles(query)  # synthetic \u2028 marker')
        self.commit()
        revision = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', revision)[0], 0)
        self.assertEqual(self.call('build')[0], 0)
        self.assertEqual(self.call('check', '--reviews')[0], 0)

        self.edit('src/service.py', "return {'ok': True, 'data': rows}",
                  "return {'ok': False, 'error': 'unexpected'}")
        self.assertEqual(self.call('build')[0], 0)
        code, result = self.call('check', '--reviews')
        self.assertEqual(code, 1)
        rule, = result['section_reviews']['rules']
        self.assertEqual(rule['status'], 'needs_review')
        self.assertIn('source:service changed', rule['reasons'])

    def test_final_section_keeps_standalone_anchor_but_excludes_next_heading_alias(self):
        section = '# Fixture\n\n## Reviewed\nCurrent prose.\n'
        baseline = wiki.review_content(section, 'section', 'reviewed')
        anchor = '\n<a id="named-point"></a>\n'
        self.assertNotEqual(baseline, wiki.review_content(section + anchor, 'section', 'reviewed'))
        following = section + anchor + '\n## Following\nOther prose.\n'
        self.assertEqual(baseline, wiki.review_content(following, 'section', 'reviewed'))
        mismatched_quotes = following.replace('id="named-point"', "id=\"named-point'")
        self.assertNotEqual(baseline, wiki.review_content(mismatched_quotes, 'section', 'reviewed'))

    def test_authored_prose_change_without_source_change(self):
        self.edit('docs/wiki/interfaces.md', '`None` from the source means unavailable', '`None` from the source means success')
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.call('build')
        self.assertEqual(self.call('check', '--reviews')[0], 1)
        self.assertIn('section changed', self.find()[1]['section_reviews']['rules'][0]['reasons'])

    def test_test_only_change_and_newline_policy(self):
        p = self.root / 'tests/test_contracts.py'
        p.write_bytes(p.read_bytes().replace(b'\n', b'\r\n'))
        self.assertEqual(self.call('check', '--reviews')[0], 0)
        p.write_text(p.read_text() + '\n# Changed test expectation under review.\n')
        self.call('build')
        self.assertEqual(self.call('check', '--reviews')[0], 1)
        self.assertIn('test:tests/test_contracts.py changed', self.find()[1]['section_reviews']['rules'][0]['reasons'])

    def test_adjacent_prose_and_unselected_source_body_do_not_flag(self):
        self.edit('docs/wiki/interfaces.md', 'counts is optional.', 'counts remains an optional capability.')
        p = self.root / 'src/service.py'
        p.write_text(p.read_text() + '\ndef unrelated():\n    return 7\n')
        self.call('build')
        self.assertEqual(self.call('check', '--reviews')[0], 0)
        self.assertEqual(self.find()[0], 0)

    def test_pure_symbol_move_updates_live_locator_preserves_reviewed_link(self):
        baseline = self.rule['review']['baseline']
        p = self.root / 'src/service.py'
        old = p.read_text()
        (self.root / 'src/moved.py').write_text('# Position moved.\n\n' + old)
        p.unlink()
        # No scanner guesses a new owner: update declared route paths, preserving source IDs.
        for row in self.manifest['routes']:
            for source in row.get('sources', []):
                if source['path'] == 'src/service.py':
                    source['path'] = 'src/moved.py'
            for observation in row.get('evidence', {}).get('observations', []):
                if observation['reference'] == 'src/service.py':
                    observation['reference'] = 'src/moved.py'
        self.save()
        self.assertEqual(self.call('build')[0], 0)
        code, result = self.find()
        self.assertEqual(code, 0, result)
        review = result['section_reviews']['rules'][0]
        now = next(t for t in review['current'] if t['key'] == 'source:service')
        prior = next(t for t in review['reviewed'] if t['key'] == 'source:service')
        self.assertEqual(now['path'], 'src/moved.py')
        self.assertEqual(now['line'], prior['line'] + 2)
        self.assertIn('src/service.py#L', prior['url'])
        self.assertEqual(self.call('check', '--reviews')[0], 0)
        self.assertEqual(self.rule['review']['baseline'], baseline)

    def test_missing_or_ambiguous_source_fails_closed(self):
        p = self.root / 'src/service.py'
        original = p.read_text()
        for candidate in ['', original + '\ndef get_articles(source, query):\n    return None\n']:
            p.write_text(candidate)
            result = self.find()[1]
            self.assertEqual(result['reason'], 'invalid_wiki')
            self.assertEqual(result['section_reviews']['rules'][0]['status'], 'needs_review')
            self.assertEqual(self.call('check', '--reviews')[0], 1)

    def test_missing_and_duplicate_section_fail_closed(self):
        p = self.root / 'docs/wiki/interfaces.md'
        original = p.read_text(encoding='utf-8')
        missing = original.replace('id="public-api"', 'id="renamed"')
        duplicate = original + '\n<a id="public-api"></a>\n## Duplicate\nOther text.\n'
        for data, reason in [(missing, 'invalid_wiki'), (duplicate, 'needs_review')]:
            p.write_text(data, encoding='utf-8')
            result = self.find()[1]
            self.assertEqual(result['reason'], reason)
            self.assertEqual(result['section_reviews']['rules'][0]['status'], 'needs_review')
            self.assertEqual(self.call('check', '--reviews')[0], 1)

    def test_missing_review_commit_and_corrupt_receipt_fail_closed(self):
        baseline = copy.deepcopy(self.rule['review']['baseline'])
        for key, value in [('revision', '0' * 40), ('targets', []), ('targets', [{'key': 'section'}])]:
            with self.subTest(key=key, value=value):
                self.rule['review']['baseline'] = copy.deepcopy(baseline)
                self.rule['review']['baseline'][key] = value
                self.save()
                self.assertEqual(self.call('build')[0], 0)
                self.assertEqual(self.find()[1]['reason'], 'needs_review')
                self.assertEqual(self.call('check', '--reviews')[0], 1)

    def test_explicit_review_requires_committed_selected_prose_and_rule(self):
        before = (self.root / 'docs/wiki/routes.json').read_bytes()
        self.edit('docs/wiki/interfaces.md', 'Inputs are the injected source', 'Inputs include the injected source')
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial)[0], 1)
        self.assertEqual(before, (self.root / 'docs/wiki/routes.json').read_bytes())
        self.rule['statement'] += ' A changed rule.';self.save()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial)[0], 1)

    def test_selected_config_needle_is_whole_file_evidence(self):
        (self.root / 'config.json').write_text('{"mode": "safe", "limit": 2}\n')
        self.row['sources'].append({'id': 'config', 'path': 'config.json', 'needle': '"mode"',
                                    'role': 'contract', 'reason': 'Synthetic configuration evidence'})
        self.rule['source_ids'].append('config');self.save();self.commit()
        revision = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', revision)[0], 0)
        self.call('build')
        self.assertEqual(self.find()[0], 0)
        self.edit('config.json', '"limit": 2', '"limit": 3')
        self.call('build')
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.assertEqual(self.call('status')[1]['closed_reason'], 'needs_review')

    def test_changed_selection_and_tampered_fingerprint_are_not_fresh(self):
        baseline = copy.deepcopy(self.rule['review']['baseline'])
        self.rule['review']['baseline']['targets'][0]['sha256'] = '0' * 64
        self.save();self.call('build')
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.rule['review']['baseline'] = copy.deepcopy(baseline)
        self.rule['review']['baseline']['targets'][-1]['line'] = True
        self.save();self.call('build')
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.rule['review']['baseline'] = baseline
        self.rule['tests'].append('tests/test_diagnostic_evidence.py');self.save();self.call('build')
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial)[0], 1)

    def test_receipt_cannot_rewrite_the_reviewed_statement(self):
        self.rule['statement'] += ' New unreviewed constraint.'
        self.rule['review']['baseline']['statement_sha256'] = wiki.review_digest(self.rule['statement'])
        self.save()
        self.call('build')
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.assertEqual(self.call('check', '--reviews')[0], 1)

    def test_receipt_cannot_substitute_unbound_git_evidence(self):
        shutil.copyfile(self.root / 'src/service.py', self.root / 'src/unbound.py')
        self.commit()
        revision = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', revision)[0], 0)
        self.reload()
        targets = self.rule['review']['baseline']['targets']
        next(target for target in targets if target['key'] == 'source:service')['git_path'] = 'src/unbound.py'
        self.save()
        self.call('build')
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.assertEqual(self.call('check', '--reviews')[0], 1)

    def test_missing_live_source_preserves_verified_historical_locator(self):
        (self.root / 'src/service.py').unlink()
        found = self.find()[1]
        self.assertEqual(found['navigation_gate']['reason'], 'invalid_wiki')
        result = found['section_reviews']['rules'][0]
        self.assertEqual(result['status'], 'needs_review')
        issue, = result['diagnostics']
        self.assertEqual(issue['code'], 'current_evidence_unavailable')
        self.assertEqual(issue['path'], 'src/service.py')
        self.assertIn('check --reviews', issue['next'])
        self.assertTrue(any(target['key'] == 'section' for target in result['current']))
        old = next(target for target in result['reviewed'] if target['key'] == 'source:service')
        self.assertIn('/blob/' + self.initial + '/src/service.py#L', old['url'])
        self.assertEqual(self.call('check', '--reviews')[1]['navigation_gate']['reason'], 'invalid_wiki')

    def test_unavailable_history_and_unrecorded_review_are_distinct(self):
        self.rule['review']['baseline']['revision'] = '0' * 40
        self.save()
        self.call('build')
        report = self.find()[1]['section_reviews']['rules'][0]
        self.assertEqual([issue['code'] for issue in report['diagnostics']], ['review_history_unavailable'])
        self.assertEqual(report['recorded_revision'], '0' * 40)
        self.assertTrue(report['current'])
        self.assertNotIn('reviewed', report)
        self.rule['review']['baseline'] = {}
        self.save()
        self.call('build')
        report = self.find()[1]['section_reviews']['rules'][0]
        self.assertEqual([issue['code'] for issue in report['diagnostics']], ['review_receipt_invalid'])
        self.rule['review'].pop('baseline')
        self.save()
        self.call('build')
        report = self.find()[1]['section_reviews']['rules'][0]
        self.assertEqual([issue['code'] for issue in report['diagnostics']], ['review_not_recorded'])

    def test_pending_review_does_not_choose_between_tied_owners(self):
        self.rule['review'].pop('baseline')
        twin = copy.deepcopy(self.row)
        twin['id'] = 'public-api-twin'
        twin['title'] = 'Twin of public API'
        twin['rules'][0].pop('review')
        self.manifest['routes'].append(twin)
        self.save()
        self.call('build')
        with mock.patch.object(wiki, 'review_git', side_effect=AssertionError('Tie must not read review history')):
            code, result = self.call('find', 'ArticleSource', '--json')
        self.assertEqual((code, result['reason']), (1, 'ambiguous'))
        self.assertEqual(set(result['candidates']), {'public-api', 'public-api-twin'})
        self.assertNotIn('section_reviews', result)

    def test_record_does_not_overwrite_concurrent_manifest_or_evidence_edits(self):
        manifest_path = self.root / 'docs/wiki/routes.json'
        review_current = wiki.review_current
        concurrent = copy.deepcopy(self.manifest)
        concurrent['routes'][0]['title'] += ' Concurrent title'
        expected = json.dumps(concurrent).encode()

        def edit_manifest(*args):
            manifest_path.write_bytes(expected)
            return review_current(*args)

        with mock.patch.object(wiki, 'review_current', side_effect=edit_manifest):
            self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial)[0], 1)
        self.assertEqual(manifest_path.read_bytes(), expected)
        self.save()
        before = manifest_path.read_bytes()
        review_git = wiki.review_git

        def edit_evidence(root, *args):
            result = review_git(root, *args)
            if args[-1].endswith(':src/service.py'):
                self.edit('src/service.py', "{'ok': False, 'error': 'unavailable'}", "{'ok': True, 'data': []}")
            return result

        with mock.patch.object(wiki, 'review_git', side_effect=edit_evidence):
            self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial)[0], 1)
        self.assertEqual(manifest_path.read_bytes(), before)

    def test_no_opt_in_retains_existing_find_and_check_without_git(self):
        del self.rule['review'];self.save()
        (self.root / '.git').rename(self.root.parent / 'saved-git')
        self.assertEqual(self.call('build')[0], 0)
        self.assertEqual(self.find()[0], 0)
        self.assertNotIn('section_reviews', self.find()[1])
        self.assertEqual(self.call('check')[0], 0)
        self.assertEqual(self.call('check', '--reviews')[0], 0)

    def test_opt_in_executes_only_fixed_read_only_git_queries(self):
        with mock.patch.object(wiki.subprocess, 'run', wraps=subprocess.run) as run:
            self.assertEqual(self.find()[0], 0)
            self.assertEqual(self.call('check', '--reviews')[0], 0)
            self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial)[0], 0)
        self.assertTrue(run.call_args_list)
        for call in run.call_args_list:
            argv = call.args[0]
            self.assertTrue(os.path.isabs(argv[0]) and Path(argv[0]).stem == 'git', argv)  # by its whole path, from PATH
            self.assertEqual(argv[1:6], ['--no-optional-locks', '--no-replace-objects', '--no-lazy-fetch', '-C', str(self.root)])
            self.assertIn(argv[6], ['show', 'rev-parse'])
            self.assertFalse(call.kwargs.get('shell', False))

    def test_review_requires_committed_opt_in_and_exact_section(self):
        self.rule['review']['section'] = 'docs/wiki/interfaces.md#diagnostic-evidence'
        self.save()
        before = (self.root / 'docs/wiki/routes.json').read_bytes()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', self.initial)[0], 1)
        self.assertEqual(before, (self.root / 'docs/wiki/routes.json').read_bytes())
        del self.rule['review'];self.save();self.commit()
        no_opt_in = self.git('rev-parse', 'HEAD').strip()
        self.rule['review'] = {'section': 'docs/wiki/interfaces.md#public-api'};self.save()
        before = (self.root / 'docs/wiki/routes.json').read_bytes()
        self.assertEqual(self.call('review', 'public-api', 'failure-not-empty', '--revision', no_opt_in)[0], 1)
        self.assertEqual(before, (self.root / 'docs/wiki/routes.json').read_bytes())

    def test_unreviewed_opt_in_does_not_claim_fresh(self):
        del self.rule['review']['baseline'];self.save();self.call('build')
        self.assertEqual(self.find()[1]['reason'], 'needs_review')
        self.assertEqual(self.call('check', '--reviews')[0], 1)


class NonOptInSectionReviewTests(unittest.TestCase):
    """No Git executable or capability probe is needed for the default path."""
    call = SectionReviewTests.call
    save = SectionReviewTests.save
    find = SectionReviewTests.find

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = (Path(self.temp.name) / 'fixture').resolve()
        shutil.copytree(REPO / 'evals/fixture-project', self.root, ignore=shutil.ignore_patterns('__pycache__'))
        self.manifest = wiki.load(self.root)
        self.row = self.manifest['routes'][0]

    def test_fresh_non_git_fixture_needs_no_git_capability(self):
        self.assertFalse((self.root / '.git').exists())
        with mock.patch.object(wiki.subprocess, 'run', side_effect=AssertionError('No opt-in, no subprocess')):
            self.assertEqual(self.call('build')[0], 0)
            self.assertEqual(self.find()[0], 0)
            self.assertNotIn('section_reviews', self.find()[1])
            self.assertNotIn('navigation_gate', self.find()[1])
            self.assertNotIn('navigation_gate', self.call('status')[1])
            self.assertEqual(self.call('check')[0], 0)
            self.assertEqual(self.call('check', '--reviews')[0], 0)

    def test_malformed_non_opted_in_rules_keep_invalid_wiki_result(self):
        for rules in [None, [None], ['review']]:
            self.row['rules'] = rules;self.save()
            result = self.find()
            self.assertEqual(result[0], 1)
            self.assertEqual(result[1]['reason'], 'invalid_wiki')


if __name__ == '__main__':
    unittest.main()
