import pdg
from typing import assert_type


def delayed(context: pdg.GraphContext, command: pdg.AddNodeResult) -> None:
    context.openChunk(True, "typing_delayed_node")
    assert_type(context.addNode("pythonprocessor", "typing_owned_node"), pdg.Node | pdg.node.PyNode | pdg.AddNodeResult)
    context.commitChunk()
    assert_type(command.result, pdg.Node | pdg.node.PyNode)
