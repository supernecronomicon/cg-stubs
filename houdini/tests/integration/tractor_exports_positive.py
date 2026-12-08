from typing import assert_type
import pdg
from pdg.types.schedulers import prtractor

assert_type(prtractor.CookError("static caller"), pdg.CookError)
assert_type(prtractor.attribFlag.NoCopy, pdg.attribFlag)
assert_type(prtractor.scheduleResult.Succeeded, pdg.scheduleResult)
assert_type(prtractor.serviceState.Running, pdg.serviceState)
assert_type(prtractor.tickResult.SchedulerReady, pdg.tickResult)
assert_type(prtractor.workItemExecutionType.LongRunning, pdg.workItemExecutionType)

assert_type(pdg.CookError("canonical control"), pdg.CookError)
assert_type(pdg.attribFlag.NoCopy, pdg.attribFlag)
assert_type(pdg.scheduleResult.Succeeded, pdg.scheduleResult)
assert_type(pdg.serviceState.Running, pdg.serviceState)
assert_type(pdg.tickResult.SchedulerReady, pdg.tickResult)
assert_type(pdg.workItemExecutionType.LongRunning, pdg.workItemExecutionType)
