"""Check arbitrary cached Python values on an owned CHOP node."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback
import uuid

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou


def expired(signum, frame):
    raise TimeoutError('Cached-data exercise exceeded 90 seconds')


class StoredObject:
    pass


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'observations': [], 'newly_typed': 0}
parent = hou.node('/obj')
before = tuple(parent.children())
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('chopnet', 'typing_cached_data_' + uuid.uuid4().hex)
    node = network.createNode('constant', 'owned')
    assert isinstance(node, hou.ChopNode)
    result['node_class'] = type(node).__module__ + '.' + type(node).__qualname__
    values = {'integer': 37, 'dictionary': {'answer': 42}, 'none': None, 'object': StoredObject()}
    for name, value in values.items():
        node.setCachedUserData(name, value)
    snapshot = node.cachedUserDataDict()
    for name, value in values.items():
        by_key = node.cachedUserData(name)
        by_dict = snapshot[name]
        assert by_key is value and by_dict is value
        result['observations'].append({'key': name, 'type': type(by_key).__name__,
                                       'same_object_by_key': True, 'same_object_by_dict': True})
    assert node.cachedUserData('missing_typing_key') is None
    assert 'missing_typing_key' not in snapshot and 'none' in snapshot
    result['missing_key_returns_none'] = True
    result['none_key_preserved'] = True
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    if network is not None:
        network.destroy()
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(parent.children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
