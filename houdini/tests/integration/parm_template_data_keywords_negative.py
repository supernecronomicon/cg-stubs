import hou

def check(parameter: hou.Parm, parameter_tuple: hou.ParmTuple) -> None:
    parameter.templateAsData(True, True)
    parameter_tuple.templateAsData(True, True)
    parameter.templateChildrenAsData(True)
    parameter_tuple.templateChildrenAsData(True)
