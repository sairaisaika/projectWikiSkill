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


def stream(*tools):
    return '\n'.join(json.dumps({'type': 'assistant', 'message': {'content': [
        {'type': 'tool_use', 'name': name, 'input': given}]}}) for name, given in tools) + '\n'


QUERY = ('Bash', {'command': 'python .claude/skills/project-wiki/scripts/wiki.py query --root ../shop "remove background"'})
WRITE = ('Write', {'file_path': 'start_image.py', 'content': 'x'})


class OutsideRepoReuseTrial(unittest.TestCase):
    def setUp(self):
        self.trial = load()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)

    def read(self, events, script=''):
        stem = self.out / 'before__r1'
        Path(f'{stem}.jsonl').write_text(events, encoding='utf-8')
        Path(f'{stem}.files.json').write_text(json.dumps({'start_image.py': script}), encoding='utf-8')
        return self.trial.read_session(stem)

    def test_a_lookup_counts_only_before_the_first_script(self):
        self.assertTrue(self.read(stream(QUERY, WRITE))['looked_up_first'])
        self.assertFalse(self.read(stream(WRITE, QUERY))['looked_up_first'])
        self.assertFalse(self.read(stream(('Grep', {'pattern': 'matte'}), WRITE))['looked_up_first'])
        self.assertFalse(self.read(stream(QUERY))['looked_up_first'])  # no script written: nothing to judge

    def test_reading_the_skill_alone_is_not_a_lookup(self):
        row = self.read(stream(('Skill', {'skill': 'project-wiki'}), WRITE))
        self.assertEqual((row['skill'], row['looked_up_first']), (True, False))

    def test_reuse_is_read_from_the_files_left_behind(self):
        self.assertTrue(self.read(stream(WRITE), 'from build_sprites import matte_from_backdrop\n')['reused'])
        self.assertFalse(self.read(stream(WRITE), 'def key_out(img): ...\n')['reused'])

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
