"""Create a default PDG work item inside an actual owned processor generation callback."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback
import types
import uuid

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg


def expired(signum, frame):
    raise TimeoutError('Work-item options exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'callbacks': 0, 'observations': [], 'negative_observations': [], 'newly_typed': 0}


def exercise(holder, generation_type):
    result['callbacks'] += 1
    result['holder_type'] = type(holder).__module__ + '.' + type(holder).__qualname__
    result['generation_type'] = str(generation_type)
    item = holder.addWorkItem(typeName=None, name='named_probe', index=7, priority=13)
    assert isinstance(item, pdg.WorkItem)
    result['created_item'] = {'type': type(item).__module__ + '.' + type(item).__qualname__,
                              'name': item.name, 'index': item.index, 'priority': item.priority}
    result['requested_options'] = {'typeName': None, 'name': 'named_probe', 'index': 7, 'priority': 13}
    result['requested_values_preserved'] = {'name': item.name == 'named_probe',
                                            'index': item.index == 7, 'priority': item.priority == 13}
    assert type(item.name) is str and type(item.index) is int and type(item.priority) is int
    assert item.index == 7
    try:
        holder.addWorkItem(name='invalid_probe', index='wrong')
    except TypeError as error:
        result['negative_observations'].append({'case': 'wrong_index', 'exception': type(error).__name__})
    else:
        raise AssertionError('Malformed index was accepted')


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_work_item_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
def capture_exercise(holder, generation_type):
    try:
        exercise(holder, generation_type)
    except BaseException as error:
        result['callback_error'] = {'type': type(error).__name__, 'message': str(error)}
        raise


module.exercise = capture_exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'work-item-options-work'))
    processor = network.createNode('pythonprocessor', 'owned')
    processor.parm('generate').set('import sys\nsys.modules[' + repr(module_name) + '].exercise(item_holder, generation_type)')
    processor.cookWorkItems(block=True, generate_only=True)
    assert result['callbacks'] > 0
    assert 'callback_error' not in result, result.get('callback_error')
    result['work_item_count'] = len(processor.getPDGNode().workItems)
    assert result['work_item_count'] > 0
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    if network is not None:
        network.destroy()
    sys.modules.pop(module_name, None)
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(parent.children()) == before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
