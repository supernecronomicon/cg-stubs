import hou
def check(transport: hou.webServer.haio.AsyncioTransport) -> None:
    transport.can_write_eof(0)
