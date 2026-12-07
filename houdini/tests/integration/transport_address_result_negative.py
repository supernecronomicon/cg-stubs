import hou


def unchecked_address_shapes(sock: hou.webServer.haio.TransportSocket) -> None:
    sock.getpeername().count(None)
    sock.getsockname().count(None)
