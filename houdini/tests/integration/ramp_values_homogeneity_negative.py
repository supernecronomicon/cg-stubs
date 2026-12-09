"""An arbitrary ramp does not promise either scalar-only or color-only values."""
import hou

def exercise(ramp: hou.Ramp) -> None:
    scalar: tuple[float, ...] = ramp.values()
    color: tuple[tuple[float, float, float], ...] = ramp.values()
