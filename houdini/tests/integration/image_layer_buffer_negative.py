import hou

def misuse(layer: hou.ImageLayer, raw: bytes) -> None:
    layer.setAllBufferElements(1)
    layer.setAllBufferElements(raw, 4)
    layer.setAllBufferElements(raw, 4, hou.imageLayerStorageType.Float32, 1)
    layer.setAllBufferElements(raw, "Float32", 1)
    layer.setAllBufferElements(raw, hou.imageLayerStorageType.Float32, "1")
    layer.setAllBufferElements(values=raw)
