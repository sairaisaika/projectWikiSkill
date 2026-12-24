"""This repository's own Python: names that no scope defines and imports nothing uses.

Read with the standard library, so the check needs no tool. It does not judge unused local variables."""
import ast
import builtins
import subprocess
import symtable
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIVEN = set(dir(builtins)) | {'__file__', '__name__', '__doc__', '__spec__', '__package__', '__loader__'}


SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)


def own_nodes(scope):
    """The nodes of a module or function without those of the functions and classes inside it."""
    waiting = list(scope.body)
    while waiting:
        node = waiting.pop()
        yield node
        if not isinstance(node, SCOPES):
            waiting.extend(ast.iter_child_nodes(node))


def untidy_names(source, name):
    """Undefined global names and unused imports of one file, in the order of their lines."""
    tree = ast.parse(source)
    module = symtable.symtable(source, name, 'exec')
    lines, wanted, defined = {}, set(), set(GIVEN)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            lines.setdefault(node.id, node.lineno)

    def visit(table):
        for symbol in table.get_symbols():
            # symtable calls the names of any function called `top` global, so a bound name counts only if declared so.
            bound = symbol.is_parameter() or symbol.is_assigned() or symbol.is_imported()
            at_top = table is module or symbol.is_declared_global()
            if at_top and bound:
                defined.add(symbol.get_name())
            if symbol.is_referenced() and (at_top or symbol.is_global() and not bound):
                wanted.add(symbol.get_name())
        for child in table.get_children():
            visit(child)

    visit(module)
    problems = [(lines.get(found, 0), f'{name}: {found} is not defined') for found in wanted - defined]
    exported = next((ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == '__all__' for target in node.targets)), [])
    for scope in [tree] + [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        inside = list(own_nodes(scope))
        shared = {found for node in inside if isinstance(node, ast.Global) for found in node.names}
        used = wanted | set(exported) if scope is tree else {node.id for node in ast.walk(scope) if isinstance(node, ast.Name)}
        for node in inside:
            if isinstance(node, (ast.Import, ast.ImportFrom)) and getattr(node, 'module', '') != '__future__':
                for alias in node.names:
                    bound = alias.asname or alias.name.split('.')[0]
                    if bound not in (wanted if bound in shared else used):
                        problems.append((node.lineno, f'{name}:{node.lineno}: {bound} is imported and not used'))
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

    def test_a_global_declaration_defines_nothing_and_an_import_in_a_function_is_read(self):
        # S-625, S-626
        self.assertEqual(untidy_names('def f():\n    global locate\n    return locate\n', 'one.py'), ['one.py: locate is not defined'])
        self.assertEqual(untidy_names('def f():\n    import copy\n    return 1\n', 'two.py'), ['two.py:2: copy is imported and not used'])
        fine = ('def top():\n    import copy\n    return copy.copy([])\n\n\ndef f():\n    import json\n\n    def g():\n        return json\n'
                '    return g\n\n\ndef h():\n    global late\n    import re as late\n\n\ndef k():\n    return late\n')
        self.assertEqual(untidy_names(fine, 'three.py'), [])


if __name__ == '__main__':
    unittest.main()
