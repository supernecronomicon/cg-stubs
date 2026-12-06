import pdg


def invalid() -> None:
    wrong_keys: dict[int, str] = {1: "checked"}
    pdg.EvaluationContext.setDict(wrong_keys)
    pdg.EvaluationContext.setDict(["checked"])
