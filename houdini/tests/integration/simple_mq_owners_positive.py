"""Static caller shapes only; no MQ method or constructor is executed."""
from typing import assert_type
from _pdgutils import PDGNPollingClient
from pdg.utils.simple_mq import MQError, MQInfo, MQUtility, SimpleMQSchedulerMixin


def check_owners(info: MQInfo, error: MQError, mixin: SimpleMQSchedulerMixin) -> None:
    assert_type(MQInfo(), MQInfo)
    assert_type(info.__str__(), str)
    assert_type(info.hasMQConnectTimeExpired(), bool)
    assert_type(info.isRunning(), bool)
    assert_type(info.resetState(), None)
    assert_type(info.startMQConnectTime(), None)
    assert_type(MQError(None, "message"), MQError)
    assert_type(error.__repr__(), str)
    assert_type(error.__str__(), str)
    assert_type(MQUtility.createLocalMQCommand("connection"), str)
    assert_type(MQUtility.isWindows(), bool)
    assert_type(MQUtility.killLocalMQ(1234), None)
    assert_type(MQUtility.setMQServerAddress(info, "localhost", 1, 2, 3), None)
    assert_type(MQUtility.startLocalMQ("static-only-command"), int)
    assert_type(MQUtility.stopMQRemotely(None, None, None), bool)
    assert_type(SimpleMQSchedulerMixin(), SimpleMQSchedulerMixin)
    assert_type(mixin.checkPollingClient(), bool)
    assert_type(mixin.getPollingClient(), PDGNPollingClient | None)
    assert_type(mixin.startPollingClient(), None)
    assert_type(mixin.stopPollingClient(), None)
