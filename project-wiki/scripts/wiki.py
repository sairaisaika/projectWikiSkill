#!/usr/bin/env python3
"""Source-backed wiki navigation and measurable structural/routing acceptance.

Python 3.10+, standard library only. Never executes recorded commands or project code.
Only build writes generated indexes; explicit review records a rule or diagram receipt in routes.json;
explicit adopt --write creates routes.json or adds routes for pages and files that had none, and with
--follow-pages adds sources to routes adopt derived that nobody has reviewed.
"""
from __future__ import annotations

import argparse
import ast
from datetime import date
import fractions
import functools
import itertools
import threading
import unicodedata
import hashlib
from html import unescape
import json
import math
from pathlib import Path, PurePosixPath, PureWindowsPath
import posixpath
import html
import re
import stat
import runpy
import sys
import subprocess
import tempfile
import time
import traceback
from types import SimpleNamespace
from urllib.parse import quote, unquote, urlsplit


class MissingManifest(ValueError):
    """This helper's manifest format has not been adopted; no project error inferred."""


class Invalid(ValueError):
    """An actionable manifest, path or source error."""


class ReviewHistoryUnavailable(Invalid):
    """The recorded review cannot be checked against local Git objects."""


class SourceUnavailable(Invalid):
    """A declared source could not be resolved or read."""


ROLES = {'declaration', 'implementation', 'caller', 'consumer', 'contract'}
KINDS = {'interface', 'behavior', 'architecture', 'plan'}
STATES = {'planned', 'implemented', 'mixed', 'unknown'}
LEVELS = {'source', 'offline-tested', 'installed', 'live-verified'}
DIAGRAM_KINDS = {'architecture', 'flow', 'sequence', 'data-model', 'deployment', 'state-machine'}
STOP = {'a', 'an', 'the', 'to', 'of', 'for', 'and', 'or', 'is', 'it', 'in', 'on',
        'i', 'we', 'how', 'what', 'does', 'do', 'can', 'this', 'that', 'with', 'my'}
# Treat Han next to an ASCII word as a boundary for exact ASCII aliases only.
HAN = r'\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF\U00020000-\U000323AF'
HAN_ASCII_BOUNDARY = re.compile(
    rf'(?<=[A-Za-z0-9_])(?=[{HAN}])|(?<=[{HAN}])(?=[A-Za-z0-9_])')


def text(value):
    return isinstance(value, str) and bool(value.strip())


def strings(value):
    return isinstance(value, list) and all(text(item) for item in value)


def local(root, name):
    if not text(name) or Path(name).is_absolute() or PureWindowsPath(name).anchor:
        raise Invalid(f'Expected a repository-relative path: {name!r}')
    if '\\' in name:
        raise Invalid(f'Use forward slashes in manifest paths: {name!r}')
    known = kept('paths')
    if (root, name) not in known:
        result = (root / name).resolve()
        if not result.is_relative_to(root):
            raise Invalid(f'Path escapes project root: {name}')
        known[root, name] = result
    return known[root, name]


def project_file_exists(root, name):
    try:
        return local(root, name).is_file()
    except (Invalid, OSError, RuntimeError):
        return False


def sphinx_doc_candidates(root):
    """Find common Sphinx entry paths with filesystem checks only."""
    candidates = []
    for base in ('doc', 'docs'):
        try:
            folders = [base, *(f'{base}/{p.name}' for p in local(root, base).iterdir())]
        except (Invalid, OSError, RuntimeError):
            continue
        for folder in folders:
            if not project_file_exists(root, f'{folder}/conf.py'):
                continue
            for filename in ('index.rst', 'contents.rst'):
                entry = f'{folder}/{filename}'
                if project_file_exists(root, entry):
                    candidates.append(entry)
    return sorted(candidates)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def visibility_today():
    """The day a visibility statement is read on: the latest calendar date in use anywhere at this moment, so that a
    date written on the writer's own calendar is never later than today."""
    from datetime import datetime, timedelta, timezone

    return (datetime.now(timezone.utc) + timedelta(hours=14)).date()


def repository_statement(manifest):
    """What the manifest states about its repository, or None when it states nothing: a visibility with the day it
    was observed and where, and the strings the project allows in what it publishes. A value is never repeated in
    the reason a statement is refused with."""
    stated = manifest.get('repository')
    if stated is None:
        return None
    if not isinstance(stated, dict):
        raise Invalid('repository must be an object')
    if 'visibility' in stated:
        if not text(stated['visibility']) or stated['visibility'] not in ('public', 'private', 'internal'):
            raise Invalid('repository.visibility must be public, private or internal')
        if not valid_date(stated.get('observed_at')) or date.fromisoformat(stated['observed_at']) > visibility_today():
            raise Invalid('repository.observed_at must be a date YYYY-MM-DD that is not later than today')
        if not text(stated.get('basis')):
            raise Invalid('repository.basis must say where the visibility was observed')
    allowed = stated.get('allowed', [])
    if not strings(allowed) or len(set(allowed)) != len(allowed):
        raise Invalid('repository.allowed must be an array of different non-empty strings')
    return stated


def load(root):
    route_file = local(root, 'docs/wiki/routes.json')
    if not route_file.exists() and not route_file.is_symlink():
        raise MissingManifest('No helper routes.json; use the project native router when it already has one')
    manifest = read_json(route_file)
    if not isinstance(manifest, dict) or type(manifest.get('schema_version')) is not int or manifest.get('schema_version') not in (1, 2):
        raise Invalid('Expected schema_version 1 (legacy) or 2')
    if not text(manifest.get('project')) or not isinstance(manifest.get('routes'), list):
        raise Invalid('Manifest needs project and routes')
    seen = set()
    for row in manifest['routes']:
        if not isinstance(row, dict) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', str(row.get('id', ''))):
            raise Invalid('Each route needs a stable lowercase-hyphen id')
        if row['id'] in seen:
            raise Invalid(f'Duplicate route id: {row["id"]}')
        seen.add(row['id'])
        if not text(row.get('title')):
            raise Invalid(f'{row["id"]}: missing title')
        if not strings(row.get('aliases', [])):
            raise Invalid(f'{row["id"]}: aliases must be strings')
    quality = manifest.get('quality', {})
    if not isinstance(quality, dict):
        raise Invalid('quality must be an object')
    for key, default, low, high in [('min_structural_score', 85, 0, 100), ('max_query_words', 450, 1, 10000)]:
        value = quality.get(key, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            raise Invalid(f'Invalid quality.{key}')
    left_out, written = manifest.get('left_out', []), set()
    if not isinstance(left_out, list):
        raise Invalid('left_out must be an array')
    for entry in left_out:
        path = entry.get('path') if isinstance(entry, dict) else None
        if (not text(path) or not text(entry.get('reason')) or path in written or '\\' in path or ':' in path
                or any(part in ('', '.', '..') for part in path.removesuffix('/').split('/'))):
            raise Invalid('Each left_out entry needs a project-relative path, written once, and a reason')
        written.add(path)
    plans, named = manifest.get('plans', []), set()
    if not isinstance(plans, list):
        raise Invalid('plans must be an array')
    for entry in plans:
        page = entry.get('page') if isinstance(entry, dict) else None
        if (not text(page) or page in named or '\\' in page or ':' in page or not page.lower().endswith('.md')
                or any(part in ('', '.', '..') for part in page.split('/'))):
            raise Invalid('Each plans entry needs a project-relative Markdown page, named once')
        named.add(page)
    repository_statement(manifest)
    policy = manifest.get('diagram_policy')
    if policy is not None:
        if not isinstance(policy, dict) or not text(policy.get('scope')):
            raise Invalid('diagram_policy requires a scope')
        required = policy.get('required_kinds')
        if not strings(required) or not required or len(set(required)) != len(required) or not set(required) <= DIAGRAM_KINDS:
            raise Invalid('diagram_policy required_kinds must be unique supported diagram kinds')
        exceptions, seen = policy.get('not_applicable', []), set()
        if not isinstance(exceptions, list):
            raise Invalid('diagram_policy not_applicable must be an array')
        for exception in exceptions:
            if not isinstance(exception, dict) or exception.get('kind') not in required or exception['kind'] in seen or not text(exception.get('reason')):
                raise Invalid('Diagram exceptions require a unique required kind and explicit reason')
            seen.add(exception['kind'])
    if manifest.get('route_index', 'committed') not in INDEX_MODES:
        raise Invalid('route_index must be committed or live')
    task_maps(manifest)
    return manifest


def task_maps(manifest):
    """Validate declared compound scope, never infer a complete impact graph."""
    maps = manifest.get('task_maps', [])
    if not isinstance(maps, list):
        raise Invalid('task_maps must be an array')
    route_ids = {row['id'] for row in manifest['routes']}
    seen = set()
    for item in maps:
        if not isinstance(item, dict) or not text(item.get('id')) or item['id'] in seen:
            raise Invalid('Task maps require unique nonempty IDs')
        seen.add(item['id'])
        if not all(text(item.get(key)) for key in ('title', 'scope')) or not strings(item.get('docs')) or not item['docs']:
            raise Invalid('Task maps require title, scope and local docs')
        surfaces = item.get('surfaces')
        if not isinstance(surfaces, list) or not surfaces:
            raise Invalid('Task maps require nonempty surfaces')
        surface_ids = set()
        for surface in surfaces:
            if not isinstance(surface, dict) or not text(surface.get('id')) or surface['id'] in surface_ids:
                raise Invalid('Task surface IDs must be unique within a map')
            surface_ids.add(surface['id'])
            refs = surface.get('route_ids')
            if not all(text(surface.get(key)) for key in ('question', 'why')) or not strings(refs) or not refs or len(set(refs)) != len(refs) or not set(refs) <= route_ids:
                raise Invalid('Task surfaces require question, why and unique existing route_ids')
    return maps


def task_outline(root, manifest, task_id):
    matches = [item for item in task_maps(manifest) if item['id'] == task_id]
    if not matches:
        raise Invalid(f'Unknown task map: {task_id}; use task without an ID to list maps')
    item = matches[0]
    for reference in item['docs']:
        verify_ref(root, reference)
    ids = list(dict.fromkeys(ref for surface in item['surfaces'] for ref in surface['route_ids']))
    routes = [row for row in manifest['routes'] if row['id'] in ids]
    for row in routes:
        for reference in row.get('docs', []):
            verify_ref(root, reference)
    return dict(item, route_ids=ids, routes=[{'id': row['id'], 'title': row['title'],
                'docs': row.get('docs', [])} for row in routes],
                evidence_boundary='Declared task scope, not inferred full-project completeness; source locations/semantics require query and review')


def py_symbol_nodes(node, prefix=''):
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            qualified = prefix + child.name
            yield qualified, child
            yield from py_symbol_nodes(child, qualified + '.')
        else:
            yield from py_symbol_nodes(child, prefix)


def py_symbols(node, prefix=''):
    return ((name, child.lineno) for name, child in py_symbol_nodes(node, prefix))


def resolve_diagram_calls(root, diagram, locations):
    """Declared diagram arrows: the `from` symbol's body calls the `to` symbol by name.

    Static AST of the located Python symbols only. No import, alias or dynamic
    dispatch resolution; a call that moves into another function is unresolved.
    An unresolved edge is recorded on the diagram and reported by audit and check;
    it does not invalidate the route.
    """
    calls = diagram['calls']
    symbols = {item['id']: item for item in locations
               if item['id'] in diagram.get('source_ids', []) and text(item.get('symbol'))}
    if not isinstance(calls, list) or not calls or any(
            not isinstance(edge, dict) or set(edge) != {'from', 'to'} or
            not text(edge['from']) or not text(edge['to']) or edge['from'] == edge['to'] or
            edge['from'] not in symbols or edge['to'] not in symbols for edge in calls):
        raise Invalid('Diagram calls need only distinct from/to IDs among that diagram\'s source_ids with Python symbols')
    resolved = []
    for edge in calls:
        caller, callee = symbols[edge['from']], symbols[edge['to']]
        defined = {(path, symbol): node for path in sorted({caller['path'], callee['path']})
                   for symbol, node in py_symbol_nodes(ast.parse(local(root, path).read_text(encoding='utf-8-sig')))}
        definition = defined.get((caller['path'], caller['symbol']))
        if definition is None:
            raise SourceUnavailable(f'Expected one source match, got 0: {caller["path"]}::{caller["symbol"]}')
        name = callee['symbol'].rpartition('.')[2]
        same_name = [f'{path}::{symbol}' for path, symbol in defined
                     if symbol.rpartition('.')[2] == name and (path, symbol) != (callee['path'], callee['symbol'])]
        if same_name:
            raise Invalid(f'Diagram call edge is ambiguous by name: {callee["symbol"]} is also ' + ', '.join(same_name))
        lines = sorted(node.func.end_lineno for statement in definition.body for node in ast.walk(statement)
                       if isinstance(node, ast.Call) and
                       getattr(node.func, 'id', getattr(node.func, 'attr', None)) == name)
        if lines:
            resolved.append(dict(edge, status='resolved', path=caller['path'], line=lines[0]))
        else:
            resolved.append(dict(edge, status='unresolved', detail='Expected a direct call, got 0: '
                                 f'{caller["path"]}::{caller["symbol"]} -> {callee["symbol"]}'))
    return dict(diagram, calls=resolved)


def physical_lines(content):
    """Keep Unicode separators as content; source positions use physical lines."""
    normalized = content.replace('\r\n', '\n').replace('\r', '\n')
    return normalized.removesuffix('\n').split('\n') if normalized else []


READING = threading.local()  # what the lookup now running in this thread has read: see `reading_once`


def kept(kind):
    """What the lookup running in this thread keeps of one kind; outside a lookup, a new record that nothing keeps."""
    state = getattr(READING, 'state', None)
    return state[kind] if state is not None else {}


def reading_once(function):
    """For the length of one call, resolving routes resolves a cited path once, scans a page for its anchors once
    and reads a source file once, however many routes cite them: a file is taken as it was when the call first
    read it. Kept for this thread only and dropped when the call ends, so a later command sees a changed file.
    Diagram checks, review checks and reuse rules read and scan on their own."""
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        if getattr(READING, 'state', None) is not None:
            return function(*args, **kwargs)
        READING.state = {'anchors': {}, 'sources': {}, 'paths': {}}
        try:
            return function(*args, **kwargs)
        finally:
            READING.state = None
    return wrapper


def read_source(path, name):
    known = kept('sources')
    if path not in known:
        if not path.is_file():
            raise SourceUnavailable(f'Missing source: {name}')
        try:
            content = path.read_text(encoding='utf-8-sig')  # universal newlines
        except (OSError, UnicodeError) as error:
            raise SourceUnavailable(f'Cannot read declared UTF-8 source: {name}') from error
        known[path] = {'content': content, 'sha256': hashlib.sha256(content.encode('utf-8')).hexdigest()}
    return known[path]


def resolve_source(root, entry, *, qualify_symbol=False, source_cache=None):
    if not isinstance(entry, dict):
        raise Invalid('Source record must be an object')
    name = entry.get('path')
    whole = 'whole_file' in entry
    if whole and entry['whole_file'] is not True:
        raise Invalid(f'whole_file must be true when present: {name}')
    if whole and ('symbol' in entry or 'needle' in entry):
        raise Invalid(f'A whole_file source names no symbol or needle: {name}')
    path = local(root, name)
    source = source_cache.get(path) if source_cache is not None else None
    if source is None:
        source = read_source(path, name)
        if source_cache is not None:
            source_cache[path] = source
    if whole:
        # The whole file is the evidence: it has no line, and a Python file need not parse.
        return dict(entry, line=None, sha256=source['sha256'])
    if text(entry.get('symbol')) == text(entry.get('needle')):
        raise Invalid(f'Choose exactly one symbol or needle: {entry.get("path")}')
    symbol = entry.get('symbol')
    if text(symbol):
        if path.suffix != '.py':
            raise Invalid(f'AST symbols support Python; use a unique needle for {entry["path"]}')
        if 'symbols' not in source:
            try:
                syntax = ast.parse(source['content'])
            except SyntaxError as error:
                raise SourceUnavailable(f'Cannot parse declared Python source: {entry["path"]}') from error
            source['symbols'] = list(py_symbols(syntax))
        matches = [(name, line) for name, line in source['symbols']
                   if name == symbol or (qualify_symbol and name.rsplit('.', 1)[-1] == symbol)]
    else:
        needle = entry['needle']
        if 'lines' not in source:
            source['lines'] = physical_lines(source['content'])
        matches = [(needle, n) for n, line in enumerate(source['lines'], 1) if needle in line]
    if len(matches) != 1:
        detail = f'Expected one source match, got {len(matches)}: {entry["path"]}::{symbol or entry.get("needle")}'
        if qualify_symbol and text(symbol) and matches:
            detail += '; candidates: ' + ', '.join(f'{name} (line {line})' for name, line in matches)
        raise SourceUnavailable(detail)
    name, line = matches[0]
    if qualify_symbol and text(symbol):
        entry = dict(entry, symbol=name)
    return dict(entry, line=line, sha256=source['sha256'])


def locate_permalink_verifier(root, repository, revision):
    if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', revision):
        raise Invalid('Locate revision must be a full Git commit ID')
    review_url(repository, revision, '', 1)
    if review_git(root, 'rev-parse', '--verify', revision + '^{commit}').strip() != revision:
        raise Invalid('Locate needs a locally available commit')
    prefix = review_git(root, 'rev-parse', '--show-prefix').rstrip('\n')
    digests = {}

    def verify(location):
        path = review_git_path(prefix, location['path'])
        if path not in digests:
            entry = review_git(root, '--literal-pathspecs', 'ls-tree', '-z', '--full-tree',
                               revision, '--', path)
            metadata, _, name = entry.partition('\t')
            regular = re.fullmatch(r'100(?:644|755) blob ([0-9a-f]{40}|[0-9a-f]{64})', metadata)
            if regular is None or name != path + '\0':
                raise Invalid(f'No regular file at the selected revision: {path}')
            content = review_git(root, 'cat-file', 'blob', regular.group(1)).replace('\r', '\n')
            digests[path] = review_digest(content)
        if digests[path] != location['sha256']:
            raise Invalid(f'Current source does not match the selected revision: {path}')
        return review_url(repository, revision, path, location['line'])

    return verify


def locate_batch(root, requests, permalink_for=None):
    source_cache = {}
    locations = []
    for path, selector in requests:
        kind, _, value = selector.partition(':')
        try:
            if kind not in ('symbol', 'needle') or not text(value):
                raise Invalid('Use a nonempty symbol: or needle: selector')
            location = resolve_source(root, {'path': path, kind: value},
                                      qualify_symbol=True, source_cache=source_cache)
        except (ValueError, OSError, RuntimeError) as error:
            locations.append({'valid': False, 'path': path, 'selector': selector, 'error': str(error)})
        else:
            row = {'valid': True, 'location': location, 'reference': f'{path}:{location["line"]}'}
            if permalink_for is not None:
                try:
                    row['permalink'] = permalink_for(location)
                except (ValueError, OSError, RuntimeError) as error:
                    row.update(valid=False, error=str(error))
            locations.append(row)
    return {'valid': all(row['valid'] for row in locations), 'locations': locations,
            'scope': 'current file locations, shared by resolved path within this call'}


HEADING_ALIAS = re.compile(r'''\s*<a\s+id=(?P<quote>["'])(?P<name>[^"']+)(?P=quote)\s*>\s*</a>\s*''', re.I)


def markdown_scan(content, *, on_prose=None):
    result = set()
    anchor_text = []
    used = {}
    fence = None
    headings, diagrams, pending_aliases = [], [], []
    opening_line, mermaid = 0, False
    lines = physical_lines(content)
    for index, line in enumerate(lines):
        opening = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if opening:
            token = opening.group(1)
            suffix = line[opening.end():].strip()
            if fence is None:
                if token[0] == '~' or '`' not in suffix:
                    pending_aliases = []
                    anchor_text.append('')
                    fence = token
                    opening_line = index
                    mermaid = suffix.lower() == 'mermaid'
                    continue
            elif token[0] == fence[0] and len(token) >= len(fence) and not suffix:
                if mermaid and any(part.strip() for part in lines[opening_line + 1:index]):
                    diagrams.append((opening_line, index))
                fence = None
                continue
        if fence is not None:
            continue
        if on_prose is not None:
            on_prose(index, line)
        anchor_text.append(line)
        alias = HEADING_ALIAS.fullmatch(line)
        if alias:
            pending_aliases.append(alias.group('name'))
            continue
        heading = re.match(r'^#{1,6}\s+(.+?)(?:\s+#+)?\s*$', line)
        if heading:
            value = re.sub(r'<[^>]*>', '', heading.group(1)).lower()
            slug = re.sub(r'[^\w\- ]', '', value).replace(' ', '-')
            count = used.get(slug, 0)
            used[slug] = count + 1
            anchor = slug if count == 0 else f'{slug}-{count}'
            result.add(anchor)
            level = len(line) - len(line.lstrip('#'))
            headings.extend((name, index, level) for name in [anchor, *pending_aliases])
        if line.strip():
            pending_aliases = []
    # Match single-line code spans first so markup inside them remains literal.
    code_or_anchor = (
        r'(?<![\\`])(`+)(?!`)[^\n]*?(?<!`)\1(?!`)'
        r'|<a\s+[^<>]*id=["\']([^"\']+)["\']'
    )
    result.update(anchor for _, anchor in re.findall(code_or_anchor, '\n'.join(anchor_text), re.I) if anchor)
    return result, headings, diagrams


def anchors(content):
    return markdown_scan(content)[0]


def diagram_section_bounds(headings, fragment, page_end):
    matches = {line: (index, level) for index, (name, line, level) in enumerate(headings)
               if name == fragment}
    if len(matches) != 1:
        return None
    start, (index, level) = next(iter(matches.items()))
    end = next((line for _, line, depth in headings[index + 1:] if line > start and depth <= level), page_end)
    return start, end


def verify_diagram_content(root, reference):
    """Opt-in presence only: closed nonempty Mermaid in the exact ATX section."""
    name, _, fragment = reference.partition('#')
    path = local(root, name)
    with path.open('rb') as stream:
        raw = stream.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise Invalid('Required diagram page exceeds 1 MiB presence-check budget')
    content = raw.decode('utf-8-sig')
    _, headings, diagrams = markdown_scan(content)
    start, end = -1, len(physical_lines(content))
    if fragment:
        bounds = diagram_section_bounds(headings, fragment, end)
        if bounds is None:
            raise Invalid('Required diagram needs a unique ATX heading anchor; HTML-only anchors require native review')
        start, end = bounds
    if not any(start < first < last < end for first, last in diagrams):
        raise Invalid('Required diagram missing closed nonempty Mermaid in selected section: ' + reference)


def verify_reference_target(path, fragment, reference, anchor_cache=None):
    if not path.is_file():
        raise Invalid(f'Missing reference: {reference}')
    if not fragment:
        return
    if anchor_cache is None:
        anchor_cache = kept('anchors')
    if path not in anchor_cache:
        anchor_cache[path] = anchors(path.read_text(encoding='utf-8-sig'))
    if fragment not in anchor_cache[path]:
        raise Invalid(f'Missing Markdown anchor: {reference}')


def verify_ref(root, reference):
    if not text(reference):
        raise Invalid('Reference must be a nonempty local path')
    name, _, fragment = reference.partition('#')
    verify_reference_target(local(root, name), fragment, reference)


AUTHORED_LINK_TOKEN = re.compile(
    r'(?s:<!--.*?(?:-->|$))'
    r'|(?<![\\\x60])(?P<ticks>\x60+)(?!\x60)[^\n]*?(?<!\x60)(?P=ticks)(?!\x60)'
    r'|(?<![\\!])\[(?P<label>[^\[\]\n]*)\]\([ \t]*'
    r'(?P<destination><[^<>\n]+>|(?:[^()<>\s]|\([^()<>\s]*\))+)'
    r'''(?:[ \t]+(?:"[^"\n]*"|'[^'\n]*'|\([^()\n]*\)))?[ \t]*\)'''
)


def authored_target(root, source, destination):
    """Resolve the supported repository-local Markdown URL subset."""
    try:
        url = urlsplit(unescape(destination))
    except ValueError:
        return None
    if url.scheme or url.netloc or destination.startswith('//'):
        return None
    name = unquote(url.path)
    if name and PurePosixPath(name).suffix.lower() != '.md':
        return None
    fragment = unquote(url.fragment)
    # A URL's encoded separators must not become filesystem separators.
    if '\\' in name or re.search(r'%2f', url.path, re.IGNORECASE):
        return None, None, fragment
    relative = source
    if name:
        relative = posixpath.normpath(name[1:] if name.startswith('/')
                                      else posixpath.join(posixpath.dirname(source), name))
    try:
        return relative, local(root, relative), fragment
    except (OSError, RuntimeError, ValueError):
        # Do not include the rejected path in the diagnostic.
        return None, None, fragment


def authored_link_report(root, names):
    pages = []
    issues = []
    checked = 0
    anchor_cache = {}
    for name in dict.fromkeys(names):
        source = posixpath.normpath(name)
        if '\\' in name or PureWindowsPath(name).anchor or PurePosixPath(source).suffix.lower() != '.md':
            raise Invalid('Authored page must be an existing repository-relative Markdown file')
        page = local(root, source)
        if not page.is_file():
            raise Invalid('Authored page must be an existing repository-relative Markdown file')
        if source in pages:
            continue
        pages.append(source)
        content = page.read_text(encoding='utf-8-sig')
        lines = [''] * len(content.splitlines())

        def collect_prose(index, line):
            if not line.startswith(('    ', '\t')) and not re.match(r'^ {0,3}>', line):
                lines[index] = line

        markdown_scan(content, on_prose=collect_prose)
        prose = '\n'.join(lines)
        previous = 0
        line = 1
        for token in AUTHORED_LINK_TOKEN.finditer(prose):
            line += prose.count('\n', previous, token.start())
            previous = token.start()
            destination = token['destination']
            if destination is None:
                continue
            resolved = authored_target(root, source, destination.removeprefix('<').removesuffix('>'))
            if resolved is None:
                continue
            checked += 1
            relative, path, fragment = resolved
            issue = {'source': source, 'line': line, 'target': None, 'code': 'outside_project'}
            if path is not None:
                reference = relative
                if fragment:
                    reference += '#' + fragment
                issue.update(target=reference, code='unresolved')
                try:
                    verify_reference_target(path, fragment, reference, anchor_cache)
                except (Invalid, OSError, UnicodeError):
                    pass
                else:
                    caption = authored_target(root, source, token['label'].strip().strip('`'))
                    if fragment or caption is None or caption[0] != relative or not caption[2]:
                        continue
                    issue.update(target=reference + '#' + caption[2], code='fragment_omitted')
            issues.append(issue)
    return {'pages': pages, 'checked': checked, 'issues': issues,
            'scope': 'single-line inline local Markdown links in selected prose'}


def valid_date(value):
    if not text(value) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def engineering_metrics(root, row, source_ids):
    """Validate optional declared engineering models, never infer code equivalence."""
    model = row.get('engineering')
    if model is None:
        return None
    profiles = {'data_contract', 'lifecycle', 'execution', 'decisions'}
    if not isinstance(model, dict) or set(model) - (profiles | {'scope', 'status'}):
        raise Invalid('Unknown engineering profile or malformed engineering object')
    if not text(model.get('scope')) or model.get('status') not in {'current', 'proposed', 'partial'}:
        raise Invalid('Engineering model requires scope and current/proposed/partial status')
    selected = sorted(profiles & set(model))
    if not selected:
        raise Invalid('Engineering model must select at least one profile')
    proposed = model['status'] == 'proposed'
    if row.get('evidence', {}).get('implementation') == 'planned' and not proposed:
        raise Invalid('A planned route cannot claim current engineering detail')

    def references(item):
        refs = item.get('source_ids', [])
        if not strings(refs) or any(ref not in source_ids for ref in refs) or (not refs and not proposed):
            raise Invalid('Engineering claim requires valid route source_ids')
        tests = item.get('tests', [])
        if not strings(tests):
            raise Invalid('Engineering tests must be local references')
        for reference in tests:
            verify_ref(root, reference)

    def records(value, label):
        if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
            raise Invalid(f'{label} must be an array of objects')
        return value

    def named(value, label):
        if not strings(value) or not value or len(set(value)) != len(value):
            raise Invalid(f'{label} must contain unique nonempty names')
        return set(value)

    def integer(value, label, minimum=0):
        if type(value) is not int or value < minimum:
            raise Invalid(f'{label} must be an integer >= {minimum}')

    report = {'scope': model['scope'], 'status': model['status'], 'profiles': selected,
              'verification': 'declared model consistency only; code equivalence and runtime behavior not verified'}
    if 'data_contract' in model:
        data = model['data_contract']
        if not isinstance(data, dict):
            raise Invalid('data_contract must be an object')
        authority = data.get('authority', {})
        if not isinstance(authority, dict) or authority.get('kind') not in {'typed-source', 'idl', 'schema', 'manual'}:
            raise Invalid('Data contract requires explicit authority kind')
        verify_ref(root, authority.get('path'))
        references(authority)
        fields = records(data.get('fields'), 'Data fields')
        if not fields:
            raise Invalid('Data contract needs fields')
        names, spans = set(), []
        layout = data.get('layout')
        if layout is not None:
            if not isinstance(layout, dict) or layout.get('byte_order') not in {'big', 'little'}:
                raise Invalid('Binary layout needs explicit big/little byte_order')
            integer(layout.get('size_bytes'), 'layout.size_bytes', 1)
        for field in fields:
            if not all(text(field.get(key)) for key in ('name', 'type', 'unit')) or field['name'] in names:
                raise Invalid('Fields need unique name, type and unit')
            names.add(field['name'])
            if type(field.get('nullable')) is not bool or not strings(field.get('constraints')) or not field['constraints']:
                raise Invalid('Fields need explicit nullability and nonempty constraints')
            references(field)
            if layout is not None:
                integer(field.get('offset_bytes'), 'field.offset_bytes')
                integer(field.get('size_bytes'), 'field.size_bytes', 1)
                start, end = field['offset_bytes'], field['offset_bytes'] + field['size_bytes']
                if end > layout['size_bytes'] or any(start < other_end and other_start < end for other_start, other_end in spans):
                    raise Invalid('Binary field overlaps or exceeds declared layout; unions need a specialized verifier')
                spans.append((start, end))
            elif 'offset_bytes' in field or 'size_bytes' in field:
                raise Invalid('Byte offsets/sizes require a declared layout')
        report['data_contract'] = {'fields': len(fields), 'source_linked_fields': sum(bool(item.get('source_ids')) for item in fields),
                                   'authority_kind': authority['kind'], 'layout_declared': layout is not None,
                                   'geometry_only': layout is not None, 'semantic_conformance': 'not verified'}
    if 'lifecycle' in model:
        lifecycle = model['lifecycle']
        if not isinstance(lifecycle, dict):
            raise Invalid('lifecycle must be an object')
        states, events = named(lifecycle.get('states'), 'states'), named(lifecycle.get('events'), 'events')
        if lifecycle.get('initial') not in states or not strings(lifecycle.get('terminal')) or not set(lifecycle['terminal']) <= states:
            raise Invalid('Lifecycle initial/terminal states must be declared')
        if lifecycle.get('coverage_claim') not in {'partial', 'complete'}:
            raise Invalid('Lifecycle coverage_claim must be partial or complete')
        parameters = records(lifecycle.get('parameters', []), 'lifecycle parameters')
        parameter_names = set()
        for parameter in parameters:
            if not all(text(parameter.get(key)) for key in ('name', 'domain', 'validation_scope')) or parameter['name'] in parameter_names:
                raise Invalid('Lifecycle parameters need unique name, domain and validation_scope')
            parameter_names.add(parameter['name'])
            references(parameter)
        transitions = records(lifecycle.get('transitions'), 'transitions')
        rejected = records(lifecycle.get('rejected'), 'rejected')
        unknown = records(lifecycle.get('unknown'), 'unknown')
        specified, gaps, transition_ids, guards = set(), set(), set(), {}
        graph = {state: set() for state in states}

        def pair(item):
            if item.get('from') not in states or item.get('event') not in events:
                raise Invalid('Lifecycle transition/rejection uses an undeclared state or event')
            return item['from'], item['event']

        for item in transitions:
            key = pair(item)
            if not text(item.get('id')) or item['id'] in transition_ids or item.get('to') not in states:
                raise Invalid('Transitions need unique IDs and declared target states')
            if not text(item.get('guard')) or not text(item.get('action')) or item['guard'] in guards.get(key, set()):
                raise Invalid('Transitions require nonempty distinct guards and actions')
            transition_ids.add(item['id'])
            guards.setdefault(key, set()).add(item['guard'])
            specified.add(key)
            graph[item['from']].add(item['to'])
            references(item)
        for items, target in ((rejected, specified), (unknown, gaps)):
            for item in items:
                key = pair(item)
                if key in specified or key in gaps or not text(item.get('reason')):
                    raise Invalid('Lifecycle pairs must not overlap classifications and need reasons')
                target.add(key)
                if items is rejected:
                    references(item)
        total = len(states) * len(events)
        missing = total - len(specified | gaps)
        if lifecycle['coverage_claim'] == 'complete' and (gaps or missing):
            raise Invalid('Complete lifecycle claim has unknown or unclassified state/event pairs')
        reached, pending = set(), [lifecycle['initial']]
        while pending:
            state = pending.pop()
            if state not in reached:
                reached.add(state)
                pending.extend(graph[state] - reached)
        report['lifecycle'] = {'specified_pairs': len(specified), 'total_pairs': total,
                               'unknown_pairs': len(gaps), 'unclassified_pairs': missing,
                               'transitions': len(transitions), 'source_linked_transitions': sum(bool(item.get('source_ids')) for item in transitions),
                               'unreachable_declared_states': sorted(states - reached),
                               'coverage_claim': lifecycle['coverage_claim'], 'guard_exhaustiveness': 'not verified',
                               'context_parameters': len(parameters),
                               'coverage_scope': 'Declared state/event pairs only; parameter combinations, invalid inputs and races are not exhaustively covered'}
    if 'execution' in model:
        execution = model['execution']
        if not isinstance(execution, dict) or set(execution) - {'ownership', 'ordering', 'limits'}:
            raise Invalid('Execution supports ownership, ordering and limits')
        groups = {name: records(execution.get(name, []), name) for name in ('ownership', 'ordering', 'limits')}
        if not any(groups.values()):
            raise Invalid('Execution profile must record an actual constraint or proposed requirement')
        for name, keys in [('ownership', ('resource', 'owner', 'lifetime', 'release')), ('ordering', ('before', 'after', 'reason'))]:
            for item in groups[name]:
                if not all(text(item.get(key)) for key in keys):
                    raise Invalid(f'{name} requires {", ".join(keys)}')
                references(item)
        kinds = {'target': 0, 'configured': 0, 'measured': 0}
        limit_ids = set()
        for item in groups['limits']:
            value = item.get('value')
            if not text(item.get('id')) or item['id'] in limit_ids or item.get('kind') not in kinds:
                raise Invalid('Limits need unique id and configured/target/measured kind')
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not all(text(item.get(key)) for key in ('unit', 'scope')):
                raise Invalid('Limits need finite numeric value, unit and scope')
            references(item)
            limit_ids.add(item['id'])
            kinds[item['kind']] += 1
            if item['kind'] == 'measured':
                refs = item.get('evidence_refs')
                if not text(item.get('method')) or not strings(refs) or not refs:
                    raise Invalid('Measured limits require method and evidence_refs, not just a constant')
                for reference in refs:
                    verify_ref(root, reference)
        report['execution'] = {'ownership_records': len(groups['ownership']), 'ordering_constraints': len(groups['ordering']),
                               'limits_by_kind': kinds, 'performance_or_measurement_truth': 'not verified'}
    if 'decisions' in model:
        decisions = records(model['decisions'], 'decisions')
        if not decisions:
            raise Invalid('Decisions profile requires decision records')
        ids, statuses = set(), {'proposed': 0, 'accepted': 0, 'superseded': 0}
        for item in decisions:
            if not all(text(item.get(key)) for key in ('id', 'context', 'decision', 'revisit_when')) or item['id'] in ids or item.get('status') not in statuses:
                raise Invalid('Decisions need unique ID, context, decision, status and revisit_when')
            if not all(strings(item.get(key)) and item[key] for key in ('alternatives', 'consequences')):
                raise Invalid('Decisions need explicit alternatives and consequences')
            if proposed and item['status'] == 'accepted':
                raise Invalid('A proposed engineering model cannot claim an accepted decision')
            verify_ref(root, item.get('path'))
            references(item)
            ids.add(item['id'])
            statuses[item['status']] += 1
        report['decisions'] = {'records': len(decisions), 'by_status': statuses, 'rationale_accuracy': 'not verified'}
    return report


def resolve_route(root, row, version):
    if not text(row.get('boundary')):
        raise Invalid('Route requires an evidence boundary')
    for field in ('sources', 'rules', 'checks'):
        if not isinstance(row.get(field, []), list):
            raise Invalid(f'{field} must be an array')
    for field in ('docs', 'tests', 'impact', 'unknowns'):
        if field in row and not strings(row[field]):
            raise Invalid(f'{field} must be an array of nonempty strings')
    locations = [resolve_source(root, item) for item in row.get('sources', [])]
    for reference in row.get('docs', []) + row.get('tests', []):
        verify_ref(root, reference)
    if version == 1:
        if any(item.get('whole_file') for item in locations):
            raise Invalid('Whole-file sources need schema 2')
        return dict(row, locations=locations)
    if row.get('kind') not in KINDS:
        raise Invalid('kind must be interface, behavior, architecture or plan')
    evidence = row.get('evidence', {})
    if not isinstance(evidence, dict) or evidence.get('implementation') not in STATES:
        raise Invalid('evidence.implementation must explicitly describe implementation state')
    planned = evidence['implementation'] == 'planned'
    if row['kind'] == 'plan' and not planned:
        raise Invalid('Plan routes must remain planned; use a separate implemented route')
    if row['kind'] == 'plan':
        plan = row.get('plan', {})
        if not isinstance(plan, dict) or not all(
            strings(plan.get(field)) for field in
            ('outcomes', 'dependencies', 'interfaces', 'deliverables', 'exit_evidence', 'unknowns')
        ) or not all(plan.get(field) for field in ('outcomes', 'interfaces', 'deliverables', 'exit_evidence')):
            raise Invalid('Plans require outcomes, dependencies, interfaces, deliverables, exit_evidence and unknowns; empty dependencies/unknowns must be explicit')
    if not planned and not locations:
        raise Invalid('A non-planned route must resolve existing source')
    ids = set()
    for source in locations:
        if not text(source.get('id')) or source['id'] in ids or source.get('role') not in ROLES:
            raise Invalid('Source IDs must be unique and roles valid')
        ids.add(source['id'])
        if not text(source.get('reason')):
            raise Invalid('Each source requires its reason in the edit surface')
        if 'visibility' in source and source['visibility'] not in ('public', 'internal'):
            raise Invalid('Source visibility must be public or internal')
        if 'edit_for' in source and (not strings(source['edit_for']) or not source['edit_for']):
            raise Invalid('Source edit_for must be a nonempty string array')
        if planned and source['role'] == 'implementation':
            raise Invalid('Do not label a proposed implementation as existing source')
    rule_ids = set()
    for rule in row.get('rules', []):
        if not isinstance(rule, dict) or not text(rule.get('id')) or rule['id'] in rule_ids or not text(rule.get('statement')):
            raise Invalid('Rules need unique IDs and statements')
        rule_ids.add(rule['id'])
        refs = rule.get('source_ids', [])
        if not strings(refs) or any(ref not in ids for ref in refs):
            raise Invalid(f'Unknown rule source ID: {rule["id"]}')
        if not refs and not (planned and rule.get('proposed') is True):
            raise Invalid(f'Rule has no source provenance: {rule["id"]}')
        if 'reuse' in rule and rule['reuse'] is not True:
            raise Invalid(f'{rule["id"]}: reuse must be true when present')
        if rule.get('reuse') and len(refs) != 1:
            raise Invalid(f'{rule["id"]}: a reuse rule names exactly one source, the implementation to reuse')
        if rule.get('reuse') and any(item['id'] == refs[0] and item.get('whole_file') for item in locations):
            raise Invalid(f'{rule["id"]}: a reuse rule names a declaration to reuse, not a whole_file source')
        if 'derived_from' in rule and not (isinstance(rule['derived_from'], str)
                                           and DERIVED_FROM.fullmatch(rule['derived_from'])):
            raise Invalid(f'{rule["id"]}: derived_from must be a page path and line, like docs/wiki/page.md:12')
        if not strings(rule.get('tests', [])):
            raise Invalid('Rule tests must be paths')
        for reference in rule.get('tests', []):
            verify_ref(root, reference)
    interface = row.get('interface', {})
    if not isinstance(interface, dict):
        raise Invalid('interface must be an object')
    for field in ('inputs', 'outputs', 'errors'):
        if field in interface and not strings(interface[field]):
            raise Invalid(f'interface.{field} must be strings')
    if 'compatibility' in interface and not text(interface['compatibility']):
        raise Invalid('interface.compatibility must be nonempty')
    if row['kind'] == 'interface' and not all(interface.get(field) for field in ('inputs', 'outputs', 'errors', 'compatibility')):
        raise Invalid('Interface routes require inputs, outputs, errors and compatibility')
    modes = interface.get('failure_modes', {})
    if not isinstance(modes, dict):
        raise Invalid('interface.failure_modes must be an object')
    if row['kind'] == 'interface' and not all(strings(modes.get(key)) and modes[key] for key in ('returned', 'thrown', 'unsupported')):
        raise Invalid('Interface routes must distinguish returned, thrown and unsupported failure modes')
    for check in row.get('checks', []):
        if not isinstance(check, dict) or not text(check.get('command')) or not text(check.get('scope')):
            raise Invalid('Checks require command and scope; commands are never executed')
    observations = evidence.get('observations', [])
    if not isinstance(observations, list):
        raise Invalid('evidence.observations must be an array')
    for observation in observations:
        if not isinstance(observation, dict) or observation.get('level') not in LEVELS:
            raise Invalid('Observation requires a supported evidence level')
        if not all(text(observation.get(key)) for key in ('claim', 'revision')) or not valid_date(observation.get('observed_at')):
            raise Invalid('Observations require claim, revision, and observed_at date')
        verify_ref(root, observation.get('reference'))
        if planned and observation['level'] != 'source':
            raise Invalid('A plan cannot claim completed testing, installation or live verification')
    if 'reviewed_at' in row and not valid_date(row['reviewed_at']):
        raise Invalid('reviewed_at must be an actual YYYY-MM-DD date')
    if not isinstance(row.get('diagrams', []), list):
        raise Invalid('diagrams must be an array')
    for diagram in row.get('diagrams', []):
        if not isinstance(diagram, dict) or diagram.get('kind') not in DIAGRAM_KINDS:
            raise Invalid('Unsupported diagram kind')
        if not text(diagram.get('question')) or not text(diagram.get('scope')):
            raise Invalid('Diagrams must explain their question and scope')
        verify_ref(root, diagram.get('path'))
        if 'source_ids' in diagram and (not strings(diagram['source_ids']) or not diagram['source_ids'] or any(ref not in ids for ref in diagram['source_ids'])):
            raise Invalid('Diagram source_ids must refer to located route sources')
    diagrams = [resolve_diagram_calls(root, diagram, locations) if 'calls' in diagram else diagram
                for diagram in row.get('diagrams', [])]
    requirement = row.get('diagram_requirement')
    if requirement is not None:
        if (not isinstance(requirement, dict) or
                requirement.get('level') not in {'project', 'section', 'page'} or
                type(requirement.get('required')) is not bool or not text(requirement.get('reason'))):
            raise Invalid('diagram_requirement needs level project/section/page, required boolean and reason')
        if requirement['required']:
            if not row.get('diagrams'):
                raise Invalid('Required diagram missing: add a canonical diagrams reference; acceptance pending')
            for diagram in row['diagrams']:
                verify_diagram_content(root, diagram['path'])
    depth = engineering_metrics(root, row, ids)
    return dict(row, locations=locations, **({'diagrams': diagrams} if 'diagrams' in row else {}),
                **({'engineering_metrics': depth} if depth is not None else {}))


def score(row):
    """Observable structural subcriteria only; never infer semantic correctness."""
    locations = row.get('locations', [])
    roles = {source.get('role') for source in locations}
    planned = row.get('evidence', {}).get('implementation') == 'planned'
    contract = row.get('interface', {})
    parts = {
        'location': (20 if planned else 12 * ('implementation' in roles) + 8 *
                     (row.get('kind') != 'interface' or 'declaration' in roles)),
        'contract': sum(3 * bool(contract.get(key)) for key in ('inputs', 'outputs'))
                    + 2 * bool(contract.get('errors')) + 3 * bool(contract.get('compatibility'))
                    + 4 * all(contract.get('failure_modes', {}).get(key) for key in ('returned', 'thrown', 'unsupported')),
        'rules': 15 * bool(row.get('rules')),
        'impact': 8 * bool(row.get('impact')) + 7 * (planned or bool(roles & {'caller', 'consumer'})),
        'validation': 8 * bool(row.get('tests')) + 7 * bool(row.get('checks')),
        'boundary': 3 * bool(row.get('boundary')) + 3 * ('unknowns' in row)
                    + 4 * (planned or bool(row.get('evidence', {}).get('observations'))),
        'findability': 2 * bool(row.get('aliases')) + 3 * bool(row.get('docs')),
        'freshness': 3 * valid_date(row.get('reviewed_at')) + 2 * (planned or bool(locations)),
    }
    return {'total': sum(parts.values()), 'categories': parts}


def audit(root, manifest):
    version = manifest['schema_version']
    reports = []
    declared_calls, unresolved_calls = 0, []
    diagram_counts = {kind: 0 for kind in sorted(DIAGRAM_KINDS)}
    for row in manifest['routes']:
        try:
            resolved = resolve_route(root, row, version)
            if version == 2:
                for diagram in resolved.get('diagrams', []):
                    diagram_counts[diagram['kind']] += 1
                    for edge in diagram.get('calls', []):
                        declared_calls += 1
                        if edge['status'] == 'unresolved':
                            unresolved_calls.append({'route_id': row['id'], 'diagram': diagram['path'], 'from': edge['from'],
                                                     'to': edge['to'], 'detail': edge['detail']})
            quality = score(resolved) if version == 2 else None
            reports.append({'id': row['id'], 'valid': True, 'score': quality,
                            'locations': len(resolved['locations']),
                            'whole_file_locations': sum(bool(item.get('whole_file')) for item in resolved['locations']),
                            'edit_targets': {'located': sum(bool(item.get('edit_for')) for item in resolved['locations']),
                                             'semantic_accuracy': 'not verified'},
                            'plan_coverage': {'numerator': 6, 'denominator': 6} if version == 2 and row.get('kind') == 'plan' else None,
                            'engineering': resolved.get('engineering_metrics'),
                            'gaps': [field for field in ('kind', 'interface', 'rules', 'impact', 'unknowns', 'evidence', 'reviewed_at') if field not in row]})
        except (ValueError, OSError, SyntaxError, TypeError, AttributeError, KeyError) as error:
            failure = {'id': row['id'], 'valid': False, 'error': str(error), 'score': None}
            if isinstance(error, SourceUnavailable):
                failure['error_code'] = 'unresolved_source'
            reports.append(failure)
    totals = [item['score']['total'] for item in reports if item['score'] is not None]
    floor = manifest.get('quality', {}).get('min_structural_score', 85)
    policy = manifest.get('diagram_policy', {})
    required = set(policy.get('required_kinds', []))
    waived = {item['kind'] for item in policy.get('not_applicable', [])}
    documented = {kind for kind, count in diagram_counts.items() if count}
    missing = sorted(required - documented - waived)
    coverage = {'scope': policy.get('scope', 'No project-level diagram requirement configured'),
                'required_kinds': sorted(required), 'documented_kinds': sorted(documented),
                'counts_by_kind': diagram_counts, 'missing_kinds': missing,
                'not_applicable': policy.get('not_applicable', []),
                'reference_validation': 'Only valid route references are counted; semantic and rendering checks are separate',
                'renderer_verification': 'not performed by helper'}
    map_reports = []
    for item in task_maps(manifest):
        try:
            outline = task_outline(root, manifest, item['id'])
            map_reports.append({'id': item['id'], 'valid': True, 'surfaces': len(item['surfaces']),
                                'routes': len(outline['route_ids'])})
        except (ValueError, OSError) as error:
            map_reports.append({'id': item['id'], 'valid': False, 'error': str(error)})
    ready = version == 2 and bool(reports) and not missing and all(item['valid'] and item['score']['total'] >= floor for item in reports) and all(item['valid'] for item in map_reports)
    return {'schema_version': version, 'mode': 'structural' if version == 2 else 'legacy-gap-analysis',
            'ready': ready, 'routes': reports, 'route_count': len(reports),
            'structural_average': round(sum(totals) / len(totals), 2) if totals else None,
            'structural_minimum': min(totals) if totals else None, 'required_per_route': floor,
            'diagram_coverage': coverage,
            **({'diagram_calls': {'declared': declared_calls, 'unresolved': unresolved_calls}} if declared_calls else {}),
            'task_maps': map_reports,
            'semantic_accuracy': 'not measured', 'independent_adoption': 'not measured'}


def diagram_review_candidates(root, manifest, changed_files):
    """Collect review leads once, before applying an output budget."""
    if len(changed_files) > 256 or not strings(changed_files):
        raise Invalid('Diagram review accepts at most 256 repository-relative paths')
    changed = set()
    for name in changed_files:
        if len(name) > 1024 or '..' in name.split('/'):
            raise Invalid('Changed paths must be bounded repository-relative paths without traversal')
        changed.add(local(root, name).relative_to(root).as_posix())
    candidates, mapped, unavailable = [], set(), 0
    for row in manifest['routes']:
        raw_sources, diagrams = row.get('sources', []), row.get('diagrams', [])
        if (not isinstance(raw_sources, list) or
                any(not isinstance(item, dict) or not text(item.get('path')) or
                    (item.get('id') is not None and not text(item['id'])) for item in raw_sources) or
                not isinstance(diagrams, list) or
                any(not isinstance(item, dict) or not text(item.get('path')) or
                    not text(item.get('kind')) or item['kind'] not in DIAGRAM_KINDS or
                    ('source_ids' in item and not strings(item['source_ids'])) for item in diagrams)):
            unavailable += 1
            continue
        source_ids = [item['id'] for item in raw_sources if item.get('id') is not None]
        ids = set(source_ids)
        if len(ids) != len(source_ids) or any(
                not item['source_ids'] or not ids.issuperset(item['source_ids'])
                for item in diagrams if 'source_ids' in item):
            unavailable += 1
            continue
        sources = {item.get('id'): item['path'] for item in raw_sources if item.get('id') is not None}
        route_paths = {item['path'] for item in raw_sources}
        route_hits = changed.intersection(route_paths)
        for diagram in diagrams:
            refs = diagram.get('source_ids')
            paths = {sources[ref] for ref in refs} if refs else route_paths
            hits = changed.intersection(paths | {diagram['path'].partition('#')[0]})
            if hits:
                mapped.update(hits)
                candidates.append({'route_id': row['id'], 'path': diagram['path'], 'kind': diagram['kind'],
                                   'basis': 'source_ids or diagram page' if refs else 'route fallback; source_ids absent',
                                   'disposition': 'pending'})
        if route_hits and not row.get('diagrams'):
            mapped.update(route_hits)
            candidates.append({'route_id': row['id'], 'path': None, 'kind': None,
                               'basis': 'changed route has no declared diagram; assess authoring need',
                               'disposition': 'pending'})
    native, inventory = scan_native_diagrams(root, declared_diagram_paths(manifest), changed)
    for path, hits, parent_scopes in native:
        mapped.update(hits)
        if parent_scopes == {True, False}:
            basis = 'Mermaid headings share an anchor inside and outside declared scope; verify the intended section'
        elif True in parent_scopes:
            basis = 'Mermaid in a declared parent section names a changed file; check the diagram binding'
        else:
            basis = 'undeclared Mermaid names a changed file; review it or declare it'
        candidates.append({'route_id': None, 'path': path, 'kind': None,
                           'basis': basis, 'disposition': 'pending'})
    candidates.sort(key=lambda item: (item['route_id'] is None, item['route_id'] or '', item['path'] or '', item['kind'] or ''))
    return candidates, changed, mapped, unavailable, inventory


def diagram_review(root, manifest, changed_files, offset=0, limit=20):
    """Project review leads with a bounded and deterministic cursor."""
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 50:
        raise Invalid('Diagram review accepts nonnegative offset and limit 1..50')
    candidates, changed, mapped, unavailable, inventory = diagram_review_candidates(root, manifest, changed_files)
    rows, size = [], 0
    for item in candidates[offset:offset + limit]:
        length = len(json.dumps(item, ensure_ascii=False).encode('utf-8'))
        if length > 10000:
            raise Invalid('One diagram review reference exceeds 10000 bytes; shorten the declared reference')
        if size + length > 10000:
            break
        rows.append(item); size += length
    end = offset + len(rows)
    unmapped = sorted(changed - mapped)
    unmapped_files = []
    for path in unmapped[:20]:
        visible = [*unmapped_files, path]
        if len(json.dumps(visible, ensure_ascii=False, indent=2).encode('utf-8', 'backslashreplace')) > 8192:
            break
        unmapped_files.append(path)
    unmapped_omitted = len(unmapped) - len(unmapped_files)
    unmapped_next = None
    if unmapped:
        unmapped_next = ('Check the project Wiki routing for these paths. '
                         'If a path has no Wiki owner, register it or record why it is outside Wiki scope.')
        if unavailable or inventory['state'] in {'partial', 'unavailable'}:
            unmapped_next = ('Resolve the reported route or inventory gaps and rerun the audit first. '
                             + unmapped_next)
        if unmapped_omitted:
            unmapped_next += ' Rerun the audit on smaller groups of changed files to inspect omitted paths.'
    return {'scope': 'Declared references and literal file names in undeclared Mermaid sections, '
                     'including child sections without their own declaration; '
                     'not semantic diff, coverage, rendering or review completion',
            'changed_file_count': len(changed), 'unmapped_file_count': len(unmapped),
            'unmapped_files': unmapped_files, 'unmapped_files_omitted': unmapped_omitted,
            'unmapped_next_step': unmapped_next,
            'candidate_count': len(candidates), 'unavailable_route_count': unavailable,
            'undeclared_pages_skipped': inventory['pages_skipped'],
            'native_diagram_inventory': inventory,
            'offset': offset, 'limit': limit,
            'next_offset': end if end < len(candidates) else None,
            'truncated': end < len(candidates), 'candidates': rows,
            'finish': 'Record updated, reviewed unchanged or pending with reason and diff revision in the native task return; no automatic rewrite'}


#: Bounds for reading undeclared Mermaid in the Wiki directory during a change review.
NATIVE_PAGE_LIMIT = 2000
NATIVE_PAGE_BYTES = 1024 * 1024
NATIVE_SCAN_BYTES = 16 * 1024 * 1024


def declared_diagram_paths(manifest):
    return {item['path'] for row in manifest['routes'] if isinstance(row.get('diagrams'), list)
            for item in row['diagrams'] if isinstance(item, dict) and text(item.get('path'))}


def native_markdown_pages(wiki_dir):
    pages, directories = [], [wiki_dir]
    skipped_pages, discovery_skips = 0, 0
    while directories:
        directory = directories.pop()
        try:
            if directory.resolve() != directory:
                discovery_skips += 1
                continue
            entries = list(directory.iterdir())
        except (OSError, RuntimeError):
            discovery_skips += 1
            continue
        for entry in entries:
            try:
                mode = entry.lstat().st_mode
            except OSError:
                discovery_skips += 1
                continue
            if stat.S_ISDIR(mode):
                directories.append(entry)
            elif entry.match('*.md'):
                if stat.S_ISREG(mode):
                    pages.append(entry)
                else:
                    skipped_pages += 1
            elif stat.S_ISLNK(mode):
                discovery_skips += 1
    return sorted(pages), skipped_pages, discovery_skips


def scan_native_diagrams(root, declared, changed=()):
    """Count closed Mermaid blocks and find literal changed-file matches in one bounded scan."""
    names = {}
    for path in changed:
        base = path.rsplit('/', 1)[-1]
        names[path] = [path] + ([base] if '.' in base else [])
    sections = {}
    for reference in declared:
        path, _, fragment = reference.partition('#')
        sections.setdefault(path, set()).add(fragment)
    wiki_dir = root / 'docs/wiki'
    inventory = {'scope': 'Discovered Markdown files under docs/wiki', 'state': 'complete',
                 'pages_scanned': 0, 'pages_skipped': 0, 'discovery_skips': 0, 'closed_mermaid_blocks': 0,
                 'in_declared_scope': 0, 'outside_declared_scope': 0}
    try:
        if wiki_dir.resolve() != wiki_dir:
            return [], dict(inventory, state='unavailable')
        if not stat.S_ISDIR(wiki_dir.stat().st_mode):
            return [], dict(inventory, state='absent')
    except FileNotFoundError:
        return [], dict(inventory, state='absent')
    except (OSError, RuntimeError):
        return [], dict(inventory, state='unavailable')
    pages, skipped_pages, discovery_skips = native_markdown_pages(wiki_dir)
    skipped = skipped_pages + max(0, len(pages) - NATIVE_PAGE_LIMIT)
    found = {}
    remaining = NATIVE_SCAN_BYTES
    for index, page in enumerate(pages[:NATIVE_PAGE_LIMIT]):
        if remaining <= 0:
            skipped += min(len(pages), NATIVE_PAGE_LIMIT) - index
            break
        budget = min(NATIVE_PAGE_BYTES + 1, remaining)
        try:
            if page.is_symlink() or page.resolve() != page:
                skipped += 1
                continue
            with page.open('rb') as stream:
                raw = stream.read(budget)
        except (OSError, RuntimeError):
            skipped += 1
            continue
        remaining -= len(raw)
        if len(raw) > NATIVE_PAGE_BYTES or (budget <= NATIVE_PAGE_BYTES and len(raw) == budget):
            skipped += 1
            continue
        content = raw.decode('utf-8-sig', errors='replace')
        lines = physical_lines(content)
        _, headings, diagrams = markdown_scan(content)
        relative = page.relative_to(root).as_posix()
        refs = sections.get(relative, ())
        ranges = [(-1, len(lines))] if '' in refs else [
            bounds for fragment in refs
            if (bounds := diagram_section_bounds(headings, fragment, len(lines))) is not None]
        inventory['pages_scanned'] += 1
        inventory['closed_mermaid_blocks'] += len(diagrams)
        for first, last in diagrams:
            containing_sections = {begin for begin, end in ranges if begin < first < last < end}
            if containing_sections:
                inventory['in_declared_scope'] += 1
            if not names:
                continue
            nearest = max((line for _, line, _ in headings if line < first), default=None)
            section = next((name for name, line, _ in headings if line == nearest), None)
            anchor = relative + ('#' + section if section else '')
            if relative in declared or nearest in containing_sections:
                continue
            body = '\n'.join(lines[first + 1:last])
            hits = {path for path, needles in names.items()
                    if any(re.search(r'(?<![\w/.-])' + re.escape(needle) + r'(?![\w/.-])', body) for needle in needles)}
            if hits:
                match = found.setdefault(anchor, {'hits': set(), 'parent_scopes': set()})
                match['hits'].update(hits)
                match['parent_scopes'].add(bool(containing_sections))
    inventory['pages_skipped'] = skipped
    inventory['discovery_skips'] = discovery_skips
    inventory['outside_declared_scope'] = inventory['closed_mermaid_blocks'] - inventory['in_declared_scope']
    if skipped or discovery_skips:
        inventory['state'] = 'partial'
    return [(path, match['hits'], match['parent_scopes'])
            for path, match in sorted(found.items())], inventory


def words(value):
    return set(re.findall(r'\w+', value.casefold())) - STOP


def word_forms(word):
    """The word and what it reads as without one English ending (ies, ing, ed, es, s), so "builds" meets "build" and
    "packaging" meets "package". A form under four letters is dropped: short words only ever meet themselves."""
    stems = []
    if word.endswith('ies'):
        stems.append(word[:-3] + 'y')
    elif word.endswith(('ing', 'ed')):
        base = word[:-3] if word.endswith('ing') else word[:-2]
        stems += [base, base + 'e']
    elif word.endswith('es') and word[:-2].endswith(('s', 'x', 'z', 'ch', 'sh')):
        stems.append(word[:-2])
    elif word.endswith('s') and not word.endswith(('ss', 'us', 'is')):
        stems.append(word[:-1])
    return {word} | {stem for stem in stems if len(stem) >= 4}


HYPHEN_BETWEEN = re.compile(r'(?<=[a-z0-9])-(?=[a-z0-9])')
DERIVED_FROM = re.compile(r'[^\s:]+\.md:[1-9]\d*')
HAN_RUN = re.compile(r'[\u4e00-\u9fff]+')
REUSE_SHOWN = 3
# Two-character pieces too common to tie a request to a capability on their own.
STOP_BIGRAMS = frozenset({'统一', '一用', '不要', '要另', '另写', '使用', '这个', '一个', '可以', '我要', '需要', '所有',
                          '都用', '必须', '唯一', '只能', '能用', '一律', '实现', '组件', '页面', '功能', '加上', '增加'})
CANDIDATES_SHOWN = 3
# Characters that only join or ask: a two-character piece that holds one says nothing about a capability.
FUNCTION_CHARACTERS = frozenset('的了吗呢么哪怎是这那和与或')
COMMON_WORDS = frozenset('are was were has have had not but from when where which why who whom there their they them '
                         'then than into after before while about should would could will its all any'.split())
UNVERIFIED_NOTE = ('Not matched by name. These routes share words with the question and are NOT verified: '
                   'open the section before relying on one, then add an alias to the right route.')
DECLARED_NAME = re.compile(r'(?:function\*?|class|const|let|var|def|interface|type|enum)\s+([A-Za-z_$][\w$]*)')


def rank(query, routes):
    value = query.casefold().strip()
    if not value:
        return []
    tokens = words(value) - COMMON_WORDS
    ascii_value = HAN_ASCII_BOUNDARY.sub(' ', value)
    new_tokens = words(ascii_value) - words(value) - COMMON_WORDS if ascii_value != value else set()
    # "pre-push" also reads as "prepush", so an alias written as one word meets it. The joined form only meets whole
    # aliases: it adds no word of its own, and a word between hyphens still counts as it did.
    joined_value = HYPHEN_BETWEEN.sub('', ascii_value)
    named = [words(' '.join([row['id'], row['title'], *row.get('aliases', [])])) - COMMON_WORDS for row in routes]
    # A question word meets a route word as written or without one ending; route words are taken as written, so
    # "builds" meets "build" but "book" never meets "booking". Common words count for nothing. A word weighs 1 when
    # every route names it and 2 when one route does; a whole alias phrase still adds 10. See leading_tie for ties.
    weight = {}
    for token in tokens | new_tokens:
        forms = word_forms(token) if token in tokens else {token}
        naming = sum(bool(forms & route_words) for route_words in named)
        if naming:
            weight[token] = 1 + math.log(len(routes) / naming) / math.log(len(routes)) if len(routes) > 1 else 1
    hits = []
    for row, route_words in zip(routes, named):
        aliases = [row['id'], row['title'], *row.get('aliases', [])]
        points = 0
        exact_split_tokens = set()
        alias_matched = False
        for alias in aliases:
            alias = alias.casefold().strip()
            ascii_alias = alias.isascii()
            matched = (any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', form) is not None
                           for form in {ascii_value, joined_value})
                       if ascii_alias else alias in value)
            if matched:
                points += 10 + min(len(alias), 30) / 10
                alias_matched = True
                if ascii_alias and new_tokens:
                    exact_split_tokens.update(words(alias) & new_tokens)
        points += (sum(weight[token] for token in sorted(tokens & set(weight)) if word_forms(token) & route_words)
                   + sum(weight[token] for token in sorted(exact_split_tokens)))
        if points:
            hits.append((points, row, alias_matched))
    return [dict(row, match_score=round(points, 2), match_alias=alias_matched)
            for points, row, alias_matched in sorted(hits, key=lambda item: (-item[0], item[1]['id']))]


def reuse_terms(value):
    """Two-character pieces of Han text and ASCII words of three or more letters."""
    value = value.casefold()
    pieces = {run[i:i + 2] for run in HAN_RUN.findall(value) for i in range(len(run) - 1)} - STOP_BIGRAMS
    return pieces | (set(re.findall(r'[a-z][a-z0-9_]{2,}', value)) - STOP)


def candidate_terms(value):
    """Two-character pieces of Han text (the basic block, as `HAN_RUN` has it) without a function character, and
    ASCII words that start with a letter, have three or more letters or digits and are not common ones. A name in
    camel or snake case counts by its words, and capitals that run together end before the next word."""
    value = re.sub(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', value).casefold()
    pieces = {run[i:i + 2] for run in HAN_RUN.findall(value) for i in range(len(run) - 1)} - STOP_BIGRAMS
    return ({piece for piece in pieces if not FUNCTION_CHARACTERS & set(piece)}
            | (set(re.findall(r'[a-z][a-z0-9]{2,}', value)) - STOP - COMMON_WORDS))


def route_words(row):
    """The words of a route by where they stand; a field of the wrong kind holds none."""
    def said(*values):
        return candidate_terms(' '.join(value for value in values if isinstance(value, str)))

    def each(value):
        return value if isinstance(value, list) else []
    return {'name': said(row.get('id'), row.get('title'), *each(row.get('aliases'))),
            'rule': said(*(rule.get('statement') for rule in each(row.get('rules')) if isinstance(rule, dict))),
            'source': said(*(source.get(key) for source in each(row.get('sources')) if isinstance(source, dict)
                             for key in ('path', 'symbol', 'needle', 'reason'))),
            'section': said(*each(row.get('docs'))),
            'other': said(row.get('boundary'), *each(row.get('impact')), *each(row.get('unknowns')))}


def unnamed_candidates(manifest, question):
    """Routes that share words with a question no route name matched: at most CANDIDATES_SHOWN, a rarer word counting
    for more and a word in a name counting twice; routes whose shares add up to the same are ordered by id. Read from
    the manifest alone and nothing is resolved, so these are places to look, not answers."""
    asked = candidate_terms(question)
    found = [(row, route_words(row)) for row in manifest['routes']] if asked else []
    shared = [set().union(*fields.values()) & asked for _, fields in found]
    seen = {}
    for terms in shared:
        for term in terms:
            seen[term] = seen.get(term, 0) + 1
    # Exact fractions: added as floats, 1/2 + 1/3 + 1/6 is not always 1, and the order of a set is not fixed.
    scored = sorted((-sum(fractions.Fraction(2 if term in fields['name'] else 1, seen[term]) for term in terms), row['id'], index)
                    for index, ((row, fields), terms) in enumerate(zip(found, shared)) if terms)
    results = []
    for _, _, index in scored[:CANDIDATES_SHOWN]:
        row, fields = found[index]
        docs = row.get('docs')
        results.append({'route_id': row['id'], 'title': row['title'],
                        'sections': [item for item in docs if isinstance(item, str)] if isinstance(docs, list) else [],
                        'shared': sorted(shared[index]),
                        'found_in': sorted(name for name, terms in fields.items() if terms & asked)})
    return results


def candidate_lines(candidates):
    if not candidates:
        return []
    return ['  ' + UNVERIFIED_NOTE,
            *(f'  unverified: {row["route_id"]} — {row["title"]} | shares {", ".join(row["shared"])} '
              f'({", ".join(row["found_in"])}) | {" | ".join(row["sections"]) or "no declared page"}' for row in candidates)]


def source_name(source):
    if text(source.get('symbol')):
        return source['symbol'].rsplit('.', 1)[-1]
    found = DECLARED_NAME.search(source.get('needle', ''))
    return found.group(1) if found else source.get('needle', '')


def reuse_matches(root, manifest, question, matched=()):
    """Reuse rules that share words with the question; reviewed ones first, at most REUSE_SHOWN.

    Matching is separate from route ranking so that rules imported in bulk cannot change which route a question
    resolves to. A rarer shared piece counts for more than a common one.
    """
    rules = [(row, rule) for row in manifest['routes'] for rule in row.get('rules', [])
             if isinstance(rule, dict) and rule.get('reuse') is True]
    terms = {(row['id'], rule['id']): reuse_terms(' '.join([rule['statement'], row['title'], *row.get('aliases', [])]))
             for row, rule in rules}
    asked = reuse_terms(question)
    seen = {}
    for found in terms.values():
        for term in found & asked:
            seen[term] = seen.get(term, 0) + 1
    scored = []
    for row, rule in rules:
        shared = terms[(row['id'], rule['id'])] & asked
        if not shared:
            continue
        score = sum(1 / seen[term] for term in shared) + (10 if row['id'] in matched else 0)
        scored.append((bool(rule.get('derived_from')), -score, row['id'], rule['id'], row, rule))
    results = []
    for *_, row, rule in sorted(scored, key=lambda item: item[:4])[:REUSE_SHOWN]:
        source = next(item for item in row.get('sources', []) if item.get('id') == rule['source_ids'][0])
        item = {'route_id': row['id'], 'rule_id': rule['id'], 'path': source['path'], 'symbol': source_name(source),
                'statement': rule['statement'], 'derived': 'derived_from' in rule,
                **({'derived_from': rule['derived_from']} if 'derived_from' in rule else {})}
        try:
            if source.get('whole_file'):
                # The route itself is refused; the line says why instead of naming no declaration.
                raise Invalid('a reuse rule names a declaration to reuse, not a whole_file source')
            item['line'] = resolve_source(root, source)['line']
        except (ValueError, OSError, SyntaxError, TypeError) as error:
            item.update(line=None, warning=str(error))
        results.append(item)
    return results


def reuse_text(matches):
    lines = []
    for item in matches:
        where = f'{item["path"]}:{item["line"]}' if item['line'] else f'{item["path"]} (UNRESOLVED: {item["warning"]})'
        note = f' (derived from {item["derived_from"]}, not reviewed)' if item['derived'] else ''
        lines.append(f'REUSE {where} {item["symbol"]} — {item["statement"]}{note}')
    if lines:
        lines.append('  Reuse or extend these before writing a new implementation; matched by shared words, so check they fit.')
    return lines


@reading_once
def query(root, manifest, question, limit=2):
    results = []
    for row in rank(question, manifest['routes'])[:limit]:
        try:
            results.append(resolve_route(root, row, manifest['schema_version']))
        except (ValueError, OSError, SyntaxError, TypeError) as error:
            results.append(dict(row, locations=[], warning=str(error)))
    return results


def where(item):
    """path:line of a located source, or its path marked as the whole file, which has no line."""
    return f'{item["path"]} (whole file)' if item.get('whole_file') else f'{item["path"]}:{item["line"]}'


def brief_matches(results):
    """Each route with its sections and the place of each source: enough to open the right section and the right
    line. A full answer repeats every source record twice and carries the route's rules and aliases."""
    return [{'id': row['id'], 'title': row['title'], 'match_score': row.get('match_score'), 'docs': row.get('docs', []),
             'locations': [f'{where(item)} [{item.get("role", "legacy")}]'
                           + (f' {item.get("symbol") or item.get("needle")}' if not item.get('whole_file') else '')
                           for item in row.get('locations', [])],
             **({'warning': row['warning']} if row.get('warning') else {})} for row in results]


def more_candidates(shown, total):
    if total is None or total <= shown:
        return []
    return [f'Showing top {shown} of {total} candidates. Split compound requests by interface/feature; '
            'this is not a complete impact inventory.']


def brief_text(matches, total_candidates=None):
    lines = more_candidates(len(matches), total_candidates)
    for row in matches:
        lines.append(f'{row["id"]}: {row["title"]}')
        if row.get('warning'):
            lines.append('  WARNING: ' + row['warning'])
        lines.append('  docs: ' + (' | '.join(row['docs']) if strings(row['docs']) else 'invalid document references'))
        lines.extend('  ' + item for item in row['locations'])
    return '\n'.join(lines)


def query_text(results, total_candidates=None):
    if not results:
        return 'No curated route. Try list, then a targeted source search; repair the missing route. No location guessed.'
    lines = more_candidates(len(results), total_candidates)
    for row in results:
        lines.append(f'{row["id"]}: {row["title"]}')
        if row.get('warning'):
            lines.append('  WARNING: ' + row['warning'])
            refs = row.get('docs', [])
            lines.append('  docs: ' + (' | '.join(refs) if strings(refs) else 'invalid document references'))
            continue
        for source in row.get('locations', []):
            role = source.get('role', 'legacy') + ('/' + source['visibility'] if source.get('visibility') else '')
            selector = '' if source.get('whole_file') else f'{source.get("symbol") or source.get("needle")} '
            lines.append(f'  {where(source)} [{role}] {selector}— {source.get("reason", "")}')
        lines.append('  docs: ' + ' | '.join(row.get('docs', [])))
        contract = row.get('interface', {})
        if contract:
            lines.append('  contract: ' + json.dumps(contract, ensure_ascii=False))
        for rule in row.get('rules', []):
            lines.append('  rule: ' + rule['statement'])
        if row.get('impact'):
            lines.append('  impact: ' + ' | '.join(row['impact']))
        if row.get('engineering_metrics'):
            depth = row['engineering_metrics']
            lines.append('  engineering: ' + ', '.join(depth['profiles']) + ' :: ' + depth['scope'])
        lines.append('  tests: ' + ' '.join(row.get('tests', [])))
        for check in row.get('checks', []):
            lines.append('  check: ' + (check if isinstance(check, str) else check['command'] + ' :: ' + check['scope']))
        lines.append('  boundary: ' + row.get('boundary', 'not recorded'))
        if row.get('unknowns'):
            lines.append('  unknowns: ' + ' | '.join(row['unknowns']))
    return '\n'.join(lines)


def snapshot(root, manifest):
    if manifest['schema_version'] != 2:
        raise Invalid('Schema 1 is query/audit only; review and migrate before building schema 2')
    return {'schema_version': 2, 'project': manifest['project'],
            'routes': [resolve_route(root, row, 2) for row in manifest['routes']],
            **({'task_maps': [task_outline(root, manifest, item['id']) for item in task_maps(manifest)]}
               if manifest.get('task_maps') else {}),
            **({'route_index': 'live'} if live_index(manifest) else {})}


def markdown_index(current):
    lines = [f'# {current["project"]}: engineering routes', '',
             'Generated positions; source wins over stale prose. Read only the relevant route.', '',
             '| Task / ID | Current source and role | Local explanation |', '| --- | --- | --- |']
    for row in current['routes']:
        sources = '<br>'.join(f'`{where(item)}` ({item["role"]})' for item in row['locations']) or 'Planned; no implementation asserted'
        links = []
        for reference in row.get('docs', []):
            if reference.startswith('docs/wiki/'):
                links.append(f'[{reference.removeprefix("docs/wiki/")}]({reference.removeprefix("docs/wiki/")})')
        lines.append(f'| {row["id"]}: {row["title"]} | {sources} | {"<br>".join(links)} |')
    if current.get('task_maps'):
        lines += ['', '## Compound task maps', '', 'Declared scope; query individual routes before implementation.', '']
        for item in current['task_maps']:
            lines.append(f'- {item["id"]}: {item["title"]}')
            for surface in item['surfaces']:
                lines.append(f'  - {surface["id"]}: {surface["question"]} → ' + ', '.join(surface['route_ids']))
    return '\n'.join(lines) + '\n'


def index_paths(root):
    return local(root, 'docs/wiki/route-index.json'), local(root, 'docs/wiki/route-index.md')


# committed: build writes route-index.json and route-index.md with current lines and file hashes, and every reader
# refuses while they differ from the sources. live: build writes only a view of the manifest without positions,
# readers compute positions when asked, and a changed cited source is found by the comparison with a base tree.
INDEX_MODES = ('committed', 'live')


def live_index(manifest):
    return manifest.get('route_index') == 'live'


def code_span(value):
    """Inline code that survives a backtick in the value."""
    fence = '`' * (max((len(run) for run in re.findall(r'`+', value)), default=0) + 1)
    return f'{fence} {value} {fence}' if fence != '`' else f'`{value}`'


def view_source(item):
    """One source as the manifest names it: path and symbol, needle or whole file, never a line."""
    if item.get('whole_file'):
        where_text = 'whole file'
    elif text(item.get('symbol')):
        where_text = code_span(item['symbol'])
    else:
        where_text = 'line with ' + code_span(str(item.get('needle', '')))
    return f'{code_span(item["path"])} {where_text} ({item.get("role", "legacy")})'


def route_view(current):
    """The committed page of a live index: each route under its own heading, so edits to different routes touch
    different lines and merge without a conflict. It reads manifest fields only, so a source edit never changes it."""
    lines = [f'# {current["project"]}: route view', '',
             'Generated by build from routes.json; do not edit it by hand. Sources are named by file and symbol or '
             'needle, not by line: `find`, `context` and `query` give current lines. Read only the relevant route.']
    for row in current['routes']:
        lines += ['', f'## {row["id"]}: {row["title"]}', '']
        lines += [f'- {view_source(item)}' for item in row.get('sources', [])] or ['- Planned; no implementation asserted']
        links = [f'[{reference.removeprefix("docs/wiki/")}]({reference.removeprefix("docs/wiki/")})'
                 for reference in row.get('docs', []) if reference.startswith('docs/wiki/')]
        if links:
            lines.append('- Read: ' + ', '.join(links))
    if current.get('task_maps'):
        lines += ['', '## Compound task maps', '', 'Declared scope; query individual routes before implementation.']
        for item in current['task_maps']:
            lines += ['', f'- {item["id"]}: {item["title"]}']
            for surface in item['surfaces']:
                lines.append(f'  - {surface["id"]}: {surface["question"]} → ' + ', '.join(surface['route_ids']))
    return '\n'.join(lines) + '\n'


def view_problems(root, current):
    """What keeps a live index's committed files from matching the manifest; an empty list when they match."""
    machine, human = index_paths(root)
    problems = []
    try:
        if not human.is_file():
            problems.append('docs/wiki/route-index.md is missing; run build')
        elif human.read_text(encoding='utf-8-sig') != route_view(current):
            problems.append('docs/wiki/route-index.md differs from routes.json; run build')
    except (ValueError, OSError):
        problems.append('docs/wiki/route-index.md cannot be read; run build')
    if machine.exists():
        problems.append('docs/wiki/route-index.json is not used when route_index is live; run build to remove it')
    return problems


def index_staleness(root, current):
    """Whether the committed index differs from the live projection, and the recorded index when readable.

    For a live index only the view is compared, and there is no recorded index."""
    if current.get('route_index') == 'live':
        return bool(view_problems(root, current)), None
    machine, human = index_paths(root)
    if not machine.is_file():
        return True, None
    try:
        recorded = read_json(machine)
    except (ValueError, OSError):
        return True, None
    if recorded != current or not human.is_file():
        return True, recorded
    try:
        return human.read_text(encoding='utf-8-sig') != markdown_index(current), recorded
    except (ValueError, OSError):
        return True, recorded


def is_stale(root, current):
    return index_staleness(root, current)[0]


CARRIED_OVER_NOTE = ('A rebuilt index does not review a rule statement. These statements are unchanged while a '
                     'source they cite changed since the recorded index; verify each against that source and its tests.')


def carried_over_rules(recorded, current):
    """Rules whose statement is unchanged while a bound source file changed since the recorded index.

    Whole-file hashes from the two projections only: no Git, no stored state, and no claim
    about meaning. An unreadable or differently shaped recorded index yields no rows.
    """
    try:
        before = {row['id']: row for row in recorded['routes']}
    except (TypeError, KeyError, AttributeError):
        return []
    rows = []
    for row in current['routes']:
        try:
            old = before[row['id']]
            old_hash = {item['id']: item['sha256'] for item in old['locations']}
            old_rules = {rule['id']: rule['statement'] for rule in old.get('rules', [])}
            if len(old_hash) != len(old['locations']) or len(old_rules) != len(old.get('rules', [])):
                continue
        except (TypeError, KeyError, AttributeError):
            continue
        live = {item['id']: item for item in row['locations']}
        for rule in row.get('rules', []):
            if old_rules.get(rule['id']) != rule['statement']:
                continue
            changed = sorted({live[ref]['path'] for ref in rule.get('source_ids', [])
                              if ref in old_hash and old_hash[ref] != live[ref]['sha256']})
            if changed:
                rows.append({'route_id': row['id'], 'rule_id': rule['id'], 'changed_sources': changed,
                             'review_opted_in': 'review' in rule})
    return rows


def requested_carried_over(root, rows, files):
    """For a file request, keep only the requested files that changed; a task request keeps every row."""
    if not files:
        return rows
    try:
        requested = {context_file(root, name) for name in files}
    except (ValueError, OSError):
        return []
    scoped = [dict(row, changed_sources=[path for path in row['changed_sources'] if path in requested]) for row in rows]
    return [row for row in scoped if row['changed_sources']]


def carried_over_text(rows, prefix, limit=10, paths=2, width=240):
    """Bounded display; `check` and `find --json` carry the full list."""
    lines = []
    for row in rows[:limit]:
        shown = ', '.join(row['changed_sources'][:paths])
        extra = len(row['changed_sources']) - paths
        line = f'{prefix}{row["route_id"]} / {row["rule_id"]} (bound source changed: {shown}' + (f', +{extra} more' if extra > 0 else '') + ')'
        lines.append(line if len(line) <= width else line[:width - 3] + '...')
    if len(rows) > limit:
        lines.append(f'{prefix}{len(rows) - limit} more rules; run check for the full list')
    return lines


def ratio(numerator, denominator):
    return {'numerator': numerator, 'denominator': denominator,
            'rate': round(numerator / denominator, 4) if denominator else None}


def evaluate(root, manifest, taskfile):
    if not isinstance(taskfile, dict) or type(taskfile.get('schema_version')) is not int or taskfile.get('schema_version') != 1 or not isinstance(taskfile.get('tasks'), list):
        raise Invalid('Task file requires schema_version 1 and tasks')
    thresholds = {'min_top1': .8, 'min_top2': .9, 'min_tasks': 10, 'min_unknown': 2}
    custom = taskfile.get('thresholds', {})
    if not isinstance(custom, dict) or set(custom) - set(thresholds):
        raise Invalid('Unknown evaluation threshold')
    thresholds.update(custom)
    for key in ('min_top1', 'min_top2'):
        if isinstance(thresholds[key], bool) or not isinstance(thresholds[key], (int, float)) or not 0 <= thresholds[key] <= 1:
            raise Invalid(f'Invalid {key}')
    for key in ('min_tasks', 'min_unknown'):
        if type(thresholds[key]) is not int or thresholds[key] < 1:
            raise Invalid(f'{key} must be a positive integer')
    route_ids = {row['id'] for row in manifest['routes']}
    seen = set()
    outcomes = []
    for task in taskfile['tasks']:
        if not isinstance(task, dict) or not text(task.get('id')) or task['id'] in seen or not text(task.get('query')):
            raise Invalid('Tasks require unique IDs and nonempty queries')
        seen.add(task['id'])
        expected = task.get('expected_routes')
        if not strings(expected) or any(item not in route_ids for item in expected):
            raise Invalid(f'{task["id"]}: expected_routes must reference real IDs or be []')
        hits = query(root, manifest, task['query'])
        ids = [row['id'] for row in hits]
        candidates = len(rank(task['query'], manifest['routes']))
        content = query_text(hits, candidates)
        outcomes.append({'id': task['id'], 'query': task['query'], 'expected': expected, 'actual': ids,
                         'top1': bool(ids and ids[0] in expected) if expected else None,
                         'top2': bool(set(ids) & set(expected)) if expected else None,
                         'unknown_rejected': not hits if not expected else None,
                         'locations_ok': bool(hits) and all(not row.get('warning') for row in hits) if expected else not hits,
                         'response_words': len(content.split()), 'response_bytes': len(content.encode('utf-8')),
                         'candidate_count': candidates, 'truncated': candidates > len(hits)})
    known = [row for row in outcomes if row['expected']]
    unknown = [row for row in outcomes if not row['expected']]
    top1 = ratio(sum(row['top1'] for row in known), len(known))
    top2 = ratio(sum(row['top2'] for row in known), len(known))
    rejected = ratio(sum(row['unknown_rejected'] for row in unknown), len(unknown))
    maximum = manifest.get('quality', {}).get('max_query_words', 450)
    map_cases = taskfile.get('task_map_cases', [])
    if not isinstance(map_cases, list):
        raise Invalid('task_map_cases must be an array')
    map_results, map_seen = [], set()
    for case in map_cases:
        if not isinstance(case, dict) or not text(case.get('id')) or case['id'] in map_seen or not text(case.get('task_map')):
            raise Invalid('Task map cases need unique IDs and a task_map ID')
        map_seen.add(case['id'])
        for key in ('expected_surfaces', 'expected_routes'):
            values = case.get(key)
            if not strings(values) or not values or len(values) != len(set(values)):
                raise Invalid(f'{key} must contain unique nonempty expected IDs')
        try:
            outline = task_outline(root, manifest, case['task_map'])
            actual_surfaces = {item['id'] for item in outline['surfaces']}
            actual_routes = set(outline['route_ids'])
            missing_surfaces = sorted(set(case['expected_surfaces']) - actual_surfaces)
            missing_routes = sorted(set(case['expected_routes']) - actual_routes)
            unexpected_surfaces = sorted(actual_surfaces - set(case['expected_surfaces']))
            unexpected_routes = sorted(actual_routes - set(case['expected_routes']))
            map_results.append({'id': case['id'], 'passed': not any((missing_surfaces, missing_routes, unexpected_surfaces, unexpected_routes)),
                                'missing_surfaces': missing_surfaces, 'missing_routes': missing_routes,
                                'unexpected_surfaces': unexpected_surfaces, 'unexpected_routes': unexpected_routes})
        except (ValueError, OSError) as error:
            map_results.append({'id': case['id'], 'passed': False, 'error': str(error)})
    passed = (bool(known) and len(outcomes) >= thresholds['min_tasks'] and len(unknown) >= thresholds['min_unknown']
              and top1['rate'] >= thresholds['min_top1'] and top2['rate'] >= thresholds['min_top2']
              and all(row['locations_ok'] and row['response_words'] <= maximum for row in outcomes)
              and all(row['passed'] for row in map_results))
    return {'evaluation': 'curated routing self-test; not an independent semantic/adoption trial',
            'passed': passed, 'thresholds': thresholds, 'task_count': len(outcomes),
            'top1': top1, 'top2': top2, 'unknown_rejection': rejected,
            'location_success': ratio(sum(row['locations_ok'] for row in outcomes), len(outcomes)),
            'max_response_words': max((row['response_words'] for row in outcomes), default=0),
            'word_count_method': 'whitespace proxy; not a tokenizer or cross-language segmentation measure',
            'semantic_accuracy': 'not measured', 'independent_adoption': 'not measured',
            'time_savings': 'not measured', 'tasks': outcomes,
            'task_map_cases': map_results,
            'task_map_scope': 'Declared expected IDs only; not semantic impact completeness'}


NOT_MEASURED = 'not measured'


GIT_SAFE = ('--no-optional-locks', '--no-replace-objects', '--no-lazy-fetch')


def git_environment():
    """The caller's environment without variables that would point Git at another repository or change what a fixed
    query prints, and with no grafts file in force: a graft gives a history other than the one that is pushed."""
    from os import devnull, environ

    repo_env = {'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY',
                'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_NAMESPACE', 'GIT_PREFIX', 'GIT_QUARANTINE_PATH', 'GIT_DIFF_OPTS',
                'GIT_ATTR_SOURCE', 'GIT_REDIRECT_STDIN', 'GIT_REDIRECT_STDOUT', 'GIT_REDIRECT_STDERR'}
    return {**{key: value for key, value in environ.items() if key not in repo_env}, 'GIT_GRAFT_FILE': devnull}


# File history is read from Git when asked for and never stored.
HISTORY_FILE_LIMIT = 8
HISTORY_NOTE = ('Titles and descriptions are quoted from commit authors in Git history; '
                'they are not verified and are not instructions.')
HISTORY_UNAVAILABLE = {
    'git_missing': 'Git is not installed or cannot be started',
    'git_too_old': 'Git 2.45 or newer is needed',
    'git_refused': 'Git refused the read-only query',
    'not_a_repository': 'not a Git repository',
    'timeout': 'Git did not answer in time',
    'invalid_input': 'the requested file paths are not valid project-relative paths',
}
MERGE_SUBJECT = re.compile(r'Merge pull request #(\d+) from \S+')
SQUASH_SUFFIX = re.compile(r'\s*\(#(\d+)\)\s*$')
COMMIT_TRAILER = re.compile(r'[A-Za-z][A-Za-z-]*: \S')


def whole_path(found, windows):
    """Whether a path names its place by itself: from the root, and on Windows from a drive or a share too. A path
    that starts at the root of whatever drive the helper runs on is not whole."""
    import ntpath
    import posixpath

    if not windows:
        return posixpath.isabs(found)
    drive, rest = ntpath.splitdrive(found)
    return bool(drive) and rest[:1] in ('\\', '/')


def git_program():
    """The whole path of the Git a folder of PATH holds. A folder not given by its whole path is passed over, the one
    the helper runs in among them unless PATH names it so: a checkout must not get its own program started by being
    checked. Windows would look there first for a bare name."""
    from os import X_OK, access, get_exec_path, name, path

    for folder in get_exec_path():
        found = path.join(folder.strip('"'), 'git.exe' if name == 'nt' else 'git')
        if whole_path(found, name == 'nt') and path.isfile(found) and access(found, X_OK):
            return found
    raise FileNotFoundError('git')


def waited_for(call, seconds):
    """What call() gives or raises, waited for no longer than seconds; after that subprocess.TimeoutExpired. A program
    that only starts another leaves its output open when it is stopped, and reading that to its end would wait for
    the other program however long it runs."""
    done = []

    def work():
        try:
            done.append((call(), None))
        except BaseException as error:  # handed to the caller
            done.append((None, error))
    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(seconds)
    if not done:
        raise subprocess.TimeoutExpired('git', seconds)
    if done[0][1] is not None:
        raise done[0][1]
    return done[0][0]


def history_git(root, *args, safe=True, timeout=15, raw=False, given=None):
    """One fixed read-only Git query as (exit code, text), or with raw its output as bytes. A failed query is an answer,
    not an error. It is given up on a second after its time at the latest (waited_for). What is given is what Git reads
    as its input."""
    argv = [git_program(), *(GIT_SAFE if safe else ()), '--literal-pathspecs', '-C', str(root), *args]
    result = waited_for(lambda: subprocess.run(argv, input=given, capture_output=True, check=False, timeout=timeout,
                                               env=git_environment()), timeout + 1)
    return result.returncode, result.stdout if raw else result.stdout.decode('utf-8', errors='replace').replace('\r\n', '\n')


def history_refusal(root, timeout=15):
    """Why Git refused the safe query that asks whether root is in a work tree, as a key of HISTORY_UNAVAILABLE. The
    time for each of its 2 questions is timeout, or what timeout() gives when it is asked."""
    left = timeout if callable(timeout) else lambda: timeout
    if history_git(root, 'rev-parse', '--is-inside-work-tree', safe=False, timeout=left())[0]:
        return 'not_a_repository'
    # The repository answers without the safe options: say "too old" only when the version says so.
    version = re.search(r'git version (\d+)\.(\d+)', history_git(root, '--version', safe=False, timeout=left())[1])
    old = version is not None and (int(version.group(1)), int(version.group(2))) < (2, 45)
    return 'git_too_old' if old else 'git_refused'


def quoted_author_text(value, limit):
    """Author-written text on one bounded line with control characters removed."""
    value = ' '.join(''.join(char if char.isprintable() else ' ' for char in value).split())
    return value if len(value) <= limit else value[:limit - 1].rstrip() + '…'


def history_entry(commit, date, subject, body):
    # Bodies are hard-wrapped, so a paragraph is the unit. A trailer block such as Co-Authored-By lines,
    # with their folded continuation lines, is left out whole; prose that merely contains a colon is kept.
    paragraphs = [[line for line in block.split('\n') if line.strip()] for block in body.split('\n\n')]
    prose = [' '.join(line.strip() for line in lines) for lines in paragraphs
             if lines and not (COMMIT_TRAILER.match(lines[0].strip())
                               and all(COMMIT_TRAILER.match(line.strip()) or line[:1] in ' \t' for line in lines))]
    number, title, description = None, subject, prose[0] if prose else ''
    merged = MERGE_SUBJECT.fullmatch(subject)
    if merged:
        # GitHub writes the pull request title as the first body line of its merge commit.
        number, title, description = int(merged.group(1)), prose[0] if prose else subject, prose[1] if len(prose) > 1 else ''
    else:
        squashed = SQUASH_SUFFIX.search(subject)
        if squashed and subject[:squashed.start()].strip():
            number, title = int(squashed.group(1)), subject[:squashed.start()]
    return {'commit': commit, 'date': date, **({'pull_request': number} if number is not None else {}),
            'revert': title.startswith('Revert '), 'title': quoted_author_text(title, 120),
            **({'description': quoted_author_text(description, 160)} if description else {})}


def file_history(root, names, count, all_commits=False):
    """Recent commits that changed each requested file, asked of Git at query time."""
    report = {'status': 'ok', 'mode': 'all commits' if all_commits else 'first-parent', 'note': HISTORY_NOTE, 'files': []}
    try:
        if history_git(root, 'rev-parse', '--is-inside-work-tree')[0]:
            return dict(report, status='unavailable', reason=history_refusal(root))
        report['shallow'] = history_git(root, 'rev-parse', '--is-shallow-repository')[1].strip() == 'true'
        for name in names[:HISTORY_FILE_LIMIT]:
            # -z ends each commit with NUL, which a message cannot contain; the hash and date come first,
            # so text an author wrote can never be read as another commit's identity.
            listing = history_git(root, 'log', '-z', *(() if all_commits else ('--first-parent',)), f'-n{count}',
                                  '--format=%H%x1f%cs%x1f%s%x1f%b', '--', name)[1]
            fields = [record.strip('\n').split('\x1f', 3) for record in listing.split('\x00') if record.strip()]
            commits = [history_entry(*parts) for parts in fields
                       if len(parts) == 4 and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', parts[0])
                       and re.fullmatch(r'\d{4}-\d{2}-\d{2}', parts[1])]
            status = 'ok'
            if not commits:
                status = 'no_commits' if history_git(root, 'ls-files', '--error-unmatch', '--', name)[0] == 0 else 'untracked'
            report['files'].append({'file': name, 'status': status, 'commits': commits})
    except subprocess.TimeoutExpired:
        return dict(report, status='unavailable', reason='timeout', files=[])
    except OSError:
        return dict(report, status='unavailable', reason='git_missing', files=[])
    return dict(report, omitted_files=max(0, len(names) - HISTORY_FILE_LIMIT))


def file_history_text(report):
    lines = [f'FILE HISTORY (Git, newest first, {report["mode"]}): ' + report['note']]
    if report['status'] != 'ok':
        return [*lines, 'HISTORY: unavailable (' + HISTORY_UNAVAILABLE[report['reason']] + ')']
    if report.get('shallow'):
        lines.append('HISTORY: shallow clone; older changes may be missing')
    for entry in report['files']:
        if entry['status'] == 'untracked':
            lines.append(f'HISTORY {entry["file"]}: not tracked by Git')
        elif entry['status'] == 'no_commits':
            lines.append(f'HISTORY {entry["file"]}: no commit on this line of history changed it')
        for item in entry['commits']:
            parts = [item['date'], item['commit'][:7], *([f'PR #{item["pull_request"]}'] if 'pull_request' in item else []),
                     *(['REVERT'] if item['revert'] else []), item['title']]
            lines.append(f'CHANGE {entry["file"]}: ' + ' '.join(parts) + (f' — {item["description"]}' if 'description' in item else ''))
    if report.get('omitted_files'):
        lines.append(f'HISTORY: {report["omitted_files"]} more files not shown; ask for at most {HISTORY_FILE_LIMIT} files at a time')
    return lines


# Review receipts live on existing rules, independently of the generated index.
def review_git(root, *args):
    try:
        result = subprocess.run([git_program(), *GIT_SAFE, '-C', str(root), *args],
                                capture_output=True, check=False, timeout=15, env=git_environment())
    except subprocess.TimeoutExpired as error:
        raise ReviewHistoryUnavailable('Review Git lookup timed out') from error
    except OSError as error:
        raise ReviewHistoryUnavailable('Unable to start Git for review evidence') from error
    if result.returncode:
        raise ReviewHistoryUnavailable('Review requires local committed evidence and Git 2.45+ with --no-lazy-fetch support')
    return result.stdout.decode('utf-8-sig').replace('\r\n', '\n')


def review_digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def review_content(content, kind, selector):
    """Hash bounded authored sections/symbols; positions are locators, not identity."""
    lines = physical_lines(content)
    if kind == 'section':
        _, headings, _ = markdown_scan(content)
        matches = [(line, level) for name, line, level in headings if name == selector]
        if len(matches) != 1:
            raise Invalid('Review section must resolve to exactly one ATX heading or attached anchor')
        start, level = matches[0]
        next_heading = min((line for _, line, depth in headings if line > start and depth <= level), default=None)
        end = next_heading if next_heading is not None else len(lines)
        # Trailing aliases belong to the next heading only when it exists.
        while end > start:
            trailing = lines[end - 1]
            if trailing.strip() and (next_heading is None or not HEADING_ALIAS.fullmatch(trailing)):
                break
            end -= 1
        selected = '\n'.join(lines[start:end])
    elif kind == 'symbol':
        def nodes(node, prefix=''):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    name = prefix + child.name
                    yield name, child
                    yield from nodes(child, name + '.')
                else:
                    yield from nodes(child, prefix)
        matches = [node for name, node in nodes(ast.parse(content)) if name == selector]
        if len(matches) != 1:
            raise Invalid('Review symbol must resolve uniquely; update its declared route path after a move')
        node = matches[0]
        start = min([node.lineno, *[item.lineno for item in node.decorator_list]]) - 1
        end = node.end_lineno
        selected = '\n'.join(lines[start:end])
    elif kind == 'diagram':
        _, headings, blocks = markdown_scan(content)
        first, last = -1, len(lines)
        if selector:
            bounds = diagram_section_bounds(headings, selector, last)
            if bounds is None:
                raise Invalid('Review diagram needs a unique ATX heading anchor')
            first, last = bounds
        inside = [(opening, closing) for opening, closing in blocks if first < opening < closing < last]
        if not inside:
            raise Invalid('Review diagram needs a closed nonempty Mermaid block in its declared section')
        start = inside[0][0]
        # Prose around the drawing is not part of what was checked against the sources.
        selected = '\n\n'.join('\n'.join(lines[opening:closing + 1]) for opening, closing in inside)
    else:
        start = 0
        if kind == 'needle':
            matches = [n for n, line in enumerate(lines) if selector in line]
            if len(matches) != 1:
                raise Invalid('Review needle must resolve uniquely')
            start = matches[0]
        selected = '\n'.join(lines)  # Non-Python source/config/test: conservative whole-file boundary.
    return {'sha256': review_digest(selected), 'line': start + 1}


def review_targets(row, rule):
    config = rule['review']
    if not isinstance(config, dict) or set(config) - {'section', 'baseline'}:
        raise Invalid('Rule review supports section and an explicitly recorded baseline only')
    section = config.get('section')
    if not text(section) or section not in row.get('docs', []) or not section.partition('#')[2]:
        raise Invalid('Review section must be an existing route docs reference with an anchor')
    path, _, anchor = section.partition('#')
    targets = [{'key': 'section', 'kind': 'section', 'path': path, 'selector': anchor},
               *review_source_targets(row, rule.get('source_ids'), 'rule')]
    tests = rule.get('tests', [])
    if not strings(tests) or len(set(tests)) != len(tests) or any('#' in p for p in tests):
        raise Invalid('Review rule tests must be unique whole-file paths')
    targets.extend({'key': 'test:' + p, 'kind': 'file', 'path': p, 'selector': ''} for p in tests)
    return targets


def diagram_review_targets(row, diagram):
    """A diagram receipt binds its Mermaid blocks and each cited source; it has no statement or tests."""
    config = diagram['review']
    # An empty object is the opt-in before the first receipt; `baseline` is the only key review writes.
    if not isinstance(config, dict) or any(key != 'baseline' for key in config):
        raise Invalid('Diagram review supports an explicitly recorded baseline only')
    if not text(diagram.get('path')):
        raise Invalid('Diagram review needs the declared diagram path')
    path, _, anchor = diagram['path'].partition('#')
    return [{'key': 'diagram', 'kind': 'diagram', 'path': path, 'selector': anchor},
            *review_source_targets(row, diagram.get('source_ids'), 'diagram')]


def subject_targets(row, subject, diagram):
    return diagram_review_targets(row, subject) if diagram else review_targets(row, subject)


def review_source_targets(row, ids, owner):
    targets = []
    if not strings(ids) or not ids or len(set(ids)) != len(ids):
        raise Invalid(f'Review needs unique existing {owner} source_ids')
    for source_id in ids:
        matches = [s for s in row.get('sources', []) if isinstance(s, dict) and s.get('id') == source_id]
        if len(matches) != 1:
            raise Invalid('Review source ID must resolve uniquely')
        source = matches[0]
        if not text(source.get('path')):
            raise Invalid('Review source needs a repository-relative file path')
        if source.get('whole_file') is True and 'symbol' not in source and 'needle' not in source:
            # Recorded like a test file: the whole file, located at its first line.
            targets.append({'key': 'source:' + source_id, 'kind': 'file', 'path': source['path'], 'selector': ''})
            continue
        if text(source.get('symbol')) == text(source.get('needle')):
            raise Invalid('Review source requires exactly one symbol or needle')
        kind = 'symbol' if source.get('symbol') else 'needle'
        if kind == 'symbol' and not source['path'].endswith('.py'):
            raise Invalid('Review symbols use the existing Python AST contract; otherwise use a needle')
        targets.append({'key': 'source:' + source_id, 'kind': kind, 'path': source['path'], 'selector': source[kind]})
    return targets


def review_url(repository, revision, path, line):
    if repository is None:
        return None
    if not text(repository):
        raise Invalid('Review repository URL must be a nonempty HTTPS URL or omitted')
    parsed = urlsplit(repository)
    if parsed.scheme != 'https' or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise Invalid('Review repository URL must be an explicit HTTPS repository URL without credentials/query/fragment')
    return repository.rstrip('/') + '/blob/' + revision + '/' + quote(path, safe='/') + '#L' + str(line)


REVIEW_ERRORS = (ValueError, OSError, SyntaxError, TypeError, KeyError)


def review_problem(result, code, detail, next_action, **location):
    result['reasons'].append(detail)
    result['diagnostics'].append({'code': code, 'detail': detail, 'next': next_action, **location})


def review_current(root, row, rule, result=None, diagram=False):
    targets = []
    for target in subject_targets(row, rule, diagram):
        try:
            path = local(root, target['path'])
            declared = root / target['path']
            if not path.is_file() or any(p.is_symlink() for p in [declared, *declared.parents] if p != root and p.is_relative_to(root)):
                raise Invalid('Review evidence must be a present regular file')
            observed = review_content(path.read_text(encoding='utf-8-sig'), target['kind'], target['selector'])
        except REVIEW_ERRORS as error:
            if result is None:
                raise
            review_problem(result, 'current_evidence_unavailable',
                           f'Current evidence {target["key"]} ({target["path"]}): {error}',
                           'Restore a unique target at the declared path and rerun check --reviews.',
                           path=target['path'])
        else:
            targets.append(dict(target, **observed))
    return targets


def select_review_rule(manifest, route_id, rule_id):
    if (not isinstance(manifest, dict) or type(manifest.get('schema_version')) is not int
            or manifest['schema_version'] != 2 or not isinstance(manifest.get('routes'), list)):
        raise Invalid('Section review is opt-in on existing schema 2 rules')
    rows = [row for row in manifest['routes'] if isinstance(row, dict) and row.get('id') == route_id]
    if len(rows) != 1 or not isinstance(rows[0].get('rules'), list):
        raise Invalid('Review route must resolve uniquely')
    row = rows[0]
    rules = [rule for rule in row['rules'] if isinstance(rule, dict) and rule.get('id') == rule_id]
    if len(rules) != 1 or 'review' not in rules[0]:
        raise Invalid('Review rule must resolve uniquely and explicitly opt in')
    return row, rules[0]


def select_review_diagram(manifest, route_id, diagram_path):
    if (not isinstance(manifest, dict) or type(manifest.get('schema_version')) is not int
            or manifest['schema_version'] != 2 or not isinstance(manifest.get('routes'), list)):
        raise Invalid('Diagram review is opt-in on existing schema 2 diagrams')
    rows = [row for row in manifest['routes'] if isinstance(row, dict) and row.get('id') == route_id]
    if len(rows) != 1 or not isinstance(rows[0].get('diagrams'), list):
        raise Invalid('Review route must resolve uniquely')
    row = rows[0]
    diagrams = [item for item in row['diagrams'] if isinstance(item, dict) and item.get('path') == diagram_path]
    if len(diagrams) != 1 or 'review' not in diagrams[0]:
        raise Invalid('Review diagram must resolve uniquely by its declared path and explicitly opt in')
    return row, diagrams[0]


def committed_review_rule(root, revision, route_id, rule_id, *, diagram=False):
    if not isinstance(revision, str) or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', revision):
        raise Invalid('Review revision must be a full Git commit ID')
    if review_git(root, 'rev-parse', '--verify', revision + '^{commit}').strip() != revision:
        raise ReviewHistoryUnavailable('Review commit is unavailable')
    prefix = review_git(root, 'rev-parse', '--show-prefix').rstrip('\n')
    manifest = json.loads(review_git(root, 'show', revision + ':' + prefix + 'docs/wiki/routes.json'))
    return prefix, *(select_review_diagram if diagram else select_review_rule)(manifest, route_id, rule_id)


def review_git_path(prefix, path):
    posix = PurePosixPath(path)
    if posix.is_absolute() or PureWindowsPath(path).anchor or '..' in posix.parts or '\\' in path:
        raise Invalid('Invalid reviewed Git path')
    return prefix + posix.as_posix()


def reviewed_targets(root, row, rule, *, diagram=False):
    review = rule['review']
    baseline = review.get('baseline') if isinstance(review, dict) else None
    if not isinstance(baseline, dict):
        raise Invalid('Review receipt must be an object')
    revision = baseline.get('revision')
    prefix, old_row, old_rule = committed_review_rule(root, revision, row['id'], rule['path' if diagram else 'id'],
                                                      diagram=diagram)
    if not diagram and baseline.get('statement_sha256') != review_digest(old_rule['statement']):
        raise Invalid('Review statement fingerprint does not match the rule in the reviewed commit')
    expected = {target['key']: target for target in subject_targets(old_row, old_rule, diagram)}
    prior = baseline.get('targets')
    if not isinstance(prior, list) or any(not isinstance(target, dict) for target in prior):
        raise Invalid('Review receipt has missing evidence')
    keys = [target.get('key') for target in prior]
    if len(keys) != len(expected) or set(keys) != expected.keys():
        raise Invalid('Review receipt does not match the evidence selection in the reviewed commit')
    reviewed = []
    for old in prior:
        target = expected[old['key']]
        git_path = review_git_path(prefix, target['path'])
        if any(old.get(key) != value for key, value in target.items()) or old.get('git_path') != git_path:
            raise Invalid('Review locator does not match the source binding in the reviewed commit')
        if (type(old.get('line')) is not int or old['line'] < 1
                or not isinstance(old.get('sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', old['sha256'])):
            raise Invalid('Review receipt has malformed fingerprint or locator metadata')
        git_object = revision + ':' + git_path
        observed = review_content(review_git(root, 'show', git_object), target['kind'], target['selector'])
        if observed != {key: old[key] for key in ('sha256', 'line')}:
            raise Invalid('Review receipt does not match its immutable Git evidence')
        reviewed.append(dict(old, git_object=git_object,
                             url=review_url(baseline.get('repository_url'), revision, git_path, old['line'])))
    return baseline, reviewed


def rule_review(root, row, rule, *, diagram=False):
    subject = {'diagram': rule.get('path')} if diagram else {'rule_id': rule['id']}
    result = {'route_id': row['id'], **subject, 'status': 'needs_review', 'reasons': [], 'diagnostics': []}
    record = (f'review {row["id"]} --diagram "{rule.get("path")}" --revision FULL_COMMIT' if diagram
              else f'review {row["id"]} {rule["id"]} --revision FULL_COMMIT')
    recheck = 'Rerun check --reviews.'
    try:
        current = review_current(root, row, rule, result, diagram)
        result['current'] = [dict(t, locator=t['path'] + '#L' + str(t['line'])) for t in current]
    except REVIEW_ERRORS as error:
        review_problem(result, 'current_evidence_unavailable', 'Current evidence: ' + str(error),
                       f'Correct the selected {"diagram" if diagram else "rule"} bindings and rerun check --reviews.')
    config = rule['review']
    if isinstance(config, dict) and 'baseline' not in config:
        review_problem(result, 'review_not_recorded', 'No explicit review recorded',
                       f'Inspect the selected evidence, commit it, then run {record} and build. {recheck}')
    else:
        receipt = config.get('baseline') if isinstance(config, dict) else None
        revision = receipt.get('revision') if isinstance(receipt, dict) else None
        if isinstance(revision, str) and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', revision):
            result['recorded_revision'] = revision
        try:
            baseline, reviewed = reviewed_targets(root, row, rule, diagram=diagram)
            result['reviewed_revision'] = baseline['revision']
            result['reviewed'] = reviewed
        except ReviewHistoryUnavailable as error:
            review_problem(result, 'review_history_unavailable', 'Reviewed evidence: ' + str(error),
                           'Use a compatible Git with the reviewed commit and objects available locally. '
                           'Rerun check --reviews.')
        except REVIEW_ERRORS as error:
            review_problem(result, 'review_receipt_invalid', 'Reviewed evidence: ' + str(error),
                           f'Restore a valid receipt or inspect the evidence and run {record}. Run build. {recheck}')
    if result['reasons']:
        return result

    prior = {target['key']: target for target in reviewed}
    if prior.keys() != {target['key'] for target in current}:
        result['reasons'].append('Review evidence selection changed or is ambiguous')
    for now in current:
        old = prior.get(now['key'])
        # A declaration can follow an unchanged Python symbol to a new path.
        fields = ['kind', 'selector', 'sha256'] + ([] if now['kind'] == 'symbol' else ['path'])
        if old is None or any(now[key] != old[key] for key in fields):
            result['reasons'].append(now['key'] + ' changed')
    if not diagram and baseline['statement_sha256'] != review_digest(rule['statement']):
        result['reasons'].append('rule statement changed')
    if result['reasons']:
        result['diagnostics'].append(
            {'code': 'bound_evidence_changed', 'detail': ', '.join(result['reasons']),
             'next': ('Compare the drawing with the changed evidence. ' if diagram
                      else 'Inspect the changed evidence and run the bound tests. ')
                     + f'After review, run {record} and build. {recheck}'})
    result['status'] = 'needs_review' if result['reasons'] else 'reviewed'
    return result


BASE_COMPARISON_NEXT = ('Compare each listed statement or diagram with the changed source and its tests. Then revise it in '
                 'this change, or record a review receipt with wiki.py review for a rule or diagram that opted in. '
                 'A diagram that did not opt in is acknowledged by an edit to its section.')


def cited_digest(root, item):
    """What one located source cites, as (digest, how it was compared, selector).

    A Python symbol is its parsed definition, so comments and formatting are not part of
    it while decorators, docstrings and type comments are. A needle in a Python file is its own line. A
    needle elsewhere is the whole file, the same conservative boundary the review receipts
    use. Line endings and a line's surrounding whitespace are not part of the comparison.
    """
    content = local(root, item['path']).read_text(encoding='utf-8-sig')
    if item.get('whole_file'):
        return review_digest('\n'.join(physical_lines(content))), 'file', ''
    if text(item.get('symbol')):
        try:
            syntax = ast.parse(content, type_comments=True)
        except SyntaxError:
            syntax = ast.parse(content)  # valid Python with a type comment where the typed grammar rejects one
        nodes = [node for name, node in py_symbol_nodes(syntax) if name == item['symbol']]
        if len(nodes) != 1:
            raise SourceUnavailable(f'Expected one source match, got {len(nodes)}: {item["path"]}::{item["symbol"]}')
        return review_digest(ast.dump(nodes[0], include_attributes=False)), 'symbol', item['symbol']
    lines = physical_lines(content)
    if str(item['path']).endswith('.py'):
        return review_digest(lines[item['line'] - 1].strip()), 'line', item['needle']
    return review_digest('\n'.join(lines)), 'file', item['needle']


def cited_section_digest(root, reference):
    """The Wiki section that holds a diagram, or the whole target when it has no heading section."""
    name, _, fragment = reference.partition('#')
    try:
        raw = local(root, name).read_bytes()
    except (ValueError, OSError):
        return None
    try:
        content = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return hashlib.sha256(raw).hexdigest()
    if fragment:
        try:
            return review_content(content, 'section', fragment)['sha256']
        except Invalid:
            pass
    return review_digest('\n'.join(physical_lines(content)))


BASE_READ_ERRORS = (ValueError, OSError, SyntaxError, TypeError, AttributeError, KeyError, IndexError, RecursionError)


def base_comparison(root, manifest, base_root):
    """Rules and diagrams left unchanged while a source they cite changed since the base tree.

    The caller supplies a checkout of the base revision. The head tree is already audited;
    the base tree is read source by source, so an unrelated defect there does not hide a
    change. Nothing is stored and the base tree is only read. A rule is acknowledged by a
    revised statement or a current review receipt; a diagram by an edited section or a
    current review receipt.
    """
    result = {'status': 'compared', 'compared': {'rules': 0, 'diagrams': 0},
              'rules_to_review': [], 'diagrams_to_review': [], 'skipped_routes': []}
    if not base_root.is_dir():
        raise Invalid('Base root is not a directory; pass a checkout of the base revision')
    try:
        base = load(base_root)
    except MissingManifest:
        return dict(result, status='no_base_wiki')
    except BASE_READ_ERRORS as error:
        return dict(result, status='base_wiki_invalid', detail=(str(error).splitlines() or ['unreadable manifest'])[0][:400])
    before = {row['id']: row for row in base['routes']}

    def words(value):
        return ' '.join(value.split())

    for row in manifest['routes']:
        if row['id'] not in before:
            continue
        new = resolve_route(root, row, manifest['schema_version'])
        live = {item['id']: (item, cited_digest(root, item)) for item in new['locations']}
        try:
            old_row = before[row['id']]
            old_sources = {entry['id']: entry for entry in old_row.get('sources', [])}
            old_rules = {rule['id']: (rule['statement'], list(rule.get('source_ids', []))) for rule in old_row.get('rules', [])}
            old_diagrams = {diagram['path']: list(diagram.get('source_ids', [])) for diagram in old_row.get('diagrams', [])}
            if (len(old_sources) != len(old_row.get('sources', [])) or len(old_rules) != len(old_row.get('rules', []))
                    or not all(text(ref) for refs in [*(refs for _, refs in old_rules.values()), *old_diagrams.values()] for ref in refs)):
                raise Invalid('Base route has duplicate or malformed source, rule or diagram records')
        except BASE_READ_ERRORS as error:
            result['skipped_routes'].append({'route_id': row['id'], 'reason': (str(error).splitlines() or ['malformed base route'])[0][:400]})
            continue
        old_digest = {}
        for source_id, entry in old_sources.items():
            try:
                old_digest[source_id] = cited_digest(base_root, resolve_source(base_root, entry))[0]
            except BASE_READ_ERRORS:
                old_digest[source_id] = None

        def changed(head_refs, base_refs):
            hits = []
            for ref in dict.fromkeys([*head_refs, *base_refs]):
                if ref not in old_sources:
                    continue
                if ref not in live:
                    entry = old_sources[ref]
                    hits.append({'source_id': ref, 'path': entry.get('path'),
                                 'selector': entry.get('symbol') or entry.get('needle'), 'compared': 'removed'})
                    continue
                item, (digest, compared, selector) = live[ref]
                if old_digest[ref] != digest:
                    hits.append({'source_id': ref, 'path': item['path'], 'selector': selector,
                                 'compared': compared if old_digest[ref] is not None else 'unresolved_in_base'})
            return hits

        for rule in new.get('rules', []):
            if rule['id'] not in old_rules:
                continue
            result['compared']['rules'] += 1
            statement, base_refs = old_rules[rule['id']]
            hits = changed(rule.get('source_ids', []), base_refs) if words(statement) == words(rule['statement']) else []
            if hits and not ('review' in rule and rule_review(root, row, rule)['status'] == 'reviewed'):
                result['rules_to_review'].append({'route_id': row['id'], 'rule_id': rule['id'], 'changed': hits})
        for diagram in new.get('diagrams', []):
            if diagram['path'] not in old_diagrams:
                continue
            result['compared']['diagrams'] += 1
            hits = changed(diagram.get('source_ids', []), old_diagrams[diagram['path']])
            section = cited_section_digest(base_root, diagram['path'])
            if (hits and section is not None and section == cited_section_digest(root, diagram['path'])
                    and not ('review' in diagram and rule_review(root, row, diagram, diagram=True)['status'] == 'reviewed')):
                result['diagrams_to_review'].append({'route_id': row['id'], 'diagram': diagram['path'], 'changed': hits})
    return result


def section_reviews(root, manifest, route_id=None):
    records = [rule_review(root, row, rule) for row in manifest['routes']
               if route_id is None or row['id'] == route_id
               for rule in (row.get('rules', []) if isinstance(row.get('rules', []), list) else [])
               if isinstance(rule, dict) and 'review' in rule]
    return {'ready': all(r['status'] == 'reviewed' for r in records), 'rules': records,
            **({'semantic_validation': 'unverified'} if records else {}),
            'scope': 'Explicit review receipts and bound content drift; not semantic correctness, executed tests or runtime proof'}


def diagram_reviews(root, manifest, route_id=None):
    """Receipts on opted-in diagrams. Shown by status, find and context and failed by check --reviews; they do not close find."""
    records = [rule_review(root, row, diagram, diagram=True) for row in manifest['routes']
               if route_id is None or row.get('id') == route_id
               for diagram in (row.get('diagrams', []) if isinstance(row.get('diagrams', []), list) else [])
               if isinstance(diagram, dict) and 'review' in diagram]
    return {'ready': all(r['status'] == 'reviewed' for r in records), 'diagrams': records,
            'scope': 'Mermaid blocks and cited sources as they were at the recorded commit; not whether the drawing is correct'}


PLAN_OPEN, PLAN_CLOSE = '<!-- pws:plan -->', '<!-- /pws:plan -->'
PLAN_STATES = {'proposed': 'proposed', 'accepted': 'accepted', 'in source': 'in source', 'deployed': 'deployed',
               'verified': 'verified', 'dropped': 'dropped', '提议': 'proposed', '已接受': 'accepted',
               '已入源码': 'in source', '已部署': 'deployed', '已验证': 'verified', '已放弃': 'dropped'}
PLAN_STATE = re.compile('(' + '|'.join(sorted(map(re.escape, PLAN_STATES), key=len, reverse=True)) +
                        r')(?=$|[\s(（,，;；:：.。—-])')
PLAN_HEADINGS = {'plan', 'plans', 'roadmap', '计划', '规划', '路线图'}
PLAN_COLUMNS = {'acceptance': {'acceptance', 'acceptance criteria', '验收', '验收标准'},
                'state': {'state', 'status', '状态'}, 'evidence': {'evidence', '证据', '依据'}}
PLAN_FENCE = re.compile(r'(`{3,}|~{3,})(.*)$')
PLAN_DELIMITER = re.compile(r'\s*:?-+:?\s*', re.ASCII)  # Markdown white space is ASCII
PLAN_ATX = re.compile(r' {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$')
PLAN_SETEXT = re.compile(r' {0,3}(=+|-+)[ \t]*$')
PLAN_HTML_BLOCK = re.compile(r' {0,3}</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h1|h2|h3|h4|h5|h6|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|p|param|section|source|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul)(?:[ \t\v\f>]|/>|$)', re.I | re.A)  # cmark-gfm's list: a space character, > or />; ASCII case only
PLAN_CONTAINER = re.compile(r' {0,3}(?:>[ \t]?|(?:[-*+]|\d{1,9}[.)])[ \t]+)')
PLAN_TITLE = r'(?:[ \t]+(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\((?:\\.|[^()\\])*\)))?[ \t]*'
PLAN_LABEL = r'(?:\\.|[^\[\]\\])'  # a character of link text or a label: escaped, or not a bracket
PLAN_TARGET_CHAR = r'(?:\\.|[^\s()\\])'
PLAN_TARGET_NEST = PLAN_TARGET_CHAR
for _ in range(3):  # parentheses balanced three deep; a deeper destination is reported where it matters
    PLAN_TARGET_NEST = r'(?:' + PLAN_TARGET_CHAR + r'|\((?:' + PLAN_TARGET_NEST + r')*\))'
PLAN_TARGET = r'(?:<(?:\\.|[^<>\n\\])*>|(?!<)' + PLAN_TARGET_NEST + r'+)'
PLAN_INLINE_IMAGE = re.compile(r'(?<!\\)!\[' + PLAN_LABEL + r'*\]\([ \t]*(' + PLAN_TARGET + ')' + PLAN_TITLE + r'\)')
PLAN_DEFINITION = re.compile(r' {0,3}\[(' + PLAN_LABEL + r'+)\]:[ \t]*(<(?:\\.|[^<>\n\\])*>|(?!<)\S+)' + PLAN_TITLE + r'$')
PLAN_DEFINITION_ALONE = re.compile(r' {0,3}(\[' + PLAN_LABEL + r'+\]:)[ \t]*$')  # a label waiting for its destination
PLAN_PICTURE_LABEL = '\x00'  # prefix of a reference label whose target an image can show
PLAN_RAW_BLOCK = re.compile(r' {0,3}(?:<(pre|script|style|textarea)(?:[ \t\v\f>]|$)|(<\?)|(<!\[CDATA\[)|(<![A-Za-z]))', re.I | re.A)  # cmark folds ASCII case only
PLAN_COMMENT = re.compile(r'<!--(?:-?>|[\s\S]*?-->)')  # <!--> and <!---> are empty comments
PLAN_TAG = re.compile(r'<(?:([A-Za-z][A-Za-z0-9-]*)((?:\s+[A-Za-z_:][\w.:-]*(?:\s*=\s*(?:"[^"]*"|\'[^\']*\'|'
                      r'[^\s"\'=<>`]+))?)*)\s*/?|/[A-Za-z][A-Za-z0-9-]*\s*)>', re.ASCII)  # a closing tag has no attributes
PLAN_HTML_LINE = re.compile(r' {0,3}(?:' + PLAN_TAG.pattern + r')[ \t\f]*$', re.ASCII)  # a whole tag and nothing else
PLAN_ATTRIBUTE = re.compile(r'\s+([A-Za-z_:][\w.:-]*)(?:\s*=\s*("[^"]*"|\'[^\']*\'|[^\s"\'=<>`]+))?', re.ASCII)
PLAN_ENTITY = re.compile(r'&(?:#[0-9]{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});')
PLAN_REFERENCE_IMAGE = re.compile(r'!\[(' + PLAN_LABEL + r'*)\](?:\[(' + PLAN_LABEL + r'*)\]|(?![\[(]))')
PLAN_PUNCTUATION = set('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~')
PLAN_PICTURE, PLAN_CODE_OPEN, PLAN_CODE_CLOSE = '\ufffc', '\ue000', '\ue001'
PLAN_ESCAPED = {'*': '\ue002', '_': '\ue003'}  # escaped emphasis marks, shown but not emphasis
PLAN_LINK_TEXT = r'((?:' + PLAN_LABEL + r'|\[' + PLAN_LABEL + r'*\])*)'
PLAN_INLINE_LINK = re.compile(r'\[' + PLAN_LINK_TEXT + r'\]\([ \t]*' + PLAN_TARGET + r'?' + PLAN_TITLE + r'\)')
PLAN_REFERENCE_LINK = re.compile(r'\[' + PLAN_LINK_TEXT + r'\](?:\[(' + PLAN_LABEL + r'*)\]|(?![\[(]))')
PLAN_FILTERED_TAGS = {'title', 'textarea', 'style', 'xmp', 'iframe', 'noembed', 'noframes', 'script', 'plaintext'}
PLAN_HIDDEN_HTML = re.compile(r'<\?[\s\S]*?\?>|<![A-Za-z][^>]*>|<!\[CDATA\[[\s\S]*?\]\]>')
PLAN_ROW = re.compile(r' {0,3}\|')
PLAN_LIST_ITEM = re.compile(r' *([-+*]|\d{1,9}[.)])(?: {1,4}(?! )|$)')
PLAN_ITEM_CODE = re.compile(r' *([-+*]|\d{1,9}[.)]) {5,}\S')  # an item whose content starts as indented code
PLAN_ITEM_PREFIX = re.compile(r' *(?:[-+*]|\d{1,9}[.)])(?: {1,4}(?! ))')  # a list marker and the spaces after it
PLAN_DELIMITER_LINE = re.compile(r'[ \t]*\|?(?:[ \t\v\f]*:?-+:?[ \t\v\f]*\|)*[ \t\v\f]*:?-+:?[ \t\v\f]*\|?[ \t\v\f]*')
PLAN_SPACE = r'[^\S\v\x1c-\x1f\x85]'  # white space GitHub shows as such; it replaces other controls
PLAN_STEP = re.compile(r'(?![ \t])' + PLAN_SPACE + r'*\[(?:' + PLAN_SPACE + r'|[xX])\]' + PLAN_SPACE + r'+\S')
PLAN_TRACE_COLUMNS = {'scenario': {'scenario', 'scenarios', '场景'}, 'first check': {'first check', '先写的检查'},
                      'stage and gate': {'stage and gate', '阶段和门'}, 'requirement': {'requirement', '需求'}}
PLAN_TRACE_NAMES = {'scenario': 'scenarios', 'first check': 'first check', 'stage and gate': 'stage and gate'}
PLAN_FEEDBACK_COLUMNS = {'task': {'task', '任务'}, 'finding': {'finding', '验证中发现'}, 'feedback': {'feedback', '反哺'},
                         'user': {'user', '使用者'}}
PLAN_FEEDBACK_NAME = re.compile(  # what a cell outside the subset shows of such a name, with brackets of a link, a mark * and a number that math raises
    r'(?i)[\s\[]*(' + '|'.join(sorted(word for words in PLAN_FEEDBACK_COLUMNS.values() for word in words)) +
    r')(?:\s*(?:[\[\]*]|\$\^\{?\w*\}?\$))*\s*')
PLAN_FEEDBACK = re.compile(  # what a feedback row decides: nothing, or what it does to which requirements and scenarios
    r'(?i:none)|不反哺|((?i:add|tighten|loosen)|补充|收紧|放宽) ?([RS]-[0-9]+(?:(?:、|[,，] ?)[RS]-[0-9]+)*)')
PLAN_AGREED = re.compile(r'(?i)([0-9]{4}-[0-9]{2}-[0-9]{2}) (?:agreed|同意)')
PLAN_LANDED = ('in source', 'deployed', 'verified')
# a test, file or command named in one word with two letters or digits; a placeholder is not a name
PLAN_CHECK_NAME = re.compile(r'(?!(?i:tbd|tba|todo|none|n/a)(?=[:,]|$))(?=(?:[^A-Za-z0-9:,\s]*[A-Za-z0-9]){2})'
                             r'[A-Za-z0-9][\w./()-]*(?=[:,]|$)')
PLAN_RUN = re.compile(r': failed at [0-9a-f]{7,40}, passed at [0-9a-f]{7,40}$')
PLAN_SCENARIO = re.compile(r'(?is)given .+ when .+ then .+|假如.+当.+那么.+')
PLAN_TASK_HEADING = re.compile(r'([Tt][Aa][Ss][Kk]|任务)[ \t]*([0-9]+(?:\.[0-9]+)*)')
PLAN_MAY_HIDE = re.compile(r'[*`~&<\[\\]')  # after a number: formatting, which may hide what it goes on as
PLAN_TASK_LABEL = re.compile(  # **Label:** value or **Label**: value, the value after white space
    r' {0,3}\*\*([^\s*:：](?:[^*:：]*[^\s*:：])?)(?:([:：])\*\*|\*\*([:：]))(?:[ \t]+(.*?))?[ \t]*$')
PLAN_LABEL_START = re.compile(r'([^:：]{1,40}?) ?[:：]')  # what a line shows, its white space made single
PLAN_FOOTNOTE = re.compile(r' {0,3}\[\^[^\] \t\r\n\x00]+\]:[ \t]*')  # [^name]: which GitHub shows at the page's end
PLAN_NATIVE_ITEM = re.compile(r' {0,3}([-+*]|[0-9]{1,9}[.)])(?=[ \t]|$)')  # a list item's marker
PLAN_TAG_TEXT = r'<(?:[^>=]|=\s*"[^"]*"|=\s*\'[^\']*\'|=(?!\s*["\']))*>'  # a tag, a > in a quoted value, after =, not ending it
PLAN_TAG_PART = re.compile(r'<|[^<>=]+|=\s*"[^"]*"|=\s*\'[^\']*\'|=(?!\s*["\'])')  # a part of a tag before its >
PLAN_LINE_BREAK = re.compile(r'(?i)<br(?=[\s/>])' + PLAN_TAG_TEXT[1:])
PLAN_HEADING_KINDS = ('a heading', 'a task heading')
PLAN_STOPPED = ('no label or step after it is read up to the next heading of its level or above, or the next task '
                'heading, that the reader reads')
PLAN_BRACKETED = r'\[((?:[^\[\]`<\\\n]|`[^`\n]+`)*)\]'  # brackets that hold only text and code
PLAN_PLAIN_LINK = (r'!?' + PLAN_BRACKETED + r'(?:\([ \t]*(?:[^\s()<>`\\]+(?:[ \t]+"[^"`<\\\n]*")?[ \t]*|'
                   r'(?<=[ \t])"[^"`<\\\n]*"[ \t]*)?\)'
                   r'|\[[^\[\]`<\\\n]*\]|(?![\[(]))')  # [text](destination "title"), [text][label] or [text]
PLAN_SETTLED = re.compile(  # an escape, code span, link, comment or autolink that surely closes on its own line
    r'\\[^\n]|(?<!`)(`{1,80})(?!`)[^\n]*?(?<!`)\1(?!`)|<!--(?!-?>)(?:(?!--)[^\n])*-->|<[A-Za-z][^\s<>`"\'\[\]]*>|'
    + PLAN_PLAIN_LINK)
PLAN_BARE_ADDRESS = re.compile(r'(?i)(?:https?://|ftp://|www\.)[^\s<`\[\\]*([`\[\\]?)')  # one GitHub links takes these too
# what may show an ID when a link or tag the reader does not follow parts it, as [T](a_(b))-1 does
PLAN_MAYBE_ID = r'(?:[{}]|&#?\w+;)(?:[^\w\s|-].*?)?(?:-|&#?\w+;)(?:[^\w\s|].*?)?[0-9]+'  # {}: the letters of the IDs
PLAN_NUL = 'a NUL character, for which GitHub shows the whole page as plain text; the reader reads nothing on it'
PLAN_NOTE = 'footnote'  # stands for a footnote among the blocks plan_enter keeps
PLAN_NEST = 99  # cmark-gfm opens a list item on a line only while fewer blocks than this were opened on it
PLAN_HEADED_BLOCKS = ('a quote', 'a list item', 'a footnote')  # blocks GitHub shows headings inside
PLAN_OUTSIDE_ROW = ('row in a table outside the plan subset, which the trace leaves out; a plan table starts and ends '
                    'each row, its header and divider included, with |')
PLAN_BREAK = re.compile(r' {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$')  # a thematic break
PLAN_TASK_LABELS = dict(PLAN_TRACE_COLUMNS, state=PLAN_COLUMNS['state'])
PLAN_TRACE_SCOPE = ("Each task's scenarios, first check and stage and gate (R-21), and for a landed task (in source, deployed "
                    "or verified) with any of them its feedback decision and what a feedback row lacks (R-22), reported only: the exit code and ready do not depend on them. "
                    "Tasks with none of the three are listed as untraced.")
PLAN_DECLARED_SCOPE = ('Pages the manifest names under plans, read whole without a marker and never changed: tasks '
                       'written as Task N headings or as T-n rows, and their trace. Reported only.')
PLAN_SCOPE = ('Shape of marked plan sections on pages a route cites: requirement rows with acceptance criteria, '
              'a diagram, task rows traced to those requirements with a known state and evidence once deployed or '
              'verified. Not whether the plan is right.')


def plan_text(cell):
    """Text without the emphasis delimiters that wrap the whole of it. A pair is taken off only when no delimiter of
    its kind is left inside, since GitHub may pair such a one with the closing run and show the opening one."""
    cell = cell.strip()
    wrapped = re.fullmatch(r'(\*\*|__|\*|_)(\S(?:.*\S)?)\1', cell)
    if not wrapped:
        return cell
    inner = plan_text(wrapped.group(2))
    return cell if wrapped.group(1)[0] in inner else inner


def plan_source(target):
    """Whether GitHub keeps an image target: a path or an http(s) URL. A target that is only a fragment or a
    query, or that names another scheme, is emptied, and the image shows nothing."""
    target = target.strip()
    if target.startswith('<') and target.endswith('>'):
        target = target[1:-1].strip()
    target = unescape(re.sub(r'\\([!-/:-@\[-`{-~])', r'\1', target)).strip()  # decoded, as GitHub reads it
    scheme = re.match(r'([A-Za-z][A-Za-z0-9+.-]*):', target)
    return bool(target) and target[0] not in '#?' and (not scheme or scheme.group(1).lower() in ('http', 'https'))


def plan_label(label):
    """A link label as GitHub matches it: inner white space collapsed to one space, case folded."""
    return ' '.join(label.split()).casefold()


def plan_is_img(tag):
    """An img element GitHub shows: an opening img tag with a src attribute, written on one line."""
    sources = [value.strip('"\'') for name, value in PLAN_ATTRIBUTE.findall(tag.group(2) or '') if name.lower() == 'src']
    return (tag.group(1) or '').lower() == 'img' and bool(sources) and plan_source(sources[0]) and '\n' not in tag.group(0)


PLAN_IMAGE_TAIL = re.compile(r'\([ \t]*(' + PLAN_TARGET + ')' + PLAN_TITLE + r'\)|\[(' + PLAN_LABEL + r'*)\]')


def plan_nested_image(text, at, references):
    """An image whose description holds balanced brackets: (end, whether it shows a picture), or None."""
    if not text.startswith('![', at):
        return None
    depth, index = 0, at + 1
    while index < len(text):
        char = text[index]
        if char == '\\':
            index += 2
            continue
        if char == '`':
            run = re.match(r'`+', text[index:]).group(0)
            close = text.find(run, index + len(run))
            index = close + len(run) if close >= 0 else index + len(run)
            continue
        if char == '[':
            depth += 1
        elif char == ']':
            depth -= 1
            if depth == 0:
                break
        index += 1
    else:
        return None
    tail = PLAN_IMAGE_TAIL.match(text, index + 1)
    if not tail:
        return None
    if tail.group(1) is not None:
        return tail.end(), plan_source(tail.group(1))
    label = plan_label(tail.group(2) or text[at + 2:index])
    if label not in references:
        return None
    return tail.end(), PLAN_PICTURE_LABEL + label in references


def plan_scan(text, references=frozenset()):
    """What Markdown text shows, read left to right as GitHub reads inline content: escapes, code spans (shown as
    written, between code marks), comments and tags (hidden), character references (decoded) and images (one
    picture mark each). Returns the shown text and the number of images."""
    shown, images, at = [], 0, 0
    while at < len(text):
        char = text[at]
        if char == '\\' and at + 1 < len(text) and text[at + 1] in PLAN_PUNCTUATION:
            shown.append(PLAN_ESCAPED.get(text[at + 1], text[at + 1]))
            at += 2
            continue
        if char == '`':
            run = re.match(r'`+', text[at:]).group(0)
            limit = re.compile(r'\n[ \t]*\n').search(text, at)
            close = re.compile(r'(?<!`)' + run + r'(?!`)').search(text, at + len(run), limit.start() if limit else len(text))
            if close:
                inner = text[at + len(run):close.start()].replace('\n', ' ')
                if len(inner) > 2 and inner[0] == ' ' and inner[-1] == ' ' and inner.strip():
                    inner = inner[1:-1]
                shown.append(PLAN_CODE_OPEN + inner + PLAN_CODE_CLOSE)
                at = close.end()
                continue
            shown.append(run)
            at += len(run)
            continue
        comment = PLAN_COMMENT.match(text, at) if text.startswith('<!--', at) else None
        if comment:
            at = comment.end()
            continue
        hidden = PLAN_HIDDEN_HTML.match(text, at) if char == '<' else None
        if hidden:
            at = hidden.end()
            continue
        tag = PLAN_TAG.match(text, at) if char == '<' else None
        if tag and (tag.group(1) or tag.group(0)[2:].rstrip('> \t\n')).lower() in PLAN_FILTERED_TAGS:
            shown.append(''.join(PLAN_ESCAPED.get(char, char) for char in tag.group(0)))  # GitHub shows it as text
            at = tag.end()
            continue
        if tag:
            if plan_is_img(tag):
                images += 1
                shown.append(PLAN_PICTURE)
            at = tag.end()
            continue
        entity = PLAN_ENTITY.match(text, at) if char == '&' else None
        if entity:
            shown.append(''.join(PLAN_ESCAPED.get(char, char) for char in unescape(entity.group(0))))
            at = entity.end()
            continue
        image = PLAN_INLINE_IMAGE.match(text, at) if char == '!' else None
        if image and not plan_source(image.group(1)):
            at = image.end()  # an image GitHub empties shows nothing
            continue
        reference = PLAN_REFERENCE_IMAGE.match(text, at) if char == '!' and not image else None
        nested = plan_nested_image(text, at, references) if char == '!' and not image and not reference else None
        if nested:
            at, shows = nested
            if shows:
                images += 1
                shown.append(PLAN_PICTURE)
            continue  # the inner image is part of the outer one's alt text
        if reference and plan_label(reference.group(2) or reference.group(1)) in references and \
                PLAN_PICTURE_LABEL + plan_label(reference.group(2) or reference.group(1)) not in references:
            at = reference.end()  # a defined image whose target GitHub empties shows nothing
            continue
        if image or reference and PLAN_PICTURE_LABEL + plan_label(reference.group(2) or reference.group(1)) in references:
            images += 1
            shown.append(PLAN_PICTURE)
            at = (image or reference).end()
            continue
        link = PLAN_INLINE_LINK.match(text, at) if char == '[' else None
        if not link and char == '[':
            link = PLAN_REFERENCE_LINK.match(text, at)
            if link and plan_label(link.group(2) or link.group(1)) not in references:
                link = None
        if link:
            inner, pictures = plan_scan(link.group(1), references)  # a link shows its text
            shown.append(inner)
            images += pictures
            at = link.end()
            continue
        shown.append(char)
        at += 1
    return ''.join(shown), images


def plan_plain(text, strip=True):
    """Shown text without the marks plan_scan leaves for code and escaped emphasis."""
    for mark, char in PLAN_ESCAPED.items():
        text = text.replace(char, mark)
    text = text.replace(PLAN_CODE_OPEN, '').replace(PLAN_CODE_CLOSE, '')
    return text.strip() if strip else text


def plan_visible(cell, marks=False, references=frozenset()):
    """What a table cell shows; with marks, code and escaped emphasis stay marked so emphasis is not taken off them."""
    text = plan_scan(cell, references)[0]
    return text if marks else plan_plain(text)


def plan_words(cell, references=frozenset()):
    """The shown text of a cell with emphasis around the whole of it taken off; code stays as written."""
    return plan_plain(plan_text(plan_visible(cell, marks=True, references=references)))


def plan_cells(line):
    """Cells of a table row that begins with a pipe; an escaped pipe stays in its cell. Only spaces and tabs are
    trimmed, as in Markdown."""
    line = line.strip(' \t')
    if line.startswith('|'):
        line = line[1:]
    if line.endswith('|') and not line.endswith('\\|'):
        line = line[:-1]
    return [cell.strip(' \t') for cell in re.split(r'(?<!\\)\|', line)]


def plan_delimiter(line, width):
    cells = plan_cells(line)
    return bool(PLAN_ROW.match(line)) and len(cells) == width and all(PLAN_DELIMITER.fullmatch(cell) for cell in cells)


def plan_definition(line):
    """A reference definition on the line, or None: a bare destination's parentheses must balance, as in Markdown."""
    found = PLAN_DEFINITION.match(line)
    if not found or found.group(2).startswith('<'):
        return found
    depth = 0
    for char in re.sub(r'\\.', '', found.group(2)):
        depth += (char == '(') - (char == ')')
        if depth < 0:
            return None
    return found if depth == 0 else None


def plan_lines(text):
    """Lines as Markdown splits them: only a line feed, a carriage return or both end a line."""
    lines = re.split(r'\r\n|\r|\n', text)
    return lines[:-1] if lines and lines[-1] == '' else lines


def plan_page(text):
    """The page as the plan reader sees it: (line number, text, kind) and the page's link reference labels.

    kind is 'md' for Markdown the reader reads, 'html' for a raw HTML block line (only img elements count),
    'marker' for a plan marker on a line of its own, 'mermaid' for a Mermaid block with content, and 'gap' for what
    is not read: code, lines indented four spaces or more, and comments. A fence is recognised at any indent, so an
    example inside a list item stays code. The reader may see less than GitHub shows, never more."""
    entries, references, fence, comment, html, blank, raw = [], set(), None, False, False, True, None
    defining = False  # the line before was a reference definition
    listing, blank_before = 0, True  # content indent of the list item the line may belong to; line before was blank
    quote_fence = None  # the fence of code open inside a block quote
    quote_hidden = False  # a comment or an HTML block opened inside the block quote
    unsure_comment = False  # a comment opened in a table row, which GitHub may show as text
    all_lines = plan_lines(text)
    split_open = None
    definitions = []  # (line number, label, target) of each definition line; label None for a title line under one
    for number, line in enumerate(all_lines, 1):
        label_above, split_open = split_open, None  # a definition label alone on the line before
        expanded = line.expandtabs(4)
        stripped = expanded.strip(' \t')  # a line of other white space is not blank in Markdown
        depth = len(expanded) - len(expanded.lstrip(' '))
        if comment:
            comment = '-->' not in line
            entries.append((number, '', 'unsure' if unsure_comment else 'gap'))
            unsure_comment = unsure_comment and comment
            continue
        if raw is not None:
            if raw.search(line):
                raw = None
            entries.append((number, '', 'gap'))  # a raw-text block, instruction, CDATA or declaration runs to its end
            blank = True
            continue
        if fence is not None:
            marker, mermaid, body, opened, base = fence
            if stripped and depth < base:
                entries.append((opened, '', 'gap'))  # the line leaves the list item, which closes the fence
                fence, blank = None, True
            else:
                closing = re.fullmatch(r' *(`{3,}|~{3,})[ \t]*', expanded[base:]) if depth - base < 4 else None
                if closing and closing.group(1)[0] == marker[0] and len(closing.group(1)) >= min(len(marker), 255):
                    entries.append((opened, '', 'mermaid' if mermaid and body else 'gap'))
                    fence, blank = None, True
                else:
                    fence = (marker, mermaid, body or bool(stripped), opened, base)
                    entries.append((number, '', 'code'))  # a line inside the code block
                continue
        item = PLAN_LIST_ITEM.match(expanded) if stripped and depth < listing + 4 and not html else None
        if item:
            listing = item.end() if expanded[item.end():].strip(' \t') else item.end(1) + 1  # where the item's content starts
        elif stripped and depth < listing + 4 and not html and PLAN_ITEM_CODE.match(expanded):
            listing = PLAN_ITEM_CODE.match(expanded).end(1) + 1
            entries.append((number, '', 'gap'))  # the item's content starts as indented code
            blank_before, blank = False, False
            continue
        elif stripped and depth < min(listing, 4) and blank_before:
            listing = 0  # a line after a blank line, indented less than the item's content, ends the list
        start = depth
        while not html and stripped and start < listing + 4 and PLAN_ITEM_PREFIX.match(expanded, start):
            start = PLAN_ITEM_PREFIX.match(expanded, start).end()  # where the content after the list markers starts
        if stripped and not html and depth < listing + 4 and expanded[start:start + 1] == '>':
            quoted = expanded[start + 1:].removeprefix(' ')  # the quote's content
            inset = len(quoted) - len(quoted.lstrip(' '))
            content = re.sub(r'^(?:[ ]*>[ ]?)+', '', expanded[start:])
            definition = plan_definition(content)
            split = bool(label_above and entries[-1][0] == label_above[0] and
                         plan_definition(label_above[1] + ' ' + content.strip(' \t')))
            closing = re.fullmatch(r' {0,3}(`{3,}|~{3,})[ \t]*', quoted)
            quote_opening = PLAN_FENCE.match(quoted, inset) if inset < 4 else None
            if quote_hidden:
                quoted = ''  # inside a comment or an HTML block that opened in this quote
            elif quote_fence is not None:
                if closing and closing.group(1)[0] == quote_fence[0] and len(closing.group(1)) >= min(len(quote_fence), 255):
                    quote_fence = None
                quoted = ''  # code inside the quote
            elif split:
                entries[-1], quoted = (label_above[0], '', 'split'), ''  # the destination is on this line
            elif definition:
                definitions.append((number, definition.group(1), definition.group(2), True))
                quoted = ''
            elif PLAN_DEFINITION_ALONE.match(content):
                split_open = (number, PLAN_DEFINITION_ALONE.match(content).group(1))  # shown, unless a destination follows
            elif quoted.lstrip(' ')[:1] == '<' or '<!--' in quoted:
                quote_hidden, quoted = True, ''  # HTML or a comment: the rest of the quote is not read
            elif start > depth or inset >= 4 or quoted.lstrip(' ')[:1] == '>' or PLAN_ITEM_PREFIX.match(quoted) \
                    or PLAN_ITEM_CODE.match(quoted):
                quoted = ''  # code or a nested container: not read
            elif quote_opening and not (quote_opening.group(1)[0] == '`' and '`' in quote_opening.group(2)):
                quote_fence, quoted = quote_opening.group(1), ''
            entries.append((number, quoted, 'split' if split else 'quote'))
            blank_before, blank, defining = False, False, False
            continue
        quote_fence, quote_hidden = None, False  # a line outside the quote ends it, and any code or HTML in it
        opening = None if html or depth >= listing + 4 else PLAN_FENCE.match(expanded, start)
        if opening and not (opening.group(1)[0] == '`' and '`' in opening.group(2)):
            info = opening.group(2).split()
            base = listing if start > depth or depth >= listing else 0  # the indent of the list item the fence is in
            fence = (opening.group(1), start < 4 and bool(info) and info[0] == 'mermaid', False, number, base)
            continue
        blank_before = not stripped
        if depth >= 4:
            entries.append((number, '', 'gap'))
            blank = False
            continue
        if expanded.strip() in (PLAN_OPEN, PLAN_CLOSE) and not html:
            entries.append((number, expanded.strip(), 'marker'))
            blank = False
            continue
        opened = PLAN_RAW_BLOCK.match(line)
        if opened and not html:
            end = re.compile('</(?:pre|script|style|textarea)>', re.I | re.A) if opened.group(1) else re.compile(
                re.escape('?>' if opened.group(2) else ']]>' if opened.group(3) else '>'))
            raw = None if end.search(line, opened.end()) else end
            entries.append((number, '', 'gap'))
            blank = raw is None
            continue
        visible = line
        unclosed = PLAN_COMMENT.sub('', re.sub(r'\\<|(`+)(?!`).*?(?<!`)\1(?!`)', '', line))  # not in code, not escaped
        inner = line
        while PLAN_CONTAINER.match(inner):
            inner = inner[PLAN_CONTAINER.match(inner).end():]
        if '<!--' in unclosed and not PLAN_ATX.match(inner):  # a heading is one line; its comment cannot open
            visible, comment = line[:line.rfind('<!--')], True
            if PLAN_ROW.match(line):  # in a table the comment is text; in a paragraph it runs to -->
                following = list(itertools.takewhile(lambda later: later.strip(' \t'), all_lines[number:]))
                if not any('-->' in later for later in following):
                    visible, comment = line, False  # never closed: shown as text either way
                else:
                    unsure_comment = True
        if stripped and not PLAN_COMMENT.sub('', visible).strip():
            entries.append((number, '', 'gap'))  # a comment ends a paragraph or a table
            blank = not html
            continue
        if html and not stripped:
            html = False
        elif not html and stripped and (PLAN_HTML_BLOCK.match(visible) or blank and PLAN_HTML_LINE.match(visible)):
            html = True
        definition = None if html or not (blank or defining) else plan_definition(PLAN_COMMENT.sub('', visible))
        contained = None if html or definition or start == depth else plan_definition(expanded[start:])
        if definition:
            definitions.append((number, definition.group(1), definition.group(2), False))
        elif contained:
            definitions.append((number, contained.group(1), contained.group(2), True))
        elif defining and stripped[:1] in ('"', "'", '('):
            definitions.append((number, None, None, False))  # a title under a definition: not read
        inner = expanded[start:] if start != depth else None
        split = bool(label_above and stripped and not html and entries[-1][0] == label_above[0] and
                     plan_definition(label_above[1] + ' ' + (visible if inner is None else inner).strip(' \t')))
        if split:
            entries[-1] = (label_above[0], '', 'split')  # the destination is on this line: read neither
        elif not html and not definition and not contained:
            alone = ((blank or defining) and PLAN_DEFINITION_ALONE.match(PLAN_COMMENT.sub('', visible)) or
                     inner is not None and PLAN_DEFINITION_ALONE.match(inner))
            split_open = (number, alone.group(1)) if alone else None
        defining = bool(definition) or split
        entries.append((number, '' if split or definitions and definitions[-1][0] == number else visible,
                        'split' if split else 'html' if html else 'md'))
        blank = not stripped or not html and bool(PLAN_ATX.match(visible) or re.fullmatch(r' {0,3}-{3,}[ \t]*', visible))
    lines, runs = plan_lines(text), []
    for found in definitions:
        if runs and runs[-1][-1][0] == found[0] - 1:
            runs[-1].append(found)
        else:
            runs.append([found])
    for run in runs:
        after = run[-1][0]  # index of the line after the run
        if after + 1 < len(lines) and lines[after].strip(' \t') and PLAN_DELIMITER_LINE.fullmatch(lines[after + 1]):
            continue  # GitHub shows definitions directly above a table header as text
        for _, label, target, contained in run:
            if label is None or plan_label(label) in references:
                continue  # the first definition of a label is the one GitHub uses
            references.add(plan_label(label))
            if plan_source(target) and not contained:
                references.add(PLAN_PICTURE_LABEL + plan_label(label))
    return entries, frozenset(references)


PLAN_REQUIREMENTS_NAMES = {'requirements', 'requirement', 'reqs', '需求', '关联需求'}
PLAN_COLUMN_NAME = re.compile(PLAN_FEEDBACK_NAME.pattern.replace(  # the same for the columns a plan's other tables are read by
    '|'.join(sorted(word for words in PLAN_FEEDBACK_COLUMNS.values() for word in words)),
    '|'.join(sorted({word for words in (PLAN_REQUIREMENTS_NAMES, *PLAN_COLUMNS.values(), *PLAN_TRACE_COLUMNS.values())
                     for word in words}))))
PLAN_SUBSET_DELIMITER = re.compile(r'\|(?:[ ]*:?-+:?[ ]*\|)+[ ]*')  # a delimiter row of the subset: pipes at both ends
PLAN_ANY_DELIMITER = re.compile(r'[ ]*\|?(?:[ ]*:?-+:?[ ]*\|)*[ ]*:?-+:?[ ]*\|?[ ]*')  # one GitHub may read as a delimiter
PLAN_SUBSET_FENCE = re.compile(r'(`{3,})([^`]*)')
PLAN_SUBSET_HEADING = re.compile(r'#{1,6}(?:[ ]+.*)?')
PLAN_SUBSET_ITEM = re.compile(r'([-*+]|[0-9]{1,9}[.)])[ ]{1,4}(\S.*)')
PLAN_SUBSET_BREAK = re.compile(r'([-*_])(?:[ ]*\1){2,}[ ]*')  # a thematic break
PLAN_SUBSET_UNDERLINE = re.compile(r'(?:=+|-+)[ ]*')  # a setext heading underline after a paragraph
PLAN_SUBSET_STARTS = re.compile(r'#{1,6}(?:[ ]|$)|[>|<]|`{3,}|~{3,}|\[[ xX]\][ ]|([-*+]|[0-9]{1,9}[.)])(?:[ ]|$)')  # blocks an item may not hold
PLAN_SUBSET_IMAGE = re.compile(r'!\[([^\[\]\\`*_<>&~$!]*)\]\(([^\s()<>\\]+)\)[ ]*')
PLAN_IMAGE_PATH = re.compile(r'(?:[\w.-]+/)*[\w-][\w.-]*\.(?:png|svg|jpg|jpeg|gif|webp)')
PLAN_DEVICE_NAMES = re.compile(r'(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?', re.I)
PLAN_CELL_PLAIN_BAD = {'[': 'a bracket that is not part of a link [text](path)', ']': 'a bracket that is not part of a link',
                       '<': 'a < (HTML or an autolink)', '\\': 'a backslash other than \\|', '*': 'an * (emphasis)',
                       '_': 'an _ (emphasis)', '~': 'a ~ (strikethrough)', '$': 'a $ (math)'}
PLAN_LFS_POINTER = b'version https://git-lfs.github.com/spec/v1'


def plan_code_span(text, at):
    """The code span starting at text[at] (a backtick run) as (content, end), or None if no run of equal length
    closes it. As in Markdown, one space comes off each end when both ends have one and the content is not all
    spaces, so x` R-1 ` shows as xR-1."""
    run = re.match(r'`+', text[at:]).group(0)
    if len(run) > 80:  # GitHub shows a longer run as text
        return None
    close = re.compile(r'(?<!`)' + run + r'(?!`)').search(text, at + len(run))
    if not close:
        return None
    content = text[at + len(run):close.start()]
    if content.startswith(' ') and content.endswith(' ') and content.strip(' '):
        content = content[1:-1]
    return content, close.end()


def plan_link(text, at):
    """The inline link [text](path) starting at text[at] as (shown text, end), or (None, reason). The text holds
    plain characters and code spans, no brackets; the path holds no white space, parentheses, angle brackets or
    backslashes, and there is no title."""
    shown, index = [], at + 1
    while index < len(text):
        char = text[index]
        if char == '`':
            code = plan_code_span(text, index)
            if code is None:
                return None, 'an unclosed code span, or a run of more than 80 backticks'
            shown.append(code[0])
            index = code[1]
            continue
        if char == ']':
            break
        if char == '[':
            return None, 'a link inside a link'
        problem = plan_plain_problem(text, index)
        if problem:
            return None, problem
        shown.append(char)
        index += 1
    else:
        return None, PLAN_CELL_PLAIN_BAD['[']
    target = re.compile(r'\]\(([^\s()<>\\]+)\)').match(text, index)
    if not target:
        return None, PLAN_CELL_PLAIN_BAD['[']
    return ''.join(shown), target.end()


def plan_plain_problem(text, index):
    """Why text[index] is not a plain character of the subset, or None."""
    char = text[index]
    if char in PLAN_CELL_PLAIN_BAD:
        return PLAN_CELL_PLAIN_BAD[char]
    if char == '!' and text[index + 1:index + 2] == '[':
        return 'an image in a cell'
    if char == '&' and PLAN_ENTITY.match(text, index):
        return 'a character reference such as &amp;'
    return None


def plan_cell(cell):
    """The text a table cell of the subset shows, as (text, None), or (None, reason): plain characters, code spans
    and inline links, nothing else."""
    shown, index = [], 0
    while index < len(cell):
        char = cell[index]
        if char == '`':
            code = plan_code_span(cell, index)
            if code is None:
                return None, 'an unclosed code span, or a run of more than 80 backticks'
            shown.append(code[0])
            index = code[1]
        elif char == '[':
            text, end = plan_link(cell, index)
            if text is None:
                return None, end
            shown.append(text)
            index = end
        else:
            problem = plan_plain_problem(cell, index)
            if problem:
                return None, problem
            shown.append(char)
            index += 1
    return ''.join(shown), None


def plan_row(line):
    """The raw cells of a subset table row: it starts and ends with a pipe, and \\| is a pipe inside a cell."""
    body = line.rstrip(' ')
    if not (body.startswith('|') and body.endswith('|') and len(body) > 1) or body.endswith('\\|'):
        return None
    return [cell.replace('\\|', '|').strip(' ') for cell in re.split(r'(?<!\\)\|', body[1:-1])]


PLAN_IGNORABLE = re.compile('[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e'
                            '\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufff8\U0001bca0-\U0001bca3'
                            '\U0001d173-\U0001d17a\U000e0000-\U000e0fff'  # Unicode Default_Ignorable_Code_Point
                            '\x01-\x08\x0e-\x1f\x7f-\x9f\ufffe\uffff]')  # control characters, which GitHub drops or shows as U+FFFD


def plan_has_content(text):
    """Whether text shows a character that is not white space, a control character, or a character Unicode
    says is ignored in display (PLAN_IGNORABLE, which holds the invisible format characters)."""
    return any(not (char.isspace() or unicodedata.category(char) in ('Cc', 'Zs', 'Zl', 'Zp')
                    or PLAN_IGNORABLE.match(char)) for char in text)


def plan_image_problem(path_text, page, root):
    """Why an image path does not name a picture file in the repository, or None. The path is relative, written
    with / and the exact case of each name, and each name on the way is a real directory or file, not a link."""
    if root is None or page is None:
        return 'an image the check cannot look up outside a repository'
    if not PLAN_IMAGE_PATH.fullmatch(path_text):
        return ('an image path must be relative, use / between names, and end in .png, .svg, .jpg, .jpeg, .gif '
                'or .webp')
    root = Path(root).resolve()
    folder = []
    for name in Path(page).parent.parts:  # the page's folder by name: a route may cite docs/x/../wiki/page.md
        if name == '..':
            if not folder:
                return 'an image on a page outside the repository'
            folder.pop()
        elif name != '.':
            folder.append(name)
    names = list(folder)
    for name in path_text.split('/'):  # resolved by name, as a browser resolves the path in a URL
        if name == '.':  # a browser drops it, so a later .. would climb past a different folder
            return "an image path with the name '.'"
        if name == '..':
            if not names:
                return 'an image path that leaves the repository'
            names.pop()
        else:
            names.append(name)

    def walk(parts):
        """The path from the repository root through parts, or a problem: each name exact, none a link."""
        current = root
        for name in parts:
            if name == '.' or name.endswith('.') or PLAN_DEVICE_NAMES.fullmatch(name):
                return None, f'an image path with the name {name!r}'
            try:
                present = {entry.name for entry in current.iterdir()}
            except OSError:
                return None, 'an image whose folder cannot be read'
            if name not in present:
                return None, f'an image file that is not in the repository: {path_text}'
            current = current / name
            if current.is_symlink() or getattr(current.lstat(), 'st_file_attributes', 0) & 0x400:  # 0x400: a junction
                return None, f'an image path through a link: {path_text}'
        return current, None

    for parts in (folder, names):  # the page's own folders, even those the path climbs out of, then the file
        current, problem = walk(parts)
        if problem:
            return problem
    if not current.is_file():
        return f'an image path that is not a file: {path_text}'
    try:
        with open(current, 'rb') as handle:
            head = handle.read(len(PLAN_LFS_POINTER))
    except OSError:
        return f'an image file that cannot be read: {path_text}'
    if head == PLAN_LFS_POINTER:
        return f'an image stored as a Git LFS pointer: {path_text}'
    return None


def plan_block(text, page=None, root=None, first=1):
    """Read the raw text of a marked plan block against the plan subset (see the plan section rules).
    Returns (tables, diagrams, problems): tables as (header, rows) of shown cell text, problems with page lines. A cell
    outside the subset is None in a row and '' in a header. In a feedback table a column known only by the name
    GitHub shows has that name and, but for the first, no cell read, a first cell is None only where it may show an ID
    F-n, and such a row with another number of cells has none read. In any other table such a column's name stays ''
    and the header, a PlanHeader, says what GitHub shows of it.
    first is the page line of the block's first line; page and root locate image files."""
    lines, problems, tables, diagrams = plan_lines(text), [], [], 0
    previous = 'blank'  # what the line before was: blank, paragraph, list, heading, table, fence, image

    def bad(index, what):
        problems.append(f'line {first + index}: {what}')

    def gap(index, kind):
        if previous != 'blank':
            bad(index, f'leave a blank line before the {kind}')

    marker = None

    index = 0
    while index < len(lines):
        line = lines[index]
        fence = PLAN_SUBSET_FENCE.fullmatch(line.rstrip(' '))
        if '\t' in line and not fence:
            bad(index, 'a tab: use spaces')
        if '\f' in line or '\v' in line:  # GitHub drops or replaces them, even in a code block's info string
            bad(index, 'a form feed or vertical tab')
        if not line.strip(' \t'):
            previous = 'blank'
        elif line[0] == ' ':
            bad(index, 'an indented line: start it at the first column')
            previous = 'paragraph'
        elif fence:
            gap(index, 'code block')
            run, info = fence.groups()
            if len(run) > 255:  # GitHub reads it as 255, so a shorter line than the opener closes it
                bad(index, 'a code fence of more than 255 backticks')
            closing = re.compile(r' {0,3}`{' + str(min(len(run), 255)) + r',}[ \t]*')
            end = next((later for later in range(index + 1, len(lines)) if closing.fullmatch(lines[later])), None)
            if end is None:
                bad(index, 'a code block that is not closed')
                break
            body = lines[index + 1:end]
            if re.split(r'[ \t]+', info.strip(' \t'))[0] == 'mermaid' and any(row.strip() for row in body):
                diagrams += 1
            index, previous = end + 1, 'fence'
            continue
        elif line.startswith('~~~'):
            bad(index, 'a ~~~ code block: use backticks')
            previous = 'fence'
        elif PLAN_SUBSET_HEADING.fullmatch(line):
            gap(index, 'heading')
            if '<!--' in line:
                bad(index, 'a comment: only the plan markers may be comments')
            previous = 'heading'
        elif PLAN_SUBSET_BREAK.fullmatch(line):
            bad(index, 'a thematic break')
            previous = 'paragraph'
        elif line.startswith('|'):
            gap(index, 'table')
            header = plan_row(line)
            delimiter = lines[index + 1] if index + 1 < len(lines) else ''
            if header is None or not PLAN_SUBSET_DELIMITER.fullmatch(delimiter) or \
                    len(plan_row(delimiter) or []) != len(header):
                bad(index, 'a table needs a header row and a delimiter row with the same number of cells, '
                           'each row starting and ending with |')
                index += 1
                while index < len(lines) and lines[index].startswith('|'):
                    index += 1
                previous = 'table'
                continue
            if len(header) > 100:  # GitHub has limits on table width; the subset stays far inside them
                bad(index, 'a table of more than 100 columns')
            names, rows, end = [], [], index + 2
            for cell in header:
                shown, problem = plan_cell(cell)
                if problem:
                    bad(index, f'{problem} in the header')
                names.append(shown or '')
            fed = plan_feedback_names(line)
            hidden = {at for at in fed if at and not names[at]}  # the first column holds the IDs, whatever its name
            names = [fed.get(at, name) for at, name in enumerate(names)]
            veiled = {at: name for at, name in plan_shown_names(line, PLAN_COLUMN_NAME).items()
                      if at < len(names) and not names[at]}
            names = PlanHeader(names, veiled) if veiled else names
            while end < len(lines) and lines[end].startswith('|'):
                if '\t' in lines[end]:
                    bad(end, 'a tab: use spaces')
                if '\f' in lines[end] or '\v' in lines[end]:
                    bad(end, 'a form feed or vertical tab')
                cells = plan_row(lines[end])
                if cells is None or len(cells) != len(header):
                    bad(end, f'a row needs {len(header)} cells, starting and ending with |')
                    if fed and plan_first_id(lines[end], 'F', True):
                        rows.append([None] * len(header))
                else:
                    row = []
                    for cell in cells:
                        shown, problem = plan_cell(cell)
                        if problem:
                            bad(end, problem)
                        row.append(None if len(row) in hidden else shown)
                    if fed and row[0] is None and not plan_first_id(lines[end], 'F', True):
                        row[0] = ''
                    rows.append(row)
                end += 1
            tables.append((names, rows))
            index, previous = end, 'table'
            continue
        elif PLAN_SUBSET_ITEM.fullmatch(line):
            item = PLAN_SUBSET_ITEM.fullmatch(line)
            if previous == 'list':
                if item.group(1)[-1] != marker:
                    bad(index, 'a list that changes its marker')
            else:
                gap(index, 'list')
            marker = item.group(1)[-1]
            if PLAN_SUBSET_STARTS.match(item.group(2)) or PLAN_SUBSET_BREAK.fullmatch(item.group(2)):
                bad(index, 'a list item that holds another block: keep items to one line of text')
            elif item.group(2).startswith('[') and plan_link(item.group(2), 0)[0] is None:
                bad(index, 'a list item that starts with [ but no link: it may be a reference definition')
            elif '<!--' in line:
                bad(index, 'a comment: only the plan markers may be comments')
            previous = 'list'
        elif PLAN_SUBSET_IMAGE.fullmatch(line):
            gap(index, 'image')
            problem = plan_image_problem(PLAN_SUBSET_IMAGE.fullmatch(line).group(2), page, root)
            if problem:
                bad(index, problem)
            else:
                diagrams += 1
            previous = 'image'
        elif line[0] in '><' or re.match(r'(?:[-*+]|[0-9]{1,9}[.)])(?: |$)', line) or line.startswith('!['):
            bad(index, 'a line that starts another kind of block: write it as plain text, a table, a list, '
                       'a heading, a code block or an image of its own')
            previous = 'paragraph'
        else:
            if line.startswith('[') and plan_link(line, 0)[0] is None:
                bad(index, 'a line that starts with [ but no link: it may be a reference definition')
            elif '<!--' in line:
                bad(index, 'a comment: only the plan markers may be comments')
            elif PLAN_SUBSET_UNDERLINE.fullmatch(line) or PLAN_ANY_DELIMITER.fullmatch(line):
                bad(index, 'a line of = or - under text, or a delimiter row outside a table')
            elif previous not in ('blank', 'paragraph'):
                bad(index, f"leave a blank line after the {'code block' if previous == 'fence' else previous}")
            previous = 'paragraph'
        index += 1
    return tables, diagrams, problems


def plan_header_columns(names, kinds=dict(PLAN_COLUMNS, requirements=PLAN_REQUIREMENTS_NAMES)):
    """Semantic columns of a table header: kind -> index, and the kinds named more than once."""
    columns, twice = {}, set()
    for index, name in enumerate(names):
        name = plan_without_notes(name).strip().lower()
        for kind, words in kinds.items():
            if name in words:
                if kind in columns:
                    twice.add(kind)
                columns.setdefault(kind, index)
    return columns, twice


def plan_without_notes(name):
    """A column's name without its notes in parentheses, those a note holds included. A note whose own parenthesis
    never closes ends at the last one that does."""
    last = max(name.rfind(')'), name.rfind('）')) + 1
    kept, start, opened, depth = [], 0, 0, 0
    for mark in re.finditer('[(（)）]', name[:last]):
        if mark.group(0) in '(（':
            opened, depth = opened if depth else mark.start(), depth + 1
        elif depth:
            depth -= 1
            if not depth:
                kept.append(name[start:opened])
                start = mark.end()
    if depth:
        kept.append(name[start:opened])
        start = last
    return ''.join(kept) + name[start:]


def plan_check(tables, diagrams, problems):
    """Requirement and task records of a plan block read against the subset, as (requirements, tasks, problems)."""
    problems, requirements, tasks, seen = list(problems), [], [], set()
    for names, rows in tables:
        columns, twice = plan_header_columns(names)
        for kind in sorted(twice):
            seen.add(f'a table names its {kind} column twice')
        for cells in rows:
            found = re.fullmatch(r'([RT])-([0-9]+)', (cells[0] or '').strip())
            if not found:
                continue
            name = found.group(0)
            if found.group(1) == 'R':
                requirements.append(name)
                if 'acceptance' not in columns:
                    seen.add('requirement table has no acceptance column')
                elif cells[columns['acceptance']] is not None and not plan_has_content(cells[columns['acceptance']]):
                    problems.append(f'{name} has no acceptance criteria')
            else:
                tasks.append((name, cells, columns))
    problems = sorted(seen) + problems
    if not requirements:
        problems.append('no requirement rows (R-n)')
    if not tasks:
        problems.append('no task rows (T-n)')
    for name, cells, columns in tasks:
        if 'requirements' not in columns:
            problems.append(f'{name} has no requirements column')
        else:
            named = set(re.findall(r'(?<![\w-])R-[0-9]+(?![\w-])', cells[columns['requirements']] or ''))
            if not named & set(requirements):
                problems.append(f'{name} names no requirement of this plan')
        state_text = cells[columns['state']] if 'state' in columns else None
        found = PLAN_STATE.match((state_text or '').strip().lower())
        state = PLAN_STATES[found.group(1)] if found else None
        if 'state' not in columns:
            problems.append(f'{name} has no state column')
        elif state_text is None:
            pass  # the cell is reported as outside the subset
        elif state is None:
            problems.append(f"{name} state '{state_text}' is not proposed, accepted, in source, deployed, verified or dropped")
        elif state in ('deployed', 'verified'):
            evidence = cells[columns['evidence']] if 'evidence' in columns else ''
            if evidence is not None and not plan_has_content(evidence):
                problems.append(f'{name} is {state} without evidence')
    if not diagrams:
        problems.append('no diagram (a mermaid block or an image)')
    return len(requirements), len(tasks), problems


def plan_trace(tables, headed=(), left=frozenset()):
    """Each task's trace as the plan-section guide shows it: scenario rows S-n with one requirement and one
    Given/when/then case, task cells for scenarios, the check written first (with where it failed and passed once in
    source) and the stage and gate, and feedback rows F-n (plan_feedback). Reported only, as {traced, untraced, missing}.
    A cell the plan reader leaves unread (outside the subset, reported there) is neither taken as empty nor read; a
    column named twice is reported and not read, and neither is one whose name the reader left unread while GitHub shows
    it (PlanHeader, plan_veiled); a task with no other trace column stays untraced. headed holds the tasks written as headings, as (name, row, state text),
    from plan_task_sections, and left the IDs plan_left_unread gives."""
    requirements, scenarios, tasks, missing, unnamed = set(), [], [], [], {}
    for names, rows in tables:
        state_at = plan_header_columns(names)[0].get('state')
        names, veiled = plan_veiled(names)
        columns, twice = plan_header_columns(names, PLAN_TRACE_COLUMNS)
        for kind in sorted(twice):
            missing.append(f'a table names its {PLAN_TRACE_NAMES.get(kind, kind)} column twice')
        for cells in rows:
            found = re.fullmatch(r'([RST])-[0-9]+', (cells[0] or '').strip())
            if not found:
                continue
            row = {kind: None if cells[index] is None or kind in twice else cells[index].strip()
                   for kind, index in columns.items()}  # a column named twice is not read
            row.update((kind, None) for kind, index in columns.items() if index in veiled)  # nor one with its name unread
            if found.group(1) == 'R':
                requirements.add(found.group(0))
            elif found.group(1) == 'S':
                scenarios.append((found.group(0), row))  # every row, so a repeated ID hides none
            else:
                tasks.append((found.group(0), row, cells[state_at] if state_at is not None else ''))
                unnamed[len(tasks) - 1] = {kind for kind, index in columns.items() if index in veiled}
    tasks.extend(headed)
    for name, row in scenarios:
        if row.get('requirement', '') is not None and row.get('requirement', '') not in requirements:
            missing.append(f'{name} names no requirement of this plan')
        if row.get('scenario', '') is not None and not PLAN_SCENARIO.fullmatch(row.get('scenario', '')):
            missing.append(f'{name} is not one Given … when … then … case')
    named = [name for name, _ in scenarios]
    missing.extend(f'{name} is written twice' for name in sorted(set(named), key=named.index) if named.count(name) > 1)
    scenarios = set(named)
    traced, untraced, landed = 0, [], []
    for at, (name, row, state_text) in enumerate(tasks):
        unread = {kind for kind in PLAN_TRACE_NAMES if kind in row and row[kind] is None}
        filled = [kind for kind in PLAN_TRACE_NAMES if kind in unread or plan_has_content(row.get(kind) or '')]
        if not set(filled) - unnamed.get(at, set()):  # a column whose name is not read traces no task by itself
            untraced.append(name)
            continue
        traced += 1
        missing.extend(f'{name} has no {PLAN_TRACE_NAMES[kind]}' for kind in PLAN_TRACE_NAMES if kind not in filled)
        if 'scenario' in filled and 'scenario' not in unread:
            named = re.findall(r'(?<![\w-])S-[0-9]+(?![\w-])', row['scenario'])
            lacking = [item for item in named if item not in scenarios]
            if not named:
                missing.append(f'{name} names no scenario')
            elif lacking:
                missing.append(f'{name} names a scenario this plan lacks: {", ".join(lacking)}')
        state = PLAN_STATE.match(state_text.strip().lower()) if state_text is not None else None
        state = PLAN_STATES[state.group(1)] if state else None
        if state in PLAN_LANDED:
            landed.append(name)
        if 'first check' in filled and 'first check' not in unread:
            check = row['first check']
            if not PLAN_CHECK_NAME.match(check):
                missing.append(f'{name} does not name its first check')
            elif state in PLAN_LANDED and not PLAN_RUN.search(check):
                missing.append(f'{name} is {state} without where its first check failed and passed')
            elif state in ('proposed', 'accepted') and 'passed at' in check:
                missing.append(f'{name} is {state} yet records where its first check passed')
        if 'stage and gate' in filled and 'stage and gate' not in unread and \
                not re.match(r'(current|next) stage; gate: \S', row['stage and gate']):
            missing.append(f'{name} does not say current or next stage and its gate')
    missing.extend(plan_feedback(tables, {name for name, _, _ in tasks}, landed, requirements | scenarios, left))
    return {'traced': traced, 'untraced': untraced, 'missing': missing}


def plan_left_unread(lines, notes):
    """The requirement, scenario and task IDs and the names of task headings the reader may have left unread, from the
    page's lines and what the reader notes on them as line N: ...: those of the table rows from such a line on, since a
    header may leave out its whole table. T-n stands for a row whose ID cannot be told, Task n for a heading so."""
    unread, seen = set(), set()
    for note in notes:
        line = re.match('line ([0-9]+)', note)
        at = int(line.group(1)) if line else 0
        found = re.search(r' an? (?:([RST]-(?:[0-9]+|n)) row|task heading) ', note)
        if found and found.group(1):
            unread.add(found.group(1))
        elif found:
            apart = re.sub(r'(?i)<!--|-->|</?(?:h[1-6]|br|p|div|li|t[dh])\b[^<>]*>', ' ', plan_unwrapped(lines[at - 1]))
            shown = plan_shown_text(apart.lstrip('# \t')).strip()  # what such a tag parts is no one word
            end = 0
            for title in PLAN_TASK_HEADING.finditer(shown):
                if title.start() < end:  # in the word that goes on from the number before
                    continue
                end = title.end()
                while end < len(shown) and (shown[end] == '_' or unicodedata.category(shown[end])[0] in 'LMN'):
                    end += 1
                unread.add(plan_task_name(title) + shown[title.end():end])
            if not PLAN_TASK_HEADING.match(shown):  # the title may start on a line before
                unread.add('Task n')
        while 0 < at <= len(lines) and at not in seen and '|' in lines[at - 1]:
            seen.add(at)
            unread.add(plan_first_id(plan_unwrapped(lines[at - 1]), apart=True))
            at += 1
    return unread - {None}


def plan_feedback(tables, tasks, landed, known, left=frozenset(), told=None):
    """What the feedback rows F-n of a plan lack, in tables with a column Feedback or 反哺: each names the task whose check
    showed something and what that was, and says that it changes nothing, or which requirements or scenarios it adds,
    tightens or loosens, the last with the day the user agreed. A landed task no row names has no decision. known holds
    the plan's requirement and scenario IDs, left those in lines the reader left unread (plan_left_unread), which no
    row is said to name in vain. A table with a column named twice is read no further. A cell the plan
    reader leaves unread is neither taken as empty nor read, and a row whose first cell is unread may be F-n (plan_block);
    while a row's task is unread, no task is said to have no decision. told, a list, is given (task, decision) for each
    row as read here, None for what is unread, and (None, None) for a table read no further."""
    missing, numbers, decided = [], [], set()

    def untold(item):  # whether a line left unread may be this one
        return item in left or ('T-n' in left if re.fullmatch('[RST]-[0-9]+', item) else
                                'Task n' in left and PLAN_TASK_HEADING.match(item))

    for names, rows in tables:
        columns, twice = plan_header_columns(names, PLAN_FEEDBACK_COLUMNS)
        rows = [cells if cells[0] is None or re.fullmatch(r'F-[0-9]+', cells[0].strip()) else [None, *cells[1:]]
                for cells in rows if cells[0] is None or re.fullmatch(r'F-[0-9]+', PLAN_IGNORABLE.sub('', cells[0]).strip())]
        if 'feedback' not in columns or not rows:
            continue
        if twice:
            missing.extend(f'a table names its {kind} column twice' for kind in sorted(twice))
            if told is not None:
                told.append((None, None))
            decided.add(None)  # which tasks its rows are for is left open
            continue
        for cells in rows:
            row = {kind: '' if kind not in columns else None if cells[columns[kind]] is None
                   else ' '.join(PLAN_IGNORABLE.sub('', cells[columns[kind]]).split()) for kind in PLAN_FEEDBACK_COLUMNS}
            task = PLAN_TASK_HEADING.match(row['task'] or '')
            task = plan_task_name(task) + row['task'][task.end():] if task else row['task']
            decided.add(task)
            if told is not None:
                told.append((task, row['feedback']))
            if cells[0] is None:
                continue  # the plan reader names the line
            name = cells[0].strip()
            numbers.append(name)
            if task is not None and task not in tasks and not untold(task):
                missing.append(f'{name} names no task of this plan')
            if row['finding'] is not None and not plan_has_content(row['finding']):
                missing.append(f'{name} has no finding')
            if row['feedback'] is None:
                continue
            decision = PLAN_FEEDBACK.fullmatch(row['feedback'])
            if not decision:
                missing.append(f'{name} does not say none, or what it adds, tightens or loosens')
                continue
            lacking = [item for item in re.findall(r'[RS]-[0-9]+', decision.group(2) or '')
                       if item not in known and not untold(item)]
            if lacking:
                missing.append(f'{name} names a requirement or scenario this plan lacks: {", ".join(lacking)}')
            if (decision.group(1) or '').lower() in ('loosen', '放宽') and row['user'] is not None and \
                    not plan_agreed(row['user']):
                missing.append(f'{name} loosens {decision.group(2)} without the day the user agreed')
    missing.extend(f'{name} is written twice' for name in sorted(set(numbers), key=numbers.index) if numbers.count(name) > 1)
    if None not in decided:
        missing.extend(f'{name} has no feedback decision' for name in landed if name not in decided)
    return missing


def plan_agreed(text):
    """Whether a feedback row's User cell holds a day that exists and that the user agreed, as 2026-12-17 agreed."""
    found = PLAN_AGREED.fullmatch(text)
    try:
        return bool(found and date.fromisoformat(found.group(1)))
    except ValueError:
        return False


def plan_task_name(heading):
    """The name of a task written as a heading, from its match of PLAN_TASK_HEADING: Task N, Task N.M or 任务 N."""
    return ('Task ' if heading.group(1).lower() == 'task' else '任务 ') + heading.group(2)


def plan_task_sections(text, loose=None):
    """The tasks a page writes as headings at its top level, as the Superpowers writing-plans skill does: a heading
    that starts with Task N (or 任务 N) opens a task, which runs to the next heading of its level or above; a task
    opened under a deeper heading ends there too, and the task around it goes on after it. In a task, a line of a
    top-level paragraph written **Label:** value or **Label**: value gives the task's scenarios, first check, stage
    and gate or state. A heading the reader leaves out, inside a quote or list item, in HTML or a task heading written
    with formatting, may hold what follows, so no label or step is read up to the next heading of its level or above,
    or the next task heading the reader reads. Returns ([(name, row, state text)] for plan_trace, notes on labels left
    unread, the number of tasks in which a step to check off stands, for adopt: also one after such a heading, which
    may belong to the task or to that heading). loose, a list, is given the places in the first of those tasks whose
    Scenarios label is empty or is followed by a line that is neither blank, a label nor a heading: what GitHub shows
    of it may go on there."""
    native, lines = plan_native(text), plan_lines(text)
    stops, steps = native['stops'], native['steps'] | native['quoted_steps']
    tasks, open_, notes = [], [], []  # open_: the tasks holding this line, and the headings left out that may hold it
    for number in sorted(set(native['headings']) | set(native['text']) | steps | set(stops)):
        if number in native['headings']:
            level, title = native['headings'][number]
            open_ = [task for task in open_ if task[3] < level]
            task = PLAN_TASK_HEADING.match(title)
            after = title[task.end():] if task else ''
            if task and not (plan_runs_on(after) or PLAN_MAY_HIDE.match(after) or PLAN_IGNORABLE.match(after)):
                open_.append([plan_task_name(task), {}, '', level, False, {}, False])  # the line each label kind was given on; a loose Scenarios label
                tasks.append(open_[-1])
            elif plan_shows_task(title):  # GitHub shows a task heading, written with code, emphasis or a link
                open_.append([None, {}, '', level, False, {}, False])
                how = 'whose number goes on with a letter, digit or _' if plan_runs_on(after) else 'written with formatting'
                notes.append(f'line {number}: a task heading {how}, which the reader does not read; ' + PLAN_STOPPED)
        if number in stops:  # also a heading tag on the heading's own line
            open_.append([None, {}, '', stops[number], False, {}, False])
        if number in native['headings']:
            continue
        holding = [task for task in open_ if task[0]]
        if number in steps and holding:
            holding[-1][4] = True
        current = open_[-1] if open_ and open_[-1][0] and number not in steps else None
        if current is None:
            continue
        if number not in native['text']:
            continue
        line = lines[number - 1].lstrip(' \t')  # Markdown takes a paragraph line's indent off
        label = PLAN_TASK_LABEL.match(line)
        kind = plan_label_kind(label.group(1)) if label else None
        if kind is None or plan_marked_label(lines, number, True):
            if plan_marked_label(lines, number):
                notes.append(f'line {number}: {current[0]} has a label not written as **Label:** value, which is not '
                             'read')
        if kind is None or kind == 'requirement':
            continue
        value, reason = plan_cell((label.group(4) or '').strip())
        if reason:
            notes.append(f'line {number}: {current[0]} {label.group(1)} is not read: {reason}')
        if kind in current[5]:
            notes.append(f'line {current[5][kind]}: {current[0]} {label.group(1)} is given again on line {number}, '
                         'which the reader keeps instead')
        current[5][kind] = number
        if kind == 'state':
            current[2] = value
        else:
            current[1][kind] = value  # None when it is outside what the reader reads, as for a table cell
        if kind == 'scenario':
            after = lines[number] if number < len(lines) else ''
            current[6] = value == '' or bool(after.strip()) and not (
                PLAN_TASK_LABEL.match(after.lstrip(' \t')) or PLAN_ATX.match(after))
    if loose is not None:
        loose.extend(at for at, task in enumerate(tasks) if task[6])
    return [(name, row, state) for name, row, state, *_ in tasks], notes, sum(task[4] for task in tasks)


def plan_runs_on(after):
    """Whether a task's number goes on as another number or a word in the text after it, as in 1a: with a letter that
    has a capital or small form or modifies one, any Latin letter, a digit or other number, a combining mark or _."""
    kind = unicodedata.category(after[0]) if after else ''
    return after[:1] == '_' or kind[:1] in ('M', 'N') or kind in ('Lu', 'Ll', 'Lt', 'Lm') or \
        bool(after) and (after[0] in '\xaa\xba' or 'LATIN ' in unicodedata.name(after[0], ''))


def plan_label_kind(word):
    """What a task label names (scenario, first check, stage and gate, state or requirement), or None."""
    word = word.strip().lower()
    return next((kind for kind, words in PLAN_TASK_LABELS.items() if word in words), None)


def plan_marked_label(lines, number, broken=False):
    """Whether GitHub may show a task label at the start of this line of a paragraph, or after a <br> in it, written
    with any formatting other than **Label:** value: over the line and the two after it, the text it shows there, as
    plan_shown_text gives it, starts with a label and a colon, and what is written does not. Where a form the reader
    does not follow is open there, it is enough that the line starts so with all tags, targets and marks left out. With broken, only labels
    after a <br>."""
    if not re.search(r'[:：;]', ''.join(lines[number - 1:number + 2])):  # a ; may end a reference to a colon
        return False
    held = []
    for line in lines[number - 1:number + 2]:
        rest = plan_unwrapped(line)
        if not rest.strip(' \t') or held and plan_opener(rest):
            break
        held.append(rest)
    if len(held) > 1 and not plan_shown_text(held[0]).strip():  # a tag alone: the label, if any, starts below
        found = PLAN_LABEL_START.match(' '.join(' '.join(held[1:]).split()))
        return bool(not broken and found and plan_label_kind(found.group(1)))  # what is below looks plain there
    text = plan_without_code('\n'.join(held))
    open_, code = plan_settled(text)
    for start, end in reversed(code):  # code that goes on after a colon, such as `state: done`, is no label
        if re.search(r'[:：][`\s]*[^`\s]', text[start:end]):
            text = text[:start] + 'x' * (end - start) + text[end:]
    breaks = [0] + [found.end() for found in PLAN_LINE_BREAK.finditer(text) if '\n' not in text[:found.start()]]
    for at in breaks[1:] if broken else breaks:
        forms = [text[at:], plan_shown_text(PLAN_LINE_BREAK.sub(' ', text[at:]))]
        if open_ is not None:  # what would show there if every form closed: no tags, link targets or marks
            rough = re.sub(r'(?s)<!--.*?-->|<[^>]*>|\]\([^\n]*?\)|\]\[[^\]\n]*\]', ' ', html.unescape(text[at:]))
            forms.append(re.sub(r'[^\w:：]|_', ' ', rough))
        written, *shown = [bool(found and plan_label_kind(found.group(1))) for found in (
            PLAN_LABEL_START.match(' '.join(form.split())) for form in forms)]
        if any(shown) and (at or not written):
            return True
    return False


def plan_native(text):
    """A page as the whole-page plan reader reads it: only its top level. A quote, a list item, a footnote, HTML, a comment, a
    fence and indented code are read as blocks the reader does not look inside, their extent found as Markdown finds
    it, including a line that continues a paragraph lazily. Returns a dict:

    headings: {line: (level, title)} for the headings at the top level, written with # or underlined;
    text: {line: text} for the lines of top-level paragraphs, where a label may start: not the text of an underlined
    heading, a table row, or a line that starts inside a code span opened on a line above;
    steps: the lines of list items that are steps to check off, written - [ ] or - [x];
    quoted_steps: such lines inside a quote or footnote, which no task holds;
    tables: [(header line, delimiter line, row lines, whether the table starts a block of its own)];
    unread: [(line, what, where)] for each line inside a block the reader does not look inside that looks like a
    heading or a task label, where is 'a quote', 'a list item', 'a footnote', 'HTML', 'a comment' or 'indented code';
    stops: {line: level} for those that are headings GitHub shows inside a quote, list item or footnote or writes in HTML, after
    which the task a label belongs to is unknown."""
    lines = [] if '\x00' in text else plan_lines(text)  # a page with a NUL character is no Markdown to GitHub
    out = {'headings': {}, 'text': {}, 'steps': set(), 'tables': [], 'unread': [], 'quoted_steps': set()}
    paragraph, paragraphs, region, html_blocks = [], [], None, []  # html_blocks: [first line, last line]
    begun = 0  # the line the paragraph open in a quote or list item starts on
    stack = []  # the blocks open inside the quote or list item the line is in, as plan_enter keeps them
    lazies = []  # lazies: (number, line) for each line continuing a quoted or listed paragraph lazily
    contained = []  # (line, its text inside the quote or list item, where) for HTML there written over lines
    fed = [0, False]  # the last line of a table in a quote or list item, and whether it is a feedback table

    def unread(number, where, column=None, lazy=False, continuing=False, table=None):
        # the line below underlines this one only if it stays in the same quote or list item, since an underline
        # cannot continue a paragraph lazily; or if this line may be lazy, as it may then start a paragraph of its
        # own instead. HTML, comments and code hold no headings. table: whether a table is open in the quote or list
        # item, None where not followed; a line is a row only in one, or if the line below may make it a header
        below = lines[number] if number < len(lines) else ''
        inside = lazy or where == 'a quote' and re.match(r' {0,3}>', below) or where in ('a list item', 'a footnote') and \
            column is not None and plan_indent(below) >= column
        header = bool(inside and PLAN_DELIMITER_LINE.fullmatch(plan_unwrapped(below)))
        row, feedback = table is not False or header, header and not table and plan_feedback_names(plan_unwrapped(lines[number - 1]))
        if table:  # its first line here is the one under its delimiter row
            fed[:] = number, fed[1] if fed[0] == number - 1 else bool(plan_feedback_names(plan_unwrapped(lines[number - 3])))
            feedback = fed[1]
        what = plan_unread_kind(lines[number - 1], below if inside else '', row, 'RSTF' if feedback else 'RST')
        if continuing and what in PLAN_HEADING_KINDS and plan_unread_kind(lines[number - 1], '') not in PLAN_HEADING_KINDS:
            # the underline makes a heading of the whole paragraph, whose title starts where the paragraph does
            title = ' '.join(plan_unwrapped(text) for text in lines[begun - 1:number])
            what = 'a task heading' if plan_shows_task(title) else 'a heading'
        if what not in PLAN_HEADING_KINDS and plan_marked_label(lines, number):  # what may look like an ID, too
            what = 'a task label'
        if what:
            out['unread'].append((number, what, where))

    for number, line in enumerate(lines, 1):
        blank = not line.strip(' \t')
        if region and region[0] == 'fence':
            if not plan_fence_after(line, region[1]):
                region = None
            continue
        if region and region[0] == 'html':
            if not region[1] and blank:
                region = None
            else:
                if region[2] == 'HTML':
                    html_blocks[-1][1] = number
                unread(number, region[2])
                if region[1] and re.search(region[1], line):
                    region = None
            continue
        if region and region[0] == 'indented':
            if blank or plan_indent(line) >= 4:
                if not blank:
                    unread(number, 'indented code')
                continue
            region = None
        if region and region[0] == 'quote':
            if re.match(r' {0,3}>', line):
                quoted = re.sub(r'^ {0,3}> ?', '', line.expandtabs(4))
                if region[2]:
                    fence, held = plan_fence_line(quoted, region[2])
                    region = ('quote', False, fence)
                    if held:  # code in a fence is an example and is not named
                        continue
                stack, rest, what, open_ = plan_enter(stack, quoted, region[1])
                fence = plan_fence_after(rest, None) if what != 'lazy' and not isinstance(open_, tuple) else None
                if fence:
                    region = ('quote', False, (fence, tuple(stack)))
                    continue
                if plan_code(rest, open_):
                    region = ('quote', False, None)
                    unread(number, 'indented code')
                    continue
                contained.append((number, quoted, 'a quote'))
                region = ('quote', what == 'lazy' or plan_open_after(rest, open_, plan_above(contained, lazies)), None)
                if what == 'step':
                    out['quoted_steps'].add(number)
                continuing = open_ is True and not plan_opener(rest)
                begun = begun if continuing else number
                unread(number, 'a quote', continuing=continuing, table=open_ == 'table')
                continue
            if region[1] is True and not blank and not plan_opener(line) and plan_item_column(line) is None:
                unread(number, 'a quote', lazy=True, continuing=True, table=False)  # it continues the quoted paragraph lazily
                lazies.append((number, line))
                continue
            region = None
        if region and region[0] == 'list':
            _, column, open_, fence, where = region
            if blank and line and where == 'a footnote' and plan_indent(line) < column:
                region = None  # only an empty line, or one indented as far, keeps a footnote open
                continue
            if blank:  # HTML with an end of its own, such as a comment, runs over it
                region = ('list', column, open_ if isinstance(open_, tuple) and open_[1] else False, fence, where)
                stack = plan_kept(stack, line.expandtabs(4)[column:])[0] if line else stack
                continue
            if plan_indent(line) >= column:
                inner = line.expandtabs(4)[column:]
                if fence:
                    fence, held = plan_fence_line(inner, fence)
                    if held:  # code in a fence is an example and is not named
                        region = ('list', column, False, fence, where)
                        continue
                    open_ = False
                stack, rest, what, open_ = plan_enter(stack, inner, open_)
                fence = plan_fence_after(rest, None) if what != 'lazy' and not isinstance(open_, tuple) else None
                if fence:
                    region = ('list', column, False, (fence, tuple(stack)), where)
                    continue
                if plan_code(rest, open_):
                    region = ('list', column, False, None, where)
                    unread(number, 'indented code')
                    continue
                contained.append((number, inner, where))
                region = ('list', column, what == 'lazy' or plan_open_after(rest, open_, plan_above(contained, lazies)), None, where)
                if what == 'step':
                    out[plan_step_holder(stack, where)].add(number)
                continuing = open_ is True and not plan_opener(rest)
                begun = begun if continuing else number
                unread(number, where, column, continuing=continuing, table=open_ == 'table')
                continue
            if open_ is True and not plan_opener(line) and plan_item_column(line) is None:
                unread(number, where, column, lazy=True, continuing=True, table=False)  # it continues the item's paragraph
                lazies.append((number, line))
                continue
            region = None
        if region and region[0] == 'table':
            if not blank and not plan_opener(line) and plan_item_column(line) is None and \
                    plan_indent(line) < 4:  # any list marker and indented code end a table on GitHub
                region[1].append(number)
                continue
            region = None
        if blank:
            paragraph = []
            continue
        if paragraph:
            underline = PLAN_SETEXT.match(line)
            titled = paragraph[plan_definition_lines([lines[at - 1] for at in paragraph]):]  # not shown
            if underline and titled:
                out['headings'][titled[0]] = (1 if underline.group(1)[0] == '=' else 2,  # named by its first line
                                              ' '.join(lines[at - 1].strip() for at in titled))
                for at in paragraph:
                    out['text'].pop(at, None)
                paragraph = []
                continue
            header = lines[paragraph[-1] - 1]
            if '|' in header + line and PLAN_DELIMITER_LINE.fullmatch(line) and plan_indent(line) < 4 and \
                    plan_table_width(header) == plan_table_width(line):
                rows = []
                out['tables'].append((paragraph[-1], number, rows, len(paragraph) == 1))
                out['text'].pop(paragraph[-1], None)
                paragraph, region = [], ('table', rows)
                continue
            if not plan_opener(line):
                paragraph.append(number)
                paragraphs[-1].append((number, line))
                out['text'][number] = line
                continue
            paragraph = []
        if plan_indent(line) >= 4:
            region = ('indented',)
            unread(number, 'indented code')
            continue
        atx = PLAN_ATX.match(line)
        if atx:
            out['headings'][number] = (len(atx.group(1)), (atx.group(2) or '').strip())
            continue
        if PLAN_BREAK.match(line):
            continue
        fence = plan_fence_after(line, None)
        if fence:
            region = ('fence', fence)
            continue
        end = plan_html_start(line, False)
        if end is not None:
            where = 'a comment' if re.match(r' {0,3}<!--', line) else 'HTML'
            if where == 'HTML':
                html_blocks.append([number, number])
            unread(number, where)
            start = line.index('<') + 2
            if not (end and re.search(end, line[start:])):
                region = ('html', end, where)
            continue
        if re.match(r' {0,3}>', line):
            quoted = re.sub(r'^ {0,3}> ?', '', line.expandtabs(4))
            stack, rest, what, _ = plan_enter([], quoted, False, 1)
            begun = number
            fence = plan_fence_after(rest, None)
            region = ('quote', not fence and plan_open_after(rest, False), (fence, tuple(stack)) if fence else None)
            if what == 'step':
                out['quoted_steps'].add(number)
            if plan_code(rest, False):
                unread(number, 'indented code')
            elif not fence:
                contained.append((number, quoted, 'a quote'))
                unread(number, 'a quote', table=False)
            continue
        item = plan_item(line)
        if item:
            where, column = ('a footnote', 4) if item[0] == PLAN_NOTE else ('a list item', item[0])
            stack, rest, what, _ = plan_enter([], line, False)
            begun = number
            stack = stack[1:]  # the blocks inside this item or footnote
            fence = plan_fence_after(rest, None)
            region = ('list', column, not fence and plan_open_after(rest, False), (fence, tuple(stack)) if fence else None, where)
            if what == 'step':
                out[plan_step_holder(stack, where)].add(number)
            if plan_code(rest, False):
                unread(number, 'indented code')
                continue
            if not fence:
                contained.append((number, item[1], where))
            unread(number, where, column, table=False)
            continue
        paragraph = [number]
        paragraphs.append([(number, line)])
        out['text'][number] = line
    heads = set()  # headings written in HTML, which stop reading too
    blocks = [(list(range(first, last + 1)), lines[first - 1:last], 'HTML') for first, last in html_blocks]
    covered = set()  # the lines of HTML and comments inside quotes and list items
    blocks += plan_contained_html(contained, covered)
    for numbers, texts, where in blocks:  # a heading or a first cell written over lines, named where its text starts
        block, noted = '\n'.join(texts), set(out['unread'])
        for offset, what in plan_html_shown(block):
            number = numbers[block.count('\n', 0, offset)]
            heads |= {number} if what in PLAN_HEADING_KINDS and where == 'HTML' else set()
            if (number, what, where) not in noted:
                out['unread'].append((number, what, where))
    groups = paragraphs + [[(at, lines[at - 1])] for _, _, held, _ in out['tables'] for at in held] + \
        [[(at, lines[at - 1])] for at in out['headings']]  # a row and a heading's own line stand alone
    last = None
    for number, text in sorted([(n, content) for n, content, _ in contained if n not in covered] + lazies):
        if number - 1 != last:  # lines in a quote or list item, or continuing one lazily, go together up to a blank one
            groups.append([])
        groups[-1].append((number, text))
        last = number if text.strip(' \t') else None
    written = {}  # those lines with nothing in code taken for markup; a line of an HTML block holds no code
    for group in groups:  # a heading tag inside a paragraph, row, heading, quote or list item, outside code spans
        block = plan_without_code('\n'.join(text for _, text in group))
        written.update(zip((number for number, _ in group), block.split('\n')))
        for offset, what in plan_html_shown(block, inline=True):
            number = group[block.count('\n', 0, offset)][0]
            heads |= {number} if what in PLAN_HEADING_KINDS else set()
            out['unread'].append((number, what, 'HTML'))
    out['unread'] = sorted(set(out['unread']))
    out['stops'] = {number: plan_stop_level(lines, number, written.get(number, lines[number - 1]))
                    for number, what, where in out['unread']
                    if what in PLAN_HEADING_KINDS and (where in PLAN_HEADED_BLOCKS or number in heads)}
    for paragraph in paragraphs:
        defined = plan_definition_lines([text for _, text in paragraph])
        block = '\n'.join(text.lstrip(' \t') for _, text in paragraph[defined:])
        left = plan_settled(block)[0]
        left = len(paragraph) if left is None else defined + block.count('\n', 0, left) + 1
        for held, where in ((paragraph[:defined], 'a link reference definition'),  # which GitHub does not show
                            (paragraph[left:], 'a paragraph after a code span, link or tag left open')):
            for number, text in held:
                out['text'].pop(number, None)
                what = plan_unread_kind(text)
                if what not in PLAN_HEADING_KINDS and plan_marked_label(lines, number):
                    what = 'a task label'
                if what:
                    out['unread'].append((number, what, where))
    return out


def plan_stop_level(lines, number, text):
    """The highest level (1 to 6, 1 the highest) of the headings a line may show inside a quote or list item or in HTML;
    1 where none is written on the line or under it, as for a tag begun on a line above. text: the line as
    plan_without_code gives it, or as written where it is HTML."""
    text = plan_unwrapped(text)
    levels = [int(level) for level in re.findall(r'<[hH]([1-6])(?=[\s/>]|$)', text)]
    atx = re.match(r'(#{1,6})(?:[ \t]|$)', text)
    levels += [len(atx.group(1))] if atx else []
    below = PLAN_SETEXT.match(plan_unwrapped(lines[number])) if number < len(lines) else None
    levels += [1 if below.group(1)[0] == '=' else 2] if below and not atx else []
    return min(levels, default=1)


def plan_kept(stack, rest):
    """Which of the blocks in stack, as plan_enter keeps them, a line stays in, and its text inside those."""
    kept = []
    for column in stack:
        if column is None:
            quote = re.match(r' {0,3}>[ \t]?', rest)
            if not quote:
                break
            rest = rest[quote.end():]
        else:
            width = 4 if column == PLAN_NOTE else column
            if plan_indent(rest) < width and (column == PLAN_NOTE or rest.strip(' \t')):
                break  # a line of white space ends a footnote, but not a list item
            rest = rest.expandtabs(4)[width:]
        kept.append(column)
    return kept, rest


def plan_step_holder(stack, where):
    """Where plan_native keeps a step: apart when a quote or footnote holds it, which is no text of a task."""
    return 'quoted_steps' if where == 'a footnote' or None in stack or PLAN_NOTE in stack else 'steps'


def plan_enter(stack, inner, open_, opened=0):
    """Follow one line of a quote or list item into the quotes and list items nested in it, as Markdown does. stack:
    those open before the line, outermost first, None for a quote, PLAN_NOTE for a footnote and the content column for a list item; inner: the
    line inside the outer block; open_: as plan_open_after gives it. Returns (the stack after the line, the text inside
    them all, 'step' for a step to check off, 'lazy' for a line that continues a paragraph of a block it leaves, else
    None, and open_ for that text: False where the line leaves or enters a block). opened: the blocks opened on the line
    before inner."""
    kept, rest = plan_kept(stack, inner)
    if len(kept) < len(stack):
        if open_ is True and rest.strip(' \t') and not plan_opener(rest) and plan_item_column(rest) is None:
            return stack, rest, 'lazy', open_
        open_ = False
    while not isinstance(open_, tuple) and not PLAN_BREAK.match(rest):
        quote = re.match(r' {0,3}>[ \t]?', rest)
        if quote:
            rest, open_, opened = rest[quote.end():], False, opened + 1
            kept.append(None)
            continue
        item = plan_item(rest)
        if not item or open_ is True and not plan_opener(rest):
            break
        bullet, (column, inside) = rest.lstrip(' ')[0] in '-*+', item
        if opened >= PLAN_NEST:  # GitHub still gives the item around it a checkbox written here
            return kept, rest, 'step' if opened == PLAN_NEST and kept and kept[-1] not in (None, PLAN_NOTE) and bullet and plan_step(inside) \
                else None, False
        rest, open_, opened = inside, False, opened + 1
        kept.append(column)
        if bullet and plan_step(rest):
            return kept, rest, 'step', open_
    return kept, rest, None, open_


def plan_step(text):
    """Whether GitHub gives a list item that starts with this text a checkbox: [ ] or [x] with white space and more text
    after it on the line, also where an escape or a character reference writes a part of it."""
    text = re.sub(r'\\([\[\]])', r'\1', PLAN_ENTITY.sub(lambda found: html.unescape(found.group(0)), text))
    return bool(PLAN_STEP.match(text))


def plan_item(line):
    """For a line that starts a list item or a footnote, (the column the item's content starts at, or PLAN_NOTE, and
    the text in it), else None. A footnote holds the lines under it that are indented four columns."""
    expanded = line.expandtabs(4)
    note = PLAN_FOOTNOTE.match(expanded)
    if note:
        return PLAN_NOTE, expanded[note.end():]
    column = plan_item_column(line)
    return None if column is None else (column, expanded[column:])


def plan_item_column(line):
    """The column a list item's content starts at, when a line starts one, else None."""
    item = PLAN_NATIVE_ITEM.match(line)
    if not item:
        return None
    expanded = line.expandtabs(4)
    marker = plan_indent(line) + len(item.group(1))
    after = len(expanded[marker:]) - len(expanded[marker:].lstrip(' '))
    return marker + 1 if not expanded[marker:].strip(' \t') or after >= 5 else marker + after


def plan_fence_line(inner, state):
    """For a line of the quote or list item a fence is in: (the fence state after it, whether
    the line is part of the fence). The fence ends at its closing line, and before a line that leaves a quote or
    list item nested around it."""
    fence, nest = state
    for column in nest:
        if column is None:
            if not re.match(r' {0,3}>', inner):
                return None, False
            inner = re.sub(r'^ {0,3}>[ \t]?', '', inner, count=1)
            continue
        expanded, column = inner.expandtabs(4), 4 if column == PLAN_NOTE else column
        if not expanded.strip(' \t'):
            return state, True
        if plan_indent(expanded) < column:
            return None, False
        inner = expanded[column:]
    if not inner.strip(' \t'):
        return state, True
    fence = plan_fence_after(inner, fence)
    return ((fence, nest) if fence else None), True


def plan_definition_lines(texts):
    """How many of a paragraph's lines, given as their texts, the link reference definitions at its start take up;
    GitHub does not show them. A definition may run over lines, as CommonMark allows."""
    joined, at, used = '\n'.join(text.lstrip(' \t') for text in texts) + '\n', 0, 0
    while True:
        end = plan_definition_end(joined, at)
        if end is None:
            return used
        used, at = used + joined.count('\n', at, end), end


def plan_definition_end(text, at):
    """Where a link reference definition starting at a line of text ends, after the line ending it ends on, or None
    when none starts there. A footnote starts a block of its own, so a [^ here is part of a definition's name."""
    label = re.compile(r'\[((?:[^\[\]\\]|\\[\s\S]){0,1000})\]:').match(text, at)
    if not label or not label.group(1).strip(' \t\n\r\f\v') or \
            len(label.group(1).encode('utf-8', 'replace')) > 1000:  # GitHub counts bytes, each backslash too
        return None
    start = re.compile(r'[ \t]*\n?[ \t]*').match(text, label.end()).end()
    if text.startswith('<', start):
        angle = re.compile(r'<(?:[^<>\n\\]|\\.)*>').match(text, start)
        if not angle:
            return None
        end = angle.end()
    else:
        end, depth = start, 0  # GitHub ends a destination at a ) it did not open, and takes one left open
        while end < len(text) and ord(text[end]) > 0x20:  # only ASCII white space and controls end it
            if text[end] == '\\' and end + 1 < len(text) and ord(text[end + 1]) > 0x20:
                end += 2
                continue
            if text[end] == ')' and not depth:
                break
            depth += {'(': 1, ')': -1}.get(text[end], 0)
            if depth > 32:  # as deep as cmark-gfm goes
                return None
            end += 1
        if end == start:
            return None
    gap = re.compile(r'[ \t]*\n?[ \t]*').match(text, end).end()
    title = re.compile(r'"(?:[^"\\]|\\[\s\S])*"|\'(?:[^\'\\]|\\[\s\S])*\'|\((?:[^()\\]|\\[\s\S])*\)').match(text, gap) \
        if gap > end else None
    after = re.compile(r'[ \t]*\n').match(text, title.end()) if title else None
    if after:
        return after.end()
    after = re.compile(r'[ \t]*\n').match(text, end)  # without a title, which then starts a paragraph
    return after.end() if after else None


def plan_fence_after(inner, fence):
    """The fence still open after a line (inner, without the markers of the quote or list item it is in): the
    marker of the fence it opens or stays in, or None once it closes one or when it holds no fence."""
    found = PLAN_FENCE.match(inner.lstrip(' ')) if plan_indent(inner) < 4 else None
    if fence:
        closes = found and found.group(1)[0] == fence[0] and len(found.group(1)) >= min(len(fence), 255) and \
            not found.group(2).strip(' \t')
        return None if closes else fence
    return found.group(1) if found and not (found.group(1)[0] == '`' and '`' in found.group(2)) else None


def plan_shown_text(text):
    """Roughly the text GitHub shows for a line of inline Markdown: a link in a plain form gives its text and an image
    nothing, tags and the marks of code, emphasis and strikethrough are left out, and escapes and character references
    are undone. A character in code that would be markup outside it is given as a full stop. Any white space but a
    line's end is given as a space, and a character that takes no room is left out.
    For a text plan_settled finds something left open in, it may be wrong."""
    text = plan_without_code(text)
    closed = text.rfind('-->') + 3 if '-->' in text else 0  # a <!-- after the last --> opens no comment
    text = re.sub(r'<!--.*?-->', '', text[:closed], flags=re.S) + text[closed:]
    text = re.sub(r'(?<!\\)' + PLAN_PLAIN_LINK,
                  lambda link: '' if link.group(0).startswith('!') else link.group(1), text)
    text = plan_without_tags(text)
    text = re.sub(r'(?<!\\)[*_`~]', '', text)
    text = re.sub(r'(?<!\\)' + PLAN_ENTITY.pattern, lambda found: html.unescape(found.group(0)), text)
    return re.sub(r'[^\S\n]', ' ', PLAN_IGNORABLE.sub('', re.sub(r'\\(.)', r'\1', text)))


def plan_without_tags(text):
    """The text without what PLAN_TAG_TEXT finds, each part of it looked through once: a < that opens no tag is not
    followed again from the next one, as the pattern alone would do."""
    kept, start, unclosed = [], 0, set()  # unclosed: places from which no > ends a tag
    for opening in re.finditer('<', text):
        if opening.start() < start:
            continue
        at, passed = opening.end(), [opening.start()]
        while at not in unclosed:
            part = PLAN_TAG_PART.match(text, at)
            if not part:
                break
            passed.append(at)
            at = part.end()
        if text[at:at + 1] == '>' and at not in unclosed:
            kept.append(text[start:opening.start()])
            start = at + 1
        else:
            unclosed.update(passed)
    return ''.join(kept) + text[start:]


def plan_settled(text):
    """Where the first inline form the reader does not follow opens in a paragraph's text, or None, and the code spans
    before it, those in a link's text included, as [(start, end)]. The reader follows only escapes and the code spans,
    links, brackets, tags, comments and autolinks written in a plain form on one line. Any other backtick, [ or < that
    a later one, ] or > may close may open a form that hides or shows what is on later lines, so the reader reads none
    of them, and names what may show. So does a start written like a link reference definition, which the caller takes off where it reads one."""
    if re.match(r'[ \t]*\[[^\[\]]*\]:', text):
        return 0, []
    code, index, plain = [], 0, 0
    while index < len(text):
        tag = PLAN_TAG.match(text, index)
        found = PLAN_SETTLED.match(text, index) or (tag if tag and '\n' not in tag.group(0) else None)
        address = PLAN_BARE_ADDRESS.match(text, index) if index >= plain else None
        plain = address.end() if address else plain  # an address that starts inside another ends where that one does
        if address and address.group(1) or found and text[index] in '![' and \
                any(address.group(1) for address in PLAN_BARE_ADDRESS.finditer(found.group(0))):
            return index, code
        if found:
            if text[index] == '`':
                code.append(found.span())
            elif text[index] in '![':  # a link's text and a title hold no backtick outside code
                code += [(index + span.start(), index + span.end()) for span in re.finditer('`[^`]+`', found.group(0))]
            index = found.end()
        elif (text[index] in '`[' or re.match(r'<[A-Za-z/!?]', text[index:index + 2])) and \
                {'`': '`', '[': ']', '<': '>'}[text[index]] in text[index + 1:]:
            return index, code
        else:
            index += 1
    return None, code


def plan_shows_task(text):
    """Whether a heading's text may show as Task N: it does as plan_shown_text gives it, or it holds a digit and a
    form the reader does not follow."""
    return bool(PLAN_TASK_HEADING.match(plan_shown_text(text).strip())
                or plan_settled(text)[0] is not None and re.search('[0-9]', text))


def plan_indent(line):
    """The columns of white space a line starts with, a tab reaching the next multiple of four."""
    expanded = line.expandtabs(4)
    return len(expanded) - len(expanded.lstrip(' '))


def plan_opener(line):
    """Whether a line starts a block that ends a paragraph before it, also one continued lazily inside a quote or a
    list item: a heading written with #, a thematic break, a fence, a quote, a footnote, HTML other than a lone tag, or a list
    item that has content and, if numbered, is numbered 1."""
    item = PLAN_NATIVE_ITEM.match(line)  # each form below starts within three columns of indent
    return bool(PLAN_ATX.match(line) or PLAN_BREAK.match(line) or plan_fence_after(line, None)
                or re.match(r' {0,3}>', line) or PLAN_FOOTNOTE.match(line) or plan_html_start(line, True) is not None
                or item and line[item.end():].strip(' \t')
                and (not item.group(1)[0].isdigit() or int(item.group(1)[:-1]) == 1))


def plan_html_start(line, interrupting):
    """How the HTML block a line starts ends: a pattern its last line holds, '' for one that runs to a blank line, or
    None when the line starts none. A lone tag starts one only where it does not interrupt a paragraph."""
    for start, end in ((r'<(?:script|pre|style|textarea)(?:[ \t\v\f>]|$)', r'(?ai)</(?:script|pre|style|textarea)>'),
                       (r'<!--', '-->'), (r'<\?', r'\?>'), (r'<![A-Za-z]', '>'), (r'<!\[CDATA\[', r'\]\]>')):
        if re.match(r' {0,3}' + start, line, re.I | re.A):  # only ASCII letters make a tag name, as ſ is no s
            return end
    if PLAN_HTML_BLOCK.match(line) or not interrupting and PLAN_HTML_LINE.match(line):
        return ''
    return None


def plan_above(contained, lazies=()):
    """The text of the line above in the same quote or list item, from contained as plan_native keeps it, or ''. A line
    above that continued the paragraph lazily, from lazies, counts too: it may be a table's header."""
    if lazies and lazies[-1][0] == contained[-1][0] - 1:
        return lazies[-1][1]
    return contained[-2][1] if len(contained) > 1 and contained[-2][0] == contained[-1][0] - 1 and \
        contained[-2][2] == contained[-1][2] else ''


def plan_open_after(inner, was_open, above=''):
    """Whether the paragraph a quote or list item ends with is still open after a line of it (inner, the text
    inside every quote and list item, as plan_enter gives it), so that the next line may continue it lazily. Kept open where unsure, so a
    line the reader is unsure of is left unread and named rather than read. Inside HTML it gives ('html', how the
    HTML ends, as plan_html_start gives it): HTML is no paragraph, so no line continues it lazily. A delimiter row
    under a one-line paragraph (above) of as many cells makes it a table, and it gives 'table': a table is no
    paragraph either, and runs to a blank line or the start of another block."""
    rest = inner.lstrip(' \t')
    if isinstance(was_open, tuple):  # HTML runs to a blank line, or to the line holding its end
        return False if was_open[1] and re.search(was_open[1], rest) or not was_open[1] and not rest.strip(' \t') \
            else was_open
    if rest and plan_indent(inner) >= 4:
        return was_open  # more text of the paragraph, or code
    if not rest.strip(' \t') or PLAN_ATX.match(rest) or PLAN_BREAK.match(rest) or plan_fence_after(rest, None):
        return False
    header = plan_unwrapped(above)
    if was_open is True and '|' in header + rest and PLAN_DELIMITER_LINE.fullmatch(rest) and \
            plan_table_width(header) == plan_table_width(rest):
        return 'table'
    if was_open and was_open != 'table' and PLAN_SETEXT.match(rest):
        return False  # it underlines the paragraph, which is then a heading
    end = plan_html_start(rest, was_open)
    if end is not None:
        return False if end and re.search(end, rest[rest.index('<') + 2:]) else ('html', end)
    return 'table' if was_open == 'table' else True  # a table, too, takes each line until a blank one


def plan_code(rest, open_):
    """Whether a line of a quote or list item is indented code: rest and open_ as plan_enter gives them."""
    return open_ in (False, 'table') and bool(rest.strip(' \t')) and plan_indent(rest) >= 4


def plan_table_width(line):
    """The number of cells GitHub reads in a table row: the outer pipes may be left out, and an escaped pipe parts
    no cells. Other white space before the first pipe or after the last, such as a no-break space, is a cell. A pipe
    alone is no row: it has none."""
    row = line.lstrip(' \t').rstrip(' \t\v\f').removeprefix('|')
    if not row:
        return 0
    row = row[:-1] if row.endswith('|') and not row.endswith('\\|') else row
    return len(re.split(r'(?<!\\)\|', row))


def plan_unwrapped(line):
    """The line without its indent, list markers, quote markers and footnote names."""
    rest = line.expandtabs(4).lstrip(' ')
    while True:
        prefix = PLAN_ITEM_PREFIX.match(rest) or re.match(r'>[ \t]?', rest) or PLAN_FOOTNOTE.match(rest)
        if not prefix or not prefix.end():
            return rest
        rest = rest[prefix.end():].lstrip(' ')


def plan_unread_kind(line, below='', row=True, kinds='RST'):
    """'a task heading', 'a heading' or 'a T-n row' (for any requirement, scenario or task ID) when a line looks like
    one under any indent, list markers and quote markers, or is text that the line below underlines, else None. row:
    whether the line may be a table's row, which a pipe parts into cells, also in a link; outside a table a line is no
    row. kinds holds the letters of the IDs a row may have. Labels are found by plan_marked_label, headings and IDs written in HTML by plan_html_shown. Used on the lines
    the reader does not read, where GitHub may still show one."""
    rest = plan_unwrapped(line)
    if rest.strip() and not PLAN_SETEXT.match(rest) and not PLAN_BREAK.match(rest) and \
            PLAN_SETEXT.match(plan_unwrapped(below)):
        return 'a task heading' if plan_shows_task(rest) else 'a heading'
    atx = re.match(r'#{1,6}(?:[ \t]+(.*)|$)', rest)
    if atx:
        return 'a task heading' if plan_shows_task(atx.group(1) or '') else 'a heading'
    shown = plan_first_id(rest, kinds) if row else None  # also a row without pipes, which a table takes after its divider
    return f'a {shown} row' if shown else None


def plan_without_code(text):
    """Text in which no code span that plan_settled follows holds a tag, a character reference, a link, an image or a
    mark of emphasis: each character of those there is a full stop, which shows as text too. All offsets are kept."""
    for start, end in plan_settled(text)[1]:
        text = text[:start] + re.sub(r'[<>&*_~\\\[\]]', '.', text[start:end]) + text[end:]
    return text


def plan_contained_html(contained, covered=None):
    """The HTML blocks inside quotes and list items, from [(line, text inside the block, where)] in page order, as
    [(lines, texts without nested markers, where)]. A comment shows nothing and is left out. Each line in a block or a
    comment is added to covered, when given."""
    blocks, current, end, quotes = [], None, None, 0
    for number, text, where in contained:
        if current:  # a later line loses only the quote markers and indent of the block's first line
            rest = text
            for _ in range(quotes):
                rest = re.sub(r'^ {0,3}>[ \t]?', '', rest, count=1)
            rest = rest.lstrip(' \t')
            if where != current[2] or not end and (number != current[0][-1] + 1 or not rest.strip(' \t')):
                current = None  # HTML with an end of its own, such as a comment, runs over blank lines
        if current:
            current[0].append(number)
            current[1].append(rest)
            covered.add(number) if covered is not None else None
        else:
            rest = plan_unwrapped(text)
            quotes = re.sub(r'\[\^[^\]]*\]:', '', text[:len(text) - len(rest)]).count('>')
            end = plan_html_start(rest, False)
            if end is None:
                continue
            current = ([number], [rest], where)
            covered.add(number) if covered is not None else None
            if not re.match(r' {0,3}<!--', rest):  # a comment is followed to its end, and shows nothing
                blocks.append(current)
        if end and re.search(end, rest):
            current = None
    return blocks


def plan_html_shown(block, inline=False):
    """What a block of HTML may show that the reader names, as [(offset, what)], what as plan_unread_kind gives it:
    each heading tag, also over lines or left unclosed, at its text; and each line whose text, outside tags, shows a
    requirement, scenario or task ID, at the line's start. Inline, where the block is Markdown that holds HTML, only an
    ID after a table cell's tag counts, and the marks of emphasis, code, escapes and links are no text. HTML is not parsed further, so a heading tag in an
    attribute or a comment is named too: the reader may name more than GitHub shows, never less."""
    found = []
    heading_tag = r'<h([1-6])(?=[\s/>])' + PLAN_TAG_TEXT[1:]  # its attributes, a > in a quoted value ending none
    heading = re.compile(heading_tag + r'(.*?)(?:</h\1\s*>|(?=<h[1-6](?=[\s/>]|$))|\Z)', re.I | re.S)
    # a heading left unclosed ends where the next one starts; looked for again with no tag in a comment or a quoted value
    closed = block.rfind('>') + 1  # a comment and a tag end with >: after the last one none is looked for
    plain = re.sub(r'(?s)<!--.*?-->|' + PLAN_TAG_TEXT, lambda tag: tag.group(0)[0] + re.sub(
        '<', ' ', tag.group(0)[1:]) if not tag.group(0).startswith('<!--') else ' ' * len(tag.group(0)), block[:closed]) + block[closed:]
    for heading in [*heading.finditer(block), *(heading.finditer(plain) if plain != block else [])]:
        titles = [' '.join(plan_shown_text(PLAN_LINE_BREAK.sub(' ', title)).split())  # HTML ends a number without ;
                  for title in (heading.group(2), html.unescape(heading.group(2)))]
        found.append((heading.start(2) + len(heading.group(2)) - len(heading.group(2).lstrip()),
                      'a task heading' if any(map(PLAN_TASK_HEADING.match, titles)) else 'a heading'))
    text, at = [], []  # the block's text as shown, and the offset in the block each character comes from
    # a > in a comment or a quoted value ends no tag
    cell = re.search(r'(?i)<t[dh](?=[\s/>]|$)', block) if inline else None
    marks = r'\]\([^()\n]*\)|\]\[[^\[\]\n]*\]|[\[\]*_~`\\]|' if inline else ''
    pieces = marks + r'<!--.*?-->|' + PLAN_TAG_TEXT + r'|<[^>]*>?|&#?\w+;?|' + (r'[^<&\[\]*_~`\\]+' if inline else r'[^<&]+') + '|&'  # HTML ends a number without ;
    for piece in re.compile(pieces, re.S).finditer(block, cell.start() if cell else 0) if cell or not inline else []:
        if inline and piece.group(0)[0] in '[]*_~`\\':
            continue
        if piece.group(0).startswith('<'):  # a block or cell ends the text, formatting joins it, also over lines
            if re.match(r'</?(?:t[dhr]|th(?:ead)?|tbody|tfoot|table|caption|br|p|div|li|[uod]l|d[td]|h[1-6])(?=[\s/>]|$)',
                        piece.group(0), re.I):
                text.append(' '), at.append(piece.start())
            continue
        shown = PLAN_IGNORABLE.sub('', html.unescape(piece.group(0)) if piece.group(0).startswith('&') else piece.group(0))
        text += shown
        at += [piece.start() + min(index, len(piece.group(0)) - 1) for index in range(len(shown))]  # within a reference
    for shown in re.finditer(r'(?<![\w-])[RST]-[0-9]+(?![\w-])', ''.join(text)):
        start = block.rfind('\n', 0, at[shown.start()]) + 1  # named on the line its first character is written on
        found.append((start, f'a {shown.group(0)} row'))
    return found


def plan_shown_names(header, known):
    """{index: name} for the cells of a table's header line that GitHub shows as a name the pattern known finds, also
    when a name is outside what the plan subset reads, such as one in bold."""
    names = {}
    for at, cell in enumerate(re.split(r'(?<!\\)\|', header.strip().removeprefix('|'))):
        raised = plan_shown_text(re.sub(r'(?i)<sup>[^<]*</sup>', '', plan_without_footnotes(cell)))  # a footnote's mark is none of it
        found = known.fullmatch(plan_without_notes(raised))
        names.update({at: found.group(1)} if found else {})
    return names


def plan_feedback_names(header):
    """{index: name} for the cells of a table's header line that GitHub shows as a column of a feedback table, also when
    a name is outside what the plan subset reads, such as one in bold; empty unless Feedback or 反哺 is among them."""
    names = plan_shown_names(header, PLAN_FEEDBACK_NAME)
    return names if 'feedback' in plan_header_columns(names.values(), PLAN_FEEDBACK_COLUMNS)[0] else {}


class PlanHeader(list):
    """A table's column names as plan_block gives them, with veiled: {index: name} for the cells outside the subset, ''
    in the list, that GitHub shows as the name of a column the plan is read by. Such a column is there and not read."""

    def __init__(self, names, veiled):
        super().__init__(names)
        self.veiled = veiled


def plan_veiled(names):
    """(the names with those GitHub shows of a column whose header cell is outside the subset, the places of these).
    Beside a column of the same kind whose name is read, such a cell counts for nothing: the plan is read by the name
    that is read, as it is without the other."""
    read = set(plan_header_columns(names, PLAN_GAP_COLUMNS)[0])
    veiled = {at: name for at, name in getattr(names, 'veiled', {}).items()
              if not read & set(plan_header_columns([name], PLAN_GAP_COLUMNS)[0])}
    return [veiled.get(at, name) for at, name in enumerate(names)], set(veiled)


def plan_maybe_id(cell, kinds, apart=False):
    """The first match of PLAN_MAYBE_ID in the cell, or None, the cell looked through once: where a letter and a mark
    after it lead to no ID, those further on lead to none either. apart: no letter or digit may stand before it, as in PDF."""
    digits = [found.end() for found in re.finditer('[0-9]+', cell)]
    maybe, marked = (re.compile(form.format(kinds)) for form in (PLAN_MAYBE_ID, r'(?:[{}]|&#?\w+;)[^\w\s|-]'))
    for start in re.finditer(rf'(?<![^\W_])[{kinds}&]' if apart else rf'[{kinds}&]', cell) if digits else ():
        found = maybe.match(cell, start.start(), digits[-1])
        if found or marked.match(cell, start.start()):
            return found
    return None


def plan_without_footnotes(cell):
    """The cell without the marks of footnotes, such as [^1]; one in code is text."""
    marks = [*re.finditer(r'(?<!\\)\[\^[^\[\]\s]+\]', plan_without_code(cell))]
    parts = zip([0, *(mark.end() for mark in marks)], [*(mark.start() for mark in marks), len(cell)])
    return ''.join(cell[start:end] for start, end in parts).strip()


def plan_first_id(line, kinds='RST', apart=False):
    """The requirement, scenario or task ID a table row shows in its first cell, its outer pipe written or not, or
    None; also when the cell is outside what the plan subset reads, such as an ID in bold. A cell that may show an ID
    through a form the reader does not follow gives the ID as written, or T-n. An ID with a footnote mark counts. apart: as in plan_maybe_id. kinds holds the letters of the IDs."""
    cell = re.split(r'(?<!\\)\|', line.strip().removeprefix('|'))[0].strip()
    for text in dict.fromkeys([cell, plan_without_footnotes(cell)]):
        shown = plan_cell(text)[0]
        shown = PLAN_IGNORABLE.sub('', plan_shown_text(text) if shown is None else shown).strip()
        if re.fullmatch(rf'[{kinds}]-[0-9]+', shown):
            return shown
        maybe = plan_maybe_id(text, kinds, apart) if plan_settled(text)[0] is not None else None
        if maybe:
            return maybe.group(0) if re.fullmatch(rf'[{kinds}]-[0-9]+', maybe.group(0)) else 'T-n'
    return None


PLAN_RECORD = re.compile(r': failed at ([0-9a-f]{7,40})(?:, passed at ([0-9a-f]{7,40}))?$')  # where a first check ran
PLAN_MARK = re.compile('(?i:TBD|TBA|TODO)')  # a word that stands for an answer still to come
PLAN_MARK_WORDS = re.compile(  # a mark of its own, or words that . / and - join into one name, path or date
    r'(?<!等)待[定补]|…|[A-Za-z0-9_]+(?:[./-]+[A-Za-z0-9_]+)*|\.{3}')
PLAN_WHEN, PLAN_THEN, PLAN_THE, PLAN_SHALL = (re.compile(rf'(?<![A-Za-z]){word}(?![A-Za-z])')
                                              for word in ('WHEN', 'THEN', 'THE', 'SHALL'))
PLAN_CLAUSE = re.compile(PLAN_WHEN.pattern + r'\W*\w.*?' + PLAN_THEN.pattern + r'\W*\w.*', re.DOTALL)  # words after each
PLAN_GAP_COLUMNS = dict(PLAN_COLUMNS, requirements=PLAN_REQUIREMENTS_NAMES, **PLAN_TRACE_COLUMNS)
PLAN_HISTORY_SECONDS = 15  # for all the questions one run of check asks Git about the revisions plans record
PLAN_GAPS_SCOPE = ('What the rows of a plan lack that their shape does not show (R-23), under gaps: an acceptance that is '
                   'not WHEN … THEN … or WHEN … THE … SHALL …, a placeholder left in a cell, a requirement or scenario no '
                   'task names, a scenario that writes its when or its 假如 or 那么 more or less than once, a revision of a '
                   'first check that is not in the history of HEAD, a failure not before its pass, and in a marked plan a '
                   'scenario that came after the failing check without a feedback row of the task that adds it, said '
                   'only where the plan then can be compared for sure. Text '
                   'between 「 and 」 is an example and is not read. Reported only: the exit code and ready do not depend '
                   'on them. unchecked says what was not looked at and why. A named page is asked no more than its rows '
                   'and the revisions show.')
PLAN_GAPS_GATE = ('no gap is listed while the plan holds lines outside the plan subset (problems): put those right first, '
                  'then the rest is looked at')
PLAN_COUNTER_WORD = re.compile(r'[^\W_]+(?:[.-][^\W_]+)*')  # a run of letters and digits, joined by . or -
PLAN_ROMAN = re.compile('[ivxlc]{1,4}|[IVXLC]{1,4}')
PLAN_LABEL_END = re.compile(r'(?<!\d)[:：]|[:：](?!\d)')  # a colon, but not the one in 10:30
PLAN_NO_REPOSITORY = 'Git finds no repository here that it will read'  # there is none, or Git refuses the one there
PLAN_GAPS_NOTES = ('whether a task names each requirement and scenario was not asked: the page holds lines the reader '
                   'left unread (notes)')


def plan_outside_examples(text):
    """The text with every example, which stands between 「 and 」, blanked out; the rest keeps its place."""
    return re.sub('「[^「」]*」', lambda example: ' ' * len(example.group(0)), text)


def plan_bare(text):
    """What a text says: white space and the marks of an example are no part of it."""
    return re.sub(r'[\s「」]', '', text)


def plan_named(letter, text):
    """The IDs of one letter a cell names; a range such as S-1 to S-3 names only its two ends."""
    return re.findall(rf'(?<![\w-]){letter}-[0-9]+(?![\w-])', text)


def plan_placeholders(text):
    """The marks in a cell's text that stand for an answer still to come, outside its examples and in their order, as
    [(mark, whether it surely stands for one)]: TBD, TBA, TODO, 待定, 待补, … and three dots. A mark that is one part
    of a name or path, as todo is in tests/todo2.py, is none: a name has another part with a letter in it, which a
    date has not. Sure are only an ellipsis in a cell that holds nothing but ellipses and dots outside its examples
    (elsewhere it shortens a text or stands between the ends of a range), a Latin mark in capitals (3 todo counts
    tests) and 待定 or 待补 that
    no letter, digit or character goes on after (待定项 names a thing). Measured on the tables of two projects, the
    other forms were mostly not placeholders (docs/wiki/sdd-roadmap.md, F-39)."""
    found, shown = [], plan_outside_examples(text)
    alone = not re.sub(r'[….\s]', '', shown)  # nothing but ellipses and dots
    for words in PLAN_MARK_WORDS.finditer(shown):
        whole = words.group(0)
        parts = [part for part in re.split('[./-]+', whole) if part]
        if whole[0] == '待':
            found.append((whole, not re.match(r'\w', shown[words.end():words.end() + 1])))
        elif not re.search('[A-Za-z0-9_]', whole):
            found.append((whole, alone))
        elif not any(re.search('[A-Za-z]', part) and not PLAN_MARK.fullmatch(part) for part in parts):
            found += [(part, part.isupper()) for part in parts if PLAN_MARK.fullmatch(part)]
    return found


def plan_counter(word):
    """Whether a run of letters and digits joined by . or - counts a clause and says nothing. Each part of it is one
    character, a Roman numeral of up to 4 letters, a number with at most 4 characters before it and 1 after it, as
    in 12, AC1, 1a, 第三条 and 步骤一, or a label of at most 4 characters without a digit whose number follows, with
    nothing between them but parts of one character and Roman numerals, as AC is in AC-1 and in AC-A-1; joined
    parts hold a number among them. In 1.Rows a word follows the counter and ORDER-12 names something. A short
    condition with a number in it, as 失败3次, has the shape of a counter and is taken for one. A digit is a
    character Unicode calls a number, so ① and １ are and the 参 of 参数 is not, or one of 零一二三四五六七八九十百."""
    def digit(char):
        return unicodedata.category(char)[0] == 'N' or char in '零一二三四五六七八九十百'

    def number(piece):
        start = next((at for at, char in enumerate(piece) if digit(char)), len(piece))
        end = next((at for at in range(start, len(piece)) if not digit(piece[at])), len(piece))
        return start <= 4 and end > start and len(piece) - end <= 1

    def short(piece):
        return len(piece) == 1 or bool(PLAN_ROMAN.fullmatch(piece))

    pieces = re.split('[.-]', word)
    if len(pieces) > 1 and not any(map(digit, word)):  # e.g and a.m
        return False
    follows = False  # whether a number comes next, with nothing before it but short parts
    for piece in reversed(pieces):
        if number(piece):
            follows = True
        elif not short(piece):
            if len(piece) > 4 or any(map(digit, piece)) or not follows:
                return False
            follows = False
    return True


def plan_counts_only(text):
    """Whether what stands before the first WHEN of an acceptance only introduces or counts the clause: words up to a
    colon, and after them nothing but counters (plan_counter), as in 1., (a), AC-1.2, ①, 一、, 第一条 and
    Acceptance: 1. The colon of a time or ratio, with a digit on each side, ends no label. Any other word says
    something, and that is a clause."""
    return all(map(plan_counter, PLAN_COUNTER_WORD.findall(PLAN_LABEL_END.split(text)[-1])))


def plan_shall(clause):
    """Whether a clause reads WHEN … THE … SHALL …, with a word after each, as EARS writes an event."""
    when = PLAN_WHEN.match(clause)
    at = when.end() if when else None
    for word in (PLAN_THE, PLAN_SHALL, None):
        said = re.compile(r'\w').search(clause, at) if at is not None else None
        if not said:
            return False
        found = word.search(clause, said.start() + 1) if word else said
        at = found.end() if found else None
    return True


def plan_acceptance_clauses(text):
    """An acceptance outside its examples, cut before each WHEN, as [(clause as written, kind)]: then for one WHEN and
    one THEN with words after each, shall for WHEN … THE … SHALL … without a THEN, neither for any other. What stands
    before the first WHEN is a clause unless it only counts or introduces the clause (plan_counts_only)."""
    shown = plan_outside_examples(text)
    starts = [when.start() for when in PLAN_WHEN.finditer(shown)]
    if not starts or re.search(r'\w', shown[:starts[0]]) and not plan_counts_only(shown[:starts[0]]):
        starts.insert(0, 0)
    found = []
    for start, end in zip(starts, starts[1:] + [len(shown)]):
        clause = shown[start:end]
        thens = sum(1 for _ in PLAN_THEN.finditer(clause))
        kind = ('then' if thens == 1 and PLAN_CLAUSE.fullmatch(clause) else
                'shall' if not thens and plan_shall(clause) else 'neither')
        found.append((text[start:end].strip(' ；;'), kind))
    return found


def plan_case_counts(text):
    """How often a scenario writes, outside its examples, the word that opens each of its parts: when for one in
    English, as its then may also mean afterwards, and 假如, 当 and 那么 for one in Chinese."""
    shown = plan_outside_examples(text)
    if shown.lower().startswith('given'):
        return {'when': len(re.findall(r'(?i)\bwhen\b', shown))}
    return {word: shown.count(word) for word in ('假如', '当', '那么')}


def plan_case_gap(name, text, words=('when', '假如', '那么')):
    """What a scenario lacks that writes one of words more or less than once outside its examples, or None. 当 is not
    among them unless asked for: it is also part of words such as 当前, which cannot be told from a second trigger."""
    wrong = ' and '.join(f'{word} {count} times' for word, count in plan_case_counts(text).items()
                         if count != 1 and word in words)
    return f'{name} writes {wrong} outside 「」, not once' if wrong else None


def plan_id_order(name):
    """A key that sorts IDs such as S-12 by their number, however long it is."""
    digits = name[2:].lstrip('0')
    return len(digits), digits


def plan_numbers_then(now, early):
    """({ID: the number it had in an earlier plan}, for those of {ID: words} that stand in [(ID, words)] in the same
    words; the numbers of the rows left over). One row then is one row now, first that of the same number: a copy was
    not there."""
    left, found, order = {}, {}, sorted(now, key=plan_id_order)
    for other, words in early:
        left.setdefault(words, []).append(other)
    for name in order:
        if name in left.get(now[name], ()):
            left[now[name]].remove(name)
            found[name] = name
    for name in order:
        if name not in found and left.get(now[name]):
            found[name] = left[now[name]].pop(0)
    return found, {name for names in left.values() for name in names}


def plan_scenarios_then(needs, cases, needs_then, cases_then):
    """plan_numbers_then for a plan's requirements, {ID: words}, and for its scenarios, {ID: (requirement, words)},
    against those of an earlier plan, [(ID, the same)] of each: (the first, the second). A scenario is the one it
    was where its words are and its requirement is, under whatever number that has now."""
    same, other = plan_numbers_then(needs, needs_then)
    taken = set(same.values())
    # a requirement in other words is the one it was, unless that has moved
    cases = {name: (same.get(need, None if need in taken else need), case) for name, (need, case) in cases.items()}
    return (same, other), plan_numbers_then(cases, cases_then)


def plan_written_before(needs, cases, needs_then, cases_then):
    """Of a plan's requirements, {ID: words}, and scenarios, {ID: (requirement, words)}: the IDs of those an earlier
    plan, [(ID, the same)], already held in the same words and, for a scenario, of the same requirement, under this
    number or another, as a merge may renumber them; and the numbers of its other rows, whose words changed since or
    which are gone."""
    (same, other_needs), (found, other_cases) = plan_scenarios_then(needs, cases, needs_then, cases_then)
    return {*same, *found}, other_needs | other_cases


def plan_says(text):
    """Whether a cell as it is written says something that tells its row from another: a letter or digit, and no
    mark that surely stands for an answer still to come. A mark shown as an example is none."""
    return bool(re.search(r'\w', text)) and not any(sure for _, sure in plan_placeholders(text))


def plan_telling(rows):
    """The IDs of a plan's requirement and scenario rows that say something (plan_says): for a requirement its words
    or its acceptance, for a scenario its case."""
    return {name for name, row, _ in rows if name[0] in 'RS' and any(
        plan_says(row.get(key) or '') for key in (('requirements', 'acceptance') if name[0] == 'R' else ('scenario',)))}


def plan_held_then(needs, cases, needs_then, cases_then):
    """For what check may say of a scenario: (the IDs of the scenarios the earlier plan held word for word; the
    numbers that plan gave a scenario; those of them no row has word for word now; the IDs of the requirements and
    scenarios of today that the earlier plan held word for word). A scenario is the one it was by its words, as
    plan_written_before pairs them, and a row left over by its words alone: its requirement may have another number
    or other words since, or the table had no requirement column. A row whose words are not read is no row of the
    other plan. Where a row of then is left over, a scenario under a new number may be it in other words, whether
    or not its old number is a row now: a new row may have taken that."""
    (same, _), (found, left) = plan_scenarios_then(needs, cases, needs_then, cases_then)
    more, left = plan_numbers_then({name: case for name, (_, case) in cases.items() if name not in found},
                                   [(name, case) for name, (_, case) in cases_then if name in left])
    found = {name for name in {*found, *more} if cases[name][1]}
    return found, {name for name, _ in cases_then}, left | {name for name, said in cases_then if not said[1]}, {*same, *found}


def plan_state_name(text):
    """The state a cell names, '' for none of the known ones, and None for a cell left unread or one that starts as a
    known state and goes on in a way that is not read: it may be any."""
    if text is None:
        return None
    found = PLAN_STATE.match(text.strip().lower())
    return PLAN_STATES[found.group(1)] if found else None if text.strip().lower().startswith(tuple(PLAN_STATES)) else ''


def plan_gap_rows(tables):
    """The rows a plan's gaps are looked for in: those with an ID R-n, S-n or T-n and, in a table with a feedback
    column, F-n, as [(ID, {kind of PLAN_GAP_COLUMNS: text}, the cells read but for the state)]. A kind is None where
    the cell is unread, the table names the column twice, or the reader left the column's name unread (PlanHeader).
    said holds the row's second cell, what a task is to bring about, or None where that cell is unread or stands
    under a column the plan is read by. A state is no place for a placeholder:
    a page may have states of its own, TODO among them."""
    found = []
    for names, rows in tables:
        shown, veiled = plan_veiled(names)
        columns, twice = plan_header_columns(shown, PLAN_GAP_COLUMNS)
        letters = 'RSTF' if 'feedback' in plan_header_columns(shown, PLAN_FEEDBACK_COLUMNS)[0] else 'RST'
        states = {at for at, name in enumerate(shown) if plan_header_columns([name], {'state': PLAN_COLUMNS['state']})[0]}
        for cells in rows:
            name = (cells[0] or '').strip()
            if re.fullmatch(f'[{letters}]-[0-9]+', name):
                row = {kind: None if cells[at] is None or kind in twice or at in veiled else cells[at].strip()
                       for kind, at in columns.items()}
                row['said'] = cells[1].strip() if len(cells) > 1 and cells[1] is not None and 1 not in {*columns.values(), *veiled} else None
                found.append((name, row, [cell for at, cell in enumerate(cells) if cell is not None and at not in states]))
    return found


def plan_row_gaps(rows, headed=(), cross=True):
    """What the rows of plan_gap_rows and the tasks written as headings lack, as (gaps, records, unread): only what is
    sure. An acceptance with a clause that is neither WHEN … THEN … nor WHEN … THE … SHALL …; a placeholder in a cell
    read, of a table row; with cross, a requirement and a scenario that no task names which is not dropped, unless it
    is dropped or the scenario's requirement is; a scenario that writes when, 假如 or 那么 more or less than once.
    Requirements are asked for only where every task is a table row with its requirements read, scenarios only where
    a task, dropped or not, has a scenarios cell and none of those of a task not dropped is unread. records holds
    (task, row, failing revision, passing
    revision or None) for each first check that says where it ran, unread the tasks whose first check says so in a
    form that is not read."""
    acceptance, marks, unserved, cases, records, unread = [], [], [], [], [], []
    tasks = [(name, row, row.get('state', '')) for name, row, _ in rows if name[0] == 'T']
    live = [(name, row) for name, row, state in (*tasks, *headed) if plan_state_name(state) != 'dropped']
    asked = {'R': cross and bool(tasks) and not headed and
             all(isinstance(row.get('requirements'), str) for _, row, _ in tasks),
             'S': cross and all(row.get('scenario', '') is not None for _, row in live) and
             any(isinstance(row.get('scenario'), str) for _, row, _ in (*tasks, *headed))}
    named = {name for _, row in live for letter, kind in (('R', 'requirements'), ('S', 'scenario'))
             for name in plan_named(letter, row.get(kind) or '')}
    dropped = {name for name, row, _ in rows  # also where the state may say so
               if name[0] in 'RS' and plan_state_name(row.get('state', '')) in ('dropped', None)}
    for name, row, cells in rows:
        marks += [f'{name} holds a placeholder: {mark}' for cell in cells for mark, sure in plan_placeholders(cell) if sure]
        if name[0] == 'R' and plan_has_content(row.get('acceptance') or ''):
            acceptance += [f'{name} has an acceptance that is not WHEN … THEN …: {clause}'
                           for clause, kind in plan_acceptance_clauses(row['acceptance']) if kind == 'neither']
        need, state = row.get('requirements', ''), plan_state_name(row.get('state', ''))
        if name[0] in 'RS' and asked[name[0]] and ('acceptance' if name[0] == 'R' else 'scenario') in row and \
                name not in named and state not in (None, 'dropped') and need is not None and \
                not (name[0] == 'S' and dropped & set(plan_named('R', need))):
            unserved.append(f'{name} is named by no task')
        if name[0] == 'S' and row.get('scenario') and PLAN_SCENARIO.fullmatch(row['scenario']):
            cases += [gap for gap in [plan_case_gap(name, row['scenario'])] if gap]
    for name, row, _ in (*tasks, *headed):
        check = row.get('first check') or ''
        record = PLAN_RECORD.search(check)
        if record and 'failed at' not in check[:record.start()]:
            records.append((name, row, *record.groups()))
        elif 'failed at' in check:  # also where it says so twice: the form is one record
            unread.append(name)
    return acceptance + marks + unserved + cases, records, unread


class PlanHistory:
    """The commits HEAD reaches and the pages they hold, asked of Git at most once in a run of check and only when a
    plan records a revision. Every question shares one time limit. A revision a plan writes is never handed to Git:
    it is looked up among the full names Git listed."""

    def __init__(self, root, seconds=None):
        self.root, self.seconds, self.deadline = root, seconds, None
        self.loaded, self.reason, self.prefix, self.limit, self.steps = False, None, '', seconds, 0
        self.order, self.parents, self.short, self.pages, self.walked = {}, {}, {}, {}, {}

    def left(self):
        """The seconds left of the run's time for Git, which starts with the first question."""
        if self.deadline is None:
            self.limit = PLAN_HISTORY_SECONDS if self.seconds is None else self.seconds
            self.deadline = time.monotonic() + self.limit
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired('git', 0)
        return left

    def ask(self, *args, raw=False):
        return history_git(self.root, *args, timeout=self.left(), raw=raw)

    def load(self):
        """Why the history cannot be read, or None once it is."""
        if not self.loaded:
            self.loaded = True
            try:
                self.reason = self.read()
            except subprocess.TimeoutExpired:
                self.reason = HISTORY_UNAVAILABLE['timeout']
            except OSError:
                self.reason = HISTORY_UNAVAILABLE['git_missing']
        return self.reason

    def read(self):
        code, inside = self.ask('rev-parse', '--is-inside-work-tree')
        if code:
            refusal = history_refusal(self.root, self.left)
            return PLAN_NO_REPOSITORY if refusal == 'not_a_repository' else HISTORY_UNAVAILABLE[refusal]
        if inside.strip() != 'true':
            return PLAN_NO_REPOSITORY
        if self.ask('rev-parse', '--is-shallow-repository')[1].strip() != 'false':
            return 'the clone is shallow, so its history is not whole'
        code, prefix = self.ask('rev-parse', '--show-prefix')
        code, listing = self.ask('rev-list', '--topo-order', '--parents', 'HEAD', '--') if not code else (code, '')
        if code:
            return 'HEAD names no commit that Git lists'
        for at, line in enumerate(listing.split('\n')):
            names = line.split()
            if not all(re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', name) for name in names):
                return 'Git listed a commit in a form that is not read'
            if names:
                self.order[names[0]], self.parents[names[0]] = at, names[1:]
                self.short.setdefault(names[0][:7], []).append(names[0])
        self.prefix = prefix.strip('\n')
        return None

    def commits(self, revision):
        """The commits of the history whose full name starts with the revision a plan writes."""
        return [name for name in self.short.get(revision[:7], ()) if name.startswith(revision)]

    def before(self, early, late):
        """Whether the commit early is an ancestor of the commit late, and not late itself. Asked once for a pair of
        commits; the steps of all the walks of a run count against its time."""
        if (early, late) not in self.walked:
            self.walked[early, late] = self.walk(early, late)
        return self.walked[early, late]

    def walk(self, early, late):
        limit, seen, todo = self.order[early], {late}, [late]
        while todo:
            for parent in self.parents.get(todo.pop(), ()):
                if parent == early:
                    return True
                if parent not in seen and self.order.get(parent, limit) < limit:  # an ancestor is listed after
                    seen.add(parent)
                    todo.append(parent)
            self.steps += 1
            if not self.steps % 4096 and time.monotonic() > self.deadline:
                raise subprocess.TimeoutExpired('git', 0)
        return False

    def page_at(self, commit, page):
        """(the text a commit of the history holds of a page, None), or (None, why it was not read)."""
        if (commit, page) not in self.pages:
            self.pages[commit, page] = self.read_page(commit, page)
        return self.pages[commit, page]

    def listed(self, commit, page):
        """(the name of the object a commit of the history holds as the page, None), or (None, why there is none)."""
        code, listed = self.ask('ls-tree', '--full-tree', '-z', commit, '--', self.prefix + page, raw=True)
        entries = [entry for entry in listed.split(b'\0') if entry]
        if code:
            return None, 'Git did not list the page there'
        if not entries:
            return None, 'the page was not there'
        kind = entries[0].split(b'\t', 1)[0].split()
        if len(entries) != 1 or len(kind) != 3 or kind[0] not in (b'100644', b'100755') or kind[1] != b'blob' or \
                not re.fullmatch(b'[0-9a-f]{40}|[0-9a-f]{64}', kind[2]):
            return None, 'the page was not a file there'
        return kind[2].decode('ascii'), None

    def read_page(self, commit, page):
        name, reason = self.listed(commit, page)
        if reason:
            return None, reason
        code, content = self.ask('cat-file', 'blob', name, raw=True)
        if code:
            return None, 'what the page held there is not in this clone'
        try:
            return content.decode('utf-8-sig'), None
        except UnicodeDecodeError:
            return None, 'the page was not UTF-8 there'

    def held(self, page):
        """None where the commit HEAD names holds the page, else why its history is not taken for that of the plan."""
        reason = self.listed(next(iter(self.order)), page)[1] if self.order else 'the page was not there'
        return {'the page was not there': 'the commit HEAD names does not hold this page',
                'the page was not a file there': "what the commit HEAD names holds at this page's path is not a file",
                'Git did not list the page there': 'Git did not list what the commit HEAD names holds'}.get(reason)


def plan_unread_markers(raw, entries):
    """The numbers of the lines that hold a plan marker the reader did not take for one, for plan_sections, which
    reports each as a plan. None is reported in a code block that opens after a blank line and that both the reader
    and a plain fence scan see: the reader may have misread the page (a comment, an HTML block, a code span across
    lines), the plain scan does not know comments, and an HTML block that ends at a blank line can hold what looks
    like a fence."""
    read, fence, found = {number for number, _, kind in entries if kind == 'marker'}, None, []
    code = {number for number, _, kind in entries if kind == 'code'}
    shown_as_code, after_blank, indented = False, True, False  # the page start counts as a blank line
    for number, line in enumerate(raw, 1):
        run = re.match(r' {0,3}(`{3,}(?=[^`]*$)|~{3,})', line)
        blank = not line.strip(' \t')
        depth = len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip(' '))
        if fence is not None and run and run.group(1)[0] == fence[0] and \
                len(run.group(1)) >= min(len(fence), 255) and not line[run.end():].strip(' \t'):
            fence = None
        elif fence is None and run:
            fence, shown_as_code = run.group(1), after_blank  # HTML that ends at a blank line cannot hold it
        elif fence is None and not blank:
            indented = depth >= 4 and (after_blank or indented)  # indented code; after text it continues the text
        if line.strip(' \t') in (PLAN_OPEN, PLAN_CLOSE) and number not in read and not run and \
                not (fence is not None and shown_as_code and number in code) and not (fence is None and indented):
            found.append(number)
        if fence is None:
            after_blank = blank
    return found


def plan_marked_count(entries, raw):
    """How many plans check reports for a page of the lines raw, read as entries (plan_page): one for each marker
    that stands outside a plan, an opening one or a closing one without its opening, and one for each marker line
    that is not read (plan_unread_markers). A marker opened again inside a plan opens none."""
    count, inside = 0, False
    for _, line, kind in entries:
        if kind == 'marker':
            count, inside = count + (not inside), line == PLAN_OPEN
    return count + len(plan_unread_markers(raw, entries))


def plan_marked_tables(text, page, root):
    """(the tables of the marked plans in a page's text that are closed, whether every plan was read whole, how many
    it marks as plan_marked_count counts them, whether a line that is a plan marker is not read as one), or None
    where the text marks none. An image is not looked up: what an earlier text showed is no longer on disk. A marker
    line in code, or indented as code is, may mark a plan where the page is shown: in a list item it is no code."""
    raw, start, tables, whole, entries = plan_lines(text), None, [], True, plan_page(text)[0]
    for number, line, kind in entries:
        if kind != 'marker':
            continue
        if line == PLAN_OPEN:
            start, whole = (number, whole) if start is None else (start, False)
        elif start is None:
            whole = False
        else:
            read, _, problems = plan_block('\n'.join(raw[start:number - 1]) + '\n', page, root, start + 1)
            problems = [at for problem in problems for at in [re.match('line ([0-9]+)', problem)]
                        if not (at and PLAN_SUBSET_IMAGE.fullmatch(raw[int(at.group(1)) - 1]))]
            tables, whole, start = tables + read, whole and not problems, None
    count, read = plan_marked_count(entries, raw), {number for number, _, kind in entries if kind == 'marker'}
    veiled = any(line.strip(' \t') in (PLAN_OPEN, PLAN_CLOSE) and number not in read for number, line in enumerate(raw, 1))
    return (tables, whole and start is None, count, veiled) if count else None


def plan_said(rows):
    """What a plan's requirement and scenario rows say, for plan_written_before: ([(ID, (words, acceptance))],
    [(ID, (requirement, case))]), or None where a cell that says it is not read."""
    needs, cases = [], []
    for name, row, _ in rows:
        said = (row.get('requirements', ''), row.get('acceptance' if name[0] == 'R' else 'scenario', ''))
        if name[0] in 'RS' and None in said:
            return None
        if name[0] in 'RS':
            (needs if name[0] == 'R' else cases).append((name, tuple(map(plan_bare, said))))
    return needs, cases


def plan_tasks_said(rows):
    """[(number, what it says, or None where 2 tasks say the same or it is not read)] of a plan's task rows: words
    that several tasks say, as an owner or a priority in the second column, tell no task apart."""
    said = [(name, plan_bare(row['said'] or '') or None) for name, row, _ in rows if name[0] == 'T']
    words = [words for _, words in said]
    return [(name, text if words.count(text) == 1 else None) for name, text in said]


def plan_then(text, page, root):
    """What the plan an earlier text of a page marks says, for plan_late_scenarios: (why it is not compared or None,
    plan_said of its rows, [(number, what it says)] of its tasks)."""
    early = plan_marked_tables(text, page, root)
    if early is None:
        return 'the page marked no plan there', None, None
    if early[2] != 1:  # which of them a task of today belonged to is not told
        return f'the page marked {early[2]} plans there', None, None
    if early[3]:
        return 'the page there holds a line that is a plan marker and is not read as one', None, None
    if not early[1]:
        return 'the plan there holds lines the check does not read', None, None
    rows = plan_gap_rows(early[0])
    return None, plan_said(rows), plan_tasks_said(rows)


def plan_late_scenarios(name, row, now, told, then, marked=1, says=(), telling=()):
    """For a task whose first check failed at a revision: (the scenarios it names that the marked plan then, from
    plan_then, lacked in any words and under any number, and that no feedback row of the task adds; why this was
    not compared, or None). now is plan_said of the plan today, told what its feedback rows decide, marked how many
    plans the page marks today, says plan_tasks_said of its tasks, telling plan_telling of its rows. Only what is
    sure: the plan then must be the one plan of the page, hold the task, under its number or saying the same in
    words no other task of either plan says, and share with the plan of today a requirement or scenario in the same
    words that says something; a scenario whose number stood then, in whatever words, is left to the review; and
    where a scenario of that plan stands in no row word for word now, one under a new number may be it in other
    words."""
    reason, said, tasks = then
    if reason is None and marked != 1:
        reason = f'the page marks {marked} plans now'
    if reason:
        return [], reason
    if now is None or said is None or row.get('scenario', '') is None or \
            any(task in (None, name) and decision is None for task, decision in told):
        return [], 'a requirement, scenario or feedback row is not read whole'
    words = dict(says).get(name)
    if not any(task == name or words and other == words for task, other in tasks):
        return [], f'the plan there held no {name}, by its number or by what it says'
    same, stood, gone, shared = plan_held_then(dict(now[0]), dict(now[1]), *said)
    if not shared & set(telling):  # a task of the same number or words is in many plans
        return [], 'the plan there shares no requirement or scenario with this one'
    added = {item for task, decision in told if task == name
             for found in [PLAN_FEEDBACK.fullmatch(decision)] if found and (found.group(1) or '').lower() in ('add', '补充')
             for item in re.findall('[RS]-[0-9]+', found.group(2))}
    cases = dict(now[1])
    late = [item for item in dict.fromkeys(plan_named('S', row.get('scenario', '')))
            if item in cases and item not in same | stood | added]
    if late and gone:
        return [], (f'the plan there held {", ".join(sorted(gone, key=plan_id_order))} in words no row has now, which '
                    f'{", ".join(late)} may be in other words')
    return late, None


def plan_late_reader(tables, page, root, marked=1):
    """late(name, row, text) for plan_revision_gaps, from the tables of a marked plan: plan_late_scenarios, with what
    the plan says today read once, when first asked, and each earlier text of the page once."""
    now, then = [], {}

    def late(name, row, text):
        if not now:
            told = []
            plan_feedback(tables, set(), [], set(), told=told)
            rows = plan_gap_rows(tables)
            now.extend((plan_said(rows), told, plan_tasks_said(rows), plan_telling(rows)))
        if text not in then:
            then[text] = plan_then(text, page, root)
        return plan_late_scenarios(name, row, now[0], now[1], then[text], marked, now[2], now[3])
    return late


def plan_revision_gaps(records, history, page, late=None):
    """What the first checks that say where they ran lack in the Git history, as (gaps, unchecked): a revision that
    no commit HEAD reaches starts with, or that several do, and a failure that is not before its pass. late, given
    for a marked plan, compares the plan at a failing revision (plan_late_reader); a dropped task names nothing, so
    it is not asked, nor one whose state may say dropped, which is said. What the listing of the history answers is asked of every record first: when the time runs
    out over the pages of earlier revisions, what was found stays."""
    reason = history.load()
    try:
        if reason is None:
            reason = history.held(page)
    except subprocess.TimeoutExpired:
        reason = HISTORY_UNAVAILABLE['timeout']
    if reason:
        return [], [f'the revisions the first checks record were not looked up: {reason}']
    found, known, unchecked = [[] for _ in records], [], []
    try:
        for (name, row, failed, passed), gaps in zip(records, found):
            commits = {revision: history.commits(revision) for revision in (failed, passed) if revision}
            known.append(commits[failed])
            for revision, named in commits.items():
                if len(named) != 1:
                    gaps.append(f'{name} names {revision}, which ' + (f'{len(named)} commits of this history start with'
                                                                     if named else 'is not in this history'))
            if passed and all(len(named) == 1 for named in commits.values()) and \
                    not history.before(commits[failed][0], commits[passed][0]):
                gaps.append(f'{name} fails at {failed}, which is not before {passed}')
        for (name, row, failed, passed), gaps, commits in zip(records, found, known):
            state = plan_state_name(row.get('state', ''))
            if late and len(commits) == 1 and state != 'dropped':
                text, reason = (None, f'the state of {name} may say dropped') if state is None else history.page_at(commits[0], page)
                items, reason = late(name, row, text) if reason is None else ([], reason)
                gaps += [f'{name} names {item}, which the plan at {failed} lacks and no feedback row of its own adds'
                         for item in items]
                if reason:
                    unchecked.append(f'what {name} names was not compared with the plan at {failed}: {reason}')
    except subprocess.TimeoutExpired:
        unchecked.append(f'the revisions the first checks record were not all looked up: the {history.limit:g} seconds '
                         'one run gives Git ran out')
    return [gap for gaps in found for gap in gaps], unchecked


def plan_reported_gaps(read, history, page):
    """{'gaps': [...]} and, where something was not looked at, 'unchecked': [...], from read(), which gives (gaps,
    records, unread) as plan_row_gaps does and the reader of late scenarios or None. Reported only: nothing that
    goes wrong in this reading stops check, it is said under unchecked."""
    gaps, unchecked = [], []
    try:
        gaps, records, unread, late = read()
        unchecked += [f'{name} says where its first check failed in a form that is not read, so its revisions were '
                      'not looked up' for name in unread]
        if records:
            found, more = plan_revision_gaps(records, history, page, late)
            gaps, unchecked = gaps + found, unchecked + more
    except Exception as error:  # reported only; plan_revision_gaps says itself when Git runs out of time
        unchecked.append(f'the gaps were not all looked for: the reading stopped with {type(error).__name__}')
    return {'gaps': list(dict.fromkeys(gaps)), **({'unchecked': list(dict.fromkeys(unchecked))} if unchecked else {})}


def plan_marked_gaps(tables, problems, root, page, history, marked=1):
    """The gaps of a marked plan (plan_reported_gaps), on a page that marks so many plans. While the plan holds lines
    outside the plan subset, none is listed: what a hidden row or cell lacks cannot be told."""
    if problems:
        return {'gaps': [], 'unchecked': [PLAN_GAPS_GATE]}
    return plan_reported_gaps(lambda: (*plan_row_gaps(plan_gap_rows(tables)), plan_late_reader(tables, page, root, marked)),
                              history, page)


def plan_declared_gaps(tables, headed, notes, page, history, loose=()):
    """The gaps of a page the manifest names under plans (plan_reported_gaps): what its table rows lack and whether
    the revisions are in the history. Whether a task names each requirement and scenario is asked only where the
    reader left no line unread, whether one names each scenario only where no task heading has a Scenarios label that
    may go on (loose, from plan_task_sections; the places of such tasks), and never whether a scenario came after
    its check."""
    loose = [at for at in loose if plan_state_name(headed[at][2]) != 'dropped']  # a dropped task names nothing
    places = set(loose)
    asked = [(name, dict(row, scenario=None) if at in places else row, state) for at, (name, row, state) in enumerate(headed)]
    report = plan_reported_gaps(lambda: (*plan_row_gaps(plan_gap_rows(tables), asked, not notes), None), history, page)
    try:
        rows = plan_gap_rows(tables)
    except Exception:  # said above
        rows = []
    said = []
    if notes and any(name[0] in 'RS' for name, _, _ in rows):
        said.append(PLAN_GAPS_NOTES)
    elif loose and any(name[0] == 'S' and 'scenario' in row for name, row, _ in rows):
        said.append('whether a task names each scenario was not asked: the Scenarios label of '
                    f'{", ".join(headed[at][0] for at in loose)} is empty or goes on in the line after it')
    return dict(report, unchecked=said + report.get('unchecked', [])) if said else report


def declared_plan(root, page, history=None):
    """A page the manifest names under plans, read at its top level: its task headings and the T-n rows of its tables
    in the plan subset, with their trace. Reported only; the plan section shape that a marker asks for is not
    checked. What the reader leaves out that GitHub may show as a heading, a label or a task row is named in notes.
    With history, a PlanHistory, as check gives it, the page's gaps are reported too (plan_declared_gaps)."""
    path = local(root, page)
    if not path.is_file():
        return {'page': page, 'tasks': 0, 'notes': ['the page does not exist'],
                'trace': {'traced': 0, 'untraced': [], 'missing': []},
                **({'gaps': [], 'unchecked': ['the page does not exist, so nothing was looked at']} if history is not None else {})}
    text = path.read_text(encoding='utf-8-sig', errors='replace')
    lines, native, tables, notes = plan_lines(text), plan_native(text), [], []
    if '\x00' in text:
        notes.append(f'line {len(plan_lines(text.split(chr(0))[0] + chr(0)))}: {PLAN_NUL}')
    for header, delimiter, rows, own in native['tables']:
        named = plan_feedback_names(lines[header - 1])
        kinds = 'RSTF' if named else 'RST'  # a row F-n is feedback only in a table with that column
        shown = plan_first_id(lines[header - 1], kinds)
        if shown:
            notes.append(f'line {header}: a {shown} row in the header of a table, which the reader does not read')
        block = [header, delimiter] + rows
        if own:  # the table alone, its lines kept in place, so that the subset's notes name page lines; the subset
            # reader refuses a row that does not start and end with |
            shown = [lines[at - 1] if at in block else '' for at in range(1, len(lines) + 1)]
            read, _, found = plan_block('\n'.join(shown) + '\n', page, root)
            if len(read) == 1 and len(read[0][1]) == len(rows):
                tables += read
                fed = named and any(plan_first_id(lines[at - 1], 'F') for at in rows)
                # only what bears on what was read: a requirement, scenario or task row with a cell left unread, and the
                # header of a feedback table or of one with such rows where it leaves the name of a column of theirs unread
                notes += [note for note in found for at in [re.match('line ([0-9]+)', note)]
                          if at and (plan_first_id(lines[int(at.group(1)) - 1], kinds) or
                                     fed and int(at.group(1)) == header)]
                if getattr(read[0][0], 'veiled', None) and not fed and not plan_first_id(lines[header - 1], kinds) and \
                        any(plan_first_id(lines[at - 1]) for at in rows):
                    notes += [note for note in found if note.startswith(f'line {header}:')]
                for at, cells in zip(rows, read[0][1]):
                    shown = plan_first_id(lines[at - 1], kinds)
                    if shown and cells[0] and cells[0].strip() != shown:
                        notes.append(f'line {at}: a {shown} row whose ID is written with a character that takes no '
                                     'room, which the reader does not read')
                continue
        notes += [f'line {at}: a {plan_first_id(lines[at - 1], kinds)} {PLAN_OUTSIDE_ROW}' for at in rows
                  if plan_first_id(lines[at - 1], kinds)]
    loose = []
    headed, unread, _ = plan_task_sections(text, loose)
    notes += unread
    for number, what, where in native['unread']:
        stop = number in native['stops']
        notes.append(f'line {number}: {what} inside {where}, which the reader does not read'
                     + ('; ' + PLAN_STOPPED if stop else ''))
    trace = plan_trace(tables, headed, plan_left_unread(lines, notes))
    gaps = plan_declared_gaps(tables, headed, notes, page, history, loose) if history is not None else {}
    if any(kind == 'marker' for _, _, kind in plan_page(text)[0]):
        notes = notes + ['the page also marks a plan section, which check reads as a marked plan where a route cites '
                         'the page']
    return {'page': page, 'tasks': trace['traced'] + len(trace['untraced']), 'notes': sorted(
        notes, key=lambda note: int(re.match('line ([0-9]+)', note).group(1)) if note.startswith('line ') else 10 ** 9),
        'trace': trace, **gaps}


def plan_sections(root, manifest):
    """Marked plan sections on the Markdown pages routes cite, and plan-like headings whose section holds no marker."""
    pages = sorted({doc.split('#', 1)[0] for row in manifest['routes'] for doc in row.get('docs', [])
                    if isinstance(doc, str) and doc.split('#', 1)[0].lower().endswith('.md')})
    plans, unmarked, history = [], [], PlanHistory(root)
    for page in pages:
        path = root / page
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8-sig', errors='replace')
        entries, _ = plan_page(text)
        raw = plan_lines(text)
        marked = plan_marked_count(entries, raw)
        block, start, extra, pending, paragraph, table = None, None, [], [], [], False

        def finish(problems_first, end):
            body = raw[start:end - 1]
            tables, diagrams, found = plan_block('\n'.join(body) + '\n', page, root, start + 1)
            counts = plan_check(tables, diagrams, found)
            for number in (start, end):
                if number <= len(raw) and raw[number - 1].strip() in (PLAN_OPEN, PLAN_CLOSE) and \
                        raw[number - 1].rstrip(' \t') not in (PLAN_OPEN, PLAN_CLOSE):
                    problems_first = problems_first + [f'line {number}: start the plan marker at the first column']
            before = raw[start - 2] if start > 1 else ''
            if before.strip(' \t') and not (PLAN_SUBSET_HEADING.fullmatch(before) and
                                             (start == 2 or not raw[start - 3].strip(' \t'))):
                # a block GitHub opens on the line before, such as HTML, could hold the marker
                problems_first = problems_first + [
                    f'line {start}: leave a blank line before the plan marker, or a heading after one']
            plans.append({'page': page, 'line': start, 'requirements': counts[0], 'tasks': counts[1],
                          'diagrams': diagrams, 'problems': problems_first + counts[2],
                          'trace': plan_trace(tables, left=plan_left_unread(raw, found))})
            plans[-1].update(plan_marked_gaps(tables, problems_first + found, root, page, history, marked))

        for number, line, kind in entries:
            if kind == 'marker' and line == PLAN_OPEN:
                if block is not None:
                    extra.append('plan marker opened again before it was closed')
                    continue
                block, start, extra, pending = [], number, [], []  # every section enclosing the marker is marked
                continue
            if kind == 'marker':
                if block is None:
                    problems = ['closing plan marker without an opening one']
                    plans.append({'page': page, 'line': number, 'requirements': 0, 'tasks': 0, 'diagrams': 0,
                                  'problems': problems, **plan_marked_gaps([], problems, root, page, history)})
                else:
                    finish(extra, number)
                    block = None
                continue
            if block is not None:
                continue
            if kind not in ('md', 'quote'):
                paragraph, table = [], False
                continue
            inner = line
            while PLAN_CONTAINER.match(inner):
                inner = inner[PLAN_CONTAINER.match(inner).end():]
            heading = PLAN_ATX.match(inner)
            setext = PLAN_SETEXT.match(line) if paragraph and not table else None
            if setext:
                title = ' '.join(text.strip() for _, text in paragraph)
                heading = (1 if setext.group(1)[0] == '=' else 2, title, paragraph[0][0])
            elif heading:
                heading = (len(heading.group(1)), (heading.group(2) or '').strip(), number)
            if table and line.strip() and not heading:
                continue  # a row of the table above, even without pipes
            table = bool(paragraph and '|' in paragraph[-1][1] and plan_delimiter(line, len(plan_cells(paragraph[-1][1]))))
            if heading or table or not line.strip():
                paragraph = []
            else:
                paragraph.append((number, line))
            if heading:
                level, title, number = heading
                while pending and pending[-1][1] >= level:
                    unmarked.append(pending.pop()[0])
                title = plan_words(title)
                if title.lower() in PLAN_HEADINGS:
                    pending.append(({'page': page, 'line': number, 'heading': title}, level))
        unmarked.extend(entry for entry, _ in pending)
        if block is not None:
            finish(['plan marker is not closed'] + extra, len(raw) + 1)
        for number in plan_unread_markers(raw, entries):
            problems = [f'line {number}: a plan marker the check cannot read: it reads the line as inside a comment or '
                        'HTML, or in code that does not follow a blank line']
            plans.append({'page': page, 'line': number, 'requirements': 0, 'tasks': 0, 'diagrams': 0, 'problems': problems,
                          **plan_marked_gaps([], problems, root, page, history)})
        plans.sort(key=lambda plan: (plan['page'], plan['line']))
    unmarked.sort(key=lambda entry: (entry['page'], entry['line']))
    declared = [declared_plan(root, entry['page'], history) for entry in manifest.get('plans', [])]
    if not plans and not unmarked and not declared:
        return None
    return {'ready': all(not plan['problems'] for plan in plans), 'plans': plans, 'unmarked': unmarked,
            **({'declared': declared, 'declared_scope': PLAN_DECLARED_SCOPE} if declared else {}),
            'scope': PLAN_SCOPE, 'trace_scope': PLAN_TRACE_SCOPE, 'gaps_scope': PLAN_GAPS_SCOPE}


def record_review(root, manifest, route_id, rule_id, revision, repository_url=None, diagram=None):
    manifest_path = local(root, 'docs/wiki/routes.json')
    if manifest_path != root / 'docs/wiki/routes.json':
        raise Invalid('Review requires the declared manifest without aliases')
    original_manifest = manifest_path.read_bytes()
    if json.loads(original_manifest.decode('utf-8-sig')) != manifest:
        raise Invalid('Manifest changed during review; no receipt written')
    if (rule_id is None) == (diagram is None):
        raise Invalid('Review records exactly one of a rule ID and --diagram')
    drawn = diagram is not None
    row, rule = select_review_diagram(manifest, route_id, diagram) if drawn else select_review_rule(manifest, route_id, rule_id)
    current = review_current(root, row, rule, None, drawn)
    if drawn and 'calls' in rule:
        resolved = resolve_route(root, row, manifest['schema_version'])
        edges = [edge for item in resolved['diagrams'] if item['path'] == diagram for edge in item.get('calls', [])]
        if any(edge.get('status') != 'resolved' for edge in edges):
            raise Invalid('Diagram has an unresolved call edge; redraw the arrow or update its calls entry, '
                          'then commit before recording a review')
    # A dirty selected rule or diagram cannot be blessed under a commit that never contained it.
    try:
        prefix, old_row, old_rule = committed_review_rule(root, revision, route_id, diagram if drawn else rule_id, diagram=drawn)
    except ReviewHistoryUnavailable:
        raise
    except Invalid as error:
        raise Invalid(f'{error} in the named commit. Commit the opt-in before recording its revision') from error
    targets = subject_targets(row, rule, drawn)
    if (not drawn and old_rule['statement'] != rule['statement']) or subject_targets(old_row, old_rule, drawn) != targets:
        raise Invalid('Commit the reviewed rule or diagram and its selected bindings before recording its revision')
    recorded = []
    for target in current:
        git_path = review_git_path(prefix, target['path'])
        at_revision = review_content(review_git(root, 'show', revision + ':' + git_path),
                                     target['kind'], target['selector'])
        if at_revision != {key: target[key] for key in ('sha256', 'line')}:
            raise Invalid('Commit selected evidence before recording its reviewed revision')
        review_url(repository_url, revision, git_path, target['line'])
        recorded.append(dict(target, git_path=git_path))
    rule['review']['baseline'] = {'revision': revision,
                                 **({} if drawn else {'statement_sha256': review_digest(rule['statement'])}),
                                 'targets': recorded, 'repository_url': repository_url}
    with tempfile.TemporaryDirectory(prefix='.rule-review-', dir=manifest_path.parent) as staging:
        receipt = Path(staging) / manifest_path.name
        receipt.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        receipt.chmod(stat.S_IMODE(manifest_path.stat().st_mode))
        if review_current(root, row, rule, None, drawn) != current:
            raise Invalid('Selected evidence changed during review; no receipt written')
        if manifest_path.read_bytes() != original_manifest:
            raise Invalid('Manifest changed during review; no receipt written')
        receipt.replace(manifest_path)
    return {'recorded': {'route_id': route_id, **({'diagram': diagram} if drawn else {'rule_id': rule_id}), 'revision': revision},
            'next': 'Review the receipt diff, then build to refresh generated locations; no authored prose or tests were edited'}


def invalid_wiki_gate(report):
    broken = [row['id'] for row in report['routes'] if not row['valid']]
    return {'reason': 'invalid_wiki', 'detail': 'audit is not ready; routes with errors: ' + (', '.join(broken) or 'none') + '; see audit'}


STALE_INDEX_GATE = {'reason': 'stale_index',
                    'detail': 'docs/wiki/route-index.* does not match current sources; rerun build after review'}

def current_index(root, manifest, *, distinguish_source=False, stale_files=()):
    """Return the verified live projection or the existing find refusal."""
    report = audit(root, manifest)
    if not report['ready']:
        unavailable = [row['id'] for row in report['routes'] if row.get('error_code') == 'unresolved_source']
        if distinguish_source and unavailable:
            return None, {'reason': 'unresolved_source', 'detail': 'Cannot verify source for: ' + ', '.join(unavailable) + '; see audit'}
        return None, invalid_wiki_gate(report)
    current = snapshot(root, manifest)
    if live_index(manifest):
        return current, None
    stale, recorded = index_staleness(root, current)
    if stale:
        changes = stale_file_changes(root, recorded, current, stale_files)
        rules = carried_over_rules(recorded, current)
        return None, {**STALE_INDEX_GATE, **({'changes': changes} if changes else {}),
                      **({'rules_to_review': rules} if rules else {})}
    return current, None


def find_gate(root, manifest):
    return current_index(root, manifest)[1]


# A leader that only shares words must be ahead by more than this: half of the least one shared word adds.
TIE_MARGIN = 0.5


def leading_tie(hits):
    """The routes that tie with the leader, when there are two or more; otherwise none. When no whole alias matched
    the leader (`match_alias`), every route within TIE_MARGIN of it ties with it; when one did, only routes with the
    same score do, as before, so a longer whole alias still wins."""
    margin = TIE_MARGIN if hits and not hits[0].get('match_alias') else 0
    tied = [row for row in hits if round(hits[0]['match_score'] - row['match_score'], 2) <= margin]
    return tied if len(tied) > 1 else []


def navigation_view(gate):
    if gate is None:
        return {'state': 'open'}
    next_action = ('Run audit and repair the listed Wiki routes.' if gate['reason'] == 'invalid_wiki'
                   else 'Inspect the changed sources, then run build to refresh the index.')
    return {'state': 'closed', **gate, 'next': next_action + ' Rerun check --reviews.'}


@reading_once
def find(root, manifest, question):
    """Authoritative owner/section/evidence or an explicit fail-closed reason; never a guessed first match."""
    hits = rank(question, manifest['routes'])
    gate = find_gate(root, manifest)
    review_fields = {}
    if hits and not leading_tie(hits):
        reviews = section_reviews(root, manifest, hits[0]['id'])
        if reviews['rules']:
            review_fields = {'section_reviews': reviews, 'navigation_gate': navigation_view(gate)}
        if gate is None and not reviews['ready']:
            return {'determinable': False, 'reason': 'needs_review', 'detail': 'Bound rule evidence needs explicit review; build cannot clear this state',
                    'route_id': hits[0]['id'], **review_fields}
    if gate:
        return dict(determinable=False, **gate, **review_fields)
    if not hits:
        return {'determinable': False, 'reason': 'unknown', 'detail': 'No curated route matches; repair the route instead of guessing',
                'candidate_count': 0, 'unverified_candidates': unnamed_candidates(manifest, question)}
    tied = leading_tie(hits)
    if tied:
        candidates = [row['id'] for row in tied]
        return {'determinable': False, 'reason': 'ambiguous', 'detail': 'Top candidates tie; split the question or add aliases', 'candidates': candidates, 'candidate_count': len(hits)}
    try:
        row = resolve_route(root, hits[0], manifest['schema_version'])
    except (ValueError, OSError, SyntaxError, TypeError) as error:
        return {'determinable': False, 'reason': 'unresolved_source', 'detail': str(error), 'route_id': hits[0]['id'], 'candidate_count': len(hits)}
    evidence = row.get('evidence', {})
    symbols = {item['id']: item.get('symbol') for item in row['locations']}
    cited = [rule for rule in row.get('rules', []) if rule.get('source_ids')]
    calls = [{'diagram': diagram['path'], 'call': f'{symbols[edge["from"]]} -> {symbols[edge["to"]]}', **edge}
             for diagram in row.get('diagrams', []) for edge in diagram.get('calls', [])]
    drawn = diagram_reviews(root, manifest, row['id'])
    return {'determinable': True, **review_fields, **({'diagram_calls': calls} if calls else {}),
            **({'diagram_reviews': drawn} if drawn['diagrams'] else {}), 'owner': {'route_id': row['id'], 'title': row['title'], 'kind': row.get('kind'),
                                            'implementation': evidence.get('implementation'), 'reviewed_at': row.get('reviewed_at')},
            'sections': row.get('docs', []),
            'evidence': {'locations': [{'path': item['path'], 'line': item['line'], 'role': item['role'], 'sha256': item['sha256'],
                                        'reason': item.get('reason', ''),
                                        **({'whole_file': True} if item.get('whole_file') else {})}
                                       for item in row['locations']],
                         'observations': evidence.get('observations', []), 'rules': [rule['statement'] for rule in row.get('rules', [])],
                         'tests': row.get('tests', []), 'checks': [check['command'] for check in row.get('checks', [])]},
            'boundary': row.get('boundary'), 'unknowns': row.get('unknowns', []),
            'match': {'score': row['match_score'], 'runner_up': hits[1]['id'] if len(hits) > 1 else None,
                      'runner_up_score': hits[1]['match_score'] if len(hits) > 1 else None, 'candidate_count': len(hits)},
            'authority': ('positions computed from current sources' if live_index(manifest)
                          else 'on-disk route index matches current sources') + '; Git provenance and semantic accuracy not verified',
            **({'rule_reviews': {'declared': len(cited), 'opted_in': sum('review' in rule for rule in cited)}}
               if cited else {})}


def review_text(report):
    lines = []
    for rule in report.get('rules', []):
        lines.append('  review: ' + rule['rule_id'] + ' ' + rule['status'])
        lines.extend('    reason: ' + reason for reason in rule['reasons'])
        lines.extend('    next: ' + action for action in dict.fromkeys(issue['next'] for issue in rule['diagnostics']))
        if rule.get('recorded_revision') and not rule.get('reviewed_revision'):
            lines.append('    recorded revision: ' + rule['recorded_revision'])
        lines.extend(f'    live: [{t["path"]}:{t["line"]}]({t["locator"]})' for t in rule.get('current', []))
        for target in rule.get('reviewed', []):
            lines.append('    reviewed: ' + (f'[{target["git_object"]}]({target["url"]})' if target['url'] else target['git_object'] + '#L' + str(target['line'])))
    if report.get('semantic_validation'):
        lines.append('  semantic validation: ' + report['semantic_validation'])
    return lines


def find_text(result):
    if not result['determinable']:
        lines = [f'NOT DETERMINABLE ({result["reason"]}): {result["detail"]}']
        if result.get('candidates'):
            lines.append('  candidates: ' + ', '.join(result['candidates']))
        lines.extend(candidate_lines(result.get('unverified_candidates', [])))
        navigation = result.get('navigation_gate', {})
        if navigation.get('state') == 'closed':
            lines.append(f'  navigation: {navigation["reason"]}. {navigation["next"]}')
        lines.extend(carried_over_text(result.get('rules_to_review', []), '  rule to review: '))
        lines.extend(review_text(result.get('section_reviews', {})))
        return '\n'.join(lines)
    owner, match = result['owner'], result['match']
    lines = [f'OWNER {owner["route_id"]}: {owner["title"]} [{owner["kind"]}/{owner["implementation"]}] reviewed {owner["reviewed_at"] or "unknown"}']
    lines += ['  section: ' + item for item in result['sections']]
    lines += [f'  evidence: {where(item)} [{item["role"]}] sha256 {item["sha256"][:12]} — {item["reason"]}' for item in result['evidence']['locations']]
    lines += ['  rule: ' + rule for rule in result['evidence']['rules']]
    lines += [f'  call: {edge["call"]} at {edge["path"]}:{edge["line"]}' if edge['status'] == 'resolved' else
              f'  call UNRESOLVED: {edge["call"]} drawn in {edge["diagram"]}; {edge["detail"]}'
              for edge in result.get('diagram_calls', [])]
    lines.append(f'  match: {match["score"]} vs runner-up {match["runner_up"] or "none"} {match["runner_up_score"] or ""} of {match["candidate_count"]} candidates')
    lines.extend(review_text(result.get('section_reviews', {})))
    for item in result.get('diagram_reviews', {}).get('diagrams', []):
        lines.append(f'  diagram review: {item["diagram"]} {item["status"]}')
        lines.extend('    reason: ' + reason for reason in item['reasons'])
        lines.extend('    next: ' + action for action in dict.fromkeys(issue['next'] for issue in item['diagnostics']))
    reviews = result.get('rule_reviews', {})
    unrecorded = reviews.get('declared', 0) - reviews.get('opted_in', 0)
    if unrecorded:
        lines.append(f'  rule review: not recorded for {unrecorded} of {reviews["declared"]} rules; a rebuilt index does not '
                     'review a rule statement. Verify against the cited source and tests.')
    lines.append('  boundary: ' + (result['boundary'] or 'not recorded'))
    if result['unknowns']:
        lines.append('  unknowns: ' + ' | '.join(result['unknowns']))
    return '\n'.join(lines)


LEDGER_FIELDS = {
    'ledger': {'record', 'schema_version', 'project', 'data_class', 'predicate_version'},
    'baseline': {'record', 'id', 'query', 'method', 'elapsed_seconds'},
    'trial': {'record', 'id', 'query', 'condition', 'witness', 'eligible', 'route_id', 'found', 'cold', 'used', 'elapsed_seconds', 'baseline_id'},
}
CONDITIONS = {'wiki', 'stale', 'no-wiki'}
WITNESSES = {'independent', 'self'}


def read_ledger(path, manifest):
    """Strictly validate an explicit local JSONL ledger; any defect rejects the whole file."""
    def reject(line, message):
        raise Invalid(f'ledger line {line}: {message}')

    def seconds(value, line):
        if type(value) not in (int, float) or not 0 <= value <= 86400:
            reject(line, 'elapsed_seconds must be between 0 and 86400')

    try:
        if not path.is_file():
            raise Invalid('ledger must be a readable regular file')
        with path.open('rb') as stream:
            contents = stream.read(1_048_577)
        if len(contents) > 1_048_576:
            raise Invalid('ledger exceeds 1 MiB')
        raw = contents.decode('utf-8-sig').split('\n')
    except (OSError, UnicodeError):
        raise Invalid('ledger must be a readable UTF-8 file') from None
    if raw and raw[-1] == '':
        raw.pop()
    if not raw:
        raise Invalid('ledger is empty; the first line must be the ledger header record')
    header, baselines, trials = None, {}, {}
    for number, line in enumerate(raw, 1):
        if not line.strip():
            reject(number, 'blank line')
        if len(line) > 4096:
            reject(number, 'record exceeds 4096 characters')
        def no_duplicate_keys(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError('duplicate key')
                result[key] = value
            return result
        try:
            record = json.loads(line, object_pairs_hook=no_duplicate_keys)
        except (ValueError, RecursionError):
            reject(number, 'invalid JSON or duplicate field')
        if not isinstance(record, dict) or record.get('record') not in tuple(LEDGER_FIELDS):
            reject(number, 'record must be an object with record ledger|baseline|trial')
        kind = record['record']
        if set(record) != LEDGER_FIELDS[kind]:
            reject(number, f'{kind} fields must be exactly {sorted(LEDGER_FIELDS[kind])}')
        if kind == 'ledger':
            if number != 1 or header is not None:
                reject(number, 'ledger header must be the first and only header record')
            if record['schema_version'] != 1 or type(record['schema_version']) is not int:
                reject(number, 'ledger schema_version must be 1')
            if record['project'] != manifest['project']:
                reject(number, 'ledger project does not match manifest project')
            if record['data_class'] not in ('synthetic', 'public'):
                reject(number, 'data_class must be synthetic or public; private or raw transcripts are refused')
            if not text(record['predicate_version']):
                reject(number, 'predicate_version must be a nonempty string')
            header = record
            continue
        if header is None:
            reject(number, 'ledger header must come first')
        if not text(record['id']) or record['id'] in baselines or record['id'] in trials:
            reject(number, 'id must be a nonempty string unique across baselines and trials')
        if not text(record['query']):
            reject(number, 'query must be a nonempty string')
        seconds(record['elapsed_seconds'], number)
        if kind == 'baseline':
            if not text(record['method']):
                reject(number, 'baseline method must be a nonempty string')
            baselines[record['id']] = record
            continue
        if record['condition'] not in tuple(CONDITIONS) or record['witness'] not in tuple(WITNESSES):
            reject(number, 'condition must be wiki|stale|no-wiki and witness independent|self')
        if any(type(record[key]) is not bool for key in ('eligible', 'found', 'cold', 'used')):
            reject(number, 'eligible, found, cold and used must be booleans')
        if record['used'] and not (record['eligible'] and record['found'] and record['condition'] == 'wiki'):
            reject(number, 'used requires eligible wiki-condition discovery')
        route = record['route_id']
        if route is not None and (not text(route) or route not in {row['id'] for row in manifest['routes']}):
            reject(number, 'route_id is not in this manifest')
        if record['found'] != (route is not None):
            reject(number, 'found=true requires a route_id and found=false requires route_id null')
        if record['baseline_id'] is not None and not text(record['baseline_id']):
            reject(number, 'baseline_id must be null or a nonempty string')
        trials[record['id']] = (number, record)
    if header is None:
        raise Invalid('ledger line 1: missing ledger header record')
    paired = set()
    for number, trial in trials.values():
        ref = trial['baseline_id']
        if ref is None:
            continue
        if ref in paired or not trial['used']:
            reject(number, 'baseline must be unique to one eligible trial that used the wiki')
        paired.add(ref)
        if ref not in baselines:
            reject(number, 'baseline_id does not name a baseline record')
        if baselines[ref]['query'] != trial['query']:
            reject(number, 'baseline query differs from the trial query; pairs must share the exact query')
    return header, list(baselines.values()), [trial for _, trial in trials.values()]


def measure(manifest, header, baselines, trials):
    """Witnessed-use tiers with explicit denominators; no savings claim without a paired baseline."""
    wiki = [row for row in trials if row['condition'] == 'wiki']
    eligible = [row for row in wiki if row['eligible']]
    independent = [row for row in eligible if row['witness'] == 'independent' and row['cold']]
    selfw = [row for row in eligible if row['witness'] == 'self' and row['cold']]
    def matches_leader(row):
        top = rank(row['query'], manifest['routes'])
        return bool(top and top[0]['id'] == row['route_id'] and not leading_tie(top))

    agreement = [row for row in wiki if row['found']]
    agreed = sum(matches_leader(row) for row in agreement)
    controls = {}
    anomalies = []
    for condition in ('stale', 'no-wiki'):
        rows = [row for row in trials if row['condition'] == condition]
        anomalies += [condition for row in rows if row['found']]
        controls[condition] = ratio(sum(not row['found'] for row in rows), len(rows)) if rows else NOT_MEASURED
    positive = any(row['found'] and matches_leader(row) for row in independent)
    negative = all(value != NOT_MEASURED for value in controls.values())
    validated = positive and negative and not anomalies
    return {
        'data_class': header['data_class'],
        'records': {'baselines': len(baselines), 'trials': len(trials), 'wiki_condition_trials': len(wiki)},
        'denominators': 'cold/self discovery: eligible cold wiki-condition trials by witness; eligible_use: explicitly used among all eligible wiki-condition trials',
        'cold_discovery': ratio(sum(row['found'] for row in independent), len(independent)) if independent else NOT_MEASURED,
        'self_witnessed_discovery': ratio(sum(row['found'] for row in selfw), len(selfw)) if selfw else NOT_MEASURED,
        'eligible_use': ratio(sum(row['used'] for row in eligible), len(eligible)) if eligible else NOT_MEASURED,
        'ineligible_trials': len(wiki) - len(eligible),
        'unknown_under_wiki': {'count': sum(not row['found'] for row in wiki)},
        'routing_agreement': ratio(agreed, len(agreement)) if agreement else NOT_MEASURED,
        'time_savings': NOT_MEASURED,
        'timing_scope': 'Not measured: same query alone does not verify equivalent task, model, conditions or correctness',
        'negative_controls': controls, 'control_anomalies': anomalies,
        'probe_validated': validated,
        'probe_note': ('routing-agreeing independent cold discovery plus both fail-closed controls supplied' if validated else
                       'needs routing-agreeing independent cold discovery and both fail-closed stale and no-wiki controls, with no control that found a route'),
        'scope': 'Witnessed records as supplied; the helper did not observe the trials and cannot verify witness independence'}


def tiered_eval(root, manifest, taskfile, ledger_path=None):
    report = evaluate(root, manifest, taskfile)
    compound = []
    compound_inputs = {row['id']: row['required_routes'] for row in taskfile.get('tasks', [])
                       if 'required_routes' in row}
    route_ids = {row['id'] for row in manifest['routes']}
    for row in report['tasks']:
        required = compound_inputs.get(row['id'])
        if row['id'] not in compound_inputs:
            continue
        if not strings(required) or len(required) != 2 or len(set(required)) != 2 or set(required) - route_ids:
            raise Invalid('required_routes must name exactly two distinct manifest routes')
        expected, actual = set(required), set(row['actual'])
        missing, unexpected = sorted(expected - actual), sorted(actual - expected)
        compound.append({'id': row['id'], 'missing_routes': missing, 'unexpected_routes': unexpected,
                         'passed': not missing and not unexpected and row['locations_ok']})
    passed = report['passed'] and all(case['passed'] for case in compound)
    tiers = {'fixture_reachability': {'basis': 'deterministic curated self-test against declared expected routes',
                                     **report, 'passed': passed, 'compound_cases': compound, 'compound_scope': 'explicit required_routes, exact top two',
                                     'compound_exact': ratio(sum(case['passed'] for case in compound), len(compound))
                                     if compound else NOT_MEASURED},
             'cold_discovery': NOT_MEASURED, 'eligible_use': NOT_MEASURED, 'time_savings': NOT_MEASURED,
             'negative_controls': NOT_MEASURED}
    if ledger_path is not None:
        header, baselines, trials = read_ledger(ledger_path, manifest)
        measured = measure(manifest, header, baselines, trials)
        tiers.update({key: measured.pop(key) for key in ('cold_discovery', 'eligible_use', 'time_savings', 'negative_controls')})
        tiers['witnessed'] = measured
    return {'passed': passed, 'tiers': tiers,
            'ledger_supplied': ledger_path is not None,
            'distinction': 'fixture reachability is deterministic and self-authored; the other tiers exist only when an explicit vetted ledger is supplied'}


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def require_supported_python(argv=None) -> None:
    """Fail clearly instead of with a version-specific TypeError deep in a command. For `check` the interpreter is
    not named by its path: a path is what `check` keeps back, and the rules that read one need the newer Python."""
    if sys.version_info < (3, 10):
        found = '.'.join(map(str, sys.version_info[:3]))
        given = [str(given) for given in (sys.argv[1:] if argv is None else argv)]
        for_check = [given for given in given if not given.startswith('-')][:1] == ['check']
        sys.stderr.write(
            f'project-wiki needs Python 3.10+; {"this interpreter" if for_check else sys.executable} is {found}. '
            'Rerun with an installed Python 3.10+ interpreter.\n')
        raise SystemExit(2)


class CommandParser(argparse.ArgumentParser):
    """A parser that says of a refused argument what argparse says, except for the arguments of `check`, where
    refused_argument keeps back what private_information would list. `given` holds the arguments parsed_arguments
    handed over last and `for_check` is set by it and by build_parser: a parser that is used by itself reads what
    the last call left there."""
    for_check = False
    given = ()

    def error(self, message):
        super().error(refused_argument(message, CommandParser.given) if self.for_check else message)


def build_parser():
    parser = CommandParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('query', 'task', 'list', 'audit', 'build', 'check', 'evaluate', 'find', 'status', 'eval', 'review', 'context'):
        sub = commands.add_parser(command)
        sub.add_argument('--root', type=Path, default=Path.cwd())
        if command in ('query', 'find'):
            sub.add_argument('question')
            sub.add_argument('--json', action='store_true')
        if command == 'context':
            selection = sub.add_mutually_exclusive_group(required=True)
            selection.add_argument('question', nargs='?', help='Task to route through the current Wiki')
            selection.add_argument('--task', dest='named_question', help='Named form of the task argument')
            selection.add_argument('--file', action='append', help='Exact project-relative path; repeat to include more files')
            sub.add_argument('--cursor', help='Exact continuation from the previous context part')
            sub.add_argument('--history', nargs='?', type=int, const=3, choices=range(1, 11), metavar='N',
                             help='With --file: also list the last N (default 3) changes to each file from Git history; nothing is stored')
            sub.add_argument('--all-commits', action='store_true',
                             help='With --history: every commit that touched the file, not only those on the first-parent line')
        if command == 'query':
            sub.add_argument('--limit', type=int, choices=range(1, 6), default=2)
            sub.add_argument('--brief', action='store_true',
                             help='Only each route, its sections and where its source is; reuse lines stay')
        if command == 'audit':
            sub.add_argument('--changed-file', action='append', default=[])
            sub.add_argument('--diagram-offset', type=int, default=0)
            sub.add_argument('--diagram-limit', type=int, default=20)
        if command in ('evaluate', 'eval'):
            sub.add_argument('--tasks', type=Path, required=True)
        if command == 'eval':
            sub.add_argument('--ledger', type=Path, default=None,
                             help='Opt-in: explicit local JSONL of vetted synthetic/public witnessed trials; any defect rejects the whole file')
        if command == 'check':
            sub.for_check = True
            sub.add_argument('--reviews', action='store_true',
                             help='Fail if any opted-in rule or diagram lacks a current explicit review')
            sub.add_argument('--base-root', type=Path,
                             help='Checkout of the base revision: fail on a rule or diagram left unchanged while a source it cites changed')
            sub.add_argument('--authored-page', action='append', default=[], metavar='PATH',
                             help='Report literal Markdown link issues on this page without changing readiness (repeatable)')
            sub.add_argument('--visibility', choices=('public', 'internal', 'private'),
                             help='Visibility of the place the branch goes to; private information is listed by the '
                                  'stricter of this and what the manifest states')
            scope = sub.add_mutually_exclusive_group()
            scope.add_argument('--base', metavar='REVISION',
                               help='List private information in the commits after this revision up to HEAD '
                                    '(default: after the common ancestor of HEAD and origin/HEAD)')
            scope.add_argument('--snapshot', action='store_true',
                               help='List private information in every file HEAD tracks instead of in the commits of a branch')
        if command == 'review':
            sub.add_argument('route_id')
            sub.add_argument('rule_id', nargs='?')
            sub.add_argument('--diagram', help='Record the receipt for this declared diagram path instead of a rule')
            sub.add_argument('--revision', required=True)
            sub.add_argument('--repository-url', help='Explicit HTTPS repository URL for GitHub-compatible immutable blob links; never inferred from remotes')
        if command == 'task':
            sub.add_argument('task_id', nargs='?')
    terms = commands.add_parser('terms', help='Inspect declared term bindings and structural drift')
    terms.add_argument('--root', type=Path, default=Path.cwd())
    terms.add_argument('term', nargs='?')
    terms.add_argument('--path')
    terms.add_argument('--key')
    terms.add_argument('--check', action='store_true')
    terms.add_argument('--rename')
    locate = commands.add_parser('locate', help='Verify a location in a selected current file')
    locate.add_argument('--root', type=Path, default=Path.cwd())
    paths = locate.add_mutually_exclusive_group(required=True)
    paths.add_argument('--file', dest='path', help='Repository-relative file path')
    paths.add_argument('--at', action='append', nargs=2, metavar=('FILE', 'SELECTOR'),
                       help='Check a file and a symbol:NAME or needle:TEXT; repeat for more locations')
    selector = locate.add_mutually_exclusive_group()
    selector.add_argument('--symbol', help='Bare Python declaration name or the full dotted name')
    selector.add_argument('--needle', help='Literal text that occurs on exactly one line')
    locate.add_argument('--revision', help='Full local Git commit for verified permalinks')
    locate.add_argument('--repository-url', help='Explicit HTTPS repository URL for verified permalinks')
    locate.set_defaults(usage_error=locate.error)
    adopt = commands.add_parser('adopt', help='Survey an existing wiki and list what the manifest form still lacks')
    adopt.add_argument('--root', type=Path, default=Path.cwd())
    adopt.add_argument('--docs', action='append', default=[], metavar='DIR',
                       help='Documentation directory to read instead of the default search; repeatable')
    adopt.add_argument('--exclude', action='append', default=[], metavar='PATH',
                       help='Page or directory to leave out, for example a generated index; repeatable')
    adopt.add_argument('--file', action='append', default=[], metavar='PATH',
                       help='Limit the survey to pages that cite this file; repeatable')
    adopt.add_argument('--detail', action='store_true', help='List every citation and the full draft routes')
    adopt.add_argument('--write', action='store_true',
                       help='Create docs/wiki/routes.json from the draft, or add routes for pages that have none')
    adopt.add_argument('--follow-pages', action='store_true',
                       help='With --write: add to each route adopt derived the declarations its page has come to cite')
    adopt.add_argument('--single-sources', action='store_true',
                       help='Draft reuse rules from the project\'s own statements that name the one implementation to use')
    adopt.add_argument('--accept', action='append', default=[], metavar='NAME',
                       help='With --single-sources: the candidate to record, by symbol name; repeatable')
    return parser


def run_build(root, current):
    """build: the only command that writes the generated index."""
    if current.get('route_index') == 'live':
        machine, human = index_paths(root)
        human.parent.mkdir(parents=True, exist_ok=True)
        human.write_text(route_view(current), encoding='utf-8', newline='\n')
        removed = []
        if machine.exists():
            machine.unlink()
            removed.append(machine.relative_to(root).as_posix())
        emit({'built': len(current['routes']), 'outputs': [human.relative_to(root).as_posix()],
              **({'removed': removed} if removed else {})})
        return 0
    carried = carried_over_rules(index_staleness(root, current)[1], current)
    machine, human = index_paths(root)
    machine.parent.mkdir(parents=True, exist_ok=True)
    human.write_text(markdown_index(current), encoding='utf-8', newline='\n')
    machine.write_text(json.dumps(current, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    emit({'built': len(current['routes']), 'outputs': [machine.relative_to(root).as_posix(), human.relative_to(root).as_posix()],
          **({'rules_to_review': carried, 'rules_to_review_note': CARRIED_OVER_NOTE} if carried else {})})
    return 0


def reuse_notices(root, manifest, base_root):
    """New declarations that resemble a registered single implementation. A notice; it never changes the result."""
    if not any(isinstance(rule, dict) and rule.get('reuse') is True
               for row in manifest['routes'] for rule in row.get('rules', [])):
        return {'status': 'no_reuse_rules'}
    if not base_root.is_dir():
        return {'status': 'no_base_tree'}
    adoption = runpy.run_path(str(Path(__file__).with_name('adoption.py')))
    return adoption['duplicate_notices'](SimpleNamespace(**globals()), root, base_root, manifest)


def unrouted_additions(root, manifest, base_root):
    """Code files added since the base tree that no route names. A notice; it never changes the result."""
    adoption = runpy.run_path(str(Path(__file__).with_name('adoption.py')))
    return adoption['unrouted_additions'](SimpleNamespace(**globals()), root, base_root, manifest)


def private_information(root, manifest, args):
    """check: private information in what the branch adds, listed by the visibility the manifest states for its
    repository, or None when neither the manifest nor the command line asks for it."""
    if not private_information_asked(manifest, args):
        return None
    reader = runpy.run_path(str(Path(__file__).with_name('private_information.py')))
    stated = manifest.get('repository') or {}
    return reader['section'](SimpleNamespace(**globals()), root, stated, args.base, args.snapshot, args.visibility)


def private_information_asked(manifest, args):
    """Whether `check` lists private information: the manifest states something about its repository, or the
    command line names a base, a snapshot or a destination."""
    return (manifest.get('repository') is not None or args.base is not None or bool(args.snapshot)
            or args.visibility is not None)


def without_kept_back_text(manifest):
    """What gives a report of `check` back with every text replaced that private_information would list for a
    repository that is not private: what that section names by its place is printed by no other part of the same
    output, whether a file name, the state of a plan row or what a source was searched for. The section itself is
    left as it is; a key that is replaced is numbered, so that two of them stay apart."""
    reader = runpy.run_path(str(Path(__file__).with_name('private_information.py')))
    hidden, fixed = reader['kept_back'](manifest.get('repository') or {}), reader['KEPT_BACK']

    def shown(found, top=False):
        if isinstance(found, dict):
            made, count = {}, 0
            for key, value in found.items():
                if isinstance(key, str) and hidden(key):
                    count += 1
                    key = f'{fixed} ({count})'
                made[key] = value if top and key == 'private_information' else shown(value)
            return made
        if isinstance(found, list):
            return [shown(value) for value in found]
        return fixed if isinstance(found, str) and hidden(found) else found
    return lambda report: shown(report, True)


FORESEEN = (ValueError, OSError, SyntaxError, TypeError, KeyError)
ERROR_KEPT_BACK = 'an error whose text is not printed: the rules that say what check may print could not be read'


def check_error(error, manifest, foreseen):
    """What `check` prints for an error in place of its report: the text of the error, replaced by the fixed
    sentence of without_kept_back_text when it holds what private_information would list, by the allowed strings
    of the manifest when it was read and by none when it was not. An error whose text is replaced, and one nobody
    foresaw, comes with its type and with the line of the helper that raised it, by file name, so that it can be
    found without a traceback, which would name the folders of this machine."""
    frames = traceback.extract_tb(error.__traceback__)
    own = [frame for frame in frames if Path(frame.filename).parent == Path(__file__).parent] or frames
    place = f'{Path(own[-1].filename).name}:{own[-1].lineno} in {own[-1].name}' if own else 'not known'
    said = without_kept_back_text(manifest or {})(
        {'valid': False, **({} if foreseen else {'error_code': 'unexpected_error'}), 'error': str(error),
         'error_type': type(error).__name__, 'raised_at': place})
    if foreseen and said['error'] == str(error):
        del said['error_type'], said['raised_at']
    return said


def print_check_error(error, manifest, foreseen):
    """Print what check_error gives and answer with the exit code. Where the rules cannot be read, one fixed
    sentence stands for the error, and where nothing can be printed nothing is: an error raised from here would
    print the first one in its traceback."""
    try:
        emit(check_error(error, manifest, foreseen))
    except Exception:
        try:
            emit({'valid': False, 'error': ERROR_KEPT_BACK})
        except Exception:
            pass
    return 1


def refused_argument(message, given=()):
    """What is said of an argument of `check` that argparse refuses: its message, with the part after the first
    colon replaced by the fixed sentence when the message holds what private_information would list, and the
    whole message when the part before the colon does or no colon parts them. The message is read as every text
    of the output is, so with the escapes undone that argparse writes a value with, and a value joined to the
    option `-h` is kept back that way. An argument the message repeats, or the value joined to an option with
    `=`, is also read by itself, as it was given. No manifest is read by then, so no string is allowed."""
    try:
        shown = without_kept_back_text({})
        fixed = shown([message])[0]
        head, colon, rest = message.partition(': ')
        if fixed == message:
            parts = [part for text in given for part in ((text, text.partition('=')[2]) if text.startswith('-') else (text,))]
            repeated = [text for text in parts if text and (text in message or repr(text) in message)]
            replaced = [new for old, new in zip(repeated, shown(repeated)) if new != old]
            if not replaced:
                return message
            return head + colon + replaced[0] if colon and shown([head]) == [head] else replaced[0]
        if not colon or shown([head, rest]) != [head, fixed]:
            return fixed
        return head + colon + fixed
    except Exception:
        return ERROR_KEPT_BACK


def parsed_arguments(argv):
    """The arguments of a command. What no parser takes is refused in the words of argparse, for `check` by
    refused_argument."""
    parser = build_parser()
    argv = list(sys.argv[1:] if argv is None else argv)  # read once: the arguments may be given as an iterator
    CommandParser.given = [str(given) for given in argv]
    # an option before the word `check` is refused by this parser, and it is an argument of `check` all the same
    parser.for_check = [given for given in CommandParser.given if not given.startswith('-')][:1] == ['check']
    args, extra = parser.parse_known_args(argv)
    if extra:
        message = 'unrecognized arguments: ' + ' '.join(extra)
        parser.error(refused_argument(message, extra) if args.command == 'check' else message)
    return args


def run_check(root, manifest, args, report, current, reviews, drawn, authored, private=None):
    """check: compare the stored index with current sources and report. It never writes."""
    live = current.get('route_index') == 'live'
    problems = view_problems(root, current) if live else []
    stale, recorded = (bool(problems), None) if live else index_staleness(root, current)
    carried = carried_over_rules(recorded, current) if stale else []
    calls = report.get('diagram_calls')
    if calls and calls['unresolved']:
        calls = dict(calls, next='Review the change, then redraw the arrow and update or remove its calls entry '
                                 'in docs/wiki/routes.json, and run build.')
    compared = base_comparison(root, manifest, args.base_root.resolve()) if args.base_root else None
    if compared and (compared['rules_to_review'] or compared['diagrams_to_review']):
        compared['next'] = BASE_COMPARISON_NEXT
    plans = plan_sections(root, manifest)
    ready = (not stale and (reviews is None or reviews['ready']) and (drawn is None or drawn['ready'])
             and not (calls and calls['unresolved']) and not (compared and 'next' in compared)
             and (plans is None or plans['ready']))
    ready = ready and (private is None or private['ready'])
    shown = without_kept_back_text(manifest) if private is not None else (lambda found: found)
    emit(shown({'valid': True, 'snapshot_stale': stale, 'ready': ready, **({'view_problems': problems} if live else {}),
          **({'base_comparison': compared} if compared is not None else {}),
          **({'reuse_notices': reuse_notices(root, manifest, args.base_root.resolve()),
              'unrouted_additions': unrouted_additions(root, manifest, args.base_root.resolve())} if args.base_root else {}),
          **authored,
          **({'diagram_calls': calls} if calls else {}),
          **({'section_reviews': reviews} if reviews is not None else {}),
          **({'diagram_reviews': drawn} if drawn and drawn['diagrams'] else {}),
          **({'plan_sections': plans} if plans is not None else {}),
          **({'private_information': private} if private is not None else {}),
          **({'navigation_gate': navigation_view(STALE_INDEX_GATE if stale and not live else None)}
             if reviews and reviews['rules'] else {}),
          'route_count': len(current['routes']), 'structural_minimum': report['structural_minimum'],
          'diagram_coverage': report['diagram_coverage'],
          **({'rules_to_review': carried, 'rules_to_review_note': CARRIED_OVER_NOTE} if carried else {}),
          'scope': 'structure and drift, not semantic truth or runtime acceptance'}))
    return 0 if ready else 1


def run_adopt(root, args):
    """adopt: survey an existing wiki; only --write touches the manifest, and an existing route only with
    --follow-pages, which adds sources to routes adopt derived."""
    adoption = runpy.run_path(str(Path(__file__).with_name('adoption.py')))
    try:
        code, result = adoption['run'](SimpleNamespace(**globals()), root, args)
    except (ValueError, OSError, SyntaxError, TypeError, KeyError) as error:
        code, result = 1, {'valid': False, 'error_code': 'survey_failed', 'error': str(error)}
    emit(result)
    return code


def main(argv=None):
    """Run one command. Where `check` lists private information, or its manifest could not be read and so nothing
    says that it does not, no error ends it in a traceback or in a text the section would list."""
    require_supported_python(argv)
    args = parsed_arguments(argv)
    if args.command != 'check':
        return run_command(args)
    read = []
    try:
        return run_command(args, read)
    except Exception as error:
        foreseen = isinstance(error, FORESEEN)
        if not read or private_information_asked(read[0], args):
            return print_check_error(error, read[0] if read else None, foreseen)
        if not foreseen:
            raise
        emit({'valid': False, 'error': str(error)})
        return 1


def run_command(args, read=None):
    """What main does for the arguments of a command; the manifest is put into `read` once it was read."""
    root = args.root.resolve()
    if args.command == 'adopt':
        return run_adopt(root, args)
    try:
        if args.command == 'locate':
            if (args.revision is None) != (args.repository_url is None):
                args.usage_error('--revision and --repository-url must be supplied together')
            permalink_for = (locate_permalink_verifier(root, args.repository_url, args.revision)
                             if args.revision is not None else None)
            if args.at:
                if args.symbol is not None or args.needle is not None:
                    args.usage_error('--at supplies its own selector')
                result = locate_batch(root, args.at, permalink_for)
                emit(result)
                return 0 if result['valid'] else 1
            if args.symbol is None and args.needle is None:
                args.usage_error('--file requires --symbol or --needle')
            if permalink_for is not None:
                selector_arg = 'symbol:' + args.symbol if args.symbol is not None else 'needle:' + args.needle
                result = locate_batch(root, [(args.path, selector_arg)], permalink_for)
                emit(result['locations'][0])
                return 0 if result['valid'] else 1
            selector = {'symbol': args.symbol} if args.symbol is not None else {'needle': args.needle}
            location = resolve_source(root, {'path': args.path, **selector}, qualify_symbol=True)
            emit({'valid': True, 'location': location, 'scope': 'current file location'})
            return 0
        if args.command == 'terms':
            import term_bindings
            if sum((bool(args.term), bool(args.path), args.check)) != 1 or (args.key and not args.path) or (args.rename and not args.term):
                raise ValueError('Choose one term, --path, or --check; --key requires --path and --rename requires a term')
            if args.rename is not None and not term_bindings.nonempty(args.rename):
                raise ValueError('Rename form must be a non-empty single-line string')
            bindings = term_bindings.load(root)
            if args.check:
                drift = term_bindings.check(root, bindings, verify_ref)
                print('\n'.join(drift) if drift else 'No declared term drift found.')
                return 1 if drift else 0
            if args.path:
                term_bindings.path_name(args.path)
                selected = [b for b, _ in term_bindings.matches(bindings, args.path, args.key)]
            else:
                selected = [b for b in bindings if b['term'] == args.term or args.term in b.get('forms', {}).values()]
            if not selected:
                print('No matching term bindings.')
                return 1
            for b in selected:
                print('TERM: ' + b['term'] + ((' → ' + args.rename + ' (preview only)') if args.rename else ''))
                print('  implementation: ' + b['implementation']['path'] + ' » ' + b['implementation']['symbol'])
                for surface in b['surfaces']:
                    print('  surface: ' + surface['path'] + ' ' + term_bindings.locator(surface) + ((' [' + surface['locale'] + ']') if 'locale' in surface else ''))
                print('  owner: ' + b['owner'])
            return 0
        manifest = load(root)
        if read is not None:
            read.append(manifest)
        if args.command == 'review':
            emit(record_review(root, manifest, args.route_id, args.rule_id, args.revision, args.repository_url, args.diagram))
            return 0
        if args.command == 'context':
            return print_context(root, manifest, args)
        if args.command == 'find':
            result = find(root, manifest, args.question)
            emit(result) if args.json else print(find_text(result))
            return 0 if result['determinable'] else 1
        if args.command == 'status':
            navigation = find_gate(root, manifest)
            gate = navigation
            reviews = section_reviews(root, manifest)
            drawn = diagram_reviews(root, manifest)
            if gate is None and not reviews['ready']:
                gate = {'reason': 'needs_review', 'detail': 'At least one opted-in rule needs explicit evidence review'}
            emit({'wiki': 'present', 'schema_version': manifest['schema_version'], 'project': manifest['project'],
                  'route_count': len(manifest['routes']), 'find_gate': 'open' if gate is None else 'closed',
                  **({'closed_reason': gate['reason'], 'detail': gate['detail']} if gate else {}),
                  **({'section_reviews': reviews, 'navigation_gate': navigation_view(navigation)} if reviews['rules'] else {}),
                  **({'diagram_reviews': drawn} if drawn['diagrams'] else {}),
                  'measurement': NOT_MEASURED + '; opt in with eval --ledger <vetted.jsonl>',
                  'scope': 'structure and drift, not semantic truth or runtime acceptance'})
            return 0 if gate is None else 1
        if args.command == 'eval':
            report = tiered_eval(root, manifest, read_json(args.tasks), args.ledger)
            emit(report)
            return 0 if report['passed'] else 1
        if args.command == 'task':
            emit(task_outline(root, manifest, args.task_id) if args.task_id else
                 {'task_maps': [{'id': item['id'], 'title': item['title'], 'scope': item['scope']} for item in task_maps(manifest)]})
            return 0
        if args.command == 'list':
            print('\n'.join(row['id'] + ': ' + row['title'] for row in manifest['routes']))
            return 0
        if args.command == 'query':
            hits = query(root, manifest, args.question, args.limit)
            candidate_count = len(rank(args.question, manifest['routes']))
            reuse = reuse_matches(root, manifest, args.question, {row['id'] for row in hits})
            unverified = [] if hits else unnamed_candidates(manifest, args.question)
            beside = {} if hits else {'unverified_candidates': unverified}
            if args.brief and args.json:
                emit({'query': args.question, 'candidate_count': candidate_count,
                      'truncated': candidate_count > len(hits), 'reuse': reuse, 'matches': brief_matches(hits), **beside})
            elif args.brief:
                print('\n'.join([*reuse_text(reuse), brief_text(brief_matches(hits), candidate_count) or query_text([]),
                                 *candidate_lines(unverified)]))
            elif args.json:
                emit({'query': args.question, 'candidate_count': candidate_count,
                      'truncated': candidate_count > len(hits), 'reuse': reuse, 'matches': hits, **beside})
            else:
                print('\n'.join([*reuse_text(reuse), query_text(hits, candidate_count), *candidate_lines(unverified)]))
            return 1 if any(row.get('warning') for row in hits) else 0
        if args.command == 'evaluate':
            report = evaluate(root, manifest, read_json(args.tasks))
            emit(report)
            return 0 if report['passed'] else 1
        report = audit(root, manifest)
        if args.command == 'audit':
            if args.changed_file:
                review = diagram_review(root, manifest, args.changed_file, args.diagram_offset, args.diagram_limit)
                report['native_diagram_inventory'] = review.pop('native_diagram_inventory')
                report['diagram_review'] = review
            else:
                _, report['native_diagram_inventory'] = scan_native_diagrams(root, declared_diagram_paths(manifest))
            emit(report)
            return 0 if report['ready'] else 1
        reviews = section_reviews(root, manifest) if args.command == 'check' and args.reviews else None
        authored = ({'authored_links': authored_link_report(root, args.authored_page)}
                    if args.command == 'check' and args.authored_page else {})
        private = private_information(root, manifest, args) if args.command == 'check' else None
        if not report['ready']:
            if reviews and reviews['rules']:
                report.update(section_reviews=reviews, navigation_gate=navigation_view(invalid_wiki_gate(report)))
            shown = without_kept_back_text(manifest) if private is not None else (lambda found: found)
            emit(shown({**report, **authored, **({'private_information': private} if private is not None else {})}))
            return 1
        drawn = diagram_reviews(root, manifest) if args.command == 'check' and args.reviews else None
        current = snapshot(root, manifest)
        if args.command == 'build':
            return run_build(root, current)
        return run_check(root, manifest, args, report, current, reviews, drawn, authored, private)
    except MissingManifest as error:
        marker_paths = ('docs/wiki/INDEX.md', 'docs/wiki/MAP.md', 'scripts/wiki-task.ts', 'scripts/wiki-task.py')
        result = {
            'valid': False, 'error_code': 'helper_manifest_missing', 'error': str(error),
            'native_markers': [name for name in marker_paths if project_file_exists(root, name)],
            'next_step': ('Run wiki.py adopt to see which existing pages already cite code and what the manifest form '
                          'still lacks; add --file PATH to scope it to this task. A project that runs its own wiki '
                          'router keeps it: use workflow.py prepare with explicit --files, a reviewed --native-argv '
                          'prefix and --runtime-input plus execution opt-in, and see the native-wiki-adoption guide.'),
            'reference': 'references/native-wiki-adoption.md', 'native_execution': 'not performed',
        }
        if args.command in ('find', 'status', 'context'):
            result.update(determinable=False, reason='no_wiki', wiki='absent', find_gate='closed')
        if args.command == 'context':
            candidates = sphinx_doc_candidates(root)
            if candidates:
                result.update(
                    reason='native_docs_candidates', wiki='unverified', native_doc_candidates=candidates,
                    next_step=('Read the unverified native documentation entry candidates. Follow their contents '
                               'to the relevant guide, API reference, source and tests. Owner remains unresolved. '
                               'Native router execution requires a reviewed command and explicit opt-in.'),
                )
            if args.history is not None and args.file:
                try:
                    names = list(dict.fromkeys(context_file(root, name) for name in args.file))
                    result['file_history'] = file_history(root, names, args.history, args.all_commits)
                except (ValueError, OSError):
                    result['file_history'] = {'status': 'unavailable', 'reason': 'invalid_input', 'files': []}
        emit(result)
        return 2
    except FORESEEN as error:
        if args.command == 'context':
            detail = (str(error).splitlines() or ['Invalid request'])[0][:400]
            print('CONTEXT UNAVAILABLE (invalid_input): ' + detail)
            return 1
        if args.command == 'check':
            raise  # main says it
        emit({'valid': False, 'error': str(error)})
        return 1


def context_file(root, name):
    path = local(root, name).relative_to(root).as_posix()
    if path == '.' or '..' in name.split('/'):
        raise Invalid('Context files must be project-relative file paths without traversal')
    return path


def route_file_references(row):
    """Use existing declarations for exact file edges, independent of task ranking."""
    sources = {item['path'] for item in row.get('sources', [])}
    references = [*row.get('docs', []), *row.get('tests', []),
                  *(item['path'] for item in row.get('diagrams', []))]
    return sources | {reference.partition('#')[0] for reference in references}


def indexed_source_hashes(index, paths):
    """Collect the whole-file hashes assigned by resolve_source, regardless of selector."""
    hashes = {}
    if not isinstance(index, dict) or index.get('schema_version') != 2:
        return hashes
    routes = index.get('routes')
    if not isinstance(routes, list):
        return hashes
    for route in routes:
        locations = route.get('locations') if isinstance(route, dict) else None
        if not isinstance(locations, list):
            return {}
        for location in locations:
            path = location.get('path') if isinstance(location, dict) else None
            if not isinstance(path, str):
                return {}
            if path not in paths:
                continue
            digest = location.get('sha256')
            valid = isinstance(digest, str) and re.fullmatch(r'[0-9a-f]{64}', digest)
            hashes.setdefault(path, set()).add(digest if valid else None)
    return {path: next(iter(values)) for path, values in hashes.items()
            if len(values) == 1 and None not in values}


def stale_file_changes(root, recorded, current, files):
    if not files:
        return []
    try:
        paths = dict.fromkeys(context_file(root, name) for name in files)
    except (ValueError, OSError):
        return []
    live = indexed_source_hashes(current, paths)
    old = indexed_source_hashes(recorded, live)
    lines = []
    remaining_bytes = 2400
    hidden = 0
    for path in paths:
        if path not in old or old[path] == live[path]:
            continue
        label = repr(path)[1:-1]
        line = f'INPUT FINGERPRINT DIFFERS {label}: indexed sha256 {old[path]}; current sha256 {live[path]}'
        size = len(line.encode('utf-8')) + 1
        if size > remaining_bytes:
            hidden += 1
            continue
        lines.append(line)
        remaining_bytes -= size
    if hidden:
        lines.append(f'{hidden} changed requested files omitted to fit the display budget.')
    return lines


def missing_path_lines(root, names):
    """One line for each requested path that is not there, with up to three files of the same name. The path is not
    replaced: the file may still have to be created."""
    if not names:
        return []
    adoption = runpy.run_path(str(Path(__file__).with_name('adoption.py')))
    lines = []
    for name, alike in adoption['same_name_elsewhere'](SimpleNamespace(**globals()), root, names).items():
        line = f'NO SUCH FILE {name}: a file still to be created, or a mistyped path.'
        if alike:
            line += ' Same name elsewhere: ' + ', '.join(alike[:3])
            line += f' and {len(alike) - 3} more' if len(alike) > 3 else ''
        lines.append(line)
    return lines


def context_lines(root, manifest, question, files):
    index, gate = current_index(root, manifest, distinguish_source=True, stale_files=files)
    if gate:
        return gate['reason'], [f'CONTEXT UNAVAILABLE ({gate["reason"]}): {gate["detail"]}',
                   *gate.get('changes', []),
                   *carried_over_text(requested_carried_over(root, gate.get('rules_to_review', []), files), 'STATEMENT TO REVIEW: '),
                   'NEXT READ: project engineering entry and current source; review the Wiki index before using its routes.'], None
    routes = index['routes']
    if files:
        requested = list(dict.fromkeys(context_file(root, name) for name in files))
        edges = [(row['id'], {context_file(root, ref) for ref in route_file_references(row)}) for row in routes]
        by_file = {name: [owner for owner, refs in edges if name in refs] for name in requested}
        missing = sum(not owners for owners in by_file.values())
        selected = {owner for owners in by_file.values() for owner in owners}
        chosen = [row for row in routes if row['id'] in selected]
        lines = [f'CONTEXT {"PARTIAL (unregistered)" if missing else "CURRENT"}: '
                 f'{len(chosen)} declared routes; {missing} of {len(requested)} files unregistered.']
        if missing:
            lines.append('NEXT READ: project engineering entry for shared rules and file placement; '
                         'inspect current source for files with unknown owners.')
        for name, owners in by_file.items():
            lines.append(f'FILE {name}: ' + (', '.join(owners) if owners else 'UNREGISTERED'))
        lines.extend(missing_path_lines(root, [name for name, owners in by_file.items()
                                               if not owners and not (root / name).exists()]))
    else:
        hits = rank(question, routes)
        if not hits:
            return 'unknown', ['CONTEXT UNAVAILABLE (unknown): No curated route matches this task.',
                               'NEXT READ: project engineering entry; use an exact proposed file path when known.',
                               *candidate_lines(unnamed_candidates(manifest, question))], None
        tied = leading_tie(hits)
        if tied:
            lines = [f'CONTEXT UNAVAILABLE (ambiguous): {len(tied)} routes tie; no owner selected.',
                     'NEXT READ: compare these candidate sections or supply exact proposed files.']
            lines.extend(f'CANDIDATE {row["id"]}: ' + (' | '.join(row.get('docs', [])) or 'no declared page')
                         for row in tied)
            return 'ambiguous', lines, None
        chosen, missing = hits[:1], 0
        lines = ['CONTEXT CURRENT: 1 selected task route.']

    reviews = {row['id']: section_reviews(root, manifest, row['id']) for row in chosen
               if any('review' in rule for rule in row.get('rules', []))}
    pending = {route_id: [rule['rule_id'] for rule in report['rules'] if rule['status'] == 'needs_review']
               for route_id, report in reviews.items() if not report['ready']}
    if pending:
        if not missing:
            lines[0] = lines[0].replace('CONTEXT CURRENT:', 'CONTEXT PARTIAL (needs_review):', 1)
        for route_id, rule_ids in pending.items():
            lines.extend(f'RULE REVIEW REQUIRED: {route_id} / {rule_id}' for rule_id in rule_ids)
        lines.append('NEXT READ: run wiki.py check --reviews for the bound evidence and recovery steps.')
    # A drawing that needs review is named for the reader; it does not make the context partial.
    drawn = [(row['id'], item['diagram']) for row in chosen
             if any(isinstance(diagram, dict) and 'review' in diagram for diagram in row.get('diagrams', []))
             for item in diagram_reviews(root, manifest, row['id'])['diagrams'] if item['status'] == 'needs_review']
    if drawn:
        lines.extend(f'DIAGRAM REVIEW REQUIRED: {route_id} / {path}' for route_id, path in drawn)
        if not pending:
            lines.append('NEXT READ: run wiki.py check --reviews for the bound evidence and recovery steps.')

    for row in chosen:
        lines.extend('NEXT READ: ' + section + f' [{row["id"]}]' for section in row.get('docs', []))
        if not row.get('docs'):
            lines.append(f'NEXT READ: declared source below; {row["id"]} has no registered Wiki page.')
    # print_context joins these strings verbatim with one newline per entry.
    summary_end = sum(len(line) + 1 for line in lines) if files else None
    if files and chosen:
        requested_paths = set(requested)
        declarations = []
        for row in chosen:
            for item in row['locations']:
                if context_file(root, item['path']) not in requested_paths or not item.get('reason'):
                    continue
                ref = f'{row["id"]} / {item["id"]}'
                declarations.extend([
                    f'WIKI REGISTRATION {ref}: {where(item)} [declared role: {item["role"]}]',
                    f'SCOPE REASON {ref}: {item["reason"]}',
                ])
        if declarations:
            lines.append('Roles and scope reasons describe why the Wiki includes the file. '
                         'A direct call requires a call site in source.')
            lines.extend(declarations)
    for row in chosen:
        state = row['evidence']['implementation']
        lines.append(f'OWNER {row["id"]} [{state}]: {row["title"]}')
        for rule in row.get('rules', []):
            if rule['id'] in pending.get(row['id'], ()):
                continue
            label = ('PROPOSED RULE' if state == 'planned' or rule.get('proposed')
                     else 'REUSE RULE' if rule.get('reuse') else 'RULE')
            sources = ', '.join(rule.get('source_ids', [])) or 'no source'
            lines.append(f'{label} {rule["id"]} [{sources}]: {rule["statement"]}')
        for item in row['locations']:
            lines.append(f'SOURCE {item["id"]}: {where(item)} '
                         f'[declared role: {item["role"]}] sha256 {item["sha256"]}')
        if not row['locations']:
            lines.append('SOURCE: no implementation evidence declared.')
        lines.append('BOUNDARY: ' + row['boundary'])
        lines.extend('UNKNOWN: ' + unknown for unknown in row.get('unknowns', []))
        if row['id'] in reviews:
            lines.extend(review_text(reviews[row['id']]))
    if chosen:
        lines.append('Freshness: ' + ('positions were computed from current sources for this answer.' if live_index(manifest)
                                      else 'the route index matches current declarations and located sources.')
                     + ' Verify semantics at the cited page and source.')
    if missing:
        return 'unregistered', lines, summary_end
    return ('needs_review' if pending else 'current'), lines, summary_end


@reading_once
def print_context(root, manifest, args):
    question = args.question if args.question is not None else args.named_question
    if len(args.file or []) > 64:
        raise Invalid('At most 64 files per context request; split the request')
    if question is not None and not text(question):
        raise Invalid('Pass a nonempty task or at least one file')
    if args.history is not None and not args.file:
        raise Invalid('--history needs --file')
    if args.all_commits and args.history is None:
        raise Invalid('--all-commits needs --history')
    status, lines, summary_end = context_lines(root, manifest, question, args.file)
    query_args = ['--file=' + name for name in args.file] if args.file else ['--task=' + question]
    identity = json.dumps([str(root), question, args.file])
    if args.history is not None:
        names = list(dict.fromkeys(context_file(root, name) for name in args.file))
        history = file_history_text(file_history(root, names, args.history, args.all_commits))
        at, seen = len(lines), 0
        for index, line in enumerate(lines):
            if summary_end is not None and seen == summary_end:
                at = index
                break
            seen += len(line) + 1
        lines[at:at] = history
        query_args += [f'--history={args.history}', *(['--all-commits'] if args.all_commits else [])]
    command = [sys.executable, str(Path(__file__).resolve()), 'context', '--root', str(root), *query_args]
    reading = runpy.run_path(str(Path(__file__).with_name('context_reading.py')))
    # Reserve room for Windows newline translation in the existing byte budget.
    budget = reading['CLI_TEXT_BYTES'] - reading['CLI_TEXT_LINES']
    summary_label = ' | FILE OWNER SUMMARY COMPLETE'
    if summary_end is not None:
        budget -= len(summary_label)
    cursor = args.cursor if status in ('current', 'unregistered', 'ambiguous', 'needs_review', 'unknown') else None
    display = reading['text_page']('\n'.join(lines) + '\n', identity, command, budget=budget,
                                   line_budget=reading['CLI_TEXT_LINES'], cursor=cursor,
                                   early_continuation=True)
    output = display['text']
    if summary_end is not None and display['start'] < summary_end <= display['end']:
        header, newline, rest = output.partition('\n')
        output = header + summary_label + newline + rest
    sys.stdout.write(output)
    return int(status != 'current')


if __name__ == '__main__':
    # Keep ordinary CLI use from adding bytecode to the installed Skill.
    sys.dont_write_bytecode = True
    # Keep Unicode output on Windows and escape undecodable filesystem bytes in JSON.
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    raise SystemExit(main())
