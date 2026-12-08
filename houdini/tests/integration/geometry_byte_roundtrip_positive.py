from typing import assert_type
import hou

def check(donor: hou.Geometry, destination: hou.Geometry) -> None:
    payload = donor.data()
    assert_type(payload, bytes)
    assert_type(destination.load(payload), None)
