"""Finite same-kind comparison and hash observations on owned math values."""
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


class NativeDeadline(BaseException):
    pass


def expired(signum, frame):
    raise NativeDeadline('Value comparisons exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0, 'existing_signature_improvements': 0,
          'target_invocation_gates_total': 30}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def plain(value):
    return value if type(value) in (bool, int, float, str, type(None)) else None


def compare(left, equal, different, method, row):
    observed = {'direct': [], 'direct_types': []}
    row['observed'] = observed
    if method in ('__eq__', '__ne__'):
        direct = []
        for value in (left, equal, different):
            answer = getattr(left, method)(value)
            direct.append(answer)
            observed['direct'].append(plain(answer))
            observed['direct_types'].append(type(answer).__name__)
        if method == '__eq__':
            operators = [left == left, left == equal, left == different,
                         equal == left, different == left]
            expected = [True, True, False]
            operator_expected = [True, True, False, True, False]
        else:
            operators = [left != left, left != equal, left != different,
                         equal != left, different != left]
            expected = [False, False, True]
            operator_expected = [False, False, True, False, True]
        observed['operators'] = [plain(value) for value in operators]
        observed['operator_types'] = [type(value).__name__ for value in operators]
        assert all(type(value) is bool for value in direct + operators)
        assert direct == expected and operators == operator_expected
        return
    direct = []
    for value in (left, equal, different):
        answer = value.__hash__()
        direct.append(answer)
        observed['direct'].append(plain(answer))
        observed['direct_types'].append(type(answer).__name__)
    builtin = []
    observed['builtin'] = []
    observed['builtin_types'] = []
    for value in (left, equal, different):
        answer = hash(value)
        builtin.append(answer)
        observed['builtin'].append(plain(answer))
        observed['builtin_types'].append(type(answer).__name__)
    assert all(type(value) is int for value in direct + builtin)
    repeated_direct = [value.__hash__() for value in (left, equal, different)]
    repeated_builtin = [hash(value) for value in (left, equal, different)]
    observed['repeated_direct'] = [plain(value) for value in repeated_direct]
    observed['repeated_builtin'] = [plain(value) for value in repeated_builtin]
    assert direct == repeated_direct and builtin == repeated_builtin
    observed.update(unchanged_repeat_stable=True,
                    equal_object_hash_consistency='not asserted',
                    dictionary_key_safety='not established')


def check_type(name, values, expected, readback):
    assert all(isinstance(value, getattr(hou, name)) for value in values)
    assert [readback(value) for value in values] == expected
    for method in ('__eq__', '__ne__', '__hash__'):
        row = {'historical_identity': 'hou.' + name + '.' + method, 'gate_passed': False}
        result['methods'].append(row)
        try:
            compare(*values, method, row)
            row['gate_passed'] = True
        except Exception as error:
            row['failure_type'] = type(error).__name__
            traceback.print_exc()
    assert [readback(value) for value in values] == expected


try:
    assert hou.applicationVersion() == (22, 0, 508)
    for size in (2, 3, 4):
        values = tuple(float(i + 1) for i in range(size))
        changed = (values[0] + 1.0,) + values[1:]
        cls = getattr(hou, 'Vector' + str(size))
        check_type('Vector' + str(size), [cls(values), cls(values), cls(changed)],
                   [values, values, changed], tuple)
    for size in (2, 3, 4):
        values = tuple(float(i + 1) for i in range(size * size))
        changed = values[:-1] + (values[-1] + 1.0,)
        cls = getattr(hou, 'Matrix' + str(size))
        check_type('Matrix' + str(size), [cls(values), cls(values), cls(changed)],
                   [values, values, changed], lambda value: value.asTuple())
    first = (0.0, 0.0, 0.0, 1.0)
    changed = (1.0, 0.0, 0.0, 0.0)
    check_type('Quaternion', [hou.Quaternion(first), hou.Quaternion(first), hou.Quaternion(changed)],
               [first, first, changed], tuple)
    first = (0.0, 0.0, 0.0, 1.0, 2.0, 3.0)
    changed = (0.0, 0.0, 0.0, 2.0, 2.0, 3.0)
    check_type('BoundingBox', [hou.BoundingBox(*first), hou.BoundingBox(*first), hou.BoundingBox(*changed)],
               [first, first, changed], lambda value: tuple(value.minvec()) + tuple(value.maxvec()))
    first = (0.0, 0.0, 1.0, 2.0)
    changed = (0.0, 0.0, 2.0, 2.0)
    check_type('BoundingRect', [hou.BoundingRect(*first), hou.BoundingRect(*first), hou.BoundingRect(*changed)],
               [first, first, changed], lambda value: tuple(value.min()) + tuple(value.max()))
    first = (0.25, 0.5, 0.75)
    changed = (0.5, 0.5, 0.75)
    check_type('Color', [hou.Color(first), hou.Color(first), hou.Color(changed)],
               [first, first, changed], lambda value: value.rgb())
    result['owned_values_preserved'] = True
    result['target_invocation_gates_passed'] = sum(row['gate_passed'] for row in result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 30
    result['complete'] = result['target_invocation_gates_passed'] == 30
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    result['target_invocation_gates_passed'] = sum(row['gate_passed'] for row in result['methods'])
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
