import hou
import pdg
import hrecipes.rtypes
from typing import assert_type


def retained(port: pdg.Port, item: pdg.WorkItem) -> None:
    assert_type(port.evaluateBool(), bool | tuple[bool, ...])
    assert_type(port.evaluateBool(None), bool | tuple[bool, ...])
    assert_type(port.evaluateBool(item), bool | tuple[bool, ...])
    assert_type(port.evaluateBool(0), int)
    assert_type(port.evaluateBool(item, 0), bool)
    assert_type(port.evaluateFloat(), float | tuple[float, ...])
    assert_type(port.evaluateFloat(None), float | tuple[float, ...])
    assert_type(port.evaluateFloat(0), float)
    assert_type(port.evaluateFloat(item, 0), float)
    assert_type(port.evaluateInt(), int | tuple[int, ...])
    assert_type(port.evaluateInt(None), int | tuple[int, ...])
    assert_type(port.evaluateInt(0), int)
    assert_type(port.evaluateInt(item, 0), int)
    assert_type(port.evaluateRawString(), str | tuple[str, ...])
    assert_type(port.evaluateRawString(None), str | tuple[str, ...])
    assert_type(port.evaluateRawString(0), str)
    assert_type(port.evaluateRawString(item, 0), str)
    assert_type(port.evaluateString(), str | tuple[str, ...])
    assert_type(port.evaluateString(None), str | tuple[str, ...])
    assert_type(port.evaluateString(0), str)
    assert_type(port.evaluateString(item, 0), str)


def indexed_without_item(port: pdg.Port) -> None:
    assert_type(port.evaluateBool(None, 0), bool)
    assert_type(port.evaluateFloat(None, 0), float)
    assert_type(port.evaluateInt(None, 0), int)
    assert_type(port.evaluateRawString(None, 0), str)
    assert_type(port.evaluateString(None, 0), str)
