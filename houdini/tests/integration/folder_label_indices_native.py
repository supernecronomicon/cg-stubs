"""Observe folder label paths on detached owned templates; never edit a scene."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;owned=[];errors=[];primary=None
 def expired(signum,frame):raise TimeoutError('Detached folder-index diagnostic deadline exceeded')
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
  inner=hou.FolderParmTemplate('typing_inner','Inner',parm_templates=());outer=hou.FolderParmTemplate('typing_outer','Outer',parm_templates=(inner,));group=hou.ParmTemplateGroup((outer,));owned.extend((inner,outer,group));assert type(inner)is type(outer)is hou.FolderParmTemplate and type(group)is hou.ParmTemplateGroup
  def group_snapshot():
   script=group.asDialogScript();assert type(script)is str;entries=group.entries();assert len(entries)==1;top=entries[0];children=top.parmTemplates();assert len(children)==1;child=children[0];assert child.parmTemplates()==();return {'script_sha256':hashlib.sha256(script.encode()).hexdigest(),'script_length':len(script),'shape':[[top.name(),top.label()],[child.name(),child.label()]],'inner_empty':True}
  initial=group_snapshot();assert initial['shape']==[['typing_outer','Outer'],['typing_inner','Inner']];result['group_before']=initial
  method=group.findIndicesForFolder;checks={'exact_bound_method':type(method)is types.MethodType,'same_receiver':method.__self__ is group,'declared_function':method.__func__ is vars(hou.ParmTemplateGroup)['findIndicesForFolder']};result['receiver_binding']=checks;assert all(checks.values())
  cases=[('single_label','Outer',(0,),None),('tuple_label_path',('Outer','Inner'),(0,0),None),('list_label_path',['Outer','Inner'],(0,0),None),('missing_label','No such owned folder',(),None),('template_refusal',inner,None,'TypeError'),('mixed_path_refusal',('Outer',17),None,'TypeError'),('scalar_refusal',17,None,'TypeError')]
  for label,arg,expected,exception in cases:
   row={'label':label,'argument_kind':type(arg).__name__,'expected_return':expected,'expected_exception':exception};result['observations'].append(row);result['target_calls']+=1;before=group_snapshot()
   try:value=method(arg)
   except Exception as error:
    row.update(observed_kind='exception',exception_type=type(error).__name__,exception_module=type(error).__module__,exception_message=str(error)[:4096]);assert exception=='TypeError'and type(error)is TypeError
   else:
    row.update(observed_kind='return',return_kind=type(value).__name__,return_capture={'type':type(value).__module__+'.'+type(value).__qualname__,'complete':False})
    if type(value)in (int,bool,type(None)):row['return_capture'].update(value=value,complete=True)
    elif type(value)is str:row['return_capture'].update(value=value[:256],length=len(value),complete=len(value)<=256)
    elif type(value)in (tuple,list):
     row['return_capture'].update(length=len(value),items=[{'type':type(x).__module__+'.'+type(x).__qualname__,**({'value':x}if type(x)in(int,bool,str,type(None))and(type(x)is not str or len(x)<=256)else{})}for x in value[:16]],complete=len(value)<=16 and all(type(x)is int for x in value[:16]))
    assert exception is None and type(value)is tuple and value==expected and all(type(x)is int for x in value)
    row.update(return_value=value,element_kinds=[type(x).__name__ for x in value])
   row['group_preserved']=group_snapshot()==before==initial;assert row['group_preserved']
  assert result['target_calls']==7 and not result['forbidden_process_attempts'];result['group_after']=group_snapshot();result['successful_returns']=sum(x['observed_kind']=='return'for x in result['observations']);result['expected_refusals']=sum(x['observed_kind']=='exception'for x in result['observations']);assert result['successful_returns']==4 and result['expected_refusals']==3
  result['diagnostic_conclusive']=True;result['diagnostic_limit']='One exact public method, seven fixed calls on detached owned folder templates only: four literal index returns and three argument refusals. No scene node/interface mutation, GUI, cooking, callback or archive operation. No universal custom Sequence claim or new owner discovery.';result['complete']=True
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
 if not result['complete']:raise RuntimeError('Detached folder-index diagnostic failed: '+str(primary))
main()
