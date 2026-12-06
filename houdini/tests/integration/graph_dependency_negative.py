import pdg


def unchecked(context: pdg.GraphContext) -> None:
    context.addDependency(23, "owned", "key")
    context.addDependency("File", "owned", "key").key.bit_length()
    nodes: list[pdg.Node] = context.addDependency("File", "owned", "key").nodes
