"""Observe dictionary versus read-only mapping inputs on one owned detached parameter template."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types,ctypes
from collections.abc import Mapping
from types import MappingProxyType
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text());result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'observations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls':0,'scene_mutating_setup_calls':0};prior_handler=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_env=None;owned=[];errors=[];primary=None
 def expired(signum,frame):raise TimeoutError('Detached parameter-tag mapping diagnostic deadline exceeded')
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
  class ReadOnlyTags(Mapping):
      def __init__(self):
          self.calls = {'getitem': 0, 'iter': 0, 'len': 0, 'items': 0}
          self.data = {'typing_tag_marker': 'read-only-mapping'}
      def __getitem__(self, key):
          self.calls['getitem'] += 1
          return self.data[key]
      def __iter__(self):
          self.calls['iter'] += 1
          return iter(self.data)
      def __len__(self):
          self.calls['len'] += 1
          return len(self.data)
      def items(self):
          self.calls['items'] += 1
          return self.data.items()
  readonly = ReadOnlyTags()
  proxy = MappingProxyType({'typing_tag_marker': 'read-only-proxy'})
  flag_layout = []
  for kind in [dict, MappingProxyType, ReadOnlyTags]:
      wanted = kind.__flags__
      observed = ctypes.c_ulong.from_address(id(kind) + 0xa8).value
      again = kind.__flags__
      assert observed == again == wanted
      flag_layout.append({'type': kind.__module__ + '.' + kind.__qualname__, 'public_type_flags': wanted, 'read_only_flags_at_offset_0xa8': observed, 'dictionary_subclass_flag': bool(wanted & (1 << 29))})
  assert flag_layout[0]['dictionary_subclass_flag']
  assert not any(x['dictionary_subclass_flag'] for x in flag_layout[1:])
  result['live_flag_layout_read_only_checks'] = flag_layout
  template = hou.StringParmTemplate('typing_tag_contract', 'Typing tag contract', 1)
  owned.append(template)
  result['setup_calls'] = 1
  assert type(template) is hou.StringParmTemplate
  def snapshot_tags():
      value = template.tags()
      assert type(value) is dict and all(type(k) is str and type(v) is str for k,v in value.items())
      return value
  result['initial_tags'] = snapshot_tags()
  method = template.setTags
  checks = {'exact_bound_method': type(method) is types.MethodType, 'same_receiver': method.__self__ is template, 'declared_function': method.__func__ is vars(hou.ParmTemplate)['setTags']}
  result['receiver_binding'] = checks
  assert all(checks.values())
  cases = [('dictionary', {'typing_tag_marker': 'dictionary'}, 'required_return'), ('read_only_proxy', proxy, 'observe'), ('read_only_mapping', readonly, 'observe'), ('wrong_value', {'typing_tag_marker': 17}, 'required_TypeError'), ('empty_dictionary', {}, 'required_return')]
  for label, arg, expectation in cases:
      before = snapshot_tags()
      row = {'label': label, 'argument_kind': type(arg).__module__ + '.' + type(arg).__qualname__, 'expectation': expectation, 'tags_before': before}
      result['observations'].append(row)
      result['target_calls'] += 1
      try:
          value = method(arg)
      except Exception as error:
          row.update(observed_kind='exception', exception_type=type(error).__name__, exception_module=type(error).__module__, exception_message=str(error)[:4096])
          assert expectation != 'required_return' and type(error) is TypeError
      else:
          row.update(observed_kind='return', return_kind=type(value).__module__ + '.' + type(value).__qualname__, return_capture={'type': type(value).__module__ + '.' + type(value).__qualname__, 'value': None if value is None else '<unexpected value>', 'complete': value is None})
          assert value is None and expectation != 'required_TypeError'
      after = snapshot_tags()
      row['tags_after'] = after
      if row['observed_kind'] == 'exception':
          assert after == before
          row['tags_preserved_on_refusal'] = True
      else:
          expected = {} if label == 'empty_dictionary' else {'typing_tag_marker': {'dictionary': 'dictionary', 'read_only_proxy': 'read-only-proxy', 'read_only_mapping': 'read-only-mapping'}[label]}
          assert after == expected
          row['exact_tag_readback'] = True
  assert result['target_calls'] == 5 and not result['forbidden_process_attempts']
  result['final_tags'] = snapshot_tags()
  assert result['final_tags'] == {}
  result['readonly_mapping_protocol_calls'] = dict(readonly.calls)
  result['successful_returns'] = sum(x['observed_kind'] == 'return' for x in result['observations'])
  result['TypeError_refusals'] = sum(x['observed_kind'] == 'exception' for x in result['observations'])
  result['read_only_mapping_observations'] = {x['label']: x['observed_kind'] for x in result['observations'] if x['label'] in ('read_only_proxy', 'read_only_mapping')}
  result['annotation_mismatch_confirmed'] = all(x == 'exception' for x in result['read_only_mapping_observations'].values())
  result['diagnostic_conclusive']=True;result['diagnostic_limit']='Five exact public ParmTemplate.setTags calls on one detached owned StringParmTemplate, plus one setup constructor. Dict and empty-dict controls require None and exact stored tags; both read-only mapping outcomes are observed independently, not assumed. Wrong-value control requires TypeError. No constructor tag contract, universal Mapping rejection, scene mutation, GUI or new public owner discovery claimed.';result['complete']=True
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
 if not result['complete']:raise RuntimeError('Detached parameter-tag mapping diagnostic failed: '+str(primary))
main()
