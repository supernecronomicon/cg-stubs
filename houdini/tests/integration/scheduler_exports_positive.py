import _pdgutils
import pdg.types.houdini.hqueue as hqueue
import pdg.types.schedulers.local as local
import pdg.types.schedulers.tbdeadline as deadline
from typing import assert_type

def contracts(message_type: _pdgutils.PDGNetMessageType) -> None:
    assert_type(hqueue.mqGetError(0), str)
    assert_type(local.mqGetError(0), str)
    assert_type(deadline.mqGetError(0), str)
    assert_type(deadline.mqCreateMessage(message_type, False, 0, ''), _pdgutils.PDGNMessage)
