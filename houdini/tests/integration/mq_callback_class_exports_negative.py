from typing import assert_type
import pdg
import pdg.utils.mq as mq
import pdg.utils.simple_mq as simple
import pdg.job.callbackserver as callbacks
import pdg.job.eventdispatch as events


def invalid(v0: mq.CookError,
              v1: mq.Dictionary,
              v2: mq.ServiceManager,
              v3: mq.serviceState,
              v4: simple.CookError,
              v5: simple.ServiceManager,
              v6: simple.serviceState,
              v7: callbacks.CookError,
              v8: events.CookError,
              v9: events.TypeRegistry) -> None:
    v0 = 0
    v1 = 0
    v2 = 0
    v3 = 0
    v4 = 0
    v5 = 0
    v6 = 0
    v7 = 0
    v8 = 0
    v9 = 0
