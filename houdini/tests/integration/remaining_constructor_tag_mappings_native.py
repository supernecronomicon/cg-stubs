"""Observe supplied-tag mappings on separately owned remaining detached parameter constructors."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types
from collections import UserDict
from types import MappingProxyType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;owned=[];errors=[];primary=None
 def expired(signum,frame):raise TimeoutError('Detached remaining-constructor tag diagnostic deadline exceeded')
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
  class TagDictionary(dict):
      pass
  entries={'typing_tag_marker':'constructor-contract'}
  arguments=[('dictionary',dict(entries),'required_return'),('dictionary_subclass',TagDictionary(entries),'required_return'),('read_only_proxy',MappingProxyType(dict(entries)),'observe'),('user_dictionary',UserDict(entries),'observe'),('omitted_default',None,'required_return')]
  input_before={label:dict(arg)for label,arg,_ in arguments if arg is not None}
  result['setup_calls']=0;result['constructor_bindings']={}
  for class_name in plan['constructor_classes']:
   constructor=getattr(hou,class_name)
   binding={'public_class':type(constructor)is type,'public_module':constructor.__module__=='hou','public_name':constructor.__name__==class_name,'exact_declared_init':constructor.__init__ is vars(constructor)['__init__']}
   result['constructor_bindings'][class_name]=binding;assert all(binding.values())
   for index,(label,arg,expectation) in enumerate(arguments):
       row={'owner':'hou.'+class_name+'.__init__','label':label,'argument_kind':'omitted'if arg is None else type(arg).__module__+'.'+type(arg).__qualname__,'expectation':expectation,'same_entry_control':None if arg is None else dict(arg)}
       result['observations'].append(row);result['target_calls']+=1
       try:
           name='typing_tags_'+str(index)
           if class_name=='RampParmTemplate':positional=(name,'Typing tags',hou.rampParmType.Color)
           elif class_name=='SeparatorParmTemplate':positional=(name,)
           elif class_name=='DataParmTemplate':positional=(name,'Typing tags',1)
           elif class_name=='FolderSetParmTemplate':positional=(name,('First','Second'))
           else:raise AssertionError('Unselected constructor')
           if label=='omitted_default':value=constructor(*positional)
           else:value=constructor(*positional,tags=arg)
       except Exception as error:
           row.update(observed_kind='exception',exception_type=type(error).__name__,exception_module=type(error).__module__,exception_message=str(error)[:4096])
           assert expectation!='required_return'and type(error)is TypeError
       else:
           owned.append(value)
           row.update(observed_kind='return',return_kind=type(value).__module__+'.'+type(value).__qualname__)
           assert type(value)is constructor
           method=value.tags;binding={'exact_bound_method':type(method)is types.MethodType,'same_receiver':method.__self__ is value,'declared_function':method.__func__ is vars(hou.ParmTemplate)['tags']};row['tag_readback_binding']=binding;assert all(binding.values())
           tags=method();assert type(tags)is dict and all(type(k)is str and type(v)is str for k,v in tags.items());expected={}if label=='omitted_default'else entries;assert tags==expected
           row.update(tags=tags,exact_tag_readback=True,return_capture={'type':row['return_kind'],'tags':tags,'complete':True})
           method=None;value=None
       if arg is not None:
           assert dict(arg)==input_before[label]==entries
           row['input_preserved']=True
  assert result['target_calls']==20 and not result['forbidden_process_attempts']
  result['all_supplied_inputs_preserved']=all(dict(arg)==input_before[label]for label,arg,_ in arguments if arg is not None)
  assert result['all_supplied_inputs_preserved']
  result['successful_returns']=sum(x['observed_kind']=='return'for x in result['observations'])
  result['TypeError_refusals']=sum(x['observed_kind']=='exception'for x in result['observations'])
  result['per_owner']={}
  for class_name in plan['constructor_classes']:
   owner='hou.'+class_name+'.__init__';rows=[x for x in result['observations']if x['owner']==owner];assert len(rows)==5
   mapping={x['label']:x['observed_kind']for x in rows if x['label']in('read_only_proxy','user_dictionary')}
   result['per_owner'][owner]={'target_calls':5,'successful_returns':sum(x['observed_kind']=='return'for x in rows),'TypeError_refusals':sum(x['observed_kind']=='exception'for x in rows),'mapping_observations':mapping,'broad_mapping_acceptance_observed':any(v=='return'for v in mapping.values()),'annotation_mismatch_confirmed':all(v=='exception'for v in mapping.values())}
  result['broad_mapping_acceptance_observed']=any(x['broad_mapping_acceptance_observed']for x in result['per_owner'].values())
  result['annotation_mismatch_confirmed']=all(x['annotation_mismatch_confirmed']for x in result['per_owner'].values())
  result['diagnostic_conclusive']=True;result['diagnostic_limit']='Four independently bound constructors, five cases each: identical string entries supplied as dict/subclass/proxy/UserDict plus separate omitted tags. Required dict/subclass/default controls; exact class and tags readbacks. Proxy/UserDict acceptance falsifies narrowing for that owner; no evidence transfer. All20 constructor calls are targets, zero setup. Objects do not directly observe __init__ None. No other inputs/all Mapping implementations/UI/cook/discovery proof.';result['complete']=True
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
 if not result['complete']:raise RuntimeError('Detached remaining-constructor tag diagnostic failed: '+str(primary))
main()
