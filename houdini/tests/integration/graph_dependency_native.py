"""Construct/read/remove an actual owned File dependency without resolving a file."""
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
from pdg.node import PyNode

def expired(signum, frame):
    raise TimeoutError('Graph dependency exercise exceeded 90 seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed': 0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
name = 'typing_graphdep_' + uuid.uuid4().hex
key = str(out / (name + '_not_created'))
network = None
context = None
node_name = None
owned_key = False
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert not Path(key).exists()
    network = parent.createNode('topnet', name)
    top = network.node('localscheduler')
    top.parm('pdg_workingdir').set(str(out / 'unused-local-work'))
    local = top.getPDGNode()
    assert not local.isCallbackServerRunning()
    processor = network.createNode('pythonprocessor', 'owned')
    callback = processor.getPDGNode()
    raw = callback._cpp_object
    context = raw.context
    node_name = raw.name
    assert context.graph.dependencyForKey(key) is None
    owned_key = True
    value = context.addDependency('File', node_name, key)
    assert isinstance(value, pdg.Dependency)
    assert value.key == key
    independent = context.graph.dependencyForKey(key)
    assert independent is value
    attached = value.nodes
    assert type(attached) is list and len(attached) == 1
    assert attached[0] is callback and isinstance(attached[0], PyNode)
    assert not isinstance(attached[0], pdg.Node) and attached[0]._cpp_object is raw
    r['dependency_nodes_property'] = {'container_type':'list','element_type':type(attached[0]).__name__,'same_callback_identity':True,'callback_not_native_node':True,'same_native_backing':True}
    r['observations'].append({'case':'actual File construction','return_type':type(value).__name__,'key_matches':True,'independent_readback_same_identity':True,'owned_node_attached':True})
    assert context.removeDependency(node_name, key) is True
    assert context.graph.dependencyForKey(key) is None
    r['actual_removal_absent_readback'] = True
    assert not Path(key).exists()
    assert len(raw.workItems) == 0
    assert not local.isCallbackServerRunning()
    r['no_graph_cook_job_server_or_file_resolution'] = True
    r['implementation_sha256'] = hashlib.sha256(Path(pdg.context.__file__).read_bytes()).hexdigest()
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    try:
        if owned_key and context is not None:
            if context.graph.dependencyForKey(key) is not None:
                context.removeDependency(node_name, key)
            r['owned_dependency_absent'] = context.graph.dependencyForKey(key) is None
        if network is not None:
            network.destroy()
        r['owned_path_not_created'] = not Path(key).exists()
        r['cleanup_preserved_scene'] = tuple(parent.children()) == before
        r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        r['complete'] = r['complete'] and all(r.get(k,False) for k in ['owned_dependency_absent','owned_path_not_created','cleanup_preserved_scene','cleanup_preserved_contexts'])
    except BaseException:
        r['cleanup_traceback'] = traceback.format_exc()
        r['complete'] = False
        traceback.print_exc()
    finally:
        signal.alarm(0)
        (out / 'native.json').write_text(json.dumps(r,indent=2) + '\n')
