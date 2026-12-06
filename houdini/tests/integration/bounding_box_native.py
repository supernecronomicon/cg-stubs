"""Observe nine already typed box owners in isolated numeric objects."""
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
    raise TimeoutError('Box exercise exceeded 90 seconds')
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
    default = hou.BoundingBox()
    assert isinstance(box, hou.BoundingBox) and isinstance(default, hou.BoundingBox)
    assert default.setTo((0., 1., 2., 4., 5., 6.)) is None
    for name, expected in [('minvec', (0., 1., 2.)), ('maxvec', (4., 5., 6.)), ('sizevec', (4., 4., 4.)), ('center', (2., 3., 4.))]:
        value = getattr(default, name)()
        assert isinstance(value, hou.Vector3) and tuple(value) == expected
        assert tuple(getattr(box, name)()) == expected
        r['observations'].append({'case': name, 'type': type(value).__name__, 'coordinates': tuple(value)})
    valid = box.isValid()
    inside = box.contains((2., 3., 4.))
    outside = box.contains((10., 3., 4.))
    assert type(valid) is bool and valid
    assert type(inside) is bool and inside
    assert type(outside) is bool and not outside
    r['observations'].append({'case': 'validity and containment', 'valid': valid, 'inside': inside, 'outside': outside})
    assert box.enlargeToContain((-2., 8., 3.)) is None
    assert tuple(box.minvec()) == (-2., 1., 2.) and tuple(box.maxvec()) == (4., 8., 6.)
    r['observations'].append({'case': 'enlarge point', 'minimum': tuple(box.minvec()), 'maximum': tuple(box.maxvec())})
    other = hou.BoundingBox(-3., 0., -1., 6., 9., 10.)
    assert box.enlargeToContain(other) is None
    assert tuple(box.minvec()) == (-3., 0., -1.) and tuple(box.maxvec()) == (6., 9., 10.)
    r['observations'].append({'case': 'enlarge box', 'minimum': tuple(box.minvec()), 'maximum': tuple(box.maxvec())})
    try:
        box.setTo((1., 2., 3.))
    except hou.InvalidSize as error:
        r['wrong_length_exception'] = type(error).__name__
    else:
        raise AssertionError('Wrong length setTo accepted')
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
