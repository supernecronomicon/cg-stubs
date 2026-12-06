"""Finite owned scalar/color ramp contracts, without UI or node parameters."""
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
    raise TimeoutError('Ramp contracts exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'observations': {}, 'newly_typed': 0,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'target_invocation_gates_total': 10}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(name, observed):
    result['methods'].append({'historical_identity': 'hou.Ramp.' + name,
                              'gate_passed': True, 'observed': observed})


def observe(label, value):
    result['observations'][label] = {'type': type(value).__name__, 'value': value}
    return value


def check(actual, expected):
    assert type(actual) is type(expected), (type(actual).__name__, type(expected).__name__)
    if type(expected) is float:
        assert math.isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-6)
    elif type(expected) is tuple:
        assert len(actual) == len(expected)
        for value, wanted in zip(actual, expected):
            check(value, wanted)
    else:
        assert actual == expected


def stored(ramp):
    return {'keys': ramp.keys(), 'values': ramp.values(),
            'basis': [value.name() for value in ramp.basis()]}


try:
    assert hou.applicationVersion() == (22, 0, 508)
    linear = hou.rampBasis.Linear
    basis = (linear, linear)
    positions = (0.0, 1.0)
    scalar_values = (2.5, 4.5)
    color_values = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.2))
    default = hou.Ramp()
    scalar = hou.Ramp(basis, positions, scalar_values)
    color = hou.Ramp(basis, positions, color_values)
    assert all(isinstance(value, hou.Ramp) for value in (default, scalar, color))
    gate('__init__', {'default_type_only': True, 'scalar_and_color_literal_forms': True})
    initial = {'scalar': stored(scalar), 'color': stored(color)}
    for label, ramp, wanted_color, wanted_values in (
            ('scalar', scalar, False, scalar_values), ('color', color, True, color_values)):
        actual_basis = ramp.basis()
        result['observations'][label + '_basis'] = {'type': type(actual_basis).__name__,
                                                  'names': [value.name() for value in actual_basis]}
        assert type(actual_basis) is tuple and len(actual_basis) == 2
        assert all(isinstance(value, hou.EnumValue) for value in actual_basis)
        assert actual_basis == basis
        keys = observe(label + '_keys', ramp.keys())
        values = observe(label + '_values', ramp.values())
        check(keys, positions)
        check(values, wanted_values)
        is_color = observe(label + '_is_color', ramp.isColor())
        check(is_color, wanted_color)
    gate('basis', {'scalar_and_color_linear_pairs': True})
    gate('keys', {'scalar_and_color': positions})
    gate('values', {'scalar': scalar_values, 'color': color_values})
    gate('isColor', {'scalar': False, 'color': True})
    results = []
    for position, scalar_expected, color_expected in (
            (0.0, 2.5, (0.0, 0.0, 0.0)), (0.5, 3.5, (0.5, 0.0, 0.1)),
            (1.0, 4.5, (1.0, 0.0, 0.2))):
        a = observe('scalar_lookup_' + str(position), scalar.lookup(position))
        b = observe('color_lookup_' + str(position), color.lookup(position))
        check(a, scalar_expected)
        check(b, color_expected)
        results.append({'position': position, 'scalar': a, 'color': b})
    gate('lookup', {'finite_linear_samples': results, 'tolerance': 1e-6})
    default_color_type = color.colorType()
    result['observations']['default_color_type'] = default_color_type.name()
    assert isinstance(default_color_type, hou.EnumValue) and default_color_type == hou.colorType.RGB
    gate('colorType', {'default': default_color_type.name()})
    changes = []
    for target in (hou.colorType.HSV, hou.colorType.RGB):
        returned = color.setColorType(target)
        actual = color.colorType()
        changes.append({'target': target.name(), 'actual': actual.name(),
                        'return_type': type(returned).__name__})
        result['observations']['color_type_changes'] = changes
        assert returned is None and isinstance(actual, hou.EnumValue) and actual == target
        assert stored(color) == initial['color'] and stored(scalar) == initial['scalar']
    gate('setColorType', {'round_trip': changes, 'stored_values_and_scalar_preserved': True})
    comparisons = []
    for label, a, b, equal in (
            ('scalar_equal', scalar, hou.Ramp(basis, positions, scalar_values), True),
            ('scalar_changed', scalar, hou.Ramp(basis, positions, (2.5, 5.5)), False),
            ('color_equal', color, hou.Ramp(basis, positions, color_values), True),
            ('color_changed', color, hou.Ramp(basis, positions, ((0.0, 0.0, 0.0), (0.0, 1.0, 0.2))), False)):
        a_stored, b_stored = stored(a), stored(b)
        assert (a_stored == b_stored) is equal
        direct_eq, operator_eq = a.__eq__(b), a == b
        direct_ne, operator_ne = a.__ne__(b), a != b
        item = {'case': label, 'direct_eq': direct_eq, 'operator_eq': operator_eq,
                'direct_ne': direct_ne, 'operator_ne': operator_ne,
                'types': [type(value).__name__ for value in (direct_eq, operator_eq, direct_ne, operator_ne)]}
        comparisons.append(item)
        result['observations']['comparisons'] = comparisons
        for value in (direct_eq, operator_eq):
            check(value, equal)
        for value in (direct_ne, operator_ne):
            check(value, not equal)
    gate('__eq__', {'four_finite_direct_operator_cases': comparisons})
    gate('__ne__', {'four_finite_direct_operator_cases': comparisons})
    result['owned_values_preserved'] = stored(scalar) == initial['scalar'] and stored(color) == initial['color']
    assert result['owned_values_preserved']
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 10
    result['complete'] = result['target_invocation_gates_passed'] == 10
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
