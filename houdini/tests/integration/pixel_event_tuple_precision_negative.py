import hou

def check(layer: hou.ImageLayer, event: hou.PerfMonEvent) -> None:
    pixel_short: tuple[float, float, float] = layer.bufferIndexV4(0, 0)
    pixel_text: tuple[str, str, str, str] = layer.bufferIndexV4(0, 0)
    event_long: tuple[float, float, float] = event.stop()
    event_text: tuple[str, str] = event.stop()
