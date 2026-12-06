from typing import assert_type
import pdg.utils.simple_mq as simple
import pdg.utils.mq as mq
from pdgutils import PDGNMessage, PDGNetMessageType, PDGNetLogLevel


def contracts(kind: PDGNetMessageType, level: PDGNetLogLevel) -> None:
    assert_type(simple.mqCreateMessage(kind, False, 0, ""), PDGNMessage)
    assert_type(simple.mqGetError(0), str)
    assert_type(simple.mqSetLogLevel(level), None)
    assert_type(simple.PDGNetMessageType.PDGN_MSG_NONE, PDGNetMessageType)
    assert_type(simple.PDGNetLogLevel.PDGN_LOG_NONE, PDGNetLogLevel)


def representations(left: mq.MQError, right: mq.MQInfo,
                    other: simple.MQError, info: simple.MQInfo) -> None:
    assert_type(left.__repr__(), str)
    assert_type(left.__str__(), str)
    assert_type(right.__str__(), str)
    assert_type(other.__repr__(), str)
    assert_type(other.__str__(), str)
    assert_type(info.__str__(), str)
