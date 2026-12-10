from typing import assert_type
import hou

class DefinitionMap(dict[hou.AgentDefinition, hou.AgentDefinition]):
    pass

def check(geometry: hou.Geometry, old: hou.AgentDefinition, new: hou.AgentDefinition) -> None:
    values = {old: new}
    subclass = DefinitionMap(values)
    assert_type(hou.crowds.replaceAgentDefinitions(geometry, values), None)
    assert_type(hou.crowds.replaceAgentDefinitions(geometry, subclass), None)
    assert_type(hou.crowds.replaceAgentDefinitions(geometry, values, group_type=None), None)
    assert_type(hou.crowds.replaceAgentDefinitions(geometry, subclass, group_type=None), None)
    assert_type(hou.crowds.replaceAgentDefinitions(geometry, values, group_type=hou.geometryType.Primitives), None)
    assert_type(hou.crowds.replaceAgentDefinitions(geometry, values, group_type=hou.geometryType.Points), None)
