"""Exercise existing main-thread generic callback forwarding on owned scheduler data."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import threading
import traceback
import types
import uuid
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg

def expired(signum, frame):
    raise TimeoutError('Work-item forwarding exercise exceeded 90 seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'callbacks': 0, 'newly_typed': 0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
main_thread = threading.get_ident()
name = 'typing_workforward_' + uuid.uuid4().hex
assert name not in sys.modules
module = types.ModuleType(name)
network = None
scheduler = None
original_locals = None
original_globals = dict(hou.expressionGlobals())
owned_keys = []
wrapper_keys = ['self', 'static', 'cook_set', 'cancel', 'onStartWrap', 'onStopWrap', 'onStartCookWrap', 'onStopCookWrap', 'onTickWrap']
class ProbeValue:
    pass

registry = pdg.TypeRegistry.types()
work_type = name + '_workitem'
registered = None
assert registry.registeredType(pdg.registeredType.WorkItem, work_type) is None
constructed = []
class OwnedWorkItem(pdg.PyWorkItem):
    def __init__(self, item, *args, **kwargs):
        pdg.PyWorkItem.__init__(self, item)
        self.received = (args, kwargs)
        constructed.append(self)
    def serialize(self, item, scheduler):
        return '{}'
    def deserialize(self, serialized_str):
        return None

def exercise(holder, generation_type):
    r['callbacks'] += 1
    dictionary = {'answer': 23}
    custom = ProbeValue()
    default = holder.addWorkItem(name='owned_default', index=3)
    assert isinstance(default, pdg.WorkItem)
    actual = holder.addWorkItem(typeName=work_type, name='owned_custom', index=7, priority=13, opaque=dictionary, named=custom)
    r['actual_custom_return_before_assertion'] = {'class':type(actual).__name__, 'is_native_work_item':isinstance(actual,pdg.WorkItem), 'is_python_callback':isinstance(actual,pdg.PyWorkItem)}
    assert isinstance(actual, pdg.WorkItem)
    assert len(constructed) == 1
    callback = constructed[0]
    assert callback.received[1]['opaque'] is dictionary and callback.received[1]['named'] is custom
    assert actual.index == 7
    r['observations'].append({'case':'custom_work_item', 'return_class':type(actual).__name__, 'is_native_work_item':True, 'is_python_callback':False, 'constructor_callback_class':type(callback).__name__, 'constructor_backing_class':type(callback._cpp_object).__name__, 'keyword_dictionary_custom_identity_preserved':True,'index_preserved':True,'requested_priority':13,'observed_priority':actual.priority})
    r['observations'].append({'case':'default_work_item','return_class':type(default).__name__,'is_native_work_item':True})
module.exercise = exercise
sys.modules[name] = module
try:
    assert hou.applicationVersion() == (22, 0, 508)
    registered = registry.registerWorkItem(OwnedWorkItem, name=work_type, label='Owned typing work item')
    initial = pdg.EvaluationContext.localDict()
    assert initial is None or type(initial) is dict
    original_locals = dict(initial) if type(initial) is dict else None
    assert all(k not in (original_locals or {}) and k not in original_globals for k in wrapper_keys)
    assert pdg.EvaluationContext.evaluateCode('all(k not in globals() for k in ' + repr(wrapper_keys) + ')', False) is True
    owned_keys = wrapper_keys
    network = parent.createNode('topnet', name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(out / 'unused-local-work'))
    top = network.createNode('pythonscheduler', 'owned_scheduler')
    for key, code in {'onstart':'return True','onstop':'return True','onstartcook':'return True','onstopcook':'return True','ontick':'import pdg\nreturn pdg.tickResult.SchedulerReady'}.items():
        parm = top.parm(key)
        assert parm is not None
        parm.set(code)
    parm = network.parm('topscheduler')
    assert parm is not None
    parm.set(network.relativePathTo(top))
    top.parm('pdg_workingdir').set(str(out / 'owned-dispatch-work'))
    scheduler = top.getPDGNode()
    assert type(scheduler).__name__ == 'PythonScheduler'
    assert not scheduler.isCallbackServerRunning()
    processor = network.createNode('pythonprocessor', 'owned')
    processor.parm('generate').set('import sys\nsys.modules[' + repr(name) + '].exercise(item_holder, generation_type)')
    processor.cookWorkItems(block=True, generate_only=True)
    assert r['callbacks'] == 1 and len(r['observations']) == 2
    r['owned_work_item_count'] = len(processor.getPDGNode().workItems)
    assert r['owned_work_item_count'] == 2
    assert not scheduler.isCallbackServerRunning()
    r['no_callback_server_started'] = True
    r['implementation_sha256'] = hashlib.sha256(Path(pdg.__file__).read_bytes()).hexdigest()
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    try:
        if scheduler is not None:
            r['no_callback_server_at_cleanup'] = not scheduler.isCallbackServerRunning()
        if network is not None:
            network.destroy()
        assert sys.modules.get(name) is module
        del sys.modules[name]
        r['owned_module_removed'] = name not in sys.modules
        r['cleanup_preserved_scene'] = tuple(parent.children()) == before
        r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        for key in owned_keys:
            pdg.EvaluationContext.evaluateCode('globals().pop(' + repr(key) + ', None)', False)
            current = pdg.EvaluationContext.localDict()
            if type(current) is dict:
                current.pop(key, None)
            hou.expressionGlobals().pop(key, None)
        fresh = pdg.EvaluationContext.localDict()
        r['owned_keys_absent_fresh'] = all(key not in (fresh or {}) and key not in hou.expressionGlobals() and pdg.EvaluationContext.evaluateCode(repr(key) + ' not in globals()', False) is True for key in owned_keys)
        r['preexisting_local_identities_preserved'] = all(k in (fresh or {}) and fresh[k] is v for k,v in (original_locals or {}).items())
        r['preexisting_expression_globals_preserved'] = all(k in hou.expressionGlobals() and hou.expressionGlobals()[k] is v for k,v in original_globals.items())
        r['initial_none_restored_in_place'] = original_locals is not None
        r['owned_registry_entry_preserved_until_disposal'] = registered is None or registry.registeredType(pdg.registeredType.WorkItem, work_type) is registered
        r['registry_restored_in_place'] = False
        r['cleanup_boundary'] = 'UUID work-item registration persists only until normal isolated-child disposal; no private unregister. Explicit owned keys removal and preexisting identity preservation; initial None may become dictionary, normal isolated child disposal closes that limit.'
        r['complete'] = r['complete'] and all(r.get(k, False) for k in ['owned_registry_entry_preserved_until_disposal','owned_keys_absent_fresh','preexisting_local_identities_preserved','preexisting_expression_globals_preserved','no_callback_server_at_cleanup','owned_module_removed','cleanup_preserved_scene','cleanup_preserved_contexts'])
    except BaseException:
        r['cleanup_traceback'] = traceback.format_exc()
        r['complete'] = False
        traceback.print_exc()
    finally:
        signal.alarm(0)
        (out / 'native.json').write_text(json.dumps(r, indent=2) + '\n')
