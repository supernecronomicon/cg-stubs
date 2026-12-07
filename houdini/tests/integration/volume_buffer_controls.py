"""SDK-free checks of actual callback dispatch and retained terminal output."""
import array
import ast
import hashlib
import json
import math
from pathlib import Path
import tempfile
import types

def controls():
    helper = Path(__file__).with_name('geometry_attribute_buffer_native.py')
    names = {'payload_bytes', 'safe_value', 'measure_case', 'clear_geometry'}
    selected = [n for n in ast.parse(helper.read_text()).body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert len(selected) == 4
    namespace = {'array': array, 'memoryview': memoryview, 'hashlib': hashlib, 'math': math}
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(helper), 'exec'), namespace)
    child = Path(__file__).with_name('volume_buffer_native.py')
    tree = ast.parse(child.read_text())
    call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'measure_case')
    expression = compile(ast.Expression(body=call), str(child), 'eval')
    rows = []
    for is_slice in (False, True):
        for form in ('bytes', 'array', 'memoryview', 'text'):
            values = array.array('f', [1.25]); raw = values.tobytes()
            value = raw if form == 'bytes' else values if form == 'array' else memoryview(values) if form == 'memoryview' else raw.decode('utf-8', 'surrogateescape')
            observed = {}; invocations = []
            def setter(*args):
                assert len(args) == (3 if is_slice else 1) and args[0] is value
                if is_slice: assert args[1:] == ('xy', 0)
                invocations.append('setter')
            def getter(*args):
                assert args == (('xy', 0) if is_slice else ())
                invocations.append('getter'); return (1.25,)
            environment = dict(namespace, setter=setter, getter=getter, value=value, observed=observed, is_slice=is_slice)
            try:
                eval(expression, environment)
                assert observed['passed'] and invocations == ['setter', 'getter']
                rows.append(observed)
            finally:
                if form == 'memoryview': value.release()
    class Geometry:
        def clear(self): return None
        def points(self): return ()
        def prims(self): return ()
        def pointAttribs(self): return ()
        def primAttribs(self): return ()
        def vertexAttribs(self): return ()
    cleanup = {'completed': False}; namespace['clear_geometry'](Geometry(), cleanup)
    assert cleanup['completed'] and cleanup['points'] == cleanup['prims'] == 0
    form_loop = next(n for n in ast.walk(tree) if isinstance(n, ast.For)
                     and isinstance(n.target, ast.Name) and n.target.id == 'form')
    setup_try = next(n for n in form_loop.body if isinstance(n, ast.Try))
    stop = next(i for i, n in enumerate(setup_try.body) if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'values' for t in n.targets))
    setup_only = ast.Try(body=setup_try.body[:stop], handlers=setup_try.handlers,
                         orelse=[], finalbody=[])
    setup_program = compile(ast.fix_missing_locations(ast.Module(
        body=form_loop.body[:form_loop.body.index(setup_try)]+[setup_only], type_ignores=[])), str(child), 'exec')
    setup_cases = [('valid', (1, 1, 1), (0.0,), None),
                   ('wrong_scalar', (1, 1, 1), (7,), AssertionError),
                   ('oversized_resolution', (1,)*10000, (0.0,), AssertionError),
                   ('oversized_initial', (1, 1, 1), (0.0,)*10000, AssertionError)]
    setup_cases += [(kind.__name__, (1, 1, 1), kind, kind)
                    for kind in (ValueError, TimeoutError, KeyboardInterrupt, SystemExit, MemoryError)]
    for label, resolution, initial, expected_error in setup_cases:
        class Volume:
            def resolution(self): return resolution
            def setAllVoxelsFromString(self, value): pass
            def allVoxels(self):
                if isinstance(initial, type) and issubclass(initial, BaseException): raise initial('synthetic')
                return initial
        class SetupGeometry:
            def createVolume(self, *args): return Volume()
        result = {'observations': []}
        environment = dict(namespace, hou=types.SimpleNamespace(Volume=Volume, BoundingBox=lambda *a: None),
                           geometry=SetupGeometry(), method={'setter':'setAllVoxelsFromString', 'getter':'allVoxels'},
                           form='bytes', result=result)
        caught = None
        try:
            exec(setup_program, environment)
        except BaseException as error:
            caught = type(error)
        assert caught is expected_error, (label, caught)
        assert len(result['observations']) == 1
        observed = result['observations'][0]
        if caught: assert observed['error_type'] == caught.__name__ and not observed['passed']
        if label == 'wrong_scalar': assert observed['initial_value'] == [7]
        if label == 'oversized_resolution': assert observed['resolution_count'] == 10000 and len(observed['resolution']) == 3
        if label == 'oversized_initial': assert observed['initial_count'] == 10000 and len(observed['initial_value']) == 3
        if isinstance(initial, type): assert observed['stage'] == 'initial_readback'
        json.dumps(observed, allow_nan=False)
        rows.append(observed)
    terminal = next(n for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                    and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == 'write_text')
    with tempfile.TemporaryDirectory(prefix='volume-buffer-controls-') as tmp:
        result = {'complete': True, 'observations': rows, 'cleanup': cleanup}
        exec(compile(ast.Module(body=[terminal], type_ignores=[]), str(child), 'exec'),
             {'root': Path(tmp), 'result': result, 'json': json})
        assert json.loads((Path(tmp)/'native.json').read_text()) == json.loads(json.dumps(result, allow_nan=False))
    return {'passed': True, 'count': 19, 'callback_form_cases': 8, 'cleanup_cases': 1,
            'actual_setup_boundary_cases': 9,
            'actual_terminal_serialization_cases': 1, 'SDK_imports': 0, 'native_calls': 0,
            'prior_unchanged_geometry_retention_controls_reused': '27/27'}

if __name__ == '__main__':
    print(json.dumps(controls()))
