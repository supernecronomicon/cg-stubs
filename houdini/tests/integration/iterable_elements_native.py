"""Finite observations of the SDK iterable predicate; no graph/UI mutations."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg


def expired(signum, frame):
    raise TimeoutError('Iterable predicate exercise exceeded 90 seconds')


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
    for name, value, expected in [('list', [7, None], True), ('tuple', (3, 'x'), True),
                                  ('dictionary', {'key': 7}, True), ('bytes', b'A', True),
                                  ('string', 'text', False), ('integer', 7, False),
                                  ('object', object(), False)]:
        actual = pdg.isIterable(value)
        assert type(actual) is bool and actual is expected
        record = {'case': name, 'result': actual}
        if actual:
            record['elements'] = list(value)
        result['observations'].append(record)
    result['complete'] = True
finally:
    try:
        result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene
        result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    finally:
        signal.alarm(0)
        (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
