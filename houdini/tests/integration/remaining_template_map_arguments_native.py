"""Observe two remaining public template map arguments independently."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types
from collections import UserDict
from types import MappingProxyType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;owned=[];errors=[];primary=None
 def expired(signum,frame):raise TimeoutError('Detached template map argument diagnostic deadline exceeded')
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
  condition_type=hou.parmCondType.DisableWhen;condition_rule='{ enablefeature == 1 count > 10 }'
  result['condition_enum_binding']={'public_EnumValue':isinstance(condition_type,hou.EnumValue),'same_native_cvar_value':condition_type==_hou.cvar.parmCondType_DisableWhen,'public_name':condition_type.name()=='DisableWhen'};assert all(result['condition_enum_binding'].values())
  folder_entries={condition_type:condition_rule};script_entries={'typing_header_marker':'map-contract'}
  def encode_entries(entries):
   if not entries:return {}
   key,value=next(iter(entries.items()));assert len(entries)==1
   if isinstance(key,hou.EnumValue):assert key==condition_type and value==condition_rule;return {'hou.parmCondType.DisableWhen':value}
   assert key=='typing_header_marker'and value=='map-contract';return {key:value}
  result['setup_calls']=1;group=hou.ParmTemplateGroup();owned.append(group)
  result['setup_observations']=[{'owner':'hou.ParmTemplateGroup.__init__','observed_kind':'return','return_kind':type(group).__module__+'.'+type(group).__qualname__,'raw_return_capture':capture_payload(group),'complete':False}]
  assert type(group)is hou.ParmTemplateGroup;result['setup_observations'][0]['complete']=True
  group_entries_value=group.entries();result['group_entries_before_raw']=capture_payload(group_entries_value);group_entries=tuple(group_entries_value);assert group_entries==();result['support_group_entry_reads']=1
  result['constructor_bindings']={}
  for cls in ['FolderParmTemplate','ParmTemplateGroup']:
   value=getattr(hou,cls);checks={'public_class':type(value)is type,'public_module':value.__module__=='hou','public_name':value.__name__==cls,'exact_declared_init':value.__init__ is vars(value)['__init__']};assert all(checks.values());result['constructor_bindings'][cls]=checks
  outputs={};result['all_supplied_inputs_preserved']=True
  for owner,parameter,entries in [('hou.FolderParmTemplate.__init__','tab_conditionals',folder_entries),('hou.ParmTemplateGroup.asDialogScript','script_tags',script_entries)]:
   arguments=[('dictionary',dict(entries),'required_return'),('dictionary_subclass',MapDictionary(entries),'required_return'),('read_only_proxy',MappingProxyType(dict(entries)),'observe'),('user_dictionary',UserDict(entries),'observe'),('omitted_default',None,'required_return')]
   initial={label:dict(arg)for label,arg,_ in arguments if arg is not None}
   for index,(label,arg,expectation)in enumerate(arguments):
    row={'owner':owner,'parameter':parameter,'label':label,'argument_kind':'omitted'if arg is None else type(arg).__module__+'.'+type(arg).__qualname__,'expectation':expectation,'same_entry_control':None if arg is None else encode_entries(dict(arg))};result['observations'].append(row);result['target_calls']+=1
    try:
     if parameter=='tab_conditionals':value=hou.FolderParmTemplate('typing_tab_'+str(index),'Tab rules',**({}if arg is None else{parameter:arg}))
     else:
      method=group.asDialogScript;checks={'exact_bound_method':type(method)is types.MethodType,'same_receiver':method.__self__ is group,'declared_function':method.__func__ is vars(hou.ParmTemplateGroup)['asDialogScript']};row['target_binding']=checks;assert all(checks.values());value=method(**({}if arg is None else{parameter:arg}))
    except Exception as error:
     row.update(observed_kind='exception',exception_type=type(error).__name__,exception_module=type(error).__module__,exception_message=str(error)[:4096]);assert expectation!='required_return'and type(error)is TypeError
    else:
     row.update(observed_kind='return',return_kind=type(value).__module__+'.'+type(value).__qualname__,raw_return_capture=capture_payload(value))
     if parameter=='tab_conditionals':
      assert type(value)is hou.FolderParmTemplate;owned.append(value);method=value.tabConditionals;checks={'exact_bound_method':type(method)is types.MethodType,'same_receiver':method.__self__ is value,'declared_function':method.__func__ is vars(hou.FolderParmTemplate)['tabConditionals']};row['readback_binding']=checks;assert all(checks.values());stored=method();row['raw_tab_conditions_capture']=capture_payload(stored);assert type(stored)is dict and stored==({}if arg is None else entries);row['stored_tab_conditions']=encode_entries(stored);row['exact_readback']=True;row['return_capture']={'type':row['return_kind'],'tab_conditionals':row['stored_tab_conditions'],'complete':True}
     else:
      assert type(value)is str;row['return_capture']={'type':'builtins.str','value':value,'complete':True};row['header_marker_count']=value.count('typing_header_marker');row['header_value_count']=value.count('map-contract');row['parmtag_count']=value.count('parmtag')
      if arg is None:assert row['header_marker_count']==row['header_value_count']==0
      else:assert row['header_marker_count']==row['header_value_count']==row['parmtag_count']==1
      outputs[label]=value
     method=None;value=None
    if arg is not None:assert dict(arg)==initial[label]==entries;row['input_preserved']=True
   assert all(dict(arg)==initial[label]for label,arg,_ in arguments if arg is not None)
  assert outputs['dictionary']==outputs['dictionary_subclass'];result['script_dictionary_subclass_output_exact']=True
  group_entries_after=group.entries();result['group_entries_after_raw']=capture_payload(group_entries_after);assert tuple(group_entries_after)==group_entries;result['support_group_entry_reads']+=1;result['group_entries_preserved']=True
  assert result['target_calls']==10 and not result['forbidden_process_attempts'];result['successful_returns']=sum(x['observed_kind']=='return'for x in result['observations']);result['TypeError_refusals']=sum(x['observed_kind']=='exception'for x in result['observations']);result['per_owner']={}
  for owner in plan['target_identities']:
   rows=[x for x in result['observations']if x['owner']==owner];assert len(rows)==5;mapping={x['label']:x['observed_kind']for x in rows if x['label']in ['read_only_proxy','user_dictionary']};result['per_owner'][owner]={'target_calls':5,'successful_returns':sum(x['observed_kind']=='return'for x in rows),'TypeError_refusals':sum(x['observed_kind']=='exception'for x in rows),'mapping_observations':mapping,'broad_mapping_acceptance_observed':any(v=='return'for v in mapping.values()),'annotation_mismatch_confirmed':all(v=='exception'for v in mapping.values())}
  result['broad_mapping_acceptance_observed']=any(x['broad_mapping_acceptance_observed']for x in result['per_owner'].values());result['annotation_mismatch_confirmed']=all(x['annotation_mismatch_confirmed']for x in result['per_owner'].values());result['diagnostic_conclusive']=True
  result['diagnostic_limit']='Two independently bound public map arguments, five cases each,10targets1empty-group setup/zero scene mutation. Required dict/subclass/default controls; either proxy/UserDict acceptance defeats narrowing per owner. Actual enum-key tab readbacks and complete dialog-script strings/marker counts/equal dict-subclass strings recorded; no guessed menu tokens or script parser. Supplied inputs and empty group entries preserved. Raw target returns, tab maps and setup/support reads captured before assertions; exact primitives/bytes/container entries and enum names retained, opaque or depth/size-limited captures explicitly incomplete without unsafe traversal. No condition evaluation, scene/UI/cook/assets/other Mapping/keys/rules/direct __init__None/full-generation/discovery proof. Prior conditionals/tags behavior supplies no result.';result['complete']=True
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
 if not result['complete']:raise RuntimeError('Detached template map argument diagnostic failed: '+str(primary))
main()
