import hou


def reject_noniterable_data(source: hou.ChopNode, sink: hou.ChopNode) -> None:
    sink.setInputsFromData(object())
    source.setOutputsFromData(object())
