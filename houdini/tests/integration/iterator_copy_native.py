"""Check copy independence and equal/unequal live same-container positions."""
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
    original = clone = advanced = None
    try:
        container.push_back('first-owned-string')
        container.push_back('second-owned-string')
        result['uncredited_push_back_calls'] += 2
        original = container.iterator()
        result['uncredited_iterator_factory_calls'] += 1
        assert type(original) is hou.SwigPyIterator
        result['uncredited_value_calls'] = 0
        result['uncredited_incr_calls'] = 0
        own = vars(hou.SwigPyIterator)
        seen = {}
        for name in ('copy', 'equal', '__eq__', '__ne__'):
            identity = 'hou.SwigPyIterator.' + name
            binding = seen.setdefault(id(own[name]), identity)
            result['selected_records'][identity] = {
                'metadata': {'declared_on_selected_class': True,
                             'in_child_descriptor_canonical_binding': binding},
                'observations': [], 'passed': False}
            assert binding == identity

        def read(iterator, expected):
            value = iterator.value()
            result['uncredited_value_calls'] += 1
            record = {'expected': expected, 'type': type(value).__name__,
                      'observed': value if type(value) is str else {'contents_uninspected': True}}
            result.setdefault('uncredited_value_observations', []).append(record)
            assert type(value) is str and value == expected
            return value

        read(original, 'first-owned-string')
        copy_row = {'passed': False}
        result['selected_records']['hou.SwigPyIterator.copy']['observations'].append(copy_row)
        result['target_method_invocations'] += 1
        clone = original.copy()
        copy_row['returned_exact_public_class'] = type(clone) is hou.SwigPyIterator
        assert type(clone) is hou.SwigPyIterator
        read(clone, 'first-owned-string')

        def compare(phase, same_position):
            for name in ('equal', '__eq__', '__ne__'):
                expected = not same_position if name == '__ne__' else same_position
                observation = {'phase': phase, 'expected': expected, 'passed': False}
                result['selected_records']['hou.SwigPyIterator.' + name]['observations'].append(observation)
                result['target_method_invocations'] += 1
                if name == 'equal':
                    actual = original.equal(clone)
                elif name == '__eq__':
                    actual = original.__eq__(clone)
                else:
                    actual = original.__ne__(clone)
                observation.update(result_type=type(actual).__name__,
                                   observed=actual if type(actual) is bool else {'contents_uninspected': True})
                assert type(actual) is bool and actual is expected
                observation['passed'] = True

        compare('same_position', True)
        advanced = clone.incr(1)
        result['uncredited_incr_calls'] += 1
        assert type(advanced) is hou.SwigPyIterator
        copy_row['clone_after_advance'] = read(clone, 'second-owned-string')
        copy_row['original_after_clone_advance'] = read(original, 'first-owned-string')
        copy_row['passed'] = True
        compare('different_positions', False)
        for record in result['selected_records'].values():
            record['passed'] = all(x['passed'] for x in record['observations'])
        assert result['uncredited_value_calls'] == 4
    finally:
        advanced = None
        clone = None
        original = None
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
    assert len(result['selected_records']) == 4 and result['target_method_invocations'] == 7
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
