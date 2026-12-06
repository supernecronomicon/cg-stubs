"""Check finite same-container distance and explicit abstract constructor rejection."""
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback
from types import FunctionType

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
    own = vars(hou.SwigPyIterator)
    seen = {}
    for name in ('__init__', 'distance'):
        identity = 'hou.SwigPyIterator.' + name
        binding = seen.setdefault(id(own[name]), identity)
        result['selected_records'][identity] = {
            'metadata': {'declared_on_selected_class': True,
                         'in_child_descriptor_canonical_binding': binding},
            'observations': [], 'passed': False}
        assert binding == identity

    constructor = result['selected_records']['hou.SwigPyIterator.__init__']
    constructor['ordinary_Python_metaclass'] = type(hou.SwigPyIterator) is type
    constructor['inherited_object_new'] = hou.SwigPyIterator.__new__ is object.__new__
    assert constructor['ordinary_Python_metaclass'] and constructor['inherited_object_new']
    assert hou.SwigPyIterator.__bases__ == (object,)
    assert type(own['__init__']) is FunctionType
    assert all('__del__' not in vars(base) for base in hou.SwigPyIterator.__mro__)
    assert own['__init__'].__code__.co_filename == hou.__file__
    expected_code = compile(
        "def expected(self, *args, **kwargs):\n"
        "    raise AttributeError('No constructor defined - class is abstract')\n",
        '<expected immediate-raise constructor>', 'exec').co_consts[0]
    actual_code = own['__init__'].__code__
    for field in ('co_code', 'co_consts', 'co_names', 'co_argcount',
                  'co_posonlyargcount', 'co_kwonlyargcount'):
        assert getattr(actual_code, field) == getattr(expected_code, field)
    if 'AttributeError' in own['__init__'].__globals__:
        assert own['__init__'].__globals__['AttributeError'] is AttributeError
    else:
        assert type(own['__init__'].__builtins__) is dict
        assert own['__init__'].__builtins__.get('AttributeError') is AttributeError
    constructor['exact_immediate_raise_code_verified_before_call'] = True
    observation = {'call': 'SwigPyIterator()', 'expected_exception': 'AttributeError', 'passed': False}
    constructor['observations'].append(observation)
    result['target_method_invocations'] += 1
    try:
        unexpected = hou.SwigPyIterator()
    except Exception as error:
        observation['exception_type'] = type(error).__name__
        observation['exception_message'] = str(error)
    else:
        observation['unexpected_return_type'] = {'module': type(unexpected).__module__,
                                               'name': type(unexpected).__qualname__}
        unexpected = None
    assert observation.get('exception_type') == 'AttributeError'
    assert observation.get('exception_message') == 'No constructor defined - class is abstract'
    observation['passed'] = constructor['passed'] = True
    result['constructor_rejection_precedes_private_setup'] = True

    container = hou._StringTuple()
    result['uncredited_container_constructors'] += 1
    left = right = advanced = receiver = other = None
    try:
        container.push_back('first-owned-string')
        container.push_back('second-owned-string')
        result['uncredited_push_back_calls'] += 2
        result['uncredited_value_calls'] = 0
        result['uncredited_incr_calls'] = 0
        row = result['selected_records']['hou.SwigPyIterator.distance']

        def fresh():
            iterator = container.iterator()
            result['uncredited_iterator_factory_calls'] += 1
            assert type(iterator) is hou.SwigPyIterator
            return iterator

        def read(iterator, expected, check=True):
            value = iterator.value()
            result['uncredited_value_calls'] += 1
            observation = {'expected': expected, 'type': type(value).__name__,
                           'observed': value if type(value) is str else {'contents_uninspected': True}}
            result.setdefault('uncredited_value_observations', []).append(observation)
            if check:
                assert type(value) is str and value == expected
            return value if type(value) is str else {'contents_uninspected': True}

        left = fresh()
        right = fresh()
        for case in ('equal', 'left_second', 'right_first'):
            if case == 'left_second':
                advanced = left.incr(1)
                result['uncredited_incr_calls'] += 1
                assert type(advanced) is hou.SwigPyIterator
            receiver, other = (right, left) if case == 'right_first' else (left, right)
            expected_receiver = 'second-owned-string' if case == 'left_second' else 'first-owned-string'
            expected_other = 'second-owned-string' if case == 'right_first' else 'first-owned-string'
            expected = {'equal': 0, 'left_second': -1, 'right_first': 1}[case]
            before_receiver = read(receiver, expected_receiver)
            before_other = read(other, expected_other)
            observation = {'case': case, 'receiver_before': before_receiver,
                           'other_before': before_other, 'expected': expected, 'passed': False}
            row['observations'].append(observation)
            result['target_method_invocations'] += 1
            value = receiver.distance(other)
            observation['returned_type'] = {'module': type(value).__module__, 'name': type(value).__qualname__}
            observation['distance'] = value if type(value) is int else {'contents_uninspected': True}
            observation['receiver_after'] = read(receiver, expected_receiver, check=False)
            observation['other_after'] = read(other, expected_other, check=False)
            assert type(value) is int and value == expected
            assert observation['receiver_after'] == before_receiver
            assert observation['other_after'] == before_other
            observation['passed'] = True
        row['passed'] = True
        assert result['uncredited_iterator_factory_calls'] == 2
        assert result['uncredited_incr_calls'] == 1
        assert result['uncredited_value_calls'] == 12
    finally:
        left = right = advanced = receiver = other = None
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
    assert len(result['selected_records']) == 2 and result['target_method_invocations'] == 4
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
