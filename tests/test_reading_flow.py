"""Regression counterexamples from actual oversized/repeated/mixed reading flows."""
import base64
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import test_context_reading as fixture
wf = fixture.wf

class ReadingFlowTests(unittest.TestCase):
    setUp = fixture.ContextReadingTests.setUp
    git = fixture.ContextReadingTests.git
    prepare = fixture.ContextReadingTests.prepare
    view = fixture.ContextReadingTests.view

    def collect(self, text, *, budget=1100, identity='page:feature', command=None):
        read = wf.reading_module()
        cursor = None
        chunks = []
        for _ in range(500):
            part = read.text_page(text, identity, command or ['python','workflow.py','show','--capture','saved.json','--view','page','--path','feature.md'], budget=budget, cursor=cursor)
            self.assertLessEqual(len(part['text'].encode('utf-8')), budget)
            self.assertEqual(part['start'], sum(len(x) for x in chunks))
            chunks.append(part['content'])
            if part['next_cursor'] is None:
                self.assertIn('COMPLETE',part['text'])
                break
            self.assertIn('--cursor', part['text'])
            cursor=part['next_cursor']
        else: self.fail('pagination failed to make progress')
        self.assertEqual(''.join(chunks), text)
        return chunks

    def test_capture_index_alias_keeps_saved_scope_and_snapshot_boundary(self):
        c=self.prepare()
        with patch.object(wf,'git',side_effect=AssertionError('snapshot must not call git')):
            expected=self.view(c,'summary',snapshot_only=True)
            self.assertEqual(self.view(c,'index',snapshot_only=True),expected)

    def test_capture_index_cli_continues_every_owner_without_changing_view(self):
        import shlex
        c=self.prepare()
        c['native_report']['impact'][0]['pages'] += [
            {'path':f'owner-{i}-'+('规则'*30)+'.md','title':'规则','symbols':[]}
            for i in range(80)]
        c['native_report_canonical_sha256']=wf.report_hash(c['native_report'])
        out=Path(self.tmp.name)/'saved context.json';wf.write_new(out,c)
        args=[sys.executable,str(wf.__file__),'show','--capture',str(out),'--view','index','--snapshot-only']
        chunks=[]
        for _ in range(30):
            cp=subprocess.run(args,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(cp.returncode,0,cp.stdout+cp.stderr)
            self.assertLessEqual(len(cp.stdout.encode('utf-8')),6000)
            self.assertLessEqual(len(cp.stdout.splitlines()),60)
            start=cp.stdout.index('--- CONTENT ---\n')+len('--- CONTENT ---\n')
            end=cp.stdout.rindex('\n--- END CONTENT ---')
            chunks.append(cp.stdout[start:end])
            tail=cp.stdout[end:]
            if '\nNEXT: ' not in tail:break
            command=tail.split('\nNEXT: ',1)[1].strip()
            if sys.platform=='win32':
                import re
                args=[m.replace("''", "'") for m in re.findall(r"'((?:''|[^'])*)'",command)]
            else:args=shlex.split(command)
            self.assertEqual(args[args.index('--view')+1],'index')
            self.assertIn('--snapshot-only',args)
        else:self.fail('index continuation never completed')
        self.assertGreater(len(chunks),1)
        expected=wf.reading_module().summary_text(self.view(c,'summary',snapshot_only=True),str(out.resolve()))
        self.assertEqual(''.join(chunks),expected)

    def test_giant_unicode_line_and_section_reconstruct_without_loss(self):
        chunks=self.collect('## 巨型节\n'+'𐍈夜鹭日历'*2200+'\nTAIL\n')
        self.assertGreater(len(chunks),2)
    def test_short_lines_respect_line_budget_and_head80_keeps_next_command(self):
        read=wf.reading_module();p=read.text_page('row\n'*1000,'id',['python','show'])
        self.assertLessEqual(len(p['text'].splitlines()),60)
        self.assertIn('--cursor','\n'.join(p['text'].splitlines()[:80]))
        self.collect('row\n'*1000)
    def test_default_body_does_not_duplicate_large_authored_current_state(self):
        p=self.view(self.prepare(),'page','feature.md')
        t=wf.reading_module().render_page(p,'saved.json')
        self.assertEqual(t.count('Source behavior reviewed; runtime acceptance unknown.'),1)
    def test_summary_owners_and_omissions_are_all_reachable(self):
        v=self.view(self.prepare())
        v['files']=[{'file':f'src/f{i}.py','pages':['feature.md','consumer.md'],'unregistered':False} for i in range(300)]
        read=wf.reading_module()
        text=read.summary_text(v,'saved.json')
        self.collect(text)
    def test_known_file_owners_are_usable_in_first_bounded_view_despite_many_candidates(self):
        v=self.view(self.prepare())
        v['files']=[{'file':'services/mcp/src/tools/registry.ts','pages':['18-assistant-mcp/02-tools.md','05-consult-loop/03-reschedule.md'],'unregistered':False}]
        v['unexpanded_candidates']=[{'path':f'candidate-{i}.md','title':'候选规则'*20} for i in range(200)]
        before=copy.deepcopy(v)
        read=wf.reading_module()
        first=read.render_summary(v,'saved.json',budget=1400,line_budget=20)
        self.assertLessEqual(len(first.encode('utf-8')),1400)
        for value in ['services/mcp/src/tools/registry.ts','18-assistant-mcp/02-tools.md','05-consult-loop/03-reschedule.md']:
            self.assertIn(value,first)
        self.assertIn('Source: '+v['source_revision'],first)
        self.assertIn('Freshness: '+v['freshness'],first)
        self.assertEqual(v,before)
        self.collect(read.summary_text(v,'saved.json'))

    def test_query_only_first_view_shows_matched_card_before_large_candidate_inventory(self):
        v=self.view(self.prepare());v['files']=[]
        v['selected_cards']=[{'path':'selected-feature.md','title':'Target feature'}]
        v['unexpanded_candidates']=[{'path':f'candidate-{i}.md','title':'候选规则'*20} for i in range(200)]
        before=copy.deepcopy(v)
        read=wf.reading_module()
        first=read.render_summary(v,'saved.json',budget=1400,line_budget=20)
        self.assertIn('selected-feature.md',first)
        self.assertLessEqual(len(first.encode('utf-8')),1400)
        self.assertEqual(v,before)
        self.collect(read.summary_text(v,'saved.json'))

    def test_cursor_rejects_changed_content_and_wrong_view(self):
        read=wf.reading_module();p=read.text_page('x'*4000,'first',['python','show'],budget=800)
        for text,identity in [('y'*4000,'first'),('x'*4000,'other')]:
            with self.subTest(identity=identity),self.assertRaisesRegex(ValueError,'cursor'):
                read.text_page(text,identity,['python','show'],budget=800,cursor=p['next_cursor'])
    def test_cursor_rejects_malformed_or_nonadvancing_values(self):
        read=wf.reading_module()
        for token in ['?', 'abcd', base64.urlsafe_b64encode(b'{}').decode()]:
            with self.subTest(token=token),self.assertRaisesRegex(ValueError,'cursor'):
                read.text_page('body','id',['python','show'],cursor=token)
    def test_tiny_budget_or_overlong_command_fails_explicitly(self):
        read=wf.reading_module()
        for budget,cmd in [(20,['python']), (700,['python','x'*2000])]:
            with self.subTest(budget=budget),self.assertRaisesRegex(ValueError,'budget'):
                read.text_page('x'*5000,'id',cmd,budget=budget)
    def test_small_view_stays_complete_and_does_not_add_cursor(self):
        read=wf.reading_module();p=read.text_page('short\n','id',['python','show'])
        self.assertEqual(p['content'],'short\n');self.assertIsNone(p['next_cursor'])
    def test_page_render_returns_real_continuation_not_heading_refusal(self):
        c=self.prepare();p=self.view(c,'page','feature.md');p['body_markdown']+='\n'+'正文'*6000
        t=wf.reading_module().render_page(p,'saved.json',budget=1200)
        self.assertIn('--cursor',t);self.assertNotIn('body not delivered',t)
        self.assertIn('AUTHORED',t)
    def test_cli_large_impact_defaults_to_bounded_text_with_next_argv(self):
        c=self.prepare();c['native_report']['impact'][0]['pages'][0]['details']='符号'*7000
        c['native_report_canonical_sha256']=wf.report_hash(c['native_report'])
        out=Path(self.tmp.name)/'capture.json';wf.write_new(out,c)
        cp=subprocess.run([sys.executable,str(wf.__file__),'show','--capture',str(out),'--view','impact','--path','src/editor.py','--snapshot-only'],capture_output=True,text=True, encoding="utf-8")
        self.assertEqual(cp.returncode,0,cp.stdout+cp.stderr)
        self.assertLessEqual(len(cp.stdout.encode()),6001);self.assertIn('--cursor',cp.stdout)

    def test_identical_prepare_reuses_without_native_execution(self):
        c=self.prepare()
        with patch.object(wf,'capture',side_effect=AssertionError('redundant native execution')):
            same=self.prepare(reuse=c)
        self.assertEqual(same,c)
    def test_reuse_rejects_changed_scope_query_and_runtime_before_native(self):
        c=self.prepare()
        for files,query in [(['src/editor.py','src/new.py'],'editor'),(['src/editor.py'],'other')]:
            with self.subTest(query=query,files=files),patch.object(wf,'capture',side_effect=AssertionError('native must not run')):
                with self.assertRaisesRegex(ValueError,'request.*new|new.*request'):
                    self.prepare(files,query,reuse=c)
    def test_reuse_rejects_source_wiki_and_head_drift(self):
        c=self.prepare()
        for path in ['src/editor.py','docs/wiki/feature.md']:
            p=self.root/path;old=p.read_bytes();p.write_bytes(old+b'changed\n')
            with self.subTest(path=path),self.assertRaisesRegex(ValueError,'stale|changed'):
                self.prepare(reuse=c)
            p.write_bytes(old)
        self.git('commit','--allow-empty','-m','new head')
        with self.assertRaisesRegex(ValueError,'stale|changed'):self.prepare(reuse=c)
    def test_reuse_rejects_peer_drift_and_observed_ref_movement(self):
        c=self.prepare(observed_revisions={'main':'HEAD'})
        self.git('branch','marker')
        c2=self.prepare(observed_revisions={'main':'marker'})
        # A changed peer selection is a different request; source ref change is tested with a new commit.
        with self.assertRaisesRegex(ValueError,'request.*new|new.*request'):
            self.prepare(reuse=c,peers={'mobile':str(self.root)})
        self.assertEqual(self.prepare(reuse=c2,observed_revisions={'main':'marker'}),c2)
        other=self.git('commit-tree',self.git('rev-parse','HEAD^{tree}'),'-m','other ref target')
        self.git('update-ref','refs/heads/marker',other)
        with self.assertRaisesRegex(ValueError,'observed|revision|changed'):
            self.prepare(reuse=c2,observed_revisions={'main':'marker'})
    def test_prepare_cli_reuses_same_artifact_bytes_without_rewriting(self):
        out=Path(self.tmp.name)/'context.json'
        args=['prepare','--root',str(self.root),'--query','editor','--files','src/editor.py','--runtime-input','native.py','--native-argv',json.dumps([sys.executable,'native.py']),'--allow-native-execution','--output',str(out)]
        with redirect_stdout(io.StringIO()):self.assertEqual(wf.main(args),0)
        before=out.read_bytes();stamp=out.stat().st_mtime_ns
        with patch.object(wf,'capture',side_effect=AssertionError('redundant native')),redirect_stdout(io.StringIO()) as log:
            self.assertEqual(wf.main(args),0)
        self.assertIn('REUSED',log.getvalue());self.assertEqual(out.read_bytes(),before);self.assertEqual(out.stat().st_mtime_ns,stamp)
        self.assertNotIn('FILE → ALL DECLARED OWNER PAGES:',log.getvalue())
        self.assertNotIn('src/editor.py →',log.getvalue())
        self.assertIn('Read full context:',log.getvalue())
        with redirect_stdout(io.StringIO()) as expanded:
            self.assertEqual(wf.main(['show','--capture',str(out),'--view','summary','--format','json']),0)
        full=json.loads(expanded.getvalue())
        self.assertEqual(full['files'][0]['pages'],['feature.md','consumer.md'])
        self.assertEqual(full['unexpanded_candidates'][0]['path'],'unexpanded.md')
    def test_reuse_never_overwrites_stale_artifact_or_follows_symlink(self):
        out=Path(self.tmp.name)/'context.json';c=self.prepare();wf.write_new(out,c)
        before=out.read_bytes();(self.root/'src/editor.py').write_text('changed', encoding="utf-8")
        with self.assertRaisesRegex(ValueError,'changed|stale'):self.prepare(reuse=wf.read_json(out))
        self.assertEqual(out.read_bytes(),before)

    def test_replace_current_rotates_previous_and_notes_preserves_body(self):
        read=wf.reading_module();old=(self.root/'docs/wiki/feature.md').read_text(encoding="utf-8")
        new=read.replace_current(old,'New source contract. Runtime unknown.\n','2026-11-07T10:00:00Z')
        p=read.page_projection(new)
        self.assertEqual(p['authored_current_state'],'New source contract. Runtime unknown.')
        self.assertIn('One writer serves the reader.',p['body_markdown'])
        self.assertIn('Source behavior reviewed',p['history_markdown'])
        self.assertIn('abc1234',p['history_markdown']);self.assertIn('def5678',p['history_markdown'])
        self.assertIn('abc1234',p['latest_verification_note']['text']);self.assertEqual(p['historical_verification_notes'],[]);self.assertIn('An older not deployed claim',p['history_markdown'])
        self.assertEqual(read.replace_current(new,'New source contract. Runtime unknown.\n','different timestamp'),new)
    def test_state_rotation_handles_fences_multiple_current_and_nested_history(self):
        read=wf.reading_module();old='---\ntitle: page\n---\n# Page\n\n## Current state\nfirst\n## Mechanism\n```md\n## Current state\nexample\n```\n## 当前状态\nsecond\n## History\n### Current state\nhistorical current\n'
        new=read.replace_current(old,'Only current\n','2026-11-07Z');p=read.page_projection(new)
        self.assertTrue(new.startswith('---\ntitle: page'))
        self.assertEqual(p['authored_current_state'],'Only current')
        self.assertIn('example',p['body_markdown']);self.assertIn('first',p['history_markdown']);self.assertIn('second',p['history_markdown']);self.assertIn('historical current',p['history_markdown'])
    def test_state_input_cannot_inject_other_top_sections_or_verification_history(self):
        read=wf.reading_module()
        for state in ['', '## History\nold', '> 核验：old\n', '## Mechanism\nbody']:
            with self.subTest(state=state),self.assertRaisesRegex(ValueError,'current|state|section'):
                read.replace_current('# Page\n',state,'now')
    def test_state_plan_preview_does_not_write_and_apply_is_source_bound(self):
        c=self.prepare();p=self.root/'docs/wiki/feature.md';old=p.read_bytes()
        plan=wf.state_update(c,'feature.md','Verified source contract; live unknown.\n','2026-11-07Z')
        self.assertEqual(p.read_bytes(),old);self.assertIn('proposed_markdown',plan)
        wf.apply_state(plan)
        self.assertIn('Verified source contract',p.read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError,'changed|stale'):wf.apply_state(plan)
    def test_state_update_preserves_unrelated_source_changes_and_refuses_page_drift(self):
        c=self.prepare();(self.root/'src/editor.py').write_text('intended source edit\n', encoding="utf-8")
        plan=wf.state_update(c,'feature.md','New contract.\n','now')
        self.assertEqual((self.root/'src/editor.py').read_text(encoding="utf-8"),'intended source edit\n')
        p=self.root/'docs/wiki/feature.md';p.write_text('# other writer\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError,'changed|stale'):wf.apply_state(plan)
    def test_state_apply_refuses_changed_plan_and_escaping_or_symlink_target(self):
        c=self.prepare();plan=wf.state_update(c,'feature.md','new','now')
        bad=copy.deepcopy(plan);bad['proposed_markdown']='forged'
        with self.assertRaisesRegex(ValueError,'changed|hash'):wf.apply_state(bad)
        with self.assertRaisesRegex(ValueError,'path|relative|captured'):wf.state_update(c,'../../escape.md','new','now')
    def test_snapshot_only_show_with_cursor_never_calls_git(self):
        c=self.prepare();p=Path(self.tmp.name)/'context.json';wf.write_new(p,c)
        with patch.object(wf,'git',side_effect=AssertionError('snapshot called git')),redirect_stdout(io.StringIO()) as log:
            self.assertEqual(wf.main(['show','--capture',str(p),'--view','page','--path','feature.md','--snapshot-only']),0)
        self.assertIn('Current',log.getvalue())

    def test_apply_refuses_product_file_even_with_valid_hashes(self):
        plan=wf.state_update(self.prepare(),'feature.md','new','now')
        plan['page']='src/editor.py'
        plan['expected_sha256']=wf.file_hash(self.root/'src/editor.py')
        with self.assertRaisesRegex(ValueError,'Wiki root'):wf.apply_state(plan)
    def test_atomic_apply_cleans_temporary_on_last_byte_check_failure(self):
        plan=wf.state_update(self.prepare(),'feature.md','new','now')
        before=(self.root/'docs/wiki/feature.md').read_bytes()
        with patch.object(wf,'file_hash',side_effect=[plan['expected_sha256'],'changed']):
            with self.assertRaisesRegex(ValueError,'changed'):wf.apply_state(plan)
        self.assertEqual((self.root/'docs/wiki/feature.md').read_bytes(),before)
        self.assertEqual(list((self.root/'docs/wiki').glob('.wiki-state-*')),[])

    def test_cli_continuations_reconstruct_full_impact_and_keep_snapshot_mode(self):
        import shlex
        c=self.prepare();c['native_report']['impact'][0]['pages'][0]['details']='深层规则\n'*1200
        c['native_report_canonical_sha256']=wf.report_hash(c['native_report'])
        out=Path(self.tmp.name)/'capture.json';wf.write_new(out,c)
        args=[sys.executable,str(wf.__file__),'show','--capture',str(out),'--view','impact','--path','src/editor.py','--snapshot-only']
        chunks=[]
        for _ in range(30):
            cp=subprocess.run(args,capture_output=True,text=True, encoding="utf-8")
            self.assertEqual(cp.returncode,0,cp.stdout+cp.stderr)
            self.assertLessEqual(len(cp.stdout.encode()),6001)
            self.assertLessEqual(len(cp.stdout.splitlines()),61)
            start=cp.stdout.index('--- CONTENT ---\n')+len('--- CONTENT ---\n')
            end=cp.stdout.rindex('\n--- END CONTENT ---')
            chunks.append(cp.stdout[start:end])
            tail=cp.stdout[end:]
            if '\nNEXT: ' not in tail:break
            next_command=tail.split('\nNEXT: ',1)[1].strip()
            if sys.platform=='win32':
                import re
                args=[m.replace("''","'") for m in re.findall(r"'((?:''|[^'])*)'",next_command)]
            else:args=shlex.split(next_command)
            self.assertIn('--snapshot-only',args)
        else:self.fail('CLI cursor never completed')
        # Capture impact text is the line record projection; JSON export stays capture_view.
        shown=self.view(c,'impact','src/editor.py',snapshot_only=True)
        expected=wf.capture_record_text(shown,c,'impact','src/editor.py',[sys.executable,str(Path(wf.__file__).resolve()),'show','--capture',str(out.resolve())],True)
        self.assertEqual(''.join(chunks),expected)
        self.assertIn('  [1] '+json.dumps(c['native_report']['impact'][0]['pages'][0],ensure_ascii=False,separators=(',',':')),expected)
    def test_cli_state_preview_then_apply_and_second_noop(self):
        out=Path(self.tmp.name)/'context.json';wf.write_new(out,self.prepare())
        state=Path(self.tmp.name)/'state.md';state.write_text('Same-version mechanism. Live unknown.\n', encoding="utf-8")
        target=self.root/'docs/wiki/feature.md';old=target.read_bytes()
        args=['update-state','--capture',str(out),'--path','feature.md','--state-file',str(state),'--output',str(Path(self.tmp.name)/'preview.json')]
        with redirect_stdout(io.StringIO()):self.assertEqual(wf.main(args),0)
        self.assertEqual(target.read_bytes(),old)
        args[-1]=str(Path(self.tmp.name)/'applied.json')
        with redirect_stdout(io.StringIO()):self.assertEqual(wf.main(args+['--apply']),0)
        projected=wf.reading_module().page_projection(target.read_text(encoding="utf-8"))
        self.assertEqual(projected['authored_current_state'],'Same-version mechanism. Live unknown.')
        self.assertIn('abc1234',projected['history_markdown'])
        fresh=Path(self.tmp.name)/'fresh.json';wf.write_new(fresh,self.prepare())
        args[args.index('--capture')+1]=str(fresh);args[-1]=str(Path(self.tmp.name)/'noop.json')
        after=target.read_bytes();stamp=target.stat().st_mtime_ns
        with redirect_stdout(io.StringIO()):self.assertEqual(wf.main(args+['--apply']),0)
        self.assertEqual(target.read_bytes(),after);self.assertEqual(target.stat().st_mtime_ns,stamp)
    def test_reuse_different_native_argv_runtime_or_artifact_is_not_a_cache_hit(self):
        c=self.prepare()
        base=dict(root=self.root,query='editor',files=['src/editor.py'],program=[sys.executable,'native.py'],runtime_inputs=['native.py'],allow_execution=True,reuse=c)
        for changed in [{'program':['python','different.py']},{'runtime_inputs':['native.py','another.py']},{'wiki_root':'other/wiki'},{'preserve_artifacts':[str(Path(self.tmp.name)/'evidence.json')]}]:
            with self.subTest(changed=changed),patch.object(wf,'capture',side_effect=AssertionError('native must not run')):
                with self.assertRaisesRegex(ValueError,'different.*request|request.*new'):
                    wf.prepare(**{**base,**changed})
    def test_state_fences_preserve_backticks_and_all_old_notes(self):
        read=wf.reading_module()
        old='# Page\n> 核验：a｜b\n## Current state\n````md\nold code\n````\n## Body\nstable\n'
        new=read.replace_current(old,'new state','now')
        projected=read.page_projection(new)
        self.assertIn('````md\nold code\n````',projected['history_markdown'])
        self.assertIn('> 核验：a｜b',projected['history_markdown'])
        self.assertNotIn('old code',projected['body_markdown'])
    def test_source_and_page_symlinks_cannot_redirect_state_apply(self):
        plan=wf.state_update(self.prepare(),'feature.md','new','now')
        target=self.root/'docs/wiki/feature.md';other=self.root/'src/editor.py';old=other.read_bytes()
        target.unlink()
        try:target.symlink_to(other)
        except OSError:self.skipTest('symlink creation unavailable')
        with self.assertRaisesRegex(ValueError,'escapes|symlink|checkout'):wf.apply_state(plan)
        self.assertEqual(other.read_bytes(),old)

    def test_state_without_title_preserves_plain_preamble_and_is_idempotent(self):
        read=wf.reading_module()
        for old in ['Preamble stays outside state.\n','Preamble.\n## Mechanism\nBody.\n','---\ntitle: no h1\n---\nPreamble.\n']:
            new=read.replace_current(old,'Current fact.','now')
            self.assertEqual(read.page_projection(new)['authored_current_state'],'Current fact.')
            self.assertEqual(read.replace_current(new,'Current fact.','later'),new)
            self.assertIn(old.splitlines()[-1],new)
    def test_existing_middle_history_is_reused_without_duplicating_heading(self):
        read=wf.reading_module();old='# Page\n## Current state\nold\n## History\nold evidence\n## Mechanism\nstable body\n'
        new=read.replace_current(old,'new','now')
        self.assertEqual(new.count('\n## History\n'),1)
        p=read.page_projection(new);self.assertIn('stable body',p['body_markdown']);self.assertIn('old evidence',p['history_markdown']);self.assertIn('old\n',p['history_markdown'])
    def test_current_body_requires_a_closed_fence(self):
        with self.assertRaisesRegex(ValueError,'unclosed'):
            wf.reading_module().replace_current('# Page\n','```md\nexample','now')

    def test_closed_atx_headings_are_shared_by_projection_selection_and_rotation(self):
        read=wf.reading_module();old='# Page #\n   ## 当前状态 ##\nold state\n## Mechanism ##\nstable\n## 核验历史 ###\nold evidence\n'
        p=read.page_projection(old)
        self.assertEqual(p['authored_current_state'],'old state')
        self.assertIn('old evidence',p['history_markdown'])
        self.assertIn('stable',read.select_section(p['body_markdown'],'Mechanism'))
        p=read.page_projection(read.replace_current(old,'new state','now'))
        self.assertEqual(p['authored_current_state'],'new state')
        self.assertNotIn('old state',p['body_markdown']);self.assertIn('old state',p['history_markdown'])
    def test_packet_text_continuation_keeps_explicit_format(self):
        import shlex
        c=self.prepare();c['native_report']['impact'][0]['pages'][0]['details']='x'*20000
        c['native_report_canonical_sha256']=wf.report_hash(c['native_report'])
        packet=wf.start(c,'task','owner','edit',['src/editor.py'],['source evidence'],['title'])
        out=Path(self.tmp.name)/'packet.json';wf.write_new(out,packet)
        cp=subprocess.run([sys.executable,str(wf.__file__),'show','--packet',str(out),'--view','impact','--path','src/editor.py','--snapshot-only','--format','text'],capture_output=True,text=True, encoding="utf-8")
        self.assertEqual(cp.returncode,0,cp.stdout+cp.stderr)
        next_command=cp.stdout.split('\nNEXT: ',1)[1].strip()
        self.assertIn('--format',next_command)
        if sys.platform=='win32':
            import re
            argv=[m.replace("''","'") for m in re.findall(r"'((?:''|[^'])*)'",next_command)]
        else:argv=shlex.split(next_command)
        continued=subprocess.run(argv,capture_output=True,text=True, encoding="utf-8")
        self.assertEqual(continued.returncode,0,continued.stdout+continued.stderr)
        self.assertIn('DISPLAY',continued.stdout)

    def test_state_body_preserves_meaningful_indentation(self):
        read=wf.reading_module();body='    code_example()\n\nSource meaning.\n'
        new=read.replace_current('# Page\n',body,'now')
        self.assertIn('\n    code_example()\n',new)
        self.assertEqual(read.replace_current(new,body,'later'),new)

    def test_oversized_prepare_and_reuse_have_working_continuations_from_relative_path(self):
        import shlex
        folder=self.root/'context space';folder.mkdir()
        args=[sys.executable,str(wf.__file__),'prepare','--root',str(self.root),'--query','editor','--files',*[f'src/f{i}.py' for i in range(200)],'--runtime-input','native.py','--native-argv',json.dumps([sys.executable,'native.py']),'--allow-native-execution','--output','context space/context.json']
        saved=None
        for reuse in [False,True]:
            cp=subprocess.run(args,cwd=self.root,capture_output=True,text=True, encoding="utf-8")
            self.assertEqual(cp.returncode,0,cp.stdout+cp.stderr)
            self.assertLessEqual(len(cp.stdout.encode()),6000);self.assertLessEqual(len(cp.stdout.splitlines()),60)
            if reuse:self.assertIn('REUSED',cp.stdout)
            current=(folder/'context.json').read_bytes()
            if saved is not None:self.assertEqual(saved,current)
            saved=current
            if reuse:
                self.assertNotIn('FILE → ALL DECLARED OWNER PAGES:',cp.stdout)
                self.assertIn('files=200',cp.stdout)
                self.assertNotIn('\nNEXT: ',cp.stdout)
                command=cp.stdout.split('Read full context: ',1)[1].splitlines()[0]
            else:
                command=cp.stdout.split('\nNEXT: ',1)[1].strip()
            if sys.platform=='win32':
                import re
                argv=[m.replace("''","'") for m in re.findall(r"'((?:''|[^'])*)'",command)]
            else:argv=shlex.split(command)
            continued=subprocess.run(argv,cwd=Path(self.tmp.name),capture_output=True,text=True, encoding="utf-8")
            self.assertEqual(continued.returncode,0,continued.stdout+continued.stderr)
            self.assertIn('DISPLAY',continued.stdout)

    def follow_next(self, stdout):
        """Follow printed NEXT commands to COMPLETE; return the reassembled content."""
        import re, shlex
        content=[]
        for _ in range(60):
            self.assertLessEqual(len(stdout.encode('utf-8')),6000);self.assertLessEqual(len(stdout.splitlines()),60)
            content.append(stdout.split('--- CONTENT ---\n',1)[1].split('\n--- END CONTENT ---',1)[0] if '--- END CONTENT ---' in stdout else stdout.split('--- CONTENT ---\n',1)[1])
            if '\nNEXT: ' not in stdout:return content
            command=stdout.split('\nNEXT: ',1)[1].strip()
            argv=[m.replace("''","'") for m in re.findall(r"'((?:''|[^'])*)'",command)] if sys.platform=='win32' else shlex.split(command)
            cp=subprocess.run(argv,cwd=self.root,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(cp.returncode,0,cp.stdout+cp.stderr);stdout=cp.stdout
        self.fail('continuation did not complete')

    def test_query_only_prepare_replaces_the_raw_native_query_with_one_saved_bounded_run(self):
        # Actual tasks ran the native query without files and cut its output with head;
        # prepare refused the same query-only request, so the bounded path was unreachable.
        many='''import json,sys
q=sys.argv[1]; files=sys.argv[sys.argv.index('--files')+1:]
print(json.dumps({'query':q,'cards':[{'path':'feature.md','title':'Editor'}],'impact':[],
 'omitted':[{'path':f'candidate-{i}.md','title':'候选'*20+str(i)} for i in range(300)],
 'placementIssues':[],'limits':'registered scope only'}))
'''
        (self.root/'many.py').write_text(many,encoding='utf-8');self.git('add','many.py');self.git('commit','-m','many')
        out=self.root.parent/'query.json'
        args=['prepare','--root',str(self.root),'--query','editor','--runtime-input','many.py','--native-argv',json.dumps([sys.executable,'many.py']),'--allow-native-execution','--output',str(out)]
        real=subprocess.run;native=[]
        def counting(argv,*a,**k):
            if argv[:2]==[sys.executable,'many.py']:native.append(argv)
            return real(argv,*a,**k)
        with patch.object(wf.subprocess,'run',side_effect=counting),redirect_stdout(io.StringIO()) as first:
            self.assertEqual(wf.main(args),0,first.getvalue())
        self.assertEqual(native,[[sys.executable,'many.py','editor','--json','--files']])
        parts=self.follow_next(first.getvalue())
        text=''.join(parts)
        self.assertGreater(len(parts),1)
        self.assertEqual([f'candidate-{i}.md' for i in range(300)],[l.split()[0] for l in text.splitlines() if l.startswith('  candidate-')])
        self.assertIn('  feature.md — Editor',text)
        self.assertIn('no files selected; file owners unknown, not none',text)
        saved_summary=self.view(wf.read_json(out),'summary',snapshot_only=True)
        self.assertEqual(saved_summary['files'],[])
        self.assertEqual(saved_summary['unregistered_files'],[])
        before=out.read_bytes()
        with patch.object(wf.subprocess,'run',side_effect=counting),redirect_stdout(io.StringIO()) as again:
            self.assertEqual(wf.main(args),0)
        self.assertEqual(len(native),1);self.assertIn('REUSED',again.getvalue());self.assertEqual(out.read_bytes(),before)
        page=self.root/'docs/wiki/feature.md';page.write_text(page.read_text(encoding='utf-8')+'\nchanged\n',encoding='utf-8')
        with patch.object(wf.subprocess,'run',side_effect=counting),redirect_stdout(io.StringIO()) as stale:
            self.assertEqual(wf.main(args),1)
        self.assertEqual(len(native),1);self.assertRegex(stale.getvalue(),'stale|changed');self.assertEqual(out.read_bytes(),before)
        with redirect_stdout(io.StringIO()) as hist:
            self.assertEqual(wf.main(['show','--capture',str(out),'--view','summary','--format','json']),0)
        self.assertEqual(json.loads(hist.getvalue())['freshness'],'historical projection; current inputs changed or unavailable')

    def test_head45_clipped_cli_parts_still_expose_exact_continuation_without_loss(self):
        # Real continuation: `prepare --files ... | head -45` returned
        # "DISPLAY 0:4792 OF 6098 CHARACTERS — PARTIAL" with neither NEXT nor COMPLETE.
        import re, shlex
        runs=Path(self.tmp.name)/'native-runs.txt'
        native=f'''import json,sys
open({str(runs)!r},'a').write('run\\n')
q=sys.argv[1]; files=sys.argv[sys.argv.index('--files')+1:]
print(json.dumps({{'query':q,'cards':[{{'path':'feature.md','title':'Editor'}}],
 'impact':[{{'file':f,'pages':[{{'path':'feature.md','title':'Editor'}},{{'path':'consumer.md','title':'Reader'}}],'unregistered':False}} for f in files],
 'omitted':[{{'path':f'候选-{{i}}.md','title':'未展开规则'*12+str(i)}} for i in range(300)],
 'placementIssues':[],'limits':'registered scope only'}}))
'''
        (self.root/'clip.py').write_text(native,encoding='utf-8');self.git('add','clip.py');self.git('commit','-m','clip')
        out=Path(self.tmp.name)/'clip context.json'
        def run(argv):
            cp=subprocess.run(argv,cwd=self.root,capture_output=True)
            self.assertEqual(cp.returncode,0,(cp.stdout+cp.stderr).decode('utf-8',errors='replace'))
            self.assertLessEqual(len(cp.stdout),4000);self.assertLessEqual(len(cp.stdout.splitlines()),40)
            return cp.stdout.decode('utf-8').replace('\r\n','\n')
        def parse(command):
            return [m.replace("''","'") for m in re.findall(r"'((?:''|[^'])*)'",command)] if sys.platform=='win32' else shlex.split(command)
        stdout=run([sys.executable,str(wf.__file__),'prepare','--root',str(self.root),'--query','editor','--files','src/editor.py','src/new_test.py',
                    '--runtime-input','clip.py','--native-argv',json.dumps([sys.executable,'clip.py']),'--allow-native-execution','--output',str(out)])
        content=[];views=set()
        for _ in range(80):
            clipped='\n'.join(stdout.splitlines()[:45])
            status=re.search(r'^DISPLAY \d+:\d+ OF \d+ CHARACTERS — (PARTIAL|COMPLETE)',clipped,re.M)
            self.assertIsNotNone(status,clipped)
            body=stdout.split('--- CONTENT ---\n',1)[1].rsplit('\n--- END CONTENT ---',1)[0]
            content.append(body)
            if status.group(1)=='COMPLETE':break
            command=re.search(r'^NEXT PART: (.+)$',clipped,re.M)
            self.assertIsNotNone(command,'continuation lost under head -45')
            self.assertEqual(command.group(1),stdout.split('\nNEXT: ',1)[1].strip())
            argv=parse(command.group(1));views.add(argv[argv.index('--view')+1])
            stdout=run(argv)
        else:self.fail('continuation did not complete')
        self.assertGreater(len(content),2);self.assertEqual(views,{'summary'})
        expected=wf.reading_module().summary_text(self.view(wf.read_json(out),'summary'),str(out.resolve()))
        self.assertEqual(''.join(content),expected)
        names=[l.split()[0] for l in expected.splitlines() if l.startswith('  候选-')]
        self.assertEqual(names,[f'候选-{i}.md' for i in range(300)])
        self.assertIn('  src/new_test.py → feature.md, consumer.md',expected)
        for view in (['--view','page','--path','feature.md'],['--view','impact','--path','src/editor.py'],['--view','locator','--snapshot-only']):
            run([sys.executable,str(wf.__file__),'show','--capture',str(out),*view])
        self.assertEqual(runs.read_text(),'run\n')

    def test_query_only_capture_is_a_distinct_request_and_file_scope_keeps_every_owner(self):
        q=wf.prepare(self.root,'editor',[],[sys.executable,'native.py'],['native.py'],allow_execution=True)
        self.assertEqual(q['files'],[]);self.assertEqual(q['native_report']['impact'],[])
        v=self.view(q);self.assertEqual(v['files'],[]);self.assertEqual(v['selected_cards'],[{'path':'feature.md','title':'Editor'}])
        self.assertIn('feature.md',{p['path'] for p in v['pages']})
        with self.assertRaisesRegex(ValueError,'request.*new|new.*request'):
            self.prepare(['src/editor.py'],reuse=q)
        f=self.view(self.prepare(['src/editor.py','src/new_test.py']))
        self.assertEqual({r['file']:r['pages'] for r in f['files']},
                         {'src/editor.py':['feature.md','consumer.md'],'src/new_test.py':['feature.md','consumer.md']})

    def test_locator_keeps_missing_scope_counts_and_snapshot_only_boundary(self):
        c=self.prepare();read=wf.reading_module()
        v=copy.deepcopy(read.summary(c));v['unregistered_files']=['src/unknown.py'];v['preparation']['selected_paths_with_changes']=['src/editor.py']
        compact=read.locator_summary(v)
        self.assertEqual(compact['unregistered'],1)
        self.assertEqual(compact['preparation_changes'],1)
        self.assertEqual(compact['unexpanded_candidates'],1)
        with patch.object(wf,'check_capture',side_effect=AssertionError('live read')):
            saved=wf.capture_view(c,'locator',snapshot_only=True)
        self.assertFalse(saved['current_inputs_checked'])
        self.assertIn('saved snapshot',saved['freshness'])
        text=read.render_locator(saved,'/private/context space.json',snapshot_only=True)
        command=text.split('Read full context: ',1)[1].splitlines()[0]
        if sys.platform=='win32':
            import re
            argv=[m.replace("''","'") for m in re.findall(r"'((?:''|[^'])*)'",command)]
        else:
            import shlex
            argv=shlex.split(command)
        self.assertEqual(argv[argv.index('--view')+1],'summary')
        self.assertEqual(argv[argv.index('--capture')+1],'/private/context space.json')
        self.assertIn('--snapshot-only',argv)
        self.assertIn('not redelivered or acknowledged as read',text)
        self.assertNotIn('Source behavior reviewed',text)
        self.assertLessEqual(len(text.encode('utf-8')),6000)

    def test_repository_relative_page_and_history_use_the_same_saved_key(self):
        c=self.prepare()
        with patch.object(wf,'check_capture',side_effect=AssertionError('live read')):
            for kind in ['page','history']:
                plain=wf.capture_view(c,kind,'feature.md',snapshot_only=True)
                alias=wf.capture_view(c,kind,'docs/wiki/feature.md',snapshot_only=True)
                self.assertEqual(alias,plain)
                self.assertEqual(alias['path'],'feature.md')

    def test_repository_relative_state_plan_targets_the_same_captured_file(self):
        c=self.prepare()
        plain=wf.state_update(c,'feature.md','Source corrected.','now')
        alias=wf.state_update(c,'docs/wiki/feature.md','Source corrected.','now')
        self.assertEqual(alias,plain)
        self.assertEqual(alias['page'],'docs/wiki/feature.md')
        wf.apply_state(alias)
        self.assertIn('Source corrected.',(self.root/'docs/wiki/feature.md').read_text())
        self.assertFalse((self.root/'docs/wiki/docs').exists())

    def test_unknown_and_ambiguous_page_keys_do_not_redirect(self):
        c=self.prepare()
        with self.assertRaisesRegex(ValueError,'not captured'):
            wf.capture_view(c,'page','docs/wiki/unknown.md',snapshot_only=True)
        with self.assertRaisesRegex(ValueError,'not captured'):
            wf.capture_view(c,'page','docs/wiki/../../outside.md',snapshot_only=True)
        with self.assertRaisesRegex(ValueError,'not captured') as error:
            wf.capture_view(c,'page','x'*20000,snapshot_only=True)
        self.assertLess(len(str(error.exception)),1000)
        ambiguous=copy.deepcopy(c)
        ambiguous['prepared_reading']['pages']['docs/wiki/feature.md']={}
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            wf.captured_page_key(ambiguous,'docs/wiki/feature.md')
        old=copy.deepcopy(c);old.pop('prepared_reading');old.pop('prepared_reading_sha256')
        with self.assertRaisesRegex(ValueError,'No saved page views'):
            wf.capture_view(old,'page','feature.md',snapshot_only=True)

    def test_repository_relative_cli_continuation_preserves_snapshot_only(self):
        import shlex,os,re
        page=self.root/'docs/wiki/feature.md'
        page.write_text('# Feature\n\n## Mechanism\n'+'夜鹭'*900+'\n',encoding='utf-8')
        c=self.prepare();out=Path(self.tmp.name)/'capture space.json';wf.write_new(out,c)
        args=['show','--capture',str(out),'--view','page','--path','docs/wiki/feature.md','--section','Mechanism','--snapshot-only']
        with patch.object(wf,'check_capture',side_effect=AssertionError('live read')),redirect_stdout(io.StringIO()) as first:
            self.assertEqual(wf.main(args),0)
        command=first.getvalue().split('\nNEXT: ',1)[1].strip()
        argv=([m.replace("''","'")for m in re.findall(r"'((?:''|[^'])*)'",command)] if sys.platform=='win32' else shlex.split(command))
        self.assertIn('--snapshot-only',argv)
        self.assertEqual(argv[argv.index('--path')+1],'docs/wiki/feature.md')
        # The first part ends on a complete line, so the oversized line may need several parts.
        for _ in range(10):
            result=subprocess.run(argv,cwd=Path(self.tmp.name),env={**os.environ,'PATH':''},capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            if 'COMPLETE VIEW' in result.stdout:break
            command=result.stdout.split('\nNEXT: ',1)[1].strip()
            argv=([m.replace("''","'")for m in re.findall(r"'((?:''|[^'])*)'",command)] if sys.platform=='win32' else shlex.split(command))
            self.assertIn('--snapshot-only',argv)
        self.assertIn('COMPLETE VIEW',result.stdout)
        self.assertIn('saved snapshot only',result.stdout)

    def test_preamble_and_keyword_metadata_stay_outside_replaced_current_section(self):
        read=wf.reading_module();old='# Page\n\n> 关键词：date · reader\n> 核验：2026-11-01 · abc1234\nIntroductory prose.\n\n## 当前状态\nold contract\n\n## Mechanism\nImplementation.\n'
        new=read.replace_current(old,'New contract.','now')
        projected=read.page_projection(new)
        self.assertEqual(projected['authored_current_state'],'New contract.')
        self.assertLess(new.index('关键词'),new.index('## 当前状态'))
        self.assertLess(new.index('Introductory prose.'),new.index('## 当前状态'))
        self.assertIn('abc1234',projected['latest_verification_note']['text'])
    def test_new_verification_is_explicit_and_archives_previous_record(self):
        read=wf.reading_module();old='# Page\n> 核验：2026-11-01 · abc1234\n## Current state\nold\n'
        note='> 核验：2026-11-07 · def5678 source checked; runtime unknown'
        new=read.replace_current(old,'new','now',note);p=read.page_projection(new)
        self.assertIn('def5678',p['latest_verification_note']['text']);self.assertIn('abc1234',p['history_markdown'])
        self.assertEqual(read.replace_current(new,'new','later',note),new)
        for bad in ['> 核验：a｜b','> 核验：a\n> 核验：b','invented prose']:
            with self.assertRaisesRegex(ValueError,'verification'):read.replace_current(old,'new','now',bad)
    def test_missing_current_section_keeps_intro_outside_new_state(self):
        read=wf.reading_module()
        for old in ['# Page\nIntro prose.\n## Mechanism\nstable\n','# Page\nIntro prose.\n']:
            new=read.replace_current(old,'new state','now')
            self.assertEqual(read.page_projection(new)['authored_current_state'],'new state')
            self.assertLess(new.index('Intro prose.'),new.index('## Current state'))

    def test_existing_current_heading_spelling_and_self_link_are_preserved(self):
        read=wf.reading_module();old='# Page\n[当前状态](#当前状态)\n## 当前状态\nold\n## Mechanism\nstable\n'
        new=read.replace_current(old,'new','now')
        self.assertIn('[当前状态](#当前状态)',new)
        self.assertIn('\n## 当前状态\n',new)
        self.assertNotIn('\n## Current state\n',new)

    def test_legacy_capture_json_default_stays_compatible_for_active_sessions(self):
        c=self.prepare();c['prepared_reading'].pop('text_display')
        c['prepared_reading_sha256']=wf.report_hash(c['prepared_reading'])
        out=Path(self.tmp.name)/'legacy.json';wf.write_new(out,c)
        cp=subprocess.run([sys.executable,str(wf.__file__),'show','--capture',str(out),'--view','impact','--path','src/editor.py','--snapshot-only'],capture_output=True,text=True, encoding="utf-8")
        self.assertEqual(cp.returncode,0,cp.stdout+cp.stderr)
        self.assertEqual(json.loads(cp.stdout)['native_context']['impact'][0]['file'],'src/editor.py')
        bounded=subprocess.run([sys.executable,str(wf.__file__),'show','--capture',str(out),'--view','impact','--path','src/editor.py','--snapshot-only','--format','text'],capture_output=True,text=True, encoding="utf-8")
        self.assertEqual(bounded.returncode,0,bounded.stdout+bounded.stderr);self.assertIn('COMPLETE VIEW',bounded.stdout)

    def test_cli_raw_stdout_stays_within_utf8_byte_budget_and_lf_wire_format(self):
        c=self.prepare();c['native_report']['impact'][0]['pages'][0]['details']='规则'*8000
        c['native_report_canonical_sha256']=wf.report_hash(c['native_report'])
        out=Path(self.tmp.name)/'capture.json';wf.write_new(out,c)
        cp=subprocess.run([sys.executable,str(wf.__file__),'show','--capture',str(out),'--view','impact','--path','src/editor.py','--snapshot-only'],capture_output=True)
        self.assertEqual(cp.returncode,0,cp.stderr.decode('utf-8'))
        self.assertLessEqual(len(cp.stdout),6000)
        self.assertNotIn(b'\r\n',cp.stdout)
        self.assertIn('--cursor',cp.stdout.decode('utf-8'))


RICH_NATIVE = """import json,sys
q=sys.argv[1]; files=sys.argv[sys.argv.index('--files')+1:]
big=%r
print(json.dumps({'query':q,
 'cards':[{'path':'feature.md','title':'Editor ✓','sections':[{'title':'機能: 書く','anchor':'#a'},{'title':'Reader','anchor':'#b'}],'verified':None,'规则 键':{'nested':[1,'二']}}],
 'impact':[{'file':f,'pages':[{'path':'feature.md','title':'Editor','symbols':['名前=1','a: b',big]},{'path':'consumer.md','title':'Reader \\u2713'}],
            'unregistered':False,'invariants':['只写一次'],'规则 键':'x'} for f in files],
 'omitted':[{'path':'unexpanded.md','title':'Not yet read'}],'placementIssues':[],'limits':'registered scope only'}))
"""


class CaptureRecordTextTests(unittest.TestCase):
    """Raw capture feature/impact text: whole selected record, no task-packet wrapper."""
    setUp = fixture.ContextReadingTests.setUp
    git = fixture.ContextReadingTests.git

    def rich_capture(self, big='', folder='capture dir'):
        (self.root/'rich.py').write_text(RICH_NATIVE % big,encoding='utf-8')
        self.git('add','rich.py');self.git('commit','-m','rich')
        peer=Path(self.tmp.name)/'peer checkout';peer.mkdir()
        (peer/'app.ts').write_text('peer\n',encoding='utf-8')
        for args in (['init'],['config','user.name','Fixture'],['config','user.email','fixture@example.invalid'],['add','app.ts'],['commit','-m','peer']):
            subprocess.check_output(['git','-C',str(peer),*args],stderr=subprocess.PIPE)
        c=wf.prepare(self.root,'editor',['src/editor.py'],[sys.executable,'rich.py'],['rich.py'],allow_execution=True,peers={'mobile':str(peer)})
        out=Path(self.tmp.name)/folder/"it's saved context.json";out.parent.mkdir(parents=True,exist_ok=True)
        wf.write_new(out,c)
        return c,out.resolve(),peer

    def read(self, argv):
        import re, shlex
        parts,content=[],[]
        for _ in range(100):
            cp=subprocess.run(argv,capture_output=True)
            self.assertEqual(cp.returncode,0,(cp.stdout+cp.stderr).decode('utf-8','replace'))
            self.assertLessEqual(len(cp.stdout),4000);self.assertLessEqual(len(cp.stdout.splitlines()),40)
            out=cp.stdout.decode('utf-8');parts.append(out)
            content.append(out.split('--- CONTENT ---\n',1)[1].rsplit('\n--- END CONTENT ---',1)[0])
            tail=out.rsplit('\n--- END CONTENT ---',1)[1]
            if '\nNEXT: ' not in tail:return parts,''.join(content)
            command=tail.split('\nNEXT: ',1)[1].strip()
            # head -45 keeps the same exact continuation on line 2.
            self.assertEqual(out.splitlines()[1],'NEXT PART: '+command)
            argv=[m.replace("''","'") for m in re.findall(r"'((?:''|[^'])*)'",command)] if sys.platform=='win32' else shlex.split(command)
            self.assertIn('--snapshot-only',argv)
        self.fail('continuation did not complete')

    def records(self, content, key):
        import re
        records=[];items=None
        lines=content.splitlines()
        start=next((n for n,line in enumerate(lines) if line.startswith(f'NATIVE {key.upper()} RECORD 1 of ')),None)
        if start is None:self.fail('no line-oriented native record section: '+content[:120])
        for line in lines[start:]:
            if line.startswith('Native limits: '):return records
            if line.startswith(f'NATIVE {key.upper()} RECORD '):records.append({});continue
            if line.startswith('  ['):items.append(json.loads(line.split('] ',1)[1]));continue
            if line.startswith('"'):name,end=json.JSONDecoder().raw_decode(line);rest=line[end+2:]
            else:name,rest=line.split(': ',1)
            if re.fullmatch(r'\d+ items',rest):items=records[-1][name]=[]
            else:records[-1][name]=json.loads(rest)
        self.fail('record section is not closed')

    def test_capture_feature_and_impact_default_text_keeps_whole_record_without_task_permissions(self):
        import shlex
        c,out,peer=self.rich_capture()
        before=out.read_bytes()
        script=str(Path(wf.__file__).resolve())
        head=self.git('rev-parse','HEAD');peer_head=subprocess.check_output(['git','-C',str(peer),'rev-parse','HEAD']).decode().strip()
        for view,path,key in (('impact','src/editor.py','impact'),('feature','feature.md','cards')):
            with self.subTest(view=view):
                base=[sys.executable,script,'show','--capture',str(out),'--view',view,'--path',path,'--snapshot-only']
                parts,content=self.read(base)
                # Old source printed an indented JSON wrapper for this default text view.
                self.assertFalse(content.startswith('{'),content[:200])
                self.assertTrue(content.startswith(f'CAPTURED NATIVE {view.upper()} RECORD — {path}\n'))
                expected=[row for row in c['native_report'][key] if row['file' if key=='impact' else 'path']==path]
                self.assertEqual(self.records(content,key),expected)
                self.assertIn('Native limits: "registered scope only"',content)
                self.assertIn('Capture limits: '+json.dumps(c['limits'],ensure_ascii=False,separators=(',',':')),content)
                self.assertIn('Freshness: saved snapshot only; current inputs not checked; current inputs checked: false',content)
                self.assertIn(f'Root: {c["root"]}; Wiki root: docs/wiki; base head: {head}',content)
                self.assertIn(f'  mobile: root={peer.resolve()}; available=true; head={peer_head}',content)
                for value in wf.PATH_BASES.values():self.assertIn(value,content)
                # A raw capture is not a task packet: no invented access or writability.
                self.assertIn('not a task packet',content);self.assertIn('marks no file writable',content)
                for word in ('allowed_files','selected_file_writable','edit_scope_file_count','"access"','task_id','writable=true','read_only'):
                    self.assertNotIn(word,content)
                readers=[line.split(': ',1)[1] for line in content.splitlines() if line.startswith(('Selected native record only; other records','Complete JSON export'))]
                self.assertEqual(len(readers),2)
                quote=wf.reading_module().shell_command
                self.assertEqual(readers[0],quote([sys.executable,script,'show','--capture',str(out),'--view','summary','--snapshot-only']))
                self.assertEqual(readers[1],quote(base+['--format','json']))
                # --format json is the unchanged capture_view machine export.
                exported=subprocess.run(base+['--format','json'],capture_output=True)
                self.assertEqual(exported.stdout.decode('utf-8'),json.dumps(wf.capture_view(c,view,path,snapshot_only=True),ensure_ascii=False,indent=2)+'\n')
                if os.name!='nt':
                    self.assertEqual(subprocess.run(shlex.split(readers[1]),capture_output=True).stdout,exported.stdout)
                    summary=subprocess.run(shlex.split(readers[0]),capture_output=True)
                    self.assertEqual(summary.returncode,0);self.assertIn(b'FILE \xe2\x86\x92 ALL DECLARED OWNER PAGES',summary.stdout)
        # A saved unavailable peer keeps an unknown head; nothing is re-observed.
        c['peers']['mobile'].update(available=False,head=None)
        text=wf.capture_record_text(wf.capture_view(c,'impact','src/editor.py',snapshot_only=True),c,'impact','src/editor.py',['p','show','--capture','x'],True)
        self.assertIn(f'  mobile: root={peer.resolve()}; available=false; head=unknown',text)
        self.assertEqual(c['native_report_canonical_sha256'],wf.report_hash(c['native_report']))
        self.assertEqual(out.read_bytes(),before)

    def test_capture_record_text_continues_long_unicode_and_long_paths_exactly(self):
        big='符号'*3000+' ✓'
        _,out,_=self.rich_capture(big,folder='长路径 '*12+'capture')
        before=out.read_bytes()
        script=str(Path(wf.__file__).resolve())
        for view,path,key in (('impact','src/editor.py','impact'),('feature','feature.md','cards')):
            with self.subTest(view=view):
                base=[sys.executable,script,'show','--capture',str(out),'--view',view,'--path',path,'--snapshot-only']
                shown=wf.capture_view(wf.read_json(out),view,path,snapshot_only=True)
                parts,content=self.read(base)
                self.assertEqual(self.records(content,key),shown['native_context'][key])
                self.assertEqual(content,wf.capture_record_text(shown,wf.read_json(out),view,path,base[:5],True))
                if view=='impact':self.assertGreater(len(parts),3)
                self.assertEqual(len(parts),len(self.read(base+['--format','text'])[0]))
        # Reading never rewrites the saved capture.
        self.assertEqual(out.read_bytes(),before)

    def test_packet_text_and_other_capture_views_keep_their_rendering(self):
        c,out,_=self.rich_capture()
        script=str(Path(wf.__file__).resolve())
        # Explicit text for all keeps the JSON-shaped continuation; only feature/impact change.
        parts,content=self.read([sys.executable,script,'show','--capture',str(out),'--view','all','--snapshot-only'])
        self.assertEqual(content,json.dumps(wf.capture_view(c,'all',snapshot_only=True),ensure_ascii=False,indent=2)+'\n')
        packet=wf.start(c,'task','owner','edit',['src/editor.py'],['source evidence'],['title'])
        saved=Path(self.tmp.name)/'packet.json';saved.write_text(json.dumps(packet),encoding='utf-8')
        _,text=self.read([sys.executable,script,'show','--packet',str(saved.resolve()),'--view','impact','--path','src/editor.py','--snapshot-only','--format','text'])
        self.assertTrue(json.loads(text)['access_scope']['selected_file_writable'])

class SectionOutlineTests(unittest.TestCase):
    """Saved heading discovery replaces guessed --section values and whole-page reads."""
    setUp = fixture.ContextReadingTests.setUp
    git = fixture.ContextReadingTests.git
    prepare = fixture.ContextReadingTests.prepare

    def saved(self, page=None, name='saved context.json', mutate=None):
        if page is not None:
            (self.root/'docs/wiki/feature.md').write_text(page,encoding='utf-8')
        c=self.prepare()
        if mutate:
            mutate(c['prepared_reading']['pages']['feature.md'])
            c['prepared_reading_sha256']=wf.report_hash(c['prepared_reading'])
        out=Path(self.tmp.name)/name;wf.write_new(out,c)
        return out

    def run_main(self, args):
        with patch.object(wf,'git',side_effect=AssertionError('snapshot must not call git')), \
             patch.object(wf,'check_capture',side_effect=AssertionError('live read')), \
             redirect_stdout(io.StringIO()) as out:
            code=wf.main(args)
        return code,out.getvalue()

    @staticmethod
    def argv(command):
        import shlex,re
        if sys.platform=='win32':
            return [m.replace("''","'") for m in re.findall(r"'((?:''|[^'])*)'",command)]
        return shlex.split(command)

    @staticmethod
    def section_of(argv):
        for i,arg in enumerate(argv):
            if arg=='--section':return argv[i+1]
            if arg.startswith('--section='):return arg[len('--section='):]
        return None

    def open_lines(self, text):
        return [self.argv(line.split('OPEN: ',1)[1]) for line in text.splitlines() if line.lstrip().startswith('OPEN: ')]

    def test_long_paths_do_not_hide_late_heading_inventory_behind_open_commands(self):
        titles=[f'Mechanism {i}' for i in range(25)]
        titles[11]='G5 old navigation operation binding'
        page='# Feature\n\n'+''.join(f'## {t}\nbody {i}\n\n' for i,t in enumerate(titles))
        out=self.saved(page,name='captured '+'long-path-'*14+'context.json')
        code,text=self.run_main(['show','--capture',str(out),'--view','page','--path','feature.md','--section-index','--snapshot-only'])
        self.assertEqual(code,0,text)
        self.assertIn('G5 old navigation operation binding',text)
        self.assertIn('Mechanism 24',text)
        # Inventory is useful before any verbose command appendix; follow-up opens stay exact.
        content=text.split('--- CONTENT ---\n',1)[1].split('\n--- END CONTENT ---',1)[0]
        if 'OPEN: ' in content:self.assertLess(content.index('Mechanism 24'),content.index('OPEN: '))
        self.assertNotIn('body 11',text)

    def test_page_section_index_lists_exact_open_commands_without_live_reads(self):
        out=self.saved()
        code,text=self.run_main(['show','--capture',str(out),'--view','page','--path','docs/wiki/feature.md','--section-index','--snapshot-only'])
        self.assertEqual(code,0,text)
        self.assertIn('COMPLETE VIEW',text)
        self.assertIn('saved snapshot only',text)
        self.assertNotIn('One writer serves the reader.',text)  # outline, not page body
        opened=self.open_lines(text)
        self.assertEqual([self.section_of(a) for a in opened],['Feature','Current state','Mechanism'])
        self.assertIn('--view history --section-index',text)
        for argv in opened:
            self.assertIn('--snapshot-only',argv);self.assertNotIn('--section-index',argv)
            self.assertEqual(argv[argv.index('--path')+1],'docs/wiki/feature.md')
            code,body=self.run_main(argv[2:])
            self.assertEqual(code,0,body);self.assertIn('SELECTED AUTHORED SECTION',body)
        self.assertIn('One writer serves the reader.',self.run_main(opened[2][2:])[1])

    def test_fenced_history_snapshot_headings_never_become_current_sections(self):
        page=('# Feature\n\n## Current state\nnew state\n\n```markdown\n## Fake current\n```\n\n## Mechanism\nm\n\n'
              '## History\n\n### State snapshot 2026-01-01\n\n````markdown\n## Current state\nold state\n## Mechanism\nold\n````\n')
        out=self.saved(page)
        code,text=self.run_main(['show','--capture',str(out),'--view','page','--path','feature.md','--section-index','--snapshot-only'])
        self.assertEqual(code,0,text)
        self.assertEqual([self.section_of(a) for a in self.open_lines(text)],['Feature','Current state','Mechanism'])
        self.assertNotIn('Fake current',text);self.assertNotIn('State snapshot',text)
        code,hist=self.run_main(['show','--capture',str(out),'--view','history','--path','feature.md','--section-index','--snapshot-only'])
        self.assertEqual(code,0,hist)
        self.assertEqual([self.section_of(a) for a in self.open_lines(hist)],['History','State snapshot 2026-01-01'])
        self.assertNotIn('Current state',hist);self.assertNotIn('Mechanism',hist)
        for argv in self.open_lines(hist):
            self.assertEqual(argv[argv.index('--view')+1],'history')
            code,body=self.run_main(argv[2:])
            self.assertEqual(code,0,body);self.assertIn('HISTORICAL EVIDENCE',body)

    def test_duplicate_and_untitled_headings_are_identified_without_failing_selectors(self):
        page='# Feature\n\n## Notes\na\n\n## Notes\nb\n\n##\nuntitled\n\n## Unique\nu\n'
        out=self.saved(page)
        with self.assertRaises(ValueError):wf.reading_module().select_section(page,'Notes')
        code,text=self.run_main(['show','--capture',str(out),'--view','page','--path','feature.md','--section-index','--snapshot-only'])
        self.assertEqual(code,0,text)
        self.assertEqual(text.count('AMBIGUOUS'),2)
        self.assertIn('UNTITLED',text)
        opened=self.open_lines(text)
        self.assertEqual([self.section_of(a) for a in opened],['Feature','Unique'])
        for argv in opened:self.assertEqual(self.run_main(argv[2:])[0],0)

    def test_missing_or_empty_outline_metadata_stays_unknown_without_reconstruction(self):
        missing=self.saved(name='missing.json',mutate=lambda p:p.pop('section_index'))
        code,text=self.run_main(['show','--capture',str(missing),'--view','page','--path','feature.md','--section-index','--snapshot-only'])
        self.assertEqual(code,0,text);self.assertIn('UNKNOWN',text);self.assertNotIn('OPEN:',text)
        self.assertNotIn('Mechanism',text)
        empty=self.saved(name='empty.json',mutate=lambda p:p.update(section_index=[]))
        code,text=self.run_main(['show','--capture',str(empty),'--view','page','--path','feature.md','--section-index','--snapshot-only'])
        self.assertEqual(code,0,text);self.assertIn('no headings recorded',text);self.assertNotIn('OPEN:',text)
        code,data=self.run_main(['show','--capture',str(missing),'--view','page','--path','feature.md','--section-index','--snapshot-only','--format','json'])
        self.assertEqual(code,0,data);self.assertEqual(json.loads(data)['section_outline']['status'],'unknown')

    def test_large_unicode_outline_continues_exactly_and_quoted_titles_round_trip(self):
        odd=["O'Brien \"quoted\" $HOME `tick`", '-leading dash', '路径 / 夜鹭 𐍈 ; & |']
        titles=[f'节 {i} '+('夜鹭日历'*12) for i in range(120)]+odd
        page='# Feature\n\n'+''.join(f'## {t}\nbody {i}\n\n' for i,t in enumerate(titles))
        out=self.saved(page,name='saved 夜鹭 context.json')
        args=['show','--capture',str(out),'--view','page','--path','docs/wiki/feature.md','--section-index','--snapshot-only']
        chunks=[]
        for _ in range(100):
            code,text=self.run_main(args)
            self.assertEqual(code,0,text)
            self.assertLessEqual(len(text.encode('utf-8')),6000);self.assertLessEqual(len(text.splitlines()),60)
            start=text.index('--- CONTENT ---\n')+len('--- CONTENT ---\n');end=text.rindex('\n--- END CONTENT ---')
            chunks.append(text[start:end]);tail=text[end:]
            if '\nNEXT: ' not in tail:break
            args=self.argv(tail.split('\nNEXT: ',1)[1].strip())[2:]
            for flag in ('--section-index','--snapshot-only'):self.assertIn(flag,args)
            self.assertEqual(args[args.index('--view')+1],'page')
            self.assertEqual(args[args.index('--path')+1],'docs/wiki/feature.md')
            self.assertEqual(args[args.index('--capture')+1],str(out.resolve()))
        else:self.fail('outline continuation never completed')
        self.assertGreater(len(chunks),2)
        whole=''.join(chunks)
        openers=self.open_lines(whole)
        self.assertEqual([self.section_of(a) for a in openers],['Feature',*titles])
        for argv,expected in zip(openers[-3:],['body 120','body 121','body 122']):
            code,body=self.run_main(argv[2:])
            self.assertEqual(code,0,body);self.assertIn(expected,body)

    def test_section_index_rejects_mixed_selection_and_other_views(self):
        out=self.saved()
        for extra in (['--view','page','--path','feature.md','--section','Mechanism'],['--view','summary'],['--view','impact','--path','src/editor.py']):
            with self.subTest(extra=extra):
                code,text=self.run_main(['show','--capture',str(out),*extra,'--section-index','--snapshot-only'])
                self.assertEqual(code,1,text);self.assertIn('--section-index',text)
        code,text=self.run_main(['show','--capture',str(out),'--view','page','--path','feature.md','--section','Nope','--snapshot-only'])
        self.assertEqual(code,1);self.assertIn('--section-index',text)

    def test_default_page_and_json_exports_are_unchanged_by_the_option(self):
        out=self.saved()
        base=['show','--capture',str(out),'--view','page','--path','feature.md','--snapshot-only']
        _,page=self.run_main(base)
        self.assertNotIn('OPEN:',page);self.assertIn('AUTHORED CURRENT STATE',page)
        _,raw=self.run_main(base+['--format','json'])
        self.assertIn('body_markdown',json.loads(raw))
        _,outline=self.run_main(base+['--section-index','--format','json'])
        data=json.loads(outline)
        self.assertNotIn('body_markdown',data)
        rows=data['section_outline']['sections']
        self.assertEqual([r['title'] for r in rows],['Feature','Current state','Mechanism'])
        for row in rows:
            code,body=self.run_main(row['open_argv'][2:])
            self.assertEqual(code,0,body)

    def test_powershell_commands_double_every_single_quote_variant(self):
        import types
        read=wf.reading_module()
        with patch.object(read,'os',types.SimpleNamespace(name='nt')):
            command=read.shell_command(['py','Owner’s ‘x’ ‚‛ it\'s'])
        self.assertEqual(command,"& 'py' 'Owner’’s ‘‘x’’ ‚‚‛‛ it''s'")

    def test_packet_page_outline_opens_with_the_same_packet(self):
        c=self.prepare()
        packet=wf.start(c,'t-1','reader','read',[],['ok'],['read'],read_only=True)
        out=Path(self.tmp.name)/'packet.json';wf.write_new(out,packet)
        code,text=self.run_main(['show','--packet',str(out),'--view','page','--path','feature.md','--section-index','--snapshot-only'])
        self.assertEqual(code,0,text)
        opened=self.open_lines(text)
        self.assertTrue(opened and all('--packet' in a for a in opened))
        self.assertEqual(self.run_main(opened[-1][2:])[0],0)


class LineBoundaryPageTests(unittest.TestCase):
    """A partial text part ends after a complete line whenever one fits."""
    COMMAND = ['python','workflow.py','show','--capture','saved.json','--view','impact','--path','src/a.py']

    def records(self, count=11):
        # Each multibyte owner line fits even with the PowerShell envelope at700bytes; oversized lines have a separate control.
        return ''.join(json.dumps({'page':f'docs/wiki/模块-{i:02}.md','title':f'示例页面所有者标题第{i}号：同步、缓存与边界说明'},ensure_ascii=False,separators=(',',':'))+'\n' for i in range(count))

    def pages(self, text, budget, line_budget=60, cursor=None):
        read=wf.reading_module();parts=[]
        for _ in range(500):
            p=read.text_page(text,'impact:src/a.py',self.COMMAND,budget=budget,line_budget=line_budget,cursor=cursor,early_continuation=True)
            self.assertLessEqual(len(p['text'].encode('utf-8')),budget)
            self.assertLessEqual(len(p['text'].splitlines()),line_budget)
            self.assertEqual(p['start'],sum(len(x['content']) for x in parts))
            parts.append(p)
            if p['next_cursor'] is None:break
            self.assertGreater(p['end'],p['start'])
            cursor=p['next_cursor']
        else:self.fail('pagination failed to make progress')
        self.assertEqual(''.join(x['content'] for x in parts),text)
        return parts

    def test_multiline_unicode_records_never_split_a_fitting_line(self):
        text=self.records(24)
        for budget,line_budget in [(700,60),(900,60),(1200,60),(2000,60),(4000,12),(4000,8)]:
            with self.subTest(budget=budget,line_budget=line_budget):
                parts=self.pages(text,budget,line_budget)
                self.assertGreater(len(parts),1)
                for p in parts[:-1]:
                    self.assertTrue(p['content'].endswith('\n'),p['content'][-40:])

    def test_one_oversized_line_still_advances_with_utf8_safe_partial_parts(self):
        long='{"title":"'+'超长标题'*900+'"}'
        text='{"page":"前一行"}\n'+long+'\n{"page":"后一行"}\n'
        parts=self.pages(text,800)
        self.assertEqual(parts[0]['content'],'{"page":"前一行"}\n')
        self.assertGreater(len(parts),3)
        inner=[p for p in parts if '\n' not in p['content']]
        self.assertTrue(inner,'the indivisible line needs explicit partial continuation')
        for p in parts:p['text'].encode('utf-8')

    def test_only_blank_lines_before_a_long_line_do_not_stall(self):
        text='\n\n'+'字'*3000
        parts=self.pages(text,700)
        self.assertNotEqual(parts[0]['content'],'\n\n')

    def test_section_and_complete_views_keep_their_command_and_status(self):
        cmd=['python','workflow.py','show','--capture','saved.json','--view','page','--path','feature.md','--section','同步']
        read=wf.reading_module();text=self.records()
        p=read.text_page(text,'section:同步',cmd,budget=900,early_continuation=True)
        self.assertTrue(p['content'].endswith('\n'))
        self.assertEqual(p['text'].splitlines()[1],'NEXT PART: '+read.shell_command([*cmd,'--cursor',p['next_cursor']]))
        q=read.text_page(text,'section:同步',cmd,budget=900,cursor=p['next_cursor'])
        self.assertEqual(q['start'],p['end'])
        for empty in ['', 'short\n']:
            r=read.text_page(empty,'id',cmd)
            self.assertIsNone(r['next_cursor']);self.assertIn('COMPLETE VIEW',r['text'])


class CurrentViewTests(unittest.TestCase):
    """`--view current` reads one saved authored current section without guessing its heading."""
    setUp = fixture.ContextReadingTests.setUp
    git = fixture.ContextReadingTests.git
    prepare = fixture.ContextReadingTests.prepare
    saved = SectionOutlineTests.saved
    run_main = SectionOutlineTests.run_main
    argv = staticmethod(SectionOutlineTests.argv)

    NOTE = '> Reviewed: 2026-11-15 latest note claims deployed everywhere\n'

    def page(self, label, extra=''):
        return ('# Feature\n'+self.NOTE+'\n## Overview\nIntro text.\n\n## '+label+'\n'
                'Authored state: 夜鹭 candidate only.\n\n### Detail\nNested detail stays.\n\n'
                '## Mechanism\nMechanism body is not current.\n'+extra+
                '\n## History\n### Current state\nOLD STATE from history.\n')

    def current(self, out, *extra, packet=False):
        return self.run_main(['show','--packet' if packet else '--capture',str(out),'--view','current','--path','feature.md',*extra,'--snapshot-only'])

    def readers(self, text):
        return [self.argv(line.split(': ',1)[1]) for line in text.splitlines() if line.startswith('  READ ')]

    def test_recognized_labels_select_exactly_one_section(self):
        for label,date in [('Current',None),('Current status',None),('Current state',None),('当前状态',None),('现状',None),
                           ('Current state (2026-11-10)','2026-11-10'),('当前状态（2026-11-09）','2026-11-09')]:
            with self.subTest(label=label):
                out=self.saved(self.page(label),name=f'{abs(hash(label))}.json')
                code,text=self.current(out)
                self.assertEqual(code,0,text)
                self.assertIn('Status: SELECTED',text)
                self.assertIn('not independently verified',text)
                self.assertIn('Declared heading: L7 ## '+label,text)
                self.assertIn('Declared date: '+(date+' (as written; not certified)' if date else 'none in heading'),text)
                self.assertIn('Authored state: 夜鹭 candidate only.',text)
                self.assertIn('Nested detail stays.',text)
                for absent in ('Mechanism body','OLD STATE','deployed everywhere','Intro text.'):self.assertNotIn(absent,text)
                self.assertIn('saved snapshot only',text)
                self.assertIn('COMPLETE VIEW',text)
                code,raw=self.current(out,'--format','json')
                data=json.loads(raw)
                self.assertEqual((data['view'],data['status'],data['path']),('current','selected','feature.md'))
                self.assertEqual(data['heading'],{'title':label,'level':2,'line':7,'declared_date':date})
                body=json.loads(self.run_main(['show','--capture',str(out),'--view','page','--path','feature.md','--snapshot-only','--format','json'])[1])['body_markdown']
                self.assertEqual(data['section_markdown'],wf.reading_module().select_section(body,label))

    def test_history_or_fenced_current_headings_are_never_selected(self):
        fenced='\n```markdown\n## Current state\nFenced example.\n```\n'
        cases={'history-only':('# Feature\n'+self.NOTE+'\n## Mechanism\nm\n\n## History\n### Current state\nOLD STATE\n','unknown'),
               'fenced-only':('# Feature\n'+self.NOTE+'\n## Mechanism\nm\n'+fenced,'unknown'),
               'fenced-plus-real':(self.page('现状',fenced),'selected')}
        for name,(page,status) in cases.items():
            with self.subTest(name=name):
                out=self.saved(page,name=name+'.json')
                code,text=self.current(out)
                self.assertEqual(code,0,text)
                self.assertIn('Status: '+status.upper(),text)
                self.assertNotIn('OLD STATE',text);self.assertNotIn('Fenced example.',text)
                self.assertNotIn('deployed everywhere',text)
                if status=='unknown':
                    self.assertIn('Do not infer current state from the latest verification note, history or Git',text)
                    views=[a[a.index('--view')+1] for a in self.readers(text)]
                    self.assertEqual(views,['page','page','history'])
                    self.assertIn('--section-index',self.readers(text)[0])
                    for argv in self.readers(text):self.assertEqual(self.run_main(argv[2:])[0],0)

    def test_several_current_headings_are_ambiguous_and_never_merged(self):
        generated=('# F\n## Current state\nCurrent A.\n## History\nArchived.\n'
                   '<!-- gen:begin -->\nGenerated.\n<!-- gen:end -->\n'
                   '## History: incoming\n> Reviewed: 2020-01-01 old\n'
                   '### Current state\nStale nested.\n')
        for name,page in {'siblings':'# F\n## Current state\nCurrent A.\n\n## 当前状态\nCurrent B.\n',
                          'nested':'# F\n## Current\nCurrent A.\n### Current status\nCurrent B.\n',
                          'generated-reset':generated}.items():
            with self.subTest(name=name):
                out=self.saved(page,name=name+'.json')
                code,text=self.current(out)
                self.assertEqual(code,0,text)
                self.assertIn('Status: AMBIGUOUS',text)
                self.assertIn('none was chosen or merged',text)
                self.assertNotIn('Current A.',text);self.assertNotIn('Current B.',text);self.assertNotIn('Stale nested.',text)
                data=json.loads(self.current(out,'--format','json')[1])
                self.assertEqual(data['status'],'ambiguous');self.assertIsNone(data['section_markdown'])
                self.assertEqual(len(data['candidates']),2)

    def test_missing_or_mismatched_saved_metadata_stays_unknown(self):
        for name,mutate in {'missing':lambda p:p.pop('section_index'),
                            'mismatch':lambda p:p.update(section_index=[{'title':'Current state','line':1,'history':False}]),
                            'malformed':lambda p:p.update(section_index=[{'title':3,'history':False}])}.items():
            with self.subTest(name=name):
                out=self.saved(name=name+'.json',mutate=mutate)
                code,text=self.current(out)
                self.assertEqual(code,0,text)
                self.assertIn('Status: UNKNOWN',text);self.assertIn('nothing was reconstructed',text)
                self.assertNotIn('runtime acceptance unknown',text)  # saved current body is not opened
                self.assertEqual(json.loads(self.current(out,'--format','json')[1])['status'],'unknown')
        c=wf.capture(self.root,'editor',['src/editor.py'],[sys.executable,'native.py'],['native.py'],allow_execution=True)
        legacy=Path(self.tmp.name)/'legacy.json';wf.write_new(legacy,c)
        code,text=self.current(legacy)
        self.assertEqual(code,1);self.assertIn('use prepare',text)

    def test_stale_capture_keeps_saved_text_and_reports_freshness(self):
        out=self.saved()
        (self.root/'docs/wiki/feature.md').write_text(fixture.PAGE.replace('runtime acceptance unknown','LIVE EDIT'),encoding='utf-8')
        with redirect_stdout(io.StringIO()) as buf:code=wf.main(['show','--capture',str(out),'--view','current','--path','feature.md'])
        text=buf.getvalue()
        self.assertEqual(code,0,text)
        self.assertIn('historical projection',text)
        self.assertIn('runtime acceptance unknown',text);self.assertNotIn('LIVE EDIT',text)

    def test_long_unicode_section_continues_exactly_and_cursor_is_view_bound(self):
        big='𐍈夜鹭日历'*1500
        lines=''.join(f'- 第{i}项 状态 {i}\n' for i in range(90))
        out=self.saved('# Feature\n## Overview\nx\n## 当前状态\n'+lines+big+'\nTAIL 尾\n## Mechanism\nAFTER\n',name='长 current.json')
        args=['show','--capture',str(out),'--view','current','--path','feature.md','--snapshot-only']
        chunks=[];first=None
        for _ in range(100):
            code,text=self.run_main(args)
            self.assertEqual(code,0,text)
            self.assertLessEqual(len(text.encode('utf-8')),4000);self.assertLessEqual(len(text.splitlines()),40)
            start=text.index('--- CONTENT ---\n')+len('--- CONTENT ---\n');end=text.rindex('\n--- END CONTENT ---')
            chunks.append(text[start:end]);tail=text[end:]
            if '\nNEXT: ' not in tail:break
            self.assertTrue(text.splitlines()[1].startswith('NEXT PART: '))
            args=self.argv(tail.split('\nNEXT: ',1)[1].strip())[2:]
            first=first or args
            self.assertEqual(args[args.index('--view')+1],'current');self.assertIn('--snapshot-only',args)
            self.assertEqual(args[args.index('--path')+1],'feature.md')
        else:self.fail('current continuation never completed')
        self.assertGreater(len(chunks),3)
        whole=''.join(chunks)
        # Windows writes a CRLF snapshot; compare its exact saved bytes, never normalize output to LF.
        saved_body=json.loads(out.read_text(encoding='utf-8'))['prepared_reading']['pages']['feature.md']['body_markdown']
        expected=saved_body[saved_body.index('## 当前状态'):saved_body.index('## Mechanism')]
        actual=whole.split('SECTION TEXT (exact saved Markdown):\n',1)[1].split('  READ saved headings:',1)[0]
        self.assertEqual(actual,expected)
        self.assertNotIn('AFTER',whole)
        cursor=first[first.index('--cursor')+1]
        page=['show','--capture',str(out),'--view','page','--path','feature.md','--snapshot-only','--cursor',cursor]
        code,text=self.run_main(page);self.assertEqual(code,1);self.assertIn('cursor',text)
        _,page_text=self.run_main(page[:-2])
        page_argv=self.argv(page_text.split('\nNEXT: ',1)[1].strip())
        page_cursor=page_argv[page_argv.index('--cursor')+1]
        code,text=self.run_main(args[:args.index('--cursor')]+['--cursor',page_cursor])
        self.assertEqual(code,1);self.assertIn('cursor',text)

    def test_conflicting_or_incomplete_options_are_rejected(self):
        out=self.saved()
        for extra in (['--path','feature.md','--section','Current state'],['--path','feature.md','--section-index'],[]):
            with self.subTest(extra=extra):
                code,text=self.run_main(['show','--capture',str(out),'--view','current',*extra,'--snapshot-only'])
                self.assertEqual(code,1,text);self.assertIn('--view current',text)
        code,text=self.current(out,'--format','json','--cursor','x')
        self.assertEqual(code,1)

    def test_packet_uses_the_same_selection_and_readers(self):
        out=self.saved()
        c=json.loads(out.read_text(encoding='utf-8'))
        packet=wf.start(c,'t-1','reader','read',[],['ok'],['read'],read_only=True)
        pout=Path(self.tmp.name)/'packet.json';wf.write_new(pout,packet)
        code,text=self.current(pout,packet=True)
        self.assertEqual(code,0,text)
        self.assertIn('Status: SELECTED',text);self.assertIn('runtime acceptance unknown',text)
        self.assertIn('Task: t-1; access=read_only',text)
        cap=json.loads(self.current(out,'--format','json')[1]);pkt=json.loads(self.current(pout,'--format','json',packet=True)[1])
        self.assertEqual(cap['section_markdown'],pkt['section_markdown']);self.assertEqual(cap['heading'],pkt['heading'])
        self.assertTrue(all('--packet' in a for a in self.readers(text)))

    def test_existing_views_are_unchanged_and_summary_names_the_option_once(self):
        out=self.saved()
        base=['show','--capture',str(out),'--view','page','--path','feature.md','--snapshot-only']
        _,page=self.run_main(base)
        self.assertIn('AUTHORED CURRENT STATE',page);self.assertNotIn('SAVED AUTHORED CURRENT SECTION',page)
        data=json.loads(self.run_main(base+['--format','json'])[1])
        self.assertEqual(sorted(data),sorted(['authored_current_state','currentness','latest_verification_note','historical_verification_notes',
                                              'body_markdown','history_markdown','section_index','qualifier_review_candidates','limits',
                                              'path','freshness','current_inputs_checked']))
        _,summary=self.run_main(['show','--capture',str(out),'--snapshot-only'])
        self.assertIn('--view current --path <page>',summary)
        self.assertEqual(summary.count(str(out.resolve())),summary.count('Complete artifact: '))
        _,raw=self.run_main(['show','--capture',str(out),'--snapshot-only','--format','json'])
        self.assertNotIn('current_section',raw)


class CurrentGeneratedBoundaryTests(unittest.TestCase):
    """Generated blocks are not authored current claims; saved text only, no live reads."""

    def current(self, text):
        read=wf.reading_module()
        return read.current_section(read.page_projection(text))

    def test_current_heading_only_inside_generated_block_is_unknown(self):
        for text in ('# F\n<!-- gen:begin -->\n## Current state\nGenerated not author statement\n<!-- gen:end -->\n',
                     '# F\n<!-- BEGIN -->\n## 当前状态\nGenerated not author statement\n<!-- END -->\n',
                     '# F\n<!-- gen:begin -->\n## Current state\nGenerated not author statement\n'):  # unclosed: stays unknown
            with self.subTest(text=text):
                shown=self.current(text)
                self.assertEqual(shown['status'],'unknown')
                self.assertIsNone(shown['section_markdown'])
                self.assertIn('generated',shown['meaning'])

    def test_authored_section_ends_before_a_following_generated_block(self):
        shown=self.current('# F\n## Current state\nAuthored claim.\n<!-- gen:begin -->\n- generated row\n<!-- gen:end -->\n')
        self.assertEqual(shown['status'],'selected')
        self.assertEqual(shown['section_markdown'],'## Current state\nAuthored claim.\n')

    def test_authored_current_stays_selectable_beside_same_title_generated_heading(self):
        shown=self.current('# F\n## Current state\nAuthored.\n## Mechanism\nm\n'
                           '<!-- gen:begin -->\n## Current state\nGen.\n<!-- gen:end -->\n')
        self.assertEqual(shown['status'],'selected')
        self.assertEqual(shown['heading']['line'],2)
        self.assertEqual(shown['section_markdown'],'## Current state\nAuthored.\n')

    def test_fenced_marker_examples_remain_literal_current_text(self):
        text='# F\n## Current state\nAuthored.\n```html\n<!-- gen:begin -->\n## Current state\n```\nAfter fence.\n## Next\nn\n'
        shown=self.current(text)
        self.assertEqual(shown['status'],'selected')
        self.assertEqual(shown['section_markdown'],'## Current state\nAuthored.\n```html\n<!-- gen:begin -->\n## Current state\n```\nAfter fence.\n')

    def test_page_projection_is_unchanged_by_generated_current_reading(self):
        text='# F\n<!-- gen:begin -->\n## Current state\nGenerated not author statement\n<!-- gen:end -->\n'
        projection=wf.reading_module().page_projection(text)
        self.assertEqual(projection['authored_current_state'],'Generated not author statement\n<!-- gen:end -->')
        self.assertEqual(projection['body_markdown'],text)

    def test_nested_generated_close_cannot_expose_outer_current(self):
        text = ('# F\n<!-- outer:begin -->\n<!-- inner:begin -->\n## Mechanism\ninner\n'
                '<!-- inner:end -->\n## Current state\nSTILL GENERATED OUTER\n<!-- outer:end -->\n')
        shown=self.current(text)
        self.assertEqual(shown['status'],'unknown')
        self.assertIsNone(shown['section_markdown'])
        # Real authored content after the matching outer close remains usable.
        shown=self.current(text+'## Current state\nACTUAL AUTHOR\n')
        self.assertEqual(shown['status'],'selected')
        self.assertEqual(shown['section_markdown'],'## Current state\nACTUAL AUTHOR\n')

    def test_unmatched_generated_close_keeps_claims_unknown(self):
        for closer in ('other:end','end'):
            with self.subTest(closer=closer):
                shown=self.current('# F\n<!-- outer:begin -->\n<!-- '+closer+' -->\n'
                                   '## Current state\nSTILL GENERATED OUTER\n')
                self.assertEqual(shown['status'],'unknown')
                self.assertIsNone(shown['section_markdown'])
