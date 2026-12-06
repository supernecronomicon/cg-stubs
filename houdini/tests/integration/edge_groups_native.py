"""Finite edge-group membership on owned in-memory topology."""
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
    raise TimeoutError('Edge group workflow exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'observations': {}, 'newly_typed': 0,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'target_invocation_gates_total': 14}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(identity, observed):
    result['methods'].append({'historical_identity': identity, 'gate_passed': True,
                              'observed': observed})


def key(edge):
    assert isinstance(edge, hou.Edge)
    return tuple(sorted(point.number() for point in edge.points()))


def keys(edges):
    return sorted(key(edge) for edge in edges)


def topology(geometry):
    return {'positions': [tuple(point.position()) for point in geometry.points()],
            'primitives': [[vertex.point().number() for vertex in primitive.vertices()]
                           for primitive in geometry.prims()]}


try:
    assert hou.applicationVersion() == (22, 0, 508)
    geometry = hou.Geometry()
    points = list(geometry.createPoints([(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 3.0, 0.0)]))
    polygon = geometry.createPolygon()
    for point in points:
        polygon.addVertex(point)
    original = topology(geometry)
    edges = [geometry.findEdge(points[a], points[b]) for a, b in ((0, 1), (1, 2), (2, 0))]
    assert all(isinstance(edge, hou.Edge) for edge in edges)
    expected = keys(edges)
    assert expected == [(0, 1), (0, 2), (1, 2)]
    names = ('audit_edge_main', 'audit_edge_donor')
    main, donor = [geometry.createEdgeGroup(name) for name in names]
    assert isinstance(main, hou.EdgeGroup) and isinstance(donor, hou.EdgeGroup)
    gate('hou.Geometry.createEdgeGroup', {'owned_names': names})
    found = geometry.findEdgeGroup(names[0])
    assert isinstance(found, hou.EdgeGroup) and found.name() == names[0]
    assert geometry.findEdgeGroup('audit_edge_missing') is None
    gate('hou.Geometry.findEdgeGroup', {'present': True, 'missing_none': True})
    for args in ((), (hou.groupScope.Public,)):
        listed = geometry.edgeGroups(*args)
        assert type(listed) is tuple and all(isinstance(group, hou.EdgeGroup) for group in listed)
        assert set(names).issubset(group.name() for group in listed)
    gate('hou.Geometry.edgeGroups', {'default_and_explicit_public': True})
    owner = main.geometry()
    assert isinstance(owner, hou.Geometry) and topology(owner) == original
    assert owner.findEdgeGroup(names[0]).name() == names[0]
    gate('hou.EdgeGroup.geometry', {'topology_and_live_name': True, 'wrapper_identity_assumed': False})
    assert main.name() == names[0] and donor.name() == names[1]
    gate('hou.EdgeGroup.name', {'owned_names': names})
    assert main.add(edges[0]) is None
    selected, unselected = main.contains(edges[0]), main.contains(edges[1])
    assert type(selected) is bool and selected is True
    assert type(unselected) is bool and unselected is False
    gate('hou.EdgeGroup.contains', {'selected': selected, 'valid_unselected': unselected})
    assert main.add(edges[1:2]) is None and donor.add(edges[2]) is None
    donor_before = keys(donor.edges())
    assert donor_before == [key(edges[2])]
    assert main.add(donor) is None
    members = main.edges()
    result['observations']['members'] = {'type': type(members).__name__, 'endpoint_pairs': keys(members)}
    assert type(members) is tuple and keys(members) == expected
    assert keys(donor.edges()) == donor_before
    gate('hou.EdgeGroup.add', {'single_sequence_group': True, 'donor_preserved': True})
    gate('hou.EdgeGroup.edges', {'tuple_members': expected, 'order_assumed': False})
    iterated = list(main.iterEdges())
    assert keys(iterated) == expected
    gate('hou.EdgeGroup.iterEdges', {'consumed_once': True, 'endpoint_pairs': keys(iterated)})
    for method in ('edgeCount', 'count'):
        count = getattr(main, method)()
        assert type(count) is int and count == 3
        gate('hou.EdgeGroup.' + method, count)
    assert main.remove(edges[0]) is None
    assert keys(main.edges()) == sorted([key(edges[1]), key(edges[2])])
    assert main.remove(edges[1:2]) is None
    assert keys(main.edges()) == [key(edges[2])]
    assert main.remove(donor) is None
    assert main.edges() == () and keys(donor.edges()) == donor_before
    gate('hou.EdgeGroup.remove', {'single_sequence_group': True, 'donor_preserved': True})
    assert main.add(edges[0]) is None and main.count() == 1
    assert main.clear() is None and main.edges() == () and main.count() == 0
    gate('hou.EdgeGroup.clear', {'nonempty_to_empty': True})
    assert main.destroy() is None and geometry.findEdgeGroup(names[0]) is None
    assert donor.destroy() is None and geometry.findEdgeGroup(names[1]) is None
    gate('hou.EdgeGroup.destroy', {'fresh_name_lookups_absent': True, 'post_destroy_handle_calls': False})
    assert not any(group.name() in names for group in geometry.edgeGroups())
    result['donor_preserved'] = True
    result['owned_topology_preserved'] = topology(geometry) == original
    assert result['owned_topology_preserved']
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
