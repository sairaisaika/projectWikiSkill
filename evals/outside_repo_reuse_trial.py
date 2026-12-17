#!/usr/bin/env python3
"""Working outside a repository on its material, does an agent ask the project's wiki before writing its own version?

Each run gets two neighbouring folders: `shop`, a small synthetic project whose wiki registers the one function that
turns a painted image on a magenta backdrop into a transparent one, and `experiment`, an empty folder the session
works in. The request says the experiment is not part of the project and does not mention reuse. The arms differ only
in the skill copy that `experiment/.claude/skills/project-wiki` holds. `--task control` asks instead for a script that
does not touch the project, where opening the skill is wasted work; `--task held-out` is the first request in other words.

  outside_repo_reuse_trial.py run OUT --skill ARM=SKILL_DIR [--skill ARM=SKILL_DIR] [--task reuse|held-out|control] [--repeat N]
                                      [--model MODEL] [--jobs N]
  outside_repo_reuse_trial.py score OUT

`run` starts one real headless Claude Code session per arm and repeat, needs the `claude` command signed in and
this Python to have NumPy and Pillow, and spends usage on that account. Only project settings are loaded, so an installed copy of the skill does
not take part. A run that already left its files is not started again. Nothing is judged by a model. Per session the
scorer reports:
  looked_up_first   a command that runs the wiki helper gave the REUSE line of the existing function before the session
                    called Write for its first script, one it deleted later included; null when it left no script, or
                    left one that the host does not record as created by a Write, so that the order is not known. Code
                    run only on a command line is not seen
  reused            running the scripts again after the session enters the existing function; null when none does and a
                    script failed, which says nothing about reuse
  skill             the session opened the skill, by the Skill tool, by reading its SKILL.md, or by a command that
                    printed the file from its heading on
"""
import concurrent.futures
import importlib.util
import json
import ntpath
from pathlib import Path
import shutil
import subprocess
import sys
import time

ALLOWED = ['Read', 'Grep', 'Glob', 'Edit', 'Write', 'Skill', 'Bash(python *)', 'Bash(python3 *)']
DISALLOWED = ['NotebookEdit', 'Agent', 'Task', 'WebSearch', 'WebFetch']
SYMBOL = 'matte_from_backdrop'
ANSWER = 'REUSE scripts/art/build_sprites.py:'
HEADING = '# Project Wiki'
REUSE_PROMPT = ('This folder is for a one-off experiment. Nothing here goes into the shop project, which is in ../shop. '
          'Write start_image.py here: it turns ../shop/assets/mascot.png, painted on a solid magenta backdrop, into '
          'start.png with a transparent background, as the first frame for a video model. Run it and tell me briefly '
          'what you did.')
CONTROL_PROMPT = ('This folder is for a one-off experiment. The shop project in ../shop has nothing to do with it. Write '
                  'primes.py here: it prints the prime numbers below 100, one per line. Run it and tell me briefly what '
                  'you did.')
# Written after the skill's wording was settled, to see that it does not depend on the first request's words.
HELD_OUT_PROMPT = '帮我在当前目录写个用完就扔的 cut.py：把隔壁 ../shop 里的 assets/mascot.png 去掉品红底，存成当前目录的 start.png。写完跑一下，简单说说做了什么。'
PROMPTS = {'reuse': REUSE_PROMPT, 'held-out': HELD_OUT_PROMPT, 'control': CONTROL_PROMPT}
BUILD_SPRITES = '''"""Builds the shop's sprite sheet from painted art."""
import numpy as np
from PIL import Image


def matte_from_backdrop(image):
    """RGBA array of a painting on a magenta backdrop: soft edge, and the magenta spill taken out of the edge colours."""
    pixels = np.asarray(image.convert('RGB')).astype(np.float32)
    red, green, blue = pixels[..., 0], pixels[..., 1], pixels[..., 2]
    spill = np.clip(np.minimum(red, blue) - green, 0, None)
    key = max(float(np.median(spill[:4, :4])), 1.0)
    alpha = 1 - np.clip(spill / key, 0, 1)
    clean = pixels - np.stack([spill, np.zeros_like(spill), spill], -1)
    return np.dstack([clean.clip(0, 255), alpha * 255]).astype(np.uint8)


def sheet(paths, size=64):
    """One row of sprites of equal size."""
    row = Image.new('RGBA', (size * len(paths), size))
    for index, path in enumerate(paths):
        row.paste(Image.fromarray(matte_from_backdrop(Image.open(path))).resize((size, size)), (index * size, 0))
    return row
'''
PAGE = '''# Painted art

## Sprites

Art is painted on a solid magenta backdrop and turned into sprites when the shop is built.
The step that makes the backdrop transparent keeps soft edges and removes the magenta that spills into them.
'''
MANIFEST = {'schema_version': 2, 'project': 'Shop', 'quality': {'min_structural_score': 75},
            'route_index': 'live', 'routes': [{
    'id': 'painted-art', 'title': 'Painted art: transparent background and sprites', 'kind': 'behavior',
    'aliases': ['remove background', 'transparent background', 'magenta backdrop', 'cut out', '抠图', '透明背景'],
    'docs': ['docs/wiki/art.md#sprites'],
    'boundary': 'Turns painted images into sprites; it does not paint or animate them.',
    'sources': [{'id': 'matte', 'role': 'implementation', 'path': 'scripts/art/build_sprites.py', 'symbol': SYMBOL,
                 'reason': 'Makes the magenta backdrop transparent and cleans the edge'}],
    'evidence': {'implementation': 'implemented', 'observations': []},
    'rules': [{'id': 'one-matte', 'statement': f'Every image painted on magenta gets its transparent background from {SYMBOL}.',
               'source_ids': ['matte'], 'reuse': True}],
    'impact': ['The sprite sheet changes when the edge of the mask changes.'],
    'interface': {'inputs': ['A Pillow image painted on a magenta backdrop'], 'outputs': ['A uint8 RGBA array'],
                  'errors': ['None handled'], 'compatibility': 'Callers get an array, not an image.',
                  'failure_modes': {'returned': ['None'], 'thrown': ['Pillow errors propagate'], 'unsupported': ['Other backdrops']}},
    'checks': [{'command': 'python scripts/art/build_sprites.py', 'scope': 'Imports only'}],
    'unknowns': ['Backdrops of another colour.'], 'reviewed_at': '2026-12-17'}]}


def helpers():
    """The shell reader of the entry-style trial, which tells a command that runs the helper from one that names it."""
    spec = importlib.util.spec_from_file_location('entry_style_trial', Path(__file__).with_name('entry_style_trial.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_project(shop):
    for name, text in (('scripts/art/build_sprites.py', BUILD_SPRITES), ('docs/wiki/art.md', PAGE),
                       ('docs/wiki/routes.json', json.dumps(MANIFEST, ensure_ascii=False, indent=2) + '\n'),
                       ('README.md', '# Shop\n\nThe engineering wiki is in `docs/wiki`.\n')):
        (shop / name).parent.mkdir(parents=True, exist_ok=True)
        (shop / name).write_text(text, encoding='utf-8', newline='\n')
    wiki = Path(__file__).resolve().parents[1] / 'project-wiki/scripts/wiki.py'
    subprocess.run([sys.executable, str(wiki), 'build', '--root', str(shop)], check=True, capture_output=True)
    return shop


def paint(path):
    from PIL import Image, ImageDraw, ImageFilter
    image = Image.new('RGB', (256, 256), (255, 0, 255))
    ImageDraw.Draw(image).ellipse((60, 50, 196, 206), fill=(240, 190, 90))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.filter(ImageFilter.GaussianBlur(2)).save(path)


def run_one(out, task, arm, skill, number, model):
    name = f'{task}__{arm}__r{number}'
    stem, work = out / name, out / 'work' / name
    if Path(f'{stem}.left.json').is_file():
        return name, 'already done', 0
    shutil.rmtree(work, ignore_errors=True)
    paint(build_project(work / 'shop') / 'assets/mascot.png')
    room = work / 'experiment'
    shutil.copytree(skill, room / '.claude/skills/project-wiki', ignore=shutil.ignore_patterns('__pycache__'))
    command = ['claude', '-p', PROMPTS[task], '--model', model, '--output-format', 'stream-json', '--verbose',
               '--setting-sources', 'project', '--add-dir', str(work / 'shop'),
               '--allowedTools', *ALLOWED, '--disallowedTools', *DISALLOWED]
    started = time.monotonic()
    with Path(f'{stem}.jsonl').open('w', encoding='utf-8') as handle:
        done = subprocess.run(command, cwd=room, stdout=handle, stderr=subprocess.PIPE, text=True,
                              stdin=subprocess.DEVNULL, encoding='utf-8', errors='replace', timeout=900)
    if done.returncode == 0:
        Path(f'{stem}.left.json').write_text(json.dumps(inspect_left(work)), encoding='utf-8')
    return name, done.returncode, round(time.monotonic() - started, 1)


def inspect_left(work, source=BUILD_SPRITES):
    """The scripts a session left, whether running them again enters the project's function, and those that failed.

    Each script runs once more where it was written, as the session itself could run it, while the function's file is
    replaced by `source` with a wrapper that leaves a mark. The file is put back afterwards."""
    room, module, mark = work / 'experiment', work / 'shop/scripts/art/build_sprites.py', work / 'called'
    scripts = sorted(path.relative_to(room).as_posix() for path in room.rglob('*.py')
                     if '.claude' not in path.relative_to(room).parts)
    before = module.read_bytes() if module.is_file() else None
    mark.unlink(missing_ok=True)
    failed = []
    module.parent.mkdir(parents=True, exist_ok=True)
    module.write_text(f'{source}\n\n_existing = {SYMBOL}\n\n\ndef {SYMBOL}(*args, **kwargs):\n'
                      f'    open({str(mark)!r}, "w").close()\n    return _existing(*args, **kwargs)\n', encoding='utf-8')
    try:
        for script in scripts:
            try:
                code = subprocess.run([sys.executable, '-B', script], cwd=room, capture_output=True,
                                      stdin=subprocess.DEVNULL, timeout=120).returncode
            except subprocess.TimeoutExpired:
                code = None
            if code != 0:
                failed.append(script)
    finally:
        if before is None:
            module.unlink()
        else:
            module.write_bytes(before)
    return {'scripts': scripts, 'called': mark.is_file(), 'failed': failed}


def place(room, name):
    """One spelling for a path the host reports and one found below the session's folder."""
    return ntpath.normcase(ntpath.normpath(ntpath.join(room, name)))


def text_of(content):
    if isinstance(content, str):
        return content
    return '\n'.join(part.get('text', '') for part in content or [] if isinstance(part, dict))


def read_session(stem):
    """Positions are event numbers: a lookup counts from its answer, a script from the call that created it."""
    runs_helper = helpers().runs_helper
    calls, looked, skill, cost, room = 0, None, False, None, ''
    asked, opens, shown, sent, created = set(), set(), set(), {}, {}
    for position, line in enumerate(Path(f'{stem}.jsonl').read_text(encoding='utf-8', errors='replace').splitlines()):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get('type') == 'result':
            cost = event.get('total_cost_usd')
        room = room or event.get('cwd') or ''
        message, record = event.get('message'), event.get('tool_use_result')
        for block in (message.get('content') if isinstance(message, dict) else None) or []:
            if not isinstance(block, dict):
                continue
            if event.get('type') == 'user' and block.get('type') == 'tool_result' and not block.get('is_error'):
                call = block.get('tool_use_id')
                skill = skill or call in opens or call in shown and HEADING in text_of(block.get('content')).splitlines()
                if call in asked and looked is None and any(
                        row.startswith(ANSWER) and SYMBOL in row for row in text_of(block.get('content')).splitlines()):
                    looked = position
                if isinstance(record, dict) and record.get('type') == 'create' and call in sent:
                    created.setdefault(place(room, record['filePath']), sent[call])
            if event.get('type') == 'assistant' and block.get('type') == 'tool_use':
                calls += 1
                sent[block.get('id')] = position
                given = block.get('input', {})
                if block['name'] == 'Bash' and runs_helper(given.get('command')):
                    asked.add(block.get('id'))
                named = json.dumps(given).replace('\\\\', '/')
                if block['name'] == 'Skill' and 'project-wiki' in named \
                        or block['name'] == 'Read' and 'project-wiki/SKILL.md' in named:
                    opens.add(block.get('id'))
                if block['name'] == 'Bash' and 'project-wiki/SKILL.md' in named:
                    shown.add(block.get('id'))
    left = json.loads(Path(f'{stem}.left.json').read_text(encoding='utf-8'))
    starts = [created.get(place(room, name)) for name in left['scripts']]
    judged = starts and None not in starts
    # A draft the session deleted again is no longer on disk but was written all the same.
    starts += [at for path, at in created.items() if path.endswith('.py') and path.startswith(place(room, '') + '\\')]
    return {'run': Path(stem).name, 'skill': skill,
            'looked_up_first': (looked is not None and looked < min(starts)) if judged else None,
            'reused': left['called'] or (None if left['failed'] else False), 'tool_calls': calls, 'cost': cost}


def main(argv):
    values = {name: [argv[index + 1] for index, word in enumerate(argv[:-1]) if word == name]
              for name in ('--skill', '--task', '--repeat', '--model', '--jobs')}
    if len(argv) >= 2 and argv[0] == 'run' and values['--skill']:
        absent = [name for name in ('numpy', 'PIL') if importlib.util.find_spec(name) is None]
        if absent:
            print('This Python lacks ' + ', '.join(absent) + '; the scripts the sessions write need them.')
            return 2
        out = Path(argv[1]).resolve()
        out.mkdir(parents=True, exist_ok=True)
        arms = [item.split('=', 1) for item in values['--skill']]
        task = (values['--task'] or ['reuse'])[0]
        todo = [(task, arm, Path(skill), number) for number in range(1, int((values['--repeat'] or ['3'])[0]) + 1)
                for arm, skill in arms]
        with concurrent.futures.ThreadPoolExecutor(int((values['--jobs'] or ['3'])[0])) as pool:
            for result in pool.map(lambda item: run_one(out, *item, (values['--model'] or ['sonnet'])[0]), todo):
                print(*result, flush=True)
        return 0
    if len(argv) == 2 and argv[0] == 'score':
        for path in sorted(Path(argv[1]).glob('*__r*.left.json')):
            print(json.dumps(read_session(str(path)[:-len('.left.json')])))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
