from pdg.utils import mq
from pdg.types.houdini import hqueue


def unchecked() -> None:
    mq.mqGetError("bad")
    mq.mqCreateMessage("bad", True, 0, "owned")
    hqueue.mqSetLogLevel("bad")
