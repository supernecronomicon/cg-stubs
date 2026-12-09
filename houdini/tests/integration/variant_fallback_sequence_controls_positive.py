from typing import Sequence, assert_type
import hou

def check(mask: hou.LopViewportLoadMasks, values: list[str], typed: dict[str, Sequence[str]], inferred: dict[str, list[str]], tuples: dict[str, tuple[str, ...]]) -> None:
    assert_type(mask.setVariantSelectionFallbacks({'model': values}), None)
    assert_type(mask.setVariantSelectionFallbacks({'model': tuple(values)}), None)
    assert_type(mask.setVariantSelectionFallbacks(typed), None)
    assert_type(mask.setVariantSelectionFallbacks(inferred), None)
    assert_type(mask.setVariantSelectionFallbacks(tuples), None)
