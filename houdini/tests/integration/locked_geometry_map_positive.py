from collections import UserDict
from types import MappingProxyType
from typing import Literal, assert_type
import hou

class StringDictionary(dict[str, str]):
    pass

class Text(str):
    pass

def check(node: hou.LopNode, geometry: hou.Geometry) -> None:
    entries: dict[str, str] = {"t": "1.0"}
    subclass = StringDictionary(entries)
    proxy = MappingProxyType(entries)
    user = UserDict(entries)
    narrow: dict[str, Literal["1.0"]] = {"t": "1.0"}
    text: dict[str, Text] = {"t": Text("1.0")}
    assert_type(node.addLockedGeometry("owned", geometry, entries), str)
    assert_type(node.addLockedGeometry("owned", geometry, subclass), str)
    assert_type(node.addLockedGeometry("owned", geometry, narrow), str)
    assert_type(node.addLockedGeometry("owned", geometry, text), str)
    assert_type(node.addLockedGeometry("owned", geometry), str)
    assert_type(hou.lop.addLockedGeometry("owned", geometry, entries), str)
    assert_type(hou.lop.addLockedGeometry("owned", geometry, subclass), str)
    assert_type(hou.lop.addLockedGeometry("owned", geometry, narrow), str)
    assert_type(hou.lop.addLockedGeometry("owned", geometry, text), str)
    assert_type(hou.lop.addLockedGeometry("owned", geometry), str)
