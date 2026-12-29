"""Reads the plans a project marks or names, their tables, rows and task sections, and lists what they lack; `check`
prints the result of plan_sections."""
from __future__ import annotations

from datetime import date
from html import unescape
import html
import itertools
from pathlib import Path
import re
import subprocess
import time
import unicodedata
from urllib.parse import quote

from .base import (
    HISTORY_UNAVAILABLE, history_git, history_refusal, kept, local, text, where, words)


PLAN_OPEN, PLAN_CLOSE = '<!-- pws:plan -->', '<!-- /pws:plan -->'
PLAN_STATES = {'proposed': 'proposed', 'accepted': 'accepted', 'in source': 'in source', 'deployed': 'deployed',
               'verified': 'verified', 'dropped': 'dropped', '提议': 'proposed', '已接受': 'accepted',
               '已入源码': 'in source', '已部署': 'deployed', '已验证': 'verified', '已放弃': 'dropped'}
PLAN_STATE = re.compile('(' + '|'.join(sorted(map(re.escape, PLAN_STATES), key=len, reverse=True)) +
                        r')(?=$|[\s(（,，;；:：.。—-])')
PLAN_HEADINGS = {'plan', 'plans', 'roadmap', '计划', '规划', '路线图'}
PLAN_COLUMNS = {'acceptance': {'acceptance', 'acceptance criteria', '验收', '验收标准'},
                'state': {'state', 'status', '状态'}, 'evidence': {'evidence', '证据', '依据'}}
PLAN_FENCE = re.compile(r'(`{3,}|~{3,})(.*)$')
PLAN_DELIMITER = re.compile(r'\s*:?-+:?\s*', re.ASCII)  # Markdown white space is ASCII
PLAN_ATX = re.compile(r' {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$')
PLAN_SETEXT = re.compile(r' {0,3}(=+|-+)[ \t]*$')
PLAN_HTML_BLOCK = re.compile(r' {0,3}</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h1|h2|h3|h4|h5|h6|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|p|param|section|source|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul)(?:[ \t\v\f>]|/>|$)', re.I | re.A)  # cmark-gfm's list: a space character, > or />; ASCII case only
PLAN_CONTAINER = re.compile(r' {0,3}(?:>[ \t]?|(?:[-*+]|\d{1,9}[.)])[ \t]+)')
PLAN_TITLE = r'(?:[ \t]+(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\((?:\\.|[^()\\])*\)))?[ \t]*'
PLAN_LABEL = r'(?:\\.|[^\[\]\\])'  # a character of link text or a label: escaped, or not a bracket
PLAN_TARGET_CHAR = r'(?:\\.|[^\s()\\])'
PLAN_TARGET_NEST = PLAN_TARGET_CHAR
for _ in range(3):  # parentheses balanced three deep; a deeper destination is reported where it matters
    PLAN_TARGET_NEST = r'(?:' + PLAN_TARGET_CHAR + r'|\((?:' + PLAN_TARGET_NEST + r')*\))'
PLAN_TARGET = r'(?:<(?:\\.|[^<>\n\\])*>|(?!<)' + PLAN_TARGET_NEST + r'+)'
PLAN_INLINE_IMAGE = re.compile(r'(?<!\\)!\[' + PLAN_LABEL + r'*\]\([ \t]*(' + PLAN_TARGET + ')' + PLAN_TITLE + r'\)')
PLAN_DEFINITION = re.compile(r' {0,3}\[(' + PLAN_LABEL + r'+)\]:[ \t]*(<(?:\\.|[^<>\n\\])*>|(?!<)\S+)' + PLAN_TITLE + r'$')
PLAN_DEFINITION_ALONE = re.compile(r' {0,3}(\[' + PLAN_LABEL + r'+\]:)[ \t]*$')  # a label waiting for its destination
PLAN_PICTURE_LABEL = '\x00'  # prefix of a reference label whose target an image can show
PLAN_RAW_BLOCK = re.compile(r' {0,3}(?:<(pre|script|style|textarea)(?:[ \t\v\f>]|$)|(<\?)|(<!\[CDATA\[)|(<![A-Za-z]))', re.I | re.A)  # cmark folds ASCII case only
PLAN_COMMENT = re.compile(r'<!--(?:-?>|[\s\S]*?-->)')  # <!--> and <!---> are empty comments
PLAN_TAG = re.compile(r'<(?:([A-Za-z][A-Za-z0-9-]*)((?:\s+[A-Za-z_:][\w.:-]*(?:\s*=\s*(?:"[^"]*"|\'[^\']*\'|'
                      r'[^\s"\'=<>`]+))?)*)\s*/?|/[A-Za-z][A-Za-z0-9-]*\s*)>', re.ASCII)  # a closing tag has no attributes
PLAN_HTML_LINE = re.compile(r' {0,3}(?:' + PLAN_TAG.pattern + r')[ \t\f]*$', re.ASCII)  # a whole tag and nothing else
PLAN_ATTRIBUTE = re.compile(r'\s+([A-Za-z_:][\w.:-]*)(?:\s*=\s*("[^"]*"|\'[^\']*\'|[^\s"\'=<>`]+))?', re.ASCII)
PLAN_ENTITY = re.compile(r'&(?:#[0-9]{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});')
PLAN_REFERENCE_IMAGE = re.compile(r'!\[(' + PLAN_LABEL + r'*)\](?:\[(' + PLAN_LABEL + r'*)\]|(?![\[(]))')
PLAN_PUNCTUATION = set('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~')
PLAN_PICTURE, PLAN_CODE_OPEN, PLAN_CODE_CLOSE = '\ufffc', '\ue000', '\ue001'
PLAN_ESCAPED = {'*': '\ue002', '_': '\ue003'}  # escaped emphasis marks, shown but not emphasis
PLAN_LINK_TEXT = r'((?:' + PLAN_LABEL + r'|\[' + PLAN_LABEL + r'*\])*)'
PLAN_INLINE_LINK = re.compile(r'\[' + PLAN_LINK_TEXT + r'\]\([ \t]*' + PLAN_TARGET + r'?' + PLAN_TITLE + r'\)')
PLAN_REFERENCE_LINK = re.compile(r'\[' + PLAN_LINK_TEXT + r'\](?:\[(' + PLAN_LABEL + r'*)\]|(?![\[(]))')
PLAN_FILTERED_TAGS = {'title', 'textarea', 'style', 'xmp', 'iframe', 'noembed', 'noframes', 'script', 'plaintext'}
PLAN_HIDDEN_HTML = re.compile(r'<\?[\s\S]*?\?>|<![A-Za-z][^>]*>|<!\[CDATA\[[\s\S]*?\]\]>')
PLAN_ROW = re.compile(r' {0,3}\|')
PLAN_LIST_ITEM = re.compile(r' *([-+*]|\d{1,9}[.)])(?: {1,4}(?! )|$)')
PLAN_ITEM_CODE = re.compile(r' *([-+*]|\d{1,9}[.)]) {5,}\S')  # an item whose content starts as indented code
PLAN_ITEM_PREFIX = re.compile(r' *(?:[-+*]|\d{1,9}[.)])(?: {1,4}(?! ))')  # a list marker and the spaces after it
PLAN_DELIMITER_LINE = re.compile(r'[ \t]*\|?(?:[ \t\v\f]*:?-+:?[ \t\v\f]*\|)*[ \t\v\f]*:?-+:?[ \t\v\f]*\|?[ \t\v\f]*')
PLAN_SPACE = r'[^\S\v\x1c-\x1f\x85]'  # white space GitHub shows as such; it replaces other controls
PLAN_STEP = re.compile(r'(?![ \t])' + PLAN_SPACE + r'*\[(?:' + PLAN_SPACE + r'|[xX])\]' + PLAN_SPACE + r'+\S')
PLAN_TRACE_COLUMNS = {'scenario': {'scenario', 'scenarios', '场景'}, 'first check': {'first check', '先写的检查'},
                      'stage and gate': {'stage and gate', '阶段和门'}, 'requirement': {'requirement', '需求'}}
PLAN_TRACE_NAMES = {'scenario': 'scenarios', 'first check': 'first check', 'stage and gate': 'stage and gate'}
PLAN_FEEDBACK_COLUMNS = {'task': {'task', '任务'}, 'finding': {'finding', '验证中发现'}, 'feedback': {'feedback', '反哺'},
                         'user': {'user', '使用者'}}
PLAN_FEEDBACK_NAME = re.compile(  # what a cell outside the subset shows of such a name, with brackets of a link, a mark * and a number that math raises
    r'(?i)[\s\[]*(' + '|'.join(sorted(word for words in PLAN_FEEDBACK_COLUMNS.values() for word in words)) +
    r')(?:\s*(?:[\[\]*]|\$\^\{?\w*\}?\$))*\s*')
PLAN_FEEDBACK = re.compile(  # what a feedback row decides: nothing, or what it does to which requirements and scenarios
    r'(?i:none)|不反哺|((?i:add|tighten|loosen)|补充|收紧|放宽) ?([RS]-[0-9]+(?:(?:、|[,，] ?)[RS]-[0-9]+)*)')
PLAN_AGREED = re.compile(r'(?i)([0-9]{4}-[0-9]{2}-[0-9]{2}) (?:agreed|同意)')
PLAN_LANDED = ('in source', 'deployed', 'verified')
# a test, file or command named in one word with two letters or digits; a placeholder is not a name
PLAN_CHECK_NAME = re.compile(r'(?!(?i:tbd|tba|todo|none|n/a)(?=[:,]|$))(?=(?:[^A-Za-z0-9:,\s]*[A-Za-z0-9]){2})'
                             r'[A-Za-z0-9][\w./()-]*(?=[:,]|$)')
PLAN_RUN = re.compile(r': failed at [0-9a-f]{7,40}, passed at [0-9a-f]{7,40}$')
PLAN_SCENARIO = re.compile(r'(?is)given .+ when .+ then .+|假如.+当.+那么.+')
PLAN_TASK_HEADING = re.compile(r'([Tt][Aa][Ss][Kk]|任务)[ \t]*([0-9]+(?:\.[0-9]+)*)')
PLAN_MAY_HIDE = re.compile(r'[*`~&<\[\\]')  # after a number: formatting, which may hide what it goes on as
PLAN_TASK_LABEL = re.compile(  # **Label:** value or **Label**: value, the value after white space
    r' {0,3}\*\*([^\s*:：](?:[^*:：]*[^\s*:：])?)(?:([:：])\*\*|\*\*([:：]))(?:[ \t]+(.*?))?[ \t]*$')
PLAN_LABEL_START = re.compile(r'([^:：]{1,40}?) ?[:：]')  # what a line shows, its white space made single
PLAN_FOOTNOTE = re.compile(r' {0,3}\[\^[^\] \t\r\n\x00]+\]:[ \t]*')  # [^name]: which GitHub shows at the page's end
PLAN_NATIVE_ITEM = re.compile(r' {0,3}([-+*]|[0-9]{1,9}[.)])(?=[ \t]|$)')  # a list item's marker
PLAN_TAG_TEXT = r'<(?:[^>=]|=\s*"[^"]*"|=\s*\'[^\']*\'|=(?!\s*["\']))*>'  # a tag, a > in a quoted value, after =, not ending it
PLAN_TAG_PART = re.compile(r'<|[^<>=]+|=\s*"[^"]*"|=\s*\'[^\']*\'|=(?!\s*["\'])')  # a part of a tag before its >
PLAN_LINE_BREAK = re.compile(r'(?i)<br(?=[\s/>])' + PLAN_TAG_TEXT[1:])
PLAN_HEADING_KINDS = ('a heading', 'a task heading')
PLAN_STOPPED = ('no label or step after it is read up to the next heading of its level or above, or the next task '
                'heading, that the reader reads')
PLAN_BRACKETED = r'\[((?:[^\[\]`<\\\n]|`[^`\n]+`)*)\]'  # brackets that hold only text and code
PLAN_PLAIN_LINK = (r'!?' + PLAN_BRACKETED + r'(?:\([ \t]*(?:[^\s()<>`\\]+(?:[ \t]+"[^"`<\\\n]*")?[ \t]*|'
                   r'(?<=[ \t])"[^"`<\\\n]*"[ \t]*)?\)'
                   r'|\[[^\[\]`<\\\n]*\]|(?![\[(]))')  # [text](destination "title"), [text][label] or [text]
PLAN_SETTLED = re.compile(  # an escape, code span, link, comment or autolink that surely closes on its own line
    r'\\[^\n]|(?<!`)(`{1,80})(?!`)[^\n]*?(?<!`)\1(?!`)|<!--(?!-?>)(?:(?!--)[^\n])*-->|<[A-Za-z][^\s<>`"\'\[\]]*>|'
    + PLAN_PLAIN_LINK)
PLAN_BARE_ADDRESS = re.compile(r'(?i)(?:https?://|ftp://|www\.)[^\s<`\[\\]*([`\[\\]?)')  # one GitHub links takes these too
# what may show an ID when a link or tag the reader does not follow parts it, as [T](a_(b))-1 does
PLAN_MAYBE_ID = r'(?:[{}]|&#?\w+;)(?:[^\w\s|-].*?)?(?:-|&#?\w+;)(?:[^\w\s|].*?)?[0-9]+'  # {}: the letters of the IDs
PLAN_NUL = 'a NUL character, for which GitHub shows the whole page as plain text; the reader reads nothing on it'
PLAN_NOTE = 'footnote'  # stands for a footnote among the blocks plan_enter keeps
PLAN_NEST = 99  # cmark-gfm opens a list item on a line only while fewer blocks than this were opened on it
PLAN_HEADED_BLOCKS = ('a quote', 'a list item', 'a footnote')  # blocks GitHub shows headings inside
PLAN_OUTSIDE_ROW = ('row in a table outside the plan subset, which the trace leaves out; a plan table starts and ends '
                    'each row, its header and divider included, with |')
PLAN_BREAK = re.compile(r' {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$')  # a thematic break
PLAN_TASK_LABELS = dict(PLAN_TRACE_COLUMNS, state=PLAN_COLUMNS['state'])
PLAN_TRACE_SCOPE = ("Each task's scenarios, first check and stage and gate (R-21), and for a landed task (in source, deployed "
                    "or verified) with any of them its feedback decision and what a feedback row lacks (R-22), reported only: the exit code and ready do not depend on them. "
                    "Tasks with none of the three are listed as untraced.")
PLAN_DECLARED_SCOPE = ('Pages the manifest names under plans, read whole without a marker and never changed: tasks '
                       'written as Task N headings or as T-n rows, and their trace. Reported only.')
PLAN_SCOPE = ('Shape of marked plan sections on pages a route cites: requirement rows with acceptance criteria, '
              'a diagram, task rows traced to those requirements with a known state and evidence once deployed or '
              'verified. Not whether the plan is right.')


def plan_text(cell):
    """Text without the emphasis delimiters that wrap the whole of it. A pair is taken off only when no delimiter of
    its kind is left inside, since GitHub may pair such a one with the closing run and show the opening one."""
    cell = cell.strip()
    wrapped = re.fullmatch(r'(\*\*|__|\*|_)(\S(?:.*\S)?)\1', cell)
    if not wrapped:
        return cell
    inner = plan_text(wrapped.group(2))
    return cell if wrapped.group(1)[0] in inner else inner


def plan_source(target):
    """Whether GitHub keeps an image target: a path or an http(s) URL. A target that is only a fragment or a
    query, or that names another scheme, is emptied, and the image shows nothing."""
    target = target.strip()
    if target.startswith('<') and target.endswith('>'):
        target = target[1:-1].strip()
    target = unescape(re.sub(r'\\([!-/:-@\[-`{-~])', r'\1', target)).strip()  # decoded, as GitHub reads it
    scheme = re.match(r'([A-Za-z][A-Za-z0-9+.-]*):', target)
    return bool(target) and target[0] not in '#?' and (not scheme or scheme.group(1).lower() in ('http', 'https'))


def plan_label(label):
    """A link label as GitHub matches it: inner white space collapsed to one space, case folded."""
    return ' '.join(label.split()).casefold()


def plan_is_img(tag):
    """An img element GitHub shows: an opening img tag with a src attribute, written on one line."""
    sources = [value.strip('"\'') for name, value in PLAN_ATTRIBUTE.findall(tag.group(2) or '') if name.lower() == 'src']
    return (tag.group(1) or '').lower() == 'img' and bool(sources) and plan_source(sources[0]) and '\n' not in tag.group(0)


PLAN_IMAGE_TAIL = re.compile(r'\([ \t]*(' + PLAN_TARGET + ')' + PLAN_TITLE + r'\)|\[(' + PLAN_LABEL + r'*)\]')


def plan_nested_image(text, at, references):
    """An image whose description holds balanced brackets: (end, whether it shows a picture), or None."""
    if not text.startswith('![', at):
        return None
    depth, index = 0, at + 1
    while index < len(text):
        char = text[index]
        if char == '\\':
            index += 2
            continue
        if char == '`':
            run = re.match(r'`+', text[index:]).group(0)
            close = text.find(run, index + len(run))
            index = close + len(run) if close >= 0 else index + len(run)
            continue
        if char == '[':
            depth += 1
        elif char == ']':
            depth -= 1
            if depth == 0:
                break
        index += 1
    else:
        return None
    tail = PLAN_IMAGE_TAIL.match(text, index + 1)
    if not tail:
        return None
    if tail.group(1) is not None:
        return tail.end(), plan_source(tail.group(1))
    label = plan_label(tail.group(2) or text[at + 2:index])
    if label not in references:
        return None
    return tail.end(), PLAN_PICTURE_LABEL + label in references


def plan_scan(text, references=frozenset()):
    """What Markdown text shows, read left to right as GitHub reads inline content: escapes, code spans (shown as
    written, between code marks), comments and tags (hidden), character references (decoded) and images (one
    picture mark each). Returns the shown text and the number of images."""
    shown, images, at = [], 0, 0
    while at < len(text):
        char = text[at]
        if char == '\\' and at + 1 < len(text) and text[at + 1] in PLAN_PUNCTUATION:
            shown.append(PLAN_ESCAPED.get(text[at + 1], text[at + 1]))
            at += 2
            continue
        if char == '`':
            run = re.match(r'`+', text[at:]).group(0)
            limit = re.compile(r'\n[ \t]*\n').search(text, at)
            close = re.compile(r'(?<!`)' + run + r'(?!`)').search(text, at + len(run), limit.start() if limit else len(text))
            if close:
                inner = text[at + len(run):close.start()].replace('\n', ' ')
                if len(inner) > 2 and inner[0] == ' ' and inner[-1] == ' ' and inner.strip():
                    inner = inner[1:-1]
                shown.append(PLAN_CODE_OPEN + inner + PLAN_CODE_CLOSE)
                at = close.end()
                continue
            shown.append(run)
            at += len(run)
            continue
        comment = PLAN_COMMENT.match(text, at) if text.startswith('<!--', at) else None
        if comment:
            at = comment.end()
            continue
        hidden = PLAN_HIDDEN_HTML.match(text, at) if char == '<' else None
        if hidden:
            at = hidden.end()
            continue
        tag = PLAN_TAG.match(text, at) if char == '<' else None
        if tag and (tag.group(1) or tag.group(0)[2:].rstrip('> \t\n')).lower() in PLAN_FILTERED_TAGS:
            shown.append(''.join(PLAN_ESCAPED.get(char, char) for char in tag.group(0)))  # GitHub shows it as text
            at = tag.end()
            continue
        if tag:
            if plan_is_img(tag):
                images += 1
                shown.append(PLAN_PICTURE)
            at = tag.end()
            continue
        entity = PLAN_ENTITY.match(text, at) if char == '&' else None
        if entity:
            shown.append(''.join(PLAN_ESCAPED.get(char, char) for char in unescape(entity.group(0))))
            at = entity.end()
            continue
        image = PLAN_INLINE_IMAGE.match(text, at) if char == '!' else None
        if image and not plan_source(image.group(1)):
            at = image.end()  # an image GitHub empties shows nothing
            continue
        reference = PLAN_REFERENCE_IMAGE.match(text, at) if char == '!' and not image else None
        nested = plan_nested_image(text, at, references) if char == '!' and not image and not reference else None
        if nested:
            at, shows = nested
            if shows:
                images += 1
                shown.append(PLAN_PICTURE)
            continue  # the inner image is part of the outer one's alt text
        if reference and plan_label(reference.group(2) or reference.group(1)) in references and \
                PLAN_PICTURE_LABEL + plan_label(reference.group(2) or reference.group(1)) not in references:
            at = reference.end()  # a defined image whose target GitHub empties shows nothing
            continue
        if image or reference and PLAN_PICTURE_LABEL + plan_label(reference.group(2) or reference.group(1)) in references:
            images += 1
            shown.append(PLAN_PICTURE)
            at = (image or reference).end()
            continue
        link = PLAN_INLINE_LINK.match(text, at) if char == '[' else None
        if not link and char == '[':
            link = PLAN_REFERENCE_LINK.match(text, at)
            if link and plan_label(link.group(2) or link.group(1)) not in references:
                link = None
        if link:
            inner, pictures = plan_scan(link.group(1), references)  # a link shows its text
            shown.append(inner)
            images += pictures
            at = link.end()
            continue
        shown.append(char)
        at += 1
    return ''.join(shown), images


def plan_plain(text, strip=True):
    """Shown text without the marks plan_scan leaves for code and escaped emphasis."""
    for mark, char in PLAN_ESCAPED.items():
        text = text.replace(char, mark)
    text = text.replace(PLAN_CODE_OPEN, '').replace(PLAN_CODE_CLOSE, '')
    return text.strip() if strip else text


def plan_visible(cell, marks=False, references=frozenset()):
    """What a table cell shows; with marks, code and escaped emphasis stay marked so emphasis is not taken off them."""
    text = plan_scan(cell, references)[0]
    return text if marks else plan_plain(text)


def plan_words(cell, references=frozenset()):
    """The shown text of a cell with emphasis around the whole of it taken off; code stays as written."""
    return plan_plain(plan_text(plan_visible(cell, marks=True, references=references)))


def plan_cells(line):
    """Cells of a table row that begins with a pipe; an escaped pipe stays in its cell. Only spaces and tabs are
    trimmed, as in Markdown."""
    line = line.strip(' \t')
    if line.startswith('|'):
        line = line[1:]
    if line.endswith('|') and not line.endswith('\\|'):
        line = line[:-1]
    return [cell.strip(' \t') for cell in re.split(r'(?<!\\)\|', line)]


def plan_delimiter(line, width):
    cells = plan_cells(line)
    return bool(PLAN_ROW.match(line)) and len(cells) == width and all(PLAN_DELIMITER.fullmatch(cell) for cell in cells)


def plan_definition(line):
    """A reference definition on the line, or None: a bare destination's parentheses must balance, as in Markdown."""
    found = PLAN_DEFINITION.match(line)
    if not found or found.group(2).startswith('<'):
        return found
    depth = 0
    for char in re.sub(r'\\.', '', found.group(2)):
        depth += (char == '(') - (char == ')')
        if depth < 0:
            return None
    return found if depth == 0 else None


def plan_lines(text):
    """Lines as Markdown splits them: only a line feed, a carriage return or both end a line."""
    lines = re.split(r'\r\n|\r|\n', text)
    return lines[:-1] if lines and lines[-1] == '' else lines


def plan_page(text):
    """The page as the plan reader sees it: (line number, text, kind) and the page's link reference labels.

    kind is 'md' for Markdown the reader reads, 'html' for a raw HTML block line (only img elements count),
    'marker' for a plan marker on a line of its own, 'mermaid' for a Mermaid block with content, and 'gap' for what
    is not read: code, lines indented four spaces or more, and comments. A fence is recognised at any indent, so an
    example inside a list item stays code. The reader may see less than GitHub shows, never more."""
    entries, references, fence, comment, html, blank, raw = [], set(), None, False, False, True, None
    defining = False  # the line before was a reference definition
    listing, blank_before = 0, True  # content indent of the list item the line may belong to; line before was blank
    quote_fence = None  # the fence of code open inside a block quote
    quote_hidden = False  # a comment or an HTML block opened inside the block quote
    unsure_comment = False  # a comment opened in a table row, which GitHub may show as text
    all_lines = plan_lines(text)
    split_open = None
    definitions = []  # (line number, label, target) of each definition line; label None for a title line under one
    for number, line in enumerate(all_lines, 1):
        label_above, split_open = split_open, None  # a definition label alone on the line before
        expanded = line.expandtabs(4)
        stripped = expanded.strip(' \t')  # a line of other white space is not blank in Markdown
        depth = len(expanded) - len(expanded.lstrip(' '))
        if comment:
            comment = '-->' not in line
            entries.append((number, '', 'unsure' if unsure_comment else 'gap'))
            unsure_comment = unsure_comment and comment
            continue
        if raw is not None:
            if raw.search(line):
                raw = None
            entries.append((number, '', 'gap'))  # a raw-text block, instruction, CDATA or declaration runs to its end
            blank = True
            continue
        if fence is not None:
            marker, mermaid, body, opened, base = fence
            if stripped and depth < base:
                entries.append((opened, '', 'gap'))  # the line leaves the list item, which closes the fence
                fence, blank = None, True
            else:
                closing = re.fullmatch(r' *(`{3,}|~{3,})[ \t]*', expanded[base:]) if depth - base < 4 else None
                if closing and closing.group(1)[0] == marker[0] and len(closing.group(1)) >= min(len(marker), 255):
                    entries.append((opened, '', 'mermaid' if mermaid and body else 'gap'))
                    fence, blank = None, True
                else:
                    fence = (marker, mermaid, body or bool(stripped), opened, base)
                    entries.append((number, '', 'code'))  # a line inside the code block
                continue
        item = PLAN_LIST_ITEM.match(expanded) if stripped and depth < listing + 4 and not html else None
        if item:
            listing = item.end() if expanded[item.end():].strip(' \t') else item.end(1) + 1  # where the item's content starts
        elif stripped and depth < listing + 4 and not html and PLAN_ITEM_CODE.match(expanded):
            listing = PLAN_ITEM_CODE.match(expanded).end(1) + 1
            entries.append((number, '', 'gap'))  # the item's content starts as indented code
            blank_before, blank = False, False
            continue
        elif stripped and depth < min(listing, 4) and blank_before:
            listing = 0  # a line after a blank line, indented less than the item's content, ends the list
        start = depth
        while not html and stripped and start < listing + 4 and PLAN_ITEM_PREFIX.match(expanded, start):
            start = PLAN_ITEM_PREFIX.match(expanded, start).end()  # where the content after the list markers starts
        if stripped and not html and depth < listing + 4 and expanded[start:start + 1] == '>':
            quoted = expanded[start + 1:].removeprefix(' ')  # the quote's content
            inset = len(quoted) - len(quoted.lstrip(' '))
            content = re.sub(r'^(?:[ ]*>[ ]?)+', '', expanded[start:])
            definition = plan_definition(content)
            split = bool(label_above and entries[-1][0] == label_above[0] and
                         plan_definition(label_above[1] + ' ' + content.strip(' \t')))
            closing = re.fullmatch(r' {0,3}(`{3,}|~{3,})[ \t]*', quoted)
            quote_opening = PLAN_FENCE.match(quoted, inset) if inset < 4 else None
            if quote_hidden:
                quoted = ''  # inside a comment or an HTML block that opened in this quote
            elif quote_fence is not None:
                if closing and closing.group(1)[0] == quote_fence[0] and len(closing.group(1)) >= min(len(quote_fence), 255):
                    quote_fence = None
                quoted = ''  # code inside the quote
            elif split:
                entries[-1], quoted = (label_above[0], '', 'split'), ''  # the destination is on this line
            elif definition:
                definitions.append((number, definition.group(1), definition.group(2), True))
                quoted = ''
            elif PLAN_DEFINITION_ALONE.match(content):
                split_open = (number, PLAN_DEFINITION_ALONE.match(content).group(1))  # shown, unless a destination follows
            elif quoted.lstrip(' ')[:1] == '<' or '<!--' in quoted:
                quote_hidden, quoted = True, ''  # HTML or a comment: the rest of the quote is not read
            elif start > depth or inset >= 4 or quoted.lstrip(' ')[:1] == '>' or PLAN_ITEM_PREFIX.match(quoted) \
                    or PLAN_ITEM_CODE.match(quoted):
                quoted = ''  # code or a nested container: not read
            elif quote_opening and not (quote_opening.group(1)[0] == '`' and '`' in quote_opening.group(2)):
                quote_fence, quoted = quote_opening.group(1), ''
            entries.append((number, quoted, 'split' if split else 'quote'))
            blank_before, blank, defining = False, False, False
            continue
        quote_fence, quote_hidden = None, False  # a line outside the quote ends it, and any code or HTML in it
        opening = None if html or depth >= listing + 4 else PLAN_FENCE.match(expanded, start)
        if opening and not (opening.group(1)[0] == '`' and '`' in opening.group(2)):
            info = opening.group(2).split()
            base = listing if start > depth or depth >= listing else 0  # the indent of the list item the fence is in
            fence = (opening.group(1), start < 4 and bool(info) and info[0] == 'mermaid', False, number, base)
            continue
        blank_before = not stripped
        if depth >= 4:
            entries.append((number, '', 'gap'))
            blank = False
            continue
        if expanded.strip() in (PLAN_OPEN, PLAN_CLOSE) and not html:
            entries.append((number, expanded.strip(), 'marker'))
            blank = False
            continue
        opened = PLAN_RAW_BLOCK.match(line)
        if opened and not html:
            end = re.compile('</(?:pre|script|style|textarea)>', re.I | re.A) if opened.group(1) else re.compile(
                re.escape('?>' if opened.group(2) else ']]>' if opened.group(3) else '>'))
            raw = None if end.search(line, opened.end()) else end
            entries.append((number, '', 'gap'))
            blank = raw is None
            continue
        visible = line
        unclosed = PLAN_COMMENT.sub('', re.sub(r'\\<|(`+)(?!`).*?(?<!`)\1(?!`)', '', line))  # not in code, not escaped
        inner = line
        while PLAN_CONTAINER.match(inner):
            inner = inner[PLAN_CONTAINER.match(inner).end():]
        if '<!--' in unclosed and not PLAN_ATX.match(inner):  # a heading is one line; its comment cannot open
            visible, comment = line[:line.rfind('<!--')], True
            if PLAN_ROW.match(line):  # in a table the comment is text; in a paragraph it runs to -->
                following = list(itertools.takewhile(lambda later: later.strip(' \t'), all_lines[number:]))
                if not any('-->' in later for later in following):
                    visible, comment = line, False  # never closed: shown as text either way
                else:
                    unsure_comment = True
        if stripped and not PLAN_COMMENT.sub('', visible).strip():
            entries.append((number, '', 'gap'))  # a comment ends a paragraph or a table
            blank = not html
            continue
        if html and not stripped:
            html = False
        elif not html and stripped and (PLAN_HTML_BLOCK.match(visible) or blank and PLAN_HTML_LINE.match(visible)):
            html = True
        definition = None if html or not (blank or defining) else plan_definition(PLAN_COMMENT.sub('', visible))
        contained = None if html or definition or start == depth else plan_definition(expanded[start:])
        if definition:
            definitions.append((number, definition.group(1), definition.group(2), False))
        elif contained:
            definitions.append((number, contained.group(1), contained.group(2), True))
        elif defining and stripped[:1] in ('"', "'", '('):
            definitions.append((number, None, None, False))  # a title under a definition: not read
        inner = expanded[start:] if start != depth else None
        split = bool(label_above and stripped and not html and entries[-1][0] == label_above[0] and
                     plan_definition(label_above[1] + ' ' + (visible if inner is None else inner).strip(' \t')))
        if split:
            entries[-1] = (label_above[0], '', 'split')  # the destination is on this line: read neither
        elif not html and not definition and not contained:
            alone = ((blank or defining) and PLAN_DEFINITION_ALONE.match(PLAN_COMMENT.sub('', visible)) or
                     inner is not None and PLAN_DEFINITION_ALONE.match(inner))
            split_open = (number, alone.group(1)) if alone else None
        defining = bool(definition) or split
        entries.append((number, '' if split or definitions and definitions[-1][0] == number else visible,
                        'split' if split else 'html' if html else 'md'))
        blank = not stripped or not html and bool(PLAN_ATX.match(visible) or re.fullmatch(r' {0,3}-{3,}[ \t]*', visible))
    lines, runs = plan_lines(text), []
    for found in definitions:
        if runs and runs[-1][-1][0] == found[0] - 1:
            runs[-1].append(found)
        else:
            runs.append([found])
    for run in runs:
        after = run[-1][0]  # index of the line after the run
        if after + 1 < len(lines) and lines[after].strip(' \t') and PLAN_DELIMITER_LINE.fullmatch(lines[after + 1]):
            continue  # GitHub shows definitions directly above a table header as text
        for _, label, target, contained in run:
            if label is None or plan_label(label) in references:
                continue  # the first definition of a label is the one GitHub uses
            references.add(plan_label(label))
            if plan_source(target) and not contained:
                references.add(PLAN_PICTURE_LABEL + plan_label(label))
    return entries, frozenset(references)


PLAN_REQUIREMENTS_NAMES = {'requirements', 'requirement', 'reqs', '需求', '关联需求'}
PLAN_COLUMN_NAME = re.compile(PLAN_FEEDBACK_NAME.pattern.replace(  # the same for the columns a plan's other tables are read by
    '|'.join(sorted(word for words in PLAN_FEEDBACK_COLUMNS.values() for word in words)),
    '|'.join(sorted({word for words in (PLAN_REQUIREMENTS_NAMES, *PLAN_COLUMNS.values(), *PLAN_TRACE_COLUMNS.values())
                     for word in words}))))
PLAN_SUBSET_DELIMITER = re.compile(r'\|(?:[ ]*:?-+:?[ ]*\|)+[ ]*')  # a delimiter row of the subset: pipes at both ends
PLAN_ANY_DELIMITER = re.compile(r'[ ]*\|?(?:[ ]*:?-+:?[ ]*\|)*[ ]*:?-+:?[ ]*\|?[ ]*')  # one GitHub may read as a delimiter
PLAN_SUBSET_FENCE = re.compile(r'(`{3,})([^`]*)')
PLAN_SUBSET_HEADING = re.compile(r'#{1,6}(?:[ ]+.*)?')
PLAN_SUBSET_ITEM = re.compile(r'([-*+]|[0-9]{1,9}[.)])[ ]{1,4}(\S.*)')
PLAN_SUBSET_BREAK = re.compile(r'([-*_])(?:[ ]*\1){2,}[ ]*')  # a thematic break
PLAN_SUBSET_UNDERLINE = re.compile(r'(?:=+|-+)[ ]*')  # a setext heading underline after a paragraph
PLAN_SUBSET_STARTS = re.compile(r'#{1,6}(?:[ ]|$)|[>|<]|`{3,}|~{3,}|\[[ xX]\][ ]|([-*+]|[0-9]{1,9}[.)])(?:[ ]|$)')  # blocks an item may not hold
PLAN_SUBSET_IMAGE = re.compile(r'!\[([^\[\]\\`*_<>&~$!]*)\]\(([^\s()<>\\]+)\)[ ]*')
PLAN_IMAGE_PATH = re.compile(r'(?:[\w.-]+/)*[\w-][\w.-]*\.(?:png|svg|jpg|jpeg|gif|webp)')
PLAN_DEVICE_NAMES = re.compile(r'(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?', re.I)
PLAN_CELL_PLAIN_BAD = {'[': 'a bracket that is not part of a link [text](path)', ']': 'a bracket that is not part of a link',
                       '<': 'a < (HTML or an autolink)', '\\': 'a backslash other than \\|', '*': 'an * (emphasis)',
                       '_': 'an _ (emphasis)', '~': 'a ~ (strikethrough)', '$': 'a $ (math)'}
PLAN_LFS_POINTER = b'version https://git-lfs.github.com/spec/v1'


def plan_code_span(text, at):
    """The code span starting at text[at] (a backtick run) as (content, end), or None if no run of equal length
    closes it. As in Markdown, one space comes off each end when both ends have one and the content is not all
    spaces, so x` R-1 ` shows as xR-1."""
    run = re.match(r'`+', text[at:]).group(0)
    if len(run) > 80:  # GitHub shows a longer run as text
        return None
    close = re.compile(r'(?<!`)' + run + r'(?!`)').search(text, at + len(run))
    if not close:
        return None
    content = text[at + len(run):close.start()]
    if content.startswith(' ') and content.endswith(' ') and content.strip(' '):
        content = content[1:-1]
    return content, close.end()


def plan_link(text, at):
    """The inline link [text](path) starting at text[at] as (shown text, end), or (None, reason). The text holds
    plain characters and code spans, no brackets; the path holds no white space, parentheses, angle brackets or
    backslashes, and there is no title."""
    shown, index = [], at + 1
    while index < len(text):
        char = text[index]
        if char == '`':
            code = plan_code_span(text, index)
            if code is None:
                return None, 'an unclosed code span, or a run of more than 80 backticks'
            shown.append(code[0])
            index = code[1]
            continue
        if char == ']':
            break
        if char == '[':
            return None, 'a link inside a link'
        problem = plan_plain_problem(text, index)
        if problem:
            return None, problem
        shown.append(char)
        index += 1
    else:
        return None, PLAN_CELL_PLAIN_BAD['[']
    target = re.compile(r'\]\(([^\s()<>\\]+)\)').match(text, index)
    if not target:
        return None, PLAN_CELL_PLAIN_BAD['[']
    return ''.join(shown), target.end()


def plan_plain_problem(text, index):
    """Why text[index] is not a plain character of the subset, or None."""
    char = text[index]
    if char in PLAN_CELL_PLAIN_BAD:
        return PLAN_CELL_PLAIN_BAD[char]
    if char == '!' and text[index + 1:index + 2] == '[':
        return 'an image in a cell'
    if char == '&' and PLAN_ENTITY.match(text, index):
        return 'a character reference such as &amp;'
    return None


def plan_cell(cell):
    """The text a table cell of the subset shows, as (text, None), or (None, reason): plain characters, code spans
    and inline links, nothing else."""
    shown, index = [], 0
    while index < len(cell):
        char = cell[index]
        if char == '`':
            code = plan_code_span(cell, index)
            if code is None:
                return None, 'an unclosed code span, or a run of more than 80 backticks'
            shown.append(code[0])
            index = code[1]
        elif char == '[':
            text, end = plan_link(cell, index)
            if text is None:
                return None, end
            shown.append(text)
            index = end
        else:
            problem = plan_plain_problem(cell, index)
            if problem:
                return None, problem
            shown.append(char)
            index += 1
    return ''.join(shown), None


def plan_row(line):
    """The raw cells of a subset table row: it starts and ends with a pipe, and \\| is a pipe inside a cell."""
    body = line.rstrip(' ')
    if not (body.startswith('|') and body.endswith('|') and len(body) > 1) or body.endswith('\\|'):
        return None
    return [cell.replace('\\|', '|').strip(' ') for cell in re.split(r'(?<!\\)\|', body[1:-1])]


PLAN_IGNORABLE = re.compile('[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e'
                            '\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufff8\U0001bca0-\U0001bca3'
                            '\U0001d173-\U0001d17a\U000e0000-\U000e0fff'  # Unicode Default_Ignorable_Code_Point
                            '\x01-\x08\x0e-\x1f\x7f-\x9f\ufffe\uffff]')  # control characters, which GitHub drops or shows as U+FFFD


def plan_has_content(text):
    """Whether text shows a character that is not white space, a control character, or a character Unicode
    says is ignored in display (PLAN_IGNORABLE, which holds the invisible format characters)."""
    return any(not (char.isspace() or unicodedata.category(char) in ('Cc', 'Zs', 'Zl', 'Zp')
                    or PLAN_IGNORABLE.match(char)) for char in text)


def plan_image_problem(path_text, page, root):
    """Why an image path does not name a picture file in the repository, or None. The path is relative, written
    with / and the exact case of each name, and each name on the way is a real directory or file, not a link."""
    if root is None or page is None:
        return 'an image the check cannot look up outside a repository'
    if not PLAN_IMAGE_PATH.fullmatch(path_text):
        return ('an image path must be relative, use / between names, and end in .png, .svg, .jpg, .jpeg, .gif '
                'or .webp')
    root = Path(root).resolve()
    folder = []
    for name in Path(page).parent.parts:  # the page's folder by name: a route may cite docs/x/../wiki/page.md
        if name == '..':
            if not folder:
                return 'an image on a page outside the repository'
            folder.pop()
        elif name != '.':
            folder.append(name)
    names = list(folder)
    for name in path_text.split('/'):  # resolved by name, as a browser resolves the path in a URL
        if name == '.':  # a browser drops it, so a later .. would climb past a different folder
            return "an image path with the name '.'"
        if name == '..':
            if not names:
                return 'an image path that leaves the repository'
            names.pop()
        else:
            names.append(name)

    def walk(parts):
        """The path from the repository root through parts, or a problem: each name exact, none a link."""
        current = root
        for name in parts:
            if name == '.' or name.endswith('.') or PLAN_DEVICE_NAMES.fullmatch(name):
                return None, f'an image path with the name {name!r}'
            try:
                present = {entry.name for entry in current.iterdir()}
            except OSError:
                return None, 'an image whose folder cannot be read'
            if name not in present:
                return None, f'an image file that is not in the repository: {path_text}'
            current = current / name
            if current.is_symlink() or getattr(current.lstat(), 'st_file_attributes', 0) & 0x400:  # 0x400: a junction
                return None, f'an image path through a link: {path_text}'
        return current, None

    for parts in (folder, names):  # the page's own folders, even those the path climbs out of, then the file
        current, problem = walk(parts)
        if problem:
            return problem
    if not current.is_file():
        return f'an image path that is not a file: {path_text}'
    try:
        with open(current, 'rb') as handle:
            head = handle.read(len(PLAN_LFS_POINTER))
    except OSError:
        return f'an image file that cannot be read: {path_text}'
    if head == PLAN_LFS_POINTER:
        return f'an image stored as a Git LFS pointer: {path_text}'
    return None


def plan_block(text, page=None, root=None, first=1):
    """Read the raw text of a marked plan block against the plan subset (see the plan section rules).
    Returns (tables, diagrams, problems): tables as (header, rows) of shown cell text, problems with page lines. A cell
    outside the subset is None in a row and '' in a header. In a feedback table a column known only by the name
    GitHub shows has that name and, but for the first, no cell read, a first cell is None only where it may show an ID
    F-n, and such a row with another number of cells has none read. In any other table such a column's name stays ''
    and the header, a PlanHeader, says what GitHub shows of it.
    first is the page line of the block's first line; page and root locate image files."""
    lines, problems, tables, diagrams = plan_lines(text), [], [], 0
    previous = 'blank'  # what the line before was: blank, paragraph, list, heading, table, fence, image

    def bad(index, what):
        problems.append(f'line {first + index}: {what}')

    def gap(index, kind):
        if previous != 'blank':
            bad(index, f'leave a blank line before the {kind}')

    marker = None

    index = 0
    while index < len(lines):
        line = lines[index]
        fence = PLAN_SUBSET_FENCE.fullmatch(line.rstrip(' '))
        if '\t' in line and not fence:
            bad(index, 'a tab: use spaces')
        if '\f' in line or '\v' in line:  # GitHub drops or replaces them, even in a code block's info string
            bad(index, 'a form feed or vertical tab')
        if not line.strip(' \t'):
            previous = 'blank'
        elif line[0] == ' ':
            bad(index, 'an indented line: start it at the first column')
            previous = 'paragraph'
        elif fence:
            gap(index, 'code block')
            run, info = fence.groups()
            if len(run) > 255:  # GitHub reads it as 255, so a shorter line than the opener closes it
                bad(index, 'a code fence of more than 255 backticks')
            closing = re.compile(r' {0,3}`{' + str(min(len(run), 255)) + r',}[ \t]*')
            end = next((later for later in range(index + 1, len(lines)) if closing.fullmatch(lines[later])), None)
            if end is None:
                bad(index, 'a code block that is not closed')
                break
            body = lines[index + 1:end]
            if re.split(r'[ \t]+', info.strip(' \t'))[0] == 'mermaid' and any(row.strip() for row in body):
                diagrams += 1
            index, previous = end + 1, 'fence'
            continue
        elif line.startswith('~~~'):
            bad(index, 'a ~~~ code block: use backticks')
            previous = 'fence'
        elif PLAN_SUBSET_HEADING.fullmatch(line):
            gap(index, 'heading')
            if '<!--' in line:
                bad(index, 'a comment: only the plan markers may be comments')
            previous = 'heading'
        elif PLAN_SUBSET_BREAK.fullmatch(line):
            bad(index, 'a thematic break')
            previous = 'paragraph'
        elif line.startswith('|'):
            gap(index, 'table')
            header = plan_row(line)
            delimiter = lines[index + 1] if index + 1 < len(lines) else ''
            if header is None or not PLAN_SUBSET_DELIMITER.fullmatch(delimiter) or \
                    len(plan_row(delimiter) or []) != len(header):
                bad(index, 'a table needs a header row and a delimiter row with the same number of cells, '
                           'each row starting and ending with |')
                index += 1
                while index < len(lines) and lines[index].startswith('|'):
                    index += 1
                previous = 'table'
                continue
            if len(header) > 100:  # GitHub has limits on table width; the subset stays far inside them
                bad(index, 'a table of more than 100 columns')
            names, rows, end = [], [], index + 2
            for cell in header:
                shown, problem = plan_cell(cell)
                if problem:
                    bad(index, f'{problem} in the header')
                names.append(shown or '')
            fed = plan_feedback_names(line)
            hidden = {at for at in fed if at and not names[at]}  # the first column holds the IDs, whatever its name
            names = [fed.get(at, name) for at, name in enumerate(names)]
            veiled = {at: name for at, name in plan_shown_names(line, PLAN_COLUMN_NAME).items()
                      if at < len(names) and not names[at]}
            names = PlanHeader(names, veiled) if veiled else names
            while end < len(lines) and lines[end].startswith('|'):
                if '\t' in lines[end]:
                    bad(end, 'a tab: use spaces')
                if '\f' in lines[end] or '\v' in lines[end]:
                    bad(end, 'a form feed or vertical tab')
                cells = plan_row(lines[end])
                if cells is None or len(cells) != len(header):
                    bad(end, f'a row needs {len(header)} cells, starting and ending with |')
                    if fed and plan_first_id(lines[end], 'F', True):
                        rows.append([None] * len(header))
                else:
                    row = []
                    for cell in cells:
                        shown, problem = plan_cell(cell)
                        if problem:
                            bad(end, problem)
                        row.append(None if len(row) in hidden else shown)
                    if fed and row[0] is None and not plan_first_id(lines[end], 'F', True):
                        row[0] = ''
                    rows.append(row)
                end += 1
            tables.append((names, rows))
            index, previous = end, 'table'
            continue
        elif PLAN_SUBSET_ITEM.fullmatch(line):
            item = PLAN_SUBSET_ITEM.fullmatch(line)
            if previous == 'list':
                if item.group(1)[-1] != marker:
                    bad(index, 'a list that changes its marker')
            else:
                gap(index, 'list')
            marker = item.group(1)[-1]
            if PLAN_SUBSET_STARTS.match(item.group(2)) or PLAN_SUBSET_BREAK.fullmatch(item.group(2)):
                bad(index, 'a list item that holds another block: keep items to one line of text')
            elif item.group(2).startswith('[') and plan_link(item.group(2), 0)[0] is None:
                bad(index, 'a list item that starts with [ but no link: it may be a reference definition')
            elif '<!--' in line:
                bad(index, 'a comment: only the plan markers may be comments')
            previous = 'list'
        elif PLAN_SUBSET_IMAGE.fullmatch(line):
            gap(index, 'image')
            problem = plan_image_problem(PLAN_SUBSET_IMAGE.fullmatch(line).group(2), page, root)
            if problem:
                bad(index, problem)
            else:
                diagrams += 1
            previous = 'image'
        elif line[0] in '><' or re.match(r'(?:[-*+]|[0-9]{1,9}[.)])(?: |$)', line) or line.startswith('!['):
            bad(index, 'a line that starts another kind of block: write it as plain text, a table, a list, '
                       'a heading, a code block or an image of its own')
            previous = 'paragraph'
        else:
            if line.startswith('[') and plan_link(line, 0)[0] is None:
                bad(index, 'a line that starts with [ but no link: it may be a reference definition')
            elif '<!--' in line:
                bad(index, 'a comment: only the plan markers may be comments')
            elif PLAN_SUBSET_UNDERLINE.fullmatch(line) or PLAN_ANY_DELIMITER.fullmatch(line):
                bad(index, 'a line of = or - under text, or a delimiter row outside a table')
            elif previous not in ('blank', 'paragraph'):
                bad(index, f"leave a blank line after the {'code block' if previous == 'fence' else previous}")
            previous = 'paragraph'
        index += 1
    return tables, diagrams, problems


def plan_header_columns(names, kinds=dict(PLAN_COLUMNS, requirements=PLAN_REQUIREMENTS_NAMES)):
    """Semantic columns of a table header: kind -> index, and the kinds named more than once."""
    columns, twice = {}, set()
    for index, name in enumerate(names):
        name = plan_without_notes(name).strip().lower()
        for kind, words in kinds.items():
            if name in words:
                if kind in columns:
                    twice.add(kind)
                columns.setdefault(kind, index)
    return columns, twice


def plan_without_notes(name):
    """A column's name without its notes in parentheses, those a note holds included. A note whose own parenthesis
    never closes ends at the last one that does."""
    last = max(name.rfind(')'), name.rfind('）')) + 1
    kept, start, opened, depth = [], 0, 0, 0
    for mark in re.finditer('[(（)）]', name[:last]):
        if mark.group(0) in '(（':
            opened, depth = opened if depth else mark.start(), depth + 1
        elif depth:
            depth -= 1
            if not depth:
                kept.append(name[start:opened])
                start = mark.end()
    if depth:
        kept.append(name[start:opened])
        start = last
    return ''.join(kept) + name[start:]


def plan_check(tables, diagrams, problems):
    """Requirement and task records of a plan block read against the subset, as (requirements, tasks, problems)."""
    problems, requirements, tasks, seen = list(problems), [], [], set()
    for names, rows in tables:
        columns, twice = plan_header_columns(names)
        for kind in sorted(twice):
            seen.add(f'a table names its {kind} column twice')
        for cells in rows:
            found = re.fullmatch(r'([RT])-([0-9]+)', (cells[0] or '').strip())
            if not found:
                continue
            name = found.group(0)
            if found.group(1) == 'R':
                requirements.append(name)
                if 'acceptance' not in columns:
                    seen.add('requirement table has no acceptance column')
                elif cells[columns['acceptance']] is not None and not plan_has_content(cells[columns['acceptance']]):
                    problems.append(f'{name} has no acceptance criteria')
            else:
                tasks.append((name, cells, columns))
    problems = sorted(seen) + problems
    if not requirements:
        problems.append('no requirement rows (R-n)')
    if not tasks:
        problems.append('no task rows (T-n)')
    for name, cells, columns in tasks:
        if 'requirements' not in columns:
            problems.append(f'{name} has no requirements column')
        else:
            named = set(re.findall(r'(?<![\w-])R-[0-9]+(?![\w-])', cells[columns['requirements']] or ''))
            if not named & set(requirements):
                problems.append(f'{name} names no requirement of this plan')
        state_text = cells[columns['state']] if 'state' in columns else None
        found = PLAN_STATE.match((state_text or '').strip().lower())
        state = PLAN_STATES[found.group(1)] if found else None
        if 'state' not in columns:
            problems.append(f'{name} has no state column')
        elif state_text is None:
            pass  # the cell is reported as outside the subset
        elif state is None:
            problems.append(f"{name} state '{state_text}' is not proposed, accepted, in source, deployed, verified or dropped")
        elif state in ('deployed', 'verified'):
            evidence = cells[columns['evidence']] if 'evidence' in columns else ''
            if evidence is not None and not plan_has_content(evidence):
                problems.append(f'{name} is {state} without evidence')
    if not diagrams:
        problems.append('no diagram (a mermaid block or an image)')
    return len(requirements), len(tasks), problems


def plan_trace(tables, headed=(), left=frozenset()):
    """Each task's trace as the plan-section guide shows it: scenario rows S-n with one requirement and one
    Given/when/then case, task cells for scenarios, the check written first (with where it failed and passed once in
    source) and the stage and gate, and feedback rows F-n (plan_feedback). Reported only, as {traced, untraced, missing}.
    A cell the plan reader leaves unread (outside the subset, reported there) is neither taken as empty nor read; a
    column named twice is reported and not read, and neither is one whose name the reader left unread while GitHub shows
    it (PlanHeader, plan_veiled); a task with no other trace column stays untraced. headed holds the tasks written as headings, as (name, row, state text),
    from plan_task_sections, and left the IDs plan_left_unread gives."""
    requirements, scenarios, tasks, missing, unnamed = set(), [], [], [], {}
    for names, rows in tables:
        state_at = plan_header_columns(names)[0].get('state')
        names, veiled = plan_veiled(names)
        columns, twice = plan_header_columns(names, PLAN_TRACE_COLUMNS)
        for kind in sorted(twice):
            missing.append(f'a table names its {PLAN_TRACE_NAMES.get(kind, kind)} column twice')
        for cells in rows:
            found = re.fullmatch(r'([RST])-[0-9]+', (cells[0] or '').strip())
            if not found:
                continue
            row = {kind: None if cells[index] is None or kind in twice else cells[index].strip()
                   for kind, index in columns.items()}  # a column named twice is not read
            row.update((kind, None) for kind, index in columns.items() if index in veiled)  # nor one with its name unread
            if found.group(1) == 'R':
                requirements.add(found.group(0))
            elif found.group(1) == 'S':
                scenarios.append((found.group(0), row))  # every row, so a repeated ID hides none
            else:
                tasks.append((found.group(0), row, cells[state_at] if state_at is not None else ''))
                unnamed[len(tasks) - 1] = {kind for kind, index in columns.items() if index in veiled}
    tasks.extend(headed)
    for name, row in scenarios:
        if row.get('requirement', '') is not None and row.get('requirement', '') not in requirements:
            missing.append(f'{name} names no requirement of this plan')
        if row.get('scenario', '') is not None and not PLAN_SCENARIO.fullmatch(row.get('scenario', '')):
            missing.append(f'{name} is not one Given … when … then … case')
    named = [name for name, _ in scenarios]
    missing.extend(f'{name} is written twice' for name in sorted(set(named), key=named.index) if named.count(name) > 1)
    scenarios = set(named)
    traced, untraced, landed = 0, [], []
    for at, (name, row, state_text) in enumerate(tasks):
        unread = {kind for kind in PLAN_TRACE_NAMES if kind in row and row[kind] is None}
        filled = [kind for kind in PLAN_TRACE_NAMES if kind in unread or plan_has_content(row.get(kind) or '')]
        if not set(filled) - unnamed.get(at, set()):  # a column whose name is not read traces no task by itself
            untraced.append(name)
            continue
        traced += 1
        missing.extend(f'{name} has no {PLAN_TRACE_NAMES[kind]}' for kind in PLAN_TRACE_NAMES if kind not in filled)
        if 'scenario' in filled and 'scenario' not in unread:
            named = re.findall(r'(?<![\w-])S-[0-9]+(?![\w-])', row['scenario'])
            lacking = [item for item in named if item not in scenarios]
            if not named:
                missing.append(f'{name} names no scenario')
            elif lacking:
                missing.append(f'{name} names a scenario this plan lacks: {", ".join(lacking)}')
        state = PLAN_STATE.match(state_text.strip().lower()) if state_text is not None else None
        state = PLAN_STATES[state.group(1)] if state else None
        if state in PLAN_LANDED:
            landed.append(name)
        if 'first check' in filled and 'first check' not in unread:
            check = row['first check']
            if not PLAN_CHECK_NAME.match(check):
                missing.append(f'{name} does not name its first check')
            elif state in PLAN_LANDED and not PLAN_RUN.search(check):
                missing.append(f'{name} is {state} without where its first check failed and passed')
            elif state in ('proposed', 'accepted') and 'passed at' in check:
                missing.append(f'{name} is {state} yet records where its first check passed')
        if 'stage and gate' in filled and 'stage and gate' not in unread and \
                not re.match(r'(current|next) stage; gate: \S', row['stage and gate']):
            missing.append(f'{name} does not say current or next stage and its gate')
    missing.extend(plan_feedback(tables, {name for name, _, _ in tasks}, landed, requirements | scenarios, left))
    return {'traced': traced, 'untraced': untraced, 'missing': missing}


def plan_left_unread(lines, notes):
    """The requirement, scenario and task IDs and the names of task headings the reader may have left unread, from the
    page's lines and what the reader notes on them as line N: ...: those of the table rows from such a line on, since a
    header may leave out its whole table. T-n stands for a row whose ID cannot be told, Task n for a heading so."""
    unread, seen = set(), set()
    for note in notes:
        line = re.match('line ([0-9]+)', note)
        at = int(line.group(1)) if line else 0
        found = re.search(r' an? (?:([RST]-(?:[0-9]+|n)) row|task heading) ', note)
        if found and found.group(1):
            unread.add(found.group(1))
        elif found:
            apart = re.sub(r'(?i)<!--|-->|</?(?:h[1-6]|br|p|div|li|t[dh])\b[^<>]*>', ' ', plan_unwrapped(lines[at - 1]))
            shown = plan_shown_text(apart.lstrip('# \t')).strip()  # what such a tag parts is no one word
            end = 0
            for title in PLAN_TASK_HEADING.finditer(shown):
                if title.start() < end:  # in the word that goes on from the number before
                    continue
                end = title.end()
                while end < len(shown) and (shown[end] == '_' or unicodedata.category(shown[end])[0] in 'LMN'):
                    end += 1
                unread.add(plan_task_name(title) + shown[title.end():end])
            if not PLAN_TASK_HEADING.match(shown):  # the title may start on a line before
                unread.add('Task n')
        while 0 < at <= len(lines) and at not in seen and '|' in lines[at - 1]:
            seen.add(at)
            unread.add(plan_first_id(plan_unwrapped(lines[at - 1]), apart=True))
            at += 1
    return unread - {None}


def plan_feedback(tables, tasks, landed, known, left=frozenset(), told=None):
    """What the feedback rows F-n of a plan lack, in tables with a column Feedback or 反哺: each names the task whose check
    showed something and what that was, and says that it changes nothing, or which requirements or scenarios it adds,
    tightens or loosens, the last with the day the user agreed. A landed task no row names has no decision. known holds
    the plan's requirement and scenario IDs, left those in lines the reader left unread (plan_left_unread), which no
    row is said to name in vain. A table with a column named twice is read no further. A cell the plan
    reader leaves unread is neither taken as empty nor read, and a row whose first cell is unread may be F-n (plan_block);
    while a row's task is unread, no task is said to have no decision. told, a list, is given (task, decision) for each
    row as read here, None for what is unread, and (None, None) for a table read no further."""
    missing, numbers, decided = [], [], set()

    def untold(item):  # whether a line left unread may be this one
        return item in left or ('T-n' in left if re.fullmatch('[RST]-[0-9]+', item) else
                                'Task n' in left and PLAN_TASK_HEADING.match(item))

    for names, rows in tables:
        columns, twice = plan_header_columns(names, PLAN_FEEDBACK_COLUMNS)
        rows = [cells if cells[0] is None or re.fullmatch(r'F-[0-9]+', cells[0].strip()) else [None, *cells[1:]]
                for cells in rows if cells[0] is None or re.fullmatch(r'F-[0-9]+', PLAN_IGNORABLE.sub('', cells[0]).strip())]
        if 'feedback' not in columns or not rows:
            continue
        if twice:
            missing.extend(f'a table names its {kind} column twice' for kind in sorted(twice))
            if told is not None:
                told.append((None, None))
            decided.add(None)  # which tasks its rows are for is left open
            continue
        for cells in rows:
            row = {kind: '' if kind not in columns else None if cells[columns[kind]] is None
                   else ' '.join(PLAN_IGNORABLE.sub('', cells[columns[kind]]).split()) for kind in PLAN_FEEDBACK_COLUMNS}
            task = PLAN_TASK_HEADING.match(row['task'] or '')
            task = plan_task_name(task) + row['task'][task.end():] if task else row['task']
            decided.add(task)
            if told is not None:
                told.append((task, row['feedback']))
            if cells[0] is None:
                continue  # the plan reader names the line
            name = cells[0].strip()
            numbers.append(name)
            if task is not None and task not in tasks and not untold(task):
                missing.append(f'{name} names no task of this plan')
            if row['finding'] is not None and not plan_has_content(row['finding']):
                missing.append(f'{name} has no finding')
            if row['feedback'] is None:
                continue
            decision = PLAN_FEEDBACK.fullmatch(row['feedback'])
            if not decision:
                missing.append(f'{name} does not say none, or what it adds, tightens or loosens')
                continue
            lacking = [item for item in re.findall(r'[RS]-[0-9]+', decision.group(2) or '')
                       if item not in known and not untold(item)]
            if lacking:
                missing.append(f'{name} names a requirement or scenario this plan lacks: {", ".join(lacking)}')
            if (decision.group(1) or '').lower() in ('loosen', '放宽') and row['user'] is not None and \
                    not plan_agreed(row['user']):
                missing.append(f'{name} loosens {decision.group(2)} without the day the user agreed')
    missing.extend(f'{name} is written twice' for name in sorted(set(numbers), key=numbers.index) if numbers.count(name) > 1)
    if None not in decided:
        missing.extend(f'{name} has no feedback decision' for name in landed if name not in decided)
    return missing


def plan_agreed(text):
    """Whether a feedback row's User cell holds a day that exists and that the user agreed, as 2026-12-17 agreed."""
    found = PLAN_AGREED.fullmatch(text)
    try:
        return bool(found and date.fromisoformat(found.group(1)))
    except ValueError:
        return False


def plan_task_name(heading):
    """The name of a task written as a heading, from its match of PLAN_TASK_HEADING: Task N, Task N.M or 任务 N."""
    return ('Task ' if heading.group(1).lower() == 'task' else '任务 ') + heading.group(2)


def plan_task_sections(text, loose=None):
    """The tasks a page writes as headings at its top level, as the Superpowers writing-plans skill does: a heading
    that starts with Task N (or 任务 N) opens a task, which runs to the next heading of its level or above; a task
    opened under a deeper heading ends there too, and the task around it goes on after it. In a task, a line of a
    top-level paragraph written **Label:** value or **Label**: value gives the task's scenarios, first check, stage
    and gate or state. A heading the reader leaves out, inside a quote or list item, in HTML or a task heading written
    with formatting, may hold what follows, so no label or step is read up to the next heading of its level or above,
    or the next task heading the reader reads. Returns ([(name, row, state text)] for plan_trace, notes on labels left
    unread, the number of tasks in which a step to check off stands, for adopt: also one after such a heading, which
    may belong to the task or to that heading). loose, a list, is given the places in the first of those tasks whose
    Scenarios label is empty or is followed by a line that is neither blank, a label nor a heading: what GitHub shows
    of it may go on there."""
    native, lines = plan_native(text), plan_lines(text)
    stops, steps = native['stops'], native['steps'] | native['quoted_steps']
    tasks, open_, notes = [], [], []  # open_: the tasks holding this line, and the headings left out that may hold it
    for number in sorted(set(native['headings']) | set(native['text']) | steps | set(stops)):
        if number in native['headings']:
            level, title = native['headings'][number]
            open_ = [task for task in open_ if task[3] < level]
            task = PLAN_TASK_HEADING.match(title)
            after = title[task.end():] if task else ''
            if task and not (plan_runs_on(after) or PLAN_MAY_HIDE.match(after) or PLAN_IGNORABLE.match(after)):
                open_.append([plan_task_name(task), {}, '', level, False, {}, False])  # the line each label kind was given on; a loose Scenarios label
                tasks.append(open_[-1])
            elif plan_shows_task(title):  # GitHub shows a task heading, written with code, emphasis or a link
                open_.append([None, {}, '', level, False, {}, False])
                how = 'whose number goes on with a letter, digit or _' if plan_runs_on(after) else 'written with formatting'
                notes.append(f'line {number}: a task heading {how}, which the reader does not read; ' + PLAN_STOPPED)
        if number in stops:  # also a heading tag on the heading's own line
            open_.append([None, {}, '', stops[number], False, {}, False])
        if number in native['headings']:
            continue
        holding = [task for task in open_ if task[0]]
        if number in steps and holding:
            holding[-1][4] = True
        current = open_[-1] if open_ and open_[-1][0] and number not in steps else None
        if current is None:
            continue
        if number not in native['text']:
            continue
        line = lines[number - 1].lstrip(' \t')  # Markdown takes a paragraph line's indent off
        label = PLAN_TASK_LABEL.match(line)
        kind = plan_label_kind(label.group(1)) if label else None
        if kind is None or plan_marked_label(lines, number, True):
            if plan_marked_label(lines, number):
                notes.append(f'line {number}: {current[0]} has a label not written as **Label:** value, which is not '
                             'read')
        if kind is None or kind == 'requirement':
            continue
        value, reason = plan_cell((label.group(4) or '').strip())
        if reason:
            notes.append(f'line {number}: {current[0]} {label.group(1)} is not read: {reason}')
        if kind in current[5]:
            notes.append(f'line {current[5][kind]}: {current[0]} {label.group(1)} is given again on line {number}, '
                         'which the reader keeps instead')
        current[5][kind] = number
        if kind == 'state':
            current[2] = value
        else:
            current[1][kind] = value  # None when it is outside what the reader reads, as for a table cell
        if kind == 'scenario':
            after = lines[number] if number < len(lines) else ''
            current[6] = value == '' or bool(after.strip()) and not (
                PLAN_TASK_LABEL.match(after.lstrip(' \t')) or PLAN_ATX.match(after))
    if loose is not None:
        loose.extend(at for at, task in enumerate(tasks) if task[6])
    return [(name, row, state) for name, row, state, *_ in tasks], notes, sum(task[4] for task in tasks)


def plan_runs_on(after):
    """Whether a task's number goes on as another number or a word in the text after it, as in 1a: with a letter that
    has a capital or small form or modifies one, any Latin letter, a digit or other number, a combining mark or _."""
    kind = unicodedata.category(after[0]) if after else ''
    return after[:1] == '_' or kind[:1] in ('M', 'N') or kind in ('Lu', 'Ll', 'Lt', 'Lm') or \
        bool(after) and (after[0] in '\xaa\xba' or 'LATIN ' in unicodedata.name(after[0], ''))


def plan_label_kind(word):
    """What a task label names (scenario, first check, stage and gate, state or requirement), or None."""
    word = word.strip().lower()
    return next((kind for kind, words in PLAN_TASK_LABELS.items() if word in words), None)


def plan_marked_label(lines, number, broken=False):
    """Whether GitHub may show a task label at the start of this line of a paragraph, or after a <br> in it, written
    with any formatting other than **Label:** value: over the line and the two after it, the text it shows there, as
    plan_shown_text gives it, starts with a label and a colon, and what is written does not. Where a form the reader
    does not follow is open there, it is enough that the line starts so with all tags, targets and marks left out. With broken, only labels
    after a <br>."""
    if not re.search(r'[:：;]', ''.join(lines[number - 1:number + 2])):  # a ; may end a reference to a colon
        return False
    held = []
    for line in lines[number - 1:number + 2]:
        rest = plan_unwrapped(line)
        if not rest.strip(' \t') or held and plan_opener(rest):
            break
        held.append(rest)
    if len(held) > 1 and not plan_shown_text(held[0]).strip():  # a tag alone: the label, if any, starts below
        found = PLAN_LABEL_START.match(' '.join(' '.join(held[1:]).split()))
        return bool(not broken and found and plan_label_kind(found.group(1)))  # what is below looks plain there
    text = plan_without_code('\n'.join(held))
    open_, code = plan_settled(text)
    for start, end in reversed(code):  # code that goes on after a colon, such as `state: done`, is no label
        if re.search(r'[:：][`\s]*[^`\s]', text[start:end]):
            text = text[:start] + 'x' * (end - start) + text[end:]
    breaks = [0] + [found.end() for found in PLAN_LINE_BREAK.finditer(text) if '\n' not in text[:found.start()]]
    for at in breaks[1:] if broken else breaks:
        forms = [text[at:], plan_shown_text(PLAN_LINE_BREAK.sub(' ', text[at:]))]
        if open_ is not None:  # what would show there if every form closed: no tags, link targets or marks
            rough = re.sub(r'(?s)<!--.*?-->|<[^>]*>|\]\([^\n]*?\)|\]\[[^\]\n]*\]', ' ', html.unescape(text[at:]))
            forms.append(re.sub(r'[^\w:：]|_', ' ', rough))
        written, *shown = [bool(found and plan_label_kind(found.group(1))) for found in (
            PLAN_LABEL_START.match(' '.join(form.split())) for form in forms)]
        if any(shown) and (at or not written):
            return True
    return False


def plan_native(text):
    """A page as the whole-page plan reader reads it: only its top level. A quote, a list item, a footnote, HTML, a comment, a
    fence and indented code are read as blocks the reader does not look inside, their extent found as Markdown finds
    it, including a line that continues a paragraph lazily. Returns a dict:

    headings: {line: (level, title)} for the headings at the top level, written with # or underlined;
    text: {line: text} for the lines of top-level paragraphs, where a label may start: not the text of an underlined
    heading, a table row, or a line that starts inside a code span opened on a line above;
    steps: the lines of list items that are steps to check off, written - [ ] or - [x];
    quoted_steps: such lines inside a quote or footnote, which no task holds;
    tables: [(header line, delimiter line, row lines, whether the table starts a block of its own)];
    unread: [(line, what, where)] for each line inside a block the reader does not look inside that looks like a
    heading or a task label, where is 'a quote', 'a list item', 'a footnote', 'HTML', 'a comment' or 'indented code';
    stops: {line: level} for those that are headings GitHub shows inside a quote, list item or footnote or writes in HTML, after
    which the task a label belongs to is unknown."""
    lines = [] if '\x00' in text else plan_lines(text)  # a page with a NUL character is no Markdown to GitHub
    out = {'headings': {}, 'text': {}, 'steps': set(), 'tables': [], 'unread': [], 'quoted_steps': set()}
    paragraph, paragraphs, region, html_blocks = [], [], None, []  # html_blocks: [first line, last line]
    begun = 0  # the line the paragraph open in a quote or list item starts on
    stack = []  # the blocks open inside the quote or list item the line is in, as plan_enter keeps them
    lazies = []  # lazies: (number, line) for each line continuing a quoted or listed paragraph lazily
    contained = []  # (line, its text inside the quote or list item, where) for HTML there written over lines
    fed = [0, False]  # the last line of a table in a quote or list item, and whether it is a feedback table

    def unread(number, where, column=None, lazy=False, continuing=False, table=None):
        # the line below underlines this one only if it stays in the same quote or list item, since an underline
        # cannot continue a paragraph lazily; or if this line may be lazy, as it may then start a paragraph of its
        # own instead. HTML, comments and code hold no headings. table: whether a table is open in the quote or list
        # item, None where not followed; a line is a row only in one, or if the line below may make it a header
        below = lines[number] if number < len(lines) else ''
        inside = lazy or where == 'a quote' and re.match(r' {0,3}>', below) or where in ('a list item', 'a footnote') and \
            column is not None and plan_indent(below) >= column
        header = bool(inside and PLAN_DELIMITER_LINE.fullmatch(plan_unwrapped(below)))
        row, feedback = table is not False or header, header and not table and plan_feedback_names(plan_unwrapped(lines[number - 1]))
        if table:  # its first line here is the one under its delimiter row
            fed[:] = number, fed[1] if fed[0] == number - 1 else bool(plan_feedback_names(plan_unwrapped(lines[number - 3])))
            feedback = fed[1]
        what = plan_unread_kind(lines[number - 1], below if inside else '', row, 'RSTF' if feedback else 'RST')
        if continuing and what in PLAN_HEADING_KINDS and plan_unread_kind(lines[number - 1], '') not in PLAN_HEADING_KINDS:
            # the underline makes a heading of the whole paragraph, whose title starts where the paragraph does
            title = ' '.join(plan_unwrapped(text) for text in lines[begun - 1:number])
            what = 'a task heading' if plan_shows_task(title) else 'a heading'
        if what not in PLAN_HEADING_KINDS and plan_marked_label(lines, number):  # what may look like an ID, too
            what = 'a task label'
        if what:
            out['unread'].append((number, what, where))

    for number, line in enumerate(lines, 1):
        blank = not line.strip(' \t')
        if region and region[0] == 'fence':
            if not plan_fence_after(line, region[1]):
                region = None
            continue
        if region and region[0] == 'html':
            if not region[1] and blank:
                region = None
            else:
                if region[2] == 'HTML':
                    html_blocks[-1][1] = number
                unread(number, region[2])
                if region[1] and re.search(region[1], line):
                    region = None
            continue
        if region and region[0] == 'indented':
            if blank or plan_indent(line) >= 4:
                if not blank:
                    unread(number, 'indented code')
                continue
            region = None
        if region and region[0] == 'quote':
            if re.match(r' {0,3}>', line):
                quoted = re.sub(r'^ {0,3}> ?', '', line.expandtabs(4))
                if region[2]:
                    fence, held = plan_fence_line(quoted, region[2])
                    region = ('quote', False, fence)
                    if held:  # code in a fence is an example and is not named
                        continue
                stack, rest, what, open_ = plan_enter(stack, quoted, region[1])
                fence = plan_fence_after(rest, None) if what != 'lazy' and not isinstance(open_, tuple) else None
                if fence:
                    region = ('quote', False, (fence, tuple(stack)))
                    continue
                if plan_code(rest, open_):
                    region = ('quote', False, None)
                    unread(number, 'indented code')
                    continue
                contained.append((number, quoted, 'a quote'))
                region = ('quote', what == 'lazy' or plan_open_after(rest, open_, plan_above(contained, lazies)), None)
                if what == 'step':
                    out['quoted_steps'].add(number)
                continuing = open_ is True and not plan_opener(rest)
                begun = begun if continuing else number
                unread(number, 'a quote', continuing=continuing, table=open_ == 'table')
                continue
            if region[1] is True and not blank and not plan_opener(line) and plan_item_column(line) is None:
                unread(number, 'a quote', lazy=True, continuing=True, table=False)  # it continues the quoted paragraph lazily
                lazies.append((number, line))
                continue
            region = None
        if region and region[0] == 'list':
            _, column, open_, fence, where = region
            if blank and line and where == 'a footnote' and plan_indent(line) < column:
                region = None  # only an empty line, or one indented as far, keeps a footnote open
                continue
            if blank:  # HTML with an end of its own, such as a comment, runs over it
                region = ('list', column, open_ if isinstance(open_, tuple) and open_[1] else False, fence, where)
                stack = plan_kept(stack, line.expandtabs(4)[column:])[0] if line else stack
                continue
            if plan_indent(line) >= column:
                inner = line.expandtabs(4)[column:]
                if fence:
                    fence, held = plan_fence_line(inner, fence)
                    if held:  # code in a fence is an example and is not named
                        region = ('list', column, False, fence, where)
                        continue
                    open_ = False
                stack, rest, what, open_ = plan_enter(stack, inner, open_)
                fence = plan_fence_after(rest, None) if what != 'lazy' and not isinstance(open_, tuple) else None
                if fence:
                    region = ('list', column, False, (fence, tuple(stack)), where)
                    continue
                if plan_code(rest, open_):
                    region = ('list', column, False, None, where)
                    unread(number, 'indented code')
                    continue
                contained.append((number, inner, where))
                region = ('list', column, what == 'lazy' or plan_open_after(rest, open_, plan_above(contained, lazies)), None, where)
                if what == 'step':
                    out[plan_step_holder(stack, where)].add(number)
                continuing = open_ is True and not plan_opener(rest)
                begun = begun if continuing else number
                unread(number, where, column, continuing=continuing, table=open_ == 'table')
                continue
            if open_ is True and not plan_opener(line) and plan_item_column(line) is None:
                unread(number, where, column, lazy=True, continuing=True, table=False)  # it continues the item's paragraph
                lazies.append((number, line))
                continue
            region = None
        if region and region[0] == 'table':
            if not blank and not plan_opener(line) and plan_item_column(line) is None and \
                    plan_indent(line) < 4:  # any list marker and indented code end a table on GitHub
                region[1].append(number)
                continue
            region = None
        if blank:
            paragraph = []
            continue
        if paragraph:
            underline = PLAN_SETEXT.match(line)
            titled = paragraph[plan_definition_lines([lines[at - 1] for at in paragraph]):]  # not shown
            if underline and titled:
                out['headings'][titled[0]] = (1 if underline.group(1)[0] == '=' else 2,  # named by its first line
                                              ' '.join(lines[at - 1].strip() for at in titled))
                for at in paragraph:
                    out['text'].pop(at, None)
                paragraph = []
                continue
            header = lines[paragraph[-1] - 1]
            if '|' in header + line and PLAN_DELIMITER_LINE.fullmatch(line) and plan_indent(line) < 4 and \
                    plan_table_width(header) == plan_table_width(line):
                rows = []
                out['tables'].append((paragraph[-1], number, rows, len(paragraph) == 1))
                out['text'].pop(paragraph[-1], None)
                paragraph, region = [], ('table', rows)
                continue
            if not plan_opener(line):
                paragraph.append(number)
                paragraphs[-1].append((number, line))
                out['text'][number] = line
                continue
            paragraph = []
        if plan_indent(line) >= 4:
            region = ('indented',)
            unread(number, 'indented code')
            continue
        atx = PLAN_ATX.match(line)
        if atx:
            out['headings'][number] = (len(atx.group(1)), (atx.group(2) or '').strip())
            continue
        if PLAN_BREAK.match(line):
            continue
        fence = plan_fence_after(line, None)
        if fence:
            region = ('fence', fence)
            continue
        end = plan_html_start(line, False)
        if end is not None:
            where = 'a comment' if re.match(r' {0,3}<!--', line) else 'HTML'
            if where == 'HTML':
                html_blocks.append([number, number])
            unread(number, where)
            start = line.index('<') + 2
            if not (end and re.search(end, line[start:])):
                region = ('html', end, where)
            continue
        if re.match(r' {0,3}>', line):
            quoted = re.sub(r'^ {0,3}> ?', '', line.expandtabs(4))
            stack, rest, what, _ = plan_enter([], quoted, False, 1)
            begun = number
            fence = plan_fence_after(rest, None)
            region = ('quote', not fence and plan_open_after(rest, False), (fence, tuple(stack)) if fence else None)
            if what == 'step':
                out['quoted_steps'].add(number)
            if plan_code(rest, False):
                unread(number, 'indented code')
            elif not fence:
                contained.append((number, quoted, 'a quote'))
                unread(number, 'a quote', table=False)
            continue
        item = plan_item(line)
        if item:
            where, column = ('a footnote', 4) if item[0] == PLAN_NOTE else ('a list item', item[0])
            stack, rest, what, _ = plan_enter([], line, False)
            begun = number
            stack = stack[1:]  # the blocks inside this item or footnote
            fence = plan_fence_after(rest, None)
            region = ('list', column, not fence and plan_open_after(rest, False), (fence, tuple(stack)) if fence else None, where)
            if what == 'step':
                out[plan_step_holder(stack, where)].add(number)
            if plan_code(rest, False):
                unread(number, 'indented code')
                continue
            if not fence:
                contained.append((number, item[1], where))
            unread(number, where, column, table=False)
            continue
        paragraph = [number]
        paragraphs.append([(number, line)])
        out['text'][number] = line
    heads = set()  # headings written in HTML, which stop reading too
    blocks = [(list(range(first, last + 1)), lines[first - 1:last], 'HTML') for first, last in html_blocks]
    covered = set()  # the lines of HTML and comments inside quotes and list items
    blocks += plan_contained_html(contained, covered)
    for numbers, texts, where in blocks:  # a heading or a first cell written over lines, named where its text starts
        block, noted = '\n'.join(texts), set(out['unread'])
        for offset, what in plan_html_shown(block):
            number = numbers[block.count('\n', 0, offset)]
            heads |= {number} if what in PLAN_HEADING_KINDS and where == 'HTML' else set()
            if (number, what, where) not in noted:
                out['unread'].append((number, what, where))
    groups = paragraphs + [[(at, lines[at - 1])] for _, _, held, _ in out['tables'] for at in held] + \
        [[(at, lines[at - 1])] for at in out['headings']]  # a row and a heading's own line stand alone
    last = None
    for number, text in sorted([(n, content) for n, content, _ in contained if n not in covered] + lazies):
        if number - 1 != last:  # lines in a quote or list item, or continuing one lazily, go together up to a blank one
            groups.append([])
        groups[-1].append((number, text))
        last = number if text.strip(' \t') else None
    written = {}  # those lines with nothing in code taken for markup; a line of an HTML block holds no code
    for group in groups:  # a heading tag inside a paragraph, row, heading, quote or list item, outside code spans
        block = plan_without_code('\n'.join(text for _, text in group))
        written.update(zip((number for number, _ in group), block.split('\n')))
        for offset, what in plan_html_shown(block, inline=True):
            number = group[block.count('\n', 0, offset)][0]
            heads |= {number} if what in PLAN_HEADING_KINDS else set()
            out['unread'].append((number, what, 'HTML'))
    out['unread'] = sorted(set(out['unread']))
    out['stops'] = {number: plan_stop_level(lines, number, written.get(number, lines[number - 1]))
                    for number, what, where in out['unread']
                    if what in PLAN_HEADING_KINDS and (where in PLAN_HEADED_BLOCKS or number in heads)}
    for paragraph in paragraphs:
        defined = plan_definition_lines([text for _, text in paragraph])
        block = '\n'.join(text.lstrip(' \t') for _, text in paragraph[defined:])
        left = plan_settled(block)[0]
        left = len(paragraph) if left is None else defined + block.count('\n', 0, left) + 1
        for held, where in ((paragraph[:defined], 'a link reference definition'),  # which GitHub does not show
                            (paragraph[left:], 'a paragraph after a code span, link or tag left open')):
            for number, text in held:
                out['text'].pop(number, None)
                what = plan_unread_kind(text)
                if what not in PLAN_HEADING_KINDS and plan_marked_label(lines, number):
                    what = 'a task label'
                if what:
                    out['unread'].append((number, what, where))
    return out


def plan_stop_level(lines, number, text):
    """The highest level (1 to 6, 1 the highest) of the headings a line may show inside a quote or list item or in HTML;
    1 where none is written on the line or under it, as for a tag begun on a line above. text: the line as
    plan_without_code gives it, or as written where it is HTML."""
    text = plan_unwrapped(text)
    levels = [int(level) for level in re.findall(r'<[hH]([1-6])(?=[\s/>]|$)', text)]
    atx = re.match(r'(#{1,6})(?:[ \t]|$)', text)
    levels += [len(atx.group(1))] if atx else []
    below = PLAN_SETEXT.match(plan_unwrapped(lines[number])) if number < len(lines) else None
    levels += [1 if below.group(1)[0] == '=' else 2] if below and not atx else []
    return min(levels, default=1)


def plan_kept(stack, rest):
    """Which of the blocks in stack, as plan_enter keeps them, a line stays in, and its text inside those."""
    kept = []
    for column in stack:
        if column is None:
            quote = re.match(r' {0,3}>[ \t]?', rest)
            if not quote:
                break
            rest = rest[quote.end():]
        else:
            width = 4 if column == PLAN_NOTE else column
            if plan_indent(rest) < width and (column == PLAN_NOTE or rest.strip(' \t')):
                break  # a line of white space ends a footnote, but not a list item
            rest = rest.expandtabs(4)[width:]
        kept.append(column)
    return kept, rest


def plan_step_holder(stack, where):
    """Where plan_native keeps a step: apart when a quote or footnote holds it, which is no text of a task."""
    return 'quoted_steps' if where == 'a footnote' or None in stack or PLAN_NOTE in stack else 'steps'


def plan_enter(stack, inner, open_, opened=0):
    """Follow one line of a quote or list item into the quotes and list items nested in it, as Markdown does. stack:
    those open before the line, outermost first, None for a quote, PLAN_NOTE for a footnote and the content column for a list item; inner: the
    line inside the outer block; open_: as plan_open_after gives it. Returns (the stack after the line, the text inside
    them all, 'step' for a step to check off, 'lazy' for a line that continues a paragraph of a block it leaves, else
    None, and open_ for that text: False where the line leaves or enters a block). opened: the blocks opened on the line
    before inner."""
    kept, rest = plan_kept(stack, inner)
    if len(kept) < len(stack):
        if open_ is True and rest.strip(' \t') and not plan_opener(rest) and plan_item_column(rest) is None:
            return stack, rest, 'lazy', open_
        open_ = False
    while not isinstance(open_, tuple) and not PLAN_BREAK.match(rest):
        quote = re.match(r' {0,3}>[ \t]?', rest)
        if quote:
            rest, open_, opened = rest[quote.end():], False, opened + 1
            kept.append(None)
            continue
        item = plan_item(rest)
        if not item or open_ is True and not plan_opener(rest):
            break
        bullet, (column, inside) = rest.lstrip(' ')[0] in '-*+', item
        if opened >= PLAN_NEST:  # GitHub still gives the item around it a checkbox written here
            return kept, rest, 'step' if opened == PLAN_NEST and kept and kept[-1] not in (None, PLAN_NOTE) and bullet and plan_step(inside) \
                else None, False
        rest, open_, opened = inside, False, opened + 1
        kept.append(column)
        if bullet and plan_step(rest):
            return kept, rest, 'step', open_
    return kept, rest, None, open_


def plan_step(text):
    """Whether GitHub gives a list item that starts with this text a checkbox: [ ] or [x] with white space and more text
    after it on the line, also where an escape or a character reference writes a part of it."""
    text = re.sub(r'\\([\[\]])', r'\1', PLAN_ENTITY.sub(lambda found: html.unescape(found.group(0)), text))
    return bool(PLAN_STEP.match(text))


def plan_item(line):
    """For a line that starts a list item or a footnote, (the column the item's content starts at, or PLAN_NOTE, and
    the text in it), else None. A footnote holds the lines under it that are indented four columns."""
    expanded = line.expandtabs(4)
    note = PLAN_FOOTNOTE.match(expanded)
    if note:
        return PLAN_NOTE, expanded[note.end():]
    column = plan_item_column(line)
    return None if column is None else (column, expanded[column:])


def plan_item_column(line):
    """The column a list item's content starts at, when a line starts one, else None."""
    item = PLAN_NATIVE_ITEM.match(line)
    if not item:
        return None
    expanded = line.expandtabs(4)
    marker = plan_indent(line) + len(item.group(1))
    after = len(expanded[marker:]) - len(expanded[marker:].lstrip(' '))
    return marker + 1 if not expanded[marker:].strip(' \t') or after >= 5 else marker + after


def plan_fence_line(inner, state):
    """For a line of the quote or list item a fence is in: (the fence state after it, whether
    the line is part of the fence). The fence ends at its closing line, and before a line that leaves a quote or
    list item nested around it."""
    fence, nest = state
    for column in nest:
        if column is None:
            if not re.match(r' {0,3}>', inner):
                return None, False
            inner = re.sub(r'^ {0,3}>[ \t]?', '', inner, count=1)
            continue
        expanded, column = inner.expandtabs(4), 4 if column == PLAN_NOTE else column
        if not expanded.strip(' \t'):
            return state, True
        if plan_indent(expanded) < column:
            return None, False
        inner = expanded[column:]
    if not inner.strip(' \t'):
        return state, True
    fence = plan_fence_after(inner, fence)
    return ((fence, nest) if fence else None), True


def plan_definition_lines(texts):
    """How many of a paragraph's lines, given as their texts, the link reference definitions at its start take up;
    GitHub does not show them. A definition may run over lines, as CommonMark allows."""
    joined, at, used = '\n'.join(text.lstrip(' \t') for text in texts) + '\n', 0, 0
    while True:
        end = plan_definition_end(joined, at)
        if end is None:
            return used
        used, at = used + joined.count('\n', at, end), end


def plan_definition_end(text, at):
    """Where a link reference definition starting at a line of text ends, after the line ending it ends on, or None
    when none starts there. A footnote starts a block of its own, so a [^ here is part of a definition's name."""
    label = re.compile(r'\[((?:[^\[\]\\]|\\[\s\S]){0,1000})\]:').match(text, at)
    if not label or not label.group(1).strip(' \t\n\r\f\v') or \
            len(label.group(1).encode('utf-8', 'replace')) > 1000:  # GitHub counts bytes, each backslash too
        return None
    start = re.compile(r'[ \t]*\n?[ \t]*').match(text, label.end()).end()
    if text.startswith('<', start):
        angle = re.compile(r'<(?:[^<>\n\\]|\\.)*>').match(text, start)
        if not angle:
            return None
        end = angle.end()
    else:
        end, depth = start, 0  # GitHub ends a destination at a ) it did not open, and takes one left open
        while end < len(text) and ord(text[end]) > 0x20:  # only ASCII white space and controls end it
            if text[end] == '\\' and end + 1 < len(text) and ord(text[end + 1]) > 0x20:
                end += 2
                continue
            if text[end] == ')' and not depth:
                break
            depth += {'(': 1, ')': -1}.get(text[end], 0)
            if depth > 32:  # as deep as cmark-gfm goes
                return None
            end += 1
        if end == start:
            return None
    gap = re.compile(r'[ \t]*\n?[ \t]*').match(text, end).end()
    title = re.compile(r'"(?:[^"\\]|\\[\s\S])*"|\'(?:[^\'\\]|\\[\s\S])*\'|\((?:[^()\\]|\\[\s\S])*\)').match(text, gap) \
        if gap > end else None
    after = re.compile(r'[ \t]*\n').match(text, title.end()) if title else None
    if after:
        return after.end()
    after = re.compile(r'[ \t]*\n').match(text, end)  # without a title, which then starts a paragraph
    return after.end() if after else None


def plan_fence_after(inner, fence):
    """The fence still open after a line (inner, without the markers of the quote or list item it is in): the
    marker of the fence it opens or stays in, or None once it closes one or when it holds no fence."""
    found = PLAN_FENCE.match(inner.lstrip(' ')) if plan_indent(inner) < 4 else None
    if fence:
        closes = found and found.group(1)[0] == fence[0] and len(found.group(1)) >= min(len(fence), 255) and \
            not found.group(2).strip(' \t')
        return None if closes else fence
    return found.group(1) if found and not (found.group(1)[0] == '`' and '`' in found.group(2)) else None


def plan_shown_text(text):
    """Roughly the text GitHub shows for a line of inline Markdown: a link in a plain form gives its text and an image
    nothing, tags and the marks of code, emphasis and strikethrough are left out, and escapes and character references
    are undone. A character in code that would be markup outside it is given as a full stop. Any white space but a
    line's end is given as a space, and a character that takes no room is left out.
    For a text plan_settled finds something left open in, it may be wrong."""
    text = plan_without_code(text)
    closed = text.rfind('-->') + 3 if '-->' in text else 0  # a <!-- after the last --> opens no comment
    text = re.sub(r'<!--.*?-->', '', text[:closed], flags=re.S) + text[closed:]
    text = re.sub(r'(?<!\\)' + PLAN_PLAIN_LINK,
                  lambda link: '' if link.group(0).startswith('!') else link.group(1), text)
    text = plan_without_tags(text)
    text = re.sub(r'(?<!\\)[*_`~]', '', text)
    text = re.sub(r'(?<!\\)' + PLAN_ENTITY.pattern, lambda found: html.unescape(found.group(0)), text)
    return re.sub(r'[^\S\n]', ' ', PLAN_IGNORABLE.sub('', re.sub(r'\\(.)', r'\1', text)))


def plan_without_tags(text):
    """The text without what PLAN_TAG_TEXT finds, each part of it looked through once: a < that opens no tag is not
    followed again from the next one, as the pattern alone would do."""
    kept, start, unclosed = [], 0, set()  # unclosed: places from which no > ends a tag
    for opening in re.finditer('<', text):
        if opening.start() < start:
            continue
        at, passed = opening.end(), [opening.start()]
        while at not in unclosed:
            part = PLAN_TAG_PART.match(text, at)
            if not part:
                break
            passed.append(at)
            at = part.end()
        if text[at:at + 1] == '>' and at not in unclosed:
            kept.append(text[start:opening.start()])
            start = at + 1
        else:
            unclosed.update(passed)
    return ''.join(kept) + text[start:]


def plan_settled(text):
    """Where the first inline form the reader does not follow opens in a paragraph's text, or None, and the code spans
    before it, those in a link's text included, as [(start, end)]. The reader follows only escapes and the code spans,
    links, brackets, tags, comments and autolinks written in a plain form on one line. Any other backtick, [ or < that
    a later one, ] or > may close may open a form that hides or shows what is on later lines, so the reader reads none
    of them, and names what may show. So does a start written like a link reference definition, which the caller takes off where it reads one."""
    if re.match(r'[ \t]*\[[^\[\]]*\]:', text):
        return 0, []
    code, index, plain = [], 0, 0
    while index < len(text):
        tag = PLAN_TAG.match(text, index)
        found = PLAN_SETTLED.match(text, index) or (tag if tag and '\n' not in tag.group(0) else None)
        address = PLAN_BARE_ADDRESS.match(text, index) if index >= plain else None
        plain = address.end() if address else plain  # an address that starts inside another ends where that one does
        if address and address.group(1) or found and text[index] in '![' and \
                any(address.group(1) for address in PLAN_BARE_ADDRESS.finditer(found.group(0))):
            return index, code
        if found:
            if text[index] == '`':
                code.append(found.span())
            elif text[index] in '![':  # a link's text and a title hold no backtick outside code
                code += [(index + span.start(), index + span.end()) for span in re.finditer('`[^`]+`', found.group(0))]
            index = found.end()
        elif (text[index] in '`[' or re.match(r'<[A-Za-z/!?]', text[index:index + 2])) and \
                {'`': '`', '[': ']', '<': '>'}[text[index]] in text[index + 1:]:
            return index, code
        else:
            index += 1
    return None, code


def plan_shows_task(text):
    """Whether a heading's text may show as Task N: it does as plan_shown_text gives it, or it holds a digit and a
    form the reader does not follow."""
    return bool(PLAN_TASK_HEADING.match(plan_shown_text(text).strip())
                or plan_settled(text)[0] is not None and re.search('[0-9]', text))


def plan_indent(line):
    """The columns of white space a line starts with, a tab reaching the next multiple of four."""
    expanded = line.expandtabs(4)
    return len(expanded) - len(expanded.lstrip(' '))


def plan_opener(line):
    """Whether a line starts a block that ends a paragraph before it, also one continued lazily inside a quote or a
    list item: a heading written with #, a thematic break, a fence, a quote, a footnote, HTML other than a lone tag, or a list
    item that has content and, if numbered, is numbered 1."""
    item = PLAN_NATIVE_ITEM.match(line)  # each form below starts within three columns of indent
    return bool(PLAN_ATX.match(line) or PLAN_BREAK.match(line) or plan_fence_after(line, None)
                or re.match(r' {0,3}>', line) or PLAN_FOOTNOTE.match(line) or plan_html_start(line, True) is not None
                or item and line[item.end():].strip(' \t')
                and (not item.group(1)[0].isdigit() or int(item.group(1)[:-1]) == 1))


def plan_html_start(line, interrupting):
    """How the HTML block a line starts ends: a pattern its last line holds, '' for one that runs to a blank line, or
    None when the line starts none. A lone tag starts one only where it does not interrupt a paragraph."""
    for start, end in ((r'<(?:script|pre|style|textarea)(?:[ \t\v\f>]|$)', r'(?ai)</(?:script|pre|style|textarea)>'),
                       (r'<!--', '-->'), (r'<\?', r'\?>'), (r'<![A-Za-z]', '>'), (r'<!\[CDATA\[', r'\]\]>')):
        if re.match(r' {0,3}' + start, line, re.I | re.A):  # only ASCII letters make a tag name, as ſ is no s
            return end
    if PLAN_HTML_BLOCK.match(line) or not interrupting and PLAN_HTML_LINE.match(line):
        return ''
    return None


def plan_above(contained, lazies=()):
    """The text of the line above in the same quote or list item, from contained as plan_native keeps it, or ''. A line
    above that continued the paragraph lazily, from lazies, counts too: it may be a table's header."""
    if lazies and lazies[-1][0] == contained[-1][0] - 1:
        return lazies[-1][1]
    return contained[-2][1] if len(contained) > 1 and contained[-2][0] == contained[-1][0] - 1 and \
        contained[-2][2] == contained[-1][2] else ''


def plan_open_after(inner, was_open, above=''):
    """Whether the paragraph a quote or list item ends with is still open after a line of it (inner, the text
    inside every quote and list item, as plan_enter gives it), so that the next line may continue it lazily. Kept open where unsure, so a
    line the reader is unsure of is left unread and named rather than read. Inside HTML it gives ('html', how the
    HTML ends, as plan_html_start gives it): HTML is no paragraph, so no line continues it lazily. A delimiter row
    under a one-line paragraph (above) of as many cells makes it a table, and it gives 'table': a table is no
    paragraph either, and runs to a blank line or the start of another block."""
    rest = inner.lstrip(' \t')
    if isinstance(was_open, tuple):  # HTML runs to a blank line, or to the line holding its end
        return False if was_open[1] and re.search(was_open[1], rest) or not was_open[1] and not rest.strip(' \t') \
            else was_open
    if rest and plan_indent(inner) >= 4:
        return was_open  # more text of the paragraph, or code
    if not rest.strip(' \t') or PLAN_ATX.match(rest) or PLAN_BREAK.match(rest) or plan_fence_after(rest, None):
        return False
    header = plan_unwrapped(above)
    if was_open is True and '|' in header + rest and PLAN_DELIMITER_LINE.fullmatch(rest) and \
            plan_table_width(header) == plan_table_width(rest):
        return 'table'
    if was_open and was_open != 'table' and PLAN_SETEXT.match(rest):
        return False  # it underlines the paragraph, which is then a heading
    end = plan_html_start(rest, was_open)
    if end is not None:
        return False if end and re.search(end, rest[rest.index('<') + 2:]) else ('html', end)
    return 'table' if was_open == 'table' else True  # a table, too, takes each line until a blank one


def plan_code(rest, open_):
    """Whether a line of a quote or list item is indented code: rest and open_ as plan_enter gives them."""
    return open_ in (False, 'table') and bool(rest.strip(' \t')) and plan_indent(rest) >= 4


def plan_table_width(line):
    """The number of cells GitHub reads in a table row: the outer pipes may be left out, and an escaped pipe parts
    no cells. Other white space before the first pipe or after the last, such as a no-break space, is a cell. A pipe
    alone is no row: it has none."""
    row = line.lstrip(' \t').rstrip(' \t\v\f').removeprefix('|')
    if not row:
        return 0
    row = row[:-1] if row.endswith('|') and not row.endswith('\\|') else row
    return len(re.split(r'(?<!\\)\|', row))


def plan_unwrapped(line):
    """The line without its indent, list markers, quote markers and footnote names."""
    rest = line.expandtabs(4).lstrip(' ')
    while True:
        prefix = PLAN_ITEM_PREFIX.match(rest) or re.match(r'>[ \t]?', rest) or PLAN_FOOTNOTE.match(rest)
        if not prefix or not prefix.end():
            return rest
        rest = rest[prefix.end():].lstrip(' ')


def plan_unread_kind(line, below='', row=True, kinds='RST'):
    """'a task heading', 'a heading' or 'a T-n row' (for any requirement, scenario or task ID) when a line looks like
    one under any indent, list markers and quote markers, or is text that the line below underlines, else None. row:
    whether the line may be a table's row, which a pipe parts into cells, also in a link; outside a table a line is no
    row. kinds holds the letters of the IDs a row may have. Labels are found by plan_marked_label, headings and IDs written in HTML by plan_html_shown. Used on the lines
    the reader does not read, where GitHub may still show one."""
    rest = plan_unwrapped(line)
    if rest.strip() and not PLAN_SETEXT.match(rest) and not PLAN_BREAK.match(rest) and \
            PLAN_SETEXT.match(plan_unwrapped(below)):
        return 'a task heading' if plan_shows_task(rest) else 'a heading'
    atx = re.match(r'#{1,6}(?:[ \t]+(.*)|$)', rest)
    if atx:
        return 'a task heading' if plan_shows_task(atx.group(1) or '') else 'a heading'
    shown = plan_first_id(rest, kinds) if row else None  # also a row without pipes, which a table takes after its divider
    return f'a {shown} row' if shown else None


def plan_without_code(text):
    """Text in which no code span that plan_settled follows holds a tag, a character reference, a link, an image or a
    mark of emphasis: each character of those there is a full stop, which shows as text too. All offsets are kept."""
    for start, end in plan_settled(text)[1]:
        text = text[:start] + re.sub(r'[<>&*_~\\\[\]]', '.', text[start:end]) + text[end:]
    return text


def plan_contained_html(contained, covered=None):
    """The HTML blocks inside quotes and list items, from [(line, text inside the block, where)] in page order, as
    [(lines, texts without nested markers, where)]. A comment shows nothing and is left out. Each line in a block or a
    comment is added to covered, when given."""
    blocks, current, end, quotes = [], None, None, 0
    for number, text, where in contained:
        if current:  # a later line loses only the quote markers and indent of the block's first line
            rest = text
            for _ in range(quotes):
                rest = re.sub(r'^ {0,3}>[ \t]?', '', rest, count=1)
            rest = rest.lstrip(' \t')
            if where != current[2] or not end and (number != current[0][-1] + 1 or not rest.strip(' \t')):
                current = None  # HTML with an end of its own, such as a comment, runs over blank lines
        if current:
            current[0].append(number)
            current[1].append(rest)
            covered.add(number) if covered is not None else None
        else:
            rest = plan_unwrapped(text)
            quotes = re.sub(r'\[\^[^\]]*\]:', '', text[:len(text) - len(rest)]).count('>')
            end = plan_html_start(rest, False)
            if end is None:
                continue
            current = ([number], [rest], where)
            covered.add(number) if covered is not None else None
            if not re.match(r' {0,3}<!--', rest):  # a comment is followed to its end, and shows nothing
                blocks.append(current)
        if end and re.search(end, rest):
            current = None
    return blocks


def plan_html_shown(block, inline=False):
    """What a block of HTML may show that the reader names, as [(offset, what)], what as plan_unread_kind gives it:
    each heading tag, also over lines or left unclosed, at its text; and each line whose text, outside tags, shows a
    requirement, scenario or task ID, at the line's start. Inline, where the block is Markdown that holds HTML, only an
    ID after a table cell's tag counts, and the marks of emphasis, code, escapes and links are no text. HTML is not parsed further, so a heading tag in an
    attribute or a comment is named too: the reader may name more than GitHub shows, never less."""
    found = []
    heading_tag = r'<h([1-6])(?=[\s/>])' + PLAN_TAG_TEXT[1:]  # its attributes, a > in a quoted value ending none
    heading = re.compile(heading_tag + r'(.*?)(?:</h\1\s*>|(?=<h[1-6](?=[\s/>]|$))|\Z)', re.I | re.S)
    # a heading left unclosed ends where the next one starts; looked for again with no tag in a comment or a quoted value
    closed = block.rfind('>') + 1  # a comment and a tag end with >: after the last one none is looked for
    plain = re.sub(r'(?s)<!--.*?-->|' + PLAN_TAG_TEXT, lambda tag: tag.group(0)[0] + re.sub(
        '<', ' ', tag.group(0)[1:]) if not tag.group(0).startswith('<!--') else ' ' * len(tag.group(0)), block[:closed]) + block[closed:]
    for heading in [*heading.finditer(block), *(heading.finditer(plain) if plain != block else [])]:
        titles = [' '.join(plan_shown_text(PLAN_LINE_BREAK.sub(' ', title)).split())  # HTML ends a number without ;
                  for title in (heading.group(2), html.unescape(heading.group(2)))]
        found.append((heading.start(2) + len(heading.group(2)) - len(heading.group(2).lstrip()),
                      'a task heading' if any(map(PLAN_TASK_HEADING.match, titles)) else 'a heading'))
    text, at = [], []  # the block's text as shown, and the offset in the block each character comes from
    # a > in a comment or a quoted value ends no tag
    cell = re.search(r'(?i)<t[dh](?=[\s/>]|$)', block) if inline else None
    marks = r'\]\([^()\n]*\)|\]\[[^\[\]\n]*\]|[\[\]*_~`\\]|' if inline else ''
    pieces = marks + r'<!--.*?-->|' + PLAN_TAG_TEXT + r'|<[^>]*>?|&#?\w+;?|' + (r'[^<&\[\]*_~`\\]+' if inline else r'[^<&]+') + '|&'  # HTML ends a number without ;
    for piece in re.compile(pieces, re.S).finditer(block, cell.start() if cell else 0) if cell or not inline else []:
        if inline and piece.group(0)[0] in '[]*_~`\\':
            continue
        if piece.group(0).startswith('<'):  # a block or cell ends the text, formatting joins it, also over lines
            if re.match(r'</?(?:t[dhr]|th(?:ead)?|tbody|tfoot|table|caption|br|p|div|li|[uod]l|d[td]|h[1-6])(?=[\s/>]|$)',
                        piece.group(0), re.I):
                text.append(' '), at.append(piece.start())
            continue
        shown = PLAN_IGNORABLE.sub('', html.unescape(piece.group(0)) if piece.group(0).startswith('&') else piece.group(0))
        text += shown
        at += [piece.start() + min(index, len(piece.group(0)) - 1) for index in range(len(shown))]  # within a reference
    for shown in re.finditer(r'(?<![\w-])[RST]-[0-9]+(?![\w-])', ''.join(text)):
        start = block.rfind('\n', 0, at[shown.start()]) + 1  # named on the line its first character is written on
        found.append((start, f'a {shown.group(0)} row'))
    return found


def plan_shown_names(header, known):
    """{index: name} for the cells of a table's header line that GitHub shows as a name the pattern known finds, also
    when a name is outside what the plan subset reads, such as one in bold."""
    names = {}
    for at, cell in enumerate(re.split(r'(?<!\\)\|', header.strip().removeprefix('|'))):
        raised = plan_shown_text(re.sub(r'(?i)<sup>[^<]*</sup>', '', plan_without_footnotes(cell)))  # a footnote's mark is none of it
        found = known.fullmatch(plan_without_notes(raised))
        names.update({at: found.group(1)} if found else {})
    return names


def plan_feedback_names(header):
    """{index: name} for the cells of a table's header line that GitHub shows as a column of a feedback table, also when
    a name is outside what the plan subset reads, such as one in bold; empty unless Feedback or 反哺 is among them."""
    names = plan_shown_names(header, PLAN_FEEDBACK_NAME)
    return names if 'feedback' in plan_header_columns(names.values(), PLAN_FEEDBACK_COLUMNS)[0] else {}


class PlanHeader(list):
    """A table's column names as plan_block gives them, with veiled: {index: name} for the cells outside the subset, ''
    in the list, that GitHub shows as the name of a column the plan is read by. Such a column is there and not read."""

    def __init__(self, names, veiled):
        super().__init__(names)
        self.veiled = veiled


def plan_veiled(names):
    """(the names with those GitHub shows of a column whose header cell is outside the subset, the places of these).
    Beside a column of the same kind whose name is read, such a cell counts for nothing: the plan is read by the name
    that is read, as it is without the other."""
    read = set(plan_header_columns(names, PLAN_GAP_COLUMNS)[0])
    veiled = {at: name for at, name in getattr(names, 'veiled', {}).items()
              if not read & set(plan_header_columns([name], PLAN_GAP_COLUMNS)[0])}
    return [veiled.get(at, name) for at, name in enumerate(names)], set(veiled)


def plan_maybe_id(cell, kinds, apart=False):
    """The first match of PLAN_MAYBE_ID in the cell, or None, the cell looked through once: where a letter and a mark
    after it lead to no ID, those further on lead to none either. apart: no letter or digit may stand before it, as in PDF."""
    digits = [found.end() for found in re.finditer('[0-9]+', cell)]
    maybe, marked = (re.compile(form.format(kinds)) for form in (PLAN_MAYBE_ID, r'(?:[{}]|&#?\w+;)[^\w\s|-]'))
    for start in re.finditer(rf'(?<![^\W_])[{kinds}&]' if apart else rf'[{kinds}&]', cell) if digits else ():
        found = maybe.match(cell, start.start(), digits[-1])
        if found or marked.match(cell, start.start()):
            return found
    return None


def plan_without_footnotes(cell):
    """The cell without the marks of footnotes, such as [^1]; one in code is text."""
    marks = [*re.finditer(r'(?<!\\)\[\^[^\[\]\s]+\]', plan_without_code(cell))]
    parts = zip([0, *(mark.end() for mark in marks)], [*(mark.start() for mark in marks), len(cell)])
    return ''.join(cell[start:end] for start, end in parts).strip()


def plan_first_id(line, kinds='RST', apart=False):
    """The requirement, scenario or task ID a table row shows in its first cell, its outer pipe written or not, or
    None; also when the cell is outside what the plan subset reads, such as an ID in bold. A cell that may show an ID
    through a form the reader does not follow gives the ID as written, or T-n. An ID with a footnote mark counts. apart: as in plan_maybe_id. kinds holds the letters of the IDs."""
    cell = re.split(r'(?<!\\)\|', line.strip().removeprefix('|'))[0].strip()
    for text in dict.fromkeys([cell, plan_without_footnotes(cell)]):
        shown = plan_cell(text)[0]
        shown = PLAN_IGNORABLE.sub('', plan_shown_text(text) if shown is None else shown).strip()
        if re.fullmatch(rf'[{kinds}]-[0-9]+', shown):
            return shown
        maybe = plan_maybe_id(text, kinds, apart) if plan_settled(text)[0] is not None else None
        if maybe:
            return maybe.group(0) if re.fullmatch(rf'[{kinds}]-[0-9]+', maybe.group(0)) else 'T-n'
    return None


PLAN_RECORD = re.compile(r': failed at ([0-9a-f]{7,40})(?:, passed at ([0-9a-f]{7,40}))?$')  # where a first check ran
PLAN_MARK = re.compile('(?i:TBD|TBA|TODO)')  # a word that stands for an answer still to come
PLAN_MARK_WORDS = re.compile(  # a mark of its own, or words that . / and - join into one name, path or date
    r'(?<!等)待[定补]|…|[A-Za-z0-9_]+(?:[./-]+[A-Za-z0-9_]+)*|\.{3}')
PLAN_WHEN, PLAN_THEN, PLAN_THE, PLAN_SHALL = (re.compile(rf'(?<![A-Za-z]){word}(?![A-Za-z])')
                                              for word in ('WHEN', 'THEN', 'THE', 'SHALL'))
PLAN_CLAUSE = re.compile(PLAN_WHEN.pattern + r'\W*\w.*?' + PLAN_THEN.pattern + r'\W*\w.*', re.DOTALL)  # words after each
PLAN_GAP_COLUMNS = dict(PLAN_COLUMNS, requirements=PLAN_REQUIREMENTS_NAMES, **PLAN_TRACE_COLUMNS)
PLAN_HISTORY_SECONDS = 15  # for all the questions one run of check asks Git about the revisions plans record
PLAN_GAPS_SCOPE = ('What the rows of a plan lack that their shape does not show (R-23), under gaps: an acceptance that is '
                   'not WHEN … THEN … or WHEN … THE … SHALL …, a placeholder left in a cell, a requirement or scenario no '
                   'task names, a scenario that writes its when or its 假如 or 那么 more or less than once, a revision of a '
                   'first check that is not in the history of HEAD, a failure not before its pass, and in a marked plan a '
                   'scenario that came after the failing check without a feedback row of the task that adds it, said '
                   'only where the plan then can be compared for sure. Text '
                   'between 「 and 」 is an example and is not read. Reported only: the exit code and ready do not depend '
                   'on them. unchecked says what was not looked at and why. A named page is asked no more than its rows '
                   'and the revisions show.')
PLAN_GAPS_GATE = ('no gap is listed while the plan holds lines outside the plan subset (problems): put those right first, '
                  'then the rest is looked at')
PLAN_COUNTER_WORD = re.compile(r'[^\W_]+(?:[.-][^\W_]+)*')  # a run of letters and digits, joined by . or -
PLAN_ROMAN = re.compile('[ivxlc]{1,4}|[IVXLC]{1,4}')
PLAN_LABEL_END = re.compile(r'(?<!\d)[:：]|[:：](?!\d)')  # a colon, but not the one in 10:30
PLAN_NO_REPOSITORY = 'Git finds no repository here that it will read'  # there is none, or Git refuses the one there
PLAN_GAPS_NOTES = ('whether a task names each requirement and scenario was not asked: the page holds lines the reader '
                   'left unread (notes)')


def plan_outside_examples(text):
    """The text with every example, which stands between 「 and 」, blanked out; the rest keeps its place."""
    return re.sub('「[^「」]*」', lambda example: ' ' * len(example.group(0)), text)


def plan_bare(text):
    """What a text says: white space and the marks of an example are no part of it."""
    return re.sub(r'[\s「」]', '', text)


def plan_named(letter, text):
    """The IDs of one letter a cell names; a range such as S-1 to S-3 names only its two ends."""
    return re.findall(rf'(?<![\w-]){letter}-[0-9]+(?![\w-])', text)


def plan_placeholders(text):
    """The marks in a cell's text that stand for an answer still to come, outside its examples and in their order, as
    [(mark, whether it surely stands for one)]: TBD, TBA, TODO, 待定, 待补, … and three dots. A mark that is one part
    of a name or path, as todo is in tests/todo2.py, is none: a name has another part with a letter in it, which a
    date has not. Sure are only an ellipsis in a cell that holds nothing but ellipses and dots outside its examples
    (elsewhere it shortens a text or stands between the ends of a range), a Latin mark in capitals (3 todo counts
    tests) and 待定 or 待补 that
    no letter, digit or character goes on after (待定项 names a thing). Measured on the tables of two projects, the
    other forms were mostly not placeholders (docs/wiki/sdd-roadmap.md, F-39)."""
    found, shown = [], plan_outside_examples(text)
    alone = not re.sub(r'[….\s]', '', shown)  # nothing but ellipses and dots
    for words in PLAN_MARK_WORDS.finditer(shown):
        whole = words.group(0)
        parts = [part for part in re.split('[./-]+', whole) if part]
        if whole[0] == '待':
            found.append((whole, not re.match(r'\w', shown[words.end():words.end() + 1])))
        elif not re.search('[A-Za-z0-9_]', whole):
            found.append((whole, alone))
        elif not any(re.search('[A-Za-z]', part) and not PLAN_MARK.fullmatch(part) for part in parts):
            found += [(part, part.isupper()) for part in parts if PLAN_MARK.fullmatch(part)]
    return found


def plan_counter(word):
    """Whether a run of letters and digits joined by . or - counts a clause and says nothing. Each part of it is one
    character, a Roman numeral of up to 4 letters, a number with at most 4 characters before it and 1 after it, as
    in 12, AC1, 1a, 第三条 and 步骤一, or a label of at most 4 characters without a digit whose number follows, with
    nothing between them but parts of one character and Roman numerals, as AC is in AC-1 and in AC-A-1; joined
    parts hold a number among them. In 1.Rows a word follows the counter and ORDER-12 names something. A short
    condition with a number in it, as 失败3次, has the shape of a counter and is taken for one. A digit is a
    character Unicode calls a number, so ① and １ are and the 参 of 参数 is not, or one of 零一二三四五六七八九十百."""
    def digit(char):
        return unicodedata.category(char)[0] == 'N' or char in '零一二三四五六七八九十百'

    def number(piece):
        start = next((at for at, char in enumerate(piece) if digit(char)), len(piece))
        end = next((at for at in range(start, len(piece)) if not digit(piece[at])), len(piece))
        return start <= 4 and end > start and len(piece) - end <= 1

    def short(piece):
        return len(piece) == 1 or bool(PLAN_ROMAN.fullmatch(piece))

    pieces = re.split('[.-]', word)
    if len(pieces) > 1 and not any(map(digit, word)):  # e.g and a.m
        return False
    follows = False  # whether a number comes next, with nothing before it but short parts
    for piece in reversed(pieces):
        if number(piece):
            follows = True
        elif not short(piece):
            if len(piece) > 4 or any(map(digit, piece)) or not follows:
                return False
            follows = False
    return True


def plan_counts_only(text):
    """Whether what stands before the first WHEN of an acceptance only introduces or counts the clause: words up to a
    colon, and after them nothing but counters (plan_counter), as in 1., (a), AC-1.2, ①, 一、, 第一条 and
    Acceptance: 1. The colon of a time or ratio, with a digit on each side, ends no label. Any other word says
    something, and that is a clause."""
    return all(map(plan_counter, PLAN_COUNTER_WORD.findall(PLAN_LABEL_END.split(text)[-1])))


def plan_shall(clause):
    """Whether a clause reads WHEN … THE … SHALL …, with a word after each, as EARS writes an event."""
    when = PLAN_WHEN.match(clause)
    at = when.end() if when else None
    for word in (PLAN_THE, PLAN_SHALL, None):
        said = re.compile(r'\w').search(clause, at) if at is not None else None
        if not said:
            return False
        found = word.search(clause, said.start() + 1) if word else said
        at = found.end() if found else None
    return True


def plan_acceptance_clauses(text):
    """An acceptance outside its examples, cut before each WHEN, as [(clause as written, kind)]: then for one WHEN and
    one THEN with words after each, shall for WHEN … THE … SHALL … without a THEN, neither for any other. What stands
    before the first WHEN is a clause unless it only counts or introduces the clause (plan_counts_only)."""
    shown = plan_outside_examples(text)
    starts = [when.start() for when in PLAN_WHEN.finditer(shown)]
    if not starts or re.search(r'\w', shown[:starts[0]]) and not plan_counts_only(shown[:starts[0]]):
        starts.insert(0, 0)
    found = []
    for start, end in zip(starts, starts[1:] + [len(shown)]):
        clause = shown[start:end]
        thens = sum(1 for _ in PLAN_THEN.finditer(clause))
        kind = ('then' if thens == 1 and PLAN_CLAUSE.fullmatch(clause) else
                'shall' if not thens and plan_shall(clause) else 'neither')
        found.append((text[start:end].strip(' ；;'), kind))
    return found


def plan_case_counts(text):
    """How often a scenario writes, outside its examples, the word that opens each of its parts: when for one in
    English, as its then may also mean afterwards, and 假如, 当 and 那么 for one in Chinese."""
    shown = plan_outside_examples(text)
    if shown.lower().startswith('given'):
        return {'when': len(re.findall(r'(?i)\bwhen\b', shown))}
    return {word: shown.count(word) for word in ('假如', '当', '那么')}


def plan_case_gap(name, text, words=('when', '假如', '那么')):
    """What a scenario lacks that writes one of words more or less than once outside its examples, or None. 当 is not
    among them unless asked for: it is also part of words such as 当前, which cannot be told from a second trigger."""
    wrong = ' and '.join(f'{word} {count} times' for word, count in plan_case_counts(text).items()
                         if count != 1 and word in words)
    return f'{name} writes {wrong} outside 「」, not once' if wrong else None


def plan_id_order(name):
    """A key that sorts IDs such as S-12 by their number, however long it is."""
    digits = name[2:].lstrip('0')
    return len(digits), digits


def plan_numbers_then(now, early):
    """({ID: the number it had in an earlier plan}, for those of {ID: words} that stand in [(ID, words)] in the same
    words; the numbers of the rows left over). One row then is one row now, first that of the same number: a copy was
    not there."""
    left, found, order = {}, {}, sorted(now, key=plan_id_order)
    for other, words in early:
        left.setdefault(words, []).append(other)
    for name in order:
        if name in left.get(now[name], ()):
            left[now[name]].remove(name)
            found[name] = name
    for name in order:
        if name not in found and left.get(now[name]):
            found[name] = left[now[name]].pop(0)
    return found, {name for names in left.values() for name in names}


def plan_scenarios_then(needs, cases, needs_then, cases_then):
    """plan_numbers_then for a plan's requirements, {ID: words}, and for its scenarios, {ID: (requirement, words)},
    against those of an earlier plan, [(ID, the same)] of each: (the first, the second). A scenario is the one it
    was where its words are and its requirement is, under whatever number that has now."""
    same, other = plan_numbers_then(needs, needs_then)
    taken = set(same.values())
    # a requirement in other words is the one it was, unless that has moved
    cases = {name: (same.get(need, None if need in taken else need), case) for name, (need, case) in cases.items()}
    return (same, other), plan_numbers_then(cases, cases_then)


def plan_written_before(needs, cases, needs_then, cases_then):
    """Of a plan's requirements, {ID: words}, and scenarios, {ID: (requirement, words)}: the IDs of those an earlier
    plan, [(ID, the same)], already held in the same words and, for a scenario, of the same requirement, under this
    number or another, as a merge may renumber them; and the numbers of its other rows, whose words changed since or
    which are gone."""
    (same, other_needs), (found, other_cases) = plan_scenarios_then(needs, cases, needs_then, cases_then)
    return {*same, *found}, other_needs | other_cases


def plan_says(text):
    """Whether a cell as it is written says something that tells its row from another: a letter or digit, and no
    mark that surely stands for an answer still to come. A mark shown as an example is none."""
    return bool(re.search(r'\w', text)) and not any(sure for _, sure in plan_placeholders(text))


def plan_telling(rows):
    """The IDs of a plan's requirement and scenario rows that say something (plan_says): for a requirement its words
    or its acceptance, for a scenario its case."""
    return {name for name, row, _ in rows if name[0] in 'RS' and any(
        plan_says(row.get(key) or '') for key in (('requirements', 'acceptance') if name[0] == 'R' else ('scenario',)))}


def plan_held_then(needs, cases, needs_then, cases_then):
    """For what check may say of a scenario: (the IDs of the scenarios the earlier plan held word for word; the
    numbers that plan gave a scenario; those of them no row has word for word now; the IDs of the requirements and
    scenarios of today that the earlier plan held word for word). A scenario is the one it was by its words, as
    plan_written_before pairs them, and a row left over by its words alone: its requirement may have another number
    or other words since, or the table had no requirement column. A row whose words are not read is no row of the
    other plan. Where a row of then is left over, a scenario under a new number may be it in other words, whether
    or not its old number is a row now: a new row may have taken that."""
    (same, _), (found, left) = plan_scenarios_then(needs, cases, needs_then, cases_then)
    more, left = plan_numbers_then({name: case for name, (_, case) in cases.items() if name not in found},
                                   [(name, case) for name, (_, case) in cases_then if name in left])
    found = {name for name in {*found, *more} if cases[name][1]}
    return found, {name for name, _ in cases_then}, left | {name for name, said in cases_then if not said[1]}, {*same, *found}


def plan_state_name(text):
    """The state a cell names, '' for none of the known ones, and None for a cell left unread or one that starts as a
    known state and goes on in a way that is not read: it may be any."""
    if text is None:
        return None
    found = PLAN_STATE.match(text.strip().lower())
    return PLAN_STATES[found.group(1)] if found else None if text.strip().lower().startswith(tuple(PLAN_STATES)) else ''


def plan_gap_rows(tables):
    """The rows a plan's gaps are looked for in: those with an ID R-n, S-n or T-n and, in a table with a feedback
    column, F-n, as [(ID, {kind of PLAN_GAP_COLUMNS: text}, the cells read but for the state)]. A kind is None where
    the cell is unread, the table names the column twice, or the reader left the column's name unread (PlanHeader).
    said holds the row's second cell, what a task is to bring about, or None where that cell is unread or stands
    under a column the plan is read by. A state is no place for a placeholder:
    a page may have states of its own, TODO among them."""
    found = []
    for names, rows in tables:
        shown, veiled = plan_veiled(names)
        columns, twice = plan_header_columns(shown, PLAN_GAP_COLUMNS)
        letters = 'RSTF' if 'feedback' in plan_header_columns(shown, PLAN_FEEDBACK_COLUMNS)[0] else 'RST'
        states = {at for at, name in enumerate(shown) if plan_header_columns([name], {'state': PLAN_COLUMNS['state']})[0]}
        for cells in rows:
            name = (cells[0] or '').strip()
            if re.fullmatch(f'[{letters}]-[0-9]+', name):
                row = {kind: None if cells[at] is None or kind in twice or at in veiled else cells[at].strip()
                       for kind, at in columns.items()}
                row['said'] = cells[1].strip() if len(cells) > 1 and cells[1] is not None and 1 not in {*columns.values(), *veiled} else None
                found.append((name, row, [cell for at, cell in enumerate(cells) if cell is not None and at not in states]))
    return found


def plan_row_gaps(rows, headed=(), cross=True):
    """What the rows of plan_gap_rows and the tasks written as headings lack, as (gaps, records, unread): only what is
    sure. An acceptance with a clause that is neither WHEN … THEN … nor WHEN … THE … SHALL …; a placeholder in a cell
    read, of a table row; with cross, a requirement and a scenario that no task names which is not dropped, unless it
    is dropped or the scenario's requirement is; a scenario that writes when, 假如 or 那么 more or less than once.
    Requirements are asked for only where every task is a table row with its requirements read, scenarios only where
    a task, dropped or not, has a scenarios cell and none of those of a task not dropped is unread. records holds
    (task, row, failing revision, passing
    revision or None) for each first check that says where it ran, unread the tasks whose first check says so in a
    form that is not read."""
    acceptance, marks, unserved, cases, records, unread = [], [], [], [], [], []
    tasks = [(name, row, row.get('state', '')) for name, row, _ in rows if name[0] == 'T']
    live = [(name, row) for name, row, state in (*tasks, *headed) if plan_state_name(state) != 'dropped']
    asked = {'R': cross and bool(tasks) and not headed and
             all(isinstance(row.get('requirements'), str) for _, row, _ in tasks),
             'S': cross and all(row.get('scenario', '') is not None for _, row in live) and
             any(isinstance(row.get('scenario'), str) for _, row, _ in (*tasks, *headed))}
    named = {name for _, row in live for letter, kind in (('R', 'requirements'), ('S', 'scenario'))
             for name in plan_named(letter, row.get(kind) or '')}
    dropped = {name for name, row, _ in rows  # also where the state may say so
               if name[0] in 'RS' and plan_state_name(row.get('state', '')) in ('dropped', None)}
    for name, row, cells in rows:
        marks += [f'{name} holds a placeholder: {mark}' for cell in cells for mark, sure in plan_placeholders(cell) if sure]
        if name[0] == 'R' and plan_has_content(row.get('acceptance') or ''):
            acceptance += [f'{name} has an acceptance that is not WHEN … THEN …: {clause}'
                           for clause, kind in plan_acceptance_clauses(row['acceptance']) if kind == 'neither']
        need, state = row.get('requirements', ''), plan_state_name(row.get('state', ''))
        if name[0] in 'RS' and asked[name[0]] and ('acceptance' if name[0] == 'R' else 'scenario') in row and \
                name not in named and state not in (None, 'dropped') and need is not None and \
                not (name[0] == 'S' and dropped & set(plan_named('R', need))):
            unserved.append(f'{name} is named by no task')
        if name[0] == 'S' and row.get('scenario') and PLAN_SCENARIO.fullmatch(row['scenario']):
            cases += [gap for gap in [plan_case_gap(name, row['scenario'])] if gap]
    for name, row, _ in (*tasks, *headed):
        check = row.get('first check') or ''
        record = PLAN_RECORD.search(check)
        if record and 'failed at' not in check[:record.start()]:
            records.append((name, row, *record.groups()))
        elif 'failed at' in check:  # also where it says so twice: the form is one record
            unread.append(name)
    return acceptance + marks + unserved + cases, records, unread


class PlanHistory:
    """The commits HEAD reaches and the pages they hold, asked of Git at most once in a run of check and only when a
    plan records a revision. Every question shares one time limit. A revision a plan writes is never handed to Git:
    it is looked up among the full names Git listed."""

    def __init__(self, root, seconds=None):
        self.root, self.seconds, self.deadline = root, seconds, None
        self.loaded, self.reason, self.prefix, self.limit, self.steps = False, None, '', seconds, 0
        self.order, self.parents, self.short, self.pages, self.walked = {}, {}, {}, {}, {}

    def left(self):
        """The seconds left of the run's time for Git, which starts with the first question."""
        if self.deadline is None:
            self.limit = PLAN_HISTORY_SECONDS if self.seconds is None else self.seconds
            self.deadline = time.monotonic() + self.limit
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired('git', 0)
        return left

    def ask(self, *args, raw=False):
        return history_git(self.root, *args, timeout=self.left(), raw=raw)

    def load(self):
        """Why the history cannot be read, or None once it is."""
        if not self.loaded:
            self.loaded = True
            try:
                self.reason = self.read()
            except subprocess.TimeoutExpired:
                self.reason = HISTORY_UNAVAILABLE['timeout']
            except OSError:
                self.reason = HISTORY_UNAVAILABLE['git_missing']
        return self.reason

    def read(self):
        code, inside = self.ask('rev-parse', '--is-inside-work-tree')
        if code:
            refusal = history_refusal(self.root, self.left)
            return PLAN_NO_REPOSITORY if refusal == 'not_a_repository' else HISTORY_UNAVAILABLE[refusal]
        if inside.strip() != 'true':
            return PLAN_NO_REPOSITORY
        if self.ask('rev-parse', '--is-shallow-repository')[1].strip() != 'false':
            return 'the clone is shallow, so its history is not whole'
        code, prefix = self.ask('rev-parse', '--show-prefix')
        code, listing = self.ask('rev-list', '--topo-order', '--parents', 'HEAD', '--') if not code else (code, '')
        if code:
            return 'HEAD names no commit that Git lists'
        for at, line in enumerate(listing.split('\n')):
            names = line.split()
            if not all(re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', name) for name in names):
                return 'Git listed a commit in a form that is not read'
            if names:
                self.order[names[0]], self.parents[names[0]] = at, names[1:]
                self.short.setdefault(names[0][:7], []).append(names[0])
        self.prefix = prefix.strip('\n')
        return None

    def commits(self, revision):
        """The commits of the history whose full name starts with the revision a plan writes."""
        return [name for name in self.short.get(revision[:7], ()) if name.startswith(revision)]

    def before(self, early, late):
        """Whether the commit early is an ancestor of the commit late, and not late itself. Asked once for a pair of
        commits; the steps of all the walks of a run count against its time."""
        if (early, late) not in self.walked:
            self.walked[early, late] = self.walk(early, late)
        return self.walked[early, late]

    def walk(self, early, late):
        limit, seen, todo = self.order[early], {late}, [late]
        while todo:
            for parent in self.parents.get(todo.pop(), ()):
                if parent == early:
                    return True
                if parent not in seen and self.order.get(parent, limit) < limit:  # an ancestor is listed after
                    seen.add(parent)
                    todo.append(parent)
            self.steps += 1
            if not self.steps % 4096 and time.monotonic() > self.deadline:
                raise subprocess.TimeoutExpired('git', 0)
        return False

    def page_at(self, commit, page):
        """(the text a commit of the history holds of a page, None), or (None, why it was not read)."""
        if (commit, page) not in self.pages:
            self.pages[commit, page] = self.read_page(commit, page)
        return self.pages[commit, page]

    def listed(self, commit, page):
        """(the name of the object a commit of the history holds as the page, None), or (None, why there is none)."""
        code, listed = self.ask('ls-tree', '--full-tree', '-z', commit, '--', self.prefix + page, raw=True)
        entries = [entry for entry in listed.split(b'\0') if entry]
        if code:
            return None, 'Git did not list the page there'
        if not entries:
            return None, 'the page was not there'
        kind = entries[0].split(b'\t', 1)[0].split()
        if len(entries) != 1 or len(kind) != 3 or kind[0] not in (b'100644', b'100755') or kind[1] != b'blob' or \
                not re.fullmatch(b'[0-9a-f]{40}|[0-9a-f]{64}', kind[2]):
            return None, 'the page was not a file there'
        return kind[2].decode('ascii'), None

    def read_page(self, commit, page):
        name, reason = self.listed(commit, page)
        if reason:
            return None, reason
        code, content = self.ask('cat-file', 'blob', name, raw=True)
        if code:
            return None, 'what the page held there is not in this clone'
        try:
            return content.decode('utf-8-sig'), None
        except UnicodeDecodeError:
            return None, 'the page was not UTF-8 there'

    def held(self, page):
        """None where the commit HEAD names holds the page, else why its history is not taken for that of the plan."""
        reason = self.listed(next(iter(self.order)), page)[1] if self.order else 'the page was not there'
        return {'the page was not there': 'the commit HEAD names does not hold this page',
                'the page was not a file there': "what the commit HEAD names holds at this page's path is not a file",
                'Git did not list the page there': 'Git did not list what the commit HEAD names holds'}.get(reason)


def plan_unread_markers(raw, entries):
    """The numbers of the lines that hold a plan marker the reader did not take for one, for plan_sections, which
    reports each as a plan. None is reported in a code block that opens after a blank line and that both the reader
    and a plain fence scan see: the reader may have misread the page (a comment, an HTML block, a code span across
    lines), the plain scan does not know comments, and an HTML block that ends at a blank line can hold what looks
    like a fence."""
    read, fence, found = {number for number, _, kind in entries if kind == 'marker'}, None, []
    code = {number for number, _, kind in entries if kind == 'code'}
    shown_as_code, after_blank, indented = False, True, False  # the page start counts as a blank line
    for number, line in enumerate(raw, 1):
        run = re.match(r' {0,3}(`{3,}(?=[^`]*$)|~{3,})', line)
        blank = not line.strip(' \t')
        depth = len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip(' '))
        if fence is not None and run and run.group(1)[0] == fence[0] and \
                len(run.group(1)) >= min(len(fence), 255) and not line[run.end():].strip(' \t'):
            fence = None
        elif fence is None and run:
            fence, shown_as_code = run.group(1), after_blank  # HTML that ends at a blank line cannot hold it
        elif fence is None and not blank:
            indented = depth >= 4 and (after_blank or indented)  # indented code; after text it continues the text
        if line.strip(' \t') in (PLAN_OPEN, PLAN_CLOSE) and number not in read and not run and \
                not (fence is not None and shown_as_code and number in code) and not (fence is None and indented):
            found.append(number)
        if fence is None:
            after_blank = blank
    return found


def plan_marked_count(entries, raw):
    """How many plans check reports for a page of the lines raw, read as entries (plan_page): one for each marker
    that stands outside a plan, an opening one or a closing one without its opening, and one for each marker line
    that is not read (plan_unread_markers). A marker opened again inside a plan opens none."""
    count, inside = 0, False
    for _, line, kind in entries:
        if kind == 'marker':
            count, inside = count + (not inside), line == PLAN_OPEN
    return count + len(plan_unread_markers(raw, entries))


def plan_marked_tables(text, page, root):
    """(the tables of the marked plans in a page's text that are closed, whether every plan was read whole, how many
    it marks as plan_marked_count counts them, whether a line that is a plan marker is not read as one), or None
    where the text marks none. An image is not looked up: what an earlier text showed is no longer on disk. A marker
    line in code, or indented as code is, may mark a plan where the page is shown: in a list item it is no code."""
    raw, start, tables, whole, entries = plan_lines(text), None, [], True, plan_page(text)[0]
    for number, line, kind in entries:
        if kind != 'marker':
            continue
        if line == PLAN_OPEN:
            start, whole = (number, whole) if start is None else (start, False)
        elif start is None:
            whole = False
        else:
            read, _, problems = plan_block('\n'.join(raw[start:number - 1]) + '\n', page, root, start + 1)
            problems = [at for problem in problems for at in [re.match('line ([0-9]+)', problem)]
                        if not (at and PLAN_SUBSET_IMAGE.fullmatch(raw[int(at.group(1)) - 1]))]
            tables, whole, start = tables + read, whole and not problems, None
    count, read = plan_marked_count(entries, raw), {number for number, _, kind in entries if kind == 'marker'}
    veiled = any(line.strip(' \t') in (PLAN_OPEN, PLAN_CLOSE) and number not in read for number, line in enumerate(raw, 1))
    return (tables, whole and start is None, count, veiled) if count else None


def plan_said(rows):
    """What a plan's requirement and scenario rows say, for plan_written_before: ([(ID, (words, acceptance))],
    [(ID, (requirement, case))]), or None where a cell that says it is not read."""
    needs, cases = [], []
    for name, row, _ in rows:
        said = (row.get('requirements', ''), row.get('acceptance' if name[0] == 'R' else 'scenario', ''))
        if name[0] in 'RS' and None in said:
            return None
        if name[0] in 'RS':
            (needs if name[0] == 'R' else cases).append((name, tuple(map(plan_bare, said))))
    return needs, cases


def plan_tasks_said(rows):
    """[(number, what it says, or None where 2 tasks say the same or it is not read)] of a plan's task rows: words
    that several tasks say, as an owner or a priority in the second column, tell no task apart."""
    said = [(name, plan_bare(row['said'] or '') or None) for name, row, _ in rows if name[0] == 'T']
    words = [words for _, words in said]
    return [(name, text if words.count(text) == 1 else None) for name, text in said]


def plan_then(text, page, root):
    """What the plan an earlier text of a page marks says, for plan_late_scenarios: (why it is not compared or None,
    plan_said of its rows, [(number, what it says)] of its tasks)."""
    early = plan_marked_tables(text, page, root)
    if early is None:
        return 'the page marked no plan there', None, None
    if early[2] != 1:  # which of them a task of today belonged to is not told
        return f'the page marked {early[2]} plans there', None, None
    if early[3]:
        return 'the page there holds a line that is a plan marker and is not read as one', None, None
    if not early[1]:
        return 'the plan there holds lines the check does not read', None, None
    rows = plan_gap_rows(early[0])
    return None, plan_said(rows), plan_tasks_said(rows)


def plan_late_scenarios(name, row, now, told, then, marked=1, says=(), telling=()):
    """For a task whose first check failed at a revision: (the scenarios it names that the marked plan then, from
    plan_then, lacked in any words and under any number, and that no feedback row of the task adds; why this was
    not compared, or None). now is plan_said of the plan today, told what its feedback rows decide, marked how many
    plans the page marks today, says plan_tasks_said of its tasks, telling plan_telling of its rows. Only what is
    sure: the plan then must be the one plan of the page, hold the task, under its number or saying the same in
    words no other task of either plan says, and share with the plan of today a requirement or scenario in the same
    words that says something; a scenario whose number stood then, in whatever words, is left to the review; and
    where a scenario of that plan stands in no row word for word now, one under a new number may be it in other
    words."""
    reason, said, tasks = then
    if reason is None and marked != 1:
        reason = f'the page marks {marked} plans now'
    if reason:
        return [], reason
    if now is None or said is None or row.get('scenario', '') is None or \
            any(task in (None, name) and decision is None for task, decision in told):
        return [], 'a requirement, scenario or feedback row is not read whole'
    words = dict(says).get(name)
    if not any(task == name or words and other == words for task, other in tasks):
        return [], f'the plan there held no {name}, by its number or by what it says'
    same, stood, gone, shared = plan_held_then(dict(now[0]), dict(now[1]), *said)
    if not shared & set(telling):  # a task of the same number or words is in many plans
        return [], 'the plan there shares no requirement or scenario with this one'
    added = {item for task, decision in told if task == name
             for found in [PLAN_FEEDBACK.fullmatch(decision)] if found and (found.group(1) or '').lower() in ('add', '补充')
             for item in re.findall('[RS]-[0-9]+', found.group(2))}
    cases = dict(now[1])
    late = [item for item in dict.fromkeys(plan_named('S', row.get('scenario', '')))
            if item in cases and item not in same | stood | added]
    if late and gone:
        return [], (f'the plan there held {", ".join(sorted(gone, key=plan_id_order))} in words no row has now, which '
                    f'{", ".join(late)} may be in other words')
    return late, None


def plan_late_reader(tables, page, root, marked=1):
    """late(name, row, text) for plan_revision_gaps, from the tables of a marked plan: plan_late_scenarios, with what
    the plan says today read once, when first asked, and each earlier text of the page once."""
    now, then = [], {}

    def late(name, row, text):
        if not now:
            told = []
            plan_feedback(tables, set(), [], set(), told=told)
            rows = plan_gap_rows(tables)
            now.extend((plan_said(rows), told, plan_tasks_said(rows), plan_telling(rows)))
        if text not in then:
            then[text] = plan_then(text, page, root)
        return plan_late_scenarios(name, row, now[0], now[1], then[text], marked, now[2], now[3])
    return late


def plan_revision_gaps(records, history, page, late=None):
    """What the first checks that say where they ran lack in the Git history, as (gaps, unchecked): a revision that
    no commit HEAD reaches starts with, or that several do, and a failure that is not before its pass. late, given
    for a marked plan, compares the plan at a failing revision (plan_late_reader); a dropped task names nothing, so
    it is not asked, nor one whose state may say dropped, which is said. What the listing of the history answers is asked of every record first: when the time runs
    out over the pages of earlier revisions, what was found stays."""
    reason = history.load()
    try:
        if reason is None:
            reason = history.held(page)
    except subprocess.TimeoutExpired:
        reason = HISTORY_UNAVAILABLE['timeout']
    if reason:
        return [], [f'the revisions the first checks record were not looked up: {reason}']
    found, known, unchecked = [[] for _ in records], [], []
    try:
        for (name, row, failed, passed), gaps in zip(records, found):
            commits = {revision: history.commits(revision) for revision in (failed, passed) if revision}
            known.append(commits[failed])
            for revision, named in commits.items():
                if len(named) != 1:
                    gaps.append(f'{name} names {revision}, which ' + (f'{len(named)} commits of this history start with'
                                                                     if named else 'is not in this history'))
            if passed and all(len(named) == 1 for named in commits.values()) and \
                    not history.before(commits[failed][0], commits[passed][0]):
                gaps.append(f'{name} fails at {failed}, which is not before {passed}')
        for (name, row, failed, passed), gaps, commits in zip(records, found, known):
            state = plan_state_name(row.get('state', ''))
            if late and len(commits) == 1 and state != 'dropped':
                text, reason = (None, f'the state of {name} may say dropped') if state is None else history.page_at(commits[0], page)
                items, reason = late(name, row, text) if reason is None else ([], reason)
                gaps += [f'{name} names {item}, which the plan at {failed} lacks and no feedback row of its own adds'
                         for item in items]
                if reason:
                    unchecked.append(f'what {name} names was not compared with the plan at {failed}: {reason}')
    except subprocess.TimeoutExpired:
        unchecked.append(f'the revisions the first checks record were not all looked up: the {history.limit:g} seconds '
                         'one run gives Git ran out')
    return [gap for gaps in found for gap in gaps], unchecked


def plan_reported_gaps(read, history, page):
    """{'gaps': [...]} and, where something was not looked at, 'unchecked': [...], from read(), which gives (gaps,
    records, unread) as plan_row_gaps does and the reader of late scenarios or None. Reported only: nothing that
    goes wrong in this reading stops check, it is said under unchecked."""
    gaps, unchecked = [], []
    try:
        gaps, records, unread, late = read()
        unchecked += [f'{name} says where its first check failed in a form that is not read, so its revisions were '
                      'not looked up' for name in unread]
        if records:
            found, more = plan_revision_gaps(records, history, page, late)
            gaps, unchecked = gaps + found, unchecked + more
    except Exception as error:  # reported only; plan_revision_gaps says itself when Git runs out of time
        unchecked.append(f'the gaps were not all looked for: the reading stopped with {type(error).__name__}')
    return {'gaps': list(dict.fromkeys(gaps)), **({'unchecked': list(dict.fromkeys(unchecked))} if unchecked else {})}


def plan_marked_gaps(tables, problems, root, page, history, marked=1):
    """The gaps of a marked plan (plan_reported_gaps), on a page that marks so many plans. While the plan holds lines
    outside the plan subset, none is listed: what a hidden row or cell lacks cannot be told."""
    if problems:
        return {'gaps': [], 'unchecked': [PLAN_GAPS_GATE]}
    return plan_reported_gaps(lambda: (*plan_row_gaps(plan_gap_rows(tables)), plan_late_reader(tables, page, root, marked)),
                              history, page)


def plan_declared_gaps(tables, headed, notes, page, history, loose=()):
    """The gaps of a page the manifest names under plans (plan_reported_gaps): what its table rows lack and whether
    the revisions are in the history. Whether a task names each requirement and scenario is asked only where the
    reader left no line unread, whether one names each scenario only where no task heading has a Scenarios label that
    may go on (loose, from plan_task_sections; the places of such tasks), and never whether a scenario came after
    its check."""
    loose = [at for at in loose if plan_state_name(headed[at][2]) != 'dropped']  # a dropped task names nothing
    places = set(loose)
    asked = [(name, dict(row, scenario=None) if at in places else row, state) for at, (name, row, state) in enumerate(headed)]
    report = plan_reported_gaps(lambda: (*plan_row_gaps(plan_gap_rows(tables), asked, not notes), None), history, page)
    try:
        rows = plan_gap_rows(tables)
    except Exception:  # said above
        rows = []
    said = []
    if notes and any(name[0] in 'RS' for name, _, _ in rows):
        said.append(PLAN_GAPS_NOTES)
    elif loose and any(name[0] == 'S' and 'scenario' in row for name, row, _ in rows):
        said.append('whether a task names each scenario was not asked: the Scenarios label of '
                    f'{", ".join(headed[at][0] for at in loose)} is empty or goes on in the line after it')
    return dict(report, unchecked=said + report.get('unchecked', [])) if said else report


def declared_plan(root, page, history=None):
    """A page the manifest names under plans, read at its top level: its task headings and the T-n rows of its tables
    in the plan subset, with their trace. Reported only; the plan section shape that a marker asks for is not
    checked. What the reader leaves out that GitHub may show as a heading, a label or a task row is named in notes.
    With history, a PlanHistory, as check gives it, the page's gaps are reported too (plan_declared_gaps)."""
    path = local(root, page)
    if not path.is_file():
        return {'page': page, 'tasks': 0, 'notes': ['the page does not exist'],
                'trace': {'traced': 0, 'untraced': [], 'missing': []},
                **({'gaps': [], 'unchecked': ['the page does not exist, so nothing was looked at']} if history is not None else {})}
    text = path.read_text(encoding='utf-8-sig', errors='replace')
    lines, native, tables, notes = plan_lines(text), plan_native(text), [], []
    if '\x00' in text:
        notes.append(f'line {len(plan_lines(text.split(chr(0))[0] + chr(0)))}: {PLAN_NUL}')
    for header, delimiter, rows, own in native['tables']:
        named = plan_feedback_names(lines[header - 1])
        kinds = 'RSTF' if named else 'RST'  # a row F-n is feedback only in a table with that column
        shown = plan_first_id(lines[header - 1], kinds)
        if shown:
            notes.append(f'line {header}: a {shown} row in the header of a table, which the reader does not read')
        block = [header, delimiter] + rows
        if own:  # the table alone, its lines kept in place, so that the subset's notes name page lines; the subset
            # reader refuses a row that does not start and end with |
            shown = [lines[at - 1] if at in block else '' for at in range(1, len(lines) + 1)]
            read, _, found = plan_block('\n'.join(shown) + '\n', page, root)
            if len(read) == 1 and len(read[0][1]) == len(rows):
                tables += read
                fed = named and any(plan_first_id(lines[at - 1], 'F') for at in rows)
                # only what bears on what was read: a requirement, scenario or task row with a cell left unread, and the
                # header of a feedback table or of one with such rows where it leaves the name of a column of theirs unread
                notes += [note for note in found for at in [re.match('line ([0-9]+)', note)]
                          if at and (plan_first_id(lines[int(at.group(1)) - 1], kinds) or
                                     fed and int(at.group(1)) == header)]
                if getattr(read[0][0], 'veiled', None) and not fed and not plan_first_id(lines[header - 1], kinds) and \
                        any(plan_first_id(lines[at - 1]) for at in rows):
                    notes += [note for note in found if note.startswith(f'line {header}:')]
                for at, cells in zip(rows, read[0][1]):
                    shown = plan_first_id(lines[at - 1], kinds)
                    if shown and cells[0] and cells[0].strip() != shown:
                        notes.append(f'line {at}: a {shown} row whose ID is written with a character that takes no '
                                     'room, which the reader does not read')
                continue
        notes += [f'line {at}: a {plan_first_id(lines[at - 1], kinds)} {PLAN_OUTSIDE_ROW}' for at in rows
                  if plan_first_id(lines[at - 1], kinds)]
    loose = []
    headed, unread, _ = plan_task_sections(text, loose)
    notes += unread
    for number, what, where in native['unread']:
        stop = number in native['stops']
        notes.append(f'line {number}: {what} inside {where}, which the reader does not read'
                     + ('; ' + PLAN_STOPPED if stop else ''))
    trace = plan_trace(tables, headed, plan_left_unread(lines, notes))
    gaps = plan_declared_gaps(tables, headed, notes, page, history, loose) if history is not None else {}
    if any(kind == 'marker' for _, _, kind in plan_page(text)[0]):
        notes = notes + ['the page also marks a plan section, which check reads as a marked plan where a route cites '
                         'the page']
    return {'page': page, 'tasks': trace['traced'] + len(trace['untraced']), 'notes': sorted(
        notes, key=lambda note: int(re.match('line ([0-9]+)', note).group(1)) if note.startswith('line ') else 10 ** 9),
        'trace': trace, **gaps}


def plan_sections(root, manifest):
    """Marked plan sections on the Markdown pages routes cite, and plan-like headings whose section holds no marker."""
    pages = sorted({doc.split('#', 1)[0] for row in manifest['routes'] for doc in row.get('docs', [])
                    if isinstance(doc, str) and doc.split('#', 1)[0].lower().endswith('.md')})
    plans, unmarked, history = [], [], PlanHistory(root)
    for page in pages:
        path = root / page
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8-sig', errors='replace')
        entries, _ = plan_page(text)
        raw = plan_lines(text)
        marked = plan_marked_count(entries, raw)
        block, start, extra, pending, paragraph, table = None, None, [], [], [], False

        def finish(problems_first, end):
            body = raw[start:end - 1]
            tables, diagrams, found = plan_block('\n'.join(body) + '\n', page, root, start + 1)
            counts = plan_check(tables, diagrams, found)
            for number in (start, end):
                if number <= len(raw) and raw[number - 1].strip() in (PLAN_OPEN, PLAN_CLOSE) and \
                        raw[number - 1].rstrip(' \t') not in (PLAN_OPEN, PLAN_CLOSE):
                    problems_first = problems_first + [f'line {number}: start the plan marker at the first column']
            before = raw[start - 2] if start > 1 else ''
            if before.strip(' \t') and not (PLAN_SUBSET_HEADING.fullmatch(before) and
                                             (start == 2 or not raw[start - 3].strip(' \t'))):
                # a block GitHub opens on the line before, such as HTML, could hold the marker
                problems_first = problems_first + [
                    f'line {start}: leave a blank line before the plan marker, or a heading after one']
            plans.append({'page': page, 'line': start, 'requirements': counts[0], 'tasks': counts[1],
                          'diagrams': diagrams, 'problems': problems_first + counts[2],
                          'trace': plan_trace(tables, left=plan_left_unread(raw, found))})
            plans[-1].update(plan_marked_gaps(tables, problems_first + found, root, page, history, marked))

        for number, line, kind in entries:
            if kind == 'marker' and line == PLAN_OPEN:
                if block is not None:
                    extra.append('plan marker opened again before it was closed')
                    continue
                block, start, extra, pending = [], number, [], []  # every section enclosing the marker is marked
                continue
            if kind == 'marker':
                if block is None:
                    problems = ['closing plan marker without an opening one']
                    plans.append({'page': page, 'line': number, 'requirements': 0, 'tasks': 0, 'diagrams': 0,
                                  'problems': problems, **plan_marked_gaps([], problems, root, page, history)})
                else:
                    finish(extra, number)
                    block = None
                continue
            if block is not None:
                continue
            if kind not in ('md', 'quote'):
                paragraph, table = [], False
                continue
            inner = line
            while PLAN_CONTAINER.match(inner):
                inner = inner[PLAN_CONTAINER.match(inner).end():]
            heading = PLAN_ATX.match(inner)
            setext = PLAN_SETEXT.match(line) if paragraph and not table else None
            if setext:
                title = ' '.join(text.strip() for _, text in paragraph)
                heading = (1 if setext.group(1)[0] == '=' else 2, title, paragraph[0][0])
            elif heading:
                heading = (len(heading.group(1)), (heading.group(2) or '').strip(), number)
            if table and line.strip() and not heading:
                continue  # a row of the table above, even without pipes
            table = bool(paragraph and '|' in paragraph[-1][1] and plan_delimiter(line, len(plan_cells(paragraph[-1][1]))))
            if heading or table or not line.strip():
                paragraph = []
            else:
                paragraph.append((number, line))
            if heading:
                level, title, number = heading
                while pending and pending[-1][1] >= level:
                    unmarked.append(pending.pop()[0])
                title = plan_words(title)
                if title.lower() in PLAN_HEADINGS:
                    pending.append(({'page': page, 'line': number, 'heading': title}, level))
        unmarked.extend(entry for entry, _ in pending)
        if block is not None:
            finish(['plan marker is not closed'] + extra, len(raw) + 1)
        for number in plan_unread_markers(raw, entries):
            problems = [f'line {number}: a plan marker the check cannot read: it reads the line as inside a comment or '
                        'HTML, or in code that does not follow a blank line']
            plans.append({'page': page, 'line': number, 'requirements': 0, 'tasks': 0, 'diagrams': 0, 'problems': problems,
                          **plan_marked_gaps([], problems, root, page, history)})
        plans.sort(key=lambda plan: (plan['page'], plan['line']))
    unmarked.sort(key=lambda entry: (entry['page'], entry['line']))
    declared = [declared_plan(root, entry['page'], history) for entry in manifest.get('plans', [])]
    if not plans and not unmarked and not declared:
        return None
    return {'ready': all(not plan['problems'] for plan in plans), 'plans': plans, 'unmarked': unmarked,
            **({'declared': declared, 'declared_scope': PLAN_DECLARED_SCOPE} if declared else {}),
            'scope': PLAN_SCOPE, 'trace_scope': PLAN_TRACE_SCOPE, 'gaps_scope': PLAN_GAPS_SCOPE}
