"""Which references a branch newly writes from one area of the structure agreement to another that it may not use.
Python imports and the relative addresses of JavaScript and TypeScript are read; the project's code is never run."""
import ast
from bisect import bisect_right
from collections import defaultdict
import posixpath
import re
import sys
import warnings

PYTHON = {'.py', '.pyi', '.pyw'}
SCRIPT = ('.ts', '.tsx', '.js', '.jsx', '.mts', '.cts', '.mjs', '.cjs')
NEVER_READ = {'.pyx', '.ipynb'}
# Every place where a script may say an address; whether it does is asked by `Tree.real`. Only the word is taken, so
# that a wrong match takes nothing from the next one. Each comment can end in one place only, or a row of them takes minutes.
GAP = r'(?:\s|/\*(?:[^*]|\*(?!/))*\*/|//[^\r\n]*(?![^\r\n]))*'
SPOKEN = re.compile(rf'''(?:(from)|import|(require))\b(?={GAP}
    ((?(1)(?!)|\({GAP})|(?(2)(?!)))(["'`])(\.(?:(?!\4)[^\r\n])*)\4)'''.replace('\n    ', ''))
NO_WORD_BEFORE = re.compile(r'(?:^|[^\w$.#]|\.\.\.|\bmodule\.)\Z')
STATEMENT = re.compile(r'\b(?:import|export)\b([\w$\s,{}*]*)')
LINE_END = re.compile(r'\r\n|\r|\n')
WRITTEN_AS = {'.js': ('.ts', '.tsx'), '.jsx': ('.tsx',), '.mjs': ('.mts',), '.cjs': ('.cts',)}
STARTS = {'pyproject.toml', 'setup.py', 'setup.cfg', 'pytest.ini'}
# What such a file says of the folders its packages start from.
STARTS_FROM = re.compile(r'''(?:(?<![\w-])(?:where|pythonpath|package[_-]dir|from|dev-mode-dirs)["']?|"")\s*[=:]\s*
    (\[[^\]]*\]|\{[^}]*\}|"[^"\r\n]*"|'[^'\r\n]*'|[^\r\n]*(?:\r?\n[ \t]+[^\r\n]*)*)|find(?:_namespace)?_packages\(\s*(["'][^"'\r\n]*)'''
                         .replace('\n    ', ''))
SAID = re.compile(r'''[^\s,=:"'\[\]{}()]+''')
HOLDS_STATEMENTS = ('body', 'orelse', 'finalbody', 'handlers', 'cases')
EXAMPLES = 3
NOT_CHECKED = '{} code file(s) of areas that say whom they may use were not checked: the language is not read here, or the file cannot be read.'


def suffix_of(name):
    return posixpath.splitext(name)[1]


class Tree:
    """The files of one tree and what an import written in one of them names."""

    def __init__(self, files, reader, text, code):
        self.files, self.reader, self.text, self.code = files, reader, text, code
        self.python = {name for name in files if suffix_of(name) in PYTHON}
        self.packages = {posixpath.dirname(name) for name in self.python if posixpath.basename(name) in ('__init__.py', '__init__.pyi')}
        self.inside = defaultdict(set)  # the first name of an import: the folders in which something of that name lies
        for name in self.python:
            self.inside[posixpath.splitext(posixpath.basename(name))[0]].add(posixpath.dirname(name))
        python = self.above(self.python)
        for name in python - {''}:
            self.inside[posixpath.basename(name)].add(posixpath.dirname(name))
        self.folders, self.starts = self.above(files), {name for name in python if posixpath.basename(name) == 'src'}
        self.settings, self.told = STARTS, []  # (setting, where in its text, what is written, the folder it means)
        for name in files:
            folder, own = posixpath.split(name)
            if own in STARTS:  # the project says where its packages start, or where its tests look for them
                said = text(reader.read(name) or b'')
                self.told += [(name, one.start(), one[0], '' if (start := posixpath.normpath(posixpath.join(folder, one[0]))) == '.' else start)
                              for found in STARTS_FROM.finditer(said) for part in (1, 2) if found[part] for one in SAID.finditer(said, *found.span(part))]
                self.starts.add(folder)
        self.starts |= {start for *_, start in self.told}
        self.found, self.codes, self.meant = {}, {}, {}

    @staticmethod
    def above(names):
        """Every folder that holds one of the names, at any depth, the root among them."""
        folders = {''}
        for name in names:
            while (name := posixpath.dirname(name)) not in folders:
                folders.add(name)
        return folders

    def find(self, start, names, module=1):
        """(how many of the names lead somewhere from a folder down, whether a file or a package is reached, where). A file
        reached before the names of the `module` end is not meant, as nothing lies below a file."""
        path, count, sure = start, 0, False
        for name in names:
            below = posixpath.join(path, name)
            file = next((below + suffix for suffix in ('.py', '.pyi', '.pyw') if below + suffix in self.python), None)
            if below in self.packages:
                sure = True
            elif file:
                return (count + 1, True, file) if count + 1 >= module else (0, False, start)
            elif posixpath.dirname(below) not in self.inside.get(name, ()):
                break
            path, count = below, count + 1
        return count, sure, path

    def named(self, name, given, more=(), whole=0):
        """The places an absolute import may mean. `given` leads to a module and `more` is a name taken from it, which
        need not be a file; `whole` is how many of the names must lead somewhere."""
        if given[0] not in self.inside:
            return []
        itself = name if posixpath.splitext(posixpath.basename(name))[0] in (*given, *more) else None
        key = posixpath.dirname(name), itself, tuple(given), tuple(more), whole
        if key not in self.meant:  # the files of one folder often import the same
            self.meant[key] = self.places(*key)
        return self.meant[key]

    def places(self, own, itself, given, more, whole):
        """As in Python a package or a file goes before folders without `__init__.py`, and of these only what leads to a
        file or a package counts, as an installed package may have the same name."""
        around = [own]
        while around[-1]:
            around.append(posixpath.dirname(around[-1]))
        beside = {start for start in around if start not in self.packages}
        looked_in = [start for start in self.inside[given[0]] if start in self.starts or start in beside or start in (own, '')]
        led = {start: self.find(start, [*given, *more], len(given)) for start in looked_in}
        hits = {start: hit for start, hit in led.items() if hit[1] and hit[2] != itself and hit[0] >= whole}
        found = {start: hit for start, hit in hits.items() if hit[0] >= len(given)}
        if not found and any(hit[2] == itself and hit[0] >= len(given) for hit in led.values()):
            return []
        if hits and not found:  # the module is nowhere, so a folder of its name around the file may be meant as well
            found = {**hits, **{start: hit for start, hit in led.items() if start in around and hit[0] and hit[2] != itself}}
            return sorted({path for _, _, path in found.values()}) if found != hits else self.nearest(hits, given, own, around, beside)
        return self.nearest(found, given, own, around, beside)

    def nearest(self, found, given, own, around, beside):
        """Of the places found by the folder looked in, those that go before the others."""
        first = {start: self.find(start, given[:1])[1] for start in found}
        firm, loose = ([start for start in found if first[start] is sure] for sure in (True, False))

        def project(starts):  # the project around the file
            return [start for start in around if start in self.starts and start in starts][:1]
        best = project(firm or loose)
        best = best + [start for start in (firm or loose) if start == own and own in beside] if best else [*(firm or loose), *(project(loose) if firm else ())]
        return sorted({found[start][2] for start in best})

    def beside(self, name, up, given, more):
        """The places a relative import may mean. The folder it starts from is certain, so what is missing there, such as
        a file made by a build, still leads as far as its names do."""
        folder = posixpath.dirname(name)
        parts = folder.split('/') if folder else []
        if up - 1 > len(parts):
            return []
        start = '/'.join(parts[:len(parts) - up + 1])
        count, _, path = self.find(start, [*given, *more])
        if start not in self.packages and count < len(given or more):  # a package without `__init__.py` may lie in several folders
            while folder and folder not in self.starts:
                folder = posixpath.dirname(folder)
            inner = posixpath.relpath(start or '.', folder or '.')
            names = [*inner.split('/'), *given]
            if inner != '.' and (places := self.named(name, names, more, len(names) + (0 if given else len(more)))):
                return places
        return [path] if count or not given else []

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
                    given = alias.name.split('.')
                    yield node.lineno, alias.name, [] if given[0] in sys.stdlib_module_names else self.named(name, given), None
            elif isinstance(node, ast.ImportFrom):
                given = node.module.split('.') if node.module else []
                for alias in node.names:
                    more = [] if alias.name == '*' else [alias.name]
                    if node.level:
                        places = self.beside(name, node.level, given, more)
                    else:
                        places = [] if given[0] in sys.stdlib_module_names else self.named(name, given, more)
                    yield node.lineno, ('.' * node.level + (node.module or ''), alias.name), places, None

    def address(self, folder, said):
        """The file a relative address of a script leads to, the folder when nothing in it answers for it, the address
        itself when nothing is there, and None outside the project."""
        path = posixpath.normpath(posixpath.join(folder, said))
        if path == '..' or path.startswith('../'):
            return None
        if posixpath.basename(said) not in ('', '.', '..'):
            bare, suffix = posixpath.splitext(path)
            for form in (path, *(path + one for one in (*SCRIPT, '.d.ts')), *(bare + one for one in WRITTEN_AS.get(suffix, ()))):
                if form in self.files:
                    return form
        path = '' if path == '.' else path
        return next((form for one in (*SCRIPT, '.d.ts') if (form := posixpath.join(path, 'index' + one)) in self.files), path)

    def addresses(self, name, text):
        """(line, what is written, [path], where it stands) of each relative address a script seems to import from."""
        folder, ends = posixpath.dirname(name), None
        for found in SPOKEN.finditer(text):
            said = found[5]
            if found[4] == '`' and '${' in said or not NO_WORD_BEFORE.search(text[max(0, found.start() - 8):found.start()]):
                continue
            path = self.address(folder, said)
            if '?' in said and path not in self.files:  # what follows it is said to a bundler
                path = self.address(folder, said.partition('?')[0])
            if path:
                ends = ends or [0, *(end.end() for end in LINE_END.finditer(text))]
                yield bisect_right(ends, found.start(5)), said, [path], found

    def real(self, name, found):
        """Whether what stands there in a script is code: True, False for a comment or text, None when that is not known.
        Reading a script this closely is slow, so it is asked only where the answer counts. Whether a slash opens a
        regular expression is not known; either will do."""
        if found is None:
            return True
        if name not in self.codes:
            text = self.text(self.reader.read(name))
            codes = [code for code in (self.code(text, regexes) for regexes in (True, False)) if code is not None]
            self.codes[name] = text, [(code, [part.span(1) for part in STATEMENT.finditer(code)]) for code in codes]
        text, codes = self.codes[name]
        start = found.start()
        if not codes:
            return True
        for code, statements in codes:
            if code[start] == text[start]:
                before = bisect_right(statements, (start,)) - 1
                if not found[1] or before >= 0 and statements[before][1] >= start:
                    return True
        # Text between the tags of JSX is read as code, so that a quote in it can hide what follows.
        line = text[max(text.rfind('\n', 0, start), text.rfind('\r', 0, start)) + 1:start].lstrip()
        return None if found[3] and '</' in text and not line.startswith(('//', '*', '/*')) else False

    def references(self, name):
        """[(line, what is written, the places it may mean, where it stands in a script)] of a file, or None when it cannot be read."""
        if name not in self.found:
            data = self.reader.read(name)
            try:
                read = self.imports if name in self.python else self.addresses
                self.found[name] = None if data is None or b'\0' in data[:1000] else sorted(read(name, self.text(data)), key=lambda one: one[0])
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                self.found[name] = None
        return self.found[name]

    def lines(self, name):
        return [line.strip() for line in LINE_END.split(self.text(self.reader.read(name) or b''))]

    def has(self, path):
        return path in self.files or path in self.folders


def settle(fresh, had, key):
    """Those of `fresh` and of `had` that are left when one of `had` accounts for one of the same key; None is no key."""
    by_key, kept = defaultdict(list), []
    for item in had:
        by_key[key(item)].append(item)
    for item in fresh:
        if (said := key(item)) is not None and by_key.get(said):
            by_key[said].pop(0)
        else:
            kept.append(item)
    return kept, [item for items in by_key.values() for item in items]


def answer(agreement, earlier, trees, code_suffixes, area_of, holds, agreed_on):
    """What `check` says of the references. `earlier` gives the areas of the base tree's own agreement, `trees` the two
    trees, and `agreed_on` says of an exception whether it counts, or why not."""
    areas = agreement['areas']
    by_name, rulings, homes = {area['name']: area for area in areas}, {}, {}

    def home(path):
        if path not in homes:
            homes[path] = area_of(areas, path)
        return homes[path]

    def ruling(area):
        """The area whose `may_use` counts for this one: itself or the nearest one around it that has any."""
        if area['number'] not in rulings:
            found = area
            while found and 'may_use' not in found:
                found = area_of([other for other in areas if other['path'] != found['path'] and holds(other['path'], found['path'])], found['path'])
            rulings[area['number']] = found
        return rulings[area['number']]

    without = sum(ruling(area) is None for area in areas)
    if without == len(areas):
        return {'items': [], 'already_there': 0, 'files_not_checked': 0, 'unclear': 0, 'areas_without_rule': without}
    now, base = trees()

    def led_to(home_of, paths):
        """{number: (area, the first place in it)} of the places a line may mean; what lies in no area stands under None."""
        return {area and area['number']: (area, path) for path in reversed(paths) for area in (home_of(path),)}

    def may_use(area, other):
        ruled = ruling(area)
        return any(holds(folder['path'], other['path']) for folder in (ruled, *(by_name[use] for use in ruled['may_use']['areas'] if use in by_name)))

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

    spoken = {name for name in now.files if (area := home(name)) and ruling(area)}
    read = {name for name in spoken if suffix_of(name) in PYTHON or suffix_of(name) in SCRIPT}
    unread = sum(suffix_of(name) in code_suffixes | NEVER_READ for name in spoken - read) + sum(now.references(name) is None for name in read)
    refused, unclear = defaultdict(dict), set()  # by file: (line, what is written, place): (area, area used, why no exception counts)
    for name in read:
        area = home(name)
        for line, written, paths, found in now.references(name) or ():
            used = led_to(home, paths)
            if all(other is None or may_use(area, other) for other, _ in used.values()):
                continue
            real = now.real(name, found)
            if real is None or real and len(used) > 1:
                unclear.add((name, line))
            elif real:
                (other, path), = used.values()
                if (why := why_not(name, area, other)) is not None:
                    refused[name][line, written, path] = area, other, why

    def place(tree, paths):
        """The one place of the area a line leads to, None when it may lead to several areas or out of all of them."""
        led = list(led_to(home if tree is now else home_before, paths).values())
        return led[0][1] if len(led) == 1 and led[0][0] else None

    def written_in(tree, name):
        return [(line, written, place(tree, paths)) for line, written, paths, found in tree.references(name) or () if tree.real(name, found) is not False]

    def compared(name):
        """What of the references of a file is new beside the same file of the base, and what of the base's is gone."""
        if name in now.files and now.references(name) is None:
            return [], []  # nobody knows what it refers to now
        here = written_in(now, name) if name in now.files else []
        if name in base.files and base.references(name) is None:
            old = set(base.lines(name))
            lines = now.lines(name) if here else []
            return [item for item in here if lines[item[0] - 1] not in old], []
        left, had = settle(here, written_in(base, name) if name in base.files else [], lambda item: item[1])
        return settle(left, had, lambda item: item[2])

    def home_before(path):
        """The area of a path of the base tree: when its area has another folder now, the one of the same name."""
        was = area_of(earlier, path)
        still = by_name.get(was['name']) if was else None
        return still if still and still['path'] != was['path'] else home(path)

    changed = {name for name in now.files & base.files if (suffix_of(name) in PYTHON or suffix_of(name) in SCRIPT) and (
        now.reader.size(name) != base.reader.size(name) or now.reader.read(name) != base.reader.read(name))} if refused else set()
    fresh = [(name, *item) for name in sorted(refused) if name in changed or name not in base.files for item in compared(name)[0] if item in refused[name]]
    if fresh:
        mine, gone = {home(name)['name'] for name, *_ in fresh}, []
        for name in sorted(changed | (base.files - now.files)):
            if (suffix_of(name) in PYTHON or suffix_of(name) in SCRIPT) and (area := home_before(name)) and area['name'] in mine:
                gone += [(area['name'], home_before(path)['name'], path) for _, _, path in compared(name)[1] if path and home_before(path)]

        def led(item):
            return item if len(item) == 3 else (home(item[0])['name'], home(item[3])['name'], item[3])
        # One that went away from another file of the same area accounts for one to the same place, and then one to a
        # place that is gone accounts for one to a place in the same area that was not there before.
        fresh, gone = settle(fresh, gone, lambda item: (led(item)[0], led(item)[2]))
        fresh, _ = settle(fresh, gone, lambda item: led(item)[:2] if not (base if len(item) == 4 else now).has(led(item)[2]) else None)
    items, new = {}, {item[:2] for item in fresh}
    for name, line, written, path in fresh:
        area, other, why = refused[name][line, written, path]
        item, places = items.setdefault((area['number'], other['number'], repr(why)), ({
            'kind': 'reference_not_agreed', 'rule': ruling(area)['may_use']['rule'], 'area': area['name'], 'area_number': area['number'],
            'uses': other['name'], 'uses_number': other['number'], **why}, {}))
        places[name, line] = {'path': name, 'line': line}
    return {'items': [{**item, 'references': len(places), 'examples': list(places.values())[:EXAMPLES]} for item, places in items.values()],
            'already_there': len({(name, item[0]) for name, found in refused.items() for item in found} - new), 'files_not_checked': unread,
            'unclear': len(unclear), 'areas_without_rule': without, **({'note': NOT_CHECKED.format(unread)} if unread else {})}
