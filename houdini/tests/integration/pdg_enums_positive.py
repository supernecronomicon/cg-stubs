import operator
from typing import assert_type
from pdg.types.houdini import hqueue
from pdg.utils import mq

level = hqueue.PDGNetLogLevel(0)
message_type = mq.PDGNetMessageType(0)
assert_type(level, hqueue.PDGNetLogLevel)
assert_type(message_type, mq.PDGNetMessageType)
assert_type(level == level, bool)
assert_type(level != level, bool)
assert_type(hash(level), int)
assert_type(operator.index(level), int)
assert_type(int(level), int)
assert_type(message_type == message_type, bool)
assert_type(message_type != message_type, bool)
assert_type(hash(message_type), int)
assert_type(operator.index(message_type), int)
assert_type(int(message_type), int)
