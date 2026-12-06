import pdg


class CustomValue:
    pass


def checked() -> None:
    integers: dict[str, int] = {"count": 7}
    strings: dict[str, str] = {"label": "checked"}
    arbitrary: dict[str, object] = {"value": object(), "none": None}
    mixed: dict[str, int | str | None] = {"count": 7, "label": "checked", "none": None}
    custom: dict[str, CustomValue] = {"value": CustomValue()}
    pdg.EvaluationContext.setDict(integers)
    pdg.EvaluationContext.setDict(strings)
    pdg.EvaluationContext.setDict(arbitrary)
    pdg.EvaluationContext.setDict(mixed)
    pdg.EvaluationContext.setDict(custom)
