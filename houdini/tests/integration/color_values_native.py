"""Finite owned Color getter/setter contracts, without OCIO or UI."""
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
    raise TimeoutError('Color contracts exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'observations': {}, 'newly_typed': 0,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'target_invocation_gates_total': 13}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(name, observed):
    result['methods'].append({'historical_identity': 'hou.Color.' + name,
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


def triple(value):
    assert type(value) is tuple and len(value) == 3
    assert all(type(component) is float and math.isfinite(component) for component in value)


def rgb_close(actual, expected, tolerance=1e-4):
    triple(actual)
    assert all(math.isclose(a, b, rel_tol=tolerance, abs_tol=tolerance)
               for a, b in zip(actual, expected))


try:
    assert hou.applicationVersion() == (22, 0, 508)
    baseline = (0.25, 0.5, 0.75)
    default, source, scalars = hou.Color(), hou.Color(baseline), hou.Color(*baseline)
    control = hou.Color((0.125, 0.375, 0.625))
    control_before = control.rgb()
    assert all(isinstance(value, hou.Color) for value in (default, source, scalars, control))
    for label, value, expected in [('default', default, (0.0, 0.0, 0.0)),
                                   ('sequence', source, baseline), ('scalars', scalars, baseline)]:
        actual = observe('constructor_' + label, value.rgb())
        rgb_close(actual, expected, tolerance=1e-6)
    gate('__init__', {'default_sequence_three_scalars': True, 'rgb_readback_tolerance': 1e-6})
    inputs = {}
    for getter in ('rgb', 'hsv', 'hsl', 'xyz', 'lab', 'tmi'):
        value = observe('getter_' + getter, getattr(source, getter)())
        triple(value)
        if getter == 'rgb':
            rgb_close(value, baseline, tolerance=1e-6)
        inputs[getter] = value
        gate(getter, {'exact_three_float_tuple': value, 'finite': True})
    rgb_cases = []
    for expected in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)):
        target = hou.Color((0.0, 0.0, 1.0))
        initial = observe('rgb_setter_initial_' + str(len(rgb_cases)), target.rgb())
        assert initial != expected
        returned = target.setRGB(expected)
        actual = observe('rgb_setter_actual_' + str(len(rgb_cases)), target.rgb())
        rgb_cases.append({'input': expected, 'initial': initial, 'actual': actual,
                          'return_type': type(returned).__name__})
        result['observations']['rgb_setter_cases'] = rgb_cases
        assert returned is None
        rgb_close(actual, expected, tolerance=1e-6)
    gate('setRGB', {'literal_rgb_cases': rgb_cases, 'tolerance': 1e-6})
    for getter, setter in [('hsv', 'setHSV'), ('hsl', 'setHSL'), ('xyz', 'setXYZ'),
                            ('lab', 'setLAB'), ('tmi', 'setTMI')]:
        target = hou.Color((1.0, 0.0, 0.0))
        initial = observe(setter + '_initial', target.rgb())
        assert any(not math.isclose(a, b, rel_tol=1e-4, abs_tol=1e-4)
                   for a, b in zip(initial, baseline))
        converted = inputs[getter]
        returned = getattr(target, setter)(converted)
        actual = observe(setter + '_actual_rgb', target.rgb())
        result['observations'][setter + '_roundtrip'] = {'converted_input': converted,
            'initial_rgb': initial, 'actual_rgb': actual, 'return_type': type(returned).__name__}
        assert returned is None
        rgb_close(actual, baseline)
        rgb_close(source.rgb(), baseline, tolerance=1e-6)
        check(control.rgb(), control_before)
        gate(setter, {'finite_roundtrip': True, 'input': converted, 'actual_rgb': actual,
                      'tolerance': 1e-4, 'independent_algorithm_accuracy': False,
                      'initial_differs_from_expected': True})
    result['owned_values_preserved'] = source.rgb() == baseline and control.rgb() == control_before
    assert result['owned_values_preserved']
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 13
    result['complete'] = result['target_invocation_gates_passed'] == 13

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
