import hou


def invalid(source: hou.Geometry) -> None:
    hou.Geometry(42)
    source.createPolygon(is_closed="yes")
    source.createPolygons((("bad",),))
    source.copy(42)
    source.merge(42)
    source.freeze(read_only="yes")
    source.deletePoints([42])
    source.deletePrims([42])
    source.clear(42)
    source.deletePoints(iter(source.points()))
