import hou

def check(state: hou.LopExpansionState) -> None:
    value0: tuple[object, ...] = state.expandedPinnedPaths()
    value1: tuple[object, ...] = state.expandedPaths()
    value2: tuple[object, ...] = state.expansionLockedPrimitives()
    value3: tuple[object, ...] = state.expansionLockedExpandedPrimitives()
