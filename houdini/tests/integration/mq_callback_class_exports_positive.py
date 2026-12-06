from typing import assert_type
import pdg
import pdg.utils.mq as mq
import pdg.utils.simple_mq as simple
import pdg.job.callbackserver as callbacks
import pdg.job.eventdispatch as events


def contracts(v0: mq.CookError,
              v1: mq.Dictionary,
              v2: mq.ServiceManager,
              v3: mq.serviceState,
              v4: simple.CookError,
              v5: simple.ServiceManager,
              v6: simple.serviceState,
              v7: callbacks.CookError,
              v8: events.CookError,
              v9: events.TypeRegistry) -> None:
    assert_type(v0, pdg.CookError)
    assert_type(v1, pdg.Dictionary)
    assert_type(v2, pdg.ServiceManager)
    assert_type(v3, pdg.serviceState)
    assert_type(v4, pdg.CookError)
    assert_type(v5, pdg.ServiceManager)
    assert_type(v6, pdg.serviceState)
    assert_type(v7, pdg.CookError)
    assert_type(v8, pdg.CookError)
    assert_type(v9, pdg.TypeRegistry)
