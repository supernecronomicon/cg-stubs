"""Import the unchanged normal wrapper; inspect its complete stored alias set."""
from pathlib import Path
import builtins,hashlib,importlib.util,importlib.machinery as machinery,json,os,resource,signal,sys,traceback,types,zipimport

def load(name,pin):
    p=Path(pin['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256']
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def check_aliases(fields,modules,pins,verify,rows,persist):
    """Only stored module fields; never trigger lazy exports."""
    for name,pin in pins.items():
        qualified='PySide6.'+name;alias='hutil.PySide.'+name
        module=modules.get(qualified)
        row=dict(name=name,present=qualified in modules,namespace_identity=fields.get(name) is module,
            registered_identity=modules.get(alias) is module,alias_present=alias in modules)
        rows.append(row);persist()
        assert module is not None and row['present'] and row['namespace_identity'] and row['registered_identity'] and row['alias_present']
        actual,passed=verify(qualified,pin);row.update(actual_provider=actual,provider_matches=passed);persist();assert passed
    return rows

def capture_registration(modules,names_before,result,persist):
    """Retain partial alias writes even if import removed its failing module."""
    added=set(modules)-names_before
    strings=sorted(n for n in added if type(n) is str)
    result['module_additions_capture']=dict(count=len(added),names=[n[:256] for n in strings[:512]],
        complete=len(strings)==len(added) and len(added)<=512 and all(len(n)<=256 for n in strings))
    names=sorted(n for n in modules if type(n) is str and n.startswith('hutil.PySide.'))
    result['partial_registered_aliases']=[]
    wrapper=modules.get('hutil.PySide');fields={}
    if isinstance(wrapper,types.ModuleType):fields=types.ModuleType.__dict__['__dict__'].__get__(wrapper)
    result['wrapper_present_at_capture']='hutil.PySide' in modules
    result['registered_alias_capture_complete']=len(names)<=128 and all(len(n)<=256 for n in names)
    persist()
    for name in names[:128]:
        module=modules[name];suffix=name[len('hutil.PySide.'):]
        record=dict(alias=name[:256],qualified_present='PySide6.'+suffix in modules,
            qualified_identity=module is modules.get('PySide6.'+suffix),
            wrapper_global_present=suffix in fields,wrapper_global_identity=fields.get(suffix) is module)
        result['partial_registered_aliases'].append(record);persist()
    assert result['module_additions_capture']['complete'] and result['registered_alias_capture_complete']


def run_wrapper(importer,check,capture,result,persist):
    original_error=None
    try:
        result['normal_wrapper_import_attempted']=True;persist()
        wrapper=importer();result['normal_wrapper_import_returned']=True;persist()
        check(wrapper)
    except BaseException as error:
        original_error=error
        raise
    finally:
        try:capture()
        except BaseException as error:
            result.update(partial_capture_error_type=type(error).__name__,original_error_preserved=original_error is not None);persist()
            if original_error is None:raise


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out,pp=map(Path,sys.argv[1:3]);plan=json.loads(pp.read_text())
    result=dict(complete=False,measurement_only=True,observations=[],newly_typed_delta=0,existing_signature_improvements=0,
        new_public_unique_owners=0,native_usage_delta=0,installed_usage_delta=0,normal_wrapper_import_attempted=False,
        normal_wrapper_import_returned=False,public_hou_qt_registration_observed=False)
    parent=before=contexts=pdg=None
    def persist():(out/'native.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    def deadline(signum,frame):raise TimeoutError('Normal Qt wrapper registration deadline')
    signal.signal(signal.SIGALRM,deadline)
    try:
        signal.alarm(90);persist()
        prefix=load('accepted_qt_prefix',plan['prefix_helper']);observer,helpers=prefix.load_packet_helpers(plan)
        guards=load('accepted_qt_import_guards',plan['guard_helper'])
        import hou,pdg,pkgutil
        assert sys.platform=='linux' and os.environ.get('__HOUDINI_USE_QT6__')=='1'
        assert hou.applicationVersion()==(22,0,508) and not hou.isUIAvailable() and sorted(os.sched_getaffinity(0))==[2,3]
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        result.update(runtime_version=hou.applicationVersionString(),affinity=[2,3],snapshots={},providers={})
        for name,pin in plan['providers'].items():
            actual,passed=prefix.verify_provider(sys,name,pin);result['providers'][name]=dict(actual=actual,passed=passed);persist();assert passed
        prohibited=('hutil.PySide','hutil.Qt','houpythonportion.qt','PySide6.QtWebView')
        result['prohibited_modules_before']={n:n in sys.modules for n in prohibited};persist();assert not any(result['prohibited_modules_before'].values())
        assert type(builtins.__import__) is types.BuiltinFunctionType and builtins.__import__.__name__=='__import__'
        ordinary=builtins.__import__
        meta=tuple(sys.meta_path);hooks=tuple(sys.path_hooks);path=tuple(sys.path)
        assert meta==(machinery.BuiltinImporter,machinery.FrozenImporter,machinery.PathFinder)
        assert len(hooks)==2 and hooks[0] is zipimport.zipimporter
        hook=hooks[1];assert type(hook) is types.FunctionType and hook.__code__.co_filename=='<frozen importlib._bootstrap_external>'
        assert hashlib.sha256(hook.__code__.co_code).hexdigest()==plan['file_finder_hook_code_sha256']
        loaders=((machinery.ExtensionFileLoader,machinery.EXTENSION_SUFFIXES),(machinery.SourceFileLoader,machinery.SOURCE_SUFFIXES),(machinery.SourcelessFileLoader,machinery.BYTECODE_SUFFIXES))
        assert type(hook.__closure__) is tuple and len(hook.__closure__)==2
        assert hook.__closure__[0].cell_contents is machinery.FileFinder and hook.__closure__[1].cell_contents==loaders
        expected=[(s,l) for l,suffixes in loaders for s in suffixes]
        result['unqualified_resolution']={};result['package_lookup_preconditions']=[]
        # Fresh guard for every lookup; earlier standard lookups may populate cache.
        for name in ('QtAsyncio','scripts','support'):
            recheck=guards.guard_resolution_paths(sys.path,sys.path_importer_cache,os.getcwd(),expected,zipimport.zipimporter,result,persist)
            row=dict(name=name,module_present=name in sys.modules);result['package_lookup_preconditions'].append(row);persist();assert not row['module_present']
            spec=importlib.util.find_spec(name);row.update(spec_present=spec is not None,origin=spec.origin if spec and type(spec.origin) is str else None)
            persist();assert spec is None
            # A lookup may populate an absent cache entry; require the path/hook
            # contracts again rather than falsely asserting no cache mutation.
            guards.guard_resolution_paths(sys.path,sys.path_importer_cache,os.getcwd(),expected,zipimport.zipimporter,result,persist)
        assert tuple(sys.meta_path)==meta and tuple(sys.path_hooks)==hooks and tuple(sys.path)==path
        def snapshot(phase):
            row={};result['snapshots'][phase]=row;persist()
            try:observer.capture(sys,os.environ.get('__HOUDINI_USE_QT6__'),row,os.getcwd())
            finally:
                row['capture_helper_claims']={k:row.pop(k,None) for k in ('finders_invoked','target_loaders_invoked','Qt_imports_requested')}
                row['snapshot_point']='Before normal wrapper import' if phase=='before' else 'After normal wrapper import/alias checks'
                persist()
            assert row['capture_complete']
        # Resolve the two public-route source packages before their initializers.
        import hutil
        actual,passed=prefix.verify_provider(sys,'hutil',plan['wrapper_providers']['hutil'])
        result['providers']['hutil']=dict(actual=actual,passed=passed);persist();assert passed
        result['source_resolution_preconditions']={}
        for name in ('PySide6','hutil.PySide'):
            spec=importlib.util.find_spec(name);pin=plan['source_package_providers'][name]
            row=dict(present=spec is not None,origin=spec.origin if spec else None,loader_type=type(spec.loader).__name__ if spec else None,
                package_path=list(spec.submodule_search_locations) if spec and type(spec.submodule_search_locations) is list else None)
            result['source_resolution_preconditions'][name]=row;persist()
            assert spec is not None and type(spec.loader) is machinery.SourceFileLoader and row['origin']==pin['path'] and row['package_path']==[str(Path(pin['path']).parent)]
            assert hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest()==pin['sha256']
        root=Path(plan['source_package_providers']['PySide6']['path']).parent
        result['binding_directory_entries']=sorted(p.name for p in root.iterdir())
        persist();assert result['binding_directory_entries']==plan['binding_directory_entries']
        snapshot('before');names_before=set(sys.modules)
        result['qt_modules_preloaded']={n:'PySide6.'+n in sys.modules for n in plan['aliases']};persist()
        # This is the actual unchanged SDK initializer and its default walker.
        def check_wrapper(wrapper):
            assert sys.modules.get('hutil.PySide') is wrapper
            fields=prefix.namespace(wrapper)
            result['wrapper_identity']=True
            for name,pin in plan['wrapper_providers'].items():
                actual,passed=prefix.verify_provider(sys,name,pin);result['providers'][name]=dict(actual=actual,passed=passed);persist();assert passed
            result['qt6_branch']=fields.get('isQt6') is True
            result['empty_all']=type(fields.get('__all__')) is list and not fields['__all__']
            result['deferred_exact']=fields.get('_deferred_submodules')==('QtWebView',)
            result['parent_identity']=fields.get('_internal_pyside') is sys.modules.get('PySide6')
            persist();assert all(result[k] for k in ('qt6_branch','empty_all','deferred_exact','parent_identity'))
            result['aliases']=[];persist()
            check_aliases(fields,sys.modules,plan['aliases'],lambda n,p:prefix.verify_provider(sys,n,p),result['aliases'],persist)
            gui=prefix.namespace(sys.modules['PySide6.QtGui'])
            result['action_identities']={n:fields.get(n) is gui.get(n) and gui.get(n) is not None for n in ('QAction','QActionGroup')};persist();assert all(result['action_identities'].values())
            result['prohibited_modules_after']={n:n in sys.modules for n in ('hutil.Qt','houpythonportion.qt','PySide6.QtWebView','hutil.PySide.QtWebView')}
            result['deferred_global_absent']='QtWebView' not in fields;persist();assert not any(result['prohibited_modules_after'].values()) and result['deferred_global_absent']
            result['selected_comparison']=dict(sys_path_unchanged=tuple(sys.path)==path,
                meta_path_live_identities_unchanged=len(sys.meta_path)==len(meta) and all(a is b for a,b in zip(sys.meta_path,meta)),
                path_hooks_live_identities_unchanged=len(sys.path_hooks)==len(hooks) and all(a is b for a,b in zip(sys.path_hooks,hooks)))
            persist();assert all(result['selected_comparison'].values())
            snapshot('after')
        run_wrapper(lambda:importlib.import_module('hutil.PySide'),check_wrapper,
            lambda:capture_registration(sys.modules,names_before,result,persist),result,persist)
        result.update(complete=True,normal_wrapper_registration_observed=True,
            limit='Normal unchanged wrapper import/selected aliases only. No hutil.Qt/publichou.qt registration,GUIreadiness,uniqueownerdenominator,newtypingorusageproof. Native feature/lazy slots remain trustedSDKstate;transient/transitive initializer effects not excluded. No constructors/deferredexports requested.')
        persist()
    except BaseException as error:
        result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc());persist()
    finally:
        signal.alarm(0)
        if 'helpers' in locals():
            try:helpers.preserve(result,parent,before,contexts,pdg)
            except BaseException as error:result.update(complete=False,finalization_error_type=type(error).__name__,finalization_traceback=traceback.format_exc())
        else:result.update(complete=False,cleanup_preserved_scene=False,cleanup_preserved_contexts=False)
        persist()
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
