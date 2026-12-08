import hou
def check(volume: hou.Volume) -> None:
    volume.setTransform(1)
    volume.transform(1)
    volume.vertex("bad")
