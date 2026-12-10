from typing import assert_type
import pdg
from pdg.node import PyNode

def check(context: pdg.GraphContext) -> None:
    assert_type(context.cookSet, list[pdg.Node | PyNode])
