"""Static refusal controls only; no native wrong-type claims."""
import hou

def masks(value: hou.LopViewportLoadMasks) -> None:
    value.setPopulateAll('bad')
    value.isPathPopulated(1)
    value.setPopulatePaths([1])
    value.addPopulatePath(1)
    value.removePopulatePath(1)
    value.isLayerMuted(1)
    value.setMuteLayers([1])
    value.addMuteLayer(1)
    value.removeMuteLayer(1)
    value.setLoadAll('bad')
    value.isPathLoaded(1)
    value.isAnyChildPathLoaded(1)
    value.setLoadPaths([1])
    value.addLoadPath(1)
    value.removeLoadPath(1)
    value.loads(b'bad')

def binary(expansion: hou.LopExpansionState, overrides: hou.LopViewportOverrides) -> None:
    expansion.loads('bad')
    overrides.loads('bad')
