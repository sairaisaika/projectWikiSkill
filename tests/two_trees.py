"""What the tests of the structure agreement share: two trees and what `check` says when it holds one against the other."""
import contextlib
from datetime import date
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('agreement_wiki', ROOT / 'project-wiki/scripts/wiki.py')
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

TODAY = date(2026, 12, 29)


class TwoTrees(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def tree(self, name, files):
        shutil.rmtree(self.root / name, ignore_errors=True)
        for path, content in {**files, 'docs/wiki/routes.json': json.dumps({'schema_version': 2, 'project': 'demo', 'routes': []})}.items():
            target = self.root / name / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content if isinstance(content, bytes) else content.encode())

    def section(self, now, before, agreed, earlier=None):
        """What `check` says of the agreement; a file given as None is not there and `earlier` is the agreement of the base."""
        now = {name: content for name, content in {**before, **now}.items() if content is not None}
        before = {name: content for name, content in before.items() if content is not None}
        self.tree('before', {**before, **({'.project-wiki/structure.json': earlier if isinstance(earlier, str) else json.dumps(earlier)} if earlier else {})})
        self.tree('now', {**now, '.project-wiki/structure.json': json.dumps(agreed)})
        run, output = wiki.runpy.run_path, io.StringIO()

        def with_the_day(path, *args, **kwargs):
            found = run(path, *args, **kwargs)
            if str(path).endswith('structure.py'):
                found['section'].__globals__['days_in_use'] = lambda: (TODAY, TODAY)
            return found
        with patch.object(wiki.runpy, 'run_path', with_the_day), contextlib.redirect_stdout(output):
            wiki.main(['check', '--root', str(self.root / 'now'), '--base-root', str(self.root / 'before')])
        return json.loads(output.getvalue())['structure_agreement']
