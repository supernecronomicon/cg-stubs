"""Read and mutate numeric vector coordinates and use scalar arithmetic."""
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
    raise TimeoutError('Vector exercise exceeded 90 seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed': 0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
try:
    assert hou.applicationVersion() == (22, 0, 508)
    default = hou.Vector3()
    a = hou.Vector3((1., 2., 3.))
    b = hou.Vector3(3., 2., 1.)
    assert tuple(default) == (0., 0., 0.)
    assert isinstance(a, hou.Vector3) and isinstance(b, hou.Vector3)
    assert type(len(a)) is int and len(a) == 3
    indexed = [a[i] for i in range(3)]
    components = [a.x(), a.y(), a.z()]
    assert indexed == [1., 2., 3.] and components == indexed
    assert all(type(v) is float for v in indexed + components)
    r['observations'].append({'case': 'construct/index/components', 'default': tuple(default), 'a': tuple(a), 'b': tuple(b), 'length': len(a), 'indexed': indexed, 'components': components})
    operations = [('__add__', a+b, (4., 4., 4.)), ('__sub__', a-b, (-2., 0., 2.)), ('__neg__', -a, (-1., -2., -3.)), ('__mul__', a*2., (2., 4., 6.)), ('__rmul__', 2.*a, (2., 4., 6.)), ('__truediv__', a/2., (.5, 1., 1.5))]
    for name, value, expected in operations:
        assert isinstance(value, hou.Vector3) and tuple(value) == expected
        r['observations'].append({'case': name, 'type': type(value).__name__, 'coordinates': tuple(value)})
    a[1] = 8.
    assert tuple(a) == (1., 8., 3.) and a[1] == 8.
    assert a.setTo((4., 5., 6.)) is None
    assert tuple(a) == (4., 5., 6.)
    r['observations'].append({'case': 'index mutation/setTo', 'after_index_write': (1., 8., 3.), 'after_setTo': tuple(a)})
    try:
        a[0] = 'not numeric'
    except TypeError as error:
        r['nonnumeric_mutation_exception'] = type(error).__name__
    else:
        raise AssertionError('Nonnumeric vector mutation accepted')
    try:
        a.setTo((1., 2.))
    except hou.InvalidSize as error:
        r['wrong_length_exception'] = type(error).__name__
    else:
        raise AssertionError('Wrong-length vector setTo accepted')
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
