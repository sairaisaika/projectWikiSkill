"""Count how a wiki.py ranks a set of questions: right, tied, unknown or decisively wrong.

    python evals/question_ranking_trial.py --wiki-py project-wiki/scripts/wiki.py \
        --index docs/wiki/routes.json evals/full-questions.json evals/full-questions-heldout-1.json

Pass an older wiki.py to compare. It needs the files beside it, so write out the whole folder: `git archive main
project-wiki/scripts | tar -x -C OLD`, then --wiki-py OLD/project-wiki/scripts/wiki.py.
--record PATH writes every question's answer (the leading route, `tie:` and the tied routes, or null) to PATH;
tests/test_question_ranking.py fails when an answer differs from evals/question-answers.json, so a change to the
ranking or to an alias shows every question it moves in the diff, and the file is recorded again on purpose.
A question is right when its only expected route leads without a tie, or when it expects no route and none matches.
Without --record nothing is written; the helper's own lookup commands are not run, only its `rank` and `leading_tie`. Ranking reads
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


def answer(wiki, routes, query):
    """The leading route id, 'tie:' and the tied route ids, or None when no route matches."""
    hits = wiki.rank(query, routes)
    if not hits:
        return None
    tied = wiki.leading_tie(hits)
    return 'tie:' + ','.join(row['id'] for row in tied) if tied else hits[0]['id']


def outcome(wiki, routes, task):
    got = answer(wiki, routes, task['query'])
    expected = task['expected_routes'][0] if task['expected_routes'] else None
    if got is None:
        return 'right' if expected is None else 'unknown', None
    if got.startswith('tie:'):
        return 'tie', got
    return ('right' if got == expected else 'wrong'), got


def answers(wiki, routes, paths):
    """Every question's answer, by question-set file name and question id."""
    return {path.name: {task['id']: answer(wiki, routes, task['query'])
                        for task in json.loads(path.read_text(encoding='utf-8'))['tasks']} for path in paths}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--wiki-py', required=True, type=Path)
    parser.add_argument('--index', required=True, type=Path, help='routes.json, or a route-index.json where one is committed')
    parser.add_argument('--each', action='store_true', help='print every question that is not right')
    parser.add_argument('--record', type=Path, help="write every question's answer to this file")
    parser.add_argument('tasks', nargs='+', type=Path)
    args = parser.parse_args(argv)
    wiki = load(args.wiki_py)
    routes = json.loads(args.index.read_text(encoding='utf-8'))['routes']
    if args.record:
        args.record.write_text(json.dumps(answers(wiki, routes, args.tasks), ensure_ascii=False, indent=1) + '\n',
                               encoding='utf-8', newline='\n')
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
