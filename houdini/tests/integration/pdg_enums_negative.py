from pdg.types.houdini import hqueue
from pdg.utils import mq

hqueue.PDGNetLogLevel("invalid")
mq.PDGNetMessageType("invalid")
level: hqueue.PDGNetLogLevel = mq.PDGNetMessageType(0)
