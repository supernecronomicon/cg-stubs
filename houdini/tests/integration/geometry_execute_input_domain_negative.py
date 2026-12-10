from collections.abc import Iterator
import hou


def calls(geo: hou.Geometry, verb: hou.SopVerb, other: hou.Geometry, bad_iterator: Iterator[int], bad_strings: list[str]) -> None:
    geo.execute(verb, 1)
    geo.execute(verb, bad_iterator)
    geo.execute(verb, bad_strings)
    geo.execute("not a verb", [other])
