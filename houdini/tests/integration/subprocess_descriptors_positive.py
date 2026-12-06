import asyncio
from typing import IO, assert_type
import haio


class Protocol(asyncio.SubprocessProtocol):
    pass


class Descriptor:
    def fileno(self) -> int:
        return 0


async def accepted(loop: haio.HoudiniEventLoop, binary: IO[bytes], text: IO[str]) -> None:
    transport, protocol = await loop.subprocess_exec(Protocol, "/bin/true", stdin=binary, stdout=text, stderr=-3, cwd="/tmp", env={"OWNED": "yes"}, close_fds=True)
    assert_type(transport, haio.AsyncioSubprocessTransport)
    assert_type(protocol, Protocol)
    _, shell_protocol = await loop.subprocess_shell(Protocol, "exit 0", stdin=Descriptor(), stdout=None, stderr=-3, cwd="/tmp")
    assert_type(shell_protocol, Protocol)
    haio.BaseSubprocessTransport(loop, Protocol(), ["/bin/true"], False, Descriptor(), text, -3, 0, close_fds=True)
    haio.AsyncioSubprocessTransport(loop, Protocol(), ["/bin/true"], False, binary, Descriptor(), -3, 0, cwd="/tmp")
