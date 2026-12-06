"""Finite point and vertex attribute reads/writes on owned geometry."""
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
    raise TimeoutError('Element attributes exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0, 'existing_signature_improvements': 0,
          'target_invocation_gates_total': 20, 'controls_preserved': []}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(kind, method, observed):
    result['methods'].append({'historical_identity': 'hou.' + kind + '.' + method,
                              'gate_passed': True, 'observed': observed})


def check_value(actual, expected):
    assert type(actual) is type(expected), (type(actual).__name__, type(expected).__name__)
    assert actual == expected
    if isinstance(expected, tuple):
        assert len(actual) == len(expected)
        for value, wanted in zip(actual, expected):
            check_value(value, wanted)
    elif isinstance(expected, dict):
        assert set(actual) == set(expected)
        for key, wanted in expected.items():
            check_value(actual[key], wanted)


try:
    assert hou.applicationVersion() == (22, 0, 508)
    geometry = hou.Geometry()
    coordinates = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
    points = list(geometry.createPoints(coordinates))
    primitive = geometry.createPolygon()
    vertices = [primitive.addVertex(point) for point in points]
    for kind, owner_type, elements in [('Point', hou.attribType.Point, points),
                                       ('Vertex', hou.attribType.Vertex, vertices)]:
        selected, control = elements[:2]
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
            name = 'owned_' + kind.lower() + '_' + suffix
            attribute = (geometry.addArrayAttrib(owner_type, name, default)
                         if suffix.endswith('_array') else geometry.addAttrib(owner_type, name, default))
            cases.append({'name': name, 'attribute': attribute, 'method': method,
                          'first': first, 'second': second})
        controls = {case['name']: copy.deepcopy(control.attribValue(case['attribute'])) for case in cases}
        for pass_name in ('first', 'second'):
            for case in cases:
                identifier = case['name'] if pass_name == 'first' else case['attribute']
                assert selected.setAttribValue(identifier, case[pass_name]) is None
                check_value(selected.attribValue(case['attribute']), case[pass_name])
                check_value(getattr(selected, case['method'])(case['name']), case[pass_name])
            for case in cases:
                check_value(control.attribValue(case['attribute']), controls[case['name']])
        gate(kind, 'setAttribValue', {'name_and_handle': True,
                                     'scalar_float_int_string_dict_and_three_arrays': True,
                                     'independent_readbacks': True, 'controls_preserved': True})
        for case in cases:
            getter = getattr(selected, case['method'])
            check_value(getter(case['name']), case['second'])
            check_value(getter(case['attribute']), case['second'])
            try:
                getter('owned_missing_attribute')
            except hou.OperationFailed:
                pass
            else:
                raise AssertionError('Missing attribute did not raise OperationFailed')
            gate(kind, case['method'], {'name_and_handle': True, 'expected': case['second'],
                                        'missing_name': 'OperationFailed'})
        dictionary = next(case for case in cases if case['method'] == 'dictAttribValue')
        for identifier in (dictionary['name'], dictionary['attribute']):
            check_value(selected.dictListAttribValue(identifier), (dictionary['second'],))
        try:
            selected.dictListAttribValue('owned_missing_attribute')
        except hou.OperationFailed:
            pass
        else:
            raise AssertionError('Missing dictionary list did not raise OperationFailed')
        gate(kind, 'dictListAttribValue', {'name_and_handle': True, 'scalar_dictionary_singleton': True,
                                          'dictionary_arrays': 'not tested', 'missing_name': 'OperationFailed'})
        for case in cases:
            for identifier in (case['name'], case['attribute']):
                check_value(selected.attribValue(identifier), case['second'])
        try:
            selected.attribValue('owned_missing_attribute')
        except hou.OperationFailed:
            pass
        else:
            raise AssertionError('Missing generic attribute did not raise OperationFailed')
        gate(kind, 'attribValue', {'seven_selected_data_kinds': True, 'name_and_handle': True,
                                   'missing_name': 'OperationFailed'})
        for case in cases:
            check_value(control.attribValue(case['attribute']), controls[case['name']])
        result['controls_preserved'].append(kind)
    assert [tuple(point.position()) for point in geometry.points()] == coordinates
    assert len(geometry.prims()) == 1
    assert [value.point().number() for value in primitive.vertices()] == [0, 1, 2]
    result['owned_topology_preserved'] = True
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
