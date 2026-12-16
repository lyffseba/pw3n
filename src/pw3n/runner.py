"""One Qwen episode: River decides, Modal executes, Harbor grades.

Do not import this from doctor or plan. Calling `run_all` spends money.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import shlex
import shutil
import time
from pathlib import Path

from pw3n.protocol import (
    COMMAND_TIMEOUT,
    CONCURRENCY,
    GRADER_TIMEOUT,
    MAX_TURNS,
    PI_SYSTEM_PROMPT,
    SANDBOX_TIMEOUT,
)
from pw3n.river import RiverClient, parse_tool_arguments
from pw3n.tasks import Task, load_heldout
from pw3n.tools import PiTools, Sandbox

logger = logging.getLogger(__name__)


def _trajectory_filename(index: int, task_name: str) -> str:
    """Index plus a short hash of the original name, so sanitised names never collide."""
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in task_name)
    digest = hashlib.sha256(task_name.encode("utf-8")).hexdigest()[:8]
    return f"{index:03d}-{safe}-{digest}.json"


def _save_trajectory(
    folder: Path, index: int, task_name: str, messages: list[dict], row: dict
) -> None:
    """Write one task's full message list so failures can be diagnosed later."""
    folder.mkdir(parents=True, exist_ok=True)
    record = {
        "task_name": task_name,
        "passed": row.get("passed"),
        "error": row.get("error"),
        "messages": messages,
    }
    (folder / _trajectory_filename(index, task_name)).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


async def run_all(
    manifest: Path,
    output: Path,
    client: RiverClient,
    opener,
    save_trajectories: bool = True,
) -> None:
    tasks = load_heldout(manifest)
    sem = asyncio.Semaphore(CONCURRENCY)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("", encoding="utf-8")
    lock = asyncio.Lock()
    trajectories = output.parent / "trajectories"
    if save_trajectories:
        # Start fresh so files from an earlier run never stay behind.
        shutil.rmtree(trajectories, ignore_errors=True)
    index_of = {id(task): i for i, task in enumerate(tasks)}

    async def finish(task: Task) -> dict:
        row, messages = await _one(task, client, opener, sem)
        async with lock:
            with output.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
            if save_trajectories:
                try:
                    _save_trajectory(trajectories, index_of[id(task)], task.task_name, messages, row)
                except Exception as exc:  # noqa: BLE001 - saving a trajectory must never fail the run
                    logger.warning("could not save trajectory for %s: %s", task.task_name, exc)
        return row

    await asyncio.gather(*(finish(task) for task in tasks))


async def _one(
    task: Task, client: RiverClient, opener, sem: asyncio.Semaphore
) -> tuple[dict, list[dict]]:
    start = time.monotonic()
    messages: list[dict] = []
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
                payload = await asyncio.to_thread(client.complete, messages)
                message = _assistant_message(payload["choices"][0]["message"])
                messages.append(message)
                calls = message.get("tool_calls") or []
                if not calls:
                    break
                for call in calls:
                    name = call["function"]["name"]
                    try:
                        args = parse_tool_arguments(call["function"].get("arguments"))
                        text = await tools.call(name, args)
                    except Exception as exc:  # noqa: BLE001 - report any tool failure to the model
                        text = f"Tool error: {exc}"
                    messages.append({"role": "tool", "tool_call_id": call.get("id", name), "content": text})
            passed, correctness = await _grade(sandbox, task)
            return _row(task.task_name, passed, correctness, turns, tools, start, None), messages
        except Exception as exc:  # noqa: BLE001 - record the failure in the task row
            return _row(task.task_name, False, 0.0, 0, None, start, str(exc)), messages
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
            f"bash {shlex.quote(target)} > /tmp/pw3n_setup.log 2>&1; rc=$?; rm -f {shlex.quote(target)}; exit $rc",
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


def _assistant_message(message: dict) -> dict:
    cleaned = {
        "role": "assistant",
        "content": message.get("content") or "",
    }
    calls = message.get("tool_calls") or []
    if calls:
        cleaned["tool_calls"] = calls
    return cleaned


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
