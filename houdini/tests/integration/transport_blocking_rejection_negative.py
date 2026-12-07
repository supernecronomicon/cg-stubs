import hou


def invalid_calls(sock: hou.webServer.haio.TransportSocket) -> None:
    sock.setblocking('yes')
    sock.setblocking(False, False)
    sock.settimeout('zero')
    sock.settimeout(0.0, 0.0)
