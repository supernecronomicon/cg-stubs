"""Observe only the three untouched LOP context-option input contracts."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types,uuid
from collections import UserDict
from types import MappingProxyType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;owned=None;parameter=group=template=method=None;errors=[];primary=None
 def expired(signum,frame):raise TimeoutError('LOP mapping diagnostic deadline exceeded')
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
  for name in ('node','contextOptionNames','contextOption'):
   actual=vars(hou)[name];target=getattr(_hou,name)
   if type(actual)is types.BuiltinFunctionType:
    checks={'exact_native_alias':actual is target,'builtin_module':actual.__module__=='_hou','builtin_name':actual.__name__==name,'source_alias':any(isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id==name for t in n.targets)and isinstance(n.value,ast.Attribute)and isinstance(n.value.value,ast.Name)and n.value.value.id=='_hou'and n.value.attr==name for n in ast.walk(ast.parse(source.read_text())))}
   else:
    expected=next(x for x in reference.co_consts if type(x)is types.CodeType and x.co_name==name)
    checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'source_code':snapshot(actual.__code__)==snapshot(expected),'no_closure':actual.__closure__ is None,'builtin_target':type(target)is types.BuiltinFunctionType and target.__module__=='_hou'and target.__name__==name}
   result['source_bindings'][name]=checks;assert all(checks.values()),name
  from importlib import import_module
  Sdf=import_module('pxr.Sdf');Usd=import_module('pxr.Usd')
  for name in ('pxr.Sdf','pxr.Usd','pxr.Sdf._sdf','pxr.Usd._usd'):
   module=import_module(name);f=Path(module.__file__).resolve();result['actual_providers'][name]={'path':str(f),'sha256':sha(f)};assert result['actual_providers'][name]in plan['usd_provider_allowed_files'][name]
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
  name='typing_lop_map_'+uuid.uuid4().hex;assert all(n.name()!=name for n in before_scene)
  owned=parent.createNode('primitive',node_name=name,run_init_scripts=False,load_contents=False,exact_type_name=True,force_valid_node_name=False);result['owned_node_path']=owned.path();assert owned.path()=='/stage/'+name and not owned.children()
  parameter=owned.parm('primpath');assert parameter is not None;primpath_value=parameter.unexpandedString();result['fixture_primpath_raw']=capture_payload(primpath_value);assert primpath_value=='/$OS'
  result['setup_calls']=1;result['scene_mutating_setup_calls']=1;result['fixture_primpath_unexpanded']='/$OS';result['fixture_parameter_reads']=1
  entries={'typing_context_text':'owned','typing_context_number':1.25};optional={'stagePrimStats','loadMasks','sourceLayerCount','layersAboveLayerBreak'}
  result['support_calls']={'Node.errors':0,'LopViewportLoadMasks.dumps':0};baseline={}
  for name in plan['selected_methods']:
   method=getattr(owned,name);assert type(method)is types.MethodType and method.__self__ is owned and method.__func__ is vars(hou.LopNode)[name]
   args=[('dictionary',dict(entries),'required_return'),('dictionary_subclass',MapDictionary(entries),'required_return'),('read_only_proxy',MappingProxyType(dict(entries)),'observe'),('user_dictionary',UserDict(entries),'observe'),('omitted',None,'required_return')]
   if name in optional:args.append(('explicit_none',None,'observe'))
   for label,arg,expectation in args:
    row={'owner':'hou.LopNode.'+name,'label':label,'expectation':expectation,'input_before_raw':capture_payload(dict(arg))if arg is not None else capture_payload(None)};result['observations'].append(row);assert row['input_before_raw']['complete'];result['target_calls']+=1
    try:value=method()if label=='omitted'else method(context_options=arg)
    except Exception as error:
     row.update(observed_kind='exception',exception_type=type(error).__name__,exception_module=type(error).__module__,exception_message=str(error)[:4096]);assert expectation!='required_return'and type(error)is TypeError
    else:
     row.update(observed_kind='return',return_kind=type(value).__module__+'.'+type(value).__qualname__,raw_target_return_capture=capture_payload(value))
     if name in ('activeLayer','sourceLayer'):
      assert isinstance(value,Sdf.Layer);row['nominal_class_passed']=True;raw={'type':'pxr.Sdf.Layer','nonnull':True,'limit':'Runtime nominal type only; no installed USD precision or layer content claim.'}
     elif name=='stage':
      assert isinstance(value,Usd.Stage);row['nominal_class_passed']=True;raw={'type':'pxr.Usd.Stage','nonnull':True,'limit':'Runtime nominal type only; no installed USD precision or stage content claim.'}
     elif name=='loadMasks':
      assert type(value)is hou.LopViewportLoadMasks;dump=value.dumps();result['support_calls']['LopViewportLoadMasks.dumps']+=1;row['mask_dump_raw']=capture_payload(dump);assert type(dump)is str;raw=row['mask_dump_raw'];row['mask_nominal_class_passed']=True
     else:
      if name in ('bestCamera','bestRenderSettings'):assert type(value)is str and value==''
      elif name=='sourceLayerCount':assert type(value)is int and value>=1
      elif name=='stagePrimStats':assert type(value)is dict and value and all(type(k)is str and type(v)is int for k,v in value.items())and any(v>0 for v in value.values())
      elif name=='layersAboveLayerBreak':assert type(value)is tuple and all(type(v)is str for v in value)
      else:raise AssertionError(name)
      raw=capture_payload(value);assert raw['complete']
     row['raw_return_capture']=raw
     if label=='dictionary':baseline[name]=raw
     else:assert raw==baseline[name]
     row['matches_dictionary_control']=True
    row['input_after_raw']=capture_payload(dict(arg))if arg is not None else capture_payload(None);assert row['input_after_raw']==row['input_before_raw'];row['input_preserved']=True
    errors_now=owned.errors();result['support_calls']['Node.errors']+=1;row['owned_node_errors_raw']=capture_payload(errors_now);assert type(errors_now)is tuple and not errors_now;row['owned_node_errors']=errors_now
  assert result['target_calls']==18 and not result['forbidden_process_attempts']
  result['mapping_observations']={name:{x['label']:x['observed_kind']for x in result['observations']if x['owner']=='hou.LopNode.'+name and x['label']in ('read_only_proxy','user_dictionary')}for name in plan['selected_methods']}
  result['confirmed_input_precision_owners']=[name for name,rows in result['mapping_observations'].items()if all(v=='exception'for v in rows.values())]
  result['none_observations']={x['owner']:x['observed_kind']for x in result['observations']if x['label']=='explicit_none'}
  result['successful_returns']=sum(x['observed_kind']=='return'for x in result['observations']);result['TypeError_refusals']=sum(x['observed_kind']=='exception'for x in result['observations'])
  result['global_options_after']=global_options();assert result['global_options_after']==before_options
  result['diagnostic_limit']='One owned primitive,18selected calls:dict/subclass/proxy/UserDict/omitted plus independently observedNone for only loadMasks/sourceLayerCount/layersAboveLayerBreak. Prior30completed cases and stagePrimStatsNone refusal are reused with exact partial-run limits; none replayed. Same documented string/float entries. Broad mapping success independently falsifies narrowing. USD returns checked nominally at runtime only; installed provider remains absent. Primitive/hou captures and mask dump compare with dictionary controls; no external files, render,UI or scene-wide proof.'
  result['complete']=True
 except BaseException as error:primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
 finally:
  try:
   if owned is not None:owned.destroy(False);owned=None;result['cleanup']['owned_node_destroyed']=True
   parameter=group=template=method=None;value=None
   if before_scene is not None:result['cleanup']['scene_preserved']=tuple(parent.children())==before_scene
   if before_contexts is not None:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
   if before_dirty is not None:result['cleanup']['hip_dirty_before']=before_dirty;result['cleanup']['hip_dirty_after']=hou.hipFile.hasUnsavedChanges();result['cleanup']['hip_dirty_unchanged']=result['cleanup']['hip_dirty_after']==before_dirty
   if before_env is not None:result['cleanup']['environment_unchanged']=dict(os.environ)==before_env
   if 'before_options'in locals():result['cleanup']['global_options_preserved']=global_options()==before_options
   signal.alarm(0);signal.signal(signal.SIGALRM,prior_handler);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==prior_handler)
  except BaseException as error:errors.append(type(error).__name__)
  result['cleanup']['errors']=errors;result['input_preservation']={f:{'expected_sha256':h,'observed_sha256':sha(f),'passed':sha(f)==h}for f,h in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256'];result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('owned_node_destroyed','scene_preserved','contexts_preserved','environment_unchanged','global_options_preserved','alarm_cancelled','alarm_handler_restored')));(root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
 if not result['complete']:raise RuntimeError('LOP mapping diagnostic failed: '+str(primary))
main()
