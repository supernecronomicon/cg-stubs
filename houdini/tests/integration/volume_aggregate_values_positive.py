from typing import assert_type
import hou

def check(volume: hou.Volume) -> None:
    assert_type(volume.computeMin(), int | float)
    assert_type(volume.computeMin(channel=0), int | float)
    assert_type(volume.computeMax(), int | float)
    assert_type(volume.computeMax(channel=0), int | float)
    assert_type(volume.computeAverage(), float)
    assert_type(volume.computeAverage(channel=0), float)
    assert_type(volume.volumeMin(), int | float)
    assert_type(volume.volumeMin(channel=0), int | float)
    assert_type(volume.volumeMax(), int | float)
    assert_type(volume.volumeMax(channel=0), int | float)
    assert_type(volume.volumeAverage(), float)
    assert_type(volume.volumeAverage(channel=0), float)
