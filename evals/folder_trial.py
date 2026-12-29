#!/usr/bin/env python3
"""Do the real folders of a project save an agent searching? Two layouts of one project, and the verdict on the answers.

  folder_trial.py mix SOURCE KEPT MIXED --seed N
  folder_trial.py draw SOURCE --seed N
  folder_trial.py prepare REPOSITORY QUESTIONS BASE --folders A,B --seed N
  folder_trial.py run BASE OUT QUESTIONS --folders A,B --model MODEL [--jobs N]
  folder_trial.py collect BASE OUT QUESTIONS --folders A,B --model MODEL
  folder_trial.py report ANSWERS QUESTIONS [--again]

`mix` writes the project twice. KEPT has its files where they are; in MIXED every source file that is not an entry file
has changed places at random with files of the same language and the same build range (the nearest folder above it with a
package.json, pyproject.toml or setup.py). Every folder keeps its number of files and every file its name. Imports and
the paths written in text follow the files. Neither layout has the tests, which would tell the old places, nor the
documentation and the instructions for agents, whose words about folders would be true in one layout and false in the
other. It prints the moves and what could not be followed. The code of MIXED is for reading: what looks for a file
beside itself when it runs is not repaired.

`draw` prints ten file names for the question whether a reader knows the project without tools.

`prepare` writes both layouts for every question into BASE/ID/A (kept) and BASE/ID/B (mixed) and what `mix` printed into
BASE/ID.json. QUESTIONS is a JSON list of {"id", "need", "commit", "main", "others"}: the paths of the kept layout that
the commit changed. Its readers get the project as it was before that commit. A question whose main place or most of
whose places did not move is not asked: it gets no layouts.

`run` starts one real headless Claude Code session per question and layout, with only tools for reading, and stores its
event stream in OUT. It needs the `claude` command, signed in, and spends usage on that account. The reader sees the
names of BASE, ID, A and B, so they must say nothing. A finished session is not started again.

`collect` turns the stored streams into ANSWERS, a JSON list of {"model", "question", "layout": "kept"|"mixed", "main",
"others", "tokens", "searches", "reads", "valid"}, with the paths of the kept layout.
A session that read outside its folder, was cut off or gave no answer is not valid: delete its stream and run it again.

`report` prints per model what was missed and used and the verdict of the table 怎么下结论 in
docs/wiki/plan-history/adoption-and-trials.md: more missed, useful, not useful, not enough evidence (漏得更多, 有用, 没有用, 证据不足)."""
import argparse
import ast
import collections
import concurrent.futures
import io
import json
from pathlib import Path
import posixpath
import random
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

import entry_style_trial

SCRIPT = ('.ts', '.tsx', '.js', '.jsx', '.svelte')
READS_PATHS = SCRIPT + ('.mjs', '.cjs', '.mts', '.cts', '.vue')
SKIPPED = {'.git', 'node_modules', '__pycache__', '.venv', 'dist'}
TEST = re.compile(r'(^|/)(tests?|__tests__|e2e)/|\.(test|spec|stories)\.[a-z]+$|(^|/)(test_[^/]*|conftest)\.py$')
WORDS = re.compile(r'\.(md|mdx|mdc|rst|adoc)$|(^|/)(llms[^/]*\.txt|\.cursorrules|\.github|\.claude|\.codex|\.cursor)(/|$)', re.I)
FIXED = re.compile(r'(^|/)(migrations|versions|generated|vendor)/|\.(d|gen|config)\.[a-z]+$|(^|/)\+[^/]*$'
                   r'|(^|/)(__init__|__main__|setup|index|main|page|layout|route|loading|error|global-error|not-found|template|default|middleware|instrumentation)\.[a-z]+$')
RANGE = {'package.json', 'pyproject.toml', 'setup.py'}
QUOTED = re.compile(r'''(['"`])((?:\.{1,2}(?:/[^'"`\s]*)?)|[@~$#][\w-]*/[^'"`\s]*)\1''')
IMPORTS = re.compile(r'(?:\bfrom|\bimport|\brequire)\s*\(?\s*$')
WRITTEN = re.compile(r'[\w.@+$\[\]-]+(?:/[\w.@+$\[\]-]+)+')
ROUNDS, POINTS = 10000, 6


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
        return list(found)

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
        if path in fixed or FIXED.search(path) or not importable:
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
        self.project, self.moves, self.left = project, {old: new for old, new in moves.items() if old != new}, 0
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
                self.left += 1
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
        return ''.join(done) + self.words(path, text[last:])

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
        lines, offsets = text.splitlines(keepends=True), [0]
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
                margin = '\n' + text[offsets[node.lineno - 1]:start]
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
    project = Project(texts, others)
    moves, held = places(project, seed)
    follow = Follow(project, moves)
    after = {follow.new(path): follow.text(path) for path in texts}
    for target, files in ((kept, {**{path: text.encode() for path, text in texts.items()}, **others}),
                          (mixed, {**{path: text.encode() for path, text in after.items()}, **others})):
        for path, content in files.items():
            (Path(target) / path).parent.mkdir(parents=True, exist_ok=True)
            (Path(target) / path).write_bytes(content)
    before, lost = project.targets()
    now, lost_now = Project(after, others, project.roots).targets()
    wrong = {follow.new(path): (sorted(map(follow.new, hits)), now.get(follow.new(path))) for path, hits in before.items()
             if sorted(map(follow.new, hits)) != now.get(follow.new(path))}
    return {'seed': seed, 'files': len(moves) + len(held), 'pinned': len(held),
            'share_moved': round(sum(old != new for old, new in moves.items()) / max(1, len(moves) + len(held)), 3),
            'imports': sum(map(len, before.values())), 'unresolved_before': lost, 'unresolved_after': lost_now, 'old_in_imports': len(wrong),
            'wrong': {path: [[item for item in one if item not in other][:5] for one, other in ((said, got or []), (got or [], said))] for path, (said, got) in list(wrong.items())[:20]},
            'old_in_text': follow.left, 'moves': moves}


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


def prepare(repository, questions, base, folders, seed):
    said = []
    for question in questions:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'source'
            archive = subprocess.run(['git', '-C', str(repository), 'archive', question['commit'] + '^'], check=True, capture_output=True).stdout
            with tarfile.open(fileobj=io.BytesIO(archive)) as packed:
                packed.extractall(source, filter='data')
            kept, mixed = (Path(temporary) / name for name in ('one', 'two'))
            report = mix(source, kept, mixed, seed)
            fit = asked(question, report['moves']) and mixed_enough(report)
            base.mkdir(parents=True, exist_ok=True)
            (base / (question['id'] + '.json')).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
            if fit:
                for layout, folder in zip((kept, mixed), folders):
                    shutil.copytree(layout, base / question['id'] / folder)
        said.append({'id': question['id'], 'asked': fit, **{part: report[part] for part in ('files', 'share_moved', 'unresolved_before', 'unresolved_after', 'old_in_imports', 'old_in_text')}})
    return said


def prompt(need):
    return ('The owner of this project asks for the following change:\n\n' + need + '\n\nFind every existing source file of this '
            'project that has to be changed for it. Do not change anything and do not list files that would be new. End your '
            'reply with one line of JSON: {"main": "the file that needs the largest part of the change", "others": ["every '
            'other file that has to be changed"]}, with paths from the root of the project.')


def reader(folder, task, model):
    """One session without personal settings, project instructions or other tools than those for finding and reading."""
    return ['claude', '-p', task['prompt'], '--model', model, '--output-format', 'stream-json', '--verbose', '--safe-mode',
            '--strict-mcp-config', '--no-session-persistence', '--tools', 'Read,Grep,Glob', '--allowedTools', 'Read', 'Grep', 'Glob']


def read_session(path, folder, moves):
    """The answer of one stored session in the places of the kept layout, and what finding it took. Every token counts once:
    what the session's first request found in the cache was put there by another session and is counted as read here."""
    back, folder = {new: old for old, new in moves.items()}, folder.replace('\\', '/').rstrip('/')
    searches = reads = 0
    first, last, inside = None, {}, True
    for line in Path(path).read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get('type') == 'result':
            last = event
        if event.get('type') != 'assistant':
            continue
        first = first or event['message'].get('usage') or {}
        for block in event['message']['content']:
            if block.get('type') == 'tool_use':
                given = block['input']
                reads += block['name'] == 'Read'
                searches += block['name'] in ('Grep', 'Glob')
                for words in (given.get('file_path'), given.get('path'), given.get('pattern') if block['name'] == 'Glob' else None):
                    place = posixpath.normpath(posixpath.join(folder, words.replace('\\', '/'))) if words else folder
                    inside = inside and under(folder.lower(), place.lower() + '/')
    usage, answer = last.get('usage') or {}, None
    for found in re.findall(r'\{[^{}]*\}', last.get('result') or ''):
        try:
            said = json.loads(found)
            answer = said if isinstance(said.get('main'), str) and isinstance(said.get('others'), list) else answer
        except ValueError:
            continue

    def place(words):
        words = str(words).replace('\\', '/')
        words = words[len(folder):] if under(folder.lower(), words.lower()) else words
        words = posixpath.normpath(words.lstrip('/'))
        return back.get(words, words)
    return {'main': place(answer['main']) if answer else '', 'others': [place(words) for words in answer['others']] if answer else [],
            'tokens': sum(usage.get(part) or 0 for part in ('input_tokens', 'cache_creation_input_tokens', 'output_tokens'))
            + ((first or {}).get('cache_read_input_tokens') or 0),
            'searches': searches, 'reads': reads, 'valid': bool(answer and inside and not last.get('is_error'))}


def collect(base, out, questions, folders, model):
    answers = []
    for question in questions:
        moves = json.loads((base / (question['id'] + '.json')).read_text(encoding='utf-8'))['moves']
        for layout, folder in zip(('kept', 'mixed'), folders):
            for number, path in entry_style_trial.transcripts(out, folder, question):
                said = read_session(path, str(base / question['id'] / folder), moves if layout == 'mixed' else {})
                answers.append({'model': model, 'question': question['id'], 'layout': layout, 'run': number, **said})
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
    models = {}
    for model in sorted({answer['model'] for answer in answers}):
        rows, sums = [], collections.defaultdict(collections.Counter)
        for answer in answers:
            if answer['model'] == model:
                count = missed(key[answer['question']], answer)
                rows.append({**{part: answer[part] for part in ('question', 'layout', 'tokens')}, 'missed': count['main'] + count['others'], 'places': count['places']})
                sums[answer['layout']].update({**count, 'tokens': answer['tokens'], 'answers': 1, 'searches': answer.get('searches', 0),
                                                'without_a_search': int(answer.get('searches') == 0)})
        numbers = estimate(rows)
        models[model] = {**{layout: dict(count) for layout, count in sums.items()}, **numbers, 'verdict': verdict(*numbers['saving'], *numbers['fewer_missed'])}
    return {'models': models, 'decision': decide({model: said['verdict'] for model, said in models.items()}, again)}


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    shapes = {'mix': ('source', 'kept', 'mixed'), 'draw': ('source',), 'prepare': ('repository', 'questions', 'base'),
              'run': ('base', 'out', 'questions'), 'collect': ('base', 'out', 'questions'), 'report': ('answers', 'questions')}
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
        if name == 'run':
            command.add_argument('--jobs', type=int, default=3)
        if name == 'report':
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
        tasks = [{**question, 'prompt': prompt(question['need'])} for question in load(args.questions)]
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(lambda task: entry_style_trial.run(args.base / task['id'], args.out, args.model, 1, None, args.folders, [task], command=reader), tasks))
        return 0
    elif args.command == 'prepare':
        said = prepare(args.repository, load(args.questions), args.base, args.folders, args.seed)
    elif args.command == 'collect':
        said = collect(args.base, args.out, load(args.questions), args.folders, args.model)
    else:
        answers = load(args.answers)
        if not all(answer.get('valid', True) for answer in answers):
            parser.error('ANSWERS holds sessions that are not valid: run those again')
        said = report(answers, {question['id']: question for question in load(args.questions)}, args.again)
    print(json.dumps(said, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    sys.exit(main())
