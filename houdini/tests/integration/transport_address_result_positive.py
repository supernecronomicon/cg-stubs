from typing import assert_type
import socket
import hou


def ordinary_socket_is_accepted(raw: socket.socket) -> hou.webServer.haio.TransportSocket:
    return hou.webServer.haio.TransportSocket(raw)


def checked_addresses(sock: hou.webServer.haio.TransportSocket) -> None:
    peer = sock.getpeername()
    local = sock.getsockname()
    assert_type(peer, object)
    assert_type(local, object)
    for address in (peer, local):
        if isinstance(address, str):
            assert_type(address.upper(), str)
        elif isinstance(address, bytes):
            assert_type(address.hex(), str)
        elif isinstance(address, tuple) and len(address) in (2, 4):
            host: object = address[0]
            port: object = address[1]
            if isinstance(host, str) and isinstance(port, int):
                assert_type(host.upper(), str)
                assert_type(port.bit_length(), int)
