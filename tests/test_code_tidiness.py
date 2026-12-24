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


def untidy_names(source, name):
    """Undefined global names and unused module imports of one file, in the order of their lines."""
    tree = ast.parse(source)
    module = symtable.symtable(source, name, 'exec')
    defined = {symbol.get_name() for symbol in module.get_symbols() if symbol.is_assigned() or symbol.is_imported()}
    defined |= {node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.ClassDef))
                and node in tree.body}
    globally = {found for node in ast.walk(tree) if isinstance(node, ast.Global) for found in node.names}
    lines, wanted = {}, set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            lines.setdefault(node.id, node.lineno)

    def visit(table):
        for symbol in table.get_symbols():
            # symtable calls the names of any function called `top` global, so a bound name counts only if declared so.
            bound = symbol.is_parameter() or symbol.is_assigned()
            if symbol.is_referenced() and (table is module or symbol.is_declared_global()
                                           or symbol.is_global() and not bound):
                wanted.add(symbol.get_name())
        for child in table.get_children():
            visit(child)

    visit(module)
    problems = [(lines.get(found, 0), f'{name}: {found} is not defined')
                for found in wanted - defined - globally - GIVEN]
    exported = next((ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == '__all__' for target in node.targets)), [])
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) and getattr(node, 'module', '') != '__future__':
            for alias in node.names:
                bound = alias.asname or alias.name.split('.')[0]
                if bound not in wanted and bound not in exported:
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


if __name__ == '__main__':
    unittest.main()
