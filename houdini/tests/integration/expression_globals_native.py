"""Observe only owned expression-namespace entries in an isolated native child."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import uuid

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou


def expired(signum, frame):
    raise TimeoutError('Expression namespace exercise exceeded90seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'observations': [], 'newly_typed': 0}


class ProbeValue:
    pass


namespace = None
original = None
owned = []
try:
    assert hou.applicationVersion() == (22, 0, 508)
    namespace = hou.expressionGlobals()
    assert type(namespace) is dict
    original = dict(namespace)
    prefix = 'typing_expression_' + uuid.uuid4().hex
    for label, value in [('integer', 7), ('dictionary', {'nested': {'count': 7}}),
                         ('none', None), ('custom', ProbeValue())]:
        key = prefix + '_' + label
        assert key not in namespace
        namespace[key] = value
        owned.append(key)
        returned = hou.expressionGlobals()[key]
        assert returned is value
        result['observations'].append({'case': label, 'type': type(returned).__name__,
            'same_object': returned is value,
            **({'value': returned} if label != 'custom' else {})})
    result['complete'] = True
finally:
    if namespace is not None:
        for key in owned:
            namespace.pop(key, None)
    current = hou.expressionGlobals()
    result['cleanup_original_keys'] = original is not None and set(current) == set(original)
    result['cleanup_original_entry_identities'] = original is not None and all(current.get(k) is v for k, v in original.items())
    result['complete'] = result['complete'] and result['cleanup_original_keys'] and result['cleanup_original_entry_identities']
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
