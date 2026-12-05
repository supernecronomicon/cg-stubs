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
    raise TimeoutError('Scalar geometry exercise exceeded 90 seconds')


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
    for name, initial, changed in [('integer', 11, 23), ('float', 2.75, 4.5), ('string', 'before', 'after')]:
        attribute = geometry.addAttrib(hou.attribType.Global, name, initial)
        raw = geometry.attribValue(attribute)
        observed = {'name': name, 'attribute_type': type(attribute).__name__,
                    'creation_value': raw, 'creation_type': type(raw).__name__, 'reads': []}
        if name == 'string':
            assert type(raw) is str and raw == '', raw
            # Houdini ignores string defaults; establish the requested starting value explicitly.
            geometry.setGlobalAttribValue(attribute, initial)
            observed['initialization'] = 'setGlobalAttribValue(handle, before)'
        else:
            assert type(raw) is type(initial) and raw == initial
        for action, expected in [('create', initial), ('set_by_name', changed),
                                 ('reset_by_handle', initial), ('set_by_handle', changed)]:
            if action == 'set_by_name':
                geometry.setGlobalAttribValue(name, expected)
            elif action != 'create':
                geometry.setGlobalAttribValue(attribute, expected)
            for lookup, key in [('name', name), ('handle', attribute)]:
                value = geometry.attribValue(key)
                assert type(value) is type(expected) and value == expected, (name, action, lookup, value)
                observed['reads'].append({'action': action, 'lookup': lookup,
                                          'type': type(value).__name__, 'value': value})
        result['observations'].append(observed)
    for label, call in [('unknown_attribute', lambda: geometry.attribValue('does_not_exist')),
                        ('object_value', lambda: geometry.setGlobalAttribValue('integer', object())),
                        ('object_default', lambda: geometry.addAttrib(hou.attribType.Global, 'bad', object()))]:
        try:
            value = call()
        except Exception as error:
            result['negative_observations'].append({'case': label, 'outcome': 'raised',
                                                   'exception': type(error).__name__})
        else:
            result['negative_observations'].append({'case': label, 'outcome': 'accepted',
                                                   'return_type': type(value).__name__})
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
