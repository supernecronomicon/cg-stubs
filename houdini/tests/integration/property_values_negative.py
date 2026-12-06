import pdg

def check(attribute: pdg.AttributePyObject) -> None:
    attribute.values.missing_member()
    text: str = attribute.values
    attribute.values + 1
    attribute.values[0]
