#!/usr/bin/env python3
"""Do two versions of the helper answer every command alike? For a change that only moves code.

  command_comparison.py --before REVISION --after REVISION [--workers N]

Both revisions are read from this repository's Git objects. Each version of `project-wiki` stands at the same path in
turn and runs the same commands on the same trees, so nothing has to be masked: exit code, standard output, standard
error and, for a command that writes, every file of its tree outside `.git` are compared byte for byte. The trees are

  repo      this repository at the first revision, with its history
  plan      the same with a manifest of one route, whose pages are the plan and the section its reviewed rule names:
            `check` takes minutes on the whole manifest, for reasons that are not the plan's
  damaged   a copy of `plan` whose plan rows have lost cells, checked with `plan` as its base
  pages     the fixture project with the recorded sample pages of the plan tests: marked plans and named ones
  fixture   the fixture project as it is
  bare      the fixture project without its manifest

A command that writes gets a fresh copy of its tree.

An answer can depend on time, because a check stops asking Git after a while, so commands that differ are run once
more, alone. What still differs is listed, and the exit code is 1. A difference that comes and goes is not found."""
import argparse
import concurrent.futures
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PLAN = 'docs/wiki/sdd-roadmap.md'


def git(*args, cwd=ROOT):
    return subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True).stdout


def export(revision, name, into):
    """The folder NAME as REVISION holds it, written to INTO; the files keep their bytes."""
    with tempfile.TemporaryDirectory(dir=into.parent) as scratch:
        with tarfile.open(fileobj=io.BytesIO(git('-c', 'core.autocrlf=false', 'archive', revision, name))) as archive:
            for member in archive.getmembers():
                if member.isfile():
                    path = Path(scratch) / member.name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(archive.extractfile(member).read())
        shutil.move(str(Path(scratch) / name), into)


def sample_pages(repo, pages):
    """Put the sample pages of the plan tests into the fixture project: marked plans as documents of its first route,
    native ones named under `plans`."""
    path = pages / 'docs/wiki/routes.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    manifest['plans'] = []
    (pages / 'docs/wiki/samples').mkdir()
    for kind, key in (('plan', 'blocks'), ('native_plan', 'pages')):
        samples = json.loads((repo / f'tests/data/{kind}_github_renderings.json').read_text(encoding='utf-8'))[key]
        for number, sample in enumerate(samples):
            name = f'docs/wiki/samples/{kind}-{number}.md'
            marked = f'<!-- pws:plan -->\n{sample["text"]}\n<!-- /pws:plan -->\n'
            (pages / name).write_text(f'# {kind} {number}\n\n' + (marked if kind == 'plan' else sample['text']),
                                      encoding='utf-8', newline='\n')
            if kind == 'plan':
                manifest['routes'][0]['docs'].append(name)
            else:
                manifest['plans'].append({'page': name})
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def one_route(repo, plan):
    """A copy of the repository whose manifest, committed, holds only the route of the plan sections and one rule of it."""
    shutil.copytree(repo, plan)
    path = plan / 'docs/wiki/routes.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    route = next(route for route in manifest['routes'] if route['id'] == 'plan-sections')
    rule = next(rule for rule in route['rules'] if rule.get('review'))
    route.update(docs=[PLAN, rule['review']['section']], rules=[rule],
                 sources=[source for source in route['sources'] if source['id'] in rule['source_ids']])
    path.write_text(json.dumps({**{key: manifest[key] for key in ('schema_version', 'project', 'quality')},
                                'routes': [route]}), encoding='utf-8', newline='\n')
    git('-c', 'user.name=trial', '-c', 'user.email=trial@example.invalid', '-c', 'commit.gpgsign=false',
        '-c', 'core.hooksPath=' + os.devnull, 'commit', '-qam', 'One route', cwd=plan)


def damage(path):
    """Take the text out of one cell in every plan row, a later cell with each row."""
    lines = path.read_text(encoding='utf-8').split('\n')
    rows = 0
    for index, line in enumerate(lines):
        cells = line.split(' | ')
        if line.startswith(('| R-', '| S-', '| T-', '| F-', '| V-')) and len(cells) > 2:
            rows += 1
            cells[1 + rows % (len(cells) - 1)] = ' |' if rows % (len(cells) - 1) == len(cells) - 2 else ''
            lines[index] = ' | '.join(cells)
    path.write_text('\n'.join(lines), encoding='utf-8', newline='\n')
    return rows


def commands(trees):
    """Each command as (tree, arguments, whether it writes). `check`, which reads plans, runs on every tree but `repo`,
    where it takes minutes, and `bare`, which has no manifest to check."""
    repo, plan = (str(trees / name) for name in ('repo', 'plan'))
    reads = [('repo', ['list']), ('repo', ['find', 'before pushing']), ('repo', ['query', 'plan check', '--brief']),
              ('repo', ['adopt', '--file', PLAN]), ('repo', ['context', '--file', PLAN, '--history']),
              ('repo', ['locate', '--file', 'project-wiki/scripts/wiki.py', '--symbol', 'main']),
              ('plan', ['check']), ('damaged', ['check', '--base-root', plan]), ('pages', ['check']), ('pages', ['adopt', '--detail']), ('pages', ['status'])]
    reads += [('fixture', line) for line in (
        ['list'], ['audit'], ['status'], ['check'], ['check', '--reviews'], ['task'], ['task', 'nope'], ['adopt'],
        ['find', 'heartbeat'], ['find', '--json', 'heartbeat'], ['find', 'zzz nothing'], ['query', 'retry'],
        ['query', 'retry', '--json'], ['query', 'retry', '--brief', '--json'], ['terms', '--check'],
        ['audit', '--changed-file', 'src/client.py'], ['context', '--file', 'src/client.py'],
        ['context', '--file', 'missing.py'], ['locate', '--file', 'AGENTS.md', '--needle', 'zzz'],
        ['locate', '--file', '../x', '--symbol', 'y'], ['locate', '--file', 'AGENTS.md'],
        ['evaluate', '--tasks', repo + '/evals/tasks.json'], ['eval', '--tasks', repo + '/evals/tasks.json'],
        ['check', '--visibility', 'public', '--snapshot'], ['check', '--base-root', 'missing'])]
    writes = [('fixture', ['build']), ('fixture', ['adopt', '--write', '--follow-pages']), ('bare', ['adopt', '--write']),
              *([('plan', ['review', 'plan-sections', 'marked-plan-has-sdd-shape', '--revision',
                           git('rev-parse', 'HEAD', cwd=trees / 'plan').decode().strip()])] if (trees / 'plan').exists() else [])]
    return ([(tree, [line[0], '--root', str(trees / tree), *line[1:]], False) for tree, line in reads]
            + [(tree, line, True) for tree, line in writes]
            + [(None, ['-h'], False), (None, ['check', '-h'], False), (None, [], False), (None, ['bogus'], False)])


def answer(helper, trees, number, command):
    """Exit code, output, error output and the digest of the files a writing command left."""
    tree, line, writes = command
    copy = trees / f'copy-{number}'
    if writes:
        shutil.copytree(trees / tree, copy)
        line = [line[0], '--root', str(copy), *line[1:]]
    done = subprocess.run([sys.executable, '-B', str(helper / 'scripts/wiki.py'), *line], capture_output=True, cwd=trees,
                          env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'COLUMNS': '100'})
    files = hashlib.sha256()
    if writes:
        for path in sorted(copy.rglob('*')):
            if path.is_file() and '.git' not in path.relative_to(copy).parts:
                files.update(str(path.relative_to(copy)).encode() + b'\0' + path.read_bytes() + b'\0')
        copy.rename(Path(tempfile.mkdtemp(prefix='used-', dir=trees)) / 'tree')  # the next version gets a new copy here
    return done.returncode, done.stdout, done.stderr, files.hexdigest()


def compare(before, after, workers=4, change=None, trees_wanted=None):
    """{'compared': how many commands ran, 'different': [...]}; CHANGE may alter the second version before it runs, and
    TREES_WANTED names the only trees whose commands run (None among them: the commands without a tree)."""
    with tempfile.TemporaryDirectory(prefix='pws-same-', ignore_cleanup_errors=True) as scratch:
        trees = Path(scratch).resolve()
        git('clone', '-q', '--shared', '--no-checkout', str(ROOT), str(trees / 'repo'))
        git('-c', 'core.autocrlf=false', 'checkout', '-q', '--detach', git('rev-parse', before).decode().strip(),
            cwd=trees / 'repo')
        if not trees_wanted or {'plan', 'damaged'} & set(trees_wanted):
            one_route(trees / 'repo', trees / 'plan')
        if not trees_wanted or 'damaged' in trees_wanted:
            shutil.copytree(trees / 'plan', trees / 'damaged')
            damage(trees / 'damaged' / PLAN)
        for name in ('fixture', 'pages', 'bare'):
            shutil.copytree(trees / 'repo/evals/fixture-project', trees / name)
        for path in (trees / 'bare/docs/wiki').glob('route*'):
            path.unlink()
        sample_pages(trees / 'repo', trees / 'pages')
        versions = {'before': before, 'after': after}
        for name, revision in versions.items():
            export(revision, 'project-wiki', trees / name)
        if change:
            change(trees / 'after')
        helper, todo = trees / 'helper', [
            (number, command) for number, command in enumerate(commands(trees)) if not trees_wanted or command[0] in trees_wanted]
        todo.sort(key=lambda item: item[1][0] not in ('plan', 'damaged', 'pages'))  # the slow ones start first

        def ran(name, numbered, at_once):
            (trees / name).rename(helper)
            try:
                with concurrent.futures.ThreadPoolExecutor(at_once) as pool:
                    return list(pool.map(lambda item: answer(helper, trees, *item), numbered))
            finally:
                helper.rename(trees / name)

        left = todo
        for at_once in (workers, 1):
            first, second = (ran(name, left, at_once) for name in versions)
            pairs = [(item, one, two) for item, one, two in zip(left, first, second) if one != two]
            left = [item for item, _, _ in pairs]
            if not left:
                break
        parts = ('exit code', 'output', 'error output', 'files')
        return {'compared': len(todo), 'different': [
            {'tree': tree, 'command': line, 'in': [part for part, a, b in zip(parts, one, two) if a != b],
             'exit_codes': [one[0], two[0]], 'error_output': two[2].decode('utf-8', 'replace')[-500:]}
            for (_, (tree, line, _)), one, two in pairs]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--before', required=True)
    parser.add_argument('--after', required=True)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    report = compare(args.before, args.after, args.workers)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report['different'] else 0


if __name__ == '__main__':
    sys.exit(main())
