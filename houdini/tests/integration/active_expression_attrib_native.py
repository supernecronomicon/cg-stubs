"""Read expression attributes inside an owned active WorkItem scope."""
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
    raise TimeoutError('Active expression attribute exercise exceeded 90 seconds')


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


def same_item(left, right):
    return left is None and right is None or left is not None and right is not None and left.id == right.id


def exercise(holder, generation_type):
    result['callbacks'] += 1
    item = holder.addWorkItem(name='active_expression_probe', index=0)
    item.setIntAttrib('typing_integer', [3, 5])
    item.setFloatAttrib('typing_float', [1.25, 2.5])
    item.setStringAttrib('typing_string', ['checked', 'second'])
    dictionary = {'nested': {'count': 7}}
    item.setPyObjectAttrib('typing_dictionary', dictionary)
    original = pdg.workItem()
    with item.makeActive():
        assert same_item(pdg.workItem(), item)
        cases = [('integer_array', 'typing_integer', None), ('integer_scalar', 'typing_integer', 0),
                 ('float_array', 'typing_float', None), ('float_scalar', 'typing_float', 1),
                 ('string_array', 'typing_string', None), ('string_scalar', 'typing_string', 0),
                 ('dictionary_array', 'typing_dictionary', None), ('dictionary_scalar', 'typing_dictionary', 0)]
        successes = {}
        for case, name, index in cases:
            row = {'case': case, 'index': index}
            try:
                actual = pdg.attrib(name) if index is None else pdg.attrib(name, index=index)
            except Exception as error:
                row['exception'] = type(error).__name__
            else:
                row.update(type=type(actual).__name__, value=actual)
                successes[case] = actual
            result['observations'].append(row)
        assert type(successes.get('integer_scalar')) is int and successes['integer_scalar'] == 3
        assert type(successes.get('dictionary_scalar')) is dict and successes['dictionary_scalar'] == dictionary
        default = {'fallback': 7}
        returned = pdg.attrib('typing_missing', default_value=default)
        assert returned is default
        result['active_missing_default_identity'] = True
    result['normal_active_restored'] = same_item(pdg.workItem(), original)
    assert result['normal_active_restored']
    try:
        with item.makeActive():
            assert same_item(pdg.workItem(), item)
            raise ValueError('owned restoration control')
    except ValueError:
        pass
    result['exception_active_restored'] = same_item(pdg.workItem(), original)
    assert result['exception_active_restored']


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_active_expression_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
module.exercise = exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'active-expression-work'))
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
