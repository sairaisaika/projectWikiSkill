"""R-31, T-96: `check` lists the references a branch newly writes that the structure agreement does not allow
between areas (S-689 to S-698, S-733 and S-799 to S-810 in docs/wiki/sdd-roadmap.md)."""
import contextlib
from datetime import date
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('references_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

FILES = {'web/a.py': '', 'lib/text.py': '', 'billing/core.py': '', 'admin/x.py': '', 'docs/rules.md': '# Rules\n'}
MAY = {'may_use': {'rule': '2', 'areas': ['lib']}}
EXCEPTION = {'rule': '2', 'path': 'web/old', 'may_use': 'billing', 'reason': 'Moves later.', 'agreed': '2026-12-01'}
TODAY = date(2026, 12, 29)


def agreement(areas=None, **more):
    areas = areas or {'web': MAY, 'lib': {}, 'billing': {}, 'admin': {}, 'docs': {}}
    return {'rules': [{'id': '2', 'statement': 'web uses only lib.', 'basis': ['docs/rules.md'], 'held_by': []}],
            'areas': [{'name': path, 'path': path, 'holds': 'x', **said} for path, said in areas.items()], **more}


class References(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def tree(self, name, files):
        shutil.rmtree(self.root / name, ignore_errors=True)
        for path, content in {**files, 'docs/wiki/routes.json': json.dumps({'schema_version': 2, 'project': 'demo', 'routes': []})}.items():
            target = self.root / name / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding='utf-8', newline='\n')

    def said(self, now, before=None, agreed=None, start=FILES):
        """What `check` says of the references; a file given as None is not in the branch."""
        before = {**start, **(before or {})}
        now = {name: content for name, content in {**before, **now}.items() if content is not None}
        self.tree('before', before)
        self.tree('now', {**now, '.project-wiki/structure.json': json.dumps(agreed or agreement())})
        run, output = wiki.runpy.run_path, io.StringIO()

        def with_the_day(path, *args, **kwargs):
            found = run(path, *args, **kwargs)
            if str(path).endswith('structure.py'):
                found['section'].__globals__['days_in_use'] = lambda: (TODAY, TODAY)
            return found
        with patch.object(wiki.runpy, 'run_path', with_the_day), contextlib.redirect_stdout(output):
            wiki.main(['check', '--root', str(self.root / 'now'), '--base-root', str(self.root / 'before')])
        return json.loads(output.getvalue())['structure_agreement']['references']

    def test_a_new_reference_across_areas_is_listed(self):
        """S-689 and S-691."""
        said = self.said({'web/a.py': 'import os\nimport lib.text\nimport billing.core\n'})
        self.assertEqual((said['status'], said['total'], said['already_there']), ('compared', 1, 0))
        self.assertEqual(said['items'], [{'kind': 'reference_not_agreed', 'rule': '2', 'area': 'web', 'area_number': 1,
                                          'uses': 'billing', 'uses_number': 3, 'references': 1, 'examples': [{'path': 'web/a.py', 'line': 3}]}])
        self.assertEqual(self.said({'web/a.py': 'import lib.text\n'})['total'], 0)

    def test_many_references_of_one_kind_are_one_item(self):
        """S-690."""
        said = self.said({f'web/n{n:02}.py': 'from billing import core\n' for n in range(40)})
        self.assertEqual((said['total'], said['items'][0]['references']), (1, 40))
        self.assertEqual(said['items'][0]['examples'], [{'path': f'web/n0{n}.py', 'line': 1} for n in range(3)])

    def test_what_the_base_has_is_not_new(self):
        """S-692 and S-801."""
        old = {'web/a.py': 'import billing.core\n', 'billing/tax.py': ''}
        said = self.said({'web/b.py': 'import lib.text\n'}, old)
        self.assertEqual((said['total'], said['already_there']), (0, 1))
        said = self.said({'web/a.py': 'import billing.core\nfrom billing import tax\n'}, old)
        self.assertEqual((said['total'], said['already_there'], said['items'][0]['examples']), (1, 1, [{'path': 'web/a.py', 'line': 2}]))
        said = self.said({'web/a.py': 'import billing.core\nimport billing.core\n'}, old)
        self.assertEqual((said['total'], said['already_there']), (1, 1))

    def test_an_exception_a_person_agreed_to(self):
        """S-693 to S-696."""
        for text, more, total, over in (('import billing.core\n', {}, 0, None), ('import admin.x\n', {}, 1, None),
                                        ('import billing.core\n', {'until': '2026-12-28'}, 1, 'exception_over'),
                                        ('import billing.core\n', {'until': '2026-12-29'}, 0, None),
                                        ('import billing.core\n', {'agreed': '2026-12-30'}, 1, 'exception_not_agreed'),
                                        ('import billing.core\n', {'rule': '1'}, 1, None)):
            with self.subTest(text=text, more=more):
                said = self.said({'web/old/b.py': text}, agreed=agreement(exceptions=[{**EXCEPTION, **more}]))
                self.assertEqual(said['total'], total)
                named = {key: value for item in said['items'] for key, value in item.items() if key.startswith('exception')}
                self.assertEqual(named, {over: [1]} if over else {})
        self.assertEqual(self.said({'web/b.py': 'import billing.core\n'}, agreed=agreement(exceptions=[EXCEPTION]))['total'], 1)

    def test_files_nobody_reads_are_counted(self):
        """S-697 and S-805."""
        said = self.said({'web/a.go': '', 'web/b.go': '', 'lib/c.go': '', 'web/read.md': ''})
        self.assertEqual((said['total'], said['files_not_checked']), (0, 2))
        self.assertIn('not checked', said['note'])
        said = self.said({'web/a.py': 'def (:\n', 'web/b.py': 'import billing.core\n'})
        self.assertEqual((said['total'], said['files_not_checked']), (1, 1))

    def test_an_area_that_does_not_say_whom_it_may_use(self):
        """S-698."""
        said = self.said({'lib/text.py': 'import billing.core\nimport admin.x\n'})
        self.assertEqual((said['total'], said['areas_without_rule']), (0, 4))
        said = self.said({'lib/text.py': 'import billing.core\n'}, agreed=agreement({'lib': {}, 'billing': {}}))
        self.assertEqual((said['total'], said['areas_without_rule']), (0, 2))

    def test_areas_inside_areas(self):
        """S-733 and S-807."""
        start = {'apps/web/a.py': '', 'packages/lib/text.py': '', 'other/x.py': ''}
        areas = {'apps': {'may_use': {'rule': '2', 'areas': ['packages']}}, 'apps/web': {}, 'packages': {}, 'packages/lib': {}, 'other': {}}
        self.assertEqual(self.said({'apps/web/a.py': 'import packages.lib.text\n'}, start=start, agreed=agreement(areas))['total'], 0)
        said = self.said({'apps/web/a.py': 'import other.x\n'}, start=start, agreed=agreement(areas))
        self.assertEqual([(item['area'], item['uses']) for item in said['items']], [('apps/web', 'other')])
        both = {'web/a.py': 'import web.admin.b\n', 'web/admin/b.py': 'import web.a\n'}
        self.assertEqual(self.said(both, agreed=agreement({'web': MAY, 'web/admin': {}, 'lib': {}}))['total'], 0)
        said = self.said(both, agreed=agreement({'web': MAY, 'web/admin': MAY, 'lib': {}}))
        self.assertEqual([(item['area'], item['uses']) for item in said['items']], [('web/admin', 'web')])

    def test_what_only_moves_is_not_new(self):
        """S-799 and S-800."""
        text = 'import billing.core\n'
        said = self.said({'web/a.py': None, 'web/new/a.py': text}, {'web/a.py': text})
        self.assertEqual((said['total'], said['already_there']), (0, 1))
        said = self.said({'web/a.py': None, 'admin/a.py': text}, {'web/a.py': text},
                         agreement({'web': MAY, 'admin': MAY, 'lib': {}, 'billing': {}}))
        self.assertEqual([item['area'] for item in said['items']], ['admin'])
        names = [f'web/{n}.py' for n in range(3)]
        said = self.said({'billing/core.py': None, 'billing/ledger.py': '', **dict.fromkeys(names, 'import billing.ledger\n')}, dict.fromkeys(names, text))
        self.assertEqual((said['total'], said['already_there']), (0, 3))
        said = self.said({'web/a.py': 'import billing.tax\n'}, {'web/a.py': text, 'billing/tax.py': ''})
        self.assertEqual(said['total'], 1)

    def test_a_line_nobody_touched_is_not_new(self):
        """S-810."""
        text = 'import billing.core\n'
        said = self.said({'billing/core.py': None, 'billing/tax.py': '', 'web/b.py': text + 'import lib.text\n'}, {'web/a.py': text, 'web/b.py': text})
        self.assertEqual((said['total'], said['already_there']), (0, 2))

    def test_the_forms_of_a_script(self):
        """S-802."""
        text = ("import {x} from '../billing/core'\nexport * from \"../billing/core\"\nconst y = await import('../billing/core')\n"
                "const z = require('../billing/core')\n// import a from '../billing/core'\n"
                "const s = \"import b from '../billing/core'\"\nimport React from 'react'\nimport type {T} from '../lib/text'\n")
        for name in ('web/a.ts', 'web/a.tsx', 'web/a.mjs'):
            with self.subTest(name=name):
                said = self.said({name: text, 'billing/core.ts': '', 'lib/text.ts': ''})
                self.assertEqual([(item['uses'], item['references']) for item in said['items']], [('billing', 4)])

    def test_a_script_address_is_a_file_before_a_folder(self):
        said = self.said({'web/a.ts': "import '../lib'\nimport {\n  b,\n} from '../billing'\n", 'billing/index.ts': '', 'lib.ts': ''})
        self.assertEqual([(item['uses'], item['examples']) for item in said['items']], [('billing', [{'path': 'web/a.ts', 'line': 4}])])

    def test_names_of_the_library_and_of_other_packages(self):
        """S-803."""
        said = self.said({'web/a.py': 'import json\nimport requests\n', 'json/x.py': ''}, agreed=agreement({'web': MAY, 'lib': {}, 'json': {}}))
        self.assertEqual((said['total'], said['unclear']), (0, 0))

    def test_a_package_below_a_source_folder(self):
        """S-804."""
        start = {'apps/web/a.py': '', 'libs/billing/src/billing/core.py': ''}
        areas = {'apps/web': {'may_use': {'rule': '2', 'areas': []}}, 'libs/billing': {}, 'libs/old': {}}
        text = {'apps/web/a.py': 'import billing.core\n'}
        said = self.said(text, start=start, agreed=agreement(areas))
        self.assertEqual(([item['uses'] for item in said['items']], said['unclear']), (['libs/billing'], 0))
        said = self.said({**text, 'libs/old/src/billing/core.py': ''}, start=start, agreed=agreement(areas))
        self.assertEqual((said['total'], said['unclear']), (0, 1))

    def test_the_folders_a_project_says_its_packages_start_from(self):
        """S-808."""
        start = {'apps/api/server/a.py': '', 'apps/api/server/__init__.py': '', 'libs/py/storage/rows.py': '', 'libs/py/storage/__init__.py': ''}
        areas = {'apps/api': {'may_use': {'rule': '2', 'areas': []}}, 'libs/py/storage': {}}
        text = {'apps/api/server/a.py': 'from storage.rows import read\nfrom server import b\n'}
        for name, said, total in (('pyproject.toml', 'where = ["apps/api", "libs/py"]', 1), ('setup.py', "package_dir={'': 'libs/py'}", 1),
                                  ('setup.cfg', 'where =\n    ./libs/py\n', 1), ('pytest.ini', 'pythonpath = apps/api libs/py\n', 1),
                                  ('pyproject.toml', 'name = "storage"\ndescription = "see libs/py"', 0), ('README.md', '"libs/py"', 0)):
            with self.subTest(name=name, said=said):
                self.assertEqual(self.said(text, {name: said}, start=start, agreed=agreement(areas))['total'], total)
        below = {f'back/{name}': content for name, content in {**start, 'pyproject.toml': 'where = ["libs/py"]'}.items()}
        said = self.said({'back/apps/api/server/a.py': 'from storage import rows\n'}, start=below,
                         agreed=agreement({f'back/{path}': more for path, more in areas.items()}))
        self.assertEqual(said['total'], 1)

    def test_a_folder_that_only_has_the_name_of_a_package(self):
        """S-809."""
        start = {'plugins/agents/watch/feed.py': '', 'apps/agents/agents/supervisor.py': '', 'apps/agents/agents/__init__.py': '',
                 'pyproject.toml': 'where = ["apps/agents"]'}
        areas = {'plugins/agents': {'may_use': {'rule': '2', 'areas': []}}, 'apps/agents': {}}
        for text in ('from agents.supervisor import run\n', 'from agents import run\n', 'import agents\n'):
            with self.subTest(text=text):
                said = self.said({'plugins/agents/watch/feed.py': text}, start=start, agreed=agreement(areas))
                self.assertEqual(([item['uses'] for item in said['items']], said['unclear']), (['apps/agents'], 0))
        near = {**start, 'plugins/agents/__init__.py': ''}
        self.assertEqual(self.said({'plugins/agents/watch/feed.py': 'from agents import run\n'}, start=near, agreed=agreement(areas))['total'], 0)

    def test_an_import_anywhere_in_a_file(self):
        inside = ('def f():\n    if a:\n        pass\n    else:\n        import billing.core\n', 'class A:\n    async def f(self):\n        import billing.core\n',
                  'try:\n    import a\nexcept ImportError:\n    import billing.core\n', 'try:\n    pass\nfinally:\n    import billing.core\n',
                  'match a:\n    case 1:\n        import billing.core\n', 'with a:\n    for b in c:\n        import billing.core\n', 'f = lambda: 1; import billing.core\n')
        for text in inside:
            with self.subTest(text=text):
                self.assertEqual(self.said({'web/a.py': text})['total'], 1)

    def test_one_line_is_one_reference(self):
        """S-806."""
        said = self.said({'web/a.py': 'from billing import core, tax\n', 'billing/tax.py': ''})
        self.assertEqual([item['references'] for item in said['items']], [1])

    def test_relative_names_of_python(self):
        said = self.said({'web/deep/a.py': 'from ..x import y\nfrom ...billing import core\nfrom ...... import z\nfrom . import b\n', 'web/x.py': ''})
        self.assertEqual([(item['uses'], item['examples']) for item in said['items']], [('billing', [{'path': 'web/deep/a.py', 'line': 2}])])


if __name__ == '__main__':
    unittest.main()
