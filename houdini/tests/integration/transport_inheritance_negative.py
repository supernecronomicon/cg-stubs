import hou

def no_flag(sock: hou.webServer.haio.TransportSocket) -> None:
    sock.set_inheritable(True)
