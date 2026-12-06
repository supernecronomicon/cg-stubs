"""Query selected owned PDG Python-object dictionary paths."""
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
    raise TimeoutError('PDG query exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'callbacks': 0, 'observations': [], 'negative_observations': [], 'newly_typed': 0}


class ProbeValue:
    pass


def describe(value):
    if value is None or type(value) in (int, float, str, bool):
        return {'type': type(value).__name__, 'value': value}
    if type(value) is list:
        return {'type': 'list', 'value': [describe(v) for v in value]}
    if type(value) is dict:
        return {'type': 'dict', 'value': {str(k): describe(v) for k, v in value.items()}}
    return {'type': type(value).__module__ + '.' + type(value).__qualname__}


def exercise(holder, generation_type):
    result['callbacks'] += 1
    item = holder.addWorkItem(name='query_probe', index=0)
    value = {'integer': 7, 'nested': {'count': 7}, 'array': [3, {'label': 'checked'}], 'none': None}
    item.setPyObjectAttrib('typing_query', value)
    attribute = item.attrib('typing_query')
    assert isinstance(attribute, pdg.AttributePyObject)
    result['attribute_type'] = type(attribute).__name__
    successes = {}
    for query in ('integer', 'nested', 'array.1', 'none', 'typing_missing'):
        row = {'query': query}
        try:
            actual = attribute.queryP(query)
        except Exception as error:
            row['exception'] = type(error).__name__
        else:
            row.update(describe(actual))
            successes[query] = actual
        result['observations'].append(row)
    assert type(successes.get('integer')) is int and successes['integer'] == 7
    assert type(successes.get('nested')) is dict and successes['nested'] == {'count': 7}


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_query_object_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
module.exercise = exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'query-object-work'))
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
