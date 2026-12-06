"""Finite geometry counts, lookups, bounds and nearest-point contracts."""
import hashlib
import json
import math
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg


def expired(signum, frame):
    raise TimeoutError('Geometry queries exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0, 'existing_signature_improvements': 0,
          'target_invocation_gates_total': 22}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(method, observed):
    result['methods'].append({'historical_identity': 'hou.Geometry.' + method,
                              'gate_passed': True, 'observed': observed})


def box(value, low, high):
    assert isinstance(value, hou.BoundingBox)
    for observed, expected in ((tuple(value.minvec()), low), (tuple(value.maxvec()), high)):
        assert all(math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)
                   for a, b in zip(observed, expected))
    return {'min': list(low), 'max': list(high)}


def prim_numbers(values):
    assert all(isinstance(value, hou.Prim) for value in values)
    return sorted(value.number() for value in values)


def record_nearest(label, value):
    row = {'label': label, 'result_type': type(value).__name__,
           'is_none': value is None}
    if type(value) is tuple:
        row['item_types'] = [type(item).__name__ for item in value]
        row['numbers'] = [item.number() if isinstance(item, hou.Point) else None for item in value]
    result.setdefault('nearest_points_observations', []).append(row)


try:
    assert hou.applicationVersion() == (22, 0, 508)
    geometry = hou.Geometry()
    empty = hou.Geometry()
    coordinates = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0),
                   (0.0, 3.0, 0.0), (0.5, 0.5, 0.0)]
    points = list(geometry.createPoints(coordinates))
    primitive = geometry.createPolygon()
    vertices = [primitive.addVertex(point) for point in points[:3]]
    assert geometry.attribType() == hou.attribType.Global
    gate('attribType', {'owner': 'Global'})
    assert geometry.isValid() is True and empty.isValid() is True
    gate('isValid', {'owned_populated_and_empty': True})
    assert geometry.isReadOnly() is False and empty.isReadOnly() is False
    gate('isReadOnly', {'owned_populated_and_empty': False})
    for method, expected in [('pointCount', 4), ('primCount', 1), ('vertexCount', 3), ('countUnusedPoints', 1)]:
        value = getattr(geometry, method)()
        assert type(value) is int and value == expected
        assert getattr(empty, method)() == 0
        gate(method, {'populated': expected, 'empty': 0})
    for index, point in enumerate(points):
        value = geometry.point(index)
        assert isinstance(value, hou.Point) and value == point
    assert geometry.point(100) is None and empty.point(0) is None
    gate('point', {'all_present_handles': True, 'missing_none': True})
    value = geometry.prim(0)
    assert isinstance(value, hou.Prim) and value == primitive
    assert geometry.prim(100) is None and empty.prim(0) is None
    gate('prim', {'present_handle': True, 'missing_none': True})
    for vertex in vertices:
        value = geometry.vertex(vertex.linearNumber())
        assert isinstance(value, hou.Vertex) and value == vertex
    assert geometry.vertex(100) is None and empty.vertex(0) is None
    gate('vertex', {'linear_index_handles': True, 'missing_none': True})
    values = geometry.prims()
    assert type(values) is tuple and prim_numbers(values) == [0] and empty.prims() == ()
    gate('prims', {'owned_numbers': [0], 'empty_tuple': True})
    assert prim_numbers(list(geometry.iterPrims())) == [0] and list(empty.iterPrims()) == []
    gate('iterPrims', {'consumed_once': True, 'owned_numbers': [0], 'empty': True})
    for method in ('primsOfType', 'iterPrimsOfType'):
        selected = getattr(geometry, method)(hou.primType.Polygon)
        absent = getattr(geometry, method)(hou.primType.Volume)
        if method == 'primsOfType':
            assert type(selected) is tuple and type(absent) is tuple
        assert prim_numbers(list(selected)) == [0] and list(absent) == []
        gate(method, {'polygon': [0], 'volume': [], 'iterator_consumed_once': method.startswith('iter')})
    for method in ('containsPrimType', 'countPrimType'):
        wanted_type = bool if method == 'containsPrimType' else int
        for selector, expected in [(hou.primType.Polygon, 1), ('Poly', 1), (hou.primType.Volume, 0)]:
            value = getattr(geometry, method)(selector)
            assert type(value) is wanted_type and value == wanted_type(expected)
            assert getattr(empty, method)(selector) == wanted_type(0)
        gate(method, {'polygon_enum_and_name': 1, 'volume_enum': 0, 'empty': 0})
    gate('boundingBox', box(geometry.boundingBox(), (0.0, 0.0, 0.0), (2.0, 3.0, 0.0)))
    point_all = box(geometry.pointBoundingBox(''), (0.0, 0.0, 0.0), (2.0, 3.0, 0.0))
    point_subset = box(geometry.pointBoundingBox('0 1'), (0.0, 0.0, 0.0), (2.0, 0.0, 0.0))
    gate('pointBoundingBox', {'blank_pattern': point_all, 'selected_pattern': point_subset})
    prim_all = box(geometry.primBoundingBox(''), (0.0, 0.0, 0.0), (2.0, 3.0, 0.0))
    prim_subset = box(geometry.primBoundingBox('0'), (0.0, 0.0, 0.0), (2.0, 3.0, 0.0))
    gate('primBoundingBox', {'blank_pattern': prim_all, 'selected_pattern': prim_subset})
    edge = geometry.findEdge(points[0], points[1])
    assert isinstance(edge, hou.Edge) and sorted(value.number() for value in edge.points()) == [0, 1]
    assert geometry.findEdge(points[0], points[3]) is None
    gate('findEdge', {'present_endpoints': [0, 1], 'isolated_pair_none': True})
    query = (0.01, 0.01, 0.0)
    assert geometry.nearestPoint(query) == points[0]
    assert geometry.nearestPoint(query, ptgroup='1', max_radius=10.0) == points[1]
    assert geometry.nearestPoint(query, max_radius=0.001) is None
    assert empty.nearestPoint(query) is None
    gate('nearestPoint', {'nearest': 0, 'selected_pattern': 1, 'radius_and_empty_none': True})
    nearest = geometry.nearestPoints(query, 2)
    record_nearest('nearest_two', nearest)
    restricted = geometry.nearestPoints(query, 2, ptgroup='1 2', max_radius=10.0)
    record_nearest('selected_pattern', restricted)
    filtered = geometry.nearestPoints(query, 2, max_radius=0.001)
    record_nearest('radius_filtered', filtered)
    empty_result = empty.nearestPoints(query, 2)
    record_nearest('empty_geometry', empty_result)
    for value in (nearest, restricted, filtered, empty_result):
        assert type(value) is tuple and all(isinstance(item, hou.Point) for item in value)
    assert sorted(value.number() for value in nearest) == [0, 3]
    assert sorted(value.number() for value in restricted) == [1, 2]
    assert filtered == () and empty_result == ()
    gate('nearestPoints', {'nearest_two_unordered': [0, 3], 'selected_pattern': [1, 2],
                           'radius_filtered_and_empty': 'empty tuple',
                           'sdk_empty_none_text': 'does not match these runtime observations'})
    assert [tuple(point.position()) for point in geometry.points()] == coordinates
    assert [value.point().number() for value in primitive.vertices()] == [0, 1, 2]
    assert len(geometry.prims()) == 1 and empty.pointCount() == empty.primCount() == 0
    result['owned_topology_preserved'] = True
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 22
    result['complete'] = result['target_invocation_gates_passed'] == 22
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    result['target_invocation_gates_passed'] = len(result['methods'])
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
