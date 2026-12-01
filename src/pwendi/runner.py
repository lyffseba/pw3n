"""One Qwen episode: River decides, Modal executes, Harbor grades.

Do not import this from doctor or plan. Calling `run_all` spends money.
"""

from __future__ import annotations

import asyncio
import json
import shlex
import time
from pathlib import Path

from pwendi.protocol import (
    COMMAND_TIMEOUT,
    CONCURRENCY,
    GRADER_TIMEOUT,
    MAX_TURNS,
    PI_SYSTEM_PROMPT,
    SANDBOX_TIMEOUT,
)
from pwendi.river import RiverClient, parse_tool_arguments
from pwendi.tasks import Task, load_heldout
from pwendi.tools import PiTools, Sandbox


async def run_all(manifest: Path, output: Path, client: RiverClient, opener) -> None:
    tasks = load_heldout(manifest)
    sem = asyncio.Semaphore(CONCURRENCY)
    results = await asyncio.gather(*(_one(task, client, opener, sem) for task in tasks))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(row) + "\n" for row in results), encoding="utf-8")


async def _one(task: Task, client: RiverClient, opener, sem: asyncio.Semaphore) -> dict:
    start = time.monotonic()
    async with sem:
        sandbox = None
        try:
            sandbox = await opener(task, SANDBOX_TIMEOUT)
            workdir = await _workdir(sandbox, task)
            tools = PiTools(sandbox, workdir, COMMAND_TIMEOUT)
            messages = [
                {"role": "system", "content": f"{PI_SYSTEM_PROMPT}\n\n<cwd>\n{workdir}\n</cwd>"},
                {"role": "user", "content": task.instruction},
            ]
            turns = 0
            for _ in range(MAX_TURNS):
                turns += 1
                payload = client.complete(messages)
                message = payload["choices"][0]["message"]
                messages.append(message)
                calls = message.get("tool_calls") or []
                if not calls:
                    break
                for call in calls:
                    name = call["function"]["name"]
                    try:
                        args = parse_tool_arguments(call["function"].get("arguments"))
                        text = await tools.call(name, args)
                    except Exception as exc:
                        text = f"Tool error: {exc}"
                    messages.append({"role": "tool", "tool_call_id": call.get("id", name), "content": text})
            passed, correctness = await _grade(sandbox, task)
            return _row(task.task_name, passed, correctness, turns, tools, start, None)
        except Exception as exc:
            return _row(task.task_name, False, 0.0, 0, None, start, str(exc))
        finally:
            if sandbox is not None:
                await sandbox.close()


async def _workdir(sandbox: Sandbox, task: Task) -> str:
    if task.workdir:
        await sandbox.run_command(f"mkdir -p {shlex.quote(task.workdir)}", "/", 30)
        workdir = task.workdir
    else:
        res = await sandbox.run_command(
            'p=$(pwd); if [ "$p" != "/" ] && [ -n "$p" ]; then echo "$p"; '
            'elif [ -d /testbed ]; then echo /testbed; elif [ -d /app ]; then echo /app; else echo /root; fi',
            None,
            15,
        )
        workdir = res.stdout.strip().splitlines()[-1] if res.stdout.strip() else "/root"
    if task.setup_script is not None:
        target = f"{workdir.rstrip('/')}/setup.sh"
        await sandbox.write_file(target, task.setup_script.read_text(encoding="utf-8"), executable=True)
        await sandbox.run_command(
            f"bash {shlex.quote(target)} > /tmp/pwendi_setup.log 2>&1; rc=$?; rm -f {shlex.quote(target)}; exit $rc",
            workdir,
            900,
        )
    return workdir


async def _grade(sandbox: Sandbox, task: Task) -> tuple[bool, float]:
    timeout = max(GRADER_TIMEOUT, task.verifier_timeout)
    await sandbox.run_command("mkdir -p /tests /logs/verifier", "/", 30)
    tests = task.task_dir / "tests"
    for path in tests.rglob("*"):
        if not path.is_file():
            continue
        target = f"/tests/{path.relative_to(tests).as_posix()}"
        parent = str(Path(target).parent)
        if parent != "/tests":
            await sandbox.run_command(f"mkdir -p {shlex.quote(parent)}", "/", 30)
        await sandbox.write_file(target, path.read_bytes(), executable=path.suffix == ".sh")
    await sandbox.run_command("bash /tests/test.sh", "/root", timeout)
    reward = await sandbox.read_file("/logs/verifier/reward.txt")
    if reward.exit_code == 0 and reward.stdout.strip():
        score = float(reward.stdout.strip())
        return score >= 1.0, score
    return False, 0.0


def _row(name: str, passed: bool, correctness: float, turns: int, tools: PiTools | None, start: float, error: str | None) -> dict:
    tel = tools.telemetry if tools else None
    return {
        "task_name": name,
        "passed": passed,
        "correctness": correctness,
        "shaped_reward": correctness,
        "turns": turns,
        "total_tool_calls": tel.total_calls if tel else 0,
        "edit_calls": tel.edit_calls if tel else 0,
        "edit_failures": tel.edit_failures if tel else 0,
        "time_seconds": round(time.monotonic() - start, 2),
        "error": error,
        "model": "Qwen/Qwen3.8-27B-FP8",
        "provider": "river-inference",
    }
