"""The structure agreement of a project: a few base rules, the areas its real folders stand for, and the exceptions a
person agreed to. `check` lists what is wrong or missing in it. It reports and never changes the exit code."""
from datetime import date
import json
import posixpath
import re

DECLARATION = '.project-wiki/structure.json'
LARGEST = 256 * 1024
DEFAULT_LIMITS = {'rules': 7, 'areas': 9}
LISTED = 10
NOTE = 'A notice, not blocking. The format is in references/structure-agreement.md.'
PARTS = {'rules': ({'id', 'statement'}, {'basis', 'held_by'}),
         'areas': ({'name', 'path', 'holds'}, {'not', 'new', 'may_use', 'public'}),
         'exceptions': ({'rule', 'path', 'may_use', 'reason'}, {'agreed', 'until'}),
         'kept_apart': ({'name', 'paths', 'reason'}, {'together'})}
LISTS = {'basis', 'held_by', 'new', 'paths'}


class Unreadable(ValueError):
    """The agreement cannot be used; the text says why."""


def once(pairs):
    found = {}
    for key, value in pairs:
        if key in found:
            raise Unreadable(f'the key {key!r} is given twice')
        found[key] = value
    return found


def text(value, what):
    if not isinstance(value, str) or not value.strip() or '\n' in value or '\r' in value:
        raise Unreadable(f'{what} must be one line of text')
    return value


def inside(value, what):
    """A path of the project in the one way it is written here: no `./`, no slash at its end."""
    value = text(value, what)
    path = posixpath.normpath(value)
    if '\\' in value or path.startswith(('/', '../')) or path in ('.', '..') or re.match('[A-Za-z]:', path):
        raise Unreadable(f'{what} must be a path below the project root, written with /')
    return path


def entry(part, number, found):
    """One entry of a part with every field it holds checked for its kind; paths come back in one writing."""
    place = f'{part} {number}'
    needed, optional = PARTS[part]
    if not isinstance(found, dict):
        raise Unreadable(f'{place} must be an object')
    for problem, names in (('lacks', needed - set(found)), ('does not know', set(found) - needed - optional)):
        if names:
            raise Unreadable(f'{place} {problem} ' + ', '.join(sorted(names)))
    made = {'number': number}
    for name, value in found.items():
        what = f'{name} of {place}'
        if name in LISTS:
            if not isinstance(value, list):
                raise Unreadable(f'{what} must be a list')
            value = [inside(item, what) if name in ('held_by', 'paths') else text(item, what) for item in value]
        elif name in ('public', 'together'):
            if not isinstance(value, bool):
                raise Unreadable(f'{what} must be true or false')
        elif name == 'path':
            value = inside(value, what)
        elif name == 'may_use' and part == 'areas':
            if not isinstance(value, dict) or set(value) != {'rule', 'areas'} or not isinstance(value['areas'], list):
                raise Unreadable(f'{what} must hold a rule and a list of areas')
            value = {'rule': text(value['rule'], what), 'areas': [text(item, what) for item in value['areas']]}
        elif name not in ('agreed', 'until'):  # a date that is none is listed with its exception
            value = text(value, what)
        made[name] = value
    return made


def read(root):
    """The agreement of a project, or None when it has none."""
    path = root / DECLARATION
    try:
        if not path.exists():
            return None
        if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            raise Unreadable('it must be a regular file of the project')
        with path.open('rb') as source:
            raw = source.read(LARGEST + 1)
        if len(raw) > LARGEST:
            raise Unreadable(f'it is larger than {LARGEST} bytes')
        found = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=once)
    except (OSError, RecursionError, ValueError) as error:
        raise error if isinstance(error, Unreadable) else Unreadable(str(error)) from error
    if not isinstance(found, dict) or set(found) - set(PARTS) - {'limits'}:
        raise Unreadable('it must be an object with rules, areas, exceptions, kept_apart and limits only')
    made = {}
    for part in PARTS:
        entries = found.get(part, [])
        if not isinstance(entries, list):
            raise Unreadable(f'{part} must be a list')
        made[part] = [entry(part, number, item) for number, item in enumerate(entries, 1)]
    for part, name in (('rules', 'id'), ('areas', 'name')):
        names = [item[name] for item in made[part]]
        if len(set(names)) != len(names):
            raise Unreadable(f'two {part} have the same {name}')
    made['limits'] = limits(found.get('limits', {}))
    return made


def limits(stated):
    if not isinstance(stated, dict) or set(stated) - {*DEFAULT_LIMITS, 'reason'} or any(
            type(stated.get(name, 1)) is not int or stated.get(name, 1) < 1 for name in DEFAULT_LIMITS):
        raise Unreadable('limits holds rules and areas, each a whole number above 0, and a reason')
    if not isinstance(stated.get('reason'), str) or not stated['reason'].strip():
        return DEFAULT_LIMITS  # a number without its reason changes nothing
    return {**DEFAULT_LIMITS, **{name: stated[name] for name in DEFAULT_LIMITS if name in stated}}


def holds(folder, path):
    return path == folder or path.startswith(folder + '/')


def area_of(areas, path):
    """The area a path belongs to: the one with the longest path that holds it, or None."""
    return max((area for area in areas if holds(area['path'], path)), key=lambda area: len(area['path']), default=None)


def day(value):
    """The date a text states as YYYY-MM-DD, or None."""
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def problems(agreement, present, exists, today):
    """What is wrong or missing in an agreement that can be read, given the files of the project."""
    rules, areas = agreement['rules'], agreement['areas']
    for rule in rules:
        named = {'number': rule['number'], 'rule': rule['id']}
        if not any(exists(place.split('#')[0]) for place in rule.get('basis', [])):
            yield {'kind': 'rule_without_basis', **named}
        if 'held_by' not in rule:
            yield {'kind': 'held_by_not_said', **named}
        for path in rule.get('held_by', []):
            if not exists(path):
                yield {'kind': 'held_by_missing', **named, 'path': path}
    if len(rules) > agreement['limits']['rules']:
        yield {'kind': 'too_many_rules', 'count': len(rules), 'limit': agreement['limits']['rules']}
    by_path = {}
    for area in areas:
        by_path.setdefault(area['path'], []).append(area)
    for path, sharing in by_path.items():
        if len(sharing) > 1:
            yield {'kind': 'same_path', 'number': sharing[0]['number'], 'areas': [area['name'] for area in sharing], 'path': path}
        if not exists(path):
            yield {'kind': 'path_missing', 'number': sharing[0]['number'], 'area': sharing[0]['name'], 'path': path}
    levels = {}
    for path in by_path:
        around = area_of([area for area in areas if area['path'] != path], path)
        levels.setdefault(around['path'] if around else None, []).append(path)
    for level, paths in levels.items():
        if len(paths) > agreement['limits']['areas']:
            yield {'kind': 'too_many_areas', 'count': len(paths), 'limit': agreement['limits']['areas'], 'inside': level}
    for folder in sorted({name.split('/')[0] for name in present if '/' in name}):
        if not any(holds(folder, path) for path in by_path):
            yield {'kind': 'folder_without_area', 'path': folder}
    known = {rule['id'] for rule in rules}
    for made in agreement['exceptions']:
        named = {'number': made['number'], 'rule': made['rule'], 'path': made['path']}
        if made['rule'] not in known:
            yield {'kind': 'exception_without_rule', **named}
        agreed = day(made.get('agreed'))
        if agreed is None or agreed > today:
            yield {'kind': 'exception_not_agreed', **named}


def section(root, present, today):
    """What `check` says of the agreement, or None when the project has none."""
    try:
        agreement = read(root)
    except Unreadable as error:
        return {'status': 'unreadable', 'total': 1, 'items': [{'kind': 'unreadable', 'error': str(error)}], 'note': NOTE}
    if agreement is None:
        return None
    found = list(problems(agreement, present, lambda name: (root / name).exists(), today))
    return {'status': 'read', 'total': len(found), 'items': found[:LISTED],
            'rules_nothing_holds': sum(rule.get('held_by') == [] for rule in agreement['rules']), 'note': NOTE}
