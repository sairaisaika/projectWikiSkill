"""check reads marked plan sections on cited Wiki pages: requirements with acceptance, a diagram, traced task rows."""
import contextlib
import hashlib
import html
import importlib.util
import io
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile
import time
import unittest
import unittest.mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('plan_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)
reader = wiki.part('plan')
ADOPTION = importlib.util.spec_from_file_location('plan_adoption', ROOT / 'project-wiki/scripts/adoption.py')
adoption = importlib.util.module_from_spec(ADOPTION)
ADOPTION.loader.exec_module(adoption)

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
        self.put('docs/wiki/plan.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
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
        page = '# Orders\n\n<!-- pws:plan -->\n```mermaid\nflowchart LR\n  A --> B\n```\n<!-- /pws:plan -->\n'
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
        self.assertIn('line 6: a line of = or - under text, or a delimiter row outside a table',
                      self.problems('\n'.join(lines)))

    def test_rows_without_a_delimiter_row_are_not_a_table(self):
        page = '\n'.join(line for line in GOOD.split('\n') if not line.startswith('|---'))
        self.assertIn('line 5: a table needs a header row and a delimiter row with the same number of cells, each row '
                      'starting and ending with |', self.problems(page))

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

    def test_a_reference_image_is_outside_the_subset(self):
        page = GOOD.replace(MERMAID, '![milestones][graph]\n') + '\n[graph]: plan.svg\n'
        self.assertIn('line 10: a line that starts another kind of block: write it as plain text, a table, a list, a '
                      'heading, a code block or an image of its own', self.problems(page))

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

    def test_a_raw_html_block_ends_at_any_of_its_closing_tags(self):
        # GitHub ends a <script>, <pre>, <style> or <textarea> block at the first closing tag of any of the four
        for opening, closing in (('<script>', '</pre>'), ('<pre>', '</STYLE>'), ('<textarea>', '</script>')):
            with self.subTest(opening=opening, closing=closing):
                page = GOOD.replace('## Plan\n', f'{opening}\n{closing}\n\n## Plan\n').replace(' abc1234 |', ' |')
                self.assertEqual(self.problems(page), ['T-1 is verified without evidence'])

    def test_a_raw_html_opener_may_end_with_a_form_feed_or_vertical_tab(self):
        # GitHub reads <pre\f> and <script\v> as raw HTML, so the plan inside is not Markdown; its markers are reported
        for opening in ('<pre\f>', '<script\v>', '<textarea\f'):
            with self.subTest(opening=repr(opening)):
                code, report = self.check(GOOD.replace('## Plan\n', f'{opening}\n\n## Plan\n') + '\n</pre>\n')
                problems = [problem for plan in report['plan_sections']['plans'] for problem in plan['problems']]
                self.assertEqual(problems, [f'line {number}: a plan marker the check cannot read: it reads the line '
                                            'as inside a comment or HTML, or in code that does not follow a blank '
                                            'line' for number in (6, 21)])

    def test_the_opening_marker_follows_a_blank_line_or_a_heading_that_does(self):
        # an HTML block GitHub starts on the line before (here <br> after a thematic break) would swallow the marker
        for before in ('***\n<br>\n', 'Text\n', '***\n<br>\n## Plan\n', '- item\n## Plan\n'):
            with self.subTest(before=before):
                page = GOOD.replace('## Plan\n', before)
                number = page.split('\n').index('<!-- pws:plan -->') + 1
                self.assertIn(f'line {number}: leave a blank line before the plan marker, or a heading after one',
                              self.problems(page))
        self.check(GOOD.replace('## Plan\n', '## Plan\n\n'))
        code, report = self.check(GOOD.replace('# Orders\n\n## Plan\n', ''))
        self.assertEqual((code, report['plan_sections']['plans'][0]['problems']), (0, []))
        code, report = self.check(GOOD.replace('# Orders\n\n', ''))
        self.assertEqual((code, report['plan_sections']['plans'][0]['problems']), (0, []))

    def test_a_fence_opener_counts_at_most_255_backticks(self):
        # GitHub reads a longer opener as 255 backticks, so a line of 255 closes it
        hidden = '`' * 256 + '\nx\n' + '`' * 255 + '\n\n'
        page = GOOD.replace('# Orders\n\n', '# Orders\n\n' + hidden).replace(' abc1234 |', ' |')
        self.assertEqual(self.problems(page), ['T-1 is verified without evidence'])

    def test_a_marker_the_reader_takes_for_a_comment_is_reported(self):
        # a code span across lines may hold <!--, which GitHub shows as code; the reader cannot tell, so it reports
        span = 'Text `example\na <!--\nb`\n\n'
        page = '# Orders\n\n' + span + '<!-- pws:plan -->\nNo requirements.\n\n' + span + '<!-- /pws:plan -->\n'
        code, report = self.check(page)
        self.assertEqual(code, 1, report)
        problems = [problem for plan in report['plan_sections']['plans'] for problem in plan['problems']]
        self.assertIn('line 7: a plan marker the check cannot read: it reads the line as inside a comment or HTML, or in code that does not follow a blank line', problems)
        code, report = self.check('# Orders\n\n<!--\n<!-- pws:plan -->\n')
        self.assertEqual(code, 1, report)
        page = GOOD.replace('<!-- /pws:plan -->', span + '<!-- /pws:plan -->')
        number = page.split('\n').index('<!-- /pws:plan -->') + 1
        code, report = self.check(page)
        problems = [problem for plan in report['plan_sections']['plans'] for problem in plan['problems']]
        self.assertIn(f'line {number}: a plan marker the check cannot read: it reads the line as inside a comment '
                      'or HTML, or in code that does not follow a blank line', problems)

    def test_a_page_with_an_upper_case_extension_is_read(self):
        self.put('docs/wiki/routes.json', json.dumps(manifest(('docs/wiki/plan.MD',))))
        self.put('docs/wiki/plan.MD', GOOD.replace(' abc1234 |', ' |'))
        code, report = self.check(GOOD)  # writes orders.md, which no route cites now
        self.assertEqual(code, 1, report)
        self.assertEqual(report['plan_sections']['plans'][0]['problems'], ['T-1 is verified without evidence'])

    def test_a_blank_line_of_white_space_ends_an_html_block(self):
        # GitHub ends <div></div> at a line of spaces or a tab, so the markers after it are real
        for blank in ('    ', '\t', ' '):
            with self.subTest(blank=repr(blank)):
                code, report = self.check(f'# Orders\n\n<div></div>\n{blank}\n<!-- pws:plan -->\nNo plan.\n<!-- /pws:plan -->\n')
                self.assertEqual(code, 1, report)
                self.assertTrue(report['plan_sections']['plans'], report)

    def test_a_fence_inside_a_comment_does_not_hide_markers(self):
        # the backticks belong to the comment; the code spans across lines hold <!-- that GitHub shows as code
        span = 'Text `example\na <!--\nb`\n\n'
        page = '# Orders\n\n<!--\n```\n-->\n\n' + span + '<!-- pws:plan -->\nNo plan.\n\n' + span + '<!-- /pws:plan -->\n'
        code, report = self.check(page)
        self.assertEqual(code, 1, report)
        self.assertEqual([plan['line'] for plan in report['plan_sections']['plans']], [11, 18])
        page = '# Orders\n\n<!--\n\n```\n-->\n\n' + span + '<!-- pws:plan -->\nNo plan.\n\n' + span + '<!-- /pws:plan -->\n'
        code, report = self.check(page)  # after a blank line the backticks look like a fence to a scan without comments
        self.assertEqual([plan['line'] for plan in report['plan_sections']['plans']], [12, 19])

    def test_a_code_block_hides_markers_only_after_a_blank_line(self):
        # <br> after *** opens an HTML block that holds the backticks, so the markers below are real
        for page, lines in (('***\n<br>\n```\n\n<!-- pws:plan -->\nNo plan.\n<!-- /pws:plan -->\n', [5, 7]),
                            ('Text\n    <!-- pws:plan -->\nNo plan.\n    <!-- /pws:plan -->\n', [2, 4]),
                            ('Text\n```\n<!-- pws:plan -->\n```\n', [3])):
            with self.subTest(page=page):
                code, report = self.check('# Orders\n\n' + page)
                self.assertEqual(code, 1, report)
                self.assertEqual([plan['line'] - 2 for plan in report['plan_sections']['plans']], lines)

    def test_html_tag_names_match_ascii_letters_only(self):
        # GitHub folds ASCII case only: </\u017fcript> (long s) does not close a script block, nor does
        # <lin\u212a> (Kelvin sign) open an HTML block
        for page in ('<script>\n</\u017fcript>\n\n' + GOOD + '\n</script>\n',
                     '<pre>\n</pre\u212a>\n\n' + GOOD + '\n</pre>\n'):
            with self.subTest(page=page[:20]):
                code, report = self.check(page)
                self.assertEqual(code, 1, report)
        # <\u017fcript> and <lin\u212a> are text on GitHub: the plan after the first is read, and the heading after
        # the second is a heading
        code, report = self.check('<\u017fcript>\n\n' + GOOD + '\n</script>\n')
        self.assertEqual(code, 0, report)
        code, report = self.check('# Orders\n\n<lin\u212a>\n## Plan\n\nText.\n')
        self.assertEqual([entry['line'] for entry in report['plan_sections']['unmarked']], [4], report)

    def test_markers_shown_as_code_are_not_reported(self):
        for page in ('# Orders\n\n```text\n<!-- pws:plan -->\n<!-- /pws:plan -->\n```\n',
                     '# Orders\n\n~~~~\n<!-- pws:plan -->\n```\n<!-- /pws:plan -->\n~~~~\n',
                     '# Orders\n\n    <!-- pws:plan -->\n    <!-- /pws:plan -->\n'):
            with self.subTest(page=page):
                code, report = self.check(page)
                self.assertEqual(code, 0, report)

    def test_nested_unmarked_headings_are_all_listed(self):
        code, report = self.check('# Roadmap\n\n## Plan\n\ntext\n')
        self.assertEqual(code, 0, report)
        self.assertEqual([entry['heading'] for entry in report['plan_sections']['unmarked']], ['Roadmap', 'Plan'])

    def test_a_marker_marks_every_heading_that_encloses_it(self):
        page = '# Roadmap\n\n' + GOOD.replace('# Orders\n\n', '')
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['unmarked'], [])



EVIDENCE = '| verified | abc1234 |'
BLOCK = 'line 10: a line that starts another kind of block'


class SubsetForms(PlanCase):
    """A marked plan block uses a small Markdown subset (references/page-status.md, plan sections). Anything else is
    reported with its page line instead of being read; the forms below are ones GitHub renders differently from
    how they look, recorded in tests/data/plan_github_renderings.json and plan_github_verdicts.json."""

    def reported(self, page, text):
        problems = self.problems(page)
        self.assertTrue(any(text in problem for problem in problems), problems)

    def test_a_problem_names_its_page_line(self):
        self.assertEqual(self.problems(GOOD.replace(EVIDENCE, '| verified | *abc1234* |')),
                         ['line 17: an * (emphasis)'])

    def test_cells_outside_the_subset_are_reported(self):
        for cell, reason in (('*abc*', 'emphasis'), ('_abc_', 'emphasis'), ('~~abc~~', 'strikethrough'),
                             ('<b>abc</b>', 'HTML'), ('<span></span>', 'HTML'), ('&#32;', 'character reference'),
                             ('&nbsp;', 'character reference'), ('\\*', 'backslash'), ('[abc][ref]', 'bracket'),
                             ('[abc]', 'bracket'), ('![m](plan.svg)', 'image in a cell'), ('`abc', 'unclosed code span'),
                             ('[a `b](/c`)', 'bracket'), ('[[a](b)](c)', 'link inside a link'), ('$x$', 'math'),
                             ('[abc](/p(v1))', 'bracket'), ('[abc](<p>)', 'bracket'), ('[abc](p "t")', 'bracket'),
                             ('<!-- later -->', 'HTML'), ('a \\\\| b', 'backslash'), ('[*x*](y)', 'emphasis'),
                             ('[<b>x</b>](y)', 'HTML')):
            with self.subTest(cell=cell):
                self.reported(GOOD.replace(EVIDENCE, '| verified | ' + cell + ' |'), reason)

    def test_cells_inside_the_subset_are_read_as_shown(self):
        for cell in ('abc1234', '`abc*1234`', '[commit abc](https://example.org/c/abc)', '[`abc`](x)', 'a \\| b',
                     '``a`b``', 'snake`_`case', '提交 abc1234（已合并）', 'R&D 5 > 3 !'):
            with self.subTest(cell=cell):
                self.passes(GOOD.replace(EVIDENCE, '| verified | ' + cell + ' |'))
        for cell in ('` `', '[ ](x)', '[`  `](x)', '\u200b'):
            with self.subTest(cell=cell):
                self.assertEqual(self.problems(GOOD.replace(EVIDENCE, '| verified | ' + cell + ' |')),
                                 ['T-1 is verified without evidence'])

    def test_requirement_ids_are_read_from_the_requirements_column_only(self):
        for row in ('| T-2 | Cached R-2 totals | R-9 |', '| T-2 | Cached totals | [see](R-2) |',
                    '| T-2 | Cached totals | XR-2 |', '| T-2 | Cached totals | R-2x |'):
            with self.subTest(row=row):
                self.assertEqual(self.problems(GOOD.replace('| T-2 | Cached totals | R-2 |', row)),
                                 ['T-2 names no requirement of this plan'])
        for cell in ('[R-2](#r-2)', '`R-2`', 'R-1, R-2', 'R-2（缓存）'):
            with self.subTest(cell=cell):
                self.passes(GOOD.replace('| T-2 | Cached totals | R-2 |', '| T-2 | Cached totals | ' + cell + ' |'))

    def test_ids_use_ascii_digits(self):
        self.passes(GOOD.replace('| T-2 | Cached totals | R-2 | T-1 | proposed | |',
                                 '| T-2 | Cached totals | R-2 | T-1 | proposed | |\n| T-\u0663 | Later | R-2 | T-1 | bogus | |'))

    def test_a_fence_of_more_than_255_backticks_is_reported(self):
        page = GOOD.replace(MERMAID, '`' * 256 + 'mermaid\nflowchart LR\n' + '`' * 255 + '\n' + '`' * 256 + '\n')
        self.reported(page, 'line 10: a code fence of more than 255 backticks')
        self.reported(page, 'line 13: a code block that is not closed')  # the line of 255 closed the first block

    def test_a_list_item_that_starts_with_a_bracket_but_no_link_is_reported(self):
        # GitHub reads - [proof]: /receipt as a reference definition for the whole page, not as list text
        for item in ('- [proof]: /receipt', '1. [proof]: /receipt', '- [proof] /receipt'):
            with self.subTest(item=item):
                self.reported(GOOD.replace('\n| ID | Outcome |', f'\n{item}\n\n| ID | Outcome |'),
                              'line 15: a list item that starts with [ but no link')
        self.passes(GOOD.replace('\n| ID | Outcome |', '\n- [proof](receipt.md) holds the receipt\n\n| ID | Outcome |'))

    def test_a_list_item_may_start_with_code_or_a_number_sign(self):
        for item in ('- `value` is a value', '- #123 is the issue', '- ``a`b`` and more', '- ~x~ is text'):
            with self.subTest(item=item):
                self.passes(GOOD.replace('\n| ID | Outcome |', f'\n{item}\n\n| ID | Outcome |'))
        for item in ('- # Heading', '- ```', '- ~~~', '- > quote', '- <b>x</b>', '- | a |'):
            with self.subTest(item=item):
                self.reported(GOOD.replace('\n| ID | Outcome |', f'\n{item}\n\n| ID | Outcome |'),
                              'line 15: a list item')
        self.reported(GOOD.replace('\n| ID | Outcome |', '\n- #\tHeading\n\n| ID | Outcome |'), 'line 15: a tab')

    def test_a_comment_in_a_heading_is_reported(self):
        self.reported(GOOD.replace('\n| ID | Outcome |', '\n# Tasks <!-- note -->\n\n| ID | Outcome |'),
                      'line 15: a comment: only the plan markers may be comments')

    def test_a_mermaid_word_may_end_at_a_tab(self):
        # GitHub shows ```mermaid<TAB>title as a Mermaid block
        self.passes(GOOD.replace('```mermaid\n', '```mermaid\ttitle\n'))
        self.passes(GOOD.replace('```mermaid\n', '``` \tmermaid\n'))
        # GitHub drops a form feed from the info string, so ```mermaid<FF>x is a block of mermaidx
        self.reported(GOOD.replace('```mermaid\n', '```mermaid\fx\n'), 'line 10: a form feed or vertical tab')
        self.reported(GOOD.replace(EVIDENCE, '| verified | abc\v1234 |'), 'line 17: a form feed or vertical tab')

    def test_a_mermaid_block_needs_mermaid_as_its_first_word(self):
        self.assertEqual(self.problems(GOOD.replace('```mermaid\n', '```text mermaid\n')),
                         ['no diagram (a mermaid block or an image)'])

    def test_code_spans_lose_one_space_at_each_end_and_join_their_neighbours(self):
        # GitHub shows x` R-1 ` as xR-1 and ` verified `x as verifiedx
        self.assertEqual(self.problems(GOOD.replace('| T-1 | Card component | R-1 |', '| T-1 | Card component | x` R-1 ` |')),
                         ['T-1 names no requirement of this plan'])
        self.assertEqual(self.problems(GOOD.replace(EVIDENCE, '| ` verified `x | abc1234 |')),
                         ["T-1 state 'verifiedx' is not proposed, accepted, in source, deployed, verified or dropped"])
        self.passes(GOOD.replace(EVIDENCE, '| `  verified  ` | abc1234 |'))

    def test_a_code_span_has_at_most_80_backticks(self):
        # GitHub shows a run of 81 backticks as text and a run of 80 as a code span
        self.reported(GOOD.replace(EVIDENCE, '| ' + '`' * 81 + 'verified' + '`' * 81 + ' | abc1234 |'), 'line 17: ')
        self.passes(GOOD.replace(EVIDENCE, '| ' + '`' * 80 + 'verified' + '`' * 80 + ' | abc1234 |'))

    def test_dot_names_in_an_image_path_are_reported(self):
        self.put('docs/assets/plan.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
        for path in ('.././../assets/plan.svg', './plan.svg', '../assets/./plan.svg'):
            with self.subTest(path=path):
                self.assertIn("the name '.'", reader.plan_image_problem(path, 'docs/wiki/orders.md', self.root))
        self.assertIsNone(reader.plan_image_problem('../assets/plan.svg', 'docs/wiki/orders.md', self.root))

    def test_default_ignorable_characters_are_not_content(self):
        for invisible in ('\u034f', '\u00ad', '\u2060', '\ufe0f', '\U000e0020', '\u200b', '\x01', '\x00'):
            with self.subTest(code=hex(ord(invisible))):
                self.assertEqual(self.problems(GOOD.replace(EVIDENCE, f'| verified | {invisible} |')),
                                 ['T-1 is verified without evidence'])

    def test_tabs_in_table_rows_are_reported(self):
        self.reported(GOOD.replace(EVIDENCE, '| verified | abc\t1234 |'), 'line 17: a tab')
        self.reported(GOOD.replace('|---|---|---|---|---|---|', '|---|---|---|---|---|---\t|'), 'line 15: a table needs')

    def test_a_task_table_needs_a_requirements_column(self):
        page = GOOD.replace('| Outcome | Requirements |', '| Outcome | Links |')
        self.assertEqual(self.problems(page), ['T-1 has no requirements column', 'T-2 has no requirements column'])

    def test_a_table_has_at_most_100_columns(self):
        wide = '| ID | Requirement | Acceptance |' + ' x |' * 98
        page = GOOD.replace('| ID | Requirement | Acceptance |\n|---|---|---|', wide + '\n|' + '---|' * 101)
        page = page.replace('SHALL list each item |', 'SHALL list each item |' + ' |' * 98).replace(
            'within 200 ms |', 'within 200 ms |' + ' |' * 98)
        self.reported(page, 'line 5: a table of more than 100 columns')
        self.passes(page.replace(' x |' * 98, ' x |' * 97, 1).replace('|' + '---|' * 101, '|' + '---|' * 100).replace(
            '|' + ' |' * 98 + '\n| R-2', '|' + ' |' * 97 + '\n| R-2').replace('within 200 ms |' + ' |' * 98, 'within 200 ms |' + ' |' * 97))

    def test_a_column_named_twice_is_reported(self):
        page = GOOD.replace('| State | Evidence |', '| State | Status |')
        self.assertIn('a table names its state column twice', self.problems(page))

    def test_tables_must_be_complete(self):
        for old, new in (('| T-2 | Cached totals | R-2 | T-1 | proposed | |', '| T-2 | Cached totals | R-2 | T-1 | proposed |'),
                         ('| T-2 | Cached totals | R-2 | T-1 | proposed | |', '| T-2 | Cached totals | R-2 | T-1 | proposed | | x |'),
                         ('| T-2 | Cached totals | R-2 | T-1 | proposed | |', '| T-2 | Cached totals | R-2 | T-1 | proposed | | \\|'),
                         ('|---|---|---|---|---|---|', '|---|---|---|---|---|'),
                         ('|---|---|---|---|---|---|', '---|---|---|---|---|---'),
                         ('| T-2 | Cached totals | R-2 | T-1 | proposed | |', '| T-2 | Cached totals | R-2 | T-1 | proposed | x')):
            with self.subTest(new=new):
                problems = self.problems(GOOD.replace(old, new))
                self.assertTrue(any(problem.startswith('line ') for problem in problems), problems)

    def test_blocks_need_blank_lines_between_them(self):
        tasks = '\n| ID | Outcome |'
        for old, new, where in ((MERMAID, 'Text\n' + MERMAID, 'before the code block'),
                                (tasks, '\nText' + tasks, 'before the table'),
                                (tasks, '\n### Tasks' + tasks, 'before the table'),
                                ('| proposed | |\n', '| proposed | |\nMore text\n', 'after the table'),
                                ('| proposed | |\n', '| proposed | |\n- item\n', 'before the list'),
                                (MERMAID, MERMAID + 'Text\n', 'after the code block'),
                                (MERMAID, '- a\ncontinued\n\n' + MERMAID, 'after the list'),
                                (MERMAID, '# Heading\nText\n\n' + MERMAID, 'after the heading'),
                                (MERMAID, 'Text\n# Heading\n\n' + MERMAID, 'before the heading'),
                                (MERMAID, 'Text\n![m](plan.svg)\n\n' + MERMAID, 'before the image')):
            with self.subTest(new=new):
                self.reported(GOOD.replace(old, new), where)

    def test_other_blocks_are_reported(self):
        for form, reason in (('> a quote', 'starts another kind of block'), ('<div>x</div>', 'starts another kind'),
                             ('<!-- a note -->', 'starts another kind'), ('    indented', 'indented line'),
                             ('~~~\nx\n~~~', '~~~ code block'), ('***', 'thematic break'), ('Title\n---', 'thematic break'),
                             ('Title\n===', 'a line of = or -'), ('[x]: /y', 'starts with [ but no link'),
                             ('[x]:\n/y', 'starts with [ but no link'), ('a\tb', 'a tab'), ('- # x', 'holds another block'),
                             ('- [ ] x', 'holds another block'), ('- > x', 'holds another block'),
                             ('- a\n* b', 'changes its marker'), ('a | b\n--- | ---', 'delimiter row outside a table'),
                             ('text <!-- hidden --> more', 'a comment'), ('![m](plan.svg) caption', 'starts another kind'),
                             ('-', 'starts another kind'), ('1.', 'starts another kind'),
                             ('- a <!-- c -->', 'a comment')):
            with self.subTest(form=form):
                self.reported(GOOD.replace(MERMAID, MERMAID + '\n' + form + '\n'), reason)

    def test_an_unclosed_code_block_is_reported(self):
        problems = self.problems(GOOD.replace(MERMAID, MERMAID + '\n```\nx\n'))
        self.assertIn('plan marker is not closed', problems)
        self.assertIn('line 15: a code block that is not closed', problems)

    def test_prose_and_flat_lists_pass(self):
        prose = ('\n**Why.** Totals are cached because *reads* dominate; see [the note](notes.md), `x_y` and <b>this</b>.\n'
                 'A second line of the same paragraph, with [a link] and a ![picture](p.svg) in it.\n\n'
                 '1. one\n2. two\n\n- a\n- b\n\n[A link](x.md) may start a paragraph.\n\n### Notes\n')
        self.passes(GOOD.replace(MERMAID, MERMAID + prose))

    def test_definitions_elsewhere_on_the_page_do_not_change_cells(self):
        page = (GOOD.replace(EVIDENCE, '| verified | [abc](x) |') +
                '\n[abc]: /elsewhere\n[x]: /y\n\n[proof]:\n /p\n')
        self.passes(page)
        self.reported(GOOD.replace(EVIDENCE, '| verified | [ ][proof] |') + '\n[proof]:\n /p\n', 'bracket')

    def test_markers_start_at_the_first_column(self):
        self.reported(GOOD.replace('<!-- pws:plan -->', ' <!-- pws:plan -->'),
                      'line 4: start the plan marker at the first column')

    def test_windows_line_endings_are_read(self):
        self.passes(GOOD.replace('\n', '\r\n'))

    def test_an_image_names_a_picture_file_in_the_repository(self):
        self.put('docs/wiki/plan.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
        self.put('docs/assets/p.png', 'png')
        self.put('docs/wiki/lfs.png', 'version https://git-lfs.github.com/spec/v1\noid sha256:0\nsize 3\n')
        for path in ('plan.svg', '../assets/p.png', '../wiki/plan.svg'):
            with self.subTest(path=path):
                self.passes(GOOD.replace(MERMAID, '![milestones](' + path + ')\n'))
        (self.root / 'docs/wiki/folder.png').mkdir()
        code, report = self.check(GOOD.replace(MERMAID, '![milestones](missing.svg)\n'))
        self.assertEqual((code, report['plan_sections']['plans'][0]['diagrams']), (1, 0))
        for path, reason in (('folder.png', 'not a file'), ('missing.svg', 'not in the repository'), ('Plan.svg', 'not in the repository'),
                             ('../../../x.png', 'leaves the repository'), ('/plan.svg', 'must be relative'),
                             ('https://example.org/a.svg', 'must be relative'), ('plan.svg?x=1', 'must be relative'),
                             ('plan.txt', 'must be relative'), ('lfs.png', 'Git LFS pointer'),
                             ('CON.png', "the name 'CON.png'"), ('a\\b.png', 'starts another kind'),
                             ('../assets', 'must be relative')):
            with self.subTest(path=path):
                self.reported(GOOD.replace(MERMAID, '![milestones](' + path + ')\n'), reason)

    def link(self, target, name):
        try:
            os.symlink(self.root / target, self.root / name, target_is_directory=True)
        except (OSError, NotImplementedError):
            try:
                import _winapi  # a junction needs no privilege on Windows
                _winapi.CreateJunction(str(self.root / target), str(self.root / name))
            except (ImportError, OSError):
                self.skipTest('this system cannot make a link')

    def test_an_image_path_through_a_link_is_reported(self):
        self.put('outside/p.png', 'png')
        self.link('outside', 'docs/wiki/linked')
        self.reported(GOOD.replace(MERMAID, '![milestones](linked/p.png)\n'), 'through a link')

    def test_a_folder_windows_marks_as_a_junction_is_reported_on_any_system(self):
        # Windows marks a junction with the reparse attribute 0x400 and is_symlink() is false for it; elsewhere a
        # real junction cannot be made, so the attribute is given to an ordinary folder here.
        self.put('docs/wiki/joined/p.png', 'png')
        real_lstat = Path.lstat

        class Marked:
            st_file_attributes = 0x400

            def __init__(self, real):
                self.real = real

            def __getattr__(self, name):
                return getattr(self.real, name)

        def lstat(path, *args, **kwargs):
            found = real_lstat(path, *args, **kwargs)
            return Marked(found) if path.name == 'joined' else found
        with unittest.mock.patch.object(Path, 'lstat', lstat):
            self.assertIn('through a link', reader.plan_image_problem('joined/p.png', 'docs/wiki/orders.md', self.root))
        self.assertIsNone(reader.plan_image_problem('joined/p.png', 'docs/wiki/orders.md', self.root))

    def test_a_page_cited_through_dot_names_resolves_images_from_its_folder(self):
        self.put('docs/assets/plan.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
        for page in ('docs/assets/../wiki/orders.md', 'docs/./wiki/orders.md'):
            with self.subTest(page=page):
                self.assertIsNone(reader.plan_image_problem('../assets/plan.svg', page, self.root))
        self.assertIn('a page outside the repository', reader.plan_image_problem('plan.svg', '../orders.md', self.root))

    def test_a_link_above_the_page_is_reported(self):
        self.put('outside/wiki/plan.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
        self.link('outside/wiki', 'docs/linked')
        self.assertIn('through a link', reader.plan_image_problem('plan.svg', 'docs/linked/orders.md', self.root))
        self.assertIsNone(reader.plan_image_problem('../../outside/wiki/plan.svg', 'docs/wiki/orders.md', self.root))
        self.put('docs/assets/plan.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
        self.assertIn('through a link', reader.plan_image_problem('../assets/plan.svg', 'docs/linked/orders.md', self.root))

    def test_an_image_inside_text_is_not_a_diagram(self):
        self.put('docs/wiki/plan.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
        self.assertEqual(self.problems(GOOD.replace(MERMAID, 'See ![milestones](plan.svg) here.\n')),
                         ['no diagram (a mermaid block or an image)'])


OUTSIDE_VERDICTS, INSIDE_RENDERINGS, FEWER_DIAGRAMS = 4359, 20, 3


class RecordedGitHubVerdicts(unittest.TestCase):
    """tests/data/plan_github_verdicts.json holds random plans whose GitHub rendering breaks a rule (an empty
    acceptance or evidence cell, an unknown state, an untraced task or a missing part), with the rules broken."""

    data = json.loads((ROOT / 'tests/data/plan_github_verdicts.json').read_text(encoding='utf-8'))

    def test_a_plan_that_fails_as_github_shows_it_fails_the_check(self):
        self.assertEqual(len(self.data['plans']), 4367)
        kinds = {'acceptance': 'has no acceptance criteria', 'evidence': 'without evidence', 'state': "state '",
                 'tracing': 'names no requirement'}
        outside = 0
        for plan in self.data['plans']:
            with self.subTest(text=plan['text']):
                self.assertTrue(plan['github_problems'])
                problems = reader.plan_check(*reader.plan_block(plan['text']))[2]
                self.assertTrue(problems)
                if any(problem.startswith('line ') for problem in problems):
                    outside += 1  # written outside the subset: reported for that, whatever GitHub shows
                    continue
                for kind in plan['github_problems']:  # inside the subset the check reads what GitHub shows
                    if kind in kinds:
                        self.assertTrue(any(kinds[kind] in problem for problem in problems), (kind, problems))
        self.assertEqual(outside, OUTSIDE_VERDICTS)


class NativePlanInlineAgainstGitHub(unittest.TestCase):
    """tests/data/native_plan_inline_renderings.json holds a task label, task heading or task ID among random inline
    marks, and whether GitHub shows it (evals/native_plan_inline.py records it)."""

    def test_what_github_shows_is_read_or_named_and_what_it_hides_is_not_read(self):
        spec = importlib.util.spec_from_file_location('native_plan_inline', ROOT / 'evals/native_plan_inline.py')
        inline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inline)
        data = json.loads((ROOT / 'tests/data/native_plan_inline_renderings.json').read_text(encoding='utf-8'))
        counts = {}
        for kind, text, shown in data['cases']:
            taken, wrong = inline.compare(wiki, kind, text, shown)
            if wrong:
                self.fail(f'{kind} {text!r}: the reader {wrong}')
            key = f'{kind} {"shown" if shown else "hidden"}, {taken}'
            counts[key] = counts.get(key, 0) + 1
        self.assertEqual(sum(counts.values()), 2400)
        self.assertEqual(counts, {
            'defined label hidden, named': 13, 'defined label shown, named': 72, 'defined label shown, read': 41,
            'defined task hidden, left out': 17, 'defined task hidden, named': 106, 'defined task shown, named': 17,
            'defined task shown, read': 8, 'html row hidden, left out': 48, 'html row hidden, named': 7,
            'html row shown, named': 99, 'html task hidden, left out': 47, 'html task hidden, named': 12,
            'html task shown, named': 104, 'inline row hidden, left out': 31, 'inline row hidden, named': 48,
            'inline row shown, named': 65, 'inline task hidden, left out': 22, 'inline task hidden, named': 39,
            'inline task shown, named': 85, 'label hidden, named': 66, 'label shown, named': 174,
            'label shown, read': 212, 'marked label hidden, left out': 105, 'marked label hidden, named': 78,
            'marked label shown, named': 114, 'nested task hidden, left out': 80, 'nested task hidden, named': 17,
            'nested task shown, named': 70, 'row hidden, left out': 76, 'row hidden, named': 20,
            'row shown, named': 33, 'row shown, read': 27, 'step hidden, left out': 115, 'step shown, read': 160,
            'task hidden, left out': 78, 'task hidden, named': 41, 'task shown, named': 38, 'task shown, read': 15})


class NativePlanAgainstGitHub(unittest.TestCase):
    """tests/data/native_plan_github_renderings.json holds generated stage-plan pages and what GitHub's renderer
    showed for them (evals/native_plan_renderings.py records it): headings and labels at the top level, task headings
    and task rows at any depth. The whole-page reader reads only what GitHub shows at the top level, under the task
    GitHub shows it under; what GitHub shows that the reader leaves out is named in a note on its line, or after a
    note that stops reading in that task."""

    data = json.loads((ROOT / 'tests/data/native_plan_github_renderings.json').read_text(encoding='utf-8'))
    LABELS = {'scenarios': 'scenario', 'first check': 'first check', 'stage and gate': 'stage and gate',
              'state': 'state'}

    def shown(self, case):
        """GitHub's top-level tasks in order, and its labels as (task, kind, value) under the task that holds them."""
        tasks, labels, open_ = [], [], []
        for event in case['events']:
            if event[0] == 'h':
                open_ = [entry for entry in open_ if entry[1] < event[1]]
                task = reader.PLAN_TASK_HEADING.match(event[2])
                if task:
                    tasks.append('Task ' + task.group(2))
                    open_.append(('Task ' + task.group(2), event[1]))
            elif open_ and event[1].lower() in self.LABELS:
                labels.append((open_[-1][0], self.LABELS[event[1].lower()], event[2]))
        return tasks, labels

    @staticmethod
    def line_of(lines, token):
        """The line that writes the token, also with a tag or character reference inside it, as T-<em>1</em>."""
        for span in (0, 1, 2):  # as written, or as shown, or as shown with a tag written over this line and the next
            for n in range(1, len(lines) + 1):
                text = '\n'.join(lines[n - 1:n + max(span - 1, 0)])
                text = html.unescape(re.sub(r'<!--.*?-->|<[^>]*>', '', text, flags=re.S)) if span else text
                if re.search(re.escape(token) + r'(?![0-9])', text):
                    return n

    def test_adopt_lists_each_page_on_which_github_shows_a_plan(self):
        """A page on which GitHub shows a task row, or a task heading and after it a step to check off, is listed."""
        shown = {'rows': 0, 'a step after a task': 0}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            for case in self.data['pages']:
                after = re.split(r'<h[1-6][^>]*>\s*(?:<[^>]*>\s*)*Task [0-9]+', case['html'], maxsplit=1)[1:]
                step = bool(case['tasks']) and bool(after) and re.search(r'<li>\s*(?:<p>)?\s*\[[ xX]\]\s', after[0])
                if not case['rows'] and not step:
                    continue
                shown['rows' if case['rows'] else 'a step after a task'] += 1
                (root / 'p.md').write_text(case['text'], encoding='utf-8', newline='\n')
                with self.subTest(text=case['text']):
                    self.assertIsNotNone(adoption.unmarked_plan(wiki, root, 'p.md'))
        self.assertEqual(shown, {'rows': 891, 'a step after a task': 57})

    def test_the_reader_reads_what_github_shows_and_names_what_it_leaves_out(self):
        self.assertEqual(len(self.data['pages']), 1400)
        counts = {'tasks': 0, 'labels read': 0, 'labels named': 0, 'tasks named': 0, 'rows named': 0}
        for case in self.data['pages']:
            text, lines = case['text'], case['text'].split('\n')
            with tempfile.TemporaryDirectory() as temp:
                (Path(temp) / 'p.md').write_text(text, encoding='utf-8', newline='\n')
                plan = reader.declared_plan(Path(temp).resolve(), 'p.md')
            headed, _, _ = reader.plan_task_sections(text)
            noted = {int(note.split(':')[0][5:]): note for note in plan['notes'] if note.startswith('line ')}
            stops = sorted(number for number, note in noted.items() if 'no label or step after it' in note)
            tasks, labels = self.shown(case)
            with self.subTest(text=text):
                names = [name for name, _, _ in headed]
                self.assertEqual(names, [name for name in tasks if name in names])  # in GitHub's order
                counts['tasks'] += len(names)
                read = {(name, kind, value) for name, row, state in headed
                        for kind, value in list(row.items()) + ([('state', state)] if state else [])}
                self.assertLessEqual(read, set(labels))
                counts['labels read'] += len(read)
                for name, kind, value in set(labels) - read:
                    at = self.line_of(lines, re.search(r'v[0-9]+|S-[0-9]+', value).group(0))
                    heading = self.line_of(lines, name)
                    self.assertTrue(at in noted or any(heading <= stop < at for stop in stops), (name, kind, value))
                    counts['labels named'] += 1
                for title in case['tasks']:
                    name = 'Task ' + reader.PLAN_TASK_HEADING.match(title).group(2)
                    if name not in names:  # a heading over lines is named on its first
                        at = start = self.line_of(lines, name)
                        while start > 1 and lines[start - 2].strip() and 'heading' not in noted.get(start, ''):
                            start -= 1
                        self.assertTrue(at in noted or 'heading' in noted.get(start, ''), title)
                        counts['tasks named'] += 1
                read_rows = set(plan['trace']['untraced']) | {gap.split(' ')[0] for gap in plan['trace']['missing']}
                for row in case['rows']:  # no generated row gives a whole trace, so each row read is listed
                    if row not in read_rows:
                        self.assertIn(self.line_of(lines, row), noted, row)
                        counts['rows named'] += 1
        self.assertEqual(counts, {'tasks': 821, 'labels read': 81, 'labels named': 132, 'tasks named': 1419,
                                  'rows named': 1261})


class OrdinaryNativePlan(unittest.TestCase):
    """S-31: the guide lists the ordinary forms of a native plan page and shows a page written in them alone.
    tests/data/native_plan_guide_rendering.json holds that page as GitHub renders it (evals/native_plan_renderings.py
    --guide records it): check reads each task, label and task row GitHub shows, nothing else, and has no note."""

    def test_ordinary_forms_are_read_as_github_shows_them(self):
        guide = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
        self.assertIn('**Ordinary forms.**', guide)
        found = re.search(r'\n(`{3,})markdown\n([\s\S]*?)\n\1\n', guide.split('**Ordinary forms.**', 1)[1])
        case = json.loads((ROOT / 'tests/data/native_plan_guide_rendering.json').read_text(encoding='utf-8'))
        self.assertEqual(found.group(2) + '\n', case['text'], 'record the page again: native_plan_renderings.py --guide')
        tasks, labels = NativePlanAgainstGitHub.shown(NativePlanAgainstGitHub(), case)
        self.assertEqual((len(tasks), len(case['rows'])), (3, 2))
        self.assertEqual(len(case['tasks']), 3)  # at any depth: the example in the fence is no heading
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / 'p.md').write_text(case['text'], encoding='utf-8', newline='\n')
            plan = reader.declared_plan(root, 'p.md')
            self.assertEqual(adoption.unmarked_plan(wiki, root, 'p.md'), 5)
        self.assertEqual((plan['tasks'], plan['notes']), (5, []))
        headed, _, stepped = reader.plan_task_sections(case['text'])
        self.assertEqual([name for name, _, _ in headed], tasks)
        read = [(name, kind, value) for name, row, state in headed
                for kind, value in [*row.items(), *([('state', state)] if state else [])]]
        self.assertEqual(sorted(read), sorted(labels))
        self.assertGreaterEqual(len(read), 6)
        self.assertEqual(stepped, 3)

    def test_ordinary_text_is_the_text_of_a_table_cell(self):
        """The guide says which text is ordinary. Each recorded page holds one such text in headings after the number,
        before and after a label in a paragraph, in a label's value, in a heading that is no task, in a quote, an
        item and a step, and in a heading inside a quote and an item, which stops labels being read up to the next
        heading of its level."""
        guide = re.sub(r'\s+', ' ', (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8'))
        for said in ('is written as in a cell of the subset above',
                     '`Task N` itself is plain text, with a space, a colon or the end of the line after it',
                     "A link's target is not empty, has no title and holds no white space, backtick, `\\`, `(`, `)`, "
                     '`[`, `]`, `<` or `>`; any other character may stand in it.',
                     "No line of text, and no item's text, starts with the marker of another block, or with a `[` whose "
                     'first `]` has a colon after it, as a link reference definition does.',
                     'tabs and any other white space than a space, characters that take no room'):
            self.assertIn(said, guide)
        data = json.loads((ROOT / 'tests/data/native_plan_guide_rendering.json').read_text(encoding='utf-8'))
        self.assertEqual(len(data['texts']), 27)
        for case in data['texts']:
            with self.subTest(text=case['text']):
                tasks, labels = NativePlanAgainstGitHub.shown(NativePlanAgainstGitHub(), case)
                self.assertEqual((tasks, len(labels)), (['Task 1', 'Task 2', 'Task 3'], 4))
                headed, notes, stepped = reader.plan_task_sections(case['text'])
                self.assertEqual(([name for name, _, _ in headed], notes, stepped), (tasks, [], 1))
                native = reader.plan_native(case['text'])
                self.assertEqual(sorted(native['stops'].values()), [4, 4])
                self.assertEqual([what for number, what, _ in native['unread'] if number in native['stops']],
                                 ['a heading', 'a heading'])
                read = [(name, kind, value) for name, row, state in headed
                        for kind, value in [*row.items(), *([('state', state)] if state else [])]]
                self.assertEqual(sorted(read), sorted(labels))

    def test_an_emoji_name_is_read_as_written(self):
        guide = re.sub(r'\s+', ' ', (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8'))
        self.assertIn('An emoji name such as `:x:`, for which GitHub shows a picture, is read as written.', guide)
        headed, notes, _ = reader.plan_task_sections('### Task 1\n\n**First check:** `test_read` :x:\n')
        self.assertEqual((headed, notes), ([('Task 1', {'first check': 'test_read :x:'}, '')], []))

    def test_text_no_cell_may_hold_is_named(self):
        """Outside the ordinary forms: a link whose target holds parentheses, and code right after a task's number."""
        page = '### Task 1\n\n[manual](https://example.org/a_(b))\n**First check:** `test_read`\n'
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            for text, line, tasks in ((page, 4, 1), ('### Task 1`:` Read\n\n- [ ] Write the test\n', 1, 0)):
                (root / 'p.md').write_text(text, encoding='utf-8', newline='\n')
                plan = reader.declared_plan(root, 'p.md')
                with self.subTest(text=text):
                    self.assertEqual((plan['tasks'], len(plan['notes'])), (tasks, 1))
                    self.assertTrue(plan['notes'][0].startswith(f'line {line}: '), plan['notes'])


class RecordedGitHubRenderings(unittest.TestCase):
    """tests/data/plan_github_renderings.json holds what GitHub's GFM renderer showed for sample pages: table cells
    (backticks and emphasis removed), diagrams, plan headings, and whether a marker line was shown as code."""

    data = json.loads((ROOT / 'tests/data/plan_github_renderings.json').read_text(encoding='utf-8'))

    def test_a_block_inside_the_subset_reads_as_github_shows_it(self):
        self.assertEqual(len(self.data['blocks']), 102)
        inside = fewer = 0
        for case in self.data['blocks']:
            tables, diagrams, problems = reader.plan_block(case['text'])
            if problems:
                continue  # outside the subset: reported, not read
            inside += 1
            with self.subTest(text=case['text']):
                self.assertEqual([[header, rows] for header, rows in tables], case['tables'])
                self.assertLessEqual(diagrams, case['diagrams'])  # an image inside text or a list is not counted
                fewer += diagrams < case['diagrams']
        self.assertEqual((inside, fewer), (INSIDE_RENDERINGS, FEWER_DIAGRAMS))

    def test_plan_headings_are_ones_github_shows(self):
        missed = 0
        for case in self.data['headings']:
            with tempfile.TemporaryDirectory() as temp:
                (Path(temp) / 'p.md').write_text(case['text'], encoding='utf-8', newline='\n')
                found = reader.plan_sections(Path(temp), {'routes': [{'docs': ['p.md']}]})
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
                found = reader.plan_sections(Path(temp), {'routes': [{'docs': ['p.md']}]})
            with self.subTest(text=case['text']):
                self.assertFalse(found and found['plans'])


MILESTONE_NODE = r'T(\d+)(?:\["[^"\n]*"\])?'  # one spelling per task: Mermaid reads T63 and T-63 as two nodes
MILESTONE_LINES = {
    'solid': re.compile(rf'{MILESTONE_NODE}\s*-->\s*{MILESTONE_NODE}'),
    'dotted': re.compile(rf'{MILESTONE_NODE}\s*-\.[^>\n]*\.->\s*{MILESTONE_NODE}'),
    'node': re.compile(MILESTONE_NODE),
}


def task_dependencies(plan, page='docs/wiki/sdd-roadmap.md'):
    """Task ID -> the task IDs its dependency column names, read by the plan check's own table reader."""
    tables, _, problems = reader.plan_block(plan, page, ROOT)  # the page and root plan_sections passes
    assert not problems, problems
    depends = {}
    for header, rows in tables:
        names = [reader.plan_without_notes(name).strip().lower() for name in header]  # as plan_header_columns
        columns = [index for index, name in enumerate(names) if name in ('依赖', 'depends on')]
        if len(columns) > 1:  # one would be read and the other ignored
            raise ValueError(f'a task table with {len(columns)} dependency columns')
        if not columns:
            continue
        column = columns[0]
        for row in rows:
            found = re.fullmatch(r'T-[0-9]+', (row[0] or '').strip())  # as plan_check reads an ID
            if found:
                if found.group(0) in depends:  # the check counts both rows; one would hide the other here
                    raise ValueError(f'task {found.group(0)} has more than one row')
                depends[found.group(0)] = dependency_ids(found.group(0), row[column] or '')
    return depends


def milestone_edges(block):
    """Solid edges of a Mermaid flowchart written one edge or node per line; `%%` lines are comments.

    Any other line raises, so a form this reader does not know cannot hide or invent a dependency.
    """
    edges, lines = set(), reader.plan_lines(block)  # not splitlines: U+0085, U+2028 and U+2029 end no line
    assert lines and re.fullmatch(r'flowchart (?:TB|TD|LR|RL|BT)', lines[0].strip()), lines[:1]
    for line in lines[1:]:
        text = line.strip()
        if not text or text.startswith('%%'):
            continue
        kind = next((name for name, pattern in MILESTONE_LINES.items() if pattern.fullmatch(text)), None)
        if kind is None:
            raise ValueError(f'a milestone graph line this test does not read: {text}')
        if kind == 'solid':
            start, end = MILESTONE_LINES['solid'].fullmatch(text).groups()
            edges.add((f'T-{start}', f'T-{end}'))
    return edges


def the_plan(page):
    """The text between a page's one pair of plan markers, found as plan_sections finds them (plan_page)."""
    entries, _ = reader.plan_page(page)
    markers = [(number, line) for number, line, kind in entries if kind == 'marker']
    assert [line for _, line in markers] == [reader.PLAN_OPEN, reader.PLAN_CLOSE], markers
    (start, _), (end, _) = markers
    return '\n'.join(reader.plan_lines(page)[start:end - 1]) + '\n'


def dependency_ids(task, cell):
    """Task IDs a dependency cell names. Items are separated by 、 or a comma; an item is a task ID, or
    something that is not a task (无, a decision, D-9). An item that mentions a task any other way fails."""
    named = set()
    for item in re.split(r'[、,，]', cell):
        item = item.strip()
        if re.fullmatch(r'T-[0-9]+', item):
            named.add(item)
        elif re.search(r'T-?[0-9]', item):
            raise ValueError(f'{task}: a dependency this test does not read: {item}')
    return named


def mermaid_under(plan, heading):
    """The one Mermaid block under a heading, reading code fences as plan_block does.

    A fence opens on a line PLAN_SUBSET_FENCE matches whole and closes at the next line of at least
    as many backticks (capped at 255), so a Mermaid example inside a longer fence is not taken.
    """
    lines, found, under, index = reader.plan_lines(plan), [], None, 0
    while index < len(lines):
        line = lines[index]
        fence = reader.PLAN_SUBSET_FENCE.fullmatch(line.rstrip(' '))
        if fence:
            run, info = fence.groups()
            closing = re.compile(r' {0,3}`{' + str(min(len(run), 255)) + r',}[ \t]*')
            end = next((later for later in range(index + 1, len(lines)) if closing.fullmatch(lines[later])), None)
            assert end is not None, f'a code block that is not closed at line {index + 1}'
            if under == heading and re.split(r'[ \t]+', info.strip(' \t'))[0] == 'mermaid':
                found.append('\n'.join(lines[index + 1:end]))
            index = end + 1
            continue
        if reader.PLAN_SUBSET_HEADING.fullmatch(line):
            under = line.rstrip(' ')
        index += 1
    assert len(found) == 1, f'{len(found)} Mermaid blocks under {heading}'
    return found[0]


def missing_and_extra(depends, edges):
    following = {}
    for start, end in edges:
        following.setdefault(start, set()).add(end)

    def reaches(start, goal, seen=()):
        return any(step == goal or (step not in seen and reaches(step, goal, (*seen, step)))
                   for step in following.get(start, ()))

    missing = sorted((before, task) for task, needs in depends.items() for before in needs
                     if not reaches(before, task))
    extra = sorted((start, end) for start, end in edges if start not in depends.get(end, set()))
    return missing, extra


UNTRACED_RECORD = ROOT / 'tests/data/untraced-plan-rows.json'


def scenarios_without_numbers(plan, page):
    """Scenario rows whose case has no number before or after its last then. The guide asks for real values, which may be
    words; this repository's sample and plan use amounts and counts, so their scenarios are held to numbers here."""
    tables, _, _ = reader.plan_block(plan, page, ROOT)
    lacking = []
    for header, rows in tables:
        names = [reader.plan_without_notes(name).strip().lower() for name in header]
        at = next((index for index, name in enumerate(names) if name in reader.PLAN_TRACE_COLUMNS['scenario']), None)
        if at is None:
            continue
        for cells in rows:
            if re.fullmatch(r'S-[0-9]+', (cells[0] or '').strip()):
                text = (cells[at] or '').strip()
                own = re.sub('「[^「」]*」', lambda example: ' ' * len(example.group(0)), text)  # a then in an example divides nothing
                thens = [0, *(then.end() for then in re.finditer(r'(?i)\bthen\b' if text.lower().startswith('given') else '那么', own))]
                if not (re.search(r'[0-9]', text[:thens[-1]]) and re.search(r'[0-9]', text[thens[-1]:])):
                    lacking.append(cells[0].strip())
    return lacking


def trace_problems(plan, page):
    """A plan's traces as `check` reads them (reader.plan_trace): ([(task, state)] traced, {task: digest} untraced,
    [problem]). The digest covers the cells that define an untraced task, its outcome and requirements, so a changed
    task no longer matches the record of untraced rows (UNTRACED_RECORD)."""
    tables, _, found = reader.plan_block(plan, page, ROOT)
    trace = reader.plan_trace(tables)
    traced, untraced = [], {}
    for header, rows in tables:
        columns = reader.plan_header_columns(header)[0]
        names = [reader.plan_without_notes(name).strip().lower() for name in header]
        outcome = next((index for index, name in enumerate(names) if name in ('outcome', '结果')), None)
        for cells in rows:
            name = (cells[0] or '').strip()
            if not re.fullmatch(r'T-[0-9]+', name):
                continue
            if name in trace['untraced']:
                text = f"{cells[outcome] if outcome is not None else ''}\n{cells[columns['requirements']]}"
                untraced[name] = hashlib.sha256(text.encode()).hexdigest()[:16]
            else:
                state = reader.PLAN_STATE.match((cells[columns['state']] or '').strip().lower())
                traced.append((name, reader.PLAN_STATES[state.group(1)] if state else None))
    return traced, untraced, list(found) + trace['missing']


class TraceReport(PlanCase):
    """R-21 and T-69: `check` reads each task's scenarios, first check and stage and gate, and lists what is missing
    without changing its exit code (S-1 to S-3 in docs/wiki/sdd-roadmap.md)."""

    def traced_page(self):
        guide = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
        found = re.search(r'\n(`{3,})markdown\n(<!-- pws:plan -->\n[\s\S]*?\n<!-- /pws:plan -->)\n\1\n', guide)
        return '# Orders\n\n## Plan\n' + found.group(2) + '\n'

    def trace(self, page):
        code, report = self.check(page)
        self.assertEqual(code, 0, report)  # reported only: the exit code does not change
        self.assertTrue(report['plan_sections']['ready'])
        plan = report['plan_sections']['plans'][0]
        self.assertEqual(plan['problems'], [])
        return plan['trace']

    def test_check_lists_missing_trace_items(self):
        page = self.traced_page()
        self.assertEqual(self.trace(page), {'traced': 2, 'untraced': [], 'missing': []})
        # S-1: of 2 tasks, 1 has an empty scenario cell
        trace = self.trace(page.replace('| R-1 | S-2 | `test_newer_total_wins`', '| R-1 | | `test_newer_total_wins`'))
        self.assertEqual(trace['missing'], ['T-2 has no scenarios'])
        # S-2: a task in source names its first check but not where it failed and passed
        trace = self.trace(page.replace('`test_total_survives_reload`: failed at a1b2c3d, passed at e4f5a6b',
                                        '`test_total_survives_reload`'))
        self.assertEqual(trace['missing'], ['T-1 is in source without where its first check failed and passed'])
        # S-3: a task without its stage and gate
        trace = self.trace(page.replace('| next stage; gate: tests, review and a two-tab trial |', '| |'))
        self.assertEqual(trace['missing'], ['T-2 has no stage and gate'])

    def test_a_column_named_twice_is_reported_and_not_read(self):
        page = self.traced_page().replace('| Scenarios | First check |', '| Scenarios | 场景 | First check |', 1)
        page = page.replace('|---|---|---|---|---|---|---|---|\n', '|---|---|---|---|---|---|---|---|---|\n', 1)
        page = page.replace('| R-1 | S-1 |', '| R-1 | S-99 | S-1 |', 1).replace('| R-1 | S-2 |', '| R-1 | S-2 | S-2 |', 1)
        self.assertEqual(self.trace(page)['missing'], ['a table names its scenarios column twice'])  # and nothing read from it

    def test_every_scenario_row_is_read_and_a_repeated_id_is_reported(self):
        page = self.traced_page()
        first = '| S-1 | R-1 | Given a saved order'
        self.assertEqual(page.count(first), 1)
        for bad in ('| S-1 | R-99 | Not a case |\n', ''):  # before and after the valid row
            twice = page.replace(first, bad + first, 1) if bad else page.replace(
                '| S-2 | R-1 |', '| S-1 | R-99 | Not a case |\n| S-2 | R-1 |', 1)
            self.assertEqual(self.trace(twice)['missing'], ['S-1 names no requirement of this plan',
                                                            'S-1 is not one Given … when … then … case',
                                                            'S-1 is written twice'], bad)

    def test_a_cell_outside_the_subset_is_not_also_reported_missing(self):
        code, report = self.check(self.traced_page().replace('| R-1 | S-2 |', '| R-1 | **S-2** |', 1))
        plan = report['plan_sections']['plans'][0]
        self.assertTrue(plan['problems'])  # the plan reader reports the emphasis
        self.assertEqual(plan['trace']['missing'], [])
        code, report = self.check(self.traced_page().replace('| in source | e4f5a6b |', '| **in source** | e4f5a6b |', 1))
        plan = report['plan_sections']['plans'][0]
        self.assertTrue(plan['problems'])
        self.assertEqual(plan['trace']['missing'], [])  # an unread state is not taken for "not started"

    def test_a_plan_without_the_columns_lists_its_tasks_as_untraced(self):
        self.assertEqual(self.trace(GOOD), {'traced': 0, 'untraced': ['T-1', 'T-2'], 'missing': []})

    def test_each_part_of_a_trace_is_read(self):
        page = self.traced_page()
        cases = [
            ('| R-1 | S-1 | `test_total', '| R-1 | S-9 | `test_total', 'T-1 names a scenario this plan lacks: S-9'),
            ('`test_newer_total_wins`, written first', 'TBD', 'T-2 does not name its first check'),
            ('| next stage; gate: tests, review', '| soon; gate: tests, review', 'T-2 does not say current or next stage and its gate'),
            ('`test_newer_total_wins`, written first', '`test_newer_total_wins`: failed at a1b2c3d, passed at e4f5a6b',
             'T-2 is proposed yet records where its first check passed'),
            ('| S-2 | R-1 |', '| S-2 | R-7 |', 'S-2 names no requirement of this plan'),
            ('| S-1 | R-1 | Given', '| S-1 | R-1 | Suppose', 'S-1 is not one Given … when … then … case'),
            ('`test_total_survives_reload`: failed at a1b2c3d, passed at e4f5a6b', '`test_total_survives_reload`: failed at a1b2c3d',
             'T-1 is in source without where its first check failed and passed'),
        ]
        for old, new, note in cases:
            self.assertEqual(page.count(old), 1, old)
            self.assertEqual(self.trace(page.replace(old, new))['missing'], [note], note)
        # what the guide allows is not reported: a failure recorded before landing, words as values, any named check
        allowed = [('`test_newer_total_wins`, written first', '`test_newer_total_wins`: failed at a1b2c3d'),
                   ('| S-1 | R-1 | Given a saved order of three items totalling 42.00 when the page reloads then the total shows 42.00 |',
                    '| S-1 | R-1 | Given user Alice saved her order when the page reloads then Alice sees her saved total |'),
                   ('`test_newer_total_wins`, written first', '`pytest`, written first')]
        for old, new in allowed:
            self.assertEqual(page.count(old), 1, old)
            self.assertEqual(self.trace(page.replace(old, new))['missing'], [], new)
        noted = page.replace('| First check | Stage and gate |', '| First check (written before the code) | Stage and gate |', 1)
        self.assertNotEqual(noted, page)
        self.assertEqual(self.trace(noted), {'traced': 2, 'untraced': [], 'missing': []})  # a note in brackets is read past


# A plan whose two tasks are in source with a trace; the feedback table holds a decision for the first of them.
LANDED_PLAN = '''# Orders

## Plan
<!-- pws:plan -->
| ID | Requirement | Acceptance |
|---|---|---|
| R-1 | The report holds every order | WHEN the export ends THEN the file holds each order |

| ID | Requirement | Scenario |
|---|---|---|
| S-1 | R-1 | Given 2 orders when the export ends then the file holds 2 rows |
| S-2 | R-1 | Given 0 orders when the export ends then the file holds only its header, 1 line |

```mermaid
flowchart LR
  T1[T-1 rows] --> T2[T-2 header]
```

| ID | Outcome | Requirements | Scenarios | First check | Stage and gate | State | Evidence |
|---|---|---|---|---|---|---|---|
| T-1 | The rows are written | R-1 | S-1 | `test_rows`: failed at a1b2c3d, passed at e4f5a6b | current stage; gate: tests | in source | e4f5a6b |
| T-2 | An empty export keeps its header | R-1 | S-2 | `test_header`: failed at b2c3d4e, passed at f5a6b7c | current stage; gate: tests | in source | f5a6b7c |

| ID | Task | Finding | Feedback | User |
|---|---|---|---|---|
| F-1 | T-1 | Nobody had thought of an export without orders | add S-2 | |
<!-- /pws:plan -->
'''


class FeedbackReport(PlanCase):
    """R-22 and T-74: `check` lists what the feedback table of a plan lacks without changing its exit code (S-9,
    S-123 to S-125, S-127 to S-129, S-155 to S-157 and S-160 to S-172, S-174 and S-178 in docs/wiki/sdd-roadmap.md)."""
    FIRST = '| F-1 | T-1 | Nobody had thought of an export without orders | add S-2 | |\n'
    UNDECIDED = 'F-2 does not say none, or what it adds, tightens or loosens'
    UNAGREED = 'F-2 loosens R-1 without the day the user agreed'

    def changed(self, *pairs):
        page = LANDED_PLAN
        for old, new in pairs:
            self.assertEqual(page.count(old), 1, old)
            page = page.replace(old, new)
        return page

    def trace(self, *pairs):
        code, report = self.check(self.changed(*pairs))
        self.assertEqual(code, 0, report)  # reported only: the exit code does not change
        self.assertTrue(report['plan_sections']['ready'])
        plan = report['plan_sections']['plans'][0]
        self.assertEqual(plan['problems'], [])
        return plan['trace']

    def missing(self, *rows):
        """What is missing once the feedback table goes on with these rows."""
        return self.trace((self.FIRST, self.FIRST + ''.join(f'{row}\n' for row in rows)))['missing']

    def test_check_lists_missing_feedback(self):
        """S-9: of 2 tasks in source, 1 has a feedback decision."""
        self.assertEqual(self.trace(), {'traced': 2, 'untraced': [], 'missing': ['T-2 has no feedback decision']})

    def test_a_decision_is_read_in_both_languages(self):
        """S-123, S-124 and S-125."""
        for decision, user, missing in (
                ('none', '', []), ('None', '', []), ('不反哺', '', []),
                ('add S-2', '', []), ('tighten R-1, S-2', '', []), ('补充 S-2、R-1', '', []), ('收紧 R-1，S-2', '', []),
                ('loosen R-1', '2026-12-17 agreed', []), ('放宽 R-1', '2026-12-17 同意', []),
                ('loosen R-1', '', [self.UNAGREED]), ('放宽 R-1', '', [self.UNAGREED]),
                ('loosen R-1', 'agreed', [self.UNAGREED]), ('loosen R-1', '2026-12-17', [self.UNAGREED]),
                ('loosen R-1', '2026-99-99 agreed', [self.UNAGREED]), ('loosen R-1', 'not 2026-12-17 agreed', [self.UNAGREED]),
                ('later', '', [self.UNDECIDED]), ('', '', [self.UNDECIDED]), ('add', '', [self.UNDECIDED]),
                ('add T-1', '', [self.UNDECIDED]), ('add S-2 later', '', [self.UNDECIDED]), ('以后再说', '', [self.UNDECIDED]),
                ('add s-99', '', [self.UNDECIDED]), ('Tighten r-1', '', [self.UNDECIDED]),  # S-155: an ID has a capital
                ('ADD S-2', '', []), ('add  S-2,   R-1', '', []), ('loosen R-1', '2026-12-17   agreed', []),  # GitHub shows one space
                ('add S-9', '', ['F-2 names a requirement or scenario this plan lacks: S-9']),
                ('add S-2, R-8, S-9', '', ['F-2 names a requirement or scenario this plan lacks: R-8, S-9'])):
            with self.subTest(decision=decision, user=user):
                self.assertEqual(self.missing(f'| F-2 | T-2 | nothing to change | {decision} | {user} |'), missing)

    def test_the_table_may_be_headed_in_chinese(self):
        heads = ('| ID | Task | Finding | Feedback | User |', '| ID | 任务 | 验证中发现 | 反哺（决定） | 使用者 |')
        self.assertEqual(self.trace(heads)['missing'], ['T-2 has no feedback decision'])
        self.assertEqual(self.trace(heads, (self.FIRST, '| F-1 | T-1 | 没想到会有 0 单的导出 | 放宽 R-1 | |\n'))['missing'],
                         ['F-1 loosens R-1 without the day the user agreed', 'T-2 has no feedback decision'])

    def test_a_row_names_one_task_of_the_plan_and_a_finding(self):
        undecided = 'T-2 has no feedback decision'
        for row, missing in (
                ('| F-2 | T-9 | nothing to change | none | |', ['F-2 names no task of this plan', undecided]),
                ('| F-2 | | nothing to change | none | |', ['F-2 names no task of this plan', undecided]),
                ('| F-2 | T-2 and more | nothing to change | none | |', ['F-2 names no task of this plan', undecided]),
                ('| F-2 | T-2 | | none | |', ['F-2 has no finding']),
                ('| F-1 | T-2 | nothing to change | none | |', ['F-1 is written twice']),
                ('| G-2 | T-2 | nothing to change | none | |', [undecided])):
            with self.subTest(row=row):
                self.assertEqual(self.missing(row), missing)
        # two rows may name one task, and each is read
        self.assertEqual(self.missing('| F-2 | T-2 | nothing to change | none | |', '| F-3 | T-2 | too strict | loosen S-2 | |'),
                         ['F-3 loosens S-2 without the day the user agreed'])

    def test_a_decision_is_asked_of_a_landed_task_with_a_trace(self):
        """S-127: a task in source without any of the three is listed as untraced, as before, and nothing more."""
        state = '| in source | f5a6b7c |'
        for written, missing in (('deployed', ['T-2 has no feedback decision']), ('verified', ['T-2 has no feedback decision']),
                                 ('已入源码', ['T-2 has no feedback decision']), ('dropped', []), ('已放弃', [])):
            with self.subTest(state=written):
                self.assertEqual(self.trace((state, f'| {written} | f5a6b7c |'))['missing'], missing)
        check = '`test_header`: failed at b2c3d4e, passed at f5a6b7c'
        for written in ('proposed', 'accepted'):
            with self.subTest(state=written):
                waiting = ((check, '`test_header`, written first'), (state, f'| {written} | |'))
                self.assertEqual(self.trace(*waiting)['missing'], [])
        bare = (f'| S-2 | {check} | current stage; gate: tests |', '| | | |')
        self.assertEqual(self.trace(bare), {'traced': 1, 'untraced': ['T-2'], 'missing': []})

    def test_a_table_is_read_for_feedback_by_its_column(self):
        """S-128: rows numbered F-1 in another table, such as one of findings, are no feedback."""
        other = '\n| ID | Task | Finding | Fixed |\n|---|---|---|---|\n| F-1 | T-9 | | later |\n| F-1 | T-2 | | later |\n'
        self.assertEqual(self.missing(other.rstrip('\n')), ['T-2 has no feedback decision'])
        self.assertEqual(self.trace(('| Feedback | User |', '| Outcome | User |'))['missing'],
                         ['T-1 has no feedback decision', 'T-2 has no feedback decision'])
        # nor is what reviewers said, in a table whose rows have no such ID
        reviews = '\n| Reviewer | Task | Feedback | Feedback |\n|---|---|---|---|\n| Ann | T-2 | fine | yes |'
        self.assertEqual(self.missing(reviews), ['T-2 has no feedback decision'])
        # a column that is not there is as good as empty
        for old, new, missing in (('| ID | Task | Finding |', '| ID | For | Finding |', ['F-1 names no task of this plan',
                                                                                        'T-1 has no feedback decision']),
                                  ('| ID | Task | Finding |', '| ID | Task | Note |', ['F-1 has no finding'])):
            with self.subTest(new=new):
                self.assertEqual(self.trace((old, new))['missing'], missing + ['T-2 has no feedback decision'])

    def test_a_column_named_twice_is_listed_and_not_read(self):
        """S-20 and S-162: the table is read no further, so no task is said to lack a decision either."""
        for old, new, name in (('| Feedback | User |', '| Feedback | 反哺 |', 'feedback'), ('| Task | Finding |', '| Task | 任务 |', 'task'),
                               ('| Finding | Feedback |', '| Feedback | Feedback |', 'feedback'),
                               ('| Feedback | User |', '| Feedback | **Feedback** |', 'feedback'),
                               ('| Feedback | User |', '| **反哺** | Feedback |', 'feedback'),
                               ('| Feedback | User |', '| *Feedback* | *Feedback* |', 'feedback')):
            with self.subTest(new=new):
                code, report = self.check(self.changed((old, new), ('| F-1 | T-1 |', '| F-1 | T-9 |')))
                self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], [f'a table names its {name} column twice'])
        for first in ('Feedback', '**Feedback**', '[反哺](a(b)c)', 'Feed\u200bback', 'Task', '*Task*'):  # also in the first column
            with self.subTest(first=first):
                code, report = self.check(self.changed(('| ID | Task | Finding |', f'| {first} | Task | Finding |'),
                                                       ('| F-1 | T-1 |', '| F-1 | T-9 |')))
                name = 'task' if 'Task' in first else 'feedback'
                self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], [f'a table names its {name} column twice'])

    def test_a_cell_of_many_marks_is_read_in_time(self):
        """S-163 and S-165: what opens nothing is not looked through again from each mark."""
        for mark in ('<', '<a ', '<!--', '<br ', '<a = ', '[a](', '&', '*', '(', 'F*', 'F*-*',
                     '_www.', '_http://', '[a](' + ' ' * 39990 + 'x', '[a](x' + ' ' * 39990 + 'x', '(' * 39990 + '&#10;)'):
            cell = mark * (40000 // len(mark))
            for table in (f'| ID | {cell} |\n|---|---|\n| T-1 | y |\n',
                          f'| ID | {cell} | Feedback |\n|---|---|---|\n| F-1 | y | none |\n',
                          f'| ID | Task | Feedback |\n|---|---|---|\n| {cell} | T-1 | none |\n',
                          f'| ID | Task | Feedback |\n|---|---|---|\n| 1{cell}1 | T-1 | none |\n',
                          f'| ID | Task | Feedback |\n|---|---|---|\n| [a](b(c)d){cell} | T-1 | none |\n',
                          f'| ID | Task | Feedback |\n|---|---|---|\n| -[a](b(c)d){cell}1 | T-1 | none |\n'):
                start = time.perf_counter()
                reader.plan_block(table)
                self.assertLess(time.perf_counter() - start, 5, (mark, table.replace(cell, '...')))  # the first one too slow ends the test
        start = time.perf_counter()
        self.assertEqual(reader.plan_header_columns(['(' * 80000, 'State (now) (', 'Evidence (a) b (c)']), ({}, set()))
        self.assertLess(time.perf_counter() - start, 5)
        start = time.perf_counter()
        self.assertEqual(reader.plan_shown_text('<!--' * 30000), '<!--' * 30000)
        self.assertLess(time.perf_counter() - start, 5)
        start = time.perf_counter()
        self.assertEqual(len(reader.plan_left_unread(['### ' + 'Task 1a' * 8000], ['line 1: a task heading whose number goes on'])), 1)
        self.assertLess(time.perf_counter() - start, 5)
        start = time.perf_counter()
        self.assertEqual(reader.plan_settled('www.' * 40000), (None, []))
        self.assertLess(time.perf_counter() - start, 5)

    def test_tags_left_out_are_those_the_pattern_finds(self):
        """plan_without_tags reads a text once and leaves out what PLAN_TAG_TEXT would."""
        draw = random.Random(74)
        pieces = ['<', '>', '=', '"', "'", ' ', 'a', '<a', '</a>', '="', "='", '= ', '="x"', '\n', '<!--', '-->']
        texts = ['', '<a>', 'x<a b="c>d">y', "<a b='>' c>z", '<a ="<b>', '<a =<b>', '< a > b', '<<a>', '<a = "b" <c>', "<a ='<b> <c"]
        texts += [''.join(draw.choices(pieces, k=draw.randint(1, 14))) for _ in range(3000)]
        for text in texts:
            self.assertEqual(reader.plan_without_tags(text), re.sub(reader.PLAN_TAG_TEXT, '', text), text)

    def test_an_id_that_may_show_is_the_one_the_pattern_finds(self):
        """plan_maybe_id reads a cell once and finds what PLAN_MAYBE_ID would."""
        draw = random.Random(74)
        pieces = ['F', 'T', 'R', '-', '*', '1', '23', ' ', 'a', '&#45;', '&R;', '&', ';', '_', '|', '[', ']', '(', '反']
        for _ in range(6000):
            cell, kinds = ''.join(draw.choices(pieces, k=draw.randint(0, 12))), draw.choice(('F', 'RST', 'RSTF'))
            found, plain = reader.plan_maybe_id(cell, kinds), re.search(reader.PLAN_MAYBE_ID.format(kinds), cell)
            self.assertEqual(found and found.span(), plain and plain.span(), (cell, kinds))

    def test_a_footnote_mark_in_code_is_text(self):
        """S-171: what looks like a footnote mark inside code, or escaped, is shown as written and belongs to the cell."""
        for cell, first in (('T-9[^x]', 'T-9'), ('**T-9**[^x]', 'T-9'), ('[^x] T-9 [^y]', 'T-9'), ('`T-9`[^x]', 'T-9'), ('`T-9[^x]`', None),
                            ('**`T-9[^x]`**', None), ('``T-9[^x]`` [^y]', None), ('T-9\\[^x]', None), ('`T-9[^x]`[^x]', None)):
            with self.subTest(cell=cell):
                self.assertEqual(reader.plan_first_id(f'| {cell} | y |'), first)
                with tempfile.TemporaryDirectory() as folder:
                    root = Path(folder).resolve()  # a runner's folder may be named through a link
                    (root / 'p.md').write_text(f'# Notes\n\n| Name | Note |\n|---|---|\n| {cell} | y |\n', encoding='utf-8')
                    self.assertEqual(adoption.unmarked_plan(wiki, root, 'p.md') is not None, first is not None)
                    self.assertEqual(len(reader.declared_plan(root, 'p.md')['notes']), 0 if first is None else 1)

    def test_a_plain_link_is_the_one_the_older_pattern_found(self):
        """PLAN_PLAIN_LINK takes a run of spaces in one way only, and finds what it found when it took it in every way."""
        older = (r'!?' + reader.PLAN_BRACKETED + r'(?:\([ \t]*[^\s()<>`\\]*(?:[ \t]+"[^"`<\\\n]*")?[ \t]*\)'
                 r'|\[[^\[\]`<\\\n]*\]|(?![\[(]))')
        draw = random.Random(74)
        pieces = ['[a]', '![a]', '(', ')', ' ', ' ', '\t', '"', '"t"', 'b', 'b.md', '[', ']', '\n', '`', '<', '\\']
        for _ in range(8000):
            text = '[a](' * draw.randint(0, 1) + ''.join(draw.choices(pieces, k=draw.randint(0, 9)))
            self.assertEqual([found.span() for found in re.finditer(reader.PLAN_PLAIN_LINK, text)],
                             [found.span() for found in re.finditer(older, text)], text)

    def test_a_note_in_a_name_is_left_out(self):
        """S-169: a note ends where its bracket closes; one that holds an open bracket ends at the last that closes."""
        for name, shown in (('State', 'State'), ('State (now)', 'State '), ('State (a (b) c)', 'State '), ('状态（甲（乙））', '状态'),
                            ('(a) State (b) (c)', ' State  '), ('State (a (b)', 'State '), ('State (a', 'State (a'),
                            ('State ) (a', 'State ) (a'), ('State (a) b) (c', 'State  b) (c'), ('State (a\nb)', 'State ')):
            with self.subTest(name=name):
                self.assertEqual(reader.plan_without_notes(name), shown)

    def test_a_task_in_a_row_left_unread_is_not_said_to_be_lacking(self):
        """S-168: the reader names the line of the task, requirement or scenario; whether the plan has it cannot be told."""
        for old, new in (('| T-1 | The', '| **T-1** | The'), ('| T-1 | The', '| T-1[^1] | The'), ('| T-1 | The', '| [T-1](a(b)c) | The'),
                         ('| T-1 | The', '| [T](a(b)c)-1 | The')):
            with self.subTest(new=new):
                code, report = self.check(self.changed((old, new)))
                plan = report['plan_sections']['plans'][0]
                self.assertEqual((len(plan['problems']), [item for item in plan['trace']['missing'] if item.startswith('F-')]), (1, []))
                code, report = self.check(self.changed((old, new), ('| F-1 | T-1 |', '| F-1 | T-9 |')))
                lacking = [item for item in report['plan_sections']['plans'][0]['trace']['missing'] if item.startswith('F-')]
                self.assertEqual(lacking, [] if '[T]' in new else ['F-1 names no task of this plan'])
        # S-174: a whole table is left unread, by its header, its divider or its rows
        kept = [item for item in self.changed().splitlines() if item.startswith(('| T-', '| ID | Outcome', '| S-', '| ID | Requirement | Scenario'))]
        tasks, scenarios = kept[-3], kept[0]
        for old, new in ((tasks, tasks[:-2]), (tasks + '\n|', tasks + '\n'), (scenarios, scenarios[:-2]), (kept[-2], kept[-2][2:])):
            with self.subTest(old=old[:20], new=new[-20:]):
                code, report = self.check(self.changed((old, new)))
                plan = report['plan_sections']['plans'][0]
                self.assertTrue(plan['problems'])
                self.assertEqual([item for item in plan['trace']['missing'] if item.startswith('F-')], [])
        # an ID only mentioned in a line that is no row, or the end of a word before a link's target, stands for no row
        for text in ('[^1]: S-3 is the import of an empty file.\n', '> S-3, from [the review](a_(b)).\n', '[^1]: See https://x.org/ISSUES/2026-12-01.\n',
                     '| Source | Note |\n|---|---|\n| [DNS](https://x.org/DNS_(protocol)#section-2) | names |\n'):
            with self.subTest(text=text):
                code, report = self.check(self.changed((self.FIRST, self.FIRST.replace('add S-2', 'add S-3') + '\n' + text)))
                plan = report['plan_sections']['plans'][0]
                self.assertTrue(plan['problems'])
                self.assertIn('F-1 names a requirement or scenario this plan lacks: S-3', plan['trace']['missing'])
        code, report = self.check(self.changed((self.FIRST, self.FIRST + '\n| Source | Task | Feedback |\n|---|---|---|\n| [Notes PDF](notes_(v2)-2026.pdf) | T-2 | fine |\n')))
        self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], ['T-2 has no feedback decision'])
        code, report = self.check(self.changed((self.FIRST, self.FIRST + '| [Notes PDF](notes_(v2)-2026.pdf) | T-2 |\n')))
        self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], ['T-2 has no feedback decision'])
        # a table of tasks in a quote is one left unread, too
        table = [item for item in self.changed().splitlines() if item.startswith(('| T-', '| ID | Outcome'))]
        code, report = self.check('\n'.join('> ' + item if item in table or item == '|' + '---|' * 8 else item for item in self.changed().splitlines()) + '\n')
        self.assertEqual([item for item in report['plan_sections']['plans'][0]['trace']['missing'] if item.startswith('F-')], [])
        # a character that takes no room is no part of what a cell shows; a row's own ID with one is left unread
        for old, new, missing in (('| F-1 | T-1 |', '| F-1 | T-1\u200b |', ['T-2 has no feedback decision']), ('| add S-2 |', '| add\u00ad S-2 |', ['T-2 has no feedback decision']),
                                  ('| F-1 | T-1 |', '| F-1\u200b | T-1 |', ['T-2 has no feedback decision']),
                                  ('| F-1 | T-1 |', '| F-1\u200b | T-9 |', ['T-1 has no feedback decision', 'T-2 has no feedback decision'])):
            with self.subTest(new=new):
                self.assertEqual(self.trace((old, new))['missing'], missing)
        for name in ('S-2', 'R-1'):
            with self.subTest(name=name):
                code, report = self.check(self.changed((f'\n| {name} |', f'\n| **{name}** |'), (self.FIRST, self.FIRST.replace('add S-2', f'add {name}, S-9'))))
                self.assertIn('F-1 names a requirement or scenario this plan lacks: S-9', report['plan_sections']['plans'][0]['trace']['missing'])

    def test_a_feedback_header_with_a_long_note_is_known(self):
        """S-166: a name is known whatever the length of the note after it."""
        note = 'a' * 1000
        for name in (f'Feedback ({note})', f'**Feedback** ({note})', f'反哺（{note}）', 'Feedback (none, or add (see guide))'):
            with self.subTest(name=name[:14]):
                row = f'\n| ID | Task | {name} |\n|---|---|---|\n| **C-1** | T-2 | unrelated |\n'
                code, report = self.check(self.changed((self.FIRST, self.FIRST + row)))
                self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], ['T-2 has no feedback decision'])
                code, report = self.check(self.changed(('| Feedback | User |', f'| {name} | User |'), ('| F-1 | T-1 |', '| F-1 | T-9 |')))
                self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'][0], 'F-1 names no task of this plan')

    def test_a_cell_the_plan_reader_leaves_unread_is_not_also_missing(self):
        """S-129: the plan reader lists the cell; what it would hold cannot be told."""
        row = '| F-2 | T-2 | too strict | loosen R-1 | 2026-12-17 agreed |'
        for old, new in (('F-2', '*F-2*'), ('T-2', '*T-2*'), ('too strict', '*too* strict'), ('loosen R-1', '*loosen* R-1'),
                         ('2026-12-17 agreed', '*2026-12-17* agreed')):
            with self.subTest(new=new):
                self.assertEqual(row.count(old), 1)
                code, report = self.check(self.changed((self.FIRST, self.FIRST + row.replace(old, new) + '\n')))
                plan = report['plan_sections']['plans'][0]
                self.assertEqual((code, len(plan['problems']), plan['trace']['missing']), (1, 1, []), plan)
        # an unread first cell stands for a feedback ID only where it may show one (S-156), whatever heads it (S-157)
        for head in ('ID', 'ID (stable)', '编号', 'Reviewer', '*ID*'):
            for name, missing in (('*Ann*', 1), ('**C-1**', 1), ('**T-1**', 1), ('**意见1**', 1), ('[S-1](a(b)c)', 1),
                                  ('*F-2*', 0), ('**F-2**', 0), ('F&#45;2', 0), ('[F-2](a(b)c)', 0)):
                for task in ('T-2', '**T-2**'):
                    with self.subTest(head=head, name=name, task=task):
                        reviews = f'\n| {head} | Task | Finding | Feedback |\n|---|---|---|---|\n| {name} | {task} | fine | none |\n'
                        code, report = self.check(self.changed((self.FIRST, self.FIRST + reviews)))
                        plan = report['plan_sections']['plans'][0]
                        self.assertEqual(plan['trace']['missing'], ['T-2 has no feedback decision'] * missing)
                        self.assertEqual(len(plan['problems']), 1 + task.count('**T') + head.count('*ID'))
        # a table whose first column is the task holds no feedback rows, also when that name is unread
        for head in ('Task', '**Task**'):
            reviews = f'\n| {head} | Feedback |\n|---|---|\n| T-2 | fine |\n| *T-2* | fine |\n'
            code, report = self.check(self.changed((self.FIRST, self.FIRST + reviews)))
            self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], ['T-2 has no feedback decision'])
        # a column whose name is unread is neither empty nor read, as on a page named under plans (S-152)
        heads, row = '| ID | Task | Finding | Feedback | User |', '| F-2 | T-2 | too strict | tighten R-1 | |\n'
        for name in ('Task', 'Finding', 'Feedback', 'User'):
            for form, problems in (('**{}**', 1), ('[{}](a(b)c)', 1), ('[*{}*](<a b>)', 1), ('**[{} (it)](a(b))**', 1),  # S-160
                                   ('{}[^1]', 1), ('**{}**[^1]', 1), ('{}<sup>1</sup>', 1), ('{} ([it](a(b)c))', 1), ('(it) [{}](a(b)c)', 1),  # S-167
                                   ('{}\u200b', 0), ('\u00ad{}', 0)):  # GitHub shows such a name as any other: it is read
                with self.subTest(name=name, form=form):
                    code, report = self.check(self.changed((heads, heads.replace(name, form.format(name))),
                                                           (self.FIRST, self.FIRST + row)))
                    plan = report['plan_sections']['plans'][0]
                    self.assertEqual((len(plan['problems']), plan['trace']['missing']), (problems, []))
        # one that only starts with the name is another column
        for name in ('*Task^2*', '*Task$2*', '**Task$2$**', '*Task* [2]', '*Task2*', '**Feedback 2**[^1]', '*Task*2', '**User3**<sup>1</sup>', '**User story**', '**Task-list**', '**Finding / place**', '**Users**', '*Task: owner*', "*Task's owner*",  # S-172
                     "**User's role**", '**Feedback — reason**', '**反哺：理由**', '**Finding #2**', '**Feedback 2**', '**Feedback?**',
                     "Task's owner[^1]", 'Task: **owner**', '**Task (x) list**'):
            self.assertEqual(reader.plan_feedback_names(f'| ID | {name} | Task | Feedback |'), {2: 'Task', 3: 'Feedback'})
        for name in ('Task[^note]', '**Task** [^1] [^2]', 'Task<sup>12</sup>', '**Task<sup>a</sup>**', '*Task* <sup>1</sup>', '[Task][x]', '[Task (it)](a(b)) (it)', '![i](a.png) *Task*', '**Task**\\*', 'Task$^1$'):
            self.assertEqual(reader.plan_feedback_names(f'| ID | {name} | Feedback |'), {1: 'Task', 2: 'Feedback'})
        for name in ('Task:', 'Task1', 'Task^2', 'Feedback 2', 'User.'):  # one the reader reads is known by its whole name
            self.assertEqual(reader.plan_feedback_names(f'| ID | {name} | Task | Feedback |'), {2: 'Task', 3: 'Feedback'})
        # S-161: a row with a cell too few or too many is named once, and what it decides cannot be told
        for row in ('| F-2 | T-2 | too strict | tighten R-1 |', '| F-2 | T-2 | too strict | none | | |', '| *F-2* | T-2 |'):
            with self.subTest(row=row):
                code, report = self.check(self.changed((self.FIRST, f'{self.FIRST}{row}\n')))
                plan = report['plan_sections']['plans'][0]
                self.assertEqual((len(plan['problems']), plan['trace']['missing']), (1, []))
        code, report = self.check(self.changed((self.FIRST, f'{self.FIRST}| G-2 | T-2 |\n')))
        self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], ['T-2 has no feedback decision'])
        # the same row without its day, and with its task unread: what can be read is still judged
        code, report = self.check(self.changed((self.FIRST, self.FIRST + '| F-2 | *T-2* | too strict | loosen R-1 | |\n')))
        self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], [self.UNAGREED])


class AcceptanceGaps(PlanCase):
    """R-23 and T-76: `check` lists under each plan's `gaps` what a machine can tell is missing by the SBTS acceptance
    criteria, and under `unchecked` what it could not look at and why, without changing `ready` or its exit code
    (S-11 to S-15 and S-184 to S-216 in docs/wiki/sdd-roadmap.md)."""
    PAGE = 'docs/wiki/orders.md'
    # two tasks not yet landed, so that no revision is looked up unless a test writes one
    PLAN = (LANDED_PLAN.replace(': failed at a1b2c3d, passed at e4f5a6b', ', written first')
            .replace(': failed at b2c3d4e, passed at f5a6b7c', ', written first')
            .replace('| in source | e4f5a6b |', '| accepted | |').replace('| in source | f5a6b7c |', '| accepted | |'))
    SECOND = '| R-2 | The file can be printed | WHEN the user prints THEN 1 page comes out |\n'
    THIRD = '| S-3 | R-2 | Given 1 order when the user prints then 1 page comes out |\n'

    def setUp(self):
        super().setUp()
        # Git asks no folder above the fixture, so the result does not depend on where the temporary folder lies
        ceiling = unittest.mock.patch.dict(os.environ, {'GIT_CEILING_DIRECTORIES': str(self.root.parent)})
        ceiling.start()
        self.addCleanup(ceiling.stop)
        self.top = None  # the top of the repository, where it is not the root

    def changed(self, *pairs, page=None):
        page = self.PLAN if page is None else page
        for old, new in pairs:
            self.assertEqual(page.count(old), 1, old)
            page = page.replace(old, new)
        return page

    def git(self, *args):
        options = ('-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false',
                   '-c', 'core.autocrlf=false', '-c', 'core.hooksPath=')
        done = subprocess.run(['git', '-C', str(self.top or self.root), *options, *args], stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=60, env=wiki.git_environment())
        self.assertEqual(done.returncode, 0, done.stderr.decode(errors='replace'))
        return done.stdout.decode().strip()

    def commit(self, page=None, name=None):
        """One more commit, with the page as given or else only a changed source file; its first 10 digits."""
        if not ((self.top or self.root) / '.git').exists():
            self.git('init', '-q')
        if page is None:
            page, name = (self.root / 'src/orders.py').read_text(encoding='utf-8') + '# changed\n', 'src/orders.py'
        self.put(name or self.PAGE, page)
        self.git('add', '--all')
        self.git('commit', '-q', '-m', 'change')
        return self.git('rev-parse', 'HEAD')[:10]

    def plan(self, page):
        """The report of the page's one plan, which passes whatever it lists: it is reported only."""
        code, report = self.check(page)
        self.assertEqual(code, 0, report)
        self.assertTrue(report['valid'], report)
        self.assertTrue(report['plan_sections']['ready'], report)
        plan = report['plan_sections']['plans'][0]
        self.assertEqual(plan['problems'], [])
        return plan

    def gaps(self, page):
        return self.plan(page).get('gaps')

    def test_check_lists_sbts_acceptance_gaps(self):
        plan = self.plan(self.PLAN)
        self.assertEqual((plan.get('gaps'), 'unchecked' in plan), ([], False))
        # S-11: of 2 requirements, each named by a task, 1 has an acceptance of only TBD
        added = ('| R-1 | The report holds every order |', self.SECOND + '| R-1 | The report holds every order |')
        page = self.changed(added, ('| R-1 | S-2 | `test_header`', '| R-2 | S-2 | `test_header`'))
        self.assertEqual(self.gaps(page), [])
        self.assertEqual(self.gaps(self.changed(('WHEN the user prints THEN 1 page comes out', 'TBD'), page=page)),
                         ['R-2 has an acceptance that is not WHEN … THEN …: TBD', 'R-2 holds a placeholder: TBD'])
        # S-12: of 2 requirements and 3 scenarios, 1 requirement and 1 scenario are named by no task
        page = self.changed(added, ('| S-1 | R-1 |', self.THIRD + '| S-1 | R-1 |'))
        self.assertEqual(self.gaps(page), ['R-2 is named by no task', 'S-3 is named by no task'])
        # S-13: a landed task whose failing revision is in the history and whose passing revision is in no commit
        failed = self.commit(self.PLAN)
        landed = ('| S-1 | `test_rows`, written first | current stage; gate: tests | accepted | |',
                  f'| S-1 | `test_rows`: failed at {failed}, passed at e4f5a6b | current stage; gate: tests | in source | e4f5a6b |')
        plan = self.plan(self.changed(landed))
        self.assertEqual((plan.get('gaps'), 'unchecked' in plan),
                         (['T-1 names e4f5a6b, which is not in this history'], False))
        # S-14: a task names 2 scenarios, the plan at its failing revision held 1, and no feedback row of its own adds the other
        late = self.changed(('| S-1 | `test_rows`, written first |', f'| S-1, S-3 | `test_rows`: failed at {failed} |'),
                            ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |'))
        plan = self.plan(late)
        self.assertEqual((plan.get('gaps'), 'unchecked' in plan),
                         ([f'T-1 names S-3, which the plan at {failed} lacks and no feedback row of its own adds'], False))
        # S-15: the task's own feedback row adds it
        plan = self.plan(self.changed(('| add S-2 |', '| add S-3 |'), page=late))
        self.assertEqual((plan.get('gaps'), 'unchecked' in plan), ([], False))

    def recorded(self, record, *pairs, state='accepted', evidence='', page=None):
        """The plan with T-1's first check saying where it ran."""
        return self.changed(('| S-1 | `test_rows`, written first | current stage; gate: tests | accepted | |',
                             f'| S-1 | `test_rows`: {record} | current stage; gate: tests | {state} | {evidence} |'),
                            *pairs, page=page)

    def told(self, page):
        """(gaps, unchecked) of the page's one plan."""
        plan = self.plan(page)
        return plan.get('gaps'), plan.get('unchecked')

    def test_a_scenario_writes_its_when_once_outside_examples(self):
        """S-184: an English scenario with 2 「when」 outside its examples is listed; one inside 「」 is an example."""
        case = 'Given 0 orders when the export ends then the file holds only its header, 1 line'
        self.assertEqual(self.gaps(self.changed((case, case + ' when it is read'))),
                         ['S-2 writes when 2 times outside 「」, not once'])
        self.assertEqual(self.gaps(self.changed((case, case + ' with「when」in it'))), [])
        self.assertEqual(self.gaps(self.changed((case, case + ' whenever it is read'))), [])  # another word
        plan = self.plan(self.changed((case, 'The file holds only its header')))  # no case: the trace says so, once
        self.assertEqual((plan['gaps'], plan['trace']['missing']), ([], ['S-2 is not one Given … when … then … case']))

    def test_a_chinese_scenario_writes_its_parts_once(self):
        """S-185, S-186: 2 「那么」 outside the examples are listed; the 当 of 「当前」 is not counted as a second trigger."""
        case = 'Given 0 orders when the export ends then the file holds only its header, 1 line'
        chinese = '假如有 0 张订单，当导出结束，那么文件只有表头这 1 行'
        self.assertEqual(self.gaps(self.changed((case, chinese))), [])
        self.assertEqual(self.gaps(self.changed((case, chinese + '，那么再没有别的'))),
                         ['S-2 writes 那么 2 times outside 「」, not once'])
        self.assertEqual(self.gaps(self.changed((case, chinese.replace('假如', '假如「假如」的') + '，「那么」不算'))), [])
        self.assertEqual(self.gaps(self.changed((case, chinese + '，当前没有别的'))), [])  # S-186
        self.assertEqual(self.gaps(self.changed((case, '「假如」有 0 张订单，假如是这样，当导出结束，那么文件有 1 行，「那么」'))), [])
        self.assertEqual(reader.plan_case_gap('S-2', chinese + '，当前没有别的', ('假如', '当', '那么')),
                         'S-2 writes 当 2 times outside 「」, not once')  # as this repository's own test asks
        self.assertEqual(reader.plan_case_gap('S-2', '假如 1，假如 2，当 3，那么 4，那么 5'),
                         'S-2 writes 假如 2 times and 那么 2 times outside 「」, not once')

    def test_a_placeholder_in_a_cell_is_listed(self):
        """S-187, S-188, S-217, S-218, S-219, S-267, S-268, S-269: a gate of only TBD is listed; an ellipsis only where
        the cell holds nothing else, a Latin mark only in capitals, and 待定 or 待补 only where no word goes on after it."""
        gate = '`test_header`, written first | current stage; gate: tests'
        self.assertEqual(self.gaps(self.changed((gate, gate[:-5] + 'TBD'))), ['T-2 holds a placeholder: TBD'])
        self.assertEqual(self.gaps(self.changed((gate, gate[:-5] + '「TBD」'))), [])
        for case, cell, marks in (('S-188', 'The header is written…', []), ('S-267', '…', ['…']),
                                  ('S-217', 'Row 1 … row 9 are written', []), ('S-218', 'The run shows 3 todo', []),
                                  ('S-219', '待定项清单写进文件', []), ('S-269', '日期待定', ['待定'])):
            with self.subTest(case=case):
                self.assertEqual(self.gaps(self.changed(('| An empty export keeps its header |', f'| {cell} |'))),
                                 [f'T-2 holds a placeholder: {mark}' for mark in marks])
        self.assertEqual(self.gaps(self.changed((gate, gate[:-5] + 'TODO'))), ['T-2 holds a placeholder: TODO'])  # S-268
        for cell, marks in (('...', ['...']), ('wait ... then', []), ('a...b', []), ('…；', []), ('(…)', []), (' …  ', ['…']),
                            ('3 todo', []), ('Todo', []), ('TBD later', ['TBD']), ('docs/TODO.md', []), ('TODO-list', []), ('`TODO` in the code', ['TODO']), ('待补充', []), ('待补 2 张图', ['待补']),
                            ('待定（见下）', ['待定']), ('待定2 项', []), ('待定a', []),
                            ('TODO: 待定 and 待补', ['TODO', '待定', '待补']), ('等待定夺', []), ('tests/todo2.py', []),
                            ('2026-12-01', []), ('todo.md', []), ('TBD-2', ['TBD']), ('tbd, Tba', []), ('TBA, TBD', ['TBA', 'TBD']),
                            ('日期待定。', ['待定']), ('…later', []), ('sooner…', []),
                            ('「…」 … 「TBD」', ['…']), ('TBD TBD', ['TBD'])):
            with self.subTest(cell=cell):
                page = self.changed(('| An empty export keeps its header |', f'| {cell} |'))
                self.assertEqual(self.gaps(page), [f'T-2 holds a placeholder: {mark}' for mark in marks])
        # this repository's test counts every one of them
        self.assertEqual(reader.plan_placeholders('a… … todo 待定项'), [('…', False), ('…', False), ('todo', False), ('待定', False)])
        # every cell of a row with an ID is read, a feedback row among them
        self.assertEqual(self.gaps(self.changed(('| Nobody had thought of an export without orders |', '| TBA |'))),
                         ['F-1 holds a placeholder: TBA'])
        self.assertEqual(self.gaps(self.changed(('| S-2 | R-1 | Given 0 orders', '| S-2 | R-1 | Given 0 TODO orders'))),
                         ['S-2 holds a placeholder: TODO'])
        # a mark two cells of one row hold is listed once
        self.assertEqual(self.gaps(self.changed(('| An empty export keeps its header |', '| TBD |'), (gate, gate[:-5] + 'TBD'))),
                         ['T-2 holds a placeholder: TBD'])

    def test_an_acceptance_may_be_written_with_shall(self):
        """S-189: WHEN … THE … SHALL … without THEN is an acceptance too, as the guide writes it."""
        then = 'WHEN the export ends THEN the file holds each order'
        shall = 'WHEN the page reloads THE SYSTEM SHALL show the saved total'
        self.assertEqual(self.gaps(self.changed((then, shall))), [])
        self.assertEqual(self.gaps(self.changed((then, 'WHEN THE page reloads THE SYSTEM SHALL show it'))), [])
        for wrong in ('WHEN the page reloads THE SYSTEM shows the saved total', 'WHEN the page reloads SHALL show it',
                      'WHEN the page reloads THE SHALL show it', 'WHEN the page reloads THE SYSTEM SHALL',
                      'WHEN THE SYSTEM SHALL show it', 'when the page reloads then it shows the total',
                      'WHEN a THEN b THEN c', 'WHEN a THEN', 'WHEN THEN b', 'The file holds each order',
                      'WHEN a THE b SHALL c THEN THEN d'):
            with self.subTest(wrong=wrong):
                self.assertEqual(self.gaps(self.changed((then, wrong))),
                                 [f'R-1 has an acceptance that is not WHEN … THEN …: {wrong}'])
        # each clause is asked by itself, and an example is no part of one
        self.assertEqual(self.gaps(self.changed((then, f'{then}; WHEN it is empty; {shall}'))),
                         ['R-1 has an acceptance that is not WHEN … THEN …: WHEN it is empty'])
        self.assertEqual(self.gaps(self.changed((then, f'「WHEN」{then}「THEN」'))), [])
        self.assertEqual(self.gaps(self.changed((then, f'First {then}'))),
                         ['R-1 has an acceptance that is not WHEN … THEN …: First'])
        self.assertEqual(reader.plan_acceptance_clauses(f'{then}; {shall}; WHEN x'),
                         [(then, 'then'), (shall, 'shall'), ('WHEN x', 'neither')])

    def test_reading_a_long_acceptance_stays_fast(self):
        for cell in ('WHEN ' + 'THE ' * 20000, 'WHEN a ' + 'THE b ' * 20000, 'WHEN ' * 20000, 'WHEN a THEN ' * 20000,
                     '「' * 40000, '…' * 40000, 'a.' * 20000, '假如' + '当' * 40000 + '那么 1', '「a」' + '... ' * 240000,
                     '\u3000' + '…' * 300000):
            start = time.perf_counter()
            reader.plan_acceptance_clauses(cell), reader.plan_placeholders(cell), reader.plan_case_counts(cell)
            self.assertLess(time.perf_counter() - start, 5, cell[:20])

    def test_without_a_repository_the_other_gaps_are_still_listed(self):
        """S-190, S-192: outside a Git repository a recorded revision is not looked up, which is said once; with no
        recorded revision nothing is said and Git is not asked."""
        page = self.recorded('failed at a1b2c3d', ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |'))
        self.assertEqual(self.told(page), (['S-3 is named by no task'], [
            'the revisions the first checks record were not looked up: Git finds no repository here that it will read']))
        with unittest.mock.patch.object(reader, 'history_git', side_effect=AssertionError('Git was asked')):
            self.assertEqual(self.told(self.PLAN), ([], None))  # S-192

    def test_a_shallow_clone_is_not_asked_for_revisions(self):
        """S-191: in a clone of 1 commit the revisions are not looked up, and none is said to be missing."""
        failed = self.commit(self.PLAN)
        self.commit(self.recorded(f'failed at {failed}, passed at e4f5a6b', state='in source', evidence='e4f5a6b'))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        clone = Path(temp.name).resolve() / 'clone'
        self.git('clone', '-q', '--depth', '1', self.root.as_uri(), str(clone))
        self.root, page = clone, (clone / self.PAGE).read_text(encoding='utf-8')
        with unittest.mock.patch.dict(os.environ, {'GIT_CEILING_DIRECTORIES': str(clone.parent)}):
            self.assertEqual(self.told(page), ([], [
                'the revisions the first checks record were not looked up: the clone is shallow, so its history is not whole']))

    def test_a_failure_is_before_its_pass(self):
        """S-193: both revisions are in the history, and the failure comes after the pass or is the same commit."""
        first, second = self.commit(self.PLAN), self.commit()
        self.assertEqual(self.told(self.recorded(f'failed at {first}, passed at {second}', state='in source', evidence='x')),
                         ([], None))
        self.assertEqual(self.told(self.recorded(f'failed at {second}, passed at {first}', state='in source', evidence='x')),
                         ([f'T-1 fails at {second}, which is not before {first}'], None))
        self.assertEqual(self.told(self.recorded(f'failed at {first}, passed at {first}', state='in source', evidence='x')),
                         ([f'T-1 fails at {first}, which is not before {first}'], None))
        # a commit on another line of a merge is no ancestor either
        self.git('checkout', '-q', '-b', 'side', first + '~0')
        side = self.commit()
        self.git('checkout', '-q', '-')
        self.git('merge', '-q', '--no-ff', '-m', 'merge', 'side')
        merged = self.git('rev-parse', 'HEAD')[:10]
        for failed, passed, gaps in ((side, second, [f'T-1 fails at {side}, which is not before {second}']),
                                     (side, merged, []), (second, merged, []), (first, side, [])):
            with self.subTest(failed=failed, passed=passed):
                self.assertEqual(self.told(self.recorded(f'failed at {failed}, passed at {passed}', state='in source',
                                                         evidence='x')), (gaps, None))

    def test_a_revision_on_an_unmerged_branch_is_not_in_the_history(self):
        """S-194, S-241: the history is that of the checked-out commit, so a commit only another branch holds is not in
        it, nor one that only a replacement made in this clone joins to it."""
        failed = self.commit(self.PLAN)
        self.git('checkout', '-q', '-b', 'side')
        side = self.commit()
        self.git('checkout', '-q', '-')
        self.assertEqual(self.told(self.recorded(f'failed at {failed}, passed at {side}', state='in source', evidence='x')),
                         ([f'T-1 names {side}, which is not in this history'], None))
        # nor one that only a replacement made in this clone joins to it: commits are read as the repository stores them
        self.git('replace', '--graft', self.git('rev-parse', 'HEAD'), self.git('rev-parse', 'side'))
        self.assertEqual(self.git('merge-base', '--is-ancestor', 'side', 'HEAD'), '')  # Git itself follows it
        self.assertEqual(self.told(self.recorded(f'failed at {failed}, passed at {side}', state='in source', evidence='x')),
                         ([f'T-1 names {side}, which is not in this history'], None))

    def test_a_plan_that_cannot_be_compared_is_said_so(self):
        """S-195, S-196: where the failing revision held no such page, or the page marked no plan, nothing is said to
        have come late; it is said once that the plan there was not compared."""
        before = self.commit()  # the page is not there yet
        unmarked = self.commit(self.changed(('<!-- pws:plan -->\n', ''), ('<!-- /pws:plan -->\n', '')))
        marked = self.commit(self.PLAN)
        late = ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')
        for failed, why in ((before, 'the page was not there'), (unmarked, 'the page marked no plan there')):
            with self.subTest(why=why):
                page = self.recorded(f'failed at {failed}', late).replace('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
                self.assertEqual(self.told(page), ([], [f'what T-1 names was not compared with the plan at {failed}: {why}']))
        page = self.recorded(f'failed at {marked}', late).replace('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        self.assertEqual(self.told(page), ([f'T-1 names S-3, which the plan at {marked} lacks and no feedback row of its own adds'], None))

    def test_an_earlier_plan_is_read_as_it_was(self):
        late = ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')
        names = ('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        line = 'T-1 names S-3, which the plan at {} lacks and no feedback row of its own adds'
        sentence = 'what T-1 names was not compared with the plan at {}: {}'
        # a cell outside the subset then: what the plan held is not known
        failed = self.commit(self.changed(('| The rows are written |', '| The *rows* are written |')))
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', late, names)),
                         ([], [sentence.format(failed, 'the plan there holds lines the check does not read')]))
        # a picture the plan showed then and that is gone since hides no row
        self.put('docs/wiki/shot.png', 'png')
        failed = self.commit(self.changed(('```mermaid', '![shot](shot.png)\n\n```mermaid')))
        (self.root / 'docs/wiki/shot.png').unlink()
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', late, names)), ([line.format(failed)], None))
        # line ends written as CR LF then
        (self.root / self.PAGE).write_bytes(self.PLAN.replace('\n', '\r\n').encode())
        self.git('add', '--all')
        self.git('commit', '-q', '-m', 'crlf')
        failed = self.git('rev-parse', 'HEAD')[:10]
        self.assertEqual(self.told(self.recorded(f'failed at {failed}')), ([], None))
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', late, names)), ([line.format(failed)], None))
        # a page that was not UTF-8 then
        (self.root / self.PAGE).write_bytes(self.PLAN.encode() + b'\xff\n')
        self.git('add', '--all')
        self.git('commit', '-q', '-m', 'bytes')
        failed = self.git('rev-parse', 'HEAD')[:10]
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', late, names)),
                         ([], [sentence.format(failed, 'the page was not UTF-8 there')]))
        # the page was a folder then
        (self.root / self.PAGE).unlink()
        self.put(self.PAGE + '/inner.md', 'x\n')
        self.git('add', '--all')
        self.git('commit', '-q', '-m', 'folder')
        failed = self.git('rev-parse', 'HEAD')[:10]
        (self.root / self.PAGE / 'inner.md').unlink()
        (self.root / self.PAGE).rmdir()
        self.commit(self.PLAN)
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', late, names)),
                         ([], [sentence.format(failed, 'the page was not a file there')]))
        # two marked plans then: which of them the task belonged to is not told
        both = self.PLAN + '\n## More\n<!-- pws:plan -->\n| ID | Requirement | Scenario |\n|---|---|---|\n' + \
            self.THIRD.replace('R-2', 'R-1') + '<!-- /pws:plan -->\n'
        failed = self.commit(both)
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', late, names)),
                         ([], [sentence.format(failed, 'the page marked 2 plans there')]))
        # a second marker left open then: check reported 2 plans of that page
        failed = self.commit(self.PLAN + '\n## More\n<!-- pws:plan -->\n')
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', late, names)),
                         ([], [sentence.format(failed, 'the page marked 2 plans there')]))

    def test_a_reworded_or_renumbered_scenario_did_not_come_late(self):
        """S-197: a scenario whose words changed after the failing check is left to the review, and one that was only
        given another number was there."""
        failed = self.commit(self.PLAN)
        case = 'Given 2 orders when the export ends then the file holds 2 rows'
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', (case, case + ' and 1 header'))), ([], None))
        renumbered = self.recorded(f'failed at {failed}', ('| S-1 | R-1 |', '| S-7 | R-1 |')).replace(
            '| R-1 | S-1 | `test_rows`', '| R-1 | S-7 | `test_rows`')
        self.assertEqual(self.told(renumbered), ([], None))
        # the same words under a requirement that was not there then: the plan held them, so it did not come late (S-245)
        moved = self.recorded(f'failed at {failed}', ('| S-1 | R-1 |', '| S-7 | R-2 |'), (
            '| R-1 | The report holds every order |', self.SECOND + '| R-1 | The report holds every order |')).replace(
            '| R-1 | S-1 | `test_rows`', '| R-1, R-2 | S-7 | `test_rows`')
        self.assertEqual(self.told(moved), ([], None))
        # a scenario the plan lacks now is the trace's to report
        lost = self.recorded(f'failed at {failed}').replace('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-9 | `test_rows`')
        self.assertEqual(self.told(lost), ([], None))

    def test_a_root_below_the_top_of_the_repository_is_read(self):
        """S-198: the page is looked up from the top of the repository, wherever under it the Wiki's root lies."""
        self.top, self.root = self.root, self.root / 'app'
        self.put('src/orders.py', 'def total(items):\n    return sum(items)\n')
        self.put('docs/wiki/routes.json', json.dumps(manifest()))
        failed, passed = self.commit(self.PLAN), self.commit()
        self.assertEqual(self.told(self.recorded(f'failed at {failed}, passed at {passed}', state='in source', evidence='x')),
                         ([], None))
        late = self.recorded(f'failed at {failed}', ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')).replace(
            '| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        self.assertEqual(self.told(late), ([f'T-1 names S-3, which the plan at {failed} lacks and no feedback row of its own adds'], None))

    def test_a_repository_that_does_not_hold_the_page_is_not_asked(self):
        # a project that lies, untracked, in a folder of another repository: its revisions are not that history's
        self.top, self.root = self.root, self.root / 'app'
        self.put('src/orders.py', 'def total(items):\n    return sum(items)\n')
        self.put('docs/wiki/routes.json', json.dumps(manifest()))
        (self.top / '.gitignore').write_text('app/\n', encoding='utf-8')
        self.git('init', '-q')
        self.git('add', '--all')
        self.git('commit', '-q', '-m', 'other')
        self.assertEqual(self.told(self.recorded('failed at a1b2c3d')), ([], [
            'the revisions the first checks record were not looked up: the commit HEAD names does not hold this page']))
        # a repository without a commit
        self.top = self.root
        self.git('init', '-q')
        self.assertEqual(self.told(self.recorded('failed at a1b2c3d')), ([], [
            'the revisions the first checks record were not looked up: HEAD names no commit that Git lists']))

    def test_no_gap_is_listed_while_a_line_is_unread(self):
        """S-199: with a cell outside the subset, what a hidden row lacks cannot be told, so no gap is listed."""
        page = self.changed(('| An empty export keeps its header |', '| An *empty* export keeps its header |'),
                            ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |'))
        code, report = self.check(page)
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, len(plan['problems']), plan['gaps'], plan['unchecked']), (1, 1, [], [
            'no gap is listed while the plan holds lines outside the plan subset (problems): put those right first, '
            'then the rest is looked at']))
        # a plan whose marker is not closed is not read to its end either
        code, report = self.check(self.changed(('<!-- /pws:plan -->\n', ''), (
            '| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((plan['problems'], plan['gaps'], len(plan['unchecked'])), (['plan marker is not closed'], [], 1))
        # what the plan's shape lacks hides no row
        code, report = self.check(self.changed(('```mermaid\nflowchart LR\n  T1[T-1 rows] --> T2[T-2 header]\n```\n', ''), (
            '| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, len(plan['problems']), plan['gaps'], 'unchecked' in plan), (1, 1, ['S-3 is named by no task'], False))

    def test_gaps_change_neither_ready_nor_the_exit_code(self):
        """S-203: a plan of the right shape with 3 gaps passes, and all 3 are listed."""
        gate = '`test_header`, written first | current stage; gate: tests'
        page = self.changed(('| R-1 | The report holds every order |', self.SECOND + '| R-1 | The report holds every order |'),
                            ('| S-1 | R-1 |', self.THIRD + '| S-1 | R-1 |'), (gate, gate[:-5] + 'TBD'))
        code, report = self.check(page)
        self.assertEqual((code, report['valid'], report['ready'], report['plan_sections']['ready']), (0, True, True, True))
        self.assertEqual(report['plan_sections']['plans'][0]['gaps'], [
            'T-2 holds a placeholder: TBD', 'R-2 is named by no task', 'S-3 is named by no task'])
        self.assertIn('Reported only', report['plan_sections']['gaps_scope'])

    def test_who_names_a_requirement_or_scenario(self):
        """S-204 and the rest of who serves what: a column named twice is not read, so nothing is said of it; what is
        dropped needs no task, and a dropped task serves nothing."""
        header = '| ID | Outcome | Requirements | Scenarios | First check |'
        twice = self.changed((header, header.replace('| Scenarios |', '| Scenarios | Scenarios |')),
                             ('|---|---|---|---|---|---|---|---|', '|---|---|---|---|---|---|---|---|---|'),
                             ('| R-1 | S-1 | `test_rows`', '| R-1 | | S-1 | `test_rows`'),
                             ('| R-1 | S-2 | `test_header`', '| R-1 | | S-2 | `test_header`'))
        plan = self.plan(twice)
        self.assertEqual((plan['gaps'], plan['trace']['missing'][:1]), ([], ['a table names its scenarios column twice']))
        # one task table of two names the column twice: what its tasks name is unknown, so no scenario is asked for
        more = ('\n| ID | Task | Finding |', '\n' + header.replace('| Scenarios |', '| Scenarios | Scenarios |') + ' Stage and gate | State | Evidence |\n'
                '|---|---|---|---|---|---|---|---|---|\n| T-3 | The file is closed | R-1 | | S-2 | `test_closed`, written first | '
                'current stage; gate: tests | accepted | |\n\n| ID | Task | Finding |')
        unnamed = ('| R-1 | S-2 | `test_header`', '| R-1 | S-1 | `test_header`')
        self.assertEqual(self.gaps(self.changed(unnamed)), ['S-2 is named by no task'])
        self.assertEqual(self.gaps(self.changed(unnamed, more)), [])
        second = ('| R-1 | The report holds every order |', self.SECOND + '| R-1 | The report holds every order |')
        third = ('| S-1 | R-1 |', self.THIRD + '| S-1 | R-1 |')
        states = (('| ID | Requirement | Acceptance |', '| ID | Requirement | Acceptance | State |'),
                  ('|---|---|---|\n| R-2', '|---|---|---|---|\n| R-2'), ('holds each order |', 'holds each order | accepted |'))
        self.assertEqual(self.gaps(self.changed(second, third, *states, ('1 page comes out |\n| R-1', '1 page comes out | accepted |\n| R-1'))),
                         ['R-2 is named by no task', 'S-3 is named by no task'])
        # a dropped requirement needs no task, and neither does its scenario
        self.assertEqual(self.gaps(self.changed(second, third, *states, ('1 page comes out |\n| R-1', '1 page comes out | dropped |\n| R-1'))), [])
        # a dropped task serves nothing
        dropped = self.changed(('`test_header`, written first | current stage; gate: tests | accepted |',
                                '`test_header`, written first | current stage; gate: tests | dropped (2026-12-01: not needed) |'))
        self.assertEqual(self.gaps(dropped), ['S-2 is named by no task'])
        # no task has a scenarios cell: the plan does not trace its tasks, so no scenario is asked for
        plain = self.changed((header, '| ID | Outcome | Requirements | Cases | First check |'))
        self.assertEqual(self.plan(plain)['gaps'], [])
        # an ID in a longer word, and the ends of a range, name what they name
        ranged = self.changed(third, ('| S-3 | R-2 |', '| S-3 | R-1 |'), ('| R-1 | S-1 | `test_rows`', '| R-1 | S-1 to S-3, XS-2 | `test_rows`'),
                              ('| R-1 | S-2 | `test_header`', '| R-1 | S-1 | `test_header`'))
        self.assertEqual(self.gaps(ranged), ['S-2 is named by no task'])

    def test_a_feedback_row_of_the_task_adds_a_scenario(self):
        """S-205: the feedback is read as the trace reads it, so white space in it changes nothing; a row of another
        task adds nothing for this one."""
        failed = self.commit(self.PLAN)
        late = self.recorded(f'failed at {failed}', ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')).replace(
            '| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        line = [f'T-1 names S-3, which the plan at {failed} lacks and no feedback row of its own adds']
        for decision, gaps in (('add  S-3', []), ('Add S-2, S-3', []), ('补充 S-3', []), ('add S-2', line), ('tighten S-3', line),
                               ('none', line), ('add S-3 later', line)):
            with self.subTest(decision=decision):
                self.assertEqual(self.told(self.changed(('| add S-2 |', f'| {decision} |'), page=late)), (gaps, None))
        other = self.changed(('| add S-2 |', '| add S-3 |'), ('| F-1 | T-1 |', '| F-1 | T-2 |'), page=late)
        self.assertEqual(self.told(other), (line, None))
        # a feedback table that names a column twice is read no further, so nothing is said to have come late
        twice = self.changed(('| ID | Task | Finding | Feedback | User |\n|---|---|---|---|---|', '| ID | Task | Finding | Feedback | Feedback |\n|---|---|---|---|---|'), page=late)
        self.assertEqual(self.told(twice), ([], [
            f'what T-1 names was not compared with the plan at {failed}: a requirement, scenario or feedback row is not read whole']))

    def test_git_is_given_one_time_limit(self):
        """S-206: when Git does not answer in time, it is said once, whatever number of tasks record a revision."""
        failed = self.commit(self.PLAN)
        page = self.recorded(f'failed at {failed}', (
            '| S-2 | `test_header`, written first | current stage; gate: tests | accepted | |',
            f'| S-2 | `test_header`: failed at {failed} | current stage; gate: tests | accepted | |\n'
            f'| T-3 | The file is closed | R-1 | S-1 | `test_closed`: failed at {failed}, passed at 0000000 | current stage; gate: tests | accepted | |'))
        self.assertEqual(self.told(page)[0], ['T-3 names 0000000, which is not in this history'])
        late = ['the revisions the first checks record were not looked up: Git did not answer in time']
        with unittest.mock.patch.object(reader, 'history_git', side_effect=subprocess.TimeoutExpired('git', 15)):
            self.assertEqual(self.told(page), ([], late))
        with unittest.mock.patch.object(reader, 'PLAN_HISTORY_SECONDS', 0):
            self.assertEqual(self.told(page), ([], late))
        with unittest.mock.patch.object(reader, 'history_git', side_effect=OSError('no git')):
            self.assertEqual(self.told(page), ([], [
                'the revisions the first checks record were not looked up: Git is not installed or cannot be started']))
        # every question shares the limit: each is given what is left of it
        with unittest.mock.patch.object(wiki.subprocess, 'run', wraps=subprocess.run) as started:
            self.told(page)
        limits = [call.kwargs['timeout'] for call in started.call_args_list]
        self.assertEqual(reader.PLAN_HISTORY_SECONDS, 15)  # as the guide says
        self.assertTrue(limits and all(0 < limit <= reader.PLAN_HISTORY_SECONDS for limit in limits), limits)
        self.assertEqual(limits, sorted(limits, reverse=True))
        self.assertGreater(limits[0], limits[-1])
        self.assertEqual(sum('rev-list' in call.args[0] for call in started.call_args_list), 1)
        # Git is never handed what the plan writes: a revision is looked up among the names Git listed
        self.assertEqual([arg for call in started.call_args_list for arg in call.args[0] if arg in (failed, '0000000')], [])
        # the time runs out while the plan at the failing revision is read
        real = wiki.history_git

        def slow(root, *args, **options):
            if args[0] == 'cat-file':
                raise subprocess.TimeoutExpired('git', 15)
            return real(root, *args, **options)
        with unittest.mock.patch.object(reader, 'history_git', side_effect=slow):
            self.assertEqual(self.told(page), (['T-3 names 0000000, which is not in this history'], [
                'the revisions the first checks record were not all looked up: the 15 seconds one run gives Git ran out']))

    def test_a_number_of_any_length_stops_nothing(self):
        """S-207: a scenario whose number has 5000 digits is a row like any other."""
        failed, long = self.commit(self.PLAN), 'S-' + '9' * 5000
        page = self.recorded(f'failed at {failed}', ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1').replace('S-3', long) + '| S-1 | R-1 |'))
        self.assertEqual(self.told(page), ([f'{long} is named by no task'], None))
        named = page.replace('| R-1 | S-1 | `test_rows`', f'| R-1 | S-1, {long} | `test_rows`')
        self.assertEqual(self.told(named), ([f'T-1 names {long}, which the plan at {failed} lacks and no feedback row of its own adds'], None))
        self.assertEqual(sorted(['S-10', 'S-9', 'S-010', 'S-' + '1' * 5000, 'S-2'], key=reader.plan_id_order),
                         ['S-2', 'S-9', 'S-10', 'S-010', 'S-' + '1' * 5000])

    def fake_git(self, listing, page=None, blob=0, inside='true\n'):
        """Answers as Git gives them for a repository whose HEAD reaches the commits listed."""
        def answer(root, *args, safe=True, timeout=15, raw=False):
            if args[0] == 'rev-parse':
                return 0, {'--is-inside-work-tree': inside, '--is-shallow-repository': 'false\n', '--show-prefix': '\n'}[args[1]]
            if args[0] == 'rev-list':
                return 0, listing
            if args[0] == 'ls-tree':
                return 0, b'100644 blob ' + b'1' * 40 + b'\t' + self.PAGE.encode() + b'\0'
            return blob, (page or self.PLAN).encode()
        return unittest.mock.patch.object(reader, 'history_git', side_effect=answer)

    def test_a_revision_two_commits_start_with_is_said_so(self):
        """S-209: a short revision that 2 commits of the history start with names neither."""
        one, two, three = 'abcdef1' + '0' * 33, 'abcdef1' + '1' * 33, 'abcdef2' + '2' * 33
        with self.fake_git(f'{one} {two}\n{two} {three}\n{three}\n'):
            self.assertEqual(self.told(self.recorded('failed at abcdef1')),
                             (['T-1 names abcdef1, which 2 commits of this history start with'], None))
            self.assertEqual(self.told(self.recorded('failed at abcdef2, passed at abcdef10')), ([], None))
            self.assertEqual(self.told(self.recorded('failed at abcdef10, passed at abcdef2')),
                             (['T-1 fails at abcdef10, which is not before abcdef2'], None))
            self.assertEqual(self.told(self.recorded('failed at abcdef20')), (['T-1 names abcdef20, which is not in this history'], None))
        # a clone that holds the commits and not what the page held there
        with self.fake_git(f'{one}\n', blob=128):
            self.assertEqual(self.told(self.recorded('failed at abcdef10')), ([], [
                'what T-1 names was not compared with the plan at abcdef10: what the page held there is not in this clone']))
        with self.fake_git(f'{one}\n', inside='false\n'):  # the folder Git keeps its own files in
            self.assertEqual(self.told(self.recorded('failed at abcdef10')), ([], [
                'the revisions the first checks record were not looked up: Git finds no repository here that it will read']))
        with self.fake_git('not a commit\n'):
            self.assertEqual(self.told(self.recorded('failed at abcdef10')), ([], [
                'the revisions the first checks record were not looked up: Git listed a commit in a form that is not read']))

    def test_a_record_in_a_form_not_read_is_said_so(self):
        failed = self.commit(self.PLAN)
        self.assertEqual(self.told(self.recorded('failed at a1b2')), ([], [
            'T-1 says where its first check failed in a form that is not read, so its revisions were not looked up']))
        self.assertEqual(self.told(self.recorded(f'failed at {failed} and again')), ([], [
            'T-1 says where its first check failed in a form that is not read, so its revisions were not looked up']))
        # a task written in 2 rows is said once
        again = self.recorded('failed at a1b2', ('| T-2 | An empty export keeps its header | R-1 | S-2 | `test_header`, written first',
                                                 '| T-1 | An empty export keeps its header | R-1 | S-2 | `test_header`: failed at a1b2'))
        code, report = self.check(again)
        self.assertEqual(report['plan_sections']['plans'][0].get('unchecked'), [
            'T-1 says where its first check failed in a form that is not read, so its revisions were not looked up'])

    def test_a_fault_in_this_reading_stops_nothing(self):
        with unittest.mock.patch.object(reader, 'plan_row_gaps', side_effect=RuntimeError('boom')):
            self.assertEqual(self.told(self.PLAN), ([], ['the gaps were not all looked for: the reading stopped with RuntimeError']))

    def test_a_column_name_left_unread_is_a_column_not_read(self):
        """S-212, S-213, S-215: a column whose name is outside the subset is reported once, with the header cell; its
        cells are not read, so no task or scenario is said to lack what stands in them."""
        for old, new, line in (('| Scenarios | First check |', '| **Scenarios** | First check |', 19),
                               ('| ID | Requirement | Scenario |', '| ID | Requirement | **Scenario** |', 9),
                               ('| ID | Requirement | Scenario |', '| ID | **Requirement** | Scenario |', 9)):
            with self.subTest(new=new):
                code, report = self.check(self.changed((old, new)))
                plan = report['plan_sections']['plans'][0]
                self.assertEqual((code, len(plan['problems']), plan['problems'][0].split(':')[0], plan['trace']['missing']),
                                 (1, 1, f'line {line}', []))
        # what stands under a name left unread is not read: the header is put right first
        code, report = self.check(self.changed(('| Scenarios | First check |', '| **Scenarios** | First check |'),
                                               ('| R-1 | S-1 | `test_rows`', '| R-1 | S-9 | `test_rows`')))
        self.assertEqual(report['plan_sections']['plans'][0]['trace']['missing'], [])
        # S-215: a column the plan is not read by changes nothing, whatever its name is written with
        header = '| ID | Outcome | Requirements | Depends on | State | Evidence |'
        for name in ('**Owner**', '**Scenarios** and more'):
            code, report = self.check(GOOD.replace(header, header + f' {name} |').replace(
                '|---|---|---|---|---|---|', '|---|---|---|---|---|---|---|').replace('| abc1234 |', '| abc1234 | me |').replace(
                '| proposed | |', '| proposed | | me |'))
            plan = report['plan_sections']['plans'][0]
            self.assertEqual((len(plan['problems']), plan['trace']), (1, {'traced': 0, 'untraced': ['T-1', 'T-2'], 'missing': []}))

    def test_a_column_name_left_unread_changes_no_other_line_of_the_trace(self):
        """S-220, S-221: beside a column of the same kind whose name is read, the one left unread counts for nothing, and
        a column left unread traces no task by itself."""
        header = '| ID | Outcome | Requirements | Scenarios | First check |'
        both = self.changed((header, header.replace('| Scenarios |', '| Scenarios | **Scenarios** |')),
                            ('|---|---|---|---|---|---|---|---|', '|---|---|---|---|---|---|---|---|---|'),
                            ('| R-1 | S-1 | `test_rows`', '| R-1 | S-9 | S-1 | `test_rows`'),
                            ('| R-1 | S-2 | `test_header`', '| R-1 | S-2 | | `test_header`'))
        code, report = self.check(both)
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((len(plan['problems']), plan['trace']['missing']), (1, ['T-1 names a scenario this plan lacks: S-9']))
        alone = self.changed((header + ' Stage and gate |', '| ID | Outcome | Requirements | **Scenarios** |'),
                             ('|---|---|---|---|---|---|---|---|', '|---|---|---|---|---|---|'),
                             ('| R-1 | S-1 | `test_rows`, written first | current stage; gate: tests |', '| R-1 | S-1 |'),
                             ('| R-1 | S-2 | `test_header`, written first | current stage; gate: tests |', '| R-1 | S-2 |'))
        code, report = self.check(alone)
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((len(plan['problems']), plan['trace']), (1, {'traced': 0, 'untraced': ['T-1', 'T-2'], 'missing': []}))

    def test_a_number_or_a_label_before_the_first_when_is_no_clause(self):
        """S-222, S-270: an acceptance that is numbered or labelled before its first WHEN has no clause there; other
        words before it are one still."""
        then = 'WHEN the export ends THEN the file holds each order'
        for cell in (f'1. {then}; 2. WHEN no order exists THEN the file holds its header', f'1) {then}', f'1 {then}',
                     f'AC-1: {then}', f'AC1 {then}', f'(a) {then}', f'R-1.1: {then}', f'验收：{then}', f'Acceptance: {then}',
                     f'The export must end well: {then}'):
            with self.subTest(cell=cell):
                self.assertEqual(self.gaps(self.changed((then, cell))), [])
        for words in ('First', 'The file is written.', 'Rows 2', '验收'):
            with self.subTest(words=words):
                self.assertEqual(self.gaps(self.changed((then, f'{words} {then}'))),
                                 [f'R-1 has an acceptance that is not WHEN … THEN …: {words}'])
        self.assertEqual(self.gaps(self.changed((then, f'1. {then}'))), [])  # S-222
        self.assertEqual(self.gaps(self.changed((then, f'导出要快 {then}'))),  # S-270
                         ['R-1 has an acceptance that is not WHEN … THEN …: 导出要快'])

    def test_a_state_that_may_say_dropped_is_asked_for_no_task(self):
        """S-223, S-271: a state that starts as a known one and goes on in a way that is not read may be any state, so
        its row is not said to have no task; a state that is read and does not say dropped, as later, is asked."""
        second = ('| R-1 | The report holds every order |', self.SECOND + '| R-1 | The report holds every order |')
        third = ('| S-1 | R-1 |', self.THIRD + '| S-1 | R-1 |')
        states = (('| ID | Requirement | Acceptance |', '| ID | Requirement | Acceptance | State |'),
                  ('|---|---|---|\n| R-2', '|---|---|---|---|\n| R-2'), ('holds each order |', 'holds each order | accepted |'))
        for state, gaps in (('accepted', ['R-2 is named by no task', 'S-3 is named by no task']), ('dropped', []),
                            ('dropped, merged into R-1', []), ('dropped/merged into R-1', []), ('dropped→R-1', []),
                            ('已放弃、并入 R-1', []), ('已放弃！', []), ('accepted/later', []), ('later', [
                                'R-2 is named by no task', 'S-3 is named by no task'])):
            with self.subTest(state=state):
                page = self.changed(second, third, *states, ('1 page comes out |\n| R-1', f'1 page comes out | {state} |\n| R-1'))
                self.assertEqual(self.gaps(page), gaps)
        for case, state, gaps in (('S-223', 'dropped/merged into R-1', []), ('S-271', 'later', ['R-2 is named by no task'])):
            with self.subTest(case=case):
                page = self.changed(second, *states, ('1 page comes out |\n| R-1', f'1 page comes out | {state} |\n| R-1'))
                self.assertEqual(self.gaps(page), gaps)
        # a scenario that is dropped needs no task either
        cases = (('| ID | Requirement | Scenario |', '| ID | Requirement | Scenario | State |'), ('|---|---|---|\n| S-1', '|---|---|---|---|\n| S-1'),
                 ('holds 2 rows |', 'holds 2 rows | accepted |'), ('its header, 1 line |', 'its header, 1 line | {} |'))
        unnamed = ('| R-1 | S-2 | `test_header`', '| R-1 | S-1 | `test_header`')
        for state, gaps in (('accepted', ['S-2 is named by no task']), ('dropped', []), ('dropped/x', [])):
            with self.subTest(case=state):
                self.assertEqual(self.gaps(self.changed(unnamed, *cases).replace('{}', state)), gaps)
        # the state itself is no place for a placeholder: TODO there is a state of the page's own
        self.assertEqual(self.gaps(self.changed(second, third, *states, ('1 page comes out |\n| R-1', '1 page comes out | TODO |\n| R-1'),
                                                ('| R-1 | S-1 | `test_rows`', '| R-1, R-2 | S-1, S-3 | `test_rows`'))), [])
        # a row with an ID in a table that is no feedback table is read for no gap
        noted = self.changed(('\n| ID | Task | Finding |', '\n| ID | Note |\n|---|---|\n| F-9 | TBD |\n\n| ID | Task | Finding |'))
        self.assertEqual(self.gaps(noted), [])

    def test_what_the_plan_held_then_is_compared_only_where_it_is_sure(self):
        """S-224 to S-228, S-274: a scenario is said to have come late only where the plan at the failing revision is this
        plan and every scenario it held is still a row; otherwise it is said that this was not compared."""
        failed = self.commit(self.PLAN)
        case = 'Given 2 orders when the export ends then the file holds 2 rows'
        line = 'T-1 names {}, which the plan at {} lacks and no feedback row of its own adds'
        sentence = f'what T-1 names was not compared with the plan at {failed}: '
        # S-224: S-1 is made more exact and its former words stay as a new row: S-1 was there
        copied = self.recorded(f'failed at {failed}', (case, case + ' and 1 header'),
                               ('| S-2 | R-1 |', f'| S-3 | R-1 | {case} |\n| S-2 | R-1 |'),
                               ('| R-1 | S-2 | `test_header`', '| R-1 | S-2, S-3 | `test_header`'))
        self.assertEqual(self.told(copied), ([], None))
        # the task whose check failed names the new number too
        self.assertEqual(self.told(copied.replace('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')), ([], None))
        # S-225: another number and one letter changed: it may be the row that is gone
        touched = self.recorded(f'failed at {failed}', (f'| S-1 | R-1 | {case}', f'| S-7 | R-1 | {case.replace("orders", "Orders")}')).replace(
            '| R-1 | S-1 | `test_rows`', '| R-1 | S-7 | `test_rows`')
        self.assertEqual(self.told(touched), ([], [sentence + 'the plan there held S-1 in words no row has now, which S-7 may be in other words']))
        # the requirement has another number and one more word, the scenario another number and the same words: it
        # is the scenario it was (S-245)
        page = self.recorded(f'failed at {failed}').replace('R-1', 'R-2').replace('holds each order |', 'holds each order once |').replace(
            '| S-1 | R-2 |', '| S-7 | R-2 |').replace('| R-2 | S-1 | `test_rows`', '| R-2 | S-7 | `test_rows`')
        self.assertEqual(self.told(page), ([], None))
        # S-253: a row reworded under its number may also be a new row that took the number, with the row it was
        # under the new number: which of the 2 came late is not told
        late = ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')
        names = ('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        beside = self.recorded(f'failed at {failed}', late, names, ('its header, 1 line |', 'its header, 1 line and no more |'))
        self.assertEqual(self.told(beside), ([], [sentence + 'the plan there held S-2 in words no row has now, which S-3 may be in other words']))
        taken = self.recorded(f'failed at {failed}', names, (f'| S-1 | R-1 | {case} |', (
            f'| S-1 | R-1 | Given 3 orders when the export ends then the file holds 3 rows |\n| S-3 | R-1 | {case} and 1 header |')))
        self.assertEqual(self.told(taken), ([], [sentence + 'the plan there held S-1 in words no row has now, which S-3 may be in other words']))
        # with every row of then still there word for word, the new one came late
        self.assertEqual(self.told(self.recorded(f'failed at {failed}', late, names)), ([line.format('S-3', failed)], None))
        # S-226: a dropped task names nothing, so nothing it names came late
        dropped = self.recorded(f'failed at {failed}', late, state='dropped').replace('| R-1 | S-1 | `test_rows`', '| R-1 | S-3 | `test_rows`').replace(
            '| R-1 | S-2 | `test_header`', '| R-1 | S-1, S-2 | `test_header`').replace('| F-1 | T-1 |', '| F-1 | T-2 |')
        self.assertEqual(self.told(dropped), (['S-3 is named by no task'], None))
        # nor is a task asked whose state may say dropped; that is said
        code, report = self.check(self.recorded(f'failed at {failed}', late, names, state='dropped/merged'))
        self.assertEqual((report['plan_sections']['plans'][0]['gaps'], report['plan_sections']['plans'][0]['unchecked']),
                         ([], [sentence + 'the state of T-1 may say dropped']))
        # S-227: the plan the page marked then held no such task: it may be another plan
        other = self.commit(self.changed(('| T-1 | The rows are written |', '| T-9 | The file is printed |'), ('| F-1 | T-1 |', '| F-1 | T-9 |')))
        self.assertEqual(self.told(self.recorded(f'failed at {other}', late, names)), ([], [
            f'what T-1 names was not compared with the plan at {other}: the plan there held no T-1, by its number or by what it says']))
        # a second cell under a column the plan is read by, here the requirements, is not what a task says
        turned = (('| ID | Outcome | Requirements |', '| ID | Requirements | Outcome |'), ('| T-1 | The rows are written | R-1 |', '| T-1 | R-1 | The rows are written |'),
                  ('| T-2 | An empty export keeps its header | R-1 |', '| T-2 | R-1, R-2 | An empty export keeps its header |'),  # no 2 tasks say the same there
                  ('| R-1 | The report holds every order |', self.SECOND + '| R-1 | The report holds every order |'))
        other = self.commit(self.changed(*turned).replace('| T-1 | R-1 | The rows are written |', '| T-9 | R-1 | The file is printed |').replace(
            '| F-1 | T-1 |', '| F-1 | T-9 |'))
        page = self.recorded(f'failed at {other}', late, names)
        for old, new in turned:
            page = page.replace(old, new)
        code, report = self.check(page)
        self.assertEqual((report['plan_sections']['plans'][0]['gaps'], report['plan_sections']['plans'][0].get('unchecked')), ([], [
            f'what T-1 names was not compared with the plan at {other}: the plan there held no T-1, by its number or by what it says']))
        # the task under another number says the same, so the plan is this one
        renumbered = self.commit(self.changed(('| T-1 | The rows are written |', '| T-9 | The rows are written |'), ('| F-1 | T-1 |', '| F-1 | T-9 |')))
        self.assertEqual(self.told(self.recorded(f'failed at {renumbered}', late, names)), ([line.format('S-3', renumbered)], None))
        # S-228: a page that marked 2 plans then: which of them a task belongs to is not told
        more = '\n## More\n<!-- pws:plan -->\n| ID | Requirement | Scenario |\n|---|---|---|\n| S-3 | R-1 | Given 1 order when the user prints then 1 page comes out |\n<!-- /pws:plan -->\n'
        two = self.commit(self.PLAN + more)
        added = self.recorded(f'failed at {two}', ('| S-2 | R-1 |', '| S-3 | R-1 | Given 5 orders when the export ends then the file holds 5 rows |\n| S-2 | R-1 |'), names)
        self.assertEqual(self.told(added), ([], [f'what T-1 names was not compared with the plan at {two}: the page marked 2 plans there']))
        # S-274: a page that marks 2 plans now
        code, report = self.check(self.recorded(f'failed at {failed}', late, names) + more)
        self.assertEqual((report['plan_sections']['plans'][0]['gaps'], report['plan_sections']['plans'][0]['unchecked']), ([], [
            f'what T-1 names was not compared with the plan at {failed}: the page marks 2 plans now']))

    def test_the_page_at_a_revision_is_fetched_once(self):
        """S-229: for 3 tasks that failed at one revision Git is started once for what the page held there."""
        third = '| T-3 | The file is closed | R-1 | S-1 | `test_closed`{} | current stage; gate: tests | accepted | |'
        failed = self.commit(self.PLAN.replace('\n\n| ID | Task | Finding |', '\n' + third.format(', written first') + '\n\n| ID | Task | Finding |'))
        page = self.recorded(f'failed at {failed}', (
            '| S-2 | `test_header`, written first | current stage; gate: tests | accepted | |',
            f'| S-2 | `test_header`: failed at {failed} | current stage; gate: tests | accepted | |\n' + third.format(f': failed at {failed}')))
        with unittest.mock.patch.object(wiki.subprocess, 'run', wraps=subprocess.run) as started:
            self.assertEqual(self.told(page), ([], None))
        self.assertEqual(sum('cat-file' in call.args[0] for call in started.call_args_list), 1)

    def test_many_tasks_that_failed_at_one_revision_are_compared_in_time(self):
        """S-276: 1,500 tasks that failed at one revision are compared in under 5 seconds."""
        row = '| T-{0} | The file is closed {0} | R-1 | S-1 | `test_closed_{0}`{1} | current stage; gate: tests | accepted | |'

        def plan(record):
            rows = '\n'.join(row.format(at, record) for at in range(3, 1503))
            return self.PLAN.replace('\n\n| ID | Task | Finding |', '\n' + rows + '\n\n| ID | Task | Finding |')
        failed = self.commit(plan(', written first'))
        start = time.perf_counter()
        self.assertEqual(self.told(plan(f': failed at {failed}')), ([], None))
        self.assertLess(time.perf_counter() - start, 5)

    def test_the_order_of_two_commits_is_worked_out_once_and_in_time(self):
        """No scenario: how the history keeps its cost down. The answer for a pair of commits is kept, and a walk of
        few commits looks at the clock too."""
        names = [f'{at:040x}' for at in range(3000)]
        history = reader.PlanHistory(self.root)
        with self.fake_git(''.join(f'{name} {parent}\n' for name, parent in zip(names, names[1:])) + names[-1] + '\n'):
            self.assertIsNone(history.load())
        self.assertTrue(history.before(names[-1], names[0]))
        history.parents.clear()  # the answer for a pair of commits is kept
        self.assertTrue(history.before(names[-1], names[0]))
        history = reader.PlanHistory(self.root)
        with self.fake_git(''.join(f'{name} {parent}\n' for name, parent in zip(names, names[1:])) + names[-1] + '\n'):
            history.load()
        history.deadline = time.monotonic() - 1
        with self.assertRaises(subprocess.TimeoutExpired):
            for early in names[-4:]:
                history.before(early, names[0])

    def test_the_time_given_to_git_holds_for_the_whole_run(self):
        """S-230, S-239, S-240: what was found before the time ran out stays listed; a file named HEAD in the folder that
        is checked hides no commit; and a repository Git will not read is not said to be none."""
        failed = self.commit(self.PLAN)
        page = self.recorded(f'failed at {failed}', (
            '| S-2 | `test_header`, written first | current stage; gate: tests | accepted | |',
            f'| S-2 | `test_header`: failed at 0000000 | current stage; gate: tests | accepted | |'))
        real = wiki.history_git

        def slow(root, *args, **options):
            if args[0] == 'cat-file':
                raise subprocess.TimeoutExpired('git', 15)
            return real(root, *args, **options)
        with unittest.mock.patch.object(reader, 'history_git', side_effect=slow):
            self.assertEqual(self.told(page), (['T-2 names 0000000, which is not in this history'], [
                'the revisions the first checks record were not all looked up: the 15 seconds one run gives Git ran out']))
        # a file named HEAD in the root
        passed = self.commit()
        self.put('HEAD', 'x\n')
        self.assertEqual(self.told(self.recorded(f'failed at {failed}, passed at {passed}')), ([], None))
        # Git that will not read the repository is not said to find none
        with self.fake_git('', inside='false\n'):
            self.assertEqual(self.told(self.recorded(f'failed at {failed}')), ([], [
                'the revisions the first checks record were not looked up: Git finds no repository here that it will read']))

    def test_git_is_started_from_the_path_and_given_up_on_in_time(self):
        """S-232, S-233: the Git that is started is the one a folder of PATH holds, by its whole path, never a program of
        that name in the folder check runs in; and a Git whose output stays open after it is stopped is waited for no
        longer than a second past its time, so check ends and says that Git did not answer."""
        name = 'git.exe' if os.name == 'nt' else 'git'
        for folder in ('bin', '.'):
            self.put(f'{folder}/{name}', '')
            (self.root / folder / name).chmod(0o755)
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.root)
        begun, missing = [], ['the revisions the first checks record were not looked up: Git is not installed or cannot be started']

        def recording(argv, **options):  # the files are empty: nothing is run, what would be started is written down
            begun.append(argv[0])
            raise FileNotFoundError(argv[0])
        with unittest.mock.patch.dict(os.environ, {'PATH': os.pathsep.join(['', '.', 'bin', str(self.root / 'bin')])}), \
                unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=recording):
            self.assertEqual(self.told(self.recorded('failed at abcdef1'))[1], missing)
        self.assertEqual([Path(found) for found in begun], [self.root / 'bin' / name])
        del begun[:]
        with unittest.mock.patch.dict(os.environ, {'PATH': os.pathsep.join(['', '.', 'bin'])}), \
                unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=recording):
            self.assertEqual(self.told(self.recorded('failed at abcdef1'))[1], missing)
        self.assertEqual(begun, [])  # no folder of PATH is given by its whole path
        os.chdir(before)
        started = []

        def stuck(argv, **options):  # stopped at its time, its output stays open for 4 seconds more
            started.append(argv[0])
            time.sleep(options['timeout'] + 4)
            raise subprocess.TimeoutExpired(argv, options['timeout'])
        page = self.recorded('failed at abcdef1')
        with unittest.mock.patch.object(reader, 'PLAN_HISTORY_SECONDS', 0.2), \
                unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=stuck):
            start = time.perf_counter()
            told = self.told(page)
            took = time.perf_counter() - start
        self.assertEqual(told, ([], ['the revisions the first checks record were not looked up: Git did not answer in time']))
        self.assertLess(took, 0.2 + 3)
        self.assertTrue(os.path.isabs(started[0]) and Path(started[0]).stem == 'git', started)

    def test_two_records_in_one_first_check_are_a_form_not_read(self):
        """S-234: a first check that says twice where it failed has neither looked up, and it is said so."""
        failed = self.commit(self.PLAN)
        self.assertEqual(self.told(self.recorded(f'failed at 0000000; `test_more`: failed at {failed}')), ([], [
            'T-1 says where its first check failed in a form that is not read, so its revisions were not looked up']))

    def test_scenarios_are_asked_for_when_every_task_that_names_them_is_dropped(self):
        """S-242: with both tasks dropped, the 2 scenarios they named are named by no task, as the requirement is."""
        row = '`{}`, written first | current stage; gate: tests | {} |'
        both = self.changed(*((row.format(name, 'accepted'), row.format(name, 'dropped')) for name in ('test_rows', 'test_header')))
        self.assertEqual(self.gaps(both), ['R-1 is named by no task', 'S-1 is named by no task', 'S-2 is named by no task'])

    def test_a_counter_of_any_script_and_a_label_before_it_are_no_clause(self):
        """S-243: a number that counts the clause in another script, and a label with a number after it, are no clause
        before the first WHEN; words that say something are one still."""
        then, more = 'WHEN the export ends THEN the file holds each order', 'WHEN no order exists THEN the file holds its header'
        for cell in (f'① {then} ② {more}', f'１． {then}', f'一、{then}', f'（一）{then}', f'Ⅰ. {then}', f'⑴ {then}', f'α. {then}',
                     f'第一条 {then}', f'Acceptance: 1. {then}; 2. {more}', f'AC: (a) {then}', f'验收：1. {then}', f'1. (a) {then}',
                     f'1a. {then}', f'ii. {then}', f'IV) {then}', f'AC-1.2.3 {then}', f'R-12.3.4 {then}', f'AC1 {then}', f'1.2a {then}', f'１２. {then}'):
            with self.subTest(cell=cell):
                self.assertEqual(self.gaps(self.changed((then, cell))), [])
        for words in ('Acceptance: fast', '导出要快', 'at 10:30 the export', 'Export2', 'fix', '1. Rows'):
            with self.subTest(words=words):
                self.assertEqual(self.gaps(self.changed((then, f'{words} {then}'))),
                                 [f'R-1 has an acceptance that is not WHEN … THEN …: {words}'])

    def test_a_word_with_a_numeral_in_it_is_still_a_clause(self):
        """S-252: before the first WHEN, 4 characters that say a condition and hold a character Unicode gives a number
        to, a word written right after its counter, and a time are each a clause; they are no counters."""
        then = 'WHEN the export ends THEN the file holds each order'
        for words in ('参数为空，', '漏洞存在，', '漏洞', '参数', '同一用户，', '万一失败', '零订单', '第三方登录', '1.导出成功', '1.Rows', 'At 10:30',
                      '比例为 1:2', '每天 9：00', '200ms', 'v2.beta'):
            with self.subTest(words=words):
                self.assertEqual(self.gaps(self.changed((then, f'{words} {then}'))),
                                 [f'R-1 has an acceptance that is not WHEN … THEN …: {words}'])
        for cell in (f'二、{then}', f'第十二条 {then}', f'二十一. {then}', f'验收：一、{then}', f'3) {then}'):
            with self.subTest(cell=cell):
                self.assertEqual(self.gaps(self.changed((then, cell))), [])

    def test_a_counter_is_made_of_short_parts(self):
        """S-255, S-264, S-265: a Chinese number beside a short word counts a clause as a digit does, and so does an ID of
        several parts; 5 letters before a number, 2 words before one, or 2 letters after one say something."""
        then = 'WHEN the export ends THEN the file holds each order'
        for cell in ('步骤一', '场景一', '第一步', '第三点', '其一，', '方案二、', '第一條', '第1步', '步骤1', 'R1-AC1', 'R-1.AC1', 'R-1.AC-1',
                     'US-12.AC-3', '1.ii', '1.a', '2-b', 'A.1.a', 'Step1', 'Step-1', 'Step 1: 1.', 'Acceptance 1: (a)', 'REQ-001a', 'R1a',
                     '验收一', '条款-1'):
            with self.subTest(cell=cell):
                self.assertEqual(self.gaps(self.changed((then, f'{cell} {then}'))), [])
        for words in ('Order5', 'ORDER-12', '导出订单的1', '每天 ９：００', 'abc-def-1', '1.2.Rows', 'AC-x1y2z', 'AC1bc', '9 a.m.', 'e.g.',
                      'a-b', 'REQ-SEC-1', 'ORDER-A-1', 'AC-1.Rows', '1ab-2'):
            with self.subTest(words=words):
                self.assertEqual(self.gaps(self.changed((then, f'{words} {then}'))),
                                 [f'R-1 has an acceptance that is not WHEN … THEN …: {words}'])

    def test_what_has_the_shape_of_a_counter_is_passed_over(self):
        """S-257: a label of up to 4 characters before a number with 1 letter after it, a label of 4 Chinese characters,
        and a label with a letter or Roman numeral between it and its number are counters; so is a short condition
        of the same shape, which check cannot tell from one."""
        then = 'WHEN the export ends THEN the file holds each order'
        for cell in ('AC1a', 'TC001a', 'REQ1a', '步骤1a', '验收标准1', '验收标准-1', 'ケース1', '시나리오1', '需求R-1', '附录A.1', 'AC-A-1',
                     'AC-A.1', 'AC-i.1', 'REQ-A-001', 'UC-B.3', 'US-b.2.a', '订单数为0', '失败3次', '温度低于-5度'):
            with self.subTest(cell=cell):
                self.assertEqual(self.gaps(self.changed((then, f'{cell} {then}'))), [])

    def test_a_marker_the_check_cannot_read_is_a_plan_of_the_page(self):
        """S-258, S-259, S-260, S-261, S-266: a marker line the check cannot read is 1 more plan of the page, then and now, so a
        task is not said to name a late scenario; its entry in the report has gaps and says why none is listed, and so
        has that of a closing marker without its opening one."""
        unread = '\n<div>\n<!-- pws:plan -->\n</div>\n'
        names = ('| S-1 | `test_rows`, written first |', '| S-1, S-3 | `test_rows`: failed at {} |')
        third = ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')
        failed = self.commit(self.PLAN + unread)
        self.assertEqual(self.told(self.changed((names[0], names[1].format(failed)), third)), ([], [
            f'what T-1 names was not compared with the plan at {failed}: the page marked 2 plans there']))
        whole = self.commit(self.PLAN)
        late = self.changed((names[0], names[1].format(whole)), third)
        self.assertEqual(self.told(late), ([f'T-1 names S-3, which the plan at {whole} lacks and no feedback row of its own adds'], None))
        code, report = self.check(late + unread)
        plans = report['plan_sections']['plans']
        self.assertEqual([(plan['problems'][:1], plan['gaps'], plan.get('unchecked')) for plan in plans], [
            ([], [], [f'what T-1 names was not compared with the plan at {whole}: the page marks 2 plans now']),
            ([f'line {len(late.splitlines()) + 3}: a plan marker the check cannot read: it reads the line as inside a comment or '
              'HTML, or in code that does not follow a blank line'], [], [reader.PLAN_GAPS_GATE])])
        # S-266: a line that is a marker and is not read as one, then: the page may have held another plan
        veiled = (self.PLAN + '\n1. More of the plan:\n\n    <!-- pws:plan -->\n    | ID | Requirement | Scenario |\n    |---|---|---|\n'
                  '    | S-3 | R-1 | Given 1 order when the user prints then 1 page comes out |\n    <!-- /pws:plan -->\n',
                  self.PLAN + '\n- More of the plan:\n  - a nested item\n\n  ```\n  an example\n<!-- pws:plan -->\n'
                  '| ID | Requirement | Scenario |\n|---|---|---|\n| S-3 | R-1 | Given 1 order when the user prints then 1 page comes out |\n'
                  '<!-- /pws:plan -->\n',
                  self.changed(('## Plan\n<!-- pws:plan -->\n', '## Plan\n\n<div>\n<!-- pws:plan -->\n</div>\n\n'),
                               ('| add S-2 | |\n<!-- /pws:plan -->\n', '| add S-2 | |\n')))
        for page in veiled:
            with self.subTest(page=page[-120:]):
                failed = self.commit(page)
                self.assertEqual(self.told(self.changed((names[0], names[1].format(failed)), third)), ([], [
                    f'what T-1 names was not compared with the plan at {failed}: the page there holds a line that is a plan '
                    'marker and is not read as one']))
        # a closing marker without its opening one
        code, report = self.check('# Orders\n\n<!-- /pws:plan -->\n')
        self.assertEqual([(plan['problems'], plan['gaps'], plan.get('unchecked')) for plan in report['plan_sections']['plans']],
                         [(['closing plan marker without an opening one'], [], [reader.PLAN_GAPS_GATE])])

    def test_a_long_counter_is_read_in_time(self):
        """S-262: 4000 labels, each before its number, in front of the first WHEN are read in under 5 seconds."""
        then = 'WHEN the export ends THEN the file holds each order'
        page = self.changed((then, 'AC-1-' * 4000 + f'1 {then}'))
        started = time.monotonic()
        self.assertEqual(self.gaps(page), [])
        self.assertLess(time.monotonic() - started, 5)

    def test_a_folder_at_the_page_in_head_is_not_the_history_of_the_page(self):
        """S-263: the commit HEAD names holds a folder where the page is, and the page itself is not committed: no
        revision is looked up in that history."""
        self.commit('kept\n', self.PAGE + '/kept.txt')
        shutil.rmtree(self.root / self.PAGE)
        self.assertEqual(self.told(self.recorded('failed at bbbbbbb')), ([], [
            "the revisions the first checks record were not looked up: what the commit HEAD names holds at this page's path is not a file"]))

    def test_the_time_that_ran_out_stops_the_order_of_commits(self):
        """S-231: with 3000 commits and the time used up once the history is listed, no revision is said to be out of
        order, and check says that the time ran out."""
        names = [f'{at:07x}' + '0' * 33 for at in range(3000)]
        listing = ''.join(f'{name} {parent}\n' for name, parent in zip(names, names[1:])) + names[-1] + '\n'

        def answering(argv, **options):  # Git as a program: its last answer comes as the time of the run ends
            args = argv[argv.index('-C') + 2:]
            if args[0] == 'rev-parse':
                out = {'--is-inside-work-tree': b'true\n', '--is-shallow-repository': b'false\n', '--show-prefix': b'\n'}[args[1]]
            elif args[0] == 'rev-list':
                out = listing.encode()
            else:
                time.sleep(1.1)
                out = b'100644 blob ' + b'1' * 40 + b'\t' + self.PAGE.encode() + b'\0'
            return subprocess.CompletedProcess(argv, 0, out, b'')
        page = self.recorded(f'failed at {names[-1][:7]}, passed at {names[0][:7]}', (
            '| S-2 | `test_header`, written first | current stage; gate: tests | accepted | |',
            f'| S-2 | `test_header`: failed at {names[-2][:7]}, passed at {names[0][:7]} | current stage; gate: tests | dropped | |'),
            state='dropped')
        unnamed = [f'{name} is named by no task' for name in ('R-1', 'S-1', 'S-2')]  # a dropped task names nothing
        with self.fake_git(listing):
            self.assertEqual(self.told(page), (unnamed, None))
        with unittest.mock.patch.object(reader, 'PLAN_HISTORY_SECONDS', 1), \
                unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=answering):
            self.assertEqual(self.told(page), (unnamed, [
                'the revisions the first checks record were not all looked up: the 1 seconds one run gives Git ran out']))

    def test_a_cell_of_only_ellipses_is_listed(self):
        """S-244: a cell that holds 2 ellipses or 6 dots and nothing else is a placeholder like one ellipsis."""
        for cell, marks in (('……', ['…']), ('......', ['...']), ('… …', ['…']), ('....', ['...']), ('… ...', ['…', '...']),
                            ('……。', []), ('见上……', []), ('1 …… 9', [])):
            with self.subTest(cell=cell):
                page = self.changed(('| An empty export keeps its header |', f'| {cell} |'))
                self.assertEqual(self.gaps(page), [f'T-2 holds a placeholder: {mark}' for mark in marks])

    def test_a_scenario_kept_in_its_words_under_another_requirement_did_not_come_late(self):
        """S-245: a scenario that stands word for word under a new number and another requirement, while a new row took
        its old number, was in the plan at the failing revision."""
        failed = self.commit(self.PLAN)
        case = 'Given 2 orders when the export ends then the file holds 2 rows'
        names = ('| R-1 | S-1 | `test_rows`', '| R-1, R-2 | S-1, S-3 | `test_rows`')
        second = ('| R-1 | The report holds every order |', self.SECOND + '| R-1 | The report holds every order |')
        moved = self.recorded(f'failed at {failed}', second, names, (
            f'| S-1 | R-1 | {case} |', f'| S-1 | R-2 | Given 1 order when the user prints then 1 page comes out |\n| S-3 | R-2 | {case} |'))
        self.assertEqual(self.told(moved), ([], None))
        # the table had no requirement column then
        bare = self.commit(self.PLAN.replace('| ID | Requirement | Scenario |\n|---|---|---|', '| ID | Scenario |\n|---|---|')
                           .replace('| S-1 | R-1 |', '| S-1 |').replace('| S-2 | R-1 |', '| S-2 |'))
        shifted = self.recorded(f'failed at {bare}', ('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`'), (
            f'| S-1 | R-1 | {case} |', f'| S-1 | R-1 | Given 3 orders when the export ends then the file holds 3 rows |\n| S-3 | R-1 | {case} |'))
        self.assertEqual(self.told(shifted), ([], None))
        # of 2 rows in the same words, the one under the requirement the row had then is the one that was there
        third = 'Given 1 order when the user prints then 1 page comes out'
        both = self.commit(self.changed(second, ('| S-1 | R-1 |', f'| S-5 | R-2 | {third} |\n| S-1 | R-1 |'),
                                        ('| R-1 | S-2 | `test_header`', '| R-1, R-2 | S-2, S-5 | `test_header`')))
        pair = self.recorded(f'failed at {both}', second, ('| S-1 | R-1 |', f'| S-4 | R-1 | {third} |\n| S-6 | R-2 | {third} |\n| S-1 | R-1 |'),
                             ('| R-1 | S-1 | `test_rows`', '| R-1, R-2 | S-1, S-4, S-6 | `test_rows`'))
        self.assertEqual(self.told(pair), ([f'T-1 names S-4, which the plan at {both} lacks and no feedback row of its own adds'], None))
        # a copy beside the row that stays was not there, under whatever requirement
        copy = self.recorded(f'failed at {failed}', second, names, (f'| S-1 | R-1 | {case} |', f'| S-1 | R-1 | {case} |\n| S-3 | R-2 | {case} |'))
        self.assertEqual(self.told(copy), ([f'T-1 names S-3, which the plan at {failed} lacks and no feedback row of its own adds'], None))

    def test_the_plans_of_a_page_are_counted_as_check_reports_them(self):
        """S-246: a plan whose marker was not closed at the failing revision is a plan there, and a marker opened twice
        opens 1 plan: the sentences say what check reports of the page."""
        late = ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')
        names = ('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        sentence = 'what T-1 names was not compared with the plan at {}: {}'
        unclosed = self.commit(self.PLAN.replace('<!-- /pws:plan -->\n', ''))
        self.assertEqual(self.told(self.recorded(f'failed at {unclosed}', late, names)),
                         ([], [sentence.format(unclosed, 'the plan there holds lines the check does not read')]))
        twice = ('\n## More\n<!-- pws:plan -->\n\n<!-- pws:plan -->\n| ID | Requirement | Scenario |\n|---|---|---|\n'
                 '| S-3 | R-1 | Given 1 order when the user prints then 1 page comes out |\n<!-- /pws:plan -->\n')
        failed = self.commit(self.PLAN)
        code, report = self.check(self.recorded(f'failed at {failed}', late, names) + twice)
        plans = report['plan_sections']['plans']
        self.assertEqual((len(plans), plans[0]['gaps'], plans[0]['unchecked']),
                         (2, [], [sentence.format(failed, 'the page marks 2 plans now')]))
        # a closing marker without an opening one is reported as a plan too
        code, report = self.check(self.recorded(f'failed at {failed}', late, names) + '\n## More\n<!-- /pws:plan -->\n')
        plans = report['plan_sections']['plans']
        self.assertEqual((len(plans), plans[0]['unchecked']), (2, [sentence.format(failed, 'the page marks 2 plans now')]))
        then = self.commit(self.PLAN + twice.replace('<!-- /pws:plan -->\n', ''))
        self.assertEqual(self.told(self.recorded(f'failed at {then}', late, names)),
                         ([], [sentence.format(then, 'the page marked 2 plans there')]))

    def test_the_questions_after_a_refusal_share_the_time_too(self):
        """S-247: when Git refuses the first query and the first question that asks why uses up the time of the run, the
        version is not asked: Git is started 2 times, and the plan says that it did not answer in time."""
        started = []

        def refusing(argv, **options):
            started.append(argv)
            if len(started) == 1:
                return subprocess.CompletedProcess(argv, 129, b'', b'')
            time.sleep(0.4)
            return subprocess.CompletedProcess(argv, 0, b'true\n' if 'rev-parse' in argv else b'git version 2.30.0\n', b'')
        page = self.recorded('failed at abcdef1')
        with unittest.mock.patch.object(reader, 'PLAN_HISTORY_SECONDS', 0.3), \
                unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=refusing):
            told = self.told(page)
        self.assertEqual((told, len(started)), (([], ['the revisions the first checks record were not looked up: Git did not answer in time']), 2))
        # with time left the version is asked too, and it is the reason given
        del started[:]
        with unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=refusing):
            told = self.told(page)
        self.assertEqual((told[0], len(told[1]), len(started)), ([], 1, 3))
        self.assertNotEqual(told[1], ['the revisions the first checks record were not looked up: Git did not answer in time'])

    def test_a_path_folder_without_its_drive_is_passed_over(self):
        """S-248: on Windows a folder of PATH written without its drive is not a whole path, whatever Python runs."""
        for found, windows, whole in (('C:\\Git\\cmd\\git.exe', True, True), ('C:/Git/cmd/git.exe', True, True),
                                      ('\\\\files\\share\\git.exe', True, True), ('\\Git\\cmd\\git.exe', True, False),
                                      ('/Git/cmd/git.exe', True, False), ('C:cmd\\git.exe', True, False), ('cmd\\git.exe', True, False),
                                      ('/usr/bin/git', False, True), ('bin/git', False, False), ('./git', False, False)):
            with self.subTest(found=found, windows=windows):
                self.assertEqual(wiki.SHARED.whole_path(found, windows), whole)
        if os.name == 'nt':
            self.put('bin/git.exe', '')
            before = os.getcwd()
            self.addCleanup(os.chdir, before)
            os.chdir(self.root)
            begun = []

            def recording(argv, **options):
                begun.append(argv[0])
                raise FileNotFoundError(argv[0])
            with unittest.mock.patch.dict(os.environ, {'PATH': os.path.splitdrive(str(self.root / 'bin'))[1]}), \
                    unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=recording):
                told = self.told(self.recorded('failed at abcdef1'))
            self.assertEqual((told[1], begun), (['the revisions the first checks record were not looked up: Git is not installed or cannot be started'], []))

    def test_revisions_are_not_looked_up_when_git_does_not_list_what_head_holds(self):
        """S-249: when Git fails to list what the checked-out commit holds, no revision is looked up, and it is said."""
        self.commit(self.PLAN)
        real = wiki.history_git

        def unlisted(root, *args, **options):
            if args[0] == 'ls-tree':
                return 128, b''
            return real(root, *args, **options)
        self.assertEqual(self.told(self.recorded('failed at 0000000')), (['T-1 names 0000000, which is not in this history'], None))
        with unittest.mock.patch.object(reader, 'history_git', side_effect=unlisted):
            self.assertEqual(self.told(self.recorded('failed at 0000000')), ([], [
                'the revisions the first checks record were not looked up: Git did not list what the commit HEAD names holds']))

    def test_another_plan_with_a_task_of_the_same_number_is_not_compared(self):
        """S-251: the page marked another plan at the failing revision, with 1 requirement and 2 scenarios in other
        words and a T-1 of its own: nothing is said to have come late, and it is said why."""
        late = ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')
        names = ('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        other = self.commit(self.changed(
            ('The report holds every order | WHEN the export ends THEN the file holds each order',
             'The file can be printed | WHEN the user prints THEN 1 page comes out'),
            ('Given 2 orders when the export ends then the file holds 2 rows', 'Given 2 pages when the user prints then 2 sheets come out'),
            ('Given 0 orders when the export ends then the file holds only its header, 1 line', 'Given 0 orders when the user prints then 0 pages come out')))
        self.assertEqual(self.told(self.recorded(f'failed at {other}', late, names)), ([], [
            f'what T-1 names was not compared with the plan at {other}: the plan there shares no requirement or scenario with this one']))
        # the scenarios in the same words are enough to take it for this plan
        one = self.commit(self.changed(
            ('The report holds every order | WHEN the export ends THEN the file holds each order',
             'The file can be printed | WHEN the user prints THEN 1 page comes out')))
        self.assertEqual(self.told(self.recorded(f'failed at {one}', late, names)),
                         ([f'T-1 names S-3, which the plan at {one} lacks and no feedback row of its own adds'], None))
        # and so is the requirement alone: it is this plan, whose 2 scenarios of then are in no row now
        need = self.commit(self.changed(
            ('Given 2 orders when the export ends then the file holds 2 rows', 'Given 2 pages when the user prints then 2 sheets come out'),
            ('Given 0 orders when the export ends then the file holds only its header, 1 line', 'Given 0 orders when the user prints then 0 pages come out')))
        self.assertEqual(self.told(self.recorded(f'failed at {need}', late, names)), ([], [
            f'what T-1 names was not compared with the plan at {need}: the plan there held S-1, S-2 in words no row has now, '
            'which S-3 may be in other words']))

    def test_rows_that_say_nothing_make_no_plan_the_same(self):
        """S-254: another plan at the failing revision whose scenario column has a name that is not read, as this plan's
        has, or that shares only a scenario of TBD with it, shares no row with this plan: nothing came late."""
        late = ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')
        names = ('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        prints = (('The report holds every order | WHEN the export ends THEN the file holds each order',
                   'The file can be printed | WHEN the user prints THEN 1 page comes out'),
                  ('Given 2 orders when the export ends then the file holds 2 rows', 'Given 2 pages when the user prints then 2 sheets come out'))
        last = 'Given 0 orders when the export ends then the file holds only its header, 1 line'
        header = ('| ID | Requirement | Scenario |', '| ID | Requirement | Example |')
        other = self.commit(self.changed(*prints, (last, 'Given 0 orders when the user prints then 0 pages come out'), header))
        code, report = self.check(self.recorded(f'failed at {other}', late, names, header))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, plan['problems'], plan['gaps'], plan.get('unchecked')), (0, [], [], [
            f'what T-1 names was not compared with the plan at {other}: the plan there shares no requirement or scenario with this one']))
        # a scenario of TBD in both
        other = self.commit(self.changed(*prints, (last, 'TBD')))
        code, report = self.check(self.recorded(f'failed at {other}', late, names, (last, 'TBD')))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, plan['problems'], plan['gaps'], plan.get('unchecked')), (0, [], ['S-2 holds a placeholder: TBD'], [
            f'what T-1 names was not compared with the plan at {other}: the plan there shares no requirement or scenario with this one']))
        # a placeholder with a word after it says as little
        other = self.commit(self.changed(*prints, (last, 'TBD later')))
        code, report = self.check(self.recorded(f'failed at {other}', late, names, (last, 'TBD later')))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, plan['problems'], plan['gaps'], plan.get('unchecked')), (0, [], ['S-2 holds a placeholder: TBD'], [
            f'what T-1 names was not compared with the plan at {other}: the plan there shares no requirement or scenario with this one']))
        # nor a dash
        other = self.commit(self.changed(*prints, (last, '—')))
        code, report = self.check(self.recorded(f'failed at {other}', late, names, (last, '—')))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, plan['problems'], plan.get('unchecked')), (0, [], [
            f'what T-1 names was not compared with the plan at {other}: the plan there shares no requirement or scenario with this one']))
        # nor does a requirement of TBD that the 2 plans share
        need = ('The report holds every order | WHEN the export ends THEN the file holds each order', 'TBD | TBD')
        other = self.commit(self.changed(need, prints[1], (last, 'Given 0 orders when the user prints then 0 pages come out')))
        code, report = self.check(self.recorded(f'failed at {other}', late, names, need))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, plan['problems'], plan.get('unchecked')), (0, [], [
            f'what T-1 names was not compared with the plan at {other}: the plan there shares no requirement or scenario with this one']))
        # S-256: a mark shown as an example is no placeholder: both scenarios say something, and the plan is this one
        shown = ((last, '假如 1 张订单的备注写着「TBD」，当导出结束，那么文件里这 1 行的备注是「TBD」'),
                 ('Given 2 orders when the export ends then the file holds 2 rows', '假如 1 张订单的备注写着「待定」，当导出结束，那么文件里这 1 行的备注是「待定」'))
        quoted = self.commit(self.changed(prints[0], *shown))
        self.assertEqual(self.told(self.recorded(f'failed at {quoted}', late, names, *shown)),
                         ([f'T-1 names S-3, which the plan at {quoted} lacks and no feedback row of its own adds'], None))
        # a scenario whose cell was empty then is no row of now, also when a new row with an empty cell could be it
        empty = self.commit(self.changed((last, '')))
        code, report = self.check(self.recorded(f'failed at {empty}', ('| S-1 | R-1 |', '| S-3 | R-1 | |\n| S-1 | R-1 |'), names))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, plan['problems'], plan.get('unchecked')), (0, [], [
            f'what T-1 names was not compared with the plan at {empty}: the plan there held S-2 in words no row has now, '
            'which S-3 may be in other words']))
        # this plan with its scenario column under a name not read, then and now: what a scenario said then is not
        # known, so a new number may be a row of then
        same = self.commit(self.changed(header))
        code, report = self.check(self.recorded(f'failed at {same}', late, names, header))
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((code, plan['problems'], plan['gaps'], plan.get('unchecked')), (0, [], [], [
            f'what T-1 names was not compared with the plan at {same}: the plan there held S-1, S-2 in words no row has now, '
            'which S-3 may be in other words']))

    def test_words_that_several_tasks_say_tell_no_task_apart(self):
        """S-250: a second cell that 2 tasks of the plan fill with the same words is not what one task says, so a plan
        that held another task with those words is not taken for this one."""
        late = ('| S-1 | R-1 |', self.THIRD.replace('R-2', 'R-1') + '| S-1 | R-1 |')
        names = ('| R-1 | S-1 | `test_rows`', '| R-1 | S-1, S-3 | `test_rows`')
        owned = (('| ID | Outcome | Requirements |', '| ID | Owner | Outcome | Requirements |'),
                 ('|---|---|---|---|---|---|---|---|', '|---|---|---|---|---|---|---|---|---|'),
                 ('| T-1 | The rows are written |', '| T-1 | export team | The rows are written |'),
                 ('| T-2 | An empty export keeps its header |', '| T-2 | export team | An empty export keeps its header |'))
        other = self.commit(self.changed(*owned).replace('| T-1 | export team | The rows are written |', '| T-9 | export team | The file is printed |')
                            .replace('| T-2 | export team |', '| T-2 | print team |').replace('| F-1 | T-1 |', '| F-1 | T-9 |'))
        page = self.recorded(f'failed at {other}', late, names)
        for old, new in owned:
            self.assertEqual(page.count(old), 1, old)
            page = page.replace(old, new)
        code, report = self.check(page)
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((plan['gaps'], plan.get('unchecked')), ([], [
            f'what T-1 names was not compared with the plan at {other}: the plan there held no T-1, by its number or by what it says']))
        # a second cell that tells the tasks apart and is still no outcome, as a priority: the plan then shares no
        # requirement or scenario with this one, so it is not taken for it
        ranked = [(old, new.replace('export team', f'P{at - 1}')) for at, (old, new) in enumerate(owned)]
        apart = self.PLAN
        for old, new in (*ranked, ('The report holds every order | WHEN the export ends THEN the file holds each order',
                                   'The file can be printed | WHEN the user prints THEN 1 page comes out'),
                         ('Given 2 orders when the export ends then the file holds 2 rows', 'Given 2 pages when the user prints then 2 sheets come out'),
                         ('Given 0 orders when the export ends then the file holds only its header, 1 line', 'Given 0 orders when the user prints then 0 pages come out'),
                         ('| T-1 | P1 | The rows are written |', '| T-9 | P1 | The file is printed |'), ('| F-1 | T-1 |', '| F-1 | T-9 |')):
            self.assertEqual(apart.count(old), 1, old)
            apart = apart.replace(old, new)
        apart = self.commit(apart)
        page = self.recorded(f'failed at {apart}', late, names)
        for old, new in ranked:
            page = page.replace(old, new)
        code, report = self.check(page)
        plan = report['plan_sections']['plans'][0]
        self.assertEqual((plan['gaps'], plan.get('unchecked')), ([], [
            f'what T-1 names was not compared with the plan at {apart}: the plan there shares no requirement or scenario with this one']))
        # words that 2 tasks said then tell none apart either
        both = self.commit(self.changed(('| T-1 | The rows are written |', '| T-8 | The rows are written |'),
                                        ('| T-2 | An empty export keeps its header |', '| T-9 | The rows are written |'), ('| F-1 | T-1 |', '| F-1 | T-9 |')))
        self.assertEqual(self.told(self.recorded(f'failed at {both}', late, names)), ([], [
            f'what T-1 names was not compared with the plan at {both}: the plan there held no T-1, by its number or by what it says']))


class TracedPlanSample(unittest.TestCase):
    """The guide's traced plan (references/page-status.md, R-21 and T-68): each task names its scenarios, the check
    written first with where it failed and then passed, and the stage and gate it joins. `check` reports these (T-69,
    TraceReport) without failing on them, so the sample passes it, as every plan without them still does."""

    def sample(self):
        guide = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
        found = re.search(r'\n(`{3,})markdown\n(<!-- pws:plan -->\n[\s\S]*?\n<!-- /pws:plan -->)\n\1\n', guide)
        self.assertIsNotNone(found, 'the guide shows a traced plan in a markdown block')
        return found.group(2).split('\n', 1)[1].rsplit('\n', 1)[0] + '\n'

    def test_the_guide_shows_a_traced_plan_that_check_reads(self):
        tables, diagrams, problems = reader.plan_block(self.sample(), 'project-wiki/references/page-status.md', ROOT)
        self.assertEqual(problems, [])
        requirements, tasks, problems = reader.plan_check(tables, diagrams, [])
        self.assertEqual(problems, [])
        self.assertGreaterEqual((requirements, tasks), (1, 2))

    def test_every_task_traces_to_scenarios_a_first_check_and_a_stage(self):
        traced, untraced, problems = trace_problems(self.sample(), 'project-wiki/references/page-status.md')
        self.assertEqual(problems, [])
        self.assertEqual(scenarios_without_numbers(self.sample(), 'project-wiki/references/page-status.md'), [])
        self.assertEqual(untraced, {})
        states = {state for _, state in traced}
        self.assertIn('in source', states)  # one landed task shows the fail and pass revisions
        self.assertIn('proposed', states)  # one waiting task shows a check named but not yet run

    def test_the_guide_asks_it_of_every_new_or_changed_task(self):
        guide = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
        section = guide.split('**Trace each task.**', 1)[1].split('````markdown', 1)[0]
        self.assertIn('every task you add or change', section)
        self.assertNotIn('optional', section)


class ThisRepositoryPlan(unittest.TestCase):
    """The repository's own plan: its milestone graph shows every dependency its task table names.

    A reviewer found two missing edges by hand (eighth three-step retrospective). Solid edges
    `A --> B` only; a dotted edge marks a recheck, not a dependency.
    """

    def test_the_milestone_graph_shows_every_task_dependency(self):
        page = (ROOT / 'docs/wiki/sdd-roadmap.md').read_text(encoding='utf-8')
        plan = the_plan(page)
        depends = task_dependencies(plan)
        self.assertGreater(len(depends), 60)
        block = mermaid_under(plan, '### 里程碑')
        missing, extra = missing_and_extra(depends, milestone_edges(block))
        self.assertEqual(missing, [], 'draw these dependencies in the milestone graph')
        self.assertEqual(extra, [], 'these graph edges are not in the task table')

    def test_this_repository_traces_the_tasks_it_adds_or_changes(self):
        """The tenth three-step retrospective: this plan uses the form it ships. Rows older than the form may stay
        untraced; every traced row must be whole, and the open tasks of R-21 are traced."""
        page = (ROOT / 'docs/wiki/sdd-roadmap.md').read_text(encoding='utf-8')
        traced, untraced, problems = trace_problems(the_plan(page), 'docs/wiki/sdd-roadmap.md')
        self.assertEqual(problems, [])
        self.assertEqual(scenarios_without_numbers(the_plan(page), 'docs/wiki/sdd-roadmap.md'), [])
        self.assertLessEqual({'T-69', 'T-70', 'T-71'}, {name for name, _ in traced})
        tables, diagrams, found = reader.plan_block(the_plan(page), 'docs/wiki/sdd-roadmap.md', ROOT)
        self.assertEqual(len(traced) + len(untraced), reader.plan_check(tables, diagrams, found)[1])  # every task is read
        recorded = json.loads(UNTRACED_RECORD.read_text(encoding='utf-8'))
        self.assertEqual({name: digest for name, digest in untraced.items() if recorded.get(name) != digest}, {},
                         'a task added or changed (outcome or requirements) needs its scenarios, first check and stage')

    def test_landed_tasks_record_their_feedback_decision(self):
        plan = the_plan((ROOT / 'docs/wiki/sdd-roadmap.md').read_text(encoding='utf-8'))
        traced, _, problems = trace_problems(plan, 'docs/wiki/sdd-roadmap.md')
        self.assertEqual(problems, [])
        landed = [name for name, state in traced if state in reader.PLAN_LANDED]
        self.assertGreaterEqual(len(landed), 6)
        without = re.sub(r'(?m)^\| F-[0-9]+ \|.*\n', '', plan)  # the same plan with its feedback rows taken out
        self.assertEqual(trace_problems(without, 'docs/wiki/sdd-roadmap.md')[2], [f'{name} has no feedback decision' for name in landed])

    def test_a_missing_or_wrong_feedback_decision_is_caught(self):
        """S-6 to S-8, S-10 and S-17 to S-19 in the plan, on the guide's sample plan with this repository's columns. A
        column named twice (S-20) and an ID such as banana (S-21) are in test_sbts_criteria.py."""
        guide = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
        plan = re.search(r'\n(`{3,})markdown\n<!-- pws:plan -->\n([\s\S]*?)\n<!-- /pws:plan -->\n\1\n', guide).group(2)
        plan, _ = plan.split('\n\n| ID | Task | Finding | Feedback | User |\n')
        table = '\n\n| ID | 任务 | 验证中发现 | 反哺 | 使用者 |\n|---|---|---|---|---|\n'
        for row, expected in (
                ('| F-1 | T-1 | none | 不反哺 | |', []),
                ('| F-1 | T-1 | a case | 补充 S-2、R-1 | |', []),
                ('| F-1 | T-1 | a case | 放宽 R-1 | 2026-12-17 同意 |', []),
                ('| F-1 | T-2 | none | 不反哺 | |', ['T-1 has no feedback decision']),
                ('| F-1 | T-1 | a case | 补充 S-99 | |', ['F-1 names a requirement or scenario this plan lacks: S-99']),
                ('| F-1 | T-1 | a case | 放宽 R-1 | |', ['F-1 loosens R-1 without the day the user agreed']),
                ('| F-1 | T-1 | a case | 以后再说 | |', ['F-1 does not say none, or what it adds, tightens or loosens']),
                ('| F-1 | T-1 | | 不反哺 | |', ['F-1 has no finding']),
                ('| F-1 | T-1 | none | 不反哺 | |\n| F-2 | T-99 | none | 不反哺 | |', ['F-2 names no task of this plan']),
                ('| F-1 | T-1 | none | 不反哺 | |\n| F-1 | T-1 | a case | 补充 S-2 | |', ['F-1 is written twice']),
                ('| F-1 | T-1 | a case | 放宽 R-1 | 2026-99-99 同意 |', ['F-1 loosens R-1 without the day the user agreed'])):
            with self.subTest(row=row):
                self.assertEqual(trace_problems(plan + table + row + '\n', 'project-wiki/references/page-status.md')[2], expected)

    def test_a_new_or_changed_task_without_a_trace_is_caught(self):
        page = (ROOT / 'docs/wiki/sdd-roadmap.md').read_text(encoding='utf-8')
        plan = the_plan(page)
        recorded = json.loads(UNTRACED_RECORD.read_text(encoding='utf-8'))
        row = next(line for line in plan.split('\n') if line.startswith('| T-72 |'))
        added = plan.replace(row, row + '\n' + row.replace('| T-72 |', '| T-999 |', 1), 1)
        changed = plan.replace(row, row.replace('| R-9 |', '| R-9、R-21 |', 1), 1)
        for text, name in ((added, 'T-999'), (changed, 'T-72')):
            _, untraced, problems = trace_problems(text, 'docs/wiki/sdd-roadmap.md')
            self.assertEqual(problems, [])
            self.assertNotEqual(recorded.get(name), untraced[name], name)

    def test_a_first_check_must_be_named(self):
        plan = (ROOT / 'project-wiki/references/page-status.md').read_text(encoding='utf-8')
        plan = re.search(r'\n(`{3,})markdown\n<!-- pws:plan -->\n([\s\S]*?)\n<!-- /pws:plan -->\n\1\n', plan).group(2) + '\n'
        self.assertEqual(trace_problems(plan, 'project-wiki/references/page-status.md')[2], [])
        for name in ('.', '_', '/', 'TBD', 'x.', '.x', 'a b.c', 'see_below later'):
            broken = plan.replace('test_newer_total_wins`, written first', f'{name}`, written first', 1)
            self.assertIn('T-2 does not name its first check', trace_problems(broken, 'x.md')[2], name)

    def test_dependencies_are_read_as_the_plan_check_shows_cells(self):
        plan = GOOD.split('<!-- pws:plan -->\n', 1)[1].split('<!-- /pws:plan -->', 1)[0]
        plan = plan.replace('| T-2 | Cached totals |', '| `T-2` | Cached \\| totals |')
        self.assertEqual(task_dependencies(plan), {'T-1': set(), 'T-2': {'T-1'}})
        spaced = plan.replace('| `T-2` |', '| `  T-2  ` |')
        self.assertEqual(reader.plan_check(*reader.plan_block(spaced))[1], 2)  # the check counts both tasks
        self.assertEqual(task_dependencies(spaced), {'T-1': set(), 'T-2': {'T-1'}})
        twice = spaced.replace('| `  T-2  ` |', '| T-1 | again | R-1 | none | proposed | x |\n| `  T-2  ` |', 1)
        with self.assertRaises(ValueError):
            task_dependencies(twice)
        two_columns = (plan.replace('| Depends on |', '| Depends on | 依赖 |', 1)
                       .replace('|---|---|---|---|---|---|', '|---|---|---|---|---|---|---|', 1)
                       .replace('| R-1 | none |', '| R-1 | none | |', 1)
                       .replace('| R-2 | T-1 |', '| R-2 | | T-1 |', 1))  # T-2's dependency moves to the second column
        self.assertEqual(reader.plan_block(two_columns, 'docs/wiki/sdd-roadmap.md', ROOT)[2], [])
        with self.assertRaises(ValueError):
            task_dependencies(two_columns)

    def test_a_task_named_inside_other_words_fails_instead_of_being_dropped(self):
        self.assertEqual(dependency_ids('T-9', 'T-1、T-2, 使用者决定，D-9'), {'T-1', 'T-2'})
        self.assertEqual(dependency_ids('T-9', '无'), set())
        for cell in ('T-26完成后', 'T-1 和 T-2', 'T26', '见 T-3'):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                dependency_ids('T-9', cell)

    def test_an_image_diagram_is_read_with_the_page_and_root_the_check_uses(self):
        page = (ROOT / 'docs/wiki/sdd-roadmap.md').read_text(encoding='utf-8')
        plan = the_plan(page)
        start = plan.index('```mermaid\n')
        end = plan.index('\n```', start) + len('\n```')
        with_image = plan[:start] + '![Architecture](../assets/question-to-evidence.svg)' + plan[end:]
        self.assertTrue((ROOT / 'docs/assets/question-to-evidence.svg').is_file())
        self.assertGreater(len(task_dependencies(with_image)), 60)

    def test_plan_markers_shown_in_code_are_not_the_plan(self):
        real = '<!-- pws:plan -->\n\n## Tasks\n\nreal\n\n<!-- /pws:plan -->\n'
        whole = '````text\n<!-- pws:plan -->\n\nexample\n\n<!-- /pws:plan -->\n````\n\n'
        short = '````text\n<!-- pws:plan -->\n````\n\n'
        for before in (whole, short):
            with self.subTest(before=before):
                self.assertEqual(the_plan('# Page\n\n' + before + real), '\n## Tasks\n\nreal\n\n')

    def test_a_mermaid_example_in_a_longer_fence_is_not_the_graph(self):
        example = '````text\n```mermaid\nflowchart TB\n  T1 --> T2\n```\n````\n\n'
        real = '```mermaid\nflowchart TB\n  T1 --> T3\n```\n'
        self.assertEqual(mermaid_under('### 里程碑\n\n' + example + real, '### 里程碑'), 'flowchart TB\n  T1 --> T3')
        with self.assertRaises(AssertionError):
            mermaid_under('### 里程碑\n\n' + real + '\n' + real, '### 里程碑')

    def test_milestone_comments_are_not_edges_and_unknown_lines_fail(self):
        self.assertEqual(milestone_edges('flowchart TB\n  %% T1 --> T2\n  T1["one"] --> T3\n  T4 -.later.-> T5\n'),
                         {('T-1', 'T-3')})
        for separator in ('\u0085', '\u2028', '\u2029'):
            with self.subTest(separator=hex(ord(separator))):
                self.assertEqual(milestone_edges(f'flowchart TB\n  %% off{separator} T1 --> T2\n'), set())
        for line in ('T1 --> T2 --> T3', 'T-1 --> T2', 'T1 --> T-2', 'T1 & T2 --> T3', 'subgraph A'):
            with self.subTest(line=line), self.assertRaises(ValueError):
                milestone_edges('flowchart TB\n  ' + line)
        self.assertEqual(missing_and_extra({'T-2': {'T-1'}, 'T-3': set()}, {('T-1', 'T-3')}),
                         ([('T-1', 'T-2')], [('T-1', 'T-3')]))


# T-70: A stage plan kept in a project's own wiki is read without a marker and without changing the page (R-14, R-21, T-70).
#
# The manifest names the page under `plans`; `adopt` finds such pages and, with --write, names them. `check` reads the
# page's tasks, written as task headings or as T-n rows, and reports their trace under `declared`, which never changes
# the exit code or ready.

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

#### Detail

**Stage and gate:** next stage; gate: tests

### 任务 3：报告

**场景：** S-1
**先写的检查：** `test_report`
**阶段和门：** next stage; gate: tests
**状态：** 已入源码

### Task 4: Not started

**Scenarios** S-1

<!--
**Scenarios:** S-1
-->

<div>
**First check:** `test_inside_html`
</div>

- [ ] **Step 1: Write the failing test**

#### Notes on task 4

Still part of Task 4, which has no label yet.

### Review notes

**Scenarios:** S-1

## Task 3rd-party notes

**Scenarios:** S-1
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
        self.assertEqual(found['state'], 'missing')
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
             'trace': {'traced': 0, 'untraced': ['Task 1', 'Task 2', 'Task 3'], 'missing': []}, 'gaps': []}])
        self.assertEqual(self.digest('wiki/stage-2.md'), before)
        code, again = self.call('adopt')
        self.assertEqual(next(row for row in again['checklist'] if row['id'] == 'plans')['state'], 'done')

    def test_adopt_proposes_pages_whose_tasks_have_steps_or_rows(self):
        """A record kept per task, such as rulings under Task N headings with no step to check off, is not a plan."""
        self.put('wiki/stage-2.md', STAGE_PLAN)
        self.put('wiki/rulings.md', '# Rulings\n\n## Task 1\n\nThe reader keeps blank rows.\n\n## Task 2\n\nAgreed.\n')
        self.put('wiki/marked.md', '# Marked\n\n## Plan\n\n<!-- pws:plan -->\n| ID | Outcome |\n|---|---|\n'
                                   '| T-1 | Reader |\n<!-- /pws:plan -->\n')
        self.put('wiki/table.md', '# Stage\n\n| ID | Outcome | State |\n|---|---|---|\n| T-1 | Reader | proposed |\n')
        self.put('wiki/done.md', '# Done\n\n### Task 1: Reader\n\n* [x] **Step 1: Write the failing test**\n')
        self.put('wiki/example.md', '# Example\n\n<!--\n| ID | Outcome |\n|---|---|\n| T-1 | Example |\n-->\n')
        self.put('wiki/notes.md', '# Rulings\n\n- Notes\n  Task 1: decision\n  ----------------\n\n- [ ] Follow up\n')
        self.put('wiki/bare.md', '# Stage\n\nID | Outcome\n---|---\nT-1 | Reader\n')
        self.put('wiki/listed.md', '# Stage\n\n- ### Task 1: Reader\n\n  - [ ] Write the test\n')
        self.put('wiki/quoted.md', '# Rulings\n\n> ## Task 1\n>\n> Agreed.\n')
        self.put('wiki/bold.md', '# Stage\n\n| ID | Outcome |\n|---|---|\n| **T-1** | Reader |\n')
        self.put('wiki/entity.md', '# Stage\n\n| ID | Outcome |\n|---|---|\n| T&#45;1 | Reader |\n')
        self.put('wiki/coded.md', '# Example\n\n    ### Task 1\n\n- [ ] unrelated step\n')  # code, not a quote or item
        self.put('wiki/formatted.md', '# Stage\n\n### **Task 1**\n\n- [ ] Write the test\n')
        self.put('wiki/html-heads.md', '# Stage\n\n<h3>Task 1</h3>\n\n- [ ] Write the test\n')
        self.put('wiki/formatted-rulings.md', '# Rulings\n\n### **Task 1**\n\nAgreed.\n')
        self.put('wiki/commented.md', '# Example\n\n<!--\n### Task 1\n-->\n\n- [ ] unrelated step\n')
        self.put('wiki/quoted-plan.md', '# Stage\n\n> ### Task 1\n>\n> - [ ] Write the test\n')
        self.put('wiki/quoted-code.md', '# Rulings\n\n> ### Task 1\n>\n>     - [ ] code\n>\n> ```\n> - [ ] code\n> ```\n')
        self.put('wiki/inline-rows.md', '# Stage\n\nText <table><tr><td>T-1</td><td>Write</td></tr></table>\n')
        self.put('wiki/html-number.md', '# Stage\n\n<h3>Task &#49</h3>\n\n- [ ] Write the test\n')
        self.put('wiki/quoted-nested.md', '# Stage\n\n> ### Task 1\n>\n> - part\n>     - [ ] Write the test\n')
        self.put('wiki/listed-quote.md', '# Stage\n\n- > ### Task 1\n  >\n  > - [ ] Write the test\n')
        self.put('wiki/quoted-comment.md', '# Rulings\n\n> ### Task 1\n>\n> <!--\n> - [ ] Example only\n> -->\n')
        self.put('wiki/quoted-pre.md', '# Rulings\n\n> ### Task 1\n>\n> <pre>\n> - [ ] Example only\n> </pre>\n')
        self.put('wiki/item-code.md', '# Rulings\n\n> ### Task 1\n\n-     - [ ] code\n')
        self.put('wiki/dashed-step.md', '# Stage\n\n### Task 1\n\n* - [ ] Write the test\n   -\n')  # may be underlined
        self.put('wiki/quoted-steps.md', '# Stage\n\n### Task 1\n\n> - [ ] Write the test\n')
        self.put('wiki/lazy-item.md', '# Stage\n\n> ### Task 1\n>\n> - part\n> more text\n>     - [ ] Write the test\n')
        self.put('wiki/left-html.md', '# Stage\n\n> ### Task 1\n>\n> - <div>\n> - [ ] Write the test\n')
        self.put('wiki/broken-line.md', '# Rulings\n\n> ### Task 1\n>\n> - - -\n>       - [ ] code\n')
        self.put('wiki/numbered.md', '# Rulings\n\n> ### Task 1\n>\n> 1. [ ] not written as a step\n')
        self.put('wiki/new-list.md', '# Stage\n\n> ### Task 1\n> text\n2. - [ ] Step\n')
        self.put('wiki/new-item.md', '# Stage\n\n### Task 1\n\n- text\n2. - [ ] Step\n')
        self.put('wiki/ended.md', '# Stage\n\n### Task 1: Ruling\n\nDecided.\n\n## Appendix\n\n> ### Review\n\n- [ ] Follow up\n')
        self.put('wiki/ended-later.md', '# Stage\n\n### Task 1\n\n> ### Review\n\n## Appendix\n\n- [ ] Follow up\n')
        self.put('wiki/wide-space.md', '# Stage\n\n### Task&nbsp;1\n\n- [ ] Step\n')
        self.put('wiki/quoted-code.md', '# Stage\n\n>     | ID | Outcome |\n>     |---|---|\n>     | T-1 | Example |\n')
        self.put('wiki/listed-code.md', '# Stage\n\n- text\n\n      | ID | Outcome |\n      |---|---|\n      | T-1 | Example |\n')
        self.put('wiki/quoted-code-heads.md', '# Stage\n\n>     ### Task 1\n>     <table><tr><td>T-1</td></tr></table>\n\n- [ ] Step\n')
        self.put('wiki/header-row.md', '# Stage\n\n| T-1 | Reader |\n|---|---|\n')
        self.put('wiki/header-quoted.md', '# Stage\n\n> | T-1 | Reader |\n> |---|---|\n')
        self.put('wiki/form-feed.md', '# Stage\n\n| ID | Outcome |\n|\f---|---|\n| T-1 | Reader |\n')
        self.put('wiki/form-feed-step.md', '# Stage\n\n### Task 1\n\n- [ ]\fWrite the test\n')
        self.put('wiki/footnote-heads.md', '# Stage\n\n[^n]: ### Task 1\n\n- [ ] Step\n')
        self.put('wiki/footnote-rows.md', '# Stage\n\n[^n]: | ID | Outcome |\n    |---|---|\n    | T-1 | Reader |\n')
        self.put('wiki/footnote-steps.md', '# Stage\n\n### Task 1\n\n[^n]: - [ ] Step\n')
        self.put('wiki/number-cjk.md', '# Stage\n\n### 任务 1实现\n\n- [ ] Step\n')
        self.put('wiki/number-letter.md', '# Stage\n\n### Task 1a\n\n- [ ] Step\n')
        self.put('wiki/nul.md', '# Stage\n\n### Task 1\n\n- [ ] Step\n\n\x00\n')
        self.put('wiki/wrapped-quote.md', '# Stage\n\n> Task 1: Reader\n> continued title\n> ===\n>\n> - [ ] Step\n')
        self.put('wiki/wrapped-item.md', '# Stage\n\n- Task\n  1: Reader\n  ===\n\n  - [ ] Step\n')
        self.put('wiki/wrapped-notes.md', '# Notes\n\n> Reader\n> continued title\n> ===\n>\n> - [ ] Step\n')
        self.put('wiki/hidden-tag.md', '# Stage\n\n<h3><!-- <h4> -->Task 1</h3>\n\n- [ ] Step\n')
        self.put('wiki/prose.md', '# Notes\n\nText with T-1 and <b>T-2</b>, see `<td>T-3</td>`.\n')
        self.put('wiki/listed-rows.md', '# Stage\n\n- | ID | Outcome |\n  |---|---|\n  T-1\n')
        self.put('wiki/quoted-rows.md', '# Stage\n\n> | ID | Outcome |\n> |---|---|\n> | R-1 | a |\n> | T-1 | b |\n')
        self.put('wiki/html-rows.md', '# Stage\n\n<table>\n<tr><td>T-1</td><td>Reader</td></tr>\n</table>\n')
        self.put('wiki/mentions.md', '# Index\n\n- T-1\n\n> T-2\n\n<div>\nT-3\n</div>\n')  # no table
        self.put('wiki/requirements.md', '# Index\n\n> | ID | Outcome |\n> |---|---|\n> | R-1 | a |\n')
        self.put('wiki/coded-rows.md', '# Example\n\n    | ID | Outcome |\n    |---|---|\n    | T-1 | a |\n')
        self.put('wiki/stopped.md', '# Stage\n\n### Task 1\n\n> # Note\n\n- [ ] Write the test\n')
        self.put('wiki/before.md', '# Rulings\n\n- [ ] Follow up\n\n### Task 1\n\n> # Note\n')  # no task holds the step
        self.put('wiki/quoted-twice.md', '# Stage\n\n> > ### Task 1\n> >\n> > - [ ] Write the test\n')
        code, report = self.call('adopt', '--detail')
        self.assertEqual(code, 0, report)
        found = next(row for row in report['checklist'] if row['id'] == 'plans')
        self.assertEqual(found['items'], [{'page': 'wiki/bare.md', 'tasks': 0}, {'page': 'wiki/bold.md', 'tasks': 0},
                                          {'page': 'wiki/dashed-step.md', 'tasks': 1},
                                          {'page': 'wiki/done.md', 'tasks': 1}, {'page': 'wiki/entity.md', 'tasks': 0},
                                          {'page': 'wiki/footnote-heads.md', 'tasks': 0},
                                          {'page': 'wiki/footnote-rows.md', 'tasks': 0},
                                          {'page': 'wiki/footnote-steps.md', 'tasks': 1},
                                          {'page': 'wiki/form-feed-step.md', 'tasks': 1},
                                          {'page': 'wiki/form-feed.md', 'tasks': 0},
                                          {'page': 'wiki/formatted.md', 'tasks': 0},
                                          {'page': 'wiki/header-quoted.md', 'tasks': 0},
                                          {'page': 'wiki/header-row.md', 'tasks': 0},
                                          {'page': 'wiki/hidden-tag.md', 'tasks': 0},
                                          {'page': 'wiki/html-heads.md', 'tasks': 0},
                                          {'page': 'wiki/html-number.md', 'tasks': 0},
                                          {'page': 'wiki/html-rows.md', 'tasks': 0},
                                          {'page': 'wiki/inline-rows.md', 'tasks': 0},
                                          {'page': 'wiki/lazy-item.md', 'tasks': 0},
                                          {'page': 'wiki/left-html.md', 'tasks': 0},
                                          {'page': 'wiki/listed-quote.md', 'tasks': 0},
                                          {'page': 'wiki/listed-rows.md', 'tasks': 0},
                                          {'page': 'wiki/listed.md', 'tasks': 0},
                                          {'page': 'wiki/new-item.md', 'tasks': 1},
                                          {'page': 'wiki/new-list.md', 'tasks': 0},
                                          {'page': 'wiki/number-cjk.md', 'tasks': 1},
                                          {'page': 'wiki/number-letter.md', 'tasks': 0},
                                          {'page': 'wiki/quoted-nested.md', 'tasks': 0},
                                          {'page': 'wiki/quoted-plan.md', 'tasks': 0},
                                          {'page': 'wiki/quoted-rows.md', 'tasks': 0},
                                          {'page': 'wiki/quoted-steps.md', 'tasks': 1},
                                          {'page': 'wiki/quoted-twice.md', 'tasks': 0},
                                          {'page': 'wiki/stage-2.md', 'tasks': 3},
                                          {'page': 'wiki/stopped.md', 'tasks': 1},
                                          {'page': 'wiki/table.md', 'tasks': 1},
                                          {'page': 'wiki/wide-space.md', 'tasks': 0},
                                          {'page': 'wiki/wrapped-item.md', 'tasks': 0},
                                          {'page': 'wiki/wrapped-quote.md', 'tasks': 0}])


STOP = ('; no label or step after it is read up to the next heading of its level or above, or the next task heading, '
        'that the reader reads')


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

    def test_a_pipe_in_a_link_target_names_no_row_outside_a_table(self):
        """S-32, S-33 (T-79), as GitHub renders them: a pipe in a link target parts a line into cells only in a table.
        Outside one, the quote or item shows the link's text and no row; in a table the first cell shows T-1."""
        label = '**First check:** `test_read`\n'
        for left_out in ('> [manual](T-1|x)', '- [manual](T-1|x)', '> [manual](<T-1|x>)', '> [manual](a.md "T-1|x")',
                         '> text\n> [manual](T-1|x)'):
            with self.subTest(left_out=left_out):
                plan = self.declared('wiki/stage.md', f'### Task 1\n\n{left_out}\n\n{label}')
                self.assertEqual((plan['tasks'], plan['trace']['traced'], plan['notes']), (1, 1, []))
        for table, where in (('> | ID | b |\n> |---|---|\n> [manual](T-1|x) | y', 'quote'),
                             ('- | ID | b |\n  |---|---|\n  [manual](T-1|x)', 'list item')):
            with self.subTest(table=table):
                plan = self.declared('wiki/stage.md', f'### Task 1\n\n{table}\n\n{label}')
                self.assertEqual(len(plan['notes']), 1, plan['notes'])
                self.assertTrue(plan['notes'][0].startswith(f'line 5: a T-1 row inside a {where}'), plan['notes'])
        # a table's header may continue the paragraph above it lazily, without the quote's > or the item's indent
        for table, where in (('> a\nID | b\n> ---|---\n> T-2 | x', 'quote'), ('- a\nID | b\n  ---|---\n  T-2 | x', 'list item')):
            with self.subTest(lazy_header=table):
                plan = self.declared('wiki/stage.md', f'### Task 1\n\n{table}\n\n{label}')
                self.assertEqual([note.split(',')[0] for note in plan['notes']], [f'line 6: a T-2 row inside a {where}'])
                self.assertEqual(adoption.unmarked_plan(wiki, self.root, 'wiki/stage.md'), 1)
        # a label in such a table's row is named as a label, though the reader cannot tell its cell holds no ID
        shown = '<b>[First&nbsp;<b>check</b>](<a b> "t")&#58;</b> v7'
        plan = self.declared('wiki/stage.md', f'### Task 1\n\n> | ID | b |\n> |---|---|\n> {shown}\n\n{label}')
        self.assertEqual([note.split(',')[0] for note in plan['notes'] if note.startswith('line 5: ')],
                         ['line 5: a task label inside a quote'], plan['notes'])

    def test_a_feedback_table_names_tasks_written_as_headings(self):
        """S-126 and S-130: the Task cell holds Task 1 or 任务 1, as the heading does."""
        task = ('### {}\n\n**Scenarios:** S-1\n**First check:** `test_rows`: failed at a1b2c3d, passed at e4f5a6b\n'
                '**Stage and gate:** current stage; gate: tests\n**State:** in source\n\n')
        page = ('# Stage\n\n| ID | Requirement | Acceptance |\n|---|---|---|\n| R-1 | Rows | WHEN read THEN the rows show |\n\n'
                '| ID | Requirement | Scenario |\n|---|---|---|\n| S-1 | R-1 | Given 2 rows when read then 2 rows show |\n\n')
        page += task.format('Task 1: The reader') + task.format('Task 2: The writer') + task.format('任务 3：报告') + '## Feedback\n\n'
        head = '| ID | Task | Finding | Feedback | User |\n|---|---|---|---|---|\n'
        for rows, missing, notes in (
                ('| F-1 | Task 1 | nothing to change | none | |\n| F-2 | 任务 3 | nothing to change | none | |\n',
                 ['Task 2 has no feedback decision'], []),
                ('| F-1 | task 1 | nothing to change | none | |\n| F-2 | 任务3 | nothing to change | none | |\n',
                 ['Task 2 has no feedback decision'], []),
                ('| F-1 | Task 1 | nothing to change | none | |\n| F-2 | Task 3 | nothing to change | none | |\n',
                 ['F-2 names no task of this plan', 'Task 2 has no feedback decision', '任务 3 has no feedback decision'], []),
                ('| F-1 | Task 1 | nothing to change | none | |\n| F-2 | *Task 2* | nothing to change | none | |\n', [],
                 ['line 37: an * (emphasis)'])):
            with self.subTest(rows=rows):
                plan = self.declared('wiki/stage.md', page + head + rows)
                self.assertEqual((plan['trace']['missing'], plan['notes']), (missing, notes))
        # GitHub shows a table without its outer pipes; the reader leaves it out, and says so
        bare = 'ID | Task | Finding | Feedback\n---|---|---|---\nF-1 | Task 1 | nothing to change | none\n'
        plan = self.declared('wiki/stage.md', page + bare)
        self.assertEqual(plan['notes'], [f'line 36: a F-1 {reader.PLAN_OUTSIDE_ROW}'])
        linked = self.declared('wiki/stage.md', page + bare.replace('F-1', '[F-1](a(b)c)'))  # S-158
        self.assertEqual(linked['notes'], plan['notes'])
        self.assertEqual(plan['trace']['missing'], [f'{name} has no feedback decision' for name in ('Task 1', 'Task 2', '任务 3')])
        # an ID that only looks like F-1 is named as well
        plan = self.declared('wiki/stage.md', page + head + '| F\u200b-1 | Task 1 | nothing to change | none | |\n')
        self.assertEqual(plan['notes'], ['line 36: a F-1 row whose ID is written with a character that takes no room, '
                                         'which the reader does not read'])
        # S-152: a column is known by the name GitHub shows, and one whose name is unread is neither empty nor read
        rows = ''.join(f'| F-{number} | {name} | nothing to change | none | |\n' for number, name in
                       enumerate(('Task 1', 'Task 2', '任务 3'), 1))
        for old, new, missing in (
                ('| Feedback |', '| **Feedback** |', []), ('| Feedback |', '| *反哺* |', []), ('| Task |', '| **Task** |', []),
                ('| Finding |', '| _Finding_ |', []), ('| User |', '| **User** |', []),
                ('| Task | Finding | Feedback |', '| **Task** | **Finding** | **Feedback** |', [])):
            with self.subTest(new=new):
                plan = self.declared('wiki/stage.md', page + head.replace(old, new) + rows)
                self.assertEqual(plan['trace']['missing'], missing)
                self.assertEqual({note.split(':')[0] for note in plan['notes']}, {'line 34'})
                self.assertIn('in the header', plan['notes'][0])
        plan = self.declared('wiki/stage.md', page + head.replace('| User |', '| **User** |') + rows.replace('none', 'loosen R-1', 1))
        self.assertEqual(plan['trace']['missing'], [])
        for other in (head.replace('Feedback', '**Fixed**') + rows, head.replace('Feedback', '**Feedback**') + rows.replace('F-', 'G-')):
            with self.subTest(other=other):  # no feedback table, so its header is not named
                self.assertEqual(self.declared('wiki/stage.md', page + other)['notes'], [])
        long = head.replace('Feedback', f'Feedback ({"a" * 1000})')  # S-166
        plan = self.declared('wiki/stage.md', page + long + rows.replace('| F-1 |', '| **F-1** |'))
        self.assertEqual([note for note in plan['notes'] if 'F-1' in note or 'emphasis' in note], ['line 36: an * (emphasis)'])
        for ids in ('F-2[^1]', '**F-2**[^1]'):  # S-167
            plan = self.declared('wiki/stage.md', page + head + rows.replace('| F-2 |', f'| {ids} |'))
            self.assertEqual((plan['trace']['missing'], [note.split(':')[0] for note in plan['notes']]), ([], ['line 37']))
        for old, new in (('### Task 2: ', '### **Task 2**: '), ('### Task 2: ', '> ### Task 2: ')):  # S-168
            self.assertIn(old, page)
            plan = self.declared('wiki/stage.md', page.replace(old, new) + head + rows)
            self.assertEqual([item for item in plan['trace']['missing'] if item.startswith('F-')], [])
        # S-170: a task heading left unread may be Task 9, and is no requirement, scenario or row T-n
        for named, lacking in (('| Task 1 | nothing', []), ('| Task 9 | nothing', []), ('| Task 8 | nothing', ['F-1 names no task of this plan']), ('| T-9 | nothing', ['F-1 names no task of this plan']),
                               ('| the first | nothing', ['F-1 names no task of this plan'])):
            plan = self.declared('wiki/stage.md', page + '### **Task 9**: later\n\n' + head + rows.replace('| Task 1 | nothing', named, 1))
            self.assertEqual([item for item in plan['trace']['missing'] if item.startswith('F-1')], lacking, named)
        # S-173: one whose number shows, wherever it stands, is that task only; one whose number does not show may be any
        for heading, lacking in (('### [Task 3](t(3).md)', []), ('### Task `9`', []), ('### [Task 3](t3.md): x', 1), ('> ### Task 3: x', 1), ('- ### Task 3: x', 1),
                                 ('### Task 3a: x', 1), ('<h3>Task 3: x</h3>', 1), ('> ### Task 9: x', [])):
            plan = self.declared('wiki/stage.md', page + heading + '\n\n' + head + rows.replace('| Task 1 | nothing', '| Task 9 | nothing', 1))
            self.assertEqual([item for item in plan['trace']['missing'] if item.startswith('F-1')],
                             ['F-1 names no task of this plan'] if lacking else [], heading)
        # S-175: a number with points is the task's whole number
        plan = self.declared('wiki/stage.md', page.replace('Task 1:', 'Task 1.1:').replace('Task 2:', 'Task 1.2:') + head
                             + '| F-1 | Task 1.1 | nothing to change | none | |\n')
        self.assertEqual((plan['trace']['missing'], plan['notes']), (['Task 1.2 has no feedback decision', '任务 3 has no feedback decision'], []))
        for title, name in (('Task 1.1.2 x', 'Task 1.1.2'), ('任务 1.2实现', '任务 1.2'), ('Task 1. Two', 'Task 1'), ('Task 1.x', 'Task 1')):
            self.assertEqual(self.declared('wiki/stage.md', f'### {title}\n')['trace']['untraced'], [name])
        for title in ('Task 1.2a', '任务 1.25b: x', 'Task 1.2_x'):  # S-177
            plan = self.declared('wiki/stage.md', f'### {title}\n')
            self.assertEqual((plan['tasks'], [note.split(',')[0] for note in plan['notes']]), (0, ['line 1: a task heading whose number goes on with a letter']))
        # S-176: a heading left unread is known by its whole name, also one further on in its line
        for heading, named, lacking in (('### Task 3a: x', 'Task 3a', 0), ('### 任务 3a: x', '任务3a', 0), ('### Task **3**a', 'task 3a', 0), ('### Task 1.2a', 'Task 1.2a', 0),
                                        ('### Task 3a\u0301: x', 'Task 3a\u0301', 0), ('### Task 3a\u0301: x', 'Task 3a', 1),  # and S-179
                                        ('### Task 3' + 'x' * 41, 'Task 3' + 'x' * 41, 0), ('### Task 3' + 'x' * 41, 'Task 3' + 'x' * 40, 1),
                                        ('### Task 3a: x', 'Task 3', 1), ('### Task **3**a', 'Task 3', 1), ('### **Task 3aTask9**', 'Task 9', 1),  # S-183
                                        ('### Task 3<b>a</b>', 'Task 3', 1), ('### **Task 3**<p>x', 'Task 3', 0), ('### **Task 3** <!-- a -->x', 'Task 3', 0), ('### Task 3a: x', 'Task 3b', 1), ('### **Task 3**<br>x', 'Task 3', 0),
                                        ('### [Task 3](t(3).md)', 'Task 3a', 0), ('### [Task 3](t(3).md)', 'the third', 1), ('<h3>Task 8</h3><h3>Task 9</h3>', 'Task 9', 0),
                                        ('Task 1 is above. <h3>Task 9: x</h3>', 'Task 9', 0), ('> **Task 9** and\n> more on Task 8\n> ===', 'Task 9', 0)):
            plan = self.declared('wiki/stage.md', page + heading + '\n\n' + head + rows.replace('| Task 1 | nothing', f'| {named} | nothing', 1))
            self.assertEqual([item for item in plan['trace']['missing'] if item.startswith('F-1')], ['F-1 names no task of this plan'] * lacking, (heading, named))
        for item in ('S-999', 'R-999'):
            plan = self.declared('wiki/stage.md', page + '### **Task 9**: later\n\n' + head + rows.replace('none', f'add {item}', 1))
            self.assertEqual([found for found in plan['trace']['missing'] if found.startswith('F-1')],
                             [f'F-1 names a requirement or scenario this plan lacks: {item}'])
        # a row whose ID cannot be told may be any of the three, and no Task 9
        plan = self.declared('wiki/stage.md', page + '| ID | State |\n|---|---|\n| [T](a(b)c)-7 | x |\n\n' + head
                             + rows.replace('| Task 1 | nothing to change | none', '| Task 9 | nothing to change | add S-999', 1))
        self.assertEqual([item for item in plan['trace']['missing'] if item.startswith('F-1')], ['F-1 names no task of this plan'])
        for link in ('[Feedback](a(b)c)', '[Task](<a b>)', 'Feedback[^1]', 'Task[^1]'):  # S-160 and S-167
            with self.subTest(link=link):
                plan = self.declared('wiki/stage.md', page + head.replace(re.search('[A-Z][a-z]+', link).group(0), link) + rows)
                self.assertEqual((plan['trace']['missing'], [note.split(':')[0] for note in plan['notes']]), ([], ['line 34']))
        plan = self.declared('wiki/stage.md', page + head + rows.replace('| Task 2 | nothing to change | none | |', '| Task 2 |'))  # S-161
        self.assertEqual((plan['trace']['missing'], plan['notes']), ([], ['line 37: a row needs 5 cells, starting and ending with |']))
        for name in ('Feed\u200bback', 'Feedback'):  # one shown as the other is read the same
            plan = self.declared('wiki/stage.md', page + head.replace('Feedback', name) + rows.replace('none', 'later'))
            self.assertEqual((len(plan['trace']['missing']), plan['notes']), (3, []))
        # S-164: an ID in the header is named, also in a quote or list item; in another table F-9 is nothing the reader looks for
        for first, later, where in (('', '', ''), ('> ', '> ', ' inside a quote'), ('- ', '  ', ' inside a list item')):
            for word, named in (('Feedback', 1), ('Fixed', 0)):
                with self.subTest(first=first, word=word):
                    table = (head.replace('| ID |', '| F-9 |').replace('Feedback', word) + rows).splitlines()
                    plan = self.declared('wiki/stage.md', page + first + ('\n' + later).join(table) + '\n')
                    self.assertEqual([note for note in plan['notes'] if 'F-9' in note], [
                        f'line 34: a F-9 row{where or " in the header of a table"}, which the reader does not read'] * named)
        # S-159: a table of tasks is read whatever heads its first column, also with a column of that name
        for first in ('**Task**', 'Task', '**任务**', '**ID**'):
            for word in ('Feedback', 'Note'):
                with self.subTest(first=first, word=word):
                    plan = self.declared('wiki/stage.md', f'| {first} | State | {word} |\n|---|---|---|\n| T-1 | proposed | later |\n')
                    self.assertEqual((plan['tasks'], plan['trace']['untraced']), (1, ['T-1']))
        # S-153: rows in a quote, list item or footnote are named, in a feedback table only
        none = [f'{name} has no feedback decision' for name in ('Task 1', 'Task 2', '任务 3')]
        table = (head + rows).splitlines()
        for first, later, where in (('> ', '> ', 'a quote'), ('- ', '  ', 'a list item'), ('[^1]: ', '    ', 'a footnote'),
                                    ('> - ', '>   ', 'a quote'), ('- text\n\n  ', '  ', 'a list item')):
            inside = first + ('\n' + later).join(table) + '\n'
            at = 36 + first.count('\n')
            with self.subTest(first=first):
                plan = self.declared('wiki/stage.md', page + inside)
                self.assertEqual(plan['notes'], [f'line {at + step}: a F-{step + 1} row inside {where}, which the reader does not read'
                                                 for step in range(3)])
                self.assertEqual(plan['trace']['missing'], none)
                for old, new in (('Feedback', 'Fixed'), ('F-', 'G-')):
                    self.assertEqual(self.declared('wiki/stage.md', page + inside.replace(old, new))['notes'], [])
                for name in ('**Feedback**', '[Feedback](a(b)c)'):
                    self.assertEqual(len(self.declared('wiki/stage.md', page + inside.replace('Feedback', name))['notes']), 3)
        # a table ends at a blank line, and the next one is judged by its own header
        two = '> ' + '\n> '.join([*table, '', *(line.replace('Feedback', 'Fixed') for line in table)]) + '\n'
        self.assertEqual(len(self.declared('wiki/stage.md', page + two)['notes']), 3)
        two = '> ' + '\n> '.join([*(line.replace('Feedback', 'Fixed') for line in table), '', *table]) + '\n'
        self.assertEqual(len(self.declared('wiki/stage.md', page + two)['notes']), 3)
        # S-154: a row whose ID is unread stands for a decision only where it may be F-n
        for name, notes, maybe in (('**C-1**', 0, 0), ('**意见1**', 0, 0), ('**T-1**', 1, 0), ('*F-9*', 1, 1), ('F&#45;9', 1, 1),
                                   ('[F-9](a(b)c)', 1, 1)):  # S-158
            for task, missing in (('Task 2', none[1:2]), ('**all**', none[1:2])):
                with self.subTest(name=name, task=task):
                    other = f'\n| ID | Task | Feedback |\n|---|---|---|\n| {name} | {task} | rename the helper |\n'
                    plan = self.declared('wiki/stage.md', page + head + rows.replace('Task 2', 'Task 1') + other)
                    self.assertEqual(plan['trace']['missing'], [] if maybe else missing)
                    self.assertEqual(bool(plan['notes']), bool(notes))
        # rows numbered F-1 in a table of something else are not named
        for other in (bare, head + '| F\u200b-1 | Task 1 | nothing to change | none | |\n'):
            plan = self.declared('wiki/stage.md', page + other.replace('Feedback', 'Fixed'))
            self.assertEqual(plan['notes'], [])

    def test_labels_in_each_task_section_are_read(self):
        plan = self.declared('wiki/stage-3.md', TRACED_PLAN)
        # a label needs its colon; a label in a comment, HTML or a fence is not read; a deeper heading stays in the
        # task, a heading of the task's level or above ends it, and Task 3rd is no task, only named
        self.assertEqual(plan['tasks'], 4)
        self.assertEqual(plan['trace'], {'traced': 3, 'untraced': ['Task 4'], 'missing': [
            'Task 2 has no first check', 'Task 2 names a scenario this plan lacks: S-9',
            '任务 3 is in source without where its first check failed and passed',
            'Task 1 has no feedback decision', '任务 3 has no feedback decision']})
        self.assertEqual(plan['notes'], ['line 42: a task label inside a comment, which the reader does not read',
                                         'line 46: a task label inside HTML, which the reader does not read',
                                         'line 59: a task heading whose number goes on with a letter, digit or _, '
                                         'which the reader does not read; ' + reader.PLAN_STOPPED])

    def test_tables_in_comments_html_and_code_are_not_read(self):
        # a row left in a comment or HTML is named, as it may be a task set aside; one in code is an example
        table = '| ID | Outcome | State |\n|---|---|---|\n| T-1 | Example | proposed |\n'
        for hidden, notes in (('<!--\n' + table + '-->\n', ['line 6: a T-1 row inside a comment, which the reader does not read']),
                              ('<div>\n' + table + '</div>\n', ['line 6: a T-1 row inside HTML, which the reader does not read']),
                              ('~~~\n' + table + '~~~\n', []), ('```\n' + table + '```\n', [])):
            with self.subTest(hidden=hidden):
                plan = self.declared('wiki/stage.md', '# Stage\n\n' + hidden)
                self.assertEqual((plan['tasks'], plan['notes']), (0, notes))

    def test_notes_follow_the_row_id_however_it_is_written(self):
        for written in ('`T-1`', '[T-1](#t-1)'):
            with self.subTest(written=written):
                page = ('# Stage\n\n| ID | Outcome | Scenarios | First check | Stage and gate |\n|---|---|---|---|---|\n'
                        f'| {written} | Reader | *S-1* | *test_reads* | *next stage; gate: tests* |\n')
                plan = self.declared('wiki/stage.md', page)
                self.assertEqual(plan['notes'], ['line 5: an * (emphasis)'] * 3)  # one per unread cell
                self.assertEqual(plan['trace'], {'traced': 1, 'untraced': [], 'missing': []})

    def test_an_underlined_heading_ends_or_opens_a_task(self):
        page = ('# Stage\n\n### Task 1: Reader\n\n**Scenarios:** S-1\n\nReview notes\n------------\n\n'
                '**First check:** `test_after_the_heading`\n\nTask 2: Writer\n============\n\n'
                '**Stage and gate:** next stage; gate: tests\n\n**Scenarios:** S-1\n------------------\n\n**First check:** `test_writes`\n\n'
                '### Task 3: Report\n\n- [ ] **Step 1: Write the failing test**\n---\n\nText before code\n```\nx\n```\n---\n\n'
                '**Scenarios:** S-1\n')
        plan = self.declared('wiki/stage.md', page)
        # Task 1 ends at the underlined level 2 heading; Task 2 is itself underlined (level 1, so a level 2 heading
        # stays inside it); a label underlined is a heading,
        # and so is every line of the paragraph above the underline; dashes after a list item or code are a break
        self.assertEqual(plan['tasks'], 3)
        self.assertEqual(plan['trace']['missing'], [
            'Task 1 has no first check', 'Task 1 has no stage and gate', 'Task 1 names a scenario this plan lacks: S-1',
            'Task 2 has no scenarios',
            'Task 3 has no first check', 'Task 3 has no stage and gate', 'Task 3 names a scenario this plan lacks: S-1'])

    def test_a_break_or_a_list_item_is_not_part_of_a_heading_title(self):
        for page, tasks in (('---\nTask 1: Reader\n==============\n\n**Scenarios:** S-1\n', ['Task 1']),
                            ('* * *\nTask 1: Reader\n--------------\n\n**Scenarios:** S-1\n', ['Task 1']),
                            ('# Rulings\n\n- Notes\n  Task 1: decision\n  ----------------\n\n- [ ] Follow up\n', []),
                            ('# Rulings\n\n- Notes\n\n  Task 1: decision\n  ----------------\n', []),
                            ('# Plan\n\n- Notes\n\nTask 1: decision\n----------------\n', ['Task 1']),
                            ('# Plan\n\n- Task 1: Reader\n  --------------\n', [])):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([name for name, _, _ in headed], tasks)

    def test_a_list_item_holds_lines_indented_to_its_content(self):
        for page, tasks in (('-   Work\n\n  ### Task 1\n', ['Task 1']), ('-   Work\n\n    ### Task 1\n', []),
                            ('- Work\n\n  ### Task 1\n', []), ('-     code\n\n  ### Task 1\n', [])):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([name for name, _, _ in headed], tasks)

    def test_a_fence_needs_an_info_string_without_backticks(self):
        for page, row in (('### Task 1\n\n``` a`b`\n\n**First check:** `c`\n', {'first check': 'c'}),
                          ('### Task 1\n\n``` ab\n\n**First check:** `c`\n', {}),
                          ('### Task 1\n\n~~~ a`b`\n\n**First check:** `c`\n', {})):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([r for _, r, _ in headed], [row])

    def test_a_requirement_label_is_left_to_the_tables(self):
        headed, notes, _ = reader.plan_task_sections('### Task 1\n\n**Requirement:** *R-1*\n\n**需求:** R-2\n')
        self.assertEqual(([r for _, r, _ in headed], notes), ([{}], []))

    def test_inline_html_across_lines_hides_what_it_holds(self):
        """Review round 11: a comment or tag that a paragraph opens on one line and closes on a later one hides the
        lines in between, as GitHub does; a label there is named, not read."""
        left_open = 'inside a paragraph after a code span, link or tag left open, which the reader does not read'
        for page, row, notes in (
                ('### Task 1\n\nparagraph <!--\n**First check:** `test_hidden`\n-->\n', {},
                 ['line 4: a task label ' + left_open]),
                ('### Task 1\n\ntext <span title="a\n**First check:** `x`\n">y</span>\n', {},
                 ['line 4: a task label ' + left_open]),
                ('### Task 1\n\ntext <!-- x -->\n**First check:** `a`\n', {'first check': 'a'}, []),
                ('### Task 1\n\ntext <!--\n**First check:** `a`\n', {'first check': 'a'}, []),
                ('### Task 1\n\n`<!--` text\n**First check:** `a`\n-->\n', {'first check': 'a'}, [])):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                plan = self.declared('wiki/stage.md', page)
                self.assertEqual(([r for _, r, _ in headed], plan['notes']), ([row], notes))

    def test_a_reference_definition_is_not_part_of_a_heading_title(self):
        for page, tasks in (('[x]: /url\nTask 1: Reader\n=====\n', ['Task 1']),
                            ('[x]: /url "title"\n[y]: <a b>\nTask 1: Reader\n-----\n', ['Task 1']),
                            ('[x]: /url\n=====\n\n### Task 2\n', ['Task 2'])):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([name for name, _, _ in headed], tasks)

    def test_a_task_heading_written_with_formatting_is_named_and_stops_reading(self):
        formatted = 'line {}: a task heading written with formatting, which the reader does not read' + STOP
        for page, read, notes in (
                ('### `Task 1`: Reader\n\n**First check:** `a`\n', [], [formatted.format(1)]),
                ('### **Task 1**: Reader\n\n**First check:** `a`\n', [], [formatted.format(1)]),
                ('### [Task 1](#t): Reader\n', [], [formatted.format(1)]),
                ('### Task 1\n\n#### **Task 2**\n\n**First check:** `a`\n\n### Task 3\n\n**First check:** `b`\n',
                 [('Task 1', {}), ('Task 3', {'first check': 'b'})], [formatted.format(3)]),
                ('- ### **Task 1**\n\n  - [ ] x\n', [],
                 ['line 1: a task heading inside a list item, which the reader does not read' + STOP])):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                plan = self.declared('wiki/stage.md', page)
                self.assertEqual(([(n, r) for n, r, _ in headed], plan['notes']), (read, notes))

    def test_a_task_id_written_with_formatting_is_named(self):
        outside = (' row in a table outside the plan subset, which the trace leaves out; a plan table starts and ends '
                   'each row, its header and divider included, with |')
        plan = self.declared('wiki/stage.md', '# Stage\n\n| ID | Outcome |\n|---|---|\n| **T-1** | Reader |\n')
        self.assertEqual(plan['tasks'], 0)
        self.assertEqual([note.split(':')[0] for note in plan['notes']], ['line 5'])
        plan = self.declared('wiki/stage.md', '# Stage\n\nID | Outcome\n---|---\n**T-1** | Reader\n')
        self.assertEqual((plan['tasks'], plan['notes']), (0, ['line 5: a T-1' + outside]))

    def test_a_step_in_a_fence_inside_a_list_item_is_an_example(self):
        for page, stepped in (('### Task 1\n\n- ```\n  - [ ] example\n  ```\n', 0),
                              ('### Task 1\n\n- Write\n\n  ```\n  - [ ] example\n  ```\n\n  - [ ] real\n', 1),
                              ('### Task 1\n\n- ~~~\n  ### Task 2\n  ~~~\n', 0)):
            with self.subTest(page=page):
                headed, _, found = reader.plan_task_sections(page)
                self.assertEqual(([n for n, _, _ in headed], found), (['Task 1'], stepped))
                self.assertEqual(self.declared('wiki/stage.md', page)['notes'], [])

    def test_review_round_12_cases_are_read_or_named(self):
        """A multi-line or invalid reference definition, character references, raw HTML headings and rows, and fences
        nested in two blocks."""
        formatted = 'line 1: a task heading written with formatting, which the reader does not read' + STOP
        outside = (' row in a table outside the plan subset, which the trace leaves out; a plan table starts and ends '
                   'each row, its header and divider included, with |')
        for page, tasks, notes in (
                ('[x]: /url\n  "title"\nTask 1: Reader\n=====\n', ['Task 1'], []),
                ('[x]:\n/url\nTask 1: Reader\n=====\n', ['Task 1'], []),
                ('[x]: /a(b\nTask 1: Reader\n=====\n', ['Task 1'], []),  # GitHub takes it as a definition
                ('[x]: /a)b\nTask 1: Reader\n=====\n', [], [formatted]),  # no definition, though it starts like one
                ('[x]: /a(b)c\nTask 1: Reader\n=====\n', ['Task 1'], []),
                ('### Task &#49;: Reader\n', [], [formatted]),
                ('# S\n\nID | Outcome\n---|---\nT&#45;1 | Reader\n', [], ['line 5: a T-1' + outside]),
                ('<h3>Task 1: Reader</h3>\n', [],
                 ['line 1: a task heading inside HTML, which the reader does not read' + STOP]),
                ('<table>\n<tr><td>T-1</td><td>Reader</td></tr>\n</table>\n', [],
                 ['line 2: a T-1 row inside HTML, which the reader does not read']),
                ('### Task 1\n\n> > ```\n> > ### Task 2\n> > ```\n\n**First check:** `test_outer`\n', ['Task 1'], [])):
            with self.subTest(page=page):
                plan = self.declared('wiki/stage.md', page)
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual(([n for n, _, _ in headed], plan['notes']), (tasks, notes))
        headed, _, _ = reader.plan_task_sections('### Task 1\n\n> > ```\n> > ### Task 2\n> > ```\n\n**First check:** `a`\n')
        self.assertEqual([r for _, r, _ in headed], [{'first check': 'a'}])
        headed, _, stepped = reader.plan_task_sections('### Task 1\n\n- a\n  - ```\n    - [ ] x\n    ```\n')
        self.assertEqual(stepped, 0)
        plan = self.declared('wiki/stage.md', '# S\n\n| ID | Outcome |\n|---|---|\n| T&#45;1 | Reader |\n')
        self.assertEqual((plan['tasks'], [note.split(':')[0] for note in plan['notes']]), (0, ['line 5']))

    def test_review_round_13_cases_are_read_or_named(self):
        """HTML headings and cells over lines, a comment holding >, quotes and list items nested in turn around a
        fence, and a line shaped like a fence that is not one."""
        html = 'inside HTML, which the reader does not read'
        for page, tasks, notes in (
                ('<h3\n>Task 1</h3>\n', [], ['line 2: a task heading ' + html + STOP]),
                ('<table>\n<tr><td>\nT-1\n</td><td>Reader</td></tr>\n</table>\n', [], ['line 3: a T-1 row ' + html]),
                ('### <!-- a > b -->Task 1\n', [],
                 ['line 1: a task heading written with formatting, which the reader does not read' + STOP]),
                ('Task 1\n``` a`b`\n=====\n', ['Task 1'], [])):
            with self.subTest(page=page):
                plan = self.declared('wiki/stage.md', page)
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual(([n for n, _, _ in headed], plan['notes']), (tasks, notes))
        self.assertEqual(reader.plan_first_id('| <!-- a > b -->T-1 | Reader |'), 'T-1')
        # as GitHub renders them: HTML in a quote, a title over lines, and a heading left unclosed before a label
        for page, row, noted in (
                ('### Task 1\n\n> <h3>Task 2</h3>\n\n**First check:** `a`\n', {}, 'line 3: a task heading inside a quote'),
                ('### Task 1\n\n> <table><tr><td>T-1</td></tr></table>\n\n**First check:** `a`\n', {'first check': 'a'},
                 'line 3: a T-1 row inside a quote'),
                ('### Task 1\n\n<h3>\nTask 2\n</h3>\n\n**First check:** `a`\n', {}, 'line 4: a task heading inside HTML'),
                ('### Task 1\n\n<h3>Task 2\n\n**First check:** `a`\n', {}, 'line 3: a task heading inside HTML')):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([r for _, r, _ in headed], [row])
                self.assertTrue(any(n.startswith(noted) for n in self.declared('wiki/stage.md', page)['notes']))
        headed, _, _ = reader.plan_task_sections('### Task 1\n\n> - > ```\n>   > ### Task 2\n>   > ```\n\n'
                                              '**First check:** `a`\n')
        self.assertEqual([r for _, r, _ in headed], [{'first check': 'a'}])

    def test_review_round_14_cases_are_read_or_named(self):
        """As GitHub renders them: an item that cannot interrupt a quoted paragraph opens no fence; HTML over lines in
        a quote or list item; a heading tag split and left unclosed; an opening fence of more than 255 backticks."""
        for page, tasks, noted in (
                ('### Task 1\n\n> note\n> 2. ```\n>    ### Task 2\n', ['Task 1'], 'line 5: a task heading inside a quote'),
                ('> <table><tr><td>\n> T-1\n> </td></tr></table>\n', [], 'line 2: a T-1 row inside a quote'),
                ('- <h3\n  >Task 2</h3>\n', [], 'line 2: a task heading inside a list item'),
                ('### Task 1\n\n<h3\n>Task 2\n\n**First check:** `w`\n', ['Task 1'], 'line 4: a task heading inside HTML'),
                ('`' * 256 + '\nx\n' + '`' * 255 + '\n\n### Task 1\n', ['Task 1'], None)):
            with self.subTest(page=page[:40]):
                headed, _, _ = reader.plan_task_sections(page)
                notes = self.declared('wiki/stage.md', page)['notes']
                self.assertEqual([n for n, _, _ in headed], tasks)
                self.assertTrue(any(n.startswith(noted) for n in notes) if noted else not notes, notes)
        headed, _, _ = reader.plan_task_sections('### Task 1\n\n<h3\n>Task 2\n\n**First check:** `w`\n')
        self.assertEqual([r for _, r, _ in headed], [{}])
        # as GitHub renders them: a cell with no row tag; HTML in a quote ends at a blank line or its end, a fence
        # after it is a fence, a comment shows nothing, and quotes nested around HTML lose their markers
        for page, noted in (
                ('<table><td>T-1</td><td>r</td></table>\n', ['line 1: a T-1 row inside HTML']),
                ('> <h3>\n>\n> Task 1: x\n', ['line 1: a heading inside a quote']),
                ('- <!--\n  x -->\n  ```\n  ### Task 2\n  ```\n', []),
                ('> <div>\n>\n> ```\n> ### Task 2\n> ```\n', []),
                ('> <!--\n> <h3>Task 1</h3>\n> -->\n', []),
                ('> > <table><tr><td>\n> > T-1\n> > </td></tr></table>\n', ['line 2: a T-1 row inside a quote'])):
            with self.subTest(page=page):
                notes = self.declared('wiki/stage.md', page)['notes']
                self.assertEqual([n.split(',')[0] for n in notes], noted)
        # as GitHub renders them: a second heading tag in one HTML block, and an item holding HTML continues nothing
        page = '<h3\n>Task 1: a\n<h3\n>Task 2: b</h3>\n'
        self.assertEqual([n for n in self.declared('wiki/stage.md', page)['notes'] if n.startswith('line 4')],
                         ['line 4: a task heading inside HTML, which the reader does not read' + STOP])
        headed, _, _ = reader.plan_task_sections('- <h3\n  >Task 1: a</h3>\nTask 2: b\n=====\n')
        self.assertEqual([n for n, _, _ in headed], ['Task 2'])
        headed, _, _ = reader.plan_task_sections('### Task 1\n\n- <div>\n  ```\n  ### Task 2\n')
        self.assertEqual(reader.plan_native('- <div>\n  ```\n  ### Task 2\n')['unread'][-1][:2], (3, 'a task heading'))

    def test_review_round_15_cases_are_read_or_named(self):
        """As GitHub renders them: an item that cannot interrupt a paragraph in a nested quote opens no fence; a comment
        in a quote or list item runs over blank lines to -->; a comment may stand between a row tag and its cell."""
        label = '\n\n**First check:** `a`\n'
        for page, noted in (
                ('### Task 1\n\n> > note\n> > 2. ```\n> >    ### Task 2' + label, 'line 5: a task heading inside a quote'),
                ('### Task 1\n\n> <!--\n>\n> ```\n> -->\n> ### Task 2' + label, 'line 7: a task heading inside a quote'),
                ('### Task 1\n\n- <!--\n\n  ```\n  -->\n  ### Task 2' + label, 'line 7: a task heading inside a list item'),
                ('<table>\n<tr><!-- note --><td>\nT-1\n</td><td>r</td></tr>\n</table>\n', 'line 3: a T-1 row inside HTML')):
            with self.subTest(page=page):
                notes = self.declared('wiki/stage.md', page)['notes']
                self.assertTrue(any(n.startswith(noted) for n in notes), notes)
                if 'Task 1' in page:
                    headed, _, _ = reader.plan_task_sections(page)
                    self.assertEqual([r for _, r, _ in headed], [{}])
        # a heading in indented code is not shown, so it stops nothing; HTML in a comment over a blank line is not shown
        headed, _, _ = reader.plan_task_sections('### Task 1\n\n    ### Task 2\n\n**First check:** `a`\n')
        self.assertEqual([r for _, r, _ in headed], [{'first check': 'a'}])
        self.assertEqual(self.declared('wiki/stage.md', '> <!--\n>\n> <h3>Task 1</h3>\n> -->\n')['notes'], [])

    def test_review_round_16_cases_are_read_or_named(self):
        """As GitHub renders them: a no-break space does not make a line blank; a heading tag inside a paragraph is named
        and stops reading; an ID in HTML is named on its line even where end tags are left out; a checkbox in a
        comment is no step. HTML is not parsed further: a heading tag in an attribute also stops reading."""
        html = 'inside HTML, which the reader does not read'
        for page, tasks, noted in (
                ('<div>\n\u00a0\n### Task 2\n</div>\n', [], ['line 3: a task heading ' + html]),
                ('### Task 1\n\nText <h3>Task 2</h3>\n\n**First check:** `a`\n', ['Task 1'],
                 ['line 3: a task heading ' + html + STOP]),
                ('<table>\n<tr><td>\nT-1\n</table>\n', [], ['line 3: a T-1 row ' + html]),
                ('### Task 1\n\n<div title="<h3>Task 2</h3>">\n</div>\n\n**First check:** `a`\n', ['Task 1'],
                 ['line 3: a task heading ' + html + STOP])):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual(([n for n, _, _ in headed], self.declared('wiki/stage.md', page)['notes']), (tasks, noted))
                self.assertEqual([r for _, r, _ in headed], [{}] * len(tasks))
        self.assertEqual(reader.plan_task_sections('### Task 1\n\n- <!--\n  - [ ] example\n  -->\n')[2], 0)
        # a later line of quoted HTML loses the quote marker, not the > that closes a tag; an ID in a tag is not shown
        for page in ('> <h3\n> >Task 1</h3>\n', '> > <h3\n> > >Task 1</h3>\n'):
            self.assertEqual(reader.plan_native(page)['unread'], [(2, 'a task heading', 'a quote')])
        self.assertEqual(self.declared('wiki/stage.md', '<div title="T-1">\n</div>\n')['notes'], [])
        # a heading tag in a table row, or in a line continuing a list item lazily, also stops reading
        for page, line in (('ID | Outcome\n---|---\nText <h3>Task 2</h3>\n', 3), ('- a\n\n\tb\nText <h3>Task 2</h3>\n', 4)):
            with self.subTest(page=page):
                notes = self.declared('wiki/stage.md', '### Task 1\n\n' + page + '\n**First check:** `a`\n')['notes']
                self.assertIn(f'line {line + 2}: a task heading ' + html + STOP, notes)
        # a heading tag in a code span is code
        headed, _, _ = reader.plan_task_sections('### Task 1\n\nText `<h3>` here\n**First check:** `a`\n')
        self.assertEqual([r for _, r, _ in headed], [{'first check': 'a'}])

    def test_review_round_17_cases_are_read_or_named(self):
        """As GitHub renders them: an ID in HTML written with a character reference or a tag inside it is named; a stop
        on a heading's own line stops reading after it; a checkbox in indented code inside an item is no step."""
        for page in ('<table>\n<tr><td>T&#45;1</td><td>r</td></tr>\n</table>\n',
                     '<table>\n<tr><td>T-<em>1</em></td><td>r</td></tr>\n</table>\n',
                     '<table>\n<tr><td>a</td><td>T-1</td></tr>\n</table>\n'):
            with self.subTest(page=page):
                self.assertEqual(self.declared('wiki/stage.md', page)['notes'],
                                 ['line 2: a T-1 row inside HTML, which the reader does not read'])
        for page in ('Task 1 <span title="<h3>Task 2</h3>">x</span>\n======\n\n**First check:** `a`\n',
                     '### Task 1 <span title="<h3>Task 2</h3>">x</span>\n\n**First check:** `a`\n'):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([r for _, r, _ in headed], [{}])
        self.assertEqual(reader.plan_task_sections('### Task 1\n\n- first\n\n      - [ ] code example\n')[2], 0)
        self.assertEqual(reader.plan_task_sections('### Task 1\n\n- first\n\n  - [ ] a step\n')[2], 1)

    def test_review_round_18_cases_are_read_or_named(self):
        """As GitHub renders them: a form feed or vertical tab after <pre opens raw HTML; an ID whose inline tag runs
        over lines is named; a checkbox nested in items is a step, counted from the deepest item's content."""
        for space in ('\f', '\v'):
            with self.subTest(space=repr(space)):
                page = f'<pre{space}>\n\n### Task 1\n\n**First check:** `a`\n</pre>\n'
                self.assertEqual(self.declared('wiki/stage.md', page)['tasks'], 0)
        self.assertEqual(self.declared('wiki/stage.md', '<table>\n<tr><td>T-<em\n>1</em></td><td>r</td></tr>\n</table>\n')
                         ['notes'], ['line 2: a T-1 row inside HTML, which the reader does not read'])
        # HTML in a quote holds no paragraph, so the next line is no lazy continuation: it is read by its own blocks,
        # though on GitHub the <div> left open wraps it
        self.assertEqual(reader.plan_task_sections('### Task 1\n\n> <div>\n**First check:** `a`\n')[0],
                         [('Task 1', {'first check': 'a'}, '')])
        nested = '### Task 1\n\n- first\n  - second\n    - third\n      - [ ] Write the test\n'
        self.assertEqual(reader.plan_task_sections(nested)[2], 1)
        self.assertEqual(reader.plan_task_sections('### Task 1\n\n- first\n  - second\n\n          - [ ] code\n')[2], 0)
        self.assertEqual(reader.plan_task_sections('### Task 1\n\n- first\n  - second\n\n  text\n\n      - [ ] code\n')[2], 0)

    def test_review_round_19_cases_are_read_or_named(self):
        """As GitHub renders them: a > inside a quoted attribute or a comment does not end a tag, so the text after
        it shows; a link title over lines shows no label; a checkbox in an item nested on the same line is a step."""
        headed, _, _ = reader.plan_task_sections('### <span title=">">Task 1</span>\n')
        self.assertEqual(self.declared('wiki/stage.md', '### <span title=">">Task 1</span>\n')['notes'],
                         ['line 1: a task heading written with formatting, which the reader does not read' + STOP])
        page = '| ID | Outcome |\n|---|---|\n| T-<span title=">">1</span> | r |\n'
        self.assertTrue(any(n.startswith('line 3: ') for n in self.declared('wiki/stage.md', page)['notes']))
        # a comment over lines, a > inside it, is skipped whole
        self.assertEqual(reader.plan_native('<table><tr><td>T-<!--\n> x\n-->1</td></tr></table>\n')['unread'],
                         [(1, 'a T-1 row', 'HTML')])
        self.assertEqual(self.declared('wiki/stage.md', '<table>\n<tr><td>T-<!-- a > b -->1</td></tr>\n</table>\n')
                         ['notes'], ['line 2: a T-1 row inside HTML, which the reader does not read'])
        page = '### Task 1\n\n[x](https://example.com "a\n**First check:** hidden\nb")\n'
        self.assertEqual(reader.plan_task_sections(page)[0], [('Task 1', {}, '')])
        self.assertIn('line 4: a task label inside a paragraph after a code span, link or tag left open, which the reader does not read',
                      self.declared('wiki/stage.md', page)['notes'])
        self.assertEqual(reader.plan_task_sections('### Task 1\n\n- - [ ] Step 1\n')[2], 1)

    def test_review_round_20_cases_are_read_or_named(self):
        """As GitHub renders them: a label line inside a link's destination or title, also one with parentheses or
        escaped quotes, or inside an image description, is hidden and named; link text is named too, the reader not
        telling it from an image's; a row written without pipes in a quote or list item is named."""
        for page in ('[x](/a(b) "a\n**First check:** hidden\nb")\n',
                     '[x](/a "a \\" q\n**First check:** hidden\nb")\n',
                     '[x](/a "a ) q\n**First check:** hidden\nb")\n',
                     '![example\n**First check:** hidden\nend](picture.png)\n',
                     '[x\n**First check:** shown\n](u)\n'):
            with self.subTest(page=page):
                page = '### Task 1\n\n' + page
                self.assertEqual(reader.plan_task_sections(page)[0], [('Task 1', {}, '')])
                self.assertIn('line 4: a task label inside a paragraph after a code span, link or tag left open, which the reader does not read',
                              self.declared('wiki/stage.md', page)['notes'])
        # a [ never closed is text, so the label after it is read
        self.assertEqual(reader.plan_task_sections('### Task 1\n\nsee [draft\n**First check:** a\n')[0],
                         [('Task 1', {'first check': 'a'}, '')])
        # a table in a quote or list item is no paragraph: a line without the marker after it is not lazy
        for page in ('> | ID | Outcome |\n> |---|---|\n> T-1\nTask 2: t\n=====\n',
                     '- | ID | Outcome |\n  |---|---|\n  T-1\nTask 2: t\n=====\n'):
            with self.subTest(page=page):
                self.assertEqual([n for n, _, _ in reader.plan_task_sections(page)[0]], ['Task 2'])
        # a delimiter row of another width keeps the paragraph, which the next line continues lazily
        self.assertEqual(reader.plan_task_sections('> a | b\n> |---|\nTask 2: t\n=====\n')[0], [])
        for page, where in (('> | ID | Outcome |\n> |---|---|\n> T-1\n', 'a quote'),
                            ('- | ID | Outcome |\n  |---|---|\n  T-1\n', 'a list item')):
            with self.subTest(page=page):
                self.assertIn(f'line 3: a T-1 row inside {where}, which the reader does not read',
                              self.declared('wiki/stage.md', page)['notes'])

    def test_review_round_21_cases_are_read_or_named(self):
        """As GitHub renders them: a ] inside a code span or a tag closes no image description; a list item or quote
        starting inside a table in a quote ends the table, and the next line continues it lazily; a link written
        with parentheses in its destination or title shows its text."""
        for page in ('![a `]`\n**First check:** hidden\nend](p.png)\n', '![a <b title="]">\n**First check:** hidden\nend](p.png)\n'):
            with self.subTest(page=page):
                self.assertEqual(reader.plan_task_sections('### Task 1\n\n' + page)[0], [('Task 1', {}, '')])
        for page in ('> | ID | Outcome |\n> |---|---|\n> - child\n**First check:** hidden\n',
                     '> | ID | Outcome |\n> |---|---|\n> > child\n**First check:** hidden\n'):
            with self.subTest(page=page):
                self.assertEqual(reader.plan_task_sections('### Task 1\n\n' + page)[0], [('Task 1', {}, '')])
        page = '### Task 1\n\n#### [Task 2](/a "a(b)")\n\n**First check:** hidden\n'
        self.assertEqual(self.declared('wiki/stage.md', page)['notes'],
                         ['line 3: a task heading written with formatting, which the reader does not read' + STOP])
        self.assertEqual(reader.plan_task_sections(page)[0], [('Task 1', {}, '')])
        page = '| ID | Outcome |\n|---|---|\n| [T-1](/a(b)) | Reader |\n'
        self.assertEqual(self.declared('wiki/stage.md', page)['notes'],
                         ['line 3: a bracket that is not part of a link [text](path)'])  # the row's line is named
        self.assertEqual(reader.plan_shown_text('[a](/x) and [b][r] and ![c](i.png) and [d] and \\[e](f)'),
                         'a and b and  and d and [e](f)')
        # an image's description is no heading text: the setext heading after it shows Task 2
        page = '![a `]`\n**First check:** hidden\nend](p.png)\nTask 2: t\n--------\n'
        self.assertEqual(self.declared('wiki/stage.md', page)['notes'],
                         ['line 1: a task heading written with formatting, which the reader does not read' + STOP,
                          'line 2: a task label inside a paragraph after a code span, link or tag left open, which the reader does not read'])

    def test_review_round_22_cases_are_read_or_named(self):
        """Only a code span, link, bracket, tag or comment in a plain form that closes on its own line is followed.
        After any other that opens, the later lines of the paragraph are named, not read, whatever GitHub makes of
        them; a heading or ID written with one is named too."""
        left_open = 'inside a paragraph after a code span, link or tag left open, which the reader does not read'
        for page in ('[x](<a)b> "title\n**First check:** hidden\nend")\n', '[x](/a "`title")\n**First check:** visible\n`\n',
                     'a `b\n**First check:** hidden\nc`\n',
                     '[a [b](c)](d)\n**First check:** visible\n', 'a <b title="\n**First check:** hidden\n">\n',
                     'a <!-- b\n**First check:** hidden\n-->\n', 'a ``b`\n**First check:** visible\n',
                     # a bare address takes the backtick after it, so the next one opens a code span
                     'https://a.b`c`\n**First check:** hidden\nd`\n', '[www.a.b/`c`](d)\n**First check:** visible\n',
                     '[x](/a`b)\n**First check:** visible\n`\n',
                     'a <?>\n**First check:** hidden\n?>\n'):  # <? runs to the next ?>
            with self.subTest(page=page):
                page = '### Task 1\n\n' + page
                self.assertEqual(reader.plan_task_sections(page)[0], [('Task 1', {}, '')])
                self.assertIn('line 4: a task label ' + left_open, self.declared('wiki/stage.md', page)['notes'])
        for above in ('`a`', '``a`b``', '[a](b)', '[`a`](b "c (d)")', '![a](b)', '[a]', '[a][b]', '<b>a</b>', 'a < b',
                      '<https://example.com>', '<!-- ` [ -->', '\\` \\[ \\<b', '`[`', '`a\\`', '`https://a.b`', 'https://a.b/c `d`'):
            with self.subTest(above=above):
                page = f'### Task 1\n\ntext {above} text\n**First check:** shown\n'
                self.assertEqual(reader.plan_task_sections(page)[0], [('Task 1', {'first check': 'shown'}, '')])
                self.assertEqual(self.declared('wiki/stage.md', page)['notes'], [])
        for title in ('[Task 2](<a)b> "title")', '[Ta](<a)b>)sk 2', '[`a](b)` Task 2'):
            with self.subTest(title=title):
                page = f'### Task 1\n\n#### {title}\n\n**First check:** later\n'
                self.assertEqual(self.declared('wiki/stage.md', page)['notes'],
                                 ['line 3: a task heading written with formatting, which the reader does not read' + STOP])
                self.assertEqual(reader.plan_task_sections(page)[0], [('Task 1', {}, '')])
        self.assertEqual(self.declared('wiki/stage.md', '### A [b [c]]\n')['notes'], [])  # no digit, so no task
        for cell, shown in (('[T-1](<a)b>)', 'T-1'), ('[T](<a)b>)-1', 'T-n'), ('[T-](<a)b>)1', 'T-n'), ('[The](<a)b>)-1', None)):
            with self.subTest(cell=cell):
                self.assertEqual(reader.plan_first_id(f'| {cell} | r |'), shown)
        # the line that leaves the form open is itself read, and says why its value is not
        notes = self.declared('wiki/stage.md', '### Task 1\n\n**First check:** a `b\nc`\n')['notes']
        self.assertEqual([note[:40] for note in notes], ['line 3: Task 1 First check is not read: '])
        # a blank line in a quote ends what was left open, so the code span after it is code
        self.assertEqual(self.declared('wiki/stage.md', '> `a\n>\n> `<h3>` b\n')['notes'], [])
        # a heading tag after a backtick left open is not taken for code; also in a quote, over lines
        for page, line in (('[x](/a "`t")\n<h3>Task 2</h3>\n`\n', 4), ('> `a\n> b` <h3>Task 2</h3> `\n', 4)):
            with self.subTest(page=page):
                notes = self.declared('wiki/stage.md', '### Task 1\n\n' + page)['notes']
                self.assertIn(f'line {line}: a task heading inside HTML, which the reader does not read' + STOP, notes)

    def test_review_round_23_cases_are_read_or_named(self):
        """As GitHub renders them: a link reference definition's title may hold a backslash at a line's end, and its
        destination white space other than ASCII's. A label on a line of a definition, which GitHub hides, is named;
        so are the lines after a paragraph's start that looks like a definition and is none."""
        for title in ('"x\\\n**First check:** hidden\ny"', "'x\\\n**First check:** hidden\ny'", '(x\\\n**First check:** hidden\ny)'):
            with self.subTest(title=title):
                page = f'### Task 1\n\n[a]: /u {title}\n'
                self.assertEqual(reader.plan_task_sections(page)[0], [('Task 1', {}, '')])
                self.assertEqual(self.declared('wiki/stage.md', page)['notes'],
                                 ['line 4: a task label inside a link reference definition, which the reader does not read'])
        page = '### Task 1\n\n[a]: /u "`t"\n**First check:** shown\n`\n'  # the definition's backtick is not the paragraph's
        self.assertEqual(reader.plan_task_sections(page)[0], [('Task 1', {'first check': 'shown'}, '')])
        for start in ('[a]: /u\x7f\n', '[\u00a0]: /u\n', '[a]: /u\u00a0\n', '[a]: /u\u2003x\n', '[a\\\nb]: /u\n'):
            with self.subTest(start=start):
                self.assertEqual([n for n, _, _ in reader.plan_task_sections(start + 'Task 1: Reader\n=====\n')[0]], ['Task 1'])
        page = '### Task 1\n\n[a]: /u b\n**First check:** shown\n'
        self.assertEqual(self.declared('wiki/stage.md', page)['notes'],
                         ['line 4: a task label inside a paragraph after a code span, link or tag left open, which the '
                          'reader does not read'])

    def test_review_round_24_cases_are_read_or_named(self):
        """As GitHub renders them: a link reference definition's label holds at most 1000 bytes, each backslash
        counted; a numeric character reference in HTML needs no semicolon."""
        for label, tasks in (('a' * 1000, ['Task 2']), ('a' * 1001, []), ('\\!' * 500, ['Task 2']), ('\\!' * 501, []),
                             ('任' * 333, ['Task 2']), ('任' * 334, [])):
            with self.subTest(label=label[:2], size=len(label)):
                page = f'[{label}]: /u\nTask 2\n=====\n'
                self.assertEqual([name for name, _, _ in reader.plan_task_sections(page)[0]], tasks)
                self.assertEqual(len(self.declared('wiki/stage.md', page)['notes']), 0 if tasks else 1)
        for cell in ('T-&#49', 'T-&#x31', '&#84-1'):
            with self.subTest(cell=cell):
                page = f'<table>\n<tr><td>{cell}</td><td>Reader</td></tr>\n</table>\n'
                self.assertEqual(self.declared('wiki/stage.md', page)['notes'],
                                 ['line 2: a T-1 row inside HTML, which the reader does not read'])

    def test_review_round_25_cases_are_named(self):
        """As GitHub renders them: a task row in HTML inside a paragraph, heading or table row; a label in any other
        formatting, also over lines or after a line break; and a number without its semicolon in an HTML heading."""
        table = '<table><tr><td>T-1</td><td>Write</td></tr></table>'
        for page, line in ((f'Text {table}\n', 1), (f'# Head {table}\n', 1), (f'| a | b |\n|---|---|\n| {table} | x |\n', 3),
                           (f'> Text {table}\n', 1), ('Text <td>**T**-1</td>\n', 1)):
            with self.subTest(page=page):
                self.assertIn(f'line {line}: a T-1 row inside HTML, which the reader does not read',
                              self.declared('wiki/stage.md', page)['notes'])
        for text in ('See T-1 and <b>T-2</b>.', 'Text `<td>T-1</td>` end', 'First check: x', 'The *state* is set: x',
                     '**First** check, then: x', '`status: approved` on the files', '`a\n b` held; `fit_state` (`done`: no\n x `y',
                     'the last `status of\na file`: no'):
            with self.subTest(text=text):
                self.assertEqual(self.declared('wiki/stage.md', f'### Task 1\n\n{text}\n')['notes'], [])
        for label in ('**[First check:](#check)**', '***First check:***', '[**First check:**](#check)', '**First `check`:**',
                      '**First check**\\:', '**First check&#58;**', '<b>First check:</b>', '**<b>First check:</b>**',
                      '**~~First check:~~**', '****First check:****', '**First *check*:**', '**First\ncheck:**',
                      'w<br>**First check:**', '[**First check:**](a_(b))', '<b>**[First](a_(b)) check:**</b>', '`First check:`', '**First check:<br>**', '**阶段*和门*：**'):
            for start, where in (('', None), ('> ', 'a quote')):
                with self.subTest(label=label, where=where):
                    page = '### Task 1\n\n' + start + label.replace('\n', '\n' + start) + ' test_a\n'
                    plan = self.declared('wiki/stage.md', page)
                    self.assertEqual(plan['trace']['untraced'], ['Task 1'])
                    self.assertEqual(plan['notes'], [
                        'line 3: a task label inside a quote, which the reader does not read' if where else
                        'line 3: Task 1 has a label not written as **Label:** value, which is not read'])
        for page in ('<h3>Task &#49</h3>\n', 'Text <h3>Task &#49</h3>\n', '<h3>Task 1<br>Read</h3>\n'):
            with self.subTest(page=page):
                self.assertIn('line 1: a task heading inside HTML', self.declared('wiki/stage.md', page)['notes'][0])
        # a line break ends a word, so Ta<br>sk 1 shows no task heading
        for page in ('<h3>Ta<br>sk 1</h3>\n', '<h3>任<br>务 1</h3>\n'):
            with self.subTest(page=page):
                self.assertIn('line 1: a heading inside HTML', self.declared('wiki/stage.md', page)['notes'][0])

    def test_a_formatted_label_after_a_form_left_open_is_named(self):
        self.assertEqual(self.declared('wiki/stage.md', '### Task 1\n\nText [a\n***First check:*** x ]\n')['notes'], [
            'line 4: a task label inside a paragraph after a code span, link or tag left open, which the reader does '
            'not read'])

    def test_review_round_26_cases_are_named(self):
        """As GitHub renders them: an ID or Task N in code inside inline HTML, a heading underlined in a quote or list
        item whose title starts lines above, and a heading tag in a comment or attribute that ends no heading."""
        for cell in ('`T-1`', 'T-`1`', '**`T-1`**', '`` T-1 ``'):
            with self.subTest(cell=cell):
                self.assertEqual(self.declared('wiki/stage.md', f'Text <table><tr><td>{cell}</td><td>x</td></tr></table>\n')['notes'],
                                 ['line 1: a T-1 row inside HTML, which the reader does not read'])
        for text in ('Text `<h3>Task 1</h3>` end', 'Text `<td>T-1</td>` and <b>x</b>'):
            with self.subTest(text=text):
                self.assertEqual(self.declared('wiki/stage.md', text + '\n')['notes'], [])
        for page in ('<h3><!-- <h4> -->Task 1</h3>\n', '<h3><span title="<h4>">Task</span> 1</h3>\n',
                     "<h3><span title='</h3>'>Task 1</span></h3>\n", 'Text <h3>`Task 1`</h3>\n', 'Text <h3>Task `1`</h3>\n',
                     '> Task 1: Reader\n> continued title\n> ===\n', '- Task\n  1: Reader\n  ---\n',
                     '> text\n>\n> **Task\n> 1** x\n> ===\n'):
            with self.subTest(page=page):
                self.assertTrue(any('a task heading inside' in note for note in self.declared('wiki/stage.md', page)['notes']))
        for page in ('> Task 1 is done\n>\n> Reader\n> continued\n> ===\n', '> # Task 1\n> Reader\n> continued\n> ===\n'):
            with self.subTest(page=page):
                self.assertNotIn('line 4: a task heading', ' '.join(self.declared('wiki/stage.md', page)['notes']))

    def test_a_list_marker_after_a_table_ends_it(self):
        page = '| ID | Outcome |\n|---|---|\n| T-1 | r |\n2. | T-2 | r |\n| T-3 | r |\n'
        self.assertEqual(self.declared('wiki/stage.md', page)['trace']['untraced'], ['T-1'])

    def test_review_round_27_cases_are_read_as_github_shows_them(self):
        """As GitHub renders them: only ASCII letters make a tag name, and any white space and characters that take no
        room may stand in Task N and T-n."""
        for start in ('<pre>\n</\u017ftyle>\n\n', '<!\u017f\n', '<\u017ftyle>\n'):
            with self.subTest(start=start):
                found = self.declared('wiki/stage.md', start + '### Task 1\n\n**First check:** aa\n')
                self.assertEqual(found['tasks'], 0 if start.startswith('<pre') else 1)
        self.assertEqual(self.declared('wiki/stage.md', '### Ta\u017fk 1\n')['tasks'], 0)
        self.assertEqual(self.declared('wiki/stage.md', '### TASK 1\n\n### task 2\n')['trace']['untraced'], ['Task 1', 'Task 2'])
        for space in ('&nbsp;', '\u00a0', '\u3000', '&#8195;', '\u200b', '&#8203;', '&shy;', ' \u200b'):
            for page in (f'### Task{space}1\n', f'Task{space}1\n===\n', f'> ### Task{space}1\n', f'<h3>Task{space}1</h3>\n',
                         f'> Task{space}1: a\n> b\n> ===\n'):
                with self.subTest(page=page):
                    found = self.declared('wiki/stage.md', page)
                    self.assertEqual((found['tasks'], any('a task heading' in note for note in found['notes'])), (0, True))
        for mark in ('&shy;', '\u200b', '&#8203;'):
            for page in (f'| ID | Outcome |\n|---|---|\n| T{mark}-1 | r |\n', f'<table><tr><td>T{mark}-1</td></tr></table>\n'):
                with self.subTest(page=page):
                    found = self.declared('wiki/stage.md', page)
                    self.assertEqual((found['tasks'], len(found['notes'])), (0, 1))

    def test_review_round_28_labels_stay_with_their_task(self):
        """A heading deeper than a task the reader leaves out stays in that task, as GitHub's outline has it; one of
        its level or above ends it. A heading in code inside a quote or list item is none and stops nothing."""
        label = '**First check:** `test_inner`\n'
        for left_out in ('#### **Task 2**', '> #### Review', '- #### Review', '<h4>Review</h4>', 'Text <h4>Review</h4>',
                         '> Review\n> ---'):
            for deeper in ('##### Details', '###### Details'):
                with self.subTest(left_out=left_out, deeper=deeper):
                    headed, _, _ = reader.plan_task_sections(f'### Task 1\n\n{left_out}\n\n{deeper}\n\n{label}')
                    self.assertEqual(headed, [('Task 1', {}, '')])
        for left_out, after in (('#### **Task 2**', '#### Details'), ('> ##### Review', '#### Details'),
                                ('<h5>Review</h5>', '##### Details'), ('##### `Task 2`', '#### Details'),
                                ('> ##### Review\n> ---', '#### Details')):
            with self.subTest(left_out=left_out, after=after):
                headed, _, _ = reader.plan_task_sections(f'### Task 1\n\n{left_out}\n\n{after}\n\n{label}')
                self.assertEqual(headed, [('Task 1', {'first check': 'test_inner'}, '')])
        for left_out in ('> #### Review <h2>x</h2>', '<h3\n>Review</h3>'):  # the highest level; not known from the line
            headed, _, _ = reader.plan_task_sections(f'### Task 1\n\n{left_out}\n\n#### Details\n\n{label}')
            self.assertEqual(headed, [('Task 1', {}, '')])
        headed, _, _ = reader.plan_task_sections(f'# Task 1\n\n> Review\n> ---\n\n## Details\n\n{label}')
        self.assertEqual(headed, [('Task 1', {'first check': 'test_inner'}, '')])
        headed, _, _ = reader.plan_task_sections(f'### Task 1\n\n#### **Task 2**\n\n##### Task 3\n\n{label}\n##### Details\n\n**State:** done\n')
        self.assertEqual(headed, [('Task 1', {}, ''), ('Task 3', {'first check': 'test_inner'}, '')])
        for code in ('>     ### Example', '- text\n\n      ### Example', '>     <h3>Example</h3>', '-     ### Example', '-     <h3>Example</h3>',
                     '> | a |\n> |---|\n>     ### Example'):
            with self.subTest(code=code):
                headed, _, _ = reader.plan_task_sections(f'### Task 1\n\n{code}\n\nText\n\n{label}')
                self.assertEqual(headed, [('Task 1', {'first check': 'test_inner'}, '')])
        headed, _, _ = reader.plan_task_sections(f'### Task 1\n\n> text\n>     more\n> ===\n\n{label}')
        self.assertEqual(headed, [('Task 1', {}, '')])  # more text of the quoted paragraph, not code

    def test_review_round_37_a_heading_tag_in_code_gives_no_level(self):
        """As GitHub renders them: a heading tag in code, in a heading inside a quote or item, is text, so reading goes
        on at the next heading of the heading's own level; a backtick in an HTML block makes no code."""
        label = '**First check:** `test_read`\n'
        for left_out in ('> #### Review `<h1>`', '> #### [`<h1>` and](a.md) more', '- #### Review `<h1>x</h1>`',
                         '> Review `<h1>`\n> ---'):
            with self.subTest(left_out=left_out):
                after = '##' if '---' in left_out else '####'
                first = '# Task 1' if '---' in left_out else '### Task 1'
                headed, notes, _ = reader.plan_task_sections(f'{first}\n\n{left_out}\n\n{after} Continue\n\n{label}')
                self.assertEqual((headed, notes), ([('Task 1', {'first check': 'test_read'}, '')], []))
        for left_out in ('> <div>\n> `<h2>Review</h2>` <h5>More</h5>\n> </div>', '<div>\n`<h2>Review</h2>` <h5>More</h5>\n</div>',
                         '- <div>\n  `<h2>Review</h2>` <h5>More</h5>\n  </div>'):
            with self.subTest(left_out=left_out):
                headed, _, _ = reader.plan_task_sections(f'### Task 1\n\n{left_out}\n\n#### Continue\n\n{label}')
                self.assertEqual(headed, [('Task 1', {}, '')])

    def test_review_round_29_white_space_and_headers(self):
        """As GitHub renders them: a delimiter row may hold form feeds and vertical tabs, a header row may show an ID,
        a checkbox has white space and text after it, and only spaces and tabs may follow the end of a fence."""
        for delimiter in ('|\f---|---|', '|---\v|---|', '|---|---|\f'):
            with self.subTest(delimiter=delimiter):
                found = self.declared('wiki/stage.md', f'| ID | Outcome |\n{delimiter}\n| T-1 | r |\n')
                self.assertEqual((found['tasks'], ['line 3: a T-1 row' in note for note in found['notes']]), (0, [True]))
        for header in ('| T-1 | Reader |\n|---|---|\n', 'T-1 | Reader\n---|---\n', '| **T-1** | Reader |\n|---|---|\n| T-2 | r |\n',
                       'text\n| T-1 | Reader |\n|---|---|\n'):
            with self.subTest(header=header):
                found = self.declared('wiki/stage.md', header)
                self.assertEqual(sum('a T-1 row' in note and 'header' in note for note in found['notes']), 1)
        for step, counted in (('- [ ]\fs', 1), ('- [ ]\ts', 1), ('- [x]\u00a0s', 1), ('- [ ]&nbsp;s', 1), ('- \u00a0[ ] s', 1),
                              ('- [\u00a0] s', 1), ('- \\[ ] s', 1), ('- [ ]\vs', 0), ('- [ ]', 0), ('- [ ] ', 0), ('- [ ]\n  s', 0),
                              ('- [ ]s', 0), ('-     [ ] s', 0), ('- **[ ] s**', 0), ('- [ ](/u) s', 0), ('- text\n  - [ ]\fs', 1), ('> - [ ]\fs', 1)):
            with self.subTest(step=step):
                self.assertEqual(reader.plan_task_sections(f'### Task 1\n\n{step}\n')[2], counted)
        for end in ('\f', '\v', '\u00a0', '\u2028'):
            for first, rest in (('', ''), ('> ', '> '), ('- ', '  ')):
                with self.subTest(end=end, first=first):
                    page = '\n'.join((first if at == 0 else rest) + line for at, line in
                                     enumerate(['```', 'x', '```' + end, '### Task 1', '- [ ] s', '```']))
                    found = self.declared('wiki/stage.md', page + '\n')
                    self.assertEqual((found['tasks'], found['notes']), (0, []))

    def test_review_round_33_tags_that_interrupt_a_paragraph(self):
        """As GitHub renders each tag name HTML has or had: these tags start HTML on a line that would go on a
        paragraph, so the heading below is text of the HTML; no other does, and the heading below shows."""
        starts = set('address article aside base basefont blockquote body caption center col colgroup dd details dialog '
                     'dir div dl dt fieldset figcaption figure footer form frame frameset h1 h2 h3 h4 h5 h6 head header '
                     'hr html iframe legend li link main menu menuitem nav noframes ol optgroup option p param section '
                     'source summary table tbody td tfoot th thead title tr track ul'.split())
        others = set('a abbr acronym applet area audio b bdi bdo bgsound big blink br button canvas cite code command '
                     'content data datalist del dfn em embed fencedframe font hgroup i image img input ins isindex '
                     'kbd keygen label layer listing map mark marquee math meta meter multicol nextid nobr noembed noscript object '
                     'output picture plaintext portal progress q rb rp rt rtc ruby s samp search select selectedcontent shadow slot '
                     'small spacer span strike strong sub sup svg template time tt u var video wbr xmp'.split())
        self.assertEqual((len(starts), len(others)), (62, 85))
        for name in sorted(starts | others):
            for mark, where in (('', 'HTML'), ('> ', 'a quote')):
                with self.subTest(name=name, where=where):
                    found = self.declared('wiki/stage.md', f'{mark}Paragraph\n{mark}</{name}>\n{mark}### Task 2\n{mark}- [ ] s\n')
                    self.assertEqual(found['tasks'], int(not mark and name in others))
                    self.assertEqual([note.split(',')[0] for note in found['notes']],
                                     [] if not mark and name in others else [f'line 3: a task heading inside {where}'])

    def test_review_round_33_cells_at_the_ends_of_a_table_row(self):
        """As GitHub renders them: only spaces and tabs go before a row's first pipe, and only those, form feeds and
        vertical tabs after its last; any other white space there is a cell. A pipe alone is no row."""
        label = '**First check:** `aa`\n'
        for header, cells in (('\u00a0| a | b |', 3), ('| a | b |\u00a0', 3), ('\u2028| a | b |', 3), ('\x1c| a | b |', 3),
                              ('\f| a | b |', 3), ('| a | b |\f', 2), ('| a | b |\v', 2), (' | a | b |\t', 2), ('\u00a0a | b', 2),
                              ('||', 1), ('|', 0), ('| \t', 0), ('a | b \\|', 2)):
            for columns in (1, 2, 3):
                divider = f'|{"---|" * columns}\n'
                for page, row in ((f'{header}\n{divider}{label}', columns != cells),  # no row of a table
                                  (f'> {header}\n> {divider}{label}', columns == cells)):  # no more of a quoted paragraph
                    with self.subTest(page=page):
                        read = reader.plan_task_sections(f'### Task 1\n\n{page}')[0][0][1]
                        self.assertEqual(read, {'first check': 'aa'} if row else {})

    def test_a_quote_in_a_tag_holds_a_value_only_after_an_equals_sign(self):
        """As HTML reads a tag: elsewhere in it a quote is part of a name, and the next > ends the tag."""
        for tag in ('<em ">', "<em '>", '<em a">', '<em a=b">', '<em a = ">">', "<em a='>'>", '<em a="">'):
            for page, what in ((f'<table>\n<tr><td>T-{tag}1</em></td><td>r\'"</td></tr>\n</table>\n', 'a T-1 row inside HTML'),
                               (f'<h3>Task {tag}2</em></h3><p>w\'"</p>\n', 'a task heading inside HTML')):
                with self.subTest(page=page):
                    self.assertTrue(any(what in note for note in self.declared('wiki/stage.md', page)['notes']))

    def test_a_control_character_takes_no_room(self):
        """GitHub's Markdown API drops one in one mode and shows U+FFFD for it in the other, so what may show as a task
        heading, label or ID without it is named."""
        heading, label = 'a task heading', 'Task 1 has a label not written as **Label:** value'
        for char in '\x01\x08\x0e\x1c\x1f\x7f\x85\x9f\ufffe\uffff':
            for page, line, what in (
                    (f'### Ta{char}sk 2\n', 1, heading), (f'### Task{char}2\n', 1, heading), (f'### Task 2{char}3\n', 1, heading),
                    (f'Ta{char}sk 2\n===\n', 1, heading), (f'<h3>Ta{char}sk 2</h3>\n', 1, 'a task heading inside HTML'),
                    (f'### Task 1\n\n**Fir{char}st check:** `aa`\n', 3, label),
                    (f'### Task 1\n\n{char}**First check:** `aa`\n', 3, label),
                    (f'| ID | O |\n|---|---|\n| T{char}-1 | x |\n', 3, 'a T-1 row whose ID is written with'),
                    (f'<table>\n<tr><td>T-{char}1</td></tr>\n</table>\n', 2, 'a T-1 row inside HTML')):
                with self.subTest(page=page):
                    found = self.declared('wiki/stage.md', page)
                    self.assertEqual([note[:len(f'line {line}: {what}')] for note in found['notes']], [f'line {line}: {what}'])
                    self.assertEqual(found['tasks'], int(what == label))

    def test_a_tab_after_a_quote_marker_counts_from_the_line_start(self):
        """As GitHub renders it: after '> ' a tab reaches column four, which leaves two columns of indent, not code."""
        for page, line, where in (
                ('> \t### Task 2\n', 1, 'a quote'), ('> a\n>\n> \t### Task 2\n', 3, 'a quote'),
                ('> \t\t### Task 2\n', 1, 'indented code'), ('> a\n>\n> \t\t### Task 2\n', 3, 'indented code')):
            with self.subTest(page=page):
                self.assertEqual([note.split(',')[0] for note in self.declared('wiki/stage.md', page)['notes']],
                                 [f'line {line}: a task heading inside {where}'])

    def test_review_round_32_footnotes_are_blocks_of_their_own(self):
        """As GitHub renders them: a footnote holds what follows its name, lines indented four columns and lines that
        continue its paragraph, and is shown at the page's end, so nothing in it belongs to the task above it."""
        heading, label = 'a task heading inside a footnote', 'a task label inside a footnote'
        for page, tasks, notes in (
                ('[^n]: ### Task 2\n', 0, [(1, heading)]), ('   [^n]:### Task 2\n', 0, [(1, heading)]),
                ('text\n[^n]: ### Task 2\n', 0, [(2, heading)]), ('[^a\xa0b]: ### Task 2\n', 0, [(1, heading)]),
                ('[^n]: Task 2\n    ===\n', 0, [(1, heading)]), ('[^n]: a\n\n    ### Task 2\n', 0, [(3, heading)]),
                ('[^n]:\n\n    ### Task 2\n', 0, [(3, heading)]), ('[^n]: [^m]: ### Task 2\n', 0, [(1, heading)]),
                ('[^n]: > ### Task 2\n', 0, [(1, heading)]), ('[^n]: **Task 2**\n    ===\n', 0, [(1, heading)]),
                ('[^n]: | ID | O |\n    |---|---|\n    | T-1 | x |\n', 0, [(3, 'a T-1 row inside a footnote')]),
                ('| ID | O |\n|---|---|\n| T-1 | x |\n[^n]: ### Task 2\n', 1, [(4, heading)]),
                ('> [^n]: ### Task 2\n', 0, [(1, 'a task heading inside a quote')]),
                ('- [^n]: ### Task 2\n', 0, [(1, 'a task heading inside a list item')]),
                ('[^n]: <!--\n    ### Task 2\n    -->\n### Task 3\n', 1, [(2, heading)]),
                ('[^n]: ```\n    ### Task 2\n    ```\n    ### Task 3\n', 0, [(4, heading)]),
                ('[^n]: ```\n### Task 2\n', 1, []), ('[^n]:\n  ### Task 2\n', 1, []), ('[^n]: a\n### Task 2\n', 1, []),
                ('[x]: /u "a\n[^n]: b"\n### Task 2\n', 1, []), ('[^a b]: /u\nTask 2\n===\n', 1, []),
                ('    [^n]: ### Task 2\n', 0, [(1, 'a task heading inside indented code')])):
            with self.subTest(page=page):
                found = self.declared('wiki/stage.md', page)
                self.assertEqual((found['tasks'], [note.split(',')[0] for note in found['notes']]),
                                 (tasks, [f'line {line}: {what}' for line, what in notes]))
        for text, row, line, what in (
                ('[^n]: a\n**First check:** `aa`\n', {}, 4, label), ('[^n]: **First check:** `aa`\n', {}, 3, label),
                ('[^n]: a\n\n    **First check:** `aa`\n', {}, 5, label), ('[^n]:\n**First check:** `aa`\n', {'first check': 'aa'}, 0, ''),
                ('[^n]: > a\n**First check:** `aa`\n', {}, 4, label),
                ('[^n]: a\n\n**First check:** `aa`\n', {'first check': 'aa'}, 0, ''),
                ('[^a b]: /u "t\n**First check:** `aa`"\n', {}, 4, 'a task label inside a link reference definition')):
            with self.subTest(text=text):
                page = '### Task 1\n\n' + text
                self.assertEqual(reader.plan_task_sections(page)[0][0][1], row)
                self.assertEqual([note.split(',')[0] for note in self.declared('wiki/stage.md', page)['notes']],
                                 [f'line {line}: {what}'] if line else [])
        for text, steps in (('[^n]: - [ ] s\n', 1), ('[^n]: a\n\n    - [ ] s\n', 1), ('[^n]: a\n    \n    - [ ] s\n', 1),
                            ('[^n]: a\n  \n    - [ ] s\n', 0), ('> [^n]: a\n>\n>     - [ ] s\n', 0),
                            ('> [^n]: a\n>     - [ ] s\n', 1), ('- [^n]: a\n\n      - [ ] s\n', 1),
                            ('- [^n]: a\n  \n      - [ ] s\n', 0), ('- [^n]: a\n      \n      - [ ] s\n', 1),
                            ('[^n]: - a\n      - [ ] s\n', 1), ('[^n]: ```\n    - [ ] s\n    ```\n', 0),
                            ('- [^n]: ```\n      - [ ] s\n      ```\n', 0), ('- [^n]: ```\n  - [ ] s\n', 1),
                            ('- [^n]: ```\n     - [ ] s\n', 1), ('- [^n]: - ```\n     - [ ] s\n', 1),
                            ('- [^n]: ### a\n        - [ ] s\n', 1), ('> - a\n>\n>     - [ ] s\n', 1)):
            with self.subTest(steps=text):
                self.assertEqual(reader.plan_task_sections('### Task 1\n\n' + text)[2], steps)
        page = '### Task 1\n\n[^n]: ### Note\n\n**First check:** `aa`\n'  # GitHub shows the label in Task 1; the note says why it is not read
        self.assertEqual(reader.plan_task_sections(page)[0][0][1], {})
        self.assertEqual(self.declared('wiki/stage.md', page)['notes'], [
            'line 3: a heading inside a footnote, which the reader does not read; ' + reader.PLAN_STOPPED])

    def test_a_label_that_may_look_like_an_id_is_named_as_a_label(self):
        label = '<b>[First&nbsp;<b>check</b>](<a b> "t")&#58;</b> v7'
        for before, where in (('> ', 'a quote'), ('[^n]: w\n', 'a footnote'), ("[x]: /u 't\n", 'a link reference definition')):
            with self.subTest(where=where):
                after = "'" if 'x' in before else ''
                notes = self.declared('wiki/stage.md', f'### Task 1\n\n{before}{label}{after}\n')['notes']
                self.assertEqual([note.split(',')[0].split(': ')[1] for note in notes], [f'a task label inside {where}'])

    def test_review_round_32_numbers_that_go_on_as_a_word(self):
        """Any letter with a capital or small form, any Latin letter, number or mark goes on; Chinese text does not."""
        for after in '\u1ea1\u1e01\uff41\u0431\u03b1\u01bb\xaa\xba\u02b0\xb2\xbd\u2460\u0301\u24d0':
            with self.subTest(after=after):
                found = self.declared('wiki/stage.md', f'### Task 7\n\n#### Task 1{after}\n\n**First check:** `aa`\n')
                self.assertEqual((found['tasks'], found['trace']['untraced']), (1, ['Task 7']))
                self.assertEqual(found['notes'], ['line 3: a task heading whose number goes on with a letter, digit or _, which '
                                                  'the reader does not read; ' + reader.PLAN_STOPPED])
        for after in '\u5b9e\u3042\uac00' + '\uff1b\u3001\u2014\U0001f600/;':
            with self.subTest(after=after):
                found = self.declared('wiki/stage.md', f'### 任务 1{after}\n')
                self.assertEqual((found['tasks'], found['notes']), (1, []))

    def test_review_round_31_html_lines_dividers_and_task_numbers(self):
        """As GitHub renders them: a form feed may follow a lone tag, a divider indented four columns makes no table.
        What follows a task's number ends it unless it goes on as a number or word, which is named."""
        for space, tasks in (('\f', 0), ('\t\f ', 0), ('\v', 1), ('\xa0', 1), ('\x1c', 1)):
            with self.subTest(after_tag=space):
                self.assertEqual(self.declared('wiki/stage.md', f'<custom>{space}\n### Task 2\n- [ ] s\n')['tasks'], tasks)
        for indent, table in (('   ', True), ('    ', False), ('\t', False), ('  \t', False)):
            with self.subTest(divider=indent):
                page = f'### Task 1\n\n| a | b |\n{indent}|---|---|\n**First check:** `aa`\n'
                self.assertEqual(reader.plan_task_sections(page)[0][0][1], {} if table else {'first check': 'aa'})
        for title, name in (('Task 1; Write', 'Task 1'), ('Task 1! Write', 'Task 1'), ('Task 1/2', 'Task 1'), ('Task 1\u2014x', 'Task 1'),
                            ('任务 1；实现', '任务 1'), ('任务1实现', '任务 1'), ('任务 12、实现', '任务 12'), ('Task 1 a', 'Task 1')):
            with self.subTest(title=title):
                self.assertEqual([row[0] for row in reader.plan_task_sections(f'### {title}\n')[0]], [name])
                self.assertEqual(self.declared('wiki/stage.md', f'### {title}\n')['notes'], [])
        runs_on = 'a task heading whose number goes on with a letter, digit or _, which the reader does not read'
        formatted = 'a task heading written with formatting, which the reader does not read'
        for title, what in (('Task 1a', runs_on), ('Task 1_x', runs_on), ('Task 1\u00e9', runs_on), ('任务 1\uff12', runs_on),
                            ('Task 1**2**', formatted), ('Task 1&#50;', formatted), ('Task 1[2](/u)', formatted),
                            ('Task 1`2`', formatted), ('Task 1<b>2</b>', formatted), ('Task 1\\_x', formatted),
                            ('Task 1~~2~~', formatted), ('Task 1\u200b2', formatted), ('**Task 1a**', formatted)):
            with self.subTest(title=title):
                page = f'### Task 7\n\n#### {title}\n\n**First check:** `aa`\n'
                found = self.declared('wiki/stage.md', page)
                self.assertEqual((found['tasks'], found['trace']['untraced']), (1, ['Task 7']))
                self.assertEqual(found['notes'], [f'line 3: {what}; {reader.PLAN_STOPPED}'])
        self.assertIn('a task heading inside a quote', self.declared('wiki/stage.md', '> ### Task 1a\n')['notes'][0])

    def test_review_round_30_limits_github_sets(self):
        """As GitHub renders them: a definition's target nests parentheses 32 deep, a line opens list items up to 99
        blocks deep and a checkbox one item further, and a page with a NUL character is not read as Markdown."""
        for depth, tasks in ((32, 1), (33, 0)):
            for target in ('/' + '(' * depth + 'x' + ')' * depth, '/' + '(' * depth + 'x'):
                with self.subTest(target=target):
                    found = self.declared('wiki/stage.md', f'[a]: {target}\nTask 1\n=====\n')
                    self.assertEqual(found['tasks'], tasks)
        self.assertEqual(self.declared('wiki/stage.md', '[a]: /' + '(x)' * 40 + '\nTask 1\n=====\n')['tasks'], 1)
        for nest, counted in (('- ' * 100, 1), ('- ' * 101, 0), ('- ' * 110, 0), ('> ' * 98 + '- ', 1), ('> ' * 99 + '- ', 0),
                              ('> - ' * 49 + '- ', 1), ('> - ' * 50 + '- ', 0), ('> ' * 99 + '- - ', 0)):
            with self.subTest(blocks=len(nest) // 2, first=nest[:4]):
                self.assertEqual(reader.plan_task_sections(f'### Task 1\n\n{nest}[ ] s\n')[2], counted)
        deep = ''.join('  ' * at + '- a\n' for at in range(104)) + '  ' * 104 + '- [ ] s\n'
        self.assertEqual(reader.plan_task_sections('### Task 1\n\n' + deep)[2], 1)  # over lines there is no such limit
        for page, line in (('### Task 1\n\n- [ ] s\n\nx\x00y\n', 5), ('| ID | O |\n|---|---|\n| T-1 | r\x00 |\n', 3),
                           ('> ### Task 1\n\x00\n- [ ] s\n', 2)):
            with self.subTest(page=page):
                found = self.declared('wiki/stage.md', page)
                self.assertEqual((found['tasks'], found['notes']), (0, [f'line {line}: {reader.PLAN_NUL}']))

    def test_fences_nested_in_blocks_end_with_their_block(self):
        # a fence ends where the quote or list item nested around it ends, and what follows is named as before
        label = '\n\n**First check:** `a`\n'
        for page, row in (
                ('### Task 1\n\n> > ```\n> ### Task 2' + label, {}),
                ('### Task 1\n\n- a\n  - ```\n  ### Task 2' + label, {}),
                ('### Task 1\n\n> note\n> ```\n> ### Task 2\n> ```' + label, {'first check': 'a'}),
                ('### Task 1\n\n>     code\n**First check:** `a`\n', {'first check': 'a'})):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([r for _, r, _ in headed], [row])

    def test_a_definition_hides_its_lines_and_a_footnote_is_not_one(self):
        # as GitHub renders them: a title running over lines hides the label in it; a footnote shows no heading
        headed, _, _ = reader.plan_task_sections('### Task 1\n\n[x]: /url "a\n**First check:** `b`\n"\n')
        self.assertEqual([r for _, r, _ in headed], [{}])
        headed, _, _ = reader.plan_task_sections('[^1]: /url\nTask 1: Reader\n=====\n\nText[^1]\n')
        self.assertEqual(headed, [])

    def test_indented_code_ends_a_table(self):
        # GitHub ends a table at a line indented four columns, so the underlined heading after it is shown
        page = '# S\n\n| ID | Outcome |\n|---|---|\n| R-1 | r |\n    code\nTask 1: Reader\n=====\n**First check:** `a`\n'
        headed, _, _ = reader.plan_task_sections(page)
        self.assertEqual(headed, [('Task 1', {'first check': 'a'}, '')])

    def test_a_heading_inside_a_list_item_is_named_and_stops_reading(self):
        """GitHub shows a heading that opens a list item, but the reader reads headings at the top level only: it names
        each one, and reads no label or step after it until the next heading it reads, since the section it would
        belong to is unknown."""
        page = ('# Stage\n\n### Task 1: Reader\n\n**Scenarios:** S-1\n\n- ### Review\n\n  **First check:** `test_review`\n\n'
                '- ### Task 2: Writer\n\n  - [ ] **Step 1: Write the failing test**\n\n'
                '- - ### Task 3: Report\n\n**State:** done\n\n### Task 4: Index\n\n**State:** done\n')
        headed, _, stepped = reader.plan_task_sections(page)
        self.assertEqual(([(name, row, state) for name, row, state in headed], stepped),
                         ([('Task 1', {'scenario': 'S-1'}, ''), ('Task 4', {}, 'done')], 1))  # the step may be Task 1's, so adopt counts it
        plan = self.declared('wiki/stage.md', page)
        self.assertEqual(plan['notes'], [
            'line 7: a heading inside a list item, which the reader does not read' + STOP,
            'line 9: a task label inside a list item, which the reader does not read',
            'line 11: a task heading inside a list item, which the reader does not read' + STOP,
            'line 15: a task heading inside a list item, which the reader does not read' + STOP])

    def test_a_table_ends_where_a_list_starts_and_its_rows_are_not_labels(self):
        table = '| A | B |\n|---|---|\n| a | b |\n'
        for page, tasks in (
                ('### Task 0: A\n\n**Scenarios:** S-1\n\n' + table + '- ### Task 1: Reader\n\n  - [ ] step\n',
                 [('Task 0', {'scenario': 'S-1'})]),
                ('### Task 1: A\n\n' + table + '- ### Review\n\n**First check:** `test_review`\n', [('Task 1', {})]),
                ('### Task 1: A\n\n' + table + '**First check:** `test_in_a_cell`\n', [('Task 1', {})]),
                ('### Task 1: A\n\n**First check:** `test_header` | b\n|---|---|\n', [('Task 1', {})])):
            with self.subTest(page=page):
                headed, _, stepped = reader.plan_task_sections(page)
                self.assertEqual([(name, row) for name, row, _ in headed], tasks)
        self.assertEqual(reader.plan_task_sections('### Task 0: A\n\n' + table + '- [ ] step\n')[2], 1)

    def test_a_label_inside_a_code_span_across_lines_is_not_read(self):
        for page, row in (('### Task 1\n\n`example\n**First check:** check\nend`\n', {}),
                          ('### Task 1\n\n``a ` b\n**First check:** check\n``\n', {}),
                          ('### Task 1\n\n`a` b \\`c\n**First check:** `check`\n', {'first check': 'check'}),
                          ('### Task 1\n\n`a` b\n**First check:** `check`\n', {'first check': 'check'}),
                          ('### Task 1\n\n- `example\n**First check:** check\nend`\n', {})):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([r for _, r, _ in headed], [row])

    def test_a_heading_or_label_the_reader_may_have_missed_is_noted(self):
        """The reader may see less than GitHub shows, never more; where a line it leaves out looks like a heading or a
        task label, it says so instead of losing a task silently."""
        for page, tasks, notes in (
                ('### Task 1\n\n`example\ntext <!-- example\nend`\n\n### Task 2\n\n- [ ] Write the test\n', 2, []),
                ('# Stage\n\n- Work\n\n    ### Task 1: Reader\n\n    - [ ] Write the test\n', 0,
                 ['line 5: a task heading inside a list item, which the reader does not read' + STOP]),
                ('### Task 1\n\n> **First check:** `test_quoted`\n', 1,
                 ['line 3: a task label inside a quote, which the reader does not read']),
                ('### Task 1\n\n```markdown\n### Task 9\n**First check:** `x`\n```\n', 1, []),
                ('### Task 1\n\n<!--\n**Files:** `a.py`\n-->\n', 1, []),
                ('- Work\n\n    Task 1: Reader\n    --------------\n\n    - [ ] Write the test\n', 0,
                 ['line 3: a task heading inside a list item, which the reader does not read' + STOP])):
            with self.subTest(page=page):
                plan = self.declared('wiki/stage.md', page)
                self.assertEqual((plan['tasks'], plan['notes']), (tasks, notes))

    def test_a_list_that_cannot_interrupt_a_paragraph_is_text(self):
        label = '\n\n**First check:** `test_reader`\n'
        for page, row in (('### Task 1\n\nParagraph\n2. ### Review' + label, {'first check': 'test_reader'}),
                          ('### Task 1\n\nParagraph\n1. ### Review' + label, {}),
                          ('### Task 1\n\n- Work\n  Paragraph\n  2. ### Review' + label, {}),  # stopped there
                          ('### Task 1\n\n1. Work\n2. ### Review' + label, {}),
                          ('### Task 1\n\n1) ### Review' + label, {}),
                          ('### Task 1\n\nText\n<span>\n**First check:** `test_reader`\n', {'first check': 'test_reader'}),
                          ('### Task 1\n\n> Note\n    ```' + label[1:], {}),
                          ('### Task 1\n\nReview\n*\n---' + label, {})):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([r for _, r, _ in headed], [row])

    def test_a_table_may_leave_out_its_outer_pipes(self):
        for header, delimiter, row in (('**First check:** `test_reader` | note', '---|---', {}),
                                       ('**First check:** `test_reader` | note', '---|---|---', {'first check': 'test_reader | note'}),
                                       ('**First check:** `test_reader` | note', '|---|---|', {}),
                                       ('**First check:** `test_reader` \\| x | note', '---|---', {})):
            with self.subTest(header=header, delimiter=delimiter):
                headed, _, _ = reader.plan_task_sections('### Task 1\n\n' + header + '\n' + delimiter + '\n')
                self.assertEqual([r for _, r, _ in headed], [row])

    def test_a_task_row_in_a_table_without_outer_pipes_is_noted(self):
        outside = (' row in a table outside the plan subset, which the trace leaves out; a plan table starts and ends '
                   'each row, its header and divider included, with |')
        plan = self.declared('wiki/stage.md', '# Stage\n\nID | Outcome\n---|---\nT-1 | Reader\n`S-2` | Writer\nnot | a row\n')
        self.assertEqual((plan['tasks'], plan['notes']), (0, ['line 5: a T-1' + outside, 'line 6: a S-2' + outside]))
        plan = self.declared('wiki/stage.md', '# Stage\n\n| ID | Outcome |\n|---|---|\n| T-1 | Reader |\n\n'
                                              'ID | Outcome\n---|---\nT-1 | Again\n')
        self.assertEqual((plan['tasks'], plan['notes']), (1, ['line 9: a T-1' + outside]))
        plan = self.declared('wiki/stage.md', '# Stage\n\nT-1 | Reader\n')
        self.assertEqual(plan['notes'], [])
        for table in ('| ID | Outcome |\n|---|---|\n| T-1 | Reader |\n| T-2 | a | b |\n',
                      '| ID | Outcome |\n|---|---|\n| T-1 | Reader |\n| T-2 |\n'):
            with self.subTest(table=table):  # a table the subset reads only in part is named row by row
                plan = self.declared('wiki/stage.md', '# Stage\n\n' + table)
                self.assertEqual((plan['tasks'], plan['notes']), (0, ['line 5: a T-1' + outside, 'line 6: a T-2' + outside]))
        for table in ('| ID | Outcome |\n|---|---|\n| T-1 | Reader\n', 'ID | Outcome |\n---|---|\nT-1 | Reader |\n',
                      '| ID | Outcome\n|---|---\n| T-1 | Reader\n', 'ID | Outcome |\n|---|---|\n| T-1 | Reader |\n',
                      '| ID | Outcome |\n---|---\n| T-1 | Reader |\n'):
            with self.subTest(table=table):
                plan = self.declared('wiki/stage.md', '# Stage\n\n' + table)
                self.assertEqual((plan['tasks'], plan['notes']), (0, ['line 5: a T-1' + outside]))

    def test_a_label_is_read_only_in_its_two_written_forms(self):
        near = ['line 3: Task 1 has a label not written as **Label:** value, which is not read']
        for line, row, notes in (('**First check:** `a`', {'first check': 'a'}, []),
                                 ('**First check**: `a`', {'first check': 'a'}, []),
                                 ('  **First check:** `a`', {'first check': 'a'}, []),
                                 ('** First check:** `a`', {}, near), ('**First check: ** `a`', {}, near),
                                 ('**First check **: `a`', {}, near), ('**First check:**test_a', {}, near),
                                 ('**First check:**`a`', {}, near), ('**First check :** `a`', {}, near),
                                 ('**First check**:`a`', {}, near), ('__First check:__ `a`', {}, near),
                                 ('*First check:* `a`', {}, near), ('**Files:**`a.py`', {}, []),
                                 ('First check: `a`', {}, [])):
            with self.subTest(line=line):
                headed, found, _ = reader.plan_task_sections('### Task 1\n\n' + line + '\n')
                self.assertEqual(([r for _, r, _ in headed], found), ([row], notes))

    def test_a_label_line_in_a_paragraph_may_be_indented(self):
        # Markdown takes a paragraph line's indent off, a tab included, and GitHub shows the label
        for page in ('### Task 1\n\nPlain text\n\t**First check:** `a`\n', '### Task 1\n\nText\n      **First check:** `a`\n'):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([r for _, r, _ in headed], [{'first check': 'a'}])

    def test_a_line_of_an_underlined_title_is_not_a_label(self):
        headed, _, _ = reader.plan_task_sections('# Task 1\n\nReview\n**First check:** `a`\n-----\n')
        self.assertEqual([r for _, r, _ in headed], [{}])

    def test_a_label_given_twice_names_both_lines(self):
        headed, notes, _ = reader.plan_task_sections('### Task 1\n\n**First check:** `a`\n\n**First check:** `b`\n')
        self.assertEqual(([r for _, r, _ in headed], notes), ([{'first check': 'b'}], [
            'line 3: Task 1 First check is given again on line 5, which the reader keeps instead']))

    def test_a_task_resumes_after_a_task_nested_in_it_ends(self):
        headed, _, stepped = reader.plan_task_sections(
            '### Task 1\n\n#### Task 2\n\n#### Details\n\n**First check:** `test_outer`\n\n- [ ] implement\n')
        self.assertEqual(([(n, r) for n, r, _ in headed], stepped), ([('Task 1', {'first check': 'test_outer'}), ('Task 2', {})], 1))
        headed, _, _ = reader.plan_task_sections(
            '### Task 1\n\n#### Task 2\n\n**First check:** `a`\n\n### Task 3\n\n**First check:** `b`\n\n## Notes\n\n**State:** done\n')
        self.assertEqual([(n, r, s) for n, r, s in headed],
                         [('Task 1', {}, ''), ('Task 2', {'first check': 'a'}, ''), ('Task 3', {'first check': 'b'}, '')])

    def test_a_line_that_continues_a_quote_lazily_is_part_of_it(self):
        self.assertEqual(reader.plan_task_sections('> Notes\nTask 1: decision\n----------------\n\n- [ ] Follow up\n'), ([], [], 0))
        for page, row in (('### Task 1\n\n> Note\n**First check:** `a`\n', {}),
                          ('### Task 1\n\n> Note\n\n**First check:** `a`\n', {'first check': 'a'}),
                          ('### Task 1\n\n> Note\ntext\n\n**First check:** `a`\n', {'first check': 'a'}),
                          ('### Task 1\n\n>\n**First check:** `a`\n', {'first check': 'a'}),
                          ('### Task 1\n\n> # Note\n**First check:** `a`\n', {}),
                          ('### Task 0\n\n> Note\n#### Detail\n**First check:** `a`\n', {'first check': 'a'})):
            with self.subTest(page=page):
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual([r for _, r, _ in headed], [row])
        headed, _, _ = reader.plan_task_sections('> Note\n- ### Task 1\n')
        self.assertEqual(headed, [])

    def test_lines_a_quote_or_list_item_may_hold_are_named_not_read(self):
        """The cases review round 10 raised: a list item in a quote continued lazily, a quoted underlined heading, and
        a task ID in a plan table and in a table outside the subset, in either order."""
        stop = 'line 3: a heading inside a quote, which the reader does not read' + STOP
        for page, read, notes in (
                ('### Task 1\n\n> - Note\nlazy\n**First check:** `a`\n', {},
                 ['line 5: a task label inside a quote, which the reader does not read']),
                ('### Task 1\n\n> - Note\n>   more\n**First check:** `a`\n', {},
                 ['line 5: a task label inside a quote, which the reader does not read']),
                ('### Task 1\n\n> Note\n> =====\n**First check:** `a`\n', {}, [stop]),
                ('### Task 1\n\n> - Note\n>   ---\n**First check:** `a`\n', {}, [stop])):  # the outer block
            with self.subTest(page=page):
                plan = self.declared('wiki/stage.md', page)
                headed, _, _ = reader.plan_task_sections(page)
                self.assertEqual(([r for _, r, _ in headed], plan['notes']), ([read], notes))
        plan = self.declared('wiki/stage.md', '### Task 1\n\n> Note\n> =====\n\n### Task 2\n\n**First check:** `a`\n')
        self.assertEqual((plan['tasks'], plan['notes']), (2, [stop]))  # reading goes on at the next heading
        outside = (' row in a table outside the plan subset, which the trace leaves out; a plan table starts and ends '
                   'each row, its header and divider included, with |')
        plan_table, bare = '| ID | Outcome |\n|---|---|\n| T-1 | Reader |\n', 'ID | Outcome\n---|---\nT-1 | Writer\n'
        for page, line in (('# Stage\n\n' + plan_table + '\n' + bare, 9), ('# Stage\n\n' + bare + '\n' + plan_table, 5)):
            with self.subTest(page=page):
                plan = self.declared('wiki/stage.md', page)
                self.assertEqual((plan['tasks'], plan['trace']['untraced'], plan['notes']),
                                 (1, ['T-1'], [f'line {line}: a T-1' + outside]))

    def test_a_page_that_also_marks_a_plan_is_noted(self):
        plan = self.declared('wiki/stage.md', STAGE_PLAN + '\n## Plan\n\n<!-- pws:plan -->\n<!-- /pws:plan -->\n')
        self.assertEqual(plan['notes'], ['the page also marks a plan section, which check reads as a marked plan '
                                         'where a route cites the page'])

    def test_task_rows_of_a_table_are_read_too(self):
        page = ('# Stage\n\n| ID | Outcome | Requirements | State | Scenarios | First check | Stage and gate |\n'
                '|---|---|---|---|---|---|---|\n'
                '| T-1 | Reader | R-1 | proposed | | `test_reads` | next stage; gate: tests |\n'
                '| T-2 | Writer | R-1 | proposed | | | |\n')
        plan = self.declared('wiki/stage.md', page)
        self.assertEqual(plan['tasks'], 2)
        self.assertEqual(plan['trace'], {'traced': 1, 'untraced': ['T-2'], 'missing': ['T-1 has no scenarios']})

    def test_notes_name_only_what_was_left_unread(self):
        page = ('# Stage\n\n| File | Note |\n|---|---|\n| `a.py` | *new* |\n\n1. A list\n\n   | Inside | a list |\n'
                '   |---|---|\n   | x | y |\n\n| ID | Outcome | State | First check |\n|---|---|---|---|\n'
                '| T-1 | Reader | proposed | *test_reads* |\n\n### Task 2: Writer\n\n**First check:** *test_writes*\n'
                '**Stage and gate:** next stage; gate: tests\n')
        plan = self.declared('wiki/stage.md', page)
        self.assertEqual(plan['notes'], ['line 15: an * (emphasis)', 'line 19: Task 2 First check is not read: an * (emphasis)'])
        # an unread cell counts as written, so T-1 is traced and lacks its other two
        self.assertEqual(plan['trace'], {'traced': 2, 'untraced': [], 'missing': [
            'T-1 has no scenarios', 'T-1 has no stage and gate', 'Task 2 has no scenarios']})

    def test_a_declared_page_that_is_gone_is_noted(self):
        self.declare('wiki/stage.md', STAGE_PLAN)
        (self.root / 'wiki/stage.md').unlink()
        code, report = self.checked()
        self.assertEqual(code, 0, report)
        self.assertEqual(report['plan_sections']['declared'], [
            {'page': 'wiki/stage.md', 'tasks': 0, 'notes': ['the page does not exist'],
             'trace': {'traced': 0, 'untraced': [], 'missing': []}, 'gaps': [],
             'unchecked': ['the page does not exist, so nothing was looked at']}])

    def test_a_page_named_in_plans_must_be_a_project_markdown_page_named_once(self):
        for plans in ([{'page': 'wiki/a.md'}, {'page': 'wiki/a.md'}], [{'page': '../a.md'}], [{'page': 'wiki/a.txt'}],
                      [{'page': '/a.md'}], [{'page': 'wiki\\a.md'}], [{}], ['wiki/a.md'], {'page': 'wiki/a.md'}):
            with self.subTest(plans=plans):
                self.put('docs/wiki/routes.json', json.dumps({'schema_version': 2, 'project': 'demo', 'routes': [],
                                                               'plans': plans}))
                with self.assertRaises(wiki.Invalid):
                    wiki.load(self.root)


class DeclaredGaps(NativePlanCase):
    """R-23 and T-76 for a page the manifest names under plans: its table rows and the revisions its tasks record are
    asked, and no more (S-200 to S-202, S-208, S-214, S-216 in docs/wiki/sdd-roadmap.md)."""
    NEEDS = ('| ID | Requirement | Acceptance |\n|---|---|---|\n| R-1 | The rows are written | WHEN the export ends THEN 2 rows are there |\n'
             '| R-2 | The header is kept | WHEN the export is empty THEN 1 line is there |\n\n')

    declare, declared, git = DeclaredPlanTrace.declare, DeclaredPlanTrace.declared, AcceptanceGaps.git
    top = None

    def setUp(self):
        super().setUp()
        ceiling = unittest.mock.patch.dict(os.environ, {'GIT_CEILING_DIRECTORIES': str(self.root.parent)})
        ceiling.start()
        self.addCleanup(ceiling.stop)

    def commit(self, page, content):
        self.declare(page, content)
        if not (self.root / '.git').exists():
            self.git('init', '-q')
        self.git('add', '--all')
        self.git('commit', '-q', '-m', 'change')
        return self.git('rev-parse', 'HEAD')[:10]

    def told(self, content):
        plan = self.declared('wiki/stage.md', content)
        return plan.get('gaps'), plan.get('unchecked')

    def test_tasks_written_as_headings_are_asked_for_their_revisions(self):
        """S-200, S-273: a task written as a heading has a revision that is not in the history listed; and with 2
        requirements and 2 tasks written as headings no requirement is said to have no task: a heading names none."""
        tasks = '### Task 1\n\n**First check:** `test_rows`: failed at {}\n\n### Task 2\n\n**First check:** `test_header`, written first\n'
        failed = self.commit('wiki/stage.md', self.NEEDS + tasks.format('0000000'))
        self.assertEqual(self.told(self.NEEDS + tasks.format('0000000')),
                         (['Task 1 names 0000000, which is not in this history'], None))
        self.assertEqual(self.told(self.NEEDS + tasks.format(failed)), ([], None))  # S-273
        self.assertEqual(self.told('### Task 1\n\n**First check:** `test_rows`: failed at 0000000\n'),  # S-200
                         (['Task 1 names 0000000, which is not in this history'], None))
        self.assertEqual(self.told(self.NEEDS + tasks.format('0000')), ([], [
            'Task 1 says where its first check failed in a form that is not read, so its revisions were not looked up']))

    def test_a_placeholder_is_listed_in_a_table_row_only(self):
        """S-201, S-272: the gate of a task row that says only TBD is listed; a label under a heading is not searched."""
        row = '| ID | Outcome | Stage and gate |\n|---|---|---|\n| T-1 | The rows are written | current stage; gate: TBD |\n'
        heading = '### Task 2\n\n**Stage and gate:** current stage; gate: TBD\n'
        self.assertEqual(self.told(row), (['T-1 holds a placeholder: TBD'], None))  # S-201
        self.assertEqual(self.told(heading), ([], None))  # S-272
        self.assertEqual(self.told(row + '\n' + heading), (['T-1 holds a placeholder: TBD'], None))

    def test_a_named_page_is_not_asked_what_came_after_a_check(self):
        """S-202: on such a page no scenario is said to have come late, and Git is not started for what the page held
        at the failing revision."""
        cases = '| ID | Requirement | Scenario |\n|---|---|---|\n| S-1 | R-1 | Given 2 orders when the export ends then 2 rows are there |\n'
        late = '| S-2 | R-2 | Given 0 orders when the export ends then 1 line is there |\n'
        tasks = '\n| ID | Outcome | Requirements | Scenarios | First check |\n|---|---|---|---|---|\n| T-1 | Rows | R-1, R-2 | {} | `test_rows`{} |\n'
        failed = self.commit('wiki/stage.md', self.NEEDS + cases + tasks.format('S-1', ', written first'))
        with unittest.mock.patch.object(wiki.subprocess, 'run', wraps=subprocess.run) as started:
            self.assertEqual(self.told(self.NEEDS + cases + late + tasks.format('S-1, S-2', f': failed at {failed}')), ([], None))
        asked = [[word for word in call.args[0] if word in ('rev-list', 'cat-file')] for call in started.call_args_list]
        self.assertEqual((asked.count(['rev-list']), asked.count(['cat-file'])), (1, 0))

    def test_who_names_what_is_asked_only_of_rows_read_whole(self):
        cases = '| ID | Requirement | Scenario |\n|---|---|---|\n| S-1 | R-1 | Given 2 orders when the export ends then 2 rows are there |\n'
        tasks = '\n| ID | Outcome | Requirements | Scenarios |\n|---|---|---|---|\n| T-1 | Rows | R-1 | none yet |\n'
        self.assertEqual(self.told(self.NEEDS + cases + tasks), (['R-2 is named by no task', 'S-1 is named by no task'], None))
        # without a requirements column the tasks name none, so none is asked for
        self.assertEqual(self.told(self.NEEDS + cases + tasks.replace('| Requirements |', '| Needs |')), (['S-1 is named by no task'], None))
        # a cell left unread may name any
        self.assertEqual(self.told(self.NEEDS + cases + tasks.replace('| R-1 | none yet |', '| *R-1* | *none* |'))[0], [])
        # a requirement table without an acceptance column, and a row in a table of something else, are not asked
        self.assertEqual(self.told(self.NEEDS.replace('Acceptance', 'Notes') + tasks), ([], None))
        # a line the reader left unread may be a task row: who names what is not asked, and it is said why
        unread = self.told(self.NEEDS + cases + tasks + '\n> | ID | Outcome |\n> |---|---|\n> | T-9 | More |\n')
        self.assertEqual(unread, ([], ['whether a task names each requirement and scenario was not asked: the page holds '
                                      'lines the reader left unread (notes)']))
        # a task written as a heading names no requirement in a way that is read, and without a task none is asked for
        self.assertEqual(self.told(self.NEEDS + tasks + '\n### Task 2\n\n**First check:** `test_header`, written first\n'), ([], None))
        self.assertEqual(self.told(self.NEEDS), ([], None))
        # a state or a requirement under a column named twice is not read, so the row may be dropped
        states = self.NEEDS.replace('Acceptance |', 'Acceptance | State |').replace('|---|---|---|', '|---|---|---|---|').replace(
            'are there |', 'are there | accepted |').replace('is there |', 'is there | accepted |')
        self.assertEqual(self.told(states + tasks), (['R-2 is named by no task'], None))
        self.assertEqual(self.told(states.replace('| State |', '| State | Status |').replace('|---|---|---|---|', '|---|---|---|---|---|').replace(
            '| accepted |', '| accepted | dropped |') + tasks), ([], None))
        self.assertEqual(self.told(self.NEEDS + cases.replace('| Requirement |', '| Requirement | Requirement |').replace(
            '|---|---|---|', '|---|---|---|---|').replace('| R-1 |', '| R-1 | R-1 |') + tasks)[0], ['R-2 is named by no task'])
        # with no requirement or scenario row there is nothing to ask
        self.assertEqual(self.told(tasks + '\n> | ID | Outcome |\n> |---|---|\n> | T-9 | More |\n'), ([], None))

    def test_adopt_starts_no_git_process(self):
        """S-208: `adopt` reads a named page without asking Git, also where a task records a failing revision."""
        self.commit('wiki/stage.md', '### Task 1\n\n**First check:** `test_rows`: failed at 0000000\n')
        with unittest.mock.patch.object(subprocess, 'run', side_effect=AssertionError('a process was started')):
            code, report = self.call('adopt')
        self.assertEqual(code, 0, report)
        self.assertNotIn('gaps', json.dumps(report))
        self.assertNotIn('gaps', reader.declared_plan(self.root, 'wiki/stage.md'))
        self.assertEqual(sorted(reader.declared_plan(self.root, 'wiki/gone.md')), ['notes', 'page', 'tasks', 'trace'])  # nor for a page that is gone

    def test_a_column_name_left_unread_is_noted_with_its_header(self):
        """S-214: the header line of a table with task rows is noted when a column's name is outside the subset, and
        no task is said to lack what stands in that column."""
        table = '| ID | **Scenarios** | First check | Stage and gate |\n|---|---|---|---|\n'
        rows = ('| T-1 | S-1 | `test_rows`, written first | current stage; gate: tests |\n'
                '| T-2 | S-2 | `test_header`, written first | current stage; gate: tests |\n')
        plan = self.declared('wiki/stage.md', '# Stage\n\n' + table + rows)
        self.assertEqual((len(plan['notes']), plan['notes'][0].split(':')[0], plan['trace']),
                         (1, 'line 3', {'traced': 2, 'untraced': [], 'missing': []}))
        # a table without a row of the plan is not the reader's to note
        plan = self.declared('wiki/stage.md', '# Stage\n\n' + table + '| x | S-1 | y | z |\n')
        self.assertEqual((plan['notes'], plan['trace']['missing']), ([], []))
        # a column the plan is not read by is not noted
        plan = self.declared('wiki/stage.md', '# Stage\n\n' + table.replace('**Scenarios**', '**Owner**') + rows)
        self.assertEqual((plan['notes'], plan['trace']['missing']), ([], ['T-1 has no scenarios', 'T-2 has no scenarios']))

    def test_a_cell_of_many_angle_brackets_is_read_in_time(self):
        """S-216: a task row with 40000 `<` in a cell does not hold the reading up."""
        for cell in ('<' * 40000, '<a ' * 13000, '<' * 40000 + '>', '`<`' * 13000):
            self.declare('wiki/stage.md', f'| ID | Outcome |\n|---|---|\n| T-1 | {cell} |\n')
            start = time.perf_counter()
            reader.declared_plan(self.root, 'wiki/stage.md', reader.PlanHistory(self.root))
            self.assertLess(time.perf_counter() - start, 5, cell[:8])

    CASES = ('| ID | Requirement | Scenario |\n|---|---|---|\n| S-1 | R-1 | Given 2 orders when the export ends then 2 rows are there |\n'
             '| S-2 | R-2 | Given 0 orders when the export ends then 1 line is there |\n\n')

    def test_a_label_that_may_go_on_is_not_all_a_task_names(self):
        """S-235: a Scenarios label under a task heading that is empty, or whose paragraph goes on in the next line,
        may name more than the reader takes from it, so no scenario is said to have no task; it is said why."""
        why = ['whether a task names each scenario was not asked: the Scenarios label of Task 1 is empty or goes on in the line after it']
        for label, told in (('**Scenarios:** S-1, S-2\n', ([], None)), ('**Scenarios:** S-1\n', (['S-2 is named by no task'], None)),
                            ('**Scenarios:** S-1\n**First check:** `test_rows`, written first\n', (['S-2 is named by no task'], None)),
                            ('**Scenarios:** S-1\n\nS-2 comes later.\n', (['S-2 is named by no task'], None)),
                            ('**Scenarios:** S-1\n### Task 2\n\nS-2 comes later.\n', (['S-2 is named by no task'], None)),
                            ('**Scenarios:** S-1,\nS-2\n', ([], why)), ('**Scenarios:**\n\n- S-1\n- S-2\n', ([], why)),
                            ('**Scenarios:** S-1\n- S-2\n', ([], why))):
            with self.subTest(label=label):
                self.assertEqual(self.told(self.NEEDS + self.CASES + '### Task 1\n\n' + label), told)
        # the label of a dropped task is not asked about, so it leaves nothing unasked
        self.assertEqual(self.told(self.NEEDS + self.CASES + '### Task 1\n\n**State:** dropped\n**Scenarios:** S-1,\nS-2\n\n'
                                   '### Task 2\n\n**Scenarios:** S-1\n'), (['S-2 is named by no task'], None))
        # S-242: the only task with a Scenarios label is dropped: its scenarios are named by no task
        self.assertEqual(self.told(self.NEEDS + self.CASES + '### Task 1\n\n**State:** dropped\n**Scenarios:** S-1\n\n'
                                   '### Task 2\n\n**First check:** `test_header`, written first\n'),
                         (['S-1 is named by no task', 'S-2 is named by no task'], None))
        # with every scenario named, or none on the page, there is nothing left unsaid
        self.assertEqual(self.told(self.NEEDS + '### Task 1\n\n**Scenarios:** S-1,\nS-2\n'), ([], None))

    def test_what_a_named_page_does_not_say_is_not_listed(self):
        """S-236, S-238: a state of the page's own and an acceptance under a column name left unread are no gaps; of a
        page that is gone it is said that nothing was looked at."""
        page = '| ID | Outcome | Status |\n|---|---|---|\n| T-1 | The rows are written | DONE |\n| T-2 | The header is kept | TODO |\n'
        self.assertEqual(self.told(page), ([], None))
        self.assertEqual(self.told(page.replace('| The header is kept | TODO |', '| TODO | DOING |')), (['T-2 holds a placeholder: TODO'], None))
        veiled = '| ID | Requirement | **Acceptance** |\n|---|---|---|\n| R-1 | The rows are written | The rows are right |\n'
        self.assertEqual(self.told(veiled)[0], [])
        self.assertEqual(self.told(veiled.replace('**', ''))[0], ['R-1 has an acceptance that is not WHEN … THEN …: The rows are right'])
        self.declare('wiki/stage.md', 'x\n')
        (self.root / 'wiki/stage.md').unlink()
        code, report = self.checked()
        gone = report['plan_sections']['declared'][0]
        self.assertEqual((code, gone['notes'], gone['gaps'], gone['unchecked']),
                         (0, ['the page does not exist'], [], ['the page does not exist, so nothing was looked at']))

    def test_a_column_name_left_unread_changes_no_other_line_of_the_trace(self):
        """S-220, S-221 on a named page: the trace is the one of the page without that column."""
        rows = '| T-1 | TBD | x |\n'
        for second in ('[First check]', 'First check*', '**First check**'):
            with self.subTest(second=second):
                plan = self.declared('wiki/stage.md', f'| ID | First check | {second} |\n|---|---|---|\n' + rows)
                self.assertEqual(plan['trace']['missing'], ['T-1 has no scenarios', 'T-1 has no stage and gate', 'T-1 does not name its first check'])
        plan = self.declared('wiki/stage.md', '| ID | Outcome | **Scenarios** |\n|---|---|---|\n| T-1 | Rows | S-1 |\n| T-2 | Header | S-2 |\n')
        self.assertEqual((len(plan['notes']), plan['trace']), (1, {'traced': 0, 'untraced': ['T-1', 'T-2'], 'missing': []}))

    def test_one_run_asks_git_once_for_all_its_plans(self):
        """S-237, S-275: for a marked plan and a named page that both record a revision Git is started once to list the
        history."""
        tasks = '### Task 1\n\n**First check:** `test_rows`: failed at {}\n'
        failed = self.commit('wiki/stage.md', tasks.format('0000000'))
        self.declare('wiki/stage.md', tasks.format(failed))
        self.put('wiki/other.md', AcceptanceGaps.PLAN.replace('`test_rows`, written first', f'`test_rows`: failed at {failed}') +
                 '\nThe rows are written by `write_rows` in `src/export.py`.\n')
        with unittest.mock.patch.object(wiki.subprocess, 'run', wraps=subprocess.run) as started:
            code, report = self.checked()
        plans = report['plan_sections']
        self.assertEqual((code, plans['plans'][0]['gaps'], plans['plans'][0].get('unchecked'), plans['declared'][0]['gaps']),
                         (0, [], [f'what T-1 names was not compared with the plan at {failed}: the page marked no plan there'], []))
        self.assertEqual(sum('rev-list' in call.args[0] for call in started.call_args_list), 1)
        # S-275: Git that does not answer in time is started once in the run, and each plan says so
        asked = []

        def silent(argv, **options):
            asked.append(argv)
            raise subprocess.TimeoutExpired(argv, options['timeout'])
        with unittest.mock.patch.object(wiki.subprocess, 'run', side_effect=silent):
            code, report = self.checked()
        plans, late = report['plan_sections'], ['the revisions the first checks record were not looked up: Git did not answer in time']
        self.assertEqual((code, len(asked), plans['plans'][0]['unchecked'], plans['declared'][0]['unchecked']), (0, 1, late, late))


if __name__ == '__main__':
    unittest.main()
