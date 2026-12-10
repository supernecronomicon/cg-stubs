from typing import assert_type
import hou
from hrecipes import rtypes

def check(parameter: hou.Parm, parameter_tuple: hou.ParmTuple) -> None:
    assert_type(parameter.templateAsData(), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter.templateAsData(parmtemplate_order=False), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter.templateAsData(parmtemplate_order=True), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter_tuple.templateAsData(), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter_tuple.templateAsData(parmtemplate_order=False), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter_tuple.templateAsData(parmtemplate_order=True), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter.templateChildrenAsData(), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter.templateChildrenAsData(parmtemplate_order=False), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter.templateChildrenAsData(parmtemplate_order=True), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter_tuple.templateChildrenAsData(), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter_tuple.templateChildrenAsData(parmtemplate_order=False), rtypes.ParmTemplateDataDict | None)
    assert_type(parameter_tuple.templateChildrenAsData(parmtemplate_order=True), rtypes.ParmTemplateDataDict | None)
