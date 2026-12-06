from typing import assert_type
import pdg


def checked_evaluation_results() -> None:
    typed: dict[str, int] = {'value': 7}
    arbitrary: dict[str, object] = {'value': object(), 'none': None}
    pdg.EvaluationContext.setDict(typed)
    pdg.EvaluationContext.setDict(arbitrary)
    values = pdg.EvaluationContext.localDict()
    assert_type(values, dict[str, object] | None)
    if values is not None:
        value = values['value']
        assert_type(value, object)
        if isinstance(value, int):
            assert_type(value + 1, int)
    result = pdg.EvaluationContext.evaluateCode('7', False)
    assert_type(result, object)
    if isinstance(result, int):
        assert_type(result + 1, int)
