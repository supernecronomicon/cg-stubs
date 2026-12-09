from collections import UserDict
from types import MappingProxyType
import hou

def invalid_tags() -> None:
    hou.IntParmTemplate('bad', 'Bad', 1, tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.IntParmTemplate('bad', 'Bad', 1, tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.IntParmTemplate('bad', 'Bad', 1, tags=17)
    hou.StringParmTemplate('bad', 'Bad', 1, tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.StringParmTemplate('bad', 'Bad', 1, tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.StringParmTemplate('bad', 'Bad', 1, tags=17)
    hou.ToggleParmTemplate('bad', 'Bad', tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.ToggleParmTemplate('bad', 'Bad', tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.ToggleParmTemplate('bad', 'Bad', tags=17)
    hou.ButtonParmTemplate('bad', 'Bad', tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.ButtonParmTemplate('bad', 'Bad', tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.ButtonParmTemplate('bad', 'Bad', tags=17)
    hou.MenuParmTemplate('bad', 'Bad', ('first',), tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.MenuParmTemplate('bad', 'Bad', ('first',), tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.MenuParmTemplate('bad', 'Bad', ('first',), tags=17)
    hou.FolderParmTemplate('bad', 'Bad', tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.FolderParmTemplate('bad', 'Bad', tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.FolderParmTemplate('bad', 'Bad', tags=17)
    hou.LabelParmTemplate('bad', 'Bad', tags=MappingProxyType({'typing_tag_marker': 'constructor-contract'}))
    hou.LabelParmTemplate('bad', 'Bad', tags=UserDict({'typing_tag_marker': 'constructor-contract'}))
    hou.LabelParmTemplate('bad', 'Bad', tags=17)
