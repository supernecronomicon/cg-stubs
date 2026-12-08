import hou

def check(volume: hou.Volume, vdb: hou.VDB) -> None:
    volume_resolution_short: tuple[int, int] = volume.resolution()
    volume_resolution_text: tuple[str, str, str] = volume.resolution()
    volume_posToIndex_short: tuple[int, int] = volume.posToIndex((0.5, 0.5, 0.5))
    volume_posToIndex_text: tuple[str, str, str] = volume.posToIndex((0.5, 0.5, 0.5))
    vdb_resolution_short: tuple[int, int] = vdb.resolution()
    vdb_resolution_text: tuple[str, str, str] = vdb.resolution()
    vdb_posToIndex_short: tuple[int, int] = vdb.posToIndex((0.5, 0.5, 0.5))
    vdb_posToIndex_text: tuple[str, str, str] = vdb.posToIndex((0.5, 0.5, 0.5))
