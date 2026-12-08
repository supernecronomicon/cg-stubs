"""Finite owned RGBA pixel and recorded performance-event readbacks."""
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
              'target_calls_expected': 3, 'target_owners_expected': 2,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0}
    layers = []
    profile = event = None
    event_stop_attempted = False
    monitor_checked = False
    cleanup_errors = []
    primary = None
    before_scene = before_contexts = None
    def expired(signum, frame):
        raise TimeoutError('Image-layer coordinate contract deadline exceeded')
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
        for owner, methods in plan['binding_methods'].items():
            klass = type(hou.perfMon) if owner == 'perfMon' else getattr(hou, owner)
            class_code = next(c for c in reference.co_consts if type(c) is types.CodeType and c.co_name == owner)
            for name, defaults in methods.items():
                actual = vars(klass)[name]
                expected = next(c for c in class_code.co_consts if type(c) is types.CodeType and c.co_name == name)
                targets = ['new_' + owner, owner + '_swiginit'] if name == '__init__' else [owner + '_' + name]
                checks = {'exact_function': type(actual) is types.FunctionType,
                          'globals_are_hou': actual.__globals__ is vars(hou),
                          'extension_binding': actual.__globals__.get('_hou') is _hou,
                          'defaults': actual.__defaults__ == (tuple(defaults) if defaults is not None else None) and actual.__kwdefaults__ is None,
                          'no_closure': actual.__closure__ is None,
                          'source_code': snapshot(actual.__code__) == snapshot(expected)}
                for target in targets:
                    native = getattr(_hou, target)
                    checks[target] = type(native) is types.BuiltinFunctionType and native.__module__ == '_hou' and native.__name__ == target
                result['source_bindings'][owner + '.' + name] = checks
                assert all(checks.values()), (owner, name, checks)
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
        result['setup'] = []
        for name, args in [('setPixelScale', ((1.0, 1.0),)), ('setStorageType', (hou.imageLayerStorageType.Float32,)),
                           ('setChannelCount', (4,)), ('setDataWindow', (0, 0, 2, 1)),
                           ('makeConstant', ((0.0, 0.0, 0.0, 0.0),)), ('expandConstant', ())]:
            entry = {'method': name, 'completed': False}; result['setup'].append(entry)
            returned = getattr(layer, name)(*args)
            entry.update(returned_type=type(returned).__name__, returned_value=safe_value(returned))
            assert returned is None
            entry['completed'] = True
        result['configuration'] = {}
        channels = layer.channelCount(); result['configuration']['channels'] = safe_value(channels)
        assert type(channels) is int and channels == 4
        resolution = layer.bufferResolution()
        result['configuration']['resolution_container'] = type(resolution).__name__
        if type(resolution) is tuple: result['configuration'].update(resolution_count=len(resolution), resolution_prefix=[safe_value(x) for x in resolution[:3]], resolution_truncated=len(resolution)>3)
        assert type(resolution) is tuple and len(resolution) == 2 and all(type(x) is int for x in resolution) and resolution == (2, 1)
        storage = layer.storageType(); result['configuration']['storage_type'] = type(storage).__name__
        assert type(storage) is hou.EnumValue and storage == hou.imageLayerStorageType.Float32
        for x, expected in enumerate([(0.125, 0.25, 0.5, 1.0), (1.25, -2.5, 3.75, 0.5)]):
            row = {'identity': 'hou.ImageLayer.bufferIndexV4', 'pixel': [x, 0], 'expected': expected, 'passed': False, 'stage': 'write'}
            result['observations'].append(row)
            returned = layer.setBufferIndexV4(x, 0, expected)
            row['setter_return'] = safe_value(returned); assert returned is None
            row['stage'] = 'read'
            value = layer.bufferIndexV4(x, 0)
            row.update(container=type(value).__name__)
            if type(value) is tuple: row.update(count=len(value), items=[safe_value(v) for v in value[:5]], element_kinds=[type(v).__name__ for v in value[:5]])
            assert type(value) is tuple and len(value) == 4 and all(type(v) is float for v in value) and value == expected
            row.update(passed=True, stage='completed')
        recording = hou.perfMon.isRecording()
        result['recording_before'] = safe_value(recording)
        assert type(recording) is bool and recording is False
        monitor_checked = True
        options = hou.PerfMonRecordOptions(cook_stats=False, pdg_cook_stats=False, solve_stats=False, draw_stats=False,
                                         gpu_draw_stats=False, viewport_stats=False, script_stats=True, render_stats=False,
                                         thread_stats=False, frame_stats=False, memory_stats=True, errors=False, pane_stats=False)
        assert type(options) is hou.PerfMonRecordOptions
        profile = hou.perfMon.startProfile('owned pixel-event tuple contract', options)
        result['profile_type'] = type(profile).__name__
        assert type(profile) is hou.PerfMonProfile
        result['profile_state'] = {}
        active = profile.isActive(); result['profile_state']['active'] = safe_value(active); assert active is True
        scripts = profile.isRecordingScriptStats(); result['profile_state']['script_stats'] = safe_value(scripts); assert scripts is True
        memory = profile.isRecordingMemoryStats(); result['profile_state']['memory_stats'] = safe_value(memory); assert memory is True
        event = hou.perfMon.startEvent('owned tuple result event', False)
        result['event_type'] = type(event).__name__
        assert type(event) is hou.PerfMonEvent
        running = event.isRunning(); result['event_running_before'] = safe_value(running); assert running is True
        row = {'identity': 'hou.PerfMonEvent.stop', 'phase': 'recorded', 'passed': False, 'stage': 'call'}
        result['observations'].append(row)
        event_stop_attempted = True
        value = event.stop()
        row.update(container=type(value).__name__, stage='observed')
        if type(value) is tuple: row.update(count=len(value), items=[safe_value(v) for v in value[:3]], element_kinds=[type(v).__name__ for v in value[:3]])
        assert type(value) is tuple and len(value) == 2 and all(type(v) is float and math.isfinite(v) for v in value)
        running = event.isRunning(); result['event_running_after'] = safe_value(running); assert running is False
        row.update(passed=True, stage='completed', evidence_limit='One recorded event; no exact elapsed time, positivity, memory-sign or performance claim.')
        result['finite_expected_contract_passed'] = len(result['observations']) == 3 and all(row['passed'] for row in result['observations'])
        assert result['finite_expected_contract_passed']
    except BaseException as error:
        primary = error
        result['fatal_type'] = type(error).__name__
        traceback.print_exc()
    finally:
        if event is not None and not event_stop_attempted:
            entry = {'kind': 'owned_event_cleanup_stop', 'completed': False}; result['cleanup']['attempts'].append(entry)
            try:
                event.stop(); entry['completed'] = True
            except BaseException as error:
                entry['error_type'] = type(error).__name__; cleanup_errors.append(error)
        if profile is not None:
            entry = {'kind': 'owned_profile_cancel', 'completed': False}; result['cleanup']['attempts'].append(entry)
            try:
                value = profile.cancel(); entry['returned'] = safe_value(value); assert value is None
                entry['completed'] = True
            except BaseException as error:
                entry['error_type'] = type(error).__name__; cleanup_errors.append(error)
        if monitor_checked:
            try:
                recording = hou.perfMon.isRecording(); result['recording_after'] = safe_value(recording)
                assert type(recording) is bool and recording is False
            except BaseException as error:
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
        except BaseException as error:
            result['scene_preservation_error_type'] = type(error).__name__; cleanup_errors.append(error)
        try:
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
