"""Terminal CLI v0: find/status/eval fail closed and keep witnessed measurement opt-in and strict."""
import contextlib
from datetime import timedelta
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
HELPER = REPO / 'project-wiki/scripts/wiki.py'
spec = importlib.util.spec_from_file_location('wiki_terminal', HELPER)
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

KNOWN = 'Change the ArticleSource failure contract'


def header(project='Synthetic interface fixture', **extra):
    return {'record': 'ledger', 'schema_version': 1, 'project': project, 'data_class': 'synthetic', 'predicate_version': 'p1', **extra}


def baseline(id, query, seconds=40):
    return {'record': 'baseline', 'id': id, 'query': query, 'method': 'repo-wide grep', 'elapsed_seconds': seconds}


def trial(id, query, route='public-api', condition='wiki', witness='independent', eligible=True, seconds=10, baseline_id=None, **extra):
    found = route is not None
    return {'record': 'trial', 'id': id, 'query': query, 'condition': condition, 'witness': witness, 'eligible': eligible,
            'route_id': route, 'found': found, 'cold': True, 'used': condition == 'wiki' and eligible and found, 'elapsed_seconds': seconds, 'baseline_id': baseline_id, **extra}


class TerminalCliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / 'project'
        shutil.copytree(REPO / 'evals/fixture-project', self.root, ignore=shutil.ignore_patterns('__pycache__'))
        self.root = self.root.resolve()
        self.manifest = wiki.load(self.root)

    def call(self, *args, root=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(root or self.root)])
        return code, output.getvalue()

    def call_json(self, *args, root=None):
        code, output = self.call(*args, root=root)
        return code, json.loads(output)

    def ledger(self, *records):
        path = self.root / 'ledger.jsonl'
        path.write_text(''.join(json.dumps(item) + '\n' for item in records), encoding='utf-8')
        return path

    # find

    def test_find_returns_owner_sections_and_hashed_evidence(self):
        code, result = self.call_json('find', KNOWN, '--json')
        self.assertEqual(code, 0)
        self.assertTrue(result['determinable'])
        self.assertEqual(result['owner']['route_id'], 'public-api')
        self.assertIn('docs/wiki/interfaces.md#public-api', result['sections'])
        self.assertEqual({item['role'] for item in result['evidence']['locations']}, {'declaration', 'implementation', 'consumer'})
        self.assertTrue(all(len(item['sha256']) == 64 and item['line'] > 0 for item in result['evidence']['locations']))
        self.assertEqual(result['match']['candidate_count'], 1)
        code, text = self.call('find', KNOWN)
        self.assertEqual(code, 0)
        self.assertTrue(text.startswith('OWNER public-api:'))
        self.assertIn('section: docs/wiki/interfaces.md#public-api', text)

    def test_context_reports_current_rule_source_and_next_read_without_writing(self):
        def files():
            return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

        before = files()
        with patch.object(wiki, 'snapshot', wraps=wiki.snapshot) as snapshot:
            code, output = self.call('context', KNOWN)
        self.assertEqual(code, 0, output)
        self.assertEqual(snapshot.call_count, 1)
        self.assertIn('NEXT READ: docs/wiki/interfaces.md#public-api', output)
        self.assertIn('RULE failure-not-empty [service, client]', output)
        self.assertRegex(output, r'SOURCE service: src/service.py:\d+ .*sha256 [0-9a-f]{64}')
        self.assertEqual(before, files())

    def test_skill_context_examples_work_from_outside_the_project(self):
        directory = Path(self.temporary.name)
        project = self.root.rename(directory / 'project with spaces')
        skill = directory / 'skill with spaces'
        shutil.copytree(REPO / 'project-wiki', skill)
        shell_directory = directory / 'unrelated shell directory'
        shell_directory.mkdir()
        instructions = (skill / 'SKILL.md').read_text(encoding='utf-8')
        examples = [line for line in instructions.splitlines()
                    if line.startswith('PYTHON "<skill-dir>/scripts/wiki.py" context ')]
        self.assertEqual(len(examples), 2)

        for example in examples:
            with self.subTest(example=example):
                args = shlex.split(example)[1:]
                args = [arg.replace('<skill-dir>', str(skill)).replace('<project-root>', str(project))
                        for arg in args]
                result = subprocess.run([sys.executable, '-B', *args], cwd=shell_directory,
                                        capture_output=True, encoding='utf-8')
                self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
                self.assertIn('NEXT READ: docs/wiki/interfaces.md#public-api', result.stdout)
                if '--file' in args:
                    self.assertIn('FILE OWNER SUMMARY COMPLETE', result.stdout)
                    self.assertIn('FILE src/service.py: public-api, project-views', result.stdout)

    def test_check_reports_authored_anchor_defects_without_changing_readiness(self):
        page = 'docs/wiki/handoff.md'
        target = 'ops/restore runbook.md'
        (self.root / target).parent.mkdir()
        (self.root / target).write_text('# Read a known row\n', encoding='utf-8')
        content = (
            '# Handoff\n'
            '[Old heading](../../ops/restore%20runbook.md#verify-reader)\n'
            '[`../../ops/restore%20runbook.md#read-a-known-row`](<../../ops/restore runbook.md>)\n'
            '[Live heading](<../../ops/restore runbook.md#read-a-known-row> "description")\n'
            '[Local heading](#handoff)\n'
            '[Outside](../../../private.md#secret)\n'
            '[External](https://example.invalid/outside.md#unknown)\n'
            '`[Inline code](#no-such-heading)`\n'
            '```md\n[Code sample](#not-a-link)\n```\n'
            '<!--\n[Comment](#not-a-link)\n-->\n'
            '[Restore runbook](<../../ops/restore runbook.md>)\n'
            '[Encoded absolute separator](/%2Foutside-private.md#secret)\n'
            '[Encoded backslash](ops%5C..%5C..%5Csecret.md)\n'
            '``[Double-delimited code](#not-a-link)``\n'
        )
        source = self.root / page
        source.write_text(content, encoding='utf-8')
        before = source.read_bytes()
        code, readiness = self.call_json('check')
        self.assertEqual(code, 0, readiness)
        self.assertNotIn('authored_links', readiness)

        code, checked = self.call_json('check', '--authored-page', page, '--authored-page', target)
        self.assertEqual(code, 0, checked)
        links = checked.pop('authored_links')
        self.assertEqual(checked, readiness)
        self.assertEqual(links['pages'], [page, target])
        self.assertEqual(links['checked'], 8)
        self.assertEqual(links['issues'], [
            {'source': page, 'line': 2, 'target': target + '#verify-reader', 'code': 'unresolved'},
            {'source': page, 'line': 3, 'target': target + '#read-a-known-row', 'code': 'fragment_omitted'},
            {'source': page, 'line': 6, 'target': None, 'code': 'outside_project'},
            {'source': page, 'line': 16, 'target': None, 'code': 'outside_project'},
            {'source': page, 'line': 17, 'target': None, 'code': 'outside_project'},
        ])
        self.assertEqual(source.read_bytes(), before)

        source.write_text(content.replace('#verify-reader', '#read-a-known-row')
                          .replace('runbook.md>)', 'runbook.md#read-a-known-row>)')
                          .replace('[Outside](../../../private.md#secret)\n', '')
                          .replace('[Encoded absolute separator](/%2Foutside-private.md#secret)\n', '')
                          .replace('[Encoded backslash](ops%5C..%5C..%5Csecret.md)\n', ''), encoding='utf-8')
        code, repaired = self.call_json('check', '--authored-page', page)
        self.assertEqual(code, 0, repaired)
        self.assertTrue(repaired['ready'])
        self.assertEqual(repaired['authored_links']['issues'], [])

    def test_check_rejects_a_missing_explicit_authored_page(self):
        code, report = self.call_json('check', '--authored-page', 'docs/wiki/unknown.md')
        self.assertEqual(code, 1)
        self.assertFalse(report['valid'])

    def test_check_keeps_the_url_base_when_the_source_directory_has_an_alias(self):
        physical = self.root / 'docs/physical'
        physical.mkdir()
        (physical / 'source.md').write_text('[Target](../target.md#open)\n', encoding='utf-8')
        (self.root / 'docs/target.md').write_text('# Wrong heading\n', encoding='utf-8')
        (self.root / 'docs/wiki/target.md').write_text('# Open\n', encoding='utf-8')
        alias = self.root / 'docs/wiki/delegated'
        try:
            if os.name == 'nt':
                import _winapi
                _winapi.CreateJunction(str(physical), str(alias))
            else:
                alias.symlink_to(physical, target_is_directory=True)
        except OSError as error:
            self.skipTest(f'Directory aliases unavailable: {error}')

        page = 'docs/wiki/delegated/source.md'
        code, report = self.call_json('check', '--authored-page', page)
        self.assertEqual(code, 0, report)
        self.assertEqual(report['authored_links']['pages'], [page])
        self.assertEqual(report['authored_links']['checked'], 1)
        self.assertEqual(report['authored_links']['issues'], [])

    def test_check_does_not_treat_an_encoded_slash_as_a_repo_root(self):
        source = 'docs/wiki/edge.md'
        (self.root / source).write_text('[Target](%2Fdocs/wiki/interfaces.md#public-api)\n', encoding='utf-8')
        code, report = self.call_json('check', '--authored-page', source)
        self.assertEqual(code, 0, report)
        self.assertEqual(report['authored_links']['issues'], [
            {'source': source, 'line': 1, 'target': None, 'code': 'outside_project'},
        ])

    def test_context_reports_existing_sphinx_entries_as_unverified_candidates(self):
        project = Path(self.temporary.name) / 'native-docs'
        expected = ['doc/en/index.rst', 'docs/source/contents.rst']
        for name in reversed(expected):
            entry = project / name
            entry.parent.mkdir(parents=True)
            entry.write_text('Native documentation\n====================\n', encoding='utf-8')
            (entry.parent / 'conf.py').write_text(
                "from pathlib import Path\nPath(__file__).with_name('config-executed').touch()\n", encoding='utf-8')
        (project / 'docs/source/notes.rst').touch()
        before = sorted(p.relative_to(project).as_posix() for p in project.rglob('*'))

        for args in ((KNOWN,), ('--file', 'src/proposed.py')):
            with self.subTest(args=args):
                code, result = self.call_json('context', *args, root=project)
                self.assertEqual(code, 2)
                self.assertEqual(result['error_code'], 'helper_manifest_missing')
                self.assertEqual(result['reason'], 'native_docs_candidates')
                self.assertEqual(result['wiki'], 'unverified')
                self.assertEqual(result['native_doc_candidates'], expected)
                self.assertFalse(result['determinable'])
                self.assertEqual(result['find_gate'], 'closed')
                self.assertEqual(result['native_execution'], 'not performed')
                self.assertNotIn('owner', result)
                self.assertIn('unverified', result['next_step'])

        code, result = self.call_json('find', KNOWN, '--json', root=project)
        self.assertEqual((code, result['reason']), (2, 'no_wiki'))
        self.assertNotIn('native_doc_candidates', result)
        self.assertEqual(before, sorted(p.relative_to(project).as_posix() for p in project.rglob('*')))

    def test_context_does_not_treat_unrelated_rst_or_config_alone_as_native_docs(self):
        project = Path(self.temporary.name) / 'unrelated-rst'
        (project / 'docs/notes').mkdir(parents=True)
        (project / 'doc').mkdir()
        (project / 'docs/notes/index.rst').touch()
        (project / 'doc/conf.py').touch()
        code, result = self.call_json('context', KNOWN, root=project)
        self.assertEqual((code, result['reason']), (2, 'no_wiki'))
        self.assertNotIn('native_doc_candidates', result)

    def test_locate_verifies_current_qualified_symbol_and_unique_text_without_manifest(self):
        project = Path(self.temporary.name) / 'location-evidence'
        project.mkdir()
        code_file = project / 'test_capture.py'
        doc_file = project / 'contents.rst'
        code_file.write_text('raise RuntimeError("import would run project code")\n\n'
                             'class TestCapture:\n    def test_fd(self): pass\n', encoding='utf-8')
        doc_file.write_text('Project documentation\n\n   how-to/output\n', encoding='utf-8')

        code, result = self.call_json('locate', '--file', 'test_capture.py', '--symbol', 'test_fd', root=project)
        self.assertEqual(code, 0)
        evidence = result['location']
        self.assertEqual((evidence['symbol'], evidence['line']), ('TestCapture.test_fd', 4))
        self.assertEqual(evidence['sha256'], hashlib.sha256(code_file.read_text(encoding='utf-8').encode('utf-8')).hexdigest())

        args = ('locate', '--file', 'contents.rst', '--needle', 'how-to/output')
        code, result = self.call_json(*args, root=project)
        self.assertEqual((code, result['location']['line']), (0, 3))
        original = result['location']['sha256']
        doc_file.write_text('Updated title\n' + doc_file.read_text(encoding='utf-8'), encoding='utf-8')
        code, result = self.call_json(*args, root=project)
        self.assertEqual((code, result['location']['line']), (0, 4))
        self.assertNotEqual(result['location']['sha256'], original)
        self.assertFalse((project / 'docs/wiki/routes.json').exists())

    def test_locate_batch_resolves_ordered_references_from_one_read_per_file(self):
        project = self.root / 'batch-evidence'
        project.mkdir()
        (project / 'test_retry.py').write_text('class TestRetry:\n    @fixture\n    def test_delay(self): pass\n'
                                              '    def test_limit(self): pass\n', encoding='utf-8')
        (project / 'index.rst').write_text('Task: verify retry\nflag --retry\n', encoding='utf-8-sig')

        with mock.patch.object(Path, 'read_text', autospec=True, side_effect=Path.read_text) as reads:
            with mock.patch.object(wiki.ast, 'parse', wraps=wiki.ast.parse) as parses:
                code, result = self.call_json(
                    'locate', '--at', 'test_retry.py', 'symbol:test_delay',
                    '--at', 'index.rst', 'needle:Task: verify retry',
                    '--at', './test_retry.py', 'symbol:TestRetry.test_limit',
                    '--at', 'index.rst', 'needle:--retry', root=project)
        self.assertEqual(code, 0)
        self.assertTrue(result['valid'])
        rows = result['locations']
        self.assertEqual([row['reference'] for row in rows],
                         ['test_retry.py:3', 'index.rst:1', './test_retry.py:4', 'index.rst:2'])
        self.assertEqual(rows[0]['location']['symbol'], 'TestRetry.test_delay')
        self.assertEqual(rows[0]['location']['sha256'], rows[2]['location']['sha256'])
        self.assertEqual([call.args[0].name for call in reads.call_args_list], ['test_retry.py', 'index.rst'])
        self.assertEqual(parses.call_count, 1)

    def test_locate_batch_keeps_valid_rows_and_all_explicit_unresolved_rows(self):
        (self.root / 'test_pair.py').write_text('class TestA:\n    def test_same(self): pass\n'
                                               'class TestB:\n    def test_same(self): pass\n', encoding='utf-8')
        (self.root / 'bad_encoding.rst').write_bytes(b'\xff')
        code, result = self.call_json(
            'locate', '--at', 'test_pair.py', 'symbol:test_same',
            '--at', 'test_pair.py', 'symbol:TestB.test_same',
            '--at', '../outside.rst', 'needle:private',
            '--at', 'bad_encoding.rst', 'needle:words',
            '--at', 'test_pair.py', 'grep:test_same')
        self.assertEqual(code, 1)
        self.assertFalse(result['valid'])
        ambiguous, resolved, escaped, unreadable, bad_selector = result['locations']
        self.assertIn('TestA.test_same', ambiguous['error'])
        self.assertIn('TestB.test_same', ambiguous['error'])
        self.assertNotIn('reference', ambiguous)
        self.assertEqual(resolved['reference'], 'test_pair.py:4')
        self.assertIn('escapes project root', escaped['error'])
        self.assertIn('Cannot read declared UTF-8 source', unreadable['error'])
        self.assertIn('symbol: or needle:', bad_selector['error'])

    def test_locate_committed_links_keep_live_locations_when_source_changes(self):
        try:
            capability = subprocess.run(['git', '--no-lazy-fetch', '--version'],
                                        capture_output=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            self.skipTest('Git is unavailable')
        if capability.returncode:
            self.skipTest('Git with no-lazy-fetch support is required')

        repository = Path(self.temporary.name) / 'public-fixture'
        project = repository / 'nested #'
        project.mkdir(parents=True)
        source = project / 'test [retry] #% \u00e9.py'
        original = 'class Retry:\n    @case\n    def test_delay(self): pass\n'
        source.write_text(original, encoding='utf-8')
        (project / 'guide.rst').write_text('Retry API\n', encoding='utf-8')

        def git(*args):
            return subprocess.run(
                ['git', '-C', str(repository), '-c', 'user.name=Fixture Tester',
                 '-c', 'user.email=fixture@example.invalid', *args],
                capture_output=True, text=True, check=True, timeout=15,
            ).stdout.strip()

        git('init', '-q')
        git('add', '--', 'nested #')
        git('commit', '-qm', 'Baseline')
        revision = git('rev-parse', 'HEAD')
        base = 'https://example.invalid/public/fixture'
        pinned = ('--revision', revision, '--repository-url', base)
        pair = ('locate', '--at', source.name, 'symbol:test_delay',
                '--at', './guide.rst', 'needle:Retry API')
        code, result = self.call_json(*pair, *pinned, root=project)
        self.assertEqual(code, 0, result)
        expected = f'{base}/blob/{revision}/nested%20%23/test%20%5Bretry%5D%20%23%25%20%C3%A9.py#L3'
        self.assertEqual(result['locations'][0]['permalink'], expected)
        self.assertEqual(result['locations'][0]['location']['symbol'], 'Retry.test_delay')

        for changed, line in ((original.replace('pass', 'return 1'), 3), ('# moved\n' + original, 4)):
            with self.subTest(line=line):
                source.write_text(changed, encoding='utf-8')
                code, result = self.call_json(*pair, *pinned, root=project)
                self.assertEqual(code, 1, result)
                outdated, unchanged = result['locations']
                self.assertFalse(outdated['valid'])
                self.assertEqual(outdated['reference'], f'{source.name}:{line}')
                self.assertNotIn('permalink', outdated)
                self.assertIn('does not match', outdated['error'])
                self.assertEqual(unchanged['permalink'], f'{base}/blob/{revision}/nested%20%23/guide.rst#L1')
                self.assertEqual(source.read_text(encoding='utf-8'), changed)

        git('add', '--', 'nested #')
        git('commit', '-qm', 'Move declaration')
        updated = git('rev-parse', 'HEAD')
        code, result = self.call_json(
            'locate', '--file', source.name, '--symbol', 'test_delay',
            '--revision', updated, '--repository-url', base, root=project,
        )
        self.assertEqual(code, 0, result)
        self.assertEqual(result['permalink'], f'{base}/blob/{updated}/nested%20%23/test%20%5Bretry%5D%20%23%25%20%C3%A9.py#L4')
        source.write_bytes(original.replace('\n', '\r\n').encode('utf-8-sig'))
        code, result = self.call_json(*pair, *pinned, root=project)
        self.assertEqual(code, 0, result)
        self.assertEqual(result['locations'][0]['permalink'], expected)

        pointer = project / 'pointer.txt'
        pointer.write_text('guide.rst', encoding='utf-8')
        oid = git('hash-object', '-w', str(pointer))
        git('update-index', '--add', '--cacheinfo', f'120000,{oid},nested #/pointer.txt')
        git('commit', '-qm', 'Record a symlink object')
        code, result = self.call_json(
            'locate', '--file', pointer.name, '--needle', 'guide.rst',
            '--revision', git('rev-parse', 'HEAD'), '--repository-url', base, root=project,
        )
        self.assertEqual(code, 1, result)
        self.assertEqual(result['reference'], 'pointer.txt:1')
        self.assertNotIn('permalink', result)
        self.assertIn('No regular file', result['error'])

    def test_a_wrong_locate_call_gets_usage(self):
        # S-613, S-614, S-615
        pair = ('--at', 'a.py', 'symbol:f')
        for args, reason in ((('--file', 'a.py'), '--file requires --symbol or --needle'),
                             ((*pair, '--revision', '0' * 40), '--revision and --repository-url must be supplied together'),
                             ((*pair, '--repository-url', 'https://example.invalid/a'),
                              '--revision and --repository-url must be supplied together'),
                             ((*pair, '--symbol', 'f'), '--at supplies its own selector'),
                             ((*pair, '--needle', 'f'), '--at supplies its own selector')):
            with self.subTest(args):
                result = subprocess.run([sys.executable, '-B', str(HELPER), 'locate', '--root', str(self.root), *args],
                                        capture_output=True, text=True, encoding='utf-8')
                self.assertEqual((result.returncode, result.stdout), (2, ''))
                self.assertIn('usage: ', result.stderr)
                self.assertIn(reason, result.stderr)
                self.assertNotIn('Traceback', result.stderr)

    def test_locate_reports_ambiguous_symbols_and_rejects_paths_outside_checkout(self):
        test_file = self.root / 'test_sample.py'
        test_file.write_text('class TestA:\n    def test_same(self): pass\n\n'
                             'class TestB:\n    def test_same(self): pass\n', encoding='utf-8')
        args = ('locate', '--file', 'test_sample.py', '--symbol')
        code, result = self.call_json(*args, 'test_same')
        self.assertEqual(code, 1)
        self.assertNotIn('location', result)
        self.assertIn('TestA.test_same', result['error'])
        self.assertIn('TestB.test_same', result['error'])

        code, result = self.call_json(*args, 'TestB.test_same')
        self.assertEqual((code, result['location']['line']), (0, 5))
        with test_file.open('a', encoding='utf-8') as source:
            source.write('\nclass TestA:\n    def test_same(self): pass\n')
        code, result = self.call_json(*args, 'TestA.test_same')
        self.assertEqual(code, 1)
        self.assertIn('got 2', result['error'])

        code, result = self.call_json('locate', '--file', '../outside.rst', '--needle', 'test')
        self.assertEqual(code, 1)
        self.assertIn('escapes project root', result['error'])
        for path in (str(test_file), r'C:\outside.rst', r'\\example.invalid\share\outside.rst'):
            with self.subTest(path=path):
                code, result = self.call_json('locate', '--file', path, '--needle', 'test')
                self.assertEqual(code, 1)
                self.assertIn('Expected a repository-relative path', result['error'])

    def test_context_ignores_native_doc_paths_that_resolve_outside_checkout(self):
        project = Path(self.temporary.name) / 'linked-rst'
        (project / 'doc').mkdir(parents=True)
        (project / 'docs').mkdir()
        (project / 'docs/conf.py').touch()
        external = Path(self.temporary.name) / 'external-rst'
        external.mkdir()
        (external / 'conf.py').touch()
        (external / 'index.rst').touch()
        try:
            (project / 'doc/en').symlink_to(external, target_is_directory=True)
            (project / 'docs/index.rst').symlink_to(external / 'index.rst')
        except OSError as error:
            self.skipTest(f'Symlinks unavailable: {error}')
        code, result = self.call_json('context', KNOWN, root=project)
        self.assertEqual((code, result['reason']), (2, 'no_wiki'))
        self.assertNotIn('native_doc_candidates', result)
        code, result = self.call_json('locate', '--file', 'docs/index.rst', '--needle', 'test', root=project)
        self.assertEqual(code, 1)
        self.assertIn('escapes project root', result['error'])

    def test_context_file_keeps_all_declared_owners_and_reports_unregistered_files(self):
        code, output = self.call('context', '--file', 'src/service.py', '--file', 'src/proposed.py')
        self.assertEqual(code, 1, output)
        self.assertTrue(output.splitlines()[0].endswith(' | FILE OWNER SUMMARY COMPLETE'), output)
        summary, _, details = output.partition('WIKI REGISTRATION')
        self.assertIn('CONTEXT PARTIAL (unregistered)', summary)
        self.assertIn('FILE src/service.py: public-api, project-views', summary)
        self.assertIn('FILE src/proposed.py: UNREGISTERED', summary)
        self.assertIn('NEXT READ: project engineering entry for shared rules and file placement', summary)
        self.assertIn('NEXT READ: docs/wiki/interfaces.md#public-api', summary)
        self.assertIn('NEXT READ: docs/wiki/project-views.md#architecture', summary)
        self.assertTrue(details, output)
        self.assertNotIn('OWNER external-source', output)

    def test_context_tells_a_missing_path_from_an_unregistered_file(self):
        """S-22 and S-23: a mistyped path must not read like a file nobody registered."""
        for name in ('src/plain.py', 'src/jobs/nightly.py', 'lib/nightly.py'):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text('VALUE = 1\n', encoding='utf-8')
        _, output = self.call('context', '--file', 'src/plain.py', '--file', 'src/nightly.py', '--file', 'src/new.py')
        lines = output.splitlines()
        for name in ('src/plain.py', 'src/nightly.py', 'src/new.py'):
            self.assertIn(f'FILE {name}: UNREGISTERED', lines)
        self.assertEqual([line for line in lines if line.startswith('NO SUCH FILE')], [
            'NO SUCH FILE src/nightly.py: a file still to be created, or a mistyped path. '
            'Same name elsewhere: lib/nightly.py, src/jobs/nightly.py',
            'NO SUCH FILE src/new.py: a file still to be created, or a mistyped path.'])
        self.assertTrue(lines[0].endswith(' | FILE OWNER SUMMARY COMPLETE'), output)

    def test_context_names_at_most_three_files_of_the_same_name(self):
        for folder in 'abcd':
            (self.root / folder).mkdir()
            (self.root / folder / 'Same.py').write_text('', encoding='utf-8')
        _, output = self.call('context', '--file', 'src/same.py')
        self.assertIn('Same name elsewhere: a/Same.py, b/Same.py, c/Same.py and 1 more', output)

    def test_context_finds_a_tracked_file_of_the_same_name_below_a_dot_directory(self):
        """S-27: configuration such as a CI workflow lives there; what Git does not track is left out."""
        for name in ('.github/workflows/check.yml', '.cache/check.yml', 'node_modules/.bin/check.yml'):
            (self.root / name).parent.mkdir(parents=True)
            (self.root / name).write_text('', encoding='utf-8')
        subprocess.run(['git', '-C', str(self.root), 'init', '-q'], check=True)
        subprocess.run(['git', '-C', str(self.root), 'add', '-f', '.github', 'node_modules'], check=True)
        _, output = self.call('context', '--file', '.github/check.yml')
        self.assertIn('Same name elsewhere: .github/workflows/check.yml', output)
        self.assertNotIn('.cache', output)
        self.assertNotIn('node_modules', output)

    def test_context_owner_summary_can_span_multiple_parts(self):
        proposed = [f'p/{n:02d}.py' for n in range(62)] + ['p/待确认.py']
        selection = ('context', '--file', 'src/service.py', *(f'--file={name}' for name in proposed))
        summary = ''
        cursor = None
        for part in range(16):
            code, output = self.call(*selection, *(['--cursor', cursor] if cursor else []))
            self.assertEqual(code, 1, output)
            self.assertLessEqual(len(output.replace('\n', '\r\n').encode('utf-8')), 4000)
            self.assertLessEqual(len(output.splitlines()), 40)
            rendered = output.split('--- CONTENT ---\n', 1)[1].rsplit('\n--- END CONTENT ---', 1)[0]
            summary += rendered
            if output.splitlines()[0].endswith(' | FILE OWNER SUMMARY COMPLETE'):
                self.assertGreater(part, 0)
                break
            command = next((line for line in output.splitlines() if line.startswith('NEXT PART:')), '')
            self.assertTrue(command, output)
            cursor = re.search(r'--cursor[\x27]? [\x27]?([A-Za-z0-9_=-]+)', command).group(1)
        else:
            self.fail('File owner summary never completed')
        self.assertEqual([line for line in summary.splitlines() if line.startswith('FILE ')],
                         ['FILE src/service.py: public-api, project-views',
                          *(f'FILE {name}: UNREGISTERED' for name in proposed)])

    def test_context_owner_summary_header_is_independent_of_file_name_text(self):
        fake_header = 'DISPLAY 0:1 OF 1 CHARACTERS — COMPLETE VIEW | FILE OWNER SUMMARY COMPLETE'
        proposed = f'p/before\n{fake_header}\nafter.py'
        files = [proposed, 'src/service.py', *(f'p/{n:02d}.py' for n in range(62))]
        selection = ('context', *(f'--file={name}' for name in files))
        code, first_part = self.call(*selection)
        self.assertEqual(code, 1, first_part)
        self.assertIn(fake_header, first_part)
        self.assertNotIn('FILE OWNER SUMMARY COMPLETE', first_part.splitlines()[0])
        cursor = re.search(r'--cursor[\x27]? [\x27]?([A-Za-z0-9_=-]+)', first_part).group(1)
        for _ in range(15):
            code, output = self.call(*selection, '--cursor', cursor)
            self.assertEqual(code, 1, output)
            header = output.splitlines()[0]
            if header.endswith(' | FILE OWNER SUMMARY COMPLETE'):
                start, end = map(int, re.match(r'DISPLAY (\d+):(\d+)', header).groups())
                status, lines, summary_end = wiki.context_lines(self.root, self.manifest, None, files)
                self.assertEqual(status, 'unregistered')
                prefix, detail, _ = '\n'.join(lines).partition('\nRoles and scope reasons')
                self.assertTrue(detail)
                self.assertIn('NEXT READ: docs/wiki/project-views.md#architecture [project-views]', prefix)
                self.assertEqual(summary_end, len(prefix + '\n'))
                self.assertLess(start, summary_end)
                self.assertGreaterEqual(end, summary_end)
                break
            cursor = re.search(r'--cursor[\x27]? [\x27]?([A-Za-z0-9_=-]+)', output).group(1)
        else:
            self.fail('File owner summary never completed')

    def test_context_all_unregistered_completes_at_end_of_view(self):
        code, output = self.call('context', '--file', 'src/proposed.py')
        self.assertEqual(code, 1, output)
        header = output.splitlines()[0]
        end, total = re.match(r'DISPLAY 0:(\d+) OF (\d+) CHARACTERS', header).groups()
        self.assertEqual(end, total)
        self.assertTrue(header.endswith(' | FILE OWNER SUMMARY COMPLETE'), output)
        self.assertIn('CONTEXT PARTIAL (unregistered)', output)
        self.assertIn('FILE src/proposed.py: UNREGISTERED', output)
        self.assertIn('NEXT READ: project engineering entry', output)

    def test_context_file_exposes_declared_source_role_and_reason_on_first_page(self):
        recovery = next(row for row in self.manifest['routes'] if row['id'] == 'recovery')
        recovery['sources'].append({
            'id': 'service-satellite', 'path': 'src/service.py', 'symbol': 'get_articles',
            'role': 'caller', 'reason': 'Synthetic compatibility satellite for service detach handling',
        })
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(self.manifest), encoding='utf-8')
        self.assertEqual(self.call('build')[0], 0)
        code, output = self.call('context', '--file', 'src/service.py')
        self.assertEqual(code, 0, output)
        self.assertIn('FILE src/service.py: public-api, recovery, project-views', output)
        self.assertIn('NEXT READ: docs/wiki/engineering-contracts.md#recovery', output)
        self.assertIn('WIKI REGISTRATION recovery / service-satellite: src/service.py:4 '
                      '[declared role: caller]', output)
        self.assertIn('SCOPE REASON recovery / service-satellite: '
                      'Synthetic compatibility satellite for service detach handling', output)
        self.assertIn('A direct call requires a call site in source.', output)

    def test_context_refuses_missing_source_without_promoting_old_evidence(self):
        (self.root / 'src/service.py').unlink()
        code, output = self.call('context', '--file', 'src/service.py')
        self.assertEqual(code, 1, output)
        self.assertIn('(unresolved_source)', output)
        self.assertNotIn('OWNER ', output)
        self.assertNotIn('FILE OWNER SUMMARY COMPLETE', output)
        self.assertEqual(self.call_json('find', KNOWN, '--json')[1]['reason'], 'invalid_wiki')

    def test_context_does_not_select_a_task_owner_when_ambiguous_or_stale(self):
        (self.root / 'docs/conf.py').touch()
        (self.root / 'docs/index.rst').touch()
        question = 'synthetictier'
        for row in self.manifest['routes'][:3]:
            row['aliases'].append(question)
        manifest_path = self.root / 'docs/wiki/routes.json'
        manifest_path.write_text(json.dumps(self.manifest), encoding='utf-8')
        self.assertEqual(self.call('build')[0], 0)
        code, output = self.call('context', question)
        self.assertEqual(code, 1, output)
        self.assertIn('(ambiguous): 3 routes tie', output)
        for row in self.manifest['routes'][:3]:
            self.assertIn('CANDIDATE ' + row['id'], output)
        self.assertNotIn('RULE ', output)
        self.assertNotIn('FILE OWNER SUMMARY COMPLETE', output)
        service = self.root / 'src/service.py'
        service.write_text(service.read_text(encoding='utf-8') + '\n# edit after index\n', encoding='utf-8')
        for selection in ([question], ['--file', 'src/service.py']):
            code, output = self.call('context', *selection)
            self.assertEqual(code, 1, output)
            self.assertIn('(stale_index)', output)
            self.assertNotIn('OWNER ', output)
            self.assertNotIn('SOURCE ', output)
            self.assertNotIn('FILE OWNER SUMMARY COMPLETE', output)

    def test_context_stale_file_reports_its_fingerprints_without_promoting_old_routes(self):
        index = self.root / 'docs/wiki/route-index.json'
        recorded_index = index.read_bytes()
        service = self.root / 'src/service.py'
        old_source = service.read_text(encoding='utf-8')
        new_source = old_source + '\n# changed after the index was built\n'
        service.write_text(new_source, encoding='utf-8')
        recorded, current = [hashlib.sha256(source.encode('utf-8')).hexdigest()
                             for source in (old_source, new_source)]
        code, output = self.call('context', '--file', 'src/service.py', '--file', 'src/service.py')
        self.assertEqual(code, 1, output)
        self.assertIn('(stale_index)', output)
        self.assertEqual(output.count('INPUT FINGERPRINT DIFFERS src/service.py'), 1)
        self.assertIn(f'indexed sha256 {recorded}', output)
        self.assertIn(f'current sha256 {current}', output)
        for stale_claim in ('OWNER ', 'RULE ', 'SOURCE ', 'NEXT READ: docs/wiki/interfaces.md'):
            self.assertNotIn(stale_claim, output)
        self.assertEqual(index.read_bytes(), recorded_index)
        self.assertEqual(service.read_text(encoding='utf-8'), new_source)

        code, output = self.call('context', '--file', 'src/client.py')
        self.assertEqual(code, 1, output)
        self.assertIn('(stale_index)', output)
        self.assertNotIn('INPUT FINGERPRINT DIFFERS', output)
        self.assertNotIn('src/service.py', output)

        invalid_indexes = ('{', '{"schema_version": 1, "routes": []}',
                           '{"schema_version": 2, "routes": [{"locations": null}]}')
        for invalid_index in invalid_indexes:
            index.write_text(invalid_index, encoding='utf-8')
            code, output = self.call('context', '--file', 'src/service.py')
            self.assertEqual(code, 1, output)
            self.assertIn('(stale_index)', output)
            self.assertNotIn('INPUT FINGERPRINT DIFFERS', output)

        inconsistent = json.loads(recorded_index)
        service_location = next(item for route in inconsistent['routes'] for item in route['locations']
                                if item['path'] == 'src/service.py')
        service_location['sha256'] = '0' * 64
        index.write_text(json.dumps(inconsistent), encoding='utf-8')
        code, output = self.call('context', '--file', 'src/service.py')
        self.assertEqual(code, 1, output)
        self.assertIn('(stale_index)', output)
        self.assertNotIn('INPUT FINGERPRINT DIFFERS', output)

        index.write_bytes(recorded_index)
        service.write_text(old_source, encoding='utf-8')
        code, output = self.call('context', '--file', 'src/service.py')
        self.assertEqual(code, 0, output)
        self.assertIn('FILE src/service.py: public-api, project-views', output)

    def test_context_stale_markdown_index_does_not_claim_source_drift(self):
        display = self.root / 'docs/wiki/route-index.md'
        display.write_text(display.read_text(encoding='utf-8') + '\n<!-- stale display -->\n', encoding='utf-8')
        code, output = self.call('context', '--file', 'src/service.py')
        self.assertEqual(code, 1, output)
        self.assertIn('(stale_index)', output)
        self.assertNotIn('INPUT FINGERPRINT DIFFERS', output)

    def test_context_stale_file_fingerprint_is_independent_of_source_selector(self):
        source = next(item for row in self.manifest['routes'] for item in row['sources']
                      if item['path'] == 'src/service.py')
        source.pop('symbol')
        source['needle'] = 'rows = source.list_articles(query)'
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(self.manifest), encoding='utf-8')
        arguments = ('context', '--file', 'src/service.py')
        code, output = self.call(*arguments)
        self.assertEqual(code, 1, output)
        self.assertIn('(stale_index)', output)
        self.assertNotIn('INPUT FINGERPRINT DIFFERS', output)

        self.assertEqual(self.call('build')[0], 0)
        service = self.root / 'src/service.py'
        service.write_text(service.read_text(encoding='utf-8') + '\n# edit with two distinct selectors\n',
                           encoding='utf-8')
        code, output = self.call(*arguments)
        self.assertEqual(code, 1, output)
        self.assertIn('(stale_index)', output)
        self.assertEqual(output.count('INPUT FINGERPRINT DIFFERS src/service.py'), 1)

    def test_context_continuation_retains_every_owner_and_rechecks_freshness(self):
        source = self.manifest['routes'][0]
        for number in range(18):
            row = {**source, 'id': f'shared-owner-{number}', 'title': '共享工作面 ' + str(number)}
            self.manifest['routes'].append(row)
        path = self.root / 'docs/wiki/routes.json'
        path.write_text(json.dumps(self.manifest, ensure_ascii=False), encoding='utf-8')
        self.assertEqual(self.call('build')[0], 0)
        selection = ('context', '--file', 'src/service.py')
        _, contents, summary_end = wiki.context_lines(self.root, wiki.load(self.root), None, ['src/service.py'])
        combined = ''
        cursor = None
        first_cursor = None
        completions = 0
        for _ in range(40):
            code, output = self.call(*selection, *(['--cursor', cursor] if cursor else []))
            self.assertEqual(code, 0, output)
            self.assertLessEqual(len(output.replace('\n', '\r\n').encode('utf-8')), 4000)
            self.assertLessEqual(len(output.splitlines()), 40)
            combined += output.split('--- CONTENT ---\n', 1)[1].rsplit('\n--- END CONTENT ---', 1)[0]
            completions += output.splitlines()[0].endswith(' | FILE OWNER SUMMARY COMPLETE')
            command = next((line for line in output.splitlines() if line.startswith('NEXT PART:')), '')
            if not command:
                break
            cursor = re.search(r'--cursor[\x27]? [\x27]?([A-Za-z0-9_=-]+)', command).group(1)
            first_cursor = first_cursor or cursor
        else:
            self.fail('Context never completed')
        self.assertIsNotNone(first_cursor)
        self.assertEqual(combined, '\n'.join(contents) + '\n')
        self.assertEqual(completions, 1)
        summary = combined[:summary_end]
        owner_line = next(line for line in summary.splitlines() if line.startswith('FILE src/service.py: '))
        self.assertEqual(owner_line.split(': ', 1)[1].split(', '),
                         ['public-api', 'project-views', *(f'shared-owner-{n}' for n in range(18))])
        code, output = self.call('context', '--file', 'src/client.py', '--cursor', first_cursor)
        self.assertEqual(code, 1)
        self.assertIn('changed cursor', output)
        source_file = self.root / 'src/service.py'
        source_file.write_text(source_file.read_text(encoding='utf-8') + '\n# cursor drift\n', encoding='utf-8')
        code, output = self.call(*selection, '--cursor', first_cursor)
        self.assertEqual(code, 1)
        self.assertIn('(stale_index)', output)
        self.assertNotIn('OWNER ', output)

    def test_find_accepts_adjacent_han_and_exact_ascii_alias(self):
        question = 'ArticleSource挂了会返回空列表吗？'
        code, result = self.call_json('find', question, '--json')
        self.assertEqual((code, result['owner']['route_id']), (0, 'public-api'))
        self.assertIn('Unavailable must not become an empty article list.', result['evidence']['rules'])
        for spelling in ('ArticleSource 挂了会返回空列表吗？', '如果ArticleSource挂了？'):
            with self.subTest(spelling=spelling):
                other_code, other = self.call_json('find', spelling, '--json')
                self.assertEqual((other_code, other), (0, result))
        for spelling in ('FakeArticleSource挂了？', 'ArticleSource2挂了？', 'ArticleSource_other挂了？',
                         'КArticleSource挂了？'):
            with self.subTest(spelling=spelling):
                other_code, other = self.call_json('find', spelling, '--json')
                self.assertEqual((other_code, other['reason']), (1, 'unknown'))
        control_code, control = self.call_json('find', '外部接口挂了会返回空列表吗？', '--json')
        self.assertEqual((control_code, control['owner']['route_id']), (0, 'public-api'))

    def test_find_preserves_curated_mixed_script_alias(self):
        self.manifest['routes'][0]['aliases'].append('文献API')
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(self.manifest), encoding='utf-8')
        self.assertEqual(self.call('build')[0], 0)
        code, result = self.call_json('find', '文献API挂了怎么办？', '--json')
        self.assertEqual((code, result['owner']['route_id']), (0, 'public-api'))

    def test_eval_witness_agreement_handles_adjacent_han_and_ascii(self):
        question = 'ArticleSource挂了会返回空列表吗？'
        path = self.ledger(header(), trial('mixed', question))
        code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
        agreement = result['tiers']['witnessed']['routing_agreement']
        self.assertEqual((code, agreement), (0, {'numerator': 1, 'denominator': 1, 'rate': 1.0}))

    def test_find_unknown_question_fails_closed_without_guessing(self):
        code, result = self.call_json('find', 'deploy the helm chart to kubernetes', '--json')
        self.assertEqual(code, 1)
        self.assertEqual(result, {'determinable': False, 'reason': 'unknown', 'detail': result['detail'], 'candidate_count': 0,
                                  'unverified_candidates': []})
        self.assertNotIn('owner', result)

    def test_find_fails_closed_on_stale_index_until_build(self):
        source = self.root / self.manifest['routes'][0]['sources'][1]['path']
        source.write_text('# moved\n' + source.read_text(encoding='utf-8'), encoding='utf-8')
        code, result = self.call_json('find', KNOWN, '--json')
        self.assertEqual((code, result['determinable'], result['reason']), (1, False, 'stale_index'))
        self.assertNotIn('owner', result)
        self.assertEqual(self.call('build')[0], 0)
        code, result = self.call_json('find', KNOWN, '--json')
        self.assertEqual((code, result['owner']['route_id']), (0, 'public-api'))

    def test_find_fails_closed_on_invalid_wiki(self):
        self.manifest['routes'][0]['sources'][1]['symbol'] = 'does_not_exist'
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(self.manifest), encoding='utf-8')
        code, result = self.call_json('find', KNOWN, '--json')
        self.assertEqual((code, result['reason']), (1, 'invalid_wiki'))
        self.assertIn('public-api', result['detail'])

    def test_find_without_wiki_reports_no_wiki_and_exit_2(self):
        empty = Path(self.temporary.name) / 'empty'
        empty.mkdir()
        code, result = self.call_json('find', KNOWN, '--json', root=empty)
        self.assertEqual((code, result['determinable'], result['reason'], result['error_code']), (2, False, 'no_wiki', 'helper_manifest_missing'))

    def test_find_tie_is_ambiguous_not_first_match(self):
        twin = dict(self.manifest['routes'][0], id='public-api-twin', title='Twin of public API')
        self.manifest['routes'].append(twin)
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(self.manifest), encoding='utf-8')
        self.assertEqual(self.call('build')[0], 0)
        code, result = self.call_json('find', 'ArticleSource', '--json')
        self.assertEqual((code, result['reason']), (1, 'ambiguous'))
        self.assertEqual(set(result['candidates']), {'public-api', 'public-api-twin'})

    # a project without a manifest that keeps its own wiki entry (R-33)

    def native_project(self):
        project = Path(self.temporary.name) / 'native'
        for name, content in {'docs/wiki/INDEX.md': '# Entry\n', 'src/units.py': 'def to_metres(feet):\n    return feet * 0.3048\n'}.items():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(content, encoding='utf-8', newline='\n')
        return project.resolve()

    def test_an_answer_without_a_manifest_says_nothing_was_looked_up(self):
        project = self.native_project()
        for args in (('query', 'convert feet to metres'), ('query', 'convert feet to metres', '--brief', '--json'),
                     ('context', 'convert feet to metres'), ('context', '--file', 'src/units.py')):
            with self.subTest(args=args):
                code, result = self.call_json(*args, root=project)
                self.assertEqual((code, result['error_code']), (2, 'helper_manifest_missing'))
                found = result.get('existing_implementations', {})
                self.assertEqual(found.get('status'), 'not_looked_up')
                self.assertIn('unknown, not absent', found['meaning'])
                registry, source = found['check_before_writing']
                self.assertIn('single-source or shared implementations', registry)
                self.assertIn('if it keeps one', registry)  # the helper looked for no such list and must not say there is one
                self.assertIn('search the source', source)
                self.assertEqual(set(found), {'status', 'meaning', 'check_before_writing'})
                self.assertNotRegex(json.dumps(found), r'\w[./\\]\w')  # no file or page is named, the project's entry included
                self.assertNotIn('owner', result)
                if args[0] == 'context':
                    self.assertEqual((result['determinable'], result['wiki'], result['find_gate']), (False, 'absent', 'closed'))

    def test_an_unrecognised_entry_does_not_silence_the_answer(self):
        project = self.native_project()
        (project / 'docs/wiki/INDEX.md').rename(project / 'docs/wiki/start-here.md')
        code, result = self.call_json('query', 'convert feet to metres', root=project)
        self.assertEqual((code, result['native_markers']), (2, []))
        self.assertEqual(result['existing_implementations']['status'], 'not_looked_up')

    def test_an_answer_without_a_manifest_keeps_its_earlier_fields(self):
        code, result = self.call_json('query', 'convert feet to metres', root=self.native_project())
        result.pop('existing_implementations', None)
        self.assertEqual((code, result), (2, {
            'valid': False, 'error_code': 'helper_manifest_missing',
            'error': 'No helper routes.json; use the project native router when it already has one',
            'native_markers': ['docs/wiki/INDEX.md'],
            'next_step': 'Run wiki.py adopt to see which existing pages already cite code and what the manifest form '
                         'still lacks; add --file PATH to scope it to this task. A project that runs its own wiki '
                         'router keeps it: use workflow.py prepare with explicit --files, a reviewed --native-argv '
                         'prefix and --runtime-input plus execution opt-in, and see the native-wiki-adoption guide.',
            'reference': 'references/native-wiki-adoption.md', 'native_execution': 'not performed'}))

    def test_find_without_a_manifest_says_nothing_about_implementations(self):
        code, result = self.call_json('find', 'convert feet to metres', '--json', root=self.native_project())
        self.assertEqual((code, result['reason']), (2, 'no_wiki'))
        self.assertNotIn('existing_implementations', result)

    def test_the_lookups_write_no_file(self):
        base = Path(self.temporary.name).resolve()
        skill, scratch = base / 'skill', base / 'scratch'
        shutil.copytree(REPO / 'project-wiki', skill, ignore=shutil.ignore_patterns('__pycache__'))
        scratch.mkdir()
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith('GIT_') and key not in ('PYTHONDONTWRITEBYTECODE', 'PYTHONPYCACHEPREFIX')}
        environment.update(TMPDIR=str(scratch), TEMP=str(scratch), TMP=str(scratch))

        def git(project, *args):
            subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false',
                            '-c', 'gc.auto=0', '-C', str(project), *args], check=True, capture_output=True, env=environment)

        def run(project, *args):
            return subprocess.run([sys.executable, str(skill / 'scripts/wiki.py'), args[0], '--root', str(project), *args[1:]],
                                  capture_output=True, text=True, encoding='utf-8', env=environment, cwd=scratch)

        def state():
            return {path.relative_to(base).as_posix(): (path.stat().st_mtime_ns, path.read_bytes() if path.is_file() else None)
                    for path in base.rglob('*')}

        native = self.native_project()
        for project, name, needle in ((self.root, 'src/service.py', 'def get_articles'), (native, 'src/units.py', 'def to_metres')):
            git(project, 'init', '-q')
            git(project, 'add', '-A')
            git(project, 'commit', '-q', '-m', 'start')
            missing = 2 if project == native else 0
            before = state()
            for args, code in ((('query', KNOWN), missing), (('query', KNOWN, '--brief', '--json'), missing), (('find', KNOWN), missing),
                               (('context', KNOWN), missing), (('context', '--file', name, '--history'), missing),
                               (('locate', '--file', name, '--needle', needle), 0)):
                with self.subTest(project=project.name, args=args):
                    result = run(project, *args)
                    self.assertNotIn('Traceback', result.stderr)
                    self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                    after = state()
                    self.assertEqual([path for path in sorted({*before, *after}) if before.get(path) != after.get(path)], [])
        before = state()
        (self.root / 'docs/wiki/route-index.md').unlink()
        self.assertEqual(run(self.root, 'build').returncode, 0)
        self.assertNotEqual(state(), before)  # the comparison sees a command that does write

    # status

    def test_status_gate_follows_index_freshness(self):
        code, result = self.call_json('status')
        self.assertEqual((code, result['find_gate'], result['route_count']), (0, 'open', 9))
        self.assertTrue(result['measurement'].startswith('not measured'))
        source = self.root / self.manifest['routes'][0]['sources'][1]['path']
        source.write_text(source.read_text(encoding='utf-8') + '\n# touched\n', encoding='utf-8')
        code, result = self.call_json('status')
        self.assertEqual((code, result['find_gate'], result['closed_reason']), (1, 'closed', 'stale_index'))

    # eval

    def test_eval_without_ledger_marks_witnessed_tiers_not_measured(self):
        code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'))
        self.assertEqual(code, 0)
        self.assertTrue(result['passed'])
        self.assertTrue(result['tiers']['fixture_reachability']['passed'])
        self.assertEqual(result['tiers']['fixture_reachability']['top1'], {'numerator': 24, 'denominator': 24, 'rate': 1.0})
        for tier in ('cold_discovery', 'eligible_use', 'time_savings', 'negative_controls'):
            self.assertEqual(result['tiers'][tier], 'not measured')
        self.assertFalse(result['ledger_supplied'])

    def test_compound_eval_does_not_treat_overlap_as_complete(self):
        report = {'passed': True, 'tasks': [
            {'id': 'compound', 'expected': ['A', 'B'], 'actual': ['A', 'C'],
             'top2': True, 'locations_ok': True}
        ]}
        with patch.object(wiki, 'evaluate', return_value=report):
            alternative = wiki.tiered_eval(self.root, self.manifest, {})
            result = wiki.tiered_eval(self.root, {'routes': [{'id': 'A'}, {'id': 'B'}, {'id': 'C'}]},
                                      {'tasks': [{'id': 'compound', 'required_routes': ['A', 'B']}]})
        self.assertTrue(alternative['passed'])
        self.assertEqual(alternative['tiers']['fixture_reachability']['compound_cases'], [])
        fixture = result['tiers']['fixture_reachability']
        self.assertFalse(result['passed'])
        self.assertTrue(fixture['tasks'][0]['top2'])
        self.assertTrue(fixture['tasks'][0]['locations_ok'])
        self.assertEqual(fixture['compound_cases'], [
            {'id': 'compound', 'missing_routes': ['B'], 'unexpected_routes': ['C'], 'passed': False}
        ])
        self.assertEqual(fixture['compound_exact'], {'numerator': 0, 'denominator': 1, 'rate': 0.0})

    def test_eval_with_vetted_ledger_reports_each_tier_with_denominators(self):
        other = 'What if an external source has no counts capability?'
        path = self.ledger(header(), baseline('b1', KNOWN, 45), baseline('b2', other, 30),
                           trial('t1', KNOWN, seconds=12, baseline_id='b1'),
                           trial('t2', other, route='external-source', seconds=20, baseline_id='b2', witness='self'),
                           trial('t3', 'rotate the archive key', route=None, eligible=False),
                           trial('t4', KNOWN, route=None, condition='stale'),
                           trial('t5', KNOWN, route=None, condition='no-wiki'))
        code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
        self.assertEqual(code, 0)
        tiers = result['tiers']
        self.assertEqual(tiers['cold_discovery'], {'numerator': 1, 'denominator': 1, 'rate': 1.0})
        self.assertEqual(tiers['eligible_use'], {'numerator': 2, 'denominator': 2, 'rate': 1.0})
        self.assertEqual(tiers['time_savings'], 'not measured')
        self.assertEqual(tiers['negative_controls'], {'stale': {'numerator': 1, 'denominator': 1, 'rate': 1.0},
                                                      'no-wiki': {'numerator': 1, 'denominator': 1, 'rate': 1.0}})
        witnessed = tiers['witnessed']
        self.assertEqual(witnessed['self_witnessed_discovery'], {'numerator': 1, 'denominator': 1, 'rate': 1.0})
        self.assertEqual(witnessed['unknown_under_wiki'], {'count': 1})
        self.assertEqual(witnessed['routing_agreement'], {'numerator': 2, 'denominator': 2, 'rate': 1.0})
        self.assertTrue(witnessed['probe_validated'])
        self.assertEqual(witnessed['control_anomalies'], [])
        self.assertTrue(result['ledger_supplied'])
        self.assertNotIn(path.as_posix(), json.dumps(result))

    def test_eval_ledger_without_pairs_or_controls_makes_no_savings_claim(self):
        path = self.ledger(header(), trial('t1', KNOWN, witness='self'))
        code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
        self.assertEqual(code, 0)
        tiers = result['tiers']
        self.assertEqual(tiers['cold_discovery'], 'not measured')
        self.assertEqual(tiers['time_savings'], 'not measured')
        self.assertEqual(tiers['negative_controls'], {'stale': 'not measured', 'no-wiki': 'not measured'})
        self.assertFalse(tiers['witnessed']['probe_validated'])

    def test_discovery_is_not_use_and_one_clean_control_is_not_validation(self):
        path = self.ledger(header(), trial('t1', KNOWN, used=False),
                           trial('t2', KNOWN, route=None, condition='stale'))
        code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
        self.assertEqual(code, 0)
        self.assertEqual(result['tiers']['cold_discovery']['numerator'], 1)
        self.assertEqual(result['tiers']['eligible_use']['numerator'], 0)
        self.assertFalse(result['tiers']['witnessed']['probe_validated'])

    def test_eval_control_that_finds_a_route_is_an_anomaly_not_validation(self):
        path = self.ledger(header(), trial('t1', KNOWN), trial('t2', KNOWN, condition='no-wiki'))
        code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
        self.assertEqual(code, 0)
        witnessed = result['tiers']['witnessed']
        self.assertEqual(witnessed['control_anomalies'], ['no-wiki'])
        self.assertFalse(witnessed['probe_validated'])
        self.assertEqual(result['tiers']['negative_controls']['no-wiki'], {'numerator': 0, 'denominator': 1, 'rate': 0.0})

    def test_eval_rejects_defective_ledgers_without_partial_results(self):
        cases = {
            'empty': [],
            'missing_header': [trial('t1', KNOWN)],
            'second_header': [header(), header()],
            'project_mismatch': [header(project='Another project'), trial('t1', KNOWN)],
            'private_data_class': [header(data_class='private'), trial('t1', KNOWN)],
            'unexpected_field': [header(), trial('t1', KNOWN, transcript='raw')],
            'missing_field': [header(), {key: value for key, value in trial('t1', KNOWN).items() if key != 'witness'}],
            'duplicate_id': [header(), trial('t1', KNOWN), trial('t1', KNOWN)],
            'id_shared_with_baseline': [header(), baseline('x', KNOWN), trial('x', KNOWN)],
            'unknown_route': [header(), trial('t1', KNOWN, route='no-such-route')],
            'found_without_route': [header(), dict(trial('t1', KNOWN, route=None), found=True)],
            'route_without_found': [header(), dict(trial('t1', KNOWN), found=False)],
            'reused_baseline': [header(), baseline('b1', KNOWN), trial('t1', KNOWN, baseline_id='b1'), trial('t2', KNOWN, baseline_id='b1')],
            'contradictory_use': [header(), trial('t1', KNOWN, route=None, used=True)],
            'huge_seconds': [header(), trial('t1', KNOWN, seconds=10**400)],
            'nonscalar_condition': [header(), dict(trial('t1', KNOWN), condition=['wiki'])],
            'dangling_baseline': [header(), trial('t1', KNOWN, baseline_id='b9')],
            'baseline_query_mismatch': [header(), baseline('b1', 'another question'), trial('t1', KNOWN, baseline_id='b1')],
            'unknown_record': [header(), {'record': 'session', 'id': 's1'}],
            'bad_condition': [header(), trial('t1', KNOWN, condition='prod')],
            'negative_seconds': [header(), trial('t1', KNOWN, seconds=-1)],
            'boolean_seconds': [header(), trial('t1', KNOWN, seconds=True)],
        }
        for name, records in cases.items():
            with self.subTest(name):
                path = self.ledger(*records)
                code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
                self.assertEqual(code, 1)
                self.assertEqual(set(result), {'valid', 'error'})
                self.assertFalse(result['valid'])
                self.assertIn('ledger', result['error'])
        path = self.root / 'ledger.jsonl'
        path.write_text(json.dumps(header()) + '\n\n' + json.dumps(trial('t1', KNOWN)) + '\n', encoding='utf-8')
        code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
        self.assertEqual((code, result['valid']), (1, False))
        self.assertIn('line 2: blank line', result['error'])
        path.write_text('{not json\n', encoding='utf-8')
        code, result = self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
        self.assertEqual((code, result['valid']), (1, False))
        self.assertIn('line 1: invalid JSON', result['error'])

    def eval_in(self, visibility, *records, days_ago=1):
        """What eval answers on these records in a project whose manifest states this visibility, or none."""
        manifest = json.loads(json.dumps(self.manifest))
        manifest.pop('repository', None)
        if visibility == 'a block without one':
            manifest['repository'] = {'allowed': []}
        elif visibility is not None:
            manifest['repository'] = {'visibility': visibility, 'basis': 'repository metadata',
                                      'observed_at': (wiki.visibility_today() - timedelta(days=days_ago)).isoformat()}
        (self.root / 'docs/wiki/routes.json').write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
        self.assertEqual(self.call('build')[0], 0)
        return self.call_json('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(self.ledger(*records)))

    def test_private_repository_accepts_private_records(self):
        """S-50, and the observation of exactly 30 days that S-54 still counts as valid."""
        for days_ago in (0, 30):
            with self.subTest(days_ago=days_ago):
                code, result = self.eval_in('private', header(data_class='private'), trial('t1', KNOWN), days_ago=days_ago)
                self.assertEqual((code, result.get('error')), (0, None))
                self.assertEqual(result['tiers']['witnessed']['data_class'], 'private')
                self.assertEqual(result['tiers']['cold_discovery']['numerator'], 1)
        code, result = self.eval_in('private', header(data_class='private', predicate_version='DO_NOT_ECHO'),
                                    trial('DO_NOT_ECHO', 'DO_NOT_ECHO'))
        self.assertEqual(code, 0)
        self.assertNotIn('DO_NOT_ECHO', json.dumps(result))

    def test_private_records_are_refused_where_the_repository_is_not_stated_private(self):
        """S-51, S-63, S-652 and S-653."""
        for visibility, days_ago in (('public', 1), ('internal', 1), ('private', 31), (None, 1), ('a block without one', 1)):
            with self.subTest(visibility=visibility, days_ago=days_ago):
                code, result = self.eval_in(visibility, header(data_class='private'), trial('t1', KNOWN), days_ago=days_ago)
                self.assertEqual((code, set(result), result['valid']), (1, {'valid', 'error'}, False))
                self.assertIn('ledger line 1: data_class private needs a manifest that states the repository private', result['error'])

    def test_a_private_repository_keeps_every_other_rule_of_the_ledger(self):
        """S-52 and S-654."""
        for name, records, reason in (
                ('unexpected field', [header(data_class='private'), trial('t1', KNOWN, transcript='raw')], 'line 2: trial fields must be exactly'),
                ('unexpected field of the header', [header(data_class='private', transcript='raw')], 'line 1: ledger fields must be exactly'),
                ('second header', [header(data_class='private'), header(data_class='private')], 'line 2: ledger header must be'),
                ('long line', [header(data_class='private'), trial('t1', 'x' * 4096)], 'line 2: record exceeds 4096'),
                ('another class', [header(data_class='internal'), trial('t1', KNOWN)], 'line 1: data_class must be'),
                ('a class in capitals', [header(data_class='Private'), trial('t1', KNOWN)], 'line 1: data_class must be'),
                ('a class with a blank', [header(data_class=' private'), trial('t1', KNOWN)], 'line 1: data_class must be'),
                ('a class that is no text', [header(data_class=['private']), trial('t1', KNOWN)], 'line 1: data_class must be')):
            with self.subTest(name):
                code, result = self.eval_in('private', *records)
                self.assertEqual((code, set(result)), (1, {'valid', 'error'}))
                self.assertIn(reason, result['error'])

    def test_ledger_rejects_without_echoing_values_and_wrong_owner_does_not_validate(self):
        path = self.ledger(header(project='DO_NOT_ECHO'), trial('t1', KNOWN))
        args = ('eval', '--tasks', str(REPO / 'evals/tasks.json'), '--ledger', str(path))
        code, output = self.call(*args)
        self.assertEqual(code, 1)
        self.assertNotIn('DO_NOT_ECHO', output)
        self.assertNotIn(str(path), output)
        path.write_text('{"record":"ledger","record":"ledger"}', encoding='utf-8')
        code, output = self.call(*args)
        self.assertEqual(code, 1)
        self.assertIn('duplicate field', output)
        path = self.ledger(header(predicate_version='DO_NOT_ECHO'),
                           trial('DO_NOT_ECHO', KNOWN, route='external-source'),
                           trial('t2', KNOWN, route=None, condition='stale'),
                           trial('t3', KNOWN, route=None, condition='no-wiki'))
        code, output = self.call(*args)
        self.assertEqual(code, 0)
        self.assertNotIn('DO_NOT_ECHO', output)
        self.assertFalse(json.loads(output)['tiers']['witnessed']['probe_validated'])

    def test_non_opted_in_commands_never_start_subprocesses(self):
        code, output = self.call('evaluate', '--tasks', str(REPO / 'evals/tasks.json'))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output), wiki.evaluate(self.root, self.manifest, wiki.read_json(REPO / 'evals/tasks.json')))
        source = HELPER.read_text(encoding='utf-8')
        self.assertNotIn('import os', source)
        with mock.patch.object(wiki.subprocess, 'run', side_effect=AssertionError('No Git/project process without opt-in')):
            for args in [('evaluate', '--tasks', str(REPO / 'evals/tasks.json')), ('find', KNOWN),
                         ('status',), ('check',), ('build',), ('query', KNOWN), ('audit',), ('list',), ('task',)]:
                with self.subTest(command=args[0]):
                    self.assertEqual(self.call(*args)[0], 0)


if __name__ == '__main__':
    unittest.main()
