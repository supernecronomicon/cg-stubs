"""Read point, vertex and edge adjacency on one owned in-memory detail."""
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
    raise TimeoutError('Geometry adjacency exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0, 'existing_signature_improvements': 0,
          'target_invocation_gates_total': 14}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(identity, observed):
    result['methods'].append({'historical_identity': identity, 'gate_passed': True,
                              'observed': observed})


try:
    assert hou.applicationVersion() == (22, 0, 508)
    coordinates = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                   (0.0, 0.0, 1.0), (2.0, 2.0, 2.0)]
    topology = [(0, 1, 2), (0, 2, 3)]
    geometry = hou.Geometry()
    points = list(geometry.createPoints(coordinates))
    primitives = []
    vertices = []
    for indices in topology:
        primitive = geometry.createPolygon()
        row = [primitive.addVertex(points[index]) for index in indices]
        primitives.append(primitive)
        vertices.append(row)
    expected_vertices = {i: [(p, v) for p, indices in enumerate(topology)
                             for v, index in enumerate(indices) if index == i]
                         for i in range(len(points))}
    point_vertex_rows = []
    point_prim_rows = []
    for i, point in enumerate(points):
        assert point.attribType() == hou.attribType.Point
        observed_vertices = point.vertices()
        assert type(observed_vertices) is tuple
        assert all(isinstance(value, hou.Vertex) for value in observed_vertices)
        pairs = sorted((value.prim().number(), value.number()) for value in observed_vertices)
        assert pairs == expected_vertices[i]
        point_vertex_rows.append(pairs)
        observed_prims = point.prims()
        assert type(observed_prims) is tuple
        assert all(isinstance(value, hou.Prim) for value in observed_prims)
        numbers = sorted(value.number() for value in observed_prims)
        assert numbers == sorted({p for p, _ in expected_vertices[i]})
        point_prim_rows.append(numbers)
    gate('hou.Point.attribType', {'all_points': 'Point'})
    gate('hou.Point.vertices', {'adjacency': point_vertex_rows, 'isolated_empty': True})
    gate('hou.Point.prims', {'adjacency': point_prim_rows, 'isolated_empty': True})
    linear = []
    for p, row in enumerate(vertices):
        for v, vertex in enumerate(row):
            owner = vertex.geometry()
            assert isinstance(owner, hou.Geometry)
            assert [tuple(value.position()) for value in owner.points()] == coordinates
            assert len(owner.prims()) == len(topology)
            assert isinstance(vertex.prim(), hou.Prim) and vertex.prim() == primitives[p]
            assert isinstance(vertex.point(), hou.Point) and vertex.point() == points[topology[p][v]]
            assert type(vertex.number()) is int and vertex.number() == v
            value = vertex.linearNumber()
            assert type(value) is int
            linear.append(value)
            assert vertex.attribType() == hou.attribType.Vertex
    assert sorted(linear) == list(range(sum(map(len, topology))))
    for name, observed in [('geometry', {'owned_coordinates_and_primitive_count': True}),
                           ('prim', {'matches_input_topology': True}),
                           ('point', {'matches_input_topology': True}),
                           ('number', {'local_numbers_match': True}),
                           ('linearNumber', {'unique_contiguous': linear}),
                           ('attribType', {'all_vertices': 'Vertex'})]:
        gate('hou.Vertex.' + name, observed)
    edges = []
    for a, b in [(0, 2), (1, 2)]:
        edge = geometry.findEdge(points[a], points[b])
        assert isinstance(edge, hou.Edge)
        owner = edge.geometry()
        assert isinstance(owner, hou.Geometry)
        assert [tuple(value.position()) for value in owner.points()] == coordinates
        assert len(owner.prims()) == len(topology)
        endpoints = edge.points()
        assert type(endpoints) is tuple and all(isinstance(value, hou.Point) for value in endpoints)
        assert sorted(value.number() for value in endpoints) == sorted((a, b))
        identifier = edge.edgeId()
        assert type(identifier) is str and identifier in (f'p{a}-{b}', f'p{b}-{a}')
        length = edge.length()
        expected_length = math.dist(coordinates[a], coordinates[b])
        result.setdefault('edge_length_observations', []).append({
            'endpoints': [a, b], 'observed': length, 'expected': expected_length,
            'result_type': type(length).__name__, 'relative_tolerance': 1e-6,
            'absolute_tolerance': 1e-6})
        assert type(length) is float and math.isclose(length, expected_length, rel_tol=1e-6, abs_tol=1e-6)
        attached = edge.prims()
        assert type(attached) is tuple and all(isinstance(value, hou.Prim) for value in attached)
        expected_prims = [p for p, indices in enumerate(topology)
                          if any({indices[j], indices[(j + 1) % len(indices)]} == {a, b}
                                 for j in range(len(indices)))]
        assert sorted(value.number() for value in attached) == expected_prims
        edges.append({'endpoints': [a, b], 'edge_id': identifier,
                      'length': length, 'primitive_numbers': expected_prims})
    for name in ('geometry', 'points', 'edgeId', 'length', 'prims'):
        gate('hou.Edge.' + name, {'shared_and_boundary_edges': edges})
    assert [tuple(value.position()) for value in geometry.points()] == coordinates
    assert [[value.point().number() for value in primitive.vertices()]
            for primitive in geometry.prims()] == [list(row) for row in topology]
    result['owned_geometry_elements_preserved'] = True
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 14
    result['complete'] = result['target_invocation_gates_passed'] == 14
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
