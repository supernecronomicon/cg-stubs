import hou

def check(volume: hou.Volume) -> None:
    volume.voxel("wrong")
    volume.storageType(0)
    volume.channelCount(0)
