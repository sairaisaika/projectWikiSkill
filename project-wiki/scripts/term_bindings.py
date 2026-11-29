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


def load(root):
    root = Path(root).resolve()
    try:
        file = local(root, DECLARATION)
        if not file.exists():
            return []
        if not file.is_file() or file.stat().st_size > 65536:
            raise ValueError('must be a regular file of at most 64 KiB')
        value = json.loads(file.read_text(encoding='utf-8-sig'))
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
    except (ValueError, OSError, UnicodeError, TypeError, KeyError) as exc:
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


def key_line(text, key):
    """Locate a JSON object key's value line, rejecting ambiguous duplicate keys."""
    decoder = json.JSONDecoder(object_pairs_hook=lambda pairs: pairs)
    # Parse with offsets so repeated key names in different objects stay distinct.
    def ws(i):
        while i < len(text) and text[i].isspace(): i += 1
        return i
    def parse(i, parts):
        i = ws(i)
        if i < len(text) and text[i] == '{':
            i = ws(i + 1)
            found = []
            while i < len(text) and text[i] != '}':
                name, end = decoder.raw_decode(text, i)
                if not isinstance(name, str): raise ValueError('invalid JSON object key')
                i = ws(end)
                if text[i:i+1] != ':': raise ValueError('invalid JSON object')
                start = ws(i + 1)
                end, child = parse(start, parts[1:] if parts and name == parts[0] else [])
                if parts and name == parts[0]:
                    if len(parts) == 1: found.append(start)
                    else: found.extend(child)
                i = ws(end)
                if text[i:i+1] == ',': i = ws(i + 1)
                elif text[i:i+1] != '}': raise ValueError('invalid JSON object')
            if i >= len(text): raise ValueError('invalid JSON object')
            return i + 1, found
        _, end = decoder.raw_decode(text, i)
        return end, []
    end, offsets = parse(0, key.split('.'))
    if ws(end) != len(text) or len(offsets) != 1: raise ValueError('key missing or ambiguous')
    start = text.rfind('\n', 0, offsets[0]) + 1
    end = text.find('\n', offsets[0])
    return text[start:end if end != -1 else len(text)]


def literal_key_line(text, key):
    """Locate a key path in a JavaScript/TypeScript-style object literal (dictionaries kept as code).

    A lenient scanner, not a parser: it skips strings and comments, tracks `{`/`[` nesting and
    treats `name:` / `'name':` / `"name":` at the current level as a key. Unnamed levels (the
    exported object itself, array elements) do not count in the path. Ambiguity or absence fails."""
    parts = key.split('.')
    stack, pending, found, i, n = [], None, [], 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1; continue
        if text.startswith('//', i):
            i = text.find('\n', i); i = n if i == -1 else i; continue
        if text.startswith('/*', i):
            i = text.find('*/', i + 2); i = n if i == -1 else i + 2; continue
        if pending is not None:
            # First token after `key:` starts the value.
            if [*(x for x in stack if x is not None), pending] == parts and c not in '{[':
                found.append(i)
            if c in '{[':
                stack.append(pending); pending = None; i += 1; continue
            pending = None
        if c in '\'"`':
            j = i + 1
            while j < n and text[j] != c:
                j += 2 if text[j] == '\\' else 1
            name, i = text[i + 1:j], j + 1
            k = i
            while k < n and text[k] in ' \t': k += 1
            if text[k:k + 1] == ':':
                pending, i = name, k + 1
            continue
        m = re.match(r'[A-Za-z_$][\w$]*', text[i:i + 256]) if (c.isalpha() or c in '_$') else None
        if m:
            k = i + m.end()
            while k < n and text[k] in ' \t': k += 1
            if text[k:k + 1] == ':' and text[k + 1:k + 2] != ':':
                pending, i = m.group(0), k + 1
            else:
                i += m.end()
            continue
        if c in '{[':
            stack.append(None)
        elif c in '}]' and stack:
            stack.pop()
        i += 1
    if len(found) != 1: raise ValueError('key missing or ambiguous')
    start = text.rfind('\n', 0, found[0]) + 1
    end = text.find('\n', found[0])
    return text[start:end if end != -1 else n]


def check(root, bindings):
    drift = []
    for b in bindings:
        page = b['owner'].split('#')[0]
        if not local(root, page).is_file():
            drift.append(f"{b['term']}: owner page {page} missing")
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
                    line = key_line(text, s['key']) if s['path'].endswith('.json') else literal_key_line(text, s['key'])
                else:
                    lines = [line for line in text.splitlines() if s['anchor'] in line]
                    if len(lines) != 1: raise ValueError('anchor missing or ambiguous')
                    line = lines[0]
                if expected not in line: raise ValueError('expected form absent')
            except (OSError, UnicodeError, ValueError, IndexError) as exc:
                drift.append(f"{b['term']}: {s['path']} {locator(s)} expected {expected!r} ({exc})")
    return drift
