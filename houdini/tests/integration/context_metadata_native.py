"""Read actual graph-context metadata using scheduler-qualified keys."""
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
    raise TimeoutError("Scheduler metadata exercise exceeded90seconds")
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed':0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
name = 'typing_metadata_' + uuid.uuid4().hex
network = None
scheduler = None
keys = []
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', name)
    top = network.node('localscheduler')
    top.parm('pdg_workingdir').set(str(out / 'metadata-work'))
    scheduler = top.getPDGNode()
    assert isinstance(scheduler, pdg.SchedulerBase) or isinstance(scheduler, pdg.PyScheduler)
    r['scheduler_type'] = type(scheduler).__module__ + '.' + type(scheduler).__qualname__
    context = scheduler.context
    assert isinstance(context, pdg.GraphContext)
    r['context_type'] = type(context).__name__
    for index, payload in enumerate([{'number':7}, {'text':'checked'}, {'name':name, 'pid':0, 'host':'localhost', 'port':0}]):
        key = name + '_' + str(index)
        keys.append(key)
        assert scheduler.getSharedServerInfo(key) is None
        result = scheduler.setSharedServerInfo(key, payload)
        actual = context.getSharedServerInfo(result)
        r['observations'].append({'case':index, 'payload':payload, 'setter_type':type(result).__name__, 'setter_result':result, 'readback':actual})
        assert type(result) is str and actual == payload
        assert context.getSharedServerInfo(name + '_missing') is None
        scheduler.clearSharedServerInfo(key)
        assert scheduler.getSharedServerInfo(key) is None
        assert context.getSharedServerInfo(result) is None
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    if scheduler is not None:
        for key in keys:
            scheduler.clearSharedServerInfo(key)
        r['owned_metadata_cleared'] = all(scheduler.getSharedServerInfo(key) is None for key in keys)
    if network is not None:
        network.destroy()
    signal.alarm(0)
    r['cleanup_preserved_scene'] = tuple(parent.children()) == before
    r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    r['complete'] = r['complete'] and r.get('owned_metadata_cleared', False) and r['cleanup_preserved_scene'] and r['cleanup_preserved_contexts']
    (out / 'native.json').write_text(json.dumps(r,indent=2) + '\n')
