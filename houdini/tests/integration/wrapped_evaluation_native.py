"""Evaluate fixed owned scheduler code and remove owned local/wrapper entries."""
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

def expired(signum, frame):
    raise TimeoutError('Wrapped evaluation exceeded 90 seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed': 0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
name = 'typing_wrapped_' + uuid.uuid4().hex
input_key = name + '_value'
wrapper_keys = [name + '_' + str(i) + 'Wrap' for i in range(5)]
network = None
original = None
original_captured = False
original_globals = dict(hou.expressionGlobals())
scheduler = None
class ProbeValue:
    pass
try:
    assert hou.applicationVersion() == (22, 0, 508)
    initial = pdg.EvaluationContext.localDict()
    assert initial is None or type(initial) is dict
    original = dict(initial) if type(initial) is dict else None
    original_captured = True
    network = parent.createNode('topnet', name)
    top = network.createNode('pythonscheduler', name + '_scheduler')
    parm = top.parm('onschedule')
    assert parm is not None
    parm.set('return ' + input_key)
    scheduler = top.getPDGNode()
    assert type(scheduler).__name__ == 'PythonScheduler'
    implementation = Path(scheduler.evaluateWrapped.__func__.__code__.co_filename)
    r['implementation_sha256'] = hashlib.sha256(implementation.read_bytes()).hexdigest()
    r['scheduler_type'] = type(scheduler).__module__ + '.' + type(scheduler).__qualname__
    assert not scheduler.isCallbackServerRunning()
    port = scheduler['onschedule']
    assert isinstance(port, pdg.Port)
    assert port.expression(0) == 'return ' + input_key
    values = [7, 'checked', {'answer': 23}, None, ProbeValue()]
    for index, value in enumerate(values):
        actual = scheduler.evaluateWrapped(port, name + '_' + str(index), {input_key: value})
        assert type(actual) is type(value) and actual is value
        r['observations'].append({'case': index, 'type': type(actual).__name__, 'same_object': True, **({'value': actual} if type(actual) in (int, str, dict) or actual is None else {})})
        assert not scheduler.isCallbackServerRunning()
    r['no_callback_server_started'] = True
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    try:
        # The SDK's setDict({}) does not clear the dictionary. Remove only owned keys.
        for key in [input_key, *wrapper_keys]:
            pdg.EvaluationContext.evaluateCode('globals().pop(' + repr(key) + ', None)', False)
            current = pdg.EvaluationContext.localDict()
            if type(current) is dict:
                current.pop(key, None)
            hou.expressionGlobals().pop(key, None)
        fresh = pdg.EvaluationContext.localDict()
        expected = original or {}
        assert fresh is None or type(fresh) is dict
        r['owned_keys_absent_fresh'] = all(key not in (fresh or {}) and key not in hou.expressionGlobals() and pdg.EvaluationContext.evaluateCode(repr(key) + ' not in globals()', False) is True for key in [input_key, *wrapper_keys])
        r['preexisting_local_identities_preserved'] = original_captured and all(k in (fresh or {}) and fresh[k] is v for k, v in expected.items())
        globals_now = hou.expressionGlobals()
        r['preexisting_expression_globals_preserved'] = all(k in globals_now and globals_now[k] is v for k, v in original_globals.items())
        r['initial_none_restored_in_place'] = original is not None
        r['cleanup_boundary'] = 'Explicit owned-key removal/fresh readbacks and preexisting-entry preservation; initial None may become dictionary, isolated normal child disposal closes that limit.'
        if scheduler is not None:
            r['no_callback_server_at_cleanup'] = not scheduler.isCallbackServerRunning()
        if network is not None:
            network.destroy()
        r['cleanup_preserved_scene'] = tuple(parent.children()) == before
        r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        r['complete'] = r['complete'] and all(r.get(k, False) for k in ['owned_keys_absent_fresh','preexisting_local_identities_preserved','preexisting_expression_globals_preserved','no_callback_server_at_cleanup','cleanup_preserved_scene','cleanup_preserved_contexts'])
    except BaseException as error:
        r['cleanup_error'] = type(error).__name__
        r['cleanup_traceback'] = traceback.format_exc()
        r['complete'] = False
        traceback.print_exc()
    finally:
        signal.alarm(0)
        (out / 'native.json').write_text(json.dumps(r, indent=2) + '\n')
