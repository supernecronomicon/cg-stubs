"""Check in-place step methods through original and returned positions."""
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
    iterator = advanced = returned = None
    try:
        container.push_back('first-owned-string')
        container.push_back('second-owned-string')
        result['uncredited_push_back_calls'] += 2
        result['uncredited_value_calls'] = 0
        result['uncredited_incr_calls'] = 0
        own = vars(hou.SwigPyIterator)
        seen = {}

        def read(value_iterator, expected, check=True):
            value = value_iterator.value()
            result['uncredited_value_calls'] += 1
            observation = {'expected': expected, 'type': type(value).__name__,
                           'observed': value if type(value) is str else {'contents_uninspected': True}}
            result.setdefault('uncredited_value_observations', []).append(observation)
            if check:
                assert type(value) is str and value == expected
            return value if type(value) is str else {'contents_uninspected': True}

        for name in ('__iadd__', '__isub__'):
            identity = 'hou.SwigPyIterator.' + name
            binding = seen.setdefault(id(own[name]), identity)
            row = {'metadata': {'declared_on_selected_class': True,
                                'in_child_descriptor_canonical_binding': binding},
                   'observations': [], 'passed': False}
            result['selected_records'][identity] = row
            assert binding == identity
            iterator = container.iterator()
            result['uncredited_iterator_factory_calls'] += 1
            row['factory_type'] = {'module': type(iterator).__module__, 'name': type(iterator).__qualname__}
            assert type(iterator) is hou.SwigPyIterator
            before = read(iterator, 'first-owned-string')
            if name == '__isub__':
                advanced = iterator.incr(1)
                result['uncredited_incr_calls'] += 1
                assert type(advanced) is hou.SwigPyIterator
                before = read(iterator, 'second-owned-string')
            expected = 'second-owned-string' if name == '__iadd__' else 'first-owned-string'
            observation = {'step': 1, 'before': before, 'expected_after': expected, 'passed': False}
            row['observations'].append(observation)
            result['target_method_invocations'] += 1
            returned = iterator.__iadd__(1) if name == '__iadd__' else iterator.__isub__(1)
            observation['returned_type'] = {'module': type(returned).__module__, 'name': type(returned).__qualname__}
            observation['returned_exact_public_class'] = type(returned) is hou.SwigPyIterator
            assert type(returned) is hou.SwigPyIterator
            observation['original_after'] = read(iterator, expected, check=False)
            observation['returned_after'] = read(returned, expected, check=False)
            assert type(observation['original_after']) is str and observation['original_after'] == expected
            assert type(observation['returned_after']) is str and observation['returned_after'] == expected
            observation['passed'] = row['passed'] = True
            returned = advanced = iterator = None
        assert result['uncredited_iterator_factory_calls'] == 2
        assert result['uncredited_incr_calls'] == 1
        assert result['uncredited_value_calls'] == 7
    finally:
        returned = None
        advanced = None
        iterator = None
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
    assert len(result['selected_records']) == 2 and result['target_method_invocations'] == 2
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
