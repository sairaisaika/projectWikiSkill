"""Mutations of the plan check (wiki.py plan_page, plan_block, plan_cell, plan_check, plan_trace); each must make tests/test_plan_sections.py fail.

usage: python -B evals/plan_check_mutations.py [--root CHECKOUT] [--workers N]

Each mutation replaces one piece of wiki.py that occurs exactly once. The runner copies the checkout (without .git)
once per worker into a temporary folder, applies one mutation at a time to the copy and runs the plan tests there,
so the checkout itself is never changed. The plan tests first run on each copy without a mutation; if they fail
there, it prints their output ("BASELINE"), runs no mutation and exits 1. It prints every mutation the tests missed ("SURVIVED") and every one whose
piece is no longer in wiki.py ("STALE"), and exits 1 if there is any. The first 100 are the list that ended the review
of #97, all caught then (docs/wiki/plan-history/reviews-and-retrospectives.md); the next 25 cover the trace report (T-69), the next 301 the plans a manifest names (T-70) and the last 5 a line
outside a table in a quote or list item (T-79). When the plan reader changes,
tests/test_plan_check_tools.py fails until each mutation applies again or is replaced.
"""
import argparse
import concurrent.futures
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

TARGET = 'project-wiki/scripts/wiki.py'

MUTATIONS = [
    # code spans
    ('code run of any length closes', "    close = re.compile(r'(?<!`)' + run + r'(?!`)').search(text, at + len(run))\n    if not close:\n        return None\n    content", "    close = re.compile(r'`+').search(text, at + len(run))\n    if not close:\n        return None\n    content"),
    ('unclosed code accepted in cells', "            code = plan_code_span(cell, index)\n            if code is None:\n                return None, 'an unclosed code span, or a run of more than 80 backticks'", "            code = plan_code_span(cell, index)\n            if code is None:\n                code = ('`', index + 1)"),
    ('long backtick runs accepted', "    if len(run) > 80:  # GitHub shows a longer run as text", "    if len(run) > 81:  # GitHub shows a longer run as text"),
    ('dot names dropped', "        if name == '.':  # a browser drops it, so a later .. would climb past a different folder\n            return \"an image path with the name '.'\"", "        if name == '.':\n            continue"),
    # links
    ('nested links accepted', "        if char == '[':\n            return None, 'a link inside a link'", "        if char == '[' and False:\n            return None, 'a link inside a link'"),
    ('link text not checked', "        problem = plan_plain_problem(text, index)\n        if problem:\n            return None, problem\n        shown.append(char)\n        index += 1\n    else:", "        shown.append(char)\n        index += 1\n    else:"),
    ('link target allows parentheses', r"""target = re.compile(r'\]\(([^\s()<>\\]+)\)').match(text, index)""", r"""target = re.compile(r'\]\(([^\s<>\\]+)\)').match(text, index)"""),
    ('link target allows titles', r"""target = re.compile(r'\]\(([^\s()<>\\]+)\)').match(text, index)""", r"""target = re.compile(r'\]\(([^\s()<>\\]+)(?: "[^"]*")?\)').match(text, index)"""),
    ('link shows its target', "    return ''.join(shown), target.end()", "    return ''.join(shown) + target.group(1), target.end()"),
    ('code in link text kept with backticks', "            shown.append(code[0])\n            index = code[1]\n            continue\n        if char == ']':", "            shown.append('`' + code[0] + '`')\n            index = code[1]\n            continue\n        if char == ']':"),
    # plain characters
    ('emphasis allowed', "'*': 'an * (emphasis)',", ""),
    ('underscore allowed', "'_': 'an _ (emphasis)', '~': 'a ~ (strikethrough)',", "'~': 'a ~ (strikethrough)',"),
    ('tilde allowed', "'~': 'a ~ (strikethrough)', '$': 'a $ (math)'", "'$': 'a $ (math)'"),
    ('angle allowed', "'<': 'a < (HTML or an autolink)', ", ""),
    ('dollar allowed', ", '$': 'a $ (math)'}", "}"),
    ('backslash allowed', "'\\\\': 'a backslash other than \\\\|', ", ""),
    ('images allowed in cells', "    if char == '!' and text[index + 1:index + 2] == '[':\n        return 'an image in a cell'", "    if False:\n        return 'an image in a cell'"),
    ('entities allowed', "    if char == '&' and PLAN_ENTITY.match(text, index):", "    if False:"),
    ('any ampersand rejected', "    if char == '&' and PLAN_ENTITY.match(text, index):", "    if char == '&':"),
    # rows
    ('trailing pipe optional', "    if not (body.startswith('|') and body.endswith('|') and len(body) > 1) or body.endswith('\\\\|'):", "    if not body.startswith('|'):"),
    ('escaped pipe splits', r"re.split(r'(?<!\\)\|', body[1:-1])", r"re.split(r'\|', body[1:-1])"),
    ('cells keep spaces', "[cell.replace('\\\\|', '|').strip(' ') for cell", "[cell.replace('\\\\|', '|') for cell"),
    # content
    ('controls count as content', "unicodedata.category(char) in ('Cc', 'Zs', 'Zl', 'Zp')", "unicodedata.category(char) in ('Zs', 'Zl', 'Zp')"),
    # images
    ('images need no repository', "    if root is None or page is None:\n        return 'an image the check cannot look up outside a repository'", "    if root is None or page is None:\n        return None"),
    ('any image path', "    if not PLAN_IMAGE_PATH.fullmatch(path_text):", "    if False:"),
    ('leaving the repository allowed', "            if not names:\n                return 'an image path that leaves the repository'\n            names.pop()", "            if names:\n                names.pop()"),
    ('device names allowed', "        if name == '.' or name.endswith('.') or PLAN_DEVICE_NAMES.fullmatch(name):", "        if name == '.':"),
    ('case-insensitive names', "            if name not in present:", "            if name.lower() not in {entry.lower() for entry in present}:"),
    ('links followed', "        if current.is_symlink() or getattr(current.lstat(), 'st_file_attributes', 0) & 0x400:", "        if False:"),
    ('junctions followed', "        if current.is_symlink() or getattr(current.lstat(), 'st_file_attributes', 0) & 0x400:", "        if current.is_symlink():"),
    ('page folders not walked', "    for parts in (folder, names):", "    for parts in (names,):"),
    ('form feed opener ignored', "<(pre|script|style|textarea)(?:[ \\t\\v\\f>]|$)|", "<(pre|script|style|textarea)(?:[ \\t>]|$)|"),
    ('mermaid word split on spaces only', "re.split(r'[ \\t]+', info.strip(' \\t'))[0] == 'mermaid'", "info.strip(' ').split(' ')[0] == 'mermaid'"),
    ('form feeds allowed', "        if '\\f' in line or '\\v' in line:  # GitHub", "        if False:  # GitHub"),
    ('form feeds in rows allowed', "                if '\\f' in lines[end] or '\\v' in lines[end]:", "                if False:"),
    ('code padding kept', "    if content.startswith(' ') and content.endswith(' ') and content.strip(' '):\n        content = content[1:-1]", "    if False:\n        content = content[1:-1]"),
    ('html block ends at its own tag', "re.compile('</(?:pre|script|style|textarea)>', re.I | re.A)", "re.compile('</' + opened.group(1) + '>', re.I | re.A)"),
    ('ignorable characters shown', "                    or PLAN_IGNORABLE.match(char)) for char in text)", "                    ) for char in text)"),
    ('tabs in rows allowed', "                if '\\t' in lines[end]:\n                    bad(end, 'a tab: use spaces')", "                if False:\n                    bad(end, 'a tab: use spaces')"),
    ('folders count as files', "    if not current.is_file():", "    if not current.exists():"),
    ('lfs pointers count', "    if head == PLAN_LFS_POINTER:", "    if False:"),
    ('image counted with a problem', "            if problem:\n                bad(index, problem)\n            else:\n                diagrams += 1", "            if problem:\n                bad(index, problem)\n            diagrams += 1"),
    ('image needs no blank before', "            gap(index, 'image')", "            pass"),
    # block grammar
    ('tabs allowed', "        if '\\t' in line and not fence:", "        if False:"),
    ('indented lines allowed', "        elif line[0] == ' ':\n            bad(index, 'an indented line: start it at the first column')", "        elif False:\n            bad(index, 'an indented line: start it at the first column')"),
    ('unclosed fence allowed', "            if end is None:\n                bad(index, 'a code block that is not closed')\n                break", "            if end is None:\n                break"),
    ('mermaid need not be first word', "            if re.split(r'[ \\t]+', info.strip(' \\t'))[0] == 'mermaid' and", "            if 'mermaid' in info and"),
    ('empty mermaid counts', "== 'mermaid' and any(row.strip() for row in body):", "== 'mermaid':"),
    ('short closing fence', "closing = re.compile(r' {0,3}`{' + str(min(len(run), 255)) + r',}[ \\t]*')", "closing = re.compile(r' {0,3}`{3,}[ \\t]*')"),
    ('tilde fences allowed', "        elif line.startswith('~~~'):\n            bad(index, 'a ~~~ code block: use backticks')", "        elif False:\n            bad(index, 'a ~~~ code block: use backticks')"),
    ('headings need no blank', "            gap(index, 'heading')", "            pass"),
    ('thematic breaks allowed', "        elif PLAN_SUBSET_BREAK.fullmatch(line):\n            bad(index, 'a thematic break')", "        elif PLAN_SUBSET_BREAK.fullmatch(line):\n            pass"),
    ('tables need no blank', "            gap(index, 'table')", "            pass"),
    ('delimiter row not required', "            if header is None or not PLAN_SUBSET_DELIMITER.fullmatch(delimiter) or \\", "            if header is None or \\"),
    ('delimiter width not checked', "                    len(plan_row(delimiter) or []) != len(header):", "                    False:"),
    ('row width not checked', "                if cells is None or len(cells) != len(header):", "                if cells is None:"),
    ('header cells not checked', "                if problem:\n                    bad(index, f'{problem} in the header')", "                if False:\n                    bad(index, f'{problem} in the header')"),
    ('row cells not checked', "                        if problem:\n                            bad(end, problem)", "                        if False:\n                            bad(end, problem)"),
    ('list needs no blank', "            else:\n                gap(index, 'list')", "            else:\n                pass"),
    ('list markers may change', "                if item.group(1)[-1] != marker:", "                if False:"),
    ('list items hold blocks', "            if PLAN_SUBSET_STARTS.match(item.group(2)) or PLAN_SUBSET_BREAK.fullmatch(item.group(2)):", "            if False:"),
    ('comments in items allowed', "            elif '<!--' in line:\n                bad(index, 'a comment: only the plan markers may be comments')\n            previous = 'list'", "            previous = 'list'"),
    ('quotes and html allowed', "        elif line[0] in '><' or", "        elif"),
    ('definitions allowed', "            if line.startswith('[') and plan_link(line, 0)[0] is None:", "            if False:"),
    ('comments in text allowed', "            elif '<!--' in line:\n                bad(index, 'a comment: only the plan markers may be comments')\n            elif PLAN_SUBSET_UNDERLINE", "            elif PLAN_SUBSET_UNDERLINE"),
    ('underlines allowed', "            elif PLAN_SUBSET_UNDERLINE.fullmatch(line) or PLAN_ANY_DELIMITER.fullmatch(line):", "            elif False:"),
    ('lazy lines allowed', "            elif previous not in ('blank', 'paragraph'):", "            elif False:"),
    # shape
    ('duplicate columns allowed', "                if kind in columns:\n                    twice.add(kind)", "                if False:\n                    twice.add(kind)"),
    ('ids from any column', "            named = set(re.findall(r'(?<![\\w-])R-[0-9]+(?![\\w-])', cells[columns['requirements']] or ''))", "            named = set(re.findall(r'(?<![\\w-])R-[0-9]+(?![\\w-])', ' '.join(cell or '' for cell in cells)))"),
    ('ids joined to words', "re.findall(r'(?<![\\w-])R-[0-9]+(?![\\w-])', cells[columns['requirements']]", "re.findall(r'R-[0-9]+', cells[columns['requirements']]"),
    ('requirements column optional', "        if 'requirements' not in columns:\n            problems.append(f'{name} has no requirements column')", "        if 'requirements' not in columns:\n            pass"),
    ('unicode digits in ids', "re.fullmatch(r'([RT])-([0-9]+)', (cells[0] or '').strip())", "re.fullmatch(r'([RT])-(\\d+)', (cells[0] or '').strip())"),
    ('evidence not needed', "            if evidence is not None and not plan_has_content(evidence):", "            if False:"),
    ('acceptance not needed', "                elif cells[columns['acceptance']] is not None and not plan_has_content(cells[columns['acceptance']]):", "                elif False:"),
    # markers
    ('raw end folds unicode', "re.compile('</(?:pre|script|style|textarea)>', re.I | re.A)", "re.compile('</(?:pre|script|style|textarea)>', re.I)"),
    ('raw start folds unicode', "|(<![A-Za-z]))', re.I | re.A)", "|(<![A-Za-z]))', re.I)"),
    ('html block folds unicode', "|track|ul)(?:[ \\t\\v\\f>]|/>|$)', re.I | re.A)", "|track|ul)(?:[ \\t\\v\\f>]|/>|$)', re.I)"),
    ('items may not start with code', "re.compile(r'#{1,6}(?:[ ]|$)|[>|<]|`{3,}|~{3,}|", "re.compile(r'#{1,6}(?:[ ]|$)|[>|<`~]|`{3,}|~{3,}|"),
    ('items may start with a heading', "re.compile(r'#{1,6}(?:[ ]|$)|[>|<]|`{3,}|", "re.compile(r'[>|<]|`{3,}|"),
    ('unread markers ignored', "                plans.append({'page': page, 'line': number, 'requirements': 0, 'tasks': 0, 'diagrams': 0,\n                              'problems': [f'line {number}: a plan marker the check cannot read", "                pass\n                ({'page': page, 'line': number, 'requirements': 0, 'tasks': 0, 'diagrams': 0,\n                              'problems': [f'line {number}: a plan marker the check cannot read"),
    ('fences not tracked for unread markers', "            elif fence is None and run:\n                fence, shown_as_code", "            elif False:\n                fence, shown_as_code"),
    ('fence after text hides markers', "fence, shown_as_code = run.group(1), after_blank  # HTML", "fence, shown_as_code = run.group(1), True  # HTML"),
    ('indented after text hides markers', "indented = depth >= 4 and (after_blank or indented)", "indented = depth >= 4"),
    ('indented code not exempt', "and not (fence is None and indented):", ":"),
    ('page start not blank', "shown_as_code, after_blank, indented = False, True, False", "shown_as_code, after_blank, indented = False, False, False"),
    ('unread-marker fence closes at any run', "            if fence is not None and run and run.group(1)[0] == fence[0] and \\", "            if fence is not None and run and \\"),
    ('plain fence alone exempts', "not (fence is not None and shown_as_code and number in code)", "not (fence is not None and shown_as_code)"),
    ('wide tables allowed', "            if len(header) > 100:", "            if len(header) > 101:"),
    ('page folder not normalized', "    for name in Path(page).parent.parts:  # the page's folder by name", "    for name in []:  # the page's folder by name"),
    ('page above the root allowed', "            if not folder:\n                return 'an image on a page outside the repository'\n            folder.pop()", "            if folder:\n                folder.pop()"),
    ('reader code lines not recorded', "                    entries.append((number, '', 'code'))  # a line inside the code block", "                    pass"),
    ('upper-case extensions skipped', "doc.split('#', 1)[0].lower().endswith('.md')", "doc.split('#', 1)[0].endswith('.md')"),
    ('bracket items allowed', "            elif item.group(2).startswith('[') and plan_link(item.group(2), 0)[0] is None:", "            elif False:"),
    ('no blank line before the marker', "            if before.strip(' \\t') and not (PLAN_SUBSET_HEADING", "            if False and not (PLAN_SUBSET_HEADING"),
    ('any heading before the marker', "                                             (start == 2 or not raw[start - 3].strip(' \\t'))):", "                                             True):"),
    ('page fence uncapped', "len(closing.group(1)) >= min(len(marker), 255):", "len(closing.group(1)) >= len(marker):"),
    ('long fence allowed', "            if len(run) > 255:  # GitHub", "            if False:  # GitHub"),
    ('long fence closes at its length', "str(min(len(run), 255)) + r',}[ \\t]*')", "str(len(run)) + r',}[ \\t]*')"),
    ('heading comments allowed', "            if '<!--' in line:\n                bad(index, 'a comment: only the plan markers may be comments')\n            previous = 'heading'", "            previous = 'heading'"),
    ('indented markers allowed', "                    problems_first = problems_first + [f'line {number}: start the plan marker at the first column']", "                    pass"),
    # T-69: the trace report (plan_trace)
    ('trace header aliases dropped', "PLAN_TRACE_COLUMNS = {'scenario': {'scenario', 'scenarios', '场景'}", "PLAN_TRACE_COLUMNS = {'scenario': {'scenario', 'scenarios'}"),
    ('trace headers keep notes', "            name = re.sub(r'[(（].*?[)）]', '', name).strip().lower()\n            for kind, words in PLAN_TRACE_COLUMNS.items():", "            name = name.strip().lower()\n            for kind, words in PLAN_TRACE_COLUMNS.items():"),
    ('trace column twice not reported', "            missing.append(f'a table names its {PLAN_TRACE_NAMES.get(kind, kind)} column twice')\n", ""),
    ('trace column twice still read', "            row = {kind: None if cells[index] is None or kind in twice else cells[index].strip()", "            row = {kind: None if cells[index] is None else cells[index].strip()"),
    ('a repeated scenario not reported', "    missing.extend(f'{name} is written twice' for name in sorted(set(named), key=named.index) if named.count(name) > 1)\n", ''),
    ('a later scenario hides an earlier one', "                scenarios.append((found.group(0), row))  # every row, so a repeated ID hides none", "                scenarios[:] = [item for item in scenarios if item[0] != found.group(0)] + [(found.group(0), row)]"),
    ('scenario requirement not checked', "        if row.get('requirement', '') is not None and row.get('requirement', '') not in requirements:", "        if not row.get('requirement', ''):"),
    ('scenario form not checked', "            missing.append(f'{name} is not one Given … when … then … case')\n", "            pass\n"),
    ('Chinese scenarios refused', "|假如.+当.+那么.+')", "|假如.+当.+那么.+x')"),
    ('a partial trace counts as untraced', "        if not filled:\n            untraced.append(name)", "        if len(filled) < len(PLAN_TRACE_NAMES):\n            untraced.append(name)"),
    ('missing parts not listed', "        missing.extend(f'{name} has no {PLAN_TRACE_NAMES[kind]}' for kind in PLAN_TRACE_NAMES if kind not in filled)\n", ""),
    ('unknown scenarios accepted', "            elif lacking:\n                missing.append", "            elif False:\n                missing.append"),
    ('an unread trace cell taken as empty', "        unread = {kind for kind in PLAN_TRACE_NAMES if kind in row and row[kind] is None}", "        unread = set()"),
    ('an unread state taken as proposed', "        state = PLAN_STATES[state.group(1)] if state else None\n        if 'first check' in filled", "        state = PLAN_STATES[state.group(1)] if state else 'proposed'\n        if 'first check' in filled"),
    ('any first check is a name', "PLAN_CHECK_NAME = re.compile(r'(?!(?i:tbd|tba|todo|none|n/a)(?=[:,]|$))(?=(?:[^A-Za-z0-9:,\\s]*[A-Za-z0-9]){2})'\n                             r'[A-Za-z0-9][\\w./()-]*(?=[:,]|$)')", "PLAN_CHECK_NAME = re.compile(r'\\S')"),
    ('placeholders are names', "PLAN_CHECK_NAME = re.compile(r'(?!(?i:tbd|tba|todo|none|n/a)(?=[:,]|$))", "PLAN_CHECK_NAME = re.compile(r'"),
    ('one letter is a name', "(?=(?:[^A-Za-z0-9:,\\s]*[A-Za-z0-9]){2})'\n", "'\n"),
    ('a landed task needs no run', "            elif state in ('in source', 'deployed', 'verified') and not PLAN_RUN.search(check):", "            elif state in ('deployed', 'verified') and not PLAN_RUN.search(check):"),
    ('a run needs only one revision', "PLAN_RUN = re.compile(r': failed at [0-9a-f]{7,40}, passed at [0-9a-f]{7,40}$')", "PLAN_RUN = re.compile(r'failed at [0-9a-f]{7,40}')"),
    ('a waiting task may record a pass', "            elif state in ('proposed', 'accepted') and 'passed at' in check:", "            elif state in ('proposed', 'accepted') and 'passed at' in check and False:"),
    ('a failure before landing refused', "            elif state in ('proposed', 'accepted') and 'passed at' in check:", "            elif state in ('proposed', 'accepted') and ' at ' in check:"),
    ('any stage text accepted', "                not re.match(r'(current|next) stage; gate: \\S', row['stage and gate']):", "                not re.search(r'gate', row['stage and gate']):"),
    ('state read from the wrong column', "        state_at = plan_header_columns(names)[0].get('state')", "        state_at = plan_header_columns(names)[0].get('evidence')"),
    ('trace left out of the report', "'problems': problems_first + counts[2], 'trace': plan_trace(tables)})", "'problems': problems_first + counts[2], 'trace': {'traced': 0, 'untraced': [], 'missing': []}})"),
    ('trace blocks the check', "    return {'ready': all(not plan['problems'] for plan in plans), 'plans': plans,", "    return {'ready': all(not plan['problems'] and not plan.get('trace', {}).get('missing') for plan in plans), 'plans': plans,"),
    # the plans a manifest names (T-70)
    ('plans page named twice accepted', "        if (not text(page) or page in named or '\\\\' in page", "        if (not text(page) or '\\\\' in page"),
    ('plans page of any suffix accepted', " or not page.lower().endswith('.md')\n", '\n'),
    ('plans page climbing out accepted', "                or any(part in ('', '.', '..') for part in page.split('/'))):", "                or any(part in ('',) for part in page.split('/'))):"),
    ('plans entry of any kind accepted', "        page = entry.get('page') if isinstance(entry, dict) else None", "        page = entry.get('page') if isinstance(entry, dict) else entry"),
    ('task heading in English only', "PLAN_TASK_HEADING = re.compile(r'([Tt][Aa][Ss][Kk]|任务)", "PLAN_TASK_HEADING = re.compile(r'([Tt][Aa][Ss][Kk])"),
    ('only the first digit of a task number read', "PLAN_TASK_HEADING = re.compile(r'([Tt][Aa][Ss][Kk]|任务)[ \\t]*([0-9]+)')", "PLAN_TASK_HEADING = re.compile(r'([Tt][Aa][Ss][Kk]|任务)[ \\t]*([0-9])')"),
    ('task heading case kept', "PLAN_TASK_HEADING = re.compile(r'([Tt][Aa][Ss][Kk]|任务)", "PLAN_TASK_HEADING = re.compile(r'(Task|任务)"),
    ('task runs past a heading of its level', '            open_ = [task for task in open_ if task[3] < level]', '            open_ = [task for task in open_ if task[3] <= level]'),
    ('task runs past any heading', '            open_ = [task for task in open_ if task[3] < level]', '            pass'),
    ('task ended by a deeper heading', '            open_ = [task for task in open_ if task[3] < level]', '            open_ = []'),
    ('label value unread taken as empty', '            current[1][kind] = value  # None', "            current[1][kind] = value or ''  # None"),
    ('label left unread not noted', "        if reason:\n            notes.append(f'line {number}: {current[0]}", "        if False:\n            notes.append(f'line {number}: {current[0]}"),
    ('state label ignored', "        if kind == 'state':\n            current[2] = value\n", "        if kind == 'state':\n            continue\n"),
    ('Chinese labels not read', "PLAN_TASK_LABELS = dict(PLAN_TRACE_COLUMNS, state=PLAN_COLUMNS['state'])", "PLAN_TASK_LABELS = dict({kind: {word for word in words if word.isascii()} for kind, words in PLAN_TRACE_COLUMNS.items()}, state={'state', 'status'})"),
    ('heading tasks left out of the trace', '    tasks.extend(headed)\n', ''),
    ('every heading task counted as stepped', 'notes, sum(task[4] for task in tasks)', 'notes, len(tasks)'),
    ('marker on the page not noted', "    if any(kind == 'marker' for _, _, kind in plan_page(text)[0]):\n        notes = notes + [", '    if False:\n        notes = notes + ['),
    ('missing page not noted', "        return {'page': page, 'tasks': 0, 'notes': ['the page does not exist'],", "        return {'page': page, 'tasks': 0, 'notes': [],"),
    ('declared plans alone give no report', '    if not plans and not unmarked and not declared:', '    if not plans and not unmarked:'),
    ('declared notes block the check', "    return {'ready': all(not plan['problems'] for plan in plans), 'plans': plans, 'unmarked': unmarked,\n            **({'declared'", "    return {'ready': all(not plan['problems'] for plan in plans) and not any(plan['notes'] for plan in declared), 'plans': plans, 'unmarked': unmarked,\n            **({'declared'"),
    ('task count leaves out untraced', "    return {'page': page, 'tasks': trace['traced'] + len(trace['untraced']),", "    return {'page': page, 'tasks': trace['traced'],"),
    ('underline levels swapped', "(1 if underline.group(1)[0] == '=' else 2,", "(2 if underline.group(1)[0] == '=' else 1,"),
    ('row ID read raw', "    shown = PLAN_IGNORABLE.sub('', plan_shown_text(cell) if shown is None else shown).strip()", '    shown = cell.strip()'),
    ('break of dashes only', "PLAN_BREAK = re.compile(r' {0,3}([-*_])", "PLAN_BREAK = re.compile(r' {0,3}([-])"),
    ('escaped backtick opens a code span', "    r'\\\\[^\\n]|(?<!`)(`{1,80})", "    r'(?<!`)(`{1,80})"),
    ('markers left on an unread line', "        rest = rest[prefix.end():].lstrip(' ')", '        break'),
    ('escaped pipe parts cells', "return len(re.split(r'(?<!\\\\)\\|', row))", "return len(re.split(r'\\|', row))"),
    ('leading pipe counted as a cell', "    row = line.lstrip(' \\t').rstrip(' \\t\\v\\f').removeprefix('|')\n", "    row = line.lstrip(' \\t').rstrip(' \\t\\v\\f')\n"),
    ('trailing pipe counted as a cell', "    row = row[:-1] if row.endswith('|') and not row.endswith('\\\\|') else row\n", ''),
    ('stops in any block', '                    if what in PLAN_HEADING_KINDS and (where in PLAN_HEADED_BLOCKS or number in heads)}', '                    if what in PLAN_HEADING_KINDS}'),
    ('a stop freezes nothing', "            open_.append([None, {}, '', stops[number], False, {}])\n", '            pass\n'),
    ('reading not resumed at a heading', 'open_ = [task for task in open_ if task[3] < level]', 'open_ = [task for task in open_ if task[3] < level or not task[0]]'),
    ('steps read after a stop', '        current = open_[-1] if open_ and open_[-1][0] and number not in steps else None', '        current = holding[-1] if holding and number not in steps else None'),
    ('paragraph indent kept on a label', "        line = lines[number - 1].lstrip(' \\t')  # Markdown", '        line = lines[number - 1]  # Markdown'),
    ('labels written otherwise not named', '            if plan_marked_label(lines, number):\n', '            if False:\n'),
    ('any word written as a label named', '[bool(found and plan_label_kind(found.group(1))) for found in (', '[bool(found) for found in ('),
    ('a label given twice not named', '        if kind in current[5]:', '        if False:'),
    ('a label given twice keeps the first', "        current[5][kind] = number\n        if kind == 'state':", "        current[5][kind] = number\n        if kind in current[1]:\n            continue\n        if kind == 'state':"),
    ('requirement label read', "        if kind is None or kind == 'requirement':", '        if kind is None:'),
    ('HTML runs past a blank line', '            if not region[1] and blank:\n                region = None', '            if False:\n                region = None'),
    ('HTML end ignored', '                if region[1] and re.search(region[1], line):', '                if False:'),
    ('a one-line HTML block kept open', '            if not (end and re.search(end, line[start:])):', '            if True:'),
    ('indented code runs on', '            if blank or plan_indent(line) >= 4:', '            if True:'),
    ('a quote not continued lazily', '            if region[1] is True and not blank and not plan_opener(line) and plan_item_column(line) is None:', '            if False:'),
    ('an opener continues a quote', '            if region[1] is True and not blank and not plan_opener(line) and plan_item_column(line) is None:', '            if region[1] is True and not blank and plan_item_column(line) is None:'),
    ('a quote opens closed', "            region = ('quote', not fence and plan_open_after(rest, False), (fence", "            region = ('quote', False, (fence"),
    ('a blank line keeps an item open', 'open_ if isinstance(open_, tuple) and open_[1] else False, fence, where)', 'open_, fence, where)'),
    ('an item not continued lazily', '            if open_ is True and not plan_opener(line) and plan_item_column(line) is None:', '            if False:'),
    ('an opener continues an item', '            if open_ is True and not plan_opener(line) and plan_item_column(line) is None:', '            if open_ is True and plan_item_column(line) is None:'),
    ('an item reaches only its marker', "    return marker + 1 if not expanded[marker:].strip(' \\t') or after >= 5 else marker + after", '    return marker + 1'),
    ('an item step not counted', "            if what == 'step':\n                out[plan_step_holder(stack, where)].add(number)\n            if plan_code", '            if plan_code'),
    ('a step inside an item not counted', "                if what == 'step':\n                    out[plan_step_holder(stack, where)].add(number)\n", ''),
    ('a table runs past an opener', '            if not blank and not plan_opener(line) and plan_item_column(line) is None and \\\n                    plan_indent(line) < 4:', '            if not blank and plan_item_column(line) is None and \\\n                    plan_indent(line) < 4:'),
    ('an underline ignored', '            if underline and titled:', '            if False:'),
    ('title lines kept as text', "                for at in paragraph:\n                    out['text'].pop(at, None)\n", ''),
    ('table widths not compared', ' and \\\n                    plan_table_width(header) == plan_table_width(line):', ':'),
    ('a table in a paragraph taken as its own', 'len(paragraph) == 1))', 'True))'),
    ('an opener continues a paragraph', '            if not plan_opener(line):\n                paragraph.append(number)', '            if True:\n                paragraph.append(number)'),
    ('headings written with # not read', "            out['headings'][number] = (len(atx.group(1)), (atx.group(2) or '').strip())\n", ''),
    ('a backtick fence with backticks after it', "    return found.group(1) if found and not (found.group(1)[0] == '`' and '`' in found.group(2)) else None", '    return found.group(1) if found else None'),
    ('code-span lines kept as text', "            for number, text in held:\n                out['text'].pop(number, None)\n", "            for number, text in held:\n                out['text'].pop(number if where == 'a link reference definition' else None, None)\n"),
    ('an underline reaches across blocks', "        inside = lazy or where == 'a quote'", "        inside = True or where == 'a quote'"),
    ('a continued title named a task', '        if continuing and what in PLAN_HEADING_KINDS and', '        if False and'),
    ('an empty item interrupts a paragraph', "                or item and line[item.end():].strip(' \\t')\n", '                or item\n'),
    ('any number interrupts a paragraph', '(not item.group(1)[0].isdigit() or int(item.group(1)[:-1]) == 1))', 'True)'),
    ('a lone tag interrupts a paragraph', '    if PLAN_HTML_BLOCK.match(line) or not interrupting and PLAN_HTML_LINE.match(line):', '    if PLAN_HTML_BLOCK.match(line) or PLAN_HTML_LINE.match(line):'),
    ('an underline keeps a paragraph open', "    if was_open and was_open != 'table' and PLAN_SETEXT.match(rest):\n        return False", '    if False:\n        return False'),
    ('a heading keeps a paragraph open', "    if not rest.strip(' \\t') or PLAN_ATX.match(rest) or PLAN_BREAK.match(rest) or plan_fence_after(rest, None):\n        return False", "    if not rest.strip(' \\t'):\n        return False"),
    ('indented text opens a paragraph', '    if rest and plan_indent(inner) >= 4:\n        return was_open ', '    if rest and plan_indent(inner) >= 4:\n        return True '),
    ('underlined unread text not named', '            PLAN_SETEXT.match(plan_unwrapped(below)):', '            False:'),
    ('unread headings not named', "    if atx:\n        return 'a task heading' if", "    if False:\n        return 'a task heading' if"),
    ('unread rows not named', "    return f'a {shown} row' if shown else None\n", '    return None\n'),
    ('any first cell an ID', "    if re.fullmatch(r'[RST]-[0-9]+', shown):\n        return shown\n", '    if shown:\n        return shown\n'),
    ('a table in a paragraph read', '        if own:  # the table alone', '        if True:  # the table alone'),
    ('rows read from a bigger block', '            if len(read) == 1 and len(read[0][1]) == len(rows):', '            if read:'),
    ('subset notes on every line', '                          if at and plan_first_id(lines[int(at.group(1)) - 1])]', '                          if at]'),
    ('rows outside the subset not named', "        notes += [f'line {at}: a {plan_first_id(lines[at - 1])} {PLAN_OUTSIDE_ROW}' for at in rows\n                  if plan_first_id(lines[at - 1])]\n", ''),
    ('lines in blocks not named', "        notes.append(f'line {number}: {what} inside {where}", "        notes.append(f'line {number}: {what}"),
    ('a stop not said', "                     + ('; ' + PLAN_STOPPED if stop else ''))", '                     )'),
    ('notes not in line order', "    return {'page': page, 'tasks': trace['traced'] + len(trace['untraced']), 'notes': sorted(", "    return {'page': page, 'tasks': trace['traced'] + len(trace['untraced']), 'notes': list("),
    ('a label with no space before its value read', "(?:[ \\t]+(.*?))?[ \\t]*$')", "[ \\t]*(.*?)[ \\t]*$')"),
    ('a label with space inside its bold read', '\\*\\*([^\\s*:：](?:[^*:：]*[^\\s*:：])?)(?:([:：])\\*\\*', '\\*\\*([^*:：]+)(?:([:：])\\*\\*'),
    ('a colon after the bold not read', '(?:([:：])\\*\\*|\\*\\*([:：]))', '(?:([:：])\\*\\*|\\*\\*(\\b))'),
    ('a step written with x not counted', "PLAN_STEP = re.compile(r'(?![ \\t])' + PLAN_SPACE + r'*\\[(?:' + PLAN_SPACE + r'|[xX])\\]' + PLAN_SPACE + r'+\\S')", "PLAN_STEP = re.compile(r'(?![ \\t])' + PLAN_SPACE + r'*\\[(?:' + PLAN_SPACE + r')\\]' + PLAN_SPACE + r'+\\S')"),
    ('items numbered with ) not read', "PLAN_NATIVE_ITEM = re.compile(r' {0,3}([-+*]|[0-9]{1,9}[.)])", "PLAN_NATIVE_ITEM = re.compile(r' {0,3}([-+*]|[0-9]{1,9}[.])"),
    ('a formatted task heading not named', '            elif plan_shows_task(title):', '            elif False:'),
    ('a formatted task heading read on', "                open_.append([None, {}, '', level, False, {}])\n", ''),
    ('formatting kept in a heading named', 'plan_shown_text(text).strip())\n                or plan_settled(text)', 'text.strip())\n                or plan_settled(text)'),
    ('a formatted ID not named', "    shown = PLAN_IGNORABLE.sub('', plan_shown_text(cell) if shown is None else shown).strip()", "    shown = (shown or '').strip()"),
    ('link text not shown', "link.group(0).startswith('!') else link.group(1), text)", "link.group(0).startswith('!') else '', text)"),
    ('emphasis marks kept', "    text = re.sub(r'(?<!\\\\)[*_`~]', '', text)\n", ''),
    ('a definition kept in a title', '            titled = paragraph[plan_definition_lines([lines[at - 1] for at in paragraph]):]', '            titled = paragraph[:]'),
    ('a paragraph of definitions underlined', '            if underline and titled:', '            if underline:'),
    ('a fence in a list item read', "                    if held:  # code in a fence is an example and is not named\n                        region = ('list', column, False, fence, where)", "                    if False:  # code in a fence is an example and is not named\n                        region = ('list', column, False, fence, where)"),
    ('a fence in a quote named', "                    region = ('quote', False, fence)\n                    if held:", "                    region = ('quote', False, fence)\n                    if False:"),
    ('a fence opening an item read', '            stack = stack[1:]  # the blocks inside this item or footnote\n            fence = plan_fence_after(rest, None)\n', '            stack = stack[1:]  # the blocks inside this item or footnote\n            fence = None\n'),
    ('a fence never closes', '        return None if closes else fence', '        return fence'),
    ('a nested quote not looked into for a fence', '            rest, open_, opened = rest[quote.end():], False, opened + 1\n            kept.append(None)\n            continue\n', '            break\n'),
    ('a nested item not looked into for a fence', '        if not item or open_ is True and not plan_opener(rest):\n            break', '        if True:\n            break'),
    ('a fence outlives its nested quote', "            if not re.match(r' {0,3}>', inner):\n                return None, False", "            if not re.match(r' {0,3}>', inner):\n                return state, True"),
    ('a fence outlives its nested item', '        if plan_indent(expanded) < column:\n            return None, False', '        if False:\n            return None, False'),
    ('a fence in a quote line read', '                stack, rest, what, open_ = plan_enter(stack, quoted, region[1])\n                fence = plan_fence_after(rest, None) if', '                stack, rest, what, open_ = plan_enter(stack, quoted, region[1])\n                fence = None if'),
    ('definition lines kept as text', "            for number, text in held:\n                out['text'].pop(number, None)\n", "            for number, text in held:\n                out['text'].pop(None if where == 'a link reference definition' else number, None)\n"),
    ('a definition over lines not seen', "    start = re.compile(r'[ \\t]*\\n?[ \\t]*').match(text, label.end()).end()", "    start = re.compile(r'[ \\t]*').match(text, label.end()).end()"),
    ('a title over lines not seen', "    gap = re.compile(r'[ \\t]*\\n?[ \\t]*').match(text, end).end()", "    gap = re.compile(r'[ \\t]*').match(text, end).end()"),
    ('a definition whose name starts with ^ left out', "not label.group(1).strip(' \\t\\n\\r\\f\\v') or \\\n", "not label.group(1).strip(' \\t\\n\\r\\f\\v') or label.group(1).startswith('^') or \\\n"),
    ('character references kept', "    text = re.sub(r'(?<!\\\\)' + PLAN_ENTITY.pattern, lambda found: html.unescape(found.group(0)), text)\n", ''),
    ('indented code continues a table', '            if not blank and not plan_opener(line) and plan_item_column(line) is None and \\\n                    plan_indent(line) < 4:', '            if not blank and not plan_opener(line) and plan_item_column(line) is None:'),
    ('a fence-shaped line ends a paragraph', '    return bool(PLAN_ATX.match(line) or PLAN_BREAK.match(line) or plan_fence_after(line, None)', "    return bool(PLAN_ATX.match(line) or PLAN_BREAK.match(line) or PLAN_FENCE.match(line.lstrip(' '))"),
    ('a comment ends at its first >', "    text = re.sub(r'<!--.*?-->', '', plan_without_code(text), flags=re.S)\n", '    text = plan_without_code(text)\n'),
    ('HTML blocks not looked over', '        for offset, what in plan_html_shown(block):', '        for offset, what in []:'),
    ('an HTML heading over lines not named', "r'(.*?)(?:</h\\1\\s*>|(?=<h[1-6](?=[\\s/>]|$))|\\Z)', re.I | re.S)", "r'(.*?)(?:</h\\1\\s*>|(?=<h[1-6](?=[\\s/>]|$))|\\Z)', re.I)"),
    ('an HTML block keeps its first line only', "                if region[2] == 'HTML':\n                    html_blocks[-1][1] = number", '                if False:\n                    html_blocks[-1][1] = number'),
    ('an HTML heading over lines does not stop', "            heads |= {number} if what in PLAN_HEADING_KINDS and where == 'HTML' else set()\n", ''),
    ('an item interrupts an open paragraph', '        if not item or open_ is True and not plan_opener(rest):', '        if not item:'),
    ('a long fence needs its full length', 'len(found.group(1)) >= min(len(fence), 255) and', 'len(found.group(1)) >= len(fence) and'),
    ('a heading tag must close', "r'(.*?)(?:</h\\1\\s*>|(?=<h[1-6](?=[\\s/>]|$))|\\Z)', re.I | re.S)", "r'(.*?)(?:</h\\1\\s*>|(?=<h[1-6](?=[\\s/>]|$)))', re.I | re.S)"),
    ('HTML in blocks not looked over', '    blocks += plan_contained_html(contained, covered)\n', ''),
    ('HTML in blocks keeps quote markers', "                rest = re.sub(r'^ {0,3}>[ \\t]?', '', rest, count=1)\n            rest = rest.lstrip(' \\t')", "                pass\n            rest = rest.lstrip(' \\t')"),
    ('HTML in blocks reads its own > as a marker', "        if current:  # a later line loses only the quote markers and indent of the block's first line\n            rest = text\n", "        if current:  # a later line loses only the quote markers and indent of the block's first line\n            rest = plan_unwrapped(text)\n"),
    ('HTML in blocks runs past a blank line', "            if where != current[2] or not end and (number != current[0][-1] + 1 or not rest.strip(' \\t')):", '            if where != current[2] or not end and number != current[0][-1] + 1:'),
    ('a comment in a block looked over', "            if not re.match(r' {0,3}<!--', rest):  # a comment", '            if True:  # a comment'),
    ('a quoted line not kept for HTML', "                contained.append((number, quoted, 'a quote'))\n                region", '                region'),
    ('an item line not kept for HTML', '                contained.append((number, inner, where))\n', ''),
    ('a heading runs over the next heading tag', "r'(.*?)(?:</h\\1\\s*>|(?=<h[1-6](?=[\\s/>]|$))|\\Z)', re.I | re.S)", "r'(.*?)(?:</h\\1\\s*>|\\Z)', re.I | re.S)"),
    ('HTML in a block continues lazily', "    if isinstance(was_open, tuple):  # HTML runs to a blank line, or to the line holding its end\n        return False if was_open[1] and re.search(was_open[1], rest) or not was_open[1] and not rest.strip(' \\t') \\\n            else was_open\n", ''),
    ('HTML in a block is a paragraph', "    end = plan_html_start(rest, was_open)\n    if end is not None:\n        return False if end and re.search(end, rest[rest.index('<') + 2:]) else ('html', end)\n", ''),
    ('HTML in a block never ends', "        return False if was_open[1] and re.search(was_open[1], rest) or not was_open[1] and not rest.strip(' \\t') \\\n            else was_open", '        return was_open'),
    ('a lazy quote line continues HTML', '            if region[1] is True and not blank', '            if region[1] and not blank'),
    ('a lazy item line continues HTML', '            if open_ is True and not plan_opener(line) and plan_item_column(line) is None:', '            if open_ and not plan_opener(line) and plan_item_column(line) is None:'),
    ('a comment in a block ends at a blank line', "        return False if was_open[1] and re.search(was_open[1], rest) or not was_open[1] and not rest.strip(' \\t') \\\n            else was_open", "        return False if not rest.strip(' \\t') or was_open[1] and re.search(was_open[1], rest) else was_open"),
    ('a blank line in an item ends its comment', 'open_ if isinstance(open_, tuple) and open_[1] else False, fence, where)', 'False, fence, where)'),
    ('a contained comment ends at a blank line', "            if where != current[2] or not end and (number != current[0][-1] + 1 or not rest.strip(' \\t')):", "            if where != current[2] or number != current[0][-1] + 1 or not rest.strip(' \\t'):"),
    ('an ID in HTML not named', "        start = block.rfind('\\n', 0, at[shown.start()]) + 1  # named on the line its first character is written on\n        found.append((start, f'a {shown.group(0)} row'))\n", '        pass\n'),
    ('an ID inside a tag is named', "        if piece.group(0).startswith('<'):  # a block or cell ends", '        if False:  # a block or cell ends'),
    ('a heading tag in a paragraph not named', "            out['unread'].append((number, what, 'HTML'))\n    out['unread'] = sorted", "            pass\n    out['unread'] = sorted"),
    ('a heading tag in a paragraph does not stop', '            heads |= {number} if what in PLAN_HEADING_KINDS else set()\n', ''),
    ('a heading tag in a code span is named', "        block = plan_without_code('\\n'.join(text for _, text in group))", "        block = '\\n'.join(text for _, text in group)"),
    ('a checkbox in HTML is a step', '    while not isinstance(open_, tuple) and not PLAN_BREAK', '    while not PLAN_BREAK'),
    ('a no-break space makes a line blank', "    for number, line in enumerate(lines, 1):\n        blank = not line.strip(' \\t')", '    for number, line in enumerate(lines, 1):\n        blank = not line.strip()'),
    ('a heading tag in a table row not named', "    groups = paragraphs + [[(at, lines[at - 1])] for _, _, held, _ in out['tables'] for at in held] + \\\n", '    groups = paragraphs + \\\n'),
    ('a heading tag in a contained comment named', 'contained if n not in covered] + lazies):', 'contained] + lazies):'),
    ('a character reference in an ID not decoded', "        shown = PLAN_IGNORABLE.sub('', html.unescape(piece.group(0)) if piece.group(0).startswith('&') else piece.group(0))\n", "        shown = PLAN_IGNORABLE.sub('', piece.group(0))\n"),
    ('formatting in an ID splits it', "                text.append(' '), at.append(piece.start())\n            continue\n", "                pass\n            text.append(' '), at.append(piece.start())\n            continue\n"),
    ('cells joined before an ID', "                text.append(' '), at.append(piece.start())\n            continue\n", '                pass\n            continue\n'),
    ('a heading line not scanned for tags', "        [[(at, lines[at - 1])] for at in out['headings']]  # a row", '        []  # a row'),
    ('a stop on a heading line ignored', '        if number in stops:  # also', "        if number in stops and number not in native['headings']:  # also"),
    ('an ID over lines named on its last line', 'at[shown.start()]) + 1  # named on the line', 'at[shown.end() - 1]) + 1  # named on the line'),
    ('a closed nested item still counts', "            if plan_indent(rest) < width and (column == PLAN_NOTE or rest.strip(' \\t')):\n                break  # a line of white space ends a footnote, but not a list item\n            rest = rest.expandtabs(4)[width:]", '            rest = rest.expandtabs(4)[min(width, plan_indent(rest)):]'),
    ('a form feed after pre is not raw', "r'<(?:script|pre|style|textarea)(?:[ \\t\\v\\f>]|$)', r'(?ai)", "r'<(?:script|pre|style|textarea)(?:[ \\t>]|$)', r'(?ai)"),
    ('a > in a quoted value ends a tag', 'PLAN_TAG_TEXT = r\'<(?:[^>=]|=\\s*"[^"]*"|=\\s*\\\'[^\\\']*\\\'|=(?!\\s*["\\\']))*>\'', "PLAN_TAG_TEXT = r'<[^>]*>'"),
    ('a comment in HTML text not skipped whole', "    pieces = marks + r'<!--.*?-->|' + PLAN_TAG_TEXT", '    pieces = marks + PLAN_TAG_TEXT'),
    ('a row without pipes in a block not named', '    shown = plan_first_id(rest) if row else None  # also a row without pipes', "    shown = plan_first_id(rest) if row and '|' in rest else None  # also a row without pipes"),
    ('a table in a block stays a paragraph', "            plan_table_width(header) == plan_table_width(rest):\n        return 'table'\n", '            plan_table_width(header) == plan_table_width(rest):\n        return True\n'),
    ('a table in a block needs no equal width', "    if was_open is True and '|' in header + rest and PLAN_DELIMITER_LINE.fullmatch(rest) and \\\n            plan_table_width(header) == plan_table_width(rest):", "    if was_open is True and '|' in header + rest and PLAN_DELIMITER_LINE.fullmatch(rest) and \\\n            True:"),
    ('the line above in a block not passed', '    return contained[-2][1] if len(contained) > 1 and contained[-2][0] == contained[-1][0] - 1 and \\', "    return '' if len(contained) > 1 and contained[-2][0] == contained[-1][0] - 1 and \\"),
    ('a block in a contained table keeps the table', '            rest, open_, opened = rest[quote.end():], False, opened + 1\n', "            rest, open_, opened = rest[quote.end():], open_ if open_ == 'table' else False, opened + 1\n"),
    ('a heading tag in a lazy line not named', 'contained if n not in covered] + lazies):', 'contained if n not in covered]):'),
    ('a label after a form left open not named', "(paragraph[left:], 'a paragraph after", "([], 'a paragraph after"),
    ('the line that leaves a form open not read', "defined + block.count('\\n', 0, left) + 1", "defined + block.count('\\n', 0, left)"),
    ('a line in a quote stands alone for code', '        if number - 1 != last:', '        if True:'),
    ('a blank line does not end a run of lines in a quote', "        last = number if text.strip(' \\t') else None", '        last = number'),
    ('an opener nothing closes hides what follows', " and \\\n                {'`': '`', '[': ']', '<': '>'}[text[index]] in text[index + 1:]:", ':'),
    ('a bare address leaves the backtick', '        if PLAN_BARE_ADDRESS.match(text, index) or \\\n                found and', '        if found and'),
    ('a bare address in a link not looked at', "                found and text[index] in '![' and PLAN_BARE_ADDRESS.search(found.group(0)):", '                False:'),
    ('a tag over lines taken as settled', "(tag if tag and '\\n' not in tag.group(0) else None)", 'tag'),
    ('a tag not settled', "PLAN_SETTLED.match(text, index) or (tag if tag and '\\n' not in tag.group(0) else None)", 'PLAN_SETTLED.match(text, index)'),
    ('an unclosed code run taken as text', "        elif (text[index] in '`['", "        elif (text[index] in '['"),
    ('an unclosed [ taken as text', "        elif (text[index] in '`['", "        elif (text[index] in '`'"),
    ('an unclosed < taken as text', "or re.match(r'<[A-Za-z/!?]', text[index:index + 2])) and", 'or False) and'),
    ('<?> taken as settled', '|<[A-Za-z][^\\s<>`"\\\'\\[\\]]*>|\'', '|<[^\\s<>`"\\\'\\[\\]]*>|\''),
    ('a comment on one line not settled', '|<!--(?!-?>)(?:(?!--)[^\\n])*-->', ''),
    ('a backtick in a link destination settled', '(?:\\([ \\t]*[^\\s()<>`\\\\]*', '(?:\\([ \\t]*[^\\s()<>\\\\]*'),
    ('a quote in a link destination left open', '(?:\\([ \\t]*[^\\s()<>`\\\\]*', '(?:\\([ \\t]*[^\\s()<>`"\\\'\\\\]*'),
    ('a backtick in a link title settled', '"[^"`<\\\\\\n]*"', '"[^"<\\\\\\n]*"'),
    ('a [text] before ( settled', "|(?![\\[(]))')  # [text]", "|)')  # [text]"),
    ('a heading with a form left open not named', "                or plan_settled(text)[0] is not None and re.search('[0-9]', text))", '                )'),
    ('an ID with a form left open not named', '    maybe = PLAN_MAYBE_ID.search(cell) if plan_settled(cell)[0] is not None else None', '    maybe = None'),
    ('any cell may hold an ID', 'PLAN_MAYBE_ID.search(cell) if plan_settled(cell)[0] is not None else None', 'PLAN_MAYBE_ID.search(cell)'),
    ('an image shows its description', "lambda link: '' if link.group(0).startswith('!') else link.group(1), text)", 'lambda link: link.group(1), text)'),
    ('white space other than ASCII ends a destination', 'ord(text[end]) > 0x20:  # only', 'not text[end].isspace() and ord(text[end]) > 0x1f:  # only'),
    ('a title ends at a backslash before a line ending', 'r\'"(?:[^"\\\\]|\\\\[\\s\\S])*"|', 'r\'"(?:[^"\\\\]|\\\\.)*"|'),
    ('a definition label ends at a backslash before a line ending', "r'\\[((?:[^\\[\\]\\\\]|\\\\[\\s\\S]){0,1000})\\]:'", "r'\\[((?:[^\\[\\]\\\\]|\\\\.){0,1000})\\]:'"),
    ('a label of other white space names no definition', "label.group(1).strip(' \\t\\n\\r\\f\\v')", 'label.group(1).strip()'),
    ('a label in a definition not named', "((paragraph[:defined], 'a link reference definition'),", "((paragraph[:0], 'a link reference definition'),"),
    ('a start like a definition settled', '        return 0, []\n    code, index = [], 0', '        pass\n    code, index = [], 0'),
    ('a definition label of any length', "            len(label.group(1).encode('utf-8', 'replace')) > 1000:", '            False:'),
    ('a definition label counted in characters', "len(label.group(1).encode('utf-8', 'replace')) > 1000", 'len(label.group(1)) > 1000'),
    ('a definition label of 1000 refused', "[\\s\\S]){0,1000})\\]:'", "[\\s\\S]){0,999})\\]:'"),
    ('a number in HTML needs its semicolon', "|&#?\\w+;?|' + (r'", "|&#?\\w+;|' + (r'"),
    ('a step in a quote not kept', "                if what == 'step':\n                    out['quoted_steps'].add(number)\n", ''),
    ('a row in HTML inside a paragraph not named', 'block, cell.start() if cell else 0) if cell or not inline else []:', 'block) if not inline else []:'),
    ('any ID in a paragraph named', 'block, cell.start() if cell else 0) if cell or not inline else []:', 'block):'),
    ('marks kept in an inline cell', "        if inline and piece.group(0)[0] in '[]*_~`\\\\':\n            continue\n", ''),
    ('a heading in HTML keeps references without ;', 'for title in (heading.group(2), html.unescape(heading.group(2)))]', 'for title in (heading.group(2),)]'),
    ('a line break in a heading joins words', "plan_shown_text(PLAN_LINE_BREAK.sub(' ', title))", 'plan_shown_text(title)'),
    ('a label over lines not named', '    for line in lines[number - 1:number + 2]:', '    for line in lines[number - 1:number]:'),
    ('a label after a line break not named', '    for at in breaks[1:] if broken else breaks:', '    for at in [] if broken else breaks[:1]:'),
    ('a plain label named', '        if any(shown) and (at or not written):', '        if any(shown):'),
    ('a label in a form not followed not named', '        if open_ is not None:  # what would show', '        if False:  # what would show'),
    ('a formatted label in a quote not named', '        if what not in PLAN_HEADING_KINDS and plan_marked_label(lines, number):  # what may look like an ID, too\n', '        if False:\n'),
    ('a formatted label after an open form not named', '                if what not in PLAN_HEADING_KINDS and plan_marked_label(lines, number):\n', '                if False:\n'),
    ('a tag alone named with the label below it', '    if len(held) > 1 and not plan_shown_text(held[0]).strip():', '    if False:'),
    ('a tab after a quote marker counted from it', "                quoted = re.sub(r'^ {0,3}> ?', '', line.expandtabs(4))\n", "                quoted = re.sub(r'^ {0,3}>[ \\t]?', '', line)\n"),
    ('a list item ends at a blank line', "(column == PLAN_NOTE or rest.strip(' \\t'))", 'True'),
    ('a lazy line closes its blocks', "            return stack, rest, 'lazy', open_\n", '            pass\n'),
    ('HTML goes on past its block', "            return stack, rest, 'lazy', open_\n        open_ = False\n", "            return stack, rest, 'lazy', open_\n"),
    ('a thematic break opens items', ' and not PLAN_BREAK.match(rest):\n        quote', ':\n        quote'),
    ('a numbered step counted', '        if bullet and plan_step(rest):', '        if plan_step(rest):'),
    ('a step in a quote not held by a task', "native['stops'], native['steps'] | native['quoted_steps']", "native['stops'], native['steps']"),
    ('indented HTML in a block is HTML', '    if rest and plan_indent(inner) >= 4:\n        return was_open  #', '    if False:\n        return was_open  #'),
    ('code that goes on after a colon named', "        if re.search(r'[:：][`\\s]*[^`\\s]', text[start:end]):\n", '        if False:\n'),
    ('a label word further on named', "            forms.append(re.sub(r'[^\\w:：]|_', ' ', rough))", "            forms.append(re.sub(r'(?is)^.*?(?=state|status|first)|[^\\w:：]|_', ' ', rough))"),
    ('a numbered line continues a quote', '            if region[1] is True and not blank and not plan_opener(line) and plan_item_column(line) is None:', '            if region[1] is True and not blank and not plan_opener(line):'),
    ('a numbered line continues an item', '            if open_ is True and not plan_opener(line) and plan_item_column(line) is None:', '            if open_ is True and not plan_opener(line):'),
    ('a numbered line continues a table', '            if not blank and not plan_opener(line) and plan_item_column(line) is None and \\\n                    plan_indent(line) < 4:', '            if not blank and not plan_opener(line) and \\\n                    plan_indent(line) < 4:'),
    ('code in inline HTML blanked', "re.sub(r'[<>&*_~\\\\\\[\\]]', '.', text[start:end])", "' ' * (end - start)"),
    ('code in inline HTML taken for tags', "re.sub(r'[<>&*_~\\\\\\[\\]]', '.', text[start:end])", 'text[start:end]'),
    ('emphasis marks in code taken for emphasis', "re.sub(r'[<>&*_~", "re.sub(r'[<>&"),
    ('brackets in code taken for a link', "\\\\\\[\\]]', '.', text[start:end])", "\\\\]', '.', text[start:end])"),
    ("code in a link's text taken for markup", "                code += [(index + span.start(), index + span.end()) for span in re.finditer('`[^`]+`', found.group(0))]", '                pass'),
    ('code in a heading taken for markup', "'', plan_without_code(text), flags=re.S)", "'', text, flags=re.S)"),
    ('a heading tag in code gives a level', 'plan_stop_level(lines, number, written.get(number, lines[number - 1]))', 'plan_stop_level(lines, number, lines[number - 1])'),
    ('a backtick in HTML hides a heading level', 'plan_stop_level(lines, number, written.get(number, lines[number - 1]))', 'plan_stop_level(lines, number, plan_without_code(lines[number - 1]))'),
    ('a line break in code taken for one', "    text = plan_without_code('\\n'.join(held))", "    text = '\\n'.join(held)"),
    ('a tag in a comment or attribute ends a heading', '*(heading.finditer(plain) if plain != block else [])', '*[]'),
    ('a title over lines in a block judged by its last line', "            title = ' '.join(plan_unwrapped(text) for text in lines[begun - 1:number])\n", '            title = lines[number - 1]\n'),
    ('a title in a quote starts on each line', "                begun = begun if continuing else number\n                unread(number, 'a quote'", "                begun = number\n                unread(number, 'a quote'"),
    ('a title in an item starts on each line', '                begun = begun if continuing else number\n                unread(number, where, column, continuing', '                begun = number\n                unread(number, where, column, continuing'),
    ('HTML ended by a tag outside ASCII', "r'<(?:script|pre|style|textarea)(?:[ \\t\\v\\f>]|$)', r'(?ai)", "r'<(?:script|pre|style|textarea)(?:[ \\t\\v\\f>]|$)', r'(?i)"),
    ('HTML started by a tag outside ASCII', 'line, re.I | re.A):  # only ASCII letters', 'line, re.I):  # only ASCII letters'),
    ('a task heading word outside ASCII', "PLAN_TASK_HEADING = re.compile(r'([Tt][Aa][Ss][Kk]|任务)", "PLAN_TASK_HEADING = re.compile(r'(?i)(task|任务)"),
    ('wide space kept in shown text', "    return re.sub(r'[^\\S\\n]', ' ', PLAN_IGNORABLE.sub('', re.sub(r'\\\\(.)', r'\\1', text)))", "    return (PLAN_IGNORABLE.sub('', re.sub(r'\\\\(.)', r'\\1', text)))"),
    ('a character without room kept in shown text', "    return re.sub(r'[^\\S\\n]', ' ', PLAN_IGNORABLE.sub('', re.sub(r'\\\\(.)', r'\\1', text)))", "    return re.sub(r'[^\\S\\n]', ' ', (re.sub(r'\\\\(.)', r'\\1', text)))"),
    ('a character without room kept in an HTML ID', "        shown = PLAN_IGNORABLE.sub('', html.unescape(piece.group(0)) if piece.group(0).startswith('&') else piece.group(0))\n", "        shown = (html.unescape(piece.group(0)) if piece.group(0).startswith('&') else piece.group(0))\n"),
    ('a character without room kept in a row ID', "    shown = PLAN_IGNORABLE.sub('', plan_shown_text(cell) if shown is None else shown).strip()", '    shown = (plan_shown_text(cell) if shown is None else shown).strip()'),
    ('a row ID with a character without room not named', '                    if shown and cells[0] is not None and cells[0].strip() != shown:', '                    if False:'),
    ('a step after a stop not counted for adopt', '        if number in steps and holding:\n', '        if number in steps and holding and open_[-1][0]:\n'),
    ('each stop of the highest level', '    return min(levels, default=1)', '    return 1'),
    ('a stop of the lowest level on its line', '    return min(levels, default=1)', '    return max(levels, default=1)'),
    ('a stop without a level taken for the lowest', '    return min(levels, default=1)', '    return min(levels, default=6)'),
    ('an underline gives a stop no level', 'if below and not atx else []', 'if False else []'),
    ('a break under a heading gives its level', 'if below and not atx else []', 'if below else []'),
    ('code on a later quote line read as a block', "                if plan_code(rest, open_):\n                    region = ('quote'", "                if False:\n                    region = ('quote'"),
    ('code on a later item line read as a block', "                if plan_code(rest, open_):\n                    region = ('list'", "                if False:\n                    region = ('list'"),
    ('code starting a quote read as a block', "            if plan_code(rest, False):\n                unread(number, 'indented code')\n            elif", "            if False:\n                unread(number, 'indented code')\n            elif"),
    ('code starting an item read as a block', "            if plan_code(rest, False):\n                unread(number, 'indented code')\n                continue", "            if False:\n                unread(number, 'indented code')\n                continue"),
    ('code after a quoted table read as a block', "    return open_ in (False, 'table') and", '    return open_ is False and'),
    ('more text of a paragraph taken for code', "    return open_ in (False, 'table') and", '    return'),
    ('rare white space in a delimiter row refused', "PLAN_DELIMITER_LINE = re.compile(r'[ \\t]*\\|?(?:[ \\t\\v\\f]*:?-+:?[ \\t\\v\\f]*\\|)*[ \\t\\v\\f]*:?-+:?[ \\t\\v\\f]*\\|?[ \\t\\v\\f]*')", "PLAN_DELIMITER_LINE = re.compile(r'[ \\t]*\\|?(?:[ \\t]*:?-+:?[ \\t]*\\|)*[ \\t]*:?-+:?[ \\t]*\\|?[ \\t]*')"),
    ('a control taken for white space after a box', "PLAN_SPACE = r'[^\\S\\v\\x1c-\\x1f\\x85]'", "PLAN_SPACE = r'\\s'"),
    ('only a space after a box', "PLAN_SPACE = r'[^\\S\\v\\x1c-\\x1f\\x85]'", "PLAN_SPACE = r' '"),
    ('a box without text counted', "PLAN_STEP = re.compile(r'(?![ \\t])' + PLAN_SPACE + r'*\\[(?:' + PLAN_SPACE + r'|[xX])\\]' + PLAN_SPACE + r'+\\S')", "PLAN_STEP = re.compile(r'(?![ \\t])' + PLAN_SPACE + r'*\\[(?:' + PLAN_SPACE + r'|[xX])\\]' + PLAN_SPACE + r'*')"),
    ('an escaped box not counted', "    text = re.sub(r'\\\\([\\[\\]])', r'\\1', PLAN_ENTITY.sub(lambda found: html.unescape(found.group(0)), text))", '    text = (PLAN_ENTITY.sub(lambda found: html.unescape(found.group(0)), text))'),
    ('a character reference by a box not read', "    text = re.sub(r'\\\\([\\[\\]])', r'\\1', PLAN_ENTITY.sub(lambda found: html.unescape(found.group(0)), text))", "    text = re.sub(r'\\\\([\\[\\]])', r'\\1', text)"),
    ('code starting an item taken for a box', "PLAN_STEP = re.compile(r'(?![ \\t])' + PLAN_SPACE + r'*\\[(?:' + PLAN_SPACE + r'|[xX])\\]' + PLAN_SPACE + r'+\\S')", "PLAN_STEP = re.compile(r'[ \\t]*' + PLAN_SPACE + r'*\\[(?:' + PLAN_SPACE + r'|[xX])\\]' + PLAN_SPACE + r'+\\S')"),
    ('a fence ended by a line with rare white space', "            not found.group(2).strip(' \\t')\n", '            not found.group(2).strip()\n'),
    ('an ID in a header not named', '        shown = plan_first_id(lines[header - 1])\n        if shown:\n', '        shown = plan_first_id(lines[header - 1])\n        if False:\n'),
    ('parentheses of a target without a limit', '            if depth > 32:', '            if False:'),
    ('parentheses of a target one short', '            if depth > 32:', '            if depth > 31:'),
    ('list items opened without a limit', '        if opened >= PLAN_NEST:', '        if False:'),
    ('a box in the item at the limit not counted', "'step' if opened == PLAN_NEST and kept", "'step' if False and kept"),
    ('a box in a quote at the limit counted', 'kept and kept[-1] not in (None, PLAN_NOTE) and bullet', 'kept and bullet'),
    ('quotes not counted toward the limit', '            rest, open_, opened = rest[quote.end():], False, opened + 1\n', '            rest, open_, opened = rest[quote.end():], False, opened\n'),
    ('the first quote not counted toward the limit', 'plan_enter([], quoted, False, 1)', 'plan_enter([], quoted, False)'),
    ('a page with a NUL character read', "    lines = [] if '\\x00' in text else plan_lines(text)", '    lines = plan_lines(text)'),
    ('a NUL character not named', "    if '\\x00' in text:\n        notes.append", '    if False:\n        notes.append'),
    ('a form feed after a lone tag not seen', "+ r')[ \\t\\f]*$', re.ASCII)", "+ r')[ \\t]*$', re.ASCII)"),
    ('any white space after a lone tag', "+ r')[ \\t\\f]*$', re.ASCII)", "+ r')\\s*$', re.ASCII)"),
    ('an indented divider makes a table', 'PLAN_DELIMITER_LINE.fullmatch(line) and plan_indent(line) < 4 and', 'PLAN_DELIMITER_LINE.fullmatch(line) and'),
    ('a number that goes on read', 'plan_runs_on(after) or PLAN_MAY_HIDE.match(after) or PLAN_IGNORABLE.match(after)', 'PLAN_MAY_HIDE.match(after) or PLAN_IGNORABLE.match(after)'),
    ('formatting after a number read over', 'plan_runs_on(after) or PLAN_MAY_HIDE.match(after) or PLAN_IGNORABLE.match(after)', 'plan_runs_on(after) or PLAN_IGNORABLE.match(after)'),
    ('a character without room after a number read over', 'plan_runs_on(after) or PLAN_MAY_HIDE.match(after) or PLAN_IGNORABLE.match(after)', 'plan_runs_on(after) or PLAN_MAY_HIDE.match(after)'),
    ('a number going on with an accented letter read', "kind in ('Lu', 'Ll', 'Lt', 'Lm')", "bool(re.match('[A-Za-z]', after))"),
    ('a number going on with a wide digit read', "kind[:1] in ('M', 'N')", "bool(re.match('[0-9]', after))"),
    ('a number followed by Chinese text not read', "return after[:1] == '_' or", "return bool(re.match(r'\\w', after)) or"),
    ('a number that goes on called formatting', "if plan_runs_on(after) else 'written with formatting'", "if False else 'written with formatting'"),
    ('a footnote read as a paragraph', '    if note:\n        return PLAN_NOTE', '    if False:\n        return PLAN_NOTE'),
    ('a footnote continues a paragraph', ' or PLAN_FOOTNOTE.match(line) or plan_html_start', ' or plan_html_start'),
    ('a footnote kept open by white space', "if blank and line and where == 'a footnote' and", 'if False and'),
    ('a nested footnote kept open by white space', "(column == PLAN_NOTE or rest.strip(' \\t'))", "rest.strip(' \\t')"),
    ('white space in an item not followed into it', '                stack = plan_kept(stack, line.expandtabs(4)[column:])[0] if line else stack\n', ''),
    ('a footnote name taken for text', ' or PLAN_FOOTNOTE.match(rest)', ''),
    ('a footnote holds lines indented two columns', "('a footnote', 4) if", "('a footnote', 2) if"),
    ('a nested footnote holds lines indented two columns', 'width = 4 if column', 'width = 2 if column'),
    ('a fence in a nested footnote holds lines indented two columns', 'inner.expandtabs(4), 4 if column', 'inner.expandtabs(4), 2 if column'),
    ('a footnote name with a space', '\\[\\^[^\\] \\t\\r', '\\[\\^[^\\]\\t\\r'),
    ('a heading in a footnote stops nothing', "('a quote', 'a list item', 'a footnote')  # blocks", "('a quote', 'a list item')  # blocks"),
    ('a title in a footnote not underlined', "where in ('a list item', 'a footnote') and \\", "where == 'a list item' and \\"),
    ('a number going on with a Latin letter without case read', " or 'LATIN ' in unicodedata.name(after[0], '')", ''),
    ('a number going on with an ordinal sign read', "after[0] in '\\xaa\\xba' or ", ''),
    ('a label that may look like an ID named as a row', '        if what not in PLAN_HEADING_KINDS and plan_marked_label(lines, number):  # what may look like an ID, too\n', '        if not what and plan_marked_label(lines, number):  # what may look like an ID, too\n'),
    ('a label in a definition that may look like an ID named as a row', '                if what not in PLAN_HEADING_KINDS and plan_marked_label(lines, number):\n', '                if not what and plan_marked_label(lines, number):\n'),
    ('any white space dropped at the ends of a table row', "    row = line.lstrip(' \\t').rstrip(' \\t\\v\\f').removeprefix('|')\n", "    row = line.strip().removeprefix('|')\n"),
    ('a form feed dropped before a table row', "    row = line.lstrip(' \\t').rstrip(' \\t\\v\\f').removeprefix('|')\n", "    row = line.lstrip(' \\t\\v\\f').rstrip(' \\t\\v\\f').removeprefix('|')\n"),
    ('a form feed kept after a table row', "    row = line.lstrip(' \\t').rstrip(' \\t\\v\\f').removeprefix('|')\n", "    row = line.lstrip(' \\t').rstrip(' \\t').removeprefix('|')\n"),
    ('a pipe alone is a table row', '    if not row:\n        return 0\n', ''),
    ('a source tag goes on a paragraph', '|section|source|', '|section|'),
    ('a search tag interrupts a paragraph', '|section|source|', '|search|section|source|'),
    ('a control character not looked past', "                            '\\x01-\\x08\\x0e-\\x1f\\x7f-\\x9f\\ufffe\\uffff]')", "                            ']')"),
    ('a quote anywhere in a tag holds a value', 'PLAN_TAG_TEXT = r\'<(?:[^>=]|=\\s*"[^"]*"|=\\s*\\\'[^\\\']*\\\'|=(?!\\s*["\\\']))*>\'', 'PLAN_TAG_TEXT = r\'<(?:[^>"\\\']|"[^"]*"|\\\'[^\\\']*\\\')*>\''),
    ('a line outside a table named as a row', '    shown = plan_first_id(rest) if row else None', '    shown = plan_first_id(rest)'),
    ('a table in a quote not followed', "unread(number, 'a quote', continuing=continuing, table=open_ == 'table')", "unread(number, 'a quote', continuing=continuing, table=False)"),
    ('a table in an item not followed', "unread(number, where, column, continuing=continuing, table=open_ == 'table')", "unread(number, where, column, continuing=continuing, table=False)"),
    ('a header in a quote or item not named', "row = table is not False or bool(inside and PLAN_DELIMITER_LINE.fullmatch(plan_unwrapped(below)))", 'row = table is not False'),
    ('a lazy header not taken for a table', '    if lazies and lazies[-1][0] == contained[-1][0] - 1:\n', '    if False:\n'),
]


def stale(source, mutations=None):
    """Names of the mutations whose piece does not occur exactly once in this wiki.py source."""
    return [name for name, old, _ in (MUTATIONS if mutations is None else mutations) if source.count(old) != 1]


def _copy(root, into):
    shutil.copytree(root, into, ignore=shutil.ignore_patterns('.git', '__pycache__', '.pytest_cache'))
    return into


def _plan_tests(copy):
    """The exit code of the plan tests in COPY and the end of what they printed."""
    done = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_plan_sections.py'],
                          cwd=copy, capture_output=True, text=True)
    return done.returncode, (done.stdout + done.stderr)[-2000:]


def run(root, mutations=None, workers=None):
    """Apply each mutation to a copy of ROOT and run the plan tests.

    Returns {'caught': [...], 'survived': [...], 'stale': [...], 'baseline_failure': None}. The plan tests first run
    on every copy without a mutation; if they fail there, no mutation is run, nothing counts as caught and
    'baseline_failure' holds their exit code and the end of their output, because a failure would then say nothing about a mutation."""
    root = Path(root)
    mutations = MUTATIONS if mutations is None else mutations
    original = (root / TARGET).read_text(encoding='utf-8')
    gone = set(stale(original, mutations))
    todo = [(name, old, new) for name, old, new in mutations if name not in gone]
    workers = max(1, min(workers or max(1, (os.cpu_count() or 2) // 2), len(todo) or 1))
    outcome = {}
    names = [name for name, _, _ in mutations]
    with tempfile.TemporaryDirectory(prefix='pws-mutations-') as scratch:
        copies = [_copy(root, Path(scratch) / f'copy-{index}') for index in range(workers)]
        with concurrent.futures.ThreadPoolExecutor(workers) as pool:
            baseline = list(pool.map(_plan_tests, copies))
        failed = next((f'exit code {code}\n{output}' for code, output in baseline if code != 0), None)
        if failed is not None:
            return {'caught': [], 'survived': [], 'stale': [name for name in names if name in gone],
                    'baseline_failure': failed}

        def work(index):
            copy = copies[index]
            for name, old, new in todo[index::workers]:
                (copy / TARGET).write_text(original.replace(old, new), encoding='utf-8', newline='\n')
                outcome[name] = _plan_tests(copy)[0] != 0
            (copy / TARGET).write_text(original, encoding='utf-8', newline='\n')
        with concurrent.futures.ThreadPoolExecutor(workers) as pool:
            list(pool.map(work, range(workers)))
    return {'caught': [name for name in names if outcome.get(name) is True],
            'survived': [name for name in names if outcome.get(name) is False],
            'stale': [name for name in names if name in gone], 'baseline_failure': None}


def verdict(found):
    return 1 if found['survived'] or found['stale'] or found['baseline_failure'] is not None else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--workers', type=int)
    args = parser.parse_args(argv)
    found = run(args.root, workers=args.workers)
    if found['baseline_failure'] is not None:
        print('BASELINE the plan tests fail without any mutation, so no mutation was run:')
        print(found['baseline_failure'])
    for name in found['stale']:
        print('STALE', name)
    for name in found['survived']:
        print('SURVIVED', name)
    print(f"{len(found['caught'])}/{len(MUTATIONS)} caught, {len(found['survived'])} survived, {len(found['stale'])} stale")
    return verdict(found)


if __name__ == '__main__':
    sys.exit(main())
