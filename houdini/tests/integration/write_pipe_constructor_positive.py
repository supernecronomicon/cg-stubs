from typing import NoReturn
import asyncio
import io
import hou

def check(loop: hou.webServer.haio.HoudiniEventLoop, pipe: io.FileIO, protocol: asyncio.Protocol) -> NoReturn:
    hou.webServer.haio.WritePipeTransport(loop, pipe, protocol)
