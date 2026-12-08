from typing import assert_type
import hou

def check(volume: hou.Volume) -> None:
    assert_type(volume.computeMin(), float)
    assert_type(volume.computeMin(channel=0), float)
    assert_type(volume.computeMax(), float)
    assert_type(volume.computeMax(channel=0), float)
    assert_type(volume.computeAverage(), float)
    assert_type(volume.computeAverage(channel=0), float)
    assert_type(volume.volumeMin(), float)
    assert_type(volume.volumeMin(channel=0), float)
    assert_type(volume.volumeMax(), float)
    assert_type(volume.volumeMax(channel=0), float)
    assert_type(volume.volumeAverage(), float)
    assert_type(volume.volumeAverage(channel=0), float)
