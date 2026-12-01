"""Local harness smoke. This does not call River or Modal and is not a Qwen score."""

from __future__ import annotations

import asyncio
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from pwendi.runner import _grade
from pwendi.tasks import Task
from pwendi.tools import Cmd, PiTools, Sandbox


class MemorySandbox(Sandbox):
    def __init__(self) -> None:
        self.files: dict[str, str] = {}
        self.closed = False

    async def run_command(self, command: str, workdir: str | None, timeout: int) -> Cmd:
        del workdir, timeout
        if "mkdir -p" in command:
            return Cmd(0)
        if "bash /tests/test.sh" in command:
            text = self.files.get("/app/hello.txt", "")
            score = "1" if text.strip() == "hello" else "0"
            self.files["/logs/verifier/reward.txt"] = score + "\n"
            return Cmd(0, stdout=score)
        return Cmd(0)

    async def read_file(self, path: str, timeout: int = 60) -> Cmd:
        del timeout
        if path not in self.files:
            return Cmd(1, stderr=f"missing {path}")
        return Cmd(0, stdout=self.files[path])

    async def write_file(self, path: str, content: str | bytes, executable: bool = False, timeout: int = 60) -> Cmd:
        del executable, timeout
        self.files[path] = content.decode() if isinstance(content, bytes) else content
        return Cmd(0)

    async def close(self) -> None:
        self.closed = True


async def run() -> dict:
    sandbox = MemorySandbox()
    tools = PiTools(sandbox, "/app")
    text = await tools.call("write", {"path": "hello.txt", "content": "hello\n"})
    with tempfile.TemporaryDirectory() as raw:
        task_dir = Path(raw)
        tests = task_dir / "tests"
        tests.mkdir()
        (tests / "test.sh").write_text("#!/bin/sh\necho 1 > /logs/verifier/reward.txt\n", encoding="utf-8")
        task = Task(
            task_name="local-hello",
            source="pwendi-smoke",
            instruction="Write hello to hello.txt.",
            task_dir=task_dir,
            config={},
        )
        passed, score = await _grade(sandbox, task)
    return {
        "kind": "local_harness_smoke",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "calls_river": False,
        "calls_modal": False,
        "qwen_score": None,
        "tool_reply": text,
        "passed": passed,
        "correctness": score,
        "tool_calls": tools.telemetry.total_calls,
        "sandbox_closed": False,
    }


def main() -> None:
    result = asyncio.run(run())
    root = Path(__file__).resolve().parents[2] / "docs" / "smoke-results"
    root.mkdir(parents=True, exist_ok=True)
    (root / "local.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
