"""River inference client. This is not a training call."""

from __future__ import annotations

import json
import os
import time
from typing import Any

from pw3n.protocol import (
    MAX_TOKENS,
    REASONING_EFFORT,
    RIVER_BASE_URL,
    RIVER_MODEL,
    TEMPERATURE,
)

TOOL_SPECS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read",
            "description": "Read the contents of a file. Use offset and limit for large files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "offset": {"type": "integer"},
                    "limit": {"type": "integer"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "Execute a bash command in the task working directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "timeout": {"type": "integer"},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit",
            "description": "Exact text replacement. Each oldText must uniquely match the original file and not overlap.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "edits": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"oldText": {"type": "string"}, "newText": {"type": "string"}},
                            "required": ["oldText", "newText"],
                        },
                    },
                },
                "required": ["path", "edits"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write",
            "description": "Create or overwrite a file.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["path", "content"],
            },
        },
    },
]


def completion_body(messages: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "model": RIVER_MODEL,
        "messages": messages,
        "tools": TOOL_SPECS,
        "tool_choice": "auto",
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "reasoning_effort": REASONING_EFFORT,
    }


def parse_tool_arguments(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise TypeError("tool arguments must be an object")
    return parsed


class RiverClient:
    def __init__(self, api_key: str | None = None, base_url: str = RIVER_BASE_URL) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("RIVER_API_KEY", "")
        self.base_url = base_url.rstrip("/")

    def complete(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError("RIVER_API_KEY is missing. This benchmark calls River inference, not training.")
        import urllib.request

        body = json.dumps(completion_body(messages)).encode()
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        import urllib.error

        delay = 5.0
        for attempt in range(8):
            try:
                with urllib.request.urlopen(req, timeout=600) as response:
                    return json.loads(response.read().decode())
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 7:
                    raise
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                wait = float(retry_after) if retry_after and retry_after.isdigit() else delay
                print(f"river retry {attempt + 1} after HTTP {exc.code}, waiting {wait:.0f}s", flush=True)
                time.sleep(wait)
                delay = min(delay * 2, 60)
        raise RuntimeError("River request failed after retries")
