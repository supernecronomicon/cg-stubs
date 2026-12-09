from collections import UserDict
from types import MappingProxyType
from typing import TypeVar, assert_type
import hou
import hrecipes.rtypes

ConditionKey = TypeVar("ConditionKey", bound="hou.EnumValue[hou.parmCondType]")

class ConditionDictionary(dict[ConditionKey, str]):
    pass

assert_type(hou.ButtonParmTemplate('dictionary', 'Condition rules', conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.ButtonParmTemplate)
assert_type(hou.ButtonParmTemplate('dictionary_subclass', 'Condition rules', conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.ButtonParmTemplate)
assert_type(hou.ButtonParmTemplate('omitted_default', 'Condition rules'), hou.ButtonParmTemplate)
assert_type(hou.DataParmTemplate('dictionary', 'Condition rules', 1, conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.DataParmTemplate)
assert_type(hou.DataParmTemplate('dictionary_subclass', 'Condition rules', 1, conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.DataParmTemplate)
assert_type(hou.DataParmTemplate('omitted_default', 'Condition rules', 1), hou.DataParmTemplate)
assert_type(hou.FloatParmTemplate('dictionary', 'Condition rules', 1, conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.FloatParmTemplate)
assert_type(hou.FloatParmTemplate('dictionary_subclass', 'Condition rules', 1, conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.FloatParmTemplate)
assert_type(hou.FloatParmTemplate('omitted_default', 'Condition rules', 1), hou.FloatParmTemplate)
assert_type(hou.FolderParmTemplate('dictionary', 'Condition rules', conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.FolderParmTemplate)
assert_type(hou.FolderParmTemplate('dictionary_subclass', 'Condition rules', conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.FolderParmTemplate)
assert_type(hou.FolderParmTemplate('omitted_default', 'Condition rules'), hou.FolderParmTemplate)
assert_type(hou.IntParmTemplate('dictionary', 'Condition rules', 1, conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.IntParmTemplate)
assert_type(hou.IntParmTemplate('dictionary_subclass', 'Condition rules', 1, conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.IntParmTemplate)
assert_type(hou.IntParmTemplate('omitted_default', 'Condition rules', 1), hou.IntParmTemplate)
assert_type(hou.LabelParmTemplate('dictionary', 'Condition rules', conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.LabelParmTemplate)
assert_type(hou.LabelParmTemplate('dictionary_subclass', 'Condition rules', conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.LabelParmTemplate)
assert_type(hou.LabelParmTemplate('omitted_default', 'Condition rules'), hou.LabelParmTemplate)
assert_type(hou.MenuParmTemplate('dictionary', 'Condition rules', ('first',), conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.MenuParmTemplate)
assert_type(hou.MenuParmTemplate('dictionary_subclass', 'Condition rules', ('first',), conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.MenuParmTemplate)
assert_type(hou.MenuParmTemplate('omitted_default', 'Condition rules', ('first',)), hou.MenuParmTemplate)
assert_type(hou.RampParmTemplate('dictionary', 'Condition rules', hou.rampParmType.Color, conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.RampParmTemplate)
assert_type(hou.RampParmTemplate('dictionary_subclass', 'Condition rules', hou.rampParmType.Color, conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.RampParmTemplate)
assert_type(hou.RampParmTemplate('omitted_default', 'Condition rules', hou.rampParmType.Color), hou.RampParmTemplate)
assert_type(hou.SeparatorParmTemplate('dictionary', conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.SeparatorParmTemplate)
assert_type(hou.SeparatorParmTemplate('dictionary_subclass', conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.SeparatorParmTemplate)
assert_type(hou.SeparatorParmTemplate('omitted_default'), hou.SeparatorParmTemplate)
assert_type(hou.StringParmTemplate('dictionary', 'Condition rules', 1, conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.StringParmTemplate)
assert_type(hou.StringParmTemplate('dictionary_subclass', 'Condition rules', 1, conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.StringParmTemplate)
assert_type(hou.StringParmTemplate('omitted_default', 'Condition rules', 1), hou.StringParmTemplate)
assert_type(hou.ToggleParmTemplate('dictionary', 'Condition rules', conditionals={hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'}), hou.ToggleParmTemplate)
assert_type(hou.ToggleParmTemplate('dictionary_subclass', 'Condition rules', conditionals=ConditionDictionary({hou.parmCondType.DisableWhen: '{ enablefeature == 1 count > 10 }'})), hou.ToggleParmTemplate)
assert_type(hou.ToggleParmTemplate('omitted_default', 'Condition rules'), hou.ToggleParmTemplate)
