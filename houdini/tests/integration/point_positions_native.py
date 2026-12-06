"""Exercise eight existing point creation/position owners in owned memory."""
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
    raise TimeoutError("Point workflow exceeded90seconds")
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed':0}
parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
try:
    assert hou.applicationVersion() == (22,0,508)
    geometry = hou.Geometry()
    first = geometry.createPoint()
    assert isinstance(first, hou.Point)
    assert first.setPosition((1.0,2.0,3.0)) is None
    created = geometry.createPoints([(4.0,5.0,6.0),(7.0,8.0,9.0)])
    assert type(created) is tuple and len(created)==2 and all(isinstance(p,hou.Point) for p in created)
    all_points = geometry.points()
    iterated = tuple(geometry.iterPoints())
    assert type(all_points) is tuple and len(all_points)==3
    numbers = [p.number() for p in all_points]
    assert numbers == [0,1,2] and [p.number() for p in iterated] == numbers
    positions = [tuple(p.position()) for p in all_points]
    assert all(isinstance(p.position(),hou.Vector3) for p in all_points)
    assert positions == [(1.0,2.0,3.0),(4.0,5.0,6.0),(7.0,8.0,9.0)]
    assert [tuple(p.position()) for p in iterated] == positions
    assert [p.number() for p in created] == [1,2]
    owner = first.geometry()
    assert isinstance(owner,hou.Geometry)
    first.setPosition((10.0,20.0,30.0))
    assert [tuple(p.position()) for p in owner.points()] == [(10.0,20.0,30.0),(4.0,5.0,6.0),(7.0,8.0,9.0)]
    r['observations'] = [{'case':'createPoint','type':type(first).__name__}, {'case':'createPoints','returned_type':type(created).__name__,'numbers':[p.number() for p in created]}, {'case':'points and iterPoints','numbers':numbers,'positions':positions,'matching_order':True}, {'case':'point geometry and position edit','geometry_type':type(owner).__name__,'live_readback':tuple(owner.points()[0].position())}]
    try:
        first.setPosition('typing_not_numeric')
    except TypeError as error:
        r['nonnumeric_exception'] = type(error).__name__
    else:
        raise AssertionError('nonnumeric position accepted')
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
    (out / 'native.json').write_text(json.dumps(r,indent=2) + '\n')
