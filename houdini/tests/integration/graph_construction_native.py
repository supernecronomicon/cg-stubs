"""Observe actual owned graph constructor callbacks and opaque argument forwarding."""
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
from pdg.processor import PyProcessor
from pdg.scheduler import PyScheduler

def expired(signum, frame):
    raise TimeoutError('Graph constructor exercise exceeded 90 seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed': 0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
name = 'typing_graphconstruct_' + uuid.uuid4().hex
node_type = name + '_node'
scheduler_type = name + '_scheduler'
registry = pdg.TypeRegistry.types()
builtins = [(pdg.registeredType.Node, 'pythonprocessor'), (pdg.registeredType.Scheduler, 'localscheduler')]
original_builtins = [registry.registeredType(kind, key) for kind, key in builtins]
network = None
registered = []
class ProbeValue:
    pass
class OwnedNode(PyProcessor):
    @classmethod
    def templateName(cls):
        return node_type + '_template'
    @classmethod
    def templateBody(cls):
        return json.dumps({'name': cls.templateName(), 'dataType': 'genericdata', 'parameters': []})
    def __init__(self, node, *args, **kwargs):
        PyProcessor.__init__(self, node)
        self.received = (args, kwargs)
class OwnedScheduler(PyScheduler):
    @classmethod
    def templateName(cls):
        return scheduler_type + '_template'
    @classmethod
    def templateBody(cls):
        return json.dumps({'name': cls.templateName(), 'parameters': []})
    def __init__(self, scheduler, scheduler_name, *args, **kwargs):
        PyScheduler.__init__(self, scheduler, scheduler_name)
        self.received = (args, kwargs)
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert registry.registeredType(pdg.registeredType.Node, node_type) is None
    assert registry.registeredType(pdg.registeredType.Scheduler, scheduler_type) is None
    node_definition = registry.registerNode(OwnedNode, pdg.nodeType.Processor, name=node_type, label='Owned typing node')
    registered.append((pdg.registeredType.Node, node_type, node_definition))
    scheduler_definition = registry.registerScheduler(OwnedScheduler, name=scheduler_type, label='Owned typing scheduler')
    registered.append((pdg.registeredType.Scheduler, scheduler_type, scheduler_definition))
    network = parent.createNode('topnet', name)
    local_top = network.node('localscheduler')
    local_top.parm('pdg_workingdir').set(str(out / 'unused-local-work'))
    local = local_top.getPDGNode()
    assert not local.isCallbackServerRunning()
    context = local.context
    dictionary = {'answer': 23}
    custom = ProbeValue()
    node = context.addNode(node_type, name + '_instance', dictionary, named=custom)
    scheduler = context.addScheduler(scheduler_type, name + '_instance_scheduler', custom, named=dictionary)
    assert isinstance(node, OwnedNode) and isinstance(node, PyNode)
    assert not isinstance(node, pdg.Node) and isinstance(node._cpp_object, pdg.Node)
    assert isinstance(scheduler, OwnedScheduler) and isinstance(scheduler, pdg.PyScheduler)
    assert not isinstance(scheduler, pdg.SchedulerBase) and isinstance(scheduler._cpp_object, pdg.SchedulerBase)
    assert node.received[0] == (dictionary,) and node.received[0][0] is dictionary and node.received[1]['named'] is custom
    assert scheduler.received[0] == (custom,) and scheduler.received[0][0] is custom and scheduler.received[1]['named'] is dictionary
    for label, value in [('addNode', node), ('addScheduler', scheduler)]:
        r['observations'].append({'case': label, 'return_class': type(value).__name__, 'backing_class': type(value._cpp_object).__name__, 'returned_callback_not_native': True, 'positional_keyword_identity_preserved': True})
    assert len(node._cpp_object.workItems) == 0
    assert not local.isCallbackServerRunning()
    r['no_graph_cook_jobs_or_server'] = True
    r['implementation_sha256'] = hashlib.sha256(Path(pdg.context.__file__).read_bytes()).hexdigest()
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    try:
        if network is not None:
            network.destroy()
        r['cleanup_preserved_scene'] = tuple(parent.children()) == before
        r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        r['preexisting_builtin_registry_definitions_preserved'] = all(registry.registeredType(kind, key) is old for (kind,key),old in zip(builtins, original_builtins))
        r['owned_registry_entries_only'] = all(registry.registeredType(kind, key) is definition for kind,key,definition in registered)
        r['owned_registration_count'] = len(registered)
        r['registry_restored_in_place'] = False
        r['cleanup_boundary'] = 'Owned graph instances/network destroyed; UUID custom registry entries persist only until normal isolated-child disposal. No private unregister or in-process registry restoration claim.'
        r['complete'] = r['complete'] and all(r.get(k,False) for k in ['cleanup_preserved_scene','cleanup_preserved_contexts','preexisting_builtin_registry_definitions_preserved','owned_registry_entries_only'])
    except BaseException:
        r['cleanup_traceback'] = traceback.format_exc()
        r['complete'] = False
        traceback.print_exc()
    finally:
        signal.alarm(0)
        (out / 'native.json').write_text(json.dumps(r,indent=2) + '\n')
