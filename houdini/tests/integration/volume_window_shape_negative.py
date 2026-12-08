import hou
def check(volume: hou.Volume) -> None:
    volume.dataWindowSize(1)
    volume.isHeightField(1)
    volume.isSDF(1)
    volume.taperX(1)
    volume.taperY(1)
    volume.visualization(1)
