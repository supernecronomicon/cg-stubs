from typing import Literal, assert_type
import hou
def check(transport: hou.webServer.haio.AsyncioTransport) -> None:
    assert_type(transport.can_write_eof(), Literal[True])
