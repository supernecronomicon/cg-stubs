import pdg.types.houdini.hqueue as hqueue
import pdg.types.schedulers.local as local
import pdg.types.schedulers.tbdeadline as deadline

hqueue.mqGetError("bad")
local.mqGetError("bad")
deadline.mqGetError("bad")
deadline.mqCreateMessage(0, False, 0, "")
