from typing import assert_type
import _pdgutils
from pdg.utils import mq
from pdg.types.houdini import hqueue


def checked(kind: _pdgutils.PDGNetMessageType, level: _pdgutils.PDGNetLogLevel) -> None:
    assert_type(mq.mqGetError(0), str)
    assert_type(mq.mqCreateMessage(kind, True, 0, "owned"), _pdgutils.PDGNMessage)
    assert_type(hqueue.mqSetLogLevel(level), None)
