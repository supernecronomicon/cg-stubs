"""Inspect four inherited method descriptors; grants no call-usage evidence."""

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
    raise TimeoutError('CHOP descriptor inspection exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'call_usage_credit': 0, 'newly_typed': 0}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    for name in ('inputsAsData', 'outputsAsData', 'setInputsFromData', 'setOutputsFromData'):
        owners = [cls for cls in hou.ChopNode.__mro__ if name in vars(cls)]
        exists = hasattr(hou.ChopNode, name) and hasattr(hou.OpNode, name)
        same = exists and inspect.getattr_static(hou.ChopNode, name) is inspect.getattr_static(hou.OpNode, name)
        owner = owners[0] if owners else None
        result['methods'].append({
            'historical_identity': 'hou.ChopNode.' + name,
            'target_identity': 'hou.OpNode.' + name,
            'exists': exists, 'same_descriptor': bool(same),
            'defining_class': owner.__module__ + '.' + owner.__qualname__ if owner else None,
            'verified': bool(same and owner is hou.OpNode)})
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
