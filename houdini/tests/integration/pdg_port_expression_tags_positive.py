import hou
import pdg
import hrecipes.rtypes
from typing import assert_type


def metadata(port: pdg.Port) -> None:
    assert_type(port.expression(0), str)
    assert_type(port.hasExpression(0), bool)
    assert_type(port.hasTag("typing_owned"), bool)
