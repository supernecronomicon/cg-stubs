from typing import assert_type

import hou


def check(layer: hou.ImageLayer) -> None:
    assert_type(layer.imageToPixelScale(), tuple[float, float])
    assert_type(layer.imageToPixelTranslate(), tuple[float, float])
    assert_type(layer.imageToBufferScale(), tuple[float, float])
    assert_type(layer.imageToBufferTranslate(), tuple[float, float])
    assert_type(layer.bufferToPixelScale(), tuple[float, float])
    assert_type(layer.bufferToPixelTranslate(), tuple[float, float])
    assert_type(layer.textureToBufferScale(), tuple[float, float])

    compatible_0: tuple[float, ...] = layer.imageToPixelScale()
    compatible_1: tuple[float, ...] = layer.imageToPixelTranslate()
    compatible_2: tuple[float, ...] = layer.imageToBufferScale()
    compatible_3: tuple[float, ...] = layer.imageToBufferTranslate()
    compatible_4: tuple[float, ...] = layer.bufferToPixelScale()
    compatible_5: tuple[float, ...] = layer.bufferToPixelTranslate()
    compatible_6: tuple[float, ...] = layer.textureToBufferScale()
