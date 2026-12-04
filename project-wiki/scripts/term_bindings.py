"""Optional, read-only bindings between glossary terms and declared source locations."""
import json
from pathlib import Path, PurePosixPath
import re

DECLARATION = '.project-wiki/terms.json'


def path_name(value):
    if not isinstance(value, str) or not value or '\\' in value or ':' in value:
        raise ValueError('expected a normalized repository-relative path')
    p = PurePosixPath(value)
    if p.is_absolute() or '..' in p.parts or p.as_posix() != value or value == '.':
        raise ValueError('expected a normalized repository-relative path')
    return value


def local(root, name):
    path = root / path_name(name)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('path escapes the checkout: ' + name)
    return path


def nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and '\n' not in value and '\r' not in value


def declaration_bytes(root):
    """Read the bounded optional input once, retaining its exact on-disk bytes."""
    try:
        file = local(Path(root), DECLARATION)
        if not file.exists():
            return None
        if not file.is_file():
            raise ValueError('must be a regular file of at most 64 KiB')
        with file.open('rb') as source:
            raw = source.read(65536 + 1)
        if len(raw) > 65536:
            raise ValueError('must be a regular file of at most 64 KiB')
        return raw
    except (ValueError, OSError, RuntimeError) as exc:
        raise ValueError(f'{DECLARATION}: {exc}') from exc


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key: {key!r}')
        result[key] = value
    return result


def load(root):
    return parse(root, declaration_bytes(root))


def parse(root, raw):
    if raw is None:
        return []
    root = Path(root).resolve()
    try:
        value = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_object)
        if not isinstance(value, dict) or set(value) != {'bindings'} or not isinstance(value['bindings'], list):
            raise ValueError('expected an object containing a bindings array')
        seen = set()
        for binding in value['bindings']:
            if not isinstance(binding, dict) or set(binding) - {'term', 'forms', 'implementation', 'surfaces', 'owner'} or not {'term', 'implementation', 'surfaces', 'owner'} <= set(binding):
                raise ValueError('binding requires term, implementation, surfaces and owner; only forms is optional')
            term = binding['term']
            if not nonempty(term) or term in seen:
                raise ValueError('terms must be unique non-empty single-line strings')
            seen.add(term)
            forms = binding.get('forms', {})
            if not isinstance(forms, dict) or any(not nonempty(k) or not nonempty(v) for k, v in forms.items()):
                raise ValueError('forms must map locales to non-empty single-line strings')
            impl = binding['implementation']
            if not isinstance(impl, dict) or set(impl) != {'path', 'symbol'} or not nonempty(impl['symbol']):
                raise ValueError('implementation requires path and symbol')
            local(root, impl['path'])
            owner = binding['owner']
            if not nonempty(owner) or owner.count('#') != 1 or not owner.split('#')[1]:
                raise ValueError('owner must be a wiki path#anchor')
            local(root, owner.split('#')[0])
            surfaces = binding['surfaces']
            if not isinstance(surfaces, list) or not surfaces:
                raise ValueError('surfaces must be a non-empty array')
            for surface in surfaces:
                if not isinstance(surface, dict) or set(surface) - {'path', 'key', 'anchor', 'locale'} or 'path' not in surface or ('key' in surface) == ('anchor' in surface):
                    raise ValueError('surface requires path and exactly one of key or anchor')
                local(root, surface['path'])
                locator = surface.get('key', surface.get('anchor'))
                if not nonempty(locator) or ('key' in surface and any(not part for part in locator.split('.'))):
                    raise ValueError('surface locator must be non-empty')
                if 'locale' in surface and (not nonempty(surface['locale']) or surface['locale'] not in forms):
                    raise ValueError('surface locale must have a declared form')
        return value['bindings']
    except (ValueError, OSError, TypeError, KeyError, RuntimeError) as exc:
        raise ValueError(f'{DECLARATION}: {exc}') from exc


def locator(surface):
    return ('key ' + surface['key']) if 'key' in surface else ('anchor ' + surface['anchor'])


def matches(bindings, path, key=None):
    result = []
    for binding in bindings:
        for surface in binding['surfaces']:
            if surface['path'] == path and (key is None or key == surface.get('key', surface.get('anchor'))):
                result.append((binding, locator(surface)))
        if key is None and binding['implementation']['path'] == path:
            result.append((binding, 'symbol ' + binding['implementation']['symbol']))
    return result


def json_key_value(text, key):
    value = json.loads(text, object_pairs_hook=unique_object)
    for part in key.split('.'):
        if not isinstance(value, dict) or part not in value:
            raise ValueError('key missing or ambiguous')
        value = value[part]
    if not isinstance(value, str):
        raise ValueError('expected a string value')
    return value


def quoted_end(text, start):
    quote = text[start]
    i = start + 1
    while i < len(text):
        if text[i] == quote:
            return i + 1
        i += 2 if text[i] == '\\' else 1
    raise ValueError('unclosed quoted text')


def skip_trivia(text, start):
    i = start
    while i < len(text):
        if text[i].isspace():
            i += 1
        elif text.startswith('//', i):
            end = text.find('\n', i + 2)
            i = len(text) if end == -1 else end + 1
        elif text.startswith('/*', i):
            end = text.find('*/', i + 2)
            if end == -1:
                raise ValueError('unclosed comment')
            i = end + 2
        else:
            break
    return i


IDENTIFIER = re.compile(r'[A-Za-z_$][\w$]*')
QUOTES = "'\"`"


def literal_key_value(text, key):
    """Scan a code dictionary for a standalone quoted value at one key path."""
    parts = key.split('.')
    counts = [0] * len(parts)
    stack, pending, value = [], None, None
    i = skip_trivia(text, 0)
    while i < len(text):
        c = text[i]
        if pending is not None:
            path = [*(name for name in stack if name is not None), pending]
            if path == parts[:len(path)]:
                counts[len(path) - 1] += 1
                if path == parts and c in QUOTES:
                    end = quoted_end(text, i)
                    tail = skip_trivia(text, end)
                    literal = text[i + 1:end - 1]
                    if (tail < len(text) and text[tail] in ',}'
                            and (c != QUOTES[-1] or '${' not in literal)):
                        value = literal
            if c in '{[':
                stack.append(pending)
                pending = None
                i = skip_trivia(text, i + 1)
                continue
            pending = None
        identifier = IDENTIFIER.match(text, i)
        if c in QUOTES:
            end = quoted_end(text, i)
            name = text[i + 1:end - 1]
        elif identifier:
            name, end = identifier.group(), identifier.end()
        else:
            if c in '{[':
                stack.append(None)
            elif c in '}]' and stack:
                stack.pop()
            i = skip_trivia(text, i + 1)
            continue
        tail = skip_trivia(text, end)
        if text[tail:tail + 1] == ':' and text[tail + 1:tail + 2] != ':':
            pending, tail = name, skip_trivia(text, tail + 1)
        i = tail

    if any(count != 1 for count in counts):
        raise ValueError('key missing or ambiguous')
    if value is None:
        raise ValueError('expected a standalone quoted value')
    return value


def check(root, bindings, verify_owner):
    drift = []
    for b in bindings:
        try:
            verify_owner(root, b['owner'])
        except (OSError, ValueError) as exc:
            drift.append(f"{b['term']}: owner {b['owner']} ({exc})")
        impl = b['implementation']
        try:
            text = local(root, impl['path']).read_text(encoding='utf-8-sig')
            if not re.search(r'(?<!\w)' + re.escape(impl['symbol']) + r'(?!\w)', text):
                drift.append(f"{b['term']}: {impl['path']} symbol {impl['symbol']} missing")
        except (OSError, UnicodeError):
            drift.append(f"{b['term']}: {impl['path']} implementation file missing or unreadable")
        for s in b['surfaces']:
            expected = b.get('forms', {}).get(s.get('locale'), b['term'])
            try:
                text = local(root, s['path']).read_text(encoding='utf-8-sig')
                if 'key' in s:
                    read_value = json_key_value if s['path'].endswith('.json') else literal_key_value
                    content = read_value(text, s['key'])
                else:
                    lines = [line for line in text.splitlines() if s['anchor'] in line]
                    if len(lines) != 1: raise ValueError('anchor missing or ambiguous')
                    content = lines[0]
                if expected not in content: raise ValueError('expected form absent')
            except (OSError, ValueError, RecursionError) as exc:
                drift.append(f"{b['term']}: {s['path']} {locator(s)} expected {expected!r} ({exc})")
    return drift
