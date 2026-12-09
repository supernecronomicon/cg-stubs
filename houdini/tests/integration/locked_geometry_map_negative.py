from collections import UserDict
from types import MappingProxyType
import hou

def reject(node: hou.LopNode, geometry: hou.Geometry) -> None:
    entries: dict[str, str] = {"t": "1.0"}
    proxy = MappingProxyType(entries)
    user = UserDict(entries)
    wrong_keys: dict[int, str] = {1: "1.0"}
    wrong_values: dict[str, int] = {"t": 1}
    node.addLockedGeometry("owned", geometry, proxy)
    node.addLockedGeometry("owned", geometry, user)
    node.addLockedGeometry("owned", geometry, None)
    node.addLockedGeometry("owned", geometry, wrong_keys)
    node.addLockedGeometry("owned", geometry, wrong_values)
    hou.lop.addLockedGeometry("owned", geometry, proxy)
    hou.lop.addLockedGeometry("owned", geometry, user)
    hou.lop.addLockedGeometry("owned", geometry, None)
    hou.lop.addLockedGeometry("owned", geometry, wrong_keys)
    hou.lop.addLockedGeometry("owned", geometry, wrong_values)
