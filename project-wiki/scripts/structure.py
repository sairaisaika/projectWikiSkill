"""The structure agreement of a project: a few base rules, the areas its real folders stand for, and the exceptions a
person agreed to. `check` lists what is wrong or missing in it and, with a base tree, the added files it does not
allow for. It reports and never changes the exit code."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from fnmatch import fnmatchcase
import json
import os
import posixpath
import re
import unicodedata

DECLARATION = '.project-wiki/structure.json'
LARGEST = 256 * 1024
DEFAULT_LIMITS = {'rules': 7, 'areas': 9}
LISTED = 10
EXAMPLES = 3
NOTE = 'A notice, not blocking. The format is in references/structure-agreement.md.'
PARTS = {'rules': ({'id', 'statement'}, {'basis', 'held_by'}),
         'areas': ({'name', 'path', 'holds'}, {'not', 'new', 'may_use', 'public'}),
         'exceptions': ({'rule', 'path', 'may_use', 'reason'}, {'agreed', 'until'}),
         'kept_apart': ({'name', 'paths', 'reason'}, {'together'})}
LISTS = {'basis', 'held_by', 'new', 'paths'}


class Unreadable(ValueError):
    """The agreement cannot be used; the text says why, and `where` which entry it is about, for a text that is
    kept back."""
    def __init__(self, said, **where):
        super().__init__(said)
        self.where = where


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
    path = posixpath.normpath(value) if value else '.'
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
            if name == 'new' and any(text(item, what).endswith('/') for item in value):
                raise Unreadable(f'{what} must say how a file is addressed; write name/** for all that lies in a folder')
            value = [inside(text(item, what).partition('#')[0] if name == 'basis' else item, what) for item in value]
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
        made[part] = []
        for number, item in enumerate(entries, 1):
            try:
                made[part].append(entry(part, number, item))
            except Unreadable as error:
                raise Unreadable(str(error), part=part, number=number) from error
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


def composed(path):
    """The one form of a name whose accents can be written in two; a disk may hold the other one."""
    return unicodedata.normalize('NFC', path)


def holds(folder, path):
    folder, path = composed(folder), composed(path)
    return path == folder or path.startswith(folder + '/')


def area_of(areas, path):
    """The area a path belongs to: the one with the longest path that holds it, or None."""
    return max((area for area in areas if holds(area['path'], path)), key=lambda area: len(composed(area['path'])), default=None)


def fits(area, path):
    """Whether a new file may have this path: it lies in an area, and in one of the forms the area gives if it gives any.
    From the folder of the area down, `*` is one name or a part of it, `**` one or more names."""
    if not area or not area.get('new'):
        return bool(area)
    names = composed(path)[len(composed(area['path'])) + 1:].split('/')
    for form in area['new']:
        reached = {0}  # how many of the names the parts of the form read so far can stand for
        for part in composed(form).split('/'):
            if part == '**':
                reached = set(range(min(reached, default=len(names)) + 1, len(names) + 1))
            else:  # of the signs fnmatch knows, only the star means anything here
                plain = re.sub(r'[\[?]', r'[\g<0>]', part)
                reached = {count + 1 for count in reached if count < len(names) and fnmatchcase(names[count], plain)}
        if len(names) in reached:
            return True
    return False


def additions(areas, added, before):
    """The added files that lie in no area or not in a form their area gives. Those of
    one area that share their topmost new folder, or the folder they lie in when that is not new, are one item, with
    what the base tree has beside them. Whether they should be there is for a person to say."""
    folders = {''}
    for name in before:
        while name := posixpath.dirname(name):
            folders.add(name)
    files, inner = (Counter(posixpath.dirname(name) for name in there if name) for there in (before, folders))
    found = {}
    for number, name in enumerate(added, 1):
        area = area_of(areas, name)
        if fits(area, name):
            continue
        folder = posixpath.dirname(name)
        beside = folder
        while beside not in folders:
            folder, beside = beside, posixpath.dirname(beside)
        found.setdefault((folder, area['path'] if area else None), (number, area, beside, []))[3].append(name)
    for (folder, _), (number, area, beside, names) in found.items():
        yield {'kind': 'form_not_agreed' if area else 'no_area', 'number': number, 'folder': folder or '.', 'files': len(names),
               'examples': names[:EXAMPLES],
               'beside': {'files': files[beside], 'folders': inner[beside]},
               **({'area': area['name'], 'area_number': area['number'], 'new': area['new']} if area else {})}


def finder(root):
    """The test for what a path of the project is: 'folder', 'file' or None. Each name is looked for in the listing
    of its folder as it is written there, so that the answer does not depend on whether the file system tells upper
    from lower case; a folder that cannot be listed holds nothing."""
    listings = {}

    def listing(folder):
        if folder not in listings:
            try:
                with os.scandir(root / folder) as found:
                    listings[folder] = {composed(item.name): item.is_dir() for item in found}
            except (OSError, ValueError):
                listings[folder] = {}
        return listings[folder]

    def find(path):
        folder, found = '', 'folder'
        for name in path.split('/'):
            if found != 'folder':
                return None
            found = {True: 'folder', False: 'file', None: None}[listing(folder).get(composed(name))]
            folder = f'{folder}/{name}' if folder else name
        return found
    return find


def day(value):
    """The date a text states as YYYY-MM-DD, or None."""
    if not isinstance(value, str) or not re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def days_in_use():
    """The earliest and the latest calendar date in use anywhere at this moment. A date written on somebody's own
    calendar is never later than the latest, and a last day is over once it is before the earliest."""
    now = datetime.now(timezone.utc)
    return (now - timedelta(hours=12)).date(), (now + timedelta(hours=14)).date()


def standing(made, days):
    """What is wrong with the dates of an exception, each by the name `check` lists it under; with none it counts."""
    earliest, latest = days
    agreed, until = day(made.get('agreed')), day(made.get('until'))
    if agreed is None or agreed > latest:
        yield 'exception_not_agreed'
    if 'until' in made and (until is None or until < earliest):
        yield 'exception_over'


def problems(agreement, folders, find, days):
    """What is wrong or missing in an agreement that can be read, given the top-level folders of the project."""
    rules, areas = agreement['rules'], agreement['areas']
    known, names = {rule['id'] for rule in rules}, {area['name'] for area in areas}
    for rule in rules:
        named = {'number': rule['number'], 'rule': rule['id']}
        if not any(find(path) for path in rule.get('basis', [])):
            yield {'kind': 'rule_without_basis', **named}
        if 'held_by' not in rule:
            yield {'kind': 'held_by_not_said', **named}
        for path in rule.get('held_by', []):
            if not find(path):
                yield {'kind': 'held_by_missing', **named, 'path': path}
    if len(rules) > agreement['limits']['rules']:
        yield {'kind': 'too_many_rules', 'count': len(rules), 'limit': agreement['limits']['rules']}
    by_path = {}
    for area in areas:
        by_path.setdefault(area['path'], []).append(area)
    for path, sharing in by_path.items():
        if len(sharing) > 1:
            yield {'kind': 'same_path', 'numbers': [area['number'] for area in sharing],
                   'areas': [area['name'] for area in sharing], 'path': path}
        if find(path) != 'folder':
            yield {'kind': 'path_missing', 'part': 'areas', 'number': sharing[0]['number'], 'area': sharing[0]['name'], 'path': path}
    levels = {}
    for path in by_path:
        around = area_of([area for area in areas if area['path'] != path], path)
        levels.setdefault(around['path'] if around else None, []).append(path)
    for level, paths in levels.items():
        if len(paths) > agreement['limits']['areas']:
            yield {'kind': 'too_many_areas', 'count': len(paths), 'limit': agreement['limits']['areas'], 'inside': level}
    for number, folder in enumerate(folders, 1):
        if not any(holds(folder, path) for path in by_path):
            yield {'kind': 'folder_without_area', 'number': number, 'path': folder}
    for area in areas:
        use = area.get('may_use', {'rule': None, 'areas': []})
        for name in [*({use['rule']} - known - {None}), *(name for name in use['areas'] if name not in names)]:
            yield {'kind': 'name_unknown', 'part': 'areas', 'number': area['number'], 'name': name}
    for made in agreement['exceptions']:
        named = {'number': made['number'], 'rule': made['rule'], 'path': made['path']}
        if made['rule'] not in known:
            yield {'kind': 'exception_without_rule', **named}
        if made['may_use'] not in names:
            yield {'kind': 'name_unknown', 'part': 'exceptions', 'number': made['number'], 'name': made['may_use']}
        if not find(made['path']):
            yield {'kind': 'path_missing', 'part': 'exceptions', **named}
        for kind in standing(made, days):
            yield {'kind': kind, **named, **({'until': made['until']} if kind == 'exception_over' else {})}
    for apart in agreement['kept_apart']:
        for path in apart['paths']:
            if not find(path):
                yield {'kind': 'path_missing', 'part': 'kept_apart', 'number': apart['number'], 'path': path}


def earlier(root):
    """The areas of the agreement of a base tree; none when it has no agreement that can be read."""
    try:
        return (read(root) or {'areas': []})['areas']
    except Unreadable:
        return []


def section(root, top_level, changes=None, days=None):
    """What `check` says of the agreement, or None when the project has none. `top_level` gives the top-level folders
    and `changes`, which is there with a base tree, the added files, those of the base tree, what is to be said of
    the comparison itself and what tells the references and the copies; both are asked only when there is an agreement."""
    try:
        agreement = read(root)
    except Unreadable as error:
        return {'status': 'unreadable', 'total': 1, 'items': [{'kind': 'unreadable', **error.where, 'error': str(error)}], 'note': NOTE}
    if agreement is None:
        return None
    days = days or days_in_use()
    found, compared = list(problems(agreement, top_level(), finder(root), days)), {}
    if changes is not None:
        added, before, compared, references, copies = changes()
        crossed = twice = compared
        if before is not None:
            fresh = list(additions(agreement['areas'], added, before))
            compared = {**compared, 'total': len(fresh), 'items': fresh[:LISTED]}
            said = references(agreement, earlier, area_of, holds, lambda made: next(standing(made, days), None))
            crossed = {'status': crossed['status'], 'total': len(said['items']), **said, 'items': said['items'][:LISTED]}
            said = copies(agreement, holds)
            twice = {'status': twice['status'], 'total': len(said['items']), **said, 'items': said['items'][:LISTED]}
            new = {item['folder'] for item in fresh} - {name.partition('/')[0] for name in before if '/' in name}
            # a top-level folder the branch brought is listed there
            found = [item for item in found if item['kind'] != 'folder_without_area' or item['path'] not in new]
        compared = {'additions': compared, 'references': crossed, 'copies': twice}
    return {'status': 'read', 'total': len(found), 'items': found[:LISTED],
            'rules_nothing_holds': sum(rule.get('held_by') == [] for rule in agreement['rules']), **compared, 'note': NOTE}
