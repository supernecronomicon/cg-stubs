"""Check the unchanged, configured PySide6 compatibility initializer as one unit."""
from pathlib import Path
import hashlib,importlib.util,importlib.machinery as machinery,json,os,resource,signal,sys,traceback,types,zipimport

def load(name,pin):
    f=Path(pin['path']);assert hashlib.sha256(f.read_bytes()).hexdigest()==pin['sha256']
    spec=importlib.util.spec_from_file_location(name,f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def capture_partial(modules,before,result,persist):
    names=set(modules)-before;strings=sorted(n for n in names if type(n) is str)
    result['module_additions']=dict(count=len(names),names=[n[:256] for n in strings[:256]],complete=len(strings)==len(names) and len(names)<=256 and all(len(n)<=256 for n in strings))
    selected=sorted(n for n in modules if type(n) is str and (n=='hutil.Qt' or n.startswith('hutil.Qt.') or n=='Qt.QtCompat'))
    result['partial_aliases']=[];persist()
    assert len(selected)<=64
    for name in selected:
        value=modules[name];result['partial_aliases'].append(dict(name=name,type=type(value).__name__))
        persist()
    assert result['module_additions']['complete']

def bounded_text(value):
    """Never stringify, compare or serialize an unexpected native return object."""
    return dict(type=type(value).__name__,value=value[:128] if type(value) is str else None,
        length=len(value) if type(value) is str else None,truncated=type(value) is str and len(value)>128)


def bind_version_export(module,result,persist):
    fields=types.ModuleType.__dict__['__dict__'].__get__(module);value=fields.get('qVersion')
    row=dict(present='qVersion' in fields,type=type(value).__name__);result['qVersion_before_use']=row;persist()
    assert type(value) is types.BuiltinFunctionType
    row.update(name=bounded_text(value.__name__),module=bounded_text(value.__module__),
        self_is_core=value.__self__ is module,self_is_none=value.__self__ is None)
    persist()
    assert value.__name__=='qVersion' and value.__module__=='PySide6.QtCore' and (row['self_is_core'] or row['self_is_none'])
    row['bound_before_shim_request']=True;persist();return value


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out,pp=map(Path,sys.argv[1:3]);plan=json.loads(pp.read_text())
    result=dict(complete=False,observations=[],measurement_only=True,newly_typed_delta=0,existing_signature_improvements=0,new_public_unique_owners=0,native_usage_delta=0,installed_usage_delta=0,shim_import_attempted=False,shim_import_returned=False)
    parent=before=contexts=pdg=None
    def persist():(out/'native.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    def deadline(signum,frame):raise TimeoutError('Configured Qt compatibility initializer deadline')
    persist()
    try:
        # Reuse the exact accepted normal-wrapper recipe as setup, in this same
        # one owned child. Its raw result has a separate output path and no credit.
        setup=load('accepted_normal_wrapper_recipe',plan['setup_recipe']);setup_out=out/'normal-wrapper-setup';setup_out.mkdir()
        argv=sys.argv
        try:
            sys.argv=[str(Path(plan['setup_recipe']['path'])),str(setup_out),str(pp)]
            setup.main()
        finally:
            sys.argv=argv
            if (setup_out/'native.json').exists():
                result['setup_result_file']=str(setup_out/'native.json');result['setup_result_sha256']=hashlib.sha256((setup_out/'native.json').read_bytes()).hexdigest();persist()
        assert json.loads((setup_out/'native.json').read_text())['complete']
        signal.signal(signal.SIGALRM,deadline);signal.alarm(90)
        prefix=load('shim_prefix_helpers',plan['prefix_helper']);observer,helpers=prefix.load_packet_helpers(plan)
        guards=load('shim_resolution_guards',plan['guard_helper'])
        import hou,pdg
        assert os.environ.get('HOUDINI_QT_PREFERRED_BINDING')=='PySide6'
        assert sorted(os.sched_getaffinity(0))==[2,3] and not hou.isUIAvailable() and hou.applicationVersion()==(22,0,508)
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        result.update(binding_configuration='PySide6',snapshots={},preconditions=[],providers={})
        for name in ('hutil.Qt','Qt.QtCompat','QtSiteConfig','houpythonportion.qt'):
            result['preconditions'].append(dict(name=name,present=name in sys.modules));persist();assert name not in sys.modules
        meta=tuple(sys.meta_path);hooks=tuple(sys.path_hooks);path=tuple(sys.path)
        assert meta==(machinery.BuiltinImporter,machinery.FrozenImporter,machinery.PathFinder)
        assert len(hooks)==2 and hooks[0] is zipimport.zipimporter
        hook=hooks[1];assert type(hook) is types.FunctionType and hook.__code__.co_filename=='<frozen importlib._bootstrap_external>'
        assert hashlib.sha256(hook.__code__.co_code).hexdigest()==plan['file_finder_hook_code_sha256']
        loaders=((machinery.ExtensionFileLoader,machinery.EXTENSION_SUFFIXES),(machinery.SourceFileLoader,machinery.SOURCE_SUFFIXES),(machinery.SourcelessFileLoader,machinery.BYTECODE_SUFFIXES))
        assert hook.__closure__[0].cell_contents is machinery.FileFinder and hook.__closure__[1].cell_contents==loaders
        expected=[(s,l) for l,suffixes in loaders for s in suffixes]
        result['resolution_checks']=[];result['unqualified_resolution']={}
        for name in ['QtSiteConfig',*plan['common_module_names'],'PySide6.QtX11Extras','PySide6.QtXmlPatterns','PySide6.shiboken6']:
            row=dict(name=name,module_present=name in sys.modules);result['resolution_checks'].append(row);persist();assert not row['module_present']
            guards.guard_resolution_paths(sys.path,sys.path_importer_cache,os.getcwd(),expected,zipimport.zipimporter,result,persist)
            spec=importlib.util.find_spec(name);row.update(spec_present=spec is not None,origin=spec.origin if spec and type(spec.origin) is str else None);persist();assert spec is None
            guards.guard_resolution_paths(sys.path,sys.path_importer_cache,os.getcwd(),expected,zipimport.zipimporter,result,persist)
        spec=importlib.util.find_spec('hutil.Qt');pin=plan['shim_provider'];result['shim_resolution']=dict(origin=spec.origin if spec else None,loader_type=type(spec.loader).__name__ if spec else None);persist()
        assert spec and type(spec.loader) is machinery.SourceFileLoader and spec.origin==pin['path'] and hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest()==pin['sha256']
        for name,pin in plan['shim_input_providers'].items():
            actual,passed=prefix.verify_provider(sys,name,pin);result['providers'][name]=dict(actual=actual,passed=passed);persist();assert passed
        raw={name:sys.modules['PySide6.'+name] for name in plan['common_accepted_modules']}
        retained_qversion=bind_version_export(raw['QtCore'],result,persist)
        def snapshot(phase):
            row={};result['snapshots'][phase]=row;persist()
            try:observer.capture(sys,os.environ.get('__HOUDINI_USE_QT6__'),row,os.getcwd())
            finally:
                row['capture_helper_claims']={k:row.pop(k,None) for k in ('finders_invoked','target_loaders_invoked','Qt_imports_requested')};row['snapshot_point']='Configured compatibility initializer '+phase;persist()
            assert row['capture_complete']
        snapshot('before');names_before=set(sys.modules)
        def check(module):
            assert sys.modules.get('hutil.Qt') is module
            actual,passed=prefix.verify_provider(sys,'hutil.Qt',plan['shim_provider']);result['shim_provider']=dict(actual=actual,passed=passed);persist();assert passed
            fields=prefix.namespace(module)
            binding=fields.get('__binding__');binding_version=fields.get('__binding_version__');qt_version=fields.get('__qt_version__')
            result['version_observations']={k:bounded_text(v) for k,v in (('binding',binding),('binding_version',binding_version),('qt_version',qt_version))};persist()
            expected_binding_version=prefix.namespace(sys.modules['PySide6']).get('__version__')
            assert type(binding) is str and binding=='PySide6' and type(binding_version) is str and type(expected_binding_version) is str and binding_version==expected_binding_version and type(qt_version) is str and qt_version and len(qt_version)<=128
            result.update(binding=binding,binding_version=binding_version,qt_version=qt_version,
                qVersion_export_retained_after=prefix.namespace(raw['QtCore']).get('qVersion') is retained_qversion)
            persist();assert result['qVersion_export_retained_after']
            assert fields.get('QT_PREFERRED_BINDING')=='PySide6' and fields.get('IsPySide6') is True
            result['common_modules']=[]
            for name,original in raw.items():
                shim=fields.get(name);row=dict(name=name,raw_identity=fields.get('_'+name) is original,module_type=type(shim).__name__,registered_identity=shim is sys.modules.get('hutil.Qt.'+name));result['common_modules'].append(row);persist()
                assert row['raw_identity'] and type(shim) is types.ModuleType and row['registered_identity']
            result['optional_modules_absent']={n:('_'+n not in fields and n not in fields and 'PySide6.'+n not in sys.modules and n not in sys.modules) for n in ('QtX11Extras','QtXmlPatterns')};persist();assert all(result['optional_modules_absent'].values())
            compat=fields.get('QtCompat');result['compat_module_identity']=compat is sys.modules.get('Qt.QtCompat') and type(compat) is types.ModuleType
            result['shiboken_extra_identity']=fields.get('_shiboken6') is sys.modules.get('shiboken6');persist();assert result['compat_module_identity'] and result['shiboken_extra_identity']
            result['selected_member_identities']={}
            for name,member in (('QtCore','QObject'),('QtGui','QColor'),('QtWidgets','QWidget')):
                passed=prefix.namespace(fields[name]).get(member) is prefix.namespace(raw[name]).get(member) and member in prefix.namespace(raw[name]);result['selected_member_identities'][name+'.'+member]=passed;persist();assert passed
            result['compatibility_classes']={}
            for name in ('QWidget','QHeaderView','QFileDialog'):
                cls=prefix.namespace(compat).get(name);row=dict(is_python_class=type(cls) is type);result['compatibility_classes'][name]=row;persist();assert row['is_python_class']
                own=type.__dict__['__dict__'].__get__(cls);row['stored_members']=sorted(n for n in own if not n.startswith('__'));persist();assert row['stored_members']==plan['compatibility_class_members'][name]
            result['configuration_absent_after']='QtSiteConfig' not in sys.modules
            result['unrequested_public_module_absent']='houpythonportion.qt' not in sys.modules
            result['deferred_absent']='PySide6.QtWebView' not in sys.modules
            result['selected_comparison']=dict(sys_path_unchanged=tuple(sys.path)==path,meta_path_identity_unchanged=len(sys.meta_path)==len(meta) and all(a is b for a,b in zip(sys.meta_path,meta)),path_hook_identity_unchanged=len(sys.path_hooks)==len(hooks) and all(a is b for a,b in zip(sys.path_hooks,hooks)))
            persist();assert result['configuration_absent_after'] and result['unrequested_public_module_absent'] and result['deferred_absent'] and all(result['selected_comparison'].values())
            snapshot('after')
        setup.run_wrapper(lambda:importlib.import_module('hutil.Qt'),check,lambda:capture_partial(sys.modules,names_before,result,persist),result,persist)
        result.update(complete=True,configured_compatibility_initializer_observed=True,limit='Configured PySide6-only shim initializer,not all binding/site configurations or publichou.qt/GUI/inventory completion. Active source reads qApp and calls qVersion;no absence-of-application-state-access claim. No widget/application/window/event-loop or stored compatibility function was requested. Native/transitive effects remain possible;setup earns no credit.')
        persist()
    except BaseException as error:
        result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc());persist()
    finally:
        result['shim_import_attempted']=result.pop('normal_wrapper_import_attempted',result['shim_import_attempted'])
        result['shim_import_returned']=result.pop('normal_wrapper_import_returned',result['shim_import_returned'])
        signal.alarm(0)
        if 'helpers' in locals():
            try:helpers.preserve(result,parent,before,contexts,pdg)
            except BaseException as error:result.update(complete=False,finalization_error_type=type(error).__name__,finalization_traceback=traceback.format_exc())
        else:result.update(complete=False,cleanup_limit='Failure during reused normal-wrapper setup;see separately retained setup result.')
        persist()
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
