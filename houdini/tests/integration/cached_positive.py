from typing import assert_type
import hou


def read_cached(node: hou.ChopNode) -> None:
    value = node.cachedUserData('value')
    assert_type(value, object)
    values = node.cachedUserDataDict()
    assert_type(values, dict[str, object])
    if isinstance(value, int):
        assert_type(value + 1, int)
    node.setCachedUserData('object', object())
    node.setCachedUserData('none', None)

