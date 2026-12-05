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
    raise TimeoutError('PDG Python-object exercise exceeded 90 seconds')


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
    result['holder_type'] = type(holder).__module__ + '.' + type(holder).__qualname__
    item = holder.addWorkItem(name='object_probe', index=0)
    values = [('dictionary', {'count': 7, 'nested': {'label': 'checked'}}),
              ('list', [1, {'label': 'checked'}]), ('none', None), ('custom', ProbeValue())]
    for name, value in values:
        row = {'case': name, 'input': describe(value), 'getters': {}}
        result['observations'].append(row)
        try:
            item.setPyObjectAttrib(name, value)
        except Exception as error:
            row.update(accepted=False, exception=type(error).__name__)
            continue
        row['accepted'] = True
        attribute = item.attrib(name)
        row['attribute_type'] = type(attribute).__name__
        calls = [('attribValue', lambda: item.attribValue(name)),
                 ('attribArray', lambda: item.attribArray(name)),
                 ('pyObjectAttribValue', lambda: item.pyObjectAttribValue(name)),
                 ('AttributePyObject.value', lambda: attribute.value())]
        for getter, call in calls:
            try:
                returned = call()
            except Exception as error:
                row['getters'][getter] = {'exception': type(error).__name__}
            else:
                row['getters'][getter] = describe(returned)
        if name == 'dictionary':
            assert isinstance(attribute, pdg.AttributePyObject)
            for getter in ('attribValue', 'pyObjectAttribValue', 'AttributePyObject.value'):
                assert row['getters'][getter] == describe(value)
    assert result['observations'][0]['accepted']
    for getter, call in [('attribValue', lambda: item.attribValue('missing_typing_key')),
                         ('attribArray', lambda: item.attribArray('missing_typing_key')),
                         ('pyObjectAttribValue', lambda: item.pyObjectAttribValue('missing_typing_key'))]:
        try:
            returned = call()
        except Exception as error:
            result['negative_observations'].append({'getter': getter, 'exception': type(error).__name__})
        else:
            result['negative_observations'].append({'getter': getter, **describe(returned)})


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_pdg_object_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
module.exercise = exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'pdg-object-work'))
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
