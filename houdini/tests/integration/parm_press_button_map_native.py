"""Observe outer mapping inputs and exact delivery on an owned parameter button."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types,uuid
from collections import UserDict
from types import MappingProxyType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;owned=None;parameter=group=template=method=None;errors=[];primary=None
 def expired(signum,frame):raise TimeoutError('Parameter button map diagnostic deadline exceeded')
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
   cn,name=row['class'],row['method'];expected=next(x for x in classes[cn].co_consts if type(x)is types.CodeType and x.co_name==name);owner=type(hou.hmath)if cn=='hmath'else getattr(hou,cn);actual=vars(owner)[name];nn=row.get('native_target',cn+'_'+name);target=getattr(_hou,nn);checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if row['expected_defaults']else None)and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(target)is types.BuiltinFunctionType and target.__module__=='_hou'and target.__name__==nn};result['source_bindings'][cn+'.'+name]=checks;assert all(checks.values()),(cn,name)
   if name=='__init__':
    init=getattr(_hou,cn+'_swiginit');checks={'builtin_target':type(init)is types.BuiltinFunctionType and init.__module__=='_hou'and init.__name__==cn+'_swiginit'};result['source_bindings'][cn+'_swiginit']=checks;assert all(checks.values())
  before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_env=dict(os.environ)
  def capture_payload(value,depth=0):
   kind=type(value);identity={'type':kind.__module__+'.'+kind.__qualname__}
   if depth>8:return {**identity,'complete':False,'limit':'Capture depth exceeds eight; no arbitrary object traversal.'}
   if kind in (str,int,bool,bytes,float,complex,type(None)):
    return {**identity,'payload':ns['code_value'](value),'complete':True}
   if kind in (dict,list,tuple):
    length=len(value);items=[]
    if kind is dict:
     for index,(key,item)in enumerate(dict.items(value)):
      if index>=64:break
      items.append({'key':capture_payload(key,depth+1),'value':capture_payload(item,depth+1)})
     complete=length<=64 and all(x['key']['complete']and x['value']['complete']for x in items)
    else:
     items=[capture_payload(item,depth+1)for item in value[:64]];complete=length<=64 and all(x['complete']for x in items)
    return {**identity,'length':length,'items':items,'complete':complete,'capture_limit':'First64entries/depth8; exact built-in containers only.'}
   return {**identity,'complete':False,'limit':'Opaque object: no repr, arbitrary iterator, attribute walk or undocumented SDK call.'}
  class MapDictionary(dict):
   pass
  parent=hou.node('/obj');name='typing_button_map_'+uuid.uuid4().hex;result['owned_node_name']=name;assert all(n.name()!=name for n in before_scene)
  owned=parent.createNode('geo',node_name=name,run_init_scripts=False,load_contents=False,exact_type_name=True,force_valid_node_name=False);result['scene_mutating_setup_calls']+=1;result['owned_node_path']=owned.path();assert owned.path()=='/obj/'+name and not owned.children()
  key='typing_button_map_capture';callback=plan['callback_script'];assert callback=="node = kwargs['node']\nprevious = node.cachedUserData('typing_button_map_capture')\nassert type(previous) is dict and type(previous['count']) is int\nnode.setCachedUserData('typing_button_map_capture', {'token': previous['token'], 'count': previous['count'] + 1, 'node_path': node.path(), 'entries': {k: kwargs[k] for k in ('int_value', 'bool_value', 'float_value', 'text_value') if k in kwargs}})"
  group=owned.parmTemplateGroup();template=hou.ButtonParmTemplate('typing_button_map','Owned button map',script_callback=callback,script_callback_language=hou.scriptLanguage.Python);group.append(template);owned.setParmTemplateGroup(group,False);result['scene_mutating_setup_calls']+=1
  parameter=owned.parm('typing_button_map');assert parameter is not None;method=parameter.pressButton;binding={'exact_bound_method':type(method)is types.MethodType,'same_receiver':method.__self__ is parameter,'declared_function':method.__func__ is vars(hou.Parm)['pressButton']};result['target_binding']=binding;assert all(binding.values())
  entries={'int_value':17,'bool_value':True,'float_value':1.25,'text_value':'owned'}
  arguments=[('dictionary',dict(entries),'required_return'),('dictionary_subclass',MapDictionary(entries),'required_return'),('read_only_proxy',MappingProxyType(dict(entries)),'observe'),('user_dictionary',UserDict(entries),'observe'),('omitted_arguments',None,'required_return')]
  originals={label:dict(arg)for label,arg,_ in arguments if arg is not None};result['setup_calls']=3;result['callback_sentinel_writes']=0;result['callback_readbacks']=0
  for label,arg,expectation in arguments:
   nonce=label+'_'+uuid.uuid4().hex;sentinel={'token':nonce,'count':0,'node_path':None,'entries':None};owned.setCachedUserData(key,sentinel);result['callback_sentinel_writes']+=1
   before=owned.cachedUserData(key);assert before==sentinel and before['token']==nonce and type(before['count'])is int and before['count']==0
   row={'owner':'hou.Parm.pressButton','label':label,'argument_kind':'omitted'if arg is None else type(arg).__module__+'.'+type(arg).__qualname__,'expectation':expectation,'input_before_raw':capture_payload(dict(arg))if arg is not None else capture_payload(None),'callback_before_raw':capture_payload(before),'callback_nonce':nonce};result['observations'].append(row);assert row['input_before_raw']['complete']and row['callback_before_raw']['complete']
   result['target_calls']+=1
   try:value=method()if arg is None else method(arg)
   except Exception as error:
    row.update(observed_kind='exception',exception_type=type(error).__name__,exception_module=type(error).__module__,exception_message=str(error)[:4096]);assert expectation!='required_return'and type(error)is TypeError
   else:
    row.update(observed_kind='return',return_kind=type(value).__module__+'.'+type(value).__qualname__,raw_return_capture=capture_payload(value));assert value is None
   after=owned.cachedUserData(key);result['callback_readbacks']+=1;row['callback_after_raw']=capture_payload(after);assert row['callback_after_raw']['complete']and type(after)is dict and after['token']==nonce and type(after['count'])is int
   row['callback_count']=after['count'];expected={}if arg is None else entries
   if row['observed_kind']=='return':
    assert after['count']==1 and after['node_path']==result['owned_node_path']and type(after['entries'])is dict and set(after['entries'])==set(expected)
    assert capture_payload(after['entries'])==capture_payload(expected);row['exact_callback_delivery_passed']=True
   else:assert after==sentinel and after['count']==0;row['no_callback_on_refusal']=True
   row['input_after_raw']=capture_payload(dict(arg))if arg is not None else capture_payload(None);assert row['input_after_raw']['complete']and row['input_after_raw']==row['input_before_raw'];row['input_preserved']=True
  assert result['target_calls']==5 and not result['forbidden_process_attempts']
  result['successful_returns']=sum(x['observed_kind']=='return'for x in result['observations'])
  result['TypeError_refusals']=sum(x['observed_kind']=='exception'for x in result['observations'])
  mappings={x['label']:x['observed_kind']for x in result['observations']if x['label']in ['read_only_proxy','user_dictionary']}
  result['mapping_observations']=mappings;result['broad_mapping_acceptance_observed']=any(v=='return'for v in mappings.values());result['annotation_mismatch_confirmed']=all(v=='exception'for v in mappings.values())
  result['diagnostic_conclusive']=True
  result['diagnostic_limit']='Five selected callback calls on one disposable owned button, four identical documented scalar entries and omitted arguments. Fresh per-call nonce/count/sentinel, exact source-bound callback delivery and refusals. No other callbacks, unsupported native values, UI, cooking, full scene or all mappings claim. Owned node destroyed; dirty state reported rather than restoration claimed. Broad mapping acceptance falsifies narrowing.'
  result['complete']=True
 except BaseException as error:primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
 finally:
  try:
   if owned is not None:owned.destroy(False);owned=None;result['cleanup']['owned_node_destroyed']=True
   parameter=group=template=method=None
   if before_scene is not None:result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
   if before_contexts is not None:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
   if before_dirty is not None:result['cleanup']['hip_dirty_before']=before_dirty;result['cleanup']['hip_dirty_after']=hou.hipFile.hasUnsavedChanges();result['cleanup']['hip_dirty_unchanged']=result['cleanup']['hip_dirty_after']==before_dirty
   if before_env is not None:result['cleanup']['environment_unchanged']=dict(os.environ)==before_env
   result['cleanup']['owned_reference_list_cleared']=owned is parameter is group is template is method is None
   signal.alarm(0);signal.signal(signal.SIGALRM,prior_handler);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==prior_handler)
  except BaseException as error:errors.append(type(error).__name__)
  result['cleanup']['errors']=errors;result['input_preservation']={f:{'expected_sha256':h,'observed_sha256':sha(f),'passed':sha(f)==h}for f,h in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256'];result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('owned_node_destroyed','scene_preserved','contexts_preserved','environment_unchanged','owned_reference_list_cleared','alarm_cancelled','alarm_handler_restored')));(root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
 if not result['complete']:raise RuntimeError('Parameter button map diagnostic failed: '+str(primary))
main()
