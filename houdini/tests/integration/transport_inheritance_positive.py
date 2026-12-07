from collections.abc import Callable
from typing import NoReturn
import hou

def bound_contract(sock: hou.webServer.haio.TransportSocket) -> None:
    stops: Callable[[], NoReturn] = sock.set_inheritable

def stops_normally(sock: hou.webServer.haio.TransportSocket) -> NoReturn:
    sock.set_inheritable()
