"""R-31, T-96: `check` lists the references a branch newly writes that the structure agreement does not allow
between areas (S-689 to S-698, S-733 and S-799 to S-830 in docs/wiki/sdd-roadmap.md)."""
import ast
import contextlib
from datetime import date
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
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
            target.write_bytes(content if isinstance(content, bytes) else content.encode())

    def said(self, now, before=None, agreed=None, start=FILES, earlier=None):
        """What `check` says of the references; a file given as None is not there and `earlier` is the agreement of the base."""
        before = {**start, **(before or {})}
        now = {name: content for name, content in {**before, **now}.items() if content is not None}
        before = {name: content for name, content in before.items() if content is not None}
        self.tree('before', {**before, **({'.project-wiki/structure.json': earlier if isinstance(earlier, str) else json.dumps(earlier)} if earlier else {})})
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

    def test_a_name_of_the_library_with_a_package_of_that_name(self):
        self.cases(((text, {'web/a.py': text}, {'json/__init__.py': '', 'json/x.py': ''}, (0, 0, 0, 0)) for text in ('import json\n', 'from json import x\n')),
                   areas={'web': MAY, 'lib': {}, 'json': {}})

    def test_one_line_that_is_not_clear_counts_once(self):
        two = {f'libs/{one}/{name}': '' for one in 'ab' for name in ('pyproject.toml', 'shop/__init__.py', 'shop/x.py', 'shop/y.py')}
        self.cases((('two names', {'web/a.py': 'from shop import x, y\n'}, two, (0, 0, 1, 0)),
                    ('an unclear one that went away accounts for nothing', {'web/b.py': '', 'web/a.py': 'import libs.b.shop.x\n'}, {**two, 'web/b.py': 'import shop.x\n'}, (1, 0, 0, 0)),
                    ('two lines', {'web/a.py': 'import shop.x\nimport shop.y\n'}, two, (0, 0, 2, 0))), areas={'web': MAY, 'lib': {}, 'libs/a': {}, 'libs/b': {}})

    def test_what_was_there_before_in_uncommon_changes(self):
        text, files = 'import billing.core\n', {'web/a.py': '', 'lib/t.py': '', 'billing/core.py': '', 'admin/x.py': ''}
        web, plain = {'may_use': {'rule': '2', 'areas': []}}, {'web': MAY, 'lib': {}, 'billing': {}, 'admin': {}}
        apis = {'web/a.py': 'import billing.api.old\n', 'billing/api/old.py': '', 'billing/api/keep.py': ''}
        parts = {f'billing/{one}__init__.py': '' for one in ('', 'one/', 'two/')}
        two = {f'libs/{one}/src/common.py': '' for one in ('one', 'two')}
        for name, now, before, areas, earlier, wanted in (
                ('another module of the package', {'web/a.py': 'from billing import tax\n'}, {**files, 'billing/tax.py': '', 'web/a.py': 'from billing import core\n'}, plain, None, (1, 0, 0, 0)),
                ('without its dots', {'web/deep/a.py': 'from billing import core\n'},
                 {**files, 'web/__init__.py': '', 'web/deep/__init__.py': '', 'web/billing/core.py': '', 'web/deep/a.py': 'from ..billing import core\n'}, plain, None, (1, 0, 0, 0)),
                ('indented, in a file that does not parse', {'web/a.py': text}, {**files, 'web/a.py': 'if x:\n    import billing.core\nprint "x"\n'}, plain, None, (0, 1, 0, 0)),
                ('its package is gone, the other was there', {'billing/one/__init__.py': None, 'web/a.py': 'import billing.two\n'}, {**parts, 'web/a.py': 'import billing.one\n'}, plain, None, (1, 0, 0, 0)),
                ('one of two places is gone', {'web/a.py': 'import common\n', 'libs/two/src/common.py': None}, {**two, 'web/a.py': 'from common import x\n'}, {'web': web, 'libs': {}}, None, (0, 1, 0, 0)),
                ('an area made inside another', {'web/a.py': 'import billing.api.new\n', 'billing/api/old.py': None, 'billing/api/new.py': ''}, apis,
                 {'web': web, 'billing': {}, 'billing/api': {}}, agreement({'web': web, 'billing': {}}), (0, 1, 0, 0)),
                ('one to a file in no area went away', {'web/a.py': text}, {**files, 'tool.py': '', 'web/a.py': 'import tool\n'}, plain, None, (1, 0, 0, 0)),
                ('its file went to another area', {'web/a.py': None, 'admin/a.py': text, 'web/c.py': 'import billing.tax\n'}, {**files, 'billing/tax.py': '', 'web/a.py': text},
                 {'web': web, 'admin': web, 'billing': {}}, None, (2, 0, 0, 0)),
                ('an agreement of the base that nobody can read', {'web/a.py': text}, files, plain, '{', (1, 0, 0, 0)),
                ('no text at all', {'web/a.ts': b'G' + b'x' * 20 + b'\0' * 50}, files, plain, None, (0, 0, 0, 1))):
            with self.subTest(name=name):
                self.assertEqual(self.counts(now, before, agreement(areas), {}, earlier), wanted)

    def test_places_of_a_name_in_uncommon_trees(self):
        text, web = 'import billing.core\n', {'may_use': {'rule': '2', 'areas': []}}
        near = {'proj/web/a.py': '', 'proj/pyproject.toml': '', 'proj/billing/core.py': '', 'libs/src/billing/__init__.py': '', 'libs/src/billing/core.py': ''}
        around = {'proj/web': web, 'proj/billing': {}, 'libs': {}, 'tools': {}}
        back, backs = {'back/web/a.py': '', 'back/pyproject.toml': '', 'back/billing/core.py': '', 'billing/core.py': ''}, {'back/web': web, 'back/billing': {}, 'billing': {}}
        app, apps = {'app/__init__.py': '', 'app/web/__init__.py': '', 'app/web/a.py': ''}, {'app': {}, 'app/web': web}
        libs = {'web': web, 'billing': {}, 'libs': {}, 'assets': {}}
        for name, now, before, areas, wanted in (
                ('a package before a folder', {'web/a.py': text}, {'billing/core.py': '', **{one: '' for one in near if one.startswith('libs')}}, libs, (1, 0, 0, 0)),
                ('the nearest project', {'back/web/a.py': text}, back, backs, (1, 0, 0, 0)), ('the nearest of two', {'back/web/a.py': text}, {**back, 'pyproject.toml': ''}, backs, (1, 0, 0, 0)),
                ('a folder of the own project', {'proj/web/a.py': text}, near, around, (0, 0, 1, 0)),
                ('a folder further off', {'proj/web/a.py': text}, {**near, 'tools/src/billing/core.py': ''}, {**around, 'proj/web': {'may_use': {'rule': '2', 'areas': ['libs', 'proj/billing']}}}, (0, 0, 0, 0)),
                ('the root is a package', {'web/a.py': text}, {'__init__.py': '', 'web/__init__.py': '', 'billing/core.py': ''}, libs, (1, 0, 0, 0)),
                ('defined in the package around', {'app/web/a.py': 'from .. import f\n'}, app, apps, (1, 0, 0, 0)), ('nothing there', {'app/web/a.py': 'from ..nothing import f\n'}, app, apps, (0, 0, 0, 0)),
                ('no Python there', {'web/a.py': 'from ..assets import x\n'}, {'assets/x.md': ''}, libs, (0, 0, 0, 0)), ('the root', {'web/a.py': 'from .. import f\n'}, {}, libs, (0, 0, 0, 0)),
                ('its own package', {'web/a.py': 'from . import gen\n'}, {'web/__init__.py': '', 'libs/src/web/__init__.py': '', 'libs/src/web/gen.py': ''}, libs, (0, 0, 0, 0)),
                ('everything of its folder', {'web/a.py': 'from . import *\n'}, {'libs/src/web/__init__.py': ''}, libs, (0, 0, 0, 0)),
                ('its own module', {'libs/a/acme/x.py': 'from .y import z\n'}, {'libs/a/pyproject.toml': '', 'libs/a/acme/y.py': '', 'libs/b/pyproject.toml': '', 'libs/b/acme/y/z.py': ''},
                 {'libs/a': web, 'libs/b': {}}, (0, 0, 0, 0)),
                ('a window program', {'web/a.py': text}, {'billing/core.pyw': ''}, libs, (1, 0, 0, 0))):
            with self.subTest(name=name):
                self.assertEqual(self.counts(now, before, agreement(areas), {}), wanted)
        for name, said, total in (('setup.cfg', 'some_from = libs/py\n', 0), ('pyproject.toml', 'package-dir = {"x" = "libs/py"}\n', 1), ('setup.py', 'setup(package_dir={"": "x"}, url="libs/py")', 0),
                                  ('setup.py', "find_packages(where='x', exclude=['libs/py'])", 0), ('pyproject.toml', 'where = ["x"] # not libs/py\n', 0),
                                  ('setup.cfg', 'where =\r\n    x\r\n    libs/py\r\n', 1), ('setup.py', 'find_packages(\n    "libs/py")', 1)):
            with self.subTest(said=said):
                self.assertEqual(self.counts({'web/a.py': 'import storage.rows\n'}, {'libs/py/storage/rows.py': '', name: said}, agreement(libs), {}), (total, 0, 0, 0))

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
        """S-733, S-807 and S-826."""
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
        """S-799, S-800 and S-824."""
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
        said = self.said({'billing/core.py': None, 'billing/__init__.py': '', 'web/b.py': text + 'import lib.text\n'}, {'web/a.py': text, 'web/b.py': text, 'billing/__init__.py': ''})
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
        """S-804 and S-825."""
        start = {'apps/web/a.py': '', 'libs/billing/src/billing/core.py': ''}
        areas = {'apps/web': {'may_use': {'rule': '2', 'areas': []}}, 'libs/billing': {}, 'libs/old': {}}
        text = {'apps/web/a.py': 'import billing.core\n'}
        said = self.said(text, start=start, agreed=agreement(areas))
        self.assertEqual(([item['uses'] for item in said['items']], said['unclear']), (['libs/billing'], 0))
        said = self.said({**text, 'libs/old/src/billing/core.py': ''}, start=start, agreed=agreement(areas))
        self.assertEqual((said['total'], said['unclear']), (0, 1))

    def test_the_folders_a_project_says_its_packages_start_from(self):
        """S-808 and S-827."""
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

    def counts(self, *given, **more):
        said = self.said(*given, **more)
        return said['total'], said['already_there'], said['unclear'], said['files_not_checked']

    def cases(self, cases, start=FILES, areas=None):
        """Each case: what the branch has, what the base has, and (listed, already there, unclear, not checked)."""
        for name, now, before, wanted in cases:
            with self.subTest(name=name):
                self.assertEqual(self.counts(now, before, agreement(areas) if areas else None, start), wanted)

    def test_an_installed_package_is_no_folder_of_its_name(self):
        """S-811."""
        text = 'from alembic import command\nimport alembic.config\nimport alembic\n'
        areas = {'web': {'may_use': {'rule': '2', 'areas': []}}, 'alembic': {}, 'tests': {}}
        self.cases((('its folder is not the package', {'web/db.py': text}, None, (0, 0, 0, 0)),
                    ('its folder has the name', {'web/db.py': 'from alembic import env\n'}, None, (1, 0, 0, 0)),
                    ('the package itself', {'web/db.py': text}, {'alembic/__init__.py': ''}, (1, 0, 0, 0)),
                    ('a file is no package', {'web/db.py': 'from alembic.config import x\nimport alembic.config\n'}, {'alembic/env.py': None, 'alembic.py': '', 'tests/pyproject.toml': '', 'tests/alembic.py': ''}, (0, 0, 0, 0)),
                    ('a folder of tests', {'web/db.py': 'from redis import Redis\n'},
                     {'tests/redis/test_x.py': '', 'pyproject.toml': 'testpaths = ["tests"]'}, (0, 0, 0, 0))),
                   {'web/db.py': '', 'alembic/env.py': ''}, areas)

    def test_two_services_with_a_package_of_one_name(self):
        """S-812, S-821 and S-829."""
        start = {f'services/{one}/{name}': '' for one in ('api', 'worker') for name in ('pyproject.toml', 'app/__init__.py', 'app/main.py')}
        areas = {'services/api': {'may_use': {'rule': '2', 'areas': []}}, 'services/worker': {}, 'tools': {'may_use': {'rule': '2', 'areas': []}}}
        self.cases((('its own', {'services/api/app/main.py': 'from app import db\n'}, {'services/worker/app/db.py': ''}, (0, 0, 0, 0)),
                    ('only the other has the module', {'services/api/app/main.py': 'from app.db import x\n'}, {'services/worker/app/db.py': ''}, (1, 0, 0, 0)),
                    ('neither is around the file', {'tools/a.py': 'from app import main\n'}, None, (0, 0, 1, 0))), start, areas)
        # The module is made by a build, and the folder of its own project is no package: only the first name fits the other one.
        plain = {'services/api/pyproject.toml': '', 'services/api/app/main.py': '', 'services/worker/pyproject.toml': '', 'services/worker/app/__init__.py': ''}
        self.cases((('named from its project', {'services/api/app/main.py': 'from app.made import x\n'}, None, (0, 0, 1, 0)),
                    ('named from the file', {'services/api/app/main.py': 'from .made import x\n'}, None, (0, 0, 0, 0)),
                    ('taken from the folder', {'services/api/app/main.py': 'from . import made\n'}, None, (0, 0, 0, 0)),
                    ('the other one has it', {'services/api/app/main.py': 'from .made import x\n'}, {'services/worker/app/made.py': ''}, (1, 0, 0, 0)),
                    ('both are packages', {'services/api/app/main.py': 'from app.made import x\n'}, {'services/api/app/__init__.py': ''}, (0, 0, 0, 0)),
                    ('none is a package', {'services/api/app/main.py': 'import app.db\n'},
                     {'services/worker/app/__init__.py': None, 'services/api/app/db.py': '', 'services/worker/app/db.py': ''}, (0, 0, 0, 0)),
                    ('only the other is a package', {'services/api/app/main.py': 'import app.db\n'}, {'services/api/app/db.py': '', 'services/worker/app/db.py': ''}, (0, 0, 1, 0))), plain, areas)
        shop = {'web/a.py': 'from shop.made import x\n'}
        self.cases((('a file has nothing below it', shop, {'web/shop.py': '', 'billing/src/shop/__init__.py': ''}, (1, 0, 0, 0)),
                    ('a folder that is not around the file', shop, {'lib/src/shop/z.py': '', 'billing/src/shop/__init__.py': ''}, (1, 0, 0, 0)),
                    ('the file itself, taken from its folder', {'web/shop/x.py': 'from shop import x\n'}, {'web/shop/x.py': '', 'billing/src/shop/x.py': ''}, (1, 0, 0, 0))))

    def test_two_places_in_one_area(self):
        """S-820."""
        start = {'web/a.py': '', **{f'libs/{one}/{name}': '' for one in ('one', 'two') for name in ('pyproject.toml', 'app/__init__.py', 'app/x.py')}}
        areas, text = {'web': {'may_use': {'rule': '2', 'areas': []}}, 'libs': {}}, 'import app.x\n'
        self.cases((('new', {'web/a.py': text}, None, (1, 0, 0, 0)), ('in a new file', {'web/b.py': text}, None, (1, 0, 0, 0)),
                    ('there before', {'web/a.py': text + 'x = 1\n'}, {'web/a.py': text}, (0, 1, 0, 0)), ('moved', {'web/a.py': None, 'web/b.py': text}, {'web/a.py': text}, (0, 1, 0, 0)),
                    ('the second one is new', {'web/a.py': text + 'x = 1\n', 'libs/two/app/x.py': ''}, {'web/a.py': text, 'libs/two/app/x.py': None}, (0, 1, 0, 0))), start, areas)
        self.cases((('one lies in no area', {'web/a.py': text}, None, (0, 0, 1, 0)),), start, {'web': areas['web'], 'libs/one': {}})

    def test_a_name_that_may_be_the_file_beside_or_a_package(self):
        """S-813."""
        text = {'web/a.py': 'from billing import charge\n'}
        own = {'tools': {'may_use': {'rule': '2', 'areas': []}}, 'libs': {}}
        self.cases((('beside', text, {'web/billing.py': '', 'billing/__init__.py': ''}, (0, 0, 1, 0)),
                    ('beside, in a project', text, {'web/billing.py': '', 'billing/__init__.py': '', 'setup.py': ''}, (0, 0, 1, 0)),
                    ('in a package the file beside is not meant', text,
                     {'web/__init__.py': '', 'web/billing.py': '', 'billing/__init__.py': '', 'setup.py': ''}, (1, 0, 0, 0)),
                    ('the file itself is not meant', {'web/billing.py': 'from billing import charge\n'}, {'web/billing.py': '', 'libs/billing/__init__.py': '', 'setup.cfg': 'where = libs'},
                     (0, 0, 0, 0)),
                    ('the file by its whole name', {'web/src/shop/tax.py': 'import shop.tax\n'}, {'billing/src/shop/__init__.py': ''}, (0, 0, 0, 0)),
                    ('below and above', text, {'web/src/billing/__init__.py': '', 'billing/__init__.py': ''}, (0, 0, 1, 0)),
                    ('all of them may be used', {'web/a.py': 'import text\n'}, {'web/text.py': '', 'lib/text.py': '', 'setup.cfg': 'where = lib'}, (0, 0, 0, 0))))
        self.assertEqual(self.counts({'tools/run.py': 'from common import x\n'}, agreed=agreement(own), start={
            'tools/__init__.py': '', 'tools/common.py': '', 'tools/run.py': '', 'libs/py/pyproject.toml': '', 'libs/py/common.py': ''}), (0, 0, 1, 0))

    def test_a_place_that_may_be_meant_and_lies_in_no_area(self):
        """S-830. Which of the two is used depends on where the program starts, as with two areas."""
        areas, start = agreement({'web': {'may_use': {'rule': '2', 'areas': []}}, 'billing': {}}), {'foo.py': '', 'billing/src/foo.py': '', 'web/a.py': ''}
        text, allowed = {'web/a.py': 'import foo\n'}, agreement({'web': {'may_use': {'rule': '2', 'areas': ['billing']}}, 'billing': {}})
        for name, now, before, agreed, wanted in (
                ('new', text, start, areas, (0, 0, 1, 0)), ('allowed', text, start, allowed, (0, 0, 0, 0)), ('no other place', {**text, 'foo.py': None}, start, areas, (1, 0, 0, 0)),
                ('it went away', {'foo.py': None}, {**start, **text}, areas, (0, 1, 0, 0)),
                ('sure now', {'web/a.py': 'from foo import x\n', 'foo.py': None}, {**start, **text}, areas, (1, 0, 0, 0))):
            with self.subTest(name=name):
                self.assertEqual(self.counts(now, before, agreed, {}), wanted)

    def test_where_packages_start(self):
        areas = {'src/web': {'may_use': {'rule': '2', 'areas': []}}, 'src/billing': {}, 'svc': {}, 'lib': {}}
        text, start = {'src/web/a.py': 'import billing.core\n'}, {'src/web/a.py': '', 'src/__init__.py': ''}
        self.cases((('a source folder that is a package', text, {'src/billing/core.py': ''}, (1, 0, 0, 0)),
                    ('a project folder that is a package', text, {'svc/__init__.py': '', 'svc/pyproject.toml': '', 'svc/billing/core.py': ''}, (1, 0, 0, 0)),
                    ('an empty project file', text, {'svc/setup.py': '', 'svc/billing/core.py': ''}, (1, 0, 0, 0)),
                    ('nothing says so', text, {'svc/billing/core.py': ''}, (0, 0, 0, 0)),
                    ('only stubs', {'src/web/a.py': 'import billing\n'}, {'src/billing/__init__.pyi': ''}, (1, 0, 0, 0)),
                    ('the root, though it is a package', text, {'__init__.py': '', 'svc/x.py': '', 'billing/core.py': '', 'src/__init__.py': None}, (0, 0, 0, 0)),
                    ('stubs', text, {'src/billing/core.pyi': ''}, (1, 0, 0, 0)),
                    ('a stub reads', {'src/web/b.pyi': 'import billing.core\n'}, {'src/billing/core.py': ''}, (1, 0, 0, 0)),
                    ('a window program reads', {'src/web/b.pyw': 'import billing.core\n'}, {'src/billing/core.py': ''}, (1, 0, 0, 0)),
                    ('a package before a file', {'src/web/a.py': 'import billing\n'}, {'src/billing/__init__.py': '', 'src/billing.py': ''}, (1, 0, 0, 0)),
                    ('a file before a mere folder', {'src/web/a.py': 'import billing\n'}, {'src/billing/x.py': '', 'src/billing.py': ''}, (0, 0, 0, 0))), start, areas)
        for name, said in (('pyproject.toml', 'pythonpath = "apps/api libs/py"'), ('pytest.ini', 'pythonpath = "libs/py"'),
                           ('setup.py', 'setup(description="Billing\'s core", package_dir={"": "libs/py"})'), ('setup.py', 'find_packages("libs/py")'), ('setup.py', 'find_namespace_packages("libs/py")'),
                           ('setup.cfg', 'where: libs/py'), ('pyproject.toml', 'dev-mode-dirs = ["libs/py"]'),
                           ('setup.cfg', 'package_dir =\n    = libs/py\n'), ('setup.cfg', 'where = x,libs/py'),
                           ('pyproject.toml', '[tool.setuptools.package-dir]\n"" = "libs/py"'), ('pyproject.toml', 'packages = [{include = "x", from = "libs/py"}]')):
            with self.subTest(said=said):
                self.assertEqual(self.counts({'web/a.py': 'import storage.rows\n'}, {'libs/py/storage/rows.py': '', name: said},
                                             agreement({'web': MAY, 'libs/py': {}, 'lib': {}})), (1, 0, 0, 0))

    def test_relative_names_that_are_not_all_there(self):
        start = {'app/__init__.py': '', 'app/web/__init__.py': '', 'app/web/a.py': '', 'app/billing/__init__.py': ''}
        areas = {'app/web': {'may_use': {'rule': '2', 'areas': []}}, 'app/billing': {}}
        self.cases(((text, {'app/web/a.py': text + '\n'}, None, (listed, 0, 0, 0)) for text, listed in (
            ('from ..billing._fast import f', 1), ('from app.billing._fast import f', 1), ('from ..billing import pay', 1),
            ('from ..nothing import f', 0), ('from .....billing import f', 0), ('from . import f', 0), ('from .. import *', 0))), start, areas)
        # A project folder between the file and the root, and the rest of the file is read too.
        self.cases((('up to the root', {'web/a.py': 'from ..billing._fast import f\nimport billing.core\n'}, {'web/pyproject.toml': ''}, (1, 0, 0, 0)),
                    ('nothing there', {'web/a.py': 'from ..nothing import f\nimport billing.core\n'}, {'web/pyproject.toml': ''}, (1, 0, 0, 0)),
                    ('more dots than folders', {'web/a.py': 'from .....billing import core\n'}, None, (0, 0, 0, 0)),
                    ('it leads nowhere', {'web/x/a.py': 'from ..nothing import f\n'}, None, (0, 0, 0, 0))), areas={'web/x': MAY, 'web': MAY, 'lib': {}, 'billing': {}})
        self.assertEqual(self.said({'web/a.py': 'from ..billing._fast import f\nimport billing.core\n', 'web/pyproject.toml': ''})['items'][0]['references'], 2)
        parts = {'libs/a/pyproject.toml': '', 'libs/a/acme/x.py': '', 'libs/b/pyproject.toml': '', 'libs/b/acme/y.py': ''}
        self.cases(((text, {'libs/a/acme/x.py': text + '\n'}, None, (1, 0, 0, 0)) for text in (
            'from .y import z', 'from . import y', 'from acme.y import z', 'from acme import y')), parts, {'libs/a': {'may_use': {'rule': '2', 'areas': []}}, 'libs/b': {}})

    def test_a_file_that_cannot_be_parsed(self):
        """S-814 and S-828."""
        text = 'import billing.core\n'
        self.cases((('repaired', {'web/a.py': text + 'print("x")\n'}, {'web/a.py': text + 'print "x"\n'}, (0, 1, 0, 0)),
                    ('repaired, and one more', {'web/a.py': text + 'import admin.x\n'}, {'web/a.py': text + 'print "x"\n'}, (1, 1, 0, 0)),
                    ('broken, and one elsewhere', {'web/a.py': text + 'def (:\n', 'web/b.py': text}, {'web/a.py': text}, (1, 0, 0, 1)),
                    ('too much for the parser', {'web/a.py': 'x = ' + '-' * 200000 + '1\n'}, None, (0, 0, 0, 1)),
                    ('a script in UTF-16', {'web/a.ts': "import '../billing/core'".encode('utf-16')}, None, (0, 0, 0, 1)),
                    ('a notebook', {'web/a.ipynb': '{}', 'web/b.pyx': ''}, None, (0, 0, 0, 2))))

    def test_an_area_whose_folder_got_another_name(self):
        """S-815."""
        text, areas = 'import billing.core\n', {'web': MAY, 'lib': {}, 'billing': {}}
        agreed = agreement(areas)
        for number, path in ((2, 'ledger'), (0, 'site')):
            after = json.loads(json.dumps(agreed))
            after['areas'][number]['path'] = path
            now = {'billing/core.py': None, 'ledger/core.py': '', 'web/a.py': 'import ledger.core\n'} if number else {'web/a.py': None, 'site/a.py': text}
            with self.subTest(path=path):
                self.assertEqual(self.counts(now, {'web/a.py': text}, after, earlier=agreed), (0, 1, 0, 0))

        two = {f'billing/{one}/{name}': '' for one in ('one', 'two') for name in ('pyproject.toml', 'app/__init__.py', 'app/x.py')}
        after = json.loads(json.dumps(agreed))
        after['areas'][2]['path'] = 'ledger'
        now = {'web/a.py': None, 'web/b.py': 'import app.x\n', **dict.fromkeys(two), **{name.replace('billing', 'ledger'): '' for name in two}}
        self.assertEqual(self.counts(now, {'web/a.py': 'import app.x\n', **two}, after, earlier=agreed), (0, 1, 0, 0))

    def test_what_counts_as_new(self):
        text, tax = 'import billing.core\n', {'billing/tax.py': ''}
        inner = {'billing/core.py': None, 'billing/core/x.py': '', 'billing/core/__init__.py': ''}
        self.cases((('led nowhere before', {'later/core.py': '', 'web/a.py': 'import later.core\nx = 1\n'}, {'web/a.py': 'import later.core\n'}, (0, 1, 0, 0)),
                    ('of the same size', {'web/a.py': text}, {'web/a.py': '#mport billing.core\n'}, (1, 0, 0, 0)),
                    ('the same place', {'web/a.py': 'from billing import core\n'}, {'web/a.py': text}, (0, 1, 0, 0)),
                    ('written the same is not gone', {**inner, 'web/a.py': text + 'x = 1\n', 'web/b.py': text}, {'web/a.py': text}, (1, 1, 0, 0)),
                    ('to another file that was there', {'billing/one.py': None, 'web/a.py': 'import billing.two\n'},
                     {'billing/one.py': '', 'billing/two.py': '', 'web/a.py': 'import billing.one\n'}, (1, 0, 0, 0)),
                    ('to a new file, the old one stays', {'web/a.py': 'import billing.tax\n', **tax}, {'web/a.py': text}, (1, 0, 0, 0)),
                    ('a new name and a new reference', {'billing/core.py': None, 'billing/ledger.py': '', 'web/a.py': 'import billing.tax\n', 'web/b.py': 'import billing.ledger\n'},
                     {'web/b.py': text, **tax}, (1, 1, 0, 0)),
                    ('into another area', {'billing/core.py': None, 'admin/core.py': '', 'web/a.py': 'import admin.core\n'}, {'web/a.py': text}, (1, 0, 0, 0)),
                    ('two names on an old line', {'web/b.py': ''}, {'web/a.py': 'from billing import core, tax\n', **tax}, (0, 1, 0, 0)),
                    ('taken out in one area, written in another', {'web/b.py': 'x = 1\n', 'admin/b.py': text}, {'web/b.py': text}, (1, 0, 0, 0)),
                    ('what was a folder is a package', {'admin/util.py': '', 'web/b.py': 'import admin.util\n'}, {'admin/__init__.py': '', 'web/b.py': 'import admin\n'}, (1, 0, 0, 0)),
                    ('a stub beside it', {'web/a.py': None, 'web/b.py': text, 'billing/core.pyi': ''}, {'web/a.py': text}, (0, 1, 0, 0)),
                    ('a comment before', {'web/a.ts': "import '../billing/core'\n"}, {'web/a.ts': "// import '../billing/core'\n"}, (1, 0, 0, 0))),
                   areas={'web': MAY, 'lib': {}, 'billing': {}, 'admin': MAY, 'later': {}})

    def test_a_script_address_is_one_file_however_it_is_written(self):
        """S-817 and S-818."""
        start = {'web/a.ts': '', 'billing/index.ts': '', 'billing/core.ts': '', 'billing/types.d.ts': '', 'billing/x.svg': '', 'billing/old.ts': '', 'other.ts': ''}
        for one, other in (('', '/index.js'), ('', '/index'), ('', '/'), ('/types', '/types.d.ts'), ('/x.svg', '/x.svg?raw'), ('/core', '/core.js')):
            for first, second in ((one, other), (other, one)):
                with self.subTest(first=first, second=second):
                    text = "import a from '../billing{}'\n".format
                    self.assertEqual(self.counts({'web/a.ts': text(second)}, {'web/a.ts': text(first)}, start=start), (0, 1, 0, 0))
                    self.assertEqual(self.counts({'web/a.ts': None, 'web/b.ts': text(second)}, {'web/a.ts': text(first)}, start=start), (0, 1, 0, 0))
                    self.assertEqual(self.counts({'web/a.ts': '', 'web/b.ts': text(second), 'billing/old.ts': None}, {'web/a.ts': text('/old')}, start=start), (1, 0, 0, 0))
        self.assertEqual(self.counts({'web/a.ts': "import '../billing/'\n"}, {'billing.ts': ''}, start=start), (1, 0, 0, 0))
        web = {'may_use': {'rule': '2', 'areas': []}}
        for name, now, before, areas, wanted in (
                ('the index of the folder around', {'web/x/a.ts': "import '..'\n"}, {'web/index.ts': ''}, {'web': {}, 'web/x': web}, (1, 0, 0, 0)),
                ('and not a file beside that folder', {'web/x/a.ts': "import '..'\n"}, {'web/index.ts': '', 'web.ts': ''}, {'web': {}, 'web/x': web}, (1, 0, 0, 0)),
                ('the root', {'web/a.ts': "import '..'\n"}, {'index.ts': ''}, {'web': web, 'billing': {}}, (0, 0, 0, 0)),
                ('outside', {'web/a.ts': "import '../../billing/core'\n"}, {'billing/core.ts': ''}, {'web': web, 'billing': {}}, (0, 0, 0, 0)),
                ('two question marks', {'web/a.ts': "import '../billing/core?a?b'\n"}, {'billing/core.ts': '', 'web/a.ts': "import '../billing/core'\n"}, {'web': web, 'billing': {}}, (0, 1, 0, 0)),
                ('without an ending', {'web/a.ts': "import '../billing/core'\n", 'billing/core': ''}, {'billing/core.ts': '', 'web/a.ts': "import '../billing/core.ts'\n"}, {'web': web, 'billing': {}}, (1, 0, 0, 0))):
            with self.subTest(name=name):
                self.assertEqual(self.counts(now, before, agreement(areas), {}), wanted)
        self.assertEqual(self.counts({'web/a.ts': "import '../billing/index'\n"}, {'web/a.ts': "import '../billing'\n", 'billing/index.d.ts': ''}), (0, 1, 0, 0))
        for suffix, instead in (('.js', '.tsx'), ('.jsx', '.tsx'), ('.mjs', '.mts'), ('.cjs', '.cts')):
            with self.subTest(suffix=suffix):
                self.assertEqual(self.counts({'web/a.ts': None, 'web/b.ts': f"import '../billing/new{suffix}'"}, {'web/a.ts': "import '../billing/new'", f'billing/new{instead}': ''},
                                             start=start), (0, 1, 0, 0))

    def test_the_ways_to_write_an_address(self):
        """S-816."""
        listed = ('const a = import(/* webpackChunkName: "core" */ \'../billing/core\')', "import(\n /* @vite-ignore */\n '../billing/core'\n)", 'import(`../billing/core`)',
                  "import a from // why\n '../billing/core'", "import a from'../billing/core'", "require ('../billing/core')", "module.require('../billing/core')",
                  "x = [...require('../billing/core')]", 'throw Error("Nothing to import ".concat(n));var c=require("../billing/core")',
                  "import { a, // don't\n b as c } from '../billing/core'", 'import { "a-b" as c } from \'../billing/core\'', "import type { T } from '../billing/core'",
                  "export * as x from '../billing/core'", "import x = require('../billing/core')", 'const r = /"/, z = require(\'../billing/core\')',
                  "const n = i++ / 2, z = require('../billing/core')", "import { $a } from '../billing/core'", "import $ from '../billing/core'", "import(/* a\n b */ '../billing/core')", "import a from /* one **/ /* two */ '../billing/core'")
        passed = ("<p>Take it from '../billing/core' please</p>", "loader.require('../billing/core')", "$require('../billing/core')", "from('../billing/core')",
                  'import(`../billing/${a}`)', "x.from '../billing/core'", "amodule.require('../billing/core')", "reimport '../billing/core'",
                  "this.#import('../billing/core')", "import(/* why */ url)\nconst names = [/* the main one */ '../billing/core']",
                  "// const a = import('../billing/core')\nconst b = <p>x</p>", "/**\n * @type {import('../billing/core').T}\n */\nconst b = <p>x</p>")
        for total, texts in ((1, listed), (0, passed)):
            for text in texts:
                with self.subTest(text=text):
                    self.assertEqual(self.counts({'web/a.tsx': text, 'billing/core.ts': ''}), (total, 0, 0, 0))
        for name in ('web/a.cts', 'web/a.jsx', 'web/a.cjs', 'web/a.js', 'web/a.mts'):
            with self.subTest(name=name):
                self.assertEqual(self.counts({name: "import '../billing/core'", 'billing/core.ts': ''}), (1, 0, 0, 0))
        self.assertEqual(self.counts({'web/a.ts': '''const s = "import('../billing/core')"''', 'billing/core.ts': ''}), (0, 0, 0, 0))
        there = "const B = <p>Don{}t</p>; const C = import('../billing/core')"  # in the base only the apostrophe hides it
        self.assertEqual(self.counts({'web/a.tsx': there.format('')}, {'web/a.tsx': there.format("'"), 'billing/core.ts': ''}), (0, 1, 0, 0))
        said = self.said({'web/a.js': "require('../billing/core')\rimport(\r'../billing/core')\r", 'billing/core.ts': ''})
        self.assertEqual([place['line'] for place in said['items'][0]['examples']], [1, 3])
        self.assertEqual(self.counts({'web/a.tsx': "import '../billing/core'\nconst a = <p>`</p>", 'billing/core.ts': ''}), (1, 0, 0, 0))
        self.assertEqual(self.counts({'web/a.tsx': "const A = <p>Don't</p>; const B = lazy(() => import('../billing/core'))", 'billing/core.ts': ''}), (0, 0, 1, 0))

    def test_comments_after_the_word_do_not_make_it_slow(self):
        """S-823. In a process of its own, as a wrong pattern would not come to an end."""
        texts = ('/' * 80 + '\n// What we import\n' + '/' * 80 + "\nimport a from '../lib/text'\n",
                 'import(/* why */ url)\n' + '/* ----- */\n/* Part */\n/* ----- */\nexport const a = 1\n' * 40, '// Kept apart from\n' + '// some words \n' * 60)
        code = ('import runpy, sys\nsys.dont_write_bytecode = True\nspoken = runpy.run_path(sys.argv[1])["SPOKEN"]\n'
                'print([len(list(spoken.finditer(text))) for text in eval(sys.stdin.read())])')
        ran = subprocess.run([sys.executable, '-X', 'utf8', '-c', code, str(ROOT / 'project-wiki/scripts/area_references.py')], input=repr(texts),
                             capture_output=True, encoding='utf-8', timeout=30)
        self.assertEqual(ran.stdout.strip(), '[1, 0, 0]', ran.stderr)

    def test_outer_areas_unknown_names_and_exceptions(self):
        start = {'a/b/c/m.py': '', 'lib/t.py': '', 'libs/src/billing/core.py': ''}
        rule = lambda *names: {'may_use': {'rule': '2', 'areas': list(names)}}
        areas = {'a': rule('lib'), 'a/b': rule('libs', 'nobody'), 'a/b/c': {}, 'lib': {}, 'libs': {}, 'libs/src/billing': {}}
        text = {'a/b/c/m.py': 'import billing.core\n'}
        self.assertEqual(self.counts(text, start=start, agreed=agreement(areas)), (0, 0, 0, 0))
        areas['a/b'] = rule('lib')
        made = {'rule': '2', 'path': 'a', 'may_use': 'libs', 'reason': 'x', 'agreed': '2026-12-01'}
        for exceptions, wanted, named in (([made], 0, {}), ([{**made, 'may_use': 'nobody'}], 1, {}),
                                          ([{**made, 'until': '2026-12-02'}, {**made, 'until': '2026-12-03'}], 1, {'exception_over': [1, 2]}),
                                          ([{**made, 'agreed': '', 'until': '2026-12-02'}], 1, {'exception_not_agreed': [1]})):
            with self.subTest(exceptions=exceptions):
                said = self.said(text, start=start, agreed=agreement(areas, exceptions=exceptions))
                self.assertEqual((said['total'], {key: value for item in said['items'] for key, value in item.items() if key.startswith('exception')}), (wanted, named))
        quiet = {'a': rule('lib'), 'a/b': {}, 'a/b/c': {}, 'lib': {}, 'libs': {}}  # two areas say nothing, the third one out does
        self.assertEqual(self.counts(text, start=start, agreed=agreement(quiet)), (1, 0, 0, 0))
        said = self.said({'web/x/a.py': ''}, agreed=agreement({'web': MAY, 'web/x': {}, 'lib': {}}))
        self.assertEqual(said['areas_without_rule'], 1)

    def test_what_the_list_says(self):
        self.assertEqual(self.counts({'web/a.py': 'import billing.core, admin.x\n'}), (2, 0, 0, 0))
        text = 'import billing.core\n'
        said = self.said({'web/a.py': text, 'web/old/b.py': text}, agreed=agreement(exceptions=[{**EXCEPTION, 'until': '2026-12-02'}]))
        self.assertEqual([(item['references'], item.get('exception_over')) for item in said['items']], [(1, None), (1, [1])])
        said = self.said({'web/a.py': '\n' + text * 2}, {'web/a.py': text})
        self.assertEqual((said['already_there'], said['items'][0]['examples']), (1, [{'path': 'web/a.py', 'line': 3}]))
        said = self.said({'web/a.py': 'import billing.tax\n', 'web/b.py': text, 'billing/tax.py': ''})
        self.assertEqual([place['path'] for place in said['items'][0]['examples']], ['web/a.py', 'web/b.py'])
        many = [f'b{number:02}' for number in range(11)]
        said = self.said({'web/a.py': ''.join(f'import {name}.x\n' for name in many), **{f'{name}/x.py': '' for name in many}},
                         agreed=agreement({'web': MAY, 'lib': {}, **{name: {} for name in many}}))
        self.assertEqual((said['total'], len(said['items'])), (11, 10))
        said = self.said({'.git': 'gitdir: nowhere\n'})
        self.assertEqual((said['status'], 'note' in said), ('incomplete', False))
        shutil.rmtree(self.root / 'before')
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            wiki.main(['check', '--root', str(self.root / 'now'), '--base-root', str(self.root / 'before')])
        self.assertEqual(json.loads(output.getvalue())['structure_agreement']['references'], {'status': 'no_base_tree'})

    def test_the_result_of_check_does_not_change(self):
        self.said({'web/a.py': 'import billing.core\n'})
        said = []
        for areas in ({'web': MAY, 'lib': {}, 'billing': {}, 'admin': {}, 'docs': {}}, {'web': {}, 'lib': {}, 'billing': {}, 'admin': {}, 'docs': {}}):
            (self.root / 'now/.project-wiki/structure.json').write_text(json.dumps(agreement(areas)), encoding='utf-8')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = wiki.main(['check', '--root', str(self.root / 'now'), '--base-root', str(self.root / 'before')])
            report = json.loads(output.getvalue())
            said.append((code, report['ready'], report['structure_agreement']['references']['total']))
        self.assertEqual((said[0][:2], said[0][2], said[1][2]), (said[1][:2], 1, 0))

    def test_many_packages_do_not_make_it_slow(self):
        """S-819 and S-822, with the functions called directly. Looks are counted beside the time, as they are the same on every machine."""
        reading = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/area_references.py'))
        lines = ''.join(f'from ext{number} import a, b, c\n' for number in range(20)).encode()
        files = {f'libs/p{one}/{name}': data for one in range(300) for name, data in (
            ('pyproject.toml', b''), (f'src/p{one}/__init__.py', b''), *((f'src/p{one}/m{two}.py', lines) for two in range(10)))}
        looked, begun = [], time.monotonic()

        class Reader:
            read = staticmethod(files.get)
        tree = reading['Tree'](set(files), Reader, bytes.decode, None)
        find = tree.find
        tree.find = lambda *given: looked.append(given) or find(*given)
        self.assertTrue(all(tree.references(name) is not None for name in files if name.endswith('.py')))
        self.assertEqual(looked, [])
        self.assertLess(time.monotonic() - begun, 60)
        self.assertIsNone(reading['Tree']({'web/b.py'}, Reader, bytes.decode, None).references('web/b.py'))  # Git knows it and it is not on the disk
        for error in (RecursionError, MemoryError):  # which code is too deep differs by version and system
            with patch.object(ast, 'parse', side_effect=error):
                self.assertIsNone(reading['Tree'](set(files), Reader, bytes.decode, None).references('libs/p0/src/p0/m0.py'))
        # Every package has a folder `tests` and its own files import from it: a place is looked at once for each name.
        files.clear()
        begun = time.monotonic()
        files.update({f'libs/p{one}/{name}': data for one in range(30) for name, data in (
            ('pyproject.toml', b''), ('tests/__init__.py', b''), ('tests/helpers.py', b''), *((f'tests/test_{two}.py', b'from tests.helpers import a\n' * 5) for two in range(10)))})
        tree = reading['Tree'](set(files), Reader, bytes.decode, None)
        find = tree.find
        tree.find = lambda *given: looked.append(given) or find(*given)
        self.assertEqual({len(tree.references(name)) for name in files if '/test_' in name}, {5})
        self.assertLessEqual(len(looked), 30 * 30 * 2)
        self.assertLess(time.monotonic() - begun, 10)


if __name__ == '__main__':
    unittest.main()
