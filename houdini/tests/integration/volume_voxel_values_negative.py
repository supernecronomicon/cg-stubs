import hou

def check(geometry: hou.Geometry, volume: hou.Volume) -> None:
    geometry.createVolume("two", 3, 4)
    geometry.createVolume(2, 3, 4, 7)
    volume.setAllVoxels(["bad"])
    volume.allVoxels(7)
    volume.voxelSize(7)
