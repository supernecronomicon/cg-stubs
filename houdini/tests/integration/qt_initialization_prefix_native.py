"""Observe only the real Qt6 parent/QtGui prefix before ordinary package discovery."""
from pathlib import Path
import hashlib,importlib.util,json,os,resource,signal,sys,traceback,types
TARGET_NAMES=('QtAsyncio','scripts','support')
FORBIDDEN=('hutil.PySide','houpythonportion.qt','PySide6.QtWidgets')

def namespace(module):
    assert isinstance(module,types.ModuleType)
    fields=types.ModuleType.__dict__['__dict__'].__get__(module)
    assert isinstance(fields,dict)
    return fields

def forbidden(modules):
    return sorted(name for name in modules if any(name==p or name.startswith(p+'.')for p in FORBIDDEN))

def verify_provider(runtime,name,pin):
    module=runtime.modules[name];fields=namespace(module);file=dict.get(fields,'__file__');assert type(file)is str
    actual={'path':str(Path(file).resolve()),'sha256':hashlib.sha256(Path(file).read_bytes()).hexdigest()}
    return actual,actual==pin

def stored_parent_path(runtime,record):
    value=dict.get(namespace(runtime.modules['PySide6']),'__path__');record.update(resolved=False,container='list'if type(value)is list else'tuple'if type(value)is tuple else'unresolved',limit='Stored bounded package path only; no finder invocation or custom iterable dispatch.')
    if type(value)in(list,tuple)and len(value)<=256 and all(type(p)is str and len(p)<=4096 for p in value):record.update(resolved=True,path=list(value))
    return record

def snapshot(runtime,observer,result,phase,persist):
    row={};result['snapshots'][phase]=row;persist()
    try:observer.capture(runtime,os.environ.get('__HOUDINI_USE_QT6__'),row,os.getcwd())
    finally:
        row['capture_helper_claims']={key:row.pop(key,None)for key in('finders_invoked','target_loaders_invoked','Qt_imports_requested')}
        row.update(snapshot_point='After SDK baseline, '+('before explicit Qt prefix imports'if phase=='before'else'immediately after only parent/QtGui prefix; before instance sample'),process_requested_prefix_imports=phase!='before',capture_helper_invokes_target_loaders=False)
        persist()
    assert row['capture_complete']
    return row

def exercise(runtime,observer,plan,result,import_parent,import_gui,instance_sample,persist):
    result.update(snapshots={},import_stages=[],actual_binding_providers={},selected_class_bindings={},measurement_completed=False,prefix_contract_passed=False)
    before=snapshot(runtime,observer,result,'before',persist);meta=tuple(runtime.meta_path);hooks=tuple(runtime.path_hooks)
    result['cold_prefix_bindings']={name:name in runtime.modules for name in plan['binding_providers']};result['forbidden_before']=forbidden(runtime.modules);persist()
    assert not any(result['cold_prefix_bindings'].values())and not result['forbidden_before']
    stage={'name':'parent','attempted':True,'returned':False,'provider_checks':{}};result['import_stages'].append(stage);persist();import_parent();stage['returned']=True;persist()
    for name in('PySide6','shiboken6','shiboken6.Shiboken'):
        actual,passed=verify_provider(runtime,name,plan['binding_providers'][name]);stage['provider_checks'][name]={'actual':actual,'passed':passed};result['actual_binding_providers'][name]=actual;persist();assert passed
    stage['forbidden_after_parent']=forbidden(runtime.modules);persist();assert not stage['forbidden_after_parent']
    package={};stage['stored_parent_package_path']=package;persist();stored_parent_path(runtime,package);persist();assert package['resolved']and package['path']==plan['expected_parent_package_path']
    stage={'name':'QtGui QAction/QActionGroup','attempted':True,'returned':False};result['import_stages'].append(stage);persist();imported=import_gui();stage['returned']=True;persist()
    after=snapshot(runtime,observer,result,'after',persist)
    post_package={};result['stored_parent_package_path_after_gui']=post_package;persist();stored_parent_path(runtime,post_package);persist();assert post_package['resolved']
    assert type(imported)is tuple and len(imported)==2
    fields=namespace(runtime.modules['PySide6.QtGui'])
    for name,value in zip(('QAction','QActionGroup'),imported):
        record={'stored_binding_is_imported':dict.get(fields,name)is value,'is_class':isinstance(value,type)};result['selected_class_bindings'][name]=record;persist();assert record['stored_binding_is_imported']and record['is_class']
        record['class_name']=type.__dict__['__name__'].__get__(value);record['class_module']=type.__dict__['__module__'].__get__(value);persist();assert record['class_name']==name and record['class_module']=='PySide6.QtGui'
    for name,pin in plan['binding_providers'].items():
        actual,passed=verify_provider(runtime,name,pin);result['actual_binding_providers'][name]=actual;result.setdefault('binding_provider_checks',{})[name]=passed;persist();assert passed
    result['forbidden_after']=forbidden(runtime.modules);persist();assert not result['forbidden_after']
    app={'attempted':True,'completed':False};result['application_sample']=app;persist();available=instance_sample(runtime);assert type(available)is bool;app.update(completed=True,instance_available=available,limit='Current pointer sample only; transient application creation or other initializer effects are not excluded.');persist();assert not available
    comparison={'parent_package_path_unchanged':package['path']==post_package['path'],'sys_path_unchanged':before['sys_path']==after['sys_path'],'meta_path_live_identities_unchanged':len(runtime.meta_path)==len(meta)and all(a is b for a,b in zip(runtime.meta_path,meta)),'path_hooks_live_identities_unchanged':len(runtime.path_hooks)==len(hooks)and all(a is b for a,b in zip(runtime.path_hooks,hooks)),'selected_module_bindings':{name:{'before':before['relevant_modules'][name],'after':after['relevant_modules'][name]}for name in TARGET_NAMES},'cache_metadata_unchanged':before['path_importer_cache']==after['path_importer_cache'],'limit':'Only sampled metadata/live identities; closures, complete finder cache contents, transient effects, later initializers and effective resolver precedence are unproved.'}
    result['selected_state_comparison']=comparison
    unknown=any(row.get('unresolved')or row.get('path_unresolved')for name in TARGET_NAMES for row in comparison['selected_module_bindings'][name].values())
    selected_unchanged=all(v['before']==v['after']for v in comparison['selected_module_bindings'].values())
    comparison['classification']='unresolved_selected_metadata'if unknown else'unchanged_selected_paths_machinery_bindings'if comparison['parent_package_path_unchanged']and comparison['sys_path_unchanged']and comparison['meta_path_live_identities_unchanged']and comparison['path_hooks_live_identities_unchanged']and selected_unchanged else'changed_selected_boundary'
    result.update(measurement_completed=True,prefix_contract_passed=True);persist()


def load_reviewed_module(name,pin):
    p=Path(pin['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256'];spec=importlib.util.spec_from_file_location(name,p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def load_packet_helpers(plan):
    observer=load_reviewed_module('retained_startup_capture',plan['snapshot_helper'])
    helpers=load_reviewed_module('retained_context_preservation',plan['helper_inputs']['hmath'])
    return observer,helpers

def write_result(out,result):
    (out/'native.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')

def finalize(helpers,result,parent,before,contexts,pdg,persist):
    helpers.preserve(result,parent,before,contexts,pdg);persist()

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());result={'complete':False,'measurement_only':True,'observations':[],'newly_typed_delta':0,'existing_signature_improvements':0,'new_public_unique_owners':0,'native_usage_delta':0,'installed_usage_delta':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limits':['Only exact headless parent/QtGui prefix metadata, not all initializer effects or a graphical startup.','No later qualified child imports, unqualified recursion, wrapper, public-owner correspondence or full denominator admission.','Existing TreeView imports/provider success and PR438 native/installed usage are reused; no package mutation or owner usage credit.','Scene preservation covers immediate obj children and named PDG contexts only; transient application creation cannot be excluded by one pointer sample.']};parent=before=contexts=pdg=None
    def persist():write_result(out,result)
    def deadline(signum,frame):raise TimeoutError('Qt initialization prefix deadline')
    signal.signal(signal.SIGALRM,deadline)
    try:
        signal.alarm(90);persist();observer,helpers=load_packet_helpers(plan)
        import hou,pdg
        for name,pin in plan['providers'].items():
            actual,passed=verify_provider(sys,name,pin);result.setdefault('actual_providers',{})[name]=actual;persist();assert passed
        assert sys.platform=='linux'and os.environ.get('__HOUDINI_USE_QT6__')=='1'and hou.applicationVersion()==(22,0,508)and not hou.isUIAvailable()and sorted(os.sched_getaffinity(0))==[2,3]
        result.update(affinity=[2,3],runtime_version=hou.applicationVersionString(),platform=sys.platform,runtime_interpreter={'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'version':sys.version},scene_baseline_point='After explicit SDK imports and before real Qt prefix')
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()));persist()
        def import_parent():
            import PySide6
        def import_gui():
            from PySide6.QtGui import QAction,QActionGroup
            return QAction,QActionGroup
        def instance_sample(runtime):
            core=runtime.modules['PySide6.QtCore'];cls=dict.get(namespace(core),'QCoreApplication');assert isinstance(cls,type);own=type.__dict__['__dict__'].__get__(cls);descriptor=own.get('instance');assert type(descriptor)is staticmethod
            fn=descriptor.__func__;assert type(fn)is types.BuiltinFunctionType
            return fn()is not None
        exercise(sys,observer,plan,result,import_parent,import_gui,instance_sample,persist);result['complete']=result['measurement_completed']
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc());persist()
    finally:
        signal.alarm(0)
        if 'helpers'in locals():finalize(helpers,result,parent,before,contexts,pdg,persist)
        else:result.update(cleanup_preserved_scene=False,cleanup_preserved_contexts=False,cleanup_limit='Failed before SDK baseline; no scene mutation requested.')
        persist()
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
