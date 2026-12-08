import hou

def rejected(volume: hou.Volume) -> None:
    volume.hasWindow(0)
    volume.clearWindow(0)
    volume.dataWindowOffset(0)
    volume.displayWindowOffset(0)
    volume.displayWindowSize(0)
    volume.windowVoxelScale(0)
    volume.setDataWindowOffset("wrong")
    volume.setDisplayWindowOffset("wrong")
    volume.setDisplayWindowSize("wrong")
    volume.setWindowVoxelScale("wrong")
