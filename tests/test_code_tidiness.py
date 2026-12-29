"""This repository's own Python: names that no scope defines and imports nothing uses.

Read with the standard library, so the check needs no tool. A name counts as defined when any statement of its
scope gives it a value, whether or not that statement runs first. Names inside strings and the type parameters of
Python 3.12 are not read, an import tried under `except ImportError` counts as unused when nothing reads it, unused
local variables are not judged. A file that names `__all__` other than once, as a list of names written out, is
listed: which of its top-level imports it exports cannot be read."""
import ast
import builtins
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIVEN = set(dir(builtins)) | {'__file__', '__name__', '__doc__', '__spec__', '__package__', '__loader__',
                             '__builtins__', '__annotations__', '__cached__'}


FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


class Scope:
    """The names one module, function, class or comprehension gives a meaning, reads and imports."""

    def __init__(self, node, parent=None):
        self.node, self.parent = node, parent
        self.bound, self.shared, self.outer, self.reads, self.imports = set(), set(), set(), {}, []

    def owner(self, name):
        """The scope a name read here belongs to, or None where only the built-in names are left."""
        scope = self
        while scope.parent:
            # Python gives these names itself: two to the body of a class, one to the functions inside it
            if isinstance(scope.node, ast.ClassDef) and name in (('__module__', '__qualname__') if scope is self else ('__class__',)):
                return scope
            if scope is self or not isinstance(scope.node, ast.ClassDef):  # a method does not see the names of its class
                if name in scope.shared:
                    break
                if name in scope.bound and name not in scope.outer:
                    return scope
            scope = scope.parent
        while scope.parent:
            scope = scope.parent
        return scope if name in scope.bound else None


def scopes(tree):
    """Every scope of a file, the module first."""
    found = [Scope(tree)]

    def bind(name, scope):
        if name:
            scope.bound.add(name)

    def visit(node, scope):
        if isinstance(node, (*FUNCTIONS, ast.ClassDef)):
            bind(getattr(node, 'name', None), scope)
            given = node.args if isinstance(node, FUNCTIONS) else None
            for part in [*getattr(node, 'decorator_list', []), getattr(node, 'returns', None), *getattr(node, 'bases', []),
                         *getattr(node, 'keywords', []), given]:
                if part:
                    visit(part, scope)
            own = Scope(node, scope)
            found.append(own)
            if given:
                own.bound |= {part.arg for part in [*given.posonlyargs, *given.args, *given.kwonlyargs, given.vararg, given.kwarg] if part}
            for part in node.body if isinstance(node.body, list) else [node.body]:
                visit(part, own)
        elif isinstance(node, COMPREHENSIONS):
            visit(node.generators[0].iter, scope)
            own = Scope(node, scope)
            found.append(own)
            for number, part in enumerate(node.generators):
                for child in [part.target, *part.ifs, *([part.iter] if number else [])]:
                    visit(child, own)
            for part in (node.key, node.value) if isinstance(node, ast.DictComp) else (node.elt,):
                visit(part, own)
        elif isinstance(node, ast.Name):
            while isinstance(node.ctx, ast.Store) and isinstance(scope.node, COMPREHENSIONS) and node in walrus:
                scope = scope.parent
            if isinstance(node.ctx, ast.Store):
                bind(node.id, scope)
            else:
                scope.reads.setdefault(node.id, node.lineno)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            if getattr(node, 'module', '') != '__future__':
                for alias in node.names:
                    name = alias.asname or alias.name.split('.')[0]
                    bind(name, scope)
                    scope.imports.append((node.lineno, name))
        elif isinstance(node, ast.Global):
            scope.shared.update(node.names)
        elif isinstance(node, ast.Nonlocal):
            scope.outer.update(node.names)
        elif isinstance(node, ast.AnnAssign) and node.value is None:
            visit(node.annotation, scope)  # a type without a value gives the name no meaning
            if not isinstance(node.target, ast.Name):
                visit(node.target, scope)
        else:
            if isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
                bind(node.name, scope)
            elif isinstance(node, ast.MatchMapping):
                bind(node.rest, scope)
            for child in ast.iter_child_nodes(node):
                visit(child, scope)

    walrus = {node.target for node in ast.walk(tree) if isinstance(node, ast.NamedExpr)}
    for node in tree.body:
        visit(node, found[0])
    for scope in found:  # what a function assigns under `global` is a name of the module
        found[0].bound |= scope.shared & scope.bound
    return found


def exports(tree):
    """The names a file's `__all__` holds, and the line to list where they cannot be read: it is read only where the file
    names it once, as a list or tuple of strings written out at the top level."""
    lines = [node.lineno for node in ast.walk(tree)
             if '__all__' == next((found.split('.')[0] for field in ('asname', 'name', 'id', 'rest')
                                   if isinstance(found := getattr(node, field, None), str)), None)]
    for node in tree.body if len(lines) == 1 else ():
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if [getattr(target, 'id', None) for target in targets] == ['__all__'] and isinstance(node.value, (ast.List, ast.Tuple)):
            names = [getattr(part, 'value', None) for part in node.value.elts]
            if all(isinstance(found, str) for found in names):
                return set(names), None
    return set(), min(lines, default=None)


def untidy_names(source, name):
    """Undefined global names, unused imports and an `__all__` that cannot be read of one file, in the order of their lines."""
    tree = ast.parse(source)
    read = scopes(tree)
    module, used, missing = read[0], set(), {}
    for scope in read:
        for found, line in scope.reads.items():
            owner = scope.owner(found)
            used.add((owner, found))
            if owner is None and found not in GIVEN:
                missing[found] = min(line, missing.get(found, line))
    problems = [(line, f'{name}: {found} is not defined') for found, line in missing.items()]
    exported, unread = exports(tree)
    if unread:
        problems.append((unread, f'{name}:{unread}: its exports cannot be read, so its unused top-level imports are not known; '
                                 'name __all__ once, as a list of names'))
    for scope in read:
        for line, found in scope.imports:
            owner = scope.owner(found)
            if (owner, found) not in used and not (owner is module and (unread or found in exported)) and not isinstance(scope.node, ast.ClassDef):
                problems.append((line, f'{name}:{line}: {found} is imported and not used'))
    return [problem for _, problem in sorted(problems)]


class CodeTidiness(unittest.TestCase):
    def test_no_name_is_undefined_and_no_import_is_unused(self):
        listed = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z', '*.py'], capture_output=True, check=True)
        names = [name for name in listed.stdout.decode('utf-8').split('\0') if name and (ROOT / name).is_file()]
        self.assertGreater(len(names), 60)
        self.assertEqual([problem for name in names
                          for problem in untidy_names((ROOT / name).read_text(encoding='utf-8'), name)], [])

    def test_each_kind_is_listed_once(self):
        # S-616, S-617
        self.assertEqual(untidy_names('import copy\nimport json\nprint(json)\n', 'one.py'),
                         ['one.py:1: copy is imported and not used'])
        self.assertEqual(untidy_names('def build():\n    locate = 1\n    return locate\n\n\ndef main():\n'
                                      '    locate.error()\n', 'two.py'), ['two.py: locate is not defined'])
        fine = 'from __future__ import annotations\nimport os.path as p\n\ndef f(a):\n    global g\n    g = [p for q in a]\n    return p, g, len(__file__)\n\n\ndef top(a):\n    b = a\n    return b\n'
        self.assertEqual(untidy_names(fine, 'three.py'), [])

    def test_an_export_list_that_cannot_be_read_is_listed(self):
        # S-636, S-638, S-666, S-667, S-668
        unread = 'its exports cannot be read, so its unused top-level imports are not known; name __all__ once, as a list of names'
        source = 'import copy\nimport json\n{0}\n\n\ndef f():\n    import os\n'
        for written in ('__all__ = ["copy"]', '__all__ = ("copy",)', '__all__: list = ["copy"]'):
            self.assertEqual(untidy_names(source.format(written), 'one.py'),
                             ['one.py:2: json is imported and not used', 'one.py:7: os is imported and not used'], written)
        self.assertEqual(untidy_names(source.format('__all__ = []'), 'one.py')[:2],
                         ['one.py:1: copy is imported and not used', 'one.py:2: json is imported and not used'])
        for written in ('__all__ = ["co" + "py"]', '__all__ = ["copy"] + []', '__all__ = "copy"', '__all__ = ["copy", 1]',
                        '__all__ = {"copy"}', '__all__ = ["copy", *f()]', '__all__ = names = ["copy"]', '__all__: list',
                        '__all__ += ["copy"]', '__all__ = ["copy"]; __all__ += ["json"]', '__all__ = ["copy"]; __all__.append("json")',
                        'if copy: __all__ = ["json"]', 'for __all__ in [["copy", "json"]]: pass',
                        '__all__ = ["copy"]; print(__all__)', 'from copy import __all__',
                        'names = __all__ = ["copy"]', '__all__, names = ["copy"], 1', '__all__ = [b"copy"]',
                        '__all__ = ["copy"]\ndef __all__(): pass', '__all__ = ["copy"]\n__all__ += ["json"]',
                        'from copy import __all__\n__all__ = ["json"]', '__all__ = "copy"; names = ["json"]'):
            found = untidy_names(source.format(written), 'two.py')
            last = 7 + written.count('\n')
            self.assertEqual(found, [f'two.py:3: {unread}', f'two.py:{last}: os is imported and not used'], written)
        self.assertEqual(untidy_names('names = ["copy"]\nimport copy\n__all__ = "json"\n', 'four.py'), [f'four.py:3: {unread}'])
        self.assertEqual(untidy_names('def f():\n    from copy import __all__\n    return __all__\n', 'five.py'), [f'five.py:2: {unread}'])
        self.assertEqual(untidy_names('__all__ = ["__all__"]\nimport __all__.other\n', 'ten.py'), [f'ten.py:1: {unread}'])
        self.assertEqual(untidy_names('import copy\nmatch {"copy": 1}:\n    case {**__all__}:\n        pass\n', 'nine.py'), [f'nine.py:3: {unread}'])
        self.assertEqual(untidy_names('print(missing)\n__all__ = "json"\n', 'six.py'),
                         ['six.py: missing is not defined', f'six.py:2: {unread}'])
        # only what the module itself imports is exported
        self.assertEqual(untidy_names('import copy\n__all__ = ["copy"]\n\n\ndef f():\n    import copy\n', 'seven.py'),
                         ['seven.py:6: copy is imported and not used'])
        self.assertEqual(untidy_names('__all__ = ["copy"]\n\n\ndef f():\n    global copy\n    import copy\n', 'eight.py'), [])
        # what is not defined is still listed in such a file
        self.assertEqual(untidy_names('__all__ = ["co" + "py"]\nprint(missing)\n', 'three.py'),
                         [f'three.py:1: {unread}', 'three.py: missing is not defined'])

    def test_a_global_declaration_defines_nothing_and_an_import_in_a_function_is_read(self):
        # S-625, S-626, S-629, S-630, S-633, S-634
        self.assertEqual(untidy_names('def f():\n    global locate\n    return locate\n', 'one.py'), ['one.py: locate is not defined'])
        self.assertEqual(untidy_names('def f():\n    import copy\n    return 1\n', 'two.py'), ['two.py:2: copy is imported and not used'])
        self.assertEqual(untidy_names('import typing\nlocate: typing.Any\n\n\ndef f():\n    global locate\n    return locate\n', 'four.py'),
                         ['four.py: locate is not defined'])
        self.assertEqual(untidy_names('def f():\n    import copy\n\n    def g(copy):\n        return copy\n    return g\n', 'five.py'),
                         ['five.py:2: copy is imported and not used'])
        # a method does not see what the class around it declares or defines
        inside = 'def f():\n    {0}\n\n    class C:\n        global copy\n\n        def m(self):\n            return copy.copy([])\n    return C\n'
        self.assertEqual(untidy_names(inside.format('import copy'), 'six.py'), [])
        self.assertEqual(untidy_names('import copy\n' + inside.format('copy = 1'), 'seven.py'), ['seven.py:1: copy is imported and not used'])
        # the names Python itself gives a class and the functions inside it, and nothing outside them
        given = 'class C:\n    a = __module__, __qualname__\n\n    def m(self):\n        return __class__, [__class__ for _ in self.a]\n'
        self.assertEqual(untidy_names(given + 'print(__builtins__, __annotations__, __cached__)\n', 'eight.py'), [])
        self.assertEqual(untidy_names('def f():\n    return __class__, __qualname__\n', 'nine.py'),
                         ['nine.py: __class__ is not defined', 'nine.py: __qualname__ is not defined'])
        fine = ('import typing\nseen: typing.Any = 1\nlater: typing.Any\nlater = seen\nprint(later)\n'
                'def top():\n    import copy\n    return copy.copy([])\n\n\ndef f():\n    import json\n\n    def g():\n        return json\n'
                '    return g\n\n\ndef h():\n    global late\n    import re as late\n\n\ndef k():\n    return late\n'
                'def m():\n    import os\n    return [os for a in b for c in [os.sep]]\n\n\nb = 1\nsizes = [json for a in b]\nimport json\n'
                'def n(rows):\n    return [(late := row) for row in rows], late\n')
        self.assertEqual(untidy_names(fine, 'three.py'), [])


if __name__ == '__main__':
    unittest.main()
