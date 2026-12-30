"""Which Python functions a branch wrote although another folder has the same one, and which of those that are kept apart on
purpose it changed alone. The project's code is parsed, never run."""
import ast
from collections import Counter, defaultdict
from functools import lru_cache
import posixpath
import re
import warnings

PYTHON = {'.py', '.pyi', '.pyw'}
LINE_END = re.compile(r'\r\n|\r|\n')
HOLDS_STATEMENTS = ('body', 'orelse', 'finalbody', 'handlers', 'cases')
DEFINES = re.compile(r'\bdef\s+(\w+)')
LEAST = 3  # statements in the body; shorter ones are alike by chance
EXAMPLES = 3
ASK = ('Call the one that is there, or write in kept_apart of .project-wiki/structure.json why the places are separate. After changed_alone, look '
       'whether the others need the change too.')
NOT_COMPARED = '{} added or changed code file(s) were not compared: only Python functions are, and only in files that can be parsed.'


def suffix_of(name):
    return posixpath.splitext(name)[1]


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
def node_of(text):
    return parsed('if 1:\n' + text).body[0].body[0] if text[0].isspace() else parsed(text).body[0]


@lru_cache(None)
def said(text):
    """What parameters and body say, and the number of statements in the body. Comments, layout, decorators, what the
    function is said to return and its own description are left out."""
    node = node_of(text)
    body = node.body[1:] if ast.get_docstring(node, clean=False) is not None else node.body
    count, left = 0, list(body)
    while left:
        one = left.pop()
        count += isinstance(one, ast.stmt)
        left += statements(one)
    return (type(node).__name__, ast.dump(node.args), *map(ast.dump, body)), count


def words(text):
    """Names that stand in the function, and so in the text of every file with the same one."""
    node = node_of(text)
    return {node.name, *(word for part in (node.args, *node.body) for one in ast.walk(part) for word in (getattr(one, kind, None) for kind in ('id', 'attr', 'arg')) if isinstance(word, str) and word.isascii())}


def answer(agreement, now, base, code_suffixes, holds, source_text):
    """What `check` says. `now` and `base` are each the files of a tree and what reads them."""
    (present, reader), (before, base_reader) = now, base
    texts, known = {}, {}

    def content(name, old=False):
        """The text of a Python file, '' of one that is not there."""
        if (name, old) not in texts:
            there = name in (before if old else present) and suffix_of(name) in PYTHON
            texts[name, old] = source_text((base_reader if old else reader).read(name) or b'') if there else ''
        return texts[name, old]

    def read(name, old=False):
        if (name, old) not in known:
            known[name, old] = functions(content(name, old))
        return known[name, old]

    touched = {name for name in present if suffix_of(name) in code_suffixes | PYTHON and (
        name not in before or reader.size(name) != base_reader.size(name) or reader.read(name) != base_reader.read(name))}
    not_compared = sum(suffix_of(name) not in PYTHON or read(name) is None for name in touched)
    moved = touched | (before - present)

    # Parsing every file would take seconds, so first only what may have a twin is looked for by the names in it.
    by_name = defaultdict(list)
    for name in present if any(suffix_of(name) in PYTHON for name in touched) else ():
        for function in set(DEFINES.findall(content(name))):
            by_name[function].append(name)
    looked_for = {}
    for name in touched:
        old, seen = '\n'.join(LINE_END.split(content(name, True))), Counter()
        for function, _, text in read(name) or []:
            seen[text] += 1
            if len(by_name[function]) > 1 and old.count(text) < seen[text]:
                spoken = words(text)
                if any(posixpath.dirname(other) != posixpath.dirname(name) and all(word in content(other) for word in spoken) for other in by_name[function]):
                    looked_for[function, frozenset(spoken)] = spoken

    def alike(name, old=False):
        """[(name, what it says), line] of the functions of a file that may be one of those looked for."""
        whole = content(name, old)
        wanted = {function for (function, _), spoken in looked_for.items() if all(word in whole for word in spoken)} if whole else ()
        return [((function, body), line) for function, line, text in (read(name, old) or [] if wanted else ()) if function in wanted
                for body, count in [said(text)] if count >= LEAST]

    fresh, gone = defaultdict(list), Counter()
    for name in sorted(moved) if looked_for else ():
        if read(name) is None:
            continue  # nobody knows what it holds now
        left = Counter(key for key, _ in alike(name, True))
        for key, line in alike(name):
            if left[key]:
                left[key] -= 1
            else:
                fresh[key].append((name, line))
        gone += left
    items = []
    for key, new in fresh.items():
        new = new[gone[key]:]  # as many only moved
        held = [(name, line) for name in sorted(by_name[key[0]]) for other, line in (alike(name) if new else ()) if other == key]
        new = [place for place in new if any(posixpath.dirname(other) != posixpath.dirname(place[0]) for other, _ in held)
               and not any(apart['name'] == key[0] and any(holds(path, place[0]) for path in apart['paths']) for apart in agreement['kept_apart'])]
        if new:
            shown = [*new, *(place for place in held if place not in new)][:EXAMPLES]
            items.append({'kind': 'same_function_elsewhere', 'name': key[0], 'places': len(held), 'new': len(new),
                          'examples': [{'path': name, 'line': line, **({'new': True} if (name, line) in new else {})} for name, line in shown]})
    items.sort(key=lambda item: (item['examples'][0]['path'], item['examples'][0]['line']))

    for apart in agreement['kept_apart']:
        if not apart.get('together') or not any(holds(path, name) for path in apart['paths'] for name in moved):
            continue

        def at(path, old):
            """What stands under a path of the function's name; another language goes by the whole file."""
            names = [name for name in (before if old else present) if holds(path, name)]
            if names == [path] and suffix_of(path) not in PYTHON:
                return [(base_reader if old else reader).read(path)]
            return sorted(said(text)[0] for name in names for function, _, text in read(name, old) or [] if function == apart['name'])
        states = {path: (at(path, True), at(path, False)) for path in apart['paths']}
        changed = [path for path, (was, is_now) in states.items() if was and was != is_now]
        same = [path for path, (was, is_now) in states.items() if was and was == is_now]
        if changed and same:
            items.append({'kind': 'changed_alone', 'name': apart['name'], 'number': apart['number'], 'changed': changed, 'not_changed': same})
    return {'items': items, 'files_not_compared': not_compared, **({'ask': ASK} if items else {}),
            **({'note': NOT_COMPARED.format(not_compared)} if not_compared else {})}
