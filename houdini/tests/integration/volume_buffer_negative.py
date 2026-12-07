"""Installed misuse callers; never executed."""
import hou

def exercise(volume: hou.Volume) -> None:
    volume.setAllVoxelsFromString([1.25])
    volume.setAllVoxelsFromString(1)
    volume.setVoxelSliceFromString([1.25], "xy", 0)
    volume.setVoxelSliceFromString(1, "xy", 0)
    volume.setVoxelSliceFromString(b"", 1, 0)
    volume.setVoxelSliceFromString(b"", "xy", "0")
