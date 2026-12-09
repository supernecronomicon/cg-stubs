import hou


def exercise(group: hou.AgentTransformGroup) -> None:
    wrong_name: int = group.name()
    wrong_indices: tuple[str, ...] = group.transformIndices()
    wrong_weights: tuple[int, ...] = group.weights()
    wrong_channels: tuple[str, ...] = group.channelIndices()
