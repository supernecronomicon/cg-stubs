from typing import assert_type
from pdg.types.houdini import hqueue
from pdg.utils import mq

level = hqueue.PDGNetLogLevel(0)
message = mq.PDGNetMessageType(0)
assert_type(level.__repr__(), str)
assert_type(level.__str__(), str)
assert_type(message.__repr__(), str)
assert_type(message.__str__(), str)
assert_type(level.__getstate__(), object)
assert_type(message.__getstate__(), object)
assert_type(level.__setstate__(level.__getstate__()), None)
assert_type(message.__setstate__(message.__getstate__()), None)
level.__setstate__(None)
level.__setstate__('invalid')
level.__setstate__(())
message.__setstate__(None)
message.__setstate__('invalid')
message.__setstate__(())
