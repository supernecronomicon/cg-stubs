"""Finite owned geometry copies, topology creation and cleanup."""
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
    raise TimeoutError('Geometry copying and cleanup exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'observations': {}, 'newly_typed': 0,
          'existing_signature_improvements': 1, 'property_annotation_improvements': 0,
          'target_invocation_gates_total': 9}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(method, observed):
    result['methods'].append({'historical_identity': 'hou.Geometry.' + method,
                              'gate_passed': True, 'observed': observed})


def snapshot(geometry, label):
    points = geometry.points()
    prims = geometry.prims()
    positions = [tuple(point.position()) for point in points]
    mappings = [tuple(vertex.point().number() for vertex in prim.vertices()) for prim in prims]
    closed = [prim.isClosed() for prim in prims]
    value = {'positions': positions, 'mappings': mappings, 'closed': closed}
    result['observations'][label] = value
    assert type(points) is tuple and type(prims) is tuple
    assert all(isinstance(point, hou.Point) for point in points)
    assert all(isinstance(prim, hou.Polygon) for prim in prims)
    assert all(len(pos) == 3 and all(type(x) is float and math.isfinite(x) for x in pos) for pos in positions)
    assert all(all(type(x) is int for x in mapping) for mapping in mappings)
    assert all(type(flag) is bool for flag in closed)
    return value


positions = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 3.0, 0.0), (4.0, 4.0, 0.0)]
expected = {'positions': positions, 'mappings': [(0, 1, 2)], 'closed': [True]}


def triangle(isolated=True):
    geometry = hou.Geometry()
    points = geometry.createPoints(positions if isolated else positions[:3])
    polygon = geometry.createPolygon()
    for point in points[:3]:
        polygon.addVertex(point)
    return geometry


try:
    assert hou.applicationVersion() == (22, 0, 508)
    source = triangle()
    assert snapshot(source, 'source_before') == expected
    empty = hou.Geometry()
    assert snapshot(empty, 'constructor_empty') == {'positions': [], 'mappings': [], 'closed': []}
    for label, target in [('default', hou.Geometry(source)), ('false', hou.Geometry(source, False)),
                          ('true', hou.Geometry(geo=source, clone_data_ids=True))]:
        assert isinstance(target, hou.Geometry) and snapshot(target, 'constructor_' + label) == expected
        assert target.point(0).setPosition((9.0, 8.0, 7.0)) is None
        changed = {**expected, 'positions': [(9.0, 8.0, 7.0)] + positions[1:]}
        assert snapshot(target, 'constructor_mutated_' + label) == changed
        assert snapshot(source, 'constructor_source_' + label) == expected
    gate('__init__', {'empty_and_source_copies': True, 'default_and_explicit_clone_flags': True, 'target_mutation_source_preserved': True})

    for closed in (True, False):
        target = hou.Geometry()
        points = target.createPoints(positions[:3])
        polygon = target.createPolygon() if closed else target.createPolygon(is_closed=False)
        assert isinstance(polygon, hou.Polygon)
        for point in points:
            polygon.addVertex(point)
        assert snapshot(target, 'polygon_' + str(closed)) == {'positions': positions[:3], 'mappings': [(0, 1, 2)], 'closed': [closed]}
    gate('createPolygon', {'default_closed_and_explicit_open': True, 'literal_vertex_point_mapping': True})

    for form in ('points', 'integers'):
        for closed in (True, False):
            target = hou.Geometry()
            points = target.createPoints(positions)
            indices = ((0, 1, 2), (2, 1, 3))
            inputs = tuple(tuple(points[index] for index in row) for row in indices) if form == 'points' else indices
            polygons = target.createPolygons(inputs) if closed else target.createPolygons(inputs, False)
            result['observations']['created_' + form + str(closed)] = {'container': type(polygons).__name__, 'item_types': [type(poly).__name__ for poly in polygons]}
            assert type(polygons) is tuple and len(polygons) == 2 and all(isinstance(poly, hou.Polygon) for poly in polygons)
            assert snapshot(target, 'polygons_' + form + str(closed)) == {'positions': positions, 'mappings': list(indices), 'closed': [closed, closed]}
    gate('createPolygons', {'point_and_integer_sequences': True, 'default_closed_explicit_open': True, 'tuple_polygon_items_and_literal_mappings': True})

    for label, kwargs in [('default', {}), ('false', {'clone_data_ids': False, 'prims': None}),
                           ('true', {'clone_data_ids': True, 'prims': None})]:
        target = hou.Geometry()
        target.createPoints([(-1.0, -2.0, -3.0)])
        assert snapshot(target, 'copy_before_' + label) != expected
        returned = target.copy(source, **kwargs)
        assert returned is None and snapshot(target, 'copy_' + label) == expected
        target.point(0).setPosition((9.0, 8.0, 7.0))
        assert snapshot(target, 'copy_mutated_' + label) == {**expected, 'positions': [(9.0, 8.0, 7.0)] + positions[1:]}
        assert snapshot(source, 'copy_source_' + label) == expected
    gate('copy', {'nonempty_target_replaced': True, 'default_explicit_flags_and_none_selection': True, 'source_isolation': True})

    for nonempty in (False, True):
        for label, kwargs in [('default', {}), ('false', {'clone_data_ids': False, 'prims': None}),
                               ('true', {'clone_data_ids': True, 'prims': None})]:
            target = triangle(False) if nonempty else hou.Geometry()
            offset = 3 if nonempty else 0
            initial = positions[:3] if nonempty else []
            returned = target.merge(source, **kwargs)
            merged = {'positions': initial + positions, 'mappings': ([(0, 1, 2)] if nonempty else []) + [(offset, offset + 1, offset + 2)], 'closed': [True] * (2 if nonempty else 1)}
            assert returned is None and snapshot(target, 'merge_' + str(nonempty) + label) == merged
            target.point(offset).setPosition((9.0, 8.0, 7.0))
            assert snapshot(target, 'merge_mutated_' + str(nonempty) + label) == {**merged, 'positions': initial + [(9.0, 8.0, 7.0)] + positions[1:]}
            assert snapshot(source, 'merge_source_' + str(nonempty) + label) == expected
    gate('merge', {'empty_and_nonempty_targets': True, 'literal_remapped_mappings': True, 'default_explicit_flags_and_none_selection': True, 'source_isolation': True})

    for form in ('sequence', 'group'):
        target = triangle()
        if form == 'group':
            group = target.createPointGroup('audit_delete_points')
            group.add(target.point(3))
            returned = target.deletePoints(group)
        else:
            returned = target.deletePoints([target.point(3)])
        assert returned is None and snapshot(target, 'delete_points_' + form) == {'positions': positions[:3], 'mappings': [(0, 1, 2)], 'closed': [True]}
        if form == 'group':
            fresh = target.findPointGroup('audit_delete_points')
            assert fresh is not None and fresh.points() == ()
            assert fresh.destroy() is None and target.findPointGroup('audit_delete_points') is None
    gate('deletePoints', {'sequence_and_group': True, 'isolated_point_only': True, 'fresh_group_cleanup': True})

    for form in ('sequence', 'group'):
        for keep in (False, True):
            target = triangle(False)
            if form == 'group':
                group = target.createPrimGroup('audit_delete_prims')
                group.add(target.prim(0))
                returned = target.deletePrims(group, keep_points=keep)
            else:
                returned = target.deletePrims([target.prim(0)], keep_points=keep)
            assert returned is None and snapshot(target, 'delete_prims_' + form + str(keep)) == {'positions': positions[:3] if keep else [], 'mappings': [], 'closed': []}
            if form == 'group':
                fresh = target.findPrimGroup('audit_delete_prims')
                assert fresh is not None and fresh.prims() == ()
                assert fresh.destroy() is None and target.findPrimGroup('audit_delete_prims') is None
    gate('deletePrims', {'sequence_and_group': True, 'both_keep_points_branches': True, 'fresh_group_cleanup': True})

    target = triangle()
    assert snapshot(target, 'clear_before') == expected
    assert target.clear() is None and snapshot(target, 'clear_after') == {'positions': [], 'mappings': [], 'closed': []}
    gate('clear', {'nonempty_to_empty_points_and_prims': True, 'metadata_policy_claimed': False})

    # Already frozen owned geometries may return themselves: content only, no isolation claim.
    for label, kwargs in [('default', {}), ('explicit', {'read_only': True, 'clone_data_ids': True})]:
        target = triangle()
        frozen = target.freeze(**kwargs)
        assert isinstance(frozen, hou.Geometry) and snapshot(frozen, 'freeze_' + label) == expected
        assert snapshot(target, 'freeze_input_' + label) == expected
    gate('freeze', {'default_and_explicit_read_only': True, 'owned_frozen_input_contents': True, 'identity_or_copy_isolation_claimed': False, 'live_sop_claimed': False})
    assert snapshot(source, 'source_after') == expected
    result['independent_source_preserved'] = True
    result['owned_targets_intentionally_mutated'] = True
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 9
    result['complete'] = result['target_invocation_gates_passed'] == 9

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
