"""Finite owned one-pixel image-layer buffer contracts through the licensed launcher."""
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

def setup_layer(layer, hou, observed, safe_value):
    """Retain each bounded setup result before deciding whether it is usable."""
    observed['stage'] = 'writability'
    frozen = layer.isFrozen()
    observed['is_frozen_type'] = type(frozen).__name__
    observed['is_frozen_value'] = safe_value(frozen)
    assert frozen is True
    for name, args in [('setPixelScale', ((1.0, 1.0),)),
                       ('setStorageType', (hou.imageLayerStorageType.Float32,)),
                       ('setChannelCount', (1,)), ('setDataWindow', (0, 0, 1, 1)),
                       ('makeConstant', ((0.0,),)), ('expandConstant', ())]:
        row = {'name': name, 'stage': 'call'}
        observed['setup'].append(row)
        observed['stage'] = name
        returned = getattr(layer, name)(*args)
        row.update(returned_type=type(returned).__name__, returned_value=safe_value(returned))
        assert returned is None
        row['stage'] = 'completed'
    observed['stage'] = 'storage_type'
    storage = layer.storageType()
    observed['storage_type_name'] = type(storage).__name__
    observed['storage_type_value'] = safe_value(storage)
    observed['storage_type_matches'] = False
    assert type(storage) is hou.EnumValue
    matches = storage == hou.imageLayerStorageType.Float32
    observed['storage_match_type'] = type(matches).__name__
    if type(matches) is bool: observed['storage_type_matches'] = matches
    assert type(matches) is bool and matches is True
    observed['stage'] = 'channel_count'
    channels = layer.channelCount()
    observed['channel_count_type'] = type(channels).__name__
    observed['channel_count'] = safe_value(channels)
    assert type(channels) is int and channels == 1
    observed['stage'] = 'buffer_resolution'
    resolution = layer.bufferResolution()
    observed['resolution_type'] = type(resolution).__name__
    if type(resolution) is tuple:
        observed['resolution_count'] = len(resolution)
        observed['resolution'] = [safe_value(x) for x in resolution[:3]]
        observed['resolution_truncated'] = len(resolution) > 3
    assert type(resolution) is tuple and len(resolution) == 2
    assert all(type(x) is int for x in resolution) and resolution == (1, 1)


def read_float(getter, storage, observed, phase):
    """Keep the actual byte outcome before checking its finite float layout."""
    row = {'stage': 'call'}
    observed[phase + '_raw_readback'] = row
    value = getter(storage, 1)
    row['type'] = type(value).__name__
    if type(value) is bytes:
        row.update(count=len(value), prefix_hex=value[:12].hex(), truncated=len(value) > 12,
                   sha256=hashlib.sha256(value).hexdigest())
    assert type(value) is bytes and len(value) == 4
    row['stage'] = 'decode'
    decoded = array.array('f')
    decoded.frombytes(value)
    assert len(decoded) == 1 and math.isfinite(decoded[0])
    row['stage'] = 'completed'
    return tuple(decoded)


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
              'target_calls_expected': 8, 'target_owners_expected': 1,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0}
    layers = []
    views, cleanup_errors = [], []
    primary = None
    before_scene = before_contexts = None
    def expired(signum, frame):
        raise TimeoutError('Image-layer buffer contract deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        helper = Path(plan['measurement_helper']['path'])
        assert digest(helper) == plan['measurement_helper']['sha256']
        tree = ast.parse(helper.read_text())
        names = {'payload_bytes', 'safe_value', 'measure_case'}
        selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        assert len(selected) == 3 and {n.name for n in selected} == names
        namespace = {'array': array, 'memoryview': memoryview, 'hashlib': hashlib, 'math': math}
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(helper), 'exec'), namespace)
        payload_bytes = namespace['payload_bytes']
        safe_value = namespace['safe_value']
        measure_case = namespace['measure_case']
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
        assert builtins.memoryview is memoryview and array.array('f').itemsize == 4
        result['numeric_storage'] = {'float_itemsize': 4, 'byteorder': sys.byteorder}
        for arity in ('implicit', 'explicit'):
            for form in ('bytes', 'array', 'memoryview', 'text'):
                observed = {'identity': 'hou.ImageLayer.setAllBufferElements', 'arity': arity,
                            'form': form, 'owned_layer_index': len(result['observations']),
                            'expected': (1.25,), 'byte_length': 4, 'passed': False,
                            'stage': 'construct_layer', 'setup': []}
                result['observations'].append(observed)
                try:
                    original = hou.ImageLayer()
                    layers.append(original)
                    observed['constructed_type'] = type(original).__name__
                    observed['stage'] = 'freeze'
                    layer = original.freeze()
                    if layer is not original: layers.append(layer)
                    observed['frozen_type'] = type(layer).__name__
                    assert layer is not original and type(layer) is hou.ImageLayer
                    setup_layer(layer, hou, observed, safe_value)
                    setter = layer.setAllBufferElements
                    getter = layer.allBufferElements
                    assert setter.__func__ is vars(hou.ImageLayer)['setAllBufferElements']
                    assert getter.__func__ is vars(hou.ImageLayer)['allBufferElements']
                    observed['stage'] = 'initial_readback'
                    initial = read_float(getter, hou.imageLayerStorageType.Float32, observed, 'initial')
                    assert initial == (0.0,)
                    observed['stage'] = 'payload_preparation'
                    values = array.array('f', [1.25])
                    raw = values.tobytes()
                    assert len(raw) == 4
                    if form == 'bytes': value = raw
                    elif form == 'array': value = values
                    elif form == 'memoryview':
                        value = memoryview(values)
                        views.append(value)
                    else: value = raw.decode('utf-8', 'surrogateescape')
                    assert payload_bytes(value) == raw
                    measure_case(lambda payload: setter(payload) if arity == 'implicit' else setter(payload, hou.imageLayerStorageType.Float32, 1),
                                 lambda: read_float(getter, hou.imageLayerStorageType.Float32, observed, 'after'),
                                 value, (1.25,), float, observed)
                    assert observed['passed'], observed
                except Exception as error:
                    observed['error_type'] = type(error).__name__
                except BaseException as error:
                    observed['error_type'] = type(error).__name__
                    raise
        result['finite_expected_contract_passed'] = (len(result['observations']) == 8
            and len(layers) == 16 and all(row['passed'] for row in result['observations']))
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
        result['cleanup']['completed'] = not cleanup_errors and len(layers) == 16 and len(views) == 2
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
