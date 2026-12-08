"""Validate the local observer's denominators, pairing and export boundaries."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('pws_context_report', REPO / 'project-wiki/scripts/context_report.py')
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def sample(*rows, kind='paired_trial', **metadata):
    return {'schema_version': 1, 'kind': kind, 'data_class': 'synthetic', 'rows': list(rows), **metadata}


def task(arm, **extra):
    return {'host': 'codex', 'version': arm, 'case': 'owner', 'arm': arm,
            'eligible': True, 'called': True, 'correct': True, **extra}


class ContextReportTests(unittest.TestCase):
    def test_pairs_use_only_jointly_correct_comparable_costs(self):
        old = task('old', pages_correct=True, evidence_used=True, seconds=12, input_tokens=900,
                   unrelated_files=2, owners_complete=True)
        new = task('new', pages_correct=True, evidence_used=True, seconds=9, input_tokens=800,
                   unrelated_files=0, owners_complete=True)
        run = report.summarize([sample(old, new)])['runs'][0]
        self.assertEqual(run['pairs'][0]['new_minus_old'],
                         {'seconds': -3, 'input_tokens': -100, 'output_tokens': None, 'unrelated_files': -2})
        self.assertEqual(run['funnel'][0]['evidence_used']['observed'], 1)
        broken = report.summarize([sample(old, {**new, 'correct': False})])['runs'][0]
        self.assertTrue(all(value is None for value in broken['pairs'][0]['new_minus_old'].values()))
        incomplete = report.summarize([sample(old)])['runs'][0]
        self.assertNotIn('new', incomplete['pairs'][0]['arms'])

    def test_baseline_pairs_are_visible_and_keep_costs_with_their_reference(self):
        rows = [
            dict(task('baseline'), eligible=False, called=False, seconds=12.001, input_tokens=900),
            dict(task('new'), called=True, skill_opened=True, seconds=12, input_tokens=940,
                 pages_applicable=False),
            dict(task('baseline'), case='second', eligible=False, called=False),
            dict(task('new'), case='second', called=False, skill_opened=True, pages_applicable=False),
        ]
        summary = report.summarize([sample(*rows)])
        run, = summary['runs']
        page = report.render(summary)
        home = page.split('<section id="overview">', 1)[1].split('</section>', 1)[0]
        self.assertIn('未装 PWS 答对 2/2 · 装了 PWS 答对 2/2 · 双方都答对 2/2', home)
        self.assertIn('新入口 1/2', home)
        self.assertNotIn('未提供完整同题对照', home)
        self.assertNotIn('-0.0', page)
        self.assertNotIn('旧入口答对', home)
        self.assertIn('<td>owner</td><td>通过</td><td>通过</td><td>—</td><td>未测</td><td>0</td><td>40</td>', page)
        self.assertEqual(run['pairs'][0]['new_minus_baseline'],
                         {'seconds': 0, 'input_tokens': 40, 'output_tokens': None, 'unrelated_files': None})
        self.assertTrue(all(value is None for value in run['pairs'][0]['new_minus_old'].values()))
        baseline = next(row for row in run['funnel'] if row['arm'] == 'baseline')
        self.assertEqual(baseline['called']['scope'], 0)
        self.assertEqual(baseline['called']['state'], 'unmeasured')

    def test_mixed_pairs_show_both_contrasts_and_unpaired_results(self):
        rows = [
            dict(task('baseline'), eligible=False, called=False, seconds=8),
            dict(task('old'), correct=False, seconds=11),
            dict(task('new'), seconds=9),
            dict(task('baseline'), case='pending', eligible=False, called=False, seconds=6),
            dict(task('new'), case='pending', correct=None, reason='plan_approval_pending', seconds=10),
            dict(task('new'), case='unpaired', owners_complete=True, skill_opened=True),
        ]
        homes = []
        for order in (rows, list(reversed(rows))):
            summary = report.summarize([sample(*order)])
            run, = summary['runs']
            page = report.render(summary)
            home = page.split('<section id="overview">', 1)[1].split('</section>', 1)[0]
            homes.append(home)
            self.assertIn('旧入口答对 0/1 · 新入口答对 1/1 · 双方都答对 0/1 · 1/1 组可判定', home)
            self.assertIn('未装 PWS 答对 1/1 · 装了 PWS 答对 1/1 · 双方都答对 1/1 · 1/2 组可判定', home)
            self.assertLess(home.index('旧入口答对'), home.index('未装 PWS 答对'))
            self.assertIn('<td>pending</td><td>通过</td><td>等待宿主 Plan 审批</td><td>—</td><td>待判定</td>', page)
            self.assertIn('<td>owner</td><td>失败</td><td>通过</td><td>—</td><td>不比较</td>', page)
            self.assertIn('<td>unpaired</td><td>新入口</td><td>通过</td><td>通过</td>'
                          '<td>描述未测 / 已打开 Skill</td>', page)
            paired = {row['case']: row for row in run['pairs']}
            self.assertIsNone(paired['owner']['new_minus_old']['seconds'])
            self.assertEqual(paired['owner']['new_minus_baseline']['seconds'], 1)
            self.assertIsNone(paired['pending']['new_minus_baseline']['seconds'])
        self.assertEqual(*homes)

    def test_incomplete_pair_stays_visible_without_expanding_overview_coverage(self):
        for reference in ('baseline', 'old'):
            with self.subTest(reference=reference):
                page = report.render(report.summarize([sample(
                    task(reference),
                    task('new'),
                    task('new', case='unpaired', correct=False),
                )]))
                home = page.split('<section id="overview">', 1)[1].split('</section>', 1)[0]
                self.assertIn('双方都答对 1/1 · 1/1 组可判定', home)
                self.assertIn(
                    '<td>unpaired</td><td>—</td><td>失败</td><td>—</td><td>待配对</td>',
                    page,
                )

    def test_candidate_only_result_keeps_owner_and_skill_evidence_visible(self):
        run = sample(dict(task('new'), owners_complete=True, skill_opened=True, seconds=1))
        page = report.render(report.summarize([run]))
        self.assertIn('未提供完整同题对照', page)
        self.assertIn('未配对记录', page)
        self.assertIn('<td>owner</td><td>新入口</td><td>通过</td><td>通过</td>'
                      '<td>描述未测 / 已打开 Skill</td>', page)

    def test_missing_unknown_and_observed_zero_are_distinct(self):
        logged = {'host': 'dsh', 'version': 'candidate', 'case': 'log-only', 'called': True}
        plain = {**logged, 'case': 'task', 'eligible': True, 'called': False}
        controls = {**logged, 'host': 'codex', 'case': 'control', 'eligible': True, 'pages_applicable': False}
        results = report.summarize([sample(logged, kind='observation'),
                                    sample(plain, controls, kind='observation')])
        first, second = [row['funnel'] for row in results['runs']]
        self.assertEqual(report.show_metric(first[0]['called']), '1 次 · 分母未知')
        self.assertEqual(report.show_metric(first[0]['eligible']), '未测')
        self.assertEqual(report.show_metric(second[0]['pages_correct']), '不适用')
        self.assertEqual(report.show_metric(second[1]['called']), '0/1')

    def test_empty_report_and_invalid_records(self):
        empty = report.summarize([])
        self.assertIn('暂无试跑或日常观察', report.render(empty))
        self.assertNotIn('<script', report.render(empty))
        for invalid in (task('new', prompt='raw'), task('new', seconds=float('inf')),
                        task('new', input_tokens=True), {**task('new'), 'case': '/absolute/path'},
                        task('new', reason='plan_approval_pending')):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                report.summarize([sample(invalid)])

    def test_home_distinguishes_blocked_comparison_from_wrong_answers(self):
        blocked = [{**task(arm), 'correct': None, 'called': None, 'reason': 'tool_blocked'}
                   for arm in ('old', 'new')]
        page = report.render(report.summarize([sample(*blocked)]))
        self.assertIn('新旧效果未测 · 0/1 组可判定', page)
        self.assertIn('工具执行层受阻', page)

        pair = sample({**task('old'), 'called': False},
                      {**task('new'), 'correct': False, 'reason': 'wrong_or_incomplete'})
        page = report.render(report.summarize([pair]))
        self.assertIn('旧入口 0/1', page)
        self.assertIn('新入口 1/1', page)
        self.assertIn('答复有误或缺少证据 · 1 次', page)
        self.assertIn('PWS 版本', page)
        self.assertIn('旧入口答对 1/1 · 新入口答对 0/1 · 双方都答对 0/1', page)

    def test_home_shows_both_paired_scopes_regardless_of_import_order(self):
        cases = range(5)
        blocked = sample(*[
            {**task(arm), 'case': f'task-{case}', 'called': None, 'correct': None, 'reason': 'tool_blocked'}
            for case in cases for arm in ('old', 'new')
        ])
        scored = sample(*[
            {**task(arm), 'host': 'claude-code', 'case': f'task-{case}',
             'called': False if arm == 'old' else True if case == 0 else None}
            for case in cases for arm in ('old', 'new')
        ], condition='description-visible')
        fixture = {'tiers': {'fixture_reachability': {'top1': {'numerator': 5, 'denominator': 5}}}}
        home_sections = []
        for records in ((blocked, scored), (scored, blocked)):
            summary = report.summarize(records, fixture)
            page = report.render(summary)
            home = page.split('<section id="overview">', 1)[1].split('</section>', 1)[0]
            home_sections.append(home)
            self.assertIn('同题对照 · 合成 · codex', home)
            self.assertIn('同题对照 · 合成 · description-visible · claude-code', home)
            self.assertIn('调用未测', home)
            self.assertIn('新旧效果未测 · 0/5 组可判定', home)
            self.assertIn('双方都答对 5/5', home)
            self.assertIn('旧入口 0/5', home)
            coverage = '1/1 已观察 · 覆盖 1/5 · 4 未测'
            self.assertIn('新入口 ' + coverage, home)
            self.assertIn(f'<td>{coverage}</td>', page)
            self.assertEqual(summary['fixture']['top1'], {'numerator': 5, 'denominator': 5})
        self.assertEqual(*home_sections)

    def test_downstream_funnel_shows_coverage_beside_an_observed_zero(self):
        rows = [
            {**task('new'), 'case': f'task-{case}', 'pages_correct': False if case == 0 else None}
            for case in range(5)
        ]
        rows.append({**task('new'), 'case': 'refusal', 'pages_applicable': False})
        page = report.render(report.summarize([sample(*rows)]))
        self.assertIn('<td>0/1 已观察 · 覆盖 1/5 · 4 未测</td><td>未测</td>', page)

    def test_unknown_eligibility_does_not_admit_a_known_ineligible_record(self):
        eligible = {**task('new'), 'case': 'eligible', 'called': False}
        ineligible = {**task('new'), 'case': 'ineligible', 'eligible': False,
                      'pages_correct': True, 'evidence_used': True}
        unknown = {**task('new'), 'case': 'unknown', 'eligible': None}
        summary = report.summarize([sample(eligible, ineligible, unknown)])
        funnel, = summary['runs'][0]['funnel']

        self.assertEqual(report.show_metric(funnel['called']), '1 次 · 分母未知')
        self.assertEqual(funnel['called']['scope'], 2)
        self.assertEqual(funnel['pages_correct']['scope'], 1)
        self.assertEqual(report.show_metric(funnel['pages_correct']), '未测')
        self.assertEqual(report.show_metric(funnel['evidence_used']), '未测')

    def test_observation_distinguishes_a_correct_refusal_from_an_error(self):
        row = {'host': 'claude-code', 'version': 'revision', 'case': 'unowned',
               'eligible': True, 'called': True, 'correct': True, 'reason': 'unregistered'}
        run = sample(row, kind='observation')
        page = report.render(report.summarize([run]))
        self.assertIn('本组答复正确 1/1', page)
        self.assertIn('<td>文件未登记</td><td>1</td><td>1/1</td>', page)
        home = page.split('<section id="overview">', 1)[1].split('</section>', 1)[0]
        self.assertNotIn('文件未登记 · 1 次', home)

    def test_rule_review_refusal_is_distinct_from_a_wrong_answer_and_pending_approval(self):
        rows = [
            {**task('old'), 'correct': False, 'reason': 'wrong_or_incomplete'},
            {**task('new'), 'correct': True, 'reason': 'needs_review'},
            {**task('new'), 'case': 'stale', 'correct': None, 'reason': 'plan_approval_pending'},
        ]
        summary = report.summarize([sample(*rows)])
        run, = summary['runs']
        self.assertEqual(run['reason_correctness']['needs_review']['yes'], 1)
        self.assertEqual(run['reason_correctness']['wrong_or_incomplete']['yes'], 0)
        self.assertEqual(run['reason_correctness']['plan_approval_pending']['missing'], 1)
        page = report.render(summary)
        self.assertIn('<td>规则待复核</td><td>1</td><td>1/1</td>', page)

    def test_three_arm_home_prioritizes_pending_approval_over_correct_refusal(self):
        rows = [
            {**task('baseline'), 'skill_description_visible': False, 'called': False},
            {**task('old'), 'skill_description_visible': True, 'called': False},
            {**task('new'), 'skill_description_visible': True, 'reason': 'ambiguous'},
            {**task('old'), 'case': 'pending', 'skill_description_visible': True, 'called': False},
            {**task('new'), 'case': 'pending', 'skill_description_visible': True, 'called': False,
             'correct': None, 'reason': 'plan_approval_pending'},
        ]
        summary = report.summarize([sample(*rows)])
        page = report.render(summary)
        home = page.split('<section id="overview">', 1)[1].split('</section>', 1)[0]
        self.assertEqual(summary['runs'][0]['hidden_skill_descriptions'], 0)
        self.assertIn('可判定同题 · 旧入口答对 1/1 · 新入口答对 1/1', home)
        self.assertIn('1/2 组可判定', home)
        self.assertIn('等待宿主 Plan 审批 · 1 次', home)
        self.assertNotIn('路由歧义 · 1 次', home)
        self.assertIn('<td>pending</td><td>通过</td><td>等待宿主 Plan 审批</td>', page)

    def test_skill_metadata_and_opening_are_independent_of_cli_calls(self):
        old = {**task('old'), 'called': False, 'skill_description_visible': False, 'skill_opened': True}
        new = {**task('new'), 'called': False, 'skill_opened': False}
        result = report.summarize([sample(old, new, condition='catalog-diagnostic')])
        run = result['runs'][0]
        self.assertEqual(run['hidden_skill_descriptions'], 1)
        self.assertEqual([report.show_metric(row['called']) for row in run['funnel']], ['0/1', '0/1'])
        page = report.render(result)
        self.assertIn('宿主目录未显示 Skill 描述 · 1 条记录', page)
        self.assertIn('描述缺失 / 已打开 Skill', page)
        self.assertIn('描述未测 / 未打开 Skill', page)
        self.assertIn('同题对照 · 合成 · catalog-diagnostic · codex', page)

    def test_fixture_and_maintenance_export_only_counts(self):
        evaluation = {'tiers': {'fixture_reachability': {
            'top1': {'numerator': 5, 'denominator': 6}, 'tasks': [{'query': 'raw prompt'}]}}}
        today = sample(kind='observation', date='2026-11-29', maintenance={'wiki_revised': 0, 'generated_index': 4})
        yesterday = sample(kind='observation', date='2026-11-28', maintenance={'wiki_revised': 2})
        result = report.summarize([today, yesterday], evaluation)
        self.assertEqual(result['fixture'], {'top1': {'numerator': 5, 'denominator': 6}})
        self.assertEqual(result['runs'][0]['maintenance']['wiki_revised'], 0)
        self.assertEqual([row['wiki_revised'] for row in result['maintenance_trend']], [2, 0])
        self.assertEqual(report.summarize([today])['maintenance_trend'], [])
        self.assertNotIn('raw prompt', report.render(result))

    def test_cli_creates_offline_outputs_outside_project_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / 'project'
            project.mkdir()
            self.assertEqual(report.main(['--root', str(project), '--output', str(project / 'report')]), 1)
            output = root / 'report'
            self.assertEqual(report.main(['--root', str(project), '--output', str(output)]), 0)
            self.assertEqual(json.loads((output / 'summary.json').read_text(encoding='utf-8'))['runs'], [])
            self.assertNotIn(str(root), (output / 'index.html').read_text(encoding='utf-8'))

    def test_capture_summary_preserves_owners_and_exported_state_without_private_fields(self):
        files = [
            {'file': 'src/service.py', 'pages': ['api.md', 'owners/<review>.md'], 'unregistered': False},
            {'file': 'src/new.py', 'pages': [], 'unregistered': True},
        ]
        cases = [
            ('current for declared inputs; runtime and reading unverified', True, '导出时声明的输入与采集记录一致'),
            ('historical projection; current inputs changed or unavailable', False, '历史快照'),
            ('saved snapshot only; current inputs not checked', False, '保存快照 · 未检查当前输入'),
        ]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'input.json'
            for index, (freshness, checked, label) in enumerate(cases):
                with self.subTest(freshness=freshness):
                    entry = {'source_revision': 'a' * 40, 'freshness': freshness,
                             'current_inputs_checked': checked, 'native_exit_code': 0,
                             'path_bases': {'source_root': 'private-machine-root', 'wiki_root': 'docs/wiki'},
                             'files': files, 'body_markdown': 'private-page-content'}
                    source.write_text(json.dumps(entry), encoding='utf-8')
                    output = root / f'report-{index}'
                    self.assertEqual(report.main(['--capture-summary', str(source), '--output', str(output)]), 0)
                    summary = json.loads((output / 'summary.json').read_text(encoding='utf-8'))
                    self.assertEqual(summary['capture']['files'], files)
                    self.assertEqual(summary['capture']['freshness'], freshness)
                    self.assertIs(summary['capture']['current_inputs_checked'], checked)
                    page = (output / 'index.html').read_text(encoding='utf-8')
                    self.assertIn(label, page)
                    scope_note = '规则复核与图表审计 · 本页未评估'
                    self.assertIn(scope_note, page)
                    self.assertLess(page.index(scope_note), page.index('声明的 Wiki owner'))
                    self.assertIn('<code>wiki.py check --reviews</code>', page)
                    self.assertIn('<code>wiki.py audit --changed-file PATH</code>', page)
                    self.assertIn('owners/&lt;review&gt;.md', page)
                    self.assertIn('文件未登记', page)
                    self.assertNotIn('private-machine-root', json.dumps(summary) + page)
                    self.assertNotIn('private-page-content', json.dumps(summary) + page)
            empty = report.summarize([])
            empty['capture'] = report.capture_summary({**entry, 'files': []})
            self.assertIn('未选择文件 · 文件归属未查', report.render(empty))

    def test_capture_summary_rejects_unsafe_scope_and_inconsistent_freshness(self):
        sample = {'source_revision': 'a' * 40, 'freshness': 'saved snapshot only; current inputs not checked',
                  'current_inputs_checked': False, 'native_exit_code': 0,
                  'path_bases': {'wiki_root': 'docs/wiki'},
                  'files': [{'file': 'src/item.py', 'pages': ['../secret.md'], 'unregistered': False}]}
        for value in (sample, {**sample, 'files': [], 'current_inputs_checked': True}):
            with self.assertRaises(ValueError):
                report.capture_summary(value)

    def test_capture_can_display_one_explicitly_selected_review_target(self):
        view = {'source_revision': 'a' * 40, 'freshness': 'saved snapshot only; current inputs not checked',
                'current_inputs_checked': False, 'native_exit_code': 0, 'files': [],
                'path_bases': {'wiki_root': 'docs/wiki'},
                'observed_revisions': {
                    'projectWikiSkill-pr-15': {'resolved_sha': 'b' * 40, 'declared_ref': 'private-ref'},
                    'private-observation': {'resolved_sha': 'c' * 40},
                }}
        self.assertNotIn('review_target', report.capture_summary(view))
        summary = report.summarize([])
        summary['capture'] = report.capture_summary(view, review_target='projectWikiSkill-pr-15')
        self.assertEqual(summary['capture']['review_target'],
                         {'label': 'projectWikiSkill-pr-15', 'revision': 'b' * 40})
        page = report.render(summary)
        self.assertIn('projectWikiSkill-pr-15', page)
        self.assertIn('采集版本与目标版本不同', page)
        self.assertNotIn('private-ref', json.dumps(summary) + page)
        self.assertNotIn('private-observation', json.dumps(summary) + page)
        with self.assertRaises(ValueError):
            report.capture_summary(view, review_target='missing')
