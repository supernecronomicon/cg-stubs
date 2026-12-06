from typing import assert_type
import pdg
from pdg.node import PyNode


def checked(context: pdg.GraphContext, opaque: object) -> None:
    file_dependency = context.addDependency("File", "owned", "key")
    assert_type(file_dependency, pdg.Dependency)
    assert_type(file_dependency.key, str)
    custom_dependency = context.addDependency("owned_custom", "owned", "key", opaque, named={"answer": 23})
    assert_type(custom_dependency, pdg.Dependency)
    assert_type(file_dependency.nodes, list[pdg.Node | PyNode])
    for attached in file_dependency.nodes:
        if isinstance(attached, pdg.Node):
            assert_type(attached, pdg.Node)
        else:
            assert_type(attached, PyNode)
