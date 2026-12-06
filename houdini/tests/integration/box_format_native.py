"""Observe explicit native box format methods without interpreting their text."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg

def expired(signum, frame):
    raise TimeoutError('Formatting exercise exceeded 90 seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed': 0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
try:
    assert hou.applicationVersion() == (22, 0, 508)
    box = hou.BoundingBox(0., 1., 2., 4., 5., 6.)
    direct_str = box.__str__()
    direct_repr = box.__repr__()
    builtin_str = str(box)
    builtin_repr = repr(box)
    for name, value in [('__str__', direct_str), ('__repr__', direct_repr), ('str', builtin_str), ('repr', builtin_repr)]:
        assert type(value) is str and bool(value)
        r['observations'].append({'case': name, 'type': type(value).__name__, 'value': value})
    assert direct_str == builtin_str and direct_repr == builtin_repr
    r['direct_builtin_pairs_match'] = True
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    signal.alarm(0)
    r['cleanup_preserved_scene'] = tuple(parent.children()) == before
    r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    r['complete'] = r['complete'] and r['cleanup_preserved_scene'] and r['cleanup_preserved_contexts']
    (out / 'native.json').write_text(json.dumps(r, indent=2) + '\n')
