import hou

def rejected(volume: hou.Volume) -> None:
    volume.indexToPos("wrong")
    volume.sample("wrong")
    volume.gradient("wrong")
