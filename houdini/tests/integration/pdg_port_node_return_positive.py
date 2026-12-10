import pdg
from typing import assert_type


def owning_node(port: pdg.Port) -> None:
    assert_type(port.node, pdg.Node | pdg.node.PyNode)
