import hou
def check(sock: hou.webServer.haio.TransportSocket) -> None:
    sock.gettimeout(0)
