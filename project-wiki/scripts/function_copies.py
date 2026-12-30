"""Which Python functions a branch wrote although another folder has the same one, and which of those that are kept apart on
purpose it changed alone. The project's code is parsed, never run."""
import ast
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import io
import posixpath
import re
import tokenize
import unicodedata
import warnings

PYTHON = {'.py', '.pyi', '.pyw'}
LINE_END = re.compile(r'\r\n|\r|\n')
HOLDS_STATEMENTS = ('body', 'orelse', 'finalbody', 'handlers', 'cases')
DEFINES = re.compile(r'\bdef\s+([^\s(\[\\]+)')
LEAST = 3  # statements in the body; shorter ones are alike by chance
EXAMPLES = 3
ASK = ('Call the one that is there, or write in kept_apart of .project-wiki/structure.json why the places are separate. After changed_alone, look '
       'whether the others need the change too.')
NOT_COMPARED = '{} added or changed code file(s) were not compared: only Python functions are, and only in files that can be parsed.'


def suffix_of(name):
    return posixpath.splitext(name)[1]


def decoded(data, source_text):
    """The text of a Python file by the encoding it declares, if it declares one that fits."""
    try:
        return data.decode(tokenize.detect_encoding(io.BytesIO(data).readline)[0])
    except (SyntaxError, LookupError, UnicodeError):
        return source_text(data)


def parsed(content):
    with warnings.catch_warnings():  # a warning about the project's code is not this command's to print
        warnings.simplefilter('ignore')
        return ast.parse(content)


def functions(content):
    """[(name, line, text)] of every function of a Python file, at any depth; None when it cannot be parsed. The trees are
    not kept: many of them at once make Python slow."""
    try:
        left = [parsed(content)]
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    lines, found = LINE_END.split(content), []
    while left:
        node = left.pop()
        left += statements(node)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.append((node.name, node.lineno, '\n'.join(lines[node.lineno - 1:node.end_lineno])))
    return sorted(found, key=lambda one: one[1])


def statements(node):
    """Those directly in a statement; expressions, in which no function with a body can stand, are not walked."""
    return [one for part in HOLDS_STATEMENTS for one in getattr(node, part, ())]


@lru_cache(None)
def said(text):
    """What a function says, the number of statements in its body, and the names in it, which stand in the text of every file
    with the same one. Comments, layout, decorators, what it is said to return and its own description are left out.
    None when it cannot be read by itself, as one that is too deep."""
    text = text[re.match(r'[ \t\f]*', text)[0].rfind('\f') + 1:] + '\n\n'  # after a form feed the indentation counts anew; a last line may end in a backslash
    try:
        node = parsed('if 1:\n' + text).body[0].body[0] if text[0].isspace() else parsed(text).body[0]
        body = node.body[1:] if ast.get_docstring(node) is not None else node.body
        says = '\n'.join((type(node).__name__, ast.dump(node.args), *map(ast.dump, body)))
    except (SyntaxError, RecursionError, MemoryError):
        return None
    count, left = 0, list(body)
    while left:
        one = left.pop()
        count += isinstance(one, ast.stmt)
        left += statements(one)
    words = {word for part in (node.args, *body) for one in ast.walk(part) for word in (getattr(one, kind, None) for kind in ('id', 'attr', 'arg'))
             if isinstance(word, str) and word.isascii()}
    return hashlib.sha256(says.encode()).digest(), count, words


def accounted(places, files):
    """The places left when each of the files that lost one accounts for one: for that in the same file, else in a file of the
    same name, else for the first. Those that did are taken out of `files`."""
    left = list(places)
    for same in (lambda one, other: one == other, lambda one, other: posixpath.basename(one) == posixpath.basename(other), lambda one, other: True):
        for file in list(files):
            hit = next((place for place in left if same(place[0], file)), None)
            if hit:
                left.remove(hit)
                files.remove(file)
    return left


def answer(agreement, now, base, code_suffixes, holds, source_text):
    """What `check` says. `now` and `base` are each the files of a tree and what reads them."""
    (present, reader), (before, base_reader) = now, base
    texts, known = {}, {}

    def content(name, old=False):
        """The text of a Python file, '' of one that is not there."""
        if (name, old) not in texts:
            there = suffix_of(name) in PYTHON and name in (before if old else present)
            texts[name, old] = decoded((base_reader if old else reader).read(name) or b'', source_text) if there else ''
        return texts[name, old]

    def read(name, old=False):
        if (name, old) not in known:
            known[name, old] = functions(content(name, old)) if content(name, old) else []
        return known[name, old]

    def alters(name):
        return name not in present or name not in before or reader.size(name) != base_reader.size(name) or reader.read(name) != base_reader.read(name)

    touched = {name for name in present | before if suffix_of(name) in code_suffixes | PYTHON and alters(name)}
    not_compared = {name for name in touched & present if suffix_of(name) not in PYTHON or read(name) is None}
    in_python = sorted(name for name in touched if suffix_of(name) in PYTHON and read(name) is not None)
    defined = defaultdict(list)  # the files in which a function of a name seems to be defined
    for name in sorted(present) if any(name in present for name in in_python) else ():
        for function in set(DEFINES.findall(content(name))):
            defined[unicodedata.normalize('NFKC', function)].append(name)

    def written(name):
        """[(function, line, text)] a file has and its base has not, and what the base's had and it has not."""
        here, had = read(name), read(name, True)
        if had is None:  # nobody knows what it held, but what stood there word for word is not new
            old = '\n'.join(LINE_END.split(content(name, True)))
            return [one for one in here if one[2] not in old], []
        left, new = Counter((function, text) for function, _, text in had), []
        for function, line, text in here:
            if left[function, text]:
                left[function, text] -= 1
            else:
                new.append((function, line, text))
        return new, [(function, 0, text) for function, text in left.elements()]

    @lru_cache(None)
    def in_two_folders(function):
        return len({posixpath.dirname(file) for file in defined[function]}) > 1

    def compared(name, found, unread):
        """[(function, what it says), line] of those long enough to be compared; the file joins `unread` for one that is too deep."""
        kept = []
        for function, line, text in found:
            if not in_two_folders(function):
                continue
            says = said(text)
            if says is None:
                unread.add(name)
            elif says[1] >= LEAST:
                kept.append(((function, says[0]), line))
                spoken[function, says[0]] = says[2]
        return kept

    spoken, fresh, gone = {}, defaultdict(list), defaultdict(list)
    for name in in_python:
        added, went = written(name)
        new, lost = compared(name, added, not_compared), compared(name, went, set())
        left = Counter(key for key, _ in lost)
        for key, line in new:
            if left[key]:
                left[key] -= 1
            else:
                fresh[key].append((name, line))
        for key in left.elements():
            gone[key].append(name)

    @lru_cache(None)
    def places(function):
        """{what it says: [(file, line)]} of the functions of one name, of files that may hold one of the new ones."""
        wanted, found = [spoken[key] for key in fresh if key[0] == function], defaultdict(list)
        for name in defined[function]:
            if (name, False) in known or any(all(word in content(name) for word in words) for words in wanted):
                for other, line, text in read(name) or []:
                    if other == function and (says := said(text)):
                        found[says[0]].append((name, line))
        return found

    items, stood = [], {key for key in fresh if gone[key]}
    added = {key: accounted(new, gone[key]) for key, new in fresh.items()}  # those left did not only move
    for key, new in added.items():
        function, held = key[0], places(key[0])[key[1]] if new else []
        if key not in stood and len(held) == len(new):  # it stood nowhere: copies that were there may have been changed alike
            here, named = ({at(file) for file, _ in new} for at in (str, posixpath.basename))
            alike = [(lost, [file for file in lost if file in here or file not in present and posixpath.basename(file) in named])
                     for other, lost in gone.items() if other[0] == function]
            lost, files = max(alike, key=lambda one: len(one[1]), default=([], []))
            if len(files) > 1:
                for file in files:
                    lost.remove(file)
                new = accounted(new, files)
        new = [place for place in new if any(posixpath.dirname(other) != posixpath.dirname(place[0]) for other, _ in held)
               and not any(apart['name'] == function and any(holds(path, place[0]) for path in apart['paths']) for apart in agreement['kept_apart'])]
        if new:
            shown = [*new, *(place for place in held if place not in new)][:EXAMPLES]
            items.append({'kind': 'same_function_elsewhere', 'name': function, 'places': len(held), 'new': len(new),
                          'examples': [{'path': name, 'line': line, **({'new': True} if (name, line) in new else {})} for name, line in shown]})
    items.sort(key=lambda item: (item['examples'][0]['path'], item['examples'][0]['line']))

    def state(path, function, old):
        """What stands under a path: of Python the functions of that name, of a file in another language the whole; None when
        a file cannot be read."""
        files, by = (before, base_reader) if old else (present, reader)
        if path in files and suffix_of(path) not in PYTHON:
            return Counter([by.read(path)])
        found = Counter()
        for name in files:
            if holds(path, name) and function in content(name, old):
                says = [said(text) for other, _, text in read(name, old) or [] if other == function]
                if read(name, old) is None or None in says:
                    return None
                found.update(one[0] for one in says)
        return found

    for apart in agreement['kept_apart']:
        if apart.get('together'):
            changed, same = [], []
            for path in apart['paths']:
                if (was := state(path, apart['name'], True)) and (is_now := state(path, apart['name'], False)) is not None:
                    (changed if was - is_now else same).append(path)
            if changed and same:
                items.append({'kind': 'changed_alone', 'name': apart['name'], 'number': apart['number'], 'changed': changed, 'not_changed': same})
    return {'items': items, 'files_not_compared': len(not_compared), **({'ask': ASK} if items else {}),
            **({'note': NOT_COMPARED.format(len(not_compared))} if not_compared else {})}
