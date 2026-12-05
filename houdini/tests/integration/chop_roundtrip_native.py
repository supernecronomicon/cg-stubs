"""Exercise default connection-data round trips on fresh owned CHOP nodes."""

import hashlib
import uuid
import json
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou


def expired(signum, frame):
    raise TimeoutError('CHOP connection exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'observations': [], 'negative_observations': [], 'newly_typed': 0}
before = tuple(hou.node('/obj').children())
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = hou.node('/obj').createNode('chopnet', 'typing_chop_' + uuid.uuid4().hex)
    source = network.createNode('constant', 'source')
    sink = network.createNode('null', 'sink')
    sink.setInput(0, source)
    inputs = sink.inputsAsData()
    outputs = source.outputsAsData()
    assert len(inputs) == len(outputs) == 1
    assert inputs[0]['from'] in (source.name(), source.path())
    assert outputs[0]['to'] in (sink.name(), sink.path())
    result['input_data'] = inputs
    result['output_data'] = outputs
    def connection():
        value = sink.input(0)
        assert value == source and value.sessionId() == source.sessionId() and value.path() == source.path()
        return {'sink': sink.path(), 'source': value.path(), 'session_id': value.sessionId()}
    for label, setter, data in [('inputs', sink.setInputsFromData, inputs),
                                ('outputs', source.setOutputsFromData, outputs)]:
        sink.setInput(0, None)
        assert sink.input(0) is None
        returned = setter(data)
        assert returned is None
        result['observations'].append({'setter': label, 'return_type': type(returned).__name__,
                                       'restored': connection()})
        try:
            setter(object())
        except TypeError:
            result['negative_observations'].append({'setter': label, 'exception': 'TypeError',
                                                    'connection_after_rejection': connection()})
        else:
            raise AssertionError('Non-iterable connection data unexpectedly accepted')
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    if network is not None:
        network.destroy()
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
