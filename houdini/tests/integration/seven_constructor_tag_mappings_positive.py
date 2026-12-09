from typing import assert_type
import hou
import hrecipes.rtypes

class TagDictionary(dict[str, str]):
    pass

assert_type(hou.IntParmTemplate('dict', 'Tags', 1, tags={'typing_tag_marker': 'constructor-contract'}), hou.IntParmTemplate)
assert_type(hou.IntParmTemplate('subclass', 'Tags', 1, tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.IntParmTemplate)
assert_type(hou.IntParmTemplate('default', 'Tags', 1), hou.IntParmTemplate)
assert_type(hou.StringParmTemplate('dict', 'Tags', 1, tags={'typing_tag_marker': 'constructor-contract'}), hou.StringParmTemplate)
assert_type(hou.StringParmTemplate('subclass', 'Tags', 1, tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.StringParmTemplate)
assert_type(hou.StringParmTemplate('default', 'Tags', 1), hou.StringParmTemplate)
assert_type(hou.ToggleParmTemplate('dict', 'Tags', tags={'typing_tag_marker': 'constructor-contract'}), hou.ToggleParmTemplate)
assert_type(hou.ToggleParmTemplate('subclass', 'Tags', tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.ToggleParmTemplate)
assert_type(hou.ToggleParmTemplate('default', 'Tags'), hou.ToggleParmTemplate)
assert_type(hou.ButtonParmTemplate('dict', 'Tags', tags={'typing_tag_marker': 'constructor-contract'}), hou.ButtonParmTemplate)
assert_type(hou.ButtonParmTemplate('subclass', 'Tags', tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.ButtonParmTemplate)
assert_type(hou.ButtonParmTemplate('default', 'Tags'), hou.ButtonParmTemplate)
assert_type(hou.MenuParmTemplate('dict', 'Tags', ('first',), tags={'typing_tag_marker': 'constructor-contract'}), hou.MenuParmTemplate)
assert_type(hou.MenuParmTemplate('subclass', 'Tags', ('first',), tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.MenuParmTemplate)
assert_type(hou.MenuParmTemplate('default', 'Tags', ('first',)), hou.MenuParmTemplate)
assert_type(hou.FolderParmTemplate('dict', 'Tags', tags={'typing_tag_marker': 'constructor-contract'}), hou.FolderParmTemplate)
assert_type(hou.FolderParmTemplate('subclass', 'Tags', tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.FolderParmTemplate)
assert_type(hou.FolderParmTemplate('default', 'Tags'), hou.FolderParmTemplate)
assert_type(hou.LabelParmTemplate('dict', 'Tags', tags={'typing_tag_marker': 'constructor-contract'}), hou.LabelParmTemplate)
assert_type(hou.LabelParmTemplate('subclass', 'Tags', tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.LabelParmTemplate)
assert_type(hou.LabelParmTemplate('default', 'Tags'), hou.LabelParmTemplate)
