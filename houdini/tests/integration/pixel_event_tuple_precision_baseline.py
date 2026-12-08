from typing import assert_type
import hou

def check(layer: hou.ImageLayer, event: hou.PerfMonEvent) -> None:
    assert_type(layer.bufferIndexV4(0, 0), tuple[float, float, float, float])
    assert_type(event.stop(), tuple[float, float])
    pixel: tuple[float, ...] = layer.bufferIndexV4(0, 0)
    statistics: tuple[float, ...] = event.stop()
