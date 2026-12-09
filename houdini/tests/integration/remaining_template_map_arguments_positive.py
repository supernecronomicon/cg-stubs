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
assert_type(hou.FolderParmTemplate("typing_tab", "Tab rules", tab_conditionals=conditions), hou.FolderParmTemplate)
assert_type(hou.FolderParmTemplate("typing_tab", "Tab rules", tab_conditionals=ConditionDictionary(conditions)), hou.FolderParmTemplate)
assert_type(hou.FolderParmTemplate("typing_tab", "Tab rules"), hou.FolderParmTemplate)
assert_type(group.asDialogScript(script_tags=tags), str)
assert_type(group.asDialogScript(script_tags=TagDictionary(tags)), str)
assert_type(group.asDialogScript(), str)
