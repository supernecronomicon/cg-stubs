"""Observe mapping inputs on one detached transform verb."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types
from collections import UserDict
from types import MappingProxyType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;owned=[];errors=[];primary=None
 def expired(signum,frame):raise TimeoutError('Detached verb map diagnostic deadline exceeded')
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
   cn,name=row['class'],row['method'];expected=next(x for x in classes[cn].co_consts if type(x)is types.CodeType and x.co_name==name);actual=vars(getattr(hou,cn))[name];nn=row.get('native_target',cn+'_'+name);target=getattr(_hou,nn);checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__ is None and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(target)is types.BuiltinFunctionType and target.__module__=='_hou'and target.__name__==nn};result['source_bindings'][cn+'.'+name]=checks;assert all(checks.values()),(cn,name)
   if name=='__init__':
    init=getattr(_hou,cn+'_swiginit');checks={'builtin_target':type(init)is types.BuiltinFunctionType and init.__module__=='_hou'and init.__name__==cn+'_swiginit'};result['source_bindings'][cn+'_swiginit']=checks;assert all(checks.values())
  before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_env=dict(os.environ)
  def capture_payload(value,depth=0):
   kind=type(value);identity={'type':kind.__module__+'.'+kind.__qualname__}
   if depth>8:return {**identity,'complete':False,'limit':'Capture depth exceeds eight; no arbitrary object traversal.'}
   if kind in (str,int,bool,bytes,float,complex,type(None)):
    return {**identity,'payload':ns['code_value'](value),'complete':True}
   if kind is hou.Vector3:
    getter=value.__getitem__;checks={'exact_bound_method':type(getter)is types.MethodType,'same_receiver':getter.__self__ is value,'declared_function':getter.__func__ is vars(hou.Vector3)['__getitem__']}
    assert all(checks.values())
    components=[]
    for index in (0,1,2):
     result['support_vector_component_reads']=result.get('support_vector_component_reads',0)+1
     assert result['support_vector_component_reads']<=plan['maximum_support_vector_component_reads']
     component=getter(index);components.append(capture_payload(component,depth+1))
     assert type(component)is float
    return {**identity,'components':components,'length':3,'complete':all(x['complete']for x in components),'source_bound_component_getter':checks}
   if isinstance(value,hou.EnumValue):return {**identity,'public_enum_name':value.name(),'complete':True}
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
  result['setup_calls']=2
  setup_function=hou.sopNodeTypeCategory;expected=classes['sopNodeTypeCategory'];native_setup=_hou.sopNodeTypeCategory
  setup_checks={'exact_function':type(setup_function)is types.FunctionType,'globals_are_hou':setup_function.__globals__ is vars(hou),'extension_binding':setup_function.__globals__.get('_hou')is _hou,'defaults':setup_function.__defaults__ is None and setup_function.__kwdefaults__ is None,'no_closure':setup_function.__closure__ is None,'source_code':snapshot(setup_function.__code__)==snapshot(expected),'builtin_target':type(native_setup)is types.BuiltinFunctionType and native_setup.__module__=='_hou'and native_setup.__name__=='sopNodeTypeCategory'}
  result['setup_source_binding']=setup_checks;assert all(setup_checks.values())
  category=setup_function()
  result['category_receiver']={'type':type(category).__module__+'.'+type(category).__qualname__,'is_OpNodeTypeCategory':isinstance(category,hou.OpNodeTypeCategory)}
  assert isinstance(category,hou.OpNodeTypeCategory)
  retrieve=category.nodeVerb
  category_checks={'exact_bound_method':type(retrieve)is types.MethodType,'same_receiver':retrieve.__self__ is category,'declared_function':retrieve.__func__ is vars(hou.OpNodeTypeCategory)['nodeVerb']}
  result['category_method_binding']=category_checks;assert all(category_checks.values())
  verb=retrieve('xform')
  result['setup_receiver']={'type':type(verb).__module__+'.'+type(verb).__qualname__,'is_SopVerb':isinstance(verb,hou.SopVerb)}
  assert isinstance(verb,hou.SopVerb)
  owned.append(verb)
  method=verb.setParms
  checks={'exact_bound_method':type(method)is types.MethodType,'same_receiver':method.__self__ is verb,'declared_function':method.__func__ is vars(hou.OpVerb)['setParms']}
  result['target_binding']=checks;assert all(checks.values())
  read=verb.parms
  assert type(read)is types.MethodType and read.__self__ is verb and read.__func__ is vars(hou.OpVerb)['parms']
  initial=read();result['initial_parameters_raw']=capture_payload(initial);result['support_parameter_reads']=1
  assert type(initial)is dict and result['initial_parameters_raw']['complete'] and 't'in initial
  entries={'t':(2,3,4)}
  arguments=[('dictionary',dict(entries),'required_return'),('dictionary_subclass',MapDictionary(entries),'required_return'),('read_only_proxy',MappingProxyType(dict(entries)),'observe'),('user_dictionary',UserDict(entries),'observe'),('empty_dictionary',{},'required_return')]
  originals={label:dict(arg)for label,arg,_ in arguments}
  for label,arg,expectation in arguments:
   before=read();result['support_parameter_reads']+=1
   row={'owner':'hou.OpVerb.setParms','label':label,'argument_kind':type(arg).__module__+'.'+type(arg).__qualname__,'expectation':expectation,'input_before_raw':capture_payload(dict(arg)),'parameters_before_raw':capture_payload(before)}
   result['observations'].append(row)
   assert type(before)is dict and row['parameters_before_raw']['complete'] and row['input_before_raw']['complete']
   row['pre_call_capture_validated']=True
   result['target_calls']+=1
   try:value=method(arg)
   except Exception as error:
    row.update(observed_kind='exception',exception_type=type(error).__name__,exception_module=type(error).__module__,exception_message=str(error)[:4096]);assert expectation!='required_return'and type(error)is TypeError
   else:
    row.update(observed_kind='return',return_kind=type(value).__module__+'.'+type(value).__qualname__,raw_return_capture=capture_payload(value));assert value is None
   after=read();result['support_parameter_reads']+=1;row['parameters_after_raw']=capture_payload(after)
   assert row['parameters_before_raw']['complete']and row['parameters_after_raw']['complete']
   before_snapshot={x['key']['payload']['value']:x['value']for x in row['parameters_before_raw']['items']}
   after_snapshot={x['key']['payload']['value']:x['value']for x in row['parameters_after_raw']['items']}
   if row['observed_kind']=='exception'or label=='empty_dictionary':assert after_snapshot==before_snapshot;row['parameters_preserved']=True
   else:
    translation=after_snapshot['t'];assert translation['type']=='hou.Vector3'and [x['payload']for x in translation['components']]==[ns['code_value'](float(x))for x in (2,3,4)]
    assert {k:v for k,v in after_snapshot.items()if k!='t'}=={k:v for k,v in before_snapshot.items()if k!='t'}
    row['exact_translation_readback']=True;row['other_parameters_preserved']=True
   row['input_after_raw']=capture_payload(dict(arg));assert dict(arg)==originals[label];row['input_preserved']=True
  assert result['target_calls']==5 and not result['forbidden_process_attempts']
  result['successful_returns']=sum(x['observed_kind']=='return'for x in result['observations'])
  result['TypeError_refusals']=sum(x['observed_kind']=='exception'for x in result['observations'])
  mappings={x['label']:x['observed_kind']for x in result['observations']if x['label']in ['read_only_proxy','user_dictionary']}
  result['mapping_observations']=mappings
  result['broad_mapping_acceptance_observed']=any(v=='return'for v in mappings.values())
  result['annotation_mismatch_confirmed']=all(v=='exception'for v in mappings.values())
  result['diagnostic_conclusive']=True
  result['diagnostic_limit']='Five outer-map controls on one detached transform verb plus two receiver setup queries and eleven parameter readbacks. Exact return/exception and full finite parameter snapshots retained before assertions; successful nonempty calls require translation tuple and unchanged other parameters; empty/refusal controls preserve parameters. Inputs/scene/context/dirty/environment preserved. No execute, cooking, scene nodes, UI, nested multiparm input, all mappings, new owner or whole generation claim. Broad Mapping acceptance falsifies narrowing; control or incomplete-capture failure stops without fixture hunting.'
  result['complete']=True
 except BaseException as error:primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
 finally:
  try:
   if before_scene is not None:result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
   if before_contexts is not None:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
   if before_dirty is not None:result['cleanup']['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
   if before_env is not None:result['cleanup']['environment_unchanged']=dict(os.environ)==before_env
   owned.clear();result['cleanup']['owned_reference_list_cleared']=not owned
   signal.alarm(0);signal.signal(signal.SIGALRM,prior_handler);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==prior_handler)
  except BaseException as error:errors.append(type(error).__name__)
  result['cleanup']['errors']=errors;result['input_preservation']={f:{'expected_sha256':h,'observed_sha256':sha(f),'passed':sha(f)==h}for f,h in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256'];result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('scene_preserved','contexts_preserved','hip_dirty_preserved','environment_unchanged','owned_reference_list_cleared','alarm_cancelled','alarm_handler_restored')));(root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
 if not result['complete']:raise RuntimeError('Detached verb map diagnostic failed: '+str(primary))
main()
