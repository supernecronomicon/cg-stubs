"""Finite owned scalar-volume buffer contracts through the licensed launcher."""
import array
import ast
import builtins
import hashlib
import json
import math
from pathlib import Path
import resource
import signal
import struct
import sys
import traceback
import types

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__),
              'plan_sha256': digest(plan_path), 'observations': [],
              'source_bindings': {}, 'actual_providers': {},
              'cleanup': {'attempts': [], 'completed': False},
              'target_calls_expected': 8, 'target_owners_expected': 2,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0}
    geometry = None
    views, cleanup_errors = [], []
    primary = None
    before_scene = before_contexts = None
    def expired(signum, frame):
        raise TimeoutError('Volume buffer contract deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        helper = Path(plan['measurement_helper']['path'])
        assert digest(helper) == plan['measurement_helper']['sha256']
        tree = ast.parse(helper.read_text())
        names = {'payload_bytes', 'safe_value', 'measure_case', 'clear_geometry'}
        selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        assert len(selected) == 4 and {n.name for n in selected} == names
        namespace = {'array': array, 'memoryview': memoryview, 'hashlib': hashlib, 'math': math}
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(helper), 'exec'), namespace)
        payload_bytes = namespace['payload_bytes']
        safe_value = namespace['safe_value']
        measure_case = namespace['measure_case']
        clear_geometry = namespace['clear_geometry']
        result['measurement_helper_sha256'] = digest(helper)
        import hou
        import _hou
        import pdg
        import _pdg
        import _struct
        for name, module in [('hou', hou), ('_hou', _hou), ('_pdg', _pdg),
                             ('array', array), ('_struct', _struct)]:
            path = Path(module.__file__).resolve()
            actual = {'path': str(path), 'sha256': digest(path)}
            result['actual_providers'][name] = actual
            assert actual == plan['providers'][name], name
        result['runtime_version'] = hou.applicationVersionString()
        assert hou.applicationVersion() == (22, 0, 508)
        before_scene = tuple(hou.node('/obj').children())
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        source = Path(plan['providers']['hou']['path'])
        reference = compile(source.read_text(), str(source), 'exec',
                            flags=0, dont_inherit=True, optimize=sys.flags.optimize)
        class_code = next(c for c in reference.co_consts
                          if type(c) is types.CodeType and c.co_name == 'Volume')
        code_helper = Path(plan['code_helper']['path'])
        assert digest(code_helper) == plan['code_helper']['sha256']
        helper_tree = ast.parse(code_helper.read_text())
        code_namespace = {'types': types, 'struct': struct, 'json': json}
        code_namespace['CODE_FIELDS'] = ast.literal_eval(next(
            n.value for n in helper_tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        selected = [n for n in helper_tree.body
                    if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
        assert len(selected) == 2
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(code_helper), 'exec'), code_namespace)
        snapshot = code_namespace['code_snapshot']
        for row in plan['methods']:
            for name in (row['setter'], row['getter']):
                actual = vars(hou.Volume)[name]
                expected = next(c for c in class_code.co_consts
                                if type(c) is types.CodeType and c.co_name == name)
                target_name = 'Volume_' + name
                native = getattr(_hou, target_name)
                checks = {'exact_function': type(actual) is types.FunctionType,
                          'globals_are_hou': actual.__globals__ is vars(hou),
                          'extension_binding': actual.__globals__.get('_hou') is _hou,
                          'defaults': actual.__defaults__ is None and actual.__kwdefaults__ is None,
                          'no_closure': actual.__closure__ is None,
                          'source_code': snapshot(actual.__code__) == snapshot(expected),
                          'builtin_target': type(native) is types.BuiltinFunctionType
                              and native.__module__ == '_hou' and native.__name__ == target_name}
                result['source_bindings'][name] = checks
                assert all(checks.values()), (name, checks)
        assert builtins.memoryview is memoryview and array.array('f').itemsize == 4
        result['numeric_storage'] = {'float_itemsize': 4, 'byteorder': sys.byteorder}
        geometry = hou.Geometry()
        for method in plan['methods']:
            for form in ('bytes', 'array', 'memoryview', 'text'):
                observed = {'identity': 'hou.Volume.' + method['setter'], 'form': form,
                            'owned_volume_index': len(result['observations']), 'expected': (1.25,),
                            'expected_resolution': (1, 1, 1), 'byte_length': 4, 'passed': False,
                            'stage': 'create_volume'}
                result['observations'].append(observed)
                try:
                    volume = geometry.createVolume(1, 1, 1, hou.BoundingBox(0, 0, 0, 1, 1, 1))
                    observed['created_volume_type'] = type(volume).__name__
                    observed['stage'] = 'resolution'
                    resolution = volume.resolution()
                    observed['resolution_type'] = type(resolution).__name__
                    if type(resolution) is tuple:
                        observed['resolution_count'] = len(resolution)
                        observed['resolution'] = [safe_value(x) for x in resolution[:3]]
                        observed['resolution_truncated'] = len(resolution) > 3
                    assert type(resolution) is tuple and len(resolution) == 3
                    assert all(type(x) is int for x in resolution) and resolution == (1, 1, 1)
                    observed['stage'] = 'method_binding'
                    setter = getattr(volume, method['setter'])
                    getter = getattr(volume, method['getter'])
                    assert setter.__func__ is vars(hou.Volume)[method['setter']]
                    assert getter.__func__ is vars(hou.Volume)[method['getter']]
                    is_slice = method['setter'] == 'setVoxelSliceFromString'
                    observed['stage'] = 'initial_readback'
                    initial = getter('xy', 0) if is_slice else getter()
                    observed['initial_type'] = type(initial).__name__
                    if type(initial) is tuple:
                        observed['initial_count'] = len(initial)
                        observed['initial_value'] = [safe_value(x) for x in initial[:3]]
                        observed['initial_truncated'] = len(initial) > 3
                    assert type(initial) is tuple and len(initial) == 1 and type(initial[0]) is float
                    assert math.isfinite(initial[0]) and initial != (1.25,)
                    observed['stage'] = 'payload_preparation'
                    values = array.array('f', [1.25])
                    raw = values.tobytes()
                    assert len(raw) == 4
                    if form == 'bytes':
                        value = raw
                    elif form == 'array':
                        value = values
                    elif form == 'memoryview':
                        value = memoryview(values)
                        views.append(value)
                    else:
                        value = raw.decode('utf-8', 'surrogateescape')
                    assert payload_bytes(value) == raw
                    measure_case(lambda payload: setter(payload, 'xy', 0) if is_slice else setter(payload),
                                 lambda: getter('xy', 0) if is_slice else getter(),
                                 value, (1.25,), float, observed)
                    assert observed['passed'], observed
                except BaseException as error:
                    observed['error_type'] = type(error).__name__
                    raise
        assert len(result['observations']) == len(geometry.prims()) == 8
        result['finite_expected_contract_passed'] = True
    except BaseException as error:
        primary = error
        result['fatal_type'] = type(error).__name__
        traceback.print_exc()
    finally:
        for index, view in reversed(list(enumerate(views))):
            entry = {'kind': 'memoryview_release', 'index': index, 'completed': False}
            result['cleanup']['attempts'].append(entry)
            try:
                view.release()
                try:
                    view.tobytes()
                except ValueError:
                    entry['released_read_rejected'] = True
                else:
                    raise AssertionError('Released view remained readable')
                entry['completed'] = True
            except BaseException as error:
                entry['error_type'] = type(error).__name__
                cleanup_errors.append(error)
        if geometry is not None:
            entry = {'kind': 'geometry_clear', 'completed': False}
            result['cleanup']['attempts'].append(entry)
            try:
                clear_geometry(geometry, entry)
            except BaseException as error:
                entry['error_type'] = type(error).__name__
                cleanup_errors.append(error)
        try:
            result['scene_preserved'] = before_scene is not None and tuple(hou.node('/obj').children()) == before_scene
            result['contexts_preserved'] = before_contexts is not None and tuple(sorted(pdg.GraphContext.names())) == before_contexts
        except BaseException as error:
            result['preservation_error_type'] = type(error).__name__
            cleanup_errors.append(error)
        result['cleanup']['completed'] = not cleanup_errors and geometry is not None and len(views) == 2
        result['cleanup_error_types'] = [type(x).__name__ for x in cleanup_errors]
        result['complete'] = (primary is None and result.get('finite_expected_contract_passed', False)
                              and result['cleanup']['completed']
                              and result.get('scene_preserved', False) and result.get('contexts_preserved', False))
        signal.alarm(0)
        (root / 'native.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    if primary is not None:
        raise primary
    if cleanup_errors:
        raise cleanup_errors[0]
    assert result['complete']

if __name__ == '__main__':
    main()
