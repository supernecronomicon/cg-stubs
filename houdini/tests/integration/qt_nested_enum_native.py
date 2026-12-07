"""Observe two nested Qt enum namespaces without constructing applications/widgets."""
import enum, hashlib, importlib, importlib.util, importlib.machinery, json, os, resource, signal, sys, traceback
from pathlib import Path
from types import ModuleType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(Path(__file__).parent))
from types import GetSetDescriptorType, MemberDescriptorType

def timeout(signum,frame): raise TimeoutError('Fixed residual metadata deadline')
signal.signal(signal.SIGALRM,timeout)
plan=json.loads(Path(sys.argv[2]).read_text())
out=Path(sys.argv[1]);r={'complete':False,'selected_records':{},'target_method_invocations':0,'newly_typed':0,'native_usage_delta':0,'full_public_denominator_known':False,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
def namespace(module):return ModuleType.__dict__['__dict__'].__get__(module)
def checked_helper_provider(module, pin):
 assert type(module) is ModuleType
 values=ModuleType.__dict__['__dict__'].__get__(module)
 actual=values.get('__file__')
 assert type(actual) is str and Path(actual).resolve()==Path(pin['path']).resolve()
 assert hashlib.sha256(Path(actual).read_bytes()).hexdigest()==pin['sha256']
 return values

def application_state():
 core=sys.modules.get('PySide6.QtCore')
 if core is None:return {'qtcore_loaded':False,'instance_available':None,'baseline_unavailable':True}
 file,digest=PINS['PySide6.QtCore'];assert Path(namespace(core)['__file__']).resolve()==Path(file) and hashlib.sha256(Path(file).read_bytes()).hexdigest()==digest
 return {'qtcore_loaded':True,'instance_available':getattr(core,'QCoreApplication').instance() is not None,'baseline_unavailable':False}

def final_state_errors(result, pins):
 errors=[]
 if result.get('application_final',{}).get('instance_available') is not False:
  errors.append('final_application_not_absent')
 for name,(expected,digest) in pins.items():
  row=result.get('binding_provider_final_snapshot',{}).get(name,{})
  actual=row.get('file')
  if type(actual) is not str or Path(actual).resolve()!=Path(expected).resolve() or row.get('sha256')!=digest:
   errors.append('final_binding_provider:'+name)
 actual=result.get('compiled_module_final_provider')
 if type(actual) is not str or Path(actual).resolve()!=Path('/opt/hfs22.0.508/houdini/python3.13libs/_houqt.so') or result.get('compiled_module_final_sha256')!='4907266989460b130af1c380bcea7f8076c196b4a44cb4cb2d78e485d40d5ceb':
  errors.append('final_compiled_provider')
 return errors

def collect_enum_namespaces(compiled, bindings, result):
    # Only CPython's fixed class/dictionary descriptors; never dispatch enum.value.
    enum_base_dict = class_namespace(enum.IntEnum)
    dictionary_descriptor = enum_base_dict['__dict__']
    assert type(dictionary_descriptor) is GetSetDescriptorType
    result['enum_aliases'] = []
    result['enum_namespaces'] = {}
    result['format_lookups'] = []
    for route, implementation in (('AbstractAttributeModel', 'QT_AbstractAttributeModel'),
                                  ('MixerFilterProxyModel', 'QT_MixerFilterProxyModel')):
        cls = compiled[implementation]
        mro = type.__dict__['__mro__'].__get__(cls)
        assert len(mro) <= 32
        for enum_name in ('CustomRoles', 'StateFlags'):
            matches = [(base, class_namespace(base)[enum_name]) for base in mro
                       if enum_name in class_namespace(base)]
            assert matches
            owner, selected = matches[0]
            assert stored_type_is(selected, type)
            identity = 'hou.qt.' + route + '.' + enum_name
            canonical = bindings.canonical(identity, selected)
            result['enum_aliases'].append({'route': identity, 'canonical_binding': canonical,
                'defining_owner': defining_provider(owner) + '.' + class_name(owner),
                'source_assignment_is_not_observed_UI_export': True})
            if canonical in result['enum_namespaces']:
                continue
            own = class_namespace(selected)
            members = []
            summary = {'enum_name': enum_name, 'provider': defining_provider(selected),
                       'class_name': class_name(selected), 'own_namespace_size': len(own),
                       'members': members, 'complete': False}
            result['enum_namespaces'][canonical] = summary
            assert len(own) <= 512
            emro = type.__dict__['__mro__'].__get__(selected)
            assert len(emro) <= 32
            for name, raw in sorted((name, raw) for name, raw in own.items() if type(name) is str):
                if type(name) is not str or not public(name):
                    continue
                kind = ('class' if stored_type_is(raw, type) else 'property' if
                    stored_type_is(raw, property, GetSetDescriptorType, MemberDescriptorType) else
                    'callable' if callable(raw) or stored_type_is(raw, staticmethod, classmethod) else
                    'constant_or_unbound_descriptor')
                row = {'name': name, 'kind': kind, 'descriptor_kind': class_name(type(raw)),
                       'canonical_binding': bindings.canonical(identity + '.' + name, raw)}
                members.append(row)
                try:
                    # A generic IntEnum dictionary descriptor bypasses custom __getattribute__
                    # and property dispatch. Only exact primitive stored fields are accepted.
                    if any(base is enum.IntEnum for base in emro) and type(raw) is selected:
                        stored = dictionary_descriptor.__get__(raw)
                        assert type(stored) is dict
                        value, member_name = dict.get(stored, '_value_'), dict.get(stored, '_name_')
                        if type(value) is int and type(member_name) is str:
                            row['stored_enum_literal'] = value
                            row['stored_enum_name'] = member_name
                        else:
                            row['stored_enum_literal_status'] = 'unsupported_primitive_storage'
                    elif type(raw) is selected:
                        row['stored_enum_literal_status'] = 'unsupported_enum_storage_base'
                except BaseException as error:
                    row['observation_error_type'] = type(error).__name__
                    row['stored_enum_literal_status'] = 'observation_failed'
                    raise
            summary['complete'] = True
            format_matches = [(base, class_namespace(base)['__format__']) for base in emro
                              if '__format__' in class_namespace(base)]
            result['format_lookups'].append({'enum': canonical,
                'own_format_present': '__format__' in own,
                'stored_MRO_matches': [{'owner': defining_provider(base) + '.' + class_name(base),
                    'canonical_binding': bindings.canonical(defining_provider(base) + '.' + class_name(base) + '.__format__', raw),
                    'descriptor_kind': class_name(type(raw)), 'defined_here': base is selected}
                    for base, raw in format_matches]})
    assert len(result['enum_aliases']) == 4 and len(result['enum_namespaces']) == 2

PINS={'PySide6': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/__init__.py', 'ea932da6e3141ef00af65ebd8d3a763022a8c6bec6ce9ce9c1396f8263198044'), 'PySide6.QtCore': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtCore.abi3.so', 'fd87a8e802cf4c7be38af88230b704b90923a5f21b6b4657b19836bc6d891378'), 'PySide6.QtGui': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtGui.abi3.so', '38562c5710fa47ae0960b5142e40d162c90a36f73bfbdf92abc17e2f6798303e'), 'PySide6.QtWidgets': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/PySide6/QtWidgets.abi3.so', '2b4e63f6a9baf8a1c008d1e34a463680e28d8ee87ae72d2483f4b207aa223ea1'), 'shiboken6': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/shiboken6/__init__.py', '3286cd2196e9f58d523fe6aa87164b03470103fa29879e80832257d1353c2d51'), 'shiboken6.Shiboken': ('/opt/hfs22.0.508/python/lib/python3.13/site-packages-forced/shiboken6/Shiboken.abi3.so', 'd664ad559cc5382fef1f481b61ce0f5c3ee0e39d52490b727b54a34bb27b37e3')}
modules_before=None
root=before=contexts=None
try:
 signal.alarm(90)
 import static_loaded_surface as stored_metadata
 stored_values=checked_helper_provider(stored_metadata,plan['helper_inputs']['static_loaded_surface'])
 for name in ('class_namespace','class_name','defining_provider','public','stored_type_is'):
  globals()[name]=stored_values[name]
 from prototype import capture_surface as helpers
 checked_helper_provider(helpers,plan['helper_inputs']['prototype.capture_surface'])
 r['actual_helper_providers']={name:dict(pin) for name,pin in plan['helper_inputs'].items()}
 assert Path(enum.__file__).resolve()==Path('/opt/hfs22.0.508/python/lib/python3.13/enum.py') and hashlib.sha256(Path(enum.__file__).read_bytes()).hexdigest()=='e191c67b2e1e9bce063112e24b957fadf42960a2f633d4f77436074c18930fd6'
 import hou,pdg
 assert hou.applicationVersion()==(22,0,508)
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
 collect_enum_namespaces(compiled, helpers.BindingIndex(), r)
 r['application_after']=application_state();assert r['application_after']['instance_available'] is False
 r['selected_records']={name:{'stored_enum_class_observed':True} for name in r['enum_namespaces']}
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
 r['final_state_errors']=final_state_errors(r,PINS)
 r['complete']=r['complete'] and r.get('root_children_preserved',False) and r.get('contexts_preserved',False) and not r['final_state_errors']
 r['limits']='Exactly two nested enum own namespaces through four source-assigned model aliases. Fixed stored primitive enum fields only; no enum construction or dynamic value/int/str/repr dispatch. No application/widget construction, target method invocation, wrapper import, UI startup or renderer. Shared canonical bindings apply only within this child; candidate route spellings are not observed UI exports or a full unique denominator. Constructors, properties, classes and inherited members retained separately. Selected six binding providers and compiled module pinned, not all transitive/synthetic origins. Zero typing, target usage and historical row credit.'
 (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
