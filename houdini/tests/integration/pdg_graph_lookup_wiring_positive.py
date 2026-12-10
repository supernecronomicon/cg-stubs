import hou
import pdg
import hrecipes.rtypes
from typing import assert_type
from pdg.node import PyNode


def lookups(graph: pdg.Graph, context: pdg.GraphContext, node: pdg.Node, other: pdg.Node, source_name: str, target_name: str, input_name: str, output_name: str) -> None:
    assert_type(graph.node(source_name), pdg.Node | PyNode | None)
    assert_type(graph.nodePort(source_name, "typing_owned_integer"), pdg.Port | None)
    assert_type(graph.nodePort(source_name + ".typing_owned_integer"), pdg.Port | None)
    assert_type(graph.nodes(), list[pdg.Node | PyNode])
    assert_type(node.input(0), pdg.Port | None)
    assert_type(node.input(input_name), pdg.Port | None)
    assert_type(node.output(0), pdg.Port | None)
    assert_type(node.output(output_name), pdg.Port | None)
    assert_type(node.parameter("typing_owned_integer"), pdg.Port | None)
    assert_type(context.connect(source_name, output_name, target_name, input_name), tuple[pdg.Port, pdg.Port])
    assert_type(context.connect(source_name + "." + output_name, target_name + "." + input_name), tuple[pdg.Port, pdg.Port])
    assert_type(context.disconnect(source_name, output_name, target_name, input_name), bool)
    assert_type(context.disconnect(source_name + "." + output_name, target_name + "." + input_name), bool)
    assert_type(node.connect(output_name, other, input_name), tuple[pdg.Port, pdg.Port])
    assert_type(node.disconnect(output_name, other, input_name), bool)
