from typing import assert_type
import pdg
from pdg.node import PyNode
from pdg.scheduler import PyScheduler


def checked(context: pdg.GraphContext) -> None:
    node = context.addNode("owned_type", "owned", {"answer": 23}, named=object())
    assert_type(node, pdg.Node | PyNode | pdg.AddNodeResult)
    if isinstance(node, pdg.AddNodeResult):
        if not node.done:
            return
        assert_type(node.result, pdg.Node | PyNode)
        node = node.result
    assert_type(node, pdg.Node | PyNode)
    if isinstance(node, pdg.Node):
        assert_type(node.name, str)
    else:
        assert_type(node, PyNode)
    scheduler = context.addScheduler("owned_scheduler", "owned", object(), named={"answer": 23})
    assert_type(scheduler, pdg.SchedulerBase | PyScheduler)
    if isinstance(scheduler, pdg.SchedulerBase):
        assert_type(scheduler.name, str)
    else:
        assert_type(scheduler, PyScheduler)
