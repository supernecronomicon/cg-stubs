from collections.abc import Mapping
from types import MappingProxyType
import hou

def check(template: hou.ParmTemplate, readonly: Mapping[str, str]) -> None:
    template.setTags(MappingProxyType({"typing_tag_marker": "proxy"}))
    template.setTags(readonly)
    template.setTags(17)
