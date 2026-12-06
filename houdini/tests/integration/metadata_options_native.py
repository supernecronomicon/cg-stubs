"""Finite attribute/group metadata with independent owner snapshots."""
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
    raise TimeoutError('Metadata options exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'observations': {}, 'newly_typed': 0,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'target_invocation_gates_total': 20}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(kind, method, observed):
    result['methods'].append({'historical_identity': 'hou.' + kind + '.' + method,
                              'gate_passed': True, 'observed': observed})


def freeze(value):
    name = type(value).__name__
    if type(value) in (bool, int, float, str) or value is None:
        return {'type': name, 'value': value}
    if type(value) is tuple:
        return {'type': 'tuple', 'items': [freeze(item) for item in value]}
    if type(value) is dict:
        assert all(type(key) is str for key in value)
        return {'type': 'dict', 'items': {key: freeze(item) for key, item in value.items()}}
    if isinstance(value, (hou.Vector2, hou.Vector3, hou.Vector4)):
        values = tuple(value)
    elif isinstance(value, hou.Quaternion):
        values = tuple(value[index] for index in range(4))
    elif isinstance(value, (hou.Matrix3, hou.Matrix4)):
        values = value.asTuple()
    else:
        return {'type': name, 'unsupported': True}
    result['observations']['last_math_components'] = {
        'wrapper': name, 'component_types': [type(item).__name__ for item in values],
        'values': [item if type(item) in (bool, int, float, str) or item is None else None for item in values]}
    assert all(type(item) is float and math.isfinite(item) for item in values)
    return {'type': name, 'components': list(values)}


def record(label, value):
    frozen = freeze(value)
    result['observations'][label] = frozen
    return frozen


def scalar(kind, value):
    return {'type': kind, 'value': value}


def components(kind, values):
    return {'type': kind, 'components': list(values)}


def array(kind, values):
    return {'type': 'tuple', 'items': [scalar(kind, value) for value in values]}


try:
    assert hou.applicationVersion() == (22, 0, 508)
    geometry = hou.Geometry()
    points = list(geometry.createPoints([(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 3.0, 0.0)]))
    polygon = geometry.createPolygon()
    vertices = [polygon.addVertex(point) for point in points]
    attribute = geometry.addAttrib(hou.attribType.Point, 'audit_option_attribute', 0.0)
    pg = geometry.createPointGroup('audit_option_points')
    prg = geometry.createPrimGroup('audit_option_prims')
    vg = geometry.createVertexGroup('audit_option_vertices')
    pg.add(points[0])
    prg.add(polygon)
    vg.add(vertices[0])
    original_positions = [tuple(point.position()) for point in geometry.points()]
    original_vertices = [(vertex.linearNumber(), vertex.prim().number(), vertex.point().number()) for vertex in vertices]
    def memberships():
        return {'PointGroup': sorted(point.number() for point in pg.points()),
                'PrimGroup': sorted(prim.number() for prim in prg.prims()),
                'VertexGroup': sorted(vertex.linearNumber() for vertex in vg.vertices())}
    original_memberships = memberships()
    owners = [('Attrib', attribute), ('PointGroup', pg), ('PrimGroup', prg), ('VertexGroup', vg)]
    original_options = {kind: freeze(owner.options()) for kind, owner in owners}
    cases = [
        ('boolean', True, hou.fieldType.Boolean, hou.fieldType.Boolean, scalar('bool', True)),
        ('integer', 11, None, hou.fieldType.Integer, scalar('int', 11)),
        ('float', 2.5, None, hou.fieldType.Float, scalar('float', 2.5)),
        ('string', 'literal', None, hou.fieldType.String, scalar('str', 'literal')),
        ('vector2', hou.Vector2((1.25, -2.5)), None, hou.fieldType.Vector2, components('Vector2', (1.25, -2.5))),
        ('vector3', hou.Vector3((1.25, -2.5, 3.0)), None, hou.fieldType.Vector3, components('Vector3', (1.25, -2.5, 3.0))),
        ('vector4', hou.Vector4((1.25, -2.5, 3.0, 4.0)), None, hou.fieldType.Vector4, components('Vector4', (1.25, -2.5, 3.0, 4.0))),
        ('quaternion', hou.Quaternion((0.0, 0.0, 0.0, 1.0)), None, hou.fieldType.Quaternion, components('Quaternion', (0.0, 0.0, 0.0, 1.0))),
        ('matrix3', hou.Matrix3(1.0), None, hou.fieldType.Matrix3, components('Matrix3', (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0))),
        ('matrix4', hou.Matrix4(1.0), None, hou.fieldType.Matrix4, components('Matrix4', (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0))),
        ('int_array', (1, -2, 3), hou.fieldType.IntArray, hou.fieldType.IntArray, array('int', (1, -2, 3))),
        ('float_array', (1.25, -2.5), hou.fieldType.FloatArray, hou.fieldType.FloatArray, array('float', (1.25, -2.5)))]
    for kind, owner in owners:
        names = ['audit_' + kind.lower() + '_' + case[0] for case in cases]
        for name in names:
            assert owner.option(name) is None and owner.optionType(name) == hou.fieldType.NoSuchField
        for name, (label, value, hint, field_type, expected) in zip(names, cases):
            returned = owner.setOption(name, value) if hint is None else owner.setOption(name, value, hint)
            actual = record(kind + '_' + label, owner.option(name))
            actual_type = owner.optionType(name)
            result['observations'][kind + '_' + label + '_field_type'] = actual_type.name()
            result['observations'][kind + '_' + label + '_setter_return'] = type(returned).__name__
            assert returned is None and actual == expected
            assert isinstance(actual_type, hou.EnumValue) and actual_type == field_type
        listing = owner.options()
        frozen_listing = record(kind + '_options', listing)
        assert type(listing) is dict and all(type(name) is str for name in listing)
        for name, case in zip(names, cases):
            assert frozen_listing['items'][name] == case[-1]
        for other_kind, other in owners:
            if other_kind != kind:
                assert freeze(other.options()) == original_options[other_kind]
        integer_name = names[1]
        assert owner.setOption(integer_name, -7) is None
        changed = record(kind + '_integer_reassigned', owner.option(integer_name))
        assert changed == scalar('int', -7) and freeze(owner.options()[integer_name]) == scalar('int', -7)
        gate(kind, 'setOption', {'twelve_documented_value_kinds': True, 'explicit_boolean_array_hints': True,
                                 'existing_integer_reassigned': True, 'other_owners_preserved': True})
        gate(kind, 'option', {'twelve_value_kinds_and_missing_none': True})
        gate(kind, 'optionType', {'twelve_enum_types_and_missing_NoSuchField': True})
        gate(kind, 'options', {'full_dict_and_independent_literal_entries': True, 'order_assumed': False})
        for name in names:
            assert owner.removeOption(name) is None
            assert owner.option(name) is None and owner.optionType(name) == hou.fieldType.NoSuchField
        try:
            owner.removeOption(names[0])
        except hou.OperationFailed:
            pass
        else:
            raise AssertionError('Missing option removal did not raise OperationFailed')
        assert freeze(owner.options()) == original_options[kind]
        gate(kind, 'removeOption', {'owned_values_removed_original_snapshot_restored': True,
                                    'missing_name': 'OperationFailed'})
    assert memberships() == original_memberships
    result['membership_preserved_before_cleanup'] = True
    result['all_options_restored'] = all(freeze(owner.options()) == original_options[kind] for kind, owner in owners)
    assert result['all_options_restored']
    for group, find in [(pg, geometry.findPointGroup), (prg, geometry.findPrimGroup), (vg, geometry.findVertexGroup)]:
        name = group.name()
        assert group.destroy() is None and find(name) is None
    result['owned_groups_destroyed_fresh_lookups'] = True
    result['owned_topology_preserved'] = (original_positions == [tuple(point.position()) for point in geometry.points()]
        and original_vertices == [(vertex.linearNumber(), vertex.prim().number(), vertex.point().number()) for vertex in vertices])
    assert result['owned_topology_preserved']
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 20
    result['complete'] = result['target_invocation_gates_passed'] == 20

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
