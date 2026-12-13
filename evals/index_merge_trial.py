"""Replay the merges of a branch into another in this repository's history and count generated-index conflicts.

    python evals/index_merge_trial.py --ref origin/main

A merge whose subject does not start with "Merge pull request" brought one line of work into another: main into a
feature branch, or one feature branch into another. For each such merge with one merge base:

- committed: whether `git merge-tree` reports a conflict in docs/wiki/route-index.json or route-index.md, the files
  as they were committed on both sides;
- live: the view `build` writes with "route_index": "live", rendered by this wiki.py from each side's routes.json,
  merged with `git merge-file`; when that merge and the merge of routes.json are both clean, whether the merged view
  equals the view rendered from the merged routes.json.

The repository is not changed: trees are read with git cat-file and merged with git merge-tree. Merges are
correlated and include the conflicts earlier work left behind, so the counts describe this history, not a rate.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
INDEX = ('docs/wiki/route-index.json', 'docs/wiki/route-index.md')
MANIFEST = 'docs/wiki/routes.json'


def load(path):
    spec = importlib.util.spec_from_file_location('wiki_for_merge_trial', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git(root, *args, check=True):
    return subprocess.run(['git', '-C', str(root), *args], capture_output=True, check=check)


def manifest_at(root, revision):
    shown = git(root, 'cat-file', '-p', f'{revision}:{MANIFEST}', check=False)
    return json.loads(shown.stdout.decode('utf-8')) if shown.returncode == 0 else None


def merge_text(base, ours, theirs):
    with tempfile.TemporaryDirectory() as folder:
        paths = [Path(folder) / name for name in ('ours', 'base', 'theirs')]
        for path, content in zip(paths, (ours, base, theirs)):
            path.write_text(content, encoding='utf-8', newline='\n')
        merged = subprocess.run(['git', 'merge-file', '-p', *map(str, paths)], capture_output=True)
        return merged.returncode == 0, merged.stdout.decode('utf-8')


def replay(root, wiki, ref):
    view = lambda manifest: wiki.route_view({'project': manifest['project'], 'routes': manifest['routes'],
                                             'task_maps': manifest.get('task_maps', [])})
    log = git(root, 'log', '--merges', '--format=%H %P%x09%s', ref).stdout.decode('utf-8').splitlines()
    rows = []
    for line in log:
        head, subject = line.split('\t', 1)
        merge, *parents = head.split()
        if subject.startswith('Merge pull request') or len(parents) != 2:
            continue
        ours, theirs = parents
        bases = git(root, 'merge-base', '--all', ours, theirs).stdout.decode().split()
        if len(bases) != 1:
            rows.append({'merge': merge[:12], 'skipped': f'{len(bases)} merge bases'})
            continue
        tree = git(root, 'merge-tree', '--write-tree', '--name-only', '--no-messages', ours, theirs, check=False)
        names = tree.stdout.decode().split()
        conflicted = set(names[1:]) if tree.returncode == 1 else set()
        row = {'merge': merge[:12], 'committed_conflict': bool(conflicted & set(INDEX)),
               'manifest_conflict': MANIFEST in conflicted}
        manifests = [manifest_at(root, revision) for revision in (bases[0], ours, theirs)]
        if all(manifests):
            views = [view(manifest) for manifest in manifests]
            clean, merged = merge_text(*views)
            row['live_conflict'] = not clean
            if clean and not row['manifest_conflict']:
                row['live_equals_rebuild'] = merged == view(json.loads(
                    git(root, 'cat-file', '-p', f'{names[0]}:{MANIFEST}').stdout.decode('utf-8')))
        rows.append(row)
    return rows


def summary(rows):
    done = [row for row in rows if 'skipped' not in row]
    checked = [row for row in done if 'live_equals_rebuild' in row]
    return {'merges': len(done), 'skipped': len(rows) - len(done),
            'committed_index_conflicts': sum(row['committed_conflict'] for row in done),
            'live_view_conflicts': sum(bool(row.get('live_conflict')) for row in done),
            'live_view_conflicts_with_manifest_conflict': sum(bool(row.get('live_conflict')) and row['manifest_conflict']
                                                              for row in done),
            'clean_live_merges_checked': len(checked),
            'clean_live_merges_equal_to_rebuild': sum(row['live_equals_rebuild'] for row in checked)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--ref', default='origin/main', help='history to replay (default origin/main)')
    parser.add_argument('--wiki-py', type=Path, default=ROOT / 'project-wiki/scripts/wiki.py')
    parser.add_argument('--each', action='store_true', help='print every merge, not only the summary')
    args = parser.parse_args(argv)
    rows = replay(ROOT, load(args.wiki_py), args.ref)
    print(json.dumps({**summary(rows), **({'rows': rows} if args.each else {})}, indent=2))


if __name__ == '__main__':
    main()
