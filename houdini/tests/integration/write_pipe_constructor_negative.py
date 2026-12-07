import asyncio
import io
import hou

def check(loop: hou.webServer.haio.HoudiniEventLoop, pipe: io.FileIO, protocol: asyncio.Protocol) -> None:
    hou.webServer.haio.WritePipeTransport(loop, pipe, protocol, unexpected=True)
