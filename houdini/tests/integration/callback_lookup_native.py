"""Read inherited attributes through the callback returned by Houdini."""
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


from pdg.node import PyNode


def check_callback(holder, generation_type):
    import pdg.callback as callback_module
    result['callbacks'] += 1
    holder.addWorkItem(name='callback_probe', index=0)
    wrapper = processor.getPDGNode()
    result['returned_type'] = type(wrapper).__module__ + '.' + type(wrapper).__qualname__
    assert isinstance(wrapper, PyNode)
    assert isinstance(wrapper, callback_module.PythonCallback)
    result['wrapper_type'] = type(wrapper).__name__
    provider = Path(callback_module.__file__)
    assert provider == Path('/opt/hfs22.0.508/houdini/python3.13libs/pdg/callback.py')
    result['provider'] = {'module': 'pdg.callback', 'relative_path': 'pdg/callback.py', 'sha256': hashlib.sha256(provider.read_bytes()).hexdigest()}
    actual = wrapper.name
    assert type(actual) is str and actual == wrapper.__getattr__('name')
    result['observations'].append({'case': 'normal name lookup', **describe(actual)})
    actual = wrapper.__getattr__('context')
    assert isinstance(actual, pdg.GraphContext) and actual is wrapper.context
    result['observations'].append({'case': 'explicit context lookup', 'type': type(actual).__name__, 'same_object': True})
    actual = wrapper.workItems
    reference = wrapper.__getattr__('workItems')
    actual_ids = [item.id for item in actual]
    reference_ids = [item.id for item in reference]
    result['work_item_views'] = {'normal': describe(actual), 'explicit': describe(reference), 'normal_ids': actual_ids, 'explicit_ids': reference_ids}
    assert type(actual) is type(reference) and actual_ids == reference_ids
    result['observations'].append({'case': 'normal workItems lookup', 'type': type(actual).__name__, 'count': len(actual_ids), 'matching_ids': True})
    getter = wrapper.__getattr__('port')
    assert callable(getter)
    assert getter('typing_missing') is None and wrapper.port('typing_missing') is None
    result['observations'].append({'case': 'bound port getter', 'callable': True, 'missing_result': None})
    for name in ('typing_missing_attribute', '__repr__'):
        try:
            wrapper.__getattr__(name)
        except AttributeError as error:
            result['negative_observations'].append({'name': name, 'exception': type(error).__name__})
        else:
            raise AssertionError(name + ' unexpectedly accepted')


def exercise(holder, generation_type):
    try:
        check_callback(holder, generation_type)
    except BaseException:
        result['callback_traceback'] = traceback.format_exc()
        raise


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_callback_lookup_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
module.exercise = exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'callback-lookup-work'))
    processor = network.createNode('pythonprocessor', 'owned')
    processor.parm('generate').set('import sys\nsys.modules[' + repr(module_name) + '].exercise(item_holder, generation_type)')
    processor.cookWorkItems(block=True, generate_only=True)
    result['processor_errors'] = list(processor.errors())
    assert result['callbacks'] > 0
    assert 'callback_traceback' not in result, result.get('callback_traceback')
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
