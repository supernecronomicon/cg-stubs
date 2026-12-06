"""Test previous decrement-then-read hypothesis from a verified second position."""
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

        def read(expected):
            value = iterator.value()
            result['uncredited_value_calls'] += 1
            observation = {'expected': expected, 'type': type(value).__name__,
                           'observed': value if type(value) is str else {'contents_uninspected': True}}
            result.setdefault('uncredited_value_observations', []).append(observation)
            assert type(value) is str and value == expected
            return value

        for name in ('previous',):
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
            read('first-owned-string')
            advanced = iterator.incr(1)
            result['uncredited_incr_calls'] += 1
            assert type(advanced) is hou.SwigPyIterator
            before = read('second-owned-string')
            observation = {'before': before, 'expected_return': 'first-owned-string', 'passed': False}
            row['observations'].append(observation)
            result['target_method_invocations'] += 1
            returned = iterator.previous()
            observation['returned_type'] = type(returned).__name__
            observation['returned'] = returned if type(returned) is str else {'contents_uninspected': True}
            assert type(returned) is str and returned == 'first-owned-string'
            observation['after'] = read('first-owned-string')
            observation['passed'] = row['passed'] = True
            returned = advanced = iterator = None
        assert result['uncredited_iterator_factory_calls'] == 1
        assert result['uncredited_incr_calls'] == 1
        assert result['uncredited_value_calls'] == 3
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
    assert len(result['selected_records']) == 1 and result['target_method_invocations'] == 1
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
