"""Load the frozen PINGI held-out names from the local Harbor cache."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CACHE = Path.home() / ".cache" / "harbor" / "tasks"
SOURCES = {
    "harness-hub/scale800-harbor": "harness-hub__scale800-harbor",
    "harness-hub/termgrade-train-harbor": "harness-hub__termgrade-train-harbor",
}


@dataclass(frozen=True)
class Task:
    task_name: str
    source: str
    instruction: str
    task_dir: Path
    config: dict[str, Any] = field(default_factory=dict)

    @property
    def docker_image(self) -> str | None:
        env = self.config.get("environment", {})
        image = env.get("docker_image") if isinstance(env, dict) else None
        return str(image) if image else None

    @property
    def workdir(self) -> str | None:
        env = self.config.get("environment", {})
        value = env.get("workdir") if isinstance(env, dict) else None
        return str(value) if value else None

    @property
    def setup_script(self) -> Path | None:
        path = self.task_dir / "environment" / "setup.sh"
        return path if path.is_file() else None

    @property
    def verifier_timeout(self) -> int:
        ver = self.config.get("verifier", {})
        value = ver.get("timeout_sec") if isinstance(ver, dict) else None
        return int(float(value)) if value is not None else 300


def load_heldout(manifest: Path, cache: Path = CACHE) -> list[Task]:
    rows = json.loads(manifest.read_text(encoding="utf-8"))
    tasks: list[Task] = []
    missing: list[str] = []
    for row in rows:
        root = cache / SOURCES[row["source"]]
        task_dir = _find(root, row["task_name"])
        if task_dir is None:
            missing.append(row["task_name"])
            continue
        toml_path = task_dir / "task.toml"
        config = tomllib.loads(toml_path.read_text(encoding="utf-8")) if toml_path.is_file() else {}
        tasks.append(
            Task(
                task_name=row["task_name"],
                source=row["source"],
                instruction=(task_dir / "instruction.md").read_text(encoding="utf-8"),
                task_dir=task_dir,
                config=config,
            )
        )
    if missing:
        raise FileNotFoundError(
            "Harbor cache is missing "
            + ", ".join(missing)
            + f". Download both datasets into {cache} before running."
        )
    return tasks


def _find(root: Path, name: str) -> Path | None:
    direct = root / "tasks" / name
    if (direct / "instruction.md").is_file():
        return direct
    if not root.is_dir():
        return None
    for path in root.rglob("instruction.md"):
        if path.parent.name == name:
            return path.parent
    return None
