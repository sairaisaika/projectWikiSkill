"""check reads marked plan sections on cited Wiki pages: requirements with acceptance, a diagram, traced task rows."""
import contextlib
import html
import importlib.util
import io
import json
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('plan_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

GOOD = '''# Orders

## Plan
<!-- pws:plan -->
| ID | Requirement | Acceptance |
|---|---|---|
| R-1 | Customers see a summary card | WHEN an order has items THE card SHALL list each item |
| R-2 | The card loads fast | WHEN the page opens THEN the card renders within 200 ms |

```mermaid
flowchart LR
  T-1 --> T-2
```

| ID | Outcome | Requirements | Depends on | State | Evidence |
|---|---|---|---|---|---|
| T-1 | Card component | R-1 | none | verified | abc1234 |
| T-2 | Cached totals | R-2 | T-1 | proposed | |
<!-- /pws:plan -->
'''


def manifest(pages=('docs/wiki/orders.md',)):
    return {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
        {'id': 'orders', 'title': 'orders', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
         'evidence': {'implementation': 'implemented'}, 'docs': list(pages),
         'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the code', 'path': 'src/orders.py',
                      'symbol': 'total'}]}]}


class PlanCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.put('src/orders.py', 'def total(items):\n    return sum(items)\n')
        self.put('docs/wiki/routes.json', json.dumps(manifest()))

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def check(self, page):
        self.put('docs/wiki/orders.md', page)
        with contextlib.redirect_stdout(io.StringIO()):
            wiki.main(['build', '--root', str(self.root)])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main(['check', '--root', str(self.root)])
        return code, json.loads(output.getvalue())

    def passes(self, page):
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['plans'][0]['problems'], [])

    def problems(self, page):
        code, report = self.check(page)
        self.assertEqual(code, 1, report)
        self.assertFalse(report['ready'])
        return report['plan_sections']['plans'][0]['problems']


class Plans(PlanCase):
    def test_a_complete_plan_passes_and_is_counted(self):
        code, report = self.check(GOOD)
        self.assertEqual(code, 0, report)
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((plan['page'], plan['requirements'], plan['tasks'], plan['diagrams'], plan['problems']),
                         ('docs/wiki/orders.md', 2, 2, 1, []))
        self.assertTrue(report['plan_sections']['ready'])
        self.assertEqual(report['plan_sections']['unmarked'], [])

    def test_a_plan_without_a_diagram_fails(self):
        page = GOOD.replace('```mermaid\nflowchart LR\n  T-1 --> T-2\n```\n', '')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_an_image_counts_as_a_diagram(self):
        page = GOOD.replace('```mermaid\nflowchart LR\n  T-1 --> T-2\n```\n', '![milestones](plan.svg)\n')
        self.assertEqual(self.check(page)[0], 0)

    def test_a_requirement_needs_acceptance_criteria(self):
        page = GOOD.replace('| WHEN the page opens THEN the card renders within 200 ms |', '| |')
        self.assertEqual(self.problems(page), ['R-2 has no acceptance criteria'])

    def test_a_requirement_table_needs_an_acceptance_column(self):
        page = GOOD.replace('| ID | Requirement | Acceptance |', '| ID | Requirement | Notes |')
        self.assertEqual(self.problems(page), ['requirement table has no acceptance column'])

    def test_a_task_must_trace_to_a_requirement_in_the_plan(self):
        page = GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | R-9 |')
        self.assertEqual(self.problems(page), ['T-2 names no requirement of this plan'])

    def test_a_task_state_must_be_known(self):
        page = GOOD.replace('| T-1 | proposed |', '| T-1 | done |')
        self.assertEqual(self.problems(page), ["T-2 state 'done' is not proposed, accepted, in source, deployed, "
                                               "verified or dropped"])

    def test_a_verified_task_needs_evidence(self):
        page = GOOD.replace('| verified | abc1234 |', '| verified | |')
        self.assertEqual(self.problems(page), ['T-1 is verified without evidence'])

    def test_a_plan_needs_requirements_and_tasks(self):
        page = '# Orders\n\n<!-- pws:plan -->\n![m](m.svg)\n<!-- /pws:plan -->\n'
        self.assertEqual(self.problems(page), ['no requirement rows (R-n)', 'no task rows (T-n)'])

    def test_an_unclosed_marker_is_reported(self):
        page = GOOD.replace('<!-- /pws:plan -->\n', '')
        self.assertIn('plan marker is not closed', self.problems(page))

    def test_chinese_headers_and_states_are_read(self):
        page = (GOOD.replace('| ID | Requirement | Acceptance |', '| ID | 需求 | 验收标准 |')
                .replace('| ID | Outcome | Requirements | Depends on | State | Evidence |',
                         '| ID | 结果 | 需求 | 依赖 | 状态 | 依据 |')
                .replace('| verified | abc1234 |', '| 已验证 | abc1234 |').replace('| proposed | |', '| 提议 | |'))
        self.assertEqual(self.check(page)[0], 0)

    def test_rows_and_images_inside_other_code_blocks_are_not_read(self):
        page = GOOD.replace('```mermaid\nflowchart LR\n  T-1 --> T-2\n```\n',
                            '```text\n![x](y.svg)\n| T-3 | Fake | R-9 | | bogus | |\n```\n')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_an_unmarked_plan_heading_is_listed_without_failing(self):
        code, report = self.check('# Orders\n\n## Plan\n\n| ID | Outcome |\n|---|---|\n| P1 | x |\n')
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['unmarked'], [{'page': 'docs/wiki/orders.md', 'line': 3, 'heading': 'Plan'}])
        self.assertEqual(report['plan_sections']['plans'], [])

    def test_a_marker_under_a_subheading_marks_the_plan_heading(self):
        page = GOOD.replace('## Plan\n<!-- pws:plan -->', '## Plan\n\n### Rows\n<!-- pws:plan -->') + '\n## Roadmap\n'
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['unmarked'], [{'page': 'docs/wiki/orders.md', 'line': 23, 'heading': 'Roadmap'}])

    def test_a_page_no_route_cites_is_not_read(self):
        self.put('docs/wiki/other.md', GOOD.replace('| abc1234 |', '| |'))
        code, report = self.check('# Orders\n')
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)


MERMAID = '```mermaid\nflowchart LR\n  T-1 --> T-2\n```\n'


class MarkdownForms(PlanCase):
    """Tables, fences, images and states as CommonMark and GitHub tables define them."""

    def test_a_longer_fence_is_closed_only_by_an_equal_or_longer_one(self):
        page = '# Orders\n\n````markdown\n```\n<!-- pws:plan -->\n```\n````\n'
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)

    def test_a_four_backtick_mermaid_block_counts(self):
        page = GOOD.replace(MERMAID, '````mermaid\nflowchart LR\n  A --> B\n````\n')
        self.assertEqual(self.check(page)[0], 0)

    def test_an_empty_mermaid_block_is_not_a_diagram(self):
        page = GOOD.replace(MERMAID, '```mermaid\n\n```\n')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_rows_must_begin_with_a_pipe(self):
        lines = [line.strip('|').strip() if line.startswith('|') else line for line in GOOD.split('\n')]
        self.assertEqual(self.problems('\n'.join(lines)), ['no requirement rows (R-n)', 'no task rows (T-n)'])

    def test_rows_without_a_delimiter_row_are_not_a_table(self):
        page = '\n'.join(line for line in GOOD.split('\n') if not line.startswith('|---'))
        self.assertEqual(self.problems(page), ['no requirement rows (R-n)', 'no task rows (T-n)'])

    def test_a_column_is_matched_by_its_whole_header(self):
        page = GOOD.replace('| ID | Outcome |', '| ID | Statement |')
        self.assertEqual(self.check(page)[0], 0)

    def test_an_evidence_like_header_is_not_the_evidence_column(self):
        page = (GOOD.replace('| Depends on | State | Evidence |', '| Evidence required | State | Evidence |')
                .replace('| none | verified | abc1234 |', '| yes | verified | |'))
        self.assertEqual(self.problems(page), ['T-1 is verified without evidence'])

    def test_an_image_in_inline_code_is_not_a_diagram(self):
        page = GOOD.replace(MERMAID, 'Write `![milestones](plan.svg)` to add one.\n')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_a_reference_image_counts(self):
        page = GOOD.replace(MERMAID, '![milestones][graph]\n') + '\n[graph]: plan.svg\n'
        self.assertEqual(self.check(page)[0], 0)

    def test_a_reference_image_without_its_label_is_not_a_diagram(self):
        page = GOOD.replace(MERMAID, '![milestones][graph]\n')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_a_fence_of_the_other_character_does_not_close_a_block(self):
        page = '# Orders\n\n```text\n~~~\n<!-- pws:plan -->\n```\n'
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)

    def test_a_state_must_be_a_whole_token(self):
        page = GOOD.replace('| proposed | |', '| proposedish | |')
        self.assertEqual(self.problems(page), ["T-2 state 'proposedish' is not proposed, accepted, in source, "
                                               "deployed, verified or dropped"])

    def test_a_state_may_carry_a_note_after_punctuation(self):
        page = GOOD.replace('| verified | abc1234 |', '| verified (2026-12-10) | abc1234 |').replace(
            '| proposed | |', '| 提议，等批准 | |')
        self.assertEqual(self.check(page)[0], 0)

    def test_a_second_opening_marker_is_reported(self):
        page = GOOD.replace('| ID | Outcome |', '<!-- pws:plan -->\n| ID | Outcome |')
        self.assertIn('plan marker opened again before it was closed', self.problems(page))

    def test_a_closing_marker_without_an_opening_one_is_reported(self):
        code, report = self.check('# Orders\n\n<!-- /pws:plan -->\n')
        self.assertEqual(code, 1, report)
        self.assertEqual(report['plan_sections']['plans'][0]['problems'], ['closing plan marker without an opening one'])

    def test_nested_unmarked_headings_are_all_listed(self):
        code, report = self.check('# Roadmap\n\n## Plan\n\ntext\n')
        self.assertEqual(code, 0, report)
        self.assertEqual([entry['heading'] for entry in report['plan_sections']['unmarked']], ['Roadmap', 'Plan'])

    def test_a_marker_marks_every_heading_that_encloses_it(self):
        page = '# Roadmap\n\n' + GOOD.replace('# Orders\n\n', '')
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['unmarked'], [])



class GitHubRendering(PlanCase):
    """Cases checked against GitHub's GFM renderer: what GitHub shows as a table, image, diagram or heading."""

    def test_indented_code_is_not_read(self):
        page = '# Orders\n\nExample:\n\n    <!-- pws:plan -->\n    text\n    <!-- /pws:plan -->\n'
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)

    def test_cells_past_the_header_width_do_not_trace(self):
        page = GOOD.replace('| T-2 | Cached totals | R-2 | T-1 | proposed | |',
                            '| T-2 | Cached totals | R-9 | T-1 | proposed | | R-1 |')
        self.assertEqual(self.problems(page), ['T-2 names no requirement of this plan'])

    def test_a_code_block_ends_a_table(self):
        page = GOOD.replace('|---|---|---|---|---|---|\n', '|---|---|---|---|---|---|\n```text\nx\n```\n')
        self.assertEqual(self.problems(page), ['no task rows (T-n)'])

    def test_a_comment_line_ends_a_table(self):
        page = GOOD.replace('|---|---|---|---|---|---|\n', '|---|---|---|---|---|---|\n<!-- note -->\n')
        self.assertEqual(self.problems(page), ['no task rows (T-n)'])

    def test_a_table_in_a_raw_html_block_is_not_read(self):
        page = GOOD.replace('| ID | Outcome |', '<div>\n| ID | Outcome |')
        # the closing marker below the table is inside the same HTML block, so it is not a marker either
        self.assertEqual(self.problems(page), ['plan marker is not closed', 'no task rows (T-n)'])

    def test_a_table_in_a_list_item_is_not_read(self):
        page = GOOD.replace('| ID | Outcome |', '- Tasks\n\n    | ID | Outcome |')
        self.assertEqual(self.problems(page), ['no task rows (T-n)'])

    def test_a_fenced_example_in_a_list_item_is_code(self):
        page = '# Orders\n\n- Example:\n\n    ```markdown\n    <!-- pws:plan -->\n    ```\n'
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)

    def test_a_table_needs_a_blank_line_before_it(self):
        page = GOOD.replace('| ID | Requirement | Acceptance |', 'Requirements:\n| ID | Requirement | Acceptance |')
        self.assertIn('no requirement rows (R-n)', self.problems(page))

    def test_a_line_that_leaves_a_list_item_closes_its_fence(self):
        # checked against GitHub's renderer: the marker is outside the list item, so the fence ends before it
        page = '# Orders\n\n- Example:\n\n    ```\n<!-- pws:plan -->\n    ```\n'
        code, report = self.check(page)
        self.assertEqual(code, 1, report)
        self.assertIn('plan_sections', report)
        inside = '# Orders\n\n- Example:\n\n    ```\n    <!-- pws:plan -->\n    ```\n'
        code, report = self.check(inside)
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)

    def test_an_indented_closing_fence_does_not_end_the_code(self):
        page = GOOD.replace(MERMAID, '```text\nx\n    ```\n![m](plan.svg)\n```\n')
        self.assertIn('no diagram (a mermaid block or an image)', self.problems(page))
        example = '# Orders\n\n```text\nx\n    ```\n<!-- pws:plan -->\n```\n'
        code, report = self.check(example)
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)

    def test_a_pre_block_runs_to_its_closing_tag(self):
        tasks = GOOD[GOOD.index('| ID | Outcome'):GOOD.index('<!-- /pws:plan -->')]
        page = GOOD.replace(tasks, '<pre>\n\n' + tasks + '\n</pre>\n')
        self.assertIn('no task rows (T-n)', self.problems(page))

    def test_a_comment_does_not_hide_a_cell_boundary(self):
        page = GOOD.replace('| ID | Requirement | Acceptance |', '| ID | Requirement | Ac<!-- | -->ceptance |')
        self.assertIn('no requirement rows (R-n)', self.problems(page))

    def test_an_image_needs_valid_link_syntax(self):
        for diagram in ('![m](plan.svg garbage)\n', '<img src="plan.svg"\n', '<img src="plan.svg" alt="m"\n>\n',
                        '![m][g]\n\n[g]: plan.svg garbage\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))
        for diagram in ('![m](plan.svg "title")\n', "![m](plan.svg 'title')\n", '![m](plan.svg (title))\n',
                        '![m][g]\n\n[g]: plan.svg "title"\n', '<img alt="m" src="plan.svg">\n'):
            with self.subTest(diagram=diagram):
                self.passes(GOOD.replace(MERMAID, diagram))

    def test_only_wrapping_emphasis_is_removed(self):
        for state in ('pro_posed', 've*rified', 'pro`posed'):
            with self.subTest(state=state):
                page = GOOD.replace('| proposed |', '| ' + state + ' |')
                self.assertTrue(any('is not proposed' in problem for problem in self.problems(page)))
        for state in ('_proposed_', '**proposed**', '`proposed`', '*__proposed__*'):
            with self.subTest(state=state):
                self.passes(GOOD.replace('| proposed |', '| ' + state + ' |'))
        self.assertIn('no requirement rows (R-n)', self.problems(GOOD.replace('| R-1 |', '| R_-1 |').replace('| R-2 |', '| R-_2 |')))

    def test_a_comment_on_a_heading_line(self):
        code, report = self.check('# Orders\n\n## Roadmap <!-- note -->\n\nLater.\n\n## Plan <!-- a\nb -->\n\nText.\n')
        self.assertEqual(code, 0, report)
        self.assertEqual([entry['heading'] for entry in report['plan_sections']['unmarked']], ['Roadmap'])

    def test_hidden_content_names_no_requirement(self):
        for cell in ('<!-- R-2 -->', '<span title="R-2"></span>', '<?R-2?>'):
            with self.subTest(cell=cell):
                page = GOOD.replace(
                    '| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | ' + cell + ' |')
                self.assertIn('T-2 names no requirement of this plan', self.problems(page))
        self.passes(GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | `R-2` |'))

    def test_character_references_are_read_as_shown(self):
        for empty in ('&#32;', '&#160;', '&#x200B;', '&ZeroWidthSpace;', '&#9;'):
            with self.subTest(empty=empty):
                page = GOOD.replace('| verified | abc1234 |', '| verified | ' + empty + ' |')
                self.assertIn('T-1 is verified without evidence', self.problems(page))
        self.passes(GOOD.replace('| proposed |', '| &#112;roposed |'))

    def test_a_definition_cannot_interrupt_a_paragraph(self):
        page = GOOD.replace(MERMAID, '![m][g]\n\nDiagram location:\n[g]: plan.svg\n')
        self.assertIn('no diagram (a mermaid block or an image)', self.problems(page))
        self.passes(GOOD.replace(MERMAID, '![m][g]\n\n[g]: plan.svg\n[h]: other.svg\n'))
        self.passes(GOOD.replace(MERMAID, '![m][h]\n\n[g]: plan.svg\n[h]: other.svg\n'))

    def test_escaped_or_quoted_img_is_not_a_diagram(self):
        for diagram in ('\\<img src="plan.svg">\n', '<div title="<img src=plan.svg>"></div>\n',
                        'see <span title="<img src=plan.svg>">x</span>\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))

    def test_code_is_shown_as_written(self):
        for state in ('`<b>proposed</b>`', '`_proposed_`', '\\_proposed\\_'):
            with self.subTest(state=state):
                page = GOOD.replace('| proposed |', '| ' + state + ' |')
                self.assertTrue(any('is not proposed' in problem for problem in self.problems(page)))
        self.passes(GOOD.replace('| proposed |', '| <b>proposed</b> |'))

    def test_links_show_their_text(self):
        for empty in ('[](#a)', '[<!-- x -->](#a)', '<b> </b> [ ](#a)'):
            with self.subTest(empty=empty):
                page = GOOD.replace('| verified | abc1234 |', '| verified | ' + empty + ' |')
                self.assertIn('T-1 is verified without evidence', self.problems(page))
        self.passes(GOOD.replace('| abc1234 |', '| [abc1234](https://example.org/commit) |'))
        self.passes(GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | [R-2](#r-2) |'))

    def test_forms_github_shows_as_text(self):
        # each checked against GitHub's renderer: a closing tag with attributes is text, an undefined reference
        # link is text, a code span ends at a paragraph, a comment in an HTML block hides its img
        self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, '</img src="plan.svg">\n')))
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '<div><!-- <img src="plan.svg"> --></div>\n')))
        self.passes(GOOD.replace(MERMAID, 'Use ` here.\n\n![m](plan.svg)\n\nAnd ` there.\n'))
        self.passes(GOOD.replace('| abc1234 |', '| [ ][x] |'))
        self.passes(GOOD.replace('| abc1234 |', '| </span title="x"> |'))

    def test_reference_links_use_the_pages_definitions(self):
        defined = GOOD.replace(MERMAID, MERMAID + '\n[proof]: https://example.org\n')
        page = defined.replace('| verified | abc1234 |', '| verified | [ ][proof] |')
        self.assertIn('T-1 is verified without evidence', self.problems(page))
        page = defined.replace('| WHEN the page opens THEN the card renders within 200 ms |', '| [][proof] |')
        self.assertIn('R-2 has no acceptance criteria', self.problems(page))
        self.passes(defined.replace('| abc1234 |', '| [abc1234][proof] |'))

    def test_escaped_delimiters_do_not_close_an_image(self):
        for diagram in ('![m\\](plan.svg)\n', '![m](plan.svg\\)\n', '![m](plan.svg "t\\")\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))

    def test_instructions_cdata_and_declarations_run_to_their_end(self):
        tasks = GOOD[GOOD.index('| ID | Outcome'):GOOD.index('<!-- /pws:plan -->')]
        for start, end in (('<?hidden', '?>'), ('<![CDATA[', ']]>'), ('<!X', '>')):
            with self.subTest(start=start):
                page = GOOD.replace(tasks, start + '\n\n' + tasks + '\n' + end + '\n')
                self.assertIn('no task rows (T-n)', self.problems(page))

    def test_character_references_are_not_emphasis(self):
        for state in ('&#42;proposed&#42;', '&#95;proposed&#95;', '*proposed&#42;'):
            with self.subTest(state=state):
                page = GOOD.replace('| proposed |', '| ' + state + ' |')
                self.assertTrue(any('is not proposed' in problem for problem in self.problems(page)))

    def test_where_a_definition_counts(self):
        # each checked against GitHub's renderer
        self.passes(GOOD.replace(MERMAID, '![m][g]\n\n# Diagram location\n[g]: plan.svg\n'))
        self.passes(GOOD.replace(MERMAID, '![m][g]\n\n---\n[g]: plan.svg\n'))
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '| a |\n|---|\n| b |\n[g]: plan.svg\n\n![m][g]\n')))

    def test_a_block_that_closes_on_its_first_line_ends_there(self):
        # checked against GitHub's renderer: the table after a one-line instruction or declaration is shown
        tasks = GOOD[GOOD.index('| ID | Outcome'):GOOD.index('<!-- /pws:plan -->')]
        for line in ('<?x ?>', '<!X y>', '<![CDATA[ x ]]>'):
            with self.subTest(line=line):
                self.passes(GOOD.replace(tasks, line + '\n\n' + tasks))

    def test_two_dashes_do_not_close_a_paragraph(self):
        # checked against GitHub's renderer: "--" alone is paragraph text, so the definition below it is text too
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '![m][g]\n\n--\n[g]: plan.svg\n')))

    def test_labels_match_with_white_space_collapsed_and_case_folded(self):
        defined = GOOD.replace(MERMAID, MERMAID + '\n[Proof Link]: https://example.org\n')
        page = defined.replace('| verified | abc1234 |', '| verified | [ ][proof  link] |')
        self.assertIn('T-1 is verified without evidence', self.problems(page))
        self.passes(GOOD.replace(MERMAID, '![m][Plan  Diagram]\n\n[plan diagram]: plan.svg\n'))

    def test_lines_after_a_table_are_not_prose(self):
        for tail in ('B | ![m](plan.svg)',):
            with self.subTest(tail=tail):
                page = GOOD.replace(MERMAID, '| A |\n|---|\n' + tail + '\n')
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(page))
        self.passes(GOOD.replace(MERMAID, '| A |\n|---|\n| b |\n\n![m](plan.svg)\n'))

    def test_src_is_an_attribute_of_its_own(self):
        for diagram in ('<img title=" src=plan.svg ">\n', '<img alt="x src=plan.svg">\n', '<img data-x=src=plan.svg>\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))
        self.passes(GOOD.replace(MERMAID, '<img title="a" src=plan.svg alt=\'b\'>\n'))

    def test_an_image_github_empties_is_not_a_diagram(self):
        # checked against GitHub's renderer: a target that is only a fragment or a query, or names a scheme other
        # than http or https, is emptied
        for diagram in ('![m](#)\n', '![m](#x)\n', '![m](?q)\n', '![m](javascript:x)\n', '<img src="#">\n',
                        '<img src="mailto:a@b">\n', '![m][g]\n\n[g]: #x\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))
        self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, '![m](<#x>)\n')))
        for diagram in ('![m](/a.svg)\n', '![m](https://example.org/a.svg)\n', '![m](<a b.svg>)\n', '<img src="./a.svg">\n',
                        '<img src="a b.svg">\n', '![m](< plan.svg >)\n'):
            with self.subTest(diagram=diagram):
                self.passes(GOOD.replace(MERMAID, diagram))
        page = GOOD.replace(MERMAID, MERMAID + '\n[g]: #x\n').replace('| verified | abc1234 |', '| verified | ![m](#) ![m][g] |')
        self.assertIn('T-1 is verified without evidence', self.problems(page))

    def test_a_definition_shows_nothing_and_the_first_one_counts(self):
        # checked against GitHub's renderer
        for diagram in ('[unused]: plan.svg "![m](plan.svg)"\n', '[unused]: plan.svg\n"![m](plan.svg)"\n',
                        '![m][g]\n\n[g]: #x\n[g]: plan.svg\n', '![m][g]\n\n[g]: plan.svg\n| a |\n|---|\n| b |\n',
                        '![m][g]\n\n[g]: plan.svg\n[h]: a.svg\n| a |\n|---|\n| b |\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))
        for diagram in ('![m][g]\n\n[g]: plan.svg\n[g]: #x\n', '![m][g]\n\n[g]: plan.svg\n\n| a |\n|---|\n| b |\n',
                        '![m][g]\n\n[g]: plan.svg\nfoo\n'):
            with self.subTest(diagram=diagram):
                self.passes(GOOD.replace(MERMAID, diagram))

    def test_a_fence_github_does_not_open_does_not_hide_a_plan(self):
        # checked against GitHub's renderer: a fence line indented four spaces at the top level is indented code,
        # and a fence line inside an HTML block is part of that block; neither runs on over the plan below
        broken = GOOD.replace(MERMAID, '')
        for before in ('    ```\n\n', '<div>\n```\n</div>\n\n', '- item\n\nPara\n\n    ```\n\n'):
            with self.subTest(before=before):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(before + broken))

    def test_an_img_inside_an_attribute_across_lines_is_not_an_image(self):
        # checked against GitHub's renderer: the img text is inside the title attribute
        for diagram in ('<div title="\n<img src=plan.svg>\n"></div>\n', 'Text <span title="\n<img src=plan.svg>\n">x</span>\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))

    def test_a_fence_closed_inside_a_list_item_does_not_hide_a_later_plan(self):
        # checked against GitHub's renderer: the fence closes inside the item and the image below is shown
        example = '- Example:\n\n    ```text\n    example\n    ```\n\n'
        self.assertIn('no diagram (a mermaid block or an image)', self.problems(example + GOOD.replace(MERMAID, '')))
        # checked against GitHub's renderer: a closing fence indented less than the item's content leaves the item
        # and opens a new fence, which runs to the diagram's closing fence and hides the opening marker
        self.assertIn('closing plan marker without an opening one', self.problems('- a\n\n  ```\n  x\n ```\n\n' + GOOD))
        unclosed = '- Example:\n\n    ```text\n    example\n\n'
        self.assertIn('no diagram (a mermaid block or an image)', self.problems(unclosed + GOOD.replace(MERMAID, '')))

    def test_fences_inside_list_items_are_measured_from_the_item(self):
        # checked against GitHub's renderer
        hidden = '- d\n\n    ```\n  ![m](plan.svg)\n    ```\n'  # a fence two columns into the item hides the image
        self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, hidden)))
        self.passes(GOOD.replace(MERMAID, '- d\n\n  ```\n  x\n     ```\n\n  ![m](plan.svg)\n'))  # closed three columns in
        self.passes(GOOD.replace(MERMAID, '- item\n\nPara\n\n    ```\n\n  ![m](plan.svg)\n'))  # the list has ended

    def test_a_quote_that_never_closes_hides_the_rest_of_the_html_block(self):
        # checked against GitHub's renderer: the img and the text after it are inside the title attribute
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '<div title="\n<img src=plan.svg>\n')))

    def test_code_that_starts_inside_a_container_is_code(self):
        # checked against GitHub's renderer: each image below is shown as code
        for diagram in ('- ~~~text\n  ![m](plan.svg)\n  ~~~\n', '>     ![m](plan.svg)\n', '-      ![m](plan.svg)\n',
                        '> ```\n> ![m](plan.svg)\n> ```\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))

    def test_code_inside_a_quote_ends_with_its_fence_or_the_quote(self):
        # checked against GitHub's renderer
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '> ~~~\n> ![m](plan.svg)\n> ~~~\n')))
        self.passes(GOOD.replace(MERMAID, '> ~~~\n> x\n> ~~~\n> ![m](plan.svg)\n'))
        self.passes(GOOD.replace(MERMAID, '> ~~~\n> x\n\n> ![m](plan.svg)\n'))

    def test_a_table_needs_a_blank_line_after_a_quote(self):
        # checked against GitHub's renderer: the rows continue the quote's paragraph
        page = GOOD.replace('| ID | Requirement |', '> note\n| ID | Requirement |', 1)
        self.assertIn('no requirement rows (R-n)', self.problems(page))

    def test_a_tag_does_not_run_over_a_blank_line(self):
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, 'Text <img\n\nsrc="plan.svg">\n')))

    def test_a_definition_the_reader_is_unsure_of_never_makes_an_image_count(self):
        # checked against GitHub's renderer: "2." cannot interrupt a paragraph, so this is text, not a definition
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, 'text\n2. [q]: plan.svg\n\n![m][q]\n')))

    def test_hidden_content_inside_a_quote_stays_hidden(self):
        # checked against GitHub's renderer: the image is inside a comment, or is raw text in an HTML block
        for diagram in ('> <!--\n> ![m](plan.svg)\n> -->\n', '> <div>\n> ![m](plan.svg)\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))
        self.passes(GOOD.replace(MERMAID, '> <div>\n\n> ![m](plan.svg)\n'))  # a new quote is read again

    def test_an_img_inside_a_processing_instruction_is_not_an_image(self):
        # checked against GitHub's renderer
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '<div><?x <img src="plan.svg"> ?></div>\n')))

    def test_only_ascii_white_space_separates_markup(self):
        # checked against GitHub's renderer: each of these is shown as text
        page = GOOD.replace('|---|---|---|\n| R-1', '|---\u00a0|---|---|\n| R-1', 1)
        self.assertIn('no requirement rows (R-n)', self.problems(page))
        state = GOOD.replace('| verified | abc1234 |', '| <b\u00a0>verified</b> | abc1234 |')
        self.assertTrue(any('is not proposed' in problem for problem in self.problems(state)))
        for diagram in ('<img\u00a0src="plan.svg">\n', '<img src="plan.svg" d\u00e9="x">\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))

    def test_a_split_definition_anywhere_on_the_page_is_reported(self):
        # checked against GitHub's renderer: definitions apply to the whole page
        page = GOOD.replace('| verified | abc1234 |', '| verified | [ ][proof] |') + '\n[proof]:\n /proof\n'
        self.assertIn('a reference definition split over lines: write it on one line', self.problems(page))

    def test_a_destination_may_hold_balanced_parentheses_and_angle_brackets(self):
        # checked against GitHub's renderer: each of these is a link that shows nothing
        for target in ('/proof(v1)', '/p(a(b(c)))', '/p<x>', '/p(a(b(c(d))))'):
            with self.subTest(target=target):
                page = GOOD.replace('| verified | abc1234 |', '| verified | [ ](' + target + ') |')
                self.assertTrue(any(problem.startswith('T-1') for problem in self.problems(page)))
        hidden = GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | [ ](/p(R-2)) |')
        self.assertTrue(any('R-2' in problem or 'T-2' in problem for problem in self.problems(hidden)))
        self.passes(GOOD.replace(MERMAID, '![m](plan(1).svg)\n'))
        for evidence in ('[proof](/p(a(b(c))))', '[proof](/p<x>)', '`a](b`'):  # read, so not reported
            with self.subTest(evidence=evidence):
                self.passes(GOOD.replace('| verified | abc1234 |', '| verified | ' + evidence + ' |'))

    def test_strikethrough_around_nothing_is_not_evidence(self):
        # checked against GitHub's renderer: ~~<span></span>~~ is an empty deletion
        page = GOOD.replace('| verified | abc1234 |', '| verified | ~~<span></span>~~ |')
        self.assertIn('T-1 is verified without evidence', self.problems(page))

    def test_a_definition_split_over_lines_is_reported(self):
        # checked against GitHub's renderer: each label is defined, so [ ][proof] is a link that shows
        # nothing and the image on the second line is a destination, not shown
        split = 'a reference definition split over lines: write it on one line'
        evidence = GOOD.replace('| verified | abc1234 |', '| verified | [ ][proof] |')
        for page in (evidence.replace(MERMAID, MERMAID + '\n[proof]:\n  /proof\n'),
                     evidence.replace(MERMAID, MERMAID + '\n> [proof]:\n> /proof\n'),
                     GOOD.replace(MERMAID, MERMAID + '\n[g]:\n  ![m](plan.svg)\n')):
            with self.subTest(page=page[-40:]):
                self.assertIn(split, self.problems(page))
                label = page[:page.index(']:')].count('\n') + 1
                self.assertEqual([(line, text, kind) for line, text, kind in wiki.plan_page(page)[0] if line in (label, label + 1)],
                                 [(label, '', 'split'), (label + 1, '', 'split')])  # neither line read
        self.passes(GOOD.replace(MERMAID, MERMAID + '\n[note]:\nsome prose\n'))  # text: no destination and title
        self.passes(GOOD.replace(MERMAID, MERMAID + '\nprose\n[note]:\n/note\n'))  # a definition cannot follow text

    def test_a_definition_needs_a_valid_destination(self):
        # checked against GitHub's renderer: these lines are text, so the label is not defined
        for definition in ('[g]: <plan.svg', '[g]: pl(an.svg', '[g]: pla)n.svg', '[g]: pl)a(n.svg'):
            with self.subTest(definition=definition):
                page = GOOD.replace(MERMAID, '![m][g]\n\n' + definition + '\n')
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(page))
        self.passes(GOOD.replace(MERMAID, '![m][g]\n\n[g]: pl(a)n.svg\n'))

    def test_only_spaces_and_tabs_make_a_blank_line(self):
        # checked against GitHub's renderer: a no-break space does not end the HTML block
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '<div>\n\u00a0\n![m](plan.svg)\n')))
        self.passes(GOOD.replace('<!-- pws:plan -->', '<!-- pws:plan -->\u00a0'))

    def test_an_unclosed_comment_in_a_row_is_text(self):
        # checked against GitHub's renderer: a row cannot open a comment that runs on, so <!-- is shown
        page = GOOD.replace('| verified | abc1234 |', '| verified | abc1234 <!-- |').replace('| proposed | |\n', '| bogus | |\n\n')
        self.assertTrue(any(problem.startswith("T-2 state 'bogus'") for problem in self.problems(page)))
        unsure = page.replace('| bogus | |', '| bogus | --> |')  # a paragraph would hide up to here
        self.assertTrue(any('unclosed comment' in problem for problem in self.problems(unsure)))

    def test_a_row_without_a_leading_pipe_is_a_row(self):
        # checked against GitHub's renderer: a line after a table is a row until a blank line or another block
        page = GOOD.replace('| T-2 | Cached totals | R-2 | T-1 | proposed | |', 'T-2 | Cached totals | R-2 | T-1 | bogus | |')
        self.assertTrue(any(problem.startswith("T-2 state 'bogus'") for problem in self.problems(page)))
        unsure = GOOD.replace('| T-2 | Cached totals | R-2 | T-1 | proposed | |', '- T-2 | Cached totals | R-2 | T-1 | bogus | |')
        self.assertTrue(any('directly after a table' in problem for problem in self.problems(unsure)))

    def test_tags_github_filters_are_shown_as_text(self):
        # checked against GitHub's renderer: <script> and <title> are escaped and shown; <b> is not
        for state in ('<script>proposed</script>', '<TITLE>proposed</TITLE>', 'proposed</script>'):
            with self.subTest(state=state):
                page = GOOD.replace('| proposed | |', f'| {state} | |')
                self.assertTrue(any('is not proposed' in problem for problem in self.problems(page)))
        self.passes(GOOD.replace('| proposed | |', '| <b>proposed</b> | |'))

    def test_only_markdown_line_endings_end_a_line(self):
        # checked against GitHub's renderer: a line separator does not split a table into rows
        page = GOOD.replace('| ID | Requirement | Acceptance |\n|---|', '| ID | Requirement | Acceptance |\u2028|---|')
        self.assertIn('no requirement rows (R-n)', self.problems(page))

    def test_emphasis_is_taken_off_a_state_only_where_github_pairs_it(self):
        # checked against GitHub's renderer: the leading * is shown when the closing run pairs with an inner one
        for state in ('*verified **verified**', '*verified *_verified_*'):
            with self.subTest(state=state):
                page = GOOD.replace('| verified | abc1234 |', f'| {state} | abc1234 |')
                self.assertTrue(any('is not proposed' in problem for problem in self.problems(page)))
        for state in ('***verified***', '*_verified_*'):
            with self.subTest(state=state):
                self.passes(GOOD.replace('| verified | abc1234 |', f'| {state} | abc1234 |'))

    def test_a_definition_inside_a_container_defines_its_label(self):
        # checked against GitHub's renderer: the quoted definition makes [ ][proof] a link that shows nothing
        page = '> [proof]: /proof\n\n' + GOOD.replace('| verified | abc1234 |', '| verified | [ ][proof] |')
        self.assertIn('T-1 is verified without evidence', self.problems(page))
        # and a list item that holds only a definition shows nothing
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '- [g]: ![m](plan.svg)\n')))

    def test_only_a_well_formed_tag_starts_an_html_block(self):
        # checked against GitHub's renderer: <a b=<> is text, so the markers after it are read
        page = '<a b=<>\n<!-- pws:plan -->\nbroken\n<!-- /pws:plan -->\n'
        self.assertIn('no requirement rows', ' '.join(self.problems(page)))

    def test_a_fence_starts_after_spaces_only(self):
        # checked against GitHub's renderer: a no-break space before the fence makes it paragraph text
        self.passes('\u00a0```\n\n' + GOOD)

    def test_only_spaces_and_tabs_close_a_fence(self):
        # checked against GitHub's renderer: a no-break space after the closing fence leaves it open
        page = GOOD.replace(MERMAID, MERMAID.rstrip('\n') + ' \n')
        self.assertTrue(self.problems(page))

    def test_an_image_inside_an_image_description_is_not_shown_on_its_own(self):
        # checked against GitHub's renderer: the outer image is one image with the inner one in its alt text
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '![outer ![m](plan.svg)](#x)\n')))
        self.passes(GOOD.replace(MERMAID, '![outer ![m](#x)](plan.svg)\n'))
        self.passes(GOOD.replace(MERMAID, '![a ![m](plan.svg)][nope]\n'))  # not an image: the inner one shows

    def test_the_first_src_attribute_is_the_one_github_keeps(self):
        self.assertIn('no diagram (a mermaid block or an image)',
                      self.problems(GOOD.replace(MERMAID, '<img src="#x" src="plan.svg">\n')))
        self.passes(GOOD.replace(MERMAID, '<img src="plan.svg" src="#x">\n'))

    def test_comment_syntax_in_code_does_not_open_a_comment(self):
        self.passes('Use `<!--` to start a comment.\n\n' + GOOD)

    def test_an_emphasized_requirement_reference_names_it(self):
        self.passes(GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | _R-2_ |'))
        self.passes(GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | *R-2* |'))
        # checked against GitHub's renderer: an underscore next to a line separator is not emphasis
        self.passes(GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | \u3000_R-2_ |'))
        self.passes(GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | \u2028*R-2* |'))
        for cell in ('R-2_x', 'x_R-2_', '**R-2**x', '*R-2*`R-2`', '_R-2', '\u2028_R-2_', '_R-2_\u2028', '_R-2&#95;',
                     '&#95;R-2&#95;', '\\_R-2\\_', '&#95;R-2', '\u00e9R-2\u00e9', 'R-2\u00e9', '\u00e9R-2'):
            with self.subTest(cell=cell):
                page = GOOD.replace('| T-2 | Cached totals | R-2 |', f'| T-2 | Cached totals | {cell} |')
                self.assertIn('T-2 names no requirement of this plan', self.problems(page))

    def test_a_header_written_as_a_reference_link_is_read(self):
        page = GOOD.replace('| Depends on | State |', '| Depends on | [State][s] |').replace(MERMAID, MERMAID + '\n[s]: https://example.org\n')
        self.passes(page)

    def test_emphasis_around_nothing_shows_nothing(self):
        # checked against GitHub's renderer: each renders as an em or strong element around nothing visible
        for evidence in ('*[ ](#a)*', '_[ ](#a)_', '**[ ](#a)**', '*&#32;*', '*<span></span>*', '*<!-- x -->*'):
            with self.subTest(evidence=evidence):
                page = GOOD.replace('| verified | abc1234 |', f'| verified | {evidence} |')
                self.assertIn('T-1 is verified without evidence', self.problems(page))
        for evidence in ('`*`', '\\*', '&#42;', '*abc1234*'):
            with self.subTest(evidence=evidence):
                self.passes(GOOD.replace('| verified | abc1234 |', f'| verified | {evidence} |'))

    def test_image_targets_are_decoded_before_they_are_judged(self):
        for diagram in ('![m](&#35;x)\n', '<img src="&#35;x">\n', '![m](\\#x)\n', '![m][g]\n\n[g]: &#35;x\n'):
            with self.subTest(diagram=diagram):
                self.assertIn('no diagram (a mermaid block or an image)', self.problems(GOOD.replace(MERMAID, diagram)))
        page = GOOD.replace('| verified | abc1234 |', '| verified | ![m](&#35;x) |')
        self.assertIn('T-1 is verified without evidence', self.problems(page))

    def test_a_marker_inside_an_html_block_is_not_a_marker(self):
        code, report = self.check('# Orders\n\n<div title="\n<!-- pws:plan -->\n">\ntext\n</div>\n')
        self.assertEqual(code, 0, report)
        self.assertNotIn('plan_sections', report)

    def test_short_comments_are_empty_comments(self):
        for empty in ('<!-->', '<!--->'):
            with self.subTest(empty=empty):
                page = GOOD.replace('| verified | abc1234 |', '| verified | ' + empty + ' |')
                self.assertIn('T-1 is verified without evidence', self.problems(page))
        page = GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | R-2<!-->x |')
        self.assertIn('T-2 names no requirement of this plan', self.problems(page))

    def test_processing_instructions_and_declarations_are_hidden(self):
        for empty in ('<?x ?>', '<!X y>', '<![CDATA[ ]]>'):
            with self.subTest(empty=empty):
                page = GOOD.replace('| verified | abc1234 |', '| verified | ' + empty + ' |')
                self.assertIn('T-1 is verified without evidence', self.problems(page))

    def test_a_cell_that_shows_nothing_is_empty(self):
        for empty in ('<span></span>', '&nbsp;', '<!-- later -->', '<b> </b>'):
            with self.subTest(empty=empty):
                page = GOOD.replace('| verified | abc1234 |', '| verified | ' + empty + ' |')
                self.assertIn('T-1 is verified without evidence', self.problems(page))
                page = GOOD.replace('| WHEN the page opens THEN the card renders within 200 ms |', '| ' + empty + ' |')
                self.assertIn('R-2 has no acceptance criteria', self.problems(page))
        self.passes(GOOD.replace('| abc1234 |', '| <img src="proof.png"> |'))

    def test_a_comment_line_after_a_blank_line_does_not_hide_a_table(self):
        page = GOOD.replace('| ID | Requirement | Acceptance |', '<!-- note -->\n| ID | Requirement | Acceptance |')
        self.assertEqual(self.check(page)[0], 0)

    def test_a_mermaid_block_inside_a_comment_is_not_a_diagram(self):
        page = GOOD.replace(MERMAID, '<!--\n```mermaid\nflowchart LR\n  A --- B\n```\n-->\n')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_a_list_item_or_rule_ends_a_table(self):
        for breaker in ('- break\n', '***\n'):
            with self.subTest(breaker=breaker):
                page = GOOD.replace('|---|---|---|---|---|---|\n', '|---|---|---|---|---|---|\n' + breaker)
                self.assertEqual(self.problems(page), ['a line directly after a table may start another block or be a '
                                                       'row: leave a blank line after the table', 'no task rows (T-n)'])

    def test_an_image_past_the_header_width_is_not_a_diagram(self):
        page = GOOD.replace(MERMAID, '').replace('| proposed | |', '| proposed | | ![m](plan.svg) |')
        self.assertEqual(self.problems(page), ['no diagram (a mermaid block or an image)'])

    def test_img_needs_a_src_attribute(self):
        self.assertEqual(self.problems(GOOD.replace(MERMAID, '<img data-src="plan.svg">\n')),
                         ['no diagram (a mermaid block or an image)'])
        self.assertEqual(self.check(GOOD.replace(MERMAID, '<img src = "plan.svg">\n'))[0], 0)

    def test_a_comment_is_not_content(self):
        page = (GOOD.replace('| WHEN the page opens THEN the card renders within 200 ms |', '| <!-- TODO --> |')
                .replace('| verified | abc1234 |', '| verified | <!-- later --> |'))
        self.assertEqual(self.problems(page), ['R-2 has no acceptance criteria', 'T-1 is verified without evidence'])

    def test_literal_image_syntax_is_not_a_diagram(self):
        for literal in ('\\![m](plan.svg)\n', '<!-- ![m](plan.svg) -->\n', 'a `x\n![m](plan.svg)\ny` b\n',
                        '```Mermaid\ngraph TD\n  A-->B\n```\n'):
            with self.subTest(literal=literal):
                self.assertEqual(self.problems(GOOD.replace(MERMAID, literal)),
                                 ['no diagram (a mermaid block or an image)'])

    def test_other_image_forms_are_diagrams(self):
        for image in ('![graph]\n\n[graph]: plan.svg\n', '![m]( plan.svg )\n', '<img src="plan.svg">\n',
                      '~~~mermaid\ngraph TD\n  A-->B\n~~~\n'):
            with self.subTest(image=image):
                self.assertEqual(self.check(GOOD.replace(MERMAID, image))[0], 0)

    def test_headings_are_read_as_github_reads_them(self):
        cases = {'Plan\n====\n': ['Plan'], '## Plan#\n': [], '## *Roadmap*\n': ['Roadmap'], '> # Plan\n': ['Plan'],
                 '| a |\n|---|\nPlan\n---\n': [], '#Plan\n': [], '    ## Plan\n': []}
        for text, expected in cases.items():
            with self.subTest(text=text):
                code, report = self.check(text)
                self.assertEqual(code, 0, report)
                found = report.get('plan_sections', {'unmarked': []})['unmarked']
                self.assertEqual([entry['heading'] for entry in found], expected)


class RecordedGitHubVerdicts(unittest.TestCase):
    """tests/data/plan_github_verdicts.json holds random plans whose GitHub rendering breaks a rule (an empty
    acceptance or evidence cell, an unknown state, an untraced task or a missing part), with the rules broken."""

    data = json.loads((ROOT / 'tests/data/plan_github_verdicts.json').read_text(encoding='utf-8'))

    def test_a_plan_that_fails_as_github_shows_it_fails_the_check(self):
        self.assertEqual(len(self.data['plans']), 4367)
        for plan in self.data['plans']:
            with self.subTest(text=plan['text']):
                self.assertTrue(plan['github_problems'])
                entries, references = wiki.plan_page(plan['text'])
                problems = wiki.plan_problems([(line, kind) for _, line, kind in entries], references)[3]
                self.assertTrue(problems)


class RecordedGitHubRenderings(unittest.TestCase):
    """tests/data/plan_github_renderings.json holds what GitHub's GFM renderer showed for sample pages: table cells
    (backticks and emphasis removed), diagrams, plan headings, and whether a marker line was shown as code."""

    data = json.loads((ROOT / 'tests/data/plan_github_renderings.json').read_text(encoding='utf-8'))

    @staticmethod
    def clean(cell):
        cell = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', re.sub(r'\\\|', '|', re.sub(r'[*_`]', '', cell)))
        return html.unescape(re.sub(r'<[^>]+>', '', cell)).strip()

    def test_the_reader_never_reads_more_than_github(self):
        self.assertEqual(len(self.data['blocks']), 102)
        for case in self.data['blocks']:
            entries, references = wiki.plan_page(case['text'])
            tables, diagrams = wiki.plan_reading([(line, kind) for _, line, kind in entries], references)
            tables = [[[self.clean(c) for c in header], [[self.clean(c) for c in row] for row in rows]]
                      for header, rows in tables]
            with self.subTest(text=case['text']):
                self.assertLessEqual(diagrams, case['diagrams'])
                for header, rows in tables:
                    shown = [table for table in case['tables'] if table[0] == header]
                    self.assertTrue(shown and all(row in shown[0][1] for row in rows), (tables, case['tables']))
                if not case['reads_less']:
                    self.assertEqual((tables, diagrams), (case['tables'], case['diagrams']))

    def test_reading_less_is_limited_to_the_named_forms(self):
        self.assertEqual(sum(case['reads_less'] for case in self.data['blocks']), 9)

    def test_plan_headings_are_ones_github_shows(self):
        missed = 0
        for case in self.data['headings']:
            with tempfile.TemporaryDirectory() as temp:
                (Path(temp) / 'p.md').write_text(case['text'], encoding='utf-8', newline='\n')
                found = wiki.plan_sections(Path(temp), {'routes': [{'docs': ['p.md']}]})
            listed = [entry['heading'] for entry in (found or {}).get('unmarked', [])]
            with self.subTest(text=case['text']):
                self.assertTrue(all(heading in case['headings'] for heading in listed))
            missed += listed != case['headings']
        self.assertEqual(missed, 1)  # a setext heading inside a list item

    def test_a_marker_github_shows_as_code_is_not_read(self):
        shown_as_code = [case for case in self.data['markers'] if case['code']]
        self.assertEqual(len(shown_as_code), 8)
        for case in shown_as_code:
            with tempfile.TemporaryDirectory() as temp:
                (Path(temp) / 'p.md').write_text(case['text'], encoding='utf-8', newline='\n')
                found = wiki.plan_sections(Path(temp), {'routes': [{'docs': ['p.md']}]})
            with self.subTest(text=case['text']):
                self.assertFalse(found and found['plans'])

if __name__ == '__main__':
    unittest.main()
