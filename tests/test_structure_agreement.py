"""R-30, R-31 and T-94: `check` lists what is wrong or missing in the structure agreement of a project
(S-669 to S-682 in docs/wiki/sdd-roadmap.md)."""
import contextlib
import copy
import importlib.util
import io
import json
import os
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
         'docs/wiki/billing.md': '# Billing\n\n## Total\n\nText.\n'}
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
        found = self.one('path_missing', areas=[*GOOD['areas'], area('gone')])
        self.assertEqual((found['area'], found['path']), ('gone', 'gone'))

    def test_two_areas_with_one_path(self):
        """S-670: both are named, however the path is written."""
        for path in ('src', 'src/', './src'):
            found = self.one('same_path', areas=[*GOOD['areas'], {**area('src'), 'name': 'second', 'path': path}])
            self.assertEqual((found['areas'], found['path']), (['src', 'second'], 'src'))

    def test_an_area_inside_another(self):
        """S-671: nothing is listed, and a file belongs to the area with the longer path."""
        areas = [*GOOD['areas'], area('src/api')]
        self.assertEqual(self.listed(areas=areas), [])
        reader = wiki.runpy.run_path(str(ROOT / 'project-wiki/scripts/structure.py'))
        self.assertEqual([reader['area_of'](areas, name)['path'] for name in ('src/api/a.py', 'src/b.py', 'src/apis/c.py')],
                         ['src/api', 'src', 'src'])
        self.assertIsNone(reader['area_of'](areas, 'README.md'))

    def test_a_top_level_folder_without_an_area(self):
        """S-672."""
        self.assertEqual(self.one('folder_without_area', areas=GOOD['areas'][:2])['path'], 'docs')

    def test_a_rule_without_a_basis(self):
        """S-673."""
        for basis in ({}, {'basis': []}):
            bare = {name: value for name, value in rule(3).items() if name != 'basis'}
            self.assertEqual(self.one('rule_without_basis', rules=[rule(1), rule(2), {**bare, **basis}])['rule'], '3')

    def test_a_basis_that_is_missing(self):
        """S-673: a basis that points to nothing is none."""
        self.assertEqual(self.one('rule_without_basis', rules=[rule(1, basis=['docs/gone.md'])])['rule'], '1')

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
        self.assertEqual(self.one('too_many_rules', rules=rules, limits={'rules': 10})['limit'], 7)

    def test_an_agreement_that_cannot_be_read(self):
        """S-676: one item, and every other part of the answer is what it is without an agreement."""
        self.call('build')
        without = self.call('check')
        for text in (json.dumps(GOOD)[:-1], '[]', '{"areas": 3}', '{"areas": [], "areas": []}', '{"zones": []}',
                     json.dumps({'areas': [{'name': 'src'}]}), json.dumps({'areas': [area('../out')]})):
            self.put(AGREEMENT, text)
            code, output, _ = self.call('check')
            report = json.loads(output)
            said = report.pop('structure_agreement')
            self.assertEqual((said['status'], said['total'], [item['kind'] for item in said['items']]),
                             ('unreadable', 1, ['unreadable']), text)
            self.assertEqual((code, report), (without[0], json.loads(without[1])), text)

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

    def test_a_check_that_is_said_to_hold_a_rule_and_is_missing(self):
        """S-679."""
        found = self.one('held_by_missing', rules=[rule(1), rule(2, held_by=['tests/test_gone.py'])])
        self.assertEqual((found['rule'], found['path']), ('2', 'tests/test_gone.py'))

    def test_rules_nothing_holds(self):
        """S-680: counted, not listed as a mistake; a rule that does not say is one."""
        code, said = self.check(rules=[rule(1), rule(2), rule(3), rule(4, held_by=[]), rule(5, held_by=[])])
        self.assertEqual((code, said['items'], said['rules_nothing_holds']), (0, [], 2))
        silent = {name: value for name, value in rule(1).items() if name != 'held_by'}
        self.assertEqual(self.one('held_by_not_said', rules=[silent])['rule'], '1')

    def test_an_exception_to_no_rule(self):
        """S-681."""
        broken = {'rule': '9', 'path': 'src/api', 'may_use': 'docs', 'reason': 'History.', 'agreed': '2026-12-01'}
        found = self.one('exception_without_rule', rules=[rule(n) for n in range(1, 6)], exceptions=[broken])
        self.assertEqual((found['rule'], found['path']), ('9', 'src/api'))

    def test_an_exception_nobody_agreed_to(self):
        """S-682: no date, one that is none, or one that is still to come."""
        for day in ({}, {'agreed': ''}, {'agreed': 'yes'}, {'agreed': '2026-13-01'}, {'agreed': '2999-01-01'}):
            open_one = {'rule': '2', 'path': 'src/api', 'may_use': 'docs', 'reason': 'History.', **day}
            self.assertEqual(self.one('exception_not_agreed', exceptions=[open_one])['rule'], '2', day)
        self.assertEqual(self.listed(exceptions=[{**open_one, 'agreed': '2026-12-01'}]), [])

    def test_a_long_list_is_cut_and_counted(self):
        """The format page: every part states its total and prints at most ten."""
        _, said = self.check(rules=[], areas=[*GOOD['areas'], *(area(f'gone{n}/x') for n in range(12))])
        self.assertEqual((said['total'], len(said['items'])), (13, 10))  # twelve paths, and twelve areas on the top level with three more


if __name__ == '__main__':
    unittest.main()
