"""Keep one string container alive while reading and advancing its iterator."""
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
    # Populate before taking any iterator; never resize or destroy the container
    # while an iterator or its returned wrapper is alive.
    container = hou._StringTuple()
    result['uncredited_container_constructors'] += 1
    iterator = advanced = None
    try:
        container.push_back('first-owned-string')
        container.push_back('second-owned-string')
        result['uncredited_push_back_calls'] += 2
        iterator = container.iterator()
        result['uncredited_iterator_factory_calls'] += 1
        result['factory_result'] = {
            'module': type(iterator).__module__,
            'qualname': type(iterator).__qualname__,
            'is_exact_public_class': type(iterator) is hou.SwigPyIterator,
        }
        assert type(iterator) is hou.SwigPyIterator
        own = vars(hou.SwigPyIterator)
        seen = {}
        for name in ('value', 'incr'):
            identity = 'hou.SwigPyIterator.' + name
            descriptor = own[name]
            binding = seen.setdefault(id(descriptor), identity)
            result['selected_records'][identity] = {
                'metadata': {'declared_on_selected_class': True,
                             'in_child_descriptor_canonical_binding': binding},
                'observations': [], 'passed': False,
            }
            assert binding == identity

        def read(expected):
            row = {'expected': expected, 'passed': False}
            result['selected_records']['hou.SwigPyIterator.value']['observations'].append(row)
            result['target_method_invocations'] += 1
            actual = iterator.value()
            row.update(result_type_name=type(actual).__name__,
                       observed=actual if type(actual) is str else {'contents_uninspected': True})
            assert type(actual) is str and actual == expected
            row['passed'] = True

        read('first-owned-string')
        row = {'step': 1, 'passed': False}
        result['selected_records']['hou.SwigPyIterator.incr']['observations'].append(row)
        result['target_method_invocations'] += 1
        advanced = iterator.incr(1)
        row.update(result_type_module=type(advanced).__module__,
                   result_type_name=type(advanced).__qualname__,
                   is_exact_public_class=type(advanced) is hou.SwigPyIterator)
        assert type(advanced) is hou.SwigPyIterator
        row['passed'] = True
        read('second-owned-string')
        for record in result['selected_records'].values():
            record['passed'] = all(row['passed'] for row in record['observations'])
    finally:
        # Normal Python reference release, never call native destruction manually.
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
    assert len(result['selected_records']) == 2 and result['target_method_invocations'] == 3
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
