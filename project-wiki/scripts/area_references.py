"""Which references a branch newly writes from one area of the structure agreement to another that it may not use.
Python imports and the relative addresses of JavaScript and TypeScript are read; the project's code is never run."""
import ast
from collections import defaultdict
import posixpath
import re
import sys
import warnings

PYTHON = {'.py', '.pyi'}
SCRIPT = {'.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.mts', '.cts'}
SPOKEN = re.compile(r'''(?:\b(?:from|import)\s*|\b(?:import|require)\s*\(\s*)(["'])(\.[^"'\r\n]*)\1''')
WRITTEN_AS = {'.js': ('.ts', '.tsx'), '.jsx': ('.tsx',), '.mjs': ('.mts',), '.cjs': ('.cts',)}
QUOTED, PLAIN = re.compile(r'''["']([^"'\r\n]*)["']'''), re.compile(r'[^\s,=:]+')
STARTS = {'pyproject.toml': QUOTED, 'setup.py': QUOTED, 'setup.cfg': PLAIN, 'pytest.ini': PLAIN}  # how each writes a folder
HOLDS_STATEMENTS = ('body', 'orelse', 'finalbody', 'handlers', 'cases')
EXAMPLES = 3
NOT_CHECKED = '{} code file(s) of areas that say whom they may use were not checked: the language is not read here, or the file cannot be read.'


class Tree:
    """The files of one tree and what an import written in one of them names."""

    def __init__(self, files, reader, text, code):
        self.files, self.reader, self.text, self.code = files, reader, text, code
        self.python = {name for name in files if posixpath.splitext(name)[1] in PYTHON}
        self.folders, self.starts = {''}, {''}
        for name in self.python:
            while (name := posixpath.dirname(name)) and name not in self.folders:
                self.folders.add(name)
        for name in files:
            folder, own = posixpath.split(name)
            if own in STARTS:  # where the project says that its packages start, or its tests look for them
                named = {posixpath.normpath(posixpath.join(folder, said)) for said in STARTS[own].findall(text(reader.read(name)))}
                self.starts |= {folder, *(named & self.folders)}
        self.starts |= {name for name in self.folders if posixpath.basename(name) == 'src'}
        self.starts = {name for name in self.starts if not name or f'{name}/__init__.py' not in self.python}
        self.found, self.codes = {}, {}

    def module(self, start, names):
        """(how many of the names lead somewhere from a folder down, whether that is a file or a package, where), or None."""
        path, count = None, 0
        for name in names:
            below = posixpath.join(start if path is None else path, name)
            file = next((below + suffix for suffix in ('.py', '.pyi') if below + suffix in self.python), None)
            if below in self.folders and (f'{below}/__init__.py' in self.python or not file):
                path, count = below, count + 1
            elif file:
                return count + 1, True, file
            else:
                break
        return (count, f'{path}/__init__.py' in self.python, path) if count else None

    def named(self, name, names):
        """The places an absolute import may mean: where most of its names lead and a package before a mere folder; of
        those equally good the one from the nearest folder around the file, else one for each start."""
        folder = posixpath.dirname(name)
        around = [folder]
        while folder:
            folder = posixpath.dirname(folder)
            around.append(folder)
        near = [start for start in around if not start or f'{start}/__init__.py' not in self.python]
        found = [(start in near, there) for start in [*near, *sorted(self.starts - set(near))] if (there := self.module(start, names))]
        best = max((there[:2] for _, there in found), default=None)
        found = [(close, there[2]) for close, there in found if there[:2] == best]
        return [found[0][1]] if found and found[0][0] else sorted({path for _, path in found})

    def imports(self, name, text):
        """(line, what is written, the places it may mean, None) of each import of a Python file."""
        with warnings.catch_warnings():  # a warning about the project's code is not this command's to print
            warnings.simplefilter('ignore')
            left = [ast.parse(text)]
        while left:
            node = left.pop()
            for part in HOLDS_STATEMENTS:  # an import stands among statements, so expressions are not walked
                left += getattr(node, part, ())
            if isinstance(node, ast.Import):
                for alias in node.names:
                    names = alias.name.split('.')
                    if names[0] not in sys.stdlib_module_names:
                        yield node.lineno, alias.name, self.named(name, names), None
            elif isinstance(node, ast.ImportFrom):
                given = node.module.split('.') if node.module else []
                if node.level:
                    around = posixpath.dirname(name).split('/') if '/' in name else []
                    if node.level - 1 > len(around):
                        continue
                    given = around[:len(around) - node.level + 1] + given
                elif given[0] in sys.stdlib_module_names:
                    continue
                for alias in node.names:
                    written = '.' * node.level + (node.module or ''), alias.name
                    names = given + ([] if alias.name == '*' else [alias.name])
                    if node.level:
                        there = self.module('', names)
                        yield node.lineno, written, [there[2]] if there and there[0] >= len(given) else [], None
                    else:
                        yield node.lineno, written, self.named(name, names), None

    def addresses(self, name, text):
        """(line, what is written, [path], where it stands) of each relative address a script seems to import from."""
        for found in SPOKEN.finditer(text):
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), found[2]))
            if path != '..' and not path.startswith('../'):
                bare, suffix = posixpath.splitext(path)
                forms = [path, *(path + one for one in sorted(SCRIPT)), *(bare + one for one in WRITTEN_AS.get(suffix, ()))]
                line = text.count('\n', 0, found.start(2)) + 1
                yield line, found[2], [next((form for form in forms if form in self.files), path)], found.start()

    def real(self, name, start):
        """Whether what stands there in a script is code and no comment or text. Reading a script this closely is slow, so
        it is asked only of what would be listed. Whether a slash opens a regular expression is not known; either will do."""
        if name not in self.codes:
            text = self.text(self.reader.read(name))
            self.codes[name] = text, [code for code in (self.code(text, regexes) for regexes in (True, False)) if code is not None] or [text]
        text, codes = self.codes[name]
        return any(code[start] == text[start] for code in codes)

    def references(self, name):
        """[(line, what is written, the places it may mean, where it stands in a script)] of a file, or None when it cannot be read."""
        if name not in self.found:
            data = self.reader.read(name)
            try:
                read = self.imports if name in self.python else self.addresses
                self.found[name] = None if data is None else list(read(name, self.text(data)))
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                self.found[name] = None
        return self.found[name]

    def has(self, path):
        return path in self.files or path in self.folders


def answer(agreement, now, base, code_suffixes, area_of, holds, agreed_on):
    """What `check` says of the references. `agreed_on` says of an exception whether it counts, or why not."""
    areas = agreement['areas']
    by_name = {area['name']: area for area in areas}

    def ruling(area):
        """The area whose `may_use` counts for this one: itself or the nearest one around it that has any."""
        while area and 'may_use' not in area:
            area = area_of([other for other in areas if other['path'] != area['path'] and holds(other['path'], area['path'])], area['path'])
        return area

    def crossing(tree, name):
        """([(name, line, area, area used, path, what is written)], places that are not clear) for the references of a
        file no rule allows."""
        area = area_of(areas, name)
        ruled, found, unclear = ruling(area), {}, set()
        allowed = [ruled['path'], *(by_name[use]['path'] for use in ruled['may_use']['areas'] if use in by_name)]
        for line, written, paths, start in tree.references(name) or ():
            used = {other['number']: (other, path) for path in paths if (other := area_of(areas, path))}
            if len(used) > 1:
                unclear.add(line)
            for other, path in used.values() if len(used) == 1 else ():
                if not any(holds(folder, other['path']) for folder in allowed) and (start is None or tree.real(name, start)):
                    found[line, path] = name, line, area, other, path, written
        return [found[key] for key in sorted(found)], len(unclear)

    spoken = {name for name in now.files if (area := area_of(areas, name)) and ruling(area)}
    read = {name for name in spoken if posixpath.splitext(name)[1] in PYTHON | SCRIPT}
    unread = sum(posixpath.splitext(name)[1] in code_suffixes for name in spoken - read) + sum(now.references(name) is None for name in read)
    current, unclear = {}, 0
    for name in sorted(read):
        current[name], count = crossing(now, name)
        unclear += count

    def why_not(name, area, other):
        """None when an exception allows it, else why each exception that would does not count: {why: numbers}."""
        said = {}
        for made in agreement['exceptions']:
            if (made['rule'] == ruling(area)['may_use']['rule'] and holds(made['path'], name) and made['may_use'] in by_name
                    and holds(by_name[made['may_use']]['path'], other['path'])):
                why = agreed_on(made)
                if why is None:
                    return None
                said.setdefault(why, []).append(made['number'])
        return said

    refused = [(item, why) for found in current.values() for item in found if (why := why_not(item[0], item[2], item[3])) is not None]
    reasons = {(*item[:2], item[4]): why for item, why in refused}

    def of_base(name):
        area = area_of(areas, name)
        return crossing(base, name)[0] if posixpath.splitext(name)[1] in PYTHON | SCRIPT and area and ruling(area) else []

    def settle(fresh, had, key):
        """Those of `fresh` and of `had` that are left when one of `had` accounts for one of the same key."""
        by_key, kept = defaultdict(list), []
        for item in had:
            by_key[key(item)].append(item)
        for item in fresh:
            if by_key[key(item)]:
                by_key[key(item)].pop(0)
            else:
                kept.append(item)
        return kept, [item for items in by_key.values() for item in items]

    def place(item):
        return item[2]['path'], item[3]['path'], item[4]

    # What the base has already is not new: nothing in a file nobody changed, and else a reference to the same place or
    # written the same in the same file, then one that went away from another file of the same area, then one to a file
    # that is no longer there when the one used now was not there before.
    changed = {name for name in (read & base.files if refused else ())
               if now.reader.size(name) != base.reader.size(name) or now.reader.read(name) != base.reader.read(name)}
    fresh, gone = [], []
    for name in dict.fromkeys(item[0] for item, _ in refused):
        if name in changed or name not in base.files:
            left, had = settle([item for item, _ in refused if item[0] == name], of_base(name) if name in changed else [], place)
            left, had = settle(left, had, lambda item: (item[2]['path'], item[5]))
            fresh += left
    if fresh:
        for name in sorted(changed | (base.files - now.files)):
            here, had = settle(current.get(name, []), of_base(name), place)
            gone += settle(here, had, lambda item: (item[2]['path'], item[5]))[1]
        fresh, gone = settle(fresh, gone, place)
        renamed = [item for item in fresh if not base.has(item[4])]
        left, _ = settle(renamed, [item for item in gone if not now.has(item[4])], lambda item: place(item)[:2])
        fresh = [item for item in fresh if base.has(item[4])] + left
    items = {}
    for name, line, area, other, path, _ in sorted(fresh, key=lambda item: item[:2]):
        why = reasons[name, line, path]
        item, places = items.setdefault((area['number'], other['number'], repr(why)), ({
            'kind': 'reference_not_agreed', 'rule': ruling(area)['may_use']['rule'], 'area': area['name'], 'area_number': area['number'],
            'uses': other['name'], 'uses_number': other['number'], **why}, {}))
        places[name, line] = {'path': name, 'line': line}
    return {'items': [{**item, 'references': len(places), 'examples': list(places.values())[:EXAMPLES]} for item, places in items.values()],
            'already_there': len({item[:2] for item, _ in refused} - {item[:2] for item in fresh}), 'files_not_checked': unread, 'unclear': unclear,
            'areas_without_rule': sum(ruling(area) is None for area in areas), **({'note': NOT_CHECKED.format(unread)} if unread else {})}
