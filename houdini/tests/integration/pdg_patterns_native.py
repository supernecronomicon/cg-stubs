"""Finite PDG value/attribute parsing, with method and property credit separate."""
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
    raise TimeoutError('PDG patterns exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'properties': [], 'observations': {},
          'newly_typed': 0, 'existing_signature_improvements': 0,
          'property_annotation_improvements': 0, 'target_invocation_gates_total': 18,
          'property_gates_total': 3}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(kind, name, observed):
    result['methods'].append({'historical_identity': 'pdg.' + kind + '.' + name,
                              'gate_passed': True, 'observed': observed})


def observe(label, value):
    result['observations'][label] = {'type': type(value).__name__, 'value': value}
    return value


def check(actual, expected):
    assert type(actual) is type(expected), (type(actual).__name__, type(expected).__name__)
    assert actual == expected
    if isinstance(expected, (list, tuple)):
        for value, wanted in zip(actual, expected):
            check(value, wanted)
    elif isinstance(expected, dict):
        assert set(actual) == set(expected)
        for key, wanted in expected.items():
            assert type(key) is type(next(k for k in actual if k == key))
            check(actual[key], wanted)


try:
    assert hou.applicationVersion() == (22, 0, 508)
    attribute = pdg.AttributePattern('*example* literal')
    both = pdg.AttributePattern('example', default_match_type=pdg.attribMatchType.Both)
    relaxed = pdg.AttributePattern('dash-name', strict=False)
    delimited = pdg.AttributePattern('alpha,beta', delimiters=',')
    assert all(isinstance(value, pdg.AttributePattern) for value in (attribute, both, relaxed, delimited))
    assert both.contains('an_example_string') is True
    assert relaxed.contains('dash-name') is True
    assert delimited.contains('alpha') is True and delimited.contains('beta') is True
    assert delimited.contains('gamma') is False
    gate('AttributePattern', '__init__', {'wildcard_plain': True, 'explicit_Both': True,
                                         'relaxed_strict': True, 'comma_delimiters': True})
    components = observe('attribute_components', attribute.components('an_example_string'))
    missing = observe('attribute_components_missing', attribute.components('unmatched'))
    check(components, ('an_', 'example', '_string'))
    assert missing is None
    gate('AttributePattern', 'components', {'matched': components, 'missing': None})
    assert attribute.contains('an_example_string') is True
    assert attribute.contains('unmatched') is False
    gate('AttributePattern', 'contains', {'matching_and_missing': True})
    assert pdg.AttributePattern.isValidName('valid_name') is True
    assert pdg.AttributePattern.isValidName('has space') is False
    gate('AttributePattern', 'isValidName', {'valid_and_invalid': True})
    valid = observe('made_valid_name', pdg.AttributePattern.makeValidName('has space'))
    assert type(valid) is str
    assert pdg.AttributePattern.isValidName(valid) is True
    gate('AttributePattern', 'makeValidName', {'input': 'has space', 'result': valid})
    names = ['an_example_string', 'unmatched']
    expected_components = {'an_example_string': ('an_', 'example', '_string'),
                           'unmatched': ('', '', '')}
    values = observe('multi_components', attribute.multiComponents(names))
    retained = observe('multi_components_keep_plain', attribute.multiComponents(names, keep_plain=True))
    check(values, expected_components)
    check(retained, {**expected_components, 'literal': ('', 'literal', '')})
    gate('AttributePattern', 'multiComponents', {'matched_map': values, 'keep_plain_map': retained})
    matches = observe('multi_match', attribute.multiMatch(names))
    retained_names = observe('multi_match_keep_plain', attribute.multiMatch(names, keep_plain=True))
    check(matches, ['an_example_string'])
    assert type(retained_names) is list and all(type(value) is str for value in retained_names)
    assert sorted(retained_names) == ['an_example_string', 'literal']
    assert names == ['an_example_string', 'unmatched']
    gate('AttributePattern', 'multiMatch', {'matched': matches, 'keep_plain_names': retained_names,
                                          'input_preserved': True})
    numeric = pdg.ValuePattern('1-4 8')
    comma = pdg.ValuePattern('1-4,8', delimiter=',')
    stepped = pdg.ValuePattern('1-5:2')
    reverse = pdg.ValuePattern('8 1-4')
    words = pdg.ValuePattern('apple banana')
    variable = pdg.ValuePattern('1-5:2 0-1:0.5')
    assert all(isinstance(value, pdg.ValuePattern) for value in (numeric, comma, stepped, reverse, words, variable))
    check(comma.intArray(), [1, 2, 3, 8])
    check(stepped.intArray(), [1, 3])
    check(stepped.intArray(inclusive=True), [1, 3, 5])
    gate('ValuePattern', '__init__', {'numeric_step_words_and_comma_forms': True})
    component = observe('component_range', numeric.componentRange(0))
    included = observe('component_range_inclusive', numeric.componentRange(0, inclusive=True))
    missing = observe('component_range_missing', numeric.componentRange(99))
    check(component, [1.0, 3.0, 1.0])
    check(included, [1.0, 4.0, 1.0])
    assert missing is None
    gate('ValuePattern', 'componentRange', {'exclusive_last': component, 'inclusive_last': included, 'missing': None})
    check(numeric.componentStep(0), 1.0)
    check(stepped.componentStep(0), 2.0)
    gate('ValuePattern', 'componentStep', {'default': 1.0, 'explicit': 2.0})
    for value in (2, 2.0):
        assert numeric.contains(value) is True
    numeric_string = observe('numeric_string_contains', numeric.contains('2'))
    assert type(numeric_string) is bool
    assert numeric.contains(4) is False and numeric.contains(4, inclusive=True) is True
    assert numeric.contains(100) is False
    assert words.contains('apple') is True and words.contains('missing') is False
    gate('ValuePattern', 'contains', {'int_float': True, 'numeric_string_result': numeric_string, 'endpoint_and_missing': True, 'word_literal': True})
    matched = observe('contains_range', numeric.containsRange(2))
    included = observe('contains_range_inclusive', numeric.containsRange(4.0, inclusive=True))
    missing = observe('contains_range_missing', numeric.containsRange(100))
    check(matched, [1.0, 3.0, 1.0])
    check(included, [1.0, 4.0, 1.0])
    assert missing is None
    gate('ValuePattern', 'containsRange', {'exclusive': matched, 'inclusive': included, 'missing': None})
    for prefix, convert in [('float', float), ('int', int), ('string', str)]:
        array_method = prefix + 'Array'
        map_method = array_method + 'Map'
        expected = [convert(value) for value in (1, 2, 3, 8)]
        included_expected = [convert(value) for value in (1, 2, 3, 4, 8)]
        unsorted_expected = [convert(value) for value in (8, 1, 2, 3)]
        values = observe(array_method, getattr(numeric, array_method)())
        included = observe(array_method + '_inclusive', getattr(numeric, array_method)(inclusive=True))
        unsorted_values = observe(array_method + '_unsorted', getattr(reverse, array_method)(sorted=False))
        check(values, expected)
        check(included, included_expected)
        check(unsorted_values, unsorted_expected)
        gate('ValuePattern', array_method, {'exclusive': values, 'inclusive': included, 'unsorted': unsorted_values})
        mapping = observe(map_method, getattr(numeric, map_method)())
        included_map = observe(map_method + '_inclusive', getattr(numeric, map_method)(inclusive=True))
        check(mapping, {0: expected[:3], 1: expected[3:]})
        check(included_map, {0: included_expected[:4], 1: included_expected[4:]})
        gate('ValuePattern', map_method, {'component_keys_are_int': True, 'exclusive': mapping,
                                         'inclusive': included_map, 'dict_order_assumed': False})
    for name, cases in [('hasVariableStep', [(numeric, False), (variable, True)]),
                        ('isNumeric', [(numeric, True), (words, False)]),
                        ('minimumStep', [(numeric, 1.0), (variable, 0.5)])]:
        recorded = []
        for value, expected in cases:
            actual = observe(name + '_' + str(len(recorded)), getattr(value, name))
            check(actual, expected)
            recorded.append(actual)
        result['properties'].append({'identity': 'pdg.ValuePattern.' + name, 'gate_passed': True,
                                     'observed': recorded, 'annotation_improvement': 0})
    check(numeric.intArray(), [1, 2, 3, 8])
    check(attribute.components('an_example_string'), ('an_', 'example', '_string'))
    result['owned_patterns_preserved'] = True
    result['target_invocation_gates_passed'] = len(result['methods'])
    result['property_gates_passed'] = len(result['properties'])
    assert len({row['historical_identity'] for row in result['methods']}) == 18
    result['complete'] = result['target_invocation_gates_passed'] == 18 and result['property_gates_passed'] == 3
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    result['target_invocation_gates_passed'] = len(result['methods'])
    result['property_gates_passed'] = len(result['properties'])
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
