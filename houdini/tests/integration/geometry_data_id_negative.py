import hou

def check(g: hou.Geometry) -> None:
    g.incrementDataIdsForAddOrRemove("wrong", True)
    g.incrementDataIdsForAddOrRemove(True, "wrong")
    g.modificationCounter(1)
