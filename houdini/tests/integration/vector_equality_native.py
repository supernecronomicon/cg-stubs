"""Three existing vector equality methods: component-wise default/explicit tolerances."""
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
casefile = Path(__file__).with_name('vector-equality-cases.json')
methods = {d: ('isAlmostEqual',) for d in (2, 3, 4)}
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
    'comparison_policy': 'Exact bool; cases comfortably inside/outside component tolerances',
}


def timeout(signum, frame):
    raise TimeoutError('Vector equality deadline')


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
    assert result['cases_sha256'] == 'b2a43e570e4092cbbcdd6ed51a8f9a69922802f45e8eb73da65a39db77f93703'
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
    for dim, ctor in ((2, hou.Vector2), (3, hou.Vector3), (4, hou.Vector4)):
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
            name = 'isAlmostEqual'
            for check in case['checks']:
                row = result['selected_records'][f'hou.Vector{dim}.{name}']
                observation = {'case': index, 'branch': case['branch'],
                               'left': case['left'], 'right': case['right'],
                               'expected': check['expected'], 'passed': False,
                               'call_mode': 'explicit' if 'tolerance' in check else 'default'}
                if 'tolerance' in check:
                    observation['tolerance'] = check['tolerance']
                row['observations'].append(observation)
                result['target_method_invocations'] += 1
                try:
                    if 'tolerance' in check:
                        actual = left.isAlmostEqual(right, tolerance=check['tolerance'])
                    else:
                        actual = left.isAlmostEqual(right)
                except BaseException as error:
                    observation['error_type'] = type(error).__name__
                    raise
                observation['result_type_name'] = type(actual).__name__
                observation['observed'] = actual if type(actual) in (float, int, str, bool, type(None)) else {'contents_uninspected': True}
                assert type(actual) is bool and actual is check['expected']
                after_left = components(left, dim)
                after_right = components(right, dim)
                observation['left_after'] = list(after_left)
                observation['right_after'] = list(after_right)
                assert after_left == before_left and after_right == before_right
                observation['passed'] = True
        for name in methods[dim]:
            row = result['selected_records'][f'hou.Vector{dim}.{name}']
            row['passed'] = len(row['observations']) == 5 and all(item['passed'] for item in row['observations'])
    assert len(seen) == 3 and result['target_method_invocations'] == 15
    assert result['uncredited_constructor_calls'] == 24
    assert result['uncredited_component_reads'] == 162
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
