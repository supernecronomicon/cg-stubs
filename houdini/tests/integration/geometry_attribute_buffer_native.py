"""Finite owned geometry buffer input contracts; run through licensed launcher."""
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


def payload_bytes(value):
    if type(value) is str:
        return value.encode('utf-8', 'surrogateescape')
    if type(value) is bytes:
        return value
    if type(value) in (array.array, memoryview):
        return value.tobytes()
    raise TypeError('Unexpected reviewed payload type')


def safe_value(value):
    if type(value) in (bool, int, str, type(None)):
        return value
    if type(value) is float and math.isfinite(value):
        return value
    return {'type_module': type(value).__module__, 'type_name': type(value).__name__}


def measure_case(setter, getter, value, expected, scalar_type, observed):
    """Retain actual outcomes before judging the selected finite contract."""
    observed.update(input_type=type(value).__name__, passed=False)
    try:
        observed['stage'] = 'pre_input_snapshot'
        before = payload_bytes(value)
        observed['input_bytes_sha256'] = hashlib.sha256(before).hexdigest()
        observed['stage'] = 'setter'
        returned = setter(value)
        observed['returned_type'] = type(returned).__name__
        observed['returned_value'] = safe_value(returned)
        observed['stage'] = 'getter'
        readback = getter()
        observed['readback_type'] = type(readback).__name__
        if type(readback) is tuple:
            observed['readback_count'] = len(readback)
            observed['readback'] = [safe_value(x) for x in readback[:3]]
            observed['readback_element_types'] = [type(x).__name__ for x in readback[:3]]
            observed['readback_truncated'] = len(readback) > 3
        observed['stage'] = 'post_input_snapshot'
        after = payload_bytes(value)
        observed['input_preserved'] = before == after
        observed['passed'] = (returned is None and type(readback) is tuple
            and len(readback) == len(expected) <= 3
            and all(type(x) is scalar_type for x in readback)
            and readback == expected and before == after)
        observed['stage'] = 'completed'
    except BaseException as error:
        observed['error_type'] = type(error).__name__
        raise
    return observed


def clear_geometry(geometry, entry):
    entry['stage'] = 'clear'
    returned = geometry.clear()
    entry['returned_type'] = type(returned).__name__
    entry['returned_value'] = safe_value(returned)
    entry['stage'] = 'points'
    entry['points'] = len(geometry.points())
    entry['stage'] = 'prims'
    entry['prims'] = len(geometry.prims())
    entry['attributes'] = []
    for name in ('pointAttribs', 'primAttribs', 'vertexAttribs'):
        entry['stage'] = name
        attributes = getattr(geometry, name)()
        entry['attributes'].append(len(attributes))
        assert not any(a.name().endswith(('_bytes', '_array', '_memoryview', '_text')) for a in attributes)
    assert returned is None and entry['points'] == entry['prims'] == 0
    entry['stage'] = 'completed'
    entry['completed'] = True


def main():
    root = Path(sys.argv[1])
    plan_path = Path(sys.argv[2])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__),
              'plan_sha256': digest(plan_path), 'observations': [],
              'source_bindings': {}, 'actual_providers': {},
              'cleanup': {'attempts': [], 'completed': False},
              'target_calls_expected': 24, 'target_owners_expected': 6,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0}
    geometry = None
    views = []
    primary = None
    cleanup_errors = []
    before_scene = before_contexts = None

    def expired(signum, frame):
        raise TimeoutError('Geometry buffer contract deadline exceeded')

    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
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
                          if type(c) is types.CodeType and c.co_name == 'Geometry')
        helper = Path(plan['code_helper']['path'])
        assert digest(helper) == plan['code_helper']['sha256']
        helper_tree = ast.parse(helper.read_text())
        namespace = {'types': types, 'struct': struct, 'json': json}
        namespace['CODE_FIELDS'] = ast.literal_eval(next(
            n.value for n in helper_tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        selected = [n for n in helper_tree.body
                    if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
        assert len(selected) == 2
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(helper), 'exec'), namespace)
        snapshot = namespace['code_snapshot']
        for row in plan['methods']:
            for name in (row['setter'], row['getter']):
                actual = vars(hou.Geometry)[name]
                expected = next(c for c in class_code.co_consts
                                if type(c) is types.CodeType and c.co_name == name)
                target_name = 'Geometry_' + name
                native = getattr(_hou, target_name)
                checks = {
                    'exact_function': type(actual) is types.FunctionType,
                    'globals_are_hou': actual.__globals__ is vars(hou),
                    'extension_binding': actual.__globals__.get('_hou') is _hou,
                    'defaults': actual.__defaults__ is None and actual.__kwdefaults__ is None,
                    'no_closure': actual.__closure__ is None,
                    'source_code': snapshot(actual.__code__) == snapshot(expected),
                    'builtin_target': type(native) is types.BuiltinFunctionType
                        and native.__module__ == '_hou' and native.__name__ == target_name,
                }
                result['source_bindings'][name] = checks
                assert all(checks.values()), (name, checks)
        assert builtins.memoryview is memoryview
        assert array.array('f').itemsize == array.array('i').itemsize == 4
        result['numeric_storage'] = {'float_itemsize': 4, 'int_itemsize': 4,
                                     'byteorder': sys.byteorder}
        geometry = hou.Geometry()
        points = geometry.createPoints([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
        polygon = geometry.createPolygon()
        for point in points:
            polygon.addVertex(point)
        assert len(geometry.points()) == 3 and len(geometry.prims()) == 1
        assert len(polygon.vertices()) == 3
        result['initial_topology'] = {'points': 3, 'prims': 1, 'vertices': 3}
        for method in plan['methods']:
            scalar = float if method['kind'] == 'Float' else int
            golden = tuple([1.25, 2.5, 3.75][:method['count']]) if scalar is float else tuple([2, 4, 6][:method['count']])
            zero = 0.0 if scalar is float else 0
            enum = hou.numericData.Float32 if scalar is float else hou.numericData.Int32
            owner = getattr(hou.attribType, method['owner'])
            setter = getattr(geometry, method['setter'])
            getter = getattr(geometry, method['getter'])
            for form in ('bytes', 'array', 'memoryview', 'text'):
                name = method['owner'].lower() + '_' + method['kind'].lower() + '_' + form
                geometry.addAttrib(owner, name, zero)
                initial = getter(name)
                assert type(initial) is tuple and initial == (zero,) * method['count']
                assert all(type(x) is scalar for x in initial)
                values = array.array('f' if scalar is float else 'i', golden)
                raw = values.tobytes()
                assert len(raw) == 4 * method['count']
                if form == 'bytes':
                    value = raw
                elif form == 'array':
                    value = values
                elif form == 'memoryview':
                    value = memoryview(values)
                    views.append(value)
                else:
                    value = raw.decode('utf-8', 'surrogateescape')
                    assert value.encode('utf-8', 'surrogateescape') == raw
                assert payload_bytes(value) == raw
                observed = {'identity': 'hou.Geometry.' + method['setter'],
                            'form': form, 'attribute': name, 'expected': golden,
                            'initial_value': initial, 'byte_length': len(raw)}
                result['observations'].append(observed)
                measure_case(
                    lambda payload: setter(name, payload, enum),
                    lambda: getter(name), value, golden, scalar, observed)
                assert observed['passed'], observed
        assert len(result['observations']) == 24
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
        result['cleanup']['completed'] = not cleanup_errors and geometry is not None and len(views) == 6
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
