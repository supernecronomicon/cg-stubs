from collections import UserDict
from types import MappingProxyType
import hou

def invalid_tags() -> None:
    hou.RampParmTemplate('bad', 'Tags', hou.rampParmType.Color, tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.RampParmTemplate('bad', 'Tags', hou.rampParmType.Color, tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.RampParmTemplate('bad', 'Tags', hou.rampParmType.Color, tags=17)
    hou.SeparatorParmTemplate('bad', tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.SeparatorParmTemplate('bad', tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.SeparatorParmTemplate('bad', tags=17)
    hou.DataParmTemplate('bad', 'Tags', 1, tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.DataParmTemplate('bad', 'Tags', 1, tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.DataParmTemplate('bad', 'Tags', 1, tags=17)
    hou.FolderSetParmTemplate('bad', ('First', 'Second'), tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.FolderSetParmTemplate('bad', ('First', 'Second'), tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.FolderSetParmTemplate('bad', ('First', 'Second'), tags=17)
