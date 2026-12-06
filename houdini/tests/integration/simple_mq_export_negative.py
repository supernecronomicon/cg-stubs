import pdg.utils.simple_mq as simple


def invalid() -> None:
    simple.mqCreateMessage("none", False, 0, "")
    simple.mqGetError("zero")
    simple.mqSetLogLevel("none")
    simple.PDGNetMessageType.Missing
    simple.PDGNetLogLevel.Missing
