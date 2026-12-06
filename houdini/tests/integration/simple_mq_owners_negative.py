from pdg.utils.simple_mq import MQError, MQInfo, MQUtility, SimpleMQSchedulerMixin


def check_owners(info: MQInfo, error: MQError, mixin: SimpleMQSchedulerMixin) -> None:
    MQInfo(1)
    info.__str__(1)
    info.hasMQConnectTimeExpired(1)
    info.isRunning(1)
    info.resetState(1)
    info.startMQConnectTime(1)
    MQError("not an error code", "message")
    error.__repr__(1)
    error.__str__(1)
    MQUtility.createLocalMQCommand(1)
    MQUtility.isWindows(1)
    MQUtility.killLocalMQ("not a pid")
    MQUtility.setMQServerAddress("not MQInfo", "localhost", 1, 2, 3)
    MQUtility.startLocalMQ(1)
    MQUtility.stopMQRemotely(1, None, None)
    SimpleMQSchedulerMixin(1)
    mixin.checkPollingClient(1)
    mixin.getPollingClient(1)
    mixin.startPollingClient(1)
    mixin.stopPollingClient(1)
