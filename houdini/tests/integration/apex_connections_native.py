"""Inspect two inherited ApexNode method descriptors; grants no call-usage evidence."""

import hashlib
import inspect
import json
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou


def expired(signum, frame):
    raise TimeoutError('Apex descriptor inspection exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'call_usage_credit': 0, 'newly_typed': 0}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    for name in ('inputsWithIndices', 'outputsWithIndices'):
        owners = [cls for cls in hou.ApexNode.__mro__ if name in vars(cls)]
        exists = hasattr(hou.ApexNode, name) and hasattr(hou.Node, name)
        same = exists and inspect.getattr_static(hou.ApexNode, name) is inspect.getattr_static(hou.Node, name)
        owner = owners[0] if owners else None
        result['methods'].append({
            'historical_identity': 'hou.ApexNode.' + name,
            'target_identity': 'hou.Node.' + name,
            'exists': exists, 'same_descriptor': bool(same),
            'defining_class': owner.__module__ + '.' + owner.__qualname__ if owner else None,
            'verified': bool(same and owner is hou.Node)})
    assert all(row['verified'] for row in result['methods']), 'Native descriptors differ from reviewed Node owner'
    result['mro'] = [cls.__module__ + '.' + cls.__qualname__ for cls in hou.ApexNode.__mro__]
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
