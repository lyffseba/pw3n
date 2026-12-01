"""Compare a pwendi jsonl with the published PINGI rows. No network."""

from __future__ import annotations

import json
from pathlib import Path


def load_jsonl(path: Path) -> dict[str, dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {row["task_name"]: row for row in rows}


def paired(left: dict[str, dict], right: dict[str, dict]) -> dict[str, int]:
    common = set(left) & set(right)
    return {
        "n": len(common),
        "left_passed": sum(bool(left[name]["passed"]) for name in common),
        "right_passed": sum(bool(right[name]["passed"]) for name in common),
        "right_only": sum(bool(right[name]["passed"]) and not left[name]["passed"] for name in common),
        "left_only": sum(bool(left[name]["passed"]) and not right[name]["passed"] for name in common),
    }


def render(title: str, stats: dict[str, int]) -> str:
    return (
        f"{title}: {stats['right_passed']}/{stats['n']} vs {stats['left_passed']}/{stats['n']}; "
        f"+{stats['right_only']} newly solved / -{stats['left_only']} lost"
    )
