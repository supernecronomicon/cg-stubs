from typing import assert_type
import hou
import hrecipes.rtypes

def check(layer: hou.AgentLayer) -> None:
    assert_type(layer.bindings(), tuple[hou.AgentShapeBinding, ...])
    assert_type(layer.bindings(0), tuple[hou.AgentShapeBinding, ...])
