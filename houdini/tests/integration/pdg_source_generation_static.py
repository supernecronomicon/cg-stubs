"""Run only reviewed source staging and AST stub generation, never vendor bodies."""
from pathlib import Path
import sys, json, hashlib, os, signal, importlib.abc, importlib.machinery, traceback
PLAN=Path(sys.argv[1]);ROOT=Path(sys.argv[2]);bootstrap=json.loads(PLAN.read_text());H=next(Path(x).parent for x in bootstrap['tool_inputs'] if Path(x).name=='stubgen_houdini_libs.py')
assert ROOT.is_dir() and not list(ROOT.iterdir());assert os.environ['MYPY_CACHE_DIR']==str(ROOT/'cache/mypy');plan=json.loads(PLAN.read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for group in ('source_cohort','overlay_inputs'):
 for v in plan[group].values():assert sha(v['path'])==v['sha256']
for path,pin in plan['tool_inputs'].items():assert sha(path)==pin
signal.alarm(150);sys.path.insert(0,str(H));import annotation_overlays as overlays;import stubgen_houdini_libs as generator
providers={}
for mod in (generator,overlays,generator.mypy.stubgen,sys.modules['mypy.stubutil']):
 path=Path(mod.__file__).resolve();assert str(path)in plan['tool_inputs']and sha(path)==plan['tool_inputs'][str(path)];providers[mod.__name__]={'path':str(path),'sha256':sha(path)}
report={'project_tool_providers':providers,'mypy_cache_dir':os.environ['MYPY_CACHE_DIR'],'complete':False,'phase':'guards','newly_typed':0,'existing_signature_improvements':0,'property_annotation_improvements':0,'public_owner_discoveries':0,'native_usage_delta':0,'installed_usage_delta':0,'constructor_calls':0,'Hython_runs':0,'vendor_execution_attempts':[],'runtime_inspection_calls':[],'plan_sha256':sha(PLAN),'exercise_sha256':sha(__file__)}
staging=ROOT/'staging';staging.mkdir();raw=ROOT/'raw';libs=Path(plan['libs']);sourcepaths={Path(v['path']).resolve()for v in plan['source_cohort'].values()};denied_tops={'pdg','_pdg','_pdgd','_pdgutils','hou','_hou','houqt','_houqt','PySide6','PySide2','shiboken6','tractor','hqueue','ropwrapper'}
assert not denied_tops.intersection(sys.modules)
class DenyVendor(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0]in denied_tops:raise RuntimeError('Vendor import forbidden: '+fullname)
  spec=importlib.machinery.PathFinder.find_spec(fullname,path)
  if spec and spec.origin and str(spec.origin).startswith(str(libs.parent.parent)+os.sep):raise RuntimeError('SDK provider import forbidden: '+fullname)
  return None
sys.meta_path.insert(0,DenyVendor())
def audit(event,args):
 if event=='exec':
  filename=args[0].co_filename
  if filename.startswith(str(libs.parent.parent)+os.sep)or filename.startswith(str(staging)+os.sep):
   report['vendor_execution_attempts'].append(filename);raise RuntimeError('Vendor source execution forbidden')
sys.addaudithook(audit)
def forbidden(*args,**kwargs):report['runtime_inspection_calls'].append('forbidden');raise RuntimeError('Runtime inspection forbidden in source-only task')
generator.InProcessModuleInspect.get_package_properties=forbidden
generator.mypy.stubgen.find_module_paths_using_imports=forbidden
generator.mypy.stubgen.generate_stub_for_c_module=forbidden
generator.constructor_signatures=forbidden;generator.runtime_class=forbidden
try:
 # Prove both import and code-execution guards before handling vendor source.
 try:__import__('pdg')
 except RuntimeError:report['import_guard_control']=True
 else:raise AssertionError('Import guard did not fire')
 try:exec(compile('raise AssertionError("trap body ran")',str(staging/'execution_guard_control.py'),'exec'),{})
 except RuntimeError:report['execution_guard_control']=True
 else:raise AssertionError('Execution guard did not fire')
 assert len(report['vendor_execution_attempts'])==1
 # Disposable source body must remain inert under the actual source frontend.
 trap=ROOT/'trap';trap.mkdir();fixture=trap/'source_trap.py';fixture.write_text('raise RuntimeError("module body executed")\nclass Trap:\n    raise RuntimeError("class body executed")\n    def value(self) -> int: return 1\n')
 oldcwd=os.getcwd();os.chdir(trap)
 try:generator.run_stubgen(['--no-import','--include-docstrings','-o',str(ROOT/'trap-raw'),str(fixture)])
 finally:os.chdir(oldcwd)
 assert (ROOT/'trap-raw/source_trap.pyi').exists();report['source_body_trap_passed']=True
 report['phase']='staging';overlays.CACHE_DIR=ROOT/'cache';original_stage=overlays.stage_tree;captured={}
 def bounded_stage(libs_arg,staging_arg,skip,**kwargs):
  assert Path(libs_arg)==libs and Path(staging_arg)==staging
  allsources=overlays.source_files(libs);extra_skip={Path(rel).parts[0].removesuffix('.py')for rel,path in allsources if Path(rel).parts[0]!='pdg'}
  result=original_stage(libs_arg,staging_arg,skip=set(skip)|extra_skip,**kwargs);captured.update(files=result.files,errors=result.errors,unmatched=result.unmatched);return result
 overlays.stage_tree=bounded_stage;files=generator.stage_sources(libs,staging);report['staging_result']=captured;assert set(files)==set(plan['source_cohort'])and len(files)==59;assert not captured['errors'];report['staged_fingerprints']={f:sha(staging/f)for f in files}
 report['phase']='source_frontend';os.chdir(staging)
 try:generator.run_stubgen(['--no-import','--include-docstrings','-o',str(raw),*files])
 finally:os.chdir(oldcwd)
 outputs={str(p.relative_to(raw)):sha(p)for p in raw.rglob('*.pyi')};assert set(outputs)=={str(Path(f).with_suffix('.pyi'))for f in files};report['raw_outputs']=outputs;assert len(report['vendor_execution_attempts'])==1 and not report['runtime_inspection_calls'];assert not denied_tops.intersection(sys.modules)
 for group in ('source_cohort','overlay_inputs'):
  for v in plan[group].values():assert sha(v['path'])==v['sha256']
 for path,pin in plan['tool_inputs'].items():assert sha(path)==pin
 report.update(complete=True,phase='complete_source_only',source_inputs_unchanged=True,vendor_source_bodies_executed=0,raw_module_count=len(outputs),runtime_vendor_modules_loaded=[],source_cohort_count=59)
except BaseException as exc:
 report.update(error_type=type(exc).__name__,error=str(exc),traceback=traceback.format_exc());raise
finally:
 (ROOT/'source-result.json').write_text(json.dumps(report,indent=2)+'\n')
