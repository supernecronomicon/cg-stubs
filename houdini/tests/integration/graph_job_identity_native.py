"""Read the actual quiet graph-helper job identity without submitting a job."""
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
import pdg.scheduler
import os

def expired(signum, frame):
    raise TimeoutError('Wrapped evaluation exceeded 90 seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed': 0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
name = 'typing_graphjob_' + uuid.uuid4().hex
input_key = name + '_value'
wrapper_keys = ['submitAsJobWrap', 'self', 'graph_file', 'node_path']
network = None
original = None
original_captured = False
original_globals = dict(hou.expressionGlobals())
scheduler = None
owned_keys = []
owned_attributes = []
class ProbeValue:
    pass
try:
    assert hou.applicationVersion() == (22, 0, 508)
    initial = pdg.EvaluationContext.localDict()
    assert initial is None or type(initial) is dict
    original = dict(initial) if type(initial) is dict else None
    original_captured = True
    candidate_keys = [input_key, *wrapper_keys]
    assert all(k not in (original or {}) and k not in original_globals for k in candidate_keys)
    assert pdg.EvaluationContext.evaluateCode(repr(candidate_keys) + ' and all(k not in globals() for k in ' + repr(candidate_keys) + ')', False) is True
    owned_keys = candidate_keys
    network = parent.createNode('topnet', name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(out / 'owned-graph-work'))
    display = network.createNode('pythonprocessor', name + '_display')
    display.setDisplayFlag(True)
    top = network.createNode('pythonscheduler', name + '_scheduler')
    code = 'self.' + input_key + ' = {"answer": 23}\nself.' + input_key + '_seen = (graph_file, node_path, self)\nreturn (None, self.' + input_key + ')'
    parm = top.parm('submitasjob')
    assert parm is not None
    parm.set(code)
    scheduler = top.getPDGNode()
    assert type(scheduler).__name__ == 'PythonScheduler'
    assert not hasattr(scheduler, input_key) and not hasattr(scheduler, input_key + '_seen')
    owned_attributes = [input_key, input_key + '_seen']
    assert not scheduler.isCallbackServerRunning()
    expected_graph_file = os.path.basename(hou.text.expandString('$HIPFILE'))
    actual = pdg.scheduler.submitGraphAsJob({}, top, 'Owned typing scheduler', quiet=True)
    actual_scheduler = top.getPDGNode()
    assert actual_scheduler is scheduler
    identity = getattr(scheduler, input_key)
    delivered = getattr(scheduler, input_key + '_seen')
    assert delivered[0] == expected_graph_file and delivered[1] == network.path() and delivered[2] is scheduler
    assert type(actual) is tuple and actual[0] is None and actual[1] is identity
    assert type(identity) is dict and identity == {'answer': 23}
    assert not scheduler.isCallbackServerRunning()
    assert len(display.getPDGNode().workItems) == 0
    r['observations'] = [{'case': 'actual quiet helper forwarding', 'uri': None, 'identity_type': type(identity).__name__, 'identity_value': identity, 'same_identity': True, 'supplied_graph_file': delivered[0], 'supplied_network_path': delivered[1], 'same_actual_scheduler': True, 'display_work_items': 0}]
    r['implementation_sha256'] = hashlib.sha256(Path(pdg.scheduler.__file__).read_bytes()).hexdigest()
    r['callback_implementation_sha256'] = hashlib.sha256(Path(scheduler.submitAsJob.__func__.__code__.co_filename).read_bytes()).hexdigest()
    r['quiet_true_no_ui_or_hip_save'] = True
    r['tops_only_setup_not_work_item_cooking'] = True
    r['owned_callback_only_no_job_submission'] = True
    r['no_callback_server_started'] = True
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    try:
        # The SDK's setDict({}) does not clear the dictionary. Remove only owned keys.
        for key in owned_keys:
            pdg.EvaluationContext.evaluateCode('globals().pop(' + repr(key) + ', None)', False)
            current = pdg.EvaluationContext.localDict()
            if type(current) is dict:
                current.pop(key, None)
            hou.expressionGlobals().pop(key, None)
        fresh = pdg.EvaluationContext.localDict()
        expected = original or {}
        assert fresh is None or type(fresh) is dict
        r['owned_keys_absent_fresh'] = all(key not in (fresh or {}) and key not in hou.expressionGlobals() and pdg.EvaluationContext.evaluateCode(repr(key) + ' not in globals()', False) is True for key in owned_keys)
        r['preexisting_local_identities_preserved'] = original_captured and all(k in (fresh or {}) and fresh[k] is v for k, v in expected.items())
        globals_now = hou.expressionGlobals()
        r['preexisting_expression_globals_preserved'] = all(k in globals_now and globals_now[k] is v for k, v in original_globals.items())
        r['initial_none_restored_in_place'] = original is not None
        r['cleanup_boundary'] = 'Explicit owned-key removal/fresh readbacks and preexisting-entry preservation; initial None may become dictionary, isolated normal child disposal closes that limit.'
        if scheduler is not None:
            for attribute in owned_attributes:
                if hasattr(scheduler, attribute):
                    delattr(scheduler, attribute)
            r['owned_attribute_absent'] = all(not hasattr(scheduler, attribute) for attribute in owned_attributes)
            r['no_callback_server_at_cleanup'] = not scheduler.isCallbackServerRunning()
        if network is not None:
            network.destroy()
        r['cleanup_preserved_scene'] = tuple(parent.children()) == before
        r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        r['complete'] = r['complete'] and all(r.get(k, False) for k in ['owned_attribute_absent','owned_keys_absent_fresh','preexisting_local_identities_preserved','preexisting_expression_globals_preserved','no_callback_server_at_cleanup','cleanup_preserved_scene','cleanup_preserved_contexts'])
    except BaseException as error:
        r['cleanup_error'] = type(error).__name__
        r['cleanup_traceback'] = traceback.format_exc()
        r['complete'] = False
        traceback.print_exc()
    finally:
        signal.alarm(0)
        (out / 'native.json').write_text(json.dumps(r, indent=2) + '\n')
