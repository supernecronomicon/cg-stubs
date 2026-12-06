import hou


def misuse_expression_globals() -> None:
    hou.expressionGlobals()['value'].not_an_expression_value_method()
