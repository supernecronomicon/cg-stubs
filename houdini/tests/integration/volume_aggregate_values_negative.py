import hou

def check(volume: hou.Volume) -> None:
    volume.computeMin(channel="wrong")
    volume.computeMax(channel="wrong")
    volume.computeAverage(channel="wrong")
    volume.volumeMin(channel="wrong")
    volume.volumeMax(channel="wrong")
    volume.volumeAverage(channel="wrong")
