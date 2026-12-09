from typing import assert_type
import hou

def check(template: hou.ParmTemplate) -> None:
    assert_type(template.setTags({"typing_tag_marker": "dictionary"}), None)
    assert_type(template.setTags({}), None)
