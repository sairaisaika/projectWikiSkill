"""A stage plan kept in a project's own wiki is read without a marker and without changing the page (R-14, R-21, T-70).

The manifest names the page under `plans`; `adopt` finds such pages and, with --write, names them. `check` reads the
page's tasks, written as task headings or as T-n rows, and reports their trace under `declared`, which never changes
the exit code or ready."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_plan_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

# A plan in the shape of the Superpowers writing-plans skill: a heading per task, labels in bold, step checkboxes.
STAGE_PLAN = '''# Export, stage 2: Implementation Plan

**Goal:** write the report rows to a file.

The rows are written in `src/export.py` by `write_rows`.

### Task 1: The reader

**Files:**
- Create: `src/reader.py`

- [ ] **Step 1: Write the failing test**

### Task 2: The writer

**Files:**
- Modify: `src/export.py`

- [ ] **Step 1: Write the failing test**

### Task 3: The report

- [ ] **Step 1: Write the failing test**

## Not in this plan

Nothing else.
'''

TRACED_PLAN = '''# Export, stage 3

| ID | Requirement | Acceptance |
|---|---|---|
| R-1 | Rows survive a reload | WHEN the file is read again THEN it holds the same rows |

| ID | Requirement | Scenario |
|---|---|---|
| S-1 | R-1 | Given 2 rows, when the file is read again, then it holds 2 rows |

### Task 1: The reader

**Scenarios:** S-1
**First check:** `test_reads_rows`: failed at a1b2c3d, passed at e4f5a6b
**Stage and gate:** current stage; gate: tests
**State:** in source

### Task 2: The writer

**Scenarios:** S-9

```markdown
**First check:** `test_inside_a_fence`
```

### Task 3: The report

**场景：** S-1
**先写的检查：** `test_report`
**阶段和门：** next stage; gate: tests
**状态：** 已入源码

### Task 4: Not started

- [ ] **Step 1: Write the failing test**
'''


class NativePlanCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = (Path(temp.name) / 'project').resolve()
        self.put('src/export.py', 'def write_rows(rows):\n    return len(rows)\n')

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([*args, '--root', str(self.root)])
        return code, json.loads(output.getvalue())

    def digest(self, name):
        return hashlib.sha256((self.root / name).read_bytes()).hexdigest()

    def checked(self):
        code, report = self.call('build')
        self.assertEqual(code, 0, report)
        return self.call('check')


class AdoptedStagePlan(NativePlanCase):
    def test_adopt_reads_a_native_stage_plan(self):
        """S-4: a native stage plan of 3 tasks without a plan marker; after adopt derives the manifest, check lists
        what each task lacks and the page's SHA-256 is unchanged."""
        self.put('wiki/stage-2.md', STAGE_PLAN)
        before = self.digest('wiki/stage-2.md')
        code, report = self.call('adopt')
        self.assertEqual(code, 0, report)
        found = next(row for row in report['checklist'] if row['id'] == 'plans')
        self.assertFalse(found['ok'])
        self.assertEqual(found['items'], [{'page': 'wiki/stage-2.md', 'tasks': 3}])
        code, written = self.call('adopt', '--write')
        self.assertEqual(code, 0, written)
        self.assertEqual(written['plans_added'], ['wiki/stage-2.md'])
        manifest = json.loads((self.root / 'docs/wiki/routes.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['plans'], [{'page': 'wiki/stage-2.md'}])
        code, report = self.checked()
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['declared'], [
            {'page': 'wiki/stage-2.md', 'tasks': 3, 'notes': [],
             'trace': {'traced': 0, 'untraced': ['Task 1', 'Task 2', 'Task 3'], 'missing': []}}])
        self.assertEqual(self.digest('wiki/stage-2.md'), before)
        code, again = self.call('adopt')
        self.assertTrue(next(row for row in again['checklist'] if row['id'] == 'plans')['ok'])


class DeclaredPlanTrace(NativePlanCase):
    def declare(self, page, content, **extra):
        self.put(page, content)
        self.put('docs/wiki/routes.json', json.dumps({
            'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'plans': [
                {'page': page, **extra}], 'routes': [
                {'id': 'export', 'title': 'export', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
                 'evidence': {'implementation': 'implemented'}, 'docs': ['wiki/other.md'],
                 'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the code', 'path': 'src/export.py',
                              'symbol': 'write_rows'}]}]}))
        self.put('wiki/other.md', '# Other\n\nThe rows are written by `write_rows` in `src/export.py`.\n')

    def declared(self, page, content):
        self.declare(page, content)
        code, report = self.checked()
        self.assertEqual(code, 0, report)  # reported only
        self.assertTrue(report['ready'], report)
        return report['plan_sections']['declared'][0]

    def test_labels_in_each_task_section_are_read(self):
        plan = self.declared('wiki/stage-3.md', TRACED_PLAN)
        self.assertEqual(plan['tasks'], 4)
        self.assertEqual(plan['trace'], {'traced': 3, 'untraced': ['Task 4'], 'missing': [
            'Task 2 has no first check', 'Task 2 has no stage and gate',
            'Task 2 names a scenario this plan lacks: S-9',
            'Task 3 is in source without where its first check failed and passed']})

    def test_task_rows_of_a_table_are_read_too(self):
        page = ('# Stage\n\n| ID | Outcome | Requirements | State | Scenarios | First check | Stage and gate |\n'
                '|---|---|---|---|---|---|---|\n'
                '| T-1 | Reader | R-1 | proposed | | `test_reads` | next stage; gate: tests |\n'
                '| T-2 | Writer | R-1 | proposed | | | |\n')
        plan = self.declared('wiki/stage.md', page)
        self.assertEqual(plan['tasks'], 2)
        self.assertEqual(plan['trace'], {'traced': 1, 'untraced': ['T-2'], 'missing': ['T-1 has no scenarios']})

    def test_a_declared_page_that_is_gone_is_noted(self):
        self.declare('wiki/stage.md', STAGE_PLAN)
        (self.root / 'wiki/stage.md').unlink()
        code, report = self.checked()
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['declared'], [
            {'page': 'wiki/stage.md', 'tasks': 0, 'notes': ['the page does not exist'],
             'trace': {'traced': 0, 'untraced': [], 'missing': []}}])

    def test_a_page_named_in_plans_must_be_a_project_markdown_page_named_once(self):
        for plans in ([{'page': 'wiki/a.md'}, {'page': 'wiki/a.md'}], [{'page': '../a.md'}], [{'page': 'wiki/a.txt'}],
                      [{'page': '/a.md'}], [{'page': 'wiki\\a.md'}], [{}], ['wiki/a.md'], {'page': 'wiki/a.md'}):
            with self.subTest(plans=plans):
                self.put('docs/wiki/routes.json', json.dumps({'schema_version': 2, 'project': 'demo', 'routes': [],
                                                               'plans': plans}))
                with self.assertRaises(wiki.Invalid):
                    wiki.load(self.root)


if __name__ == '__main__':
    unittest.main()
