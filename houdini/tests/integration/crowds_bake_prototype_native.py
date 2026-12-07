"""Four finite no-agent crowd procedural calls; no deformation claim."""
import ast
import gc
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


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dispatch(public, stage, rule, bake, keyword):
    assert type(bake) is bool and type(keyword) is bool
    values = dict(stage=stage, selection_rule=rule, camera_path='/Camera',
        resolution=(64, 48), lod_threshold=1.0, offscreen_quality=0.1,
        optimize_identical_poses=False, bake_prototype_agents=bake,
        bake_all_agents=False, frame=1.0, prototype_material='',
        instance_material='', default_material='')
    return public(**values) if keyword else public(*values.values())


def retain_string(value, key, limit, observed):
    """Rejected opaque or oversized values never enter the JSON payload."""
    observed[key + '_type'] = type(value).__name__
    if type(value) is str:
        raw = value.encode('utf-8')
        observed.update({key + '_bytes': len(raw),
                         key + '_sha256': hashlib.sha256(raw).hexdigest(),
                         key + '_truncated': len(raw) > limit})
        if len(raw) <= limit:
            observed[key] = value
    assert type(value) is str and len(value.encode('utf-8')) <= limit


def retain_layer(identifier, text, observed):
    """Keep bounded complete contents before any semantic judgment."""
    observed['complete'] = False
    retain_string(identifier, 'identifier', 1024, observed)
    retain_string(text, 'text', 65536, observed)
    observed['complete'] = True


def snapshot(stage, observed):
    observed.update(complete=False, layers=[])
    layers = list(stage.GetUsedLayers())
    assert 1 <= len(layers) <= 4
    for layer in layers:
        row = {'complete': False, 'stage': 'identifier'}
        observed['layers'].append(row)
        try:
            retain_string(layer.identifier, 'identifier', 1024, row)
            row['stage'] = 'export'
            text = layer.ExportToString()
            row['stage'] = 'retain_export'
            retain_layer(row['identifier'], text, row)
            row['complete'] = False
            row['stage'] = 'references'
            anonymous = layer.anonymous
            row['anonymous_type'] = type(anonymous).__name__
            if type(anonymous) is bool:
                row['anonymous'] = anonymous
            for key, values in (('external_references', tuple(layer.GetExternalReferences())),
                                ('sublayers', tuple(layer.subLayerPaths))):
                row[key + '_count'] = len(values)
                row[key] = []
                assert len(values) <= 8
                for value in values:
                    item = {}
                    row[key].append(item)
                    retain_string(value, 'value', 1024, item)
                assert not values
            assert type(anonymous) is bool and anonymous
            row.update(complete=True, stage='completed')
        except BaseException as error:
            row.update(complete=False, error_type=type(error).__name__)
            raise
    observed['layers'].sort(key=lambda row: row['identifier'])
    retain_string(stage.GetRootLayer().identifier, 'root', 1024, observed)
    retain_string(stage.GetSessionLayer().identifier, 'session', 1024, observed)
    retain_string(stage.GetEditTarget().GetLayer().identifier, 'edit_target', 1024, observed)
    retain_string(str(stage.GetEditTarget().GetMapFunction()), 'edit_mapping', 4096, observed)
    observed['complete'] = True


def measure(public, hou, Usd, Sdf, bake, keyword, row):
    """Release all owned anonymous layers even after a partial failure."""
    stage = rule = camera = None
    identifiers = []
    row.update(bake_prototype_agents=bake, keyword=keyword, complete=False,
               target_attempted=False, stage='fixture')
    try:
        stage = Usd.Stage.CreateInMemory()
        assert type(stage) is Usd.Stage
        row['initial_layers'] = []
        layers = list(stage.GetLayerStack())
        assert len(layers) == 2
        for layer in layers:
            item = {}
            row['initial_layers'].append(item)
            retain_string(layer.identifier, 'identifier', 1024, item)
            identifiers.append(item['identifier'])
        layer = layers = None
        assert len(identifiers) == 2 and all(Sdf.Layer.IsAnonymousLayerIdentifier(x) for x in identifiers)
        camera = stage.DefinePrim('/Camera', 'Camera')
        assert camera and camera.GetTypeName() == 'Camera'
        rule = hou.LopSelectionRule('/NoMatchingAgents')
        matches = rule.expandedPaths(lopnode=None, return_ancestors=False,
            fallback_to_new_paths=False, stage=stage,
            use_last_cook_context_options=False, lop_output_index=-1)
        row['selection'] = {'type': type(matches).__name__, 'count': len(matches), 'paths': []}
        assert len(matches) <= 8
        for path in matches:
            item = {}
            row['selection']['paths'].append(item)
            retain_string(str(path), 'path', 1024, item)
        assert type(matches) is list and not matches
        row['stage'] = 'before_snapshot'
        snapshot(stage, row.setdefault('before', {}))
        row['stage'] = 'target'
        row['target_attempted'] = True
        returned = dispatch(public, stage, rule, bake, keyword)
        row.update(return_type=type(returned).__name__, returned_none=returned is None)
        row['stage'] = 'after_snapshot'
        snapshot(stage, row.setdefault('after', {}))
        row['layers_and_edit_target_preserved'] = row['after'] == row['before']
        assert returned is None and row['layers_and_edit_target_preserved']
        row.update(complete=True, stage='completed')
    except BaseException as error:
        row.update(error_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        camera = rule = stage = layer = layers = None
        gc.collect()
        row['cleanup'] = {'owned_anonymous_identifiers': identifiers,
                          'release_attempts': []}
        for identifier in identifiers:
            item = {'identifier': identifier, 'released': False}
            row['cleanup']['release_attempts'].append(item)
            try:
                item['released'] = Sdf.Layer.Find(identifier) is None
            except BaseException as error:
                item['error_type'] = type(error).__name__
        row['cleanup']['complete'] = len(identifiers) == 2 and all(x['released'] for x in row['cleanup']['release_attempts'])
        row['complete'] = row['complete'] and row['cleanup']['complete']


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__),
              'plan_sha256': digest(plan_path), 'actual_providers': {},
              'source_bindings': {}, 'observations': [], 'target_calls_expected': 4,
              'target_calls_attempted': 0, 'newly_typed_delta': 0,
              'public_owner_discoveries': 0, 'cleanup': {'complete': False}}
    hou = pdg = None
    before_scene = before_contexts = before_libraries = None
    primary = None
    def expired(signum, frame):
        raise TimeoutError('Finite no-agent crowd fixture deadline exceeded')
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
        from pxr import Usd, Sdf
        for name, expected in plan['providers'].items():
            module = sys.modules[name]
            path = Path(module.__file__).resolve()
            actual = {'path': str(path), 'sha256': digest(path)}
            result['actual_providers'][name] = actual
            assert actual == expected, name
        assert hou.applicationVersion() == (22, 0, 508)
        before_scene = {path: tuple(hou.node(path).children()) for path in ('/obj', '/img')}
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        before_libraries = tuple(sorted(hou.hda.loadedFiles()))
        source = Path(plan['providers']['hou']['path'])
        source_tree = ast.parse(source.read_text())
        reference = compile(source.read_text(), str(source), 'exec', flags=0,
                            dont_inherit=True, optimize=sys.flags.optimize)
        helper = Path(plan['code_helper']['path'])
        helper_tree = ast.parse(helper.read_text())
        scope = {'types': types, 'struct': struct, 'json': json}
        scope['CODE_FIELDS'] = ast.literal_eval(next(n.value for n in helper_tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        functions = [n for n in helper_tree.body if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
        assert len(functions) == 2
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(helper), 'exec'), scope)
        for row in plan['binding_methods']:
            owner, name = row['class'], row['method']
            receiver = vars(hou)[owner] if owner else hou
            if row.get('namespace_instance'):
                assert type(receiver).__name__ == owner and type(receiver).__module__ == 'hou'
                receiver = type(receiver)
            actual = vars(receiver)[name]
            expected_parent = reference
            syntax_parent = source_tree
            if owner:
                expected_parent = next(c for c in reference.co_consts if type(c) is types.CodeType and c.co_name == owner)
                syntax_parent = next(n for n in source_tree.body if isinstance(n, ast.ClassDef) and n.name == owner)
            expected = next(c for c in expected_parent.co_consts if type(c) is types.CodeType and c.co_name == name)
            syntax = next(n for n in syntax_parent.body if isinstance(n, ast.FunctionDef) and n.name == name)
            defaults = tuple(ast.literal_eval(n) for n in syntax.args.defaults) or None
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ == defaults and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': scope['code_snapshot'](actual.__code__) == scope['code_snapshot'](expected)}
            for target_name in row['extension_targets']:
                target = vars(_hou)[target_name]
                checks[target_name] = type(target) is types.BuiltinFunctionType and target.__module__ == '_hou' and target.__name__ == target_name
            result['source_bindings'][(owner + '.' if owner else '') + name] = checks
            assert all(checks.values())
        public = hou.crowds.applyUsdProcedural
        assert type(public) is types.MethodType and public.__self__ is hou.crowds
        assert public.__func__ is vars(type(hou.crowds))['applyUsdProcedural']
        assert Usd.Stage is vars(sys.modules['pxr.Usd._usd'])['Stage']
        assert Sdf.Layer is vars(sys.modules['pxr.Sdf._sdf'])['Layer']
        for keyword, bake in ((False, False), (False, True), (True, False), (True, True)):
            row = {}
            result['observations'].append(row)
            measure(public, hou, Usd, Sdf, bake, keyword, row)
            assert row['complete'], 'Selected case failed; retain and stop without unchanged retry'
        result['contract_completed'] = True
    except BaseException as error:
        primary = error
        result.update(error_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        try:
            cleanup = result['cleanup']
            cleanup['owned_layers_released'] = all(row.get('cleanup', {}).get('complete') is True for row in result['observations'])
            if before_scene is not None:
                cleanup['scene_preserved'] = all(tuple(hou.node(path).children()) == previous for path, previous in before_scene.items())
            if before_contexts is not None:
                cleanup['contexts_preserved'] = tuple(sorted(pdg.GraphContext.names())) == before_contexts
            if before_libraries is not None:
                cleanup['libraries_preserved'] = tuple(sorted(hou.hda.loadedFiles())) == before_libraries
            cleanup['complete'] = all(value is True for key, value in cleanup.items() if key != 'complete')
        except BaseException as error:
            result['cleanup'].update(complete=False, error_type=type(error).__name__)
        result['target_calls_attempted'] = sum(row.get('target_attempted') is True for row in result['observations'])
        result['complete'] = primary is None and result.get('contract_completed') is True and result['cleanup']['complete'] and result['target_calls_attempted'] == 4
        (root / 'native.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
        print(json.dumps({'complete': result['complete'], 'target_calls_attempted': result['target_calls_attempted'], 'error_type': result.get('error_type')}), flush=True)
    if primary is not None:
        raise primary
    assert result['complete']


if __name__ == '__main__':
    main()
