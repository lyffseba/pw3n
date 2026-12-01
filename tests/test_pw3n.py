import json
import unittest
from pathlib import Path

from pw3n.compare import load_jsonl, paired
from pw3n.edits import apply_pi_edits
from pw3n.river import completion_body

ROOT = Path(__file__).resolve().parents[1]


class ProtocolTest(unittest.TestCase):
    def test_qwen_request_turns_thinking_off(self):
        body = completion_body([{"role": "user", "content": "fix the tests"}])
        self.assertEqual(body["model"], "Qwen/Qwen3.8-27B-FP8")
        self.assertEqual(body["reasoning_effort"], "none")
        self.assertEqual(body["temperature"], 0.0)
        self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["read", "bash", "edit", "write"])

    def test_edit_matches_pingi_contract(self):
        updated, err = apply_pi_edits("alpha beta", [{"oldText": "beta", "newText": "gamma"}])
        self.assertIsNone(err)
        self.assertEqual(updated, "alpha gamma")
        _, missing = apply_pi_edits("alpha", [{"oldText": "nope", "newText": "x"}])
        self.assertIn("not found", missing)

    def test_published_pingi_rows_are_the_reference(self):
        base = load_jsonl(ROOT / "data" / "reference" / "base.jsonl")
        pingi = load_jsonl(ROOT / "data" / "reference" / "pingi.jsonl")
        heldout = json.loads((ROOT / "data" / "heldout_tasks.json").read_text())
        self.assertEqual(len(heldout), 20)
        stats = paired(base, pingi)
        self.assertEqual(stats, {"n": 20, "left_passed": 10, "right_passed": 11, "right_only": 1, "left_only": 0})

    def test_recorded_qwen_column(self):
        qwen = load_jsonl(ROOT / "docs/results/qwen-none.jsonl")
        base = load_jsonl(ROOT / "data/reference/base.jsonl")
        pingi = load_jsonl(ROOT / "data/reference/pingi.jsonl")
        self.assertEqual(set(qwen), set(base))
        self.assertTrue(all(row["error"] is None for row in qwen.values()))
        self.assertTrue(all(row["model"] == "Qwen/Qwen3.8-27B-FP8" for row in qwen.values()))
        self.assertEqual(
            paired(base, qwen),
            {"n": 20, "left_passed": 10, "right_passed": 8, "right_only": 1, "left_only": 3},
        )
        self.assertEqual(
            paired(pingi, qwen),
            {"n": 20, "left_passed": 11, "right_passed": 8, "right_only": 1, "left_only": 4},
        )


if __name__ == "__main__":
    unittest.main()
