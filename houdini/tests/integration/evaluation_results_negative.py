import pdg


def misuse_evaluation_results() -> None:
    pdg.EvaluationContext.evaluateCode('7', False).not_an_evaluation_value_method()
    values = pdg.EvaluationContext.localDict()
    if values is not None:
        values['value'].not_an_evaluation_value_method()
