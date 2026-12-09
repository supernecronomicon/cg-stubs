"""Observe standalone viewport descriptor methods; no viewport attachment."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types,uuid
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;errors=[];primary=None;objects=[];result.update(constructors=[],families={})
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
  for cn in ('LopViewportLoadMasks','LopExpansionState','LopViewportOverrides'):
   target=getattr(_hou,'delete_'+cn);actual=vars(getattr(hou,cn))['__swig_destroy__'];checks={'exact_builtin':actual is target and type(actual)is types.BuiltinFunctionType and actual.__module__=='_hou'};result['source_bindings'][cn+'.__swig_destroy__']=checks;assert all(checks.values())
  parent=hou.node('/stage');assert parent is not None
  before_scene=tuple(parent.children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_env=dict(os.environ)
  def global_options():
   names=hou.contextOptionNames();assert type(names)is tuple and all(type(x)is str for x in names)
   values={name:hou.contextOption(name)for name in names};assert all(type(x)in(str,float)for x in values.values());return values
  before_options=global_options();result['global_options_before']=before_options
  def raw(value,depth=0):
   kind=type(value);name=kind.__module__+'.'+kind.__qualname__
   if depth>8:return {'type':name,'capture_complete':False,'limit':'Depth8 capture boundary'}
   if kind in (str,bytes):
    return {'type':name,'length':len(value),'payload':value[:1024*1024].hex()if kind is bytes else value[:1024*1024],'capture_complete':len(value)<=1024*1024,'opaque_no_format_interpretation':True}
   if kind in (bool,int,float,type(None)):return {'type':name,'payload':value}
   if kind in (tuple,list):return {'type':name,'items':[raw(x,depth+1)for x in value[:64]],'capture_complete':len(value)<=64}
   return {'type':name,'capture_complete':False,'limit':'Unexpected opaque return; preserve exact type without repr or arbitrary traversal.'}
  def invoke(obj,name,args=(),kind='selected',label=None):
   cn=type(obj).__name__;owner='hou.'+cn+'.'+name;method=getattr(obj,name)
   assert type(method)is types.MethodType and method.__self__ is obj and method.__func__ is vars(type(obj))[name]
   row={'owner':owner,'purpose':kind,'label':label or name,'input_before_raw':raw(args)};result['observations'].append(row)
   if kind=='selected':result['target_calls']+=1
   try:value=method(*args)
   except BaseException as error:
    row.update(observed_kind='exception',exception_type=type(error).__name__,exception_message=str(error)[:4096],input_after_raw=raw(args));raise
   row.update(observed_kind='return',return_kind=type(value).__module__+'.'+type(value).__qualname__)
   row.update(return_raw=raw(value),input_after_raw=raw(args));assert row['input_after_raw']==row['input_before_raw'];return value
  def make(cn):
   value=getattr(hou,cn)();result['constructors'].append({'owner':'hou.'+cn+'.__init__','exact_type':type(value)is getattr(hou,cn)});assert type(value)is getattr(hou,cn);objects.append(value);return value
  def snapshot_mask(obj):
   state={}
   for name in ('populateAll','loadAll','populatePaths','loadPaths','muteLayers'):
    value=invoke(obj,name,kind='postcheck')
    if name in ('populateAll','loadAll'):assert type(value)is bool
    else:assert type(value)is tuple and all(type(x)is str for x in value)
    state[name]=value
   return state
  def same_state(actual,expected):
   return all(actual[k]==v if type(v)is bool else set(actual[k])==set(v)for k,v in expected.items())
  def mask_family():
   obj=make('LopViewportLoadMasks');expected={'populateAll':True,'loadAll':True,'populatePaths':(),'loadPaths':(),'muteLayers':()}
   for name,want in expected.items():
    value=invoke(obj,name);assert type(value)is type(want)and value==want
   operations=[
    ('setPopulateAll',(False,),None,{'populateAll':False}),
    ('setPopulatePaths',(['/typing/A','/typing/A/Child'],),None,{'populatePaths':('/typing/A','/typing/A/Child')}),
    ('isPathPopulated',('/typing/A/Child',True),True,{}),
    ('addPopulatePath',('/typing/B',),None,{'populatePaths':('/typing/A','/typing/A/Child','/typing/B')}),
    ('removePopulatePath',('/typing/A',True),None,{'populatePaths':('/typing/B',)}),
    ('setMuteLayers',(('typing_a.usd',),),None,{'muteLayers':('typing_a.usd',)}),
    ('isLayerMuted',('typing_a.usd',),True,{}),
    ('addMuteLayer',('typing_b.usd',),None,{'muteLayers':('typing_a.usd','typing_b.usd')}),
    ('removeMuteLayer',('typing_a.usd',),None,{'muteLayers':('typing_b.usd',)}),
    ('setLoadAll',(False,),None,{'loadAll':False}),
    ('setLoadPaths',(['/typing/L','/typing/L/Child'],),None,{'loadPaths':('/typing/L','/typing/L/Child')}),
    ('isPathLoaded',('/typing/L/Child',True),True,{}),
    ('isAnyChildPathLoaded',('/typing/L',),True,{}),
    ('addLoadPath',('/typing/M',),None,{'loadPaths':('/typing/L','/typing/L/Child','/typing/M')}),
    ('removeLoadPath',('/typing/L',True),None,{'loadPaths':('/typing/M',)})]
   for name,args,want,change in operations:
    value=invoke(obj,name,args);row=result['observations'][-1];row['post_state_raw']={k:raw(v)for k,v in snapshot_mask(obj).items()}
    assert type(value)is type(want)and value==want
    expected.update(change);state={k:row['post_state_raw'][k]for k in expected};assert all(state[k]==raw(v)if type(v)is bool else set(x['payload']for x in state[k]['items'])==set(v)for k,v in expected.items())
   payload=invoke(obj,'dumps');assert type(payload)is str
   other=make('LopViewportLoadMasks');value=invoke(other,'loads',(payload,));row=result['observations'][-1];state=snapshot_mask(other);row['roundtrip_state_raw']={k:raw(v)for k,v in state.items()};assert type(value)is bool and value and same_state(state,expected)
  def expansion_family():
   obj=make('LopExpansionState');value=invoke(obj,'setPathExpanded',('/typing/Expanded',True),kind='support_setup');assert type(value)is bool and value
   payload=invoke(obj,'dumps');assert type(payload)is bytes
   other=make('LopExpansionState');value=invoke(other,'loads',(payload,));assert value is None
   value=invoke(other,'setPathExpanded',('/typing/Expanded',True),kind='support_postcheck');assert type(value)is bool and not value
  def overrides_family():
   obj=make('LopViewportOverrides');payload=invoke(obj,'dumps');assert type(payload)is bytes
   other=make('LopViewportOverrides');value=invoke(other,'loads',(payload,));assert value is None
   # Opaque bytes are captured and passed untouched. No format, layer or canonical-byte claim.
  for label,function in [('load_masks',mask_family),('expansion_state',expansion_family),('viewport_overrides',overrides_family)]:
   try:function();result['families'][label]={'passed':True}
   except BaseException as error:result['families'][label]={'passed':False,'error_type':type(error).__name__,'message':str(error)[:4096]};traceback.print_exc()
  selected=[x for x in result['observations']if x['purpose']=='selected'];result['selected_calls']=len(selected);result['selected_unique_owners']=sorted({x['owner']for x in selected});result['postcheck_calls']=sum(x['purpose']=='postcheck'for x in result['observations']);result['support_expansion_calls']=sum(x['purpose'].startswith('support_')for x in result['observations']);result['all_descriptor_method_calls']=len(result['observations']);result['setup_constructor_calls']=len(result['constructors'])
  assert result['target_calls']==result['selected_calls']==plan['expected_selected_calls']and result['selected_unique_owners']==sorted(plan['target_identities'])and result['setup_constructor_calls']==plan['expected_setup_constructors']and result['support_expansion_calls']==plan['expected_support_expansion_calls']and all(x['passed']for x in result['families'].values())and not result['forbidden_process_attempts']
  result['limits']='26 selected source-bound return cases on six owned standalone descriptors, plus explicitly counted snapshots and two support expansion calls; one getter owner reused separately from prior accepted evidence. Opaque binary serialization is captured/passed unchanged, no format parsing, nonempty override content or universal serialization claim. No UI, node creation, stage, cook, file, farm or registry enumeration. Wrapper references released then normal disposable child exit; native allocator absence unobserved.'
  result['complete']=True
 except BaseException as error:primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
 finally:
  try:
   objects.clear();result['cleanup']['owned_wrapper_list_released']=not objects
   if before_scene is not None:result['cleanup']['scene_preserved']=tuple(parent.children())==before_scene
   if before_contexts is not None:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
   if before_dirty is not None:result['cleanup']['hip_dirty_unchanged']=hou.hipFile.hasUnsavedChanges()==before_dirty
   if before_env is not None:result['cleanup']['environment_unchanged']=dict(os.environ)==before_env
   if 'before_options'in locals():result['cleanup']['global_options_preserved']=global_options()==before_options
   signal.alarm(0);signal.signal(signal.SIGALRM,prior_handler);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==prior_handler,native_allocation_absence_observed=False)
  except BaseException as error:errors.append(type(error).__name__)
  result['cleanup']['errors']=errors;result['input_preservation']={f:{'expected_sha256':h,'observed_sha256':sha(f),'passed':sha(f)==h}for f,h in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256'];result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('owned_wrapper_list_released','scene_preserved','contexts_preserved','hip_dirty_unchanged','environment_unchanged','global_options_preserved','alarm_cancelled','alarm_handler_restored')));(root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
 if not result['complete']:raise RuntimeError('Standalone viewport descriptor diagnostic failed: '+str(primary))
main()
