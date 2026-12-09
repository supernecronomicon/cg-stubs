from typing import assert_type
import hou
class ScalarDictionary(dict[str, int | bool | float | str]):
    pass
def check(parameter: hou.Parm, integers: dict[str, int], booleans: dict[str, bool], floats: dict[str, float], strings: dict[str, str]) -> None:
    entries: dict[str, int | bool | float | str] = {"int_value": 17, "bool_value": True, "float_value": 1.25, "text_value": "owned"}
    assert_type(parameter.pressButton(entries), None)
    assert_type(parameter.pressButton(ScalarDictionary(entries)), None)
    assert_type(parameter.pressButton(), None)
    assert_type(parameter.pressButton(integers), None)
    assert_type(parameter.pressButton(booleans), None)
    assert_type(parameter.pressButton(floats), None)
    assert_type(parameter.pressButton(strings), None)
