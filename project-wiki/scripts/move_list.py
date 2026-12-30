"""The list before files are moved: old and new addresses, the lines that must change, those a person must look at, and the
local branches that touch the files. It only reads; whoever moves the files runs the project's own build and tests."""
from bisect import bisect_right
from collections import Counter, defaultdict
import html
from html.entities import html5
import json
import os
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote

PAGES = ('.md', '.markdown', '.mdx')
# Behind the text of a Markdown link: its address, perhaps a title, and the closing bracket. A backslash takes the meaning of the sign behind it.
_GAP, _TITLE = r'[ \t]*(?:\n[ \t>]*)?', r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\((?:\\.|[^()\\])*\))"""
_PLAIN = r'\\\S|[^()\s\\]|\\(?=\s)'
_INNER = rf'\((?:{_PLAIN})*\)'
for _ in range(4):  # a pair of brackets in the address, in one another
    _INNER = rf'\((?:{_PLAIN}|{_INNER})*\)'
_ADDRESS = rf'(?:<((?:\\.|[^<>\\\n])+)>|((?!<)(?:{_PLAIN}|{_INNER})+))'
LINKED = re.compile(rf'\({_GAP}{_ADDRESS}(?:(?=\s){_GAP}{_TITLE})?{_GAP}\)', re.S)
DEFINITION = re.compile(rf'[ \t>]*\[(?=[^\]]*[^\]\s])(?:\\.|[^\[\]\\])+\]:{_GAP}{_ADDRESS}(?:(?=\s){_GAP}{_TITLE}[ \t]*(?:\n|\Z)|[ \t]*(?:\n|\Z))', re.S)
# An HTML tag; in a component a value may also stand in braces.
_BRACES = r'\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}'
_TAG = rf"""<[A-Za-z][\w.:-]*(?:\s+(?:{_BRACES}|[A-Za-z_:@][\w.:@-]*(?:\s*=\s*(?:"[^"]*"|'[^']*'|{_BRACES}|[^\s"'=<>`{{][^\s"'=<>`]*))?))*\s*/?>"""
# In a paragraph, what may open or close a link, and what holds brackets that mean nothing.
SIGN = re.compile(rf'\\[^\w\s]|(!?\[)|(\])|(?P<ticks>`+)(?:.*?[^`](?P=ticks)(?!`))?|<!--.*?-->|{_TAG}|<[A-Za-z][\w.+-]+:[^\s<>]*>', re.S)
REFERENCE = r'&(#[0-9]{1,7};|#[xX][0-9a-fA-F]{1,6};|[A-Za-z][A-Za-z0-9]*;)'
ESCAPE = re.compile(rf'\\([!-/:-@\[-`{{-~])|{REFERENCE}')
IN_HTML = re.compile(r'()&(#[0-9]+;?|#[xX][0-9a-fA-F]+;?|[A-Za-z][A-Za-z0-9]*(?:;|(?![A-Za-z0-9=])))')  # there the semicolon may be missing
ATTRIBUTE = re.compile(r"""([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?""")
LEADING = ('src', 'href', 'poster', 'srcset', 'xlink:href')  # attributes that hold an address
ONE_OF_SET = re.compile(r'(?:^|,)\s*([^\s,]+)')
# A page in one go: a fenced block, code in a line and a comment, where a link is text, and the tags outside them.
_NEXT = r'\n[ \t]*(?:\n|(?:=+|-+)[ \t]*\n|(?:#{1,6}|[-+*>]|\d{1,9}[.)])[ \t])'  # there a paragraph ends
PIECE = re.compile(rf'^ {{0,3}}(`{{3,}}(?=[^`\n]*$)|~{{3,}})[^\n]*\n.*?(?:^ {{0,3}}\1[`~]*[ \t]*$|\Z)|\\[^\w\s]|(?<!`)(`+)(?!`)(?:(?!{_NEXT}).)+?(?<!`)\2(?!`)'
                   rf'|^ {{0,3}}<!--.*?(?:-->|\Z)|<!--.*?-->|(?P<tag>{_TAG})', re.M | re.S)
INDENTED = re.compile(r'(?: {4}| {0,3}\t)[ \t]*\S')
# What a line of a Markdown page begins, or what it is when nothing else stands on it.
ITEM = re.compile(r' {0,3}(?:[-+*]|\d{1,9}[.)])(?:[ \t]|$)')
# Of those, one with text and no other number than 1 may stand directly below a paragraph.
INTERRUPTS = re.compile(r'[ \t>]*(?:[-+*]|0{0,8}1[.)])[ \t]+\S')
QUOTE = re.compile(r' {0,3}>')
CONTAINERS = re.compile(r'(?: {0,3}(?:>|(?:[-+*]|\d{1,9}[.)])(?=[ \t\n])))*[ \t]*')
HEADING = re.compile(r' {0,3}#{1,6}(?:[ \t]|$)')
RULE = re.compile(r' {0,3}(?:(?:-[ \t]*){3,}|(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$')
UNDERLINE = re.compile(r' {0,3}(?:=+|-+)[ \t]*$')
FENCE = re.compile(r' {0,3}(`{3,}(?=[^`]*$)|~{3,})')
COMMENT = re.compile(r' {0,3}<!--')
ELSEWHERE = re.compile(r'[A-Za-z][A-Za-z0-9+.-]*:|//|#|\?|$')
PLAIN = r'A-Za-z0-9_@\-'
WORD = re.compile(rf'(?<![{PLAIN}./\\])[{PLAIN}]*[./\\][{PLAIN}./\\]*')  # a word with a dot or a slash in it
AWAY = re.compile(r'''(?<![\w./\\])\.{1,2}[/\\][^\s"'`<>()\[\]{}|,;]*''')  # an address from the folder of the file, with any letters
BEFORE = re.compile(r'@|-[A-Za-z]')  # the sign of a mention, or an option with its value directly behind it
SLASHES = re.compile(r'[/\\]+')
ODD = re.compile(rf'[^{PLAIN}./]')  # a name with such a sign is looked for as it stands, as it may be cut into several words
ESCAPED = re.compile(r'\\(?:u[0-9a-fA-F]{4}|[nrt"])')  # what a string may hold directly before or behind an address
# A path given name by name: "app" / "x.py", "app", "x.py", Path("app") / "x.py" and Path("app").joinpath("x.py").
ASSEMBLED = re.compile(r"""["']\s*\)?\s*(?:[/,]|\.joinpath\()\s*[bfruBFRU]{0,2}["']""")
TAKEN_FROM = re.compile(r'\bfrom[ \t]+([\w.]+)[ \t]+import[ \t]+\(?([\w \t,]+)')
OWN_PLACE = re.compile(r'\b__file__\b|\b__dirname\b|\bimport\.meta\.(?:url|dirname|filename)\b|\bBASH_SOURCE\b|\bdirname[ \t]+(?:--[ \t]+)?"?\$\{?0')
LINE_END = re.compile(r'\r\n|\r|\n')
LARGEST = 2 * 1024 * 1024
NOT_CHECKED = ['addresses put together while the program runs, and one name alone, such as a folder in a setting or a command',
               'users outside the project folder, in this repository or in others',
               'branches that are only on a remote']
NOTE = ('Nothing was moved. to_change are the lines that lead to a file by an import or a link that no longer holds; to_look_at only name an address. '
        'Afterwards run the build and the tests of the project. The format is in references/structure-agreement.md.')


def planned(raw, structure):
    """The plan as it was written, with every path in one writing."""
    try:
        found = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=structure['once'])
    except RecursionError:
        raise ValueError('The plan is nested too deeply') from None
    except ValueError as error:
        raise ValueError(f'The plan cannot be read: {error}') from None
    if not isinstance(found, dict) or not isinstance(found.get('moves'), list) or not found['moves']:
        raise ValueError('The plan must be an object with moves, a list of {"from", "to"}, and gain')
    if unknown := set(found) - {'moves', 'gain', 'old_addresses'}:
        raise ValueError('The plan does not know ' + ', '.join(sorted(unknown)))
    moves = {}
    for number, move in enumerate(found['moves'], 1):
        if not isinstance(move, dict) or set(move) != {'from', 'to'}:
            raise ValueError(f'move {number} must hold from and to')
        old, new = (structure['inside'](move[key], f'{key} of move {number}') for key in ('from', 'to'))
        if old == new or old in moves:
            raise ValueError(f'move {number} leaves {old} where it is, or moves it a second time')
        moves[old] = new
    return moves, *(value.strip() if isinstance(value := found.get(key), str) else '' for key in ('gain', 'old_addresses'))


def spread(moves, files, holds):
    """{old address: new address} of every file; what is said of a file or an inner folder goes before what is said of one around it."""
    spread_out = {}
    for old in sorted(moves, key=len):
        held = [name for name in files if holds(old, name)]
        if not held:
            raise ValueError(f'No file of the project is at {old}; an empty folder or a submodule cannot be on the list')
        spread_out.update({name: moves[old] + name[len(old):] for name in held})
    return dict(sorted(spread_out.items()))


class Moved:
    """Where each file and folder of the project will be. `folders` are those that move as they are, `gone` all of which nothing is left."""

    def __init__(self, files, moves):
        self.moves, held, together = moves, Counter(), defaultdict(Counter)
        self.files = {moves.get(name, name) for name in files}
        left = {folder for name in self.files for folder in around(name)}
        for name in files:
            new = moves.get(name)
            for folder in around(name):
                held[folder] += 1
                if new:
                    rest = name[len(folder):]
                    together[folder][new[:-len(rest)] if new.endswith(rest) else None] += 1
        whole = {folder: new for folder, found in together.items() for new, count in found.items() if new is not None and count == held[folder]}
        self.deeper = {folder: new for folder, new in whole.items() if new.startswith(folder + '/')}  # the folder is still there, with one more inside
        self.folders = {folder: new for folder, new in whole.items() if new != folder and folder not in self.deeper}
        self.gone = set(together) - left

    def start(self, folder):
        """Where the packages start afterwards that started from a folder."""
        return self.deeper.get(folder) or self.new(folder)

    def new(self, path):
        """The address afterwards of a file, of a folder, or of what a build puts into a folder that moves."""
        if path in self.moves:
            return self.moves[path]
        whole = next((folder for folder in (path, *around(path)) if folder in self.folders), None)
        return path if whole is None else self.folders[whole] + path[len(whole):]


def around(path):
    """The folders around a path, the inner ones first, without the root."""
    while path := posixpath.dirname(path):
        yield path


def leads(name, address):
    """Where a local address in a file leads; one that starts with a slash counts from the root."""
    return posixpath.normpath(address.lstrip('/') if address.startswith('/') else posixpath.join(posixpath.dirname(name), address))


def blocks(text):
    """The parts of a Markdown page: (start, end, False) for each paragraph or heading, and (start, end, True) for each line that is code
    because of its four spaces. Below a paragraph such a line goes on with it, and in a list it may belong to an item, so there it is not
    taken for code."""
    start, begun, quotes, in_list, item_text, until = 0, None, 0, False, 0, None  # `until` ends a block whose lines mean nothing here
    for line in text.splitlines(keepends=True):
        inside, lead, ended = until, len(line) - len(line.lstrip(' \t')) if in_list else 0, begun
        end = start + len(line)
        if inside:
            until = None if until.search(line) else until
        elif not line.strip():
            begun = None
        elif INDENTED.match(line) and not in_list:
            if begun is None:
                yield start, end, True
        else:
            fence, comment, rule = FENCE.match(line), COMMENT.match(line), RULE.match(line, lead)
            item, at = not rule and ITEM.match(line, lead), CONTAINERS.match(line, lead).end()
            deeper = line.count('>', 0, at)
            if begun is not None and deeper == quotes and not (in_list and lead < item_text) and not INTERRUPTS.match(line, lead):
                item, at = None, len(line) - len(line.lstrip(' \t>'))  # it goes on with the paragraph
            under = begun is not None and not item and deeper == quotes and UNDERLINE.match(line, lead if not deeper else at)
            alone = rule or RULE.match(line, at) or HEADING.match(line, at)
            if line[0] not in ' \t' and (alone or under or fence or comment or begun is None):
                in_list = False
            if not in_list and (fence or comment and '-->' not in line):
                until = re.compile(rf' {{0,3}}{fence[1]}{fence[1][0]}*[ \t]*$' if fence else '-->')
            if item:
                in_list, item_text = True, item.end()
            if under or alone or fence or comment or not line[at:].strip():
                begun = None
                if HEADING.match(line, at):
                    yield start + at, end, False
            elif begun is None or item or deeper > quotes:
                begun, quotes = start + at, deeper
        if ended is not None and begun != ended:
            yield ended, start, False
        start = end
    if begun is not None:
        yield begun, start, False


def linked(text, start, end):
    """(start, end, address) of each `[name]: address` that begins this paragraph and of each `[text](address)` behind them. In the text of
    a link stands no other link, but a picture may."""
    while found := DEFINITION.match(text, start, end):
        yield *found.span(found.lastindex), found[found.lastindex]
        start = found.end()
    opened, inner = [], 0  # the brackets still open; those below `inner` have a link in them already
    while sign := SIGN.search(text, start, end):
        start = sign.end()
        if sign[1]:
            opened.append(sign[1])
        elif sign[2] and opened:
            picture, found = opened.pop() != '[', LINKED.match(text, start, end)
            if found and (picture or len(opened) >= inner):
                yield *found.span(found.lastindex), found[found.lastindex]
                start, inner = found.end(), inner if picture else len(opened)
            inner = min(inner, len(opened))


def unescaped(said, signs=ESCAPE):
    """The address that is meant, without backslashes and with the signs that `&#46;` and `&amp;` stand for."""
    def meant(one):
        if number := re.match('#([xX]?)0*(.*?);?$', one[2] or ''):  # Python turns no more than 4300 digits into a number
            return html.unescape(f'&#{number[1]}{number[2][:9] or 0};')
        return one[1] or html5.get(one[2], one[0])
    return signs.sub(meant, said)


def links(text, indents=True):
    """(start, end, what is written) of each local link of a page, in Markdown or in HTML."""
    text = text.replace('\r\n', ' \n').replace('\r', '\n')  # every place stays where it is
    parts, never_closed = sorted(blocks(text)), set()
    if '<!--' in text:  # looking for the end of each that has none in its paragraph would take long
        for start, end, _ in parts:
            at = max(start, text.rfind('-->', start, end))
            while (at := text.find('<!--', at, end)) >= 0:
                never_closed.add(at)
                at += 4
        text = re.sub('<!--', lambda one: '....' if one.start() in never_closed else one[0], text)
    pieces = [piece for piece in PIECE.finditer(text) if piece[0][0] != '\\']
    no_link = [piece.span() for piece in pieces if not piece['tag']]
    code = [(start, end) for start, end, is_code in parts if is_code and indents]

    def is_text(at):
        return any((before := bisect_right(texts, (at, len(text))) - 1) >= 0 and at < texts[before][1] for texts in (no_link, code))
    found = [(at, to, unescaped(said)) for start, end, is_code in parts if not (is_code and indents) for at, to, said in linked(text, start, end)]
    for tag in (piece for piece in pieces if piece['tag'] and not re.search(r'\n[ \t]*\n', piece[0])):
        for one in ATTRIBUTE.finditer(tag[0]):
            kind, name = one.lastindex, one[1].lower()
            if kind == 1 or name not in LEADING:
                continue
            at, said = tag.start() + one.start(kind), one[kind]
            spans = [each.span(1) for each in ONE_OF_SET.finditer(said)] if name == 'srcset' else [(0, len(said))]
            found += [(at + first, at + last, unescaped(said[first:last], IN_HTML)) for first, last in spans]
    for start, end, said in found:
        if not ELSEWHERE.match(said) and not is_text(start):
            yield start, end, said


def tails(path):
    """The path and its ends of two names or more."""
    names = path.split('/')
    return ['/'.join(names[start:]) for start in range(max(1, len(names) - 1))]


class Spoken:
    """The old addresses as a text may write them. The end of an address counts when nothing that stays has the same; one
    name alone is no address, but with its ending, as a folder with something behind it, or behind `./` and a variable."""

    def __init__(self, moved, files, folders, script):
        self.moved, self.files, self.folders = moved, files, folders
        self.said, self.dotted, self.alone, self.top, odd = {}, {}, {}, {}, {}
        self.bare = {posixpath.splitext(path)[0]: path for path in sorted(files, reverse=True)}
        self.endings = {posixpath.splitext(path)[1] for path in files}
        old = [*moved.moves, *sorted(moved.gone)]
        staying = {tail for path in {*files, *folders}.difference(old) for tail in tails(path)}
        for path in old:
            ending = posixpath.splitext(path)[1] if path in moved.moves else ''
            if '/' not in path:
                (self.alone if path in moved.moves else self.top)[path] = path
            for tail in tails(path):
                if '/' not in tail or tail != path and tail in staying:
                    continue
                short = tail[:len(tail) - len(ending)]
                for form in (tail, short, *(short + one for one in ('.js', '.jsx', '.mjs', '.cjs') if ending in script)):
                    (odd if ODD.search(form) else self.said).setdefault(form, path)
                if ending in ('.py', '.pyi', '.pyw', ''):
                    module = short.removesuffix('/__init__') if short.count('/') > 1 else short
                    self.dotted.setdefault(module.replace('/', '.'), path)
        self.deepest = max((form.count('/') + 1 for form in self.said), default=0), max((form.count('.') + 1 for form in self.dotted), default=0)
        self.first = {form.partition('/')[0] for form in self.said}, {form.partition('.')[0] for form in self.dotted}
        self.odd, self.odd_names = odd, sorted({max(ODD.split(form), key=len) for form in odd})
        written = '|'.join(re.escape(form).replace('/', r'(?:/|\\{1,2})') for form in sorted(odd, key=len, reverse=True))
        self.one_of_odd = re.compile(rf'(?<![{PLAIN}])(?:{written})(?![{PLAIN}]|\.[A-Za-z0-9])') if odd else None

    def known(self, names, dotted=False):
        """The old addresses in a row of names, from left to right."""
        said, deepest, first = (self.dotted, self.deepest[1], self.first[1]) if dotted else (self.said, self.deepest[0], self.first[0])
        start, sign = 0, '.' if dotted else '/'
        while start < len(names):
            hit = names[start] in first and next(((end, said[form]) for end in range(min(len(names), start + deepest), start, -1) if (form := sign.join(names[start:end])) in said), None)
            if hit:
                yield hit[1]
            start = hit[0] if hit else start + 1

    def meant(self, name, word, before):
        """The old addresses in one word of a file; `before` is the sign in front of it."""
        word = SLASHES.sub('/', word).rstrip('.')
        names = [part for part in word.split('/') if part not in ('', '.', '..')]
        if not names:
            return []
        if before == '$' and '/' in word:  # a variable, and behind it an address from the root or from anywhere
            names = names[1:]
        counted = word.startswith('./') or bool(before) and before in '$})' and '/' in word
        if '/' not in word:
            found = list(self.known(word.split('.'), True)) or ([self.alone[word]] if '.' in word and word in self.alone else [])
        else:
            found = list(self.known(names))
            stem, _, rest = names[-1].partition('.') if names else ('', '', '')
            if not found and len(names) > 1 and rest and not rest.startswith('py') and '.' + rest.rpartition('.')[2] not in self.endings:
                found = [path for path in self.known([*names[:-1], stem]) if path.endswith('.py')]  # a name of the module stands behind it
            if not found and names and (counted or word[0] != '/' and (len(names) > 1 or word.endswith('/'))) and names[0] in self.top:
                found = [names[0]]
            if not found and counted and len(names) == 1 and names[0] in self.alone:
                found = [names[0]]
        return found or self.near(name, word)

    def near(self, name, word):
        """What the word leads to when it is counted from the folder of the file, if it does not lead there afterwards."""
        path, relative = leads(name, word), word.startswith(('./', '../'))
        if not relative and '/' in word.strip('/') and name in self.moved.moves:  # of a file that moves, unless it is one from the root
            root = word.strip('/')
            relative = not (root in self.files or root in self.folders or root in self.bare)
        there = path if path in self.files or path in self.folders else self.bare.get(path) if relative else None
        if there is None or word.startswith('/'):
            return []
        new, now = self.moved.new(there), leads(self.moved.new(name), word)
        still = now in (new, posixpath.splitext(new)[0]) and there not in self.moved.gone or now == new
        return [] if still or new == there and not relative else [there]

    def places(self, name, text):
        """(where, what is written, the file or folder it means) of each old address in a text."""
        for found in WORD.finditer(text):
            before = text[found.start() - 1:found.start()]
            for word in (found[0], *(ESCAPED.split(found[0]) if '\\' in found[0] else ())):
                sign = BEFORE.match(word)
                forms = [*((word.rpartition('@')[0],) if '@' in word[1:] else ()), word, *((word[sign.end():],) if sign else ())]
                yield from ((found.start(), word, path) for path in next(filter(None, (self.meant(name, one, before) for one in forms)), ()))
        if not text.isascii():
            for found in AWAY.finditer(text):
                if not found[0].isascii():
                    yield from ((found.start(), found[0], path) for path in self.near(name, SLASHES.sub('/', found[0]).rstrip('.')))
        for found in TAKEN_FROM.finditer(text):
            for taken in found[2].split(','):
                if taken.strip():
                    for path in self.known([*found[1].split('.'), taken.split()[0]], True):
                        yield found.start(), found[0].strip(), path
        joins = [found.span() for found in ASSEMBLED.finditer(text)]
        if joins:
            as_one, removed, starts, end = [], [0], [0], 0  # where each piece of the new text starts, and how much is missing before it
            for start, behind in joins:
                as_one.append(text[end:start] + '/')
                starts.append(starts[-1] + start - end + 1)
                removed.append(behind - starts[-1])
                end = behind
            as_one = ''.join(as_one) + text[end:]

            def place(where):
                return where + removed[bisect_right(starts, where) - 1]
            for found in WORD.finditer(as_one):
                if bisect_right(starts, found.start()) != bisect_right(starts, found.end()):
                    yield from ((place(found.start()), found[0], path) for path in self.known(re.split(r'[/\\]+', found[0])))
            yield from ((place(where), word, path) for where, word, path in self.odd_ones(as_one))
        yield from self.odd_ones(text)
        if '%' in text and self.odd:
            at = 0
            for line in text.splitlines(True):
                if '%' in line:
                    yield from ((at, word, path) for _, word, path in self.odd_ones(unquote(line)))
                at += len(line)

    def odd_ones(self, text):
        if self.odd and any(part in text for part in self.odd_names):
            for found in self.one_of_odd.finditer(text):
                yield found.start(), found[0], self.odd[SLASHES.sub('/', found[0])]


def branches(git, target, moved):
    """The local branches not merged into the target that change a file of the list, or add one to a folder that goes."""
    if not target:
        return {'status': 'not_checked', 'why': 'no target branch was given; name it with --target'}
    try:
        code, commit = git('rev-parse', '--verify', '--quiet', '--end-of-options', target + '^{commit}')
        if code:
            return {'status': 'not_checked', 'why': f'there is no revision {target} here'}
        code, names = git('for-each-ref', '--format=%(refname)', '--no-merged', commit.strip(), 'refs/heads')
        if code:
            return {'status': 'not_checked', 'why': 'Git did not list the branches'}
        unmerged, unread = [], []
        for name in names.splitlines():
            code, said = git('diff', '--name-only', '--relative', '--no-renames', '--no-ext-diff', '-z', f'{commit.strip()}...{name}')
            short = name.removeprefix('refs/heads/')
            if code:
                unread.append(short)
            elif files := sorted(path for path in filter(None, said.split('\0')) if path in moved.moves or not moved.gone.isdisjoint(around(path))):
                unmerged.append({'branch': short, 'files': files})
    except (OSError, subprocess.SubprocessError):
        return {'status': 'not_checked', 'why': 'Git gave no answer'}
    return {'status': 'checked', 'target': target, 'unmerged': unmerged, **({'not_compared': unread} if unread else {}),
            'note': 'Only the branches of this repository on this computer were looked at.'}


def answer(raw, structure, agreement, files, tree, after, script, git, target, root):
    """What `moves` says. `tree` holds all files of the project, and `after` gives the same with the files at their new
    addresses, so that it can be asked where each import leads then. `root` is the project's folder."""
    plan, gain, old_addresses = planned(raw, structure)
    moves = spread(plan, files, structure['holds'])
    if not gain:
        return {'problems': [{'kind': 'gain_missing'}], 'note': 'No list without gain: what can be held to once the files lie apart, such as '
                'who may use them, how they are built or run, how long they live or who keeps them.'}
    moved, problems = Moved(files, moves), []
    after = after(moves, moved.files, {moved.start(start) for start in tree.starts})
    taken = Counter(new.casefold() for new in (moves.get(name, name) for name in files))  # some disks know no difference of case
    folders, known = {folder.casefold() for folder in after.folders}, {path.casefold() for path in {*files, *tree.folders}}
    problems += [{'kind': 'address_taken', 'path': new} for new in sorted(set(moves.values()))
                 if taken[new.casefold()] > 1 or new.casefold() in folders or any(folder.casefold() in taken for folder in around(new))
                 # What Git ignores is on the disk only.
                 or new.casefold() not in known and os.path.lexists(root / new)
                 or any(folder.casefold() not in known and os.path.lexists(root / folder) and not (root / folder).is_dir() for folder in around(new))]
    if not old_addresses:
        for name in moves:
            area = structure['area_of'](agreement['areas'], name)
            if area and area.get('public'):
                problems.append({'kind': 'old_address_not_said', 'path': name, 'area': area['name']})
    change, look, unread, texts = {}, {}, 0, {}
    leading, mentions, started = Counter(), Counter(), Counter()

    def file_of(where, path):
        """A package is where its first file is."""
        return next((first for one in ('__init__.py', '__init__.pyi') if (first := posixpath.join(path, one)) in where.files), path) if path in where.packages else path

    def afterwards(name, written, at):
        """Where an import leads when it stands in the file at its new address."""
        name = moved.new(name)
        if at is not None:
            return [path for path in (after.address(posixpath.dirname(name), said) for said in (written, written.partition('?')[0])) if path][-1:]
        module, taken = (written, '*') if isinstance(written, str) else written
        given, more = [part for part in module.split('.') if part], [] if taken == '*' else [taken]
        up = len(module) - len(module.lstrip('.'))
        return after.beside(name, up, given, more) if up else after.named(name, given, more)

    def found_by(path, names):
        """The folder in which the first of the names of an import was looked for, and how many of them lead to the path."""
        path = '/' + (posixpath.splitext(path)[0] if path.endswith(('.py', '.pyi', '.pyw')) else path)
        return next(((path[1:-len(end)], count) for count in range(len(names), 0, -1) if path.endswith(end := '/' + '/'.join(names[:count]))), (None, 0))

    def otherwise(name, names, paths, led, relative):
        """Whether a Python import leads to the same file in another way afterwards: False, True, or None when that may do. Not
        with fewer of its names, and an absolute one not from another folder of which nothing in the project says that packages
        start there. In the folder of the file or the root a program that is run finds it."""
        (start, count), (now, left) = (found_by(path, names) for path in (paths[0], led[0]))
        if count != left:
            return True
        if relative or start is None or now == moved.start(start) or now in after.starts:
            if not relative and start is not None and now != start:
                started[start, now] += 1
            return False
        return None if not now or now == posixpath.dirname(moved.new(name)) and now not in after.packages else True

    def beside(where, name, first):
        """Whether a file finds a module only because it lies in the same folder, as a program that is run by its path does."""
        folder = posixpath.dirname(name)
        return folder in where.inside.get(first, ()) and folder not in where.packages

    def imported(name, line, written, paths, at):
        """Put one import where it belongs, and say whether it is one that leads into the project."""
        relative = at is not None or isinstance(written, tuple) and written[0].startswith('.')
        module, taken = (written, '*') if isinstance(written, str) else written
        said = written if isinstance(written, str) else f'from {module} import {taken}'
        names = [part for part in (*module.split('.'), taken) if part not in ('', '*')]
        first = '' if relative else names[0]
        if not paths:
            if first in sys.stdlib_module_names and beside(tree, name, first):  # Python's own, or the file beside it
                path = file_of(tree, tree.find(posixpath.dirname(name), names)[2])
                if moved.new(path) != file_of(after, after.find(posixpath.dirname(moved.new(name)), names)[2]):
                    look.setdefault((name, line, path), said)
                    mentions[path] += 1
            return False
        meant = [file_of(tree, path) for path in paths]
        touched = name in moves or any(moved.new(path) != path for path in meant)
        if touched and tree.real(name, at) is not True:
            return False  # the text of the line is looked at like any other
        reached = afterwards(name, written, at)
        led, wanted = {file_of(after, path) for path in reached}, {moved.new(path) for path in meant}
        another = otherwise(name, names, paths, reached, relative) if at is None and touched and wanted == led and len(paths) == 1 else False
        if len(paths) > 1 and wanted == led and at is None and not relative:
            started.update({(start, now): 1 for path in paths if (start := found_by(path, names)[0]) is not None and (now := moved.start(start)) != start})
        for path, shown in zip(meant, paths):
            if moved.new(path) != path and len(paths) == 1:
                leading[path] += (name, line, path) not in counted
                counted.add((name, line, path))
            if (wanted != led or another is not False) and (touched or tree.real(name, at) is True):
                if another or len(paths) == 1 and not wanted & led:
                    change.setdefault((name, line, shown), said)
                elif moved.new(path) != path or wanted == set(meant):  # of several files those that move, if any does
                    look.setdefault((name, line, shown), said)
                    mentions[path] += moved.new(path) != path
            elif first and name in moves and beside(tree, name, first) and posixpath.dirname(name) not in tree.starts and not beside(after, moved.new(name), first):
                look.setdefault((name, line, shown), said)
        return True

    counted, blank = set(), defaultdict(list)
    for name in sorted(files):
        size = tree.reader.size(name)
        data = tree.reader.read(name) if size is not None and size <= LARGEST else None
        if data is None:
            unread += 1
        elif data[:2] in (b'\xff\xfe', b'\xfe\xff'):
            texts[name] = data.decode('utf-16', errors='replace')
        elif b'\0' not in data[:1000]:
            texts[name] = tree.text(data)
    for name, text in texts.items():
        ending, ends = posixpath.splitext(name)[1].lower(), [0]
        if ending in PAGES or name in tree.python or ending in script:
            ends += [end.end() for end in LINE_END.finditer(text)]
        if ending in PAGES:
            for start, end, said in links(text, ending != '.mdx'):
                path = leads(name, unquote(re.split('[?#]', said)[0]))
                if path != '.' and not tree.has(path):
                    continue
                blank[name].append((start, end))
                there, line = leads(moved.new(name), unquote(re.split('[?#]', said)[0])), bisect_right(ends, start)
                if path in moves or path in moved.gone:
                    leading[path] += (name, line, path) not in counted
                    counted.add((name, line, path))
                if there not in (moved.new(path), moved.deeper.get(path)) or there != '.' and not after.has(there):
                    change.setdefault((name, line, path), said)
        if name not in tree.python and ending not in script:
            continue
        found = tree.references(name)
        unread += found is None
        for line, written, paths, at in found or ():
            if imported(name, line, written, paths, at):
                if at is not None:
                    blank[name].append(at.span(5))
                else:
                    module = re.escape(written if isinstance(written, str) else written[0])
                    if spot := re.compile(rf'\b(?:from|import)\b[^\r\n]*?(?<![\w.])({module})(?![\w.])').search(text, ends[line - 1]):
                        blank[name].append(spot.span(1))
    said_by, told_after = defaultdict(set), {start for *_, start in after.told}
    for name, where, written, start in tree.told:
        said_by[start].add(name)
        now = moved.start(start)
        then = leads(moved.new(name), written)
        if (now != start or start in moved.gone) and (then != now or then not in after.folders) and name in texts:
            line = 1 + len(LINE_END.findall(texts[name], 0, where))
            look.setdefault((name, line, start), written)
            mentions[start] += 1
    own_start = [{posixpath.dirname(name) for name in where if posixpath.basename(name) in tree.settings} for where in (files, moved.files)]
    starts = [{'from': start or '.', 'to': now or '.', 'imports': count, 'named_in': sorted(said_by[start])} for (start, now), count in sorted(started.items())
              if now not in told_after and not (start in own_start[0] and now in own_start[1])]
    spoken = Spoken(moved, files, tree.folders - {''}, script)
    for name, text in texts.items():
        if blank[name]:  # what was understood is no text; the rest of the line is
            pieces, at = [], 0
            for start, end in sorted(blank[name]):
                pieces += [text[at:start], ' ' * (end - max(at, start))]
                at = max(at, end)
            text = ''.join(pieces) + text[at:]
        ends = None
        apart = name in moves and posixpath.dirname(name) != posixpath.dirname(moves[name])
        for start, word, path in [*spoken.places(name, text), *((own.start(), own[0], name) for own in OWN_PLACE.finditer(text) if apart)]:
            ends = ends or [0, *(end.end() for end in LINE_END.finditer(text))]
            line = bisect_right(ends, start)
            if (name, line, path) not in look:
                look[name, line, path] = word
                mentions[path] += path != name
    shown = {folder: moved.folders.get(folder) or plan.get(folder) for folder in sorted(moved.gone)
             if leading[folder] or mentions[folder] or posixpath.dirname(folder) not in moved.gone}
    return {'gain': gain, **({'old_addresses': old_addresses} if old_addresses else {}), 'problems': problems,
            'moves': [{'from': old, 'to': new, 'references': leading[old], 'mentions': mentions[old]} for old, new in moves.items()],
            'folders': [{'from': old, 'to': new, 'references': leading[old], 'mentions': mentions[old]} for old, new in shown.items()],
            **{key: [{'path': name, 'line': line, 'written': written, 'leads_to': path} for (name, line, path), written in sorted(some.items())]
               for key, some in (('to_change', change), ('to_look_at', look))},
            'starts': starts, 'files_not_read': unread, 'branches': branches(git, target, moved), 'not_checked': NOT_CHECKED, 'note': NOTE}
