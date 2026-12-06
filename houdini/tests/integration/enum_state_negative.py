from pdg.types.houdini import hqueue
from pdg.utils import mq

level = hqueue.PDGNetLogLevel(0)
message = mq.PDGNetMessageType(0)
level.__setstate__()
message.__setstate__(0, 1)
level.__getstate__().not_a_known_attribute()
message.__getstate__().not_a_known_attribute()
