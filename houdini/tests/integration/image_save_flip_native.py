"""Six owned image writes: endpoint RGBA rows, explicit Int8 readback."""
import ast
import hashlib
import json
from pathlib import Path
import resource
import signal
import struct
import sys
import traceback
import types
import zipfile

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
EXPECTED = bytes((0, 0, 0, 255, 255, 255, 255, 255))
# Precommitted hypothesis for the new opaque black/white oracle; stop on any mismatch.
DEFAULT_READBACK = bytes.fromhex('ffffffff000000ff')
FLOATS = (0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0)
CASES = ('floats_default', 'floats_false', 'floats_true',
         'bytes_default', 'bytes_false', 'bytes_true')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cleanup_files(paths, directory, directory_owned, attempts):
    """Attempt every owned cleanup even after ordinary or fatal failures."""
    errors = []
    for path in reversed(paths):
        row = {'kind': 'file', 'path': str(path), 'complete': False}
        attempts.append(row)
        try:
            row['existed'] = path.exists()
            if row['existed']:
                path.unlink()
            row['absent'] = not path.exists()
            assert row['absent']
            row['complete'] = True
        except BaseException as error:
            row['error_type'] = type(error).__name__
            errors.append(dict(row))
    if directory_owned:
        row = {'kind': 'directory', 'path': str(directory), 'complete': False}
        attempts.append(row)
        try:
            if directory.exists():
                directory.rmdir()
            row['absent'] = not directory.exists()
            assert row['absent']
            row['complete'] = True
        except BaseException as error:
            row['error_type'] = type(error).__name__
            errors.append(dict(row))
    return errors


def observe_resolution(resolution, observed):
    """Retain dimensions before a later pixel-loader failure can hide them."""
    observed.update(resolution_type=type(resolution).__name__, complete=False)
    if type(resolution) is tuple:
        observed['resolution_count'] = len(resolution)
        observed['resolution'] = [v if type(v) is int and abs(v) <= 65536 else
            {'type': type(v).__name__} for v in resolution[:2]]
    assert type(resolution) is tuple and len(resolution) == 2
    assert all(type(v) is int for v in resolution) and resolution == (1, 2)


def observe_pixels(resolution, raw, flipped, observed):
    """Keep bounded actual output before asserting its finite interpretation."""
    observed.update(data_type=type(raw).__name__, complete=False)
    if type(raw) is bytes:
        observed.update(data_bytes=len(raw), data_sha256=hashlib.sha256(raw).hexdigest(),
                        bounded_hex=raw[:64].hex(), truncated=len(raw) > 64)
    observe_resolution(resolution, observed)
    assert type(flipped) is bool
    assert type(raw) is bytes and len(raw) == 8
    expected = DEFAULT_READBACK[4:] + DEFAULT_READBACK[:4] if flipped else DEFAULT_READBACK
    observed['expected_hex'] = expected.hex()
    assert raw == expected
    observed['complete'] = True


def measure_case(writer, resolution_reader, pixel_reader, payload, path, mode, observed):
    observed.update(stage='input_snapshot', complete=False, target_attempted=False)
    assert type(payload) in (tuple, bytes) and mode in ('default', 'false', 'true')
    before = payload
    observed.update(input_type=type(payload).__name__, input_count=len(payload))
    assert not path.exists() and not path.is_symlink()
    observed['stage'] = 'writer'
    observed['target_attempted'] = True
    if mode == 'default':
        returned = writer(payload, 1, 2, str(path))
    else:
        returned = writer(payload, 1, 2, str(path), mode == 'true')
    observed.update(returned_type=type(returned).__name__, returned_none=returned is None,
                    input_preserved=payload == before)
    observed['stage'] = 'file'
    observed.update(file_exists=path.is_file(), file_symlink=path.is_symlink())
    assert path.is_file() and not path.is_symlink()
    observed['file_bytes'] = path.stat().st_size
    assert 0 < observed['file_bytes'] <= 1048576
    observed['file_sha256'] = digest(path)
    observed['stage'] = 'readback'
    readback = observed.setdefault('readback', {})
    resolution = resolution_reader(str(path))
    observe_resolution(resolution, readback)
    raw = pixel_reader(str(path))
    observe_pixels(resolution, raw, mode == 'true', readback)
    assert returned is None and payload == before
    observed.update(stage='completed', complete=True)


def observe_depth(depth, expected, enum_type, observed):
    observed['enum_value'] = isinstance(depth, enum_type)
    assert observed['enum_value'] is True
    equal = depth == expected
    observed['equality_type'] = type(equal).__name__
    if type(equal) is bool:
        observed['extension_value_equal'] = equal
    assert type(equal) is bool and equal is True
    name = depth.name()
    observed['name_type'] = type(name).__name__
    if type(name) is str:
        observed['name'] = name[:64]
        observed['name_length'] = len(name)
    assert type(name) is str and name == 'Int8'
    observed['complete'] = True


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__), 'plan_sha256': digest(plan_path),
              'actual_providers': {}, 'source_bindings': {}, 'observations': [],
              'target_calls_expected': 6, 'target_calls_attempted': 0,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0,
              'cleanup': {'attempts': [], 'complete': False}}
    directory = root / 'images'
    paths = []
    directory_owned = False
    hou = pdg = None
    before_scene = before_contexts = before_libraries = None
    primary = None
    def expired(signum, frame):
        raise TimeoutError('Finite image-write contract deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        for pin in plan['primary_document_members']:
            with zipfile.ZipFile(pin['archive']) as archive:
                assert hashlib.sha256(archive.read(pin['member'])).hexdigest() == pin['sha256']
        import hou
        import _hou
        import pdg
        import _pdg
        import _struct
        for name, module in [('hou', hou), ('_hou', _hou), ('_pdg', _pdg), ('_struct', _struct)]:
            path = Path(module.__file__).resolve()
            actual = {'path': str(path), 'sha256': digest(path)}
            result['actual_providers'][name] = actual
            assert actual == plan['providers'][name], name
        assert hou.applicationVersion() == (22, 0, 508)
        result['runtime_version'] = hou.applicationVersionString()
        before_scene = {path: tuple(hou.node(path).children()) for path in ('/obj', '/img')}
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        before_libraries = tuple(sorted(hou.hda.loadedFiles()))
        source = Path(plan['providers']['hou']['path'])
        source_tree = ast.parse(source.read_text())
        finish = next(n for n in source_tree.body if isinstance(n, ast.FunctionDef) and n.name == '__finishImport')
        rebindings = [n for n in ast.walk(finish) if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'saveImageDataToFile' for t in n.targets)
            and isinstance(n.value, ast.Attribute) and isinstance(n.value.value, ast.Name)
            and n.value.value.id == '_hou' and n.value.attr == 'saveImageDataToFile']
        public = hou.saveImageDataToFile
        checks = {'one_source_rebinding': len(rebindings) == 1,
                  'public_is_extension_export': public is vars(_hou)['saveImageDataToFile'],
                  'builtin_type': type(public) is types.BuiltinFunctionType,
                  'builtin_provider': getattr(public, '__module__', None) == '_hou',
                  'builtin_name': getattr(public, '__name__', None) == 'saveImageDataToFile'}
        result['source_bindings']['saveImageDataToFile'] = checks
        assert all(checks.values())
        reference = compile(source.read_text(), str(source), 'exec', flags=0, dont_inherit=True, optimize=sys.flags.optimize)
        helper = Path(plan['code_helper']['path'])
        helper_tree = ast.parse(helper.read_text())
        scope = {'types': types, 'struct': struct, 'json': json}
        scope['CODE_FIELDS'] = ast.literal_eval(next(n.value for n in helper_tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        functions = [n for n in helper_tree.body if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
        assert len(functions) == 2
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(helper), 'exec'), scope)
        snapshot = scope['code_snapshot']
        for row in plan['binding_methods']:
            owner, name = row['class'], row['method']
            receiver = vars(hou)[owner] if owner else hou
            if row.get('namespace_instance'):
                assert type(receiver).__name__ == owner and type(receiver).__module__ == 'hou'
                receiver = type(receiver)
            actual = vars(receiver)[name]
            expected_parent = reference
            if owner:
                expected_parent = next(c for c in reference.co_consts if type(c) is types.CodeType and c.co_name == owner)
            expected = next(c for c in expected_parent.co_consts if type(c) is types.CodeType and c.co_name == name)
            target_name = (owner + '_' if owner else '') + name
            native = getattr(_hou, target_name)
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ is None and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': snapshot(actual.__code__) == snapshot(expected),
                      'builtin_target': type(native) is types.BuiltinFunctionType and native.__module__ == '_hou' and native.__name__ == target_name}
            result['source_bindings'][(owner + '.' if owner else '') + name] = checks
            assert all(checks.values())
        depth_observation = result.setdefault('loader_depth', {'complete': False})
        observe_depth(hou.imageDepth.Int8, _hou.cvar.imageDepth_Int8, hou.EnumValue, depth_observation)
        assert directory.parent == root and not directory.exists() and not directory.is_symlink()
        directory_owned = True
        directory.mkdir(mode=0o700)
        all_paths = {case: directory / (case + '.pic') for case in CASES}
        assert len(set(all_paths.values())) == 6 and all(not path.exists() for path in all_paths.values())
        for case in CASES:
            path = all_paths[case]
            assert path.parent == directory and path.suffix == '.pic'
            row = {'case': case, 'file': str(path), 'complete': False, 'target_attempted': False}
            result['observations'].append(row)
            paths.append(path)
            payload = FLOATS if case.startswith('floats_') else EXPECTED
            measure_case(public, hou.imageResolution,
                lambda filename: hou.loadImageDataFromFile(filename, hou.imageDepth.Int8),
                payload, path, case.rsplit('_', 1)[1], row)
        assert len(result['observations']) == 6 and all(row['complete'] for row in result['observations'])
        complete_rows = {row['case']: row['readback']['bounded_hex'] for row in result['observations']}
        relationships = {}
        for kind in ('floats', 'bytes'):
            default = bytes.fromhex(complete_rows[kind + '_default'])
            relationships[kind + '_false_matches_default'] = complete_rows[kind + '_false'] == default.hex()
            relationships[kind + '_true_reverses_default'] = complete_rows[kind + '_true'] == (default[4:] + default[:4]).hex()
        relationships['payload_kinds_match_default'] = complete_rows['floats_default'] == complete_rows['bytes_default']
        result['readback_relationships'] = relationships
        assert all(value is True for value in relationships.values())
        result['contract_completed'] = True
    except BaseException as error:
        primary = error
        result['error_type'] = type(error).__name__
        result['traceback'] = traceback.format_exc()
    finally:
        signal.alarm(0)
        result['cleanup']['errors'] = cleanup_files(paths, directory, directory_owned, result['cleanup']['attempts'])
        try:
            result['cleanup']['files_absent'] = all(not path.exists() for path in paths)
            result['cleanup']['directory_absent'] = not directory.exists()
            if before_scene is not None:
                result['cleanup']['scene_preserved'] = all(tuple(hou.node(path).children()) == previous for path, previous in before_scene.items())
            if before_contexts is not None:
                result['cleanup']['contexts_preserved'] = tuple(sorted(pdg.GraphContext.names())) == before_contexts
            if before_libraries is not None:
                result['cleanup']['libraries_preserved'] = tuple(sorted(hou.hda.loadedFiles())) == before_libraries
            result['cleanup']['complete'] = not result['cleanup']['errors'] and all(value is True for key,value in result['cleanup'].items() if key not in ('attempts','errors','complete'))
        except BaseException as error:
            result['cleanup'].update(complete=False, verification_error_type=type(error).__name__)
        result['target_calls_attempted'] = sum(row.get('target_attempted') is True for row in result['observations'])
        result['complete'] = primary is None and result.get('contract_completed') is True and result['cleanup']['complete'] and result['target_calls_attempted'] == 6
        (root / 'native.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
        print(json.dumps({'complete': result['complete'], 'target_calls_attempted': result['target_calls_attempted'], 'error_type': result.get('error_type')}), flush=True)
    if primary is not None:
        raise primary
    assert result['complete']


if __name__ == '__main__':
    main()
