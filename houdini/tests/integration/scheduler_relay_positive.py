from typing import assert_type
from pdg.types.houdini.hqueue import HQueueScheduler
from pdg.types.schedulers.local import LocalScheduler
from pdg.job.callbackserver import CallbackServerAPI
from pdgutils.pdgnetmqrelay import PDGNetMQRelay

def check(a: HQueueScheduler, b: LocalScheduler) -> None:
    assert_type(a.mqrelay, PDGNetMQRelay[CallbackServerAPI] | None)
    assert_type(b.mqrelay, PDGNetMQRelay[CallbackServerAPI] | None)
