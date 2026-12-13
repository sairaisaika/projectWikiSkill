"""Count how a wiki.py ranks a set of questions: right, tied, unknown or decisively wrong.

    python evals/question_ranking_trial.py --wiki-py project-wiki/scripts/wiki.py \
        --index docs/wiki/routes.json evals/full-questions.json evals/full-questions-heldout-1.json

Pass an older wiki.py (for example one written out with `git show main:project-wiki/scripts/wiki.py`) to compare.
A question is right when its only expected route leads without a tie, or when it expects no route and none matches.
Nothing is written; the helper's own lookup commands are not run, only its `rank` and `leading_tie`. Ranking reads
only route ids, titles and aliases, so --index takes the manifest or a committed route-index.json alike.
"""
import argparse
import importlib.util
import json
from pathlib import Path


def load(path):
    spec = importlib.util.spec_from_file_location('ranked_wiki', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def outcome(wiki, routes, task):
    hits = wiki.rank(task['query'], routes)
    expected = task['expected_routes'][0] if task['expected_routes'] else None
    if not hits:
        return 'right' if expected is None else 'unknown', None
    if wiki.leading_tie(hits):
        return 'tie', 'tie'
    return ('right' if hits[0]['id'] == expected else 'wrong'), hits[0]['id']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--wiki-py', required=True, type=Path)
    parser.add_argument('--index', required=True, type=Path, help='routes.json, or a route-index.json where one is committed')
    parser.add_argument('--each', action='store_true', help='print every question that is not right')
    parser.add_argument('tasks', nargs='+', type=Path)
    args = parser.parse_args(argv)
    wiki = load(args.wiki_py)
    routes = json.loads(args.index.read_text(encoding='utf-8'))['routes']
    for path in args.tasks:
        counts = {'right': 0, 'tie': 0, 'unknown': 0, 'wrong': 0}
        for task in json.loads(path.read_text(encoding='utf-8'))['tasks']:
            kind, got = outcome(wiki, routes, task)
            counts[kind] += 1
            if args.each and kind != 'right':
                print(f'  {kind}: {task["id"]} expected {task["expected_routes"] or "none"}, got {got}: {task["query"]}')
        print(f'{path.as_posix()}: ' + ', '.join(f'{key} {value}' for key, value in counts.items()))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
