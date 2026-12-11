import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location('entry_style_trial', ROOT / 'evals' / 'entry_style_trial.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stream(tools, answer):
    """A minimal stream-json transcript: one assistant tool call per (name, input), then the result."""
    lines = []
    for name, given in tools:
        lines.append({'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': name, 'input': given}]}})
        lines.append({'type': 'user', 'message': {'content': [{'type': 'tool_result', 'content': 'x' * 10}]}})
    lines.append({'type': 'result', 'result': answer, 'usage': {'input_tokens': 5, 'output_tokens': 7},
                  'total_cost_usd': 0.5})
    return '\n'.join(json.dumps(line) for line in lines) + '\n'


class Plan(unittest.TestCase):
    def setUp(self):
        self.trial = load()
        self.out = Path(tempfile.mkdtemp())

    def test_repeats_name_one_file_per_run(self):
        tasks = self.trial.TASK_SETS['first'][:2]
        planned = self.trial.plan(self.out, ['description', 'agents'], tasks, 3)
        names = sorted(self.trial.run_file(self.out, arm, task, run).name for arm, task, run in planned)
        self.assertEqual(len(names), 12)
        self.assertIn(f'agents__{tasks[0]["id"]}__r3.jsonl', names)

    def test_a_finished_run_is_not_planned_again_and_an_unfinished_one_is(self):
        task = self.trial.TASK_SETS['first'][0]
        self.trial.run_file(self.out, 'agents', task, 1).write_text(stream([], 'done'), encoding='utf-8')
        self.trial.run_file(self.out, 'agents', task, 2).write_text('{"type": "system"}\n', encoding='utf-8')
        planned = self.trial.plan(self.out, ['agents'], [task], 2)
        self.assertEqual([run for _, _, run in planned], [2])

    def test_a_line_logged_after_the_result_does_not_make_a_run_unfinished(self):
        task = self.trial.TASK_SETS['first'][0]
        path = self.trial.run_file(self.out, 'agents', task, 1)
        path.write_text(stream([], 'done') + '{"type": "system", "subtype": "hook_response"}\n', encoding='utf-8')
        self.assertTrue(self.trial.finished(path))
        self.assertEqual(self.trial.plan(self.out, ['agents'], [task], 1), [])

    def test_a_finished_transcript_from_before_repeats_counts_as_run_one(self):
        task = self.trial.TASK_SETS['first'][0]
        (self.out / f'agents__{task["id"]}.jsonl').write_text(stream([], 'done'), encoding='utf-8')
        self.assertEqual([run for _, _, run in self.trial.plan(self.out, ['agents'], [task], 2)], [2])

    def test_a_finished_old_name_wins_over_an_unfinished_run_one(self):
        task = self.trial.TASK_SETS['first'][1]
        (self.out / f'agents__{task["id"]}.jsonl').write_text(stream([], 'run_build build'), encoding='utf-8')
        self.trial.run_file(self.out, 'agents', task, 1).write_text('{"type": "system"}\n', encoding='utf-8')
        self.assertEqual(self.trial.plan(self.out, ['agents'], [task], 1), [])
        with contextlib.redirect_stdout(io.StringIO()):
            rows = self.trial.score(self.out, False, 'first')
        self.assertEqual([(row['run'], row['correct']) for row in rows], [(1, True)])

    def test_the_second_set_has_its_own_ids_and_every_task_can_be_scored(self):
        first = {task['id'] for task in self.trial.TASK_SETS['first']}
        second = self.trial.TASK_SETS['second']
        self.assertGreaterEqual(len(second), 8)
        self.assertFalse(first & {task['id'] for task in second})
        for task in second:
            self.assertTrue(task['all'] and task['any'], task['id'])


class Score(unittest.TestCase):
    def setUp(self):
        self.trial = load()
        self.out = Path(tempfile.mkdtemp())
        self.task = self.trial.TASK_SETS['first'][1]  # all: run_build; any: build

    def test_wiki_use_reads_and_correctness_come_from_the_transcript(self):
        path = self.out / 'x.jsonl'
        path.write_text(stream([('Bash', {'command': 'python project-wiki/scripts/wiki.py find --root . q'}),
                                ('Read', {'file_path': 'a.py'}), ('Grep', {'pattern': 'b'})],
                               'run_build, called by build'), encoding='utf-8')
        row = self.trial.read_session(path, self.task)
        self.assertEqual((row['used_wiki'], row['wiki_first_at'], row['reads'], row['files_opened'], row['correct']),
                         (True, 1, 2, 1, True))
        path.write_text(stream([('Read', {'file_path': 'a.py'})], 'write_index'), encoding='utf-8')
        row = self.trial.read_session(path, self.task)
        self.assertEqual((row['used_wiki'], row['correct']), (False, False))

    def test_repeated_runs_are_counted_per_arm_and_per_task(self):
        for run, answer in [(1, 'run_build via build'), (2, 'nothing'), (3, 'run_build in build')]:
            self.trial.run_file(self.out, 'agents', self.task, run).write_text(stream([], answer), encoding='utf-8')
        self.trial.run_file(self.out, 'description', self.task, 1).write_text(
            stream([('Read', {'file_path': 'a.py'})], 'nothing'), encoding='utf-8')
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            rows = self.trial.score(self.out, False, 'first')
        self.assertEqual(sorted((row['arm'], row['run']) for row in rows),
                         [('agents', 1), ('agents', 2), ('agents', 3), ('description', 1)])
        text = printed.getvalue()
        self.assertRegex(text, r'agents\s+3\s+0\s+0\s+2\b')
        self.assertIn(f'{self.task["id"]}: description 0/1 agents 2/3', text)

    def test_an_unfinished_run_is_left_out_of_the_scores_and_counted_apart(self):
        self.trial.run_file(self.out, 'agents', self.task, 1).write_text(stream([], 'run_build build'), encoding='utf-8')
        self.trial.run_file(self.out, 'agents', self.task, 2).write_text(
            stream([('Read', {'file_path': 'a.py'})], '').rsplit('\n', 2)[0] + '\n', encoding='utf-8')
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            rows = self.trial.score(self.out, False, 'first')
        self.assertEqual([(row['run'], row['correct']) for row in rows], [(1, True)])
        self.assertIn(f'{self.task["id"]}: agents 1/1', printed.getvalue())
        self.assertIn('unfinished runs left out: 1', printed.getvalue())

    def test_a_transcript_from_before_repeats_is_read_as_run_one(self):
        (self.out / f'agents__{self.task["id"]}.jsonl').write_text(stream([], 'run_build build'), encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()):
            rows = self.trial.score(self.out, False, 'first')
        self.assertEqual([(row['arm'], row['run'], row['correct']) for row in rows], [('agents', 1, True)])



class Groups(unittest.TestCase):
    """Questions read from a file outside the repository, scored by how many required places an answer names."""

    def setUp(self):
        self.trial = load()
        self.out = Path(tempfile.mkdtemp())
        self.task = {'id': 'q1', 'prompt': 'add a colour family',
                     'groups': [['palettes.ts'], ['appearance.ts'], ['migration', 'CHECK']]}

    def test_a_question_file_replaces_the_built_in_sets(self):
        path = self.out / 'questions.json'
        path.write_text(json.dumps([self.task]), encoding='utf-8')
        self.assertEqual(self.trial.load_tasks(None, str(path)), [self.task])
        self.assertEqual(self.trial.load_tasks('second', None), self.trial.TASK_SETS['second'])

    def test_recall_is_the_share_of_groups_named_and_correct_needs_all(self):
        path = self.out / 'x.jsonl'
        path.write_text(stream([], 'Edit palettes.ts and add a migration.'), encoding='utf-8')
        row = self.trial.read_session(path, self.task)
        self.assertEqual((row['correct'], round(row['recall'], 2)), (False, 0.67))
        path.write_text(stream([], 'palettes.ts, contracts/appearance.ts and the CHECK'), encoding='utf-8')
        row = self.trial.read_session(path, self.task)
        self.assertEqual((row['correct'], row['recall']), (True, 1.0))
        path.write_text(stream([], 'Write a migration that changes the CHECK.'), encoding='utf-8')
        self.assertEqual(round(self.trial.read_session(path, self.task)['recall'], 2), 0.33)

    def test_shell_commands_other_than_the_wiki_are_counted(self):
        path = self.out / 'x.jsonl'
        path.write_text(stream([('Bash', {'command': 'grep -rn palette src'}),
                                ('Bash', {'command': 'python3 /x/wiki.py find --root . q'})], 'palettes.ts'),
                        encoding='utf-8')
        row = self.trial.read_session(path, self.task)
        self.assertEqual((row['other_shell'], row['used_wiki']), (1, True))

    def test_a_command_that_only_mentions_the_helper_is_not_wiki_use(self):
        path = self.out / 'x.jsonl'
        path.write_text(stream([('Bash', {'command': 'grep -n run_build project-wiki/scripts/wiki.py'}),
                                ('Bash', {'command': 'cat project-wiki/scripts/wiki.py | head'})], 'palettes.ts'),
                        encoding='utf-8')
        row = self.trial.read_session(path, self.task)
        self.assertEqual((row['other_shell'], row['used_wiki'], row['wiki_first_at']), (2, False, None))
        path.write_text(stream([('Bash', {'command': 'cd base && python3 -B /x/scripts/wiki.py query --root . q'})],
                               'palettes.ts'), encoding='utf-8')
        row = self.trial.read_session(path, self.task)
        self.assertEqual((row['other_shell'], row['used_wiki']), (0, True))
        path.write_text(stream([('Bash', {'command': 'W=/x/scripts/wiki.py; python3 $W find --root . "q"'})],
                               'palettes.ts'), encoding='utf-8')
        self.assertTrue(self.trial.read_session(path, self.task)['used_wiki'])
        path.write_text(stream([('Bash', {'command': 'W=/x/scripts/wiki.py; grep -n main $W'})], 'palettes.ts'),
                        encoding='utf-8')
        self.assertFalse(self.trial.read_session(path, self.task)['used_wiki'])

    def test_only_a_command_that_executes_the_helper_is_a_run(self):
        runs = self.trial.runs_helper
        for command in ['python project-wiki/scripts/wiki.py find --root . q',
                        'cd base && python3 -B /x/scripts/wiki.py query --root . q',
                        'timeout 60 python3 "/x/scripts/wiki.py" context --root . --file a.py',
                        'W=/x/scripts/wiki.py; python3 $W find --root . q',
                        'W="/x/scripts/wiki.py"; echo; python3 -B "${W}" query --root . q',
                        'PYTHONDONTWRITEBYTECODE=1 python3 project-wiki/scripts/wiki.py find --root . q',
                        '  python3 /x/wiki.py find --root . q',
                        'ls; timeout -s KILL 60 env A=1 python3 -B /x/wiki.py find --root . q',
                        'cd base\npython3 /x/wiki.py find --root . q',
                        'python3 -X utf8 -W ignore /x/wiki.py find --root . q',
                        '# Inspect ownership\npython3 /x/wiki.py find --root . q',
                        'echo "a # b"; python3 /x/wiki.py find --root . q',
                        "cat > n.md <<-EOF\ntext\n\tEOF\npython3 /x/wiki.py find --root . q",
                        'echo "<<EOF"\npython3 /x/wiki.py find --root . q',
                        'cat <<< hello\npython3 /x/wiki.py find --root . q',
                        '# see <<EOF\npython3 /x/wiki.py find --root . q',
                        'python3 -BX utf8 /x/wiki.py find --root . q',
                        "cat <<'END-TEXT'\ntext\nEND-TEXT\npython3 /x/wiki.py find --root . q",
                        'cat <<"E\\$OF"\ntext\nE$OF\npython3 /x/wiki.py find --root . q',
                        'cat <<"a\\"b"\ntext\na"b\npython3 /x/wiki.py find --root . q',
                        'cat <<"E\\\nOF"\ntext\nEOF\npython3 /x/wiki.py find --root . q',
                        'cat <<E\\\nOF\ntext\nEOF\npython3 /x/wiki.py find --root . q',
                        'python3 \\\n  /x/wiki.py find --root . q',
                        "echo 'a\\\nb'; python3 /x/wiki.py find --root . q",
                        'echo "it\'s"; python3 \\\n /x/wiki.py find --root . q',
                        "echo \\\\'x'; python3 \\\n /x/wiki.py find --root . q",
                        "echo \\' ; python3 \\\n /x/wiki.py find --root . q"]:
            self.assertTrue(runs(command), command)
        for command in ['python3 -c \'print(open("project-wiki/scripts/wiki.py").read())\'',
                        "printf 'python3 /x/wiki.py find --root . q'",
                        'echo python3 /x/wiki.py find',
                        'grep -n main project-wiki/scripts/wiki.py',
                        'python3 -m pydoc project-wiki/scripts/wiki.py',
                        'W=/x/wiki.py; grep main $W; echo python3 $W',
                        "echo 'timeout 60 python3 /x/wiki.py find --root . q'",
                        'echo "a; python3 /x/wiki.py find"',
                        "python3 - <<'E'\nimport subprocess; subprocess.run(['cat', '/x/wiki.py'])\nE",
                        'file /x/wiki.py /usr/bin/python3',
                        'echo ";" python3 /x/wiki.py find',
                        'echo \\; python3 /x/wiki.py find',
                        "python3 -c 'pass # wiki.py'",
                        'W=/x/wiki.py; python3 W find',
                        'ls # ; python3 /x/wiki.py find',
                        "cat > notes.md <<'EOF'\npython3 /x/wiki.py find --root . q\nEOF",
                        "cat <<'END-TEXT'\npython3 /x/wiki.py find\nEND-TEXT",
                        'cat <<\\EOF\npython3 /x/wiki.py find\nEOF',
                        "python3 -Bc 'pass # wiki.py'",
                        "python3 -Im json.tool /x/wiki.py",
                        "cat <<''\npython3 /x/wiki.py find\n\nls",
                        'cat <<\\\n  EOF\npython3 /x/wiki.py find\nEOF',
                        'python3 /x/wiki.py\\\n#suffix',
                        "cat <<'E\\\nOF'\ntext\nEOF\npython3 /x/wiki.py find"]:
            self.assertFalse(runs(command), command)

    def test_score_reads_the_question_file_and_prints_mean_recall(self):
        path = self.out / 'questions.json'
        path.write_text(json.dumps([self.task]), encoding='utf-8')
        self.trial.run_file(self.out, 'agents', self.task, 1).write_text(stream([], 'palettes.ts'), encoding='utf-8')
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            rows = self.trial.score(self.out, False, self.trial.load_tasks(None, str(path)))
        self.assertEqual(len(rows), 1)
        self.assertIn('mean recall agents 0.33', printed.getvalue())


if __name__ == '__main__':
    unittest.main()
