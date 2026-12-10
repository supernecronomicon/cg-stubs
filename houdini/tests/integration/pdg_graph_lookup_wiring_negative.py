import pdg


def rejected(graph: pdg.Graph, context: pdg.GraphContext, node: pdg.Node) -> None:
    graph.node(0)
    graph.nodePort(0, 0)
    graph.nodes(0)
    node.input(None)
    node.output(None)
    node.parameter(0)
    context.connect(0, 0)
    context.disconnect(0, 0)
    node.connect(None, node, "input")
    node.disconnect(None, node, "input")
