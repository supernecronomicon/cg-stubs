"""Run only compiled PDG packaging in fresh owned roots with enforced no-probe guards."""
import ast
import copy
import hashlib
import importlib
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
output = Path(sys.argv[1]).resolve()
planfile = Path(__file__).with_name('pdg-isolated-package-inputs-20261207.json')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
result = {'complete': False, 'phase': 'preflight', 'constructors_probed': 0,
          'constructor_lookup_calls': 0, 'package_runs': [], 'constructor_passes': [],
          'newly_typed': 0, 'existing_signature_improvements': 0,
          'property_annotation_improvements': 0, 'native_usage_delta': 0,
          'public_owner_discoveries': 0, 'exercise_sha256': sha(Path(__file__))}

def timeout(signum, frame):
    raise TimeoutError('Isolated PDG package deadline')

signal.signal(signal.SIGALRM, timeout)
modules_before = set(sys.modules)
try:
    signal.alarm(90)
    assert sha(planfile) == '5bd8efb7c1c1fab026ddc0acfca6f5866b2f4bec876f71566abf0194254e405b'
    plan = json.loads(planfile.read_text())
    result['plan_sha256'] = sha(planfile)
    project = Path(plan['project_houdini']).resolve()
    assert output.is_dir() and output != project and project not in output.parents
    assert sorted(os.sched_getaffinity(0)) == [2, 3]
    for name, expected in plan['project_inputs'].items():
        assert sha(project / name) == expected, name
    for name, expected in {**plan['SDK_inputs'], **plan['tool_inputs']}.items():
        assert sha(Path(name)) == expected, name
    saved = Path(plan['saved_raw']['path'])
    assert sha(saved) == plan['saved_raw']['sha256']
    import hou
    assert hou.applicationVersion() == (22, 0, 508) and not hou.isUIAvailable()
    sys.path[:0] = [str(project), plan['tool_site_packages']]
    import stubgen_houdini_libs as generator
    result['project_providers'] = {}
    for name, module in [('stubgen_houdini_libs.py', generator),
                         ('annotation_overlays.py', generator.annotation_overlays)]:
        actual = Path(module.__file__).resolve()
        result['project_providers'][name] = {'path': str(actual), 'sha256': sha(actual)}
        assert actual == project / name
        assert sha(actual) == plan['project_inputs'][name]
    result['tool_providers'] = {}
    for name, expected in plan['tool_providers'].items():
        module = importlib.import_module(name)
        provider = str(Path(module.__file__).resolve())
        result['tool_providers'][name] = provider
        assert provider == expected, name
    import _pdg
    assert str(Path(_pdg.__file__).resolve()) == plan['pdg_extension']
    assert plan['compiled_scope'] == ['_pdg'] and plan['isolated_fresh_outputs'] == 2
    assert len(plan['candidate_names']) == len(set(plan['candidate_names'])) == 104

    def signature_manifest(text):
        records = {}
        def visit(body, prefix=''):
            for node in body:
                if isinstance(node, ast.ClassDef):
                    visit(node.body, prefix + node.name + '.')
                elif isinstance(node, ast.FunctionDef):
                    node = copy.deepcopy(node)
                    node.body = [ast.Pass()]
                    records.setdefault(prefix + node.name, []).append(ast.dump(node, include_attributes=False))
        visit(ast.parse(text).body)
        return records

    shipped = (project / 'stubs/_pdg-stubs/__init__.pyi').read_text()
    shipped_manifest = signature_manifest(shipped)
    expected_constructors = {name + '.__init__': shipped_manifest[name + '.__init__']
                             for name in plan['candidate_names']}
    actual_type_constructors = generator.type_constructors
    original_probe = generator.constructor_signatures
    original_output = generator.STUBS_DIR

    def forbid_probe(*args, **kwargs):
        result['constructors_probed'] += 1
        raise AssertionError('Constructor probing forbidden in isolated packaging')

    def forbid_constructor_lookup(*args, **kwargs):
        result['constructor_lookup_calls'] += 1
        raise AssertionError('Constructor runtime lookup forbidden in isolated packaging')

    def guarded_type_constructors(text, module):
        observation = {'generic_candidates': [], 'selected_rejection_signatures': 0,
                       'runtime_lookup_calls_before': result['constructor_lookup_calls']}
        result['constructor_passes'].append(observation)
        for qualname, cls in generator.class_bodies(ast.parse(text).body):
            for item in cls.body:
                if not (isinstance(item, ast.FunctionDef) and item.name == '__init__'):
                    continue
                args = item.args
                argnames = (*(p.arg for p in args.posonlyargs + args.args),
                            *(p.arg for p in (args.vararg, args.kwarg)
                              if p and p.annotation is None))
                if argnames in generator.UNTYPED_INIT_ARGS and not args.kwonlyargs:
                    observation['generic_candidates'].append('.'.join(qualname))
        manifest = signature_manifest(text)
        actual = {name: manifest.get(name) for name in expected_constructors}
        observation['selected_rejection_signatures'] = sum(
            actual[name] == expected for name, expected in expected_constructors.items())
        assert not observation['generic_candidates']
        assert actual == expected_constructors
        runtime_lookup = generator.runtime_class
        try:
            generator.runtime_class = forbid_constructor_lookup
            typed = actual_type_constructors(text, module)
        finally:
            generator.runtime_class = runtime_lookup
        assert signature_manifest(typed) == manifest
        return typed

    generator.constructor_signatures = forbid_probe
    generator.type_constructors = guarded_type_constructors
    try:
        for ordinal in (1, 2):
            result['phase'] = 'isolated_package_' + str(ordinal)
            root = output / ('pass' + str(ordinal))
            assert not root.exists()
            root.mkdir()
            assert not root.is_symlink() and root.resolve().parent == output
            raw, staging, destination = (root / name for name in ('raw', 'staging', 'stubs'))
            for directory in (raw, staging, destination):
                directory.mkdir()
                assert not directory.is_symlink() and directory.resolve().parent == root
            (raw / '_pdg.pyi').write_bytes(saved.read_bytes())
            assert sorted(p.name for p in raw.iterdir()) == ['_pdg.pyi']
            assert not list(staging.iterdir()) and not list(destination.iterdir())
            record = {'ordinal': ordinal, 'output': str(destination), 'complete': False}
            result['package_runs'].append(record)
            generator.STUBS_DIR = destination
            assert generator.STUBS_DIR.resolve() != (project / 'stubs').resolve()
            generator.package_stubs(raw, ['_pdg'], staging)
            paths = sorted(p for p in destination.rglob('*') if p.is_file())
            record['files'] = {str(p.relative_to(destination)): sha(p) for p in paths}
            assert set(record['files']) == {'_pdg-stubs/__init__.pyi', '_pdg-stubs/py.typed'}
            generated = (destination / '_pdg-stubs/__init__.pyi').read_text()
            ast.parse(generated)
            manifest = signature_manifest(generated)
            differences = {name: {'shipped': shipped_manifest.get(name), 'generated': manifest.get(name)}
                           for name in set(manifest) | set(shipped_manifest)
                           if manifest.get(name) != shipped_manifest.get(name)}
            record['signature_differences'] = differences
            record['function_declarations'] = sum(map(len, manifest.values()))
            record['constructor_signature_matches'] = sum(
                manifest.get(name) == expected for name, expected in expected_constructors.items())
            record['byte_matches_shipped'] = generated == shipped
            record['complete'] = True
            assert not differences
        assert result['package_runs'][0]['files'] == result['package_runs'][1]['files']
    finally:
        generator.constructor_signatures = original_probe
        generator.type_constructors = actual_type_constructors
        generator.STUBS_DIR = original_output
    assert result['constructors_probed'] == result['constructor_lookup_calls'] == 0
    assert len(result['constructor_passes']) == 2
    for name, expected in plan['project_inputs'].items():
        assert sha(project / name) == expected, name
    for name, expected in {**plan['SDK_inputs'], **plan['tool_inputs']}.items():
        assert sha(Path(name)) == expected, name
    result['project_tool_SDK_inputs_unchanged'] = True
    result['raw_inspection_repeated'] = False
    result['isolated_package_byte_reproducible'] = True
    result['singleton_reexport_scope'] = True
    result['full_hou_pdg_generation_complete'] = False
    result['constructor_safety_cleared'] = False
    result['imported_module_names'] = sorted(set(sys.modules) - modules_before)
    result['complete'] = True
    result['phase'] = 'complete_isolated_package_only'
except BaseException as error:
    result['error_type'] = type(error).__name__
    result['traceback'] = traceback.format_exc()
finally:
    signal.alarm(0)
    result['imported_module_names'] = sorted(set(sys.modules) - modules_before)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    raise SystemExit(1)
