"""Trajectories are saved by default, using fake River and sandbox objects only."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from pw3n.tasks import Task
from pw3n.tools import Cmd, Sandbox


class FakeSandbox(Sandbox):
    async def run_command(self, command, workdir, timeout):
        return Cmd(0, stdout="/app\n")

    async def read_file(self, path, timeout=60):
        if path.endswith("reward.txt"):
            return Cmd(0, stdout="1\n")
        return Cmd(0, stdout="file body\n")

    async def write_file(self, path, content, executable=False, timeout=60):
        return Cmd(0)


class FakeClient:
    def __init__(self):
        self.calls = 0

    def complete(self, messages):
        self.calls += 1
        if self.calls == 1:
            return {
                "choices": [
                    {
                        "message": {
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "c1",
                                    "type": "function",
                                    "function": {"name": "read", "arguments": "{\"path\": \"a.py\"}"},
                                }
                            ],
                        }
                    }
                ]
            }
        return {"choices": [{"message": {"content": "done"}}]}


class TrajectoryTest(unittest.TestCase):
    def _run(self, save):
        from pw3n import runner

        tmp = Path(tempfile.mkdtemp())
        manifest = tmp / "heldout.json"
        manifest.write_text(json.dumps([{"task_name": "task_a", "source": "scale800-harbor"}]))
        task = Task(task_name="task_a", source="scale800-harbor", instruction="fix it", task_dir=tmp)
        original = runner.load_heldout
        runner.load_heldout = lambda manifest: [task]

        async def opener(task, timeout):
            return FakeSandbox()

        try:
            out = tmp / "evals" / "qwen-none.jsonl"
            kwargs = {} if save is None else {"save_trajectories": save}
            asyncio.run(runner.run_all(manifest, out, FakeClient(), opener, **kwargs))
        finally:
            runner.load_heldout = original
        return out

    def test_trajectories_saved_by_default(self):
        out = self._run(None)
        rows = [json.loads(line) for line in out.read_text().splitlines()]
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["passed"])
        traj_path = out.parent / "trajectories" / "task_a.json"
        self.assertTrue(traj_path.is_file())
        traj = json.loads(traj_path.read_text())
        self.assertEqual(traj["task_name"], "task_a")
        roles = [m["role"] for m in traj["messages"]]
        self.assertEqual(roles, ["system", "user", "assistant", "tool", "assistant"])
        self.assertIn("file body", traj["messages"][3]["content"])

    def test_trajectories_can_be_turned_off(self):
        out = self._run(False)
        self.assertFalse((out.parent / "trajectories").exists())
