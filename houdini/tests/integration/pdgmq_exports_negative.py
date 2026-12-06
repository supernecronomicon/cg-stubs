import pdgjob.pdgmq as events
import pdg.job.callbackserver as callbacks
import pdg.job.eventdispatch as dispatch
import pdg.job.mqrelay as relay

callbacks.dumpEvent
dispatch.dumpEvent
relay.dumpEvent


def wrong_callbacks(value: callbacks.SuccessEvent) -> events.FailedEvent:
    return value


def wrong_dispatch(value: dispatch.SuccessEvent) -> events.FailedEvent:
    return value


def wrong_relay(value: relay.SuccessEvent) -> events.FailedEvent:
    return value
