import pdg


def rejected(port: pdg.Port) -> None:
    port.evaluateBool(None, "bad")
    port.evaluateBool(object(), 0)
    port.evaluateFloat(None, "bad")
    port.evaluateFloat(object(), 0)
    port.evaluateInt(None, "bad")
    port.evaluateInt(object(), 0)
    port.evaluateRawString(None, "bad")
    port.evaluateRawString(object(), 0)
    port.evaluateString(None, "bad")
    port.evaluateString(object(), 0)
