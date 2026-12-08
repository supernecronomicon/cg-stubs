import hou


def check(layer: hou.ImageLayer) -> None:
    wrong_length_0: tuple[float, float, float] = layer.imageToPixelScale()
    wrong_element_0: tuple[str, str] = layer.imageToPixelScale()
    wrong_length_1: tuple[float, float, float] = layer.imageToPixelTranslate()
    wrong_element_1: tuple[str, str] = layer.imageToPixelTranslate()
    wrong_length_2: tuple[float, float, float] = layer.imageToBufferScale()
    wrong_element_2: tuple[str, str] = layer.imageToBufferScale()
    wrong_length_3: tuple[float, float, float] = layer.imageToBufferTranslate()
    wrong_element_3: tuple[str, str] = layer.imageToBufferTranslate()
    wrong_length_4: tuple[float, float, float] = layer.bufferToPixelScale()
    wrong_element_4: tuple[str, str] = layer.bufferToPixelScale()
    wrong_length_5: tuple[float, float, float] = layer.bufferToPixelTranslate()
    wrong_element_5: tuple[str, str] = layer.bufferToPixelTranslate()
    wrong_length_6: tuple[float, float, float] = layer.textureToBufferScale()
    wrong_element_6: tuple[str, str] = layer.textureToBufferScale()
