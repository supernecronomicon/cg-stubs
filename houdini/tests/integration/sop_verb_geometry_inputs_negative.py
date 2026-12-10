import hou


def calls(verb: hou.SopVerb, dest: hou.Geometry, other: hou.Geometry, strings: list[str]) -> None:
    verb.execute(dest, iter([other]))
    verb.execute(dest, (value for value in [other]))
    verb.execute(dest, iter([other, None]))
    verb.executeAtTime(dest, iter([other]), 0.0, False)
    verb.executeAtTime(dest, (value for value in [other]), 0.0, False)
    verb.executeAtTime(dest, iter([other, None]), 0.0, False)
    verb.executeAtTime(dest, 1, 0.0, False)
    verb.executeAtTime(dest, strings, 0.0, False)
    verb.executeAtTime("bad destination", [other], 0.0, False)
    verb.executeAtTime(dest, [other], "bad time", False)
