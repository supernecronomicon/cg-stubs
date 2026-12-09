from typing import assert_type
import hou
import hrecipes.rtypes

class TagDictionary(dict[str, str]):
    pass

assert_type(hou.RampParmTemplate('dict', 'Tags', hou.rampParmType.Color, tags={'typing_tag_marker': 'constructor-contract'}), hou.RampParmTemplate)
assert_type(hou.RampParmTemplate('subclass', 'Tags', hou.rampParmType.Color, tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.RampParmTemplate)
assert_type(hou.RampParmTemplate('default', 'Tags', hou.rampParmType.Color), hou.RampParmTemplate)
assert_type(hou.SeparatorParmTemplate('dict', tags={'typing_tag_marker': 'constructor-contract'}), hou.SeparatorParmTemplate)
assert_type(hou.SeparatorParmTemplate('subclass', tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.SeparatorParmTemplate)
assert_type(hou.SeparatorParmTemplate('default'), hou.SeparatorParmTemplate)
assert_type(hou.DataParmTemplate('dict', 'Tags', 1, tags={'typing_tag_marker': 'constructor-contract'}), hou.DataParmTemplate)
assert_type(hou.DataParmTemplate('subclass', 'Tags', 1, tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.DataParmTemplate)
assert_type(hou.DataParmTemplate('default', 'Tags', 1), hou.DataParmTemplate)
assert_type(hou.FolderSetParmTemplate('dict', ('First', 'Second'), tags={'typing_tag_marker': 'constructor-contract'}), hou.FolderSetParmTemplate)
assert_type(hou.FolderSetParmTemplate('subclass', ('First', 'Second'), tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.FolderSetParmTemplate)
assert_type(hou.FolderSetParmTemplate('default', ('First', 'Second')), hou.FolderSetParmTemplate)
