from typing import assert_type
import hou
from hrecipes import rtypes

def check(node: hou.OpNode) -> None:
    assert_type(node.parmTemplatesAsData('typing_template_keywords'), rtypes.ParmTemplateDataDict | None)
    assert_type(node.parmTemplatesAsData('typing_template_keywords', parmtemplate_order=False), rtypes.ParmTemplateDataDict | None)
    assert_type(node.parmTemplatesAsData('typing_template_keywords', parmtemplate_order=True), rtypes.ParmTemplateDataDict | None)
    assert_type(node.parmTemplateChildrenAsData('typing_template_keywords'), rtypes.ParmTemplateDataDict | None)
    assert_type(node.parmTemplateChildrenAsData('typing_template_keywords', parmtemplate_order=False), rtypes.ParmTemplateDataDict | None)
    assert_type(node.parmTemplateChildrenAsData('typing_template_keywords', parmtemplate_order=True), rtypes.ParmTemplateDataDict | None)
