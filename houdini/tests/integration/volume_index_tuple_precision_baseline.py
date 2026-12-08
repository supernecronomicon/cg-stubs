from typing import assert_type
import hou

def check(volume: hou.Volume, vdb: hou.VDB) -> None:
    assert_type(volume.resolution(), tuple[int, int, int])
    assert_type(volume.posToIndex((0.5, 0.5, 0.5)), tuple[int, int, int])
    assert_type(vdb.resolution(), tuple[int, int, int])
    assert_type(vdb.posToIndex((0.5, 0.5, 0.5)), tuple[int, int, int])
    volume_size: tuple[int, ...] = volume.resolution()
    volume_index: tuple[int, ...] = volume.posToIndex((0.5, 0.5, 0.5))
    vdb_size: tuple[int, ...] = vdb.resolution()
    vdb_index: tuple[int, ...] = vdb.posToIndex((0.5, 0.5, 0.5))
