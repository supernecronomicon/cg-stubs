import pdg
from typing import assert_type


def owning_nodes(item: pdg.WorkItem, event: pdg.Event) -> None:
    assert_type(item.node, pdg.Node | pdg.node.PyNode)
    assert_type(event.node, pdg.Node | pdg.node.PyNode | None)
