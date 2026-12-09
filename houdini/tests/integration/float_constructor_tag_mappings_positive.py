from typing import assert_type
import hou
import hrecipes.rtypes

class TagDictionary(dict[str, str]):
    pass

assert_type(hou.FloatParmTemplate('dict', 'Dictionary', 1, tags={'typing_tag_marker': 'constructor-contract'}), hou.FloatParmTemplate)
assert_type(hou.FloatParmTemplate('subclass', 'Subclass', 1, tags=TagDictionary({'typing_tag_marker': 'constructor-contract'})), hou.FloatParmTemplate)
assert_type(hou.FloatParmTemplate('default', 'Default', 1), hou.FloatParmTemplate)
