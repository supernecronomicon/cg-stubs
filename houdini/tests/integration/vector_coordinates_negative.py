import hou


def unchecked(vector: hou.Vector3) -> None:
    vector + "not numeric"
    vector[0] = "not numeric"
