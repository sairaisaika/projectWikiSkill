"""Read an existing wiki in its own shape and report what the manifest form still lacks.

The survey is read-only. It derives candidate routes from what the pages already
cite: a page that names a file together with a declaration found exactly once in
that file yields a source binding. Nothing is guessed: a citation that cannot be
bound that way is listed with the reason. For a file that no page mentions, a
scoped survey offers a skeleton route from the file's own public declarations.
Only ``--write`` creates or extends ``docs/wiki/routes.json``. It changes a route
that is already there only with ``--follow-pages``, and then only by adding
sources to a route adopt derived that nobody has reviewed.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import posixpath
import re
import stat
import subprocess
import warnings

MANIFEST = 'docs/wiki/routes.json'
GENERATED_PAGES = {'docs/wiki/route-index.md'}
SKIPPED_DIRECTORIES = {'node_modules', '__pycache__', 'venv', 'env', 'dist', 'build', 'target', 'out',
                       'coverage', 'vendor', 'site-packages'}
CODE_SUFFIXES = {'.py', '.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.go', '.rs', '.java', '.kt', '.swift',
                 '.rb', '.php', '.cs', '.c', '.h', '.cc', '.cpp', '.hpp', '.sh', '.sql', '.vue', '.svelte'}
# Linked pictures and documents are files, not code a route could bind.
NOT_SOURCE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.ico', '.pdf'}
DERIVED_MARK = ' by adopt; '
DERIVED_END = 'derived by adopt, not reviewed'
WHOLE_NOTE = 'the whole file, named by path only, not a declaration; '
WHOLE = (('whole_file', True),)
UNREVIEWED_BOUNDARY = 'the boundary has not been reviewed.'
MENTION_NOTE = 'the only line in the file that mentions the name, not a recognised declaration; '
ITEM_LIMIT = 10
ALIAS_LIMIT = 20
SECTION_LIMIT = 8
SKELETON_LIMIT = 12
# A page that binds more declarations than this is an index of the project, not a topic to route.
INDEX_LIMIT = 150
# Below what any derived route scores, so a manifest created here builds; the helper's default is 85.
DERIVED_FLOOR = 25
DEFAULT_FLOOR = 85
WALK_NOTE = ('Counted from the working tree, skipping dot-directories and common dependency or build '
             'directories; ignore rules are not read. A deliberate omission is recorded under left_out in the manifest.')
SCOPE = ('Derived from what the pages cite. A binding shows that a named declaration exists once in the cited '
         'file, not that the text about it is true.')

SPAN = re.compile(r'(?<!`)`([^`\n]+)`(?!`)')
LINK = re.compile(r'\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)')
HEADING = re.compile(r'^(#{1,6})\s+(.+?)(?:\s+#+)?\s*$')
KEYWORDS = re.compile(r'^>\s*(?:关键词|Keywords?)\s*[:：]\s*(.+?)\s*$', re.I)
PATH = r'(?:\./)?[\w@.()\[\]$+-]+(?:/[\w@.()\[\]$+ -]+)*\.[A-Za-z0-9]{1,8}'
NAME = r'[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*'
BOUND_SPAN = re.compile(rf'^({PATH})\s*(?:»|::|#(?!L\d)|:(?!\d))\s*({NAME})(?:\(\))?$')
PATH_SPAN = re.compile(rf'^({PATH})(?::\d+(?:-\d+)?|#L\d+(?:-L?\d+)?)?$')
NAME_SPAN = re.compile(rf'^({NAME})(?:\(\))?$')
DECLARATION = (r'(?:\b(?:function\*?|class|interface|type|enum|const|let|var|def|func|fn|struct|trait|namespace)\s+{name}\b'
               r'|(?i:\bcreate\s+(?:or\s+replace\s+)?(?:table|function|view|materialized\s+view|policy|index|unique\s+index'
               r'|trigger|type)\s+(?:if\s+not\s+exists\s+)?(?:\w+\.)?"?){name}\b'
               r'|^\s*(?:(?:export|default|public|private|protected|static|async|readonly|abstract|override)\s+)*{name}\s*[(=:<])')
EXPORTED = re.compile(r'^export\s+(?:default\s+)?(?:async\s+)?(?:function\*?|class|const|let|var|interface|type|enum)\s+'
                      r'([A-Za-z_$][\w$]*)')
ENTRY_FILES = ('AGENTS.md', 'CLAUDE.md')
# Wording that says one implementation is the one to use; a plain "reuse" or "can share" is not enough.
SINGLE_SOURCE = re.compile(r'唯一|单一来源|统一用|统一走|统一使用|必须用|必须复用|只能用|不要另写|别再抄'
                           r'|single[- ]source|only implementation|must use|do not duplicate', re.I)
DECLARING_SUFFIXES = {'.py', '.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs'}
PY_TOP = re.compile(r'^(?:async\s+)?(?:def|class)\s+([A-Za-z_]\w*)')
# Named imports, also when the braces or parentheses span several lines. `import module` names no symbol.
JS_IMPORT = re.compile(r'^[ \t]*import\s+(?:type\s+)?(?:([A-Za-z_$][\w$]*)\s*,?\s*)?(?:\{([^{}]*)\})?\s*from\s*[\'"]', re.M)
PY_IMPORT = re.compile(r'^[ \t]*from\s+[\w.]+\s+import\s+(?:\(([^()]*)\)|([^\n(]+))', re.M)
ALIAS = re.compile(r'\s+as\s+.*$', re.S)
NAME_MIN = 6
# Words of an identifier: camel case, snake case, acronyms and digit runs.
NAME_WORD = re.compile(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+')
# Words that say what kind of thing a name is, not which one; two names sharing only these are not alike.
GENERIC_NAME_WORDS = frozenset("""
    panel view page component button list item card modal dialog form table hook use get set handle data props type
    state index main helper util utils service manager controller provider context wrapper container base common
    default new create update delete fetch load build make row cell header footer section content layout screen tab
    tabs field input label text title icon image link menu nav bar box group wrap inner outer client server api route
    """.split())
VALUE_EXPORT = re.compile(r'^\s*export\s+(?:default\s+)?(?:async\s+)?(?:function\*?|class|const|let|var)\s+([A-Za-z_$][\w$]*)')
# Line ends as editors and the Python parser count them; str.splitlines also splits at form feeds and others.
LINE_END = re.compile(r'\r\n|\r|\n')
NOTICE_LIMIT = 10
IDENTIFIER = re.compile(r'[A-Za-z_$][\w$]*')
NOTICE_NOTE = ('A notice, not blocking: a declaration added since the base resembles the implementation a reuse rule '
               'names, and its file does not use that implementation. Reuse or extend the original, or keep the new '
               'one if it does something different. Matched by shared words in the two names.')
ADDITIONS_NOTE = ('A notice, not blocking: code files added since the base that no route names as a source or a test. '
                  'Add each to the route it belongs to, run adopt --file PATH for a skeleton route, or record it '
                  'under left_out in the manifest with its reason. Files the base already had are not listed here; '
                  'adopt lists those no page cites under code-covered.')
UNLISTED_NOTE = (' {count} director{plural} could not be listed, so files may be missing from this list or wrongly '
                 'on it.')
SHARED_MIN = 3
UNBOUND_ORDER = ('path_not_unique', 'name_not_unique', 'name_not_found', 'unreadable')


class ManifestUnreadable(Exception):
    pass


def slug(value):
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')


def unique(base, taken):
    name, count = base, 1
    while name in taken:
        count += 1
        name = f'{base}-{count}'
    taken.add(name)
    return name


def project_files(root, unlisted=None):
    """Regular files below the root, without dot-directories and dependency or build output."""
    names = []
    # A directory that cannot be listed is skipped by the walk; a caller that must not take the rest for the
    # whole tree passes a list and finds the errors in it.
    for folder, directories, files in os.walk(root, onerror=None if unlisted is None else unlisted.append):
        directories[:] = sorted(d for d in directories if not d.startswith('.') and d not in SKIPPED_DIRECTORIES)
        base = posixpath.relpath(folder.replace(os.sep, '/'), str(root).replace(os.sep, '/'))
        for name in sorted(files):
            names.append(name if base == '.' else f'{base}/{name}')
    return names


def looked_at(name):
    """Whether a file is one that project_files gives: it lies below no dot-directory and no dependency or build output."""
    return not any(part.startswith('.') or part in SKIPPED_DIRECTORIES for part in name.split('/')[:-1])


def files_by_git(wiki, tree, doubts, *others):
    """The files of a tree as Git has them, a submodule with a `/` behind it, or None when Git holds none there or is
    not used. A file that is in the index and that Git chose not to put on the disk is one of them; with OTHERS, the options that ask for files not in
    the index, a file that was deleted is not. DOUBTS gets a sentence when Git is used and gave no whole answer."""
    if not any((folder / '.git').exists() for folder in (tree, *tree.parents)):
        return None
    complaints = []
    try:
        code, said = wiki.history_git(tree, '-c', 'core.longpaths=true', 'ls-files', '-z', '-s', '-t', '--cached', *others, complaints=complaints)
    except (OSError, subprocess.SubprocessError):
        code = 1
    if code:
        doubts.append('Git gave no answer, so files it ignores may be on this list, or moved ones.')
        return None
    if complaints:
        doubts.append('Git could not read all of the folders, so files may be missing from this list or wrongly on it.')
    names, gone = set(), set()
    for entry in filter(None, said.split('\0')):
        sign, _, name = entry.partition(' ')
        if sign == '?':  # with a slash behind it: another repository or work tree, whose files are not of this project
            names.update(() if name.endswith('/') else (name,))
        else:
            kind, _, name = name.partition('\t')
            (gone if sign == 'R' else names).add(name + '/' * kind.startswith('160000'))
    return names - gone or None


def tracked_in_dot_directories(wiki, root):
    """Files Git tracks below a dot-directory, such as .github; project_files leaves those out. None without Git."""
    try:
        code, listing = wiki.history_git(root, 'ls-files', '-z')
    except (OSError, subprocess.SubprocessError):
        return []
    names = listing.split('\0') if code == 0 else []
    return [name for name in names if any(part.startswith('.') for part in name.split('/')[:-1])
            and not SKIPPED_DIRECTORIES.intersection(name.split('/')[:-1])]


def same_name_elsewhere(wiki, root, missing):
    """For each path that is not there, the project files with its file name, ignoring case: {path: [file, ...]}."""
    if not missing:
        return {}
    found = {}
    for path in project_files(root) + tracked_in_dot_directories(wiki, root):
        found.setdefault(posixpath.basename(path).casefold(), []).append(path)
    return {name: sorted(path for path in found.get(posixpath.basename(name).casefold(), []) if (root / path).is_file())
            for name in missing}


def relative(wiki, root, name):
    return posixpath.normpath(wiki.local(root, name).relative_to(root).as_posix())


def doc_roots(wiki, root, requested):
    if requested:
        return [relative(wiki, root, name) for name in requested]
    def pages_in(name):
        folder = root / name
        return folder.is_dir() and any(
            page.relative_to(root).as_posix() not in GENERATED_PAGES for page in wiki.native_markdown_pages(folder)[0])
    found = [name for name in ('docs/wiki', 'wiki') if pages_in(name)]
    return found or [name for name in ('docs', 'doc') if pages_in(name)][:1]


def excluded(path, patterns):
    return any(path == item or path.startswith(item.rstrip('/') + '/') for item in patterns)


class Resolver:
    """Decide what a cited token refers to, without reading outside the project."""

    def __init__(self, wiki, root, files):
        self.wiki, self.root = wiki, root
        self.files = set(files)
        self.by_name = {}
        for name in files:
            self.by_name.setdefault(name.rsplit('/', 1)[-1], []).append(name)
        self.sources, self.lines, self.bound, self.present = {}, {}, {}, {}
        try:
            self.top = {entry.name for entry in root.iterdir()}
        except OSError:
            self.top = set()

    def exists(self, name):
        if name in self.files:
            return True
        if name not in self.present:
            try:
                self.present[name] = self.wiki.local(self.root, name).is_file()
            except (ValueError, OSError, RuntimeError):
                self.present[name] = False
        return self.present[name]

    def path(self, token, page_dir, *, explicit):
        """Return (path, kind): exact, shorthand, ambiguous, gone, elsewhere, or (None, None) for not a citation."""
        token = token[2:] if token.startswith('./') else token
        if token.endswith('.md') or '*' in token or posixpath.splitext(token)[1].lower() in NOT_SOURCE_SUFFIXES:
            return None, None
        candidates = [token] if '..' not in token.split('/') else []
        joined = posixpath.normpath(posixpath.join(page_dir, token))
        if not joined.startswith('..') and joined not in candidates:
            candidates.append(joined)
        for name in candidates:
            if self.exists(name):
                # src/./a.py and src//a.py are src/a.py: one spelling, so that a citation, the source derived from
                # it and a left_out entry compare equal.
                return posixpath.normpath(name), 'exact'
        if not candidates:
            return None, None
        tail = [name for name in self.by_name.get(token.rsplit('/', 1)[-1], []) if name.endswith('/' + token)]
        if len(tail) == 1:
            return tail[0], 'shorthand'
        if tail:
            return token, 'ambiguous'
        if '/' not in token:
            return (token, 'gone') if explicit else (None, None)
        return token, 'gone' if token.split('/', 1)[0] in self.top else 'elsewhere'

    def file_lines(self, path):
        if path not in self.lines:
            try:
                self.lines[path] = self.wiki.physical_lines(
                    self.wiki.read_source(self.wiki.local(self.root, path), path)['content'])
            except (ValueError, OSError):
                self.lines[path] = None
        return self.lines[path]

    def bind(self, path, name, *, explicit=False):
        key = (path, name, explicit)
        if key not in self.bound:
            self.bound[key] = self._bind(path, name, explicit)
        return self.bound[key]

    def _bind(self, path, name, explicit):
        """Return (selector, reason): a manifest selector when the name is declared exactly once."""
        if path.endswith('.py'):
            try:
                found = self.wiki.resolve_source(self.root, {'path': path, 'symbol': name}, qualify_symbol=True,
                                                 source_cache=self.sources)
            except self.wiki.SourceUnavailable as error:
                return None, 'name_not_found' if 'got 0' in str(error) else 'name_not_unique'
            except (ValueError, OSError, SyntaxError):
                return None, 'unreadable'
            return {'symbol': found['symbol']}, None
        lines = self.file_lines(path)
        if lines is None:
            return None, 'unreadable'
        short = name.rsplit('.', 1)[-1]
        mentions = [line for line in lines if short in line]
        pattern = re.compile(DECLARATION.format(name=re.escape(short)))
        declared = [(line, match) for line in mentions for match in [pattern.search(line)] if match]
        mention = False
        if not declared and explicit:
            # The page binds this name to this file itself. With no declaration recognised, the one line that
            # mentions the name is where the page points; it is recorded as a mention, not as a declaration.
            word = re.compile(rf'(?<![\w$]){re.escape(short)}(?![\w$])')
            declared = [(line, match) for line in mentions for match in [word.search(line)] if match]
            mention = True
        if len(declared) != 1:
            return None, 'name_not_found' if not declared else 'name_not_unique'
        line, match = declared[0]
        # The first candidate takes one character past the match on purpose: `function add(` stays unique
        # where `function add` would also be found inside `function addAll`.
        for needle in (line[match.start():match.end() + 1].strip(), match.group(0).strip(), line.strip()):
            if needle and sum(needle in other for other in lines) == 1:
                return {'needle': needle, **({'match': 'mention'} if mention else {})}, None
        return None, 'name_not_unique'

    def skeleton(self, path):
        """Public top-level declarations of one file, each declared exactly once."""
        names = []
        if path.endswith('.py'):
            try:
                tree = ast.parse((self.root / path).read_text(encoding='utf-8-sig'))
            except (OSError, ValueError, SyntaxError):
                return []
            names = [node.name for node in tree.body
                     if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and not node.name.startswith('_')]
        else:
            names = [found.group(1) for found in map(EXPORTED.match, self.file_lines(path) or []) if found]
        rows = []
        for name in dict.fromkeys(names):
            selector, _ = self.bind(path, name)
            if selector:
                rows.append((name, selector))
        return rows[:SKELETON_LIMIT]


def read_page(wiki, root, name, resolver):
    """Headings, aliases and the citations of one page; fenced text is never read as prose."""
    content = (root / name).read_text(encoding='utf-8-sig', errors='replace')
    prose = []
    _, headings, _ = wiki.markdown_scan(content, on_prose=lambda index, line: prose.append((index, line)))
    anchor_at = {}
    for anchor, index, _ in headings:
        anchor_at.setdefault(index, anchor)
    page_dir = posixpath.dirname(name)
    title, section, aliases, citations, elsewhere = None, None, [], [], []
    for index, line in prose:
        heading = HEADING.match(line)
        if heading and index in anchor_at:
            label = re.sub(r'[`*_]', '', heading.group(2)).strip()
            if len(heading.group(1)) == 1 and title is None:
                title = label
            else:
                section = f'{name}#{anchor_at[index]}'
                if len(heading.group(1)) == 2:
                    aliases.append(label)
            continue
        keywords = KEYWORDS.match(line)
        if keywords:
            aliases[:0] = [part.strip(' `') for part in re.split(r'[、,，;；]', keywords.group(1)) if part.strip(' `')]
            continue
        if '`' not in line and '](' not in line:
            continue
        spans = [match.group(1).strip() for match in SPAN.finditer(line)]
        tokens = []
        for span in spans:
            bound = BOUND_SPAN.match(span)
            plain = PATH_SPAN.match(span)
            if bound:
                tokens.append((bound.group(1), bound.group(2), True, None))
            elif plain:
                tokens.append((plain.group(1), None, False, span))
        for target in LINK.findall(line):
            target = target.split('#', 1)[0].split('?', 1)[0]
            if target and '://' not in target and not target.startswith(('mailto:', '/')) and PATH_SPAN.match(target):
                tokens.append((target, None, False, None))
        resolved = [(token, given, explicit, *resolver.path(token, page_dir, explicit=explicit))
                    for token, given, explicit, _ in tokens]
        # A bare file name such as `settings.json` also reads as a dotted name. When that span itself resolves to
        # one file it is the file, not a declaration to look for on the line; an ambiguous one, or a link to a file
        # of the same name, leaves the name alone.
        files = {origin for (_, _, _, origin), (_, _, _, _, kind) in zip(tokens, resolved)
                 if origin is not None and kind in ('exact', 'shorthand')}
        names = [found.group(1) for span in spans if span not in files for found in [NAME_SPAN.match(span)] if found]
        seen = set()
        for token, given, explicit, path, kind in resolved:
            if kind == 'elsewhere':
                elsewhere.append({'path': path, 'page': name, 'line': index + 1})
            if path is None or kind == 'elsewhere' or (path, given) in seen:
                continue
            seen.add((path, given))
            citations.append({'path': path, 'line': index + 1, 'section': section or name, 'kind': kind,
                              **({'written_as': token} if kind == 'shorthand' else {}),
                              **({'name': given} if given else {}), 'names': names})
    return {'path': name, 'title': title or posixpath.basename(name)[:-3], 'aliases': aliases,
            'citations': citations, 'elsewhere': elsewhere, 'resolved': False}


def resolve_page(page, resolver):
    """Decide the state of each citation; done only for the pages a survey reports on."""
    if page['resolved']:
        return page
    for row in page['citations']:
        kind, names = row.pop('kind'), row.pop('names')
        if kind == 'gone':
            row['state'] = 'gone'
        elif kind == 'ambiguous':
            row.update(state='unbound', reason='path_not_unique')
        elif not row.get('name') and not names:
            # Only the path is written: the line is about the file. A line that also names something stays with the
            # name; when the name is not found there, the citation is unbound and never falls back to the file.
            if resolver.file_lines(row['path']) is None:
                row.update(state='unbound', reason='unreadable')
            else:
                row['state'] = 'whole_file'
        else:
            given = row.get('name')
            attempts = [resolver.bind(row['path'], candidate, explicit=bool(given))
                        for candidate in ([given] if given else names)]
            selector = next((found for found, _ in attempts if found), None)
            if selector:
                row.update(state='bound', **selector)
            else:
                reasons = [reason for _, reason in attempts]
                row.update(state='unbound',
                           reason=next((r for r in UNBOUND_ORDER if r in reasons), 'no_name_on_line'))
    page['resolved'] = True
    return page


def selector_of(source):
    """The symbol or needle of a manifest source as a hashable pair, or WHOLE for a whole-file source; a value of the
    wrong kind is no selector."""
    if source.get('whole_file') is True:
        return WHOLE
    return tuple((key, source[key]) for key in ('symbol', 'needle') if isinstance(source.get(key), str))


def sources_of(row):
    """The sources of a manifest route the survey can read: objects with a string path. The manifest loads without
    its sources being checked, so one of another kind is left for build to report."""
    sources = row.get('sources')
    return ([source for source in sources if isinstance(source, dict) and isinstance(source.get('path'), str)]
            if isinstance(sources, list) else [])


def declared(wiki, source):
    """(path, declared name) of a manifest source, reading only a selector that is a string."""
    return posixpath.normpath(source['path']), wiki.source_name(dict(selector_of(source)))


def named_test_files(row):
    """Files a route or one of its rules names as tests, without the test selector, in one spelling: a reference
    may be written ./tests/a.py, and the resolver reads it as tests/a.py."""
    rules = row.get('rules') if isinstance(row.get('rules'), list) else []
    listed = [*(row.get('tests') if isinstance(row.get('tests'), list) else []),
              *(test for rule in rules if isinstance(rule, dict) and isinstance(rule.get('tests'), list)
                for test in rule['tests'])]
    return {posixpath.normpath(re.split(r'#|::', test, maxsplit=1)[0]) for test in listed if isinstance(test, str)}


def left_out_names(entry, name):
    """Whether one left_out entry names a file: a path ending in a slash is a directory, any other one file."""
    return name.startswith(entry['path']) if entry['path'].endswith('/') else name == entry['path']


def derived_page(row):
    """The page a route was derived from, while its boundary is still, word for word, the one adopt wrote for the
    page it lists first. Words added to the boundary, or another first page, mean that someone took the route over."""
    docs = row.get('docs')
    if not isinstance(docs, list) or not docs or not isinstance(docs[0], str):
        return None
    page = docs[0].split('#', 1)[0]
    return page if row.get('boundary') == f'Derived from {page}{DERIVED_MARK}{UNREVIEWED_BOUNDARY}' else None


def bound_sources(page):
    """Distinct (path, selector) pairs a page binds, with the first citing row: the declarations it names, then the
    files it names by path only and binds no declaration in."""
    found, whole = {}, {}
    for row in page['citations']:
        if row['state'] == 'bound':
            selector = tuple((key, row[key]) for key in ('symbol', 'needle') if key in row)
            found.setdefault((row['path'], selector), row)
        elif row['state'] == 'whole_file':
            whole.setdefault((row['path'], WHOLE), row)
    named = {path for path, _ in found}
    found.update((key, row) for key, row in whole.items() if key[0] not in named)
    return found


def page_sources(page, apart=None):
    """(sources, omitted): what a route derived from the page holds, every declaration it binds and then whole files
    while the route stays within INDEX_LIMIT, and how many whole files found no room. More declarations than the
    limit make the page an index, whatever its whole files. `apart` says whether a left_out entry names a file: such a
    file is never a whole-file candidate."""
    bound = list(bound_sources(page).items())
    named = [(key, row) for key, row in bound if key[1] != WHOLE]
    whole = [(key, row) for key, row in bound if key[1] == WHOLE and not (apart and apart(key[0]))]
    room = max(INDEX_LIMIT - len(named), 0)
    return dict(named + whole[:room]), max(len(whole) - room, 0)


def in_table(wiki, lines, number):
    """Whether a line inside a quote, list item, footnote or HTML stands in a table: a delimiter row or an HTML cell is
    written on it or above it, with no blank line between, or a delimiter row under it."""
    plan = wiki.part('plan')
    below = plan.plan_unwrapped(lines[number]) if number < len(lines) else ''
    if '|' in below and plan.PLAN_DELIMITER_LINE.fullmatch(below):
        return True
    while number and plan.plan_unwrapped(lines[number - 1]).strip(' \t'):
        text = plan.plan_unwrapped(lines[number - 1])
        if re.search(r'(?i)<t[dh](?=[\s/>]|$)', text) or '|' in text and plan.PLAN_DELIMITER_LINE.fullmatch(text):
            return True
        number -= 1
    return False


def unmarked_plan(wiki, root, page):
    """The number of tasks check would read on a page that holds a stage plan and no plan marker, or None for another
    page. Task headings count as a plan once the page holds a step to check off, for the headings the reader reads in
    a task: a record kept per task, such as rulings, has none. Task headings inside a quote, list item, footnote or
    HTML, or written with formatting, which the reader names but does not read, count when the page holds a step, also
    one in a quote or footnote, and so does a step after a heading that stops reading, while the task it stands in has
    not ended. T-n rows are a plan's own form, also in a table the trace leaves out, and inside a quote, list item,
    footnote or HTML where a table holds them."""
    text = (root / page).read_text(encoding='utf-8-sig', errors='replace')
    plan = wiki.part('plan')
    if any(kind == 'marker' for _, _, kind in plan.plan_page(text)[0]):
        return None
    read, lines, native = plan.declared_plan(root, page), plan.plan_lines(text), plan.plan_native(text)
    headed, _, stepped = plan.plan_task_sections(text)
    bare = any((plan.plan_first_id(lines[at - 1]) or '').startswith('T-')  # also an ID the trace cannot read
               for header, _, rows, _ in native['tables'] for at in [header, *rows])
    steps = native['steps'] | native['quoted_steps']
    held = bool(steps) and any(
        re.match(r'line [0-9]+: a task heading (?:written with|whose number|inside (?:a quote|a list item|a footnote|HTML)\b)', note)
        for note in read['notes'])
    rowed = any(what.startswith('a T-') and where in ('a quote', 'a list item', 'a footnote', 'HTML') and in_table(wiki, lines, at)
                for at, what, where in native['unread'])
    return read['tasks'] if stepped or bare or held or rowed or read['tasks'] > len(headed) else None


def lacking(page, held, paths, size, apart=None):
    """(missing, omitted) for a route derived from the page that holds the (path, selector) pairs `held`, names the
    files `paths` as sources or tests, and has `size` sources: every declaration the page binds that the route lacks,
    then whole files of files the route names in no way and no left_out entry names (`apart`) while the route stays
    within INDEX_LIMIT, and how many whole files found no room."""
    bound = list(bound_sources(page).items())
    named = [(key, row) for key, row in bound if key[1] != WHOLE and key not in held]
    whole = [(key, row) for key, row in bound
             if key[1] == WHOLE and key[0] not in paths and not (apart and apart(key[0]))]
    room = max(INDEX_LIMIT - size - len(named), 0)
    return named + whole[:room], max(len(whole) - room, 0)


def derived_source(page, path, selector, row, ids):
    """The source adopt writes for one declaration a page binds; `ids` are the ids its route already uses."""
    if selector == WHOLE:
        return {'id': unique(slug(path.rsplit('/', 1)[-1] + '-file') or 'source', ids), 'role': 'implementation',
                'reason': f'Cited by {page} line {row["line"]}; {WHOLE_NOTE}{DERIVED_END}', 'path': path,
                'whole_file': True}
    how = MENTION_NOTE if row.get('match') == 'mention' else ''
    return {'id': unique(slug(path.rsplit('/', 1)[-1] + '-' + selector[0][1]) or 'source', ids), 'role': 'implementation',
            'reason': f'Cited by {page} line {row["line"]}; {how}{DERIVED_END}', 'path': path, **dict(selector)}


def draft_route(page, taken, apart=None):
    """One candidate route for one page, built only from citations that resolved."""
    sources, ids, sections = [], set(), []
    for (path, selector), row in page_sources(page, apart)[0].items():
        sources.append(derived_source(page['path'], path, selector, row, ids))
        if row['section'] != page['path'] and row['section'] not in sections:
            sections.append(row['section'])
    if not sources or len(sources) > INDEX_LIMIT:
        return None
    aliases = [alias for alias in dict.fromkeys([page['title'], *page['aliases']]) if alias][:ALIAS_LIMIT]
    return {'id': unique(slug(page['path'][:-3]) or 'page', taken), 'title': page['title'], 'aliases': aliases,
            'kind': 'behavior',
            'boundary': f'Derived from {page["path"]}{DERIVED_MARK}{UNREVIEWED_BOUNDARY}',
            'evidence': {'implementation': 'unknown'},
            'docs': [page['path'], *sections[:SECTION_LIMIT]], 'sources': sources}


def skeleton_route(path, resolver, taken):
    """A candidate route for a file no page mentions, from its own public declarations."""
    rows = resolver.skeleton(path)
    if not rows:
        return None
    ids = set()
    stem = posixpath.splitext(path)[0]
    return {'id': unique(slug(stem) or 'file', taken), 'title': path,
            'aliases': list(dict.fromkeys([posixpath.basename(stem), path])), 'kind': 'behavior',
            'boundary': f'Derived from the declarations in {path}{DERIVED_MARK}no page describes it yet and its '
                        'purpose has not been reviewed.',
            'evidence': {'implementation': 'unknown'},
            'sources': [{'id': unique(slug(name) or 'source', ids), 'role': 'implementation',
                         'reason': f'Public declaration in {path}; derived by adopt, not reviewed',
                         'path': path, **selector} for name, selector in rows]}


def is_test(name):
    return ('__tests__' in name or '.test.' in name or '.spec.' in name or name.startswith(('tests/', 'test/'))
            or '/tests/' in name or posixpath.basename(name).startswith('test_'))


def declared_names(resolver, tree):
    """Top-level exported JavaScript or TypeScript names and top-level Python functions and classes, by name."""
    index = {}
    for name in tree:
        if posixpath.splitext(name)[1] not in DECLARING_SUFFIXES or is_test(name):
            continue
        pattern = PY_TOP if name.endswith('.py') else EXPORTED
        for line in resolver.file_lines(name) or []:
            found = pattern.match(line)
            if found:
                index.setdefault(found.group(1), set()).add(name)
    return index


def statement_candidates(wiki, root, tree, resolver, index, exclude):
    """Lines in the project's Markdown that say one named implementation is the one to use."""
    found = {}
    for page in tree:
        if not page.endswith('.md') or page in GENERATED_PAGES or excluded(page, exclude):
            continue
        try:
            content = (root / page).read_text(encoding='utf-8-sig', errors='replace')
        except OSError:
            continue
        prose = []
        wiki.markdown_scan(content, on_prose=lambda index_, line: prose.append((index_, line)))
        for number, line in prose:
            if not SINGLE_SOURCE.search(line):
                continue
            for span in SPAN.findall(line):
                span = span.strip()
                bound, plain = BOUND_SPAN.match(span), NAME_SPAN.match(span)
                if bound:
                    path, kind = resolver.path(bound.group(1), posixpath.dirname(page), explicit=True)
                    name = bound.group(2).rsplit('.', 1)[-1]
                    if kind not in ('exact', 'shorthand'):
                        continue
                elif plain and len(plain.group(1).rsplit('.', 1)[-1]) >= NAME_MIN:
                    name = plain.group(1).rsplit('.', 1)[-1]
                    homes = index.get(name, set())
                    if len(homes) != 1:
                        continue
                    path = next(iter(homes))
                else:
                    continue
                selector, _ = resolver.bind(path, name, explicit=bool(bound))
                if selector and (path, name) not in found:
                    statement = re.sub(r'^\s*(?:[-*+]|\d+\.|>)\s*', '', line).strip()
                    found[(path, name)] = {'path': path, 'symbol': name, 'selector': selector, 'page': page,
                                           'line': number + 1, 'statement': statement[:300]}
    return found


def shared_exports(resolver, tree, index, covered):
    """Declared-once names that three or more other non-test files import, and that no route source covers."""
    counts = {}
    for name in tree:
        if posixpath.splitext(name)[1] not in DECLARING_SUFFIXES or is_test(name):
            continue
        imported = set()
        content = '\n'.join(resolver.file_lines(name) or [])
        if name.endswith('.py'):
            groups = [re.sub(r'#[^\n]*', '', found.group(1) or found.group(2)) for found in PY_IMPORT.finditer(content)]
        else:
            groups = [','.join([found.group(1) or '', found.group(2) or '']) for found in JS_IMPORT.finditer(content)]
        for group in groups:
            for part in group.split(','):
                part = ALIAS.sub('', re.sub(r'^\s*type\s+', '', part)).strip()
                if part:
                    imported.add(part)
        for symbol in imported:
            homes = index.get(symbol, set())
            if len(homes) == 1 and name not in homes:
                counts[symbol] = counts.get(symbol, 0) + 1
    rows = [{'path': next(iter(index[symbol])), 'symbol': symbol, 'importers': count}
            for symbol, count in counts.items() if count >= SHARED_MIN]
    rows = [row for row in rows if (row['path'], row['symbol']) not in covered]
    return sorted(rows, key=lambda row: (-row['importers'], row['path'], row['symbol']))


def name_words(name):
    return {word.lower() for word in NAME_WORD.findall(name) if len(word) >= 3}


def alike(words, other_words):
    """The words two names share, when there are at least two and one of them is not generic; otherwise nothing."""
    shared = words & other_words
    return shared if len(shared) >= 2 and shared - GENERIC_NAME_WORDS else set()


def word_pairs(words):
    """Every pair of a name's words in which at least one word is not generic, each in sorted order."""
    ordered = sorted(words)
    return [(first, second) for position, first in enumerate(ordered) for second in ordered[position + 1:]
            if first not in GENERIC_NAME_WORDS or second not in GENERIC_NAME_WORDS]


def rules_sharing_a_pair(words, partners):
    """Rules whose name shares with `words` a pair that could make two names alike.

    `partners` maps the first word of each such pair in a rule's name to the second and on to the rules. For
    each of its words a name walks the shorter of its own words and that word's partners, so the pairs of a
    declared name are never listed: a name of thousands of words costs no more than the rules hold.
    """
    indices = set()
    for word in words:
        row = partners.get(word)
        if row:
            for other in (row if len(row) < len(words) else words):
                if other in row and other in words:
                    indices.update(row[other])
    return indices


def shared_name_words(new, existing):
    return sorted(alike(name_words(new), name_words(existing)))


def source_text(data):
    """Decode leniently and drop a leading byte order mark, which would hide a declaration on the first line."""
    return (data or b'').decode('utf-8-sig', errors='replace')


def value_declarations(content, python):
    """Lines that look like an exported function, class or value, or a top-level Python function or class.

    This is the quick look taken at every file. It also matches such a line inside a comment or a string, so a
    file with a candidate is looked at again with `exact_declarations`.
    """
    pattern = PY_TOP if python else VALUE_EXPORT
    return [(found.group(1), number) for number, line in enumerate(LINE_END.split(content), 1)
            for found in [pattern.match(line)] if found and not found.group(1).startswith('_')]


def blanked(text_):
    return ''.join(char if char in '\r\n' else ' ' for char in text_)


# Where a slash may open a regular expression. Without parsing this cannot be known, so `duplicate_notices`
# compares under this reading and under one that takes no slash for a regular expression.
REGEX_AFTER = frozenset('(,=:[!&|?{;+-*%~^>')
REGEX_AFTER_WORDS = frozenset('return typeof case in of delete void throw else do yield await'.split())
VALUE_END = '"'  # stands for a string, a template or a regular expression that has just ended: a slash divides


def regex_end(content, start):
    """(end, reached) for a slash at `start`: the index after the regular expression literal it opens, or 0
    when its line does not close it, and how far the look went."""
    position, size, in_class = start + 1, len(content), False
    while position < size:
        char = content[position]
        if char in '\r\n':
            break
        if char == '\\':
            if content[position + 1:position + 2] in '\r\n':  # also true at the end of the text
                break
            position += 2
            continue
        if char == '/' and not in_class:
            return position + 1, position + 1
        in_class = char == '[' or (in_class and char != ']')
        position += 1
    return 0, position


def script_code(content, regexes):
    """JavaScript or TypeScript with comments, strings and template text blanked, line ends kept.

    Code inside `${ }` of a template stays. With `regexes`, a slash after an operator, an opening bracket, a
    comma or a word such as `return` is taken to open a regular expression when the same line closes it, and
    the expression is blanked too. JSX text is not recognised: a quote or `//` in it blanks the rest of its
    line, and a backtick or `/*` in it makes what follows be read wrongly until the next backtick or `*/`.

    Returns None when the text ends inside a template or a block comment. No valid file ends
    there, so the scan went wrong somewhere and what it blanked cannot be trusted.
    """
    out, position, size = [], 0, len(content)
    template, depths = False, []  # depths: open braces inside each enclosing ${ }
    last, word_start, word_end = '', 0, 0  # the last significant character of code and the last name, for a slash
    tried = 0  # a slash its line did not close: no other slash before this index is tried
    while position < size:
        char = content[position]
        following = content[position + 1] if position + 1 < size else ''
        if template:
            if char == '\\':
                out.append(blanked(content[position:position + 2]))
                position += 2
            elif char == '`':
                template = False
                last = VALUE_END
                out.append(' ')
                position += 1
            elif char == '$' and following == '{':
                template = False
                depths.append(0)
                last = '{'
                out.append('  ')
                position += 2
            else:
                out.append(char if char in '\r\n' else ' ')
                position += 1
            continue
        end = 0
        if char == '/' and following in '/*' and following:
            if following == '/':
                ending = LINE_END.search(content, position)
                end = ending.start() if ending else size
            else:
                end = content.find('*/', position + 2) + 2
                if end < 2:
                    return None
        elif char == '/' and regexes and position >= tried and (
                last in REGEX_AFTER or ((last.isalnum() or last == '_')
                                        and content[word_start:word_end] in REGEX_AFTER_WORDS)):
            end, tried = regex_end(content, position)
            if end:
                last = VALUE_END
        elif char in '\'"':
            end = position + 1
            while end < size and content[end] not in (char, '\n', '\r'):
                if content[end] == '\\':  # an escaped line end can be two characters long
                    end += 3 if content.startswith('\r\n', end + 1) else 2
                else:
                    end += 1
            end = min(end + 1, size)
            last = VALUE_END
        if end:
            out.append(blanked(content[position:end]))
            position = end
        elif char == '`':
            template = True
            out.append(' ')
            position += 1
        elif char == '}' and depths and depths[-1] == 0:
            depths.pop()
            template = True
            out.append(' ')
            position += 1
        else:
            if depths and char in '{}':
                depths[-1] += 1 if char == '{' else -1
            if not char.isspace():
                if char.isalnum() or char in ('_', '$'):
                    if word_end != position:
                        word_start = position
                    word_end = position + 1
                last = char
            out.append(char)
            position += 1
    return None if template else ''.join(out)


def exact_declarations(content, python, regexes):
    """Declarations that are really there. It confirms what `value_declarations` found, which has already left
    out names that start with an underscore.

    Python is parsed. A file that does not parse, or is nested too deeply to parse, declares nothing here, so
    it gives no notice. A script is read after blanking what is not code, taking slashes for regular
    expressions or not as `regexes` says; a script that reading cannot close is read as it is.
    """
    if python:
        try:
            with warnings.catch_warnings():  # a warning about the project's code is not this command's to print
                warnings.simplefilter('ignore')
                body = ast.parse(content).body
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            return []
        return [(node.name, node.lineno) for node in body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    code = script_code(content, regexes)
    return value_declarations(content if code is None else code, False)


class TreeReader:
    """Read files of one tree. A directory is resolved once and must stay inside the root. Only a regular
    file is read: not a symbolic link, and not a pipe or device, which could block the check for ever.
    Resolving every file separately made the scan slow on large trees."""

    def __init__(self, wiki, root):
        self.wiki, self.root, self.folders = wiki, root, {}

    def regular(self, name):
        """(path, size) of a regular file below the root, or None."""
        folder = posixpath.dirname(name)
        if folder not in self.folders:
            try:
                self.folders[folder] = self.wiki.local(self.root, folder) if folder else self.root
            except (ValueError, OSError, RuntimeError):  # RuntimeError: a symbolic link loop before Python 3.13
                self.folders[folder] = None
        home = self.folders[folder]
        if home is None:
            return None
        path = home / posixpath.basename(name)
        try:
            status = path.lstat()
        except OSError:
            return None
        return (path, status.st_size) if stat.S_ISREG(status.st_mode) else None

    def read(self, name):
        found = self.regular(name)
        try:
            return found[0].read_bytes() if found else None
        except OSError:
            return None

    def size(self, name):
        found = self.regular(name)
        return found[1] if found else None

    def digest(self, name):
        """(bytes read, SHA-256) of a regular file, read a piece at a time so that a large file is never held
        whole; None for anything else."""
        found = self.regular(name)
        if not found:
            return None
        count, digest = 0, hashlib.sha256()
        try:
            with found[0].open('rb') as handle:
                for piece in iter(lambda: handle.read(1 << 20), b''):
                    count += len(piece)
                    digest.update(piece)
        except OSError:
            return None
        return count, digest.hexdigest()


def duplicate_notices(wiki, root, base_root, manifest):
    """Declarations added since the base tree that resemble a reuse rule's implementation without using it."""
    rules = []
    for row in manifest['routes']:
        for rule in row.get('rules') or []:
            if isinstance(rule, dict) and rule.get('reuse') is True:
                source = next((item for item in row.get('sources') or [] if item.get('id') == rule['source_ids'][0]), None)
                original = wiki.source_name(source) if source else ''
                if original:
                    rules.append((row, rule, source, original, name_words(original)))
    # Rules are looked up by each pair of words in the original's name that could make two names alike, so a
    # declaration is compared only with rules it shares two words with, however many rules there are.
    partners, by_name = {}, {}
    for index, (_, _, _, original, words) in enumerate(rules):
        by_name.setdefault(original, []).append(index)
        for first, second in word_pairs(words):
            partners.setdefault(first, {}).setdefault(second, []).append(index)
    current, base = TreeReader(wiki, root), TreeReader(wiki, base_root)
    suspects = {}  # files with a candidate: their bytes, kept for the move check, and what the quick look found
    for name in project_files(root):
        if posixpath.splitext(name)[1] not in DECLARING_SUFFIXES or is_test(name):
            continue
        now = current.read(name)
        if now is None:
            continue
        python = name.endswith('.py')
        content = source_text(now)
        mentioned, found = None, []
        for symbol, line in value_declarations(content, python):
            words = name_words(symbol)
            indices = rules_sharing_a_pair(words, partners) | set(by_name.get(symbol, []))
            for index in sorted(indices):
                row, rule, source, original, original_words = rules[index]
                same = symbol == original
                if same and name == source['path']:
                    continue  # the original itself
                shared = alike(words, original_words)
                if not same and not shared:
                    continue
                if mentioned is None:
                    mentioned = set(IDENTIFIER.findall(content))
                if not same and original in mentioned:
                    continue  # the file uses the original
                found.append({'path': name, 'symbol': symbol, 'line': line,
                              'resembles': {'route_id': row['id'], 'rule_id': rule['id'],
                                            'path': source['path'], 'symbol': original},
                              'shared': sorted(shared or words) or [symbol.lower()], 'statement': rule['statement']})
        if found:
            suspects[name] = (now, python, found)
    # Whether a slash opens a regular expression cannot be told without parsing, and a wrong answer hides or
    # invents declarations. So a script is read both ways, the comparison with the base tree is made under each
    # reading on its own, and a notice is given when either reading gives it.
    exact = {}

    def declared(tree, name, python, regexes, data=None):
        """What a file really declares under one reading. Only a file with a candidate is looked at this way:
        most files declare nothing that resembles a rule."""
        key = (tree is base, name, regexes and not python)
        if key not in exact:
            exact[key] = exact_declarations(source_text(tree.read(name) if data is None else data), python, key[2])
        return exact[key]

    fresh = {False: [], True: []}
    for name, (now, python, found) in suspects.items():
        for regexes, items in fresh.items():
            real, known = set(declared(current, name, python, regexes, now)), None
            for item in found:
                if (item['symbol'], item['line']) in real:
                    if known is None:  # the base file is opened only for a file with a confirmed candidate
                        known = {symbol for symbol, _ in declared(base, name, python, regexes)}
                    if item['symbol'] not in known:
                        items.append(item)
    if fresh[False] or fresh[True]:
        # A declaration that only moved is not new. Each base file that stopped declaring the name accounts for
        # one file that now declares it: a file with that very content first, otherwise the first by path.
        # This pass reads every source file of the base tree, and only runs when there is something to report.
        wanted = {item['symbol'] for items in fresh.values() for item in items}
        vanished = {False: {}, True: {}}
        for name in project_files(base_root):
            if posixpath.splitext(name)[1] not in DECLARING_SUFFIXES or is_test(name):
                continue
            before = base.read(name)
            if before is None:
                continue
            python = name.endswith('.py')
            if not {symbol for symbol, _ in value_declarations(source_text(before), python)} & wanted:
                continue
            for regexes, gone in vanished.items():
                left = {symbol for symbol, _ in declared(base, name, python, regexes, before)} & wanted
                if left:
                    now = suspects[name][0] if name in suspects else current.read(name)
                    left -= {symbol for symbol, _ in declared(current, name, python, regexes, now)}
                for symbol in left:
                    gone.setdefault(symbol, []).append(before)
        for regexes, items in fresh.items():
            homes = {}
            for item in items:
                homes.setdefault(item['symbol'], set()).add(item['path'])
            moved = {}
            for symbol, paths in homes.items():
                unmatched, others, taken = list(vanished[regexes].get(symbol, [])), [], set()
                for path in sorted(paths):
                    if suspects[path][0] in unmatched:
                        unmatched.remove(suspects[path][0])
                        taken.add(path)
                    else:
                        others.append(path)
                moved[symbol] = taken | set(others[:len(unmatched)])
            fresh[regexes] = [item for item in items if item['path'] not in moved[item['symbol']]]
    candidates = list({id(item): item for items in fresh.values() for item in items}.values())
    candidates.sort(key=lambda item: (item['path'], item['line'], item['resembles']['route_id']))
    return {'status': 'compared', 'total': len(candidates), 'notices': candidates[:NOTICE_LIMIT], 'note': NOTICE_NOTE}


def as_listed(wiki, root, names, listed):
    """Paths a manifest or a page names, in the spelling the tree lists them. On a file system that ignores case a
    route may name SRC/a.py, resolve, and mean the listed src/a.py. A name takes a listed spelling only when the
    two are one file: where case matters, SRC may be a link to another directory, and src/a.py a different file."""
    folded, found = None, set()
    for name in names:
        if name not in listed:
            try:
                there = wiki.local(root, name)
                there = there if there.is_file() else None
            except (ValueError, OSError, RuntimeError):
                there = None
            if there is not None:
                if folded is None:
                    folded = {}
                    for item in sorted(listed):
                        folded.setdefault(item.casefold(), []).append(item)
                for item in folded.get(name.casefold(), []):
                    try:
                        same = there.samefile(root / item)
                    except OSError:
                        same = False
                    if same:
                        name = item
                        break
        found.add(name)
    return found


def only_moved(added, gone, empty):
    """The added files that a file which went away accounts for, by content: {path: content} of both, None where it is
    not known. Each accounts for one: for the one with its own file name first, otherwise for the first by path. Empty
    files are all alike, so one accounts only for a file of its name. Upper and lower case are one name here."""
    def own_name(path):
        return posixpath.basename(path).casefold()
    left, moved = {}, set()
    for name, content in gone.items():
        if content is not None:
            left.setdefault(content, []).append(own_name(name))
    for by_name in (True, False):
        for name in sorted(added):
            names, own = left.get(added[name]), own_name(name)
            if names and name not in moved and (own in names if by_name else added[name] != empty):
                names.remove(own if by_name else names[0])
                moved.add(name)
    return moved


def added_files(wiki, root, base_root, present, before):
    """The files PRESENT in a tree that were not there BEFORE, in the base tree, and did not only move, by path. Only
    regular files that can be read count as moved."""
    added, removed = present - before, before - present
    if added and removed:
        # Nothing is opened unless a file went away, and then only files whose size an added file has:
        # those are hashed a piece at a time, so no file is held whole.
        current, base = TreeReader(wiki, root), TreeReader(wiki, base_root)
        sizes = {current.size(name) for name in added} - {None}
        gone = {name: base.digest(name) if base.size(name) in sizes else None for name in sorted(removed)}
        lengths = {found[0] for found in gone.values() if found}
        added -= only_moved({name: current.digest(name) if current.size(name) in lengths else None for name in added}, gone,
                            (0, hashlib.sha256().hexdigest()))
    return sorted(added)


def not_whole(unlisted):
    """What a notice adds about the folders that could not be listed."""
    return UNLISTED_NOTE.format(count=len(unlisted), plural='y' if len(unlisted) == 1 else 'ies') if unlisted else ''


def unrouted_additions(wiki, root, base_root, manifest):
    """Code files added since the base tree that no route names as a source or a test and no left_out entry
    names. A file that only moved is not new, whether or not a route names it. Test files are not listed, and take no
    part in what counts as moved. A notice; it never changes the result. The caller has already refused a base root
    that is not a directory."""
    unlisted = []
    listed, before = (set(project_files(tree, unlisted)) for tree in (root, base_root))
    added = added_files(wiki, root, base_root, *(
        {name for name in names if posixpath.splitext(name)[1] in CODE_SUFFIXES and not is_test(name)} for names in (listed, before)))
    routes = [row for row in manifest['routes'] if isinstance(row, dict)]
    named = {posixpath.normpath(source['path']) for row in routes for source in sources_of(row)}
    for row in routes:
        named |= named_test_files(row)
    named = as_listed(wiki, root, named, listed)
    entries = manifest.get('left_out', [])
    fresh = [name for name in added
             if name not in named and not any(left_out_names(entry, name) for entry in entries)]
    note = ADDITIONS_NOTE if fresh else 'A notice, not blocking.' if unlisted else ''
    note += not_whole(unlisted)
    return {'status': 'incomplete' if unlisted else 'compared', 'total': len(fresh), 'files': fresh[:NOTICE_LIMIT],
            **({'unlisted_directories': len(unlisted)} if unlisted else {}), **({'note': note} if note else {})}


def single_source_route(candidate, taken):
    reference = f'{candidate["page"]}:{candidate["line"]}'
    title = re.sub(r'[`*_]', '', candidate['statement']).strip()[:80] or candidate['symbol']
    return {'id': unique('single-source-' + (slug(candidate['symbol']) or 'implementation'), taken), 'title': title,
            'aliases': [candidate['symbol']], 'kind': 'behavior',
            'boundary': f'Single-source statement at {reference}, imported by adopt; the statement has not been reviewed.',
            'evidence': {'implementation': 'unknown'},
            'sources': [{'id': 'impl', 'role': 'implementation', 'path': candidate['path'], **candidate['selector'],
                         'reason': f'Named as the one implementation in {reference}; derived by adopt, not reviewed'}],
            'rules': [{'id': 'reuse', 'statement': candidate['statement'], 'source_ids': ['impl'], 'reuse': True,
                       'derived_from': reference}]}


def entry_cue(root, roots):
    """Where an agent entry file already points at the wiki, if it does."""
    words = ['wiki.py', *roots]
    for name in ENTRY_FILES:
        try:
            lines = (root / name).read_text(encoding='utf-8-sig', errors='replace').splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            if any(word in line for word in words):
                return {'file': name, 'line': number}
    return None


def survey(wiki, root, *, docs=(), exclude=(), files=(), detail=False, single_sources=False, accept=()):
    roots = doc_roots(wiki, root, docs)
    exclude = [relative(wiki, root, name) for name in exclude]
    scoped = [relative(wiki, root, name) for name in files]
    try:
        manifest = wiki.load(root)
    except wiki.MissingManifest:
        manifest = None
    except (ValueError, OSError) as error:
        raise ManifestUnreadable(str(error)) from error
    tree = project_files(root)
    resolver = Resolver(wiki, root, tree)
    names = sorted({page.relative_to(root).as_posix() for base in roots
                    for page in wiki.native_markdown_pages(root / base)[0]} - GENERATED_PAGES)
    pages = [read_page(wiki, root, name, resolver) for name in names if not excluded(name, exclude)]
    routes = manifest['routes'] if manifest else []
    routed_pages, routed_files, route_sources, derived_pages, named_tests = {}, {}, {}, {}, set()
    route_paths, route_size, test_routes = {}, {}, {}
    for row in routes:
        named_tests.update(named_test_files(row))
        for test in named_test_files(row):
            test_routes.setdefault(test, []).append(row['id'])
        route_paths[row['id']] = named_test_files(row) | {posixpath.normpath(s['path']) for s in sources_of(row)}
        route_size[row['id']] = len(sources_of(row))
        if derived_page(row):
            derived_pages.setdefault(derived_page(row), []).append(row['id'])
        for ref in row.get('docs', []) if isinstance(row.get('docs'), list) else []:
            if isinstance(ref, str):
                routed_pages.setdefault(ref.split('#', 1)[0], row['id'])
        for source in sources_of(row):
            routed_files.setdefault(posixpath.normpath(source['path']), []).append(row['id'])
            route_sources.setdefault(row['id'], set()).add((posixpath.normpath(source['path']), selector_of(source)))
    cited_everywhere = {row['path'] for page in pages for row in page['citations'] if row['kind'] in ('exact', 'shorthand')}
    entries = manifest.get('left_out', []) if manifest else []

    def kept_apart(path):
        return any(left_out_names(entry, path) for entry in entries)

    report = {'manifest': 'present' if manifest else 'absent', 'doc_roots': roots}
    selected = [page for page in pages if not scoped or any(row['path'] in scoped for row in page['citations'])]
    for page in selected:
        resolve_page(page, resolver)
    taken = {row['id'] for row in routes}
    drafts = [route for page in selected if page['path'] not in routed_pages
              for route in [draft_route(page, taken, kept_apart)] if route]
    candidates, shared = {}, []
    if not scoped:
        covered = {declared(wiki, source) for row in routes
                   for rule in (row.get('rules') if isinstance(row.get('rules'), list) else [])
                   if isinstance(rule, dict) and rule.get('reuse') is True and isinstance(rule.get('source_ids'), list)
                   for source in sources_of(row) if source.get('id') in rule['source_ids']}
        index = declared_names(resolver, tree)
        candidates = {key: value for key, value in statement_candidates(wiki, root, tree, resolver, index, exclude).items()
                      if key not in covered}
        sourced = {declared(wiki, source) for row in routes for source in sources_of(row)}
        shared = shared_exports(resolver, tree, index, sourced | set(candidates))
    if single_sources:
        # Only candidates a person names are drafted: imported in bulk, these rules drowned the relevant one.
        taken = {row['id'] for row in routes}
        drafts = [single_source_route(candidate, taken) for candidate in candidates.values()
                  if candidate['symbol'] in accept]
    drafted = {route['docs'][0] for route in drafts if route.get('docs')}
    if scoped:
        report['files'] = []
        elsewhere = same_name_elsewhere(wiki, root, [name for name in scoped if not (root / name).exists()])
        for name in scoped:
            cited_by = [{'page': page['path'], 'line': row['line'], 'section': row['section']}
                        for page in selected for row in page['citations'] if row['path'] == name]
            # The same ownership as held() below: a route that lists the file as a test owns it too.
            owners = sorted(set(routed_files.get(name, [])) | set(test_routes.get(name, [])))
            state = 'routed' if owners else 'cited_not_routed' if cited_by else 'no_page_and_no_route'
            report['files'].append({'path': name, 'cited_by': cited_by, 'routes': owners, 'state': state,
                                    **({'no_such_file': True, 'same_name': elsewhere[name]} if name in elsewhere else {})})
            in_draft = any(source['path'] == name for route in drafts for source in route['sources'])
            if not owners and not in_draft:
                route = skeleton_route(name, resolver, taken)
                if route:
                    drafts.append(route)
    if not scoped:
        report['page_counts'] = {'count': len(pages), **{
            state: sum(row['state'] == state for page in pages for row in page['citations'])
            for state in ('bound', 'whole_file', 'unbound', 'gone')}}
    # Whole files a page names that a derived route has no room for under INDEX_LIMIT; they stay listed under
    # citations-bound until a route holds them.
    def follow_of(page, name):
        return lacking(page, route_sources.get(name, set()), route_paths.get(name, set()), route_size.get(name, 0),
                       kept_apart)
    report['whole_file_omitted'] = [
        *({'page': page['path'], 'files': omitted} for page in selected if page['path'] not in routed_pages
          for chosen, omitted in [page_sources(page, kept_apart)] if omitted and len(chosen) <= INDEX_LIMIT),
        *({'page': page['path'], 'route': name, 'files': omitted} for page in selected
          for name in derived_pages.get(page['path'], []) for _, omitted in [follow_of(page, name)] if omitted)]
    if detail:
        report['pages'] = [{'path': page['path'], 'title': page['title'], 'route': routed_pages.get(page['path']),
                            'citations': page['citations']} for page in selected]

    checklist = []
    def item(name, done, summary, next_step, rows=None):
        row = {'id': name, 'state': 'done' if done else 'missing', 'summary': summary}
        if not done:
            row['next'] = next_step
        if rows is not None:
            row.update(total=len(rows), items=rows if detail else rows[:ITEM_LIMIT])
        checklist.append(row)
    if not scoped:
        item('pages-exist', bool(pages), f'{len(pages)} wiki pages under {", ".join(roots) or "no documentation directory"}',
             'Write an entry page from representative questions and current source; see the skill section "Create or repair".')
    item('manifest', manifest is not None, MANIFEST + (' loads' if manifest else ' does not exist'),
         'Run adopt --write to create it from the bindable citations, or scope it with --file for this task.')
    unrouted = [{'page': page['path'], 'reason': (
                    'draft_available' if page['path'] in drafted else
                    'index_page' if len(page_sources(page, kept_apart)[0]) > INDEX_LIMIT else 'no_bindable_citation')}
                for page in selected if page['path'] not in routed_pages]
    item('pages-routed', not unrouted, f'{len(selected) - len(unrouted)} of {len(selected)} pages belong to a route',
         'Pages with a draft are added by adopt --write. For the others, name a file together with one declaration '
         f'the page explains, or add the route by hand. A page that binds more than {INDEX_LIMIT} declarations is '
         'an index and gets no route.', unrouted)
    unplanned = []
    if not scoped:
        named = {entry['page'] for entry in (manifest.get('plans', []) if manifest else [])}
        for page in pages:
            if page['path'] in named:
                continue
            tasks = unmarked_plan(wiki, root, page['path'])
            if tasks is not None:
                unplanned.append({'page': page['path'], 'tasks': tasks})
        item('plans', not unplanned,
             f'{len(unplanned)} pages hold a stage plan that the manifest does not name: Task N headings with steps '
             'to check off, or T-n rows',
             'Run adopt --write to name them under plans in the manifest; check then reports what each task lacks '
             '(scenarios, first check, stage and gate) and never changes the page.', unplanned)
    lagging = [{'route': name, 'page': page['path'], 'path': path, 'line': row['line'], **dict(selector)}
               for page in selected for name in derived_pages.get(page['path'], [])
               for (path, selector), row in follow_of(page, name)[0]]
    by_id = {row['id']: row for row in routes}
    follow, followed, not_followed, dropped = {}, {}, [], []
    def plan():
        """Fill follow, followed, not_followed and dropped. Run as one reading, so that a source file many
        sources name is read and parsed once for all the candidate routes."""
        for page in selected:
            for route in [by_id[name] for name in derived_pages.get(page['path'], [])]:
                if not isinstance(route.get('sources'), list):
                    continue
                bound = bound_sources(page)
                # Only what adopt wrote for this page: a source added or reworded by hand is the writer's to keep or remove.
                unbound = [{'route': route['id'], 'page': page['path'], 'source': source.get('id'), 'path': source['path'],
                            **dict(selector_of(source))}
                           for source in sources_of(route)
                           if isinstance(source.get('reason'), str)
                           and source['reason'].startswith(f'Cited by {page["path"]} line ') and source['reason'].endswith(DERIVED_END)
                           and (posixpath.normpath(source['path']), selector_of(source)) not in bound]
                dropped.extend(unbound)
                missing = follow_of(page, route['id'])[0]
                if not missing or manifest['schema_version'] != 2:
                    continue
                if route.get('reviewed_at'):
                    not_followed.append({'route': route['id'], 'reason': 'reviewed_at is set'})
                    continue
                ids = {source['id'] for source in route['sources'] if isinstance(source, dict) and isinstance(source.get('id'), str)}
                new = [derived_source(page['path'], path, selector, row, ids) for (path, selector), row in missing]
                candidate = dict(route, sources=[*route['sources'], *new])
                try:
                    # The whole route, not only the new sources, and here, so that the survey and the write say the same.
                    # One that does not resolve is repaired by hand first; the others are still followed, because on a
                    # project with history some route is always broken.
                    wiki.resolve_route(root, candidate, 2)
                except (ValueError, OSError, SyntaxError, TypeError, KeyError) as error:
                    stale = [item['source'] for item in unbound]
                    not_followed.append({'route': route['id'], 'reason': f'does not resolve: {error}',
                                         **({'no_longer_bound': stale} if stale else {})})
                else:
                    follow[route['id']], followed[route['id']] = new, candidate
    wiki.reading_once(plan)()
    report['follow'] = {'routes': len(follow), 'sources': sum(len(rows) for rows in follow.values()),
                        'not_followed': not_followed}
    if manifest:
        item('routes-follow-pages', not lagging,
             f'{len(lagging)} declarations a page cites are missing from the route derived from it'
             + (f'; {len(dropped)} source{"" if len(dropped) == 1 else "s"} adopt derived '
                f'{"is" if len(dropped) == 1 else "are"} no longer bound by its page' if dropped else ''),
             'Run adopt --write --follow-pages to add the cited declarations to routes nobody has reviewed, add them '
             'by hand to the others, or remove the citation if the page no longer depends on it. A route whose '
             'boundary a reviewer has rewritten is no longer compared. follow counts what a write adds when it goes '
             'through: a write is refused as a whole, and then follows nothing, when a new draft route is rejected '
             'or scores below the manifest floor; --file narrows a write to the pages that cite one file.', lagging)
        # The page stopped citing the declaration, or still cites it and the selector no longer matches (a renamed
        # symbol, a rewritten declaring line). Nothing removes these: a rule, a diagram or a later edit may depend on one.
        checklist[-1]['no_longer_bound'] = {'total': len(dropped), 'items': dropped if detail else dropped[:ITEM_LIMIT]}
    def held(path):
        # One answer for both kinds of row: a file a route holds, as a source or as a test, is not a gap.
        return path in routed_files or path in named_tests

    unbound = [{'path': row['path'], 'page': page['path'], 'line': row['line'], 'reason': row['reason'],
                **({'name': row['name']} if 'name' in row else {})}
               for page in selected for row in page['citations']
               if row['state'] == 'unbound' and not held(row['path'])]
    path_only = [{'path': row['path'], 'page': page['path'], 'line': row['line'], 'reason': 'path_only_not_routed'}
                 for page in selected for row in page['citations']
                 if row['state'] == 'whole_file' and not held(row['path'])]
    # Only a citation that names nothing but the file is set apart; a name that is not found stays a finding.
    hidden = [row for row in path_only if kept_apart(row['path'])]
    unbound += [row for row in path_only if not kept_apart(row['path'])]
    item('citations-bound', not unbound,
         f'{len(unbound)} citations name no declaration that could be bound, or a file no route holds'
         + (f'; {len(hidden)} more name a file left out on purpose' if hidden else ''),
         'On the citing line, name the declaration the text is about, for example `path » name`; a name must be '
         'declared exactly once in that file. A line that names only a file becomes a whole-file source of the route '
         'adopt --write drafts or follows for its page; a page that binds more than '
         f'{INDEX_LIMIT} declarations is an index and gets none. Record a file no reader needs to find under '
         'left_out in the manifest, with its reason.', unbound)
    checklist[-1]['left_out'] = {'total': len(hidden), 'items': hidden if detail else hidden[:ITEM_LIMIT]}
    gone = [{'path': row['path'], 'page': page['path'], 'line': row['line'], 'section': row['section']}
            for page in selected for row in page['citations'] if row['state'] == 'gone']
    outside = [row for page in selected for row in page['elsewhere']]
    item('cited-paths-exist', not gone,
         f'{len(gone)} cited paths are not in the working tree'
         + (f'; {len(outside)} more start with a directory this project does not have and are not counted as '
            'missing' if outside else ''),
         'Open each citing line: correct the path, or revise the text if the code was moved or removed.', gone)
    if outside:
        # Lower confidence, not hidden: a path moved under another directory ends up here too.
        checklist[-1]['outside_project_total'] = len(outside)
        if detail:
            checklist[-1]['outside_project'] = outside
    if manifest:
        interesting = [row for row in routes if not scoped or any(
            isinstance(s, dict) and s.get('path') in scoped for s in row.get('sources', []) or [])]
        bare = [{'route': row['id']} for row in interesting if not row.get('rules')]
        item('rules', not bare, f'{len(interesting) - len(bare)} of {len(interesting)} routes state at least one rule',
             'Write the one statement a reader must not get wrong and bind it to source_ids; see references/route-contract.md.',
             bare)
    if not scoped:
        code = [name for name in tree if posixpath.splitext(name)[1] in CODE_SUFFIXES]
        groups = {}
        for name in code:
            groups.setdefault('/'.join(posixpath.dirname(name).split('/')[:2]) or '.', []).append(name)
        referred = as_listed(wiki, root, cited_everywhere | set(routed_files) | named_tests, set(tree))
        left, unused = set(), []
        for entry in entries:
            named = [name for name in tree if left_out_names(entry, name)]
            matched = [name for name in code if left_out_names(entry, name)]
            apart = [name for name in matched if name not in referred]
            left.update(apart)
            if not apart and not any(left_out_names(entry, row['path']) for row in hidden):
                # Like a lint suppression that suppresses nothing: listed, so the entry does not outlive its reason.
                if not named:
                    why = 'matches no file'
                elif not matched:
                    why = 'names no code file, and a route holds every file it names that a page cites by path alone'
                elif len(matched) == len(named):
                    why = 'a page or a route refers to every file it names'
                else:
                    why = ('a page or a route refers to every code file it names, and a route holds every other '
                           'file it names that a page cites by path alone')
                unused.append({'path': entry['path'], 'why': why})
        uncovered = []
        for directory, members in groups.items():
            missing = [name for name in members if name not in referred and name not in left]
            if missing:
                uncovered.append({'directory': directory, 'files': len(members), 'uncited': len(missing),
                                  'examples': missing[:3]})
        uncovered.sort(key=lambda row: (-row['uncited'], row['directory']))
        total = sum(row['uncited'] for row in uncovered)
        item('code-covered', not uncovered,
             f'{total} of {len(code)} code files are named by no page, route source or route test'
             + (f'; {len(left)} left out on purpose' if left else '')
             + (f'; {len(unused)} left_out entr{"y leaves" if len(unused) == 1 else "ies leave"} nothing out' if unused else ''),
             'For the files a task touches, run adopt --file PATH: it offers a skeleton route from the file\'s own '
             'declarations. Record what no reader needs to find under left_out in the manifest, each path with its reason.',
             uncovered)
        checklist[-1]['note'] = WALK_NOTE
        # A file a page or a route refers to stays covered: the reference wins over the entry.
        checklist[-1]['left_out'] = {'entries': len(entries), 'files': len(left),
                                     'unused': sorted(unused, key=lambda row: row['path'])}
        if manifest:
            floor = manifest.get('quality', {}).get('min_structural_score', DEFAULT_FLOOR)
            item('quality-floor', floor >= DEFAULT_FLOOR,
                 f'quality.min_structural_score is {floor}; the helper\'s default is {DEFAULT_FLOOR}',
                 'Raise it as routes gain rules, tests, impact and a review date; audit lists what each route lacks.')
            try:
                stale = wiki.index_staleness(root, wiki.snapshot(root, manifest))[0]
                summary = 'The generated index ' + ('differs from the manifest and sources' if stale else 'is current')
            except (ValueError, OSError, SyntaxError, TypeError, KeyError) as error:
                stale, summary = True, f'The index cannot be compared: {error}'
            item('index-current', not stale, summary, 'Run check to see what blocks the build, then build.')
        item('single-sources', not candidates,
             f'{len(candidates)} implementations are named as the one to use in the project\'s own pages but have no '
             f'reuse rule; {len(shared)} names imported by {SHARED_MIN} or more files are named by no route source',
             'Read each statement; for one a reader must follow, run adopt --write --single-sources --accept NAME, '
             'then add the words a requester would use as aliases. For a shared name a reader must not build again, '
             'write a reuse rule by hand.',
             [{key: value for key, value in row.items() if key != 'selector'} for row in candidates.values()])
        checklist[-1]['shared_exports'] = {'total': len(shared), 'items': shared if detail else shared[:ITEM_LIMIT]}
        cue = entry_cue(root, roots)
        item('agent-entry', cue is not None,
             f'{cue["file"]} line {cue["line"]} points at the wiki' if cue else 'No agent entry file points at the wiki',
             'Add one conditional line to AGENTS.md: before editing an unfamiliar file, run context --file PATH; '
             'keep it short and explore-first.')
    report['checklist'] = checklist
    report['draft'] = {'routes': len(drafts), 'sources': sum(len(route['sources']) for route in drafts),
                       'mention_bindings': sum(MENTION_NOTE in source['reason']
                                               for route in drafts for source in route['sources']),
                       'whole_file_sources': sum(source.get('whole_file') is True
                                                 for route in drafts for source in route['sources'])}
    if detail:
        report['draft_routes'] = drafts
    elif scoped:
        report['draft_routes'] = [{'id': route['id'], 'title': route['title'], 'docs': route.get('docs', []),
                                   'sources': len(route['sources'])} for route in drafts]
    report['scope'] = SCOPE
    return report, drafts, manifest, {'sources': follow, 'routes': followed, 'not_followed': not_followed}, unplanned


def write(wiki, root, drafts, manifest, follow=None, plans=()):
    """Create the manifest, or add routes for pages and files that had none, and name the stage plan pages it found
    under plans. An existing route is altered only when `follow` is given, and then only by adding sources to routes
    adopt derived and nobody has reviewed."""
    added, followed = (follow['sources'], follow['routes']) if follow else ({}, {})
    skipped = {'not_followed': follow['not_followed']} if follow and follow['not_followed'] else {}
    plans = [{'page': row['page']} for row in plans]
    if not drafts and not added and not plans:
        return 1, {'valid': False, 'error_code': 'nothing_to_write', **skipped,
                   'error': 'Nothing new to write: no unrouted page cites a bindable declaration, or, with '
                            '--single-sources, no stated single implementation lacks a reuse rule'
                            + ('.' if follow is None else ', and no route adopt derived could be followed; not_followed names the ones '
                               'left as they were.' if skipped else
                               ', and no route adopt derived lacks a declaration its page cites.')}
    if manifest is not None and manifest['schema_version'] != 2:
        return 1, {'valid': False, 'error_code': 'schema_1_manifest',
                   'error': 'adopt writes schema 2 routes only. Review and migrate the schema 1 manifest first; '
                            'nothing was written.'}
    scores = []
    for row in drafts:
        try:
            scores.append(wiki.score(wiki.resolve_route(root, row, 2))['total'])
        except (ValueError, OSError, SyntaxError, TypeError, KeyError) as error:
            return 1, {'valid': False, 'error_code': 'draft_rejected', 'route': row['id'],
                       'error': f'{error}; nothing was written.'}
    lowest = min(scores, default=100)
    if manifest is None:
        result = {'schema_version': 2, 'project': root.name, 'quality': {'min_structural_score': DERIVED_FLOOR},
                  **({'plans': plans} if plans else {}), 'routes': drafts}
    else:
        floor = manifest.get('quality', {}).get('min_structural_score', DEFAULT_FLOOR)
        if lowest < floor:
            return 1, {'valid': False, 'error_code': 'below_quality_floor', 'min_structural_score': floor,
                       'draft_score': lowest, 'draft_routes': drafts,
                       'error': 'This manifest requires more than a derived route provides. Complete the draft '
                                'routes (rules, tests, impact, review date) and add them by hand.'}
        result = dict(manifest, routes=[*(followed.get(row['id'], row) for row in manifest['routes']), *drafts])
        if plans:
            result['plans'] = [*manifest.get('plans', []), *plans]
    target = wiki.local(root, MANIFEST)
    previous = target.read_bytes() if target.is_file() else None
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    try:
        # Each draft was checked alone; the manifest as a whole must load too, or the write is undone.
        wiki.load(root)
    except (ValueError, OSError) as error:
        if previous is None:
            target.unlink()
        else:
            target.write_bytes(previous)
        return 1, {'valid': False, 'error_code': 'write_rejected',
                   'error': f'{error}; the manifest was put back as it was.'}
    return 0, {'written': MANIFEST, 'routes_added': [row['id'] for row in drafts],
               **({'plans_added': [row['page'] for row in plans]} if plans else {}),
               **({'routes_followed': [{'route': name, 'sources_added': [source['id'] for source in rows]}
                                       for name, rows in added.items()], **skipped} if follow is not None else {}),
               'min_structural_score': result.get('quality', {}).get('min_structural_score', DEFAULT_FLOOR),
               'next': 'Run build, then adopt again for what is still missing. Derived routes carry no rule and '
                       'no review date until someone writes them.'}


def run(wiki, root, args):
    try:
        single = getattr(args, 'single_sources', False)
        accept = getattr(args, 'accept', None) or []
        if accept and not single:
            raise wiki.Invalid('--accept names single-source candidates; use it with --single-sources')
        following = getattr(args, 'follow_pages', False)
        if following and (single or not args.write):
            raise wiki.Invalid('--follow-pages changes routes adopt derived; use it with --write and without --single-sources')
        if single and args.write and not accept:
            return 1, {'valid': False, 'error_code': 'accept_required',
                       'error': 'Name each candidate to record with --accept NAME; nothing was written.'}
        report, drafts, manifest, follow, plans = survey(wiki, root, docs=args.docs, exclude=args.exclude, files=args.file,
                                          detail=args.detail, single_sources=single, accept=set(accept))
    except ManifestUnreadable as error:
        return 1, {'valid': False, 'error_code': 'invalid_manifest', 'error': str(error)}
    except wiki.Invalid as error:
        return 1, {'valid': False, 'error_code': 'invalid_input', 'error': str(error)}
    if not args.write:
        return 0, report
    return write(wiki, root, drafts, manifest, follow if following else None, () if single else plans)
