import pdg


def rejected(port: pdg.Port) -> None:
    port.expression("0")
    port.expression(None)
    port.hasExpression("0")
    port.hasExpression(None)
    port.hasTag(0)
    port.hasTag(None)
