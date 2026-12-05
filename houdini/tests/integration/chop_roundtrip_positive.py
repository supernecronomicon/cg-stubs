from typing import assert_type
import hou
from hrecipes import rtypes


def use_connection_data(source: hou.ChopNode, sink: hou.ChopNode) -> None:
    inputs = sink.inputsAsData()
    outputs = source.outputsAsData()
    assert_type(inputs, rtypes.NetworkItemInputDataList)
    assert_type(outputs, rtypes.NetworkItemOutputDataList)
    for entry in inputs:
        if 'from' in entry:
            assert_type(entry['from'], str)
        if 'to_index' in entry:
            assert_type(entry['to_index'], int | str)
    for output in outputs:
        if 'to' in output:
            assert_type(output['to'], str)
        if 'from_index' in output:
            assert_type(output['from_index'], int | str)
    sink.setInputsFromData(inputs)
    source.setOutputsFromData(outputs)
