"""Finite detached numeric attribute buffer contracts after reviewed producer metadata."""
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



def raw_float(attribute, observed, phase, safe_value):
    row = {'stage': 'call'}
    observed[phase] = row
    value = attribute.rawDetachedAttrib()
    row['type'] = type(value).__name__
    if type(value) is bytes:
        row.update(count=len(value), prefix_hex=value[:16].hex(), truncated=len(value) > 16,
                   sha256=hashlib.sha256(value).hexdigest())
    assert type(value) is bytes and len(value) == 4
    row['stage'] = 'decode'
    values = struct.unpack('=f', value)
    row['decoded'] = [safe_value(x) for x in values]
    assert all(type(x) is float and math.isfinite(x) for x in values)
    row['stage'] = 'completed'
    return values


def numeric_fixture(attribute, observed, hou, safe_value, writable):
    observed['stage'] = 'receiver'
    observed['receiver_type'] = type(attribute).__name__
    if type(attribute) is not hou.DetachedAttrib:
        raise PrerequisiteUnavailable('Numeric DetachedAttrib receiver unavailable')
    for name, expected in [('length', 1), ('tupleSize', 1), ('channelCount', 1)]:
        observed['stage'] = name
        value = getattr(attribute, name)()
        observed[name + '_type'] = type(value).__name__
        observed[name] = safe_value(value)
        assert type(value) is int and value == expected
    for name in ('onCPU', 'onGPU', 'isFrozen'):
        observed['stage'] = name
        value = getattr(attribute, name)()
        observed[name + '_type'] = type(value).__name__
        observed[name] = safe_value(value)
        assert type(value) is bool
        if name == 'isFrozen' and writable:
            assert value is True
    observed['stage'] = 'numeric_storage'
    storage = attribute.numericDataType()
    observed['numeric_storage_type'] = type(storage).__name__
    observed['numeric_storage_value'] = safe_value(storage)
    assert type(storage) is hou.EnumValue
    observed['stage'] = 'numeric_storage_name'
    storage_name = storage.name()
    observed['numeric_storage_name_type'] = type(storage_name).__name__
    if type(storage_name) is str:
        observed['numeric_storage_name'] = storage_name[:256]
        observed['numeric_storage_name_length'] = len(storage_name)
    else:
        observed['numeric_storage_name_value'] = safe_value(storage_name)
    assert type(storage_name) is str and len(storage_name) <= 256
    observed['stage'] = 'numeric_storage_compare'
    matches = storage == hou.numericData.Float32
    observed['numeric_storage_match_type'] = type(matches).__name__
    observed['numeric_storage_matches'] = safe_value(matches)
    assert type(matches) is bool and matches is True
    observed['stage'] = 'completed'


def close_owned(value, entry, hou, safe_value, clear_geometry):
    entry['type'] = type(value).__name__
    if type(value) in (hou.DetachedAttrib, hou.ImageLayer, hou.NanoVDB):
        entry['stage'] = 'close'
        returned = value.close()
        entry['returned_type'] = type(returned).__name__
        entry['returned_value'] = safe_value(returned)
        assert returned is None
        entry['stage'] = 'completed'
        entry['completed'] = True
    elif type(value) is hou.Geometry:
        clear_geometry(value, entry)
    else:
        entry['stage'] = 'unsupported_owned_type'
        raise TypeError('Cannot close unsupported producer output type')


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__),
              'plan_sha256': digest(plan_path), 'observations': [],
              'source_bindings': {}, 'actual_providers': {},
              'cleanup': {'attempts': [], 'completed': False},
              'target_calls_expected': 4, 'target_owners_expected': 1,
              'target_calls_attempted': 0, 'fixture_execution_attempts': 0,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0,
              'owned_handles': [], 'unowned_none_results': []}
    owned = []
    owned_ids = set()
    views = []
    cleanup_errors = []
    primary = None
    before_scene = before_contexts = None
    def register(value, alias):
        if value is None:
            result['unowned_none_results'].append(alias)
            return value
        if id(value) not in owned_ids:
            owned_ids.add(id(value))
            owned.append(value)
            result['owned_handles'].append({'index': len(owned)-1,
                'type': type(value).__name__, 'first_alias': alias})
        return value
    def expired(signum, frame):
        raise TimeoutError('Detached attribute finite contract deadline exceeded')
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
            owner = row['class']
            name = row['method']
            if owner is None:
                actual = vars(hou)[name]
                expected = next(x for x in reference.co_consts
                                if type(x) is types.CodeType and x.co_name == name)
                target_name = name
            else:
                actual = vars(vars(hou)[owner])[name]
                cls = next(x for x in reference.co_consts
                           if type(x) is types.CodeType and x.co_name == owner)
                expected = next(x for x in cls.co_consts
                                if type(x) is types.CodeType and x.co_name == name)
                target_name = owner + '_' + name
            native = getattr(_hou, target_name)
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ is None and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': snapshot(actual.__code__) == snapshot(expected),
                      'builtin_target': type(native) is types.BuiltinFunctionType
                          and native.__module__ == '_hou' and native.__name__ == target_name}
            result['source_bindings'][(owner + '.' if owner else '') + name] = checks
            assert all(checks.values()), (owner, name, checks)
        assert builtins.memoryview is memoryview and array.array('f').itemsize == 4
        result['numeric_storage'] = {'float_itemsize': 4, 'byteorder': sys.byteorder}
        setup = result['setup'] = {'stage': 'category'}
        category = hou.copNodeTypeCategory()
        setup['category_type'] = type(category).__name__
        if type(category) is not hou.OpNodeTypeCategory:
            raise PrerequisiteUnavailable('Public Cop category unavailable')
        setup['stage'] = 'verb'
        verb = category.nodeVerb('attribute')
        setup['verb_type'] = type(verb).__name__
        if type(verb) is not hou.CopVerb:
            raise PrerequisiteUnavailable('Public attribute verb unavailable')
        minimum = verb.minNumInputs()
        setup['minimum_inputs_type'] = type(minimum).__name__
        setup['minimum_inputs'] = safe_value(minimum)
        assert type(minimum) is int and minimum == 1
        setup['optional_reference_discrepancy_retained'] = True
        setup['stage'] = 'configure'
        configuration = {'signature': 'f1', 'sizemethod': 0, 'size': 1, 'f1': 0.0}
        setup['configuration'] = configuration
        configured = verb.setParms(configuration)
        setup['configure_return_type'] = type(configured).__name__
        setup['configure_return'] = safe_value(configured)
        assert configured is None
        actual_parms = verb.parms()
        setup['actual_parms_type'] = type(actual_parms).__name__
        assert type(actual_parms) is dict
        setup['actual_configuration'] = {name: safe_value(actual_parms.get(name)) for name in configuration}
        assert all(type(actual_parms.get(name)) is type(value) and actual_parms[name] == value
                   for name, value in configuration.items())
        setup['stage'] = 'execute_documented_optional_reference'
        result['fixture_execution_attempts'] += 1
        try:
            outputs = verb.execute({})
        except BaseException as error:
            setup['execute_error_type'] = type(error).__name__
            if isinstance(error, Exception):
                raise PrerequisiteUnavailable('Documented empty-input producer rejected') from error
            raise
        setup['outputs_type'] = type(outputs).__name__
        if type(outputs) is not dict:
            register(outputs, 'unexpected_output_container')
            raise PrerequisiteUnavailable('Producer did not return an output dictionary')
        setup['outputs_count'] = len(outputs)
        setup['output_aliases'] = []
        for index, (key, value) in enumerate(outputs.items()):
            register(value, 'producer_output_' + str(index))
            alias = {'index': index, 'key_type': type(key).__name__,
                     'key': key[:256] if type(key) is str else safe_value(key),
                     'key_length': len(key) if type(key) is str else None,
                     'value_type': type(value).__name__,
                     'owned_index': next((i for i, item in enumerate(owned) if item is value), None)}
            setup['output_aliases'].append(alias)
        assert len(outputs) == 2 and all(type(key) is str for key in outputs)
        assert set(outputs) == {'attrib', '0'}
        source_attribute = outputs['attrib']
        setup['source'] = {}
        numeric_fixture(source_attribute, setup['source'], hou, safe_value, writable=False)
        assert raw_float(source_attribute, setup['source'], 'initial_raw', safe_value) == (0.0,)
        result['producer_prerequisite_passed'] = True
        for form in ('bytes', 'array', 'memoryview', 'text'):
            observed = {'identity': 'hou.DetachedAttrib.setFromRawDetachedAttrib', 'form': form,
                        'expected': (2.5,), 'byte_length': 4, 'passed': False, 'stage': 'freeze'}
            result['observations'].append(observed)
            try:
                attribute = source_attribute.freeze()
                register(attribute, 'frozen_' + form)
                observed['frozen_type'] = type(attribute).__name__
                observed['fixture'] = {}
                numeric_fixture(attribute, observed['fixture'], hou, safe_value, writable=True)
                assert raw_float(attribute, observed, 'initial_raw', safe_value) == (0.0,)
                setter = attribute.setFromRawDetachedAttrib
                assert setter.__func__ is vars(hou.DetachedAttrib)['setFromRawDetachedAttrib']
                observed['stage'] = 'payload'
                values = array.array('f', [2.5])
                raw = values.tobytes()
                assert len(raw) == 4
                if form == 'bytes': value = raw
                elif form == 'array': value = values
                elif form == 'memoryview':
                    value = memoryview(values)
                    views.append(value)
                else: value = raw.decode('utf-8', 'surrogateescape')
                result['target_calls_attempted'] += 1
                measure_case(setter, lambda: raw_float(attribute, observed, 'written_raw', safe_value),
                             value, (2.5,), float, observed)
                assert observed['passed']
                unchanged = raw_float(source_attribute, observed, 'source_after_raw', safe_value)
                observed['original_preserved'] = unchanged == (0.0,)
                assert observed['original_preserved']
            except BaseException as error:
                observed.update(error_type=type(error).__name__, passed=False)
                if not isinstance(error, Exception) or isinstance(error, PrerequisiteUnavailable):
                    raise
        result['finite_expected_contract_passed'] = len(result['observations']) == 4 and all(x['passed'] for x in result['observations'])
        assert result['finite_expected_contract_passed']
        result['complete'] = True
    except BaseException as error:
        primary = error
        result['error_type'] = type(error).__name__
        result['traceback'] = traceback.format_exc()
    finally:
        for index, view in reversed(list(enumerate(views))):
            entry = {'kind': 'memoryview_release', 'index': index, 'completed': False}
            result['cleanup']['attempts'].append(entry)
            try:
                view.release()
                try: view.tobytes()
                except ValueError: entry['released_read_rejected'] = True
                else: raise AssertionError('Released view remained readable')
                entry['completed'] = True
            except BaseException as error:
                entry['error_type'] = type(error).__name__
                cleanup_errors.append(error)
        for index, value in reversed(list(enumerate(owned))):
            entry = {'kind': 'owned_output_or_clone', 'index': index, 'completed': False}
            result['cleanup']['attempts'].append(entry)
            try:
                close_owned(value, entry, hou, safe_value, clear_geometry)
            except BaseException as error:
                entry['error_type'] = type(error).__name__
                cleanup_errors.append(error)
        result['producer_prerequisite_failed_before_target'] = not result.get('producer_prerequisite_passed', False)
        result['owned_handle_count'] = len(owned)
        result['memoryview_count'] = len(views)
        result['cleanup']['completed'] = not cleanup_errors and all(x['completed'] for x in result['cleanup']['attempts'])
        try:
            result['scene_preserved'] = before_scene is not None and tuple(hou.node('/obj').children()) == before_scene
            result['contexts_preserved'] = before_contexts is not None and tuple(sorted(pdg.GraphContext.names())) == before_contexts
        except BaseException as error:
            result['preservation_error_type'] = type(error).__name__
            cleanup_errors.append(error)
        result['cleanup_error_types'] = [type(x).__name__ for x in cleanup_errors]
        result['complete'] = result['complete'] and result['cleanup']['completed'] and result.get('scene_preserved', False) and result.get('contexts_preserved', False)
        signal.alarm(0)
        (root/'native.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    if primary is not None: raise primary
    if cleanup_errors: raise cleanup_errors[0]
    assert result['complete']


if __name__ == '__main__':
    main()
