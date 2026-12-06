"""Three segment methods: oblique interior projection and both endpoint clamps."""
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
output = Path(sys.argv[1])
casefile = Path(__file__).with_name('vector-segment-cases.json')
methods = {'distanceToSegment': 'distance', 'distance2ToSegment': 'distance_squared',
           'pointOnSegment': 'closest'}
result = {
    'complete': False,
    'selected_records': {f'hou.Vector3.{name}': {'passed': False, 'observations': []}
                         for name in methods},
    'target_method_invocations': 0, 'uncredited_constructor_calls': 0,
    'uncredited_component_reads': 0, 'newly_typed': 0,
    'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
    'full_public_denominator_known': False,
    'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'numeric_comparison': {'relative_tolerance': 1e-12, 'absolute_tolerance': 1e-12},
    'degenerate_segments_tested': False,
}


def timeout(signum, frame):
    raise TimeoutError('Vector segment deadline')


def components(value):
    items = tuple(value[i] for i in range(3))
    result['uncredited_component_reads'] += 3
    result['last_component_read'] = {
        'types': [type(item).__name__ for item in items],
        'values': [item if type(item) in (float, int, str, bool, type(None))
                   else {'contents_uninspected': True} for item in items],
    }
    assert all(type(item) is float for item in items)
    return items


def close(actual, expected):
    return math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)


signal.signal(signal.SIGALRM, timeout)
try:
    signal.alarm(90)
    result['cases_sha256'] = hashlib.sha256(casefile.read_bytes()).hexdigest()
    assert result['cases_sha256'] == '956e0d3fd6a81a7808a63259cfc6092448885ee22e082134f302340f56fe987b'
    cases = json.loads(casefile.read_text())
    import hou

    assert hou.applicationVersion() == (22, 0, 508)
    assert sorted(os.sched_getaffinity(0)) == [2, 3]
    assert not hou.isUIAvailable()
    source = Path(hou.__file__)
    assert source.name == 'hou.py'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == '7cab19b2ee847dedb02a3741460017fde89d5949d253ab084160eb38b975ee67'
    result['hou_source_sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
    result['affinity'] = [2, 3]
    own = type.__dict__['__dict__'].__get__(hou.Vector3)
    assert own.get('__module__') == 'hou'
    seen = {}
    for name in methods:
        identity = 'hou.Vector3.' + name
        metadata = {'declared_on_selected_class': name in own,
                    'class_module': own.get('__module__'),
                    'class_qualname': own.get('__qualname__')}
        result['selected_records'][identity]['metadata'] = metadata
        assert name in own
        binding = seen.setdefault(id(own[name]), identity)
        metadata['in_child_descriptor_canonical_binding'] = binding
        assert binding == identity
    for case in cases:
        inputs = {name: hou.Vector3(tuple(case[name])) for name in ('point', 'start', 'end')}
        result['uncredited_constructor_calls'] += 3
        before = {name: components(value) for name, value in inputs.items()}
        assert all(value == tuple(case[name]) for name, value in before.items())
        for name, key in methods.items():
            observation = {'branch': case['branch'], 'point': case['point'],
                           'start': case['start'], 'end': case['end'],
                           'expected': case[key], 'passed': False}
            result['selected_records']['hou.Vector3.' + name]['observations'].append(observation)
            result['target_method_invocations'] += 1
            try:
                actual = getattr(inputs['point'], name)(inputs['start'], inputs['end'])
            except BaseException as error:
                observation['error_type'] = type(error).__name__
                raise
            observation['result_type_name'] = type(actual).__name__
            if name == 'pointOnSegment':
                observation['result_type_module'] = type(actual).__module__
                assert type(actual) is hou.Vector3
                observed = components(actual)
                observation['observed_components'] = list(observed)
                assert all(close(a, b) for a, b in zip(observed, case[key]))
            else:
                observation['observed'] = actual if type(actual) in (float, int, str, bool, type(None)) else {'contents_uninspected': True}
                assert type(actual) is float and close(actual, case[key])
            after = {item: components(value) for item, value in inputs.items()}
            observation['inputs_after'] = {item: list(value) for item, value in after.items()}
            assert after == before
            observation['passed'] = True
    for row in result['selected_records'].values():
        row['passed'] = len(row['observations']) == 3 and all(item['passed'] for item in row['observations'])
    assert len(seen) == 3 and result['target_method_invocations'] == 9
    assert result['uncredited_constructor_calls'] == 9
    assert result['uncredited_component_reads'] == 117
    assert all(row['passed'] for row in result['selected_records'].values())
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
