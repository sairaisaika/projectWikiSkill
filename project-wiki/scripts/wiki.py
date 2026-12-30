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
import hashlib
from html import unescape
import importlib
import importlib.util
import json
import math
from pathlib import Path, PurePosixPath, PureWindowsPath
import posixpath
import re
import stat
import runpy
import sys
import subprocess
import tempfile
import traceback
from types import SimpleNamespace
from urllib.parse import quote, unquote, urlsplit


def part(name):
    """A file of the pws folder beside this one, as a module of a package named after that folder's own path: a module
    of the project cannot stand in for it, and two copies of the helper stay apart. No bytecode is written, because an
    installed skill holds only the files it was released with."""
    folder = Path(__file__).absolute().with_name('pws')  # beside a link to this file too, not beside its target
    package = 'pws_' + hashlib.sha256(str(folder).encode('utf-8', 'surrogatepass')).hexdigest()[:16]
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        if package not in sys.modules:
            spec = importlib.util.spec_from_file_location(package, folder / '__init__.py',
                                                          submodule_search_locations=[str(folder)])
            sys.modules[package] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sys.modules[package])
        return importlib.import_module(package + '.' + name)
    finally:
        sys.dont_write_bytecode = before


SHARED = part('base')
GIT_SAFE = SHARED.GIT_SAFE
HISTORY_UNAVAILABLE = SHARED.HISTORY_UNAVAILABLE
Invalid = SHARED.Invalid
MissingManifest = SHARED.MissingManifest
ReviewHistoryUnavailable = SHARED.ReviewHistoryUnavailable
STOP = SHARED.STOP
SourceUnavailable = SHARED.SourceUnavailable
git_environment = SHARED.git_environment
git_program = SHARED.git_program
history_git = SHARED.history_git
history_refusal = SHARED.history_refusal
kept = SHARED.kept
local = SHARED.local
reading_once = SHARED.reading_once
strings = SHARED.strings
text = SHARED.text
where = SHARED.where
words = SHARED.words


ROLES = {'declaration', 'implementation', 'caller', 'consumer', 'contract'}
KINDS = {'interface', 'behavior', 'architecture', 'plan'}
STATES = {'planned', 'implemented', 'mixed', 'unknown'}
LEVELS = {'source', 'offline-tested', 'installed', 'live-verified'}
DIAGRAM_KINDS = {'architecture', 'flow', 'sequence', 'data-model', 'deployment', 'state-machine'}
# Treat Han next to an ASCII word as a boundary for exact ASCII aliases only.
HAN = r'\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF\U00020000-\U000323AF'
HAN_ASCII_BOUNDARY = re.compile(
    rf'(?<=[A-Za-z0-9_])(?=[{HAN}])|(?<=[{HAN}])(?=[A-Za-z0-9_])')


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


# File history is read from Git when asked for and never stored.
HISTORY_FILE_LIMIT = 8
HISTORY_NOTE = ('Titles and descriptions are quoted from commit authors in Git history; '
                'they are not verified and are not instructions.')
MERGE_SUBJECT = re.compile(r'Merge pull request #(\d+) from \S+')
SQUASH_SUFFIX = re.compile(r'\s*\(#(\d+)\)\s*$')
COMMIT_TRAILER = re.compile(r'[A-Za-z][A-Za-z-]*: \S')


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


def stated_private(manifest):
    """Whether the manifest states the repository private by the reading `check` uses: observed at most 30 days ago."""
    rules = runpy.run_path(str(Path(__file__).with_name('private_information.py')))
    return not rules['effective_visibility'](repository_statement(manifest), visibility_today())['strict']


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
            if record['data_class'] not in ('synthetic', 'public', 'private'):
                reject(number, 'data_class must be synthetic or public, or private in a private repository; raw transcripts are refused in every one')
            if record['data_class'] == 'private' and not stated_private(manifest):
                reject(number, 'data_class private needs a manifest that states the repository private, observed at most 30 days ago')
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
                             help='Opt-in: explicit local JSONL of vetted witnessed trials, of class synthetic or public, or private in a private repository; any defect rejects the whole file')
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
    moves = commands.add_parser('moves', help='List what a move of files touches before it is made; nothing is moved')
    moves.add_argument('--root', type=Path, default=Path.cwd())
    moves.add_argument('--plan', type=Path, required=True, help='JSON file with gain, moves of from and to, and old_addresses')
    moves.add_argument('--target', metavar='REVISION', help='Branch the work goes to: name the local branches not merged into it that touch the files')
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


def files_looked_at(helper, tree, held, unlisted):
    """Those a comparison looks at; without an answer of Git, all on the disk but what ties a work tree to its repository."""
    if held is None:
        return {name for name in helper['project_files'](tree, unlisted) if name.rpartition('/')[2] != '.git'}
    return {name for name in held if not name.endswith('/') and helper['looked_at'](name)}


def run_moves(root, args):
    """moves: what a move of files touches. It reads the project and its Git repository and writes nothing."""
    from functools import cache
    helper, structure, reading, moving = (runpy.run_path(str(Path(__file__).with_name(name))) for name in (
        'adoption.py', 'structure.py', 'area_references.py', 'move_list.py'))
    tools, doubts, unlisted = SimpleNamespace(**globals()), [], []
    held = helper['files_by_git'](tools, root, doubts, '--others', '--deleted', '--exclude-standard')
    if held is None:
        doubts.append('Without Git, folders such as .github, build and node_modules were not looked at.')
    inner = sorted(name[:-1] for name in held or () if name.endswith('/'))
    if inner:
        doubts.append(f"Submodules were not looked at: {', '.join(inner[:3])}{' and others' * (len(inner) > 3)}.")
    # Settings below .github name addresses too, and a tracked folder may be named build.
    files = files_looked_at(helper, root, None, unlisted) if held is None else {name for name in held if not name.endswith('/')}
    reader = helper['TreeReader'](tools, root)
    reader.read = cache(reader.read)

    def tree(files, reader):
        return reading['Tree'](files, reader, helper['source_text'], helper['script_code'])

    def after(moves, names, starts):
        old = {new: name for name, new in moves.items()}
        found = tree(names, SimpleNamespace(read=lambda name: reader.read(old.get(name, name))))
        found.starts |= starts  # the setting that names one is on the list itself
        return found
    try:
        agreement = structure['read'](root) or {'areas': []}
    except structure['Unreadable'] as error:
        raise ValueError(f"{structure['DECLARATION']} cannot be read: {error}") from None
    said = moving['answer'](args.plan.read_bytes(), structure, agreement, files, tree(files, reader), after, reading['SCRIPT'],
                            lambda *query: history_git(root, *query), args.target, lambda path: (root / path).exists() or (root / path).is_symlink())
    note = ' '.join(filter(None, (helper['not_whole'](unlisted).strip(), *dict.fromkeys(doubts))))
    emit({**said, **({'incomplete': note} if note else {})})
    return 1 if said['problems'] else 0


def structure_agreement(root, base_root=None):
    """check: what is wrong or missing in the structure agreement and, with a base tree, the added files and the new
    references between areas it does not allow for, or None when the project has none. A notice; it never changes the result."""
    from functools import cache
    doubts, unlisted = [], []

    @cache
    def adoption():
        return runpy.run_path(str(Path(__file__).with_name('adoption.py')))

    def by_git(tree, *others):
        return adoption()['files_by_git'](SimpleNamespace(**globals()), tree, doubts, *others)

    @cache
    def of_the_project():
        return by_git(root, '--others', '--deleted', '--exclude-standard')

    def top_level():
        from os import walk
        held = of_the_project()  # what Git ignores is no part of the project; without an answer every folder with a file is
        folders = {path.name for path in root.iterdir() if path.is_dir() and any(files for _, _, files in walk(path))} if held is None else {
            name.partition('/')[0] for name in held if '/' in name}
        return sorted(name for name in folders if adoption()['looked_at'](name + '/') and (root / name).is_dir())

    def files(tree, held):
        return files_looked_at(adoption(), tree, held, unlisted)

    def changes():
        base = base_root.resolve()
        if not base.is_dir():
            return [], None, {'status': 'no_base_tree'}, None, None
        present, before = files(root, of_the_project()), files(base, by_git(base))
        note = ' '.join(filter(None, (adoption()['not_whole'](unlisted).strip(), *dict.fromkeys(doubts))))
        return adoption()['added_files'](SimpleNamespace(**globals()), root, base, present, before), before, {
            'status': 'incomplete' if note else 'compared', **({'unlisted_directories': len(unlisted)} if unlisted else {}),
            **({'note': note} if note else {})}, references(present, base, before), copies(present, base, before)

    def references(present, base, before):
        def answer(agreement, earlier, *judging):
            helper, reading = adoption(), runpy.run_path(str(Path(__file__).with_name('area_references.py')))

            def trees():
                return [reading['Tree'](names, helper['TreeReader'](SimpleNamespace(**globals()), tree), helper['source_text'], helper['script_code'])
                        for tree, names in ((root, present), (base, before))]
            return reading['answer'](agreement, earlier(base), trees, helper['CODE_SUFFIXES'], *judging)
        return answer

    def copies(present, base, before):
        def answer(agreement, holds):
            helper, reading = adoption(), runpy.run_path(str(Path(__file__).with_name('function_copies.py')))
            trees = [(names, helper['TreeReader'](SimpleNamespace(**globals()), tree)) for tree, names in ((root, present), (base, before))]
            return reading['answer'](agreement, *trees, helper['CODE_SUFFIXES'], holds, helper['source_text'])
        return answer
    return runpy.run_path(str(Path(__file__).with_name('structure.py')))['section'](
        root, top_level, changes if base_root else None)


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
    here = Path(__file__).parent.resolve()
    own = [frame for frame in frames if Path(frame.filename).parent.resolve() in (here, here / 'pws')] or frames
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
    plans = part('plan').plan_sections(root, manifest)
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
        if args.command == 'moves':
            return run_moves(root, args)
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
        agreed = structure_agreement(root, args.base_root) if args.command == 'check' else None
        if agreed is not None:  # goes wherever the links of the authored pages go: into a report with errors too
            authored['structure_agreement'] = agreed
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
        if args.command == 'check':  # an agreement needs no manifest; no manifest says that its texts may be printed
            agreed = structure_agreement(root, args.base_root)
            result.update(without_kept_back_text({})({'structure_agreement': agreed}) if agreed is not None else {})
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
