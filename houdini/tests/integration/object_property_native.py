"""Observe an owned PDG Python-object property read and write contract."""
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
    item = holder.addWorkItem(name='property_probe', index=0)
    original = {'count': 7}
    item.setPyObjectAttrib('typing_property', original)
    attribute = item.attrib('typing_property')
    assert isinstance(attribute, pdg.AttributePyObject)
    initial = attribute.object
    assert initial is original and attribute.value() is original
    result['getter'] = describe(initial)
    try:
        attribute.object = 11
    except Exception as error:
        result['setter'] = {'writable': False, 'exception': type(error).__name__, 'message': str(error)}
        assert attribute.object is original and attribute.value() is original
        result['setter']['unchanged_original'] = True
    else:
        result['setter'] = {'writable': True}
        assert attribute.object == 11 and attribute.value() == 11
        for value in (11, {'nested': {'count': 7}}, None, ProbeValue()):
            attribute.object = value
            assert attribute.object is value and attribute.value() is value
            result['observations'].append(describe(value))


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_object_property_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
module.exercise = exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'object-property-work'))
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
