import hou


def misuse_cached(node: hou.ChopNode) -> None:
    node.cachedUserData('value').not_a_cached_value_method()
    node.cachedUserDataDict()['value'].not_a_cached_value_method()
