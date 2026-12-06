import hou
from typing import NoReturn, assert_type

def serialization_is_rejected(value: hou.webServer.haio.TransportSocket) -> NoReturn:
    assert_type(value.__getstate__(), NoReturn)
    return value.__getstate__()
