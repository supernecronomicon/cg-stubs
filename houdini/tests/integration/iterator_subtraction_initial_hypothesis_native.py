"""Check the independent integer and iterator subtraction return forms."""
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
output = Path(sys.argv[1])
result = {
    'complete': False, 'selected_records': {}, 'target_method_invocations': 0,
    'uncredited_container_constructors': 0, 'uncredited_push_back_calls': 0,
    'uncredited_iterator_factory_calls': 0,
    'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'newly_typed': 0, 'existing_signature_improvements': 0,
    'full_public_denominator_known': False,
}


def timeout(signum, frame):
    raise TimeoutError('Owned string iterator deadline')


def exercise(hou):
    container = hou._StringTuple()
    result['uncredited_container_constructors'] += 1
    original = returned = left = right = advanced = None
    try:
        container.push_back('first-owned-string')
        container.push_back('second-owned-string')
        result['uncredited_push_back_calls'] += 2
        result['uncredited_value_calls'] = 0
        result['uncredited_incr_calls'] = 0
        identity = 'hou.SwigPyIterator.__sub__'
        descriptor = vars(hou.SwigPyIterator)['__sub__']
        row = {'metadata': {'declared_on_selected_class': True,
                            'in_child_descriptor_identity': id(descriptor),
                            'in_child_descriptor_canonical_binding': identity},
               'observations': [], 'passed': False}
        result['selected_records'][identity] = row

        def fresh():
            value = container.iterator()
            result['uncredited_iterator_factory_calls'] += 1
            assert type(value) is hou.SwigPyIterator
            return value

        def read(value_iterator, expected, check=True):
            value = value_iterator.value()
            result['uncredited_value_calls'] += 1
            observation = {'expected': expected, 'type': type(value).__name__,
                           'observed': value if type(value) is str else {'contents_uninspected': True}}
            result.setdefault('uncredited_value_observations', []).append(observation)
            if check:
                assert type(value) is str and value == expected
            return value if type(value) is str else {'contents_uninspected': True}

        original = fresh()
        read(original, 'first-owned-string')
        advanced = original.incr(1)
        result['uncredited_incr_calls'] += 1
        assert type(advanced) is hou.SwigPyIterator
        before = read(original, 'second-owned-string')
        observation = {'case': 'integer', 'step': 1, 'source_before': before, 'passed': False}
        row['observations'].append(observation)
        result['target_method_invocations'] += 1
        returned = original.__sub__(1)
        observation['returned_type'] = {'module': type(returned).__module__, 'name': type(returned).__qualname__}
        observation['returned_exact_public_class'] = type(returned) is hou.SwigPyIterator
        assert type(returned) is hou.SwigPyIterator
        observation['source_after'] = read(original, 'second-owned-string', check=False)
        observation['returned_after'] = read(returned, 'first-owned-string', check=False)
        assert observation['source_after'] == 'second-owned-string'
        assert observation['returned_after'] == 'first-owned-string'
        observation['passed'] = True
        original = returned = advanced = None

        left = fresh()
        right = fresh()
        read(left, 'first-owned-string')
        advanced = left.incr(1)
        result['uncredited_incr_calls'] += 1
        assert type(advanced) is hou.SwigPyIterator
        left_before = read(left, 'second-owned-string')
        right_before = read(right, 'first-owned-string')
        observation = {'case': 'same_container_iterator', 'left_before': left_before,
                       'right_before': right_before, 'expected_difference': 1, 'passed': False}
        row['observations'].append(observation)
        result['target_method_invocations'] += 1
        difference = left.__sub__(right)
        observation['returned_type'] = {'module': type(difference).__module__, 'name': type(difference).__qualname__}
        observation['difference'] = difference if type(difference) is int else {'contents_uninspected': True}
        observation['left_after'] = read(left, 'second-owned-string', check=False)
        observation['right_after'] = read(right, 'first-owned-string', check=False)
        assert type(difference) is int and difference == 1
        assert observation['left_after'] == left_before and observation['right_after'] == right_before
        observation['passed'] = row['passed'] = True
        assert result['uncredited_iterator_factory_calls'] == 3
        assert result['uncredited_incr_calls'] == 2
        assert result['uncredited_value_calls'] == 9
    finally:
        original = returned = left = right = advanced = None
        result['iterator_references_released_before_container'] = True


signal.signal(signal.SIGALRM, timeout)
try:
    signal.alarm(90)
    import hou
    import _hou

    assert hou.applicationVersion() == (22, 0, 508)
    assert sorted(os.sched_getaffinity(0)) == [2, 3] and not hou.isUIAvailable()
    for label, module, expected in (
        ('wrapper', hou, '7cab19b2ee847dedb02a3741460017fde89d5949d253ab084160eb38b975ee67'),
        ('compiled', _hou, '08103235261f0abc108a70503d275c5237505fe2e52376e8c196ed469b45aff8'),
    ):
        digest = hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
        result[label + '_sha256'] = digest
        assert digest == expected
    exercise(hou)
    assert len(result['selected_records']) == 1 and result['target_method_invocations'] == 2
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
