"""Join one selected fresh PDG frontend to actual finite packaging, without probes."""
from pathlib import Path
import ast
import builtins
import importlib.abc
import importlib.machinery
import importlib.util
import types
import copy
import hashlib
import importlib
import json
import os
import resource
import shutil
import signal
import sys
import traceback

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def manifest(root):
    paths = sorted(root.rglob('*'))
    assert all(not p.is_symlink() for p in paths)
    return {str(p.relative_to(root)): sha(p) for p in paths if p.is_file()}



class CooperativeDeadline(BaseException):
    """Escape source merge owners that intentionally catch ordinary Exceptions."""


def staged_manifest(root, source_cohort, links):
    """Allow only pinned read-only input links; raw and output manifests stay strict."""
    records = {}
    for path in sorted(root.rglob('*')):
        rel = str(path.relative_to(root))
        if path.is_symlink():
            target = path.resolve()
            pin = source_cohort.get(rel)
            row = {'relative_path': rel, 'target': str(target),
                   'sha256': sha(path) if path.is_file() else None, 'accepted': False}
            links.append(row)
            assert path.is_file() and pin is not None, 'Unselected or directory staged link'
            assert target == Path(pin['path']).resolve(), 'Staged link target differs from pin'
            assert row['sha256'] == pin['sha256'], 'Staged link bytes differ from pin'
            row['accepted'] = True
        if path.is_file():
            records[rel] = sha(path)
    return records


def signatures(text):
    records = {}
    def visit(body, prefix=''):
        for node in body:
            if isinstance(node, ast.ClassDef):
                visit(node.body, prefix + node.name + '.')
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                node = copy.deepcopy(node)
                node.body = [ast.Pass()]
                records.setdefault(prefix + node.name, []).append(ast.dump(node, include_attributes=False))
    visit(ast.parse(text).body)
    return records


def generic_candidates(generator, text):
    found = []
    for name, cls in generator.class_bodies(ast.parse(text).body):
        for item in cls.body:
            if not isinstance(item, ast.FunctionDef) or item.name != '__init__':
                continue
            args = item.args
            names = (*(p.arg for p in args.posonlyargs + args.args),
                     *(p.arg for p in (args.vararg, args.kwarg) if p and p.annotation is None))
            if names in generator.UNTYPED_INIT_ARGS and not args.kwonlyargs:
                found.append('.'.join(name))
    return found



def run_source_frontend(plan, output, generator, result):
    """Reuse source-only owner guards while SDK modules from compiled inspection exist."""
    phase = {'complete': False, 'phase': 'guards', 'vendor_execution_attempts': [],
             'vendor_import_attempts': [], 'runtime_inspection_attempts': [],
             'staging_results': [], 'frontend_arguments': [], 'restoration': {}}
    result['fresh_source_phase'] = phase
    libs = Path(plan['inputs']['SDK_hou_source']['path']).parent
    sdk = Path(plan['SDK_root'])
    vendor_roots = [Path(value) for value in plan['SDK_vendor_roots']]
    stdlib_root = Path(plan['SDK_stdlib_root'])
    stage = output / 'fresh-staging'
    raw = output / 'fresh-source-raw'
    stage.mkdir()
    profile_before = sys.getprofile()
    importer = builtins.__import__
    module_importer = importlib.import_module
    overlays = generator.annotation_overlays
    changed = [(overlays, 'CACHE_DIR', overlays.CACHE_DIR), (overlays, 'stage_tree', overlays.stage_tree),
               (generator, 'runtime_class', generator.runtime_class),
               (generator.InProcessModuleInspect, 'get_package_properties', generator.InProcessModuleInspect.get_package_properties),
               (generator.mypy.stubgen, 'find_module_paths_using_imports', generator.mypy.stubgen.find_module_paths_using_imports),
               (generator.mypy.stubgen, 'generate_stub_for_c_module', generator.mypy.stubgen.generate_stub_for_c_module)]
    cwd = Path.cwd()
    guardpin = plan['inputs']['source_guard_exercise']
    assert sha(guardpin['path']) == guardpin['sha256']
    spec = importlib.util.spec_from_file_location('retained_hou_call_guard', guardpin['path'])
    guard_owner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard_owner)
    assert str(Path(guard_owner.__file__).resolve()) == guardpin['path'] and sha(guard_owner.__file__) == guardpin['sha256']
    known = [value for name in plan['SDK_provider_names'] if name in sys.modules
             for value in vars(sys.modules[name]).values() if type(value) is types.BuiltinFunctionType]
    guard = guard_owner.SDKCallGuard([*(str(p) + os.sep for p in vendor_roots), str(stage) + os.sep], known)
    phase['known_SDK_builtin_identities'] = len({id(v) for v in known})
    guard.phase = 'source_stage_and_no_import_frontend'
    def stdlib_providers(label):
        rows = {}
        errors = []
        for name, module in list(sys.modules.items()):
            if not isinstance(module, types.ModuleType):
                continue
            path = vars(module).get('__file__')
            if not isinstance(path, str) or path.startswith('<'):
                continue
            try:
                physical = Path(path).resolve()
                if not physical.is_relative_to(stdlib_root) or any(physical.is_relative_to(root) for root in vendor_roots):
                    continue
                row = {'path': str(physical), 'sha256': sha(physical),
                       'origin': getattr(vars(module).get('__spec__'), 'origin', None)}
                rows[name] = row
                if plan['SDK_stdlib_file_allowance'].get(str(physical)) != row['sha256']:
                    errors.append(name)
            except (OSError, TypeError, ValueError) as error:
                rows[name] = {'observation_error_type': type(error).__name__}
                errors.append(name)
        phase.setdefault('stdlib_provider_stages', []).append({'stage': label, 'providers': rows, 'errors': errors})
        return errors
    assert not stdlib_providers('before_source_guards')
    active = True
    denied = {'hou', '_hou', '_houshfs', 'pdg', '_pdg', '_pdgd', '_pdgutils', '_houqt', 'PySide6', 'PySide2', 'shiboken6', 'tractor', 'hqueue', 'ropwrapper'}
    class DenyVendor(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            found = importlib.machinery.PathFinder.find_spec(fullname, path)
            origin = found.origin if found is not None else None
            if fullname.split('.')[0] in denied or (origin and any(origin.startswith(str(root) + os.sep) for root in vendor_roots)):
                phase['vendor_import_attempts'].append(fullname)
                raise RuntimeError('SDK/vendor import forbidden in source phase')
            return None
    finder = DenyVendor()
    def deny_loaded(name):
        module = sys.modules.get(name)
        origin = vars(module).get('__file__') if isinstance(module, types.ModuleType) else None
        physical_origin = os.path.realpath(origin) if origin and not origin.startswith('<') else None
        is_SDK_origin = bool(physical_origin and any(physical_origin == str(root) or physical_origin.startswith(str(root) + os.sep) for root in vendor_roots))
        if name.split('.')[0] in denied or is_SDK_origin:
            phase['vendor_import_attempts'].append(name)
            raise RuntimeError('Loaded SDK/vendor import forbidden in source phase')
    def no_vendor_import(name, globals=None, locals=None, fromlist=(), level=0):
        resolved = importlib.util.resolve_name('.' * level + name, (globals or {}).get('__package__')) if level else name
        deny_loaded(resolved)
        return importer(name, globals, locals, fromlist, level)
    def no_vendor_module_import(name, package=None):
        resolved = importlib.util.resolve_name(name, package) if name.startswith('.') else name
        deny_loaded(resolved)
        return module_importer(name, package)
    def audit(event, args):
        if active and event == 'exec':
            filename = args[0].co_filename
            synthetic = filename.startswith('<') and filename.endswith('>')
            resolved = None if synthetic else Path(filename).resolve()
            if resolved is not None and (any(resolved.is_relative_to(root) for root in vendor_roots) or resolved.is_relative_to(stage)):
                phase['vendor_execution_attempts'].append({'filename': filename, 'resolved': str(resolved)})
                raise RuntimeError('SDK/staged source body execution forbidden')
    def forbidden(*args, **kwargs):
        phase['runtime_inspection_attempts'].append('forbidden')
        raise RuntimeError('Runtime inspection forbidden in source phase')
    try:
        sys.addaudithook(audit)
        sys.meta_path.insert(0, finder)
        builtins.__import__ = no_vendor_import
        importlib.import_module = no_vendor_module_import
        sys.setprofile(guard)
        for module, name, original in changed[2:]:
            setattr(module, name, forbidden)
        # Loaded modules bypass meta_path; exercise the explicit loaded-import boundary.
        try:
            __import__('hou')
        except RuntimeError:
            phase['loaded_import_guard_control'] = True
        else:
            raise AssertionError('Loaded vendor import guard failed')
        try:
            exec(compile('raise AssertionError("body executed")', str(stage / 'execution_control.py'), 'exec'), {})
        except RuntimeError:
            phase['execution_guard_control'] = True
        else:
            raise AssertionError('Source execution guard failed')
        assert len(phase['vendor_execution_attempts']) == len(phase['vendor_import_attempts']) == 1
        trap = output / 'source-trap'
        trap.mkdir()
        fixture = trap / 'source_trap.py'
        fixture.write_text('raise RuntimeError("module body executed")\nclass Trap:\n    raise RuntimeError("class body executed")\n    def value(self) -> int: return 1\n')
        os.chdir(trap)
        generator.run_stubgen(['--no-import', '--include-docstrings', '-o', str(output / 'trap-raw'), str(fixture)])
        assert (output / 'trap-raw/source_trap.pyi').is_file()
        phase['source_body_trap_passed'] = True
        os.chdir(cwd)
        overlays.CACHE_DIR = output / 'cache/source-overlays'
        original_stage = changed[1][2]
        def bounded_stage(libs_arg, staging_arg, skip, **kwargs):
            assert Path(libs_arg) == libs and Path(staging_arg) == stage
            sources = overlays.source_files(libs)
            extra_skip = {Path(rel).parts[0].removesuffix('.py') for rel, path in sources if Path(rel).parts[0] != 'pdg'}
            staged = original_stage(libs_arg, staging_arg, skip=set(skip) | extra_skip, **kwargs)
            phase['staging_results'].append({'files': list(staged.files), 'errors': staged.errors, 'unmatched': staged.unmatched})
            assert not staged.errors and not staged.unmatched
            return staged
        overlays.stage_tree = bounded_stage
        phase['phase'] = 'fresh_staging'
        files = generator.stage_sources(libs, stage)
        assert set(files) == set(plan['source_cohort']) and len(files) == 59
        phase['staged_links'] = []
        phase['staged_manifest'] = staged_manifest(stage, plan['source_cohort'], phase['staged_links'])
        assert len(phase['staged_manifest']) == 59
        phase['phase'] = 'fresh_no_import_frontend'
        args = ['--no-import', '--include-docstrings', '-o', str(raw), *files]
        phase['frontend_arguments'] = args
        result['fresh_source_frontend_runs'] += 1
        os.chdir(stage)
        generator.run_stubgen(args)
        phase['raw_manifest'] = manifest(raw)
        assert set(phase['raw_manifest']) == {str(Path(f).with_suffix('.pyi')) for f in files}
        assert len(phase['vendor_execution_attempts']) == len(phase['vendor_import_attempts']) == 1
        assert not phase['runtime_inspection_attempts'] and not guard.violations
        assert sys.getprofile() is guard
        phase.update(complete=True, phase='complete_source_frontend')
        return ({rel: {'path': str(raw / rel), 'sha256': h} for rel, h in phase['raw_manifest'].items()},
                {rel: {'path': str(stage / rel), 'sha256': h} for rel, h in phase['staged_manifest'].items()})
    except BaseException as error:
        phase.update(error_type=type(error).__name__, error=str(error))
        raise
    finally:
        sys.setprofile(profile_before)
        builtins.__import__ = importer
        importlib.import_module = module_importer
        if finder in sys.meta_path:
            sys.meta_path.remove(finder)
        active = False
        for module, name, original in changed:
            setattr(module, name, original)
        os.chdir(cwd)
        phase['restoration'] = {'profile': sys.getprofile() is profile_before,
                                'importer': builtins.__import__ is importer,
                                'module_importer': importlib.import_module is module_importer,
                                'finder': finder not in sys.meta_path, 'cwd': Path.cwd() == cwd,
                                'helpers': all(getattr(m, n) is v for m, n, v in changed)}
        phase['call_guard_violations'] = list(guard.violations)
        phase['stdlib_provider_errors_at_exit'] = stdlib_providers('after_restoration')
        phase['staged_links_at_exit'] = []
        try:
            phase['actual_staged_files_at_exit'] = staged_manifest(stage, plan['source_cohort'], phase['staged_links_at_exit'])
        except BaseException as snapshot_error:
            phase['staged_snapshot_error'] = {'type': type(snapshot_error).__name__, 'error': str(snapshot_error)}
        phase['actual_raw_files_at_exit'] = manifest(raw) if raw.exists() else {}


def main(output, planfile):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    result = {'complete': False, 'phase': 'preflight', 'exercise_sha256': sha(__file__),
              'plan_sha256': sha(planfile), 'frontend_queries': [], 'frontend_runs': 0,
              'constructor_probe_attempts': 0, 'constructor_lookup_attempts': 0,
              'constructor_passes': [], 'package_runs': [], 'export_passes': [],
              'forbidden_process_attempts': [], 'actual_providers': {},
              'provider_validation_stages': [], 'newly_typed': 0,
              'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
              'public_owner_discoveries': 0, 'native_usage_delta': 0, 'installed_usage_delta': 0,
              'source_frontends_reused': 0, 'fresh_source_frontend_runs': 0, 'full_hou_pdg_generation_complete': False,
              'constructor_safety_cleared': False}
    old_alarm = signal.getsignal(signal.SIGALRM)
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0), 'Existing timer must be inactive'
    def timeout(signum, frame):
        raise CooperativeDeadline('Fresh selected PDG continuity deadline')
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(360)
    result['child_deadline_seconds'] = 360
    modules_before = set(sys.modules)
    slots = []
    originals = []
    helpers = {}
    generator = None
    cwd = Path.cwd()
    cache_before = os.environ.get('MYPY_CACHE_DIR')
    try:
        plan = json.loads(planfile.read_text())
        assert plan['source_branch'] == 'houdini/pdg-fresh-context'
        assert plan['child_deadline_seconds'] == result['child_deadline_seconds']
        project = Path(plan['project_houdini'])
        assert output.is_dir() and not output.is_symlink() and output.resolve() == output
        assert project != output and project not in output.parents and output not in project.parents
        assert sorted(os.sched_getaffinity(0)) == [2, 3]
        def verify():
            for pin in plan['inputs'].values():
                assert sha(pin['path']) == pin['sha256'], pin['path']
            for path, expected in plan['SDK_stdlib_file_allowance'].items():
                assert sha(path) == expected, path
            for group in ('tool_providers', 'raw_sources', 'staged_sources', 'overlay_inputs', 'expected_outputs', 'source_cohort', 'source_overlay_inputs'):
                for pin in plan[group].values():
                    assert sha(pin['path']) == pin['sha256'], pin['path']
        verify()
        def providers(stage, strict=True):
            errors = []
            for name, module in list(sys.modules.items()):
                tool = name.startswith(('mypy', 'stubgenlib')) or name in {'stubgen_houdini_libs', 'annotation_overlays', 'libcst'}
                sdk = name in plan['SDK_provider_names']
                if not (tool or sdk):
                    continue
                try:
                    path = vars(module).get('__file__')
                    row = {'path': str(Path(path).resolve()) if path and Path(path).is_file() else path,
                           'sha256': sha(path) if path and Path(path).is_file() else None}
                    result['actual_providers'][name] = row
                    expected = plan['tool_providers'].get(name) if tool else plan['inputs'][plan['SDK_provider_names'][name]]
                    if expected is None or row != expected:
                        errors.append(name)
                except (OSError, TypeError, ValueError) as error:
                    result['actual_providers'][name] = {'observation_error_type': type(error).__name__}
                    errors.append(name)
            result['provider_validation_stages'].append({'stage': stage, 'errors': errors})
            if strict:
                assert not errors, errors
        def no_process(event, args):
            if event in {'subprocess.Popen', 'os.system', 'os.fork', 'os.forkpty', 'os.posix_spawn', 'os.exec'}:
                result['forbidden_process_attempts'].append(event)
                raise RuntimeError('Nested process forbidden')
        sys.addaudithook(no_process)
        assert 'stubgen_houdini_libs' not in sys.modules
        import hou
        providers('SDK_imported')
        result['uncredited_setup_queries'] = ['hou.applicationVersion', 'hou.isUIAvailable']
        assert hou.applicationVersion() == (22, 0, 508) and not hou.isUIAvailable()
        sys.path[:0] = [str(project), plan['tool_site_packages']]
        import mypy.stubgen
        import mypy.stubgenc
        import mypy.stubdoc
        providers('before_tool_snapshot')
        slots = [(mypy.stubgen, 'InspectionStubGenerator'), (mypy.stubgenc, 'InspectionStubGenerator'),
                 (mypy.stubgen, 'ASTStubGenerator'), (mypy.stubgen, 'ModuleInspect'),
                 (mypy.stubgen, 'SelfTraverser'), (mypy.stubdoc, 'DocStringParser')]
        originals = [getattr(module, name) for module, name in slots]
        import stubgen_houdini_libs as generator
        providers('after_library_import')
        import _pdg
        providers('before_frontend')
        assert str(Path(_pdg.__file__).resolve()) == plan['inputs']['SDK_pdg']['path']
        assert os.environ.get('HFS') == plan['SDK_root']
        assert generator.libs_dir() == Path(plan['inputs']['SDK_hou_source']['path']).parent
        generator.stub_modules.cache_clear()
        catalog = generator.stub_modules()
        result['implicit_import_catalog'] = list(catalog)
        assert catalog == plan['implicit_import_module_catalog']['names']
        assert hashlib.sha256(json.dumps(catalog, separators=(',', ':')).encode()).hexdigest() == plan['implicit_import_module_catalog']['sha256']
        assert plan['compiled_scope'] == ['_pdg'] and len(plan['candidate_names']) == 104
        helpers = {name: getattr(generator, name) for name in
                   ('STUBS_DIR', 'constructor_signatures', 'type_constructors', 'runtime_class', 'add_reexports')}
        def forbid_probe(*args, **kwargs):
            result['constructor_probe_attempts'] += 1
            raise AssertionError('Constructor probing forbidden')
        def forbid_lookup(*args, **kwargs):
            result['constructor_lookup_attempts'] += 1
            raise AssertionError('Constructor runtime lookup forbidden during constructor phase')
        generator.constructor_signatures = forbid_probe
        expected = signatures(Path(plan['inputs']['shipped_compiled']['path']).read_text())
        expected = {name + '.__init__': expected[name + '.__init__'] for name in plan['candidate_names']}
        def guarded_constructors(text, module):
            row = {'generic_candidates': generic_candidates(generator, text), 'selected_signatures': 0}
            result['constructor_passes'].append(row)
            actual = signatures(text)
            row['selected_signatures'] = sum(actual.get(name) == value for name, value in expected.items())
            assert not row['generic_candidates'] and row['selected_signatures'] == 104
            lookup = generator.runtime_class
            generator.runtime_class = forbid_lookup
            try:
                typed = helpers['type_constructors'](text, module)
            finally:
                generator.runtime_class = lookup
            assert signatures(typed) == actual
            return typed
        generator.type_constructors = guarded_constructors
        original_inspect = mypy.stubgen.ModuleInspect
        class SelectedInspect(original_inspect):
            def get_package_properties(self, name):
                result['frontend_queries'].append(name)
                assert name == '_pdg' and result['frontend_queries'] == ['_pdg']
                properties = super().get_package_properties(name)
                row = {'name': properties.name, 'file': properties.file,
                       'is_c_module': properties.is_c_module,
                       'subpackages': list(properties.subpackages or [])}
                result.setdefault('frontend_properties', []).append(row)
                assert row['name'] == '_pdg' and row['is_c_module'] is True
                assert row['file'] and str(Path(row['file']).resolve()) == plan['inputs']['SDK_pdg']['path']
                assert not row['subpackages']
                return properties
        mypy.stubgen.ModuleInspect = SelectedInspect
        raw = output / 'fresh-raw'
        assert not raw.exists()
        os.environ['MYPY_CACHE_DIR'] = str(output / 'cache/mypy')
        args = ['--inspect-mode', '--include-docstrings', '-o', str(raw), '-m', '_pdg']
        result['frontend_arguments'] = args
        result['phase'] = 'fresh_compiled_frontend'
        result['frontend_runs'] += 1
        try:
            generator.run_stubgen(args)
        finally:
            mypy.stubgen.ModuleInspect = original_inspect
            result['frontend_adaptation_restored'] = mypy.stubgen.ModuleInspect is original_inspect
        providers('after_frontend')
        assert result['frontend_queries'] == ['_pdg'] and result['frontend_runs'] == 1
        assert manifest(raw).keys() == {'_pdg.pyi'}
        fresh = raw / '_pdg.pyi'
        assert fresh.stat().st_size <= 8 * 1024 * 1024
        ast.parse(fresh.read_text())
        result['fresh_raw_sha256'] = sha(fresh)
        result['raw_matches_prior'] = sha(fresh) == plan['inputs']['prior_raw']['sha256']
        fresh_sources, fresh_staging = run_source_frontend(plan, output, generator, result)
        providers('after_source_frontend_before_packaging')
        assert not result['fresh_source_phase']['stdlib_provider_errors_at_exit']
        result['phase'] = 'packaging'
        for ordinal in (1, 2):
            work = output / f'pass{ordinal}'
            assert not work.exists()
            work.mkdir()
            package_raw, staging, destination = (work / name for name in ('raw', 'staging', 'stubs'))
            for directory in (package_raw, staging, destination):
                directory.mkdir()
            for cohort, target in ((fresh_sources, package_raw), (fresh_staging, staging)):
                for rel, pin in cohort.items():
                    relpath = Path(rel)
                    assert not relpath.is_absolute() and '..' not in relpath.parts
                    path = target / relpath
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(Path(pin['path']).read_bytes())
                    assert sha(path) == pin['sha256']
            (package_raw / '_pdg.pyi').write_bytes(fresh.read_bytes())
            before_raw, before_stage = manifest(package_raw), manifest(staging)
            assert len(before_raw) == 60 and len(before_stage) == 59
            row = {'ordinal': ordinal, 'output': str(destination), 'complete': False,
                   'before_raw_manifest': before_raw, 'before_staging_manifest': before_stage,
                   'phase': 'package_stubs'}
            result['package_runs'].append(row)
            generator.STUBS_DIR = destination
            def observed_exports(source):
                assert source == staging
                modules = generator.stub_module_paths()
                result['export_passes'].append({'ordinal': ordinal, 'participants': sorted(modules)})
                assert sorted(modules) == plan['expected_module_names'] and len(modules) == 60
                return helpers['add_reexports'](source)
            generator.add_reexports = observed_exports
            try:
                generator.package_stubs(package_raw, ['_pdg'], staging)
            except BaseException as error:
                row.update(error_type=type(error).__name__, error=str(error))
                raise
            finally:
                row['actual_files_at_exit'] = manifest(destination)
                row['raw_unchanged_at_exit'] = manifest(package_raw) == before_raw
                row['staging_unchanged_at_exit'] = manifest(staging) == before_stage
            row['files'] = manifest(destination)
            row['changed_files_from_verified_context'] = [rel for rel, pin in plan['expected_outputs'].items()
                                                        if row['files'].get(rel) != pin['sha256']]
            assert set(row['files']) == set(plan['expected_outputs']) and len(row['files']) == 62
            assert manifest(package_raw) == before_raw and manifest(staging) == before_stage
            for path in destination.rglob('*.pyi'):
                ast.parse(path.read_text())
            row['complete'] = True
            row['phase'] = 'complete'
        assert result['package_runs'][0]['files'] == result['package_runs'][1]['files']
        assert len(result['export_passes']) == len(result['constructor_passes']) == 2
        assert result['constructor_probe_attempts'] == result['constructor_lookup_attempts'] == 0
        assert not result['forbidden_process_attempts']
        providers('after_packaging')
        generator.stub_modules.cache_clear()
        result['implicit_import_catalog_at_exit'] = generator.stub_modules()
        assert result['implicit_import_catalog_at_exit'] == catalog
        assert generator.libs_dir() == Path(plan['inputs']['SDK_hou_source']['path']).parent
        verify()
        result.update(complete=True, phase='complete_selected_continuity', inputs_unchanged=True,
                      package_byte_reproducible=True)
    except BaseException as error:
        result.update(error_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        if 'providers' in locals():
            providers('finally', strict=False)
        if generator is not None:
            for name, value in helpers.items():
                setattr(generator, name, value)
        result['helpers_restored'] = bool(helpers) and all(getattr(generator, name) is value for name, value in helpers.items())
        for (module, name), value in zip(slots, originals):
            setattr(module, name, value)
        result['tool_globals_restored'] = bool(slots) and all(getattr(module, name) is value for (module, name), value in zip(slots, originals))
        os.chdir(cwd)
        if cache_before is None:
            os.environ.pop('MYPY_CACHE_DIR', None)
        else:
            os.environ['MYPY_CACHE_DIR'] = cache_before
        result['cwd_restored'] = Path.cwd() == cwd
        result['cache_environment_restored'] = os.environ.get('MYPY_CACHE_DIR') == cache_before
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_alarm)
        result['alarm_restored'] = signal.getsignal(signal.SIGALRM) == old_alarm
        result['alarm_cancelled'] = signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
        result['exercise_unchanged'] = sha(__file__) == result['exercise_sha256']
        result['plan_unchanged'] = sha(planfile) == result['plan_sha256']
        result['imported_module_names'] = sorted(set(sys.modules) - modules_before)
        result['partial_output_manifest'] = {}
        result['partial_output_errors'] = []
        for path in output.rglob('*.pyi'):
            try:
                if path.is_file():
                    result['partial_output_manifest'][str(path.relative_to(output))] = sha(path)
            except (OSError, TypeError, ValueError) as error:
                result['partial_output_errors'].append({'path': str(path), 'error_type': type(error).__name__})
        (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    report = main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    raise SystemExit(0 if report['complete'] else 1)
