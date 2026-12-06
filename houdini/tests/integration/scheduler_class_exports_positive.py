from typing import assert_type
import pdg
import pdgutils
import pdg.types.houdini.hqueue as hqueue
import pdg.types.schedulers.local as local
import pdg.types.schedulers.tbdeadline as deadline


def contracts(v0: hqueue.CookError,
              v1: hqueue.ServiceError,
              v2: hqueue.attribFlag,
              v3: hqueue.scheduleResult,
              v4: hqueue.serviceState,
              v5: hqueue.tickResult,
              v6: local.Scheduler,
              v7: local.ServiceError,
              v8: local.scheduleResult,
              v9: local.tickResult,
              v10: deadline.CookError,
              v11: deadline.PDGNetMessageType,
              v12: deadline.ServiceError,
              v13: deadline.attribFlag,
              v14: deadline.scheduleResult,
              v15: deadline.serviceState,
              v16: deadline.tickResult) -> None:
    assert_type(v0, pdg.CookError)
    assert_type(v1, pdg.ServiceError)
    assert_type(v2, pdg.attribFlag)
    assert_type(v3, pdg.scheduleResult)
    assert_type(v4, pdg.serviceState)
    assert_type(v5, pdg.tickResult)
    assert_type(v6, pdg.Scheduler)
    assert_type(v7, pdg.ServiceError)
    assert_type(v8, pdg.scheduleResult)
    assert_type(v9, pdg.tickResult)
    assert_type(v10, pdg.CookError)
    assert_type(v11, pdgutils.PDGNetMessageType)
    assert_type(v12, pdg.ServiceError)
    assert_type(v13, pdg.attribFlag)
    assert_type(v14, pdg.scheduleResult)
    assert_type(v15, pdg.serviceState)
    assert_type(v16, pdg.tickResult)
