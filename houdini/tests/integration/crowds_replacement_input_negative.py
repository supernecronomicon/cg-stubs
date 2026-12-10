from collections import UserDict
from types import MappingProxyType
import hou

def check(geometry: hou.Geometry, old: hou.AgentDefinition, new: hou.AgentDefinition) -> None:
    hou.crowds.replaceAgentDefinitions(geometry, MappingProxyType({old: new}))
    hou.crowds.replaceAgentDefinitions(geometry, UserDict({old: new}))
