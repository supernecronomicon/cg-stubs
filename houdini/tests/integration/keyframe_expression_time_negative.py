import hou

def bad(k: hou.BaseKeyframe, s: hou.StringKeyframe) -> None:
    k.setExpression(1, hou.exprLanguage.Python)
    k.expression(1)
    k.isExpressionSet(1)
    k.expressionLanguage(1)
    k.isExpressionLanguageSet(1)
    k.setTime("bad")
    k.isTimeSet(1)
    k.time(1)
    k.setFrame("bad")
    k.frame(1)
    s.evaluatedType(1)
