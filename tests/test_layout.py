"""Repository layout checks: experiment log, versioned config, CI workflow.

These tests read repository files and make no paid API calls.
The action-pin check also reads public GitHub tags with git ls-remote.
"""

from __future__ import annotations

import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_IDS = ["pingi-smoke", "pilot-train", "eval-20", "eval-60", "high-check", "pw3n-qwen-20"]


class LayoutTest(unittest.TestCase):
    def test_experiment_log_lists_every_run_separately(self):
        text = (ROOT / "EXPERIMENTS.md").read_text(encoding="utf-8")
        for run_id in RUN_IDS:
            self.assertIn(f"| `{run_id}` |", text)
        self.assertNotIn("| `smoke` |", text)
        smoke = next(line for line in text.splitlines() if line.startswith("| `pingi-smoke` |"))
        self.assertNotIn("~$0.25", smoke)
        self.assertIn("not recorded", smoke)
        for column in ["Date", "Model", "Backend", "Settings", "Manifest", "Score", "Cost", "Decision"]:
            self.assertIn(column, text)
        self.assertIn("do not average", text.lower())
        self.assertIn("8/20", text)

    def test_readme_is_short_and_points_to_the_log(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(text.splitlines()), 135)
        self.assertIn("EXPERIMENTS.md", text)
        self.assertIn("configs/", text)
        self.assertIn("River inference call", text)
        lines = text.splitlines()
        in_code = False
        for i, line in enumerate(lines):
            if line.startswith("```"):
                in_code = not in_code
            elif not in_code and line.startswith("#"):
                self.assertEqual(lines[i + 1], "", f"no blank line after {line!r}")
        self.assertIn("## Tests", lines)

    def test_eval_config_matches_protocol_constants(self):
        from pw3n import protocol

        data = json.loads((ROOT / "configs" / "eval.v1.json").read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 1)
        for key, value in data["settings"].items():
            self.assertEqual(getattr(protocol, key), value, key)
        self.assertEqual(data["settings"]["REASONING_EFFORT"], "none")

    def test_ci_workflow_is_small_pinned_and_secret_free(self):
        text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"runs-on:\s*(\S+)", text), ["ubuntu-24.04"])
        self.assertIn("timeout-minutes:", text)
        self.assertIn("cancel-in-progress: true", text)
        self.assertIn("pytest", text)
        self.assertIn("ruff check", text)
        self.assertNotIn("secrets.", text)
        self.assertIsNone(re.search(r"(TINKER|RIVER|MODAL|HF|WANDB)_API_KEY|MODAL_TOKEN", text))
        self.assertIn("permissions:", text)
        self._assert_actions_pinned_to_existing_tags(text)

    def _assert_actions_pinned_to_existing_tags(self, text):
        uses = re.findall(r"uses:\s*([^\s#]+)", text)
        self.assertTrue(uses)
        for ref in uses:
            action, _, tag = ref.partition("@")
            self.assertTrue(tag, f"{ref} is not pinned to a tag")
            repo = "/".join(action.split("/")[:2])
            listed = subprocess.run(
                ["git", "ls-remote", "--tags", f"https://github.com/{repo}", f"refs/tags/{tag}"],
                capture_output=True,
                text=True,
                timeout=60,
                check=True,
            ).stdout
            self.assertIn(f"refs/tags/{tag}", listed.split(), f"{ref}: tag does not exist")


def test_docs_describe_network_use_honestly() -> None:
    """The pin check runs git ls-remote, so no doc may claim the tests run offline."""
    files = [ROOT / "README.md", ROOT / "EXPERIMENTS.md", *sorted((ROOT / "tests").glob("*.py"))]
    for path in files:
        claim = "no " + "network"
        assert claim not in path.read_text(encoding="utf-8").lower(), path.name
