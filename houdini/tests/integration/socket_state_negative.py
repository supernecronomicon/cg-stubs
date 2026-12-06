import hou

def invalid_calls(value: hou.webServer.haio.TransportSocket) -> None:
    value.__getstate__(1)

def missing_receiver() -> None:
    hou.webServer.haio.TransportSocket.__getstate__()
