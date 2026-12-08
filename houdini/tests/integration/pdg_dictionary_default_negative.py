import pdg

class Fallback:
    pass

def reject(values: pdg.Dictionary, fallback: Fallback) -> None:
    values.get(1, fallback)
    values.pop(1, fallback)
    only_fallback: Fallback = values.get("answer", fallback)
    only_none: None = values.pop("answer", fallback)
    omitted_fallback: Fallback = values.get("answer")
