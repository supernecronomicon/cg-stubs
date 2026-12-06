"""Observe the SDK-owned socket wrapper without binding or connecting a socket."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import socket
import sys
import traceback
import hou
import haio

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
def expired(signum, frame):
    raise TimeoutError('Socket state check exceeded 90 seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0}
scene = tuple(hou.node('/obj').children())
raw = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert hou.webServer.haio.TransportSocket is haio.TransportSocket
    raw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    descriptor = raw.fileno()
    wrapper = haio.TransportSocket(raw)
    result['canonical_class'] = type(wrapper).__module__ + '.' + type(wrapper).__qualname__
    assert type(wrapper) is haio.TransportSocket
    result['representation_is_string'] = type(repr(wrapper)) is str
    row = {'historical_identity': 'hou.webServer.haio.TransportSocket.__getstate__', 'gate_passed': False}
    result['methods'].append(row)
    try:
        wrapper.__getstate__()
        row['unexpected_return'] = True
    except TypeError as error:
        row['failure_type'] = type(error).__name__
        row['gate_passed'] = type(error) is TypeError
    result['owned_descriptor_preserved'] = raw.fileno() == descriptor and descriptor >= 0
    result['complete'] = row['gate_passed'] and result['owned_descriptor_preserved']
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    try:
        if raw is not None:
            raw.close()
            result['owned_socket_closed'] = raw.fileno() == -1
        else:
            result['owned_socket_closed'] = False
    except Exception as error:
        result['owned_socket_closed'] = False
        result['cleanup_failure_type'] = type(error).__name__
    signal.alarm(0)
    result['scene_preserved'] = tuple(hou.node('/obj').children()) == scene
    result['target_invocation_gates_passed'] = sum(row['gate_passed'] for row in result['methods'])
    result['target_invocation_gates_total'] = 1
    result['complete'] = result['complete'] and result['owned_socket_closed'] and result['scene_preserved']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
