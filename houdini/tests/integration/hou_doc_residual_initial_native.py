"""Read six fixed documentation residuals without invoking their APIs or creating UI."""
import hashlib, importlib, importlib.util, json, os, resource, signal, sys, traceback
from pathlib import Path
from types import ModuleType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(Path(__file__).parent))
from static_loaded_surface import class_namespace

def timeout(signum,frame): raise TimeoutError('Fixed residual metadata deadline')
signal.signal(signal.SIGALRM,timeout)
out=Path(sys.argv[1]);r={'complete':False,'selected_records':{},'target_method_invocations':0,'newly_typed':0,'native_usage_delta':0,'full_public_denominator_known':False,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
def namespace(module):return ModuleType.__dict__['__dict__'].__get__(module)
def lookup_class(cls,name):
 mro=type.__dict__['__mro__'].__get__(cls)
 found=[]
 for base in mro:
  own=class_namespace(base)
  if name in own:found.append({'owner_module':own.get('__module__'),'owner_name':own.get('__qualname__',own.get('__name__')),'descriptor_kind':type(own[name]).__name__})
 return {'present':bool(found),'stored_mro_matches':found,'mro_length':len(mro)}
def application_state():
 core=sys.modules.get('PySide6.QtCore')
 if core is None:return {'qtcore_loaded':False,'instance_available':None,'baseline_unavailable':True}
 return {'qtcore_loaded':True,'instance_available':namespace(core)['QCoreApplication'].instance() is not None,'baseline_unavailable':False}
modules_before=None
root=before=contexts=None
try:
 signal.alarm(90)
 import hou,pdg
 assert hou.applicationVersion()==(22,0,508)
 assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest()=='e042663e40f938b058ff6608c7d1d8c5ae02c146c997cf2456e54238b12ba6b8'
 assert sorted(os.sched_getaffinity(0))==[2,3]
 r['affinity']=[2,3];r['is_ui_available']=hou.isUIAvailable();assert not r['is_ui_available']
 root=hou.node('/');before=tuple(root.children());contexts=tuple(pdg.GraphContext.names())
 own=namespace(hou)
 for name in ('commitPendingKeyframes','currentSimulation'):
  r['selected_records']['hou.'+name]={'present_in_module_dictionary':name in own,'stored_kind':type(own[name]).__name__ if name in own else None}
 perf=own['PerformanceMonitor']
 for name in ('isSamplingRenderStats','sampleRenderStats'):r['selected_records']['hou.PerformanceMonitor.'+name]=lookup_class(perf,name)
 web=own.get('webServer');r['webServer_stored_kind']=type(web).__name__
 if isinstance(web,ModuleType):
  webdict=namespace(web);r['selected_records']['hou.webServer.registerOpdefPath']={'parent_stored_module':webdict.get('__name__'),'present_in_module_dictionary':'registerOpdefPath' in webdict}
 else:r['selected_records']['hou.webServer.registerOpdefPath']={'parent_stored_module':None,'unmet_prerequisite':'hou.webServer is not an existing stored module'}
 modules_before=set(sys.modules);r['compiled_module_preloaded']='_houqt' in modules_before
 assert not any(n=='houpythonportion.qt' or n.startswith('houpythonportion.qt.') or n=='hutil.PySide' or n.startswith('hutil.PySide.') for n in modules_before)
 r['application_before']=application_state()
 assert r['application_before']['instance_available'] in (None,False)
 expected=Path('/opt/hfs22.0.508/houdini/python3.13libs/_houqt.so')
 r['expected_compiled_sha256']=hashlib.sha256(expected.read_bytes()).hexdigest();assert r['expected_compiled_sha256']=='4907266989460b130af1c380bcea7f8076c196b4a44cb4cb2d78e485d40d5ceb'
 spec=importlib.util.find_spec('_houqt');assert spec is not None and Path(spec.origin).resolve()==expected
 r['selected_compiled_provider_verified_before_import']=True
 module=importlib.import_module('_houqt');compiled=namespace(module);origin=Path(compiled['__file__']).resolve();assert origin==expected
 r['compiled_module_origin']=str(origin.relative_to('/opt/hfs22.0.508'));r['compiled_module_sha256']=hashlib.sha256(origin.read_bytes()).hexdigest();r['new_modules']=sorted(set(sys.modules)-modules_before)
 tree=compiled['QT_HighlightTreeView'];r['selected_records']['hou.qt.TreeView.depth']=lookup_class(tree,'depth');r['tree_setDepth_control']=lookup_class(tree,'setDepth');assert r['tree_setDepth_control']['present']
 r['compiled_tree_provider']=class_namespace(tree).get('__module__')
 # Observe existing Qt application state through the already loaded QtCore API; no application/widget construction.
 qtcore=sys.modules.get('PySide6.QtCore');assert qtcore is not None
 r['application_after']=application_state();assert r['application_after']['instance_available'] is False
 assert len(r['selected_records'])==6
 r['complete']=True
except BaseException as error:
 r['fatal_type']=type(error).__name__;traceback.print_exc()
finally:
 signal.alarm(0)
 if modules_before is not None:
  r['new_modules']=sorted(set(sys.modules)-modules_before)
  r['forbidden_new_modules']=[n for n in r['new_modules'] if n=='houpythonportion.qt' or n.startswith('houpythonportion.qt.') or n=='hutil.PySide' or n.startswith('hutil.PySide.')]
  if r['forbidden_new_modules']:r['complete']=False
 try:r['application_final']=application_state()
 except BaseException as error:r['application_snapshot_error_type']=type(error).__name__;r['complete']=False
 try:
  loaded=sys.modules.get('_houqt');provider=namespace(loaded).get('__file__') if isinstance(loaded,ModuleType) else None
  r['compiled_module_final_provider']=provider
  r['compiled_module_final_sha256']=hashlib.sha256(Path(provider).read_bytes()).hexdigest() if provider and Path(provider).is_file() else None
 except BaseException as error:r['provider_snapshot_error_type']=type(error).__name__;r['complete']=False
 try:r['root_children_preserved']=root is not None and before is not None and tuple(root.children())==before;r['contexts_preserved']=contexts is not None and tuple(pdg.GraphContext.names())==contexts
 except BaseException as error:r['preservation_error_type']=type(error).__name__
 r['complete']=r['complete'] and r.get('root_children_preserved',False) and r.get('contexts_preserved',False)
 r['limits']='Six exact stored metadata checks in one headless process, including one selected compiled class import. No selected API or constructor, UI startup, widget creation, descriptor binding, scene save or renderer retry. Compiled class metadata is not proof that hou.qt.TreeView is exported in a UI session. Absence in these dictionaries/MROs is scoped to this headless version; no general removal claim, full inventory or usage credit.'
 (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
