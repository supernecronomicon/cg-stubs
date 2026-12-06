"""Finite rectangle calculations and mutations on owned value objects."""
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
    raise TimeoutError('Bounding rectangle checks exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0, 'existing_signature_improvements': 0,
          'target_invocation_gates_total': 17}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(name, observed):
    result['methods'].append({'historical_identity': 'hou.BoundingRect.' + name,
                              'gate_passed': True, 'observed': observed})


def vector(value, expected):
    assert isinstance(value, hou.Vector2)
    actual = tuple(value)
    assert len(actual) == len(expected) == 2
    assert all(math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)
               for a, b in zip(actual, expected))
    return actual


def bounds(rect, expected):
    vector(rect.min(), expected[:2])
    vector(rect.max(), expected[2:])


try:
    assert hou.applicationVersion() == (22, 0, 508)
    empty = hou.BoundingRect()
    scalar = hou.BoundingRect(1.0, 2.0, 5.0, 8.0)
    corners = hou.BoundingRect(hou.Vector2(1.0, 2.0), hou.Vector2(5.0, 8.0))
    copied = hou.BoundingRect(scalar)
    assert all(isinstance(value, hou.BoundingRect) for value in (empty, scalar, corners, copied))
    for value in (scalar, corners, copied):
        bounds(value, (1.0, 2.0, 5.0, 8.0))
    assert copied.translate((1.0, 0.0)) is None
    bounds(copied, (2.0, 2.0, 6.0, 8.0))
    bounds(scalar, (1.0, 2.0, 5.0, 8.0))
    gate('__init__', {'forms': ['empty', 'scalar_bounds', 'vector_corners', 'copy'],
                      'copy_independent': True})
    gate('min', vector(scalar.min(), (1.0, 2.0)))
    gate('max', vector(scalar.max(), (5.0, 8.0)))
    gate('size', vector(scalar.size(), (4.0, 6.0)))
    gate('center', vector(scalar.center(), (3.0, 5.0)))
    unit = hou.BoundingRect(0.0, 0.0, 1.0, 1.0)
    near = hou.BoundingRect(0.001, 0.001, 0.999, 1.001)
    assert type(unit.isAlmostEqual(unit)) is bool and unit.isAlmostEqual(unit)
    assert unit.isAlmostEqual(near) is False and unit.isAlmostEqual(near, 0.01) is True
    gate('isAlmostEqual', {'same': True, 'default_near': False, 'explicit_tolerance_near': True})
    changed = hou.BoundingRect()
    assert changed.setTo((1.0, 2.0, 5.0, 8.0)) is None
    bounds(changed, (1.0, 2.0, 5.0, 8.0))
    malformed = hou.BoundingRect()
    try:
        malformed.setTo((1.0, 2.0, 3.0))
    except hou.InvalidSize:
        pass
    else:
        raise AssertionError('Malformed setTo did not raise InvalidSize')
    gate('setTo', {'four_bounds_readback': True, 'wrong_length': 'InvalidSize',
                   'post_exception_state': 'not inspected'})
    assert changed.translate(hou.Vector2(2.0, -1.0)) is None
    bounds(changed, (3.0, 1.0, 7.0, 7.0))
    gate('translate', {'tuple_and_vector_inputs': True, 'bounds': [3.0, 1.0, 7.0, 7.0]})
    scaled = hou.BoundingRect(1.0, 1.0, 2.0, 2.0)
    assert scaled.scale(hou.Vector2(2.0, 3.0)) is None
    bounds(scaled, (2.0, 3.0, 4.0, 6.0))
    assert scaled.scale((-1.0, -1.0)) is None
    bounds(scaled, (-2.0, -3.0, -4.0, -6.0))
    assert scaled.isValid() is False
    gate('scale', {'positive_vector_bounds': [2.0, 3.0, 4.0, 6.0], 'negative_tuple_invalid': True})
    expanded = hou.BoundingRect(1.0, 1.0, 2.0, 2.0)
    assert expanded.expand((1.0, 1.0)) is None
    bounds(expanded, (0.0, 0.0, 3.0, 3.0))
    assert expanded.expand(hou.Vector2(0.0, -2.0)) is None
    bounds(expanded, (0.0, 2.0, 3.0, 1.0))
    assert expanded.isValid() is False
    gate('expand', {'positive_tuple_bounds': [0.0, 0.0, 3.0, 3.0], 'excessive_vector_shrink_invalid': True})
    zero = hou.BoundingRect(0.0, 0.0, 0.0, 0.0)
    assert empty.isValid() is False and zero.isValid() is True and unit.isValid() is True
    gate('isValid', {'empty': False, 'zero_size_initialized': True,
                     'ordinary': True, 'negative_scale_and_excessive_shrink': False})
    grown = hou.BoundingRect(unit)
    assert grown.enlargeToContain((2.0, 0.5)) is None
    bounds(grown, (0.0, 0.0, 2.0, 1.0))
    operand = hou.BoundingRect(0.5, 0.5, 3.0, 1.5)
    assert grown.enlargeToContain(operand) is None
    bounds(grown, (0.0, 0.0, 3.0, 1.5))
    assert grown.enlargeToContain(hou.Vector2(1.0, 0.5)) is None
    bounds(grown, (0.0, 0.0, 3.0, 1.5))
    bounds(operand, (0.5, 0.5, 3.0, 1.5))
    gate('enlargeToContain', {'point_rectangle_vector': True, 'contained_no_op': True,
                             'operand_preserved': True})
    overlap = hou.BoundingRect(0.5, 0.5, 1.5, 1.5)
    clipped = hou.BoundingRect(unit)
    assert clipped.intersect(overlap) is None
    bounds(clipped, (0.5, 0.5, 1.0, 1.0))
    bounds(overlap, (0.5, 0.5, 1.5, 1.5))
    gate('intersect', {'intersection_bounds': [0.5, 0.5, 1.0, 1.0], 'operand_preserved': True})
    far = hou.BoundingRect(2.0, 2.0, 3.0, 3.0)
    contained = hou.BoundingRect(0.5, 0.5, 1.0, 1.0)
    for value, expected in [((0.5, 0.5), True), (hou.Vector2(1.0, 1.0), True),
                            ((1.5, 0.5), False), (contained, True), (overlap, False), (far, False)]:
        assert unit.contains(value) is expected
    gate('contains', {'point_and_rectangle': True, 'inside_boundary_outside': True})
    cases = [(tuple([overlap]), True), (tuple([far]), False),
             (((0.5, 1.5), (0.5, -0.5)), True), (((0.5, 1.5), (-0.5, 1.5)), False),
             (((-1.0, -1.0), (4.0, -1.0), (-1.0, 4.0)), True),
             (((0.5, 2.0), (2.0, 0.5), (2.0, 2.0)), False)]
    for args, expected in cases:
        assert unit.intersects(*args) is expected
    gate('intersects', {'rectangle_line_triangle': True, 'each_true_false': True})
    for value, expected in [((0.5, 0.5), (0.5, 0.5)), ((100.0, 0.5), (1.0, 0.5)),
                            (hou.Vector2(-10.0, -5.0), (0.0, 0.0))]:
        vector(unit.closestPoint(value), expected)
    gate('closestPoint', {'inside_and_outside_clamping': True, 'tuple_vector_inputs': True})
    vector(unit.getOffsetToAvoid(far), (0.0, 0.0))
    sub = hou.BoundingRect(0.2, 0.4, 0.8, 0.6)
    offset = vector(unit.getOffsetToAvoid(sub, hou.Vector2(1.0, 0.0)), (0.8, 0.0))
    bounds(sub, (0.2, 0.4, 0.8, 0.6))
    gate('getOffsetToAvoid', {'disjoint_zero': True, 'directed_sdk_example': offset,
                             'touching_overlap_semantics': 'not asserted'})
    bounds(unit, (0.0, 0.0, 1.0, 1.0))
    result['owned_operands_preserved'] = True
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 17
    result['complete'] = result['target_invocation_gates_passed'] == 17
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
