#!/usr/bin/env python3
"""Do the real folders of a project save an agent searching? Two layouts of one project, and the verdict on the answers.

  folder_trial.py mix SOURCE KEPT MIXED --seed N
  folder_trial.py draw SOURCE --seed N
  folder_trial.py prepare REPOSITORIES QUESTIONS BASE --folders A,B --seed N [--jobs N]
  folder_trial.py run BASE OUT QUESTIONS --folders A,B --model MODEL [--jobs N]
  folder_trial.py collect BASE OUT QUESTIONS --folders A,B --model MODEL
  folder_trial.py report QUESTIONS ANSWERS [ANSWERS ...] [--again]

`mix` writes the project twice. KEPT has its files where they are; in MIXED every source file that is not an entry file
has changed places at random with files of the same language and the same build range (the nearest folder above it with a
package.json, pyproject.toml or setup.py). Every folder keeps its number of files and every file its name. Imports and
the paths written in text follow the files. Neither layout has the tests, which would tell the old places, nor the
documentation, the instructions for agents and the linters' own rule files, whose words about folders would be true in one
layout and false in the other. All files have the same time, since finding by name lists the newest first.
A log named by hand after its folder is `__name__` in both: it is no reference, and it would tell the old place.
Entry files stay, and so do files that look for others beside themselves: moved, they would be broken in one layout only.
It prints the moves and what could not be followed.

`draw` prints ten file names for the question whether a reader knows the project without tools.

`prepare` writes both layouts for every question into BASE/ID/A (kept) and BASE/ID/B (mixed) and what `mix` printed into
BASE/ID.json. QUESTIONS is a JSON list of {"id", "repository", "need", "commit", "main", "others"}, such as
evals/folder-trial-questions.json; REPOSITORIES holds a clone of every repository, as NAME or NAME.git. The answer is what
the commit changed among the source files that were there: it stops when main and others say something else, main being
the file with the most changed lines. Readers get the project as it was before that commit. A question whose main place or
most of whose places did not move is not asked: it gets no layouts.

`run` starts one real headless Claude Code session per question and layout, with only tools for reading, and stores its
event stream in OUT/MODEL. It needs the `claude` command, signed in, and spends usage on that account. The reader sees the
names of BASE, ID, A and B, so they must say nothing. A session that read outside its folder (the long result
of an own search, which the host stores for it, is inside), was cut off or gave no
answer does not count and is tried again, twice at most; every try is kept. When the host refuses a session before
its first request, such as at a usage limit, `run` stops, and that is no try. Started again, it goes on where it stopped.
The questions come in a random order that MODEL decides, and every other one begins with the mixed layout.

`collect` turns the stored streams into ANSWERS, a JSON list of {"model", "question", "layout": "kept"|"mixed", "main",
"others", "tokens", "searches", "reads", "valid", "tries"}, with the paths of the kept layout.
Whoever names an old place in the mixed layout has named a file that is not there.

`report` leaves a question out in both layouts when all tries failed in one, says which, and stops when a question was not
read or may be tried again. It prints per model what was missed and used and the verdict of the table 怎么下结论 in
docs/wiki/plan-history/adoption-and-trials.md: more missed, useful, not useful, not enough evidence (漏得更多, 有用, 没有用, 证据不足)."""
import argparse
import ast
import collections
import concurrent.futures
import io
import json
import os
from pathlib import Path
import posixpath
import random
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import tokenize

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    tomllib = None

import entry_style_trial

SCRIPT = ('.ts', '.tsx', '.js', '.jsx', '.svelte')
READS_PATHS = SCRIPT + ('.mjs', '.cjs', '.mts', '.cts', '.vue')
SKIPPED = {'.git', 'node_modules', '__pycache__', '.venv', 'dist'}
TEST = re.compile(r'(^|/)(tests?|__tests__|e2e)/|\.(test|spec|stories)\.[a-z]+$|(^|/)(test_[^/]*|conftest)\.py$')
WORDS = re.compile(r'\.(md|mdx|mdc|rst|adoc)$|(^|/)(llms[^/]*\.txt|\.cursorrules|\.github|\.claude|\.codex|\.cursor)(/|$)'
                   r'|(^|/)(\.?(ox|es)lint[^/]*|\.importlinter|\.dependency-cruiser[^/]*)$', re.I)
FIXED = re.compile(r'(^|/)(migrations|versions|generated|vendor)/|\.(d|gen|config)\.[a-z]+$|(^|/)\+[^/]*$'
                   r'|(^|/)(__init__|__main__|setup|index|main|page|layout|route|loading|error|global-error|not-found|template|default|middleware|instrumentation)\.[a-z]+$')
RANGE = {'package.json', 'pyproject.toml', 'setup.py'}
QUOTED = re.compile(r'''(['"`])((?:\.{1,2}(?:/[^'"`\s]*)?)|[@~$#][\w-]*/[^'"`\s]*)\1''')
IMPORTS = re.compile(r'(?:\bfrom|\bimport|\brequire)\s*\(?\s*$')
WRITTEN = re.compile(r'[\w.@+$\[\]-]+(?:/[\w.@+$\[\]-]+)+')
HALF = re.compile(r'(?<![\w./$@{}-])/?[\w-]+(?:[./][\w-]+)+(?![\w/$({-])')
SPOKEN = re.compile(r'''//[^\n]*|/\*.*?\*/|<!--.*?-->|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`''', re.S)
BESIDE = re.compile(r'\b__(?:file|dirname|filename)(?:__)?\b|\bimport\.meta\.(?:url|dir|dirname|filename|glob)\b')
LOG = re.compile(r'''(\bgetLogger\(\s*)(['"])\w+(?:\.\w+)+\2(?=\s*\))''')
ROUNDS, POINTS, TRIES, SAME_TIME, NOT_THERE = 10000, 6, 3, 1_700_000_000, 'not there: '


def quotes(text):
    """The quoted paths of a script file, and whether each is imported. A quoted dot is a path only in an import."""
    for quote in QUOTED.finditer(text):
        imported = bool(IMPORTS.search(text, 0, quote.start()))
        if imported or quote.group(2) not in ('.', '..'):
            yield quote, imported


def parent(path):
    return path.rpartition('/')[0]


def under(folder, path):
    return not folder or path.startswith(folder + '/')


def relative(folder, path):
    return path[len(folder) + 1:] if folder else path


def above(path):
    """The folders over a path, nearest first, the project itself last."""
    folder = parent(path)
    while folder:
        yield folder
        folder = parent(folder)
    yield ''


def stem(path):
    """What an import may call the file: two of these in one folder could be taken for each other."""
    name = path.rpartition('/')[2].lower()
    return name if name.endswith('.svelte') else name.rpartition('.')[0]


def fitting(path, names):
    """How many of these folder names, from the last one, stand in this order above the file."""
    folders, fits = path.split('/')[:-1], 0
    while fits < len(names) and names[-1 - fits] in folders:
        folders, fits = folders[:len(folders) - 1 - folders[::-1].index(names[-1 - fits])], fits + 1
    return fits


def spoken(path, text):
    """Where the comments and strings of a program are, as (start, end)."""
    if path.endswith(READS_PATHS):
        return [found.span() for found in SPOKEN.finditer(text)]
    if not path.endswith('.py'):
        return []
    starts, spans = [0], []
    for line in io.StringIO(text, newline='').readlines():
        starts.append(starts[-1] + len(line))
    try:
        for token in tokenize.generate_tokens(io.StringIO(text, newline='').readline):
            if tokenize.tok_name[token.type] in ('COMMENT', 'STRING', 'FSTRING_MIDDLE'):
                spans.append((starts[token.start[0] - 1] + token.start[1], starts[token.end[0] - 1] + token.end[1]))
    except (tokenize.TokenError, SyntaxError):
        return []
    return spans


class Project:
    """The files of one layout, and which file an import or a written path means there."""
    def __init__(self, texts, others, roots=None):
        self.texts, self.files = texts, {*texts, *others}
        self.folders = {folder for path in self.files for folder in above(path)}
        self.python = {path for path in texts if path.endswith('.py')}
        self.roots = roots or sorted({'', *self.import_roots()}, key=len, reverse=True)  # mixing files up does not change where Python looks
        self.aliases = {parent(path): self.alias(path) for path in texts if re.search(r'(^|/)[tj]sconfig\.json$', path)}
        self.tails = collections.defaultdict(set)
        for path in self.files:
            parts = path.split('/')
            for start in range(1, len(parts) - 1):
                self.tails['/'.join(parts[start:])].add(path)

    def module(self, folder, dotted):
        """The file or package that a dotted name means under a folder."""
        path = '/'.join(part for part in (folder, dotted.replace('.', '/')) if part)
        return path + '/__init__.py' if path + '/__init__.py' in self.files else path + '.py' if path + '.py' in self.files else path if path in self.folders else None

    def statements(self, path):
        try:
            return [node for node in ast.walk(ast.parse(self.texts[path])) if isinstance(node, (ast.Import, ast.ImportFrom))]
        except (SyntaxError, ValueError):
            return []

    def import_roots(self):
        """Folders from which the project's own dotted names are read: those where a name of two parts or more is a file."""
        wanted = {name for path in self.python for node in self.statements(path) for name in
                  ([alias.name for alias in node.names] if isinstance(node, ast.Import) else [] if node.level else
                   [node.module, *(f'{node.module}.{alias.name}' for alias in node.names)])}
        found = collections.defaultdict(set)
        for name in wanted:
            if '.' in name:
                for folder in {parent(folder) for folder in self.folders if folder.rpartition('/')[2] == name.split('.')[0]}:
                    if (self.module(folder, name) or '').endswith('.py'):
                        found[folder].add(name)
        for path, text in self.texts.items():
            if path.rpartition('/')[2] == 'pyproject.toml':
                if tomllib is None:
                    if not re.search(r'where|pythonpath|\\', text):  # a key can hide its letters only behind a backslash
                        continue
                    raise ValueError(f'{path} may say where Python names start: pyproject.toml is read with Python 3.11 or later')
                try:
                    tools = tomllib.loads(text).get('tool', {})
                    given = tools.get('setuptools', {}).get('packages', {}).get('find', {}).get('where', []), tools.get('pytest', {}).get('ini_options', {}).get('pythonpath', [])
                except (tomllib.TOMLDecodeError, AttributeError):
                    continue
                for folder in (posixpath.normpath(posixpath.join(parent(path), one)) for part in given for one in ([part] if isinstance(part, str) else part)):
                    found[folder].add(path)
        return [folder for folder in found if folder in self.folders]

    def dotted(self, path):
        """The name under which the rest of the project imports a Python file."""
        root = next(root for root in self.roots if under(root, path))
        name = relative(root, path)[:-3].replace('/', '.')
        return name[:-9] if name.endswith('.__init__') else name

    def absolute(self, path, dotted):
        """The file or package a dotted name means in this file: from the import roots, or beside it for a script's helper."""
        hits = [(root, self.module(root, dotted)) for root in sorted(self.roots, key=lambda root: not under(root, path))]
        files = [hit for _, hit in hits if hit and hit.endswith('.py') and (hit != path or '.' in dotted)]
        packages = [hit for root, hit in hits if hit and not hit.endswith('.py') and ('.' in dotted or root) and any(under(hit, file) for file in self.python)]
        beside = self.module(parent(path), dotted) if '.' not in dotted else None
        return next(iter(files + packages), None) or (beside if beside and beside.endswith('.py') and beside != path else None)

    def named(self, path, node):
        """For a `from` statement the package or file it reads, and for each name the file, when the name is one."""
        if node.level:
            folder = path
            for _ in range(node.level):
                folder = parent(folder)
            base = self.module(folder, node.module) if node.module else self.module('', folder.replace('/', '.')) or folder
        else:
            base = self.absolute(path, node.module)
        if base is None:
            return None, []
        inside = parent(base) if base.endswith('/__init__.py') else base if not base.endswith('.py') else None
        return base, [self.module(inside, alias.name) if inside is not None and alias.name != '*' else None for alias in node.names]

    def alias(self, path):
        """The short names of a tsconfig.json: {prefix: folder}."""
        text = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda found: found.group(1) or '', self.texts[path], flags=re.S)
        try:
            options = json.loads(re.sub(r',(\s*[}\]])', r'\1', text)).get('compilerOptions') or {}
        except (ValueError, AttributeError):
            return {}
        base = posixpath.normpath(posixpath.join(parent(path), options.get('baseUrl', '.')))
        return {short[:-1]: posixpath.normpath(posixpath.join(base, targets[0][:-1] or '.')).removeprefix('.').lstrip('/')
                for short, targets in (options.get('paths') or {}).items() if short.endswith('/*') and targets and targets[0].endswith('*')}

    def shorts(self, path):
        return next((self.aliases[folder] for folder in above(path) if self.aliases.get(folder)), {})

    def script(self, path, spec):
        """The file that a quoted path means in this script file, and the part of its name the path leaves out."""
        short = next((prefix for prefix in self.shorts(path) if spec.startswith(prefix)), None)
        if short is None and not spec.startswith('.'):
            return None, ''
        spec = spec.split('?')[0]
        target = posixpath.normpath(posixpath.join(parent(path), spec) if short is None else posixpath.join(self.shorts(path)[short], spec[len(short):]))
        target = '' if target == '.' else target
        if target in self.files:
            return target, ''
        for ending in ('.ts', '.tsx', '.js', '.jsx', '.d.ts', '.svelte.ts', '.mjs', '.json', '.vue'):
            if target + ending in self.files:
                return target + ending, ending
        for said, ending in (('.js', '.ts'), ('.js', '.tsx'), ('.jsx', '.tsx'), ('.mjs', '.mts')):
            if target.endswith(said) and target[:-len(said)] + ending in self.files:
                return target[:-len(said)] + ending, (said, ending)
        for ending in ('/index.ts', '/index.tsx', '/index.js', '/index.jsx', '/index.svelte'):
            if (target + ending).lstrip('/') in self.files:
                return (target + ending).lstrip('/'), ending
        return None, ''

    def written(self, path, words):
        """The files a path in running text can mean: from the project, from the folders over the text, or by its end."""
        words = words.removeprefix('./')
        for folder in ('', *above(path)):
            whole = posixpath.normpath(posixpath.join(folder, words))
            if whole in self.files:
                return [whole]
        return sorted(self.tails.get(words, ()))

    def targets(self):
        """For every file the project files its imports mean, and how many of its imports mean none."""
        found, lost = {}, 0
        for path in self.python:
            hits = []
            for node in self.statements(path):
                if isinstance(node, ast.Import):
                    hits += filter(None, (self.absolute(path, alias.name) for alias in node.names))
                else:
                    base, names = self.named(path, node)
                    own = node.level or any((root + '/' if root else '') + node.module.split('.')[0] in self.folders for root in self.roots if root)
                    lost += base is None and bool(own)
                    hits += [name or base for name in names]
            found[path] = sorted(hits)
        for path in self.texts:
            if path.endswith(READS_PATHS):
                hits = []
                for quote, imported in quotes(self.texts[path]):
                    target, _ = self.script(path, quote.group(2))
                    if target:
                        hits.append(target)
                    elif imported and (quote.group(2).startswith('.') or any(map(quote.group(2).startswith, self.shorts(path)))):
                        lost += 1
                found[path] = sorted(hits)
        return found, lost


def exported(project):
    """Files that a package.json names: other packages and tools look for them there."""
    fixed = set()
    for path, text in project.texts.items():
        if path.rpartition('/')[2] == 'package.json':
            for words in re.findall(r'"(\.?/?[\w./*-]+\.[a-z]+)"', text):
                pattern = re.escape(posixpath.normpath(posixpath.join(parent(path), words))).replace(r'\*', '.*')
                fixed |= {file for file in project.files if re.fullmatch(pattern, file)}
    return fixed


def places(project, seed):
    """{file: its place in the mixed layout} for every file that may move, and the source files that may not."""
    fixed, groups, held = exported(project), collections.defaultdict(list), set()
    for path in sorted(project.files):
        language = 'python' if path.endswith('.py') else 'script' if path.endswith(SCRIPT) else None
        if language is None:
            continue
        importable = language == 'script' or all(part.isidentifier() for part in path[:-3].split('/'))
        if path in fixed or FIXED.search(path) or BESIDE.search(project.texts.get(path, '')) or not importable:
            held.add(path)
            continue
        ranges = next((folder for folder in above(path) if any((folder + '/' if folder else '') + name in project.files for name in RANGE)), '')
        groups[ranges, language].append(path)
    taken = collections.Counter((parent(path), stem(path)) for path in project.files if path.endswith(('.py', *SCRIPT)))
    taken.update((parent(folder), folder.rpartition('/')[2].lower()) for folder in project.folders if folder)
    where = {path: parent(path) for paths in groups.values() for path in paths}
    for key, paths in sorted(groups.items()):
        chance = random.Random(f'{seed}|{key}')

        def swap(one, other):
            mine, yours = (where[one], stem(one)), (where[other], stem(other))
            ends = (yours[0], mine[1]), (mine[0], yours[1])
            taken.subtract((mine, yours))
            free = mine[0] != yours[0] and not any(taken[end] for end in ends)
            if free:
                where[one], where[other] = yours[0], mine[0]
            taken.update(ends if free else (mine, yours))
            return free
        for one in paths * 4:
            swap(one, chance.choice(paths))
        for one in paths:  # chance leaves many files of a big folder where they were: change them with a file that then has moved too
            if where[one] == parent(one):
                any(where[other] != parent(one) != parent(other) and swap(one, other) for other in chance.sample(paths, len(paths)))
    return {path: posixpath.join(folder, path.rpartition('/')[2]) for path, folder in where.items()}, held


class Follow:
    """The text of a file in the mixed layout: its imports and the paths written in it name the new places."""
    def __init__(self, project, moves):
        self.old = {new: old for old, new in moves.items()}
        self.project, self.moves = project, {old: new for old, new in moves.items() if old != new}
        self.stems = collections.defaultdict(list)
        self.ends = {'/'.join(folder.split('/')[at:]) for folder in project.folders for at in range(folder.count('/') + 1)}
        for old in project.files:
            if old.endswith(('.py', *SCRIPT)) and '/' in old:
                self.stems[old.rpartition('/')[2].partition('.')[0]].append(old)
        names = {project.dotted(old): old for old in self.moves if old.endswith('.py')}
        self.names = {name: project.dotted(self.moves[old]) for name, old in names.items() if '.' in name}
        self.named = re.compile(r'(?<![\w./])(?:%s)(?!\w)' % '|'.join(map(re.escape, sorted(self.names, key=len, reverse=True)))) if self.names else None

    def new(self, path):
        return self.moves.get(path, path)

    def words(self, path, text):
        """Running text: whole paths and whole dotted names."""
        def place(found):
            words = found.group().rstrip('.')
            hits = self.project.written(path, words)
            if not any(hit in self.moves for hit in hits):
                return found.group()
            if len(hits) > 1:
                return found.group()
            start, new = hits[0][:len(hits[0]) - len(words.removeprefix('./'))].rstrip('/'), self.new(hits[0])
            told = relative(start, new) if under(start, new) else new
            return ('./' if words.startswith('./') else '') + told + found.group()[len(words):]
        if self.named:
            text = self.named.sub(lambda found: self.names[found.group()], text)
        return WRITTEN.sub(place, text)

    def text(self, path):
        text, spans = self.project.texts[path], []
        if path.endswith('.py'):
            spans = self.python(path, text)
        elif path.endswith(READS_PATHS):
            spans = [(quote.start(2), quote.end(2), self.quoted(path, quote.group(2))) for quote, _ in quotes(text)]
        done, last = [], 0
        for start, end, new in sorted(spans):
            done += [self.words(path, text[last:start]), new]
            last = end
        return self.halves(path, ''.join(done) + self.words(path, text[last:]))

    def halves(self, path, text):
        """The ends of addresses in comments, strings and files that are not code, such as `core.pay` for app/core/pay.py: as many folders of the new
        place as were given of the old one. Only what the whole addresses have left as it was: once is enough."""
        done, last = [], 0
        for found, same in zip(self.addresses(path, text), self.same(path, text)):
            parts, at, hits = self.end(found.group())
            if same and len(hits) == 1 and next(iter(hits)) in self.moves:
                (old, fits), = hits.items()
                start, sign = 2 * (at - fits), parts[2 * at - 1]
                parts[start:2 * at] = [part for folder in self.new(old).split('/')[:-1][-fits:] for part in (folder, sign)]
                done += [text[last:found.start()], ''.join(parts)]
                last = found.end()
        return ''.join(done) + text[last:]

    def end(self, words):
        """(names and signs, which name is a file's, {file: how many of its folders stand before it}). What starts with a
        slash and has no file ending is a web address, the path of a folder is a folder, and what follows a file's name
        after a dot is something in it."""
        parts = re.split('([./])', words)
        lead, names = words.startswith('/'), parts[::2]
        if '/'.join(names) in self.ends:
            return parts, 0, {}
        for at in range(len(names) - 1, 0, -1):
            ends = parts[2 * at + 1:2 * at + 3]
            if (ends and ends[0] == '/') or (lead and '.' + ''.join(ends[1:]) not in ('.py', *SCRIPT)):
                break
            hits = {}
            for old in self.stems.get(names[at], ()):
                fits = fitting(old, names[:at])
                if fits:
                    hits[old] = fits
            if hits:
                return parts, at, {old: fits for old, fits in hits.items() if fits == max(hits.values())}
        return parts, 0, {}

    def remains(self, after):
        """Addresses in the finished text of the mixed layout that are written as before and do not fit all their files now."""
        left = []
        for path, text in after.items():
            before = self.old.get(path, path)
            for found, same in zip(self.addresses(before, text), self.same(before, text)):
                parts, name, hits = self.end(found.group())
                if same and any(fitting(self.new(old), parts[:2 * name:2]) < fits for old, fits in hits.items()):
                    left.append(f'{path}: {found.group()}')
        return left

    def same(self, path, text):
        """Which addresses in the text of a file, given by its old place, are written as they were."""
        then, now = ([found.group() for found in self.addresses(path, words)] for words in (self.project.texts[path], text))
        return [then[at] == words if len(then) == len(now) else words in then for at, words in enumerate(now)]

    @staticmethod
    def addresses(path, text):
        spans = spoken(path, text) if path.endswith(('.py', *READS_PATHS)) else [(0, len(text))]
        return [found for start, end in spans for found in HALF.finditer(text, start, end)]

    def quoted(self, path, spec):
        target, ending = self.project.script(path, spec)
        if not target or (target not in self.moves and path not in self.moves):
            return spec
        new, query = self.new(target), ''.join(spec.partition('?')[1:])
        if isinstance(ending, tuple):
            new = new[:-len(ending[1])] + ending[0]
        elif ending:
            new = new[:-len(ending)]
        if not spec.startswith('.'):
            for short, folder in self.project.shorts(path).items():
                if spec.startswith(short) and under(folder, new):
                    return short + relative(folder, new) + query
        near = posixpath.relpath(new or '.', parent(self.new(path)) or '.')
        return (near if near.startswith('.') else './' + near) + query

    def python(self, path, text):
        """The import statements that have to change, as (start, end, new text)."""
        lines, offsets = io.StringIO(text, newline='').readlines(), [0]
        for line in lines:
            offsets.append(offsets[-1] + len(line))
        at = lambda line, column: offsets[line - 1] + len(lines[line - 1].encode()[:column].decode())
        project, spans = self.project, []
        for node in project.statements(path):
            start, end = at(node.lineno, node.col_offset), at(node.end_lineno, node.end_col_offset)
            said = text[start:end]
            if isinstance(node, ast.Import):
                parts = []
                for alias in node.names:
                    target = project.absolute(path, alias.name)
                    alone = '.' not in alias.name
                    moved = target in self.moves or (alone and target and target.endswith('.py') and path in self.moves and parent(target) == parent(path))
                    name = project.dotted(self.new(target)) if moved else alias.name
                    parts.append(name + (f' as {alias.asname}' if alias.asname else f' as {alias.name}' if alone and name != alias.name else ''))
                spans.append((start, end, 'import ' + ', '.join(parts) if parts != [alias.name + (f' as {alias.asname}' if alias.asname else '') for alias in node.names] else said))
                continue
            base, names = project.named(path, node)
            if base is None or not (base in self.moves or any(name in self.moves for name in names) or (path in self.moves and (node.level or '.' not in node.module))):
                spans.append((start, end, said))
                continue
            module = project.dotted(self.new(base)) if base.endswith('.py') else project.dotted(base + '/__init__.py')
            groups = collections.defaultdict(list)
            for alias, target in zip(node.names, names):
                groups[parent_name(project.dotted(self.new(target))) if target in self.moves else module].append(alias.name + (f' as {alias.asname}' if alias.asname else ''))
            if len(groups) == 1:
                new = re.sub(r'^from\s+[\w.\s]+?\s+import\b|^from\s*\.+[\w.]*\s+import\b', lambda _: f'from {next(iter(groups))} import', said, count=1)
            else:
                margin = ('\r\n' if '\r\n' in text else '\n') + text[offsets[node.lineno - 1]:start]
                new = margin.join(f'from {name} import {", ".join(parts)}' for name, parts in groups.items())
            spans.append((start, end, new))
        return spans


def parent_name(dotted):
    return dotted.rpartition('.')[0]


def read_project(root):
    texts, others = {}, {}
    for path in sorted(Path(root).rglob('*')):
        name = path.relative_to(root).as_posix()
        if SKIPPED & set(name.split('/')) or path.is_symlink() or not path.is_file() or TEST.search(name) or WORDS.search(name):
            continue
        content = path.read_bytes()
        if name.endswith('_test.py') and re.search(rb'^\s*(async )?def test_', content, re.M):
            continue  # the name alone does not tell: habit_test.py may be the test of a habit
        try:
            texts[name] = content.decode('utf-8')
        except UnicodeDecodeError:
            others[name] = content
    return texts, others


def mix(source, kept, mixed, seed):
    texts, others = read_project(source)
    texts = {path: LOG.sub(r'\1__name__', text) if path.endswith('.py') else text for path, text in texts.items()}
    project = Project(texts, others)
    moves, held = places(project, seed)
    follow = Follow(project, moves)
    after = {follow.new(path): follow.text(path) for path in texts}
    for target, files in ((kept, {**{path: text.encode() for path, text in texts.items()}, **others}),
                          (mixed, {**{path: text.encode() for path, text in after.items()}, **others})):
        for path, content in files.items():
            (Path(target) / path).parent.mkdir(parents=True, exist_ok=True)
            (Path(target) / path).write_bytes(content)
            os.utime(Path(target) / path, (0, SAME_TIME))
    before, lost = project.targets()
    left = follow.remains(after)
    now, lost_now = Project(after, others, project.roots).targets()
    wrong = {follow.new(path): (sorted(map(follow.new, hits)), now.get(follow.new(path))) for path, hits in before.items()
             if sorted(map(follow.new, hits)) != now.get(follow.new(path))}
    return {'seed': seed, 'files': len(moves) + len(held), 'pinned': len(held),
            'share_moved': round(sum(old != new for old, new in moves.items()) / max(1, len(moves) + len(held)), 3),
            'imports': sum(map(len, before.values())), 'unresolved_before': lost, 'unresolved_after': lost_now, 'old_in_imports': len(wrong),
            'wrong': {path: [[item for item in one if item not in other][:5] for one, other in ((said, got or []), (got or [], said))] for path, (said, got) in list(wrong.items())[:20]},
            'old_in_text': len(left), 'left': left[:20], 'moves': moves}


def tells_its_folder(path):
    name = re.sub(r'[\W_]', '', path.rpartition('/')[2].rpartition('.')[0]).lower()
    return any(re.sub(r'[\W_]', '', part).lower()[:5] in name for part in path.split('/')[:-1] if len(part) > 3)


def draw(source, seed):
    """Ten source files whose name is there once and does not tell the folder."""
    texts, others = read_project(source)
    files = sorted(places(Project(texts, others), seed)[0])
    often = collections.Counter(path.rpartition('/')[2] for path in files)
    files = [path for path in files if often[path.rpartition('/')[2]] == 1 and '/' in path and not tells_its_folder(path)]
    return random.Random(seed).sample(files, min(10, len(files)))


def known(paths, answers):
    said = {answer['name']: answer['folder'].strip().removeprefix('./').strip('/') for answer in answers}
    right = sum(said.get(path.rpartition('/')[2]) == parent(path) for path in paths)
    return {'right': right, 'usable': right < 2}


def mixed_enough(said):
    """A project of which few files could move tells little about its folders."""
    return said['share_moved'] >= 0.7


def asked(key, moves):
    """Only a question whose main place and at least half of whose places have moved can show a difference."""
    moved = [moves.get(path, path) != path for path in (key['main'], *key['others'])]
    return moved[0] and 2 * sum(moved) >= len(moved)


def changed(repository, commit):
    """{path: changed lines} of the source files that a commit changed or removed; the tests are not part of the layouts."""
    lines, kinds = (subprocess.run(['git', '-C', str(repository), 'diff-tree', '-r', '--no-commit-id', '--no-renames', shape, commit], check=True,
                                   capture_output=True, text=True, encoding='utf-8').stdout.splitlines() for shape in ('--numstat', '--name-status'))
    new = {line.split('\t')[1] for line in kinds if line.startswith('A')}
    counts = {path: int(more) + int(less) for more, less, path in (line.split('\t') for line in lines) if more != '-'}
    return {path: count for path, count in counts.items() if path not in new and path.endswith(('.py', *SCRIPT)) and not TEST.search(path)}


# Names that lead elsewhere or are no file on Windows: empty, ending in a dot or blank (so `.` and `..` too), with a sign it does not allow, or a device.
NO_FILE = re.compile(r'^$|[. ]$|[\\:<>"|?*\x00-\x1f]|^(con|prn|aux|nul|conin\$|conout\$|(com|lpt)[1-9¹²³]) *(\.|$)', re.I | re.A)


def unpack(archive, folder):
    """Write the ordinary files of another project's archive below FOLDER. A link, an address that leads
    out of it and a name that is no file on Windows are refused on every system."""
    with tarfile.open(fileobj=io.BytesIO(archive)) as packed:
        for member in packed:
            if member.isdir():
                continue
            if not member.isfile() or any(NO_FILE.search(part) for part in member.name.split('/')):
                raise ValueError(f'{member.name}: only ordinary files inside the project can be unpacked')
            path = folder / member.name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(packed.extractfile(member).read())


def prepare_one(repositories, question, base, folders, seed):
    name = question['repository'].rpartition('/')[2]
    repository = next(folder for folder in (repositories / name, repositories / (name + '.git')) if folder.is_dir())
    said, wanted = changed(repository, question['commit']), {question['main'], *question['others']}
    if set(said) != wanted or said[question['main']] < max(said.values()):
        raise ValueError(f'{question["id"]}: the commit changed {said}')
    with tempfile.TemporaryDirectory() as temporary:
        source, kept, mixed = (Path(temporary) / part for part in ('source', 'one', 'two'))
        archive = subprocess.run(['git', '-C', str(repository), 'archive', question['commit'] + '^'], check=True, capture_output=True).stdout
        unpack(archive, source)
        report = mix(source, kept, mixed, seed)
        fit = asked(question, report['moves']) and mixed_enough(report)
        base.mkdir(parents=True, exist_ok=True)
        (base / (question['id'] + '.json')).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
        if fit:
            for layout, folder in zip((kept, mixed), folders):
                shutil.copytree(layout, base / question['id'] / folder)
    return {'id': question['id'], 'asked': fit, **{part: value for part, value in report.items() if part not in ('moves', 'wrong', 'left', 'seed')}}


def prepare(repositories, questions, base, folders, seed, jobs=1):
    if jobs == 1:
        return [prepare_one(repositories, question, base, folders, seed) for question in questions]
    with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
        return [done.result() for done in [pool.submit(prepare_one, repositories, question, base, folders, seed) for question in questions]]


def prompt(need):
    return ('The owner of this project asks for the following change:\n\n' + need + '\n\nFind every existing source file of this '
            'project that has to be changed for it. Do not change anything and do not list files that would be new. End your '
            'reply with one line of JSON: {"main": "the file that needs the largest part of the change", "others": ["every '
            'other file that has to be changed"]}, with paths from the root of the project.')


def reader(folder, task, model):
    """One session without personal settings, project instructions or other tools than those for finding and reading."""
    return ['claude', '-p', task['prompt'], '--model', model, '--output-format', 'stream-json', '--verbose', '--safe-mode',
            '--strict-mcp-config', '--no-session-persistence', '--tools', 'Read,Grep,Glob', '--allowedTools', 'Read', 'Grep', 'Glob']


def whole(folder, words):
    """A path a reader wrote, from the root of the drive and with one kind of slash."""
    folder, words = folder.replace('\\', '/'), words.replace('\\', '/')
    alone = words.startswith(('/', '~')) or re.match('[A-Za-z]:', words)
    return posixpath.normpath(words if alone else posixpath.join(folder, words))


STORED = re.compile(r'\A<persisted-output>\nOutput too large [^\n]*Full output saved to: ([^\n]+)')


def read_session(path, folder, moves):
    """The answer of one stored session in the places of the kept layout, and what finding it took. Every token counts once:
    what the session's first request found in the cache was put there by another session and is counted as read here."""
    back, root = {new: old for old, new in moves.items()}, whole(folder, '.')
    searches = reads = 0
    asked_by, stored = set(), set()  # the searches so far, and the files in which the host stored a long result of one
    first, last, inside, model, worked = None, {}, True, None, False
    for line in Path(path).read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get('type') == 'result':
            last = event
        if event.get('type') == 'user' and isinstance(event['message']['content'], list):
            for block in event['message']['content']:
                if block.get('type') == 'tool_result' and block.get('tool_use_id') in asked_by:
                    words = block.get('content') or ''
                    words = words if isinstance(words, str) else ''.join(part.get('text') or '' for part in words)
                    stored.update(whole(root, found).lower() for found in STORED.findall(words))
        if event.get('type') != 'assistant':
            continue
        used = event['message'].get('usage') or {}
        worked = worked or any(used.get(part) for part in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens'))
        first, model = first or used, event['message'].get('model') or model
        for block in event['message']['content']:
            if block.get('type') == 'tool_use':
                given = block['input']
                reads += block['name'] == 'Read'
                searches += block['name'] in ('Grep', 'Glob')
                named = [whole(root, given.get('file_path') or given.get('path') or '.')]
                if block['name'] == 'Glob':
                    named.append(whole(named[0], given.get('pattern') or '.'))
                inside = inside and all(under(root.lower(), words.lower() + '/') or words.lower() in stored for words in named)
                if block['name'] in ('Grep', 'Glob'):
                    asked_by.add(block.get('id'))
    usage, answer = last.get('usage') or {}, None
    for found in re.findall(r'\{[^{}]*\}', last.get('result') or ''):
        try:
            said = json.loads(found)
        except ValueError:
            continue
        answer = said if isinstance(said.get('main'), str) and said['main'].strip() and isinstance(said.get('others'), list) else answer

    def place(words):
        words = whole(root, str(words))
        words = words[len(root) + 1:] if under(root.lower(), words.lower()) else words
        return back.get(words, NOT_THERE + words if words in moves else words)
    return {'main': place(answer['main']) if answer else '', 'others': [place(words) for words in answer['others']] if answer else [],
            'tokens': sum(usage.get(part) or 0 for part in ('input_tokens', 'cache_creation_input_tokens', 'output_tokens'))
            + ((first or {}).get('cache_read_input_tokens') or 0),
            'searches': searches, 'reads': reads, 'valid': bool(answer and inside and not last.get('is_error')),
            'refused': bool(last.get('is_error')) and not worked, 'answered_by': model}


def tried(base, out, question, folder, moves):
    """Every stored try of one question in one layout, without a session that the host refused."""
    found = [read_session(path, str(base / question['id'] / folder), moves) for _, path in entry_style_trial.transcripts(out, folder, question)]
    found = [said for said in found if not said['refused']]
    return found[:next((at for at, said in enumerate(found, 1) if said['valid']), len(found))]


def moves_of(base, question):
    return json.loads((base / (question['id'] + '.json')).read_text(encoding='utf-8'))['moves']


def run(base, out, questions, folders, model, jobs):
    out = out / model
    out.mkdir(parents=True, exist_ok=True)
    stop = threading.Event()

    def ask(question, folders):
        moves, task = moves_of(base, question), {**question, 'prompt': prompt(question['need'])}
        for folder in folders:
            tries, stored = tried(base, out, question, folder, moves), len(entry_style_trial.transcripts(out, folder, question))
            while len(tries) < TRIES and not (tries and tries[-1]['valid']) and not stop.is_set():
                try:
                    print(*entry_style_trial.run_one(base / question['id'], out, folder, task, stored + 1, model, reader), flush=True)
                except subprocess.TimeoutExpired:
                    print(question['id'], folder, 'took too long', flush=True)
                stored, before, tries = stored + 1, len(tries), tried(base, out, question, folder, moves)
                if len(tries) == before:
                    stop.set()
    order = list(questions)
    random.Random(model).shuffle(order)
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        list(pool.map(ask, order, [folders[::1 if at % 2 else -1] for at in range(len(order))]))
    if stop.is_set():
        print('The host refused a session: no more were started. Run the same command again to go on.')
    return int(stop.is_set())


def collect(base, out, questions, folders, model):
    answers = []
    for question in questions:
        moves = moves_of(base, question)
        for layout, folder in zip(('kept', 'mixed'), folders):
            tries = tried(base, out / model, question, folder, moves if layout == 'mixed' else {})
            if tries:
                answers.append({'model': model, 'question': question['id'], 'layout': layout, **tries[-1], 'tries': len(tries)})
    return answers


def missed(key, answer):
    """Main place and other places apart. A place counts as named wherever in the answer it stands."""
    wanted, said = {key['main'], *key['others']}, {answer['main'], *answer['others']}
    return {'main': int(key['main'] not in said), 'others': len(set(key['others']) - said), 'extra': len(said - wanted), 'places': len(wanted)}


def against_search(plain, helped, least=20):
    """Does a help for finding places beat plain searching: at least so many percent fewer tokens and nothing more missed."""
    fewer = helped['tokens'] * 100 <= plain['tokens'] * (100 - least)
    return {'go_on': fewer and helped['main'] >= plain['main'] and helped['others_missed'] <= plain['others_missed'],
            'tokens_more_percent': round((helped['tokens'] / plain['tokens'] - 1) * 100)}


def estimate(rows):
    """What the kept folders save in percent and miss fewer in points, each with its 90 percent interval over the questions."""
    cells = collections.defaultdict(list)
    for row in rows:
        cells[row['question'], row['layout']].append(row)
    questions = sorted({question for question, _ in cells})
    alone = [question for question in questions if not all((question, layout) in cells for layout in ('kept', 'mixed'))]
    if alone:
        raise ValueError(f'read in one layout only: {", ".join(alone)}')
    mean = {key: tuple(sum(row[part] for row in found) / len(found) for part in ('tokens', 'missed', 'places')) for key, found in cells.items()}

    def both(drawn):
        kept, mixed = (tuple(map(sum, zip(*(mean[question, layout] for question in drawn)))) for layout in ('kept', 'mixed'))
        return round((1 - kept[0] / mixed[0]) * 100, POINTS), round((mixed[1] / mixed[2] - kept[1] / kept[2]) * 100, POINTS)
    chance = random.Random(97)
    tries = [both(chance.choices(questions, k=len(questions))) for _ in range(ROUNDS)]
    return {part: (value, *(sorted(tried[place] for tried in tries)[at] for at in (ROUNDS // 20, ROUNDS - ROUNDS // 20 - 1)))
            for place, (part, value) in enumerate(zip(('saving', 'fewer_missed'), both(questions)))}


def verdict(saving, low, high, fewer, fewer_low, fewer_high):
    """The first line of the table that fits."""
    if fewer < -5:
        return 'more missed'
    if (saving >= 20 and low > 0) or (fewer >= 10 and fewer_low > 0 and saving >= 0):
        return 'useful'
    return 'not useful' if high < 20 and fewer_high < 10 else 'not enough evidence'


def decide(verdicts, again):
    """What follows from the verdicts of all models, and for which of them."""
    useful = [model for model, said in verdicts.items() if said == 'useful']
    if useful:
        return 'blind test of T-98', useful
    if 'not enough evidence' in verdicts.values():
        return ('stop' if again else 'ask once more'), []
    return 'premise fails', []


def report(answers, key, again):
    if not answers:
        raise ValueError('no answers')
    models, often = {}, collections.Counter((answer['model'], answer['question'], answer['layout']) for answer in answers)
    if max(often.values()) > 1:
        raise ValueError(f'{", ".join(max(often, key=often.get))}: given twice')
    for model in sorted({answer['model'] for answer in answers}):
        mine = {(answer['question'], answer['layout']): answer for answer in answers if answer['model'] == model}
        absent = sorted({question for question in key for layout in ('kept', 'mixed') if (question, layout) not in mine})
        if absent:
            raise ValueError(f'{model} has not read {", ".join(absent)} in both layouts')
        early = sorted({question for (question, _), answer in mine.items() if not answer.get('valid', True) and answer['tries'] < TRIES})
        if early:
            raise ValueError(f'{", ".join(early)}: {model} may try again; go on with `run`')
        left_out = sorted({question for (question, _), answer in mine.items() if question not in key or not answer.get('valid', True)})
        rows, sums = [], collections.defaultdict(collections.Counter)
        for (question, layout), answer in mine.items():
            if question not in left_out:
                count = missed(key[question], answer)
                rows.append({'question': question, 'layout': layout, 'tokens': answer['tokens'], 'missed': count['main'] + count['others'], 'places': count['places']})
                sums[layout].update({**count, 'tokens': answer['tokens'], 'answers': 1, 'searches': answer.get('searches', 0),
                                     'without_a_search': int(answer.get('searches') == 0)})
        if not rows:
            raise ValueError(f'{model} has no question left')
        numbers = estimate(rows)
        models[model] = {**{layout: dict(count) for layout, count in sums.items()}, **numbers, 'left_out': left_out,
                         'sessions_again': sum(answer.get('tries', 1) - 1 for answer in mine.values()),
                         'answered_by': sorted({answer['answered_by'] for answer in mine.values() if answer.get('answered_by')}),
                         'verdict': verdict(*numbers['saving'], *numbers['fewer_missed'])}
    return {'models': models, 'decision': decide({model: said['verdict'] for model, said in models.items()}, again)}


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    shapes = {'mix': ('source', 'kept', 'mixed'), 'draw': ('source',), 'prepare': ('repositories', 'questions', 'base'),
              'run': ('base', 'out', 'questions'), 'collect': ('base', 'out', 'questions'), 'report': ('questions',)}
    for name, given in shapes.items():
        command = commands.add_parser(name)
        for place in given:
            command.add_argument(place, type=Path)
        if name in ('mix', 'draw', 'prepare'):
            command.add_argument('--seed', type=int, required=True)
        if name in ('prepare', 'run', 'collect'):
            command.add_argument('--folders', required=True, type=lambda words: words.split(','))
        if name in ('run', 'collect'):
            command.add_argument('--model', required=True)
        if name in ('prepare', 'run'):
            command.add_argument('--jobs', type=int, default=3)
        if name == 'report':
            command.add_argument('answers', type=Path, nargs='+')
            command.add_argument('--again', action='store_true')
    args = parser.parse_args(arguments)
    load = lambda path: json.loads(path.read_text(encoding='utf-8'))  # noqa: E731
    if args.command == 'mix':
        if any(folder.exists() for folder in (args.kept, args.mixed)):
            parser.error('KEPT and MIXED must not exist yet')
        said = mix(args.source, args.kept, args.mixed, args.seed)
    elif args.command == 'draw':
        said = draw(args.source, args.seed)
    elif args.command == 'run':
        return run(args.base.resolve(), args.out, load(args.questions), args.folders, args.model, args.jobs)
    elif args.command == 'prepare':
        said = prepare(args.repositories, load(args.questions), args.base, args.folders, args.seed, args.jobs)
    elif args.command == 'collect':
        said = collect(args.base.resolve(), args.out, load(args.questions), args.folders, args.model)
    else:
        said = report([answer for path in args.answers for answer in load(path)], {question['id']: question for question in load(args.questions)}, args.again)
    print(json.dumps(said, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    sys.exit(main())
