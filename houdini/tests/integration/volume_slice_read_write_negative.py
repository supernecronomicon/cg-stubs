import hou

def wrong(volume: hou.Volume) -> None:
    volume.voxelSlice(1, 0)
    volume.voxelSliceAsString("xy", "wrong")
    volume.setVoxelSlice("wrong", "xy", 0)
