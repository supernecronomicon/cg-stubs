from typing import assert_type
import _pdgutils
from pdg.utils.mq import MQSchedulerMixin
from pdg.utils.simple_mq import SimpleMQSchedulerMixin

def check(a: MQSchedulerMixin, b: SimpleMQSchedulerMixin) -> None:
    assert_type(a.getPollingClient(), _pdgutils.PDGNPollingClient | None)
    assert_type(b.getPollingClient(), _pdgutils.PDGNPollingClient | None)
