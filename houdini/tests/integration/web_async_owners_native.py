"""Inspect six inherited web/asynchronous method descriptors; grants no call-usage evidence."""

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
    raise TimeoutError('Web/asynchronous descriptor inspection exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'call_usage_credit': 0, 'newly_typed': 0}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    import _haio
    import _hwebserver
    pairs = [(hou.webServer.ASGIWebSocket, _hwebserver.PyWebSocket, name,
              'hou.webServer.ASGIWebSocket.' + name, '_hwebserver.PyWebSocket.' + name)
             for name in ('accept', 'close', 'send')]
    pairs += [(hou.webServer.haio.AsyncioHandle, _haio.PyAsyncioHandle, 'cancelled',
               'hou.webServer.haio.AsyncioHandle.cancelled', '_haio.PyAsyncioHandle.cancelled')]
    pairs += [(hou.webServer.haio.AsyncioTimer, _haio.PyAsyncioTimer, name,
               'hou.webServer.haio.AsyncioTimer.' + name, '_haio.PyAsyncioTimer.' + name)
              for name in ('cancel', 'when')]
    for public, canonical, name, identity, target in pairs:
        row = {'historical_identity': identity, 'target_identity': target, 'verified': False}
        try:
            owners = [cls for cls in public.__mro__ if name in vars(cls)]
            owner = owners[0] if owners else None
            exists = hasattr(public, name) and hasattr(canonical, name)
            same = exists and inspect.getattr_static(public, name) is inspect.getattr_static(canonical, name)
            row.update(exists=exists, same_descriptor=bool(same),
                       defining_class=owner.__module__ + '.' + owner.__qualname__ if owner else None,
                       mro=[cls.__module__ + '.' + cls.__qualname__ for cls in public.__mro__],
                       verified=bool(same and owner is canonical))
        except Exception as error:
            row['failure_type'] = type(error).__name__
        result['methods'].append(row)
    assert len(result['methods']) == 6 and all(row['verified'] for row in result['methods']), 'Native descriptors differ from reviewed backing owners'
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
