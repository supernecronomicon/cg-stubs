"""Reject incompatible dimensions and element kinds in four metadata results."""
import hou


def reject(layer: hou.ImageLayer) -> None:
    scale_wrong_length: tuple[float] = layer.pixelScale()
    position_wrong_length: tuple[float, float] = layer.cameraPosition()
    clipping_wrong_length: tuple[float] = layer.clippingRange()
    shutter_wrong_length: tuple[float] = layer.shutter()
    scale_wrong_elements: tuple[str, str] = layer.pixelScale()
    position_wrong_elements: tuple[str, str, str] = layer.cameraPosition()
    clipping_wrong_elements: tuple[str, str] = layer.clippingRange()
    shutter_wrong_elements: tuple[str, str] = layer.shutter()
