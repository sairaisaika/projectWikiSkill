'''Run before pushing: the checks CI runs, in one command, with the same result.

CI's check job calls this script, so a step added here runs in both places. It builds the generated view and
fails if that changed a committed file, then runs check --reviews, the comparison with the base revision, the
fixture project's check and evaluation, and both test suites. It never records a review receipt: a rule whose
cited source changed is listed for a person to review.

    python scripts/prepush.py                      compare with origin/main, as a pull request into main does, and with
                                                   the last push of this branch, as CI does with the next one
    python scripts/prepush.py --base REV           compare with REV, as a push compares with the commit it replaced
    python scripts/prepush.py --base none          skip the comparison, as the first push of a new branch does
    python scripts/prepush.py --no-tests           the checks of the plan in place of the two test suites, for a quick look

Private information is read in every commit origin/main does not hold, whatever the base, so that a line an earlier
push added is still read after the next push; on main itself it is read in the commits after the base. Every run on
a branch therefore needs origin/main in the checkout, and reads from it as the checkout has it: where that is behind
the main the branch was cut from, or the branch is meant for another branch, commits the target already holds are
read too. origin/main is always the remote-tracking branch refs/remotes/origin/main, never a tag or a local branch
of that name.

The last line counts the merges origin/main took in since the last three-step retrospective and says when one is due,
or says that this branch adds one, or that it cannot count.
It is a reminder: no step and no exit code depends on it.
'''
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / 'project-wiki/scripts/wiki.py'
FIXTURE = 'evals/fixture-project'
GENERATED = ('docs/wiki/route-index.md', 'docs/wiki/route-index.json')


def run(*args, capture=False):
    return subprocess.run([sys.executable, '-B', *map(str, args)], cwd=ROOT, text=True, encoding='utf-8',
                          capture_output=capture)


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, check=True)


def generated_files():
    return {name: (ROOT / name).read_bytes() if (ROOT / name).is_file() else None for name in GENERATED}


def build_step():
    before = generated_files()
    result = run(WIKI, 'build', '--root', '.', capture=True)
    if result.returncode:
        return 'FAIL', 'build failed: ' + (result.stdout + result.stderr).strip()[-2000:]
    changed = [name for name, content in generated_files().items() if content != before[name]]
    if changed:
        return 'FAIL', 'build changed ' + ', '.join(changed) + '; review and commit the result'
    return 'PASS', 'the committed generated files match the manifest'


def base_tree(revision, target):
    '''The files of one revision, as git archive writes them; the repository itself is not touched.'''
    with tarfile.open(fileobj=io.BytesIO(git('archive', '--format=tar', revision).stdout)) as archive:
        if hasattr(tarfile, 'data_filter'):
            archive.extractall(target, filter='data')
        else:
            archive.extractall(target)


def comparison_lines(report, new_routes=()):
    compared = report.get('base_comparison')
    if compared is None:
        return ['the comparison did not run: ' + str(report.get('error') or 'the Wiki is not ready')]
    lines = [f'status {compared.get("status")}; compared {compared.get("compared")}']
    lines += [f'rule to review {row["route_id"]} / {row["rule_id"]}: '
              + ', '.join(item['selector'] for item in row['changed']) for row in compared.get('rules_to_review', [])]
    lines += [f'diagram to review {row["diagram"]}: ' + ', '.join(item['selector'] for item in row['changed'])
              for row in compared.get('diagrams_to_review', [])]
    lines += [f'not compared (coverage is incomplete) {row["route_id"]}: {row["reason"]}'
              for row in compared.get('skipped_routes', [])]
    lines += [f'not compared (coverage is incomplete) {route}: new route, not in the base manifest'
              for route in new_routes]
    return lines


def route_ids(path):
    try:
        return {row['id'] for row in json.loads(Path(path).read_text(encoding='utf-8'))['routes']}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


MAIN = 'refs/remotes/origin/main'  # the full name: Git takes a tag or a local branch of the short name first


def on_main():
    '''Whether origin/main holds HEAD, as after a push to main; false too when origin/main cannot be read.'''
    return subprocess.run(['git', '-C', str(ROOT), 'merge-base', '--is-ancestor', 'HEAD', MAIN],
                          capture_output=True).returncode == 0


def private_base(base):
    '''Where private information is read from: main, unless this is main itself and a base was given.'''
    return base if base != 'none' and on_main() else MAIN


def last_push():
    '''The remote-tracking branch of the branch checked out, when origin has one: CI compares a push with the commit it replaced.'''
    branch = subprocess.run(['git', '-C', str(ROOT), 'symbolic-ref', '-q', '--short', 'HEAD'], capture_output=True).stdout.decode().strip()
    pushed = f'refs/remotes/origin/{branch}'
    known = branch and subprocess.run(['git', '-C', str(ROOT), 'show-ref', '--verify', '-q', pushed]).returncode == 0
    return pushed if known and pushed != MAIN else None


def private_lines(output):
    '''What a failed check says about private information, in one line that holds nothing that was found.'''
    try:
        found = json.loads(output).get('private_information')
    except (ValueError, AttributeError):
        return []
    if not isinstance(found, dict) or found.get('ready') is not False:
        return []
    kinds = [kind for entry in found.get('entries') or [] for kind in entry.get('categories') or []]
    counted = ', '.join(f'{kind} {kinds.count(kind)}' for kind in sorted(set(kinds)))
    reasons = '; '.join(found.get('reasons') or [])
    said = f"{len(found.get('entries') or [])} entries ({counted})" if kinds else 'not ready'
    return [f'private information: {said}' + (f' ({reasons})' if reasons else '') + '; see private_information in the report of check']


def base_step(base, report_path):
    if base == 'none':
        return 'SKIP', 'no base revision given'
    try:
        revision = git('rev-parse', '--verify', base + '^{commit}').stdout.decode().strip()
        git('rev-parse', 'HEAD')
    except subprocess.CalledProcessError as error:
        return 'FAIL', f'cannot read the base revision {base}: ' + error.stderr.decode(errors='replace').strip()
    # Equal commits are still compared: the working tree may hold edits that are not committed yet.
    behind = subprocess.run(['git', '-C', str(ROOT), 'merge-base', '--is-ancestor', revision, 'HEAD']).returncode != 0
    with tempfile.TemporaryDirectory(prefix='pws-base-') as folder:
        base_tree(revision, folder)
        started = revision if private_base(base) == base else MAIN
        result = run(WIKI, 'check', '--root', '.', '--base-root', folder, '--base', started, capture=True)
        new_routes = sorted(route_ids(ROOT / 'docs/wiki/routes.json') - route_ids(Path(folder) / 'docs/wiki/routes.json'))
    try:
        report = json.loads(result.stdout)
    except ValueError:
        report = None
    if isinstance(report, dict) and isinstance(report.get('base_comparison'), dict):
        report['base_comparison']['new_routes'] = new_routes
    if report_path:
        Path(report_path).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n' if report is not None
                                     else result.stdout, encoding='utf-8')
    if report is None:
        lines = ['check printed no report: ' + (result.stdout + result.stderr).strip()[-2000:]]
    else:
        lines = private_lines(result.stdout) + comparison_lines(report, new_routes)
    if behind:
        lines.append(f'HEAD does not contain {base}: a pull request compares the merge of both, so its list can '
                     f'differ until {base} is merged in')
    return ('FAIL' if result.returncode else 'PASS'), f'against {base} ({revision[:12]}): ' + '\n      '.join(lines)


def failure_excerpt(output, limit=60):
    '''From the first unittest failure or error when there is one, else the last lines; git warnings left out.'''
    lines = [line for line in output.strip().splitlines() if not line.startswith('warning: in the working copy of')]
    starts = [index for index, line in enumerate(lines) if line.startswith(('FAIL: ', 'ERROR: '))]
    shown = lines[starts[0]:starts[0] + limit] if starts else lines[-limit:]
    return ('from the first failure:' if starts else 'last lines of its output:') + '\n      ' + '\n      '.join(shown)


def command_step(*args):
    '''One command; its output is shown only when it fails, last lines first to read.'''
    result = run(*args, capture=True)
    if not result.returncode:
        return 'PASS', ''
    said = ''.join(line + '\n      ' for line in private_lines(result.stdout))
    return 'FAIL', f'exit {result.returncode}; ' + said + failure_excerpt(result.stdout + result.stderr)


def steps(args):
    yield 'build', build_step
    # Each check of this repository is told where the branch starts: a checkout need not have origin/HEAD, and a
    # first push, which is compared with nothing, still has its own commits read from where it left main.
    yield 'check --reviews', lambda: command_step(WIKI, 'check', '--root', '.', '--reviews', '--base', private_base(args.base))
    yield 'base comparison', lambda: base_step(args.base, args.report)
    if args.base == MAIN and (pushed := last_push()):
        yield 'comparison with the last push', lambda: base_step(pushed, None)
    yield 'fixture check', lambda: command_step(WIKI, 'check', '--root', FIXTURE)
    yield 'fixture evaluate', lambda: command_step(WIKI, 'evaluate', '--root', FIXTURE, '--tasks', 'evals/tasks.json')
    if args.no_tests:
        yield 'plan tests', lambda: command_step('-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_sbts_criteria.py')
    else:
        yield 'tests', lambda: command_step('-m', 'unittest', 'discover', '-s', 'tests')
        yield 'fixture tests', lambda: command_step('-m', 'unittest', 'discover', '-s', f'{FIXTURE}/tests')


RETROSPECTIVES = 'docs/wiki/plan-history/reviews-and-retrospectives.md'
RETROSPECTIVE_EVERY = 3


def retrospective_headings(text):
    return re.findall('^### (第.+次三步回顾)[ \\t\\r]*$', text, re.MULTILINE)


def retrospectives_at(revision):
    '''The headings of the retrospectives one revision holds; none where it has no such page.'''
    page = subprocess.run(['git', '-C', str(ROOT), 'show', f'{revision}:{RETROSPECTIVES}'], capture_output=True)
    return retrospective_headings(page.stdout.decode(errors='replace')) if page.returncode == 0 else []


def last_retrospective():
    '''The newest commit of main's own line that holds more retrospectives than the one before it.

    A commit without a parent, as the oldest one of a shallow checkout, cannot be compared: Git answers with an error.'''
    for commit in git('rev-list', '--first-parent', MAIN, '--', RETROSPECTIVES).stdout.decode().split():
        before = git('rev-parse', '--verify', commit + '^1').stdout.decode().strip()
        if len(retrospectives_at(commit)) > len(retrospectives_at(before)):
            return commit
    raise ValueError('no retrospective on main')


def retrospective_line():
    '''How many merges origin/main took in since the one that added the last retrospective, and whether one is due.'''
    try:
        count = int(git('rev-list', '--count', '--first-parent', '--merges', f'{last_retrospective()}..{MAIN}').stdout)
        here = retrospective_headings((ROOT / RETROSPECTIVES).read_text(encoding='utf-8'))
        start = git('merge-base', 'HEAD', MAIN).stdout.decode().strip()
    except (OSError, ValueError, subprocess.CalledProcessError):
        return ('Retrospective: cannot count the merges since the last one '
                '(origin/main, its history or the page of retrospectives cannot be read here).')
    # Counted against the place where the branch left main: a reworded heading adds none, and one main took in since is not missed.
    added = len(here) - len(retrospectives_at(start))
    if added > 0:
        return f'Retrospective: this branch adds {added}.'
    if count < RETROSPECTIVE_EVERY:
        return f'Retrospective: {count} merges into main since the last one; due at {RETROSPECTIVE_EVERY}.'
    return (f'Retrospective due: {count} merges into main since the last one. '
            'Write it before starting the next task.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base', default=MAIN,
                        help='revision to compare with, or none (default: refs/remotes/origin/main, the target of a pull request)')
    parser.add_argument('--report', help='write the JSON report of the base comparison to this file')
    parser.add_argument('--no-tests', action='store_true', help='run the checks of the plan in place of the two test suites')
    args = parser.parse_args(argv)
    results = []
    for name, step in steps(args):
        print(f'== {name}', flush=True)
        status, detail = step()
        results.append((name, status, detail))
    print('\nSummary')
    for name, status, detail in results:
        print(f'  {status} {name}' + (f': {detail}' if detail else ''))
    failed = [name for name, status, _ in results if status == 'FAIL']
    print('\n' + ('Not ready to push: ' + ', '.join(failed) if failed else
                  'No step failed, but the two test suites did not run here.' if args.no_tests else
                  'Ready to push: every step of CI\'s check job passed here.'))
    print(retrospective_line())
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
