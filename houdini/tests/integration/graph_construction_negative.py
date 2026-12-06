import pdg


def unchecked(context: pdg.GraphContext) -> None:
    node: pdg.Node = context.addNode("owned_type", "owned", {"answer": 23}, named=object())
    scheduler: pdg.SchedulerBase = context.addScheduler("owned_scheduler", "owned", object(), named={"answer": 23})
