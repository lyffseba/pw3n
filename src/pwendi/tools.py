"""pi tools over a sandbox. Same four names and edit rules as the PINGI eval."""

from __future__ import annotations

import posixpath
import shlex
from dataclasses import dataclass, field

from pwendi.edits import apply_pi_edits

MAX_READ_LINES = 500
MAX_READ_BYTES = 24 * 1024
MAX_BASH_LINES = 400
MAX_BASH_BYTES = 16 * 1024


@dataclass
class Cmd:
    exit_code: int
    stdout: str = ""
    stderr: str = ""


class Sandbox:
    async def run_command(self, command: str, workdir: str | None, timeout: int) -> Cmd:
        raise NotImplementedError

    async def read_file(self, path: str, timeout: int = 60) -> Cmd:
        raise NotImplementedError

    async def write_file(self, path: str, content: str | bytes, executable: bool = False, timeout: int = 60) -> Cmd:
        raise NotImplementedError

    async def close(self) -> None:
        return None


@dataclass
class Telemetry:
    total_calls: int = 0
    read_calls: int = 0
    bash_calls: int = 0
    edit_calls: int = 0
    write_calls: int = 0
    edit_failures: int = 0
    history: list[str] = field(default_factory=list)


class PiTools:
    def __init__(self, sandbox: Sandbox, workdir: str, command_timeout: int = 120) -> None:
        self.sandbox = sandbox
        self.workdir = workdir
        self.command_timeout = command_timeout
        self.telemetry = Telemetry()

    async def call(self, name: str, arguments: dict) -> str:
        handler = {"read": self.read, "bash": self.bash, "edit": self.edit, "write": self.write}.get(name)
        if handler is None:
            return f"Unknown tool: {name}"
        return await handler(arguments)

    async def read(self, arguments: dict) -> str:
        self.telemetry.total_calls += 1
        self.telemetry.read_calls += 1
        path = _resolve(str(arguments.get("path", "")), self.workdir)
        self.telemetry.history.append(f"read:{path}")
        res = await self.sandbox.read_file(path)
        if res.exit_code != 0:
            return f"Error reading {path}: {(res.stderr or res.stdout).strip()}"
        lines = res.stdout.splitlines(keepends=True)
        offset = arguments.get("offset")
        limit = arguments.get("limit")
        start = max(0, int(offset) - 1) if offset else 0
        end = start + int(limit) if limit else len(lines)
        body = "".join(lines[start:end])
        if len(body.splitlines()) > MAX_READ_LINES or len(body.encode()) > MAX_READ_BYTES:
            body = "\n".join(body.splitlines()[:MAX_READ_LINES])[:MAX_READ_BYTES]
            body += "\n[Truncated. Use offset and limit to continue.]"
        return body

    async def bash(self, arguments: dict) -> str:
        self.telemetry.total_calls += 1
        self.telemetry.bash_calls += 1
        command = str(arguments.get("command", ""))
        self.telemetry.history.append(f"bash:{command[:80]}")
        timeout = int(arguments["timeout"]) if arguments.get("timeout") else self.command_timeout
        wrapped = "export DEBIAN_FRONTEND=noninteractive GIT_PAGER=cat PAGER=cat CI=true TERM=dumb; " + command
        res = await self.sandbox.run_command(wrapped, self.workdir, timeout)
        text = res.stdout
        if res.stderr:
            text = f"{text}\n{res.stderr}" if text else res.stderr
        lines = text.splitlines()
        if len(lines) > MAX_BASH_LINES:
            text = "[Output truncated]\n" + "\n".join(lines[-MAX_BASH_LINES:])
        if res.exit_code != 0:
            text = f"{text}\n[exit code: {res.exit_code}]".strip()
        return text or f"[exit code: {res.exit_code}]"

    async def edit(self, arguments: dict) -> str:
        self.telemetry.total_calls += 1
        self.telemetry.edit_calls += 1
        path = _resolve(str(arguments.get("path", "")), self.workdir)
        res = await self.sandbox.read_file(path)
        if res.exit_code != 0:
            self.telemetry.edit_failures += 1
            return f"Error reading {path} for edit: {(res.stderr or res.stdout).strip()}"
        updated, err = apply_pi_edits(res.stdout, arguments.get("edits") or [])
        if err or updated is None:
            self.telemetry.edit_failures += 1
            return err or "Unknown edit error."
        written = await self.sandbox.write_file(path, updated)
        if written.exit_code != 0:
            self.telemetry.edit_failures += 1
            return f"Error writing edited file {path}: {(written.stderr or written.stdout).strip()}"
        return f"Successfully applied {len(arguments.get('edits') or [])} edit(s) to {path}."

    async def write(self, arguments: dict) -> str:
        self.telemetry.total_calls += 1
        self.telemetry.write_calls += 1
        path = _resolve(str(arguments.get("path", "")), self.workdir)
        parent = posixpath.dirname(path)
        if parent and parent != "/":
            await self.sandbox.run_command(f"mkdir -p {shlex.quote(parent)}", "/", 30)
        content = str(arguments.get("content", ""))
        written = await self.sandbox.write_file(path, content)
        if written.exit_code != 0:
            return f"Error writing {path}: {(written.stderr or written.stdout).strip()}"
        return f"Wrote {len(content.encode())} bytes to {path}."


def _resolve(path: str, workdir: str) -> str:
    if path.startswith("/"):
        return posixpath.normpath(path)
    return posixpath.normpath(posixpath.join(workdir, path))
