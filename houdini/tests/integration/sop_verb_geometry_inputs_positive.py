from typing import assert_type
import hou


def calls(verb: hou.SopVerb, dest: hou.Geometry, other: hou.Geometry) -> None:
    assert_type(verb.execute(dest, [other]), None)
    assert_type(verb.execute(dest, (other,)), None)
    assert_type(verb.execute(dest, [other, None]), None)
    assert_type(verb.executeAtTime(dest, [other], 0.0, False), None)
    assert_type(verb.executeAtTime(dest, (other,), 0.0, False), None)
    assert_type(verb.executeAtTime(dest, [other, None], 0.0, False), None)
