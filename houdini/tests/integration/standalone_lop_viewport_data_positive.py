"""Static return contracts for27 standalone viewport-data owners; never executed."""
from typing import assert_type
import hou

def masks(value: hou.LopViewportLoadMasks) -> None:
    assert_type(value.setPopulateAll(False), None)
    assert_type(value.populateAll(), bool)
    assert_type(value.populatePaths(), tuple[str, ...])
    assert_type(value.isPathPopulated('/typing/A', True), bool)
    assert_type(value.setPopulatePaths(['/typing/A']), None)
    assert_type(value.addPopulatePath('/typing/B'), None)
    assert_type(value.removePopulatePath('/typing/A', True), None)
    assert_type(value.muteLayers(), tuple[str, ...])
    assert_type(value.isLayerMuted('typing_a.usd'), bool)
    assert_type(value.setMuteLayers(('typing_a.usd',)), None)
    assert_type(value.addMuteLayer('typing_b.usd'), None)
    assert_type(value.removeMuteLayer('typing_a.usd'), None)
    assert_type(value.setLoadAll(False), None)
    assert_type(value.loadAll(), bool)
    assert_type(value.loadPaths(), tuple[str, ...])
    assert_type(value.isPathLoaded('/typing/L', True), bool)
    assert_type(value.isAnyChildPathLoaded('/typing/L'), bool)
    assert_type(value.setLoadPaths(['/typing/L']), None)
    assert_type(value.addLoadPath('/typing/M'), None)
    assert_type(value.removeLoadPath('/typing/L', True), None)
    assert_type(value.variantSelectionFallbacks(), dict[str, tuple[str, ...]])
    assert_type(value.dumps(), str)
    assert_type(value.loads(value.dumps()), bool)

def binary(expansion: hou.LopExpansionState, overrides: hou.LopViewportOverrides) -> None:
    assert_type(expansion.dumps(), bytes)
    assert_type(expansion.loads(expansion.dumps()), None)
    assert_type(overrides.dumps(), bytes)
    assert_type(overrides.loads(overrides.dumps()), None)
