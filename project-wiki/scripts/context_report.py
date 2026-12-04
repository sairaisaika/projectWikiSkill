#!/usr/bin/env python3
"""Render explicitly supplied, sanitized PWS observations into local HTML and JSON."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
from html import escape
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys


LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._+-]{0,63}')
REVISION = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')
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
CAPTURE_STATES = {
    'current for declared inputs; runtime and reading unverified': (True, '导出时声明的输入与采集记录一致'),
    'historical projection; current inputs changed or unavailable': (False, '历史快照 · 当前输入已变更或不可用'),
    'saved snapshot only; current inputs not checked': (False, '保存快照 · 未检查当前输入'),
}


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


def capture_path(value):
    if not isinstance(value, str):
        raise ValueError('Expected a relative capture path')
    path = PurePosixPath(value)
    if not value or path.is_absolute() or '..' in path.parts or '\\' in value or ':' in value or path.as_posix() != value:
        raise ValueError('Expected a normalized relative capture path')
    return value


def capture_summary(view, *, review_target=None):
    """Project the explicitly supplied show summary without its private fields."""
    if not isinstance(view, dict):
        raise ValueError('Expected a capture summary object')
    revision = view.get('source_revision')
    state = view.get('freshness')
    checked = view.get('current_inputs_checked')
    exit_code = view.get('native_exit_code')
    files = view.get('files')
    if (not isinstance(revision, str) or not REVISION.fullmatch(revision) or
            not isinstance(state, str) or state not in CAPTURE_STATES or checked is not CAPTURE_STATES[state][0] or
            type(exit_code) is not int or not isinstance(files, list) or not isinstance(view.get('path_bases'), dict)):
        raise ValueError('Invalid capture summary or freshness state')
    rows = []
    for row in files:
        if (not isinstance(row, dict) or not isinstance(row.get('pages'), list) or
                type(row.get('unregistered')) is not bool or (not row['pages'] and not row['unregistered'])):
            raise ValueError('Invalid captured file owner record')
        rows.append({'file': capture_path(row.get('file')),
                     'pages': [capture_path(page) for page in row['pages']],
                     'unregistered': row['unregistered']})
    if len({row['file'] for row in rows}) != len(rows):
        raise ValueError('Duplicate captured files')
    result = {'source_revision': revision, 'freshness': state, 'current_inputs_checked': checked,
              'native_exit_code': exit_code, 'wiki_root': capture_path(view['path_bases'].get('wiki_root')), 'files': rows}
    if review_target is not None:
        observations = view.get('observed_revisions')
        if not safe_label(review_target) or not isinstance(observations, dict):
            raise ValueError('Expected a recorded review target label')
        observation = observations.get(review_target)
        target = observation.get('resolved_sha') if isinstance(observation, dict) else None
        if not isinstance(target, str) or not REVISION.fullmatch(target):
            raise ValueError('Review target must name a recorded revision')
        result['review_target'] = {'label': review_target, 'revision': target}
    return result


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


def cost_delta(reference, new):
    result = dict.fromkeys(COSTS)
    if reference.get('correct') is True and new.get('correct') is True:
        for key in COSTS:
            before, after = reference.get(key), new.get(key)
            if before is not None and after is not None:
                result[key] = round(after - before, 2) or 0
    return result


def comparison(run):
    groups = {}
    for row in run['rows']:
        groups.setdefault((row['host'], row['case']), {})[row['arm']] = row
    pairs = []
    for (host, case), arms in sorted(groups.items()):
        new = arms.get('new', {})
        pair = {'host': host, 'case': case, 'arms': arms,
                'new_minus_old': cost_delta(arms.get('old', {}), new)}
        if 'baseline' in arms:
            pair['new_minus_baseline'] = cost_delta(arms['baseline'], new)
        pairs.append(pair)
    return pairs


def comparison_groups(pairs):
    groups = {}
    for reference in ('old', 'baseline'):
        matching = [pair for pair in pairs if reference in pair['arms']]
        if matching:
            groups[reference] = matching
    if len(groups) == 1:
        # With one reference, show its incomplete cases in the same detail table.
        groups[next(iter(groups))] = pairs
    return groups


def comparison_labels(reference):
    return ARM_LABELS[reference], '装了 PWS' if reference == 'baseline' else ARM_LABELS['new']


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


def comparison_headline(reference, pairs):
    complete = [pair['arms'] for pair in pairs if {reference, 'new'} <= pair['arms'].keys()]
    if not complete:
        return None
    scored = [arms for arms in complete if all(arms[arm]['correct'] is not None for arm in (reference, 'new'))]
    if not scored:
        label = '新旧效果未测' if reference == 'old' else '安装效果未测'
        return f'{label} · 0/{len(complete)} 组可判定'
    count = len(scored)
    left, right = comparison_labels(reference)
    left_correct = sum(arms[reference]['correct'] for arms in scored)
    right_correct = sum(arms['new']['correct'] for arms in scored)
    both = sum(arms[reference]['correct'] and arms['new']['correct'] for arms in scored)
    separator = ' ' if reference == 'baseline' else ''
    return (f'可判定同题 · {left}{separator}答对 {left_correct}/{count} · '
            f'{right}{separator}答对 {right_correct}/{count} · '
            f'双方都答对 {both}/{count} · {count}/{len(complete)} 组可判定')


def overview_cards(run):
    observed_calls = [row for row in run['funnel'] if row['called']['state'] != 'unmeasured']
    usage = ' · 调用未测'
    if 0 < len(observed_calls) <= 3:
        usage = ' · ' + ' · '.join(
            f'{ARM_LABELS.get(row["arm"], row["host"])} {show_metric(row["called"])}' for row in observed_calls)
    elif observed_calls:
        usage = ' · 查看各版本调用'
    benefits = [result for reference, pairs in comparison_groups(run['pairs']).items()
                if (result := comparison_headline(reference, pairs)) is not None]
    issues = {key: occurrences - run['reason_correctness'][key]['yes']
              for key, occurrences in run['reasons'].items()}
    problem = max(sorted(issues), key=issues.get, default=None)
    if run['hidden_skill_descriptions']:
        headline = f'宿主目录未显示 Skill 描述 · {run["hidden_skill_descriptions"]} 条记录'
    elif problem and issues[problem]:
        headline = f'{REASON_LABELS[problem]} · {issues[problem]} 次'
    else:
        headline = '未观察到待处理的原因' if issues else '未提供原因'
    cards = [('有没有用起来？', [f'{run["samples"]} 条记录' + usage]),
             ('有没有帮上忙？', benefits or ['未提供完整同题对照']),
             ('现在该修哪儿？', [headline])]
    return f'<h3>{escape(run_title(run))}</h3><div class="cards">' + ''.join(
        f'<article><h4>{title}</h4>' + ''.join(f'<p>{escape(value)}</p>' for value in values) + '</article>'
        for title, values in cards) + '</div>'


def render_capture(capture):
    state = CAPTURE_STATES[capture['freshness']][1]
    target = capture.get('review_target')
    review = ''
    if target is not None:
        relation = '一致' if target['revision'] == capture['source_revision'] else '不同'
        review = (f'<p>审查目标 <code>{escape(target["label"])}</code> · '
                  f'<code>{escape(target["revision"])}</code>。'
                  f'采集版本与目标版本{relation}。目标由调用者指定，并由本地 Git 解析。</p>')
    rows = []
    for row in capture['files']:
        pages = ''.join(f'<li><code>{escape(page)}</code></li>' for page in row['pages'])
        status = '<p>文件未登记</p>' if row['unregistered'] else ''
        rows.append(f'<tr><th scope="row"><code>{escape(row["file"])}</code></th>'
                    f'<td>{status}' + (f'<ul>{pages}</ul>' if pages else '') + '</td></tr>')
    scope = ('<div class="table"><table><thead><tr><th scope="col">文件</th>'
             '<th scope="col">声明的 Wiki owner</th></tr></thead><tbody>' + ''.join(rows) +
             '</tbody></table></div>') if rows else '<p>未选择文件 · 文件归属未查</p>'
    return (f'<section id="capture"><h2>保存的项目上下文</h2><p><strong>{state}</strong></p>'
            f'<p>来源提交 <code>{escape(capture["source_revision"])}</code> · '
            f'原生路由退出码 {capture["native_exit_code"]}</p>' + review +
            f'<p>Wiki 路径相对 <code>{escape(capture["wiki_root"])}</code>。'
            '此页保留 CLI 导出时的状态，重新打开时不会检查当前输入。</p>'
            '<p><strong>规则复核与图表审计 · 本页未评估</strong>。'
            '核对检出版本和采集输入后，用 <code>wiki.py check --reviews</code> 核对规则，'
            '用 <code>wiki.py audit --changed-file PATH</code> 查图表变更线索。</p>'
            + scope + '</section>')


def outcome(row, key):
    value = row.get(key)
    if key == 'correct' and row.get('reason') == 'plan_approval_pending':
        return REASON_LABELS['plan_approval_pending']
    return '—' if value is None else '通过' if value else '失败'


def skill_outcome(row):
    visible, opened = row.get('skill_description_visible'), row.get('skill_opened')
    description = '描述可见' if visible is True else '描述缺失' if visible is False else '描述未测'
    opened_label = '已打开 Skill' if opened is True else '未打开 Skill' if opened is False else '打开未测'
    return f'{description} / {opened_label}'


def cost_values(reference, new, cost):
    if not reference or not new:
        return ['待配对'] * len(COSTS)
    scores = (reference['correct'], new['correct'])
    if False in scores:
        return ['不比较'] * len(COSTS)
    if None in scores:
        return ['待判定'] * len(COSTS)
    return [cost[key] if cost.get(key) is not None else '未测' for key in COSTS]


def render_comparison(reference, pairs):
    left, right = comparison_labels(reference)
    values, skill_values = [], []
    left_rows, right_rows = [], []
    show_skills = False
    for pair in pairs:
        old, new = (pair['arms'].get(arm, {}) for arm in (reference, 'new'))
        if old:
            left_rows.append(old)
        if new:
            right_rows.append(new)
        cost = pair.get(f'new_minus_{reference}', {})
        values.append((pair['host'], pair['case'], outcome(old, 'correct'), outcome(new, 'correct'),
                       outcome(new, 'owners_complete'),
                       *cost_values(old, new, cost)))
        skill_values.append((pair['host'], pair['case'], skill_outcome(old), skill_outcome(new)))
        show_skills |= any(row.get(key) is not None for row in (old, new)
                           for key in ('skill_description_visible', 'skill_opened'))
    left_score = show_metric(metric(left_rows, 'correct'))
    right_score = show_metric(metric(right_rows, 'correct'))
    parts = [f'<h4>{left} / {right}</h4><p>已判定正确率 · {left} {left_score} · {right} {right_score}。'
             '成本仅比较双方都正确的同题，差值为右侧减左侧。</p>',
             table(('宿主', '任务', f'{left}判分', f'{right}判分', '新并列页', '多读文件', '多用秒',
                    '多用输入 token', '多用输出 token'), values)]
    if show_skills:
        parts.append(table(('宿主', '任务', f'{left} Skill', f'{right} Skill'), skill_values))
    return ''.join(parts)


def render(summary):
    pieces = ['<p>仅显示显式导入的本地记录。未测表示没有可核验的数值，0 表示已观察到零次。</p>']
    if 'capture' in summary:
        pieces.append(render_capture(summary['capture']))
    if summary['runs']:
        pieces.append('<section id="overview"><h2>各范围概览</h2>' + ''.join(
            overview_cards(run) for run in sorted(summary['runs'], key=run_title)) + '</section>')
    elif 'capture' not in summary:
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
            groups = comparison_groups(run['pairs'])
            for reference, pairs in groups.items():
                pieces.append(render_comparison(reference, pairs))
            if len(groups) != 1:
                unpaired = []
                for pair in run['pairs']:
                    if pair['arms'].keys() == {'new'}:
                        new = pair['arms']['new']
                        unpaired.append((pair['host'], pair['case'], ARM_LABELS['new'], outcome(new, 'correct'),
                                         outcome(new, 'owners_complete'), skill_outcome(new)))
                if unpaired:
                    pieces.append('<h4>未配对记录</h4>' +
                                  table(('宿主', '任务', '入口', '判分', '并列页', 'Skill'), unpaired))
            pieces.append(details('同题结果、grep 与计算依据', {
                '口径': '同一宿主和任务内配对。双方都答对时计算当前入口减相应对照；空值表示缺数据或不适用。',
                '样本': run['pairs']}))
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
    parser.add_argument('--capture-summary', type=Path, help='JSON from workflow.py show --view summary --format json')
    parser.add_argument('--review-target', help='Select one existing --observed-revision label from the capture summary')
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
        if args.review_target is not None and args.capture_summary is None:
            raise ValueError('Review target requires a capture summary')
        if args.capture_summary is not None:
            result['capture'] = capture_summary(read_input(args.capture_summary), review_target=args.review_target)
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
