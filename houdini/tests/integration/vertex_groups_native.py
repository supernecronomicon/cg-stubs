"""Group membership changes and cleanup on one owned in-memory geometry."""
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
    raise TimeoutError('Vertex group membership workflow exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0, 'existing_signature_improvements': 0,
          'target_invocation_gates_total': 16, 'donors_preserved': []}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(identity, observed):
    result['methods'].append({'historical_identity': identity, 'gate_passed': True,
                              'observed': observed})


try:
    assert hou.applicationVersion() == (22, 0, 508)
    geometry = hou.Geometry()
    points = list(geometry.createPoints([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0),
                                         (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]))
    polygons = []
    for indices in [(0, 1, 2), (0, 2, 3)]:
        polygon = geometry.createPolygon()
        for index in indices:
            polygon.addVertex(points[index])
        polygons.append(polygon)
    vertices = [vertex for primitive in polygons for vertex in primitive.vertices()]
    vertex_mapping = {vertex.linearNumber(): (vertex.prim().number(), vertex.number(), vertex.point().number())
                      for vertex in vertices}
    assert len(vertex_mapping) == 6
    vertices = [vertices[index] for index in (3, 0, 4, 1, 2, 5)]
    assert vertices[0].number() == vertices[1].number()
    assert vertices[0].linearNumber() != vertices[1].linearNumber()
    positions_before = [tuple(point.position()) for point in points]
    for kind, elements, group_class, seq_method, iterator_method, count_method in (
            ('Vertex', vertices, hou.VertexGroup, 'vertices', 'iterVertices', 'vertexCount'),):
        main_name = 'audit_' + kind.lower() + '_main'
        donor_name = 'audit_' + kind.lower() + '_donor'
        create = getattr(geometry, 'create' + kind + 'Group')
        find = getattr(geometry, 'find' + kind + 'Group')
        list_groups = getattr(geometry, kind.lower() + 'Groups')
        main = create(main_name, is_ordered=True)
        donor = create(donor_name, is_ordered=False)
        assert isinstance(main, group_class) and isinstance(donor, group_class)
        gate('hou.Geometry.create' + kind + 'Group', {'owned_names': [main_name, donor_name]})
        found = find(main_name)
        assert isinstance(found, group_class) and found == main and found.name() == main_name
        assert find('audit_missing_group') is None
        gate('hou.Geometry.find' + kind + 'Group', {'present_equal': True, 'missing_none': True})
        for args in ((), (hou.groupScope.Public,)):
            listed = list_groups(*args)
            assert type(listed) is tuple and all(isinstance(group, group_class) for group in listed)
            assert {main_name, donor_name}.issubset(group.name() for group in listed)
        gate('hou.Geometry.' + kind.lower() + 'Groups', {'owned_subset_present': True,
                                                       'default_and_explicit_public': True})
        owner = main.geometry()
        assert isinstance(owner, hou.Geometry)
        assert getattr(owner, 'find' + kind + 'Group')(main_name) == main
        assert [point.number() for point in owner.points()] == [point.number() for point in points]
        assert [prim.number() for prim in owner.prims()] == [prim.number() for prim in polygons]
        gate('hou.' + kind + 'Group.geometry', {'non_none_owned_case': True, 'live_group_readback': True})
        assert main.name() == main_name and donor.name() == donor_name
        gate('hou.' + kind + 'Group.name', [main_name, donor_name])
        assert type(main.isOrdered()) is bool and type(donor.isOrdered()) is bool
        assert main.isOrdered() and not donor.isOrdered()
        gate('hou.' + kind + 'Group.isOrdered', {'main': True, 'donor': False})
        assert main.add(elements[0]) is None
        assert type(main.contains(elements[0])) is bool and main.contains(elements[0])
        assert type(main.contains(elements[1])) is bool and not main.contains(elements[1])
        gate('hou.' + kind + 'Group.contains', {'selected': True, 'valid_unselected': False})
        assert type(main.containsNumber(elements[0].linearNumber())) is bool
        assert main.containsNumber(elements[0].linearNumber()) and not main.containsNumber(elements[1].linearNumber())
        gate('hou.' + kind + 'Group.containsNumber', {'existing_selected': True, 'existing_unselected': False})
        middle = elements[1:-1]
        assert main.add(middle) is None
        assert donor.add(elements[-1]) is None
        donor_numbers = sorted(value.linearNumber() for value in getattr(donor, seq_method)())
        assert main.add(donor) is None
        members = getattr(main, seq_method)()
        expected = [value.linearNumber() for value in elements]
        assert type(members) is tuple and [value.linearNumber() for value in members] == expected
        assert all(isinstance(value, hou.Vertex) for value in members)
        assert sorted(value.linearNumber() for value in getattr(donor, seq_method)()) == donor_numbers
        gate('hou.' + kind + 'Group.add', {'single_sequence_group': True, 'ordered_numbers': expected})
        gate('hou.' + kind + 'Group.' + seq_method, {'container': 'tuple', 'numbers': expected})
        iterated = list(getattr(main, iterator_method)())
        assert [value.linearNumber() for value in iterated] == expected
        assert all(isinstance(value, hou.Vertex) for value in iterated)
        gate('hou.' + kind + 'Group.' + iterator_method, {'consumed_once': True, 'numbers': expected})
        count = getattr(main, count_method)()
        assert type(count) is int and count == len(elements)
        gate('hou.' + kind + 'Group.' + count_method, count)
        assert type(main.count()) is int and main.count() == count
        gate('hou.' + kind + 'Group.count', count)
        assert main.remove(elements[0]) is None
        assert [value.linearNumber() for value in getattr(main, seq_method)()] == expected[1:]
        assert main.remove(middle) is None
        assert [value.linearNumber() for value in getattr(main, seq_method)()] == expected[-1:]
        assert main.remove(donor) is None
        assert getattr(main, seq_method)() == ()
        assert sorted(value.linearNumber() for value in getattr(donor, seq_method)()) == donor_numbers
        result['donors_preserved'].append(kind)
        gate('hou.' + kind + 'Group.remove', {'single_sequence_group': True, 'donor_preserved': True})
        assert main.add(elements[0]) is None and main.count() == 1
        assert main.clear() is None and getattr(main, seq_method)() == () and main.count() == 0
        gate('hou.' + kind + 'Group.clear', {'nonempty_to_empty': True})
        assert main.destroy() is None and find(main_name) is None
        assert donor.destroy() is None and find(donor_name) is None
        gate('hou.' + kind + 'Group.destroy', {'owned_names_absent': True, 'post_destroy_calls': False})
    assert [tuple(point.position()) for point in geometry.points()] == positions_before
    assert len(geometry.prims()) == len(polygons)
    result['owned_geometry_elements_preserved'] = True
    current_mapping = {vertex.linearNumber(): (vertex.prim().number(), vertex.number(), vertex.point().number())
                       for vertex in vertices}
    result['vertex_mapping_preserved'] = current_mapping == vertex_mapping
    result['vertex_mapping'] = vertex_mapping
    assert result['vertex_mapping_preserved']
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 16
    result['complete'] = result['target_invocation_gates_passed'] == 16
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
