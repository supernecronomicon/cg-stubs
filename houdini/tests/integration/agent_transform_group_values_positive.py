from typing import assert_type
import hou


def exercise(group: hou.AgentTransformGroup) -> None:
    assert_type(group.name(), str)
    assert_type(group.transformIndices(), tuple[int, ...])
    assert_type(group.weights(), tuple[float, ...])
    assert_type(group.channelIndices(), tuple[int, ...])
