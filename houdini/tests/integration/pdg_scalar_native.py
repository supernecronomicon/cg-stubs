"""Read selected PDG values inside an actual owned processor generation callback."""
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
    raise TimeoutError('PDG scalar exercise exceeded 90 seconds')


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
    item = holder.addWorkItem(name='scalar_probe', index=0)
    assert isinstance(item, pdg.WorkItem)
    for name, values, setter in [('integer', [11, 23], item.setIntAttrib),
                                 ('float', [2.75, 4.5], item.setFloatAttrib),
                                 ('string', ['before', 'after'], item.setStringAttrib)]:
        setter(name, values)
        array = item.attribArray(name)
        assert type(array) is list and array == values
        readbacks = [item.attribValue(name, i) for i in range(len(values))]
        assert all(type(a) is type(b) and a == b for a, b in zip(readbacks, values))
        result['observations'].append({'name': name, 'array_type': type(array).__name__,
                                       'values': array, 'element_types': [type(v).__name__ for v in readbacks]})
    for name, call in [('missing_name', lambda: item.attribValue('missing_typing_key')),
                        ('out_of_range', lambda: item.attribValue('integer', 99)),
                        ('wrong_name', lambda: item.attribArray(object())),
                        ('wrong_index', lambda: item.attribValue('integer', 'wrong'))]:
        try:
            value = call()
        except Exception as error:
            result['negative_observations'].append({'case': name, 'outcome': 'raised',
                                                   'exception': type(error).__name__})
        else:
            result['negative_observations'].append({'case': name, 'outcome': 'returned',
                                                   'type': type(value).__name__, 'value': value})


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_pdg_scalar_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
module.exercise = exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'pdg-scalar-work'))
    processor = network.createNode('pythonprocessor', 'owned')
    processor.parm('generate').set('import sys\nsys.modules[' + repr(module_name) + '].exercise(item_holder, generation_type)')
    processor.cookWorkItems(block=True, generate_only=True)
    assert result['callbacks'] > 0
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
