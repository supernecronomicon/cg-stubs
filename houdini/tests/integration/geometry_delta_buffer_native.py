"""Finite owned one-point geometry-edit buffer contracts through the licensed launcher."""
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

class PrerequisiteUnavailable(RuntimeError):
    pass


def node_path(node, observed, name):
    value = node.path()
    observed[name + '_type'] = type(value).__name__
    if type(value) is str:
        observed[name] = value[:256]
        observed[name + '_length'] = len(value)
    assert type(value) is str and len(value) <= 256
    return value


def positions(geometry, observed, name, safe_value):
    row = {'stage': 'point_positions'}
    observed[name] = row
    value = geometry.pointFloatAttribValues('P')
    row['type'] = type(value).__name__
    if type(value) is tuple:
        row['count'] = len(value)
        row['prefix'] = [safe_value(x) for x in value[:3]]
        row['element_types'] = [type(x).__name__ for x in value[:3]]
        row['truncated'] = len(value) > 3
    assert type(value) is tuple and len(value) == 3
    assert all(type(x) is float and math.isfinite(x) for x in value)
    row['stage'] = 'completed'
    return value


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__),
              'plan_sha256': digest(plan_path), 'observations': [],
              'source_bindings': {}, 'actual_providers': {},
              'cleanup': {'attempts': [], 'completed': False},
              'target_calls_expected': 8, 'target_owners_expected': 1,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0}
    geometry = container = None
    views, cleanup_errors = [], []
    primary = None
    before_scene = before_contexts = None
    def expired(signum, frame):
        raise TimeoutError('Geometry delta buffer contract deadline exceeded')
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
        for row in plan['binding_methods']:
            cls = vars(hou)[row['class']]
            name = row['method']
            class_code = next(c for c in reference.co_consts if type(c) is types.CodeType and c.co_name == row['class'])
            actual = vars(cls)[name]
            expected = next(c for c in class_code.co_consts if type(c) is types.CodeType and c.co_name == name)
            target_name = row['class'] + '_' + name
            native = getattr(_hou, target_name)
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ is None and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': snapshot(actual.__code__) == snapshot(expected),
                      'builtin_target': type(native) is types.BuiltinFunctionType and native.__module__ == '_hou' and native.__name__ == target_name}
            result['source_bindings'][row['class']+'.'+name] = checks
            assert all(checks.values()), (name, checks)
        assert builtins.memoryview is memoryview and array.array('f').itemsize == 4
        result['numeric_storage'] = {'float_itemsize': 4, 'byteorder': sys.byteorder}
        result['setup'] = {'stage': 'create_geometry'}
        geometry = hou.Geometry()
        point = geometry.createPoint()
        point.setPosition((0.0, 0.0, 0.0))
        initial = positions(geometry, result['setup'], 'detached_input', safe_value)
        assert initial == (0.0, 0.0, 0.0)
        result['setup']['stage'] = 'create_container'
        created = hou.node('/obj').createNode('geo', node_name='geometry_delta_buffer_probe', run_init_scripts=False, load_contents=False)
        container = created
        result['setup']['container_type'] = type(created).__name__
        if type(created) is not hou.ObjNode: raise PrerequisiteUnavailable('Owned geometry container unavailable')
        node_path(container, result['setup'], 'container_path')
        result['setup']['stage'] = 'create_stash'
        stash = container.createNode('stash', node_name='source', run_init_scripts=False, load_contents=False)
        result['setup']['stash_type'] = type(stash).__name__
        if type(stash) is not hou.SopNode: raise PrerequisiteUnavailable('Owned stash SOP unavailable')
        result['setup']['stage'] = 'stash_geometry'
        parameter = stash.parm('stash')
        result['setup']['parameter_type'] = type(parameter).__name__
        if type(parameter) is not hou.Parm: raise PrerequisiteUnavailable('Geometry stash data parameter unavailable')
        returned = parameter.set(geometry)
        result['setup']['stash_set_return'] = safe_value(returned)
        assert returned is None
        result['setup']['stage'] = 'read_stash'
        stashed = stash.geometry()
        result['setup']['stashed_geometry_type'] = type(stashed).__name__
        if type(stashed) is not hou.Geometry: raise PrerequisiteUnavailable('Stash output geometry unavailable')
        source_positions = positions(stashed, result['setup'], 'stashed_input', safe_value)
        assert source_positions == initial
        for mode in ('default', 'explicit'):
            for form in ('bytes', 'array', 'memoryview', 'text'):
                observed = {'identity': 'hou.GeometryDelta.setPointPositionsFromString', 'mode': mode,
                            'form': form, 'expected': (1.25, 2.5, 3.75), 'byte_length': 12,
                            'passed': False, 'stage': 'create_edit'}
                result['observations'].append(observed)
                try:
                    edit = container.createNode('edit', node_name='case_'+str(len(result['observations'])), run_init_scripts=False, load_contents=False)
                    observed['edit_type'] = type(edit).__name__
                    if type(edit) is not hou.SopNode: raise PrerequisiteUnavailable('Owned edit SOP unavailable')
                    node_path(edit, observed, 'edit_path')
                    observed['stage'] = 'wire_input'
                    wired = edit.setInput(0, stash)
                    observed['wire_return'] = safe_value(wired)
                    assert wired is None
                    observed['stage'] = 'initial_edit_geometry'
                    current = edit.geometry()
                    observed['initial_geometry_type'] = type(current).__name__
                    if type(current) is not hou.Geometry: raise PrerequisiteUnavailable('Edit output unavailable')
                    assert positions(current, observed, 'initial_output', safe_value) == initial
                    observed['stage'] = 'delta_receiver'
                    delta = edit.geometryDelta()
                    observed['delta_type'] = type(delta).__name__
                    observed['delta_value'] = safe_value(delta)
                    if type(delta) is not hou.GeometryDelta: raise PrerequisiteUnavailable('Public geometry delta unavailable')
                    setter = delta.setPointPositionsFromString
                    assert setter.__func__ is vars(hou.GeometryDelta)['setPointPositionsFromString']
                    observed['stage'] = 'payload_preparation'
                    values = array.array('f', [1.25, 2.5, 3.75])
                    raw = values.tobytes()
                    assert len(raw) == 12
                    if form == 'bytes': value = raw
                    elif form == 'array': value = values
                    elif form == 'memoryview':
                        value = memoryview(values)
                        views.append(value)
                    else: value = raw.decode('utf-8', 'surrogateescape')
                    assert payload_bytes(value) == raw
                    def read_output():
                        observed['output_setup'] = {'stage': 'cook'}
                        cooked = edit.cook(force=True)
                        observed['output_setup']['cook_return'] = safe_value(cooked)
                        assert cooked is None
                        observed['output_setup']['stage'] = 'geometry'
                        output = edit.geometry()
                        observed['output_setup']['geometry_type'] = type(output).__name__
                        assert type(output) is hou.Geometry
                        return positions(output, observed, 'cooked_output', safe_value)
                    measure_case(lambda payload: setter(payload) if mode == 'default' else setter(payload, hou.numericData.Float32),
                                 read_output, value, (1.25, 2.5, 3.75), float, observed)
                    assert observed['passed'], observed
                    observed['stage'] = 'input_preservation'
                    stashed_after = stash.geometry()
                    observed['stashed_after_type'] = type(stashed_after).__name__
                    assert type(stashed_after) is hou.Geometry
                    after_positions = positions(stashed_after, observed, 'stashed_after', safe_value)
                    observed['stashed_input_preserved'] = after_positions == initial
                    assert observed['stashed_input_preserved']
                    observed['detached_input_preserved'] = positions(geometry, observed, 'detached_after', safe_value) == initial
                    assert observed['detached_input_preserved']
                    observed['stage'] = 'completed'
                except PrerequisiteUnavailable as error:
                    observed.update(passed=False, error_type=type(error).__name__)
                    result['prerequisite_unavailable'] = True
                    raise
                except Exception as error:
                    observed.update(passed=False, error_type=type(error).__name__)
                except BaseException as error:
                    observed.update(passed=False, error_type=type(error).__name__)
                    raise
        result['finite_expected_contract_passed'] = (len(result['observations']) == 8 and all(row['passed'] for row in result['observations']))
        assert result['finite_expected_contract_passed']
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
        if container is not None:
            entry = {'kind': 'owned_container_destroy', 'completed': False}
            result['cleanup']['attempts'].append(entry)
            try:
                returned = container.destroy()
                entry['returned_type'] = type(returned).__name__
                entry['returned_value'] = safe_value(returned)
                assert returned is None
                path = result['setup'].get('container_path')
                entry['owned_path_absent'] = type(path) is str and hou.node(path) is None
                assert entry['owned_path_absent']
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
        result['cleanup']['completed'] = not cleanup_errors and geometry is not None and container is not None and len(views) == 2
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
