"""SDK-free finite outcome controls; never import the native exercise."""
import array
import ast
import hashlib
import json
import math
from pathlib import Path


def controls():
    source = Path(__file__).with_name('geometry_attribute_buffer_native.py')
    tree = ast.parse(source.read_text())
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name in ('payload_bytes', 'safe_value', 'measure_case', 'clear_geometry')]
    assert len(nodes) == 4
    namespace = {'array': array, 'memoryview': memoryview, 'hashlib': hashlib, 'math': math}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), 'exec'), namespace)
    measure = namespace['measure_case']
    outcomes = []

    def check(name, returned, readback, expected, scalar, passed=False, value=b''):
        observed = {}
        measure(lambda value: returned, lambda: readback, value, expected, scalar, observed)
        assert observed['passed'] is passed, (name, observed)
        json.dumps(observed, allow_nan=False)
        outcomes.append(name)

    for code, golden, scalar in [('f', (1.25, 2.5, 3.75), float), ('i', (2, 4, 6), int)]:
        values = array.array(code, golden)
        raw = values.tobytes()
        view = memoryview(values)
        try:
            for label, value in [('bytes', raw), ('array', values), ('memoryview', view),
                                 ('text', raw.decode('utf-8', 'surrogateescape'))]:
                check(code + '_' + label, None, golden, golden, scalar, True, value)
        finally:
            view.release()
    check('wrong_return', 1, (2,), (2,), int)
    check('wrong_container', None, [2], (2,), int)
    check('wrong_length', None, (2, 4), (2,), int)
    check('wrong_value', None, (4,), (2,), int)
    check('bool_is_not_int', None, (True,), (1,), int)
    check('int_is_not_float', None, (1,), (1.0,), float)
    check('nonfinite_retained', None, (float('nan'),), (1.0,), float)
    check('object_retained', None, (object(),), (1,), int)
    changed = array.array('i', [2])
    def mutate(value):
        value[0] = 4
    observed = {}
    measure(mutate, lambda: (2,), changed, (2,), int, observed)
    assert not observed['passed'] and not observed['input_preserved']
    outcomes.append('input_mutation')
    for kind in (ValueError, TimeoutError, KeyboardInterrupt, SystemExit, MemoryError):
        def fail(value):
            raise kind('synthetic')
        try:
            observed = {}
            measure(fail, lambda: (2,), b'', (2,), int, observed)
        except BaseException as error:
            assert type(error) is kind
        else:
            raise AssertionError('Fatal failure swallowed')
        outcomes.append(kind.__name__ + '_propagated')
        assert observed['stage'] == 'setter' and observed['error_type'] == kind.__name__
    def late_fail():
        raise ValueError('synthetic late getter')
    observed = {}
    try:
        measure(lambda value: 7, late_fail, b'', (2,), int, observed)
    except ValueError:
        assert observed['returned_value'] == 7 and observed['stage'] == 'getter'
    else:
        raise AssertionError('late getter swallowed')
    outcomes.append('late_getter_retains_return')
    class Opaque:
        def __eq__(self, other):
            raise AssertionError('opaque equality invoked')
    check('opaque_equality_not_invoked', None, (Opaque(),), (1,), int)
    check('oversize_bounded', None, (2,) * 10000, (2,), int)
    observed = {}
    measure(lambda value: None, lambda: (2,) * 10000, b'', (2,), int, observed)
    assert observed['readback_count'] == 10000 and len(observed['readback']) == 3 and observed['readback_truncated']
    values = array.array('i', [2])
    view = memoryview(values)
    observed = {}
    try:
        measure(lambda value: value.release(), lambda: (2,), view, (2,), int, observed)
    except ValueError:
        assert observed['returned_value'] is None and observed['readback'] == [2] and observed['stage'] == 'post_input_snapshot'
    else:
        raise AssertionError('post snapshot failure swallowed')
    outcomes.append('post_input_failure_retains_readback')
    class Geometry:
        def clear(self): return None
        def points(self): return ()
        def prims(self): raise ValueError('synthetic cleanup')
    entry = {'completed': False}
    try:
        namespace['clear_geometry'](Geometry(), entry)
    except ValueError:
        assert entry['returned_value'] is None and entry['points'] == 0 and entry['stage'] == 'prims' and not entry['completed']
    else:
        raise AssertionError('cleanup failure swallowed')
    json.dumps({'observations': [observed], 'cleanup': entry}, allow_nan=False)
    outcomes.append('partial_cleanup_terminal_serializable')
    return {'passed': True, 'count': len(outcomes), 'controls': outcomes,
            'SDK_imports': 0, 'native_calls': 0}


if __name__ == '__main__':
    print(json.dumps(controls()))
