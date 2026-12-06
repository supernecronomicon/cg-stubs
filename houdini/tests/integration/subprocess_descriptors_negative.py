import asyncio
import haio


async def rejected(loop: haio.HoudiniEventLoop) -> None:
    await loop.subprocess_exec(asyncio.SubprocessProtocol, "/bin/true", cwd=23)
    await loop.subprocess_shell(asyncio.SubprocessProtocol, "exit 0", unknown_option=True)
