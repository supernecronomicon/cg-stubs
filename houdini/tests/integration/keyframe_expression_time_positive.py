from typing import assert_type
import hou

def check(k: hou.BaseKeyframe, s: hou.StringKeyframe) -> None:
    assert_type(k.setExpression('1.25', hou.exprLanguage.Python), None)
    assert_type(k.expression(), str)
    assert_type(k.isExpressionSet(), bool)
    assert_type(k.expressionLanguage(), hou.EnumValue[hou.exprLanguage])
    assert_type(k.isExpressionLanguageSet(), bool)
    assert_type(k.setTime(0.5), None)
    assert_type(k.isTimeSet(), bool)
    assert_type(k.time(), float)
    assert_type(k.setFrame(0.5), None)
    assert_type(k.frame(), float)
    assert_type(s.evaluatedType(), hou.EnumValue[hou.parmData])
