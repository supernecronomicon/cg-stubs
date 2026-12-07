from typing import assert_type
from pdg.utils.mq import PDGNetMQRelay as MQRelay
from pdg.utils.simple_mq import PDGNetMQRelay as SimpleRelay
from pdgutils import PDGNetMQRelay as CanonicalRelay
from pdg.job.callbackserver import CallbackServerAPI


def check(mq: MQRelay[CallbackServerAPI], simple: SimpleRelay[CallbackServerAPI],
          canonical: CanonicalRelay[CallbackServerAPI]) -> None:
    assert_type(mq, CanonicalRelay[CallbackServerAPI])
    assert_type(canonical, MQRelay[CallbackServerAPI])
    assert_type(simple, CanonicalRelay[CallbackServerAPI])
    assert_type(canonical, SimpleRelay[CallbackServerAPI])
