"""Compare expansion-state path containers and independently snapshot serialized state."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types,uuid
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;errors=[];primary=None;objects=[];result.update(constructors=[],phase_failures=[],dependency_support_calls=[])
 def expired(signum,frame):raise TimeoutError('Standalone viewport data deadline exceeded')
 signal.signal(signal.SIGALRM,expired);signal.alarm(90)
 try:
  for f,h in plan['input_files'].items():assert sha(f)==h,f
  assert sha(__file__)==plan['child_sha256']and sorted(os.sched_getaffinity(0))==[2,3]
  result['forbidden_process_attempts']=[]
  def no_process(event,args):
   if event in {'subprocess.Popen','os.system','os.fork','os.forkpty','os.posix_spawn','os.exec'}:result['forbidden_process_attempts'].append(event);raise RuntimeError('Nested process forbidden')
  sys.addaudithook(no_process)
  import hou,_hou,pdg,_pdg
  for name,module in [('hou',hou),('_hou',_hou),('_pdg',_pdg)]:
   f=Path(module.__file__).resolve();v={'path':str(f),'sha256':sha(f)};result['actual_providers'][name]=v;assert v==plan['providers'][name]
  assert hou.applicationVersion()==(22,0,508);result['runtime_version']=hou.applicationVersionString()
  helper=Path(plan['code_helper']['path']);assert sha(helper)==plan['code_helper']['sha256'];tree=ast.parse(helper.read_text());ns={'types':types,'struct':struct,'json':json};ns['CODE_FIELDS']=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='CODE_FIELDS'for t in n.targets)));nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('code_value','code_snapshot')];assert len(nodes)==2;exec(compile(ast.Module(body=nodes,type_ignores=[]),str(helper),'exec'),ns);snapshot=ns['code_snapshot']
  source=Path(plan['providers']['hou']['path']);reference=compile(source.read_text(),str(source),'exec',dont_inherit=True,optimize=sys.flags.optimize);classes={x.co_name:x for x in reference.co_consts if type(x)is types.CodeType}
  for row in plan['binding_methods']:
   cn,name=row['class'],row['method'];expected=next(x for x in classes[cn].co_consts if type(x)is types.CodeType and x.co_name==name);owner=type(getattr(hou,cn))if cn in ('hmath','lop','hipFile')else getattr(hou,cn);actual=vars(owner)[name];nn=row.get('native_target',cn+'_'+name);target=getattr(_hou,nn);checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if row['expected_defaults']else None)and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(target)is types.BuiltinFunctionType and target.__module__=='_hou'and target.__name__==nn};result['source_bindings'][cn+'.'+name]=checks;assert all(checks.values()),(cn,name)
   if name=='__init__':
    init=getattr(_hou,cn+'_swiginit');checks={'builtin_target':type(init)is types.BuiltinFunctionType and init.__module__=='_hou'and init.__name__==cn+'_swiginit'};result['source_bindings'][cn+'_swiginit']=checks;assert all(checks.values())
  for name in ('node','contextOptionNames','contextOption'):
   actual=vars(hou)[name];target=getattr(_hou,name)
   if type(actual)is types.BuiltinFunctionType:
    checks={'exact_native_alias':actual is target,'builtin_module':actual.__module__=='_hou','builtin_name':actual.__name__==name,'source_alias':any(isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id==name for t in n.targets)and isinstance(n.value,ast.Attribute)and isinstance(n.value.value,ast.Name)and n.value.value.id=='_hou'and n.value.attr==name for n in ast.walk(ast.parse(source.read_text())))}
   else:
    expected=next(x for x in reference.co_consts if type(x)is types.CodeType and x.co_name==name)
    checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'source_code':snapshot(actual.__code__)==snapshot(expected),'no_closure':actual.__closure__ is None,'builtin_target':type(target)is types.BuiltinFunctionType and target.__module__=='_hou'and target.__name__==name}
   result['source_bindings'][name]=checks;assert all(checks.values()),name
  cn='LopExpansionState';destroy=vars(hou.LopExpansionState)['__swig_destroy__'];result['source_bindings'][cn+'.__swig_destroy__']={'exact_builtin':destroy is _hou.delete_LopExpansionState and type(destroy)is types.BuiltinFunctionType and destroy.__module__=='_hou'};assert all(result['source_bindings'][cn+'.__swig_destroy__'].values())
  from pxr import Sdf
  import importlib
  sdf_ext=importlib.import_module('pxr.Sdf._sdf')
  for name,module in [('pxr.Sdf',Sdf),('pxr.Sdf._sdf',sdf_ext)]:
   f=Path(module.__file__).resolve();observed={'path':str(f),'sha256':sha(f)};result['actual_providers'][name]=observed;assert observed==plan['usd_dependency_providers'][name]
  path_class=vars(Sdf).get('Path');result['sdk_path_class_binding']={'same_compiled_export':path_class is not None and path_class is vars(sdf_ext).get('Path'),'name':getattr(path_class,'__name__',None),'module':getattr(path_class,'__module__',None),'metatype':type(path_class).__module__+'.'+type(path_class).__qualname__};assert result['sdk_path_class_binding']['same_compiled_export']and result['sdk_path_class_binding']['name']=='Path'and result['sdk_path_class_binding']['module']=='pxr.Sdf'
  path_str=type.__getattribute__(path_class,'__str__');result['sdk_path_str_slot']={'type':type(path_str).__module__+'.'+type(path_str).__qualname__,'module':getattr(path_str,'__module__',None),'name':getattr(path_str,'__name__',None)}
  result['sdk_path_str_slot'].update(owned_by_exact_sdk_class=vars(path_class).get('__str__')is path_str,callable=callable(path_str),not_python_function_or_method=type(path_str)not in(types.FunctionType,types.MethodType));assert result['sdk_path_str_slot']['owned_by_exact_sdk_class']and result['sdk_path_str_slot']['callable']and result['sdk_path_str_slot']['not_python_function_or_method']and result['sdk_path_str_slot']['name']=='__str__'
  result['sdk_path_conversion_binding_limit']='Frozen public __str__ descriptor owned by exact Path class exported by pinned SDK extension; C++ conversion implementation not independently fingerprinted.'
  parent=hou.node('/stage');assert parent is not None
  before_scene=tuple(parent.children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_env=dict(os.environ)
  def global_options():
   names=hou.contextOptionNames();assert type(names)is tuple and all(type(x)is str for x in names)
   values={name:hou.contextOption(name)for name in names};assert all(type(x)in(str,float)for x in values.values());return values
  before_options=global_options();result['global_options_before']=before_options
  def raw(value,depth=0):
   kind=type(value);name=kind.__module__+'.'+kind.__qualname__
   if depth>8:return {'type':name,'capture_complete':False,'limit':'Depth8'}
   if kind in(str,bytes):return {'type':name,'length':len(value),'payload':value[:1024*1024].hex()if kind is bytes else value[:1024*1024],'capture_complete':len(value)<=1024*1024,'opaque_format_not_interpreted':kind is bytes}
   if kind in(bool,int,float,type(None)):return {'type':name,'payload':value,'capture_complete':True}
   if kind in(list,tuple):return {'type':name,'items':[raw(x,depth+1)for x in value[:64]],'capture_complete':len(value)<=64}
   return {'type':name,'capture_complete':False,'limit':'Opaque SDK object; no repr or arbitrary member walk.'}
  def invoke(obj,name,args=(),purpose='selected'):
   method=getattr(obj,name);assert type(method)is types.MethodType and method.__self__ is obj and method.__func__ is vars(hou.LopExpansionState)[name]
   row={'owner':'hou.LopExpansionState.'+name,'purpose':purpose,'input_before_raw':raw(args)};result['observations'].append(row)
   if purpose.startswith('selected'):result['target_calls']+=1
   try:value=method(*args)
   except BaseException as error:row.update(observed_kind='exception',exception_type=type(error).__name__,exception_message=str(error)[:4096],input_after_raw=raw(args));raise
   row.update(observed_kind='return',return_kind=type(value).__module__+'.'+type(value).__qualname__);row['return_raw']=raw(value);row['input_after_raw']=raw(args);assert row['input_after_raw']==row['input_before_raw'];return value,row
  def make():
   obj=hou.LopExpansionState();result['constructors'].append({'exact_type':type(obj)is hou.LopExpansionState});assert type(obj)is hou.LopExpansionState;objects.append(obj);return obj
  getters=('expandedPinnedPaths','expandedPaths','expansionLockedPrimitives','expansionLockedExpandedPrimitives')
  def read_one(obj,name,purpose,expected=None):
   value,row=invoke(obj,name,purpose=purpose);row['path_strings']=[]
   assert type(value)in(list,tuple)and len(value)<=64
   for item in value:
    conversion={'owner':'pxr.Sdf.Path.__str__','input_type':type(item).__module__+'.'+type(item).__qualname__,'exact_sdk_class':type(item)is path_class};result['dependency_support_calls'].append(conversion);assert conversion['exact_sdk_class']
    try:text=path_str(item)
    except BaseException as error:conversion.update(observed_kind='exception',exception_type=type(error).__name__);raise
    conversion.update(observed_kind='return',return_raw=raw(text));assert type(text)is str and len(text)<=4096;row['path_strings'].append(text)
   row['shape_passed']=True
   if expected is not None:row['expected_path_strings']=list(expected);row['value_passed']=set(row['path_strings'])==set(expected);assert row['value_passed']
   return tuple(row['path_strings'])
  def read_all(obj,purpose,expected=None):
   state={}
   for name in getters:
    try:state[name]=read_one(obj,name,purpose,None if expected is None else expected[name])
    except BaseException as error:result['phase_failures'].append({'phase':purpose,'owner':'hou.LopExpansionState.'+name,'error_type':type(error).__name__,'message':str(error)[:4096]});traceback.print_exc();state[name]=None
   return state
  source=make();empty={name:()for name in getters};result['source_default_state']=read_all(source,'selected_default',empty)
  for name,args in [('setExpandedPaths',(['/TypingExpanded'],)),('setExpandedPinnedPaths',(['/TypingPinned'],))]:
   try:value,row=invoke(source,name,args,'support_setup');assert value is None
   except BaseException as error:result['phase_failures'].append({'phase':'support_setup','owner':name,'error_type':type(error).__name__});traceback.print_exc()
  for name,want in [('expandedPaths',('/TypingExpanded',)),('expandedPinnedPaths',('/TypingPinned',))]:
   try:read_one(source,name,'selected_nonempty',want)
   except BaseException as error:result['phase_failures'].append({'phase':'selected_nonempty','owner':name,'error_type':type(error).__name__});traceback.print_exc()
  try:value,row=invoke(source,'setPrimitiveExpansionLocked',('/TypingLocked',['/TypingLocked','/TypingLocked/Child'],False),'support_setup');assert type(value)is bool
  except BaseException as error:result['phase_failures'].append({'phase':'support_setup','owner':'setPrimitiveExpansionLocked','error_type':type(error).__name__});traceback.print_exc()
  for name,want in [('expansionLockedPrimitives',('/TypingLocked',)),('expansionLockedExpandedPrimitives',('/TypingLocked','/TypingLocked/Child'))]:
   try:read_one(source,name,'selected_nonempty',want)
   except BaseException as error:result['phase_failures'].append({'phase':'selected_nonempty','owner':name,'error_type':type(error).__name__});traceback.print_exc()
  source_state=read_all(source,'postcheck_source_before_serialization');result['source_state_before_serialization']=source_state
  target=make();result['target_default_state']=read_all(target,'postcheck_target_before_load',empty)
  original=Path(plan['prior_failed_native_json']);assert sha(original)==plan['prior_failed_native_json_sha256'];old=json.loads(original.read_text());saved=next(x for x in old['observations']if x['owner']=='hou.LopExpansionState.dumps'and x['purpose']=='selected');assert saved['return_raw']['type']=='builtins.bytes'and saved['return_raw']['capture_complete'];saved_payload=bytes.fromhex(saved['return_raw']['payload']);assert len(saved_payload)==saved['return_raw']['length']
  try:
   value,row=invoke(target,'loads',(saved_payload,),'selected_original_saved_payload');assert value is None;result['original_saved_payload_state']=read_all(target,'postcheck_original_saved_payload');result['original_saved_payload_requested_path_present']='/typing/Expanded'in(result['original_saved_payload_state']['expandedPaths']or())
  except BaseException as error:result['phase_failures'].append({'phase':'original_saved_payload','error_type':type(error).__name__});traceback.print_exc()
  try:
   assert all(v is not None for v in source_state.values())
   payload,row=invoke(source,'dumps',purpose='selected_fresh_known_state');assert type(payload)is bytes and len(payload)<=1024*1024
   value,row=invoke(target,'loads',(payload,),'selected_fresh_known_state');assert value is None
   restored=read_all(target,'postcheck_fresh_known_state');result['fresh_restored_state']=restored;result['fresh_roundtrip_state_matches']=all(restored[k]is not None and set(restored[k])==set(source_state[k])for k in getters);assert result['fresh_roundtrip_state_matches']
  except BaseException as error:result['phase_failures'].append({'phase':'fresh_known_state_roundtrip','error_type':type(error).__name__});traceback.print_exc()
  selected=[x for x in result['observations']if x['purpose'].startswith('selected')];result['selected_calls']=len(selected);result['postcheck_getter_calls']=sum(x['purpose'].startswith('postcheck')for x in result['observations']);result['support_setup_calls']=sum(x['purpose']=='support_setup'for x in result['observations']);result['descriptor_method_calls']=len(result['observations']);result['setup_constructor_calls']=len(result['constructors']);result['sdk_path_conversion_calls']=len(result['dependency_support_calls']);result['getter_observed_containers']={name:sorted({x['return_kind']for x in result['observations']if x['owner']=='hou.LopExpansionState.'+name and x.get('observed_kind')=='return'})for name in getters}
  assert result['target_calls']==result['selected_calls']==11 and result['postcheck_getter_calls']==16 and result['support_setup_calls']==3 and result['descriptor_method_calls']==30 and result['setup_constructor_calls']==2 and not result['phase_failures']and not result['forbidden_process_attempts']
  result['limits']='Four independent getter default/nonempty controls; current list annotations change only if actual containers justify it. Original failed child remains failed. Exact old opaque bytes loaded separately; its original source state was not directly snapshotted, so requested-path presence is an observation, not full restoration proof. Fresh known source state directly snapshotted before dumping and after loading; only finite path sets/state proved. No opaque format interpretation, UI,node,stage,cook,file,farm,third-party install or USD-wide validation. Native SDK Path support does not prove installed nominal Path typing. Wrapper references released then normal disposable exit; native allocator absence unobserved.'
  result['complete']=True
 except BaseException as error:primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
 finally:
  try:
   source=target=None;objects.clear();result['cleanup']['owned_wrapper_list_released']=not objects
   if before_scene is not None:result['cleanup']['scene_preserved']=tuple(parent.children())==before_scene
   if before_contexts is not None:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
   if before_dirty is not None:result['cleanup']['hip_dirty_unchanged']=hou.hipFile.hasUnsavedChanges()==before_dirty
   if before_env is not None:result['cleanup']['environment_unchanged']=dict(os.environ)==before_env
   if 'before_options'in locals():result['cleanup']['global_options_preserved']=global_options()==before_options
   signal.alarm(0);signal.signal(signal.SIGALRM,prior_handler);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==prior_handler,native_allocation_absence_observed=False)
  except BaseException as error:errors.append(type(error).__name__)
  result['cleanup']['errors']=errors;result['input_preservation']={f:{'expected_sha256':h,'observed_sha256':sha(f),'passed':sha(f)==h}for f,h in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256'];result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('owned_wrapper_list_released','scene_preserved','contexts_preserved','hip_dirty_unchanged','environment_unchanged','global_options_preserved','alarm_cancelled','alarm_handler_restored')));(root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
 if not result['complete']:raise RuntimeError('Expansion-state path diagnostic failed: '+str(primary))
main()
