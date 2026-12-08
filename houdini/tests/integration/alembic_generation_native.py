"""Inspect one pinned compiled module; retain pre-export output without API calls."""
from pathlib import Path
import ast
import copy
import hashlib
import importlib
import importlib.abc
import json
import os
import resource
import signal
import sys
import traceback
import types


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class BoundaryStop(BaseException):
    """Escape ordinary exception recovery in generation owners."""


def declaration_records(text):
    tree = ast.parse(text)
    records = {}
    for node in tree.body:
        item = copy.deepcopy(node)
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            item.body = [ast.Pass()]
        records.setdefault(type(item).__name__, []).append(ast.dump(item, include_attributes=False))
    return records


def main(output, planfile):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    result = dict(complete=False, phase='preflight', exercise_sha256=sha(__file__),
                  plan_sha256=sha(planfile), frontend_runs=0, target_api_call_attempts=[],
                  constructor_probe_attempts=0, constructor_lookup_attempts=0,
                  forbidden_process_attempts=[], forbidden_import_attempts=[],
                  export_passes=0, export_owner_deferrals=0, export_status='deferred_pre_export_only',
                  newly_typed=0, existing_signature_improvements=0, public_owner_discoveries=0,
                  native_usage_delta=0, installed_usage_delta=0,
                  full_hou_pdg_generation_complete=False)
    old_alarm = signal.getsignal(signal.SIGALRM)
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    old_profile, old_path, cwd = sys.getprofile(), sys.path[:], Path.cwd()
    cache_before = os.environ.get('MYPY_CACHE_DIR')
    modules_before = set(sys.modules)
    generator, helpers, slots, originals, finder = None, {}, [], [], None
    signal.signal(signal.SIGALRM, lambda *args: (_ for _ in ()).throw(BoundaryStop('Selected generation deadline')))
    signal.alarm(120)
    try:
        plan = json.loads(planfile.read_text())
        project = Path(plan['project_houdini'])
        assert output.is_dir() and not output.is_symlink() and output.resolve() == output
        assert output != project and project not in output.parents and output not in project.parents
        assert sorted(os.sched_getaffinity(0)) == [2, 3]
        assert old_profile is None
        def verify():
            for path, digest in plan['input_files'].items():
                assert sha(path) == digest, path
            for pin in plan['tool_providers'].values():
                assert sha(pin['path']) == pin['sha256'], pin['path']
        verify()
        def no_process(event, args):
            if event in {'subprocess.Popen', 'os.system', 'os.fork', 'os.forkpty', 'os.posix_spawn', 'os.exec'}:
                result['forbidden_process_attempts'].append(event)
                raise BoundaryStop('Nested process forbidden')
        sys.addaudithook(no_process)
        import hou
        result['uncredited_setup_queries'] = ['hou.applicationVersion', 'hou.isUIAvailable']
        assert hou.applicationVersion() == (22, 0, 508) and not hou.isUIAvailable()
        sys.path[:0] = [str(project), plan['tool_site_packages']]
        import mypy.stubgen
        import mypy.stubgenc
        import mypy.stubdoc
        slots = [(mypy.stubgen, 'InspectionStubGenerator'), (mypy.stubgenc, 'InspectionStubGenerator'),
                 (mypy.stubgen, 'ASTStubGenerator'), (mypy.stubgen, 'ModuleInspect'),
                 (mypy.stubgen, 'SelfTraverser'), (mypy.stubdoc, 'DocStringParser')]
        originals = [getattr(module, name) for module, name in slots]
        import stubgen_houdini_libs as generator
        helpers = {name: getattr(generator, name) for name in ('STUBS_DIR', 'constructor_signatures',
                   'runtime_class', 'add_reexports', 'main', 'import_compiled_modules', 'run_stubgen')}
        def forbid_probe(*args, **kwargs):
            result['constructor_probe_attempts'] += 1
            raise BoundaryStop('Constructor probe forbidden')
        def forbid_lookup(*args, **kwargs):
            result['constructor_lookup_attempts'] += 1
            raise BoundaryStop('Runtime class lookup forbidden')
        def forbid_full(*args, **kwargs):
            raise BoundaryStop('Full generation or all-module import forbidden')
        generator.constructor_signatures, generator.runtime_class = forbid_probe, forbid_lookup
        generator.main = generator.import_compiled_modules = forbid_full
        generator.stub_modules.cache_clear()
        catalog = generator.stub_modules()
        result['implicit_import_catalog'] = list(catalog)
        assert catalog == plan['implicit_import_module_catalog']['names']
        assert hashlib.sha256(json.dumps(catalog, separators=(',', ':')).encode()).hexdigest() == plan['implicit_import_module_catalog']['sha256']
        selected = plan['selected_module']
        assert generator.COMPILED_MODULES == plan['configured_modules']
        class SelectedImportBoundary(importlib.abc.MetaPathFinder):
            def find_spec(self, fullname, path=None, target=None):
                if fullname in set(plan['configured_modules']) - {selected} or fullname.startswith(('PySide6', 'shiboken6')):
                    result['forbidden_import_attempts'].append(fullname)
                    raise BoundaryStop('Unselected compiled/UI import forbidden')
                return None
        finder = SelectedImportBoundary()
        sys.meta_path.insert(0, finder)
        assert selected not in sys.modules, 'Selected import already performed'
        result['phase'] = 'selected_import'
        module = importlib.import_module(selected)
        stored = vars(module)
        result['module_observation'] = {
            'type': type(module).__module__ + '.' + type(module).__qualname__,
            'provider': str(Path(stored.get('__file__', '')).resolve()),
            'member_count': len(stored),
            'classes': sorted(name for name, value in stored.items() if isinstance(value, type)),
            'custom_lookup_names': sorted(set(stored) & {'__getattr__', '__dir__'}),
            'members': {name: {'type': type(value).__module__ + '.' + type(value).__qualname__}
                        for name, value in sorted(stored.items()) if not name.startswith('__')},
        }
        assert type(module) is types.ModuleType and len(stored) <= 128
        assert result['module_observation']['provider'] == plan['extension_path']
        assert sha(plan['extension_path']) == plan['input_files'][plan['extension_path']]
        assert not result['module_observation']['classes'] and not result['module_observation']['custom_lookup_names']
        functions = {name: value for name, value in stored.items() if not name.startswith('_')}
        assert sorted(functions) == plan['expected_function_names']
        assert all(type(value) is types.BuiltinFunctionType for value in functions.values())
        forbidden_ids = {id(value): name for name, value in functions.items()}
        def forbid_target_call(frame, event, arg):
            if event == 'c_call' and id(arg) in forbidden_ids:
                result['target_api_call_attempts'].append(forbidden_ids[id(arg)])
                raise BoundaryStop('Selected target API invocation forbidden')
        sys.setprofile(forbid_target_call)
        def one_frontend(args):
            result['frontend_runs'] += 1
            assert result['frontend_runs'] == 1 and args == expected_args
            return helpers['run_stubgen'](args)
        generator.run_stubgen = one_frontend
        raw = output / 'raw'
        expected_args = ['--inspect-mode', '--include-docstrings', '-o', str(raw), '-m', selected]
        result['phase'] = 'selected_frontend'
        result['frontend_arguments'] = expected_args
        generator.run_stubgen(expected_args)
        paths = sorted(raw.rglob('*.pyi'))
        assert all(not path.is_symlink() for path in raw.rglob('*'))
        assert [str(path.relative_to(raw)) for path in paths] == [selected + '.pyi']
        text = paths[0].read_text()
        result['raw_sha256'] = sha(paths[0])
        assert len(text.encode()) <= 8 * 1024 * 1024
        tree = ast.parse(text)
        result['raw_classes'] = [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
        result['raw_functions'] = sorted(node.name for node in tree.body if isinstance(node, ast.FunctionDef))
        assert not result['raw_classes'] and result['raw_functions'] == plan['expected_function_names']
        generator.run_stubgen = forbid_full
        def defer_exports(staging):
            result['export_owner_deferrals'] += 1
            assert staging == output / 'staging'
        generator.add_reexports = defer_exports
        generator.STUBS_DIR = output / 'pre-export-stubs'
        generator.STUBS_DIR.mkdir()
        staging = output / 'staging'
        staging.mkdir()
        result['phase'] = 'current_pre_export_transforms'
        generator.package_stubs(raw, [selected], staging)
        result['pre_export_files'] = {str(path.relative_to(generator.STUBS_DIR)): sha(path)
            for path in sorted(generator.STUBS_DIR.rglob('*')) if path.is_file()}
        assert set(result['pre_export_files']) == {selected + '-stubs/__init__.pyi', selected + '-stubs/py.typed'}
        generated = generator.STUBS_DIR / (selected + '-stubs') / '__init__.pyi'
        actual = declaration_records(generated.read_text())
        shipped = declaration_records(Path(plan['shipped_stub']).read_text())
        result['pre_export_comparison'] = {'byte_equal': sha(generated) == sha(plan['shipped_stub']),
            'declarations_equal': actual == shipped,
            'changed_statement_categories': sorted(key for key in set(actual) | set(shipped) if actual.get(key) != shipped.get(key))}
        (output / 'declaration-comparison.json').write_text(json.dumps({'generated': actual, 'shipped': shipped}, indent=2)+'\n')
        assert result['frontend_runs'] == result['export_owner_deferrals'] == 1 and result['export_passes'] == 0
        assert result['constructor_probe_attempts'] == result['constructor_lookup_attempts'] == 0
        assert not result['target_api_call_attempts'] and not result['forbidden_process_attempts'] and not result['forbidden_import_attempts']
        assert sha(paths[0]) == result['raw_sha256']
        result['actual_providers'] = {}
        errors = []
        expected_sdk = plan['SDK_providers']
        for name, value in list(sys.modules.items()):
            tool = name.startswith(('mypy', 'stubgenlib')) or name in {'stubgen_houdini_libs', 'annotation_overlays', 'libcst'}
            if tool or name in expected_sdk:
                path = vars(value).get('__file__')
                row = {'path': str(Path(path).resolve()) if path else None, 'sha256': sha(path) if path and Path(path).is_file() else None}
                result['actual_providers'][name] = row
                expected = plan['tool_providers'].get(name) if tool else expected_sdk[name]
                if row != expected:
                    errors.append(name)
        result['provider_errors'] = errors
        assert not errors, errors
        generator.stub_modules.cache_clear()
        result['implicit_import_catalog_at_exit'] = generator.stub_modules()
        assert result['implicit_import_catalog_at_exit'] == catalog
        verify()
        result.update(complete=True, phase='selected_pre_export_generation_captured', inputs_unchanged=True)
    except BaseException as error:
        result.update(error_type=type(error).__name__, error=str(error), traceback=traceback.format_exc())
    finally:
        sys.setprofile(old_profile)
        if finder is not None and finder in sys.meta_path:
            sys.meta_path.remove(finder)
        if generator is not None:
            for name, value in helpers.items():
                setattr(generator, name, value)
        result['helpers_restored'] = bool(helpers) and all(getattr(generator, name) is value for name, value in helpers.items())
        for (module, name), value in zip(slots, originals):
            setattr(module, name, value)
        result['tool_globals_restored'] = bool(slots) and all(getattr(module, name) is value for (module, name), value in zip(slots, originals))
        sys.path[:] = old_path
        os.chdir(cwd)
        if cache_before is None:
            os.environ.pop('MYPY_CACHE_DIR', None)
        else:
            os.environ['MYPY_CACHE_DIR'] = cache_before
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_alarm)
        result['alarm_cancelled'] = signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
        result['imported_module_names'] = sorted(set(sys.modules) - modules_before)
        result['exercise_unchanged'] = sha(__file__) == result['exercise_sha256']
        result['plan_unchanged'] = sha(planfile) == result['plan_sha256']
        (output / 'native.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


if __name__ == '__main__':
    report = main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    raise SystemExit(0 if report['complete'] else 1)
