"""Observe five fixed compiled Qt class candidates without constructing applications/widgets."""
import hashlib, importlib, importlib.util, importlib.machinery, json, os, resource, signal, sys, traceback
from pathlib import Path
from types import ModuleType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(Path(__file__).parent))
from static_loaded_surface import class_namespace, class_name, defining_provider, public, stored_type_is
from prototype import capture_surface as helpers
from types import GetSetDescriptorType, MemberDescriptorType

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
 file,digest=PINS['PySide6.QtCore'];assert Path(namespace(core)['__file__']).resolve()==Path(file) and hashlib.sha256(Path(file).read_bytes()).hexdigest()==digest
 return {'qtcore_loaded':True,'instance_available':getattr(core,'QCoreApplication').instance() is not None,'baseline_unavailable':False}
PINS={'PySide6': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/__init__.py', 'ea932da6e3141ef00af65ebd8d3a763022a8c6bec6ce9ce9c1396f8263198044'), 'PySide6.QtCore': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtCore.abi3.so', 'fd87a8e802cf4c7be38af88230b704b90923a5f21b6b4657b19836bc6d891378'), 'PySide6.QtGui': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtGui.abi3.so', '38562c5710fa47ae0960b5142e40d162c90a36f73bfbdf92abc17e2f6798303e'), 'PySide6.QtWidgets': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtWidgets.abi3.so', '2b4e63f6a9baf8a1c008d1e34a463680e28d8ee87ae72d2483f4b207aa223ea1'), 'shiboken6': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/shiboken6/__init__.py', '3286cd2196e9f58d523fe6aa87164b03470103fa29879e80832257d1353c2d51'), 'shiboken6.Shiboken': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/shiboken6/Shiboken.abi3.so', 'd664ad559cc5382fef1f481b61ce0f5c3ee0e39d52490b727b54a34bb27b37e3')}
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
 assert hashlib.sha256(Path(helpers.__file__).read_bytes()).hexdigest()=='a99d523f0506f8f1240be6da1e7e89a034176dbc63250acd6aa976960f333f55'
 selected={'SearchLineEdit':'QT_SearchLineEdit','FileLineEdit':'QT_FileLineEdit','AbstractAttributeModel':'QT_AbstractAttributeModel','MixerFilterProxyModel':'QT_MixerFilterProxyModel','TreeView':'QT_HighlightTreeView'}
 bindings=helpers.BindingIndex();r['classes']={};r['member_rows']=[]
 for route,implementation in selected.items():
  cls=compiled[implementation];mro=type.__dict__['__mro__'].__get__(cls);assert len(mro)<=32
  identity='hou.qt.'+route
  r['classes'][identity]={'compiled_name':implementation,'provider':defining_provider(cls),'qualified_name':class_name(cls),'canonical_binding':bindings.canonical(identity,cls),'source_assignment_is_not_observed_export':True,'mro':[{'provider':defining_provider(base),'name':class_name(base),'is_selected_class':base is cls} for base in mro]}
  for base in mro:
   if defining_provider(base) not in ('hou.qt','_houqt'):continue
   own=class_namespace(base);assert len(own)<=512
   for name,raw in sorted(own.items()):
    if type(name) is not str or not public(name):continue
    kind=('class' if stored_type_is(raw,type) else 'property' if stored_type_is(raw,property,GetSetDescriptorType,MemberDescriptorType) else 'callable' if callable(raw) or stored_type_is(raw,staticmethod,classmethod) else 'constant_or_unbound_descriptor')
    path=identity+'.'+name
    r['member_rows'].append({'candidate_route':path,'owner':defining_provider(base)+'.'+class_name(base),'declared_here':base is cls,'kind':kind,'descriptor_kind':class_name(type(raw)),'canonical_binding':bindings.canonical(path,raw)})
    assert len(r['member_rows'])<=5000
 assert len(r['classes'])==5
 r['application_after']=application_state();assert r['application_after']['instance_available'] is False
 r['selected_records']={name:{'stored_class_observed':True} for name in r['classes']}
 r['complete']=True
except BaseException as error:
 r['fatal_type']=type(error).__name__;traceback.print_exc()
finally:
 signal.alarm(0)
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
 r['complete']=r['complete'] and r.get('root_children_preserved',False) and r.get('contexts_preserved',False)
 r['limits']='Five explicit source-assignment candidates and stored members of their compiled implementation MRO owners only. No application/widget construction, target method invocation, wrapper import, UI startup or renderer. Shared canonical bindings apply only within this child; candidate route spellings are not observed UI exports or a full unique denominator. Constructors, properties, classes and inherited members retained separately. Selected six binding providers and compiled module pinned, not all transitive/synthetic origins. Zero typing, target usage and historical row credit.'
 (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
