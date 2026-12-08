import hou

def rejected(volume: hou.Volume) -> None:
    volume.isValidIndex("wrong")
    volume.setVoxel("wrong", 8.5)
    volume.setVoxel((0, 0, 0), "wrong")
