from typing import Any, assert_type
import hou

# SDK Path provider remains unresolved: only the outer list contract is checked.
def check(state: hou.LopExpansionState) -> None:
    assert_type(state.expandedPinnedPaths(), list[Any])
    assert_type(state.expandedPaths(), list[Any])
    assert_type(state.expansionLockedPrimitives(), list[Any])
    assert_type(state.expansionLockedExpandedPrimitives(), list[Any])
