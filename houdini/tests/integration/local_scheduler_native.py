"""Observe local scheduler arguments from a real owned graph cook, with no jobs."""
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
import pdg
from pdg.types.schedulers.local import LocalScheduler
from pdg.node import PyNode


def expired(signum, frame):
    raise TimeoutError('Scheduler exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'callbacks': [], 'newly_typed': 0}
original = LocalScheduler.onStartCook


def capture(self, static, cook_set):
    observation = {'static_type': type(static).__name__, 'static_value': static,
                   'collection_type': type(cook_set).__module__ + '.' + type(cook_set).__qualname__,
                   'is_list': type(cook_set) is list,
                   'elements': [{'type': type(node).__module__ + '.' + type(node).__qualname__,
                                 'is_native_node': isinstance(node, pdg.Node),
                                 'is_python_node': isinstance(node, PyNode),
                                 'name': str(node.name), 'identity': id(node)} for node in cook_set]}
    result['callbacks'].append(observation)
    returned = original(self, static, cook_set)
    observation.update(return_type=type(returned).__name__, return_value=returned)
    assert type(static) is bool and type(cook_set) is list
    assert observation['elements'] and all(e['is_native_node'] or e['is_python_node'] for e in observation['elements'])
    assert type(returned) is bool
    return returned


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    LocalScheduler.onStartCook = capture
    network = parent.createNode('topnet', 'typing_local_scheduler_' + uuid.uuid4().hex)
    scheduler = network.node('localscheduler')
    assert scheduler is not None
    scheduler.parm('pdg_workingdir').set(str(output / 'scheduler-work'))
    wedge = network.createNode('wedge', 'source')
    merge = network.createNode('merge', 'merge')
    merge.setInput(0, wedge)
    merge.cookWorkItems(block=True)
    assert result['callbacks'], 'Actual graph cook did not reach patched local onStartCook'
    result['work_item_count'] = len(merge.getPDGNode().workItems)
    assert result['work_item_count'] > 0
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    LocalScheduler.onStartCook = original
    if network is not None:
        network.destroy()
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(parent.children()) == before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
