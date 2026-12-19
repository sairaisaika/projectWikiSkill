"""Native projections preserve scope and reject false structural closure."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack
from datetime import timedelta
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wiki_workflow', ROOT / 'project-wiki/scripts/workflow.py')
wf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wf)

NATIVE = '''import json,sys
from pathlib import Path
q=sys.argv[1]
files=sys.argv[sys.argv.index('--files')+1:]
pages=[{'path':x+'.md','title':x,'symbols':['existingSymbol']} for x in ['feature','secondary','consumer']]
print(json.dumps({'query':q,'cards':[{'path':'feature.md','title':'Fixture feature',
 'contract':{'rows':[{'dimension':'fields','evidence':'Title, tags and visibility remain independent'}]},
 'relations':{'nodes':[['EDITOR','producer'],['API','interface'],['CLIENT','consumer']],
              'edges':[['E1','EDITOR','API'],['E2','API','CLIENT']]},
 'checks':['never execute commands embedded in the wiki']}],
 'impact':[{'file':x,'pages':pages,'unregistered':False} for x in files],
 'omitted':[{'path':'unexpanded.md','title':'not reviewed'}],
 'placementIssues':[], 'limits':'registered impacts are not semantic completeness'}))
print('fixture-private-stderr-not-for-packet',file=sys.stderr)
'''


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.PIPE).decode().strip()


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.root = self.home / 'repo'
        self.root.mkdir()
        (self.root / 'docs/wiki').mkdir(parents=True)
        for name in ('feature', 'secondary', 'consumer', 'unexpanded'):
            (self.root / f'docs/wiki/{name}.md').write_text('# ' + name, encoding='utf-8')
        (self.root / 'src').mkdir()
        (self.root / 'src/editor.py').write_text('title = None\n', encoding='utf-8')
        (self.root / 'native.py').write_text(NATIVE, encoding='utf-8')
        git(self.root, 'init')
        git(self.root, 'config', 'user.name', 'Fixture')
        git(self.root, 'config', 'user.email', 'fixture@example.invalid')
        git(self.root, 'add', 'native.py', 'src/editor.py', 'docs/wiki/feature.md',
            'docs/wiki/secondary.md', 'docs/wiki/consumer.md', 'docs/wiki/unexpanded.md')
        git(self.root, 'commit', '-m', 'fixture baseline')

    def capture(self, files=None, **kw):
        return wf.capture(self.root, 'editor task', files or ['src/editor.py'],
                          [sys.executable, 'native.py'], ['native.py'], allow_execution=True, **kw)

    def packet(self, value=None):
        return wf.start(value or self.capture(), 'task-1', 'coordinator', 'Keep rich editing in a compact surface',
                        ['src/editor.py'], ['source and behavior evidence'], ['title', 'tags', 'visibility'])

    def review(self):
        return {'pages': {x+'.md': {'status':'no_update', 'reason':'source rule remains unchanged'}
                          for x in ['feature','secondary','consumer']},
                'capabilities': {x:{'status':'source_verified','reason':'inspected same source entry',
                                   'references':['src/editor.py']} for x in ['title','tags','visibility']},
                'handoff': {'remaining':['real UI/runtime acceptance'], 'next_safe_action':'Run the actual editor flow'}}

    def change(self):
        (self.root / 'src/editor.py').write_text('title = "present"\n', encoding='utf-8')

    def test_capture_keeps_all_satellites_contracts_relations_and_omissions(self):
        capture = self.capture()
        self.assertEqual(len(capture['native_report']['impact'][0]['pages']), 3)
        self.assertEqual(len(capture['native_report']['cards'][0]['relations']['edges']), 2)
        self.assertEqual(capture['native_report']['omitted'][0]['title'], 'not reviewed')
        self.assertNotIn('fixture-private-stderr-not-for-packet', json.dumps(capture))
        self.assertGreater(capture['native_stderr_bytes'], 0)
        self.assertEqual(capture['evidence']['agent_use'], 'unverified')
        self.assertFalse((self.root / 'commands-were-executed').exists())

    def test_native_execution_requires_explicit_caller_opt_in(self):
        with self.assertRaisesRegex(ValueError, 'explicit opt-in'):
            wf.capture(self.root,'q',[],[sys.executable,'native.py'],['native.py'])

    def test_capture_rejects_omitted_file_not_just_wrong_counts(self):
        native = self.root / 'native.py'
        native.write_text(NATIVE.replace("'impact':[{'file':x,'pages':pages,'unregistered':False} for x in files]",
                                         "'impact':[]"), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'omitted or substituted'):
            self.capture()

    def test_source_or_wiki_drift_prevents_new_dispatch(self):
        capture = self.capture()
        self.change()
        with self.assertRaisesRegex(ValueError, 'source files changed'):
            self.packet(capture)
        capture = self.capture()
        (self.root / 'docs/wiki/consumer.md').write_text('changed rules',encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'stale'):
            self.packet(capture)

    def test_lost_satellite_in_a_saved_projection_is_not_silently_accepted(self):
        captured=self.capture()
        captured['native_report']['impact'][0]['pages'].pop()
        with self.assertRaisesRegex(ValueError,'changed after capture'):
            self.packet(captured)

    def test_explicit_index_and_exact_expansions_retain_every_native_record(self):
        packet = self.packet()
        index = wf.task_view(packet, 'index')
        self.assertNotIn('native_context', index)
        self.assertEqual(index['native_index']['files'][0]['satellite_count'], 3)
        self.assertEqual(index['native_index']['omitted_candidates'][0]['path'], 'unexpanded.md')
        feature = wf.task_view(packet, 'feature', 'feature.md')
        self.assertEqual(feature['native_context']['cards'], packet['context']['native_report']['cards'])
        impact = wf.task_view(packet, 'impact', 'src/editor.py')
        self.assertEqual(impact['native_context']['impact'], packet['context']['native_report']['impact'])
        with self.assertRaisesRegex(ValueError, 'exact feature or file'):
            wf.task_view(packet, 'impact', 'missing.py')

    def test_index_does_not_pretend_to_deliver_full_context(self):
        view = wf.task_view(self.packet(), 'index')
        self.assertIn('not delivered', view['expansion']['reading_state'])
        self.assertEqual(view['capabilities'], ['title', 'tags', 'visibility'])

    def test_reading_views_expose_existing_wiki_path_basis_without_rewriting_keys(self):
        packet = self.packet()
        for view, selected in [('index', None), ('feature', 'feature.md'),
                               ('impact', 'src/editor.py'), ('all', None)]:
            for saved in (False, True):
                shown = wf.task_view(packet, view, selected, snapshot_only=saved)
                self.assertEqual(shown['wiki_root'], packet['context']['wiki_root'])
                self.assertEqual(shown['path_bases']['wiki_pages'], 'root / wiki_root')
                if view in ('feature', 'all'):
                    self.assertEqual(shown['native_context']['cards'][0]['path'], 'feature.md')

    def test_custom_wiki_root_identifies_the_real_page_instead_of_a_root_decoy(self):
        custom = self.root / 'knowledge' / 'manual'
        custom.parent.mkdir()
        (self.root / 'docs/wiki').rename(custom)
        (self.root / 'feature.md').write_text('wrong root-level decoy', encoding='utf-8')
        captured = self.capture(wiki_root='knowledge/manual')
        packet = self.packet(captured)
        with patch.object(wf, 'check_capture', side_effect=AssertionError('no live check')):
            shown = wf.task_view(packet, 'index', snapshot_only=True)
        path = self.root / shown['wiki_root'] / shown['native_index']['features'][0]['path']
        self.assertEqual(path.read_text(encoding='utf-8'), '# feature')
        self.assertNotEqual(path, self.root / 'feature.md')

    def test_snapshot_path_basis_keeps_foreign_strings_and_missing_root_unknown(self):
        packet = self.packet()
        packet['root'] = '/foreign/checkout'
        packet['context']['wiki_root'] = 'knowledge/手册'
        with patch.object(wf, 'check_capture', side_effect=AssertionError('no live check')):
            shown = wf.task_view(packet, 'index', snapshot_only=True)
            self.assertEqual(shown['root'], '/foreign/checkout')
            self.assertEqual(shown['wiki_root'], 'knowledge/手册')
            packet['context'].pop('wiki_root')
            self.assertIsNone(wf.task_view(packet, 'index', snapshot_only=True)['wiki_root'])

    def test_snapshot_view_does_not_attempt_live_checks_or_commands(self):
        packet = self.packet()
        with ExitStack() as stack:
            spies = [stack.enter_context(patch.object(wf, name, side_effect=AssertionError('No live input access')))
                     for name in ('check_capture', 'git', 'input_snapshot', 'peer_snapshot', 'source_hash', 'artifact_snapshot')]
            spies.extend(stack.enter_context(patch.object(wf.subprocess, name, side_effect=AssertionError('No commands')))
                         for name in ('run', 'check_output'))
            shown = wf.task_view(packet, 'index', snapshot_only=True)
        self.assertTrue(all(spy.call_count == 0 for spy in spies))
        self.assertIn('not checked', shown['freshness'])
        self.assertFalse(shown['view_observation']['current_inputs_checked'])
        self.assertEqual(shown['native_index']['omitted_candidates'], packet['context']['native_report']['omitted'])
        self.assertEqual(shown['allowed_files'], packet['allowed_files'])

    def test_snapshot_expansions_keep_mode_and_original_native_records(self):
        packet = self.packet()
        native = packet['context']['native_report']
        index = wf.task_view(packet, 'index', snapshot_only=True)
        for name in ('feature', 'impact', 'all'):
            self.assertIn('--snapshot-only', index['expansion'][name])
        for view, selected, key in [('feature', 'feature.md', 'cards'), ('impact', 'src/editor.py', 'impact'), ('all', None, None)]:
            shown = wf.task_view(packet, view, selected, snapshot_only=True)
            self.assertIn('not checked', shown['freshness'])
            self.assertEqual(shown['native_context'] if key is None else shown['native_context'][key], native if key is None else native[key])
            self.assertEqual(shown['native_workflow'], index['native_workflow'])
            self.assertEqual(shown['native_source_comparison'], index['native_source_comparison'])

    def test_snapshot_is_not_a_fresh_dispatch_or_artifact_observation(self):
        evidence = self.home / 'old-result.json'
        evidence.write_text('{"result":"old failure"}', encoding='utf-8')
        packet = self.packet(self.capture(preserve_artifacts=[str(evidence.resolve())]))
        saved = copy.deepcopy(packet['context']['preserved_artifact_hashes'])
        evidence.write_text('{"result":"changed"}', encoding='utf-8')
        self.change()
        shown = wf.task_view(packet, 'all', snapshot_only=True)
        self.assertEqual(shown['artifact_preservation']['captured_sha256'], saved)
        self.assertFalse(shown['view_observation']['current_inputs_checked'])
        self.assertIn('historical', wf.task_view(packet)['freshness'])
        with self.assertRaisesRegex(ValueError, 'artifact changed'):
            wf.delegate(packet, 'worker', 'new-task', ['src/editor.py'])

    def test_snapshot_cli_works_without_git_and_is_not_a_dispatch_switch(self):
        packet = self.home / 'task.json'
        packet.write_text(json.dumps(self.packet()), encoding='utf-8')
        script = ROOT / 'project-wiki/scripts/workflow.py'
        result = subprocess.run([sys.executable, str(script), 'show', '--packet', str(packet), '--snapshot-only'],
                                env={**os.environ, 'PATH': ''}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        shown = json.loads(result.stdout)
        self.assertIn('not checked', shown['freshness'])
        self.assertFalse(shown['view_observation']['current_inputs_checked'])
        rejected = subprocess.run([sys.executable, str(script), 'delegate', '--packet', str(packet),
                                   '--task-id', 'child', '--owner', 'worker', '--read-only',
                                   '--output', str(self.home / 'child.json'), '--snapshot-only'], capture_output=True, text=True)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn('unrecognized arguments: --snapshot-only', rejected.stderr)
        self.assertFalse((self.home / 'child.json').exists())

    def test_snapshot_keeps_foreign_host_artifact_paths_as_unchecked_data(self):
        packet = self.packet()
        foreign = '/peer/private/old-result.json' if os.name == 'nt' else 'C:/peer/private/old-result.json'
        packet['context']['preserve_artifacts'] = [foreign]
        packet['context']['preserved_artifact_hashes'] = {foreign: '0' * 64}
        shown = wf.task_view(packet, 'all', snapshot_only=True)
        self.assertEqual(shown['artifact_preservation']['paths'], [foreign])
        self.assertEqual(shown['artifact_preservation']['captured_sha256'], {foreign: '0' * 64})
        self.assertEqual(shown['artifact_preservation']['status'], 'captured_snapshot')
        self.assertIn('not performed', shown['artifact_preservation']['local_path_validation'])
        with self.assertRaisesRegex(ValueError, 'absolute paths'):
            wf.delegate(packet, 'worker', 'child', ['src/editor.py'])

    def test_snapshot_display_does_not_relax_readonly_scope_validation(self):
        packet = self.packet()
        packet['access'] = 'read_only'
        with self.assertRaisesRegex(ValueError, 'access scope'):
            wf.task_view(packet, 'index', snapshot_only=True)

    def test_snapshot_qualifies_saved_source_comparison_without_rewriting_it(self):
        packet = self.packet()
        saved = copy.deepcopy(packet['context']['native_source_comparison'])
        for view, selected in [('index', None), ('feature', 'feature.md'),
                               ('impact', 'src/editor.py'), ('all', None)]:
            shown = wf.task_view(packet, view, selected, snapshot_only=True)
            self.assertEqual(shown['native_source_comparison'], saved)
            observation = shown['native_source_comparison_observation']
            self.assertEqual(observation['record_time'], 'capture')
            self.assertFalse(observation['current_check_attempted'])
            self.assertIn('not a current match', observation['meaning'])
        self.assertEqual(packet['context']['native_source_comparison'], saved)
        self.assertNotIn('native_source_comparison_observation', wf.task_view(packet))

    def test_snapshot_does_not_replace_default_live_check(self):
        packet = self.packet()
        current = wf.task_view(packet, 'index')
        self.assertTrue(current['view_observation']['current_check_attempted'])
        self.assertTrue(current['view_observation']['current_inputs_checked'])
        with patch.object(wf, 'git', side_effect=PermissionError('Reader cannot invoke Git')) as attempted:
            historical = wf.task_view(packet, 'index')
        self.assertGreater(attempted.call_count, 0)
        self.assertIn('historical', historical['freshness'])
        self.assertTrue(historical['view_observation']['current_check_attempted'])
        self.assertFalse(historical['view_observation']['current_inputs_checked'])

    def test_native_workflow_reaches_index_exact_views_and_delegation_without_execution(self):
        native = self.root / 'native.py'
        native.write_text(NATIVE.replace("'placementIssues':[]", "'workflow':{'authority':'native.py','acknowledgement':{'format':'Reviewed: <page> (reason)'},'finish':{'argv':['never-run-native-finish']}}, 'placementIssues':[]"), encoding='utf-8')
        packet = self.packet()
        expected = packet['context']['native_report']['workflow']
        for view, selected in [('index', None), ('feature', 'feature.md'), ('impact', 'src/editor.py'), ('all', None)]:
            self.assertEqual(wf.task_view(packet, view, selected)['native_workflow'], expected)
        child = wf.delegate(packet, 'child', 'worker', ['src/editor.py'])
        self.assertEqual(wf.task_view(child, 'index')['native_workflow'], expected)
        self.assertFalse((self.root / 'never-run-native-finish').exists())

    def read_text_parts(self, argv):
        import re
        parts, content, cursor = [], '', []
        while True:
            shown = subprocess.run(argv + cursor, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(shown.returncode, 0, shown.stdout + shown.stderr)
            self.assertLessEqual(len(shown.stdout.encode('utf-8')), 4000)
            self.assertLessEqual(len(shown.stdout.splitlines()), 40)
            parts.append(shown.stdout)
            content += shown.stdout.split('--- CONTENT ---\n', 1)[1].rsplit('\n--- END CONTENT ---', 1)[0]
            token = re.findall(r"--cursor'?\s+'?([A-Za-z0-9_=-]+)", shown.stdout)
            if not token:return parts, content
            cursor = ['--cursor', token[-1]]

    def test_packet_narrow_text_is_a_compact_projection_and_json_stays_complete(self):
        import shlex
        native = self.root / 'native.py'
        native.write_text(NATIVE.replace("'placementIssues':[]", "'workflow':{'authority':['scripts/gate-%d.ts'%i for i in range(60)],'finish':{'argv':['never-run-native-finish']}}, 'placementIssues':[]"), encoding='utf-8')
        peer = self.home / 'peer-checkout'
        peer.mkdir()
        (peer / 'app.ts').write_text('peer\n', encoding='utf-8')
        git(peer, 'init')
        git(peer, 'config', 'user.name', 'Fixture')
        git(peer, 'config', 'user.email', 'fixture@example.invalid')
        git(peer, 'add', 'app.ts')
        git(peer, 'commit', '-m', 'peer baseline')
        edit = self.packet(self.capture(peers={'mobile': str(peer)}))
        # A saved unavailable peer has no captured head; snapshot text keeps it unknown.
        unknown = copy.deepcopy(edit)
        unknown['context']['peers']['mobile'].update(available=False, head=None)
        reviewer = wf.start(self.capture(), 'review-1', 'coordinator', 'Review only', [], ['source evidence'], ['title'], read_only=True)
        script = ROOT / 'project-wiki/scripts/workflow.py'
        folder = self.home / "it's a packet dir"
        folder.mkdir()
        cases = [(edit, 'impact', 'src/editor.py', 'impact'), (edit, 'feature', 'feature.md', 'cards'),
                 (reviewer, 'impact', 'src/editor.py', 'impact'), (unknown, 'impact', 'src/editor.py', 'impact')]
        for number, (value, view, selected, key) in enumerate(cases):
            packet = (folder / f'task {number}.json')
            packet.write_text(json.dumps(value), encoding='utf-8')
            source = str(packet.resolve())
            argv = [sys.executable, str(script.resolve()), 'show', '--packet', source, '--view', view, '--path', selected, '--snapshot-only']
            full = wf.task_view(value, view, selected, snapshot_only=True)
            exported = subprocess.run(argv + ['--format', 'json'], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(exported.returncode, 0, exported.stdout + exported.stderr)
            # --format json remains the complete machine contract, byte for byte.
            self.assertEqual(exported.stdout, json.dumps(full, ensure_ascii=False, indent=2) + '\n')
            parts, content = self.read_text_parts(argv + ['--format', 'text'])
            shown = json.loads(content)
            # The whole selected record, satellites and unregistered facts are kept.
            self.assertEqual(shown['native_context'], full['native_context'])
            self.assertEqual(shown['native_context'][key], value['context']['native_report'][key][:1] if key == 'cards' else value['context']['native_report'][key])
            for name in ('task_id', 'access', 'freshness', 'expansion', 'path_bases', 'wiki_root', 'root', 'base_sha'):
                self.assertEqual(shown[name], full[name])
            self.assertFalse(shown['current_inputs_checked'])
            saved_peers = value['context']['peers']
            self.assertEqual(shown['peers'], {alias: {'root': row['root'], 'available': row['available'], 'head': row['head'] or 'unknown'}
                                              for alias, row in saved_peers.items()})
            if value is edit:
                self.assertEqual(shown['peers']['mobile']['head'], git(peer, 'rev-parse', 'HEAD'))
            if value is unknown:
                self.assertEqual(shown['peers']['mobile'], {'root': saved_peers['mobile']['root'], 'available': False, 'head': 'unknown'})
            self.assertEqual(shown['access_scope']['limits'], full['limits'])
            self.assertIn('not a filesystem sandbox', shown['access_scope']['limits'])
            self.assertEqual(shown['access_scope']['edit_scope_file_count'], len(value['allowed_files']))
            self.assertNotIn('selected_file_allowed', shown['access_scope'])
            if view == 'impact':
                # Read-only review reads the file but never has it in edit scope.
                self.assertIs(shown['access_scope']['selected_file_writable'], value['access'] == 'edit')
            if value['access'] == 'read_only':
                self.assertEqual(shown['access_scope']['edit_scope_file_count'], 0)
                self.assertEqual(shown['read_only_baseline']['status'], full['read_only_baseline']['status'])
                self.assertFalse(shown['read_only_baseline']['completion_certificate'])
            # The envelope is named once with existing readers, not repeated.
            for name in ('native_workflow', 'allowed_files', 'acceptance', 'capabilities', 'outcome', 'return_requirements',
                         'artifact_preservation', 'native_source_comparison', 'review_preparation'):
                self.assertNotIn(name, shown)
                self.assertIn(name, shown['not_repeated']['keys'])
            base = [sys.executable, str(script.resolve()), 'show', '--packet', source]
            pointers = {'envelope': base + ['--view', 'index', '--snapshot-only', '--format', 'text'],
                        'complete_view': base + ['--view', view, '--path', selected, '--snapshot-only', '--format', 'json']}
            for name, expected in pointers.items():
                # The existing host quoting contract, with the actual packet and path.
                self.assertEqual(shown['not_repeated']['read'][name], wf.reading_module().shell_command(expected))
            if os.name != 'nt':
                index = subprocess.run(shlex.split(shown['not_repeated']['read']['envelope']), capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(index.returncode, 0, index.stdout + index.stderr)
                self.assertTrue(index.stdout.startswith('DISPLAY 0:'))
                self.assertLessEqual(len(index.stdout.encode('utf-8')), 4000)
                self.assertIn('"native_index"', index.stdout)
                complete = subprocess.run(shlex.split(shown['not_repeated']['read']['complete_view']), capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(complete.stdout, exported.stdout)
            self.assertNotIn('<same-', content)
            self.assertNotIn('gate-0.ts', content)
            self.assertLess(sum(len(p.encode('utf-8')) for p in parts), len(exported.stdout.encode('utf-8')))
            self.assertIn('"native_context"', parts[0])
            if value is reviewer:
                # Simulate a tool-cache path without installing a second interpreter.
                long_executable = str(self.home / ('python-runner-' + 'x' * 150) / 'python')
                wrapper = ('import runpy, sys; '
                           'sys.executable = sys.argv.pop(1); sys.argv.pop(0); '
                           'runpy.run_path(sys.argv[0], run_name="__main__")')
                long_argv = [sys.executable, '-c', wrapper, long_executable, *argv[1:]]
                long_parts, long_content = self.read_text_parts(long_argv + ['--format', 'text'])
                self.assertLess(sum(len(p.encode('utf-8')) for p in long_parts), len(exported.stdout.encode('utf-8')))
                long_shown = json.loads(long_content)
                self.assertEqual(long_shown['native_context'], full['native_context'])
                self.assertIn(long_executable, long_shown['not_repeated']['read']['envelope'])
            # A cursor from the earlier full-envelope text is still explicitly rejected.
            old = wf.reading_module().text_page(json.dumps(full, ensure_ascii=False, indent=2) + '\n',
                                               json.dumps([source, view, selected, None], ensure_ascii=False),
                                               argv, **wf.cli_budget())['next_cursor']
            stale = subprocess.run(argv + ['--format', 'text', '--cursor', old], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(stale.returncode, 1)
            self.assertIn('Invalid or changed cursor', stale.stdout)

    def test_absent_native_workflow_is_explicitly_undeclared_not_generic_completion(self):
        view = wf.task_view(self.packet(), 'index')
        self.assertEqual(view['native_workflow'], {'status': 'not_declared', 'meaning': 'The native router did not provide its return contract; inspect its own gates before dispatch.'})

    def test_native_mutation_during_capture_is_detected(self):
        p = self.root / 'native.py'
        p.write_text(NATIVE + "\nPath('docs/wiki/consumer.md').write_text('changed during capture')\n",encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'changed during'):
            self.capture()

    def test_capture_and_prepare_refuse_selected_source_drift_without_writing_output(self):
        source = self.root / 'src/editor.py'
        original = source.read_bytes()
        native = self.root / 'native.py'
        mutating = NATIVE.replace(
            "'limits':'registered impacts are not semantic completeness'",
            "'observed_source':Path('src/editor.py').read_text(), "
            "'limits':'registered impacts are not semantic completeness'",
        ) + "\nPath('src/editor.py').write_text('changed after native read')\n"
        for command in ('capture', 'prepare'):
            with self.subTest(command=command):
                output = self.home / f'{command}.json'
                native.write_text(mutating, encoding='utf-8')
                result = subprocess.run([
                    sys.executable, str(ROOT / 'project-wiki/scripts/workflow.py'), command,
                    '--root', str(self.root), '--query', 'editor task',
                    '--native-argv', json.dumps([sys.executable, 'native.py']),
                    '--runtime-input', 'native.py', '--allow-native-execution',
                    '--files', 'src/editor.py', '--output', str(output),
                ], capture_output=True, encoding='utf-8')
                self.assertEqual(source.read_text(encoding='utf-8'), 'changed after native read')
                source.write_bytes(original)
                self.assertEqual(result.returncode, 1)
                self.assertIn('Selected source files changed during native capture', result.stdout)
                self.assertFalse(output.exists())

        native.write_text(NATIVE, encoding='utf-8')
        restored = self.capture()
        self.assertEqual(wf.check_capture(restored), self.root.resolve())
        self.assertEqual(
            [page['path'] for page in restored['native_report']['impact'][0]['pages']],
            ['feature.md', 'secondary.md', 'consumer.md'],
        )

    def test_capture_refuses_selected_peer_file_that_appears_during_native_run(self):
        peer = self.home / 'mobile'
        git(self.root, 'clone', '--quiet', str(self.root), str(peer))
        proposed = peer / 'src/proposed.py'
        (self.root / 'native.py').write_text(
            NATIVE + f"\nPath({str(proposed)!r}).write_text('new peer file')\n",
            encoding='utf-8',
        )
        with self.assertRaisesRegex(ValueError, 'Selected source files changed during native capture'):
            self.capture(['mobile/src/proposed.py'], peers={'mobile': str(peer)})
        self.assertTrue(proposed.is_file())

    def test_delegate_cannot_widen_scope_and_does_not_claim_delivery(self):
        packet = self.packet()
        child = wf.delegate(packet, 'worker', 'child-1', ['src/editor.py'])
        self.assertEqual(child['dispatch'], 'not performed')
        self.assertEqual(child['context'], packet['context'])
        with self.assertRaisesRegex(ValueError, 'cannot widen'):
            wf.delegate(packet, 'worker', 'child-1', ['unrelated.py'])

    # A new instruction after start (R-25, T-82): amend writes a new packet and records it.
    def amended(self, packet=None, **kw):
        kw.setdefault('acceptance', ['also check the export'])
        return wf.amend(packet or self.packet(), 'user added a requirement after start',
                        'chat message 2026-12-19 10:02 UTC', **kw)

    def test_amend_records_a_new_instruction_without_changing_the_packet(self):
        packet = self.packet()
        original = copy.deepcopy(packet)
        amended = self.amended(packet, capabilities=['export'], due='2026-12-24')
        self.assertEqual(packet, original)
        self.assertEqual(amended['acceptance'], ['source and behavior evidence', 'also check the export'])
        self.assertEqual(amended['capabilities'], ['title', 'tags', 'visibility', 'export'])
        self.assertEqual(amended['allowed_files'], packet['allowed_files'])
        self.assertEqual(amended['task_id'], packet['task_id'])
        self.assertEqual(amended['dispatch'], 'not performed')
        [entry] = amended['amendments']
        self.assertEqual(entry['sequence'], 1)
        self.assertEqual(entry['reason'], 'user added a requirement after start')
        self.assertEqual(entry['source'], 'chat message 2026-12-19 10:02 UTC')
        self.assertEqual(entry['added'], {'acceptance': ['also check the export'], 'capabilities': ['export'],
                                          'allowed_files': []})
        self.assertEqual(entry['due'], '2026-12-24')
        self.assertEqual(entry['parent_packet_canonical_sha256'], wf.report_hash(original))
        self.assertTrue(entry['recorded_at'].endswith('+00:00'))
        second = wf.amend(amended, 'second note', 'review thread', acceptance=['keep the old export'])
        self.assertEqual([row['sequence'] for row in second['amendments']], [1, 2])
        self.assertEqual(second['amendments'][1]['parent_packet_canonical_sha256'], wf.report_hash(amended))
        self.assertEqual(len(amended['amendments']), 1)

    def test_amend_cli_writes_a_new_file_and_leaves_the_input_bytes(self):
        source = self.home / 'task.json'
        source.write_text(json.dumps(self.packet()), encoding='utf-8')
        before = source.read_bytes()
        script = ROOT / 'project-wiki/scripts/workflow.py'
        output = self.home / 'task-amended.json'
        argv = [sys.executable, str(script), 'amend', '--packet', str(source), '--output', str(output),
                '--reason', 'user asked mid-task', '--source', 'chat 2026-12-19',
                '--add-acceptance', 'also check the export', '--add-acceptance', 'and the import',
                '--add-capability', 'export', '--due', '2026-12-24']
        result = subprocess.run(argv, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(source.read_bytes(), before)
        written = json.loads(output.read_text(encoding='utf-8'))
        self.assertEqual(written['amendments'][0]['added']['acceptance'], ['also check the export', 'and the import'])
        self.assertEqual(written['amendments'][0]['due'], '2026-12-24')
        again = subprocess.run(argv, capture_output=True, text=True)
        self.assertEqual(again.returncode, 1)
        self.assertEqual(json.loads(output.read_text(encoding='utf-8')), written)
        same = subprocess.run([*argv[:6], str(source), *argv[7:]], capture_output=True, text=True)
        self.assertEqual(same.returncode, 1)
        self.assertEqual(source.read_bytes(), before)

    def test_amend_needs_a_reason_a_source_and_one_new_item(self):
        packet = self.packet()
        with self.assertRaisesRegex(ValueError, 'reason and source'):
            wf.amend(packet, ' ', 'chat', acceptance=['x'])
        with self.assertRaisesRegex(ValueError, 'reason and source'):
            wf.amend(packet, 'why', '', acceptance=['x'])
        with self.assertRaisesRegex(ValueError, 'at least one'):
            wf.amend(packet, 'why', 'chat')
        with self.assertRaisesRegex(ValueError, 'nonempty'):
            wf.amend(packet, 'why', 'chat', acceptance=['  '])
        with self.assertRaisesRegex(ValueError, 'already required'):
            wf.amend(packet, 'why', 'chat', capabilities=['tags'])
        with self.assertRaisesRegex(ValueError, 'already required'):
            wf.amend(packet, 'why', 'chat', acceptance=['source and behavior evidence'])
        for due in ('24/12/2026', '2026-13-01', '20261224', '2026-12-24T10:00'):
            with self.assertRaisesRegex(ValueError, 'YYYY-MM-DD'):
                wf.amend(packet, 'why', 'chat', acceptance=['x'], due=due)
        with self.assertRaisesRegex(ValueError, 'work packet'):
            wf.amend(packet['context'], 'why', 'chat', acceptance=['x'])

    def test_amend_is_accepted_after_the_worker_changed_files(self):
        packet = self.packet()
        self.change()
        amended = self.amended(packet)
        self.assertEqual(len(amended['amendments']), 1)
        self.assertEqual(amended['context'], packet['context'])

    def test_show_index_lists_amendments_first_and_flags_due_ones(self):
        today = wf.datetime.now(wf.timezone.utc).date()
        packet = self.amended(due=today.isoformat())
        packet = wf.amend(packet, 'later note', 'review thread', acceptance=['tomorrow item'],
                          due=(today + timedelta(days=1)).isoformat())
        packet = wf.amend(packet, 'undated note', 'chat', acceptance=['no date'])
        index = wf.task_view(packet, 'index')
        self.assertEqual(next(iter(index)), 'amendments')
        shown = index['amendments']
        self.assertEqual([row['sequence'] for row in shown['entries']], [1, 2, 3])
        self.assertEqual([row['due_on_or_before_today'] for row in shown['entries']], [True, False, None])
        self.assertEqual(shown['due_on_or_before_today'], [1])
        self.assertEqual(shown['today_utc'], today.isoformat())
        self.assertEqual(shown['entries'][0]['added']['acceptance'], ['also check the export'])
        overdue = wf.amend(self.packet(), 'old', 'chat', acceptance=['x'], due='2020-01-01')
        self.assertEqual(wf.task_view(overdue, 'index')['amendments']['due_on_or_before_today'], [1])
        for view, selected in (('all', None), ('summary', None)):
            shown = wf.task_view(packet, view, selected, snapshot_only=True)
            record = shown['amendments'] if view == 'all' else shown['task_scope']['amendments']
            self.assertEqual(len(record['entries']), 3)
        narrow = wf.narrow_text_projection(wf.task_view(packet, 'impact', 'src/editor.py'), packet, 'impact',
                                           'src/editor.py', ['workflow.py', 'show', '--packet', 'task.json'], False)
        self.assertEqual(narrow['amendments']['due_on_or_before_today'], [1])
        self.assertNotIn('amendments', wf.task_view(self.packet(), 'index'))

    def test_show_cli_default_view_prints_amendments_before_the_native_index(self):
        source = self.home / 'task.json'
        source.write_text(json.dumps(self.amended(due='2020-01-01')), encoding='utf-8')
        script = ROOT / 'project-wiki/scripts/workflow.py'
        result = subprocess.run([sys.executable, str(script), 'show', '--packet', str(source)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertLess(result.stdout.index('"amendments"'), result.stdout.index('"native_index"'))
        self.assertIn('also check the export', result.stdout)

    def test_finish_reconciles_amended_capabilities_and_lists_amended_acceptance(self):
        packet = self.amended(capabilities=['export'], due='2020-01-01')
        self.change()
        result = wf.finish(packet, self.capture(), self.review())
        self.assertFalse(result['structural_reconciliation'])
        self.assertIn('required capability unreviewed: export', result['issues'])
        self.assertEqual(result['acceptance'], [
            {'text': 'source and behavior evidence', 'added_by': 'start'},
            {'text': 'also check the export', 'added_by': 'amendment 1', 'due': '2020-01-01'}])
        self.assertEqual(result['amendments']['due_on_or_before_today'], [1])
        review = self.review()
        review['capabilities']['export'] = {'status': 'gap', 'reason': 'export not built yet'}
        result = wf.finish(packet, self.capture(), review)
        self.assertTrue(result['structural_reconciliation'], result['issues'])
        self.assertEqual(result['capability_gaps'], ['export'])
        template = wf.review_template(packet, self.capture())
        self.assertIn('export', template['capabilities'])
        self.assertEqual(len(template['amendments']['entries']), 1)
        plain = wf.finish(self.packet(), self.capture(), self.review())
        self.assertEqual(plain['acceptance'], [{'text': 'source and behavior evidence', 'added_by': 'start'}])
        self.assertNotIn('amendments', plain)

    def test_amend_widens_edit_scope_explicitly_and_records_the_file(self):
        packet = self.packet()
        amended = self.amended(packet, allowed=['src/new-consumer.py'])
        self.assertEqual(amended['allowed_files'], ['src/editor.py', 'src/new-consumer.py'])
        entry = amended['amendments'][0]
        self.assertEqual(entry['added']['allowed_files'], ['src/new-consumer.py'])
        self.assertEqual(entry['allowed_file_observations'],
                         {'src/new-consumer.py': {'sha256': None, 'state': 'unchanged_from_task_base'}})
        with self.assertRaisesRegex(ValueError, 'cannot widen'):
            wf.delegate(packet, 'worker', 'child', ['src/editor.py', 'src/new-consumer.py'])
        child = wf.delegate(amended, 'worker', 'child', ['src/new-consumer.py'])
        self.assertEqual(child['amendments'], amended['amendments'])
        self.change()
        (self.root / 'src/new-consumer.py').write_text('new consumer\n', encoding='utf-8')
        after = self.capture(['src/editor.py', 'src/new-consumer.py'])
        widened = wf.finish(amended, after, self.review())
        self.assertFalse(any('unplanned' in issue for issue in widened['issues']), widened['issues'])
        unwidened = wf.finish(packet, after, self.review())
        self.assertIn('unplanned files: src/new-consumer.py', unwidened['issues'])

    def test_amend_refuses_to_widen_onto_an_edit_made_before_the_instruction(self):
        (self.root / 'src/other.py').write_text('other = 1\n', encoding='utf-8')
        git(self.root, 'add', 'src/other.py')
        git(self.root, 'commit', '-m', 'other file')
        packet = self.packet()
        committed = self.amended(packet, allowed=['src/other.py'])
        self.assertEqual(committed['amendments'][0]['allowed_file_observations']['src/other.py']['sha256'],
                         wf.file_hash(self.root / 'src/other.py'))
        (self.root / 'src/other.py').write_text('other = 2\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'already differs from the task base'):
            self.amended(packet, allowed=['src/other.py'])
        (self.root / 'src/created-early.py').write_text('x\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'already differs from the task base'):
            self.amended(packet, allowed=['src/created-early.py'])
        with self.assertRaisesRegex(ValueError, 'already allowed'):
            self.amended(packet, allowed=['src/editor.py'])
        with self.assertRaisesRegex(ValueError, 'normalized'):
            self.amended(packet, allowed=['../outside.py'])
        review = wf.start(self.capture(), 'review-1', 'reviewer', 'Review only', [], ['evidence'], ['title'],
                          read_only=True)
        with self.assertRaisesRegex(ValueError, 'Read-only'):
            self.amended(review, allowed=['src/new.py'])
        self.assertEqual(len(self.amended(review)['amendments']), 1)

    def test_amend_refuses_a_file_untracked_at_the_task_base_outside_the_plan(self):
        (self.root / 'notes').mkdir()
        (self.root / 'notes/draft.md').write_text('first\n', encoding='utf-8')
        packet = self.packet()
        self.assertIn('notes/draft.md', packet['context']['baseline_untracked'])
        (self.root / 'notes/draft.md').write_text('first\nedited after start\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'untracked at the task base'):
            self.amended(packet, allowed=['notes/draft.md'])
        # Unchanged bytes are refused too: without a start hash the change cannot be ruled out.
        (self.root / 'notes/draft.md').write_text('first\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'untracked at the task base'):
            self.amended(packet, allowed=['notes/draft.md'])

    def test_amend_refuses_to_widen_while_a_declared_peer_cannot_be_observed(self):
        peer = self.home / 'mobile'
        git(self.root, 'clone', '--quiet', str(self.root), str(peer))
        packet = self.packet(self.capture(peers={'mobile': str(peer)}))
        self.assertEqual(len(self.amended(packet, allowed=['src/new.py'])['amendments']), 1)
        moved = self.home / 'mobile-moved'
        peer.rename(moved)
        output = self.home / 'never-written.json'
        with self.assertRaisesRegex(ValueError, 'Cannot observe peer checkouts mobile'):
            self.amended(packet, allowed=['src/new.py'])
        self.assertFalse(output.exists())
        self.assertEqual(len(self.amended(packet)['amendments']), 1)  # no file added: nothing to observe

    def test_hand_edited_amendments_are_shown_as_saved_not_detected(self):
        """Known limit, pinned: amendments and parent hashes are unsigned records, not a tamper check."""
        amended = self.amended(capabilities=['export'])
        edited = copy.deepcopy(amended)
        edited['amendments'][0]['reason'] = 'edited by hand'
        edited['amendments'][0]['parent_packet_canonical_sha256'] = '0' * 64
        shown = wf.task_view(edited, 'index')
        self.assertEqual(shown['amendments']['entries'][0]['reason'], 'edited by hand')
        self.assertEqual(shown['amendments']['entries'][0]['parent_packet_canonical_sha256'], '0' * 64)
        dropped = copy.deepcopy(amended)
        del dropped['amendments']
        dropped['capabilities'] = dropped['capabilities'][:-1]
        dropped['acceptance'] = dropped['acceptance'][:-1]
        self.change()
        result = wf.finish(dropped, self.capture(), self.review())
        self.assertTrue(result['structural_reconciliation'], result['issues'])
        self.assertNotIn('amendments', result)

    def test_show_preserves_context_without_hash_inventory_and_marks_stale(self):
        packet = self.packet()
        view = wf.task_view(packet)
        self.assertEqual(view['native_context'], packet['context']['native_report'])
        self.assertNotIn('inputs',view)
        self.change()
        self.assertIn('historical', wf.task_view(packet)['freshness'])

    def test_real_diff_reconciliation_is_not_runtime_or_completion_certification(self):
        packet = self.packet()
        self.change()
        result = wf.finish(packet,self.capture(),self.review())
        self.assertTrue(result['structural_reconciliation'], result['issues'])
        self.assertEqual(result['actual_files'], ['src/editor.py'])
        self.assertEqual(result['runtime_acceptance'], 'not inferred')
        self.assertIn('not established',result['product_completion'])
        self.assertTrue(result['source_state']['tracked_worktree_dirty'])
        self.assertIsNotNone(result['source_state']['file_hashes']['src/editor.py'])

    def test_omitted_satellite_and_missing_capability_are_separate_failures(self):
        packet = self.packet()
        self.change()
        review = self.review()
        del review['pages']['consumer.md']
        del review['capabilities']['tags']
        result = wf.finish(packet,self.capture(),review)
        self.assertFalse(result['structural_reconciliation'])
        self.assertTrue(any('consumer.md' in x for x in result['issues']))
        self.assertTrue(any('tags' in x for x in result['issues']))

    def test_updated_without_diff_and_reasonless_waiver_do_not_pass(self):
        packet = self.packet()
        self.change()
        review = self.review()
        review['pages']['feature.md']={'status':'updated'}
        review['pages']['secondary.md']={'status':'no_update'}
        result = wf.finish(packet,self.capture(),review)
        self.assertFalse(result['structural_reconciliation'])
        self.assertTrue(any('without a real change' in x for x in result['issues']))
        self.assertTrue(any('needs a reason' in x for x in result['issues']))

    def test_unplanned_or_omitted_actual_files_are_not_hidden(self):
        packet = self.packet()
        self.change()
        (self.root / 'src/new-consumer.py').write_text('new consumer\n',encoding='utf-8')
        result = wf.finish(packet,self.capture(),self.review())
        self.assertFalse(result['structural_reconciliation'])
        self.assertIn('src/new-consumer.py',result['actual_files'])
        self.assertTrue(any('not completely covered' in x for x in result['issues']))

    def test_after_capture_must_cover_current_source_bytes(self):
        packet = self.packet()
        self.change()
        after = self.capture()
        (self.root / 'src/editor.py').write_text('changed again\n',encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'source files changed'):
            wf.finish(packet,after,self.review())

    def test_gap_can_be_recorded_but_does_not_disappear_into_completion(self):
        packet = self.packet()
        self.change()
        review = self.review()
        review['capabilities']['tags']={'status':'gap','reason':'same API does not expose tag editing in this client'}
        result = wf.finish(packet,self.capture(),review)
        self.assertTrue(result['structural_reconciliation'])
        self.assertEqual(result['capability_gaps'], ['tags'])
        self.assertIn('not established',result['product_completion'])

    def test_missing_peer_is_unverified_not_an_empty_diff(self):
        peers={'mobile':str(self.home/'absent-mobile')}
        packet = self.packet(self.capture(peers=peers))
        self.change()
        result = wf.finish(packet,self.capture(peers=peers),self.review())
        self.assertFalse(result['structural_reconciliation'])
        self.assertTrue(any('not an empty diff' in x for x in result['issues']))

    def test_unavailable_evidence_and_missing_handoff_fail(self):
        packet = self.packet()
        self.change()
        review = self.review()
        review['capabilities']['title']['references']=['invented-evidence.json']
        review.pop('handoff')
        result=wf.finish(packet,self.capture(),review)
        self.assertFalse(result['structural_reconciliation'])
        self.assertTrue(any('reference unavailable' in x for x in result['issues']))
        self.assertTrue(any('handoff' in x for x in result['issues']))

    def test_no_overwrite_of_prior_context(self):
        path=self.home/'capture.json'
        wf.write_new(path,self.capture())
        before=path.read_bytes()
        with self.assertRaises(FileExistsError):
            wf.write_new(path,{'incorrect':'replacement'})
        self.assertEqual(path.read_bytes(),before)

    def test_recovered_untracked_planned_source_remains_in_final_scope(self):
        (self.root / 'src/recovered.py').write_text('previous worker candidate\n',encoding='utf-8')
        initial=self.capture(files=['src/editor.py','src/recovered.py'])
        packet=wf.start(initial,'recover','root','Review recovered candidate',
                        ['src/editor.py','src/recovered.py'],['inspect candidate'],['title','tags','visibility'])
        result=wf.finish(packet,self.capture(files=['src/recovered.py']),self.review())
        self.assertIn('src/recovered.py',result['actual_files'])
        self.assertTrue(result['structural_reconciliation'],result['issues'])

    def test_peer_diff_is_included_and_preexisting_untracked_cache_is_not_a_new_change(self):
        peer=self.home/'mobile'
        (peer/'src').mkdir(parents=True)
        (peer/'src/client.py').write_text('old\n',encoding='utf-8')
        git(peer,'init')
        git(peer,'config','user.name','Fixture')
        git(peer,'config','user.email','fixture@example.invalid')
        git(peer,'add','src/client.py')
        git(peer,'commit','-m','peer baseline')
        (peer/'existing-cache.tmp').write_text('fixture cache',encoding='utf-8')
        peers={'mobile':str(peer)}
        initial=self.capture(files=['mobile/src/client.py'],peers=peers)
        packet=wf.start(initial,'peer-task','root','Preserve cross-client behavior',
                        ['mobile/src/client.py'],['inspect consumer'],['title','tags','visibility'])
        (peer/'src/client.py').write_text('new\n',encoding='utf-8')
        result=wf.finish(packet,self.capture(files=['mobile/src/client.py'],peers=peers),self.review())
        self.assertTrue(result['structural_reconciliation'],result['issues'])
        self.assertEqual(result['actual_files'],['mobile/src/client.py'])
        self.assertIsNotNone(result['source_state']['file_hashes']['mobile/src/client.py'])

    def test_equal_contract_bytes_do_not_allow_substituting_the_peer_checkout(self):
        primary = self.home / 'client-main'
        (primary / 'src').mkdir(parents=True)
        (primary / 'src/client.py').write_text('contract = "stable"\n', encoding='utf-8')
        git(primary, 'init')
        git(primary, 'config', 'user.name', 'Fixture')
        git(primary, 'config', 'user.email', 'fixture@example.invalid')
        git(primary, 'add', 'src/client.py')
        git(primary, 'commit', '-m', 'client baseline')
        candidate = self.home / 'client-candidate'
        git(self.home, 'clone', str(primary), str(candidate))
        git(candidate, 'config', 'user.name', 'Fixture')
        git(candidate, 'config', 'user.email', 'fixture@example.invalid')
        (candidate / 'src/editor.py').write_text('personal_editor = True\n', encoding='utf-8')
        git(candidate, 'add', 'src/editor.py')
        git(candidate, 'commit', '-m', 'candidate-only consumer')
        files = ['mobile/src/client.py']
        before = self.capture(files=files, peers={'mobile': str(primary)})
        after = self.capture(files=files, peers={'mobile': str(candidate)})
        self.assertEqual(before['planned_source_hashes'], after['planned_source_hashes'])
        self.assertNotEqual(before['peers']['mobile']['head'], after['peers']['mobile']['head'])
        packet = wf.start(before, 'peer-binding', 'root', 'Inspect the selected client variant',
                          [], ['scoped source findings'], ['title', 'tags', 'visibility'], read_only=True)
        child = wf.delegate(packet, 'worker', 'old-scope-child', [], read_only=True)
        refreshed = wf.start(after, 'new-variant', 'root', 'Inspect candidate consumer',
                             [], ['candidate source findings'], ['title', 'tags', 'visibility'], read_only=True)
        self.assertEqual(wf.task_view(child, 'index')['peers']['mobile']['head'], git(primary, 'rev-parse', 'HEAD'))
        self.assertEqual(wf.task_view(refreshed, 'index')['peers']['mobile']['head'], git(candidate, 'rev-parse', 'HEAD'))
        self.assertFalse((primary / 'src/editor.py').exists())
        self.assertTrue((candidate / 'src/editor.py').exists())
        with self.assertRaisesRegex(ValueError, 'peer checkouts differ'):
            wf.finish(packet, after, self.review())

    def test_actual_router_execution_witness_is_not_relabelled_as_worker_execution(self):
        native = self.root / 'native.py'
        native.write_text(NATIVE.replace("'placementIssues':[]", "'workflow':{'authority':'native.py',"
            "'execution':{'executable':sys.executable,'python':sys.version.split()[0],"
            "'scope':'this native-router invocation only'}}, 'placementIssues':[]"), encoding='utf-8')
        packet = self.packet()
        witness = packet['context']['native_report']['workflow']['execution']
        self.assertEqual(Path(witness['executable']).resolve(), Path(sys.executable).resolve())
        self.assertEqual(witness['python'], sys.version.split()[0])
        for view, selected in [('index', None), ('feature', 'feature.md'), ('impact', 'src/editor.py'), ('all', None)]:
            shown = wf.task_view(packet, view, selected)
            self.assertEqual(shown['native_workflow']['execution'], witness)
        child = wf.delegate(packet, 'worker', 'execution-child', ['src/editor.py'])
        self.assertEqual(wf.task_view(child, 'index')['native_workflow']['execution'], witness)
        self.assertEqual(child['dispatch'], 'not performed')
        self.assertEqual(witness['scope'], 'this native-router invocation only')

    def readonly_packet(self):
        return wf.start(self.capture(),'review-1','reviewer','Choose a justified next investigation',[],
                        ['inspectable findings without repository changes'],['interpret source facts'],read_only=True)

    def empty_capture(self):
        return wf.capture(self.root,'editor task',[],[sys.executable,'native.py'],['native.py'],allow_execution=True)

    def readonly_review(self):
        return {'pages':{},'capabilities':{'interpret source facts':{
            'status':'source_verified','reason':'inspected the captured source and limits',
            'references':['src/editor.py']}},
            'handoff':{'remaining':['semantic/runtime acceptance'],'next_safe_action':'Dispatch a separately scoped engineering task'}}

    def test_readonly_keeps_read_context_without_inventing_edit_permissions(self):
        packet=self.readonly_packet()
        self.assertEqual(packet['allowed_files'],[])
        self.assertEqual(packet['context']['files'],['src/editor.py'])
        for view,path in [('index',None),('all',None),('feature','feature.md'),('impact','src/editor.py')]:
            self.assertEqual(wf.task_view(packet,view,path)['access'],'read_only')
        self.assertIn('not a filesystem sandbox',packet['limits'])

    def test_readonly_start_rejects_edit_paths_and_edit_start_still_requires_scope(self):
        captured=self.capture()
        with self.assertRaisesRegex(ValueError,'cannot grant editing'):
            wf.start(captured,'t','o','read',['src/editor.py'],['evidence'],['interpret'],read_only=True)
        with self.assertRaisesRegex(ValueError,'Editing tasks require'):
            wf.start(captured,'t','o','edit',[],['evidence'],['interpret'])

    def test_readonly_delegation_inherits_no_edits_and_edit_parent_can_narrow_to_review(self):
        parent=self.readonly_packet()
        child=wf.delegate(parent,'child','child-1',[])
        self.assertEqual(child['access'],'read_only')
        self.assertEqual(child['allowed_files'],[])
        with self.assertRaisesRegex(ValueError,'cannot widen'):
            wf.delegate(parent,'child','child-2',['src/editor.py'])
        narrowed=wf.delegate(self.packet(),'child','review-child',[],read_only=True)
        self.assertEqual(narrowed['access'],'read_only')
        self.assertEqual(narrowed['allowed_files'],[])

    def test_readonly_return_without_changes_preserves_limits_and_requires_evidence(self):
        packet=self.readonly_packet()
        result=wf.finish(packet,self.empty_capture(),self.readonly_review())
        self.assertTrue(result['structural_reconciliation'],result['issues'])
        self.assertEqual(result['actual_files'],[])
        self.assertEqual(result['access'],'read_only')
        self.assertEqual(result['runtime_acceptance'],'not inferred')
        bad=self.readonly_review();bad['capabilities']={}
        self.assertFalse(wf.finish(packet,self.empty_capture(),bad)['structural_reconciliation'])

    def test_readonly_return_rejects_implicit_wiki_write_even_when_updated_is_acknowledged(self):
        packet=self.readonly_packet()
        (self.root/'docs/wiki/consumer.md').write_text('changed by a nominal reviewer',encoding='utf-8')
        review=self.readonly_review()
        review['pages']={p+'.md':{'status':'updated' if p=='consumer' else 'no_update','reason':'reviewed'}
                         for p in ['feature','secondary','consumer']}
        result=wf.finish(packet,self.capture(files=['docs/wiki/consumer.md']),review)
        self.assertFalse(result['structural_reconciliation'])
        self.assertTrue(any('read-only task has repository differences' in p for p in result['issues']))

    def test_readonly_existing_dirty_tree_is_conservatively_not_certified_as_unchanged(self):
        self.change()
        packet=self.readonly_packet()
        result=wf.finish(packet,self.capture(),self.readonly_review())
        self.assertFalse(result['structural_reconciliation'])
        self.assertIn('src/editor.py',result['actual_files'])

    def test_native_extra_structure_facts_survive_capture_and_exact_impact_view(self):
        p=self.root/'native.py'
        p.write_text(NATIVE.replace("'unregistered':False}","'unregistered':False,'structure':{'status':'available','namedFunctionBodies':34,'sha256':'fixture-content-hash'}}"),encoding='utf-8')
        packet=self.readonly_packet()
        impact=wf.task_view(packet,'impact','src/editor.py')
        self.assertEqual(impact['native_context']['impact'][0]['structure'],
                         {'status':'available','namedFunctionBodies':34,'sha256':'fixture-content-hash'})

    def diagram_fixture(self, declared_count=1):
        wiki = self.root / 'docs/wiki'
        declared = ["\n## Flow " + str(number) + "\n\n```mermaid\nflowchart LR\n A --> B\n```\n"
                    for number in range(declared_count)]
        (wiki / 'feature.md').write_text('# Feature\n' + ''.join(declared), encoding='utf-8')
        (wiki / 'secondary.md').write_text(
            '# Secondary\n\n```mermaid\nflowchart LR\n A["src/editor.py"] --> B\n```\n',
            encoding='utf-8')
        routes = {'schema_version': 1, 'project': 'Example', 'routes': [{
            'id': 'editor', 'title': 'Editor',
            'sources': [{'id': 'editor-source', 'path': 'src/editor.py'}],
            'diagrams': [{'kind': 'flow', 'path': f'docs/wiki/feature.md#flow-{number}',
                          'source_ids': ['editor-source']} for number in range(declared_count)],
        }]}
        (wiki / 'routes.json').write_text(json.dumps(routes), encoding='utf-8')
        git(self.root, 'add', '--', 'docs/wiki')
        git(self.root, 'commit', '-m', 'Add declared and literal review leads')

    def task_return_cli(self, command, packet, after, *, review=None, diagrams=True):
        argv = [sys.executable, '-B', str(ROOT / 'project-wiki/scripts/workflow.py'), command]
        for key, data in (('packet', packet), ('after-capture', after), ('review', review)):
            if data is not None:
                path = self.home / (key + '.json')
                path.write_text(json.dumps(data), encoding='utf-8')
                argv.extend(['--' + key, str(path)])
        if diagrams:
            argv.append('--review-diagrams')
        output = self.home / 'reconciliation.json'
        output.unlink(missing_ok=True)
        result = subprocess.run([*argv, '--output', str(output)], cwd=self.root,
                                capture_output=True, text=True, encoding='utf-8', check=False)
        response = output.read_text(encoding='utf-8') if output.exists() else result.stdout
        return result.returncode, json.loads(response or '{}')

    def test_finish_diagram_review_lifecycle_through_cli(self):
        self.diagram_fixture()
        packet = self.packet()
        self.change()
        after = self.return_capture(packet)
        review = self.review()
        status, legacy = self.task_return_cli('finish', packet, after, review=review, diagrams=False)
        self.assertEqual(status, 0, legacy)
        self.assertTrue(legacy['structural_reconciliation'])
        status, template = self.task_return_cli('review-template', packet, after)
        self.assertEqual(status, 0, template)
        review['diagram_review'] = template['diagram_review']
        rows = review['diagram_review']['candidates']
        self.assertEqual([(row['route_id'], row['path']) for row in rows],
                         [('editor', 'docs/wiki/feature.md#flow-0'),
                          (None, 'docs/wiki/secondary.md#secondary')])
        self.assertTrue(all(row['disposition'] == 'pending' for row in rows))
        status, result = self.task_return_cli('finish', packet, after, review=review)
        self.assertEqual(status, 1, result)
        self.assertFalse(result['structural_reconciliation'])
        self.assertEqual(len(result['issues']), 2, result)
        status, without_flag = self.task_return_cli('finish', packet, after, review=review, diagrams=False)
        self.assertEqual(status, 1, without_flag)
        self.assertEqual(without_flag['issues'], result['issues'])
        for row in rows:
            row.update(disposition='reviewed_unchanged', reason='Only default wording changed')
        status, result = self.task_return_cli('finish', packet, after, review=review)
        self.assertEqual(status, 0, result)
        self.assertTrue(result['structural_reconciliation'])
        status, without_flag = self.task_return_cli('finish', packet, after, review=review, diagrams=False)
        self.assertEqual(status, 0, without_flag)
        self.assertTrue(without_flag['structural_reconciliation'])
        rows[0]['disposition'] = 'updated'
        self.assertFalse(wf.finish(packet, after, review, review_diagrams=True)['structural_reconciliation'])
        (self.root / 'docs/wiki/feature.md').write_text(
            '# Feature\n\n## Flow 0\n\n```mermaid\nflowchart LR\n A --> C\n```\n', encoding='utf-8')
        revised_after = self.return_capture(packet)
        self.assertIn('docs/wiki/feature.md', revised_after['files'])
        self.assertEqual(after['base']['head'], revised_after['base']['head'])
        self.assertFalse(wf.finish(packet, revised_after, review, review_diagrams=True)['structural_reconciliation'])
        review['diagram_review'] = wf.review_template(packet, revised_after, review_diagrams=True)['diagram_review']
        for row in review['diagram_review']['candidates']:
            row.update(disposition='reviewed_unchanged', reason='Still matches code')
        review['diagram_review']['candidates'][0].update(disposition='updated', reason='Changed endpoint to C')
        review['pages']['feature.md'] = {'status': 'updated'}
        self.assertTrue(wf.finish(packet, revised_after, review, review_diagrams=True)['structural_reconciliation'])
        self.assertEqual(git(self.root, 'status', '--porcelain').splitlines(),
                         ['M docs/wiki/feature.md', ' M src/editor.py'])

    def test_diagram_review_rejects_same_head_edits_and_missing_or_substituted_rows(self):
        self.diagram_fixture()
        packet = self.packet()
        self.change()
        after = self.return_capture(packet)
        review = self.review()
        review['diagram_review'] = wf.review_template(packet, after, review_diagrams=True)['diagram_review']
        rows = review['diagram_review']['candidates']
        for row in rows:
            row.update(disposition='reviewed_unchanged', reason='Contracts unchanged')
        without_record = self.review()
        self.assertFalse(wf.finish(packet, after, without_record, review_diagrams=True)['structural_reconciliation'])
        for replacement in (rows[:1], [rows[0], rows[0]], [rows[1], rows[0]]):
            altered = copy.deepcopy(review)
            altered['diagram_review']['candidates'] = replacement
            self.assertFalse(wf.finish(packet, after, altered, review_diagrams=True)['structural_reconciliation'])
        (self.root / 'src/editor.py').write_text('title = "another value"\n', encoding='utf-8')
        recaptured = self.return_capture(packet)
        self.assertEqual(after['base']['head'], recaptured['base']['head'])
        self.assertEqual(after['files'], recaptured['files'])
        stale = wf.finish(packet, recaptured, review, review_diagrams=True)
        self.assertFalse(stale['structural_reconciliation'])
        self.assertIn('stale', ' '.join(stale['issues']))

    def test_diagram_review_uses_full_candidates_and_requires_complete_inventory(self):
        self.diagram_fixture(declared_count=52)
        packet = self.packet()
        self.change()
        after = self.return_capture(packet)
        template = wf.review_template(packet, after, review_diagrams=True)
        self.assertEqual(len(template['diagram_review']['candidates']), 53)
        huge = self.root / 'docs/wiki/unexpanded.md'
        huge.write_text('# unexpanded\n' + 'x' * (1024 * 1024), encoding='utf-8')
        after = self.return_capture(packet)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            wf.review_template(packet, after, review_diagrams=True)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            wf.finish(packet, after, self.review(), review_diagrams=True)

    def test_diagram_review_distinguishes_empty_diff_from_an_incomplete_capture(self):
        self.diagram_fixture()
        packet = self.readonly_packet()
        after = self.empty_capture()
        review = self.readonly_review()
        review['diagram_review'] = wf.review_template(packet, after, review_diagrams=True)['diagram_review']
        self.assertEqual(review['diagram_review']['candidates'], [])
        self.assertTrue(wf.finish(packet, after, review, review_diagrams=True)['structural_reconciliation'])
        self.change()
        after = self.empty_capture()
        with self.assertRaisesRegex(ValueError, 'actual diff'):
            wf.review_template(packet, after, review_diagrams=True)

    def test_diagram_review_preserves_move_sources_and_existing_page_decisions(self):
        self.diagram_fixture()
        old, new = 'src/editor.py', 'src/renamed.py'
        capture = self.capture(files=[old, new])
        packet = wf.start(capture, 'rename-editor', 'coordinator', 'Move the editor module',
                          [old, new], ['check both names'], ['title'])
        git(self.root, 'mv', '--', old, new)
        after = self.return_capture(packet)
        self.assertEqual(after['files'], [old, new])
        review = self.review()
        for decision in review['capabilities'].values():
            decision['references'] = [new]
        review['diagram_review'] = wf.review_template(packet, after, review_diagrams=True)['diagram_review']
        rows = review['diagram_review']['candidates']
        self.assertEqual(len(rows), 2)
        for row in rows:
            row.update(disposition='reviewed_unchanged', reason='Move retains the contract and tracked legacy lead')
        result = wf.finish(packet, after, review, review_diagrams=True)
        self.assertTrue(result['structural_reconciliation'], result['issues'])
        self.assertIsNone(result['source_state']['file_hashes'][old])

    def test_diagram_review_rejects_unresolved_declaration_bindings(self):
        self.diagram_fixture()
        routes = self.root / 'docs/wiki/routes.json'
        data = json.loads(routes.read_text(encoding='utf-8'))
        data['routes'][0]['diagrams'][0]['source_ids'] = ['removed-source']
        routes.write_text(json.dumps(data), encoding='utf-8')
        git(self.root, 'add', '--', 'docs/wiki/routes.json')
        git(self.root, 'commit', '-m', 'Remove a referenced source binding')
        packet = self.packet()
        self.change()
        after = self.return_capture(packet)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            wf.review_template(packet, after, review_diagrams=True)
        self.assertTrue(wf.finish(packet, after, self.review())['structural_reconciliation'])

    def test_review_template_leaves_readonly_capabilities_unreviewed(self):
        packet = self.readonly_packet()
        after = self.empty_capture()
        before = git(self.root, 'status', '--porcelain')
        prepared = wf.review_template(packet, after)
        self.assertEqual(prepared['pages'], {})
        self.assertEqual(set(prepared['capabilities']), set(packet['capabilities']))
        self.assertEqual(prepared['capabilities']['interpret source facts'],
                         {'status': 'unreviewed', 'reason': '', 'references': []})
        result = wf.finish(packet, after, prepared)
        self.assertFalse(result['structural_reconciliation'])
        self.assertIn('required capability unreviewed: interpret source facts', result['issues'])
        self.assertEqual(git(self.root, 'status', '--porcelain'), before)

    def test_review_template_uses_actual_capture_satellites_and_new_unregistered_files(self):
        native = self.root / 'native.py'
        native.write_text(NATIVE.replace("'unregistered':False", "'unregistered':x=='src/new.py'"), encoding='utf-8')
        packet = self.packet()
        self.change()
        (self.root / 'src/new.py').write_text('new_consumer = True\n', encoding='utf-8')
        after = self.capture(files=['src/editor.py', 'src/new.py'])
        prepared = wf.review_template(packet, after)
        self.assertEqual(set(prepared['pages']), {'feature.md', 'secondary.md', 'consumer.md'})
        self.assertTrue(all(row == {'status': 'unreviewed', 'reason': ''}
                            for row in prepared['pages'].values()))
        self.assertEqual(prepared['unregistered'], {'src/new.py': ''})
        self.assertFalse(wf.finish(packet, after, prepared)['structural_reconciliation'])

    def test_readonly_finish_rejects_list_shaped_review_even_without_changed_pages(self):
        packet = self.readonly_packet()
        after = self.empty_capture()
        for field in ('pages', 'capabilities', 'unregistered'):
            bad = self.readonly_review()
            bad[field] = []
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field + ' must be an object.*review-template'):
                wf.finish(packet, after, bad)
        bad = self.readonly_review()
        bad['capabilities']['interpret source facts'] = 'I checked it'
        with self.assertRaisesRegex(ValueError, 'entries must be objects'):
            wf.finish(packet, after, bad)

    def test_reference_location_prose_has_an_actionable_error(self):
        packet = self.readonly_packet()
        review = self.readonly_review()
        review['capabilities']['interpret source facts']['references'] = ['src/editor.py:1 (title)']
        with self.assertRaisesRegex(ValueError, 'put lines/symbols in reason.*review-template'):
            wf.finish(packet, self.empty_capture(), review)

    def test_template_rejects_stale_and_different_checkout_captures(self):
        packet = self.readonly_packet()
        after = self.empty_capture()
        (self.root / 'docs/wiki/feature.md').write_text('changed after capture', encoding='utf-8')
        with self.assertRaises(ValueError):
            wf.review_template(packet, after)
        after = self.empty_capture()
        foreign = copy.deepcopy(packet)
        foreign['root'] = str(self.home / 'another-checkout')
        with self.assertRaisesRegex(ValueError, 'different checkouts'):
            wf.review_template(foreign, after)

    def test_every_reading_view_exposes_optional_return_preparation(self):
        packet = self.readonly_packet()
        for view, path in [('index', None), ('all', None), ('feature', 'feature.md'), ('impact', 'src/editor.py')]:
            shown = wf.task_view(packet, view, path)
            self.assertIn('review-template --packet', shown['review_preparation']['command'])
            self.assertIn('unreviewed', shown['review_preparation']['meaning'])

    def test_real_cli_template_writes_one_unreviewed_file_without_overwrite(self):
        packet = self.home / 'task.json'
        after = self.home / 'after.json'
        out = self.home / 'review.json'
        wf.write_new(packet, self.readonly_packet())
        wf.write_new(after, self.empty_capture())
        argv = [sys.executable, str(ROOT / 'project-wiki/scripts/workflow.py'), 'review-template',
                '--packet', str(packet), '--after-capture', str(after), '--output', str(out)]
        first = subprocess.run(argv, text=True, capture_output=True)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        original = out.read_bytes()
        generated = json.loads(original)
        self.assertEqual(generated['capabilities']['interpret source facts']['status'], 'unreviewed')
        second = subprocess.run(argv, text=True, capture_output=True)
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual(out.read_bytes(), original)

    def test_real_cli_start_readonly_does_not_require_a_dummy_allowed_file(self):
        capture=self.home/'capture.json';wf.write_new(capture,self.capture())
        packet=self.home/'task.json'
        completed=subprocess.run([sys.executable,str(ROOT/'project-wiki/scripts/workflow.py'),'start',
            '--capture',str(capture),'--task-id','review-cli','--owner','reviewer','--outcome','interpret source',
            '--acceptance','inspectable result','--capability','interpret facts','--read-only','--output',str(packet)],
            text=True,capture_output=True)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)
        self.assertEqual(json.loads(packet.read_text(encoding='utf-8'))['allowed_files'],[])

    def capture_cli_file_groups(self, name, groups):
        output = self.home / (name + '.json')
        (self.root / 'src/viewer.py').write_text('visible = True\n', encoding='utf-8')
        argv = [sys.executable, str(ROOT / 'project-wiki/scripts/workflow.py'), 'capture',
                '--root', str(self.root), '--query', 'editor consumer',
                '--native-argv', json.dumps([sys.executable, 'native.py']),
                '--runtime-input', 'native.py', '--allow-native-execution',
                '--output', str(output)]
        for group in groups:
            argv.extend(['--files', *group])
        completed = subprocess.run(argv, text=True, capture_output=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        return json.loads(output.read_text(encoding='utf-8'))

    def test_cli_repeated_file_groups_keep_every_planned_consumer(self):
        captured = self.capture_cli_file_groups('repeated', [
            ['src/editor.py', 'src/editor.py'], ['src/viewer.py'],
        ])
        expected = ['src/editor.py', 'src/viewer.py']
        self.assertEqual(captured['files'], expected)
        self.assertEqual([row['file'] for row in captured['native_report']['impact']], expected)
        self.assertEqual(set(captured['planned_source_hashes']), set(expected))
        self.assertTrue(all(len(row['pages']) == 3 for row in captured['native_report']['impact']))

    def test_cli_later_empty_file_group_does_not_erase_prior_scope(self):
        captured = self.capture_cli_file_groups('empty-after', [['src/editor.py'], []])
        self.assertEqual(captured['files'], ['src/editor.py'])
        self.assertEqual(captured['native_report']['impact'][0]['file'], 'src/editor.py')

    def test_cli_single_absent_and_empty_file_groups_keep_existing_behavior(self):
        for name, groups, expected in [
            ('single', [['src/editor.py', 'src/viewer.py']], ['src/editor.py', 'src/viewer.py']),
            ('absent', [], []),
            ('empty', [[]], []),
        ]:
            with self.subTest(name=name):
                captured = self.capture_cli_file_groups(name, groups)
                self.assertEqual(captured['files'], expected)
                self.assertEqual([row['file'] for row in captured['native_report']['impact']], expected)


    def return_capture(self, packet, **kwargs):
        return wf.capture_return(packet, [sys.executable, 'native.py'],
                                 allow_execution=True, **kwargs)

    def test_capture_return_collects_real_root_peer_and_planned_untracked_without_allowlist_filter(self):
        peer = self.home / 'mobile-return'
        (peer / 'src').mkdir(parents=True)
        (peer / 'src/client.py').write_text('old\n', encoding='utf-8')
        (peer / 'src/prior.py').write_text('committed\n', encoding='utf-8')
        git(peer, 'init')
        git(peer, 'config', 'user.name', 'Fixture')
        git(peer, 'config', 'user.email', 'fixture@example.invalid')
        git(peer, 'add', 'src/client.py', 'src/prior.py')
        git(peer, 'commit', '-m', 'peer baseline')
        (peer / 'src/prior.py').write_text('modified before capture\n', encoding='utf-8')
        (peer / 'existing-cache.tmp').write_text('preexisting unselected cache', encoding='utf-8')
        (peer / 'src/recovered.py').write_text('recovered candidate', encoding='utf-8')
        (self.root / 'existing-cache.tmp').write_text('preexisting unselected cache', encoding='utf-8')
        (self.root / 'z-staged.py').write_text('preexisting untracked candidate', encoding='utf-8')
        excludes = peer / '.git/info/exclude'
        with excludes.open('a', encoding='utf-8') as ignore_file:
            ignore_file.write('\nignored-local.tmp\nplanned-local.tmp\nmade-visible.tmp\n')
        (peer / 'planned-local.tmp').write_text('planned ignored source', encoding='utf-8')
        (peer / 'made-visible.tmp').write_text('existing ignored file', encoding='utf-8')
        initial = self.capture(files=['src/editor.py', 'mobile/src/client.py', 'mobile/src/recovered.py',
                                      'mobile/planned-local.tmp'], peers={'mobile': str(peer)})
        self.assertIn('existing-cache.tmp', initial['baseline_untracked'])
        self.assertIn('existing-cache.tmp', initial['baseline_peer_untracked']['mobile'])
        self.assertIn('z-staged.py', initial['baseline_untracked'])
        packet = wf.start(initial, 'actual-return', 'coordinator', 'Inspect every actual consumer',
                          initial['files'], ['inspect all actual impacts'], ['title', 'tags', 'visibility'])
        self.change()
        git(self.root, 'add', 'src/editor.py')
        git(self.root, 'commit', '-m', 'normal source change')
        (peer / 'src/client.py').write_text('new\n', encoding='utf-8')
        (self.root / 'existing-cache.tmp').write_text('changed outside the plan', encoding='utf-8')
        (peer / 'existing-cache.tmp').write_text('changed outside the plan', encoding='utf-8')
        (peer / 'ignored-local.tmp').write_text('ignored by Git', encoding='utf-8')
        (peer / 'planned-local.tmp').write_text('changed planned source', encoding='utf-8')
        excludes.write_text(excludes.read_text(encoding='utf-8').replace('made-visible.tmp\n', ''),
                            encoding='utf-8')
        git(self.root, 'add', 'z-staged.py')
        (self.root / 'src/新 reader.py').write_text('unplanned\n', encoding='utf-8')
        after = self.return_capture(packet)
        expected = ['mobile/made-visible.tmp', 'mobile/planned-local.tmp', 'mobile/src/client.py', 'mobile/src/prior.py',
                    'mobile/src/recovered.py', 'src/editor.py', 'src/新 reader.py', 'z-staged.py']
        self.assertEqual(after['files'], expected)
        self.assertEqual([row['file'] for row in after['native_report']['impact']], expected)
        self.assertNotEqual(after['base']['head'], packet['base_sha'])
        self.assertEqual(packet['base_sha'], initial['base']['head'])
        result = wf.finish(packet, after, self.review())
        self.assertEqual(result['actual_files'], expected)
        self.assertFalse(result['structural_reconciliation'])
        self.assertIn('unplanned files: mobile/made-visible.tmp, mobile/src/prior.py, src/新 reader.py, z-staged.py',
                      result['issues'])

    def test_peer_alias_is_the_return_key_prefix_and_a_different_native_prefix_stays_unrouted(self):
        # The native router names a peer's files by its own prefix. The helper's only
        # explicit mapping is --peer ALIAS=CHECKOUT, whose alias is the key prefix.
        (self.root / 'native.py').write_text(NATIVE.replace(
            "'impact':[{'file':x,'pages':pages,'unregistered':False} for x in files]",
            "'impact':[{'file':x,'pages':pages if x.startswith('native-app/') else [],'unregistered':not x.startswith('native-app/')} for x in files]"), encoding='utf-8')
        git(self.root, 'commit', '-am', 'router with its own peer prefix')
        peer = self.home / 'peer-checkout'
        (peer / 'src').mkdir(parents=True)
        (peer / 'src/screen.ts').write_text('old\n', encoding='utf-8')
        git(peer, 'init')
        git(peer, 'config', 'user.name', 'Fixture')
        git(peer, 'config', 'user.email', 'fixture@example.invalid')
        git(peer, 'add', 'src/screen.ts')
        git(peer, 'commit', '-m', 'peer baseline')
        planned = ['native-app/src/screen.ts']
        for alias, routed in (('app', False), ('native-app', True)):
            initial = self.capture(files=planned, peers={alias: str(peer)})
            self.assertFalse(initial['native_report']['impact'][0]['unregistered'])
            # A different alias leaves the native key resolved against the root: no baseline.
            self.assertEqual(initial['planned_source_hashes'][planned[0]] is not None, routed)
            packet = wf.start(initial, 'peer-' + alias, 'coordinator', 'Edit the peer screen',
                              planned, ['inspect actual impacts'], ['title'])
            (peer / 'src/screen.ts').write_text('new\n', encoding='utf-8')
            after = self.return_capture(packet)
            self.assertEqual(after['files'], [alias + '/src/screen.ts'])
            row = after['native_report']['impact'][0]
            self.assertEqual((row['unregistered'], len(row['pages'])), (not routed, 3 if routed else 0))
            template = wf.review_template(packet, after)
            self.assertEqual(list(template['unregistered']), [] if routed else ['app/src/screen.ts'])
            if not routed:
                # Not "no impact": the diff stays unplanned and unregistered until reviewed.
                result = wf.finish(packet, after, template)
                self.assertFalse(result['structural_reconciliation'])
                self.assertTrue(any('unplanned files: app/src/screen.ts' in x for x in result['issues']))
            git(peer, 'checkout', '--', 'src/screen.ts')

    def test_capture_return_clean_readonly_is_empty_not_the_planned_list(self):
        initial = self.capture()
        packet = wf.start(initial, 'readonly-return', 'reviewer', 'Read only', [],
                          ['source report'], ['title', 'tags', 'visibility'], read_only=True)
        after = self.return_capture(packet)
        self.assertEqual(after['files'], [])
        self.assertEqual(after['native_report']['impact'], [])
        self.assertTrue(wf.finish(packet, after, self.review())['structural_reconciliation'])
        self.change()
        dirty = self.return_capture(packet)
        self.assertEqual(dirty['files'], ['src/editor.py'])
        self.assertFalse(wf.finish(packet, dirty, self.review())['structural_reconciliation'])

    def test_capture_return_retains_deletions_as_actual_changes(self):
        packet = self.packet()
        (self.root / 'src/editor.py').unlink()
        after = self.return_capture(packet)
        self.assertEqual(after['files'], ['src/editor.py'])
        self.assertIsNone(after['planned_source_hashes']['src/editor.py'])

    def test_capture_return_keeps_both_paths_of_root_and_peer_renames(self):
        peer = self.home / 'mobile-return'
        peer.mkdir()
        old_root, new_root = 'src/legacy view.py', 'src/新 view.py'
        old_peer, new_peer = 'old.py', 'new.py'
        owners = {old_root: 'feature.md', new_root: 'secondary.md', 'mobile/' + old_peer: 'consumer.md'}
        router = NATIVE.replace(
            "'pages':pages,'unregistered':False",
            "'pages':[page for page in pages if page['path'] == owners.get(x)],'unregistered':x not in owners",
        )
        (self.root / 'native.py').write_text(f'owners = {owners!r}\n' + router, encoding='utf-8')
        git(self.root, 'add', '--', 'native.py')
        git(peer, 'init')
        git(peer, 'config', 'user.name', 'Fixture')
        git(peer, 'config', 'user.email', 'fixture@example.invalid')
        original = ''.join(f'synthetic owner input {line}\n' for line in range(10))
        for checkout, path in ((self.root, old_root), (peer, old_peer)):
            (checkout / path).write_text(original, encoding='utf-8')
            git(checkout, 'add', '--', path)
            git(checkout, 'commit', '-m', 'Prepare the source move')
        git(self.root, 'config', 'diff.renames', 'true')
        git(peer, 'config', 'diff.renames', 'copies')

        initial = self.capture(files=[new_root, 'mobile/' + new_peer], peers={'mobile': str(peer)})
        packet = wf.start(initial, 'rename-return', 'coordinator', 'Review moved files',
                          initial['files'], ['check original and destination owners'], ['title'])
        git(self.root, 'mv', '--', old_root, new_root)
        git(peer, 'mv', '--', old_peer, new_peer)
        (peer / new_peer).write_text(original + 'one edit during the move\n', encoding='utf-8')
        git(peer, 'add', '--', new_peer)
        self.assertRegex(git(peer, 'diff', '--cached', '--name-status'), r'^R\d+\s+old\.py\s+new\.py$')
        git(peer, 'commit', '-m', 'Move the peer source')

        after = self.return_capture(packet)
        expected = sorted([old_root, new_root, 'mobile/' + old_peer, 'mobile/' + new_peer])
        self.assertEqual(after['files'], expected)
        impact = {row['file']: [page['path'] for page in row['pages']]
                  for row in after['native_report']['impact']}
        self.assertEqual(impact, {name: [owners[name]] if name in owners else [] for name in expected})
        template = wf.review_template(packet, after)
        self.assertEqual(set(template['pages']), set(owners.values()))
        self.assertEqual(list(template['unregistered']), ['mobile/' + new_peer])
        self.assertIsNone(after['planned_source_hashes'][old_root])
        self.assertIsNone(after['planned_source_hashes']['mobile/' + old_peer])
        self.assertIsNotNone(after['planned_source_hashes'][new_root])
        self.assertIsNotNone(after['planned_source_hashes']['mobile/' + new_peer])
        result = wf.finish(packet, after, self.review())
        self.assertEqual(result['actual_files'], expected)
        self.assertIn('unplanned files: mobile/old.py, src/legacy view.py', result['issues'])

        for checkout, old, new in ((self.root, old_root, new_root), (peer, old_peer, new_peer)):
            git(checkout, 'mv', '--', new, old)
        (peer / old_peer).write_text(original, encoding='utf-8')
        self.assertEqual(self.return_capture(packet)['files'], [])

    def test_capture_return_requires_review_of_changed_runtime_but_allows_normal_wiki_edits(self):
        packet = self.packet()
        (self.root / 'docs/wiki/consumer.md').write_text('updated original consumer rule', encoding='utf-8')
        self.assertIn('docs/wiki/consumer.md', self.return_capture(packet)['files'])
        marker = self.home / 'unreviewed-runtime-ran'
        (self.root / 'native.py').write_text(
            NATIVE + '\nPath(' + repr(str(marker)) + ').write_text("ran changed body", encoding="utf-8")\n',
            encoding='utf-8')
        blocked = False
        try:
            self.return_capture(packet)
        except ValueError as error:
            self.assertIn('runtime input', str(error))
            blocked = True
        self.assertFalse(marker.exists(), 'A changed runtime body executed without a fresh review boundary')
        self.assertTrue(blocked)

    def test_capture_return_runtime_change_in_collector_is_not_a_new_reviewed_baseline(self):
        packet = self.packet()
        marker = self.home / 'runtime-gap-ran'
        collector = wf.repository_changes

        def change_after_guard(*args, **kwargs):
            value = collector(*args, **kwargs)
            (self.root / 'native.py').write_text(
                NATIVE + '\nPath(' + repr(str(marker)) + ').write_text("changed runtime executed", encoding="utf-8")\n',
                encoding='utf-8')
            return value

        rejection = None
        with patch.object(wf, 'repository_changes', side_effect=change_after_guard):
            try:
                self.return_capture(packet)
            except ValueError as error:
                rejection = str(error)
        self.assertFalse(marker.exists(), 'A replaced runtime became a new accepted capture baseline')
        self.assertIsNotNone(rejection)
        self.assertIn('runtime', rejection)

    def test_root_paths_cannot_be_shadowed_by_the_peer_alias_namespace(self):
        packet = self.packet()
        peers = {'mobile': {'root': str(self.home / 'synthetic-peer'), 'available': True, 'head': 'peer-sha'}}
        (self.root / 'mobile').mkdir()
        (self.root / 'mobile/client.py').write_text('physical root source', encoding='utf-8')
        legacy = copy.deepcopy(packet)
        legacy['context']['peers'] = peers
        after = {'root': str(self.root), 'peers': peers}
        with self.assertRaisesRegex(ValueError, 'namespace'):
            wf.source_hash(self.root, 'mobile/client.py', peers)
        with self.assertRaisesRegex(ValueError, 'namespace'):
            wf.repository_changes(legacy, after)
        with self.assertRaisesRegex(ValueError, 'namespace'):
            self.capture(peers={'mobile': str(self.home / 'absent-peer')})
        # Legacy root deletion still has an ambiguous label after its directory is gone.
        (self.root / 'mobile/client.py').unlink()
        (self.root / 'mobile').rmdir()
        with patch.object(wf, 'changed_files', return_value=['mobile/client.py']):
            with self.assertRaisesRegex(ValueError, 'namespace'):
                wf.repository_changes(legacy, after)
        # A distinct explicit alias preserves the existing path format.
        (self.root / 'mobile').mkdir()
        (self.root / 'mobile/client.py').write_text('root source retained', encoding='utf-8')
        self.assertEqual(wf.source_hash(self.root, 'mobile/client.py', {'other-peer': peers['mobile']}),
                         wf.file_hash(self.root / 'mobile/client.py'))

    def test_capture_return_requires_explicit_native_opt_in_and_matching_caller_argv(self):
        packet = self.packet()
        with patch.object(wf, 'capture', side_effect=AssertionError('must not execute native')):
            with self.assertRaisesRegex(ValueError, 'explicit opt-in'):
                wf.capture_return(packet, [sys.executable, 'native.py'])
            with self.assertRaisesRegex(ValueError, 'argv'):
                wf.capture_return(packet, ['not-the-reviewed-command'], allow_execution=True)
            damaged = copy.deepcopy(packet)
            damaged['context']['native_report']['cards'][0]['title'] = 'changed saved context'
            with self.assertRaisesRegex(ValueError, 'changed'):
                self.return_capture(damaged)
            damaged = copy.deepcopy(packet)
            damaged['base_sha'] = 'HEAD'
            with self.assertRaisesRegex(ValueError, 'base'):
                self.return_capture(damaged)

    def test_capture_return_missing_peer_and_changed_artifact_fail_before_native_execution(self):
        artifact = self.home / 'original-evidence.json'
        artifact.write_text('original selected evidence', encoding='utf-8')
        artifact = artifact.resolve(strict=True)
        packet = self.packet(self.capture(peers={'mobile': str(self.home / 'absent-peer')},
                                         preserve_artifacts=[str(artifact)]))
        with patch.object(wf, 'capture', side_effect=AssertionError('must not execute native')):
            with self.assertRaisesRegex(ValueError, 'unavailable'):
                self.return_capture(packet)
        packet = self.packet(self.capture(preserve_artifacts=[str(artifact)]))
        artifact.write_text('overwritten evidence', encoding='utf-8')
        with patch.object(wf, 'capture', side_effect=AssertionError('must not execute native')):
            with self.assertRaisesRegex(ValueError, 'artifact'):
                self.return_capture(packet)

    def test_capture_return_refuses_scope_or_source_changes_during_capture_without_retry(self):
        packet = self.packet()
        self.change()
        original_capture = wf.capture
        for change in ('source', 'scope'):
            with self.subTest(change=change):
                def race(*args, **kwargs):
                    value = original_capture(*args, **kwargs)
                    if change == 'source':
                        with (self.root / 'src/editor.py').open('a', encoding='utf-8') as out:
                            out.write('race = True\n')
                    else:
                        (self.root / 'src/late.py').write_text('late consumer\n', encoding='utf-8')
                    return value
                with patch.object(wf, 'capture', side_effect=race) as call:
                    with self.assertRaisesRegex(ValueError, 'changed during return capture'):
                        self.return_capture(packet)
                    self.assertEqual(call.call_count, 1)

    def test_capture_return_cli_derives_actual_files_and_preserves_original_output(self):
        packet = self.packet()
        packet_path, output = self.home / 'task.json', self.home / 'actual.json'
        wf.write_new(packet_path, packet)
        self.change()
        command = [sys.executable, str(ROOT / 'project-wiki/scripts/workflow.py'), 'capture-return',
                   '--packet', str(packet_path), '--native-argv', json.dumps([sys.executable, 'native.py']),
                   '--allow-native-execution', '--output', str(output)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        value = json.loads(output.read_text(encoding='utf-8'))
        self.assertEqual(value['files'], ['src/editor.py'])
        before = output.read_bytes()
        again = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(again.returncode, 0)
        self.assertEqual(output.read_bytes(), before)

    def test_manual_empty_implementation_return_still_fails_existing_coverage_gate(self):
        packet = self.packet()
        self.change()
        after = wf.capture(self.root, 'editor task', [], [sys.executable, 'native.py'],
                           ['native.py'], allow_execution=True)
        result = wf.finish(packet, after, self.review())
        self.assertFalse(result['structural_reconciliation'])
        self.assertIn('actual diff is not completely covered by the final native impact query', result['issues'])


class NativeSourceContextTests(unittest.TestCase):
    setUp = WorkflowTests.setUp
    capture = WorkflowTests.capture
    packet = WorkflowTests.packet
    review = WorkflowTests.review
    pointer = '/workflow/context/sources'

    def test_capture_return_preserves_strict_peer_selection_instead_of_using_ambient_default(self):
        peer = self.peer()
        selector = self.home / 'native-sources.json'
        # Model an external selection change without replacing the reviewed native program.
        sources = ("json.loads((Path(__file__).resolve().parent.parent / 'native-sources.json')"
                   ".read_text(encoding='utf-8'))")
        (self.root / 'native.py').write_text(
            NATIVE.replace("'placementIssues':[]",
                           f"'workflow':{{'context':{{'sources':{sources}}}}}, 'placementIssues':[]"),
            encoding='utf-8')
        selector.write_text(json.dumps({'server': self.identity(), 'selected-client': self.identity(peer)}),
                            encoding='utf-8')
        captured = self.capture(peers={'client': str(peer)}, native_source_context=self.pointer)
        packet = self.packet(captured)
        (peer / 'client.py').write_text('changed consumer\n', encoding='utf-8')
        after = wf.capture_return(packet, [sys.executable, 'native.py'], allow_execution=True)
        self.assertEqual(after['native_source_context'], self.pointer)
        self.assertEqual(after['native_source_comparison']['status'], 'matched')
        self.assertIn('client/client.py', after['files'])
        damaged = copy.deepcopy(packet)
        damaged['context'].pop('native_source_comparison')
        with patch.object(wf, 'capture', side_effect=AssertionError('no native execution')):
            with self.assertRaisesRegex(ValueError, 'comparison'):
                wf.capture_return(damaged, [sys.executable, 'native.py'], allow_execution=True)
        selector.write_text(json.dumps({'server': self.identity(), 'selected-client': self.identity()}),
                            encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'does not match'):
            wf.capture_return(packet, [sys.executable, 'native.py'], allow_execution=True)

    @unittest.skipUnless(os.name == 'nt', 'Windows drops empty values when rewriting os.environ')
    def test_strict_peer_selection_with_inherited_empty_git_config(self):
        # An empty credential.helper is valid. A missing GIT_CONFIG_VALUE_0 is a Git error.
        env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_CONFIG_')}
        env.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='credential.helper', GIT_CONFIG_VALUE_0='')
        case = ('test_workflow.NativeSourceContextTests.'
                'test_capture_return_preserves_strict_peer_selection_instead_of_using_ambient_default')
        result = subprocess.run([sys.executable, '-m', 'unittest', case],
                                cwd=Path(__file__).resolve().parent, env=env,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def observe(self, rows):
        workflow = {'context': {'sources': rows}}
        (self.root / 'native.py').write_text(
            NATIVE.replace("'placementIssues':[]", "'workflow':" + repr(workflow) + ", 'placementIssues':[]"),
            encoding='utf-8')

    def identity(self, root=None):
        root = root or self.root
        return {'root': str(root), 'revision': git(root, 'rev-parse', 'HEAD')}

    def peer(self):
        peer = self.home / 'peer'
        peer.mkdir()
        git(peer, 'init')
        git(peer, 'config', 'user.name', 'Fixture')
        git(peer, 'config', 'user.email', 'fixture@example.invalid')
        (peer / 'client.py').write_text('value = 1\n', encoding='utf-8')
        git(peer, 'add', 'client.py')
        git(peer, 'commit', '-m', 'peer baseline')
        return peer

    def test_matching_arbitrary_native_labels_are_bound_and_visible_in_all_views(self):
        peer = self.peer()
        self.observe({'server-snapshot': self.identity(), 'reader-selected-client': self.identity(peer)})
        captured = self.capture(peers={'client': str(peer)}, native_source_context=self.pointer)
        packet = self.packet(captured)
        expected = captured['native_source_comparison']
        self.assertEqual(expected['status'], 'matched')
        self.assertEqual(expected['checkouts']['peer:client']['head'], git(peer, 'rev-parse', 'HEAD'))
        for view, path in [('index', None), ('all', None), ('feature', 'feature.md'), ('impact', 'src/editor.py')]:
            self.assertEqual(wf.task_view(packet, view, path)['native_source_comparison'], expected)
        child = wf.delegate(packet, 'reviewer', 'child', [], read_only=True)
        self.assertEqual(wf.task_view(child, 'index')['native_source_comparison'], expected)
        self.assertEqual(captured['evidence']['agent_use'], 'unverified')

    def test_wrong_native_peer_selection_rejects_even_when_declared_peer_hashes_are_current(self):
        peer = self.peer()
        self.observe({'main': self.identity(), 'ambient-client': self.identity(self.root)})
        # Existing capture semantics remain backward compatible and visibly unverified.
        old_style = self.capture(peers={'client': str(peer)})
        self.assertEqual(old_style['native_source_comparison']['status'], 'not_requested')
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.capture(peers={'client': str(peer)}, native_source_context=self.pointer)

    def test_same_checkout_but_old_revision_is_not_a_matching_source(self):
        observed = self.identity()
        observed['revision'] = '0' * 40
        self.observe({'native-root': observed})
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.capture(native_source_context=self.pointer)

    def test_unrelated_optional_native_source_cannot_block_selected_root(self):
        self.observe({'selected-project': self.identity(),
                      'malformed-optional': {'root': 'unselected\x00path', 'revision': None},
                      'unselected-client': {'root': str(self.home / 'not-selected'), 'revision': None}})
        captured = self.capture(native_source_context=self.pointer)
        self.assertEqual(captured['native_source_comparison']['status'], 'matched')
        self.assertEqual(set(captured['native_source_comparison']['checkouts']), {'root'})

    def test_json_pointer_accepts_arrays_and_escaped_object_keys(self):
        rows = {'selected': self.identity()}
        for report, pointer in [({'runs': [{'sources': rows}]}, '/runs/0/sources'),
                                ({'a/b': {'~sources': rows}}, '/a~1b/~0sources')]:
            with self.subTest(pointer=pointer):
                result = wf.compare_native_sources(report, pointer, self.root,
                                                    self.identity()['revision'], {})
                self.assertEqual(result['status'], 'matched')
        for pointer in ['/runs/1/sources', '/runs/-1/sources', '/runs/00/sources',
                        '/runs/-/sources', '/runs/x/sources', '/a~2b/~0sources', '/a~/~0sources']:
            with self.subTest(pointer=pointer), self.assertRaises(ValueError):
                wf.compare_native_sources({'runs': [{'sources': rows}], 'a~2b': {'~sources': rows}},
                                           pointer, self.root, self.identity()['revision'], {})

    def test_strict_capture_missing_comparison_is_rejected_and_never_displayed_as_legacy(self):
        self.observe({'project': self.identity()})
        captured = self.capture(native_source_context=self.pointer)
        packet = self.packet(captured)
        del captured['native_source_comparison']
        with self.assertRaisesRegex(ValueError, 'comparison is missing'):
            self.packet(captured)
        packet['context'] = captured
        shown = wf.task_view(packet, 'index')
        self.assertEqual(shown['native_source_comparison']['status'], 'unavailable')
        self.assertIn('historical', shown['freshness'])
        legacy = self.capture()
        legacy.pop('native_source_comparison')
        legacy.pop('native_source_context')
        self.assertEqual(wf.task_view(self.packet(legacy), 'index')['native_source_comparison']['status'],
                         'not_requested')

    def test_final_receipt_retains_strict_and_legacy_source_comparison(self):
        self.observe({'project': self.identity()})
        for pointer in [self.pointer, None]:
            with self.subTest(pointer=pointer):
                captured = self.capture(native_source_context=pointer)
                result = wf.finish(self.packet(captured), captured, self.review())
                self.assertEqual(result['native_source_context'], pointer)
                self.assertEqual(result['native_source_comparison'], captured['native_source_comparison'])

    def test_unavailable_and_conflicting_native_identity_are_not_empty_success(self):
        for revision in [None, '']:
            with self.subTest(revision=revision):
                self.observe({'root': {'root': str(self.root), 'revision': revision}})
                with self.assertRaisesRegex(ValueError, 'unavailable or malformed'):
                    self.capture(native_source_context=self.pointer)
        self.observe({'one': self.identity(), 'two': {'root': str(self.root), 'revision': '0' * 40}})
        with self.assertRaisesRegex(ValueError, 'disagree'):
            self.capture(native_source_context=self.pointer)

    def test_root_named_peer_cannot_override_required_primary_checkout(self):
        peer = self.peer()
        self.observe({'client': self.identity(peer)})
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.capture(peers={'root': str(peer)}, native_source_context=self.pointer)

    def test_missing_metadata_and_bad_pointer_remain_explicit(self):
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            self.capture(native_source_context=self.pointer)
        for pointer in ['', 'workflow/context/sources']:
            with self.subTest(pointer=pointer), self.assertRaisesRegex(ValueError, 'JSON pointer'):
                self.capture(native_source_context=pointer)

    def test_saved_comparison_is_rechecked_and_cannot_be_silently_dropped_at_finish(self):
        self.observe({'project': self.identity()})
        captured = self.capture(native_source_context=self.pointer)
        altered = copy.deepcopy(captured)
        altered['native_source_comparison']['status'] = 'verified-reading'
        with self.assertRaisesRegex(ValueError, 'changed after capture'):
            self.packet(altered)
        packet = self.packet(captured)
        unchecked_after = self.capture()
        with self.assertRaisesRegex(ValueError, 'policy differs'):
            wf.finish(packet, unchecked_after, self.review())

    def test_actual_cli_passes_the_declared_source_context_to_capture(self):
        self.observe({'project': self.identity()})
        target = self.home / 'strict-capture.json'
        cp = subprocess.run([sys.executable, str(ROOT / 'project-wiki/scripts/workflow.py'), 'capture',
                             '--root', str(self.root), '--query', 'editor task', '--files', 'src/editor.py',
                             '--native-argv', json.dumps([sys.executable, 'native.py']), '--runtime-input', 'native.py',
                             '--allow-native-execution', '--native-source-context', self.pointer, '--output', str(target)],
                            text=True, capture_output=True)
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
        self.assertEqual(json.loads(target.read_text(encoding='utf-8'))['native_source_comparison']['status'], 'matched')


class PreservedEvidenceTests(unittest.TestCase):
    """Explicit private evidence is separate from the repository edit scope."""

    def setUp(self):
        WorkflowTests.setUp(self)
        # Hosted Windows TEMP may use a short-name/aliased parent. Select its
        # real path; the production policy deliberately rejects path aliases.
        self.home = self.home.resolve(strict=True)
        self.artifact = self.home / 'original-result.json'
        self.artifact.write_text('{"result":"FAIL"}\n', encoding='utf-8')

    def capture(self, **kw):
        return wf.capture(self.root, 'editor task', [], [sys.executable, 'native.py'],
                          ['native.py'], allow_execution=True, **kw)

    def packet(self, captured):
        return wf.start(captured, 'evidence-review', 'root', 'Preserve original evidence', [],
                        ['Original evidence remains inspectable'], ['preserve evidence'], read_only=True)

    def review(self):
        return {'pages': {}, 'capabilities': {'preserve evidence': {
            'status': 'gap', 'reason': 'Hash observations do not establish semantics or business acceptance'}},
            'handoff': {'remaining': ['Actual implementation/runtime'], 'next_safe_action': 'Continue scoped work'}}

    def guarded(self):
        return self.capture(preserve_artifacts=[str(self.artifact)])

    def test_cli_missing_second_selection_has_private_ordinal(self):
        target = self.home / 'refused-capture.json'
        missing = self.home / 'private-missing-evidence.json'
        with self.assertRaises(ValueError) as raised:
            wf.artifact_snapshot([str(self.artifact), str(missing)])
        self.assertIsInstance(raised.exception.__cause__, FileNotFoundError)
        self.assertEqual(Path(raised.exception.__cause__.filename), missing)
        cp = subprocess.run([sys.executable, str(ROOT / 'project-wiki/scripts/workflow.py'), 'capture',
                             '--root', str(self.root), '--query', 'editor task', '--native-argv',
                             json.dumps([sys.executable, 'native.py']), '--runtime-input', 'native.py',
                             '--preserve-artifact', str(self.artifact), '--preserve-artifact', str(missing),
                             '--allow-native-execution', '--output', str(target)], text=True, capture_output=True)
        self.assertEqual(cp.returncode, 1)
        self.assertEqual(json.loads(cp.stdout), {
            'ok': False, 'error': 'Selected artifact is missing or unreadable (selection item 2)',
            'completion': 'not established'})
        self.assertFalse(target.exists())
        for private in (str(self.home), missing.name, self.artifact.read_text(encoding='utf-8')):
            self.assertNotIn(private, cp.stdout + cp.stderr)
        self.assertEqual(cp.stderr, '')

    def test_item_ordinal_uses_current_list_not_original_cli_position(self):
        earlier = self.home / 'aaa-evidence'
        earlier.write_bytes(b'private contents')
        paths = [str(self.artifact), str(earlier)]
        saved = wf.artifact_snapshot(paths)
        self.assertEqual(list(saved), sorted(paths))
        self.artifact.unlink()
        with self.assertRaisesRegex(ValueError, r'\(selection item 1\)$'):
            wf.artifact_snapshot(paths)
        with self.assertRaisesRegex(ValueError, r'\(selection item 2\)$'):
            wf.artifact_snapshot(list(saved))

    def test_item_refusals_keep_prefix_without_paths_or_os_error(self):
        for invalid, prefix in ((str(self.home), 'Preserved artifact must be an existing real file'),
                                ('private-relative', 'Preserved artifact must be an absolute real file, not an alias')):
            with self.subTest(kind=prefix), self.assertRaises(ValueError) as raised:
                wf.artifact_snapshot([str(self.artifact), invalid])
            self.assertEqual(str(raised.exception), prefix + ' (selection item 2)')
        with patch.object(wf, 'file_hash', side_effect=[wf.sha(b'first'), PermissionError(13, 'private OS details', str(self.artifact))]):
            with self.assertRaises(ValueError) as raised:
                wf.artifact_snapshot([str(self.artifact), str(self.artifact)])
        self.assertEqual(str(raised.exception), 'Selected artifact is missing or unreadable (selection item 2)')
        self.assertNotIn('private OS details', str(raised.exception))
        with self.assertRaisesRegex(ValueError, '^Preserved artifact selection must be a list of absolute file paths$'):
            wf.artifact_snapshot(['bad\0path'])

    @unittest.skipUnless(os.name == 'posix' and hasattr(os, 'geteuid') and os.geteuid() != 0,
                         'Real mode-bit unreadability requires a non-root POSIX process')
    def test_real_unreadable_second_file(self):
        unreadable = self.home / 'private-unreadable'
        unreadable.write_bytes(b'private contents')
        unreadable.chmod(0)
        try:
            with self.assertRaisesRegex(ValueError, r'^Selected artifact is missing or unreadable \(selection item 2\)$'):
                wf.artifact_snapshot([str(self.artifact), str(unreadable)])
        finally:
            unreadable.chmod(0o600)

    def test_legacy_unselected_files_are_explicitly_not_observed(self):
        captured = self.capture()
        result = wf.finish(self.packet(captured), self.capture(), self.review())
        self.assertEqual(result['artifact_preservation']['status'], 'not_requested')
        self.assertFalse(result['artifact_preservation']['write_prevention'])

    def test_unchanged_private_artifact_follows_delegation_views_and_finish(self):
        captured = self.guarded()
        packet = self.packet(captured)
        child = wf.delegate(packet, 'reader', 'child', [], read_only=True)
        for view in ('index', 'all'):
            record = wf.task_view(child, view)['artifact_preservation']
            self.assertEqual(record['paths'], [str(self.artifact.resolve())])
            self.assertEqual(record['captured_sha256'], captured['preserved_artifact_hashes'])
        result = wf.finish(child, self.guarded(), self.review())
        self.assertTrue(result['structural_reconciliation'], result['issues'])
        self.assertEqual(result['actual_files'], [])
        self.assertEqual(result['artifact_preservation']['status'], 'unchanged_at_finish')
        self.assertEqual(result['capability_gaps'], ['preserve evidence'])

    def test_overwritten_private_artifact_cannot_silently_return_as_unchanged_git(self):
        captured = self.guarded()
        packet = self.packet(captured)
        self.artifact.write_text('{"result":"PASS"}\n', encoding='utf-8')
        self.assertEqual(wf.changed_files(self.root, packet['base_sha'], captured['baseline_untracked']), [])
        with self.assertRaisesRegex(ValueError, 'artifact'):
            wf.start(captured, 'other', 'root', 'New work', [], ['Check'], ['Result'], read_only=True)
        with self.assertRaisesRegex(ValueError, 'artifact'):
            wf.delegate(packet, 'reader', 'child', [], read_only=True)
        self.assertIn('historical', wf.task_view(packet)['freshness'])
        after = self.guarded()
        for operation in (wf.review_template, lambda p, a: wf.finish(p, a, self.review())):
            with self.assertRaisesRegex(ValueError, 'artifact'):
                operation(packet, after)

    def test_selected_policy_cannot_be_dropped_expanded_or_replaced_at_return(self):
        packet = self.packet(self.guarded())
        other = self.home / 'other-result.json'
        other.write_bytes(self.artifact.read_bytes())
        for paths in ([], [str(other)], [str(self.artifact), str(other)]):
            after = self.capture(preserve_artifacts=paths)
            for operation in (wf.review_template, lambda p, a: wf.finish(p, a, self.review())):
                with self.assertRaisesRegex(ValueError, 'artifact'):
                    operation(packet, after)

    def test_missing_or_invalid_saved_hash_record_is_not_a_legacy_capture(self):
        original = self.guarded()
        for bad in ({}, {str(self.artifact): None}, {str(self.artifact): 'not-a-sha256'}):
            captured = copy.deepcopy(original)
            captured['preserved_artifact_hashes'] = bad
            with self.assertRaisesRegex(ValueError, 'artifact'):
                self.packet(captured)
        captured = copy.deepcopy(original)
        captured.pop('preserved_artifact_hashes')
        with self.assertRaisesRegex(ValueError, 'artifact'):
            self.packet(captured)

    def test_capture_detects_selected_artifact_changed_by_native_router(self):
        native = self.root / 'native.py'
        native.write_text('from pathlib import Path\nPath(' + repr(str(self.artifact)) +
                          ').write_text("changed by fixture")\n' + NATIVE, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'artifact'):
            self.guarded()

    def test_missing_directory_relative_and_invalid_artifact_inputs_are_refused(self):
        for paths in ([str(self.home / 'missing')], [str(self.home)], ['relative.json'], ['bad\0path'], 'not-a-list'):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                self.capture(preserve_artifacts=paths)
        captured = self.guarded()
        self.artifact.unlink()
        with self.assertRaisesRegex(ValueError, 'artifact'):
            self.packet(captured)

    def test_exact_restoration_is_only_a_checkpoint_observation(self):
        original = self.artifact.read_bytes()
        packet = self.packet(self.guarded())
        self.artifact.write_text('intermediate change', encoding='utf-8')
        self.artifact.write_bytes(original)
        result = wf.finish(packet, self.guarded(), self.review())
        self.assertEqual(result['artifact_preservation']['status'], 'unchanged_at_finish')
        self.assertFalse(result['artifact_preservation']['continuous_monitoring'])
        self.assertFalse(result['artifact_preservation']['write_prevention'])

    def test_legitimate_source_diff_is_not_confused_with_private_evidence_mutation(self):
        captured = wf.capture(self.root, 'editor task', ['src/editor.py'], [sys.executable, 'native.py'],
                              ['native.py'], allow_execution=True, preserve_artifacts=[str(self.artifact)])
        packet = WorkflowTests.packet(self, captured)
        WorkflowTests.change(self)
        after = wf.capture(self.root, 'editor task', ['src/editor.py'], [sys.executable, 'native.py'],
                           ['native.py'], allow_execution=True, preserve_artifacts=[str(self.artifact)])
        result = wf.finish(packet, after, WorkflowTests.review(self))
        self.assertTrue(result['structural_reconciliation'], result['issues'])
        self.assertEqual(result['actual_files'], ['src/editor.py'])
        self.assertEqual(result['artifact_preservation']['status'], 'unchanged_at_finish')

    def test_cli_carries_selection_and_does_not_copy_artifact_contents(self):
        target = self.home / 'guarded-capture.json'
        cp = subprocess.run([sys.executable, str(ROOT / 'project-wiki/scripts/workflow.py'), 'capture',
                             '--root', str(self.root), '--query', 'editor task', '--native-argv',
                             json.dumps([sys.executable, 'native.py']), '--runtime-input', 'native.py',
                             '--preserve-artifact', str(self.artifact), '--allow-native-execution',
                             '--output', str(target)], text=True, capture_output=True)
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
        result = json.loads(target.read_text(encoding='utf-8'))
        self.assertEqual(result['preserve_artifacts'], [str(self.artifact.resolve())])
        self.assertNotIn('"result":"FAIL"', target.read_text(encoding='utf-8'))

    def test_saved_selected_record_missing_in_view_is_unavailable_not_a_verified_legacy(self):
        packet = self.packet(self.guarded())
        packet['context'].pop('preserved_artifact_hashes')
        result = wf.task_view(packet)
        self.assertEqual(result['artifact_preservation']['status'], 'unavailable')
        self.assertIn('historical', result['freshness'])

    def test_cli_never_uses_a_selected_existing_artifact_as_its_new_output(self):
        original = self.artifact.read_bytes()
        cp = subprocess.run([sys.executable, str(ROOT / 'project-wiki/scripts/workflow.py'), 'capture',
                             '--root', str(self.root), '--query', 'editor task', '--native-argv',
                             json.dumps([sys.executable, 'native.py']), '--runtime-input', 'native.py',
                             '--preserve-artifact', str(self.artifact), '--allow-native-execution',
                             '--output', str(self.artifact)], text=True, capture_output=True)
        self.assertEqual(cp.returncode, 1)
        self.assertEqual(self.artifact.read_bytes(), original)

    def test_symlink_file_and_parent_alias_are_not_preserved_as_real_paths(self):
        link = self.home / 'evidence-alias'
        parent = self.home / 'parent-alias'
        real = self.home / 'real'
        real.mkdir()
        (real / 'result').write_bytes(b'original')
        try:
            link.symlink_to(self.artifact)
            parent.symlink_to(real, target_is_directory=True)
        except OSError as error:
            self.skipTest('This host cannot create symlinks: ' + type(error).__name__)
        for path in (link, parent / 'result'):
            with self.assertRaisesRegex(ValueError, r'Preserved artifact.*\(selection item 2\)$') as raised:
                self.capture(preserve_artifacts=[str(self.artifact), str(path)])
            self.assertNotIn(str(self.home), str(raised.exception))


if __name__=='__main__':
    unittest.main()
