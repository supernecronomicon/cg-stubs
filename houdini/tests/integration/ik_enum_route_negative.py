import hou


def invalid() -> None:
    hou.ik.targetType.Missing
    hou.ik.Target(target_type="Position")
    hou.ik.targetType()
