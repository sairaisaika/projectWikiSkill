"""The paired host trial exposes the same tracked fixture to all three arms."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "evals/context_trial.py"
spec = importlib.util.spec_from_file_location("context_trial", SCRIPT)
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)


class ContextTrialTests(unittest.TestCase):
    def test_all_arms_share_the_case_head_and_hide_the_protocol(self):
        candidate = trial.git(REPO, "rev-parse", "HEAD").decode().strip()
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "paired"
            protocol = trial.prepare(REPO, output, candidate, candidate, "codex")
            self.assertEqual(protocol, json.loads((output / "protocol.json").read_text(encoding="utf-8")))
            self.assertEqual(set(protocol["cases"]), set(trial.CASES))
            for case, record in protocol["cases"].items():
                with self.subTest(case=case):
                    self.assertNotIn("PWS", record["prompt"])
                    self.assertNotIn("wiki.py", record["prompt"])
                    for arm, relative in record["arms"].items():
                        root = output / relative
                        self.assertEqual(trial.git(root, "rev-parse", "HEAD").decode().strip(),
                                         record["fixture_commit"])
                        self.assertEqual(trial.git(root, "status", "--porcelain"), b"")
                        self.assertFalse((root / "protocol.json").exists())
                        self.assertEqual((root / ".agents/skills/project-wiki/SKILL.md").exists(),
                                         arm != "baseline")
            for case, selection, reason in (
                ("stale", ["--file", "src/service.py"], "stale_index"),
                ("ambiguous", ["synthpolicyword"], "ambiguous"),
                ("unregistered", ["--file", "src/proposed.py"], "unregistered"),
            ):
                root = output / f"{case}-new"
                helper = root / ".agents/skills/project-wiki/scripts/wiki.py"
                result = subprocess.run([sys.executable, "-B", str(helper), "context", "--root", str(root), *selection],
                                        capture_output=True)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(reason.encode(), result.stdout)


if __name__ == "__main__":
    unittest.main()
