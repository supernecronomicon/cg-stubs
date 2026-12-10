from typing import assert_type
import hou

class Values(dict[str, str]):
    pass

def check(parameter: hou.Parm) -> None:
    assert_type(parameter.setPending({"owned_key": "owned_value"}), None)
    assert_type(parameter.setPending(Values({"owned_key": "owned_value"})), None)
