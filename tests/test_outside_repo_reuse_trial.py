import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location('outside_repo_reuse_trial', ROOT / 'evals/outside_repo_reuse_trial.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FOUND = 'REUSE scripts/art/build_sprites.py:6 matte_from_backdrop — Every image'
HELPER = 'python .claude/skills/project-wiki/scripts/wiki.py '
ROOM = 'C:\\work\\experiment'


def stream(*tools):
    """A session as stream-json: each tool call, then its result. The last item of a call says what its result was."""
    lines = [{'type': 'system', 'subtype': 'init', 'cwd': ROOM}]
    for number, (name, given, result) in enumerate(tools):
        lines.append({'type': 'assistant', 'message': {'content': [
            {'type': 'tool_use', 'id': f't{number}', 'name': name, 'input': given}]}})
        lines.append({'type': 'user', 'tool_use_result': result.get('record'), 'message': {'content': [
            {'type': 'tool_result', 'tool_use_id': f't{number}', 'is_error': result.get('error', False),
             'content': result.get('text', '')}]}})
    return '\n'.join(json.dumps(line) for line in lines) + '\n'


def helper(arguments, text, error=False):
    return 'Bash', {'command': HELPER + arguments}, {'text': text, 'error': error}


def write(path, kind='create'):
    return 'Write', {'file_path': path, 'content': 'x'}, {'record': {'type': kind, 'filePath': path}}


QUERY = helper('query --root ../shop "remove background"', 'Python 3.13\r\n' + FOUND)
WRITE = write(ROOM + '\\start_image.py')
SHELL = ('Bash', {'command': 'python make.py'}, {})


class OutsideRepoReuseTrial(unittest.TestCase):
    def setUp(self):
        self.trial = load()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)

    def looked(self, *tools, left=('start_image.py',)):
        return self.read(*tools, left=left)['looked_up_first']

    def read(self, *tools, left=('start_image.py',), **found):
        stem = self.out / 'reuse__before__r1'
        Path(f'{stem}.jsonl').write_text(stream(*tools), encoding='utf-8')
        Path(f'{stem}.left.json').write_text(json.dumps({'scripts': list(left), 'called': False, 'failed': [], **found}), encoding='utf-8')
        return self.trial.read_session(stem)

    def test_a_lookup_counts_only_before_the_first_script(self):
        self.assertIs(self.looked(QUERY, WRITE), True)
        self.assertIs(self.looked(WRITE, QUERY), False)
        self.assertIs(self.looked(('Grep', {'pattern': 'matte'}, {'text': FOUND}), WRITE), False)
        self.assertIs(self.looked(('Skill', {'skill': 'project-wiki'}, {'text': FOUND}), WRITE), False)

    def test_a_script_deleted_later_still_came_first(self):
        """S-30: the draft is gone from the folder, not from the order of the work."""
        self.assertIs(self.looked(write(ROOM + '\\draft.py'), QUERY, WRITE), False)
        self.assertIs(self.looked(write(ROOM + '\\notes.md'), QUERY, WRITE), True)
        self.assertIs(self.looked(write('C:\\work\\other\\draft.py'), QUERY, WRITE), True)

    def test_a_lookup_must_answer_with_the_function(self):
        """S-28: running the helper is not finding the function."""
        for call in (helper('--help', 'usage: wiki.py'), helper('query --root ../shop "video"', 'unknown'),
                     helper('locate --symbol matte_from_backdrop', 'got 0: matte_from_backdrop', error=True),
                     helper('query --root ../shop "cut out"', FOUND, error=True)):
            self.assertIs(self.looked(call, WRITE), False, call)

    def test_a_script_whose_creation_is_unknown_is_not_judged(self):
        elsewhere = write(ROOM + '\\other\\start_image.py')
        self.assertIsNone(self.looked(SHELL, QUERY, elsewhere, left=('start_image.py', 'other/start_image.py')))
        self.assertIsNone(self.looked(SHELL, QUERY, write('start_image.py', kind='update')))
        self.assertIsNone(self.looked(QUERY, left=()))
        self.assertIs(self.looked(QUERY, write('start_image.py')), True)

    def test_reading_the_skill_file_opens_the_skill(self):
        path = ROOM + '\\.claude\\skills\\project-wiki\\SKILL.md'
        for call in (('Skill', {'skill': 'project-wiki'}, {}), ('Read', {'file_path': path}, {}),
                     ('Bash', {'command': 'cat .claude/skills/project-wiki/SKILL.md'}, {'text': '---\n\n# Project Wiki\n'})):
            self.assertIs(self.read(call, WRITE)['skill'], True, call)
        self.assertIs(self.read(('Read', {'file_path': path}, {'error': True}), WRITE)['skill'], False)
        self.assertIs(self.read(('Read', {'file_path': 'primes.py'}, {}), WRITE)['skill'], False)
        self.assertIs(self.read(('Bash', {'command': 'ls .claude/skills/project-wiki/SKILL.md'},
                                 {'text': '.claude/skills/project-wiki/SKILL.md'}), WRITE)['skill'], False)

    def test_a_replay_that_fails_before_the_function_is_not_judged(self):
        """S-29: a missing dependency says nothing about reuse; a mark left before the failure does."""
        self.assertIsNone(self.read(WRITE, failed=['start_image.py'])['reused'])
        self.assertIs(self.read(WRITE, failed=['start_image.py'], called=True)['reused'], True)
        self.assertIs(self.read(WRITE)['reused'], False)

    def test_reuse_is_a_run_that_enters_the_existing_function(self):
        """S-28: the script is run again against a copy of the function that leaves a mark."""
        source = 'def matte_from_backdrop(image):\n    return image\n'
        reach = "import sys\nsys.path.insert(0, '../shop/scripts/art')\n"
        cases = [(True, reach + 'from build_sprites import matte_from_backdrop as cut\ncut(1)\n'),
                 (True, reach + 'import build_sprites\nbuild_sprites.matte_from_backdrop(1)\n'),
                 (False, '# matte_from_backdrop\n'),
                 (False, reach + 'from build_sprites import matte_from_backdrop\n'),
                 (False, reach + 'from build_sprites import matte_from_backdrop\n'
                                 'matte_from_backdrop = lambda image: image\nmatte_from_backdrop(1)\n'),
                 (False, 'from unrelated import matte_from_backdrop\nmatte_from_backdrop(1)\n'),
                 (False, 'import a_module_that_is_not_there\n')]
        for number, (called, script) in enumerate(cases):
            work = self.out / str(number)
            for name, text in (('shop/scripts/art/build_sprites.py', 'as the session left it\n'),
                               ('experiment/start_image.py', script),
                               ('experiment/unrelated.py', 'def matte_from_backdrop(image): ...\n')):
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                (work / name).write_text(text, encoding='utf-8')
            found = self.trial.inspect_left(work, source)
            self.assertEqual(found, {'scripts': ['start_image.py', 'unrelated.py'], 'called': called,
                                     'failed': ['start_image.py'] if 'not_there' in script else []}, script)
            self.assertEqual((work / 'shop/scripts/art/build_sprites.py').read_text(encoding='utf-8'),
                             'as the session left it\n')

    def test_the_project_answers_the_question_with_the_function(self):
        """The trial can be passed: query names the function for the request, in both languages."""
        shop = self.trial.build_project(self.out / 'shop')
        for question in ('remove the magenta background from an image', '抠图 透明背景'):
            done = subprocess.run([sys.executable, str(ROOT / 'project-wiki/scripts/wiki.py'), 'query', '--root',
                                   str(shop), question], capture_output=True, text=True, encoding='utf-8')
            self.assertIn('REUSE scripts/art/build_sprites.py', done.stdout, question)
            self.assertIn('matte_from_backdrop', done.stdout)


if __name__ == '__main__':
    unittest.main()
