"""Bounded build-508 exercise. Run only through the existing licensed launcher."""

import gc
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou


def expired(signum, frame):
    raise TimeoutError('Three-component geometry exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'observations': [], 'negative_observations': [], 'newly_typed': 0}
before = tuple(hou.node('/obj').children())
geometry = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    geometry = hou.Geometry()
    initial = (1.0, 2.0, 3.0)
    changed = (4.0, 5.0, 6.0)
    attribute = geometry.addAttrib(hou.attribType.Global, 'tuple_probe', initial)
    raw = geometry.attribValue(attribute)
    result['creation_value'] = raw
    result['creation_type'] = type(raw).__name__
    assert type(raw) is tuple and raw == initial and all(type(v) is float for v in raw)
    for action, key in [('set_by_name', 'tuple_probe'), ('set_by_handle', attribute)]:
        geometry.setGlobalAttribValue(key, changed)
        for lookup, read_key in [('name', 'tuple_probe'), ('handle', attribute)]:
            value = geometry.attribValue(read_key)
            assert type(value) is tuple and value == changed and all(type(v) is float for v in value)
            result['observations'].append({'action': action, 'lookup': lookup,
                                           'type': type(value).__name__, 'value': value})
    for label, call in [('object_element_default', lambda: geometry.addAttrib(hou.attribType.Global, 'bad', (1.0, object(), 3.0))),
                        ('object_element_value', lambda: geometry.setGlobalAttribValue(attribute, (1.0, object(), 3.0)))]:
        try:
            returned = call()
        except Exception as error:
            result['negative_observations'].append({'case': label, 'exception': type(error).__name__})
        else:
            result['negative_observations'].append({'case': label, 'returned_type': type(returned).__name__})
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    geometry = None
    gc.collect()
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
