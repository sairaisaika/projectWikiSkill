"""The list before files are moved: old and new addresses, the lines that must change, those a person must look at, and the
local branches that touch the files. It only reads; whoever moves the files runs the project's own build and tests."""
from collections import Counter
import json
import posixpath
import re
import subprocess
from urllib.parse import unquote

PAGES = ('.md', '.markdown', '.mdx')
LINK = re.compile(r'''\]\(\s*(?:<([^<>\n]+)>|((?:[^()<>\s]|\([^()<>\s]*\))+))|^ {0,3}\[[^\]\n]+\]:[ \t]*(?:<([^<>\n]+)>|(\S+))''', re.M)
ELSEWHERE = re.compile(r'[A-Za-z][A-Za-z0-9+.-]*:|//|#')
WORD = re.compile(r'[\w@$./\\-]+')
ASSEMBLED = re.compile(r'''["']\s*[/,]\s*["']''')  # a path given name by name
LARGEST = 2 * 1024 * 1024
NOT_CHECKED = ['addresses put together while the program runs', 'users outside this repository', 'branches that are only on a remote']
NOTE = ('Nothing was moved. to_change are the lines that lead to a file by an import or a link that no longer holds; to_look_at only name an address. '
        'Afterwards run the build and the tests of the project. The format is in references/structure-agreement.md.')


def planned(raw, structure):
    """The plan as it was written, with every path in one writing."""
    found = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=structure['once'])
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
            raise ValueError(f'No file of the project is at {old}')
        spread_out.update({name: moves[old] + name[len(old):] for name in held})
    return dict(sorted(spread_out.items()))


class Moved:
    """Where each file and folder of the project will be."""

    def __init__(self, files, moves):
        self.moves, held, together = moves, Counter(), {}
        for name in files:
            new, folder = moves.get(name), name
            while folder := posixpath.dirname(folder):
                held[folder] += 1
                rest = name[len(folder):]
                if new and new.endswith(rest):
                    together.setdefault(folder, Counter())[new[:-len(rest)]] += 1
        self.folders = {folder: new for folder, found in together.items() for new, count in found.items() if count == held[folder] and new != folder}

    def new(self, path):
        """The new address of a file or of a folder all of which moves; None when it stays."""
        if path in self.moves or path in self.folders:
            return self.moves.get(path) or self.folders[path]
        starts = [self.moves[start] for one in ('__init__.py', '__init__.pyi') if (start := posixpath.join(path, one)) in self.moves]
        return posixpath.dirname(starts[0]) if starts else None  # a package is where its first file is

    def parts(self, name, path):
        """Whether the way from a file to a path is another one afterwards."""
        def way(source, target):
            return posixpath.relpath(target or '.', posixpath.dirname(source) or '.')
        return way(name, path) != way(self.new(name) or name, self.new(path) or path)


def links(name, text):
    """(line, what is written, the path it leads to) of each local link of a page."""
    for found in LINK.finditer(text):
        said = next(filter(None, found.groups()))
        if not ELSEWHERE.match(said):
            path = unquote(re.split('[?#]', said)[0])
            path = posixpath.normpath(path.lstrip('/') if path.startswith('/') else posixpath.join(posixpath.dirname(name), path))
            yield text.count('\n', 0, found.start()) + 1, said, path


def tails(path):
    """The path and its ends of two names or more."""
    names = path.split('/')
    return ['/'.join(names[start:]) for start in range(max(1, len(names) - 1))]


def spoken(moved, files, folders, script):
    """{an address as a text may write it: the file or folder it means}. The end of an address counts when nothing that
    stays has the same; one name alone is no address, but with its ending, or as a folder with something behind it."""
    said, staying = {}, {tail for path in (*files, *folders) if not moved.new(path) for tail in tails(path)[1:]}
    for path in (*moved.moves, *(folder for folder in moved.folders if posixpath.dirname(folder) not in moved.folders)):
        ending = posixpath.splitext(path)[1] if path in moved.moves else ''
        for tail in tails(path):
            short = tail[:len(tail) - len(ending)]
            if tail != path and tail in staying:
                continue
            forms = [tail if ending else tail + '/']
            if '/' in tail:
                forms = [tail, short, *(short + one for one in ('.js', '.jsx', '.mjs', '.cjs') if ending in script)]
                if ending in ('.py', '.pyi', '.pyw', ''):
                    forms.append(short.removesuffix('/__init__').replace('/', '.') if short.count('/') > 1 else short.replace('/', '.'))
            for form in forms:
                said.setdefault(form, path)
    return said


def named(line, name, said, moved, names):
    """(what is written, the file or folder it means) of each word of a line that is an old address."""
    as_one = ASSEMBLED.sub('/', line)
    for found in (*WORD.finditer(line), *(WORD.finditer(as_one) if as_one != line else ())):
        word = re.sub(r'[/\\]+', '/', found[0]).rstrip('.')
        parts = word.split('/')
        if names.isdisjoint(parts if len(parts) > 1 else [word, *word.split('.')]):
            continue
        if len(parts) == 1:
            dotted = word.split('.')
            hit = said.get(word) or next((said[one] for end in range(len(dotted), 1, -1) if (one := '.'.join(dotted[:end])) in said), None)
        else:
            inside = [part for part in parts if part not in ('', '.', '..')]
            hit = next((said[one] for start in range(len(inside)) for end in range(len(inside), start, -1) if (one := '/'.join(inside[start:end])) in said), None)
            if not hit and inside and parts[0] and parts[-1] != inside[0]:
                hit = said.get(inside[0] + '/')
        if not hit and ('/' in word or posixpath.splitext(word)[1]):
            near = posixpath.normpath(posixpath.join(posixpath.dirname(name), word))  # as counted from the folder of the file
            hit = near if moved.new(near) and moved.parts(name, near) else None
        if hit:
            yield found[0], hit


def branches(git, target, moves):
    """The local branches not merged into the target that change a file of the list."""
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
            code, said = git('diff', '--name-only', '--no-renames', '--no-ext-diff', '-z', f'{commit.strip()}...{name}')
            short = name.removeprefix('refs/heads/')
            if code:
                unread.append(short)
            elif files := sorted(set(said.split('\0')) & set(moves)):
                unmerged.append({'branch': short, 'files': files})
    except (OSError, subprocess.SubprocessError):
        return {'status': 'not_checked', 'why': 'Git gave no answer'}
    return {'status': 'checked', 'target': target, 'unmerged': unmerged, **({'not_compared': unread} if unread else {}),
            'note': 'Only the branches of this repository on this computer were looked at.'}


def answer(raw, structure, agreement, files, tree, script, git, target):
    """What `moves` says. `files` are all files of the project, `tree` reads those `check` looks at."""
    plan, gain, old_addresses = planned(raw, structure)
    moves = spread(plan, files, structure['holds'])
    if not gain:
        return {'problems': [{'kind': 'gain_missing'}], 'note': 'No list without gain: what can be held to once the files lie apart, such as '
                'who may use them, how they are built or run, how long they live or who keeps them.'}
    moved, problems = Moved(files, moves), []
    taken = Counter(moves.values())
    problems += [{'kind': 'address_taken', 'path': new} for new in sorted(taken) if taken[new] > 1 or new in files and new not in moves]
    if not old_addresses:
        for name in moves:
            area = structure['area_of'](agreement['areas'], name)
            if area and area.get('public'):
                problems.append({'kind': 'old_address_not_said', 'path': name, 'area': area['name']})
    change, look, understood, counted, unread = [], [], set(), set(), 0
    leading, mentions = Counter(), Counter()
    first = {posixpath.dirname(name): name for name in moves if posixpath.basename(name) in ('__init__.py', '__init__.pyi')}

    def lead(name, line, written, path, relative, sure):
        """Put one line where it belongs."""
        new = moved.new(path)
        if not new and not (relative and moved.new(name)):
            return
        understood.add((name, line))
        if (name, line, path) in counted:  # one line may take several names from one file
            return
        counted.add((name, line, path))
        if new and sure:
            leading[first.get(path, path)] += 1
        if moved.parts(name, path) if relative else new:
            (change if sure else look).append({'path': name, 'line': line, 'written': written, 'leads_to': path})
            if not sure:
                mentions[path] += 1

    texts = {}
    for name in sorted(files):
        size = tree.reader.size(name)
        data = tree.reader.read(name) if size is not None and size <= LARGEST else None
        if data is None:
            unread += 1
        elif b'\0' not in data[:1000]:
            texts[name] = tree.text(data)
    for name in sorted(texts):
        ending = posixpath.splitext(name)[1].lower()
        if ending in PAGES:
            for line, written, path in links(name, texts[name]):
                if tree.has(path):
                    lead(name, line, written, path, not written.startswith('/'), True)
        if name not in tree.python and ending not in script:
            continue
        found = tree.references(name)
        unread += found is None
        for line, written, paths, at in found or ():
            relative = at is not None or isinstance(written, tuple) and written[0].startswith('.')
            if any(moved.new(path) for path in paths) or relative and moved.new(name):
                sure = len(paths) == 1 and tree.real(name, at) is True
                said = written if isinstance(written, str) else f'from {written[0]} import {written[1]}'
                for path in paths:
                    lead(name, line, said, path, relative, sure)
    said = spoken(moved, files, tree.above(files) - {''}, script)
    names = {posixpath.basename(path) for path in (*moves, *moved.folders)}  # a word with none of these names is no address
    names |= {address.rstrip('/').rpartition('/')[2] if '/' in address else address.rpartition('.')[2] for address in said}
    for name, content in texts.items():
        for number, line in enumerate(re.split(r'\r\n|\r|\n', content), 1):
            if (name, number) not in understood:
                hits = {path: word for word, path in named(line, name, said, moved, names)}
                look += [{'path': name, 'line': number, 'written': word, 'leads_to': path} for path, word in hits.items()]
                mentions.update(list(hits))
    look.sort(key=lambda one: (one['path'], one['line']))
    change.sort(key=lambda one: (one['path'], one['line']))
    return {'gain': gain, **({'old_addresses': old_addresses} if old_addresses else {}), 'problems': problems,
            'moves': [{'from': old, 'to': new, 'references': leading[old], 'mentions': mentions[old]} for old, new in moves.items()],
            'folders': [{'from': old, 'to': new, 'references': leading[old], 'mentions': mentions[old]} for old, new in sorted(moved.folders.items())
                        if leading[old] or mentions[old]],
            'to_change': change, 'to_look_at': look, 'files_not_read': unread, 'branches': branches(git, target, moves),
            'not_checked': NOT_CHECKED, 'note': NOTE}
