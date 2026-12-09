from typing import Iterable
import hou

def check(mask: hou.LopViewportLoadMasks, old: dict[str, Iterable[str]]) -> None:
    mask.setVariantSelectionFallbacks({'model': [1]})
    mask.setVariantSelectionFallbacks(1)
    mask.setVariantSelectionFallbacks({'model': (v for v in ('oak', 'pine'))})
    mask.setVariantSelectionFallbacks(old)
