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
wiki = plans.wiki
PAGE = 'docs/wiki/sdd-roadmap.md'
LANDED = ('in source', 'deployed', 'verified')
ASKED_SINCE = '718e3a3'  # the last merge before T-75, which first asked the review for an answer to each criterion
PLACEHOLDER = re.compile(r'(?<![A-Za-z])(?i:TBD|TBA|TODO)(?![A-Za-z])|待定|待补')
THEN = re.compile(r'(?<![A-Za-z])THEN(?![A-Za-z])')
CLAUSE = re.compile(r'WHEN\s*[^\s；;].*?' + THEN.pattern + r'\s*[^\s；;].*', re.DOTALL)
TRIGGER = re.compile('(?<![应适相恰妥])当(?![前作成然])')  # 当 as a word of its own, not in 应当 or 当前
FIRST_CHECK = re.compile(r'(?:[^\s,:]|::)+(?:, (?:written first|先写)|'
                         r': failed at ([0-9a-f]{7,40})(?:, passed at ([0-9a-f]{7,40}))?)?')


def columns(header):
    """A table's column names as `check` matches them: without a note in brackets, in lower case."""
    return [re.sub(r'[(（].*?[)）]', '', name).strip().lower() for name in header]


def rows_of(plan, letters):
    """The plan's rows whose ID starts with one of the letters, as [(ID, {column: text})]. A cell the plan reader leaves
    unread is empty here."""
    tables, _, _ = wiki.plan_block(plan, PAGE, ROOT)
    found = []
    for header, rows in tables:
        for cells in rows:
            name = (cells[0] or '').strip()
            if re.fullmatch(f'[{letters}]-[0-9]+', name):
                found.append((name, dict(zip(columns(header), ((cell or '').strip() for cell in cells)))))
    return found


def cell(row, names):
    return next((row[name] for name in row if name in names), '')


def requirement(row):
    return cell(row, wiki.PLAN_REQUIREMENTS_NAMES)


def scenario(row):
    return cell(row, wiki.PLAN_TRACE_COLUMNS['scenario'])


def ids(letter, text):
    """The IDs `check` reads in a cell; a range such as S-1 到 S-3 names only its two ends."""
    return re.findall(rf'(?<![\w-]){letter}-[0-9]+(?![\w-])', text)


def state(row):
    found = wiki.PLAN_STATE.match(cell(row, wiki.PLAN_COLUMNS['state']).lower())
    return wiki.PLAN_STATES[found.group(1)] if found else None


def landed(plan):
    return {name for name, row in rows_of(plan, 'T') if state(row) in LANDED}


def table_gaps(plan, root):
    """What would hide a row or a cell from every reader below: an ID not written as S-1, one ID on two rows of a table,
    as when two branches each add a T-9, and one name on two columns."""
    gaps = []
    for header, rows in wiki.plan_block(plan, PAGE, ROOT)[0]:
        names = columns(header)
        if names[0] not in ('id', '编号'):
            continue
        gaps += [f'a table names its {header[at].strip()} column twice' for at, name in enumerate(names) if name in names[:at]]
        known = [(cells[0] or '').strip() for cells in rows]
        gaps += [f'{name!r} is not an ID such as S-1' for name in known if not re.fullmatch('[A-Z]-[1-9][0-9]*', name)]
        gaps += [f'{name} is written twice' for name in dict.fromkeys(known) if known.count(name) > 1]
    return gaps


def acceptance_gaps(plan, root):
    """A-1: an acceptance is one or more WHEN … THEN … clauses, each with one trigger and one result."""
    gaps = []
    for name, row in rows_of(plan, 'R'):
        before, *clauses = re.split(r'(?<![A-Za-z])(?=WHEN(?![A-Za-z]))', cell(row, wiki.PLAN_COLUMNS['acceptance']))
        wrong = [clause for clause in clauses if not CLAUSE.fullmatch(clause) or len(THEN.findall(clause)) != 1]
        if before.strip() or not clauses:
            wrong.insert(0, before)
        gaps += [f"{name} has an acceptance that is not WHEN … THEN …: {part.strip(' ；;')}" for part in wrong]
    return gaps


def placeholder_gaps(plan, root):
    """A-2: no TBD, TODO or 待定 left in a requirement, its acceptance, a scenario or a task's outcome; one shown
    between 「 and 」 is an example."""
    texts = [(name, requirement(row) + '\n' + cell(row, wiki.PLAN_COLUMNS['acceptance'])) for name, row in rows_of(plan, 'R')]
    texts += [(name, scenario(row)) for name, row in rows_of(plan, 'S')]
    texts += [(name, cell(row, {'outcome', '结果'})) for name, row in rows_of(plan, 'T')]
    return [f'{name} holds a placeholder: {found}' for name, text in texts
            for found in PLACEHOLDER.findall(re.sub('「[^「」]*」', '', text))]


def unserved_gaps(plan, root):
    """A-3 and B-4: every requirement and scenario is named by a task that is not dropped, and a task names no
    requirement the plan lacks."""
    tasks, known = rows_of(plan, 'T'), {name for name, _ in rows_of(plan, 'R')}
    named = {name for _, row in tasks if state(row) != 'dropped'
             for name in ids('R', requirement(row)) + ids('S', scenario(row))}
    gaps = [f'{name} is named by no task' for name, row in rows_of(plan, 'RS')
            if name not in named and state(row) != 'dropped']
    for name, row in tasks:
        lost = [other for other in ids('R', requirement(row)) if other not in known]
        if lost != ids('R', requirement(row)):  # a task that names none of the plan's is reported by trace_gaps
            gaps += [f'{name} names {other}, which this plan lacks' for other in lost]
    return gaps


def two_case_gaps(plan, root):
    """B-1: a scenario has one 当 (or when), whatever stands before it; one between 「 and 」 is an example."""
    gaps = []
    for name, row in rows_of(plan, 'S'):
        text = re.sub('「[^「」]*」', '', scenario(row))
        cases = len(re.findall(r'(?i)\bwhen\b', text) if text.lower().startswith('given') else TRIGGER.findall(text))
        if cases > 1:  # none at all is reported by trace_gaps
            gaps.append(f'{name} has {cases} cases, not one: a when or 当 for each')
    return gaps


def number_gaps(plan, root):
    """B-2, for this repository only: a scenario has a number before and after its last 那么."""
    return [f'{name} has no number before or after its last then' for name in plans.scenarios_without_numbers(plan, PAGE)]


def trace_gaps(plan, root):
    """A-3, B-1, C-1, C-2 and D-1 as far as `check` reads them (wiki.plan_check and plan_trace)."""
    tables, diagrams, found = wiki.plan_block(plan, PAGE, ROOT)
    return wiki.plan_check(tables, diagrams, found)[2] + wiki.plan_trace(tables)['missing']


def record_gaps(plan, root):
    """C-2: a first check is a name, alone, with 先写, or with where it failed and passed. Any other record is listed
    here, since revision_gaps passes it over."""
    checks = [(name, cell(row, wiki.PLAN_TRACE_COLUMNS['first check'])) for name, row in rows_of(plan, 'T')]
    return [f'{name} has a first check whose record is not read: {check}' for name, check in checks
            if check and not FIRST_CHECK.fullmatch(check)]


def feedback_gaps(plan, root):
    """D-3: the feedback decision of each landed task and the user's dated consent before anything is loosened."""
    return plans.feedback_problems(plan, PAGE)


def revision_gaps(plan, root):
    """C-2 and D-2, from the Git history under root: both revisions exist, the failure comes first, and the plan at the
    failure already held the task's requirements and scenarios, apart from the scenarios its own feedback added (补充)."""
    found = [(name, row, FIRST_CHECK.fullmatch(cell(row, wiki.PLAN_TRACE_COLUMNS['first check']))) for name, row in rows_of(plan, 'T')]
    tasks = [(name, row, *match.groups()) for name, row, match in found if match and match.group(1)]
    named = list(dict.fromkeys(revision for _, _, *pair in tasks for revision in pair if revision))
    answers = git(root, 'cat-file', '--batch-check=%(objecttype) %(objectname)',
                  given=''.join(f'{revision}^{{commit}}\n' for revision in named)).stdout.decode().splitlines()
    commits = {revision: answer.split()[1] for revision, answer in zip(named, answers) if answer.startswith('commit ')}
    added = {(row.get('任务'), late) for _, row in rows_of(plan, 'F') if row.get('反哺', '').startswith('补充')
             for late in ids('S', row['反哺'])}
    gaps = []
    for name, row, failed, passed in tasks:
        lacking = [revision for revision in (failed, passed) if revision and revision not in commits]
        gaps += [f'{name} names {revision}, which is no commit here' for revision in lacking]
        if passed and not lacking and (commits[failed] == commits[passed] or
                                       git(root, 'merge-base', '--is-ancestor', failed, passed).returncode):
            gaps.append(f'{name} fails at {failed}, which is not before {passed}')
        if failed in lacking:
            continue
        early = {known for known, _ in rows_of(plan_at(root, failed), 'RS')}
        gaps += [f'{name} names {late}, which the plan at {failed} lacks'
                 for late in ids('R', requirement(row)) if late not in early]
        gaps += [f'{name} names {late}, which the plan at {failed} lacks and no feedback row of its own adds'
                 for late in ids('S', scenario(row)) if late not in early and (name, late) not in added]
    return gaps


READERS = {'A-1': (acceptance_gaps,), 'A-2': (placeholder_gaps,), 'A-3': (unserved_gaps, trace_gaps),
           'B-1': (two_case_gaps, trace_gaps), 'B-2': (number_gaps,), 'B-4': (unserved_gaps,), 'C-1': (trace_gaps,),
           'C-2': (trace_gaps, record_gaps, revision_gaps), 'D-1': (trace_gaps,), 'D-2': (revision_gaps,),
           'D-3': (feedback_gaps,)}


def has_history(root):
    """Whether root is a Git checkout whose whole history is here; a copy without .git or a shallow clone is not."""
    if not (root / '.git').exists():
        return False
    return git(root, 'rev-parse', '--is-shallow-repository').stdout.strip() == b'false'


def git(root, *args, given=''):
    return subprocess.run(['git', '-C', str(root), *args], input=given.encode(), capture_output=True, timeout=60,
                          env=wiki.git_environment())


def plan_at(root, revision):
    """The plan as a revision had it; empty where it had no such page."""
    page = git(root, 'show', f'{revision}:{PAGE}').stdout.decode('utf-8')
    return plans.the_plan(page) if page else ''


def machine_gaps(plan, root):
    """(what the machine finds missing, what it could not look at)."""
    readers = dict.fromkeys([table_gaps] + [reader for named in READERS.values() for reader in named])
    unread = []
    if root is None or not has_history(root):
        del readers[revision_gaps]
        unread.append('the Git history is not here, so no revision was looked up (C-2, D-2)')
    return list(dict.fromkeys(gap for reader in readers for gap in reader(plan, root))), unread


def criteria(plan):
    """[(criterion, who judges it)], the rows of the table with a 谁查 column; every row, so a repeated ID hides none."""
    return [(name, row['谁查']) for name, row in rows_of(plan, 'ABCD') if '谁查' in row]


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
    untraced = wiki.plan_trace(wiki.plan_block(plan, PAGE, ROOT)[0])['untraced']
    return [f'{name} is in source without scenarios, a first check and a stage and gate'
            for name in sorted(landed(plan).difference(before)) if name in untraced]


def answer_gaps(plan, before=()):
    """What the table of review answers (复审回答) lacks: a column for each criterion the review judges, a row for each
    task that landed, apart from those that had before, and in a landed task's row 过, or 不适用 with a reason."""
    tables, _, _ = wiki.plan_block(plan, PAGE, ROOT)
    found = [([name.strip() for name in header], rows) for header, rows in tables]
    found = [(names, rows) for names, rows in found if {'任务', '复审'} <= set(names)]
    if len(found) != 1:
        return [f'{len(found)} tables of review answers, not one']
    names, rows = found[0]
    asked = [name for name, judge in criteria(plan) if '复审' in judge]
    gaps = [f'the review answers have no column for {name}' for name in asked if name not in names]
    tasks, done, answered = {name for name, _ in rows_of(plan, 'T')}, landed(plan), set()
    for cells in rows:
        row = dict(zip(names, ((text or '').strip() for text in cells)))
        number, task = (cells[0] or '').strip(), row['任务']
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
        self.assertLessEqual(set(READERS), {name for name, _ in criteria(plan)})
        missing, unread = machine_gaps(plan, ROOT)
        before = landed(plan if unread else plan_at(ROOT, ASKED_SINCE))  # without history nobody can tell
        self.assertEqual(criteria_gaps(plan) + missing + untraced_gaps(plan, before) + answer_gaps(plan, before), [])
        if unread:
            self.assertNotIn('CI', os.environ, unread)  # CI fetches the whole history
            self.skipTest('; '.join(unread) + '; no landed task was asked for its trace and answers')


FEEDBACK = '''
| ID | 任务 | 验证中发现 | 反哺 | 使用者 |
|---|---|---|---|---|
| F-1 | T-1 | nothing to change | 不反哺 | |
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


class Gaps(unittest.TestCase):
    """Each gap is caught once, on the guide's sample plan (references/page-status.md) with this repository's tables."""

    def setUp(self):
        guide = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
        found = re.search(r'\n(`{3,})markdown\n<!-- pws:plan -->\n([\s\S]*?)\n<!-- /pws:plan -->\n\1\n', guide)
        self.plan = found.group(2) + '\n' + FEEDBACK + CRITERIA + ANSWERS

    def changed(self, *pairs):
        plan = self.plan
        for old, new in pairs:
            self.assertEqual(plan.count(old), 1, old)
            plan = plan.replace(old, new)
        return plan

    def test_the_sample_has_no_gap(self):
        self.assertEqual(machine_gaps(self.plan, None)[0], [])
        self.assertEqual(criteria_gaps(self.plan), [])
        self.assertEqual(answer_gaps(self.plan), [])

    def test_a_gap_in_what_the_machine_judges_is_listed_once(self):
        acceptance = 'WHEN the page reloads THEN the total shown equals the saved total'
        last = '| S-2 | R-1 | Given the order was saved here at 42.00'
        for old, new, gap in (
                (acceptance, 'The total is right', 'R-1 has an acceptance that is not WHEN … THEN …: The total is right'),
                (acceptance, 'The total is right. ' + acceptance,
                 'R-1 has an acceptance that is not WHEN … THEN …: The total is right.'),
                (acceptance, acceptance + '；WHEN it is empty', 'R-1 has an acceptance that is not WHEN … THEN …: WHEN it is empty'),
                (acceptance, acceptance + ' THEN it is bold',
                 f'R-1 has an acceptance that is not WHEN … THEN …: {acceptance} THEN it is bold'),
                (acceptance, 'WHEN the page reloads THEN；', 'R-1 has an acceptance that is not WHEN … THEN …: WHEN the page reloads THEN'),
                (acceptance, 'WHEN the page reloads THEN TBD', 'R-1 holds a placeholder: TBD'),
                (acceptance, 'WHEN the page reloads THEN tbd', 'R-1 holds a placeholder: tbd'),
                ('| R-1 | S-2 |', '| R-9 | S-2 |', 'T-2 names no requirement of this plan'),
                ('| R-1 | S-2 |', '| R-1、R-9 | S-2 |', 'T-2 names R-9, which this plan lacks'),
                ('| Totals are read back from storage |', '| 待定 |', 'T-1 holds a placeholder: 待定'),
                (last, '| S-3 | R-1 | Given 1 order when it is saved then 1 total shows |\n' + last, 'S-3 is named by no task'),
                (' when this page reloads', ' when this page reloads and when it is idle',
                 'S-2 has 2 cases, not one: a when or 当 for each'),
                ('two-tab trial | proposed |', 'two-tab trial | dropped |', 'S-2 is named by no task'),
                ('then the total shows 42.00 |', 'then the total shows |', 'S-1 has no number before or after its last then'),
                ('| current stage; gate: tests and review |', '| |', 'T-1 has no stage and gate'),
                ('| F-1 | T-1 |', '| F-1 | T-2 |', 'T-1 has no feedback decision')):
            with self.subTest(gap=gap):
                self.assertEqual(machine_gaps(self.changed((old, new)), None)[0], [gap])

    def test_a_requirement_no_task_serves_is_listed(self):
        row = '| R-1 | An order total survives a page reload |'
        plan = self.changed((row, '| R-2 | An order can be printed | WHEN the user prints THEN one page comes out |\n' + row))
        self.assertEqual(machine_gaps(plan, None)[0], ['R-2 is named by no task'])

    def test_a_placeholder_shown_as_an_example_is_not_one(self):
        plan = self.changed(('Given the order was saved here at 42.00', 'Given the order was saved here as 「TBD」 at 42.00'))
        self.assertEqual(machine_gaps(plan, None)[0], [])

    def test_two_triggers_are_two_cases_however_they_are_joined(self):
        """S-100."""
        case = 'Given a saved order of three items totalling 42.00 when the page reloads then the total shows 42.00'
        for text, cases in (
                ('假如已保存 42 元，当重载，那么显示 42 元', 1),
                ('假如当前已保存 42 元，备注写着「当」，当重载时应当读回，那么显示 42 元', 1),
                ('假如已保存 42 元，当重载；当再保存，那么显示 42 元', 2),
                ('假如已保存 42 元，当重载或当再保存，那么显示 42 元', 2),
                ('假如已保存 42 元，当重载，那么显示 42 元。当再保存，那么显示 43 元', 2)):
            with self.subTest(text=text):
                self.assertEqual(machine_gaps(self.changed((case, text)), None)[0],
                                 [f'S-1 has {cases} cases, not one: a when or 当 for each'] if cases > 1 else [])

    def test_numbers_are_looked_for_as_check_reads_a_scenario(self):
        """S-101: under any name of the column, with Given, When and Then in any case, and by 那么 in a Chinese case."""
        case = 'Given a saved order of three items totalling 42.00 when the page reloads then the total shows 42.00'
        for name in ('Scenario', 'Scenarios (one case)', '场景'):
            for text, lacking in (('Given 1 order When it reloads Then it shows 42', False),
                                  ('Given 1 order When it reloads Then it shows the total', True),
                                  ('Given an order When it reloads Then it shows 42', True),
                                  ('假如 1 条验收写着 THEN 42，当读取，那么列出它', True)):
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
        for record in (': failed at deadbeef; first run', ': failed at HEAD', ': fails at deadbeef', ':deadbeef'):
            with self.subTest(record=record):
                self.assertEqual(machine_gaps(self.changed((written, f'`test_newer_total_wins`{record}')), None)[0],
                                 [f'T-2 has a first check whose record is not read: test_newer_total_wins{record}'])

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
                ('| 编号 | 步骤 | 标准 | 谁查 |\n|---|---|---|---|\n| A-1 |',
                 '| 编号（旧） | 步骤 | 标准 | 谁查 |\n|---|---|---|---|\n| A1 |', ["'A1' is not an ID such as S-1"])):
            with self.subTest(gaps=gaps):
                self.assertEqual(machine_gaps(self.changed((old, new)), None)[0], gaps)

    def test_a_column_named_twice_is_listed(self):
        """S-106: the second would hide the first."""
        for old, new, name in (('| 编号 | 步骤 | 标准 | 谁查 |', '| 编号 | 步骤 | 谁查 | 谁查 |', '谁查'),
                               ('| 复审 | A-1 | A-4 |', '| 复审 | A-4 | A-4 |', 'A-4')):
            with self.subTest(name=name):
                self.assertEqual(machine_gaps(self.changed((old, new)), None)[0], [f'a table names its {name} column twice'])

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
                ('| 不适用：nothing unwanted can happen |', '| 不适用 |', 'T-1 has no answer for A-4'),
                (column, column + '\n| A-5 | Spec | another | 复审 |', 'the review answers have no column for A-5'),  # S-92
                ('[#1](https://example.invalid/pull/1)', '', 'V-1 names no pull request such as #1')):
            with self.subTest(new=new):
                self.assertEqual(answer_gaps(self.changed((old, new))), [gap])
        self.assertEqual(answer_gaps(self.changed(('| V-1 | T-1 |', '| V-1 | T-9 |'))),
                         ['V-1 names T-9, which this plan lacks', 'T-1 has no review answers'])
        self.assertEqual(answer_gaps(self.changed((row, row + '\n' + row.replace('V-1', 'V-2')))), ['T-1 is answered twice'])
        waiting = row.replace('V-1 | T-1', 'V-2 | T-2').replace('| 过 | 不适用', '| 不过 | 不适用')
        self.assertEqual(answer_gaps(self.changed((row, row + '\n' + waiting))), [])  # T-2 has not landed
        self.assertEqual(answer_gaps(self.changed(('| ID | 任务 | 复审 |', '| 编号 | 任务 | 复审 |'))), [])


class Revisions(unittest.TestCase):
    """C-2 and D-2 on a small repository: a commit before there was a plan, one with the plan and the failing check,
    and one with the change."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        guide = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
        found = re.search(r'\n(`{3,})markdown\n(<!-- pws:plan -->\n[\s\S]*?\n<!-- /pws:plan -->)\n\1\n', guide)
        cls.page = '# Orders\n\n' + found.group(2) + '\n'
        cls.run_git('init', '-q')
        cls.unplanned = cls.commit('src/total.py', '')
        cls.failed = cls.commit('src/total.py', 'total = None\n', PAGE, cls.page)
        cls.passed = cls.commit('src/total.py', 'total = 42\n')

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
        self.assertEqual(self.gaps(self.failed, '0' * 10), [f"T-1 names {'0' * 10}, which is no commit here"])
        for failed in (self.failed, self.passed):  # the same commit, and the two the wrong way round
            with self.subTest(failed=failed):
                self.assertEqual(self.gaps(failed, self.failed), [f'T-1 fails at {failed}, which is not before {self.failed}'])

    def test_a_scenario_or_requirement_added_after_the_check_needs_a_feedback_row(self):
        third = '| S-3 | R-1 | Given 1 order when it is saved then 1 total shows |\n'
        late = (('| S-2 | R-1 | Given', third + '| S-2 | R-1 | Given'), ('| R-1 | S-1 |', '| R-1 | S-1、S-3 |'))
        self.assertEqual(self.gaps(self.failed, self.passed, *late),
                         [f'T-1 names S-3, which the plan at {self.failed} lacks and no feedback row of its own adds'])
        decision = '| nothing to change | 不反哺 | |'
        self.assertEqual(self.gaps(self.failed, self.passed, *late, (decision, '| a case | 补充 S-3 | |')), [])
        # S-99: a scenario made tighter, or added for another task, was not added for this one
        for row in ('| a case | 收紧 S-3 | |', decision + '\n| F-2 | T-2 | a case | 补充 S-3 | |'):
            with self.subTest(row=row):
                self.assertEqual(self.gaps(self.failed, self.passed, *late, (decision, row)),
                                 [f'T-1 names S-3, which the plan at {self.failed} lacks and no feedback row of its own adds'])
        second = '| R-2 | An order can be printed | WHEN the user prints THEN one page comes out |\n'
        for row in (decision, '| a case | 补充 R-2 | |'):  # only a scenario may follow the check
            with self.subTest(row=row):
                self.assertEqual(self.gaps(self.failed, self.passed, ('| R-1 | An order', second + '| R-1 | An order'),
                                           ('| R-1 | S-1 |', '| R-1、R-2 | S-1 |'), (decision, row)),
                                 [f'T-1 names R-2, which the plan at {self.failed} lacks'])

    def test_a_check_that_failed_before_there_was_a_plan_lacks_all_it_names(self):
        self.assertEqual(self.gaps(self.unplanned, self.passed),
                         [f'T-1 names R-1, which the plan at {self.unplanned} lacks',
                          f'T-1 names S-1, which the plan at {self.unplanned} lacks and no feedback row of its own adds'])

    def test_a_failure_recorded_before_landing_is_looked_up_too(self):
        written = ('`test_newer_total_wins`, written first', f"`test_newer_total_wins`: failed at {'0' * 10}")
        self.assertEqual(self.gaps(self.failed, self.passed, written), [f"T-2 names {'0' * 10}, which is no commit here"])


if __name__ == '__main__':
    unittest.main()
