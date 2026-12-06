"""Two existing Vector3 methods: oriented cross products and angles in degrees."""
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
casefile = Path(__file__).with_name('vector-cross-angle-cases.json')
methods = {3: ('cross', 'angleTo')}
result = {
    'complete': False,
    'selected_records': {
        f'hou.Vector{dim}.{name}': {'passed': False, 'observations': []}
        for dim, names in methods.items() for name in names
    },
    'target_method_invocations': 0, 'uncredited_constructor_calls': 0,
    'uncredited_component_reads': 0, 'newly_typed': 0,
    'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
    'full_public_denominator_known': False,
    'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'numeric_comparison': {'relative_tolerance': 1e-12, 'absolute_tolerance': 1e-12},
}


def timeout(signum, frame):
    raise TimeoutError('Vector cross/angle deadline')


def components(value, dim):
    items = tuple(value[i] for i in range(dim))
    result['uncredited_component_reads'] += dim
    result['last_component_read'] = {
        'types': [type(item).__name__ for item in items],
        'values': [item if type(item) in (float, int, str, bool, type(None))
                   else {'contents_uninspected': True} for item in items],
    }
    assert all(type(item) is float for item in items)
    return items


signal.signal(signal.SIGALRM, timeout)
try:
    signal.alarm(90)
    result['cases_sha256'] = hashlib.sha256(casefile.read_bytes()).hexdigest()
    assert result['cases_sha256'] == 'f4522d3132dff1be21c4e32d9c7a9bf1291491b4954cc22ff46132b89d10539c'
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
    seen = {}
    for dim, ctor in ((3, hou.Vector3),):
        own = type.__dict__['__dict__'].__get__(ctor)
        assert own.get('__module__') == 'hou'
        for name in methods[dim]:
            identity = f'hou.Vector{dim}.{name}'
            metadata = {
                'declared_on_selected_class': name in own,
                'class_module': own.get('__module__'),
                'class_qualname': own.get('__qualname__'),
            }
            result['selected_records'][identity]['metadata'] = metadata
            assert name in own
            binding = seen.setdefault(id(own[name]), identity)
            metadata['in_child_descriptor_canonical_binding'] = binding
            assert binding == identity
        for index, case in enumerate(cases[str(dim)]):
            left = ctor(tuple(case['left']))
            right = ctor(tuple(case['right']))
            result['uncredited_constructor_calls'] += 2
            before_left = components(left, dim)
            before_right = components(right, dim)
            assert before_left == tuple(case['left'])
            assert before_right == tuple(case['right'])
            for name in methods[dim]:
                if name not in case:
                    continue
                row = result['selected_records'][f'hou.Vector{dim}.{name}']
                observation = {'case': index, 'left': case['left'], 'right': case['right'],
                               'expected': case[name], 'passed': False}
                row['observations'].append(observation)
                result['target_method_invocations'] += 1
                try:
                    actual = getattr(left, name)(right)
                except BaseException as error:
                    observation['error_type'] = type(error).__name__
                    raise
                observation['result_type_name'] = type(actual).__name__
                if name == 'cross':
                    assert type(actual) is hou.Vector3
                    observed = components(actual, 3)
                    observation['observed_components'] = list(observed)
                    assert all(math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-12)
                               for x, y in zip(observed, case[name]))
                else:
                    observation['observed'] = actual if type(actual) in (float, int, str, bool, type(None)) else {'contents_uninspected': True}
                    assert type(actual) is float
                    assert math.isclose(actual, case[name], rel_tol=1e-12, abs_tol=1e-12)
                after_left = components(left, dim)
                after_right = components(right, dim)
                observation['left_after'] = list(after_left)
                observation['right_after'] = list(after_right)
                assert after_left == before_left and after_right == before_right
                observation['passed'] = True
        for name in methods[dim]:
            row = result['selected_records'][f'hou.Vector{dim}.{name}']
            row['passed'] = len(row['observations']) == (2 if name == 'cross' else 4) and all(item['passed'] for item in row['observations'])
    assert len(seen) == 2 and result['target_method_invocations'] == 6
    assert result['uncredited_constructor_calls'] == 8
    assert result['uncredited_component_reads'] == 66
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
