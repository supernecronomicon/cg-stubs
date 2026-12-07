from typing import Literal, assert_type
import hou
def check(sock: hou.webServer.haio.TransportSocket) -> None:
    assert_type(sock.gettimeout(), Literal[0])
