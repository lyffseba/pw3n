"""Modal sandbox with a deadline around exec-status waits.

PINGI stalled when Modal could not return an exit status and the client retried
without a bound. This wrapper terminates that sandbox instead.
"""

from __future__ import annotations

import asyncio
import os

from pw3n.protocol import MODAL_APP, MODAL_ENVIRONMENT
from pw3n.tools import Cmd, Sandbox

_CREATE_LOCK = asyncio.Semaphore(int(os.environ.get("PW3N_MODAL_CONCURRENCY", "2")))


class ModalBox(Sandbox):
    def __init__(self, sandbox) -> None:
        self._sandbox = sandbox

    @classmethod
    async def open(cls, task, timeout: int) -> ModalBox:
        import modal

        if not task.docker_image:
            raise RuntimeError(f"{task.task_name} has no docker_image. Refusing to build an image inside the eval.")
        image = modal.Image.from_registry(task.docker_image)
        delay = 5
        last_error: Exception | None = None
        for attempt in range(6):
            try:
                async with _CREATE_LOCK:
                    app = await modal.App.lookup.aio(
                        MODAL_APP,
                        create_if_missing=True,
                        environment_name=os.environ.get("PW3N_MODAL_ENVIRONMENT", MODAL_ENVIRONMENT),
                    )
                    sandbox = await modal.Sandbox.create.aio(app=app, image=image, timeout=timeout)
                return cls(sandbox)
            except Exception as exc:
                last_error = exc
                text = str(exc)
                retryable = "429" in text or "Too Many Requests" in text or "503" in text
                if not retryable or attempt == 5:
                    raise
                print(f"modal retry {attempt + 1} for {task.task_name}", flush=True)
                await asyncio.sleep(delay)
                delay = min(delay * 2, 60)
        raise RuntimeError(f"Modal sandbox was not created: {last_error}")

    async def run_command(self, command: str, workdir: str | None, timeout: int) -> Cmd:
        proc = await self._sandbox.exec.aio("bash", "-lc", command, timeout=timeout, workdir=workdir or "/")
        try:
            await asyncio.wait_for(proc.wait.aio(), timeout=timeout + 30)
        except TimeoutError as exc:
            await self.close()
            raise TimeoutError(f"Modal exec status not retrieved within {timeout + 30}s") from exc
        stdout = await _read(proc.stdout)
        stderr = await _read(proc.stderr)
        return Cmd(exit_code=int(proc.returncode or 0), stdout=stdout, stderr=stderr)

    async def read_file(self, path: str, timeout: int = 60) -> Cmd:
        del timeout
        try:
            text = await self._sandbox.filesystem.read_text.aio(path)
            return Cmd(0, stdout=text)
        except Exception as exc:  # noqa: BLE001 - any read failure becomes a tool error
            return Cmd(1, stderr=str(exc))

    async def write_file(self, path: str, content: str | bytes, executable: bool = False, timeout: int = 60) -> Cmd:
        del timeout
        text = content.decode() if isinstance(content, bytes) else content
        await self._sandbox.filesystem.write_text.aio(text, path)
        if executable:
            await self.run_command(f"chmod +x {path}", "/", 30)
        return Cmd(0)

    async def close(self) -> None:
        await self._sandbox.terminate.aio()


async def _read(stream) -> str:
    if stream is None:
        return ""
    data = await stream.read.aio()
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace")
    return str(data or "")
