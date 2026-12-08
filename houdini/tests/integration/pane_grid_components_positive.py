"""Checker-only pane and grid pairs; never execute against the SDK."""
from typing import assert_type
import hou

def check(pane: hou.PaneTab, construction: hou.ConstructionPlane, reference: hou.ReferencePlane) -> None:
    assert_type(pane.size(), tuple[int, int])
    assert_type(construction.cellSize(), tuple[float, float])
    assert_type(reference.cellSize(), tuple[float, float])
    broad_pane: tuple[int, ...] = pane.size()
    broad_construction: tuple[float, ...] = construction.cellSize()
    broad_reference: tuple[float, ...] = reference.cellSize()
