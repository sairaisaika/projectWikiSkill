"""This repository's plan against its own acceptance criteria for SBTS (R-23, T-75).

The criteria are the table under 验收标准 in docs/wiki/sdd-roadmap.md. Its 谁查 column says who judges each one: what the
machine judges (机器) is read here, partly with the readers of test_plan_sections.py; what the review judges (复审) needs
an answer under 复审回答 before its task counts as landed. Whether an answer is right is left to the pull request it names.
"""
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('plan_tests', ROOT / 'tests/test_plan_sections.py')
plans = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plans)
reader = plans.reader
PAGE = 'docs/wiki/sdd-roadmap.md'
ASKED_SINCE = '718e3a3'  # the last merge before T-75, which first asked the review for an answer to each criterion
NEEDED = {  # by the letter of a table's rows, the columns the readers look up by name
    'R': {'requirement': reader.PLAN_REQUIREMENTS_NAMES, 'acceptance': reader.PLAN_COLUMNS['acceptance']},
    'S': {'requirement': reader.PLAN_TRACE_COLUMNS['requirement'], 'scenario': reader.PLAN_TRACE_COLUMNS['scenario']},
    'T': {'requirements': reader.PLAN_REQUIREMENTS_NAMES, 'state': reader.PLAN_COLUMNS['state'],
          **{name: reader.PLAN_TRACE_COLUMNS[kind] for kind, name in reader.PLAN_TRACE_NAMES.items()}},
    'F': {'ID': {'id', '编号'}, **reader.PLAN_FEEDBACK_COLUMNS}}
KINDS = [reader.PLAN_REQUIREMENTS_NAMES, *reader.PLAN_COLUMNS.values(), *reader.PLAN_TRACE_COLUMNS.values(),
         *reader.PLAN_FEEDBACK_COLUMNS.values()]  # names of one column
FIRST_CHECK = re.compile(r'(?:[^\s,:]|::)+(?:, (?:written first|先写)|'
                         r': failed at ([0-9a-f]{7,40})(?:, passed at ([0-9a-f]{7,40}))?)?')


def columns(header):
    """A table's column names as `check` matches them: without a note in brackets, in lower case."""
    return [reader.plan_without_notes(name).strip().lower() for name in header]


def rows_of(plan, letters):
    """The plan's rows whose ID starts with one of the letters, as [(ID, {column: text})], without the cells the plan
    reader leaves unread."""
    tables, _, _ = reader.plan_block(plan, PAGE, ROOT)
    found = []
    for header, rows in tables:
        for cells in rows:
            name = (cells[0] or '').strip()
            if re.fullmatch(f'[{letters}]-[0-9]+', name):
                found.append((name, {column: text.strip() for column, text in zip(columns(header), cells) if text is not None}))
    return found


def cell(row, names):
    return next((row[name] for name in row if name in names), '')


outside = reader.plan_outside_examples  # the text with every example, which stands between 「 and 」, blanked out


def requirement(row):
    return cell(row, reader.PLAN_REQUIREMENTS_NAMES)


def scenario(row):
    return cell(row, reader.PLAN_TRACE_COLUMNS['scenario'])


bare = reader.plan_bare  # what a text says: white space and the marks of an example are no part of it


def said(name, row):
    """What a requirement or scenario row says: its requirement, and its acceptance or its case. Other columns say no more."""
    return bare(requirement(row)), bare(cell(row, reader.PLAN_COLUMNS['acceptance']) if name.startswith('R') else scenario(row))


def written_before(now, early):
    """Of the requirements and scenarios of a plan, {ID: row}: the IDs of those an earlier plan, [(ID, row)], already held in
    the same words and, for a scenario, of the same requirement, under this number or another, as a merge may renumber them;
    and the numbers of its other rows, whose words changed since or which are gone. `check` pairs them the same way
    (reader.plan_written_before)."""
    rows, then = {}, {}
    for letter in 'RS':
        rows[letter] = {name: said(name, row) for name, row in now.items() if name[0] == letter}
        then[letter] = [(name, said(name, row)) for name, row in early if name[0] == letter]
    return reader.plan_written_before(rows['R'], rows['S'], then['R'], then['S'])


def written_since(rows, early):
    """The feedback rows that those of an earlier plan need not account for, by what the cells read then say. A row that
    was only moved, or given another number, was not written since: one earlier row stands for one row of now, and as
    many are paired as can be. A row is left out only if every such pairing needs it, so the order of the rows decides
    nothing."""
    read = [{kind: bare(cell(old, words)) for kind, words in reader.PLAN_FEEDBACK_COLUMNS.items() if words & set(old)} for old in early]
    fits = [[at for at, row in enumerate(rows)
             if all(bare(cell(row, reader.PLAN_FEEDBACK_COLUMNS[kind])) == text for kind, text in then.items())] if then else []
            for then in read]

    def paired(without=None):
        stands = {}  # the row of now each earlier row stands for, an earlier row giving way to another that has no other

        def pair(then, tried):
            for at in fits[then]:
                if at != without and at not in tried:
                    tried.add(at)
                    if at not in stands or pair(stands[at], tried):
                        stands[at] = then
                        return True
            return False

        for then in range(len(fits)):
            pair(then, set())
        return stands

    most = paired()
    return [row for at, row in enumerate(rows) if len(paired(at)) == len(most)]


ids = reader.plan_named  # the IDs `check` reads in a cell; a range such as S-1 到 S-3 names only its two ends


def state(row):
    found = reader.PLAN_STATE.match(cell(row, reader.PLAN_COLUMNS['state']).lower())
    return reader.PLAN_STATES[found.group(1)] if found else None


def landed(plan):
    return {name for name, row in rows_of(plan, 'T') if state(row) in reader.PLAN_LANDED}


def hidden_gaps(plan):
    """What hides a row or a cell from the readers below: a cell outside the plan subset, which the plan reader leaves
    unread; one column under two names, or not there; a row whose ID is not written as S-1 in a table the readers look
    things up in; and one ID on two rows, as when two branches each add a T-9."""
    tables, _, outside_subset = reader.plan_block(plan, PAGE, ROOT)
    if outside_subset:
        return outside_subset
    everywhere = [name for name, row in rows_of(plan, 'A-Z') if name[0] in 'RST' or '谁查' in row]
    gaps = [f'{name} is written twice' for name in everywhere if everywhere.count(name) > 1]
    for header, rows in tables:
        names, known = columns(header), [cells[0].strip() for cells in rows]
        feedback = {'F'} if reader.PLAN_FEEDBACK_COLUMNS['feedback'] & set(names) else set()  # whatever its rows are numbered with
        looked_up = '谁查' in names or any(all(words & set(names) for words in NEEDED[kind].values()) for kind in 'RST')
        looked_up = looked_up or names[0] in ('id', '编号') or any(re.fullmatch('[A-Z]-[0-9]+', name) for name in known)
        if looked_up or feedback:
            gaps += [f'a table names its {header[at].strip()} column twice' for at, name in enumerate(names)
                     if any(name == other or any({name, other} <= words for words in KINDS) for other in names[:at])]
        for kind in sorted(feedback.union(name[0] for name in known if re.fullmatch('[RSTF]-[0-9]+', name))):
            gaps += [f'a table of {kind}-n rows has no {name} column' for name, words in NEEDED[kind].items() if not words & set(names)]
        if looked_up:
            gaps += [f'{name!r} is not an ID such as S-1' for name in known if not re.fullmatch('[A-Z]-[1-9][0-9]*', name)]
            gaps += [f'{name} is written twice' for name in known if known.count(name) > 1]
    return list(dict.fromkeys(gaps))


def acceptance_gaps(plan, root):
    """A-1: an acceptance is one or more WHEN … THEN … clauses, each with one trigger and one result. `check` reads the
    clauses the same way (reader.plan_acceptance_clauses) and also takes WHEN … THE … SHALL …, which this plan does not write."""
    gaps = []
    for name, row in rows_of(plan, 'R'):
        written = cell(row, reader.PLAN_COLUMNS['acceptance'])
        if not reader.plan_has_content(written):
            continue  # reported by trace_gaps
        gaps += [f'{name} has an acceptance that is not WHEN … THEN …: {clause}'
                 for clause, kind in reader.plan_acceptance_clauses(written) if kind != 'then']
    return gaps


def placeholder_gaps(plan, root):
    """A-2: no TBD, TBA, TODO, 待定, 待补 or … left in any cell of a row with an ID, unless it is shown as an example."""
    return [f'{name} holds a placeholder: {found}' for name, row in rows_of(plan, 'A-Z')
            for text in row.values() for found in placeholders(text)]


def placeholders(text):
    """The marks in a cell's text that stand for an answer still to come, outside its examples and in their order
    (reader.plan_placeholders). An ellipsis that touches other text counts here too, which `check` leaves out: in this plan
    nothing is shortened with one."""
    return [mark for mark, _ in reader.plan_placeholders(text)]


def unserved_gaps(plan, root):
    """A-3 and B-4: every requirement and scenario is named by a task that is not dropped, unless it was dropped itself or
    the scenario's requirement was, and a task names no requirement the plan lacks."""
    tasks, known = rows_of(plan, 'T'), {name for name, _ in rows_of(plan, 'R')}
    dropped = {name for name, row in rows_of(plan, 'RS') if state(row) == 'dropped'}
    named = {name for _, row in tasks if state(row) != 'dropped'
             for name in ids('R', requirement(row)) + ids('S', scenario(row))}
    gaps = [f'{name} is named by no task' for name, row in rows_of(plan, 'RS')
            if name not in named and not dropped & {name, requirement(row)}]
    for name, row in tasks:
        lost = [other for other in ids('R', requirement(row)) if other not in known]
        if lost != ids('R', requirement(row)):  # a task that names none of the plan's is reported by trace_gaps
            gaps += [f'{name} names {other}, which this plan lacks' for other in lost]
    return gaps


def case_gaps(plan, root):
    """B-1: apart from examples, a scenario writes 假如, 当 and 那么 once each, in that order; one in English writes when once,
    as its then may also mean afterwards. The 当 of a word such as 当天 counts too: it cannot be told from a second trigger
    here, so the word has to go."""
    gaps = []
    for name, row in rows_of(plan, 'S'):
        if not reader.PLAN_SCENARIO.fullmatch(scenario(row)):
            continue  # reported by trace_gaps
        wrong = reader.plan_case_gap(name, scenario(row), ('when', '假如', '当', '那么'))  # `check` does not count 当
        if wrong:
            gaps.append(wrong)
        elif not reader.PLAN_SCENARIO.fullmatch(outside(scenario(row))):
            gaps.append(f'{name} is not one Given … when … then … case outside 「」')
    return gaps


def number_gaps(plan, root):
    """B-2, for this repository only: a scenario has a number before and after its last 那么."""
    cases = {name for name, row in rows_of(plan, 'S') if reader.PLAN_SCENARIO.fullmatch(scenario(row))}  # or trace_gaps reports it
    return [f'{name} has no number before or after its last then' for name in plans.scenarios_without_numbers(plan, PAGE)
            if name in cases]


def trace_gaps(plan, root):
    """A-3, B-1, C-1, C-2, D-1 and D-3 as far as `check` reads them (reader.plan_check and plan_trace)."""
    tables, diagrams, found = reader.plan_block(plan, PAGE, ROOT)
    return reader.plan_check(tables, diagrams, found)[2] + reader.plan_trace(tables)['missing']


def record_gaps(plan, root):
    """C-2: a first check is a name, alone, with 先写, or with where it failed and passed. Any other record is listed
    here, since revision_gaps passes it over, unless trace_gaps already says what is wrong with it."""
    checks = [(name, cell(row, reader.PLAN_TRACE_COLUMNS['first check'])) for name, row in rows_of(plan, 'T')]
    told = {gap.split(' ')[0] for gap in trace_gaps(plan, root) if 'first check' in gap}
    return [f'{name} has a first check whose record is not read: {check}' for name, check in checks
            if check and not FIRST_CHECK.fullmatch(check) and name not in told]


def decided(row):
    """(the task a feedback row names, what it does, the requirements and scenarios it does that to)."""
    found = reader.PLAN_FEEDBACK.fullmatch(cell(row, reader.PLAN_FEEDBACK_COLUMNS['feedback']))
    does, to = found.groups() if found else (None, None)
    return cell(row, reader.PLAN_FEEDBACK_COLUMNS['task']), (does or '').lower(), ids('[RS]', to or '')


NOTIFIED = 'T-[0-9]+（(?:已改|不用改)）'
NOTICE = f'通知 {NOTIFIED}(?:、{NOTIFIED})*'
IMPACT = re.compile(f'留在任务|{NOTICE}|返回项目 [RDT]-[0-9]+(?:、[RDT]-[0-9]+)*(?:；{NOTICE})?')


def impact_gaps(plan, root):
    """R-25: in a feedback table with a column 影响 each row stays with its task, notifies tasks, or returns to the
    project, which a loosened acceptance always does. Whether the impact is right is left to the review."""
    known, gaps = {name for name, _ in rows_of(plan, 'RDT')}, []
    for name, row in rows_of(plan, 'F'):
        if '影响' not in row:
            continue
        impact = row['影响']
        lacking = [item for item in ids('[RDT]', impact) if item not in known]
        if not IMPACT.fullmatch(impact):
            gaps.append(f'{name} has an impact that is none of 留在任务, 通知 and 返回项目 as R-25 writes them: {impact or "nothing"}')
        elif lacking:
            gaps.append(f'{name} has an impact on {", ".join(lacking)}, which this plan lacks')
        elif decided(row)[1] in ('loosen', '放宽') and not impact.startswith('返回项目'):
            gaps.append(f'{name} loosens, so its impact is 返回项目')
    return gaps


def revision_gaps(plan, root):
    """C-2 and D-2, from the Git history under root: both revisions are in it, the failure comes first, and the plan at the
    failure already held the task's requirements and scenarios as they read now, under any number. A scenario may come later where the task's
    own feedback adds it (补充), and a text may change where a feedback row written or changed since then names it. Whether
    a scenario added later was reworded, or one was deleted, is left to the review."""
    found = [(name, row, FIRST_CHECK.fullmatch(cell(row, reader.PLAN_TRACE_COLUMNS['first check']))) for name, row in rows_of(plan, 'T')]
    tasks = [(name, row, *match.groups()) for name, row, match in found if match and match.group(1)]
    history = git(root, 'rev-list', 'HEAD').stdout.decode().split()
    fed, now, gaps = [told for _, told in rows_of(plan, 'F')], dict(rows_of(plan, 'RS')), []
    for name, row, failed, passed in tasks:
        commits = {revision: [commit for commit in history if commit.startswith(revision)]
                   for revision in (failed, passed) if revision}
        lacking = [revision for revision, matching in commits.items() if len(matching) != 1]
        gaps += [f'{name} names {revision}, which is not in this history' for revision in lacking]
        if passed and not lacking and (commits[failed] == commits[passed] or
                                       git(root, 'merge-base', '--is-ancestor', *commits[failed], *commits[passed]).returncode):
            gaps.append(f'{name} fails at {failed}, which is not before {passed}')
        if failed in lacking:
            continue
        early = plan_at(root, *commits[failed])
        same, reworded = written_before(now, rows_of(early, 'RS'))
        added = {item for task, does, to in map(decided, fed) if task == name and does in ('add', '补充') for item in to}
        new = written_since(fed, [told for _, told in rows_of(early, 'F')])
        since = {item for told in new for item in decided(told)[2]}
        for item in ids('R', requirement(row)) + ids('S', scenario(row)):
            if item not in now or item in same:  # trace_gaps and unserved_gaps list what this plan lacks
                continue
            if item in reworded:
                if item not in since:
                    gaps.append(f'{name} names {item}, whose text changed after {failed} and no feedback row since then names it')
            elif item.startswith('R'):
                gaps.append(f'{name} names {item}, which the plan at {failed} lacks')
            elif item not in added:
                gaps.append(f'{name} names {item}, which the plan at {failed} lacks and no feedback row of its own adds')
    return gaps


READERS = {'A-1': (acceptance_gaps,), 'A-2': (placeholder_gaps,), 'A-3': (unserved_gaps, trace_gaps),
           'B-1': (case_gaps, trace_gaps), 'B-2': (number_gaps,), 'B-4': (unserved_gaps,), 'C-1': (trace_gaps,),
           'C-2': (trace_gaps, record_gaps, revision_gaps), 'D-1': (trace_gaps,), 'D-2': (revision_gaps,),
           'D-3': (trace_gaps, impact_gaps)}


def has_history(root):
    """Whether root is a Git checkout whose whole history is here; a copy without .git or a shallow clone is not."""
    if not (root / '.git').exists():
        return False
    return git(root, 'rev-parse', '--is-shallow-repository').stdout.strip() == b'false'


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60,
                          env=plans.wiki.git_environment())


def plan_at(root, revision):
    """The plan as a revision had it; empty where it had no such page, or none with one pair of plan markers."""
    try:
        return plans.the_plan(git(root, 'show', f'{revision}:{PAGE}').stdout.decode('utf-8'))
    except AssertionError:
        return ''


def machine_gaps(plan, root):
    """(what the machine finds missing, what it could not look at). What a hidden row or cell lacks cannot be told, so those
    are listed alone until they are put right."""
    hidden = hidden_gaps(plan)
    if hidden:
        return hidden, []
    readers = dict.fromkeys(reader for named in READERS.values() for reader in named)
    unread = []
    if root is None or not has_history(root):
        del readers[revision_gaps]
        unread.append('the Git history is not here, so no revision was looked up (C-2, D-2)')
    return list(dict.fromkeys(gap for reader in readers for gap in reader(plan, root))), unread


def criteria(plan):
    """[(criterion, who judges it)], the rows of the table with a 谁查 column; every row, so a repeated ID hides none."""
    return [(name, row['谁查']) for name, row in rows_of(plan, 'A-Z') if '谁查' in row]


def criteria_gaps(plan):
    """Criteria nobody judges: 谁查 names neither 机器 nor 复审, or it names 机器 and nothing here reads it."""
    gaps = []
    for name, judge in criteria(plan):
        if '机器' not in judge and '复审' not in judge:
            gaps.append(f'{name} names neither 机器 nor 复审 under 谁查')
        elif '机器' in judge and name not in READERS:
            gaps.append(f'{name} is left to the machine, and nothing here reads it')
    return gaps


def untraced_gaps(plan, before=()):
    """Tasks that landed, apart from those that had before, with none of the cells that trace a task. Only a row older
    than those columns may lack them, and only until it lands."""
    untraced = reader.plan_trace(reader.plan_block(plan, PAGE, ROOT)[0])['untraced']
    return [f'{name} is in source without scenarios, a first check and a stage and gate'
            for name in sorted(landed(plan).difference(before)) if name in untraced]


def answer_gaps(plan, before=()):
    """What the table of review answers (复审回答) lacks: a column for each criterion the review judges and for no other, a
    row for each task that landed, apart from those that had before, and in a landed task's row 过, or 不适用 with a reason."""
    tables, _, _ = reader.plan_block(plan, PAGE, ROOT)
    found = [([name.strip() for name in header], rows) for header, rows in tables]
    found = [(names, rows) for names, rows in found if {'任务', '复审'} <= set(names)]
    if len(found) != 1:
        return [f'{len(found)} tables of review answers, not one']
    names, rows = found[0]
    asked = [name for name, judge in criteria(plan) if '复审' in judge]
    gaps = [f'the review answers have no column for {name}' for name in asked if name not in names]
    gaps += [f'the review answers have a column for {name}, which the review is not asked' for name in names
             if re.fullmatch('[A-Z]-[0-9]+', name) and name not in asked]
    tasks, done, answered = {name for name, _ in rows_of(plan, 'T')}, landed(plan), set()
    for cells in rows:
        row = dict(zip(names, ((text or '').strip() for text in cells)))
        number, task = row[names[0]], row['任务']
        if task not in tasks:
            gaps.append(f'{number} names {task}, which this plan lacks')
        if task in answered:
            gaps.append(f'{task} is answered twice')
        answered.add(task)
        if not re.search('#[0-9]', row['复审']):
            gaps.append(f'{number} names no pull request such as #1')
        for name in asked if task in done else ():  # until it lands, an answer may be missing or 不过
            answer = row.get(name, '过')  # a column that is not there was reported above
            if answer == '不过':
                gaps.append(f'{task} does not pass {name}')
            elif answer != '过' and not re.fullmatch('不适用：.+', answer):
                gaps.append(f'{task} has no answer for {name}')
    return gaps + [f'{name} has no review answers' for name in sorted(done.difference(before, answered))]


class ThisPlan(unittest.TestCase):
    def test_this_plan_meets_the_sbts_criteria(self):
        """S-16: nothing the machine judges is missing, and the review answered each of its criteria."""
        plan = plans.the_plan((ROOT / PAGE).read_text(encoding='utf-8'))
        self.assertEqual(hidden_gaps(plan), [])  # every row and cell can be read
        self.assertEqual([name for name, row in rows_of(plan, 'F') if '影响' not in row], [])  # R-25: here the column is there
        self.assertLessEqual(set(READERS), {name for name, _ in criteria(plan)})
        missing, unread = machine_gaps(plan, ROOT)
        before = landed(plan if unread else plan_at(ROOT, ASKED_SINCE))  # without history nobody can tell
        self.assertEqual(criteria_gaps(plan) + missing + untraced_gaps(plan, before) + answer_gaps(plan, before), [])
        if unread:
            self.assertNotIn('CI', os.environ, unread)  # CI fetches the whole history
            self.skipTest('; '.join(unread) + '; no landed task was asked for its trace and answers')

    def test_check_lists_no_gap_in_this_plan(self):
        """S-210: `check` lists no gap in this plan and, with the whole history here, leaves nothing unlooked at."""
        found = reader.plan_sections(ROOT, {'routes': [{'docs': [PAGE]}]})['plans']
        self.assertEqual([(plan['page'], plan['problems'], plan['gaps']) for plan in found], [(PAGE, [], [])])
        if has_history(ROOT):
            self.assertNotIn('unchecked', found[0])
        else:
            self.assertNotIn('CI', os.environ)  # CI fetches the whole history
            self.assertEqual(len(found[0]['unchecked']), 1, found[0])
            self.assertTrue(found[0]['unchecked'][0].startswith('the revisions the first checks record were not looked up: '))


def sample():
    """The guide's sample plan between its markers, and the feedback table that closes it."""
    guide = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
    found = re.search(r'\n(`{3,})markdown\n<!-- pws:plan -->\n([\s\S]*?)(\n\| ID \| Task \| Finding \|[\s\S]*?)<!-- /pws:plan -->\n\1\n', guide)
    return found.group(2), found.group(3)


NO_CHANGE, TIGHTENED = '| nothing to change | 不反哺 | |', '| the amount was wrong | 收紧 S-1 | |'
FEEDBACK = f'''
| ID | 任务 | 验证中发现 | 反哺 | 使用者 |
|---|---|---|---|---|
| F-1 | T-1 {NO_CHANGE}
'''
CRITERIA = '''
| 编号 | 步骤 | 标准 | 谁查 |
|---|---|---|---|
| A-1 | Spec | acceptance in its form | 机器查形态；复审看结果 |
| A-4 | Spec | what must not happen | 复审 |
| B-4 | BDD | a task for each scenario | 机器 |
'''
ANSWERS = '''
| ID | 任务 | 复审 | A-1 | A-4 |
|---|---|---|---|---|
| V-1 | T-1 | [#1](https://example.invalid/pull/1) | 过 | 不适用：nothing unwanted can happen |
'''


OTHER_NAMES = {'Requirement': '需求', 'Acceptance': '验收', 'Scenario': '场景', 'Requirements': '关联需求', 'Scenarios': '场景',
               'First check': '先写的检查', 'Stage and gate': '阶段和门', 'State': '状态', 'Evidence': '证据',
               '验证中发现': 'Finding', '反哺': 'Feedback', '使用者': 'User', 'Finding': '验证中发现', 'Feedback': '反哺', 'User': '使用者'}


def turned_round(plan):
    """The same plan with its tables, the rows of each and the columns after the first in the opposite order, and its
    columns under their other names, with a note in brackets."""
    blocks = plan.strip('\n').split('\n\n')
    for at, block in enumerate(blocks):
        if block.startswith('|'):
            first, *names = [name.strip() for name in block.split('\n')[0].strip('|').split('|')]
            names = [f'{OTHER_NAMES[name]}（旧名 {name}）' if name in OTHER_NAMES else name for name in names]
            rows = [row[1:-1].split('|') for row in block.split('\n')[2:]]
            lines = [[first, *names], ['---'] * (len(names) + 1), *reversed(rows)]
            blocks[at] = '\n'.join('|' + '|'.join([cells[0], *reversed(cells[1:])]) + '|' for cells in lines)
    return '\n\n'.join(reversed(blocks)) + '\n'


class Gaps(unittest.TestCase):
    """Each gap is caught once, on the guide's sample plan (references/page-status.md) with this repository's tables."""

    def setUp(self):
        plan, self.own = sample()
        self.plan = plan + FEEDBACK + CRITERIA + ANSWERS

    def changed(self, *pairs):
        plan = self.plan
        for old, new in pairs:
            self.assertEqual(plan.count(old), 1, old)
            plan = plan.replace(old, new)
        return plan

    def test_the_sample_has_no_gap(self):
        told = self.plan.replace(FEEDBACK, self.own)  # the guide's own feedback table, in English
        for plan in (self.plan, turned_round(self.plan), told, turned_round(told)):
            self.assertEqual(machine_gaps(plan, None)[0], [])
            self.assertEqual(criteria_gaps(plan), [])
            self.assertEqual(answer_gaps(plan), [])

    def test_this_plan_writes_its_acceptances_with_then(self):
        """S-211: WHEN … THE … SHALL …, which `check` takes for an acceptance, is listed here: this plan writes THEN."""
        acceptance = 'WHEN the page reloads THEN the total shown equals the saved total'
        plan = self.changed((acceptance, 'WHEN a THE SYSTEM SHALL b'))
        self.assertEqual(machine_gaps(plan, None)[0], ['R-1 has an acceptance that is not WHEN … THEN …: WHEN a THE SYSTEM SHALL b'])
        self.assertEqual(reader.plan_row_gaps(reader.plan_gap_rows(reader.plan_block(plan, PAGE, ROOT)[0]))[0], [])

    def test_a_gap_in_what_the_machine_judges_is_listed_once(self):
        acceptance = 'WHEN the page reloads THEN the total shown equals the saved total'
        last = '| S-2 | R-1 | Given the order was saved here at 42.00'
        for old, new, gap in (
                (acceptance, 'The total is right', 'R-1 has an acceptance that is not WHEN … THEN …: The total is right'),
                (acceptance, '「WHEN it reloads THEN it shows」',
                 'R-1 has an acceptance that is not WHEN … THEN …: 「WHEN it reloads THEN it shows」'),
                (acceptance, 'The total is right. ' + acceptance,
                 'R-1 has an acceptance that is not WHEN … THEN …: The total is right.'),
                (acceptance, acceptance + '；WHEN it is empty', 'R-1 has an acceptance that is not WHEN … THEN …: WHEN it is empty'),
                (acceptance, acceptance + ' THEN it is bold',
                 f'R-1 has an acceptance that is not WHEN … THEN …: {acceptance} THEN it is bold'),
                (acceptance, 'WHEN the page reloads THEN；', 'R-1 has an acceptance that is not WHEN … THEN …: WHEN the page reloads THEN'),
                (acceptance, 'WHENEVER the page reloads THEN it shows',
                 'R-1 has an acceptance that is not WHEN … THEN …: WHENEVER the page reloads THEN it shows'),
                (acceptance, 'WHEN 「42.00」 shows THEN it is bold；WHEN it is empty',
                 'R-1 has an acceptance that is not WHEN … THEN …: WHEN it is empty'),
                (acceptance, 'WHEN the page reloads THEN TBD', 'R-1 holds a placeholder: TBD'),
                (acceptance, '', 'R-1 has no acceptance criteria'),  # S-122
                ('| Given a saved order of three items totalling 42.00 when the page reloads then the total shows 42.00 |',
                 '| |', 'S-1 is not one Given … when … then … case'),
                ('| R-1 | S-2 |', '| R-9 | S-2 |', 'T-2 names no requirement of this plan'),
                ('| R-1 | S-2 |', '| R-1、R-9 | S-2 |', 'T-2 names R-9, which this plan lacks'),
                ('| Totals are read back from storage |', '| 待定 |', 'T-1 holds a placeholder: 待定'),
                ('| nothing to change |', '| 待补 |', 'F-1 holds a placeholder: 待补'),
                ('不适用：nothing unwanted can happen', '不适用：TBD', 'V-1 holds a placeholder: TBD'),
                (last, '| S-3 | R-1 | Given 1 order when it is saved then 1 total shows |\n' + last, 'S-3 is named by no task'),
                (' when this page reloads', ' when this page reloads and when it is idle',
                 'S-2 writes when 2 times outside 「」, not once'),
                ('two-tab trial | proposed |', 'two-tab trial | dropped |', 'S-2 is named by no task'),
                ('then the total shows 42.00 |', 'then the total shows |', 'S-1 has no number before or after its last then'),
                ('| current stage; gate: tests and review |', '| |', 'T-1 has no stage and gate'),
                ('| F-1 | T-1 |', '| F-1 | T-2 |', 'T-1 has no feedback decision')):
            with self.subTest(gap=gap):
                plan = self.changed((old, new))
                self.assertEqual(machine_gaps(plan, None)[0], [gap])
                self.assertEqual(machine_gaps(turned_round(plan), None)[0], [gap])  # S-135

    def test_feedback_rows_state_their_impact(self):
        """S-71 to S-74, S-655 and S-656: a feedback table with the column 影响 says one of three things in each row."""
        def gaps(impact, feedback='不反哺', user=''):
            row = f'| F-1 | T-1 | nothing to change | {feedback} | {impact} | {user} |'
            plan = self.changed(('| 反哺 | 使用者 |\n|---|', '| 反哺 | 影响 | 使用者 |\n|---|---|'), (f'| F-1 | T-1 {NO_CHANGE}', row))
            found = machine_gaps(plan, None)[0]
            self.assertEqual(machine_gaps(turned_round(plan), None)[0], found)
            return found

        wrong = 'F-1 has an impact that is none of 留在任务, 通知 and 返回项目 as R-25 writes them: '
        for impact in ('以后再看', '通知 T-2', '通知', '通知 T-2（以后改）', '通知 T-2（已改），T-1（不用改）', '通知 R-1（已改）', '留在任务；通知 T-2（已改）',
                       '返回项目', '返回项目 S-1', '返回项目 R-1；留在任务', '返回项目 R-1（已改）', '',
                       '通知 T-2(已改)', '通知 T-1（不用改）,T-2（已改）', '通知 T-2（已改）；通知 T-1（不用改）', '通知T-2（已改）', '通知 T-2（已改）。',
                       '通知 D-1（已改）', '返回项目 R-1，T-2', '返回项目 R-1、S-1', '返回项目 R-1;通知 T-2（已改）'):
            with self.subTest(impact=impact):
                self.assertEqual(gaps(impact), [wrong + (impact or 'nothing')])
        for impact, lacking in (('通知 T-99（不用改）', 'T-99'), ('通知 T-2（已改）、T-99（不用改）', 'T-99'), ('返回项目 D-99', 'D-99'),
                                ('返回项目 R-1；通知 T-98（已改）', 'T-98'), ('返回项目 R-9、T-99', 'R-9, T-99')):
            with self.subTest(impact=impact):
                self.assertEqual(gaps(impact), [f'F-1 has an impact on {lacking}, which this plan lacks'])
        for impact in ('留在任务', '通知 T-2（已改）', '通知 T-1（不用改）、T-2（已改）', '返回项目 R-1', '返回项目 R-1、T-2；通知 T-2（已改）'):
            with self.subTest(impact=impact):
                self.assertEqual(gaps(impact), [])
        for impact, loosens in (('留在任务', '放宽 R-1'), ('通知 T-2（已改）', '放宽 S-1'), ('留在任务', 'loosen R-1')):
            with self.subTest(loosened=impact):
                self.assertEqual(gaps(impact, loosens, '2026-01-31 同意'), ['F-1 loosens, so its impact is 返回项目'])
        self.assertEqual(gaps('返回项目 R-1', '放宽 R-1', '2026-01-31 同意'), [])

    def test_each_row_of_a_table_states_its_impact(self):
        """S-655, and that a wrong row hides no other."""
        def gaps(*impacts):
            rows = '\n'.join(f'| F-{number} | T-1 {NO_CHANGE}'.replace('不反哺 |', f'不反哺 | {impact} |')
                             for number, impact in enumerate(impacts, 1))
            return machine_gaps(self.changed(('| 反哺 | 使用者 |\n|---|', '| 反哺 | 影响 | 使用者 |\n|---|---|'),
                                             (f'| F-1 | T-1 {NO_CHANGE}', rows)), None)[0]

        self.assertEqual(gaps('留在任务', '通知 T-2（已改）', '返回项目 R-1；通知 T-2（不用改）'), [])
        self.assertEqual([gap.split(' ')[0] for gap in gaps('以后再看', '留在任务', '通知 T-99（已改）')], ['F-1', 'F-3'])

    def test_a_requirement_no_task_serves_is_listed(self):
        """S-134: a requirement that was dropped needs no task, nor do its scenarios."""
        header, end = '| ID | Requirement | Acceptance |', 'equals the saved total |'
        second = '\n| R-2 | An order can be printed | WHEN the user prints THEN one page comes out |'
        last = '| S-2 | R-1 | Given the order was saved here at 42.00'
        printed = '| S-3 | R-2 | Given 1 order when the user prints then 1 page comes out |\n' + last
        for written, gaps in (('accepted', ['R-2 is named by no task', 'S-3 is named by no task']), ('dropped', [])):
            with self.subTest(state=written):
                plan = self.changed((header + '\n|', header + ' State |\n|---|'), (end, f'{end} accepted |{second} {written} |'),
                                    (last, printed))
                self.assertEqual(machine_gaps(plan, None)[0], gaps)
        header, first, second = '| ID | Requirement | Scenario |', 'then the total shows 42.00 |', 'then the total shows 50.00 |'
        for written, gaps in (('accepted', ['S-2 is named by no task']), ('dropped', [])):  # its own state counts as well
            with self.subTest(scenario=written):
                plan = self.changed((header + '\n|', header + ' State |\n|---|'), (first, first + ' accepted |'),
                                    (second, f'{second} {written} |'), ('| R-1 | S-2 |', '| R-1 | S-1 |'))
                self.assertEqual(machine_gaps(plan, None)[0], gaps)

    def test_a_note_within_a_note_is_no_part_of_a_column_name(self):
        """The readers here take a column's name as `check` does."""
        self.assertEqual(columns(['Feedback (decision (see guide))', '反哺（无（或补充））', 'Task (it)']), ['feedback', '反哺', 'task'])
        self.assertEqual(columns(['State (a']), [reader.plan_without_notes('State (a').lower()])

    def test_a_cell_still_to_fill_is_listed(self):
        """S-110 and S-111: each mark that stands for an answer, and no word that only holds one, as mastodon holds todo."""
        for mark in ('TBD', 'tbd', 'TBA', 'TODO', '待定', '待补', '…', '...'):
            with self.subTest(mark=mark):
                plan = self.changed(('gate: tests and review |', f'gate: {mark} |'))
                self.assertEqual(machine_gaps(plan, None)[0], [f'T-1 holds a placeholder: {mark}'])
        for text in ('Totals are read back by a mastodon', '等待补丁发布', '等待定稿'):  # S-144
            with self.subTest(text=text):
                plan = self.changed(('| Totals are read back from storage |', f'| {text} |'))
                self.assertEqual(machine_gaps(plan, None)[0], [])
        for name in ('`test_a_tbd_cell_is_listed`', '`tests/test_todo_marks.py`', '`tests/todo.py`', '`tbd_cells`', '`test_cell_tbd`',  # S-151
                     '`tests/todo2.py`', '`tests/TODO.PY`', '`test2todo`', 'tests/todo2.py', 'tests/TODO.PY', 'test2todo', '`todo-list.md`',  # S-181
                     '`tests/todo/test_x.py`', 'tests/todo/x.py', '`tests/.../test_x.py`', 'todo-list.md', '`v2/TBD`', 'todo.md'):
            with self.subTest(name=name):
                self.assertEqual(machine_gaps(self.changed(('`test_newer_total_wins`', name)), None)[0], [])
        for text in ('TBD.', 'TBD, after 2 trials', 'later: todo', '(TBA)', '`TBD`', '`tests and TBD`', '2026-12-TBD', '`2026-12-TBD`', '2026/TBD',
                     'tests ...', 'tests...', '`...`', 'TBD.2', '-TBD-'):
            with self.subTest(text=text):
                self.assertEqual(len(machine_gaps(self.changed(('gate: tests and review |', f'gate: {text} |')), None)[0]), 1)
        self.assertEqual(machine_gaps(self.changed(('gate: tests and review |', 'gate: TBD/tba |')), None)[0],
                         ['T-1 holds a placeholder: TBD', 'T-1 holds a placeholder: tba'])
        # S-118: a quotation opens and closes in one cell, so what stands between two cells is no example
        plan = self.changed(('| Totals are read back from storage |', '| Totals are read back as 「 shows |'),
                            ('gate: tests and review |', 'gate: TBD 」 |'))
        self.assertEqual(machine_gaps(plan, None)[0], ['T-1 holds a placeholder: TBD'])
        for written in ('WHEN … THEN …', 'WHEN … THEN it shows', 'WHEN the page reloads THEN …'):
            with self.subTest(written=written):
                plan = self.changed(('WHEN the page reloads THEN the total shown equals the saved total', written))
                self.assertEqual(machine_gaps(plan, None)[0],
                                 [f'R-1 has an acceptance that is not WHEN … THEN …: {written}', 'R-1 holds a placeholder: …'])

    def test_a_cell_outside_the_plan_subset_is_reported_once(self):
        """S-117: the plan reader leaves such a cell unread and says so; no reader here takes it for an empty one."""
        for old, new in (('| WHEN the page reloads', '| *WHEN* the page reloads'), ('| Given a saved order', '| *Given* a saved order'),
                         ('| Totals are read', '| *Totals* are read'), ('| T-2 |', '| *T-2* |'), ('| R-1 | S-2 |', '| R-1 | *S-2* |'),
                         ('| nothing to change |', '| *nothing* to change |')):
            with self.subTest(new=new):
                found, unread = machine_gaps(self.changed((old, new)), None)
                self.assertEqual([re.sub('line [0-9]+', 'line n', gap) for gap in found], ['line n: an * (emphasis)'])
                self.assertEqual(unread, [])

    def test_what_stands_in_quotes_is_an_example(self):
        for old, new in (('Given the order was saved here at 42.00', 'Given the order was saved here as 「TBD」 at 42.00'),
                         ('equals the saved total |', 'equals the saved total, as 「WHEN it is empty」 shows |'),
                         ('| WHEN the page reloads', '| 「42.00」 WHEN the page reloads'),  # S-116
                         ('| WHEN the page reloads', '| 「42.00」，WHEN the page reloads'),  # S-145
                         ('equals the saved total |', 'equals the saved total；「42.00」。 |')):
            with self.subTest(new=new):
                self.assertEqual(machine_gaps(self.changed((old, new)), None)[0], [])

    def test_a_scenario_writes_each_word_of_its_case_once(self):
        """S-100, S-107 and S-108: a 当 inside another word counts too, since it cannot be told from a second trigger."""
        case = 'Given a saved order of three items totalling 42.00 when the page reloads then the total shows 42.00'
        for text, wrong in (
                ('假如已保存 42 元，当重载，那么显示 42 元', ''),
                ('假如备注写着「当」和 42 元，当重载，那么显示 42 元', ''),
                ('假如已保存 42 元，当重载；当再保存，那么显示 42 元', '当 2 times'),
                ('假如已保存 42 元，当重载或当再保存，那么显示 42 元', '当 2 times'),
                ('假如有 1 条记录，当成功读取；当成功写入，那么显示 2 条记录', '当 2 times'),
                ('假如当天已保存 42 元，当重载，那么显示 42 元', '当 2 times'),
                ('假如 1 个字段写着「当」，那么显示 1 个字段', '当 0 times'),
                ('假如已保存 42 元，假如开了 2 页，当重载，那么显示 42 元', '假如 2 times'),
                ('假如已保存 42 元，当重载，那么显示 42 元。当再保存，那么显示 43 元', '当 2 times and 那么 2 times'),
                ('Given 1 order and then 2 more when they reload then 3 totals show', ''),
                ('Given 1 order shown whenever it is open when it reloads then 1 total shows', '')):
            with self.subTest(text=text):
                self.assertEqual(machine_gaps(self.changed((case, text)), None)[0],
                                 [f'S-1 writes {wrong} outside 「」, not once'] if wrong else [])
        for text, where in (('假如 1 条写着「当」和「那么」，那么显示 1 条，当重载', ' outside 「」'), ('假如 1 条，那么显示 1 条', '')):
            with self.subTest(text=text):
                self.assertEqual(machine_gaps(self.changed((case, text)), None)[0],
                                 [f'S-1 is not one Given … when … then … case{where}'])

    def test_numbers_are_looked_for_as_check_reads_a_scenario(self):
        """S-101: under any name of the column, with Given, When and Then in any case, and by 那么 in a Chinese case."""
        case = 'Given a saved order of three items totalling 42.00 when the page reloads then the total shows 42.00'
        for name in ('Scenario', 'Scenarios (one case)', '场景'):
            for text, lacking in (('Given 1 order When it reloads Then it shows 42', False),
                                  ('Given 1 order When it reloads Then it shows the total', True),
                                  ('Given an order When it reloads Then it shows 42', True),
                                  ('假如 1 条验收写着 THEN 42，当读取，那么列出它', True),
                                  ('假如 1 条场景漏了 1 个词，当读取，那么列出 1 条缺「那么」', False),  # S-150
                                  ('假如一条场景写重了一个词，当读取，那么列出 1 条「那么」写了 2 次', True),
                                  ('假如 1 条场景写着「那么」，当读取，那么列出它', True),
                                  ('Given 1 order When it reloads Then it shows 42 and 「then」', False)):
                with self.subTest(name=name, text=text):
                    plan = self.changed(('| ID | Requirement | Scenario |', f'| ID | Requirement | {name} |'), (case, text))
                    self.assertEqual(machine_gaps(plan, None)[0],
                                     ['S-1 has no number before or after its last then'] if lacking else [])

    def test_a_first_check_record_that_cannot_be_read_is_listed(self):
        """S-102: it is neither taken for a check that has not run yet nor looked up."""
        written = '`test_newer_total_wins`, written first'
        for record in ('`test_newer_total_wins`', '`test_newer_total_wins`, 先写', '`test_newer_total_wins`: failed at deadbeef',
                       '`tests/test_orders.py::test_newer_total_wins`: failed at deadbeef'):
            with self.subTest(record=record):
                self.assertEqual(machine_gaps(self.changed((written, record)), None)[0], [])
        for record in (': failed at deadbeef; first run', ': failed at HEAD', ': failed at dead01', ': fails at deadbeef', ':deadbeef'):
            with self.subTest(record=record):
                self.assertEqual(machine_gaps(self.changed((written, f'`test_newer_total_wins`{record}')), None)[0],
                                 [f'T-2 has a first check whose record is not read: test_newer_total_wins{record}'])
        # S-139: where `check` already says what the record lacks, it is not listed again
        run, landed_gap = 'failed at a1b2c3d, passed at e4f5a6b', 'T-1 is in source without where its first check failed and passed'
        for record in (run.replace(',', ';'), run.replace(',', '，'), run + ' (CI)', 'failed at A1B2C3D, passed at E4F5A6B', 'passed at e4f5a6b'):
            with self.subTest(record=record):
                self.assertEqual(machine_gaps(self.changed((run, record)), None)[0], [landed_gap])
        self.assertEqual(machine_gaps(self.changed((written, 'a manual two-tab trial')), None)[0], ['T-2 does not name its first check'])
        self.assertEqual(machine_gaps(self.changed((written, f'`test_newer_total_wins`: {run}')), None)[0],
                         ['T-2 is proposed yet records where its first check passed'])
        plan = self.changed((written, '`test_newer_total_wins`: failed at HEAD'), ('| next stage; gate: tests, review and a two-tab trial |', '| |'))
        self.assertEqual(machine_gaps(plan, None)[0], [  # something else `check` says of the task does not stand for it
            'T-2 has no stage and gate', 'T-2 has a first check whose record is not read: test_newer_total_wins: failed at HEAD'])

    def test_an_id_that_two_rows_share_or_no_reader_knows_is_listed(self):
        """S-103: two branches each add a T-2, and the merged plan holds both."""
        task = next(line for line in self.plan.split('\n') if line.startswith('| T-2 |'))
        rule = '| A-4 | Spec | what must not happen | 复审 |'
        answer = ANSWERS.strip().split('\n')[-1]
        for old, new, gaps in (
                (task, task + '\n' + task.replace('newer', 'older'), ['T-2 is written twice']),
                (rule, rule + '\n' + rule, ['A-4 is written twice']),
                (answer, answer + '\n' + answer, ['V-1 is written twice']),
                ('| V-1 |', '| banana |', ["'banana' is not an ID such as S-1"]),
                ('| A-4 | Spec |', '| A-4b | Spec |', ["'A-4b' is not an ID such as S-1"]),
                ('| A-4 | Spec |', '| A-04 | Spec |', ["'A-04' is not an ID such as S-1"]),
                ('| R-1 | An order', '| | An order', ["'' is not an ID such as S-1"]),  # S-121
                ('| F-1 |', '| banana |', ["'banana' is not an ID such as S-1"]),
                ('| F-1 |', '| G-1 |', ['T-1 has no feedback decision']),
                ('| 编号 | 步骤 | 标准 | 谁查 |\n|---|---|---|---|\n| A-1 |',
                 '| 编号（旧） | 步骤 | 标准 | 谁查 |\n|---|---|---|---|\n| A1 |', ["'A1' is not an ID such as S-1"]),
                ('| 编号 | 步骤 | 标准 | 谁查 |\n|---|---|---|---|\n| A-1 |',
                 '| 标准编号 | 步骤 | 标准 | 谁查 |\n|---|---|---|---|\n| A1 |', ["'A1' is not an ID such as S-1"])):
            with self.subTest(new=new):
                self.assertEqual(machine_gaps(self.changed((old, new)), None)[0], gaps)
        plan = self.changed(('| ID | 任务 | 复审 |', '| 编号 | 任务 | 复审 |'), ('| V-1 |', '| banana |'))
        self.assertEqual(machine_gaps(plan, None)[0], ["'banana' is not an ID such as S-1"])
        # S-138: a table with the columns of requirements, scenarios, tasks or criteria, and no ID in any row
        for old, new, rows in (
                ('| ID | Requirement | Acceptance |', '| No. | Requirement | Acceptance |', {'| R-1 | An order': '1'}),
                ('| ID | Requirement | Scenario |', '| No. | Requirement | Scenario |', {'| S-1 | R-1 |': '1', '| S-2 | R-1 |': '2'}),
                ('| ID | Outcome |', '| No. | Outcome |', {'| T-1 | Totals': '1', '| T-2 | A newer': '2'}),
                ('| 编号 | 步骤 |', '| 序号 | 步骤 |', {'| A-1 | Spec': 'A1', '| A-4 | Spec': 'A4', '| B-4 | BDD': 'B4'})):
            with self.subTest(new=new):
                plan = self.changed((old, new), *((row, f'| {written}{row[5:]}') for row, written in rows.items()))
                self.assertEqual(machine_gaps(plan, None)[0], [f'{written!r} is not an ID such as S-1' for written in rows.values()])
        plan = self.changed(('| R-1 | S-2 |', '| R-1 | S-2b |'))
        self.assertEqual(machine_gaps(plan, None)[0], ['S-2 is named by no task', 'T-2 names no scenario'])
        header = next(line for line in self.plan.split('\n') if line.startswith('| ID | Outcome |'))
        second = f"{header}\n|{'---|' * (header.count('|') - 1)}\n{task}\n"
        self.assertEqual(machine_gaps(self.plan + '\n' + second, None)[0], ['T-2 is written twice'])
        self.assertEqual(machine_gaps(self.plan + CRITERIA, None)[0], ['A-1 is written twice', 'A-4 is written twice', 'B-4 is written twice'])
        table = self.plan.split('\n\n')[0]
        self.assertEqual(machine_gaps(f'{self.plan}\n{table}\n', None)[0], ['R-1 is written twice'])
        # in a table no reader looks things up in, an ID beside which another is not written as one
        decisions = '\n| 决定编号 | 决定 |\n|---|---|\n| D-1 | one page |\n| {} | two pages |\n'
        for written, gaps in (('D2', ["'D2' is not an ID such as S-1"]), ('D-2', [])):
            with self.subTest(written=written):
                self.assertEqual(machine_gaps(self.plan + decisions.format(written), None)[0], gaps)

    def test_a_column_named_twice_is_listed(self):
        """S-106 and S-109: the second would hide the first, whatever the first column is called."""
        for old, new, name in (('| 编号 | 步骤 | 标准 | 谁查 |', '| 编号 | 步骤 | 谁查 | 谁查 |', '谁查'),
                               ('| 编号 | 步骤 | 标准 | 谁查 |', '| 标准编号 | 步骤 | 谁查 | 谁查 |', '谁查'),
                               ('| 编号 | 步骤 | 标准 | 谁查 |', '| 编号 | 步骤 | 谁查 | 谁查（旧） |', '谁查（旧）'),
                               ('| 复审 | A-1 | A-4 |', '| 复审 | A-4 | A-4 |', 'A-4'),
                               ('| ID | Outcome |', '| ID | 场景 |', 'Scenarios'),  # S-133: two names of one column
                               ('| ID | Outcome |', '| ID | 先写的检查 |', 'First check'), ('| ID | Outcome |', '| ID | Reqs |', 'Requirements'),
                               ('| State | Evidence |', '| State | Status |', 'Status')):
            with self.subTest(new=new):
                self.assertEqual(machine_gaps(self.changed((old, new)), None)[0], [f'a table names its {name} column twice'])
        for names in ('| 步骤 | 耗时（改前） | 耗时（改后） |', '| step | | |'):  # S-143: a table nothing is looked up in
            with self.subTest(names=names):
                self.assertEqual(machine_gaps(f'{self.plan}\n{names}\n|---|---|---|\n| build | 2 | 1 |\n', None)[0], [])

    def test_a_table_without_a_column_it_needs_is_listed_alone(self):
        """S-120: what the column would hold cannot be told, so nothing is said about it."""
        for old, new, kind, name in (
                ('| ID | Requirement | Acceptance |', '| ID | Wish | Acceptance |', 'R', 'requirement'),
                ('| ID | Requirement | Acceptance |', '| ID | Requirement | Result |', 'R', 'acceptance'),
                ('| ID | Requirement | Scenario |', '| ID | For | Scenario |', 'S', 'requirement'),
                ('| ID | Requirement | Scenario |', '| ID | Reqs | Scenario |', 'S', 'requirement'),  # `check` takes no Reqs here
                ('| ID | Requirement | Scenario |', '| ID | Requirement | Story |', 'S', 'scenario'),
                ('| Outcome | Requirements |', '| Outcome | For |', 'T', 'requirements'),
                ('| State | Evidence |', '| Stand | Evidence |', 'T', 'state'),
                ('| Scenarios | First check |', '| Stories | First check |', 'T', 'scenarios'),
                ('| First check | Stage and gate |', '| Check | Stage and gate |', 'T', 'first check'),
                ('| First check | Stage and gate |', '| First check | Stage |', 'T', 'stage and gate'),
                ('| ID | 任务 | 验证中发现 |', '| 序号 | 任务 | 验证中发现 |', 'F', 'ID'),
                ('| ID | 任务 | 验证中发现 |', '| ID | 工作 | 验证中发现 |', 'F', 'task'),
                ('| ID | 任务 | 验证中发现 |', '| ID | 任务 | 发现 |', 'F', 'finding'),
                ('| 反哺 | 使用者 |', '| 决定 | 使用者 |', 'F', 'feedback'), ('| 反哺 | 使用者 |', '| 反哺 | 用户 |', 'F', 'user')):
            with self.subTest(new=new):
                self.assertEqual(machine_gaps(self.changed((old, new)), None),
                                 ([f'a table of {kind}-n rows has no {name} column'], []))

        plan = self.changed(('| ID | 任务 | 验证中发现 |', '| 序号 | 任务 | 验证中发现 |'), ('| F-1 | T-1 |', '| 1 | T-1 |'))
        self.assertEqual(machine_gaps(plan, None)[0], ['a table of F-n rows has no ID column'])  # S-137
        plan = plan.replace('| 序号 | 任务 | 验证中发现 |', '| 序号 | 反哺 | 验证中发现 |')
        self.assertEqual(machine_gaps(plan, None)[0], ['a table names its 反哺 column twice', 'a table of F-n rows has no ID column',
                                                       'a table of F-n rows has no task column'])
        for name in ('反哺（旧）', 'Feedback', '编号'):  # other names `check` reads as well
            with self.subTest(name=name):
                old = '| ID | 任务 | 验证中发现 |' if name == '编号' else '| 反哺 |'
                self.assertEqual(machine_gaps(self.changed((old, old.replace('ID' if name == '编号' else '反哺', name))), None)[0], [])

    def test_a_range_names_only_its_two_ends(self):
        """S-95: the scenario between the ends of a range is named by no task."""
        third = '| S-3 | R-1 | Given 1 order when it is saved then 1 total shows |'
        plan = self.changed(('| S-2 | R-1 |', third + '\n| S-2 | R-1 |'), ('| R-1 | S-1 |', '| R-1 | S-1 到 S-3 |'),
                            ('| R-1 | S-2 |', '| R-1 | S-1 |'))
        self.assertEqual(machine_gaps(plan, None)[0], ['S-2 is named by no task'])

    def test_without_history_the_rest_is_still_read(self):
        """S-96: 1 scenario without a task is listed, and the revisions are named as not looked at."""
        missing, unread = machine_gaps(self.changed(('| R-1 | S-2 |', '| R-1 | S-1 |')), None)
        self.assertEqual(missing, ['S-2 is named by no task'])
        self.assertEqual(unread, ['the Git history is not here, so no revision was looked up (C-2, D-2)'])

    def test_a_criterion_nobody_judges_is_listed(self):
        """S-93 and S-94."""
        row = '| A-4 | Spec | what must not happen | 复审 |'
        for new, gap in (('| A-4 | Spec | what must not happen | 看情况 |', 'A-4 names neither 机器 nor 复审 under 谁查'),
                         ('| A-4 | Spec | what must not happen | 机器；复审 |', 'A-4 is left to the machine, and nothing here reads it')):
            with self.subTest(gap=gap):
                self.assertEqual(criteria_gaps(self.changed((row, new))), [gap])
                # a second row of the same name does not hide it
                self.assertEqual(criteria_gaps(self.changed((row, new + '\n' + row))), [gap])

    def test_a_task_that_lands_without_a_trace_is_listed(self):
        """S-98: a row from before the trace was asked for may lack it until the task lands."""
        cells = ('| S-1 | `test_total_survives_reload`: failed at a1b2c3d, passed at e4f5a6b '
                 '| current stage; gate: tests and review |')
        answer = ANSWERS.strip().split('\n')[-1] + '\n'
        plan = self.changed((cells, '| | | |'), (answer, ''))
        self.assertEqual(untraced_gaps(plan), ['T-1 is in source without scenarios, a first check and a stage and gate'])
        self.assertEqual(answer_gaps(plan), ['T-1 has no review answers'])
        self.assertEqual(untraced_gaps(plan, before={'T-1'}) + answer_gaps(plan, before={'T-1'}), [])
        waiting = self.changed((cells, '| | | |'), ('| in source | e4f5a6b |', '| accepted | |'), (answer, ''))
        self.assertEqual(untraced_gaps(waiting) + answer_gaps(waiting), [])

    def test_a_missing_or_failed_answer_is_listed(self):
        """S-90 to S-92."""
        row = ANSWERS.strip().split('\n')[-1]
        self.assertEqual(answer_gaps(self.plan.replace(row + '\n', '')), ['T-1 has no review answers'])  # S-90
        self.assertEqual(answer_gaps(self.plan.replace(row + '\n', ''), before={'T-1'}), [])
        self.assertEqual(answer_gaps(self.plan.replace(ANSWERS, '')), ['0 tables of review answers, not one'])
        column = '| A-4 | Spec | what must not happen | 复审 |'
        for old, new, gap in (
                ('| 过 | 不适用', '| 不过 | 不适用', 'T-1 does not pass A-1'),  # S-91
                ('| 过 | 不适用', '| | 不适用', 'T-1 has no answer for A-1'),
                ('| 过 | 不适用', '| 大概 | 不适用', 'T-1 has no answer for A-1'),
                ('| 过 | 不适用', '| *过* | 不适用', 'T-1 has no answer for A-1'),
                ('| ID | 任务 | 复审 |', '| ID | 工作 | 复审 |', '0 tables of review answers, not one'),
                ('| 不适用：nothing unwanted can happen |', '| 不适用 |', 'T-1 has no answer for A-4'),
                (column, column + '\n| A-5 | Spec | another | 复审 |', 'the review answers have no column for A-5'),  # S-92
                (column + '\n', '', 'the review answers have a column for A-4, which the review is not asked'),  # S-112
                ('机器查形态；复审看结果', '机器', 'the review answers have a column for A-1, which the review is not asked'),
                (column, column + '\n| E-1 | Stage | another | 复审 |', 'the review answers have no column for E-1'),
                ('[#1](https://example.invalid/pull/1)', '', 'V-1 names no pull request such as #1'),
                ('[#1](https://example.invalid/pull/1)', 'pull request #', 'V-1 names no pull request such as #1')):
            with self.subTest(new=new):
                self.assertEqual(answer_gaps(self.changed((old, new))), [gap])
        self.assertEqual(answer_gaps(self.changed(('| V-1 | T-1 |', '| V-1 | T-9 |'))),
                         ['V-1 names T-9, which this plan lacks', 'T-1 has no review answers'])
        self.assertEqual(answer_gaps(self.changed((row, row + '\n' + row.replace('V-1', 'V-2')))), ['T-1 is answered twice'])
        self.assertEqual(answer_gaps(self.changed(('| ID | 任务 | 复审 |', '| 编号 | 任务 | 复审 |'))), [])

    def test_answers_are_asked_of_a_landed_task_only(self):
        """S-90, S-91 and S-105, in each state a task can have."""
        row = ANSWERS.strip().split('\n')[-1]
        failed = row.replace('V-1 | T-1', 'V-2 | T-2').replace('| 过 | 不适用', '| 不过 | 不适用')
        for written, done in (('proposed', False), ('accepted', False), ('已接受', False), ('dropped', False),
                              ('in source', True), ('deployed', True), ('verified', True), ('已入源码', True)):
            with self.subTest(state=written):
                now = ('two-tab trial | proposed |', f'two-tab trial | {written} |')
                self.assertEqual(answer_gaps(self.changed(now)), ['T-2 has no review answers'] if done else [])
                self.assertEqual(answer_gaps(self.changed(now, (row, row + '\n' + failed))),
                                 ['T-2 does not pass A-1'] if done else [])


class Revisions(unittest.TestCase):
    """C-2 and D-2 on a small repository: a commit before there was a page, one whose page has no plan, one whose plan holds
    an ID the plan reader leaves unread, one whose plan holds an ID on two rows, one whose plan holds a second requirement,
    one with the plan and the failing check, one with a feedback row, one with a cell of that row unread, one with its
    columns in English, one with them under names no reader knows, one with the
    change, and one on a branch that was not merged."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.page = '# Orders\n\n<!-- pws:plan -->\n' + sample()[0] + '<!-- /pws:plan -->\n'
        cls.run_git('init', '-q')
        cls.unpaged = cls.commit('src/total.py', '')
        cls.unplanned = cls.commit(PAGE, '# Orders\n')
        cls.marked = cls.commit(PAGE, cls.page.replace('| S-1 |', '| *S-1* |'))
        row = next(line for line in cls.page.split('\n') if line.startswith('| S-1 |')) + '\n'
        cls.twice = cls.commit(PAGE, cls.page.replace(row, row + row.replace('shows 42.00 |', 'shows 43.00 |')))
        row = next(line for line in cls.page.split('\n') if line.startswith('| R-1 |'))
        cls.printed = cls.commit(PAGE, cls.page.replace(
            row, f'{row}\n| R-2 | An order can be printed | WHEN the user prints THEN one page comes out |'))
        cls.failed = cls.commit('src/total.py', 'total = None\n', PAGE, cls.page)
        told = FEEDBACK.replace(NO_CHANGE, TIGHTENED) + '\n<!-- /pws:plan -->'
        cls.told = cls.commit(PAGE, cls.page.replace('\n<!-- /pws:plan -->', '\n' + told))
        cls.hidden = cls.commit(PAGE, cls.page.replace('\n<!-- /pws:plan -->', '\n' + told.replace('the amount', '*the* amount')))
        english = told.replace('任务 | 验证中发现 | 反哺 | 使用者', 'Task | Finding | Feedback | User')
        cls.renamed = cls.commit(PAGE, cls.page.replace('\n<!-- /pws:plan -->', '\n' + english))
        strange = told.replace('任务 | 验证中发现 | 反哺 | 使用者', 'Job | Seen | So | By')
        cls.strange = cls.commit(PAGE, cls.page.replace('\n<!-- /pws:plan -->', '\n' + strange))
        told = FEEDBACK.replace(NO_CHANGE, TIGHTENED.replace('the amount', '*the* amount') + '\n| F-2 | T-1 '
                                + TIGHTENED.replace('the amount', 'the date')) + '\n<!-- /pws:plan -->'
        cls.paired = cls.commit(PAGE, cls.page.replace('\n<!-- /pws:plan -->', '\n' + told))
        rows = '| T-1 | *second* | 收紧 S-1 | |\n| F-2 | *T-1* | first | 收紧 S-1 | |'
        cls.halved = cls.commit(PAGE, cls.page.replace('\n<!-- /pws:plan -->', '\n' + FEEDBACK.replace('| T-1 ' + NO_CHANGE, rows) + '\n<!-- /pws:plan -->'))
        rows = '| T-1 | the amount was wrong | *收紧* S-1 | |'
        cls.vague = cls.commit(PAGE, cls.page.replace('\n<!-- /pws:plan -->', '\n' + FEEDBACK.replace('| T-1 ' + NO_CHANGE, rows) + '\n<!-- /pws:plan -->'))
        cls.passed = cls.commit('src/total.py', 'total = 42\n')
        cls.run_git('checkout', '-q', '-b', 'aside')
        cls.aside = cls.commit('src/total.py', 'total = 43\n')
        cls.run_git('checkout', '-q', '-')

    @classmethod
    def run_git(cls, *args):
        options = ('-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false',
                   '-c', 'core.autocrlf=false', '-c', 'core.hooksPath=')
        done = git(cls.root, *options, *args)
        if done.returncode:
            raise AssertionError(done.stderr.decode(errors='replace'))
        return done.stdout.decode().strip()

    @classmethod
    def commit(cls, *files):
        for name, text in zip(files[::2], files[1::2]):
            (cls.root / name).parent.mkdir(parents=True, exist_ok=True)
            (cls.root / name).write_text(text, encoding='utf-8', newline='\n')
        cls.run_git('add', '--all')
        cls.run_git('commit', '-q', '-m', 'change')
        return cls.run_git('rev-parse', 'HEAD')[:10]

    def gaps(self, failed, passed, *pairs):
        plan = plans.the_plan(self.page) + FEEDBACK
        for old, new in (('failed at a1b2c3d, passed at e4f5a6b', f'failed at {failed}, passed at {passed}'), *pairs):
            self.assertEqual(plan.count(old), 1, old)
            plan = plan.replace(old, new)
        missing, unread = machine_gaps(plan, self.root)
        self.assertEqual(unread, [])
        self.assertEqual(machine_gaps(turned_round(plan), self.root), (missing, []))  # S-135, against the plan as it was then
        return missing

    def test_the_history_is_read_only_where_it_is_whole(self):
        self.assertTrue(has_history(self.root))
        with mock.patch.dict(os.environ, {'GIT_DIR': str(self.root / 'elsewhere')}):  # as Git sets it for a hook
            self.assertTrue(has_history(self.root))
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse(has_history(Path(folder)))
            shallow = Path(folder) / 'shallow'
            self.run_git('clone', '-q', '--depth', '1', self.root.as_uri(), str(shallow))
            self.assertFalse(has_history(shallow))

    def test_revisions_exist_and_the_failure_comes_first(self):
        self.assertEqual(self.gaps(self.failed, self.passed), [])
        for passed in ('0' * 10, self.aside):  # S-113: the second is a commit, but not one this plan came from
            with self.subTest(passed=passed):
                self.assertEqual(self.gaps(self.failed, passed), [f'T-1 names {passed}, which is not in this history'])
        for failed in (self.failed, self.passed):  # the same commit, and the two the wrong way round
            with self.subTest(failed=failed):
                self.assertEqual(self.gaps(failed, self.failed), [f'T-1 fails at {failed}, which is not before {self.failed}'])

    def test_a_scenario_or_requirement_added_after_the_check_needs_a_feedback_row(self):
        third = '| S-3 | R-1 | Given 1 order when it is saved then 1 total shows |\n'
        late = (('| S-2 | R-1 | Given', third + '| S-2 | R-1 | Given'), ('| R-1 | S-1 |', '| R-1 | S-1、S-3 |'))
        self.assertEqual(self.gaps(self.failed, self.passed, *late),
                         [f'T-1 names S-3, which the plan at {self.failed} lacks and no feedback row of its own adds'])
        for does in ('补充', 'add', 'Add'):
            with self.subTest(does=does):
                self.assertEqual(self.gaps(self.failed, self.passed, *late, (NO_CHANGE, f'| a case | {does} S-3 | |')), [])
        # S-99: a scenario made tighter, or added for another task, was not added for this one
        for row in ('| a case | 收紧 S-3 | |', NO_CHANGE + '\n| F-2 | T-2 | a case | 补充 S-3 | |'):
            with self.subTest(row=row):
                self.assertEqual(self.gaps(self.failed, self.passed, *late, (NO_CHANGE, row)),
                                 [f'T-1 names S-3, which the plan at {self.failed} lacks and no feedback row of its own adds'])
        second = '| R-2 | An order can be printed | WHEN the user prints THEN one page comes out |\n'
        for row in (NO_CHANGE, '| a case | 补充 R-2 | |'):  # only a scenario may follow the check
            with self.subTest(row=row):
                self.assertEqual(self.gaps(self.failed, self.passed, ('| R-1 | An order', second + '| R-1 | An order'),
                                           ('| R-1 | S-1 |', '| R-1、R-2 | S-1 |'), (NO_CHANGE, row)),
                                 [f'T-1 names R-2, which the plan at {self.failed} lacks'])

    def test_an_id_this_plan_never_had_is_listed_once(self):
        """S-140: that the plan at the failure lacked it as well is no second gap."""
        for new, gap in (('| R-1、R-9 | S-1 |', 'T-1 names R-9, which this plan lacks'),
                         ('| R-1 | S-1、S-9 |', 'T-1 names a scenario this plan lacks: S-9')):
            with self.subTest(new=new):
                self.assertEqual(self.gaps(self.failed, self.passed, ('| R-1 | S-1 |', new)), [gap])

    def test_a_row_that_only_got_another_number_was_there_before(self):
        """S-141: as when two branches each add an S-3 and the merge gives one of them another number."""
        scenario_moved = ('| S-1 | R-1 |', '| S-3 | R-1 |'), ('| R-1 | S-1 |', '| R-1 | S-3 |')
        requirement_moved = (('| R-1 | An order', '| R-2 | An order'), ('| S-1 | R-1 |', '| S-1 | R-2 |'), ('| S-2 | R-1 |', '| S-2 | R-2 |'),
                             ('| R-1 | S-1 |', '| R-2 | S-1 |'), ('| R-1 | S-2 |', '| R-2 | S-2 |'))
        both = (*requirement_moved[:1], ('| S-1 | R-1 |', '| S-3 | R-2 |'), requirement_moved[2], ('| R-1 | S-1 |', '| R-2 | S-3 |'),
                requirement_moved[4])
        other = '| S-1 | R-1 | Given 1 order when it is saved then 1 total shows |\n| S-3 | R-1 |'  # its number went to a new row
        taken = ('| S-1 | R-1 |', other), ('| R-1 | S-1 |', '| R-1 | S-3 |'), ('| R-1 | S-2 |', '| R-1 | S-1、S-2 |')
        for moved in (scenario_moved, requirement_moved, both, taken):
            with self.subTest(moved=moved):
                self.assertEqual(self.gaps(self.failed, self.passed, *moved), [])
        # another number does not hide another text
        shows = 'then the total shows 42.00 |', 'then the total shows 43.00 |'
        self.assertEqual(self.gaps(self.failed, self.passed, shows, *scenario_moved),
                         [f'T-1 names S-3, which the plan at {self.failed} lacks and no feedback row of its own adds'])
        self.assertEqual(self.gaps(self.failed, self.passed, shows, *requirement_moved),
                         [f'T-1 names S-1, whose text changed after {self.failed} and no feedback row since then names it'])
        self.assertEqual(self.gaps(self.failed, self.passed, ('An order total survives', 'A total survives'), *requirement_moved[1:],
                                   ('| R-1 | A', '| R-2 | A'))[:1], [f'T-1 names R-2, which the plan at {self.failed} lacks'])
        # nor does a scenario that now belongs to another requirement count as the same
        second = '| R-2 | An order can be printed | WHEN the user prints THEN one page comes out |\n| R-1 | An order'
        self.assertEqual(self.gaps(self.failed, self.passed, ('| R-1 | An order', second), ('| S-1 | R-1 |', '| S-1 | R-2 |'),
                                   ('| R-1 | S-2 |', '| R-1、R-2 | S-2 |')),
                         [f'T-1 names S-1, whose text changed after {self.failed} and no feedback row since then names it'])

    def test_a_row_of_the_earlier_plan_stands_for_one_row_of_this_one(self):
        """S-146: a copy was not there before, whichever of the two comes first, and whichever kept the words."""
        late = f'T-1 names S-3, which the plan at {self.failed} lacks and no feedback row of its own adds'
        changed = f'T-1 names S-1, whose text changed after {self.failed} and no feedback row since then names it'
        row = next(line for line in self.page.split('\n') if line.startswith('| S-1 |'))
        copy, other = row.replace('S-1', 'S-3'), row.replace('shows 42.00 |', 'shows 43.00 |')
        both = '| R-1 | S-1 |', '| R-1 | S-1、S-3 |'
        for rows, gaps in ((f'{row}\n{copy}', [late]), (f'{copy}\n{row}', [late]), (f'{other}\n{copy}', [late.replace('S-3', 'S-1')]),
                           (f'{copy}\n{other}', [late.replace('S-3', 'S-1')]), (f'{row}\n{copy}\n{copy.replace("S-3", "S-4")}', [late])):
            with self.subTest(rows=rows):
                served = (('| R-1 | S-2 |', '| R-1 | S-2、S-4 |'),) if 'S-4' in rows else ()
                self.assertEqual(self.gaps(self.failed, self.passed, (row, rows), both, *served), gaps)
        # S-148: a new scenario under a number that a renumbered one left free is late; only its own 补充 says so
        for told, gaps in (('| a case | 收紧 S-1 | |', [late.replace('S-3', 'S-1')]), ('| a case | 补充 S-1 | |', []),
                           (NO_CHANGE + '\n| F-2 | T-2 | a case | 补充 S-1 | |', [late.replace('S-3', 'S-1')])):
            with self.subTest(told=told):
                self.assertEqual(self.gaps(self.failed, self.passed, (row, f'{other}\n{copy}'), both, (NO_CHANGE, told)), gaps)
        # two copies of a row that is gone: one of them is that row, and the other was written later
        self.assertEqual(self.gaps(self.failed, self.passed, (row, f'{copy}\n{copy.replace("S-3", "S-4")}'), ('| R-1 | S-1 |', '| R-1 | S-3、S-4 |')),
                         [late.replace('S-3', 'S-4')])
        self.assertEqual(self.gaps(self.failed, self.passed, (row, f'{copy.replace("S-3", "S-10")}\n{copy.replace("S-3", "S-9")}'),
                                   ('| R-1 | S-1 |', '| R-1 | S-9、S-10 |')), [late.replace('S-3', 'S-10')])
        # the row that kept its number is the one that was there, though S-1 now says the same
        second = next(line for line in self.page.split('\n') if line.startswith('| S-2 |'))
        self.assertEqual(self.gaps(self.failed, self.passed, (row, second.replace('S-2', 'S-1'))), [changed])
        # a requirement that was copied: the scenarios of the copy belonged to the first one
        need = next(line for line in self.page.split('\n') if line.startswith('| R-1 |'))
        self.assertEqual(self.gaps(self.failed, self.passed, (need, need + '\n' + need.replace('R-1', 'R-2')), ('| S-1 | R-1 |', '| S-1 | R-2 |'),
                                   ('| R-1 | S-2 |', '| R-1、R-2 | S-2 |')), [changed])
        # the plan at the failure held S-1 twice, and the merge has since given one of the two another number
        self.assertEqual(self.gaps(self.twice, self.passed, (row, f'{row}\n{other.replace("S-1", "S-3")}'), both), [])

    def test_a_scenario_keeps_its_requirement_when_the_numbers_move(self):
        """S-147: a number alone does not say which requirement it was."""
        need = next(line for line in self.page.split('\n') if line.startswith('| R-1 |'))
        second = '| R-2 | An order can be printed | WHEN the user prints THEN one page comes out |'
        swapped = need, need.replace('R-1', 'R-2') + '\n' + second.replace('R-2', 'R-1')
        moved = ('| S-2 | R-1 |', '| S-2 | R-2 |'), ('| R-1 | S-1 |', '| R-1、R-2 | S-1 |'), ('| R-1 | S-2 |', '| R-2 | S-2 |')
        self.assertEqual(self.gaps(self.printed, self.passed, swapped, *moved),
                         [f'T-1 names S-1, whose text changed after {self.printed} and no feedback row since then names it'])
        self.assertEqual(self.gaps(self.printed, self.passed, swapped, *moved, ('| S-1 | R-1 |', '| S-1 | R-2 |')), [])
        self.assertEqual(self.gaps(self.printed, self.passed, swapped, *moved, (NO_CHANGE, '| a case | 收紧 S-1 | |')), [])
        # the number went to a requirement the earlier plan did not have
        self.assertEqual(self.gaps(self.failed, self.passed, swapped, *moved),
                         [f'T-1 names R-1, which the plan at {self.failed} lacks',
                          f'T-1 names S-1, whose text changed after {self.failed} and no feedback row since then names it'])
        self.assertEqual(self.gaps(self.failed, self.passed, swapped, *moved, (NO_CHANGE, '| a case | 补充 R-1 | |')),  # S-148
                         [f'T-1 names R-1, which the plan at {self.failed} lacks',
                          f'T-1 names S-1, whose text changed after {self.failed} and no feedback row since then names it'])
        # a requirement that kept its number and was reworded keeps its scenarios
        self.assertEqual(self.gaps(self.failed, self.passed, ('An order total survives', 'A total survives')),
                         [f'T-1 names R-1, whose text changed after {self.failed} and no feedback row since then names it'])

    def test_a_new_column_changes_no_text(self):
        """S-142: a requirement is its words and its acceptance, whatever else the table comes to say of it."""
        header, end = '| ID | Requirement | Acceptance |\n|---|---|---|', 'equals the saved total |'
        for name in ('Scenarios', 'State', 'Tasks'):
            with self.subTest(name=name):
                column = header, f'| ID | Requirement | Acceptance | {name} |\n|---|---|---|---|'
                self.assertEqual(self.gaps(self.failed, self.passed, column, (end, f'{end} 2 |')), [])

    def test_a_text_changed_after_the_check_needs_a_feedback_row(self):
        """S-114, S-115, S-119, S-131, S-132 and S-136."""
        shows, equals = 'then the total shows 42.00 |', 'THEN the total shown equals the saved total |'
        for name, *change in (('S-1', shows, 'then the total shows 43.00 |'), ('R-1', equals, 'THEN the total shown is bold |'),
                              ('R-1', '| An order total survives a page reload |', '| An order total is printed |')):
            with self.subTest(change=change):
                gap = f'T-1 names {name}, whose text changed after {{}} and no feedback row since then names it'
                self.assertEqual(self.gaps(self.failed, self.passed, change), [gap.format(self.failed)])
                told = TIGHTENED.replace('S-1', name)
                self.assertEqual(self.gaps(self.failed, self.passed, change, (NO_CHANGE, told)), [])
                if name == 'S-1':  # the plan at the check already held this row; saying more in it records the change
                    self.assertEqual(self.gaps(self.told, self.passed, change, (NO_CHANGE, told)), [gap.format(self.told)])
                    spaced = told.replace('the amount was wrong', 'the  amount was wrong')
                    self.assertEqual(self.gaps(self.told, self.passed, change, (NO_CHANGE, spaced)), [gap.format(self.told)])
                    self.assertEqual(self.gaps(self.hidden, self.passed, change, (NO_CHANGE, told)), [gap.format(self.hidden)])
                    self.assertEqual(self.gaps(self.renamed, self.passed, change, (NO_CHANGE, told)), [gap.format(self.renamed)])
                    self.assertEqual(self.gaps(self.strange, self.passed, change, (NO_CHANGE, told)), [])  # nothing to compare
                    for again in ((('| F-1 | T-1 ' + NO_CHANGE, '| F-9 | T-1 ' + told),),
                                  (('| 验证中发现 | 反哺 |', '| 反哺 | 验证中发现 |'), (NO_CHANGE, '| 收紧 S-1 | the amount was wrong | |'))):
                        self.assertEqual(self.gaps(self.told, self.passed, change, *again), [gap.format(self.told)])
                    more = told.replace('the amount was wrong', 'the amount was wrong twice')
                    self.assertEqual(self.gaps(self.told, self.passed, change, (NO_CHANGE, more)), [])
                    second = f'{told}\n| F-2 | T-1 {told}'  # the same words again, in a row of their own
                    self.assertEqual(self.gaps(self.told, self.passed, change, (NO_CHANGE, second)), [])
        # S-149: the cell of the first row that nobody could read then is put right, and the two rows change places
        change, gap = (shows, 'then the total shows 43.00 |'), 'T-1 names S-1, whose text changed after {} and no feedback row since then names it'
        first, second = f'| F-1 | T-1 {TIGHTENED}', f'| F-2 | T-1 {TIGHTENED.replace("the amount", "the date")}'
        for rows in ((first, second), (second, first)):
            with self.subTest(rows=rows):
                self.assertEqual(self.gaps(self.paired, self.passed, change, (f'| F-1 | T-1 {NO_CHANGE}', '\n'.join(rows))), [gap.format(self.paired)])
        # S-180: each of the two rows had a cell nobody could read; one row then stands for one row now, in any order
        first, second = '| F-1 | T-1 | second | 收紧 S-1 | |', '| F-2 | T-1 | first | 收紧 S-1 | |'
        for rows in ((first, second), (second, first)):
            with self.subTest(rows=rows):
                self.assertEqual(self.gaps(self.halved, self.passed, change, (f'| F-1 | T-1 {NO_CHANGE}', '\n'.join(rows))), [gap.format(self.halved)])
        # the one earlier row, whose decision nobody could read, may stand for either row of now: either may be the new one
        first, second = f'| F-1 | T-1 {TIGHTENED}', '| F-2 | T-1 | the amount was wrong | 收紧 R-1 | |'
        for rows in ((first, second), (second, first)):
            with self.subTest(rows=rows):
                self.assertEqual(self.gaps(self.vague, self.passed, change, (f'| F-1 | T-1 {NO_CHANGE}', '\n'.join(rows))), [])
        first, second = '| F-1 | T-1 | second | 收紧 S-1 | |', '| F-2 | T-1 | first | 收紧 S-1 | |'
        more = '\n'.join((first, second, '| F-3 | T-1 | third | 收紧 S-1 | |'))  # a third row was written since
        self.assertEqual(self.gaps(self.halved, self.passed, change, (f'| F-1 | T-1 {NO_CHANGE}', more)), [])
        for new in ('then the total shows 「42.00」 |', 'then  the total shows 42.00 |'):  # marks and spaces are no change
            with self.subTest(new=new):
                self.assertEqual(self.gaps(self.failed, self.passed, (shows, new)), [])

    def test_a_check_that_failed_before_there_was_a_plan_lacks_all_it_names(self):
        for early in (self.unpaged, self.unplanned):
            with self.subTest(early=early):
                self.assertEqual(self.gaps(early, self.passed),
                                 [f'T-1 names R-1, which the plan at {early} lacks',
                                  f'T-1 names S-1, which the plan at {early} lacks and no feedback row of its own adds'])

    def test_a_row_the_plan_reader_did_not_read_then_counts_as_lacking(self):
        self.assertEqual(self.gaps(self.marked, self.passed),
                         [f'T-1 names S-1, which the plan at {self.marked} lacks and no feedback row of its own adds'])

    def test_an_id_that_two_rows_shared_then_held_both_texts(self):
        self.assertEqual(self.gaps(self.twice, self.passed), [])
        change = ('then the total shows 42.00 |', 'then the total shows 44.00 |')
        self.assertEqual(self.gaps(self.twice, self.passed, change),
                         [f'T-1 names S-1, whose text changed after {self.twice} and no feedback row since then names it'])

    def test_a_failure_recorded_before_landing_is_looked_up_too(self):
        for revision, gaps in ((self.failed, []), ('0' * 10, [f"T-2 names {'0' * 10}, which is not in this history"]),
                               ('HEAD', ['T-2 has a first check whose record is not read: test_newer_total_wins: failed at HEAD'])):
            with self.subTest(revision=revision):
                written = ('`test_newer_total_wins`, written first', f'`test_newer_total_wins`: failed at {revision}')
                self.assertEqual(self.gaps(self.failed, self.passed, written), gaps)

    def test_a_scenario_that_was_deleted_since_is_listed_once(self):
        row = next(line for line in self.page.split('\n') if line.startswith('| S-1 |'))
        self.assertEqual(self.gaps(self.failed, self.passed, (row + '\n', '')), ['T-1 names a scenario this plan lacks: S-1'])


if __name__ == '__main__':
    unittest.main()
