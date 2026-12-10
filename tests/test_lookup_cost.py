"""What a lookup costs: resolving routes reads each source and scans each page for anchors once, and a brief answer holds places only."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('lookup_cost_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

ROUTES = 12


def manifest():
    return {'schema_version': 2, 'project': 'demo', 'quality': {'min_structural_score': 0}, 'routes': [
        {'id': f'part-{number}', 'title': f'part {number} of the report', 'aliases': [f'alias{number}'], 'kind': 'behavior',
         'boundary': 'test', 'evidence': {'implementation': 'implemented'},
         'docs': [f'docs/wiki/report.md#part-{number}', 'docs/wiki/report.md#overview'],
         'sources': [{'id': 'impl', 'role': 'implementation', 'reason': 'the part', 'path': 'src/report.py',
                      'symbol': f'part_{number}'}],
         'rules': [{'id': 'one', 'statement': f'Part {number} is built here.', 'source_ids': ['impl']}]}
        for number in range(ROUTES)]}


class LookupCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.put('src/report.py', ''.join(f'def part_{number}():\n    return {number}\n\n\n' for number in range(ROUTES)))
        self.put('docs/wiki/report.md', '# Report\n\n## Overview\n\nText.\n\n'
                 + ''.join(f'## Part {number}\n\nText {number}.\n\n' for number in range(ROUTES)))
        self.put('docs/wiki/routes.json', json.dumps(manifest()))
        self.run_command('build')

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')

    def run_command(self, command, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = wiki.main([command, '--root', str(self.root), *arguments])
        return code, output.getvalue()


class ReadOnce(LookupCase):
    def counted(self, command, *arguments):
        """Run a command; return its output and how often a page was scanned and a source file was read."""
        scans, reads = [], []
        real_scan, real_read = wiki.markdown_scan, Path.read_text

        def scan(content, **options):
            scans.append(1)
            return real_scan(content, **options)

        def read(path, *positional, **options):
            reads.extend([1] if path.name == 'report.py' else [])
            return real_read(path, *positional, **options)
        with patch.object(wiki, 'markdown_scan', scan), patch.object(Path, 'read_text', read):
            code, output = self.run_command(command, *arguments)
        return code, output, len(scans), len(reads)

    def test_find_scans_the_page_and_reads_the_source_once(self):
        code, output, scans, reads = self.counted('find', 'alias3', '--json')
        answer = json.loads(output)
        self.assertEqual((code, answer['determinable'], answer['owner']['route_id']), (0, True, 'part-3'))
        self.assertEqual((scans, reads), (1, 1))

    def test_context_for_a_file_scans_the_page_and_reads_the_source_once(self):
        code, output, scans, reads = self.counted('context', '--file', 'src/report.py')
        self.assertEqual(code, 0, output)
        self.assertEqual((scans, reads), (1, 1))

    def test_find_resolves_each_cited_path_once(self):
        resolved, real_resolve = {}, Path.resolve

        def resolve(path, *arguments, **options):
            resolved[path.name] = resolved.get(path.name, 0) + 1
            return real_resolve(path, *arguments, **options)
        with patch.object(Path, 'resolve', resolve):
            code, _ = self.run_command('find', 'alias3', '--json')
        # Twelve routes cite the same page twice and the same file once; each was resolved for every citation.
        self.assertEqual((code, resolved['report.md'], resolved['report.py']), (0, 1, 1))

    def line_of_part_3(self):
        return wiki.query(self.root, manifest(), 'alias3')[0]['locations'][0]['line']

    def test_a_call_keeps_its_first_reading_and_a_call_in_another_thread_does_its_own(self):
        @wiki.reading_once
        def lookup():
            first = self.line_of_part_3()
            self.put('src/report.py', '# moved' + '\n' + (self.root / 'src/report.py').read_text(encoding='utf-8'))
            with ThreadPoolExecutor(1) as pool:
                elsewhere = pool.submit(self.line_of_part_3).result()
            return first, elsewhere, self.line_of_part_3()
        self.assertEqual(lookup(), (13, 14, 13))
        self.assertEqual(self.line_of_part_3(), 14)

    def test_nothing_is_kept_after_a_call_that_raised(self):
        @wiki.reading_once
        def lookup():
            self.line_of_part_3()
            raise RuntimeError('stopped')
        with self.assertRaises(RuntimeError):
            lookup()
        self.put('src/report.py', '# moved' + chr(10) + (self.root / 'src/report.py').read_text(encoding='utf-8'))
        self.assertEqual(self.line_of_part_3(), 14)

    def test_a_file_changed_between_two_commands_is_read_again(self):
        self.assertTrue(json.loads(self.run_command('find', 'alias3', '--json')[1])['determinable'])
        self.put('src/report.py', 'def part_0():\n    return 0\n')
        answer = json.loads(self.run_command('find', 'alias3', '--json')[1])
        self.assertEqual((answer['determinable'], answer['reason']), (False, 'invalid_wiki'))


class BriefQuery(LookupCase):
    def test_a_brief_answer_names_the_route_its_sections_and_where_its_source_is(self):
        code, output = self.run_command('query', 'alias3', '--brief', '--json')
        answer = json.loads(output)
        self.assertEqual(code, 0)
        self.assertEqual(answer['matches'], [{
            'id': 'part-3', 'title': 'part 3 of the report', 'match_score': answer['matches'][0]['match_score'],
            'docs': ['docs/wiki/report.md#part-3', 'docs/wiki/report.md#overview'],
            'locations': ['src/report.py:13 [implementation] part_3']}])
        self.assertEqual(set(answer), {'query', 'candidate_count', 'truncated', 'reuse', 'matches'})

    def test_a_brief_answer_as_text_has_one_line_for_each_place(self):
        code, output = self.run_command('query', 'alias3', '--brief')
        self.assertEqual((code, output.splitlines()), (0, [
            'part-3: part 3 of the report', '  docs: docs/wiki/report.md#part-3 | docs/wiki/report.md#overview',
            '  src/report.py:13 [implementation] part_3']))

    def test_a_brief_answer_keeps_the_warning_of_a_route_that_does_not_resolve(self):
        self.put('src/report.py', 'def part_0():\n    return 0\n')
        code, output = self.run_command('query', 'alias3', '--brief', '--json')
        match = json.loads(output)['matches'][0]
        self.assertEqual((code, match['locations'], 'part_3' in match['warning']), (1, [], True))

    def test_a_brief_answer_as_text_says_when_more_routes_matched_than_it_shows(self):
        code, output = self.run_command('query', 'report', '--brief')
        lines = output.splitlines()
        self.assertEqual((code, lines[0].startswith(f'Showing top 2 of {ROUTES} candidates.'), len(lines)), (0, True, 7))

    def test_a_brief_answer_as_text_keeps_the_warning_of_a_route_whose_sections_are_not_a_list(self):
        routes = manifest()
        routes['routes'][3]['docs'] = None
        self.put('docs/wiki/routes.json', json.dumps(routes))
        code, output = self.run_command('query', 'alias3', '--brief')
        lines = output.splitlines()
        self.assertEqual((code, lines[0], lines[2]), (1, 'part-3: part 3 of the report', '  docs: invalid document references'))
        self.assertIn('docs must be an array', lines[1])

    def test_a_brief_answer_keeps_the_reuse_lines(self):
        routes = manifest()
        routes['routes'][3]['rules'][0].update(reuse=True, statement='Part three is built by part_3; do not write another.')
        self.put('docs/wiki/routes.json', json.dumps(routes))
        code, output = self.run_command('query', 'another part three', '--brief')
        self.assertEqual((code, output.splitlines()[0].startswith('REUSE')), (0, True), output)
        self.assertIn('do not write another', json.loads(self.run_command('query', 'another part three', '--brief', '--json')[1])['reuse'][0]['statement'])


if __name__ == '__main__':
    unittest.main()
