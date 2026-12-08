"""Finite default and configured metadata readbacks on two owned layers."""
import array,ast,hashlib,json,math,resource,signal,struct,sys,traceback,types
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def close_layer(layer, entry, safe_value):
    entry['stage'] = 'close'
    value = layer.close()
    entry.update(returned_type=type(value).__name__, returned_value=safe_value(value))
    assert value is None
    entry['stage'] = 'completed'
    entry['completed'] = True

def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__),
              'plan_sha256': digest(plan_path), 'observations': [],
              'source_bindings': {}, 'actual_providers': {},
              'cleanup': {'attempts': [], 'completed': False},
              'target_calls_expected': 8, 'target_owners_expected': 4,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0}
    layers = []
    cleanup_errors = []
    primary = None
    before_scene = before_contexts = None
    def expired(signum, frame):
        raise TimeoutError('Image-layer metadata contract deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        helper = Path(plan['measurement_helper']['path'])
        assert digest(helper) == plan['measurement_helper']['sha256']
        tree = ast.parse(helper.read_text())
        names = {'safe_value'}
        selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        assert len(selected) == 1
        namespace = {'math': math}
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(helper), 'exec'), namespace)
        original_safe_value = namespace['safe_value']
        def safe_value(value):
            if type(value) is str:
                return {'type_name': 'str', 'count': len(value), 'prefix': value[:64], 'truncated': len(value)>64}
            return original_safe_value(value)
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
                          if type(c) is types.CodeType and c.co_name == 'ImageLayer')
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
        for name in plan['binding_methods']:
            actual = vars(hou.ImageLayer)[name]
            expected = next(c for c in class_code.co_consts
                            if type(c) is types.CodeType and c.co_name == name)
            target_names = ['new_ImageLayer', 'ImageLayer_swiginit'] if name == '__init__' else ['ImageLayer_' + name]
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ == ((None,) if name == '__init__' else None)
                          and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': snapshot(actual.__code__) == snapshot(expected)}
            for target_name in target_names:
                native = getattr(_hou, target_name)
                checks[target_name] = type(native) is types.BuiltinFunctionType and native.__module__ == '_hou' and native.__name__ == target_name
            result['source_bindings'][name] = checks
            assert all(checks.values()), (name, checks)
        mapped = {str(Path(line.split()[-1]).resolve()) for line in Path('/proc/self/maps').read_text().splitlines() if len(line.split()) >= 6 and line.split()[-1].startswith('/')}
        library = Path(plan['implementation_library']['path'])
        assert str(library.resolve()) in mapped
        assert digest(library) == plan['implementation_library']['sha256']
        result['actual_providers']['implementation_library'] = {'path': str(library), 'sha256': digest(library)}
        original = hou.ImageLayer()
        layers.append(original)
        layer = original.freeze()
        if layer is not original:
            layers.append(layer)
        assert layer is not original and type(layer) is hou.ImageLayer
        frozen = layer.isFrozen()
        result['is_frozen_type'] = type(frozen).__name__
        result['is_frozen_value'] = safe_value(frozen)
        assert type(frozen) is bool and frozen is True
        for phase, instance in [('default', original), ('configured', layer)]:
            if phase == 'configured':
                result['setup'] = []
                for method, args in plan['configured_setup']:
                    entry = {'method': method, 'arguments': args, 'completed': False}
                    result['setup'].append(entry)
                    returned = getattr(instance, method)(*args)
                    entry.update(returned_type=type(returned).__name__, returned_value=safe_value(returned))
                    assert returned is None
                    entry['completed'] = True
                    if method in ('setPixelScale', 'setDisplayWindow', 'setDataWindow'):
                        observed = {'stage': 'call', 'passed_shape': False}
                        entry['scale_readback'] = observed
                        value = instance.pixelScale()
                        observed['container'] = type(value).__name__
                        if type(value) is tuple:
                            observed.update(count=len(value), truncated=len(value)>4,
                                            items=[safe_value(x) for x in value[:4]],
                                            element_kinds=[type(x).__name__ for x in value[:4]])
                        assert type(value) is tuple and len(value)==2
                        assert all(type(x) is float and math.isfinite(x) for x in value)
                        observed.update(stage='completed', passed_shape=True)
            for name, contract in plan['getters'].items():
                row = {'identity': 'hou.ImageLayer.' + name, 'phase': phase, 'stage': 'call', 'passed': False}
                result['observations'].append(row)
                try:
                    value = getattr(instance, name)()
                    row.update(container=type(value).__name__, stage='observed')
                    if type(value) is tuple:
                        row.update(count=len(value), truncated=len(value)>4,
                                   items=[safe_value(x) for x in value[:4]],
                                   element_kinds=[type(x).__name__ for x in value[:4]])
                    expected = contract['configured_expected'] if phase == 'configured' else None
                    row['expected_configured_value'] = expected
                    assert type(value) is tuple and len(value) == contract['count']
                    assert all(type(x) is float and math.isfinite(x) for x in value)
                    if expected is not None:
                        assert value == tuple(expected)
                    row.update(passed=True, stage='completed')
                except Exception as error:
                    row.update(error_type=type(error).__name__)
        result['finite_expected_contract_passed'] = len(result['observations']) == 8 and all(row['passed'] for row in result['observations'])
        assert result['finite_expected_contract_passed']
    except BaseException as error:
        primary = error
        result['fatal_type'] = type(error).__name__
        traceback.print_exc()
    finally:
        for index, layer in reversed(list(enumerate(layers))):
            entry = {'kind': 'image_layer_close', 'index': index, 'completed': False}
            result['cleanup']['attempts'].append(entry)
            try:
                close_layer(layer, entry, safe_value)
            except BaseException as error:
                entry['error_type'] = type(error).__name__
                cleanup_errors.append(error)
        try:
            result['scene_preserved'] = before_scene is not None and tuple(hou.node('/obj').children()) == before_scene
            result['contexts_preserved'] = before_contexts is not None and tuple(sorted(pdg.GraphContext.names())) == before_contexts
        except BaseException as error:
            result['preservation_error_type'] = type(error).__name__
            cleanup_errors.append(error)
        result['cleanup']['completed'] = not cleanup_errors and len(layers) == 2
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
