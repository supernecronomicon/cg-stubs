from collections.abc import Iterable, Iterator
from typing import assert_type
import hou


def calls(geo: hou.Geometry, verb: hou.SopVerb, other: hou.Geometry, iterator: Iterator[hou.Geometry], optional: Iterable[hou.Geometry | None] | None) -> None:
    assert_type(geo.execute(verb), hou.Geometry)
    assert_type(geo.execute(verb, None), hou.Geometry)
    assert_type(geo.execute(verb, [other]), hou.Geometry)
    assert_type(geo.execute(verb, iter([other])), hou.Geometry)
    assert_type(geo.execute(verb, (item for item in [other])), hou.Geometry)
    assert_type(geo.execute(verb, [None]), hou.Geometry)
    assert_type(geo.execute(verb, iter([other, None])), hou.Geometry)
    # Static preservation controls; these exact forms were not called natively.
    assert_type(geo.execute(verb, (other, None)), hou.Geometry)
    assert_type(geo.execute(verb, optional), hou.Geometry)
    assert_type(geo.execute(verb, inputs=iterator), hou.Geometry)
