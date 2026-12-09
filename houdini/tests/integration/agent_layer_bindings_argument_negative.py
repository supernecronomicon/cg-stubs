import hou

def check(layer: hou.AgentLayer, optional_index: int | None) -> None:
    layer.bindings(None)
    layer.bindings(optional_index)
    layer.bindings("invalid")
