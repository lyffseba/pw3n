"""pw3n doctor, plan, and compare. `run` is the paid Modal + River eval."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from pw3n.compare import load_jsonl, paired, render
from pw3n.protocol import MODAL_APP, MODAL_ENVIRONMENT, REASONING_EFFORT, RIVER_MODEL
from pw3n.river import completion_body

ROOT = Path(__file__).resolve().parents[2]
HELDOUT = ROOT / "data" / "heldout_tasks.json"
PINGI = ROOT / "data" / "reference" / "pingi.jsonl"
REQUIRED = ("RIVER_API_KEY", "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")
OPTIONAL = ("HF_TOKEN",)


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """Load .env into the process. Never print values."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'\"")
        if key and value and key not in os.environ:
            os.environ[key] = value


def doctor() -> int:
    load_dotenv()
    keys = (*REQUIRED, *OPTIONAL)
    print("pw3n doctor")
    missing = False
    for key in keys:
        state = "set" if os.environ.get(key) else "missing"
        print(f"  {key}: {state}")
        if key in REQUIRED:
            missing = missing or state == "missing"
    harbor = Path.home() / ".cache" / "harbor" / "tasks"
    print(f"  harbor cache: {'present' if harbor.is_dir() else 'missing'}")
    if missing or not harbor.is_dir():
        print("not ready to spend. Read docs/RIVER.md. No request was sent.")
        return 2
    return 0


def plan() -> int:
    body = completion_body([{"role": "user", "content": "<task instruction>"}])
    print("pw3n plan — no request sent")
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
    parser = argparse.ArgumentParser(prog="pw3n")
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
    return _run()


def _run() -> int:
    import asyncio

    from pw3n.modal_box import ModalBox
    from pw3n.river import RiverClient
    from pw3n.runner import run_all

    load_dotenv()
    missing = [key for key in REQUIRED if not os.environ.get(key)]
    if missing or not (Path.home() / ".cache/harbor/tasks").is_dir():
        print("not ready:", ", ".join(missing) or "harbor cache missing", file=sys.stderr)
        return 2
    out = ROOT / "artifacts" / "evals" / "qwen-none.jsonl"
    print(f"starting aligned 20-task run, thinking=none, output={out}", flush=True)
    asyncio.run(run_all(HELDOUT, out, RiverClient(), ModalBox.open))
    print(render("Qwen vs published pingi-pilot", paired(load_jsonl(PINGI), load_jsonl(out))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
