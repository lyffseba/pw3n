"""Trajectories are saved by default, using fake River and sandbox objects only."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
        if self.calls % 2 == 1:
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


def make_task(tmp: Path, name: str) -> Task:
    return Task(task_name=name, source="scale800-harbor", instruction="fix it", task_dir=tmp)


class TrajectoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.out = self.tmp / "evals" / "qwen-none.jsonl"
        self.traj_dir = self.out.parent / "trajectories"

    def _run(self, names=("task_a",), save=None, opener=None, client=None):
        from pw3n import runner

        tasks = [make_task(self.tmp, n) for n in names]

        async def default_opener(task, timeout):
            return FakeSandbox()

        kwargs = {} if save is None else {"save_trajectories": save}
        with mock.patch.object(runner, "load_heldout", return_value=tasks):
            asyncio.run(
                runner.run_all(self.tmp / "unused-heldout.json", self.out, client or FakeClient(), opener or default_opener, **kwargs)
            )
        return self.out

    def _rows(self):
        return [json.loads(line) for line in self.out.read_text().splitlines()]

    def _trajectories(self):
        return sorted(self.traj_dir.glob("*.json"))

    def test_trajectories_saved_by_default(self):
        self._run()
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["passed"])
        files = self._trajectories()
        self.assertEqual(len(files), 1)
        traj = json.loads(files[0].read_text())
        self.assertEqual(traj["task_name"], "task_a")
        self.assertIsNone(traj["error"])
        roles = [m["role"] for m in traj["messages"]]
        self.assertEqual(roles, ["system", "user", "assistant", "tool", "assistant"])
        self.assertIn("file body", traj["messages"][3]["content"])

    def test_trajectories_can_be_turned_off(self):
        self._run(save=False)
        self.assertFalse(self.traj_dir.exists())

    def test_several_tasks_each_get_a_row_and_a_trajectory(self):
        self._run(names=("task_a", "task_b", "task_c"))
        self.assertEqual(len(self._rows()), 3)
        saved = {json.loads(p.read_text())["task_name"] for p in self._trajectories()}
        self.assertEqual(saved, {"task_a", "task_b", "task_c"})

    def test_errored_task_records_row_and_trajectory_with_error(self):
        async def failing_opener(task, timeout):
            raise RuntimeError("sandbox did not start")

        self._run(opener=failing_opener)
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertIn("sandbox did not start", rows[0]["error"])
        files = self._trajectories()
        self.assertEqual(len(files), 1)
        traj = json.loads(files[0].read_text())
        self.assertIn("sandbox did not start", traj["error"])
        self.assertEqual(traj["messages"], [])

    def test_stale_trajectories_are_cleared_at_start(self):
        self.traj_dir.mkdir(parents=True)
        stale = self.traj_dir / "old_task.json"
        stale.write_text("{}")
        self._run()
        self.assertFalse(stale.exists())
        self.assertEqual(len(self._trajectories()), 1)

    def test_failed_save_does_not_fail_the_run(self):
        from pw3n import runner

        with (
            mock.patch.object(runner, "_save_trajectory", side_effect=OSError("disk full")),
            self.assertLogs("pw3n.runner", level="WARNING") as logs,
        ):
            self._run()
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["passed"])
        self.assertTrue(any("disk full" in line for line in logs.output))

    def test_task_names_that_sanitise_alike_do_not_collide(self):
        self._run(names=("a/b", "a_b", "a:b"))
        files = self._trajectories()
        self.assertEqual(len(files), 3)
        saved = sorted(json.loads(p.read_text())["task_name"] for p in files)
        self.assertEqual(saved, ["a/b", "a:b", "a_b"])
