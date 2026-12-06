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
    item = holder.addWorkItem(name='search_probe', index=0)
    item.setIntAttrib('typing_integer', [7])
    item.setStringAttrib('typing_string', ['checked'])
    item.setIntAttrib('typing_array', [3, 5])
    for label, function in [('findData', pdg.findData), ('findDirectData', pdg.findDirectData)]:
        success = 0
        for name in ('typing_integer', 'typing_string', 'typing_array', 'typing_missing'):
            try:
                value = function(item, name)
            except Exception as error:
                result['observations'].append({'helper': label, 'name': name, 'exception': type(error).__name__})
            else:
                result['observations'].append({'helper': label, 'name': name, 'type': type(value).__name__, 'value': value})
                success += value is not None
        assert success > 0


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_pdg_search_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
module.exercise = exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'pdg-search-work'))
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
