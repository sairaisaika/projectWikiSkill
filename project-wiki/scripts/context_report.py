#!/usr/bin/env python3
"""Render explicitly supplied, sanitized PWS observations into local HTML and JSON."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
from html import escape
import json
import math
from pathlib import Path
import re
import sys


LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._+-]{0,63}')
HOSTS = {'codex', 'claude-code', 'dsh', 'other'}
ARMS = {'baseline', 'old', 'new'}
ARM_LABELS = {'baseline': '未装 PWS', 'old': '旧入口', 'new': '新入口'}
FLAGS = {'eligible', 'called', 'new_entry', 'correct', 'pages_correct', 'evidence_used',
         'owners_complete', 'grep', 'pages_applicable', 'evidence_applicable',
         'skill_description_visible', 'skill_opened'}
COSTS = ('unrelated_files', 'seconds', 'input_tokens', 'output_tokens')
REASON_LABELS = {
    'entry_not_discovered': '入口未发现',
    'entry_not_called': '入口未调用',
    'stale_index': '索引过时',
    'ambiguous': '路由歧义',
    'unregistered': '文件未登记',
    'needs_review': '规则待复核',
    'invalid_wiki': 'Wiki 校验未通过',
    'unresolved_source': '源码证据不可核验',
    'no_result': '没有返回结果',
    'plan_approval_pending': '等待宿主 Plan 审批',
    'wrong_or_incomplete': '答复有误或缺少证据',
    'tool_blocked': '宿主工具受阻',
    'hook_skipped': 'Hook 跳过',
    'hook_blocked': 'Hook 拦截',
    'hook_failed': 'Hook 执行失败',
}
MAINTENANCE = ('wiki_new', 'wiki_revised', 'generated_index', 'wiki_stale', 'pr_rounds')
CAP = 1_048_576


def count(value):
    return type(value) is int and 0 <= value <= 1_000_000_000


def safe_label(value):
    return isinstance(value, str) and LABEL.fullmatch(value) is not None


def read_input(path):
    with path.open('rb') as stream:
        data = stream.read(CAP + 1)
    if len(data) > CAP:
        raise ValueError('Input exceeds 1 MiB')
    return json.loads(data)


def validate_run(record):
    common = {'schema_version', 'kind', 'data_class', 'rows'}
    optional = {'model', 'condition', 'base_revision', 'candidate_digest', 'maintenance', 'date'}
    if (not isinstance(record, dict) or not common <= record.keys() or
            record.keys() - common - optional or type(record['schema_version']) is not int or
            record['schema_version'] != 1 or record['kind'] not in ('paired_trial', 'observation') or
            record['data_class'] not in ('synthetic', 'public', 'sanitized') or
            not isinstance(record['rows'], list) or len(record['rows']) > 1000):
        raise ValueError('Invalid aggregate record schema')
    for key, length in (('base_revision', 40), ('candidate_digest', 64)):
        if key in record and (not isinstance(record[key], str) or
                              not re.fullmatch(f'[0-9a-f]{{{length}}}', record[key])):
            raise ValueError('Invalid revision or payload digest')
    if any(key in record and not safe_label(record[key]) for key in ('model', 'condition')):
        raise ValueError('Invalid model or condition label')
    if 'date' in record and date.fromisoformat(record['date']).isoformat() != record['date']:
        raise ValueError('Invalid observation date')
    maintenance = record.get('maintenance', {})
    if (not isinstance(maintenance, dict) or maintenance.keys() - set(MAINTENANCE) or
            any(value is not None and not count(value) for value in maintenance.values())):
        raise ValueError('Invalid maintenance counters')
    seen = set()
    rows = []
    for row in record['rows']:
        required = {'host', 'version', 'case'}
        if (not isinstance(row, dict) or not required <= row.keys() or
                row.keys() - required - FLAGS - set(COSTS) - {'arm', 'reason'} or
                row['host'] not in HOSTS or not all(safe_label(row[k]) for k in ('version', 'case'))):
            raise ValueError('Invalid local observation row')
        arm = row.get('arm')
        if ((record['kind'] == 'paired_trial' and arm not in ARMS) or
                (record['kind'] == 'observation' and arm is not None)):
            raise ValueError('Arm does not match the sample scope')
        if any(row.get(key) is not None and type(row[key]) is not bool for key in FLAGS):
            raise ValueError('Outcome fields must be booleans or null')
        if any(row.get(key) is not None and not count(row[key]) for key in COSTS if key != 'seconds'):
            raise ValueError('Invalid file or token count')
        seconds = row.get('seconds')
        if seconds is not None and (type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 <= seconds <= 86400):
            raise ValueError('Invalid elapsed time')
        if row.get('reason') is not None and row['reason'] not in REASON_LABELS:
            raise ValueError('Unknown observation reason')
        if row.get('reason') == 'plan_approval_pending' and row.get('correct') is not None:
            raise ValueError('A pending approval has no scored answer')
        key = (row['host'], row['case'], arm,
               row['version'] if record['kind'] == 'observation' else None)
        if key in seen:
            raise ValueError('Duplicate host, sample and experiment arm')
        seen.add(key)
        rows.append({**{key: None for key in (*FLAGS, *COSTS, 'arm', 'reason')}, **row})
    return {**record, 'rows': rows}


def metric(rows, key, denominator=True, applicable=None):
    original = rows
    if applicable:
        rows = [row for row in rows if row[applicable] is not False]
    known = [row[key] for row in rows if row[key] is not None]
    return {'yes': sum(known), 'observed': len(known) if denominator and known else None,
            'scope': len(rows), 'missing': len(rows) - len(known),
            'state': ('not_applicable' if original and not rows else 'unmeasured' if not known
                      else 'ratio' if denominator else 'count_only')}


def funnel(run):
    groups = {}
    for row in run['rows']:
        groups.setdefault((row['host'], row['version'], row['arm']), []).append(row)
    result = []
    for (host, version, arm), rows in sorted(groups.items()):
        has_task_denominator = all(row['eligible'] is not None for row in rows)
        eligible = [row for row in rows if row['eligible'] is True] if has_task_denominator else rows
        calls = [row for row in eligible if row['called'] is True]
        pages = [row for row in calls if row['pages_correct'] is True]
        result.append({'host': host, 'version': version, 'arm': arm, 'cases': [row['case'] for row in rows],
                       'eligible': metric(rows, 'eligible', has_task_denominator),
                       'called': metric(eligible, 'called', has_task_denominator),
                       'pages_correct': metric(calls, 'pages_correct', has_task_denominator, 'pages_applicable'),
                       'evidence_used': metric(pages, 'evidence_used', has_task_denominator, 'evidence_applicable')})
    return result


def comparison(run):
    groups = {}
    for row in run['rows']:
        groups.setdefault((row['host'], row['case']), {})[row['arm']] = row
    pairs = []
    for (host, case), arms in sorted(groups.items()):
        old, new = arms.get('old'), arms.get('new')
        comparable = old and new and old['correct'] is True and new['correct'] is True
        delta = {key: round(new[key] - old[key], 2) if comparable and
                 old[key] is not None and new[key] is not None else None for key in COSTS}
        pairs.append({'host': host, 'case': case, 'arms': arms, 'new_minus_old': delta})
    return pairs


def fixture_metrics(evaluation):
    fixture = evaluation['tiers']['fixture_reachability']
    if not isinstance(fixture, dict):
        raise ValueError('Expected an existing wiki.py eval result')
    result = {}
    for key in ('top1', 'top2', 'unknown_rejection', 'location_success'):
        item = fixture.get(key, {})
        n, d = item.get('numerator'), item.get('denominator')
        if count(n) and count(d) and n <= d:
            result[key] = {'numerator': n, 'denominator': d}
    return result


def summarize(records, evaluation=None):
    runs = []
    for record in records:
        run = validate_run(record)
        meta = {key: run[key] for key in run if key not in ('rows', 'maintenance')}
        reasons = Counter(row['reason'] for row in run['rows'] if row['reason'] is not None)
        reason_correctness = {key: metric([row for row in run['rows'] if row['reason'] == key], 'correct')
                              for key in reasons}
        hidden_descriptions = sum(row['arm'] != 'baseline' and row['skill_description_visible'] is False
                                  for row in run['rows'])
        counters = {key: run.get('maintenance', {}).get(key) for key in MAINTENANCE}
        runs.append({**meta, 'samples': len(run['rows']), 'funnel': funnel(run),
                     'pairs': comparison(run) if run['kind'] == 'paired_trial' else [],
                     'reasons': dict(reasons), 'hidden_skill_descriptions': hidden_descriptions,
                     'correct': metric(run['rows'], 'correct'), 'reason_correctness': reason_correctness,
                     'maintenance': counters})
    by_date = {}
    for run in runs:
        if run['kind'] == 'observation' and run.get('date') and run['maintenance']['wiki_revised'] is not None:
            by_date.setdefault(run['date'], []).append(run['maintenance']['wiki_revised'])
    days = sorted(by_date)
    continuous = (len(days) > 1 and all(len(by_date[day]) == 1 for day in days) and
                  all(date.fromisoformat(a) + timedelta(days=1) == date.fromisoformat(b)
                      for a, b in zip(days, days[1:])))
    trend = [{'date': day, 'wiki_revised': by_date[day][0]} for day in days] if continuous else []
    return {'schema_version': 1, 'fixture': fixture_metrics(evaluation) if evaluation is not None else None,
            'runs': runs, 'maintenance_trend': trend}


def show_metric(value):
    if value['state'] == 'unmeasured':
        return '未测'
    if value['state'] == 'not_applicable':
        return '不适用'
    if value['state'] == 'count_only':
        return f'{value["yes"]} 次 · 分母未知'
    ratio = f'{value["yes"]}/{value["observed"]}'
    if value['missing']:
        return f'{ratio} 已观察 · 覆盖 {value["observed"]}/{value["scope"]} · {value["missing"]} 未测'
    return ratio


def details(label, value):
    return (f'<details><summary>{escape(label)}</summary><pre>' +
            escape(json.dumps(value, indent=2, ensure_ascii=False)) + '</pre></details>')


def table(headers, rows):
    head = ''.join(f'<th scope="col">{escape(item)}</th>' for item in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{escape(str(value))}</td>' for value in row) + '</tr>' for row in rows)
    return f'<div class="table"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def run_title(run):
    kind = '同题对照' if run['kind'] == 'paired_trial' else '日常观察'
    data = {'synthetic': '合成', 'public': '公开', 'sanitized': '脱敏'}[run['data_class']]
    hosts = ' / '.join(sorted({row['host'] for row in run['funnel']}))
    return ' · '.join(filter(None, (kind, data, run.get('condition'), hosts)))


def overview_cards(run):
    observed_calls = [row for row in run['funnel'] if row['called']['state'] != 'unmeasured']
    usage = ' · 调用未测'
    if 0 < len(observed_calls) <= 3:
        usage = ' · ' + ' · '.join(
            f'{ARM_LABELS.get(row["arm"], row["host"])} {show_metric(row["called"])}' for row in observed_calls)
    elif observed_calls:
        usage = ' · 查看各版本调用'
    pairs = [pair['arms'] for pair in run['pairs'] if {'old', 'new'} <= pair['arms'].keys()]
    evaluated = [pair for pair in pairs if all(pair[arm]['correct'] is not None for arm in ('old', 'new'))]
    if evaluated:
        observed = len(evaluated)
        matched = sum(pair['old']['correct'] and pair['new']['correct'] for pair in evaluated)
        old_correct = sum(pair['old']['correct'] for pair in evaluated)
        new_correct = sum(pair['new']['correct'] for pair in evaluated)
        benefit = (f'可判定同题 · 旧入口答对 {old_correct}/{observed} · 新入口答对 {new_correct}/{observed} · '
                   f'双方都答对 {matched}/{observed} · {observed}/{len(pairs)} 组可判定')
    else:
        benefit = f'新旧效果未测 · 0/{len(pairs)} 组可判定' if pairs else '未提供完整同题对照'
    issues = {key: occurrences - run['reason_correctness'][key]['yes']
              for key, occurrences in run['reasons'].items()}
    problem = max(sorted(issues), key=issues.get, default=None)
    if run['hidden_skill_descriptions']:
        headline = f'宿主目录未显示 Skill 描述 · {run["hidden_skill_descriptions"]} 条记录'
    elif problem and issues[problem]:
        headline = f'{REASON_LABELS[problem]} · {issues[problem]} 次'
    else:
        headline = '未观察到待处理的原因' if issues else '未提供原因'
    cards = [('有没有用起来？', f'{run["samples"]} 条记录' + usage),
             ('有没有帮上忙？', benefit),
             ('现在该修哪儿？', headline)]
    return f'<h3>{escape(run_title(run))}</h3><div class="cards">' + ''.join(
        f'<article><h4>{title}</h4><p>{escape(value)}</p></article>' for title, value in cards) + '</div>'


def render(summary):
    pieces = ['<p>仅显示显式导入的本地记录。未测表示没有可核验的数值，0 表示已观察到零次。</p>']
    if summary['runs']:
        pieces.append('<section id="overview"><h2>各范围概览</h2>' + ''.join(
            overview_cards(run) for run in sorted(summary['runs'], key=run_title)) + '</section>')
    else:
        pieces.append('<section><h2>暂无试跑或日常观察</h2><p>导入本地聚合记录后查看使用、对照和待修问题。</p></section>')
    for run in summary['runs']:
        pieces.append(f'<section><h2>{escape(run_title(run))}</h2><p>{run["samples"]} 条样本记录</p>')
        pieces.append('<h3>有没有用起来？</h3>')
        stages = ('eligible', 'called', 'pages_correct', 'evidence_used')
        if run['funnel']:
            pieces.append(table(('宿主', '入口', 'PWS 版本', '符合条件', '主动调用', '找对页', '用了证据'),
                                [(row['host'], ARM_LABELS.get(row['arm'], '—'), row['version'],
                                  *(show_metric(row[key]) for key in stages))
                                 for row in run['funnel']]))
        else:
            pieces.append('<p>未测</p>')
        pieces.append(details('计算依据、样本与版本', {'运行': {key: run[key] for key in run if key not in ('funnel', 'pairs', 'reasons', 'maintenance')},
                             '口径': '比值分母为上一步通过且本步有观测的任务。覆盖数以本步适用范围为分母。缺任务分母时只计次数。',
                             '漏斗': run['funnel']}))
        pieces.append('<h3>有没有帮上忙？</h3>')
        if run['pairs']:
            def outcome(row, key):
                value = row.get(key)
                if key == 'correct' and row.get('reason') == 'plan_approval_pending':
                    return REASON_LABELS['plan_approval_pending']
                return '—' if value is None else '通过' if value else '失败'

            def skill(row):
                visible, opened = row.get('skill_description_visible'), row.get('skill_opened')
                description = '描述可见' if visible is True else '描述缺失' if visible is False else '描述未测'
                opened_label = '已打开 Skill' if opened is True else '未打开 Skill' if opened is False else '打开未测'
                return f'{description} / {opened_label}'

            values = []
            old_cases, new_cases = [], []
            for pair in run['pairs']:
                old, new = (pair['arms'].get(arm, {}) for arm in ('old', 'new'))
                if old.get('correct') is not None:
                    old_cases.append(old['correct'])
                if new.get('correct') is not None:
                    new_cases.append(new['correct'])
                cost = pair['new_minus_old']
                values.append((pair['host'], pair['case'], outcome(old, 'correct'), outcome(new, 'correct'),
                               outcome(new, 'owners_complete'),
                               *(cost[key] if cost[key] is not None else '未测' for key in COSTS)))
            old_score = f'{sum(old_cases)}/{len(old_cases)}' if old_cases else '未测'
            new_score = f'{sum(new_cases)}/{len(new_cases)}' if new_cases else '未测'
            pieces.append(f'<p>已判定正确率 · 旧入口 {old_score} · 新入口 {new_score}。成本仅比较双方都正确的同题。</p>')
            pieces.append(table(('宿主', '任务', '旧正确', '新正确', '新并列页', '多读文件', '多用秒',
                                 '多用输入 token', '多用输出 token'), values))
            pieces.append(details('同题结果、grep 与计算依据', {'口径': '仅在旧版和新版均正确时计算新减旧；空值表示缺数据或不适用。',
                                                                '样本': run['pairs']}))
            if any(row[key] is not None for pair in run['pairs'] for row in pair['arms'].values()
                   for key in ('skill_description_visible', 'skill_opened')):
                pieces.append(table(('宿主', '任务', '旧入口 Skill', '新入口 Skill'),
                                    [(pair['host'], pair['case'], skill(pair['arms'].get('old', {})),
                                      skill(pair['arms'].get('new', {}))) for pair in run['pairs']]))
        else:
            pieces.append('<p>本组没有同题对照。</p>')
            if run['kind'] == 'observation':
                pieces.append(f'<p>本组答复正确 {show_metric(run["correct"])}。</p>')
        pieces.append('<h3>现在该修哪儿？</h3>')
        pieces.append(table(('观察到的原因或状态', '次数', '其中答对'), [
            (REASON_LABELS[key], value, show_metric(run['reason_correctness'][key]))
            for key, value in sorted(run['reasons'].items())]) if run['reasons']
                      else '<p>未提供原因记录。</p>')
        if 'tool_blocked' in run['reasons']:
            pieces.append('<p>工具执行层受阻。先用同一权限配置验证一个只读文件探针，再重跑同题对照。</p>')
        if run['hidden_skill_descriptions']:
            pieces.append('<p>宿主目录未显示 Skill 描述。对照可以描述当时的使用情况，验证描述的作用需要在两组都确认描述可见。</p>')
        names = ('Wiki 新增', 'Wiki 正文修订', '生成索引修订', '积压过时页', 'PR 修订轮次')
        pieces.append(table(('维护读数', '次数'), [(name, run['maintenance'][key] if run['maintenance'][key] is not None
                                                   else '未测') for key, name in zip(MAINTENANCE, names)]))
        pieces.append(details('维护与问题口径', {'说明': '使用提供者的分类计数；生成索引单列，日报不将它计作正文修订。',
                                              '日期': run.get('date'), '样本': run['samples']}))
        pieces.append('</section>')
    if summary['maintenance_trend']:
        pieces.append('<section><h2>连续日常观察</h2><p>仅展示连续日期上提供的正文修订计数。</p>' +
                      table(('日期', 'Wiki 正文修订'), [(row['date'], row['wiki_revised'])
                            for row in summary['maintenance_trend']]) + '</section>')
    if summary['fixture'] is not None:
        pieces.append('<section><h2>夹具检查</h2><p>来源为现有 eval 的确定性夹具层。</p>' +
                      details('计算依据与样本数', summary['fixture']) + '</section>')
    return '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PWS 本地观察台</title><style>
:root{color-scheme:light;--ink:#132a24;--muted:#52645e;--line:#d7e1d9;--paper:#f5f6ee}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:70rem;margin:auto;padding:3rem clamp(1rem,4vw,3rem)}h1{font-size:clamp(2rem,5vw,3.4rem);margin:0;letter-spacing:-.04em}
h2{margin-top:0}p{color:var(--muted)}section{background:#fffdf8;border:1px solid var(--line);border-radius:1rem;margin:1.5rem 0;padding:1.5rem}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:.75rem}.cards article{background:#e8eee4;border-radius:.75rem;padding:1rem}
.cards h4{margin:0;font-size:1rem}.cards p{margin-bottom:0;font-weight:650;color:var(--ink)}
.table,pre{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{text-align:left;padding:.65rem .8rem;border-bottom:1px solid var(--line)}th{background:#e8eee4}
details{margin:.8rem 0}summary{cursor:pointer;color:#1a654e}pre{padding:.8rem;background:#f2f5ef;font-size:.85rem}
</style><main><h1>PWS 本地观察台</h1>''' + ''.join(pieces) + '</main></html>\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--records', type=Path, action='append', default=[])
    parser.add_argument('--eval-result', type=Path)
    parser.add_argument('--root', type=Path, default=Path.cwd(), help='Project root; report must be outside it')
    parser.add_argument('--output', type=Path, required=True, help='New report directory outside worktrees')
    args = parser.parse_args(argv)
    try:
        output = args.output.resolve()
        if (args.output.is_symlink() or output.is_relative_to(args.root.resolve()) or
                any((parent / '.git').exists() for parent in output.parents)):
            raise ValueError('Report output must be outside Git worktrees and the project root')
        result = summarize([read_input(path) for path in args.records],
                           read_input(args.eval_result) if args.eval_result else None)
        page = render(result)
        output.mkdir()
        (output / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (output / 'index.html').write_text(page, encoding='utf-8')
        print('Wrote index.html and summary.json to the selected local directory.')
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        print('Could not render report. Check the sanitized input schema and choose a new output outside the worktree.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
