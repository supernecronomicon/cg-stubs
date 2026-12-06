"""Decode only locally generated benign JSON through the actual PDG helper."""
import base64
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg
import pdg.types


def expired(signum, frame):
    raise TimeoutError('Decoded-object exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'observations': []}
scene = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))
try:
    assert hou.applicationVersion() == (22, 0, 508)
    for name, value in [('integer', 7), ('dictionary', {'nested': {'count': 7}}), ('none', None)]:
        encoded = base64.b64encode(json.dumps(value).encode('utf-8'))
        for input_kind, data in [('bytes', encoded), ('str', encoded.decode('ascii'))]:
            actual = pdg.types.loadPyObjectAttr('json', data)
            assert type(actual) is type(value) and actual == value
            result['observations'].append({'case': name, 'input': input_kind,
                                           'type': type(actual).__name__, 'value': actual})
    result['complete'] = True
finally:
    try:
        result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene
        result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    finally:
        signal.alarm(0)
        (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
