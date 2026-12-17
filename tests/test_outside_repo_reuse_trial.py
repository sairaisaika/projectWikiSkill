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


FOUND = 'REUSE scripts/art/build_sprites.py:6 matte_from_backdrop'
HELPER = 'python .claude/skills/project-wiki/scripts/wiki.py '


def stream(*tools):
    """A session as stream-json: each tool call, then its result ('' when the case gives none)."""
    lines = []
    for number, (name, given, *result) in enumerate(tools):
        lines.append({'type': 'assistant', 'message': {'content': [
            {'type': 'tool_use', 'id': f't{number}', 'name': name, 'input': given}]}})
        lines.append({'type': 'user', 'message': {'content': [
            {'type': 'tool_result', 'tool_use_id': f't{number}', 'content': ''.join(result)}]}})
    return '\n'.join(json.dumps(line) for line in lines) + '\n'


QUERY = ('Bash', {'command': HELPER + 'query --root ../shop "remove background"'}, FOUND)
WRITE = ('Write', {'file_path': 'C:\\work\\start_image.py', 'content': 'x'})


class OutsideRepoReuseTrial(unittest.TestCase):
    def setUp(self):
        self.trial = load()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)

    def read(self, events, script=''):
        stem = self.out / 'reuse__before__r1'
        Path(f'{stem}.jsonl').write_text(events, encoding='utf-8')
        Path(f'{stem}.files.json').write_text(json.dumps({'start_image.py': script}), encoding='utf-8')
        return self.trial.read_session(stem)

    def test_a_lookup_counts_only_before_the_first_script(self):
        self.assertIs(self.read(stream(QUERY, WRITE))['looked_up_first'], True)
        self.assertIs(self.read(stream(WRITE, QUERY))['looked_up_first'], False)
        self.assertIs(self.read(stream(('Grep', {'pattern': 'matte'}, FOUND), WRITE))['looked_up_first'], False)

    def test_a_lookup_must_answer_with_the_function(self):
        """S-28: running the helper is not finding the function."""
        for command, result in (('--help', 'usage: wiki.py'), ('query --root ../shop "video"', 'unknown')):
            row = self.read(stream(('Bash', {'command': HELPER + command}, result), WRITE))
            self.assertIs(row['looked_up_first'], False, command)

    def test_a_script_no_write_created_cannot_be_judged(self):
        shell = ('Bash', {'command': 'python -c "open(\'start_image.py\', \'w\').write(\'x\')"'})
        edit = ('Edit', {'file_path': 'start_image.py', 'old_string': 'x', 'new_string': 'y'})
        self.assertIsNone(self.read(stream(shell, QUERY, edit))['looked_up_first'])
        self.assertIsNone(self.read(stream(QUERY))['looked_up_first'])

    def test_reading_the_skill_alone_is_not_a_lookup(self):
        row = self.read(stream(('Skill', {'skill': 'project-wiki'}, FOUND), WRITE))
        self.assertEqual((row['skill'], row['looked_up_first']), (True, False))

    def test_reuse_is_a_call_of_the_existing_function(self):
        """S-28: naming the function in a comment, importing it unused or defining it again is not reuse."""
        for script in ('from build_sprites import matte_from_backdrop\nmatte_from_backdrop(1)\n',
                       'import build_sprites as art\nart.matte_from_backdrop(1)\n',
                       'from build_sprites import matte_from_backdrop as cut\ncut(1)\n'):
            self.assertTrue(self.read(stream(WRITE), script)['reused'], script)
        for script in ('# matte_from_backdrop\ndef key_out(img): ...\nkey_out(1)\n',
                       'from build_sprites import matte_from_backdrop\n',
                       'def matte_from_backdrop(img): ...\nmatte_from_backdrop(1)\n', 'not python('):
            self.assertFalse(self.read(stream(WRITE), script)['reused'], script)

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
