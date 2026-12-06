"""Run the existing hou frontend and first cleanup in owned output, before probes."""
from pathlib import Path
import ast, hashlib, importlib, json, os, resource, signal, sys, traceback
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
P=Path(__file__).parent;planfile=P/'hou-generation-prefix-inputs-20261207.json';plan=json.loads(planfile.read_text());root=Path(sys.argv[1]).resolve();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
result={'complete':False,'phase':'preflight','exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'module_queries':[],'runtime_enum_reads':[],'forbidden_phase_calls':[],'process_creation_attempts':[],'newly_typed':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'native_usage_delta':0,'constructor_safety_cleared':False,'full_generation_complete':False}
def timeout(signum,frame):raise TimeoutError('hou generation prefix deadline')
signal.signal(signal.SIGALRM,timeout);signal.alarm(120)
modules_before=set(sys.modules)
oldcwd=Path.cwd();slots=[];original=[];generator=None;enum_reader=None;saved_phases={}
try:
 assert sha(planfile)=='a8af56da4e9b52825761198099c7b18866646d48143eedf516b20dbaabc7ea0c'
 H=Path(plan['project_houdini']).resolve();assert root.is_dir()and root!=H and H not in root.parents;assert sorted(os.sched_getaffinity(0))==[2,3]
 for p,h in plan['SDK_inputs'].items():assert sha(p)==h,p
 for v in plan['tool_providers'].values():assert sha(v['path'])==v['sha256'],v['path']
 import hou
 assert hou.applicationVersion()==(22,0,508)and not hou.isUIAvailable();assert str(Path(hou.__file__).resolve())==str(Path(plan['SDK_root'])/'houdini/python3.13libs/hou.py')
 result['hou_provider']={'path':hou.__file__,'sha256':sha(hou.__file__),'version':list(hou.applicationVersion())}
 sdk_tree=ast.parse(Path(hou.__file__).read_text());sdk_classes=[n for n in ast.walk(sdk_tree)if isinstance(n,ast.ClassDef)];enum_class_names={n.name for n in sdk_classes};result['runtime_enum_read_limit']=len(sdk_classes)
 result['SDK_runtime_providers']={name:{'path':str(Path(sys.modules[name].__file__).resolve()),'sha256':sha(sys.modules[name].__file__)}for name in ('hou','_hou','_houshfs')if name in sys.modules}
 for v in result['SDK_runtime_providers'].values():assert v['path']in plan['SDK_inputs']and v['sha256']==plan['SDK_inputs'][v['path']]
 sys.path[:0]=[str(H),plan['tool_site_packages']]
 import mypy.stubgen,mypy.stubgenc,mypy.stubdoc
 for module in (mypy.stubgen,mypy.stubgenc,mypy.stubdoc):
  pin=plan['tool_providers'][module.__name__];assert str(Path(module.__file__).resolve())==pin['path']and sha(module.__file__)==pin['sha256']
 slots=[(mypy.stubgen,'InspectionStubGenerator'),(mypy.stubgenc,'InspectionStubGenerator'),(mypy.stubgen,'ASTStubGenerator'),(mypy.stubgen,'ModuleInspect'),(mypy.stubgen,'SelfTraverser'),(mypy.stubdoc,'DocStringParser')];original=[getattr(m,n)for m,n in slots]
 assert 'stubgen_houdini_libs'not in sys.modules and 'stubgen_houdini'not in sys.modules
 import stubgen_houdini_libs as libs
 pin=plan['tool_providers']['stubgen_houdini_libs'];assert str(Path(libs.__file__).resolve())==pin['path']and sha(libs.__file__)==pin['sha256']
 actual_inspect=libs.InProcessModuleInspect
 for(m,n),old in zip(slots,original):setattr(m,n,old)
 assert all(getattr(m,n)is old for(m,n),old in zip(slots,original));result['library_global_slots_restored']=6
 import stubgen_houdini as generator
 pin=plan['tool_providers']['stubgen_houdini'];assert str(Path(generator.__file__).resolve())==pin['path']and sha(generator.__file__)==pin['sha256']
 assert generator.ASTStubGenerator.__bases__==(original[2],)
 expected_active=list(original);expected_active[2]=generator.ASTStubGenerator
 assert all(getattr(m,n)is expected for(m,n),expected in zip(slots,expected_active))
 result['tool_providers']={}
 for name,pin in plan['tool_providers'].items():
  mod=importlib.import_module(name);p=Path(mod.__file__).resolve();assert str(p)==pin['path']and sha(p)==pin['sha256'],name;result['tool_providers'][name]={'path':str(p),'sha256':sha(p)}
 class BoundedInspect(actual_inspect):
  def get_package_properties(self,name):
   result['module_queries'].append(name);assert name=='hou'
   assert '__path__'not in vars(hou)
   value=super().get_package_properties(name);result.setdefault('module_properties',[]).append({'name':value.name,'file':value.file,'path':value.path,'all':value.all,'is_c_module':value.is_c_module,'subpackages':value.subpackages});assert value.name=='hou'and value.file==hou.__file__ and not value.is_c_module and not value.subpackages
   return value
 mypy.stubgen.ModuleInspect=BoundedInspect;expected_active[3]=BoundedInspect
 assert all(getattr(m,n)is expected for(m,n),expected in zip(slots,expected_active));result['active_tool_global_matrix_verified']=6
 enum_reader=generator.ASTStubGenerator.get_runtime_enum_names
 def enum_read(name):
  row={'class_name':name,'phase':'attempted'};result['runtime_enum_reads'].append(row)
  try:
   assert name in enum_class_names and len(result['runtime_enum_reads'])<=result['runtime_enum_read_limit']
   values=enum_reader(name)
  except BaseException as exc:row.update(phase='failed',error_type=type(exc).__name__);raise
  row.update(phase='complete',enum_names=sorted(values));return values
 generator.ASTStubGenerator.get_runtime_enum_names=staticmethod(enum_read)
 def forbidden(name):
  def fail(*args,**kwargs):result['forbidden_phase_calls'].append(name);raise RuntimeError('Forbidden later phase: '+name)
  return fail
 saved_phases={name:getattr(generator,name)for name in plan['forbidden_later_phases']}
 for name in plan['forbidden_later_phases']:setattr(generator,name,forbidden(name))
 try:generator.has_no_constructor('__guard_control__')
 except RuntimeError:result['constructor_guard_control']=True
 else:raise AssertionError('Constructor guard failed')
 assert result['forbidden_phase_calls']==['has_no_constructor'];result['guard_control_calls']=result['forbidden_phase_calls'];result['forbidden_phase_calls']=[]
 def no_process(event,args):
  if event in {'subprocess.Popen','os.fork','os.forkpty','os.posix_spawn','os.exec'}:
   result['process_creation_attempts'].append(event);raise RuntimeError('Nested process forbidden')
 sys.addaudithook(no_process)
 work=root/'work';work.mkdir();os.chdir(work);os.environ['MYPY_CACHE_DIR']=str(work/'mypy-cache');assert not(work/'stubs').exists()
 result['phase']='existing_frontend'
 try:mypy.stubgen.main(plan['frontend_args'])
 except SystemExit as exc:
  if exc.code:raise
 raw=work/'stubs/hou.pyi';assert raw.resolve().is_relative_to(root)and raw.is_file();result['raw_sha256']=sha(raw);(root/'raw-hou.pyi').write_bytes(raw.read_bytes());result['phase']='first_cleanup';generator.fix_swig_attributes(str(raw));result['first_cleanup_sha256']=sha(raw);(root/'first-cleanup-hou.pyi').write_bytes(raw.read_bytes())
 candidates=generator.untyped_constructors(raw.read_text());sdk=sdk_tree;source_classes={c.name:c for c in sdk.body if isinstance(c,ast.ClassDef)};records=[]
 for c,line in candidates:
  source=source_classes.get(c.name);ctors=[f for f in source.body if isinstance(f,ast.FunctionDef)and f.name=='__init__']if source else []
  rejection=any(isinstance(n,ast.Raise)and isinstance(n.exc,ast.Call)and ast.unparse(n.exc.func)=='AttributeError'and n.exc.args and isinstance(n.exc.args[0],ast.Constant)and str(n.exc.args[0].value).startswith('No constructor defined')for f in ctors for n in ast.walk(f))
  records.append({'class_name':c.name,'stub_line':line+1,'SDK_source_class_found':source is not None,'SDK_init_count':len(ctors),'textual_rejection':rejection,'runtime_dispatch_proved':False})
 result['constructor_candidates']=records;result['constructor_candidate_count']=len(records);assert result['module_queries']==['hou']and not result['process_creation_attempts']and not result['forbidden_phase_calls'];result['runtime_enum_read_count']=len(result['runtime_enum_reads'])
 for p,h in plan['SDK_inputs'].items():assert sha(p)==h
 for v in plan['tool_providers'].values():assert sha(v['path'])==v['sha256']
 result.update(complete=True,phase='stopped_before_constructor_pass',inputs_unchanged=True)
except BaseException as exc:result.update(error_type=type(exc).__name__,error=str(exc),traceback=traceback.format_exc());raise
finally:
 os.chdir(oldcwd)
 for(m,n),old in zip(slots,original):setattr(m,n,old)
 if generator is not None:
  for name,old in saved_phases.items():setattr(generator,name,old)
  if enum_reader is not None:generator.ASTStubGenerator.get_runtime_enum_names=staticmethod(enum_reader)
 result['tool_global_slots_restored_on_exit']=all(getattr(m,n)is old for(m,n),old in zip(slots,original))
 result['guarded_phases_restored_on_exit']=generator is None or all(getattr(generator,n)is old for n,old in saved_phases.items())
 result['loaded_module_delta']=sorted(set(sys.modules)-modules_before)
 result['actual_artifacts']={str(p.relative_to(root)):sha(p)for p in root.rglob('*')if p.is_file()and p.name not in {'native.log','native.json','receipt.json'}};(root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
