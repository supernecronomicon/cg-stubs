"""Finite detail-attribute reads with independent owned geometry controls."""
import copy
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
    raise TimeoutError('Detail attributes exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'observations': [], 'newly_typed': 0,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'target_invocation_gates_total': 8}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(method, observed):
    result['methods'].append({'historical_identity': 'hou.Geometry.' + method,
                              'gate_passed': True, 'observed': observed})


def observed(label, value):
    result['observations'].append({'label': label, 'type': type(value).__name__, 'value': value})
    return value


def check(actual, expected):
    assert type(actual) is type(expected), (type(actual).__name__, type(expected).__name__)
    assert actual == expected
    if isinstance(expected, tuple):
        assert len(actual) == len(expected)
        for value, wanted in zip(actual, expected):
            check(value, wanted)
    elif isinstance(expected, dict):
        assert set(actual) == set(expected)
        for key, wanted in expected.items():
            check(actual[key], wanted)


try:
    assert hou.applicationVersion() == (22, 0, 508)
    geometry, control = hou.Geometry(), hou.Geometry()
    geometry.createPoints([(0.0, 0.0, 0.0), (1.0, 2.0, 3.0)])
    control.createPoints([(4.0, 5.0, 6.0)])
    positions = [[tuple(point.position()) for point in value.points()] for value in (geometry, control)]
    specifications = [
        ('float', 'floatAttribValue', 0.0, 2.5, -3.25),
        ('int', 'intAttribValue', 0, 11, -7),
        ('string', 'stringAttribValue', '', 'first', 'second'),
        ('dict', 'dictAttribValue', {}, {'n': 1, 'label': 'first'}, {'n': 2, 'label': 'second'}),
        ('float_array', 'floatListAttribValue', hou.attribData.Float, (1.25, 2.5), (-3.5, 4.25, 5.0)),
        ('int_array', 'intListAttribValue', hou.attribData.Int, (1, 2), (-3, 4, 5)),
        ('string_array', 'stringListAttribValue', hou.attribData.String, ('a', 'b'), ('c', 'd', 'e'))]
    cases = []
    for suffix, method, default, first, second in specifications:
        name = 'audit_detail_' + suffix
        attributes = []
        for owner in (geometry, control):
            attribute = (owner.addArrayAttrib(hou.attribType.Global, name, default)
                         if suffix.endswith('_array') else owner.addAttrib(hou.attribType.Global, name, default))
            attributes.append(attribute)
        control_value = {'float': 9.5, 'int': 99, 'string': 'control',
                         'dict': {'n': 99, 'label': 'control'}, 'float_array': (9.5,),
                         'int_array': (99,), 'string_array': ('control',)}[suffix]
        assert control.setGlobalAttribValue(attributes[1], control_value) is None
        check(control.attribValue(attributes[1]), control_value)
        cases.append({'name': name, 'attribute': attributes[0], 'control_attribute': attributes[1],
                      'method': method, 'first': first, 'second': second})
    controls = {case['name']: copy.deepcopy(control.attribValue(case['control_attribute'])) for case in cases}
    for pass_name in ('first', 'second'):
        for case in cases:
            identifier = case['name'] if pass_name == 'first' else case['attribute']
            assert geometry.setGlobalAttribValue(identifier, case[pass_name]) is None
            check(geometry.attribValue(case['attribute']), case[pass_name])
            for route, key in (('name', case['name']), ('handle', case['attribute'])):
                value = observed(pass_name + '_' + case['method'] + '_' + route,
                                 getattr(geometry, case['method'])(key))
                check(value, case[pass_name])
        for case in cases:
            check(control.attribValue(case['control_attribute']), controls[case['name']])
    for case in cases:
        try:
            getattr(geometry, case['method'])('audit_missing_detail')
        except hou.OperationFailed:
            pass
        else:
            raise AssertionError('Missing detail attribute did not raise OperationFailed')
        gate(case['method'], {'name_and_handle': True, 'two_value_passes': True,
                              'expected_final': case['second'], 'missing_name': 'OperationFailed'})
    dictionary = next(case for case in cases if case['method'] == 'dictAttribValue')
    for route, key in (('name', dictionary['name']), ('handle', dictionary['attribute'])):
        value = observed('dictionary_list_' + route, geometry.dictListAttribValue(key))
        check(value, (dictionary['second'],))
    try:
        geometry.dictListAttribValue('audit_missing_detail')
    except hou.OperationFailed:
        pass
    else:
        raise AssertionError('Missing dictionary detail did not raise OperationFailed')
    gate('dictListAttribValue', {'name_and_handle': True, 'scalar_dictionary_singleton': True,
                                'dictionary_arrays': 'not tested', 'missing_name': 'OperationFailed'})
    for case in cases:
        check(control.attribValue(case['control_attribute']), controls[case['name']])
    result['controls_preserved'] = True
    result['owned_topology_preserved'] = positions == [
        [tuple(point.position()) for point in value.points()] for value in (geometry, control)]
    assert result['owned_topology_preserved'] and geometry.primCount() == control.primCount() == 0
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 8
    result['complete'] = result['target_invocation_gates_passed'] == 8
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
