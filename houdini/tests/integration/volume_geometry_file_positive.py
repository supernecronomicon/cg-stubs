from typing import assert_type
import hou

def check(donor: hou.Geometry, destination: hou.Geometry, path: str) -> None:
    assert_type(donor.saveToFile(path), None)
    assert_type(destination.loadFromFile(path), None)
