"""Check the remaining required wrapper extension prefix after accepted setup."""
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


def guard_resolution_paths(entries, cache, cwd, expected_loaders, zip_type, result, persist):
    """Inspect applicable cached importers without invoking their methods."""
    stage=result['unqualified_resolution']
    rows=stage['applicable_path_cache']=[]
    stage['sys_path_entry_count']=len(entries)
    persist()
    assert type(entries) is list and len(entries)<=128
    snapshot=tuple(entries)
    retained=[]
    for entry in snapshot:
        row=dict(entry=entry if type(entry) is str else None,entry_type=type(entry).__name__)
        rows.append(row)
        persist()
        assert type(entry) is str and len(entry)<=4096
        key=cwd if entry=='' else entry
        present=key in cache
        importer=cache.get(key)
        retained.append((key,present,importer))
        row.update(effective_key=key,cache_present=present,
            cache_value_kind='absent' if not present else 'none' if importer is None else type(importer).__name__)
        persist()
        if importer is None:continue
        if type(importer) is machinery.FileFinder:
            row['finder_path']=importer.path
            row['loaders_type']=type(importer._loaders).__name__
            persist()
            assert type(importer.path) is str and type(importer._loaders) is list and len(importer._loaders)<=64
            assert all(type(pair) is tuple and len(pair)==2 and type(pair[0]) is str and type(pair[1]) is type for pair in importer._loaders)
            row['loaders']=[dict(suffix=suffix,loader=loader.__name__) for suffix,loader in importer._loaders]
            persist()
            assert importer.path==os.path.abspath(key) and importer._loaders==expected_loaders
            assert 'find_spec' not in vars(importer) and '_get_spec' not in vars(importer)
        elif type(importer) is zip_type:
            row.update(archive=importer.archive,prefix=importer.prefix)
            persist()
            assert type(importer.archive) is str and type(importer.prefix) is str
            assert 'find_spec' not in vars(importer)
        else:
            raise AssertionError('Unsupported cached top-level importer')
    stage['path_cache_guard_passed']=True
    persist()
    def unchanged():
        assert tuple(entries)==snapshot
        assert all((key in cache)==present and cache.get(key) is importer for key,present,importer in retained)
        stage['applicable_cache_identity_recheck_passed']=True
    return unchanged


def observe_resolution(find_spec, guard, result, persist, capture_effects, before_lookup=lambda:None):
    """One actual spec lookup;stop on present,absent or exception without import."""
    stage=result['unqualified_resolution']=dict(lookup_attempted=False,lookup_call_entered=False,lookup_returned=False,
        resumption_attempted=False,target_import_attempted=False)
    original_error=None
    try:
        stage['resolution_guards']=guard()
        persist()
        assert stage['resolution_guards']['passed']
        stage['lookup_attempted']=True
        persist()
        before_lookup()
        stage['lookup_call_entered']=True
        spec=find_spec('QtAsyncio')
        stage['lookup_returned']=True
        stage['spec_present']=spec is not None
        if spec is not None:
            stage['spec']=dict(type=type(spec).__name__,loader_type=type(spec.loader).__name__,
                origin=spec.origin if type(spec.origin) is str else None,
                search_locations_type=type(spec.submodule_search_locations).__name__,
                search_locations=list(spec.submodule_search_locations)
                    if type(spec.submodule_search_locations) in (list,tuple) else None)
        stage['outcome']='present_spec_stopped' if spec is not None else 'absent_spec_stopped'
        persist()
    except BaseException as error:
        original_error=error
        stage.update(exception_type=type(error).__name__,exception_name=getattr(error,'name',None),
            exception_text=str(error),exception_traceback=traceback.format_exc())
        persist()
        raise
    finally:
        try:
            stage['module_additions']=capture_effects()
            persist()
            assert stage['module_additions']['complete']
        except BaseException as error:
            stage.update(capture_error_type=type(error).__name__,original_error_preserved=original_error is not None)
            persist()
            if original_error is None:raise


"""Finite feature/lazy-chain observation; native slots remain trusted SDK state."""
import hashlib
import json
import sys
import types
import ctypes
import pkgutil
import traceback
from pathlib import Path


def capture_import_identities(stage,original,builtins_module,label,persist):
    """Read metadata only; never invoke a described import callable."""
    namespace=vars(builtins_module)
    names=('__import__','__orig_import__','__feature_import__')
    row={'stage':label,'presence':{n:n in namespace for n in names},'callables':{},'relations':{}}
    stage.append(row);persist()
    values={n:namespace[n] for n in names if n in namespace}
    for n,value in dict(saved_startup_import=original,**values).items():
        item={'type':type(value).__name__};row['callables'][n]=item
        if type(value) is types.BuiltinFunctionType:
            item.update(name=value.__name__,module=value.__module__,self_type=type(value.__self__).__name__)
            accessor=ctypes.pythonapi.PyCFunction_GetFunction
            accessor.argtypes=[ctypes.py_object];accessor.restype=ctypes.c_void_p
            address=accessor(value)
            class DlInfo(ctypes.Structure):
                _fields_=[('filename',ctypes.c_char_p),('base',ctypes.c_void_p),('symbol',ctypes.c_char_p),('symbol_address',ctypes.c_void_p)]
            dladdr=ctypes.CDLL(None).dladdr
            dladdr.argtypes=[ctypes.c_void_p,ctypes.POINTER(DlInfo)];dladdr.restype=ctypes.c_int
            info=DlInfo();item['dladdr_return']=dladdr(address,ctypes.byref(info))
            if info.filename and info.base:
                path=Path(info.filename.decode()).resolve()
                item.update(provider_path=str(path),provider_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),entry_offset=hex(address-info.base))
        elif type(value) is types.FunctionType:
            code=value.__code__
            item.update(name=value.__name__,module=value.__module__,code_file=code.co_filename,
                code_name=code.co_name,code_bytes_sha256=hashlib.sha256(code.co_code).hexdigest(),globals_module=value.__globals__.get('__name__'))
        row['relations'][n+'_is_saved_startup_import']=value is original;persist()
    for a,b in (('__orig_import__','__import__'),('__orig_import__','__feature_import__'),('__import__','__feature_import__')):
        row['relations'][a+'_is_'+b]=a in values and b in values and values[a] is values[b]
    row['complete']=True;persist()


def bind_native_hook(original,builtins_module,pin,stage,persist):
    """Bind the actual feature/lazy chain; stored native fallback remains trusted SDK state."""
    namespace=vars(builtins_module)
    current=namespace['__import__'];lazy=namespace.get('__orig_import__')
    stage['hook_binding']=dict(original_retained=lazy is original,current_is_export=namespace.get('__feature_import__') is current,
        lazy_type=type(lazy).__name__,lazy_name=lazy.__name__ if type(lazy) is types.BuiltinFunctionType else None)
    persist()
    assert type(original) is types.BuiltinFunctionType and original.__name__=='__import__' and original.__self__ is builtins_module
    assert type(current) is types.BuiltinFunctionType and current.__name__=='__feature_import__' and current.__self__ is None
    assert type(lazy) is types.BuiltinFunctionType and lazy.__name__=='__lazy_import__' and lazy.__self__ is None
    assert current is namespace['__feature_import__'] and lazy is not current and lazy is not original
    stage['binding_metadata']=[]
    capture_import_identities(stage['binding_metadata'],original,builtins_module,'before_one_resumption',persist)
    actual=stage['binding_metadata'][0]['callables']
    for name,expected in (('saved_startup_import',pin['ordinary']),('__import__',pin['feature']),('__orig_import__',pin['lazy']),('__feature_import__',pin['feature'])):
        row=actual[name]
        assert row['provider_path']==expected['path'] and row['provider_sha256']==expected['sha256'] and row['entry_offset']==hex(expected['entry_offset'])
    stage['hook_binding'].update(exact_feature_and_lazy_entries_bound=True,
        limit='Exact native feature/lazy entries and retained startupordinary object. Native storedordinary pointer and callback slots remain trusted SDK state;no private slot reads or generic safety claim.')
    persist()



def code_digest(code):
    assert all(type(value) in (type(None), bool, int, float, str, bytes) for value in code.co_consts)
    constants=[dict(type=type(v).__name__,value=v.hex() if type(v) is bytes else v) for v in code.co_consts]
    payload=dict(bytes=code.co_code.hex(),constants=constants,names=code.co_names,
                 varnames=code.co_varnames,freevars=code.co_freevars,cellvars=code.co_cellvars)
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()


def make_entry_observer(stage, loader_globals, feature_globals, pins, allowed_direct_codes,
                        walker_code, persist, limit=4096, expected_name='QtAsyncio'):
    """Check observed Python bodies at entry; do not claim opaque C visibility."""
    stage.update(profile_events=0,python_entries=[],python_returns=[],profile_limit=limit)
    active={}
    def observer(frame,event,arg):
        stage['profile_events']+=1
        assert stage['profile_events']<=limit,'Profile event bound exceeded'
        if event not in ('call','return'):return
        code=frame.f_code
        namespace=frame.f_globals
        is_feature_name=code.co_name in ('feature_import','feature_imported')
        direct=frame.f_back is not None and frame.f_back.f_code is walker_code
        if event=='call' and (is_feature_name or direct and code not in allowed_direct_codes):
            row=dict(name=code.co_name,module=namespace.get('__name__'),file=code.co_filename,
                     globals_owner='loader' if namespace is loader_globals else 'feature' if namespace is feature_globals else 'unexpected')
            stage['python_entries'].append(row)
            persist()
            assert len(stage['python_entries'])<=8
            assert code.co_name=='feature_import','Unexpected Python callback before body'
            owner=row['globals_owner']
            assert owner in ('loader','feature')
            row['code_sha256']=code_digest(code)
            persist()
            assert row['code_sha256']==pins[owner]
            if owner=='loader':
                args=frame.f_locals['args']
                row['observed_name']=args[0] if type(args) is tuple and args and type(args[0]) is str else None
                persist()
                assert type(args) is tuple and args and args[0]==expected_name
                # The bound wrapper overwrites this global before using it.
                # A native retained wrapper may outlive that global's first rebind.
                assert type(namespace['feature']) is types.ModuleType
                assert namespace['feature'].__dict__ is feature_globals
                target=feature_globals['feature_import']
                assert type(target) is types.FunctionType and target.__globals__ is feature_globals
                assert code_digest(target.__code__)==pins['feature']
            else:
                row['observed_name']=frame.f_locals.get('name') if type(frame.f_locals.get('name')) is str else None
                persist()
                assert frame.f_locals['name']==expected_name
                assert type(namespace['pyside_feature_dict']) is dict
                assert namespace['sys'] is sys
                assert type(sys._getframe) is types.BuiltinFunctionType and sys._getframe.__name__=='_getframe'
            row['ordinary_name']=expected_name
            row['entry_checks_passed']=True
            active[id(frame)]=(code,row)
            persist()
        elif event=='return' and id(frame) in active:
            saved_code,row=active.pop(id(frame))
            assert saved_code is code
            stage['python_returns'].append(dict(name=code.co_name,owner=row['globals_owner'],
                                                returned_none=arg is None))
            persist()
            assert arg is None
    return observer


def make_import_error_callback(stage, observer_box, namespaces, persist, phase_box=None):
    def onerror(name):
        active_stage=phase_box['stage'] if phase_box is not None else stage
        expected_name=phase_box['name'] if phase_box is not None else 'QtAsyncio'
        error=sys.exception()
        current=sys.getprofile()
        owned=current is observer_box.get('observer') and current is not None
        if owned:sys.setprofile(None)
        active_stage['profile_disabled_at_error_callback']=owned
        row=dict(name=name,exception_type=type(error).__name__,exception_name=getattr(error,'name',None),
                 exception_text=str(error),exception_traceback=traceback.format_exc())
        active_stage.setdefault('handled_errors',[]).append(row)
        persist()
        if error is not None and not isinstance(error,ImportError):raise error
        assert owned and active_stage['resumption_attempted'] and len(active_stage['handled_errors'])==1
        assert name==expected_name and type(error) is ModuleNotFoundError and error.name==name
        frames=[]
        tb=error.__traceback__
        while tb is not None and len(frames)<32:
            frames.append(dict(name=tb.tb_frame.f_code.co_name,module=tb.tb_frame.f_globals.get('__name__')))
            assert not any(tb.tb_frame.f_globals is namespace for namespace in namespaces)
            tb=tb.tb_next
        row.update(traceback_frames=frames,traceback_complete=tb is None,
                   no_feature_python_error_frames=True)
        persist()
        assert tb is None
    return onerror


def observe_resumption(iterator,finder,observer,onerror,guard_again,result,persist,capture_effects):
    stage=result['resumption']
    original_error=None
    try:
        assert sys.getprofile() is None,'Existing profile must not be replaced'
        guard_again()
        stage['resumption_attempted']=True
        result['generator_resumptions_after_first_yield']+=1
        for key in ('first_package_yield','qualified_package'):
            result[key]['generator_resumed_after_package']=True
        persist()
        guard_again()
        sys.setprofile(observer)
        info=next(iterator)
        # The expected ImportError callback removes only our own observer before
        # persisting diagnostics. No more import is attempted before next yield.
        stage['next_yield']=dict(type=type(info).__name__)
        if type(info) is pkgutil.ModuleInfo:
            stage['next_yield'].update(name=info.name,is_package=info.ispkg,
                finder_type=type(info.module_finder).__name__,finder_matches=info.module_finder is finder)
        persist()
        assert type(info) is pkgutil.ModuleInfo and info.name=='QtBluetooth' and info.ispkg is False and info.module_finder is finder
        assert len(stage['handled_errors'])==1 and stage['profile_disabled_at_error_callback']
        entries=stage['python_entries']
        assert sum(row['globals_owner']=='feature' for row in entries)==1
        assert 1<=len(entries)<=2 and all(row['entry_checks_passed'] for row in entries)
        assert len(stage['python_returns'])==len(entries) and all(row['returned_none'] for row in stage['python_returns'])
        stage['outcome']='observed_python_fallback_and_one_next_yield'
        persist()
        return info
    except BaseException as error:
        original_error=error
        stage.update(exception_type=type(error).__name__,exception_text=str(error),exception_traceback=traceback.format_exc())
        persist()
        raise
    finally:
        try:
            current=sys.getprofile()
            if current is observer:sys.setprofile(None)
            assert sys.getprofile() is None,'Unexpected profile replacement;not overwritten'
            stage['profile_restored']=True
            stage['module_additions']=capture_effects()
            persist()
            assert stage['module_additions']['complete']
        except BaseException as error:
            stage.update(finalization_error_type=type(error).__name__,original_error_preserved=original_error is not None)
            persist()
            if original_error is None:raise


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
    original_import=builtins.__import__
    original_getframe=sys._getframe
    assert type(original_import) is types.BuiltinFunctionType and original_import.__name__=='__import__' and original_import.__module__=='builtins'

    def persist():
        (out / 'native.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')

    def timeout(signum, frame):
        raise TimeoutError('Observed Qt feature/lazy import resumption deadline')

    signal.signal(signal.SIGALRM, timeout)
    try:
        signal.alarm(90)
        persist()
        prefix = load_helper('retained_qt_prefix', plan['prefix_helper'])
        context_observer, helpers = prefix.load_packet_helpers(plan)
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
        assert builtins.__import__ is original_import
        result['ordinary_import_retained_before_PySide6']=True
        persist()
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
                context_observer.capture(sys, os.environ.get('__HOUDINI_USE_QT6__'), row, os.getcwd())
            finally:
                row['capture_helper_claims'] = {key: row.pop(key, None) for key in
                    ('finders_invoked', 'target_loaders_invoked', 'Qt_imports_requested')}
                row['snapshot_point'] = ('After required parent/QtGui prefix, before extension prefix'
                    if phase == 'before' else 'After controlled package walk exhaustion;no real wrapper alias writes')
                persist()
            assert row['capture_complete']

        snapshot('before')
        meta_before, hooks_before = tuple(sys.meta_path), tuple(sys.path_hooks)
        profile_stage=result['resumption']=dict(resumption_attempted=False,next_yield_import_attempted=False,
            original_import_record=dict(type=type(original_import).__name__,name=original_import.__name__,module=original_import.__module__))
        loader_module=sys.modules.get('shibokensupport.signature.loader')
        feature_module=sys.modules.get('shibokensupport.feature')
        profile_stage['callback_modules_present']=dict(loader=loader_module is not None,feature=feature_module is not None)
        persist()
        assert type(loader_module) is types.ModuleType and type(feature_module) is types.ModuleType
        loader_globals,feature_globals=vars(loader_module),vars(feature_module)
        assert loader_globals['feature'] is feature_module
        observer_box={}
        phase_box=dict(stage=profile_stage,name='QtAsyncio')
        onerror=make_import_error_callback(profile_stage,observer_box,(loader_globals,feature_globals),persist,phase_box=phase_box)
        iterator = pkgutil.walk_packages(paths,onerror=onerror)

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
        cache_recheck=None
        def resolution_guards():
            nonlocal cache_recheck
            actual_paths,actual_cache=sys.path,sys.path_importer_cache
            unchanged=guard_resolution_paths(actual_paths,actual_cache,os.getcwd(),expected_loaders,zipimport.zipimporter,result,persist)
            def recheck():
                assert sys.path is actual_paths and sys.path_importer_cache is actual_cache
                unchanged()
            cache_recheck=recheck
            util=importlib.util
            bootstrap=importlib._bootstrap
            facts=dict(
                find_spec_code_matches=type(util.find_spec) is types.FunctionType and hashlib.sha256(util.find_spec.__code__.co_code).hexdigest()==plan['resolution_code_sha256']['find_spec'],
                find_spec_globals_match=type(util.find_spec) is types.FunctionType and util.find_spec.__globals__ is vars(util),
                inner_find_spec_identity=vars(util).get('_find_spec') is bootstrap._find_spec,
                inner_find_spec_code_matches=type(bootstrap._find_spec) is types.FunctionType and hashlib.sha256(bootstrap._find_spec.__code__.co_code).hexdigest()==plan['resolution_code_sha256']['_find_spec'],
                meta_path_matches=tuple(sys.meta_path)==(machinery.BuiltinImporter,machinery.FrozenImporter,machinery.PathFinder),
                path_hook_identities_match=len(sys.path_hooks)==len(hooks_before) and all(a is b for a,b in zip(sys.path_hooks,hooks_before)),
                finder_loaders_match=finder._loaders==expected_loaders,
                hook_closure_matches=type(hook.__closure__) is tuple and len(hook.__closure__)==2 and hook.__closure__[0].cell_contents is machinery.FileFinder and hook.__closure__[1].cell_contents==loaders,
                hook_code_matches=hashlib.sha256(hook.__code__.co_code).hexdigest()==plan['file_finder_hook_code_sha256'],
                unqualified_module_absent='QtAsyncio' not in sys.modules)
            facts['passed']=all(facts.values())
            facts['observed_builtin_import']=dict(type=type(builtins.__import__).__name__,name=getattr(builtins.__import__,'__name__',None),module=getattr(builtins.__import__,'__module__',None),limit='Observed only;no builtin hook execution or delegation acceptance in this candidate.')
            return facts
        def before_lookup():
            assert cache_recheck is not None
            cache_recheck()
        observe_resolution(importlib.util.find_spec,resolution_guards,result,persist,capture_lookup_additions,before_lookup)
        assert not prefix.forbidden(sys.modules)
        assert result['unqualified_resolution']['spec_present'] is False
        for module_name in ('ctypes','_ctypes'):
            module=sys.modules[module_name]
            path=Path(vars(module)['__file__']).resolve()
            actual=dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            profile_stage.setdefault('tool_providers',{})[module_name]=actual
            persist()
            assert actual==plan['tool_providers'][module_name]
        bind_native_hook(original_import,builtins,plan['native_hook'],profile_stage,persist)
        current_hook=builtins.__import__
        retained_lazy=vars(builtins)['__orig_import__']
        feature_function=feature_globals['feature_import']
        assert type(feature_function) is types.FunctionType and feature_function.__globals__ is feature_globals
        assert code_digest(feature_function.__code__)==plan['callback_codes']['feature']
        assert type(feature_globals['pyside_feature_dict']) is dict
        post_paths,post_cache=sys.path,sys.path_importer_cache
        post_guard=profile_stage['post_resolution_path_cache']={}
        post_recheck=guard_resolution_paths(post_paths,post_cache,os.getcwd(),expected_loaders,
            zipimport.zipimporter,dict(unqualified_resolution=post_guard),persist)
        def guard_again():
            assert sys.path is post_paths and sys.path_importer_cache is post_cache
            post_recheck()
            assert tuple(sys.meta_path)==meta_before and tuple(sys.path_hooks)==hooks_before
            assert builtins.__import__ is current_hook and vars(builtins).get('__feature_import__') is current_hook
            assert vars(builtins).get('__orig_import__') is retained_lazy and sys._getframe is original_getframe
            assert sys.modules['shibokensupport.signature.loader'] is loader_module
            assert sys.modules['shibokensupport.feature'] is feature_module
        observer=make_entry_observer(profile_stage,loader_globals,feature_globals,plan['callback_codes'],
            {pkgutil.walk_packages.__code__,pkgutil.iter_modules.__code__,importlib._bootstrap._find_and_load.__code__,onerror.__code__},
            pkgutil.walk_packages.__code__,persist)
        observer_box['observer']=observer
        names_before_resumption=set(sys.modules)
        assert all(type(n) is str for n in names_before_resumption)
        def capture_resumption_additions():
            added=set(sys.modules)-names_before_resumption
            names=sorted(n for n in added if type(n) is str)
            return dict(count=len(added),names=[n[:256] for n in names[:256]],nonstring_key_count=len(added)-len(names),
                complete=len(names)==len(added) and len(added)<=256 and all(len(n)<=256 for n in names))
        current_info=observe_resumption(iterator,finder,observer,onerror,guard_again,result,persist,capture_resumption_additions)
        result['resumption']['next_yield_import_attempted_scope']='Setup step only;later segment requests recorded separately.'
        result['resumption']['next_yield_import_attempted_by_later_segment']=False
        segment=load_helper('remaining_extension_segment',plan['segment_helper'])
        guard_attempts=result['segment_guard_attempts']=[]
        guard_snapshots=result['segment_guard_snapshots']={}
        def segment_guard():
            # Imports may legitimately add applicable cache entries. Re-snapshot
            # and immediately verify each boundary rather than freeze pre-import state.
            assert tuple(sys.meta_path)==meta_before and tuple(sys.path_hooks)==hooks_before
            assert builtins.__import__ is current_hook and vars(builtins).get('__feature_import__') is current_hook
            assert vars(builtins).get('__orig_import__') is retained_lazy and sys._getframe is original_getframe
            assert sys.modules['shibokensupport.signature.loader'] is loader_module
            assert sys.modules['shibokensupport.feature'] is feature_module
            assert finder._loaders==expected_loaders
            assert len(guard_attempts)<4*(len(plan['remaining_extension_metadata'])+len(plan['remaining_metadata_modules'])+len(plan['tail_packages']))+8
            attempt=dict(index=len(guard_attempts),path_cache={},identity_recheck_passed=False)
            guard_attempts.append(attempt)
            persist()
            actual_paths,actual_cache=sys.path,sys.path_importer_cache
            scratch=attempt['path_cache']
            recheck=guard_resolution_paths(actual_paths,actual_cache,os.getcwd(),expected_loaders,
                zipimport.zipimporter,dict(unqualified_resolution=scratch),persist)
            assert sys.path is actual_paths and sys.path_importer_cache is actual_cache
            recheck()
            attempt['identity_recheck_passed']=True
            # Retain exact full snapshots once per distinct observed state; keep
            # the bounded sequence of checks without repeated loader arrays.
            digest=hashlib.sha256(json.dumps(scratch,sort_keys=True).encode()).hexdigest()
            guard_snapshots.setdefault(digest,scratch)
            attempt['path_cache_snapshot_sha256']=digest
            del attempt['path_cache']
            persist()
        metadata_info=segment.observe_segment(current_info,iterator,plan['remaining_extension_metadata'],
            '_config',finder,sys.modules,resolve_provider,importlib.import_module,verify_module,
            segment_guard,result,persist,fence_is_package=False)
        def resolve_metadata(info,qualified,stage):
            loaded_before[qualified]=sys.modules.get(qualified)
            stages_by_name[qualified]=stage
            record=stage['effective_resolution']={}
            record['finder_matches']=info.module_finder is finder
            persist()
            assert record['finder_matches'] and info.ispkg is False
            spec=importlib.util.find_spec(qualified)
            record['spec_present']=spec is not None
            if spec is not None:
                record['loader_type']=type(spec.loader).__name__
                record['origin']=spec.origin if type(spec.origin) is str else None
            persist()
            assert spec is not None and type(spec.loader) is machinery.SourceFileLoader
            pin=plan['metadata_providers'][qualified]
            assert record['origin']==pin['path']
            actual=dict(path=str(Path(spec.origin).resolve()),sha256=hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest())
            record['provider']=actual
            persist()
            assert actual==pin
            return actual
        tail_info=segment.observe_segment(metadata_info,iterator,plan['remaining_metadata_modules'],
            'scripts',finder,sys.modules,resolve_metadata,importlib.import_module,verify_module,
            segment_guard,result,persist,result_key='python_metadata_segment')
        tail=load_helper('qt_package_tail_observer',plan['tail_helper'])
        retained_voidptr=None
        def tail_guard():
            segment_guard()
            util=importlib.util
            bootstrap=importlib._bootstrap
            assert type(util.find_spec) is types.FunctionType and util.find_spec.__globals__ is vars(util)
            assert hashlib.sha256(util.find_spec.__code__.co_code).hexdigest()==plan['resolution_code_sha256']['find_spec']
            assert vars(util).get('_find_spec') is bootstrap._find_spec
            assert type(bootstrap._find_spec) is types.FunctionType
            assert hashlib.sha256(bootstrap._find_spec.__code__.co_code).hexdigest()==plan['resolution_code_sha256']['_find_spec']
        def resolve_tail_package(info,qualified,stage):
            nonlocal retained_voidptr
            record=stage['effective_resolution']={}
            record['finder_matches']=info.module_finder is finder
            persist()
            assert record['finder_matches'] and info.ispkg is True
            spec=importlib.util.find_spec(qualified)
            record['spec_present']=spec is not None
            if spec is not None:
                record.update(loader_type=type(spec.loader).__name__,origin=spec.origin if type(spec.origin) is str else None,
                    submodule_search_locations=list(spec.submodule_search_locations) if type(spec.submodule_search_locations) is list else None)
            persist()
            assert spec is not None and type(spec.loader) is machinery.SourceFileLoader
            pin=plan['tail_package_providers'][qualified]
            assert record['origin']==pin['path'] and record['submodule_search_locations']==[str(Path(pin['path']).parent)]
            actual=dict(path=str(Path(spec.origin).resolve()),sha256=hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest())
            record['provider']=actual
            persist()
            assert actual==pin
            if qualified=='PySide6.support':
                retained_voidptr=tail.retain_voidptr(sys.modules,plan['binding_providers']['shiboken6.Shiboken'],
                    lambda name,pin:prefix.verify_provider(sys,name,pin),prefix.namespace,
                    stage.setdefault('VoidPtr_before_import',{}),persist)
            return actual
        def verify_tail_module(qualified,pin,module,stage):
            actual,passed=prefix.verify_provider(sys,qualified,pin)
            if qualified=='PySide6.support':
                passed=passed and tail.verify_voidptr(sys.modules,module,retained_voidptr,
                    plan['binding_providers']['shiboken6.Shiboken'],
                    lambda name,pin:prefix.verify_provider(sys,name,pin),prefix.namespace,
                    stage.setdefault('VoidPtr_after_import',{}),persist)
            return actual,passed
        def resume_tail(iterator,name,wanted,stage):
            phase_box.update(stage=stage,name=name)
            next_observer=make_entry_observer(stage,loader_globals,feature_globals,plan['callback_codes'],
                {pkgutil.walk_packages.__code__,pkgutil.iter_modules.__code__,importlib._bootstrap._find_and_load.__code__,onerror.__code__},
                pkgutil.walk_packages.__code__,persist,expected_name=name)
            observer_box['observer']=next_observer
            names_before=set(sys.modules)
            def effects():
                added=set(sys.modules)-names_before
                names=sorted(n for n in added if type(n) is str)
                return dict(count=len(added),names=[n[:256] for n in names[:1024]],
                    complete=len(added)==len(names) and len(names)<=1024 and all(len(n)<=256 for n in names))
            return tail.resume_profiled(iterator,wanted,finder,next_observer,tail_guard,result,persist,stage,effects)
        tail.observe_tail(tail_info,iterator,plan['tail_packages'],finder,sys.modules,
            resolve_tail_package,importlib.import_module,verify_tail_module,tail_guard,
            importlib.util.find_spec,resume_tail,result,persist)
        result['wrapper_modules_present_after_segment']={name:name in sys.modules for name in ('hutil.PySide','houpythonportion.qt')}
        persist()
        assert not any(result['wrapper_modules_present_after_segment'].values())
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
                      limit='One actual trusted SDK feature/lazy-hook resumption with source-bound Python-entry observations. Profiler doesnot identify opaque Ccallback slots or prove absence of native effects. No private slot reads. Controlled prefix omits wrapperaliases/globals;not normalwrapper completion,GUI/appstate or fullinventory proof. Remaining extensions and two metadata imports are setup;two final package imports/fallbacks reach actual walker exhaustion. QtWebView explicitly skipped. Transitive imports and native effects are not excluded. Prefix replay earns no owner/typing/usagecredit.')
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
