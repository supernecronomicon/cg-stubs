"""Annotation exclusions only; no native rejection claim."""
import hou

def check(pane: hou.PaneTab, construction: hou.ConstructionPlane, reference: hou.ReferencePlane) -> None:
    wrong_pane_width: tuple[int, int, int] = pane.size()
    wrong_pane_element: tuple[str, str] = pane.size()
    wrong_construction_width: tuple[float, float, float] = construction.cellSize()
    wrong_construction_element: tuple[str, str] = construction.cellSize()
    wrong_reference_width: tuple[float, float, float] = reference.cellSize()
    wrong_reference_element: tuple[str, str] = reference.cellSize()
