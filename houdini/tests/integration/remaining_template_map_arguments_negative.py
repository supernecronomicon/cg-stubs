from collections import UserDict
from types import MappingProxyType
from typing import TypeVar, assert_type
import hou
ConditionKey = TypeVar("ConditionKey", bound="hou.EnumValue[hou.parmCondType]")
class ConditionDictionary(dict[ConditionKey, str]): pass
class TagDictionary(dict[str, str]): pass
conditions = {hou.parmCondType.DisableWhen: "{ enablefeature == 1 count > 10 }"}
tags = {"typing_header_marker": "map-contract"}
group = hou.ParmTemplateGroup()
hou.FolderParmTemplate("typing_tab", "Tab rules", tab_conditionals=MappingProxyType(conditions))
hou.FolderParmTemplate("typing_tab", "Tab rules", tab_conditionals=UserDict(conditions))
hou.FolderParmTemplate("typing_tab", "Tab rules", tab_conditionals=17)
group.asDialogScript(script_tags=MappingProxyType(tags))
group.asDialogScript(script_tags=UserDict(tags))
group.asDialogScript(script_tags=17)
