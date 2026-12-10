"""Observe the first effective unqualified lookup and at most one generator resumption."""
from pathlib import Path
import hashlib
import builtins
import importlib.util
import importlib.machinery as machinery
import json
import os
import pkgutil
import resource
import signal
import sys
import traceback
import types


def load_helper(name, pin):
    path = Path(pin['path'])
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin['sha256']
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def observe_extension_prefix(iterator, names, package_name, resolve_provider, import_module, verify_module, result, persist):
    """Finite wrapper steps; stop at the package yield before any package execution."""
    stages = result['extension_prefix'] = []
    result['generator_resumptions_after_first_yield'] = 0
    for expected in names:
        stage = {'next_attempted': True, 'yield_captured': False,
                 'import_attempted': False, 'import_returned': False}
        stages.append(stage)
        if len(stages)>1:
            result['generator_resumptions_after_first_yield'] += 1
        persist()
        info = next(iterator)
        assert type(info) is pkgutil.ModuleInfo
        stage.update(name=info.name,is_package=info.ispkg,
                     finder_type=type(info.module_finder).__name__,yield_captured=True)
        persist()
        assert type(info.name) is str and info.name == expected
        assert type(info.ispkg) is bool and not info.ispkg
        qualified = 'PySide6.' + info.name
        stage['qualified_name'] = qualified
        stage['provider'] = resolve_provider(info,qualified,stage)
        stage['import_attempted'] = True
        persist()
        try:
            module = import_module(qualified)
        except BaseException as error:
            stage.update(exception_type=type(error).__name__,exception_text=str(error),
                         exception_traceback=traceback.format_exc())
            persist()
            raise
        stage['import_returned'] = True
        persist()
        actual,passed = verify_module(qualified,stage['provider'],module)
        stage.update(actual_imported_provider=actual,provider_matches=passed)
        persist()
        assert passed
    boundary = result['first_package_yield'] = dict(next_attempted=True,yield_captured=False,
        import_attempted=False,generator_resumed_after_package=False)
    result['generator_resumptions_after_first_yield'] += 1
    persist()
    info = next(iterator)
    assert type(info) is pkgutil.ModuleInfo
    boundary.update(name=info.name,is_package=info.ispkg,
                    finder_type=type(info.module_finder).__name__,yield_captured=True)
    persist()
    assert type(info.name) is str and info.name == package_name
    assert type(info.ispkg) is bool and info.ispkg
    return info


def observe_qualified_package(info, resolve_provider, import_module, verify_modules, result, persist, capture_effects):
    """Retain bounded module additions even when import or provider verification fails."""
    stage = result['qualified_package'] = dict(name=info.name,qualified_name='PySide6.'+info.name,
        is_package=info.ispkg,resolve_attempted=True,import_attempted=False,import_returned=False,
        generator_resumed_after_package=False)
    persist()
    original_error = None
    try:
        assert type(info) is pkgutil.ModuleInfo and info.name=='QtAsyncio' and info.ispkg is True
        stage['provider'] = resolve_provider(info,stage['qualified_name'],stage)
        persist()
        stage['import_attempted'] = True
        persist()
        try:
            module = import_module(stage['qualified_name'])
        except BaseException as error:
            stage.update(exception_type=type(error).__name__,exception_text=str(error),exception_traceback=traceback.format_exc())
            persist()
            raise
        stage['import_returned'] = True
        persist()
        stage['actual_providers'] = verify_modules(module)
        stage['providers_match'] = True
        persist()
        return module
    except BaseException as error:
        original_error = error
        raise
    finally:
        try:
            effects = capture_effects()
            stage['module_additions'] = effects
            persist()
            assert effects['complete'], 'Incomplete bounded module-addition capture'
        except BaseException as error:
            stage.update(module_addition_capture_error_type=type(error).__name__,
                module_addition_capture_error_text=str(error),original_error_preserved=original_error is not None)
            persist()
            if original_error is None:
                raise


def resolve_extension(info, qualified, finder, root, allowed, modules, find_spec, record, persist):
    """Retain effective resolution before refusing an unexpected provider."""
    record['finder_matches'] = info.module_finder is finder
    persist()
    assert record['finder_matches'] and not info.ispkg
    record['already_imported'] = qualified in modules
    persist()
    spec = find_spec(qualified)
    record['spec_present'] = spec is not None
    persist()
    assert spec is not None
    record['loader_type'] = type(spec.loader).__name__
    record['origin'] = spec.origin if type(spec.origin) is str else None
    persist()
    assert type(spec.loader) is machinery.ExtensionFileLoader and type(spec.origin) is str
    path = Path(spec.origin).resolve()
    record['provider'] = {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    persist()
    assert path.parent == Path(root)
    assert allowed.get(str(path)) == record['provider']['sha256']
    return record['provider']


def finalize(helpers, result, parent, before, contexts, pdg, persist):
    try:
        helpers.preserve(result, parent, before, contexts, pdg)
    except BaseException as error:
        result.update(complete=False, finalization_error_type=type(error).__name__,
                      finalization_traceback=traceback.format_exc())
    finally:
        persist()


def diagnostic_callback(result, persist):
    def onerror(name):
        error = sys.exception()
        stage = result['unqualified_lookup']
        row = dict(package_name=name, exception_type=type(error).__name__,
                   exception_name=getattr(error, 'name', None),
                   exception_text=str(error), exception_traceback=traceback.format_exc(),
                   active_exception_present=error is not None)
        stage.setdefault('handled_errors', []).append(row)
        persist()
        # pkgutil's default propagates non-ImportError exceptions. Preserve the
        # actual object rather than replacing it with a diagnostic assertion.
        if error is not None and not isinstance(error, ImportError):
            raise error
        assert stage.get('resumption_attempted') is True
        assert len(stage['handled_errors']) == 1
        assert name == 'QtAsyncio'
        assert type(error) is ModuleNotFoundError and error.name == name
    return onerror


def observe_lookup(iterator, find_spec, guard, finder, result, persist, capture_effects):
    """One effective lookup; a present spec fences off all generator execution."""
    stage = result['unqualified_lookup']
    original_error = None
    try:
        stage['import_guards'] = guard()
        persist()
        assert stage['import_guards']['passed']
        stage['lookup_attempted'] = True
        persist()
        spec = find_spec('QtAsyncio')
        stage['spec_present'] = spec is not None
        if spec is not None:
            # Capture metadata without running its loader or iterating custom
            # search-location objects. Never call find_spec a second time.
            stage['spec'] = dict(type=type(spec).__name__,
                loader_type=type(spec.loader).__name__,
                origin=spec.origin if type(spec.origin) is str else None,
                search_locations_type=type(spec.submodule_search_locations).__name__,
                search_locations=list(spec.submodule_search_locations)
                    if type(spec.submodule_search_locations) in (list, tuple) else None)
        persist()
        if spec is not None:
            stage['outcome'] = 'present_spec_stopped_before_execution'
            persist()
            return
        stage['resumption_attempted'] = True
        result['generator_resumptions_after_first_yield'] += 1
        for key in ('first_package_yield', 'qualified_package'):
            result[key]['generator_resumed_after_package'] = True
        persist()
        info = next(iterator)
        stage['next_yield'] = dict(type=type(info).__name__)
        if type(info) is pkgutil.ModuleInfo:
            stage['next_yield'].update(name=info.name, is_package=info.ispkg,
                finder_type=type(info.module_finder).__name__, finder_matches=info.module_finder is finder)
        persist()
        assert type(info) is pkgutil.ModuleInfo
        assert info.name == 'QtBluetooth' and info.ispkg is False and info.module_finder is finder
        assert len(stage['handled_errors']) == 1
        stage['outcome'] = 'observed_import_miss_and_one_next_yield'
        persist()
    except BaseException as error:
        original_error = error
        stage.update(exception_type=type(error).__name__, exception_name=getattr(error, 'name', None),
                     exception_text=str(error), exception_traceback=traceback.format_exc())
        persist()
        raise
    finally:
        try:
            stage['module_additions'] = capture_effects()
            persist()
            assert stage['module_additions']['complete']
        except BaseException as error:
            stage.update(capture_error_type=type(error).__name__,
                         original_error_preserved=original_error is not None)
            persist()
            if original_error is None:
                raise


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    out, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'measurement_only': True, 'observations': [],
              'newly_typed_delta': 0, 'existing_signature_improvements': 0,
              'new_public_unique_owners': 0, 'native_usage_delta': 0,
              'installed_usage_delta': 0, 'application_state': 'unobserved',
              'generator_resumptions_after_first_yield': 0,
              'public_hou_qt_registration_observed': False}
    parent = before = contexts = pdg = None

    def persist():
        (out / 'native.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')

    def timeout(signum, frame):
        raise TimeoutError('First unqualified Qt package lookup deadline')

    signal.signal(signal.SIGALRM, timeout)
    try:
        signal.alarm(90)
        persist()
        prefix = load_helper('retained_qt_prefix', plan['prefix_helper'])
        observer, helpers = prefix.load_packet_helpers(plan)
        import hou
        import pdg
        import importlib
        import zipimport
        assert sorted(os.sched_getaffinity(0)) == [2, 3]
        assert sys.platform == 'linux' and os.environ.get('__HOUDINI_USE_QT6__') == '1'
        assert hou.applicationVersion() == (22, 0, 508) and not hou.isUIAvailable()
        for name, pin in plan['providers'].items():
            actual, passed = prefix.verify_provider(sys, name, pin)
            result.setdefault('actual_providers', {})[name] = actual
            persist()
            assert passed
        parent = hou.node('/obj')
        before = tuple(parent.children())
        contexts = tuple(sorted(pdg.GraphContext.names()))
        result.update(snapshots={}, import_stages=[], runtime_version=hou.applicationVersionString())
        assert not prefix.forbidden(sys.modules)
        for name in plan['binding_providers']:
            assert name not in sys.modules
        import PySide6
        from PySide6.QtGui import QAction, QActionGroup
        for name, pin in plan['binding_providers'].items():
            actual, passed = prefix.verify_provider(sys, name, pin)
            result.setdefault('actual_binding_providers', {})[name] = actual
            persist()
            assert passed
        gui = prefix.namespace(sys.modules['PySide6.QtGui'])
        assert gui['QAction'] is QAction and gui['QActionGroup'] is QActionGroup
        paths = prefix.namespace(PySide6)['__path__']
        assert type(paths) is list and paths == plan['expected_parent_package_path']
        result['parent_package_path'] = list(paths)
        assert tuple(sys.meta_path) == (machinery.BuiltinImporter, machinery.FrozenImporter,
                                        machinery.PathFinder)
        assert len(sys.path_hooks) == 2 and sys.path_hooks[0] is zipimport.zipimporter
        hook = sys.path_hooks[1]
        assert type(hook) is types.FunctionType
        assert hook.__code__.co_filename == '<frozen importlib._bootstrap_external>'
        assert hashlib.sha256(hook.__code__.co_code).hexdigest() == plan['file_finder_hook_code_sha256']
        cells = hook.__closure__
        assert type(cells) is tuple and len(cells) == 2
        loaders = ((machinery.ExtensionFileLoader, machinery.EXTENSION_SUFFIXES),
                   (machinery.SourceFileLoader, machinery.SOURCE_SUFFIXES),
                   (machinery.SourcelessFileLoader, machinery.BYTECODE_SUFFIXES))
        assert cells[0].cell_contents is machinery.FileFinder
        assert cells[1].cell_contents == loaders
        finder = pkgutil.get_importer(paths[0])
        assert type(finder) is machinery.FileFinder and finder.path == paths[0]
        expected_loaders = [(suffix, loader) for loader, suffixes in loaders for suffix in suffixes]
        assert finder._loaders == expected_loaders
        assert pkgutil.iter_importer_modules.dispatch(machinery.FileFinder) is pkgutil._iter_file_finder_modules
        def snapshot(phase):
            row = result['snapshots'][phase] = {}
            persist()
            try:
                observer.capture(sys, os.environ.get('__HOUDINI_USE_QT6__'), row, os.getcwd())
            finally:
                row['capture_helper_claims'] = {key: row.pop(key, None) for key in
                    ('finders_invoked', 'target_loaders_invoked', 'Qt_imports_requested')}
                row['snapshot_point'] = ('After required parent/QtGui prefix, before extension prefix'
                    if phase == 'before' else 'After guarded unqualified lookup and conditional single resumption;no import of next yield')
                persist()
            assert row['capture_complete']

        snapshot('before')
        meta_before, hooks_before = tuple(sys.meta_path), tuple(sys.path_hooks)
        result['unqualified_lookup'] = dict(lookup_attempted=False,resumption_attempted=False,handled_errors=[],next_yield_import_attempted=False)
        iterator = pkgutil.walk_packages(paths,onerror=diagnostic_callback(result,persist))

        loaded_before = {}
        stages_by_name = {}
        def resolve_provider(info, qualified, stage):
            loaded_before[qualified] = sys.modules.get(qualified)
            stages_by_name[qualified] = stage
            assert type(info) is pkgutil.ModuleInfo
            record = stage['effective_resolution'] = {}
            persist()
            return resolve_extension(info,qualified,finder,paths[0],plan['allowed_extension_providers'],
                                     sys.modules,importlib.util.find_spec,record,persist)

        def verify_module(qualified,pin,module):
            actual,passed = prefix.verify_provider(sys,qualified,pin)
            same = loaded_before[qualified] is None or loaded_before[qualified] is module
            stages_by_name[qualified]['already_loaded_identity_preserved'] = same
            persist()
            return actual,passed and sys.modules[qualified] is module and same

        info = observe_extension_prefix(iterator,plan['expected_extension_prefix'],plan['expected_first_package'],
            resolve_provider,importlib.import_module,verify_module,result,persist)
        assert info.module_finder is finder
        assert not prefix.forbidden(sys.modules)
        assert 'PySide6.'+info.name not in sys.modules
        assert info.name not in sys.modules
        def resolve_package(info,qualified,stage):
            record=stage['effective_resolution']={}
            record['finder_matches']=info.module_finder is finder
            record['already_imported']=qualified in sys.modules
            persist()
            assert record['finder_matches'] and not record['already_imported']
            spec=importlib.util.find_spec(qualified)
            record['spec_present']=spec is not None
            if spec is not None:
                record['loader_type']=type(spec.loader).__name__
                record['origin']=spec.origin if type(spec.origin) is str else None
                record['submodule_search_locations']=list(spec.submodule_search_locations) if type(spec.submodule_search_locations) is list else None
            persist()
            assert spec is not None and type(spec.loader) is machinery.SourceFileLoader
            pin=plan['package_providers'][qualified]
            assert spec.origin==pin['path'] and record['submodule_search_locations']==plan['expected_package_path']
            assert hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest()==pin['sha256']
            return pin

        def verify_package_modules(module):
            actual={}
            for qualified,pin in plan['package_providers'].items():
                record,passed=prefix.verify_provider(sys,qualified,pin)
                actual[qualified]=record
                result['qualified_package'].setdefault('provider_checks',{})[qualified]=dict(actual=record,passed=passed)
                persist()
                assert passed
            assert sys.modules['PySide6.QtAsyncio'] is module
            return actual

        names_before_package=set(sys.modules)
        assert all(type(n) is str for n in names_before_package)
        result['module_name_count_before_package']=len(names_before_package)
        persist()
        def capture_module_additions():
            added=set(sys.modules)-names_before_package
            valid_names=sorted(n for n in added if type(n) is str)
            complete_names=len(valid_names)==len(added) and len(added)<=256 and all(len(n)<=256 for n in valid_names)
            effects=dict(count=len(added),names=[n[:256] for n in valid_names[:256]],complete=complete_names,
                nonstring_key_count=len(added)-len(valid_names),limit='At most256addednames and256characters each;not full transitive providerproof.')
            result['module_names_added_by_package']=effects
            persist()
            return effects
        observe_qualified_package(info,resolve_package,importlib.import_module,verify_package_modules,
                                  result,persist,capture_module_additions)
        result['package_imports_not_requested']=False
        assert not prefix.forbidden(sys.modules)
        assert info.name not in sys.modules
        result['unqualified_package_absent_after_qualified_import']=True
        names_before_lookup=set(sys.modules)
        assert all(type(n) is str for n in names_before_lookup)
        def capture_lookup_additions():
            added=set(sys.modules)-names_before_lookup
            names=sorted(n for n in added if type(n) is str)
            return dict(count=len(added),names=[n[:256] for n in names[:256]],
                nonstring_key_count=len(added)-len(names),
                complete=len(names)==len(added) and len(added)<=256 and all(len(n)<=256 for n in names))
        def import_guards():
            namespace=vars(pkgutil)
            builtin_namespace=namespace.get('__builtins__')
            builtin_match=(type(builtin_namespace) is dict and builtin_namespace.get('__import__') is builtins.__import__)
            facts=dict(import_type=type(builtins.__import__).__name__,
                import_name=getattr(builtins.__import__,'__name__',None),
                import_module=getattr(builtins.__import__,'__module__',None),
                pkgutil_global_override='__import__' in namespace,pkgutil_builtin_identity=builtin_match,
                meta_path_matches=tuple(sys.meta_path)==(machinery.BuiltinImporter,machinery.FrozenImporter,machinery.PathFinder),
                path_hook_identities_match=len(sys.path_hooks)==len(hooks_before) and all(a is b for a,b in zip(sys.path_hooks,hooks_before)),
                pkgutil_source_matches=hashlib.sha256(Path(pkgutil.__file__).read_bytes()).hexdigest()==plan['providers']['pkgutil']['sha256'],
                walk_packages_code_matches=type(pkgutil.walk_packages) is types.FunctionType and hashlib.sha256(pkgutil.walk_packages.__code__.co_code).hexdigest()==plan['walk_packages_code_sha256'],
                finder_loaders_match=finder._loaders==expected_loaders,
                hook_closure_matches=type(hook.__closure__) is tuple and len(hook.__closure__)==2 and hook.__closure__[0].cell_contents is machinery.FileFinder and hook.__closure__[1].cell_contents==loaders,
                hook_code_matches=hashlib.sha256(hook.__code__.co_code).hexdigest()==plan['file_finder_hook_code_sha256'],
                unqualified_module_absent='QtAsyncio' not in sys.modules)
            facts['passed']=(type(builtins.__import__) is types.BuiltinFunctionType
                and facts['import_name']=='__import__' and facts['import_module']=='builtins'
                and not facts['pkgutil_global_override'] and all(facts[k] for k in
                    ('pkgutil_builtin_identity','meta_path_matches','path_hook_identities_match','pkgutil_source_matches','walk_packages_code_matches','finder_loaders_match','hook_closure_matches','hook_code_matches','unqualified_module_absent')))
            return facts
        observe_lookup(iterator,importlib.util.find_spec,import_guards,finder,result,persist,capture_lookup_additions)
        assert not prefix.forbidden(sys.modules)
        result['event_loop_or_application_calls_requested']=0
        snapshot('after')
        result['selected_comparison'] = {
            'parent_path_unchanged': type(prefix.namespace(PySide6)['__path__']) is list
                and prefix.namespace(PySide6)['__path__'] == result['parent_package_path'],
            'meta_path_live_identities_unchanged': len(sys.meta_path) == len(meta_before)
                and all(a is b for a, b in zip(sys.meta_path, meta_before)),
            'path_hooks_live_identities_unchanged': len(sys.path_hooks) == len(hooks_before)
                and all(a is b for a, b in zip(sys.path_hooks, hooks_before)),
            'sys_path_metadata_unchanged': result['snapshots']['before']['sys_path'] == result['snapshots']['after']['sys_path'],
            'sampled_cache_metadata_unchanged': result['snapshots']['before']['path_importer_cache'] == result['snapshots']['after']['path_importer_cache'],
            'limit': 'Selected sampled metadata and live objects only; not finder closures, all cache state or effective later recursion.'}
        result.update(complete=True, qualified_package_observed=True,
                      limit='Controlled prefix omits wrapper alias/global writes and is not normal wrapper equivalence. One effective unqualified lookup;only None permits one resumption;no next-yield import,second resumption,eventloop/application calls,graphical registration or full inventory proof. Prefix replay earns no new credit;module additions are observations,not full transitive safety proof.')
        persist()
    except BaseException as error:
        result.update(fatal_type=type(error).__name__, traceback=traceback.format_exc())
        persist()
    finally:
        signal.alarm(0)
        if 'helpers' in locals():
            finalize(helpers, result, parent, before, contexts, pdg, persist)
        else:
            result.update(complete=False, cleanup_preserved_scene=False,
                          cleanup_preserved_contexts=False,
                          cleanup_limit='Failure before reviewed preservation helper loaded; no scene mutation requested.')
            persist()
    if not result['complete']:
        sys.exit(1)


if __name__ == '__main__':
    main()
