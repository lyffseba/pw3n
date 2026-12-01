"""pwendi doctor, plan, and compare. `run` is the paid Modal + River eval."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from pwendi.compare import load_jsonl, paired, render
from pwendi.protocol import MODAL_APP, MODAL_ENVIRONMENT, REASONING_EFFORT, RIVER_MODEL
from pwendi.river import completion_body

ROOT = Path(__file__).resolve().parents[2]
HELDOUT = ROOT / "data" / "heldout_tasks.json"
PINGI = ROOT / "data" / "reference" / "pingi.jsonl"


def doctor() -> int:
    keys = ("RIVER_API_KEY", "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")
    print("pwendi doctor")
    missing = False
    for key in keys:
        state = "set" if os.environ.get(key) else "missing"
        print(f"  {key}: {state}")
        missing = missing or state == "missing"
    harbor = Path.home() / ".cache" / "harbor" / "tasks"
    print(f"  harbor cache: {'present' if harbor.is_dir() else 'missing'}")
    if missing or not harbor.is_dir():
        print("not ready to spend. Read docs/RIVER.md. No request was sent.")
        return 2
    return 0


def plan() -> int:
    body = completion_body([{"role": "user", "content": "<task instruction>"}])
    print("pwendi plan — no request sent")
    print(f"  model: {RIVER_MODEL}")
    print(f"  endpoint: River inference chat/completions, reasoning_effort={REASONING_EFFORT}")
    print(f"  tools: {[tool['function']['name'] for tool in body['tools']]}")
    print(f"  sandbox: Modal app {MODAL_APP} in environment {MODAL_ENVIRONMENT}")
    print(f"  tasks: {HELDOUT}")
    print(f"  compare against: {PINGI}")
    print("  temperature: 0.0  max_turns: 25  max_tokens: 4096")
    return 0


def compare(qwen_path: Path) -> int:
    stats = paired(load_jsonl(PINGI), load_jsonl(qwen_path))
    print(render("Qwen vs published pingi-pilot", stats))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pwendi")
    parser.add_argument("command", choices=("doctor", "plan", "compare", "run"))
    parser.add_argument("--results", type=Path)
    args = parser.parse_args(argv)
    if args.command == "doctor":
        return doctor()
    if args.command == "plan":
        return plan()
    if args.command == "compare":
        if args.results is None:
            print("compare needs --results path/to/qwen.jsonl", file=sys.stderr)
            return 2
        return compare(args.results)
    print(
        "run is not launched from an unattended shell. "
        "Set the keys, keep the machine awake, then call pwendi.runner.main explicitly.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
