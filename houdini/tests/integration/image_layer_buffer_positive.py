from array import array
from typing import assert_type
import hou

def callers(layer: hou.ImageLayer) -> None:
    values = array("f", [1.25])
    raw = values.tobytes()
    text = raw.decode("utf-8", "surrogateescape")
    view = memoryview(values)
    assert_type(layer.setAllBufferElements(raw), None)
    assert_type(layer.setAllBufferElements(values), None)
    assert_type(layer.setAllBufferElements(view), None)
    assert_type(layer.setAllBufferElements(text), None)
    assert_type(layer.setAllBufferElements(raw, hou.imageLayerStorageType.Float32, 1), None)
    assert_type(layer.setAllBufferElements(values, hou.imageLayerStorageType.Float32, 1), None)
    assert_type(layer.setAllBufferElements(view, hou.imageLayerStorageType.Float32, 1), None)
    assert_type(layer.setAllBufferElements(text, hou.imageLayerStorageType.Float32, 1), None)
    view.release()
