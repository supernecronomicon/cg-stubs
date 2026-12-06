"""Exercise only standalone offscreen TreeView expansion depth; no Houdini UI startup."""
import hashlib, importlib, importlib.util, importlib.machinery, json, os, resource, signal, sys, traceback
from pathlib import Path
from types import ModuleType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(Path(__file__).parent))
from static_loaded_surface import class_namespace, class_name, defining_provider

def timeout(signum,frame): raise TimeoutError('Fixed residual metadata deadline')
signal.signal(signal.SIGALRM,timeout)
out=Path(sys.argv[1]);r={'complete':False,'selected_records':{},'target_method_invocations':0,'selected_constructor_calls':0,'newly_typed':0,'native_usage_delta':0,'full_public_denominator_known':False,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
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
 file,digest=PINS['PySide6.QtCore'];assert Path(namespace(core)['__file__']).resolve()==Path(file) and hashlib.sha256(Path(file).read_bytes()).hexdigest()==digest
 return {'qtcore_loaded':True,'instance_available':getattr(core,'QCoreApplication').instance() is not None,'baseline_unavailable':False}
PINS={'PySide6': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/__init__.py', 'ea932da6e3141ef00af65ebd8d3a763022a8c6bec6ce9ce9c1396f8263198044'), 'PySide6.QtCore': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtCore.abi3.so', 'fd87a8e802cf4c7be38af88230b704b90923a5f21b6b4657b19836bc6d891378'), 'PySide6.QtGui': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtGui.abi3.so', '38562c5710fa47ae0960b5142e40d162c90a36f73bfbdf92abc17e2f6798303e'), 'PySide6.QtWidgets': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtWidgets.abi3.so', '2b4e63f6a9baf8a1c008d1e34a463680e28d8ee87ae72d2483f4b207aa223ea1'), 'shiboken6': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/shiboken6/__init__.py', '3286cd2196e9f58d523fe6aa87164b03470103fa29879e80832257d1353c2d51'), 'shiboken6.Shiboken': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/shiboken6/Shiboken.abi3.so', 'd664ad559cc5382fef1f481b61ce0f5c3ee0e39d52490b727b54a34bb27b37e3')}
modules_before=None
root=before=contexts=None
app=widget=shiboken=None
try:
 signal.alarm(90)
 import hou,pdg
 assert hou.applicationVersion()==(22,0,508)
 assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest()=='e042663e40f938b058ff6608c7d1d8c5ae02c146c997cf2456e54238b12ba6b8'
 assert sorted(os.sched_getaffinity(0))==[2,3]
 r['affinity']=[2,3];r['is_ui_available']=hou.isUIAvailable();assert not r['is_ui_available']
 root=hou.node('/');before=tuple(root.children());contexts=tuple(pdg.GraphContext.names())
 modules_before=set(sys.modules);r['compiled_module_preloaded']='_houqt' in modules_before
 assert not any(n=='houpythonportion.qt' or n.startswith('houpythonportion.qt.') or n=='hutil.PySide' or n.startswith('hutil.PySide.') for n in modules_before)
 for name,(file,digest) in PINS.items():
  preloaded=sys.modules.get(name)
  if preloaded is not None:
   assert isinstance(preloaded,ModuleType) and Path(namespace(preloaded)['__file__']).resolve()==Path(file)
   assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==digest
 r['application_before']=application_state()
 assert r['application_before']['instance_available'] in (None,False)
 expected=Path('/opt/hfs22.0.508/houdini/python3.13libs/_houqt.so')
 r['expected_compiled_sha256']=hashlib.sha256(expected.read_bytes()).hexdigest();assert r['expected_compiled_sha256']=='4907266989460b130af1c380bcea7f8076c196b4a44cb4cb2d78e485d40d5ceb'
 spec=importlib.util.find_spec('_houqt');assert spec is not None and Path(spec.origin).resolve()==expected
 r['selected_compiled_provider_verified_before_import']=True
 r['binding_providers_before_import']={}
 for name,(file,digest) in PINS.items():
  file=Path(file);assert hashlib.sha256(file.read_bytes()).hexdigest()==digest
  search=[str(file.parent)] if name.count('.') else [str(file.parent.parent)]
  binding_spec=importlib.machinery.PathFinder.find_spec(name,search)
  assert binding_spec is not None and Path(binding_spec.origin).resolve()==file
  r['binding_providers_before_import'][name]={'path':str(file),'sha256':digest}
 importlib.import_module('PySide6.QtWidgets')
 r['application_after_binding_setup']=application_state();assert r['application_after_binding_setup']['instance_available'] is False
 for name,(file,digest) in PINS.items():
  loaded=sys.modules[name];assert Path(namespace(loaded)['__file__']).resolve()==Path(file)
  assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==digest
 module=importlib.import_module('_houqt');compiled=namespace(module);origin=Path(compiled['__file__']).resolve();assert origin==expected
 r['compiled_module_origin']=str(origin.relative_to('/opt/hfs22.0.508'));r['compiled_module_sha256']=hashlib.sha256(origin.read_bytes()).hexdigest();r['new_modules']=sorted(set(sys.modules)-modules_before)
 tree=compiled['QT_HighlightTreeView']
 r['compiled_class']={'module':defining_provider(tree),'name':class_name(tree)}
 own=class_namespace(tree);assert 'depth' in own and 'setDepth' in own
 r['own_descriptors']={name:type(own[name]).__name__ for name in ('depth','setDepth')}
 qtcore=sys.modules['PySide6.QtCore'];widgets=sys.modules['PySide6.QtWidgets'];shiboken=sys.modules['shiboken6.Shiboken']
 assert application_state()['instance_available'] is False
 r['application_before_construction']=application_state()
 app=getattr(widgets,'QApplication')([])
 assert getattr(widgets,'QApplication').platformName()=='offscreen'
 r['offscreen_application_created']=True
 widget=tree();r['selected_constructor_calls']=1
 r['depth_before']=widget.depth();r['target_method_invocations']+=1
 assert type(r['depth_before']) is int
 r['depth_roundtrips']=[]
 for value in (3,0):
  returned=widget.setDepth(value);r['target_method_invocations']+=1
  observation={'set':value,'set_return_is_None':returned is None};r['depth_roundtrips'].append(observation)
  actual=widget.depth();r['target_method_invocations']+=1
  observation.update(read=actual,read_is_int=type(actual) is int)
  assert returned is None and type(actual) is int and actual==value
 r['selected_records']={'compiled_TreeView.depth':{'passed':True},'compiled_TreeView.setDepth':{'passed':True}}
 r['complete']=True
except BaseException as error:
 r['fatal_type']=type(error).__name__;traceback.print_exc()
finally:
 signal.alarm(0)
 for label,owned_object in (('widget',widget),('application',app)):
  try:
   if owned_object is not None:
    getattr(shiboken,'delete')(owned_object);r['owned_'+label+'_disposed']=not getattr(shiboken,'isValid')(owned_object)
  except BaseException as error:r[label+'_disposal_error_type']=type(error).__name__;r['complete']=False
 if modules_before is not None:
  r['new_modules']=sorted(set(sys.modules)-modules_before)
  r['forbidden_new_modules']=[n for n in r['new_modules'] if n=='houpythonportion.qt' or n.startswith('houpythonportion.qt.') or n=='hutil.PySide' or n.startswith('hutil.PySide.')]
  if r['forbidden_new_modules']:r['complete']=False
 r['binding_provider_final_snapshot']={}
 for name,(expected_file,expected_digest) in PINS.items():
  try:
   binding=sys.modules.get(name);provider=namespace(binding).get('__file__') if isinstance(binding,ModuleType) else None
   r['binding_provider_final_snapshot'][name]={'file':provider,'sha256':hashlib.sha256(Path(provider).read_bytes()).hexdigest() if provider and Path(provider).is_file() else None}
  except BaseException as error:r['binding_provider_final_snapshot'][name]={'error_type':type(error).__name__}
 try:r['application_final']=application_state()
 except BaseException as error:r['application_snapshot_error_type']=type(error).__name__;r['complete']=False
 try:
  loaded=sys.modules.get('_houqt');provider=namespace(loaded).get('__file__') if isinstance(loaded,ModuleType) else None
  r['compiled_module_final_provider']=provider
  r['compiled_module_final_sha256']=hashlib.sha256(Path(provider).read_bytes()).hexdigest() if provider and Path(provider).is_file() else None
 except BaseException as error:r['provider_snapshot_error_type']=type(error).__name__;r['complete']=False
 try:r['root_children_preserved']=root is not None and before is not None and tuple(root.children())==before;r['contexts_preserved']=contexts is not None and tuple(pdg.GraphContext.names())==contexts
 except BaseException as error:r['preservation_error_type']=type(error).__name__
 r['complete']=r['complete'] and r.get('root_children_preserved',False) and r.get('contexts_preserved',False) and r.get('owned_widget_disposed',False) and r.get('owned_application_disposed',False) and r.get('application_final',{}).get('instance_available') is False
 r['limits']='One owned standalone offscreen QApplication and selected compiled TreeView, five depth/setDepth calls, explicit widget/application disposal. No show, event loop, model reset, renderer or Houdini UI initialization; no complete UI export or interactive proof. Existing inherited int contract and constructor/setter typing earn zero newly typed or signature credit. Selected six binding files and compiled provider pinned, not all transitive/synthetic origins. Partial root/context preservation only; full public denominator unknown.'
 (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
