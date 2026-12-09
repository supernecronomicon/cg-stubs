"""Observe six node-owned registration cases only in a new documented Python LOP cook."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types,uuid
from collections import UserDict
from types import MappingProxyType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());assert plan['target_identities']==['hou.LopNode.addLockedGeometry'];result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;owned=None;parameter=group=template=method=None;errors=[];primary=None;geo=point=None;global_owned=[];cook_module=None;cook_module_name=None
 def expired(signum,frame):raise TimeoutError('Locked-geometry mapping diagnostic deadline exceeded')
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
  for name in ('node','pwd','contextOptionNames','contextOption'):
   actual=vars(hou)[name];target=getattr(_hou,name)
   if type(actual)is types.BuiltinFunctionType:
    checks={'exact_native_alias':actual is target,'builtin_module':actual.__module__=='_hou','builtin_name':actual.__name__==name,'source_alias':any(isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id==name for t in n.targets)and isinstance(n.value,ast.Attribute)and isinstance(n.value.value,ast.Name)and n.value.value.id=='_hou'and n.value.attr==name for n in ast.walk(ast.parse(source.read_text())))}
   else:
    expected=next(x for x in reference.co_consts if type(x)is types.CodeType and x.co_name==name)
    checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'source_code':snapshot(actual.__code__)==snapshot(expected),'no_closure':actual.__closure__ is None,'builtin_target':type(target)is types.BuiltinFunctionType and target.__module__=='_hou'and target.__name__==name}
   result['source_bindings'][name]=checks;assert all(checks.values()),name
  from importlib import import_module
  portion=import_module('houpythonportion.Parm');portion_file=Path(portion.__file__).resolve();assert str(portion_file)==plan['parm_set_provider']['path']and sha(portion_file)==plan['parm_set_provider']['sha256']
  portion_ref=compile(portion_file.read_text(),str(portion_file),'exec',dont_inherit=True,optimize=sys.flags.optimize);expected_set=next(x for x in portion_ref.co_consts if type(x)is types.CodeType and x.co_name=='set');actual_set=vars(hou.Parm)['set']
  checks={'exact_function':type(actual_set)is types.FunctionType,'module_binding':actual_set is portion.set,'globals_are_portion':actual_set.__globals__ is vars(portion),'hou_binding':vars(portion).get('hou')is hou,'source_code':snapshot(actual_set.__code__)==snapshot(expected_set),'defaults':actual_set.__defaults__==(None,None)and actual_set.__kwdefaults__ is None,'no_closure':actual_set.__closure__ is None,'supported_value_classes':vars(portion)['_THE_SUPPORTED_PARM_VALUE_TYPES']==[float,int,str,bool,hou.Geometry,hou.ImageLayer,hou.NanoVDB,hou.DetachedAttrib,hou.CopCable,dict,hou.Ramp]};result['source_bindings']['Parm.set_pythonportion']=checks;assert all(checks.values())
  parent=hou.node('/stage');assert parent is not None
  before_scene=tuple(parent.children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_env=dict(os.environ)
  def global_options():
   names=hou.contextOptionNames();assert type(names)is tuple and all(type(x)is str for x in names)
   values={name:hou.contextOption(name)for name in names};assert all(type(x)in(str,float)for x in values.values());return values
  before_options=global_options();result['global_options_before']=before_options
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
  node_name='typing_locked_cook_'+uuid.uuid4().hex;assert all(n.name()!=node_name for n in before_scene)
  owned=parent.createNode('pythonscript',node_name=node_name,run_init_scripts=False,load_contents=False,exact_type_name=True,force_valid_node_name=False);result['owned_node_path']=owned.path();assert owned.path()=='/stage/'+node_name and not owned.children()
  result['setup_calls']=1;result['scene_mutating_setup_calls']=1
  result['setup_calls']+=1;geo=hou.Geometry()
  result['setup_calls']+=1;point=geo.createPoint();result['fixture_point_raw']=capture_payload(point)
  def geometry_state():
   points=geo.points();prims=geo.prims();positions=[];observed_point_types=[]
   for item in points[:64]:
    observed_point_types.append(type(item).__module__+'.'+type(item).__qualname__)
    if type(item)is hou.Point:
     vector=item.position()
     positions.append(tuple(vector[i]for i in (0,1,2))if type(vector)is hou.Vector3 else vector)
    else:positions.append(item)
   return {'point_count':len(points),'primitive_count':len(prims),'point_types':observed_point_types,'positions_raw':capture_payload(tuple(positions)),'capture_complete':len(points)<=64,'capture_limit':'At most64points; exact Point only, source-bound Vector3 fixed components0/1/2, no vector iterator.'}
  result['geometry_before']=geometry_state();fixture_errors=owned.errors();result['fixture_node_errors_raw']=capture_payload(fixture_errors)
  expected_geometry={'point_count':1,'primitive_count':0,'point_types':['hou.Point'],'positions_raw':capture_payload(((0.0,0.0,0.0),)),'capture_complete':True,'capture_limit':result['geometry_before']['capture_limit']}
  assert type(point)is hou.Point and result['geometry_before']==expected_geometry and type(fixture_errors)is tuple and not fixture_errors
  result['registry_removals']=[];result['support_calls']={'Node.errors':1,'geometry_state':1,'lop.removeLockedGeometry':0}
  result['cook_callback_entries']=0
  def run_cook(current_node):
   result['cook_callback_entries']+=1;assert result['cook_callback_entries']==1
   result['cook_node_path']=current_node.path();assert result['cook_node_path']==result['owned_node_path']
   result['setup_calls']+=1;stage=current_node.editableStage();result['editable_stage_raw']=capture_payload(stage);assert stage is not None
   entries={'t':'1.0'}
   for owner in plan['target_identities']:
    receiver=current_node;cls=hou.LopNode;method=receiver.addLockedGeometry
    assert type(method)is types.MethodType and method.__self__ is receiver and method.__func__ is vars(cls)['addLockedGeometry']
    for label,arg in [('dictionary',dict(entries)),('dictionary_subclass',MapDictionary(entries)),('read_only_proxy',MappingProxyType(dict(entries))),('user_dictionary',UserDict(entries)),('omitted',None),('explicit_none',None)]:
     identifier='typing_locked_'+uuid.uuid4().hex;row={'owner':owner,'label':label,'identifier':identifier,'input_before_raw':capture_payload(dict(arg))if arg is not None else capture_payload(None)};result['observations'].append(row);assert row['input_before_raw']['complete'];result['target_calls']+=1;error_type=None
     try:value=method(identifier,geo)if label=='omitted'else method(identifier,geo,arg)
     except Exception as error:
      error_type=type(error);row.update(observed_kind='exception',exception_type=error_type.__name__,exception_module=error_type.__module__,exception_message=str(error)[:4096])
     else:
      row.update(observed_kind='return',return_kind=type(value).__module__+'.'+type(value).__qualname__,raw_return_capture=capture_payload(value))
      if owner=='hou.lop.addLockedGeometry'and type(value)is str and value:global_owned.append(value)
     # Fresh postchecks precede contract assertions, including unexpected outcomes.
     row['input_after_raw']=capture_payload(dict(arg))if arg is not None else capture_payload(None);row['input_preserved']=row['input_after_raw']==row['input_before_raw']
     result['support_calls']['geometry_state']+=1
     try:row['geometry_after']=geometry_state()
     except Exception as error:row['geometry_after_error']={'type':type(error).__name__,'message':str(error)[:4096]}
     row['source_geometry_preserved']=row.get('geometry_after')==result['geometry_before']
     result['support_calls']['Node.errors']+=1
     try:errors_now=owned.errors();row['owned_node_errors_raw']=capture_payload(errors_now)
     except Exception as error:errors_now=None;row['owned_node_errors_read_error']={'type':type(error).__name__,'message':str(error)[:4096]}
     assert row['input_preserved']and row['source_geometry_preserved']and type(errors_now)is tuple and not errors_now
     if row['observed_kind']=='return':
      assert type(value)is str and value and row['raw_return_capture']['complete']
      if owner=='hou.lop.addLockedGeometry':
       removed=hou.lop.removeLockedGeometry(value);result['support_calls']['lop.removeLockedGeometry']+=1
       rec={'owner':owner,'label':label,'returned_identifier':value,'first_removal_raw':capture_payload(removed)};result['registry_removals'].append(rec);assert type(removed)is bool and removed
       global_owned.remove(value);again=hou.lop.removeLockedGeometry(value);result['support_calls']['lop.removeLockedGeometry']+=1;rec['second_removal_raw']=capture_payload(again);assert type(again)is bool and not again;rec['owned_removal_and_nonremovability_observed']=True
     else:assert error_type is TypeError and label not in ('dictionary','dictionary_subclass','omitted')
  cook_module_name='typing_locked_cook_'+uuid.uuid4().hex;assert cook_module_name not in sys.modules
  cook_module=types.ModuleType(cook_module_name);cook_module.run=run_cook;sys.modules[cook_module_name]=cook_module;result['owned_callback_module']=cook_module_name
  parameter=owned.parm('python');assert parameter is not None
  template=parameter.parmTemplate();result['code_parameter_metadata']={'runtime_type':type(template).__module__+'.'+type(template).__qualname__,'name':template.name(),'label':template.label(),'default_raw':capture_payload(template.defaultValue()),'current_unexpanded_raw':capture_payload(parameter.unexpandedString())}
  assert type(template)is hou.StringParmTemplate and result['code_parameter_metadata']['name']=='python'
  group=owned.parmTemplateGroup();result['maintain_state_templates']=[]
  for entry in group.entries():
   if entry.label()=='Maintain State':
    row={'name':entry.name(),'label':entry.label(),'runtime_type':type(entry).__module__+'.'+type(entry).__qualname__};result['maintain_state_templates'].append(row)
    if type(entry)is hou.ToggleParmTemplate:row['default_raw']=capture_payload(entry.defaultValue())
  code='import hou, sys\n_ctx = sys.modules['+repr(cook_module_name)+']\n_ctx.run(hou.pwd())\n'
  result['cook_code']=code;result['cook_code_sha256']=hashlib.sha256(code.encode()).hexdigest();result['setup_calls']+=1;result['scene_mutating_setup_calls']+=1
  parameter.set(code);result['code_after_set_raw']=capture_payload(parameter.unexpandedString());assert parameter.unexpandedString()==code
  result['callback_entries_after_parameter_set']=result['cook_callback_entries'];result['explicit_cook_calls']=0
  if result['cook_callback_entries']==0:
   result['explicit_cook_calls']=1;result['setup_calls']+=1;result['scene_mutating_setup_calls']+=1;owned.cook(force=True)
  result['callback_trigger']='explicit_forced_cook'if result['explicit_cook_calls']else'parameter_set'
  result['post_cook_errors_raw']=capture_payload(owned.errors());assert result['post_cook_errors_raw']==capture_payload(())
  assert result['cook_callback_entries']==1 and result['target_calls']==6
  assert result['target_calls']==6 and not result['forbidden_process_attempts']and not global_owned
  result['mapping_observations']={owner:{x['label']:x['observed_kind']for x in result['observations']if x['owner']==owner and x['label']in ('read_only_proxy','user_dictionary')}for owner in plan['target_identities']}
  result['confirmed_input_precision_owners']=[owner for owner,rows in result['mapping_observations'].items()if len(rows)==2 and all(v=='exception'for v in rows.values())]
  result['none_observations']={x['owner']:x['observed_kind']for x in result['observations']if x['label']=='explicit_none'}
  result['successful_returns']=sum(x['observed_kind']=='return'for x in result['observations']);result['TypeError_refusals']=sum(x['observed_kind']=='exception'for x in result['observations'])
  result['global_options_after']=global_options();assert result['global_options_after']==before_options
  result['diagnostic_limit']='Six node-owned container cases in a separately supported valid Python LOP cook context. Prior outside-cook dictionary OperationFailed remains failed prerequisite evidence, not a type refusal; no accepted global cases repeated. Source geometry/input preservation and exact string returns only; one fresh Python LOP cook and editableStage setup, no USD content edit or external layer loading and no general registry restoration. Prior global results are reused separately, not executed here. Node-owned registry absence is not directly observed; rely on documented owner lifetime plus observed node destruction and normal disposable-child exit. Broad mapping success independently falsifies narrowing. None observed independently; no predetermined refusal.'
  result['complete']=True
 except BaseException as error:primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
 finally:
  try:
   for identifier in list(global_owned):
    try:
     removed=hou.lop.removeLockedGeometry(identifier);result['support_calls']['lop.removeLockedGeometry']+=1;result['registry_removals'].append({'returned_identifier':identifier,'failure_cleanup':True,'first_removal_raw':capture_payload(removed)});assert type(removed)is bool and removed;global_owned.remove(identifier);again=hou.lop.removeLockedGeometry(identifier);result['support_calls']['lop.removeLockedGeometry']+=1;assert type(again)is bool and not again
    except BaseException as error:errors.append('global_registry_'+type(error).__name__)
   result['cleanup']['global_owned_returned_ids_cleared']=not global_owned
   if owned is not None:
    try:owned.destroy(False);owned=None;result['cleanup']['owned_node_destroyed']=True;result['cleanup']['owned_node_path_absent']=hou.node(result['owned_node_path'])is None
    except BaseException as error:errors.append('owned_node_'+type(error).__name__)
   result['cleanup'].update(node_registry_absence_observed=False,in_process_registry_absence_proved=False,full_registry_restoration_proved=False,node_registry_lifetime_basis='Primary SDK documentation ties node-owned entries to node destruction; no registry absence observation. Normal disposable-child exit is an additional boundary.')
   geo=point=None
   if cook_module_name is not None:
    assert sys.modules.get(cook_module_name)is cook_module;del sys.modules[cook_module_name];cook_module=None
   result['cleanup']['owned_callback_module_removed']=cook_module_name is None or cook_module_name not in sys.modules
   parameter=group=template=method=None;value=None
   if before_scene is not None:result['cleanup']['scene_preserved']=tuple(parent.children())==before_scene
   if before_contexts is not None:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
   if before_dirty is not None:result['cleanup']['hip_dirty_before']=before_dirty;result['cleanup']['hip_dirty_after']=hou.hipFile.hasUnsavedChanges();result['cleanup']['hip_dirty_unchanged']=result['cleanup']['hip_dirty_after']==before_dirty
   if before_env is not None:result['cleanup']['environment_unchanged']=dict(os.environ)==before_env
   if 'before_options'in locals():result['cleanup']['global_options_preserved']=global_options()==before_options
   signal.alarm(0);signal.signal(signal.SIGALRM,prior_handler);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==prior_handler)
  except BaseException as error:errors.append(type(error).__name__)
  result['cleanup']['errors']=errors;result['input_preservation']={f:{'expected_sha256':h,'observed_sha256':sha(f),'passed':sha(f)==h}for f,h in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256'];result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('owned_node_destroyed','owned_node_path_absent','global_owned_returned_ids_cleared','owned_callback_module_removed','scene_preserved','contexts_preserved','environment_unchanged','global_options_preserved','alarm_cancelled','alarm_handler_restored')));(root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
 if not result['complete']:raise RuntimeError('Node-cook locked-geometry diagnostic failed: '+str(primary))
main()
