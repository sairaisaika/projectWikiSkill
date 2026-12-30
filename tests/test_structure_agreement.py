"""R-30, R-31, T-94 and T-95: `check` lists what is wrong or missing in the structure agreement of a project and the
added files it does not allow for (S-669 to S-688, S-726 to S-734 and S-764 to S-779 in docs/wiki/sdd-roadmap.md)."""
import contextlib
import copy
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
import os
import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('agreement_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

AGREEMENT = '.project-wiki/structure.json'
FILES = {'src/api/a.py': 'def total(cart):\n    return 1\n', 'src/b.py': 'B = 1\n', 'tests/test_a.py': 'A = 1\n',
         'docs/wiki/billing.md': '# Billing\n\n## Total\n\nText.\n', 'README.md': '# Demo\n'}
MANIFEST = {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
    {'id': 'billing', 'title': 'billing total', 'aliases': [], 'kind': 'behavior', 'boundary': 'test',
     'evidence': {'implementation': 'implemented'}, 'docs': ['docs/wiki/billing.md#total'],
     'sources': [{'id': 'total', 'role': 'implementation', 'reason': 'the total', 'path': 'src/api/a.py', 'symbol': 'total'}],
     'rules': [{'id': 'one-total', 'statement': 'The total is computed in one place.', 'source_ids': ['total']}]}]}


def rule(number, **more):
    return {'id': str(number), 'statement': f'Rule {number}.', 'basis': ['docs/wiki/billing.md#total'],
            'held_by': ['tests/test_a.py'], **more}


def area(path, **more):
    return {'name': path.replace('/', '-'), 'path': path, 'holds': 'what belongs here', 'new': ['**'], **more}


reader = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/structure.py'))
AN_EXCEPTION = {'rule': '2', 'path': 'src/api', 'may_use': 'docs', 'reason': 'History.', 'agreed': '2026-12-01'}
GOOD = {'rules': [rule(1), rule(2)], 'areas': [area('src'), area('tests'), area('docs')]}


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name, content in FILES.items():
            self.put(name, content)
        self.put('docs/wiki/routes.json', json.dumps(MANIFEST))

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def call(self, *args):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = wiki.main([args[0], '--root', str(self.root), *args[1:]])
        return code, output.getvalue(), errors.getvalue()

    def check(self, **changed):
        """The exit code of `check` and what it says of the agreement, for the good one with the given parts replaced."""
        self.put(AGREEMENT, json.dumps({**copy.deepcopy(GOOD), **changed}))
        self.call('build')
        code, output, _ = self.call('check')
        self.output = output
        return code, json.loads(output)['structure_agreement']

    def listed(self, **changed):
        code, said = self.check(**changed)
        self.assertEqual((code, said['status'], said['total']), (0, 'read', len(said['items'])), said)
        self.assertIn('references/structure-agreement.md', said['note'])
        return said['items']

    def one(self, kind, **changed):
        items = self.listed(**changed)
        self.assertEqual([item['kind'] for item in items], [kind], items)
        return items[0]


class Agreement(Case):
    def test_check_reads_the_structure_agreement(self):
        """An agreement with nothing wrong is read, and nothing is listed."""
        self.assertEqual(self.listed(), [])

    def test_an_area_whose_path_is_missing(self):
        """S-669."""
        found = self.one('path_missing', areas=[area('gone'), *GOOD['areas']])
        self.assertEqual((found['number'], found['area'], found['path']), (1, 'gone', 'gone'))
        self.one('path_missing', areas=[*GOOD['areas'], area('README.md')])  # a file is no folder

    def test_two_areas_with_one_path(self):
        """S-670: both are named, however the path is written."""
        for path in ('src', 'src/', './src'):
            found = self.one('same_path', areas=[*GOOD['areas'], {**area('src'), 'name': 'second', 'path': path}])
            self.assertEqual((found['areas'], found['numbers'], found['path']), (['src', 'second'], [1, 4], 'src'))

    def test_an_area_inside_another(self):
        """S-671: nothing is listed, and a file belongs to the area with the longer path."""
        areas = [*GOOD['areas'], area('src/api')]
        self.assertEqual(self.listed(areas=areas), [])
        self.assertEqual([reader['area_of'](areas, name)['path'] for name in ('src/api/a.py', 'src/b.py', 'src/apis/c.py')],
                         ['src/api', 'src', 'src'])
        self.assertIsNone(reader['area_of'](areas, 'README.md'))

    def test_a_top_level_folder_without_an_area(self):
        """S-672."""
        found = self.one('folder_without_area', areas=GOOD['areas'][:2])
        self.assertEqual((found['number'], found['path']), (1, 'docs'))
        self.assertEqual([item['path'] for item in self.listed(areas=[])], ['docs', 'src', 'tests'])
        self.assertEqual(self.listed(areas=[area('src/api'), *GOOD['areas'][1:]]), [])  # an area lies in it

    def test_a_folder_without_a_file(self):
        """S-734: Git does not keep it, so it needs no area; one whose only file lies in a hidden folder does."""
        (self.root / 'empty/inside').mkdir(parents=True)
        self.put('assets/.config/settings.json', '{}')
        self.assertEqual([item['path'] for item in self.listed()], ['assets'])

    def test_a_folder_git_ignores(self):
        """S-731: it is no part of the project; one that is only new is."""
        for name in ('.gitignore', 'bin/a.exe', 'fresh/a.py'):
            self.put(name, 'bin/\n')
        self.assertEqual([item['path'] for item in self.listed()], ['bin', 'fresh'])  # without Git nothing says so
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.assertEqual([item['path'] for item in self.listed()], ['fresh'])
        subprocess.run(['git', '-C', str(self.root), 'add', '-f', 'bin/a.exe'], check=True)
        self.assertEqual([item['path'] for item in self.listed()], ['bin', 'fresh'])  # Git tracks a file in it

    def test_a_rule_without_a_basis(self):
        """S-673."""
        for basis in ({}, {'basis': []}):
            bare = {name: value for name, value in rule(3).items() if name != 'basis'}
            self.assertEqual(self.one('rule_without_basis', rules=[rule(1), rule(2), {**bare, **basis}])['rule'], '3')

    def test_a_basis_that_is_missing(self):
        """S-673: a basis that points to nothing is none."""
        self.assertEqual(self.one('rule_without_basis', rules=[rule(1, basis=['docs/gone.md'])])['rule'], '1')
        self.assertEqual(self.listed(rules=[rule(1, basis=['docs/gone.md', 'docs/wiki/billing.md'])]), [])

    def test_more_rules_than_the_default(self):
        """S-674, with the number right below it."""
        self.assertEqual(self.listed(rules=[rule(n) for n in range(1, 8)]), [])
        found = self.one('too_many_rules', rules=[rule(n) for n in range(1, 9)])
        self.assertEqual((found['count'], found['limit']), (8, 7))

    def test_more_areas_than_the_default(self):
        """S-674 for areas: nine beside each other are allowed, and an area inside another is counted on its own level."""
        for number in range(8):
            self.put(f'src/part{number}/a.py', '')
        inner = [area(f'src/part{number}') for number in range(8)]
        self.assertEqual(self.listed(areas=[*GOOD['areas'], *inner, area('src/api')]), [])
        self.put('src/part8/a.py', '')
        found = self.one('too_many_areas', areas=[*GOOD['areas'], *inner, area('src/api'), area('src/part8')])
        self.assertEqual((found['count'], found['limit'], found['inside']), (10, 9, 'src'))

    def test_a_limit_the_project_states(self):
        """S-675: with its reason; without one the default stays."""
        rules = [rule(n) for n in range(1, 9)]
        self.assertEqual(self.listed(rules=rules, limits={'rules': 10, 'reason': 'Two products share the repository.'}), [])
        for limits in ({'rules': 10}, {'rules': 10, 'reason': ' '}, {'areas': 12, 'reason': 'Two products.'}):
            self.assertEqual(self.one('too_many_rules', rules=rules, limits=limits)['limit'], 7)
        self.assertEqual(self.one('too_many_areas', limits={'areas': 2, 'reason': 'Small.'})['limit'], 2)

    def test_an_agreement_that_cannot_be_read(self):
        """S-676: one item, and every other part of the answer is what it is without an agreement."""
        self.call('build')
        without = self.call('check')
        def with_part(part, *entries):
            return json.dumps({**GOOD, part: list(entries)})
        big = json.dumps({**GOOD, 'limits': {'reason': 'x' * reader['LARGEST']}})
        for text, where, said_why in (
                (json.dumps(GOOD)[:-1], {}, 'line 1 column'), ('[]', {}, 'must be an object'), ('{"areas": 3}', {}, 'areas must be a list'),
                ('{"areas": [], "areas": []}', {}, 'twice'), ('{"zones": []}', {}, 'must be an object'), ('[' * 100000, {}, ''),
                (big, {}, 'larger than'),
                (with_part('areas', {'name': 'src'}), {'part': 'areas', 'number': 1}, 'areas 1 lacks holds, path'),
                (with_part('areas', area('src'), area('../out')), {'part': 'areas', 'number': 2}, 'path of areas 2'),
                *((with_part('areas', area(path)), {'part': 'areas', 'number': 1}, 'path of areas 1')
                  for path in ('src\\api', '/src', '.', '..', 'C:/src', '//host/share/x')),
                *((with_part('rules', rule(1, basis=[path])), {'part': 'rules', 'number': 1}, 'basis of rules 1')
                  for path in ('#total', '.', '../other/a.md', 'C:/a.md', '//host/share/a.md')),
                (with_part('rules', rule(1, held_by=['../../x'])), {'part': 'rules', 'number': 1}, 'held_by of rules 1'),
                (with_part('rules', rule(1, held_by='tests')), {'part': 'rules', 'number': 1}, 'must be a list'),
                (with_part('rules', rule(1, statement=3)), {'part': 'rules', 'number': 1}, 'statement of rules 1'),
                (with_part('rules', rule(1, statement=' ')), {'part': 'rules', 'number': 1}, 'one line of text'),
                (with_part('rules', rule(1, statement='a\nb')), {'part': 'rules', 'number': 1}, 'one line of text'),
                (with_part('rules', rule(1, heldby=[])), {'part': 'rules', 'number': 1}, 'does not know heldby'),
                (with_part('rules', 'one'), {'part': 'rules', 'number': 1}, 'must be an object'),
                (with_part('rules', rule(1), rule(1)), {}, 'two rules have the same id'),
                (with_part('areas', area('src'), {**area('tests'), 'name': 'src'}), {}, 'two areas have the same name'),
                (with_part('areas', area('src', may_use=['docs'])), {'part': 'areas', 'number': 1}, 'may_use of areas 1'),
                (with_part('areas', area('src', public='no')), {'part': 'areas', 'number': 1}, 'true or false'),
                (with_part('exceptions', {**AN_EXCEPTION, 'path': '../out'}), {'part': 'exceptions', 'number': 1}, 'path of exceptions 1'),
                (with_part('kept_apart', {'name': 'f', 'paths': ['../x'], 'reason': 'r'}), {'part': 'kept_apart', 'number': 1}, 'paths of kept_apart 1'),
                *((json.dumps({**GOOD, 'limits': {**limit, 'reason': 'r'}}), {}, 'limits holds')
                  for limit in ({'rules': 0}, {'rules': True}, {'rules': '9'}, {'zones': 3}))):
            self.put(AGREEMENT, text)
            code, output, _ = self.call('check')
            report = json.loads(output)
            said = report.pop('structure_agreement')
            self.assertEqual((said['status'], said['total'], [item['kind'] for item in said['items']]),
                             ('unreadable', 1, ['unreadable']), text[:200])
            item, = said['items']
            self.assertIn(said_why, item['error'])
            self.assertEqual({name: item[name] for name in item if name in ('part', 'number')}, where, text[:200])
            self.assertIn('note', said)
            self.assertEqual((code, report), (without[0], json.loads(without[1])), text[:200])

    def test_an_agreement_that_is_no_file(self):
        """S-676: a folder in its place; a byte order mark, and a file of the largest size, are read."""
        (self.root / AGREEMENT).mkdir(parents=True)
        self.call('build')
        self.assertEqual(json.loads(self.call('check')[1])['structure_agreement']['status'], 'unreadable')
        (self.root / AGREEMENT).rmdir()
        for text in ('\ufeff' + json.dumps(GOOD), json.dumps(GOOD).ljust(reader['LARGEST'])):
            self.put(AGREEMENT, text)
            self.assertEqual(json.loads(self.call('check')[1])['structure_agreement']['status'], 'read')

    def test_a_folder_that_cannot_be_listed(self):
        """S-726: a path below it counts as missing, and `check` goes on."""
        listed = os.scandir

        def refused(path='.'):
            if Path(path).name == 'locked':
                raise PermissionError(13, 'denied')
            return listed(path)
        self.put('src/locked/x/a.py', '')
        with patch.object(os, 'scandir', refused):
            found = self.one('path_missing', areas=[*GOOD['areas'], area('src/locked/x')])
        self.assertEqual(found['path'], 'src/locked/x')
        deep = '/'.join(['x'] * 5000)
        self.assertEqual(self.one('path_missing', areas=[*GOOD['areas'], area(deep)])['path'], deep)

    def test_the_case_of_a_path_counts(self):
        """S-727: on every system a path is there only as it is written."""
        found = self.listed(areas=[area('SRC'), *GOOD['areas'][1:]], rules=[rule(1, held_by=['tests/Test_a.py', 'Tests/test_a.py'])])
        self.assertEqual([(item['kind'], item['path']) for item in found],
                         [('held_by_missing', 'tests/Test_a.py'), ('held_by_missing', 'Tests/test_a.py'),
                          ('path_missing', 'SRC'), ('folder_without_area', 'src')])

    def test_a_project_without_an_agreement(self):
        """S-677: no command says more than it does without the reader."""
        self.call('build')
        commands = (('find', 'billing total'), ('find', 'zebra'), ('query', 'billing total'), ('query', 'zebra'), ('list',),
                    ('context', '--file', 'src/api/a.py'), ('context', '--file', 'src/b.py'), ('build',), ('check',),
                    ('check', '--base-root', str(self.root)))
        now = [self.call(*command) for command in commands]
        self.assertNotIn('structure_agreement', ''.join(output for _, output, _ in now))
        with patch.object(wiki, 'structure_agreement', lambda *args: None):
            self.assertEqual([self.call(*command) for command in commands], now)

    def test_a_private_name_in_a_path(self):
        """S-678: the area is named by its place in the list, and the name is printed nowhere."""
        names = self.root.parent / f'{self.root.name}-names.txt'
        names.write_text('acme-internal\n', encoding='utf-8')
        self.addCleanup(names.unlink)
        stated = {**MANIFEST, 'repository': {'visibility': 'public', 'observed_at': '2026-12-01', 'basis': 'the repository page'}}
        self.put('docs/wiki/routes.json', json.dumps(stated))
        self.put(AGREEMENT, json.dumps({**GOOD, 'areas': [*GOOD['areas'], area('src/acme-internal')]}))
        with patch.dict(os.environ, {'PROJECT_WIKI_PRIVATE_NAMES': str(names)}):
            self.call('build')
            _, output, _ = self.call('check')
        said = json.loads(output)['structure_agreement']
        self.assertEqual([(item['kind'], item['number']) for item in said['items']], [('path_missing', 4)])
        self.assertNotIn('acme-internal', output)
        self.put('acme-internal/a.py', '')
        for changed, expected in (({}, {'kind': 'folder_without_area', 'number': 1}),
                                  ({'rules': [rule(1), {**rule(2), 'acme-internal': 1}]}, {'kind': 'unreadable', 'part': 'rules', 'number': 2}),
                                  ({'areas': [*GOOD['areas'], {**area('src'), 'name': 'acme-internal'}]},
                                   {'kind': 'same_path', 'numbers': [1, 4]})):
            with patch.dict(os.environ, {'PROJECT_WIKI_PRIVATE_NAMES': str(names)}):
                _, said = self.check(**changed)
            self.assertEqual({name: said['items'][0].get(name) for name in expected}, expected)
            self.assertNotIn('acme-internal', self.output)

    def test_a_check_that_is_said_to_hold_a_rule_and_is_missing(self):
        """S-679."""
        found = self.one('held_by_missing', rules=[rule(1), rule(2, held_by=['tests/test_gone.py'])])
        self.assertEqual((found['number'], found['rule'], found['path']), (2, '2', 'tests/test_gone.py'))
        self.one('held_by_missing', rules=[rule(1, held_by=['tests/test_a.py', 'tests/test_gone.py'])])

    def test_rules_nothing_holds(self):
        """S-680: counted, not listed as a mistake; a rule that does not say is one."""
        code, said = self.check(rules=[rule(1), rule(2), rule(3), rule(4, held_by=[]), rule(5, held_by=[])])
        self.assertEqual((code, said['items'], said['rules_nothing_holds']), (0, [], 2))
        silent = {name: value for name, value in rule(1).items() if name != 'held_by'}
        code, said = self.check(rules=[rule(2), silent])
        self.assertEqual([(item['kind'], item['rule'], item['number']) for item in said['items']], [('held_by_not_said', '1', 2)])
        self.assertEqual(said['rules_nothing_holds'], 0)

    def test_an_exception_to_no_rule(self):
        """S-681."""
        found = self.one('exception_without_rule', rules=[rule(n) for n in range(1, 6)],
                         exceptions=[AN_EXCEPTION, {**AN_EXCEPTION, 'rule': '9'}])
        self.assertEqual((found['number'], found['rule'], found['path']), (2, '9', 'src/api'))

    def test_an_exception_nobody_agreed_to(self):
        """S-682: no date, one that is none, or one that is still to come everywhere."""
        earliest, latest = reader['days_in_use']()
        for day in (None, '', 'yes', 5, '20261201', '2026-13-01', '2999-01-01', str(latest + timedelta(days=1))):
            open_one = {name: value for name, value in {**AN_EXCEPTION, 'agreed': day}.items() if value is not None}
            self.assertEqual(self.one('exception_not_agreed', exceptions=[open_one])['rule'], '2', day)
        self.assertEqual(self.listed(exceptions=[AN_EXCEPTION, {**AN_EXCEPTION, 'agreed': str(latest)}]), [])

    def test_the_days_in_use(self):
        """S-728: the first is the date where the day ends last, the second where it begins first."""
        def there(hours):
            return datetime.now(timezone(timedelta(hours=hours))).date()
        before = there(-12), there(14)
        self.assertIn(reader['days_in_use'](), (before, (there(-12), there(14))))

    def test_an_exception_that_is_over(self):
        """S-728: its last day still counts; the day after, and a text that is no date, are listed."""
        earliest, latest = reader['days_in_use']()
        for day in ('soon', '2027-02-30', 5, '2026-12-02', str(earliest - timedelta(days=1))):
            found = self.one('exception_over', exceptions=[{**AN_EXCEPTION, 'until': day}])
            self.assertEqual((found['number'], found['until']), (1, day))
        self.assertEqual(self.listed(exceptions=[{**AN_EXCEPTION, 'until': str(earliest)}]), [])
        both = self.listed(exceptions=[{**AN_EXCEPTION, 'agreed': '', 'until': '2026-12-02'}])
        self.assertEqual([(item['kind'], item.get('until')) for item in both], [('exception_not_agreed', None), ('exception_over', '2026-12-02')])

    def test_a_name_the_agreement_does_not_hold(self):
        """S-729: a mistyped area or rule is listed wherever one entry names another."""
        for areas, exceptions, part, name in (
                ([area('src', may_use={'rule': '1', 'areas': ['tests', 'dosc']}), *GOOD['areas'][1:]], [], 'areas', 'dosc'),
                ([area('src', may_use={'rule': '7', 'areas': ['docs']}), *GOOD['areas'][1:]], [], 'areas', '7'),
                (GOOD['areas'], [{**AN_EXCEPTION, 'may_use': 'dosc'}], 'exceptions', 'dosc')):
            found = self.one('name_unknown', areas=areas, exceptions=exceptions)
            self.assertEqual((found['part'], found['number'], found['name']), (part, 1, name))
        self.assertEqual(self.listed(areas=[area('src', may_use={'rule': '1', 'areas': []}), *GOOD['areas'][1:]]), [])

    def test_a_path_that_is_gone_elsewhere(self):
        """S-730: the path of an exception and of functions kept apart."""
        apart = {'name': 'total', 'paths': ['src/api/a.py', 'src/gone.py'], 'reason': 'Two laws.'}
        for changed, part, path in (({'exceptions': [{**AN_EXCEPTION, 'path': 'src/gone'}]}, 'exceptions', 'src/gone'),
                                    ({'kept_apart': [apart]}, 'kept_apart', 'src/gone.py')):
            found = self.one('path_missing', **changed)
            self.assertEqual((found['part'], found['number'], found['path']), (part, 1, path))

    def test_the_example_of_the_page_can_be_read(self):
        """Every field the page names is one the reader knows."""
        page = (ROOT / 'project-wiki/references/structure-agreement.md').read_text(encoding='utf-8')
        self.put(AGREEMENT, page.split('```json\n')[1].split('```')[0])
        found = reader['read'](self.root)
        for part, (needed, optional) in reader['PARTS'].items():
            self.assertEqual(set().union(*found[part]) - {'number'}, needed | optional, part)
        for kind in ('unreadable', 'path_missing', 'same_path', 'folder_without_area', 'rule_without_basis', 'held_by_missing',
                     'held_by_not_said', 'too_many_rules', 'too_many_areas', 'exception_without_rule', 'exception_not_agreed',
                     'exception_over', 'name_unknown'):
            self.assertIn(f'`{kind}`', page)

    def test_the_agreement_stands_beside_the_rest(self):
        """R-30: with a base tree, with the links of a page and in a report with errors; no other command prints it."""
        areas = [*GOOD['areas'], area('gone')]
        self.check(areas=areas)
        base = self.root.parent / f'{self.root.name}-base'
        shutil.copytree(self.root, base)
        self.addCleanup(shutil.rmtree, base)
        for more in (('--base-root', str(base)), ('--authored-page', 'docs/wiki/billing.md'), ()):
            if not more:
                self.put('src/api/a.py', 'def other():\n    return 1\n')
            code, output, _ = self.call('check', *more)
            report = json.loads(output)
            self.assertEqual((code, report['structure_agreement']['total']), (0 if more else 1, 1), more)
            self.assertEqual('authored_links' in report, '--authored-page' in more)
        self.assertNotIn('structure_agreement', self.call('build')[1])

    def test_a_project_without_a_manifest(self):
        """S-732: the answer that names the missing manifest and its exit code stay, with the agreement beside them."""
        self.check(areas=[*GOOD['areas'], area('gone')])
        (self.root / 'docs/wiki/routes.json').unlink()
        code, output, _ = self.call('check')
        report = json.loads(output)
        said = report.pop('structure_agreement')
        self.assertEqual((code, report['error_code'], [item['kind'] for item in said['items']]), (2, 'helper_manifest_missing', ['path_missing']))
        self.assertNotIn('structure_agreement', self.call('build')[1])
        names = self.root / 'names.txt'
        names.write_text('gone\n', encoding='utf-8')
        with patch.dict(os.environ, {'PROJECT_WIKI_PRIVATE_NAMES': str(names)}):
            self.assertNotIn('gone', self.call('check')[1])  # no manifest says that the name may be printed
        (self.root / AGREEMENT).unlink()
        self.assertEqual((code, report), (2, json.loads(self.call('check')[1])))

    def test_a_long_list_is_cut_and_counted(self):
        """The format page: every part states its total and prints at most ten."""
        _, said = self.check(rules=[], areas=[*GOOD['areas'], *(area(f'gone{n}/x') for n in range(12))])
        self.assertEqual((said['total'], len(said['items'])), (13, 10))  # twelve paths, and one level with fifteen areas


class Additions(Case):
    """What a branch adds, held against the agreement."""
    def setUp(self):
        super().setUp()
        self.areas = [area('plugins', new=['*/**']), *GOOD['areas']]
        self.put('plugins/first/a.py', '')
        self.put('README.md', 'x')

    def grow(self, *names, areas=None, gone=(), expected=0):
        """What `check` says of the additions when the tree as it is now is the base and NAMES come and GONE go."""
        base = self.root.parent / f'{self.root.name}-base'
        self.addCleanup(shutil.rmtree, base, True)
        shutil.rmtree(base, True)
        self.put(AGREEMENT, json.dumps({**GOOD, 'areas': self.areas if areas is None else areas}))
        self.call('build')
        shutil.copytree(self.root, base)
        for name in gone:
            (self.root / name).unlink()
        for name in names:
            self.put(name, name)
        code, self.output, _ = self.call('check', '--base-root', str(base))
        said = json.loads(self.output)['structure_agreement']
        self.assertEqual((code, said['status']), (expected, 'read'), said)
        self.said = said
        return said['additions']

    def listed(self, *names, **how):
        found = self.grow(*names, **how)
        self.assertEqual((found['status'], found['total']), ('compared', len(found['items'])), found)
        return found['items']

    def test_additions_are_held_against_the_agreement(self):
        """S-683: a file put straight into the area, where the agreement wants a folder for each."""
        self.assertEqual(self.listed(), [])
        item, = self.listed('plugins/a.py')
        self.assertEqual(item, {'kind': 'form_not_agreed', 'number': 1, 'folder': 'plugins', 'files': 1, 'examples': ['plugins/a.py'],
                                'beside': {'files': 0, 'folders': 1}, 'area': 'plugins', 'area_number': 1, 'new': ['*/**']})
        self.assertEqual(self.said['total'], 0)  # nothing is wrong in the agreement itself

    def test_a_new_folder_the_agreement_wants(self):
        """S-684."""
        self.assertEqual(self.listed(*(f'plugins/mail/{n}.py' for n in range(3)), 'plugins/mail/deep/er/x.html'), [])

    def test_a_new_folder_among_files(self):
        """S-685: one item with what is beside it and no word on whether it should be there."""
        for n in range(6):
            self.put(f'tools/{n}.py', '')
        self.put('tools/old/a.py', '')
        item, = self.listed(*(f'tools/mail/{n}.py' for n in range(3)), 'tools/mail/in/a.py', areas=[*self.areas, area('tools', new=['*.py'])])
        self.assertEqual((item['kind'], item['folder'], item['files'], item['beside']), ('form_not_agreed', 'tools/mail', 4, {'files': 6, 'folders': 1}))
        self.assertEqual(item['examples'], [f'tools/mail/{name}' for name in ('0.py', '1.py', '2.py')])

    def test_a_new_top_level_folder(self):
        """S-686: listed once, with the additions and not among the folders without an area."""
        item, = self.listed('fresh/a.py', 'fresh/b.py', 'fresh/c/d.py')
        self.assertEqual((item['kind'], item['folder'], item['files'], 'area' in item), ('no_area', 'fresh', 3, False))
        self.assertEqual(self.said['items'], [])
        self.assertEqual(self.listed('later/a.py')[0]['folder'], 'later')
        self.assertEqual([(found['kind'], found['path']) for found in self.said['items']], [('folder_without_area', 'fresh')])  # the base has it

    def test_a_file_that_only_moved(self):
        """S-687: the same bytes at another place; a copy is new, and so is a page with other words."""
        self.put('plugins/first/b.md', 'plugins/b.md')
        self.assertEqual(self.listed('plugins/b.md', gone=['plugins/first/b.md']), [])
        self.assertEqual([item['files'] for item in self.listed('plugins/c.md')], [1])
        self.assertEqual([item['files'] for item in self.listed('plugins/d.md', gone=['plugins/c.md'])], [1])

    def test_forty_places(self):
        """S-688."""
        for n in range(40):
            self.put(f'src/{n:02}/a.py', '')
        found = self.grow(*(f'src/{n:02}/b.txt' for n in range(40)), areas=[*self.areas[:1], area('src', new=['*/*.py']), *GOOD['areas'][1:]])
        self.assertEqual((found['total'], [item['folder'] for item in found['items']]), (40, [f'src/{n:02}' for n in range(10)]))

    def test_an_area_without_a_form(self):
        """S-764: nothing is agreed, so nothing can differ; the area inside another is the one that counts."""
        for new in ({}, {'new': []}):
            loose = {name: value for name, value in area('src').items() if name != 'new'}
            self.assertEqual(self.listed('src/x', 'src/y/z', areas=[{**loose, **new}, *self.areas[:1], *GOOD['areas'][1:]]), [])
            for name in ('src/x', 'src/y/z'):
                (self.root / name).unlink()
        areas = [area('src'), area('src/api', new=['*.py']), *self.areas[:1], *GOOD['areas'][1:]]
        self.assertEqual([item['area'] for item in self.listed('src/z.txt', 'src/api/z.txt', areas=areas)], ['src-api'])

    def test_what_git_ignores_is_no_addition(self):
        """S-765."""
        self.put('.gitignore', '*.log\n/plugins/made/\n/plugins/note\n/gen/\n')
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        areas = [area('plugins', new=['*.py']), *GOOD['areas']]
        items = self.listed('plugins/a.log', 'plugins/made/a.txt', 'plugins/note', 'gen/a.txt', 'plugins/note.md', 'plugins/gen/a.txt', areas=areas)
        self.assertEqual([item['examples'] for item in items], [['plugins/gen/a.txt'], ['plugins/note.md']])
        self.assertEqual(self.said['total'], 0)  # gen is ignored

    def test_a_file_in_the_project_root(self):
        """S-766."""
        item, = self.listed('notes.txt')
        self.assertEqual((item['kind'], item['folder'], item['files'], item['beside']), ('no_area', '.', 1, {'files': 1, 'folders': 4}))

    def test_a_base_folder_that_cannot_be_listed(self):
        """S-767: what lies in it may look new, so the answer says that it is not whole."""
        listed = os.scandir

        def refused(path='.'):
            if Path(path).name == 'first' and '-base' in str(path):
                raise PermissionError(13, 'denied')
            return listed(path)
        with patch.object(os, 'scandir', refused):
            found = self.grow('plugins/mail/a.py')
        self.assertEqual((found['status'], found['unlisted_directories']), ('incomplete', 1))
        self.assertIn('could not be listed', found['note'])

    def test_only_the_files_that_differ_are_counted(self):
        """S-768."""
        item, = self.listed('src/new/a.py', 'src/new/b.py', 'src/new/c.md', 'src/new/d.md', 'src/new/e/f.md',
                            areas=[self.areas[0], area('src', new=['**.py', '*/*.py']), *GOOD['areas'][1:]])
        self.assertEqual((item['folder'], item['files'], item['examples'][0]), ('src/new', 3, 'src/new/c.md'))

    def test_a_private_name_among_the_additions(self):
        """S-769."""
        names = self.root.parent / f'{self.root.name}-names.txt'
        names.write_text('acme-internal\n', encoding='utf-8')
        self.addCleanup(names.unlink)
        self.put('docs/wiki/routes.json', json.dumps({**MANIFEST, 'repository': {
            'visibility': 'public', 'observed_at': '2026-12-01', 'basis': 'the repository page', 'allowed': []}}))
        with patch.dict(os.environ, {'PROJECT_WIKI_PRIVATE_NAMES': str(names)}):
            item, = self.listed('plugins/first/z.py', 'plugins/acme-internal.py', expected=1)  # for the private name, not for the place
        self.assertEqual((item['number'], item['area_number'], item['folder']), (1, 1, 'plugins'))
        self.assertNotIn('acme-internal', self.output)

    def test_the_forms_of_an_address(self):
        """The format page: `*` is one name or a part of it, `**` one or more names, from the folder of the area down."""
        for form, yes, no in (('*/**', ('x/y', 'x/y/z.py'), ('x', 'x.py')), ('**', ('x', 'x/y/z'), ()), ('*', ('x', '.env'), ('x/y',)),
                              ('test_*.py', ('test_a.py',), ('a.py', 'test_a.txt', 'x/test_a.py', 'Test_a.py', 'test_aXpy')),
                              ('**/page.tsx', ('a/page.tsx', 'a/b/page.tsx'), ('page.tsx', 'a/mypage.tsx')),
                              ('a/**/*.py', ('a/b/c.py', 'a/b/c/d.py'), ('a/c.py', 'b/b/c.py')),
                              ('[id]/x?.ts', ('[id]/x?.ts',), ('i/xa.ts',)), ('./a', ('a',), ('a/b',)), ('e\u0301.py', ('\u00e9.py',), ('e.py',)),
                              ('\u00e9.py', ('e\u0301.py',), ('e.py',)), ('test_*.py', ('test_.py',), ()), ('a/**/b/**', ('a/x/b/y', 'a/b/b/b/b'), ('a/b/y', 'a/x/b')),
                              ('c#/*.py', ('c#/x.py',), ('c',)), ('v?.py', ('v?.py',), ('v1.py',)), ('x2.py', ('x2.py',), ('x\u00b2.py',)),
                              ('**/*.py', ('a/b/c/d/e/f/g.py',), ('a.py',)), ('-'.join('*' * 12) + '.txt', (), ('a-' * 60 + '.tx',))):
            self.put(AGREEMENT, json.dumps({'areas': [area('src', new=[form])]}))
            fits = reader['fits']
            held, = reader['read'](self.root)['areas']
            self.assertEqual([name for name in (*yes, *no) if fits(held, f'src/{name}')], list(yes), form)

    def test_a_form_that_is_no_address(self):
        """Nothing could ever be written so."""
        for form in ('../x.py', '/x.py', 'x\\*.py', '.', 'api/', '*/'):
            _, said = self.check(areas=[area('src', new=[form]), *GOOD['areas'][1:]])
            self.assertEqual((said['status'], said['items'][0]['number']), ('unreadable', 1), form)

    def test_additions_without_a_base_or_without_a_manifest(self):
        """No base, no additions; the agreement needs no manifest, and neither do the additions; nothing changes the result."""
        self.assertNotIn('additions', self.check(areas=self.areas)[1])
        self.grow('plugins/a.py')
        base = str(self.root.parent / f'{self.root.name}-base')
        self.put('src/api/a.py', 'def other():\n    return 1\n')
        code, output, _ = self.call('check', '--base-root', base)
        self.assertEqual((code, json.loads(output)['structure_agreement']['additions']['total']), (1, 1))  # a report with errors
        for gone in (base + '-gone', str(self.root / 'README.md')):
            self.assertEqual(json.loads(self.call('check', '--base-root', gone)[1])['structure_agreement']['additions'], {'status': 'no_base_tree'})
        (self.root / 'docs/wiki/routes.json').unlink()
        code, output, _ = self.call('check', '--base-root', base)
        self.assertEqual((code, json.loads(output)['structure_agreement']['additions']['total']), (2, 1))
        self.put(AGREEMENT, '{')
        said = json.loads(self.call('check', '--base-root', base)[1])['structure_agreement']
        self.assertEqual((said['status'], said['total'], 'additions' in said), ('unreadable', 1, False))

    def test_an_empty_base_and_one_given_from_the_folder_beside_it(self):
        self.put(AGREEMENT, json.dumps({**GOOD, 'areas': self.areas}))
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(json.loads(self.call('check', '--base-root', empty)[1])['structure_agreement']['additions']['total'], 1)  # README.md
        self.grow('src/b.md', gone=['README.md'], areas=[area('src', new=['*/*.py']), *self.areas[:1], *GOOD['areas'][1:]])
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root.parent)
        (self.root / 'src/b.md').write_text('x', encoding='utf-8')  # README.md, moved
        said = json.loads(self.call('check', '--base-root', f'{self.root.name}-base')[1])
        self.assertEqual(said['structure_agreement']['additions']['total'], 0)
        os.chdir(self.root)

    def git(self, *arguments, root=None):
        return subprocess.run(['git', '-C', str(root or self.root), '-c', 'user.name=x', '-c', 'user.email=x@example.org', '-c', 'commit.gpgsign=false',
                               '-c', 'core.autocrlf=false', '-c', 'protocol.file.allow=always', *arguments], check=True, capture_output=True, text=True).stdout

    def held(self, root, base):
        code, output, _ = self.call('check', '--root', str(root), '--base-root', str(base))
        self.assertEqual(code, 0, output)
        self.said = json.loads(output)['structure_agreement']
        return self.said['additions']

    def test_the_trees_git_makes(self):
        """S-770: a work tree, a submodule and another work tree inside the project hold no file the change added."""
        self.put(AGREEMENT, json.dumps({**GOOD, 'areas': self.areas}))
        self.call('build')
        with tempfile.TemporaryDirectory() as beside:
            other = Path(beside).resolve() / 'other'
            other.mkdir()
            (other / 'a.c').write_text('x', encoding='utf-8')
            for arguments in (('init', '-q'), ('add', '-A'), ('commit', '-qm', 'x')):
                self.git(*arguments, root=other)
            self.git('init', '-q')
            self.git('submodule', '--quiet', 'add', other.as_posix(), 'plugins/first/other')
            self.git('add', '-A')
            self.git('commit', '-qm', 'x')
            base, change = Path(beside).resolve() / 'base', Path(beside).resolve() / 'change'
            self.git('worktree', 'add', '-q', '--detach', str(base))
            self.git('worktree', 'add', '-q', '-b', 'change', str(change))
            self.git('worktree', 'add', '-q', '--detach', str(self.root / 'inner'))
            for root in (self.root, change):  # the submodule is there only in the first
                found = self.held(root, base)
                self.assertEqual((found['status'], found['total'], self.said['total']), ('compared', 0, 0), self.said)
            (change / 'notes.txt').write_text('x\n', encoding='utf-8')
            item, = self.held(change, base)['items']
            self.assertEqual((item['examples'], item['beside']), (['notes.txt'], {'files': 2, 'folders': 4}))  # README.md and .gitmodules
            self.git('worktree', 'remove', '--force', str(self.root / 'inner'))

    def test_git_gives_no_answer(self):
        """S-771: files it would ignore may be listed, so the answer says that it is not whole."""
        self.put('.gitignore', '*.log\n')
        self.git('init', '-q')
        asked = wiki.history_git
        for failing in (OSError('no git'), subprocess.TimeoutExpired('git', 15)):
            def silent(root, *arguments, **how):
                if 'ls-files' in arguments:
                    raise failing
                return asked(root, *arguments, **how)
            with patch.object(wiki, 'history_git', silent):
                found = self.grow('plugins/a.log')
            self.assertEqual((found['status'], found['total'], 'unlisted_directories' in found), ('incomplete', 1, False))
            self.assertIn('Git gave no answer', found['note'])
            (self.root / 'plugins/a.log').unlink()

    def test_what_the_base_folder_holds_besides(self):
        """S-772: a file nobody committed there is no sign that an added one only moved, and does not hide it either."""
        self.git('init', '-q')
        self.git('add', '-A')
        self.git('commit', '-qm', 'x')
        self.grow()
        base = self.root.parent / f'{self.root.name}-base'
        for name in ('plugins/a.py', 'scratch.txt'):
            (base / name).write_text('same', encoding='utf-8')
        self.put('plugins/a.py', 'same')
        self.assertEqual([item['examples'] for item in self.held(self.root, base)['items']], [['plugins/a.py']])

    def test_an_old_folder_without_an_area(self):
        """S-773: a file put into it does not take it off the list of folders without an area."""
        self.put('tools/old/deep/a.sh', '')
        for name in ('tools/new.sh', 'tools/n/new.sh'):
            self.assertEqual([item['kind'] for item in self.listed(name)], ['no_area'])
            self.assertEqual([(item['kind'], item['path']) for item in self.said['items']], [('folder_without_area', 'tools')])

    def test_which_file_a_move_accounts_for(self):
        """S-774: the one of the same name first; an empty file only for one of its name."""
        self.put('plugins/first/z.md', 'words')
        self.put('plugins/first/__init__.py', '')
        self.put('plugins/first/.gitkeep', '')
        item, = self.listed('plugins/later/x.md', gone=['plugins/first/z.md', 'plugins/first/__init__.py', 'plugins/first/.gitkeep'],
                            areas=[area('plugins', new=['first/*']), *GOOD['areas']])
        for name, content in (('plugins/a/a.md', 'words'), ('plugins/b/z.md', 'words'), ('plugins/c/__init__.py', ''), ('plugins/d/empty.py', '')):
            self.put(name, content)
        found = self.held(self.root, self.root.parent / f'{self.root.name}-base')
        self.assertEqual([item['examples'] for item in found['items']], [['plugins/a/a.md'], ['plugins/d/empty.py'], ['plugins/later/x.md']])

    def test_two_files_of_the_same_content_moved(self):
        for n in (1, 2):
            self.put(f'plugins/first/{n}.md', 'words')
        self.grow(gone=['plugins/first/1.md', 'plugins/first/2.md'])
        for n in (3, 4):
            self.put(f'{n}.md', 'words')
        base = self.root.parent / f'{self.root.name}-base'
        self.assertEqual(self.held(self.root, base)['total'], 0)
        self.put('5.md', 'words')
        self.assertEqual(self.held(self.root, base)['items'][0]['examples'], ['5.md'])

    def test_an_area_written_in_another_form_of_its_letters(self):
        """S-776: composed in the agreement and decomposed on the disk is one name."""
        self.put('src/e\u0301/a.py', '')
        self.assertEqual(self.listed('src/e\u0301/b.py', areas=[area('src/\u00e9', new=['*.py']), area('src', new=['*.md']), *self.areas[:1], *GOOD['areas'][1:]]), [])

    def test_what_an_item_counts(self):
        """The places of its first file and of its area, all its files and all the forms; one item for each area of a new folder."""
        for n in range(11):
            self.put(f'src/{n}.a', '')
        forms = ['*.a', '*.b', '*.c', '*.e']
        areas = [area('plugins', new=forms), area('src', new=forms), area('src/new/in', new=['*.py']), *GOOD['areas'][1:]]
        first, second, third = self.listed('docs/b', 'docs/c', 'plugins/x.c', *(f'src/{n}.d' for n in range(12)), 'src/new/a.txt', 'src/new/in/b.txt', areas=areas)
        self.assertEqual((first['number'], first['area_number'], first['files'], first['new']), (4, 2, 12, forms))
        self.assertEqual(first['beside'], {'files': 12, 'folders': 1})
        self.assertEqual([(item['folder'], item['files'], item['area']) for item in (second, third)], [('src/new', 1, 'src'), ('src/new', 1, 'src-new-in')])

    def test_the_additions_take_only_new_folders_off_the_list(self):
        """Twelve new folders are listed once, however many are shown, and nothing else goes with them."""
        double = {**area('plugins', new=['*/**']), 'name': 'second'}
        found = self.grow('plugins/z.py', *(f'new{n:02}/a' for n in range(12)), areas=[*self.areas, double, *(area(f'gone{n:02}/x') for n in range(11))])
        self.assertEqual((found['total'], len(found['items'])), (13, 10))
        self.assertEqual((self.said['total'], len(self.said['items'])), (13, 10))  # eleven paths, one double and one level with too many
        self.assertIn('same_path', [item['kind'] for item in self.said['items']])

    def test_two_folders_that_cannot_be_listed(self):
        listed = os.scandir

        def refused(path='.'):
            if Path(path).name == 'first':
                raise PermissionError(13, 'denied')
            return listed(path)
        self.grow()
        with patch.object(os, 'scandir', refused):
            found = self.held(self.root, self.root.parent / f'{self.root.name}-base')
        self.assertEqual((found['unlisted_directories'], found['total']), (2, 0))
        self.assertTrue(found['note'].startswith('2 directories could not'), found['note'])

    def repository(self, **files):
        """The project as a commit, a base made of it by Git and the agreement as it is written now."""
        self.put(AGREEMENT, json.dumps({**GOOD, 'areas': self.areas}))
        for name, content in files.items():
            self.put(name, content)
        self.call('build')
        for arguments in (('init', '-q'), ('add', '-A'), ('commit', '-qm', 'x')):
            self.git(*arguments)
        beside = tempfile.TemporaryDirectory()
        self.addCleanup(beside.cleanup)
        base = Path(beside.name).resolve() / 'base'
        self.git('worktree', 'add', '-q', '--detach', str(base))
        return base

    def examples(self, found):
        return [item['examples'] for item in found['items']]

    def test_git_that_cannot_answer_is_not_git_that_is_not_there(self):
        """S-777: a refusal in one of the two trees is enough, and it is said beside a folder that cannot be listed."""
        base = self.repository(**{'.gitignore': '*.log\n'})
        self.put('plugins/a.log', 'x')
        self.assertEqual(self.held(self.root, base)['total'], 0)
        index = self.root / '.git/index'
        whole = index.read_bytes()
        index.write_bytes(b'broken')
        found = self.held(self.root, base)
        self.assertEqual((found['status'], self.examples(found)), ('incomplete', [['plugins/a.log']]))
        self.assertIn('Git gave no answer', found['note'])
        listed = os.scandir

        def refused(path='.'):
            if Path(path).name == 'first':
                raise PermissionError(13, 'denied')
            return listed(path)
        with patch.object(os, 'scandir', refused):
            note = self.held(self.root, base)['note']
        self.assertTrue(note.startswith('1 directory could not be listed') and 'Git gave no answer' in note, note)
        index.write_bytes(whole)
        (base / '.git').unlink()  # hidden, so it is not written over on Windows
        (base / '.git').write_text('gitdir: nowhere\n', encoding='utf-8')
        found = self.held(self.root, base)
        self.assertEqual((found['status'], found['total']), ('incomplete', 0))

    def test_files_git_holds_and_did_not_put_on_the_disk(self):
        """S-778: in the base they are no additions, and in the change they did not go away."""
        base = self.repository(**{'plugins/first/b.py': 'b', 'old/x.py': 'old'})
        leave = '/*\n!/old/\n!/plugins/first/b.py\n'
        for tree in (base, self.root):
            subprocess.run(['git', '-C', str(tree), 'sparse-checkout', 'set', '--no-cone', '--stdin'], input=leave.encode(), check=True, capture_output=True)
            self.assertFalse((tree / 'old/x.py').exists() or (tree / 'plugins/first/b.py').exists())
            if tree == base:
                self.assertEqual(self.held(self.root, base)['total'], 0)
        self.put('plugins/c.py', 'b')
        self.assertEqual(self.examples(self.held(self.root, base)), [['plugins/c.py']])
        self.assertEqual(self.said['total'], 0)  # old, which has no area, is not on the disk

    def test_a_file_deleted_without_a_word_to_git_went_away(self):
        base = self.repository(**{'plugins/first/b.md': 'words'})
        (self.root / 'plugins/first/b.md').rename(self.root / 'plugins/b.md')
        self.assertEqual(self.held(self.root, base)['total'], 0)

    def test_the_names_git_gives(self):
        """S-779: the spelling of the index counts, whatever the disk holds; names in other letters and dot files are seen."""
        base = self.repository(**{'Tools/x.sh': '', 'deep/only/x.sh': '', 'vendor/x.py': ''})
        self.assertEqual((self.held(self.root, base)['total'], [item['path'] for item in self.said['items']]), (0, ['Tools', 'deep']))
        for name in ('\u00e9.py', 'plugins/.env'):
            self.put(name, name)
        self.assertEqual(self.examples(self.held(self.root, base)), [['plugins/.env'], ['\u00e9.py']])
        if (self.root / 'tools').exists():  # a disk that does not tell upper from lower case
            self.git('mv', 'Tools', 'between')
            self.git('mv', 'between', 'tools')
            self.git('commit', '-qm', 'x')
            self.git('checkout', '-q', '--detach', root=base)
            self.git('reset', '-q', '--hard', self.git('rev-parse', 'HEAD').strip(), root=base)
            (self.root / 'tools').rename(self.root / 'x')
            (self.root / 'x').rename(self.root / 'Tools')
            self.put('Tools/x.sh', 'changed')
            self.assertEqual(self.examples(self.held(self.root, base)), [['plugins/.env'], ['\u00e9.py']])

    @unittest.skipUnless(os.name == 'nt', 'only Windows limits the length of a path')
    def test_a_path_longer_than_the_disk_likes(self):
        base = self.repository()
        name = '/'.join(['plugins', *('n' * 60 for _ in range(4)), 'x'])
        path = '\\\\?\\' + str(self.root / 'plugins').replace('/', os.sep)
        for part in name.split('/')[1:-1]:
            path += os.sep + part
            os.mkdir(path)
        self.addCleanup(shutil.rmtree, '\\\\?\\' + str(self.root / 'plugins' / ('n' * 60)), True)
        with open(path + os.sep + 'x', 'w') as file:
            file.write('x')
        self.put(AGREEMENT, json.dumps({**GOOD, 'areas': [area('plugins', new=['*.py']), *GOOD['areas']]}))
        self.assertIn(name, sum(self.examples(self.held(self.root, base)), []))

    def test_what_git_could_not_read(self):
        """Git goes on after a folder it cannot open and only complains of it."""
        base = self.repository()
        asked = wiki.history_git

        def complains(root, *arguments, complaints=None, **how):
            if complaints is not None and Path(root) == self.root:
                complaints.append('warning: could not open directory')
            return asked(root, *arguments, complaints=complaints, **how)
        with patch.object(wiki, 'history_git', complains):
            found = self.held(self.root, base)
        self.assertEqual((found['status'], found['total']), ('incomplete', 0))
        self.assertIn('Git could not read', found['note'])
        said = []
        asked(self.root, 'ls-files', '--no-such-option', complaints=said)
        self.assertIn('no-such-option', said[0])

    def test_a_submodule_the_change_adds(self):
        """It is a folder of the project, there or not, and none of its files is one."""
        base = self.repository(gen='x', **{'.gitignore': 'gen/\n'})
        self.git('submodule', '--quiet', 'add', self.root.as_posix(), 'outside')
        self.git('submodule', '--quiet', 'add', self.root.as_posix(), 'plugins/lib')
        (self.root / 'gen').unlink()
        self.put('gen/made.txt', 'x')  # ignored, where a file was
        for _ in range(2):
            found = self.held(self.root, base)
            self.assertEqual((self.examples(found), [item['path'] for item in self.said['items']]), ([['.gitmodules']], ['outside']))
            self.git('submodule', '--quiet', 'deinit', '-f', '--all')

    def test_a_project_that_is_a_folder_of_a_repository(self):
        base = self.repository(**{'.gitignore': '*.log\n', 'packages/one/README.md': 'x', 'packages/one/src/a.py': 'a'})
        areas = {'areas': [area('src', new=['*/*.py'])]}
        for name, content in ((AGREEMENT, json.dumps(areas)), ('src/a.log', 'x'), ('src/b.py', 'b')):
            self.put(f'packages/one/{name}', content)
        code, output, _ = self.call('check', '--root', str(self.root / 'packages/one'), '--base-root', str(base / 'packages/one'))
        found = json.loads(output)['structure_agreement']['additions']
        self.assertEqual((found['status'], self.examples(found)), ('compared', [['src/b.py']]))

    def test_a_base_in_which_git_tracks_nothing(self):
        """It is taken as it lies on the disk, without the file that ties it to its repository."""
        self.git('init', '-q')
        self.assertEqual(self.listed(), [])
        base = self.root.parent / f'{self.root.name}-base'
        shutil.rmtree(base / '.git', ignore_errors=True)
        for git in base.glob('.git/**/*'):
            git.chmod(0o700)
        shutil.rmtree(base / '.git', ignore_errors=True)
        (base / '.git').write_text('gitdir: ' + (self.root / '.git').as_posix() + '\n', encoding='utf-8')
        self.put('notes.txt', 'n')
        item, = self.held(self.root, base)['items']
        self.assertEqual((item['examples'], item['beside']['files']), (['notes.txt'], 1))

    def test_the_inner_area_is_the_one_with_the_longer_name(self):
        """Not the one whose letters take more signs to write, and one without a form is not held to the forms around it."""
        outer = {**area('src/e\u0301e\u0301e\u0301', new=['a/**']), 'name': 'outer'}
        item, = self.listed('src/\u00e9\u00e9\u00e9/a/y.txt', areas=[outer, {**area('src/\u00e9\u00e9\u00e9/a', new=['*.py']), 'name': 'inner'}, *self.areas[:1], *GOOD['areas'][1:]])
        self.assertEqual(item['area'], 'inner')
        inner = {name: value for name, value in area('src/api').items() if name != 'new'}
        self.assertEqual(self.listed('src/api/b.py', areas=[area('src', new=['*.md']), inner, *self.areas[:1], *GOOD['areas'][1:]]), [])

    def test_an_area_holds_only_what_lies_in_it(self):
        loose = [{name: value for name, value in entry.items() if name != 'new'} for entry in self.areas]
        self.assertEqual([item['folder'] for item in self.listed('lib/src/c.py', 'lib/plugins/x.py', areas=loose)], ['lib'])

    def test_a_folder_that_was_a_file(self):
        """It is new, so it is listed once; and an exception nobody agreed to does not go with it."""
        self.put('tools', 'x')
        made = [{'rule': '1', 'path': 'fresh', 'may_use': 'plugins', 'reason': 'x'}]
        self.grow('fresh/a.py', gone=['tools'])
        self.put(AGREEMENT, json.dumps({**GOOD, 'areas': self.areas, 'exceptions': made}))
        self.put('tools/a.sh', 'a')
        found = self.held(self.root, self.root.parent / f'{self.root.name}-base')
        self.assertEqual([item['folder'] for item in found['items']], ['fresh', 'tools'])  # by path
        self.assertEqual([item['kind'] for item in self.said['items'] if item.get('path') in ('fresh', 'tools')], ['exception_not_agreed'])

    def test_an_agreement_without_areas(self):
        item, = self.listed('src/new.py', areas=[])
        self.assertEqual((item['kind'], item['folder']), ('no_area', 'src'))

    def test_names_and_contents_of_moved_files(self):
        """A file is paired once, by its whole name first and by its content after; upper and lower case are one name."""
        for name, content in (('x.md', 'w'), ('y.md', 'w'), ('.gitkeep', ''), ('__Init__.py', ''), ('Note.md', 'n')):
            self.put(f'plugins/first/{name}', content)
        gone = [f'plugins/first/{name}' for name in ('x.md', 'y.md', '.gitkeep', '__Init__.py', 'Note.md')]
        self.grow(gone=gone)
        for name, content in (('1/x.md', 'w'), ('2/z.md', 'w'), ('3/__init__.py', ''), ('4/.gitkeep', ''), ('5/A.md', 'n'), ('5/Note.md', 'n')):
            self.put(name, content)
        self.assertEqual(self.examples(self.held(self.root, self.root.parent / f'{self.root.name}-base')), [['5/A.md']])

    def test_a_move_out_of_a_folder_with_a_base_given_from_beside_it(self):
        self.put('plugins/first/b.md', 'words')
        self.grow(gone=['plugins/first/b.md'])
        self.put('plugins/b.md', 'words')
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root.parent)
        self.assertEqual(self.held(self.root, f'{self.root.name}-base')['total'], 0)
        os.chdir(self.root)


if __name__ == '__main__':
    unittest.main()
