from typing import NoReturn, assert_type
import hou


def blocking_positional(sock: hou.webServer.haio.TransportSocket) -> NoReturn:
    sock.setblocking(True)


def blocking_keyword(sock: hou.webServer.haio.TransportSocket) -> NoReturn:
    sock.setblocking(flag=True)


def timeout_positional(sock: hou.webServer.haio.TransportSocket) -> NoReturn:
    sock.settimeout(None)


def timeout_keyword(sock: hou.webServer.haio.TransportSocket) -> NoReturn:
    sock.settimeout(value=None)


def compatible_calls(sock: hou.webServer.haio.TransportSocket, flag: bool, timeout: float, optional_timeout: float | None) -> None:
    assert_type(sock.setblocking(False), None)
    assert_type(sock.setblocking(flag=False), None)
    assert_type(sock.setblocking(flag), None)
    assert_type(sock.settimeout(0), None)
    assert_type(sock.settimeout(0.0), None)
    assert_type(sock.settimeout(value=0.0), None)
    assert_type(sock.settimeout(timeout), None)
    assert_type(sock.settimeout(optional_timeout), None)
