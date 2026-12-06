"""Exercise source cleanup then finite combined reexports without runtime SDK imports."""
from pathlib import Path
import sys,json,hashlib,os,signal,importlib.abc,importlib.machinery,shutil,traceback
planfile=Path(sys.argv[1]);root=Path(sys.argv[2]);plan=json.loads(planfile.read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert root.is_dir()and not list(root.iterdir());signal.alarm(90)
H=next(Path(x).parent for x in plan['tool_inputs']if Path(x).name=='stubgen_houdini_libs.py');sys.path.insert(0,str(H));import annotation_overlays as overlays;import stubgen_houdini_libs as generator
providers={}
for mod in(generator,overlays,generator.mypy.stubgen,sys.modules['mypy.stubutil']):
 p=Path(mod.__file__).resolve();assert str(p)in plan['tool_inputs']and sha(p)==plan['tool_inputs'][str(p)];providers[mod.__name__]={'path':str(p),'sha256':sha(p)}
report={'complete':False,'phase':'preflight','passes':[],'constructor_runtime_inspection_calls':[],'vendor_execution_attempts':[],'project_tool_providers':providers,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'newly_typed':0,'existing_signature_improvements':0,'property_annotation_improvements':0,'public_owner_discoveries':0,'native_usage_delta':0,'installed_usage_delta':0,'Hython_runs':0}
def verify_inputs():
 for group in('raw_sources','staged_sources','overlay_inputs'):
  for v in plan[group].values():assert sha(v['path'])==v['sha256']
 for key in('compiled_artifact','source_generation_result','source_generation_plan'):assert sha(plan[key]['path'])==plan[key]['sha256']
 for p,pin in plan['tool_inputs'].items():assert sha(p)==pin
verify_inputs();os.environ['HFS']=plan['SDK_root'];assert generator.libs_dir()==Path(plan['SDK_root'])/'houdini/python3.13libs';report['pinned_HFS']=plan['SDK_root'];catalog=generator.stub_modules();assert catalog==plan['implicit_import_module_catalog']['names'];assert hashlib.sha256(json.dumps(catalog,separators=(',',':')).encode()).hexdigest()==plan['implicit_import_module_catalog']['sha256'];report['implicit_import_module_catalog']=plan['implicit_import_module_catalog'];denied={'pdg','_pdg','_pdgd','_pdgutils','hou','_hou','_houqt','PySide6','PySide2','shiboken6','tractor','hqueue','ropwrapper'};assert not denied.intersection(sys.modules)
class DenyVendor(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0]in denied:raise RuntimeError('Vendor import forbidden: '+fullname)
  spec=importlib.machinery.PathFinder.find_spec(fullname,path)
  if spec and spec.origin and str(spec.origin).startswith(plan['SDK_root']+os.sep):raise RuntimeError('SDK provider import forbidden: '+fullname)
  return None
sys.meta_path.insert(0,DenyVendor())
def audit(event,args):
 if event=='exec'and(args[0].co_filename.startswith(plan['SDK_root']+os.sep)or args[0].co_filename.startswith(str(root)+os.sep)):
  report['vendor_execution_attempts'].append(args[0].co_filename);raise RuntimeError('Vendor or candidate source execution forbidden')
sys.addaudithook(audit)
def forbidden(*args,**kwargs):report['constructor_runtime_inspection_calls'].append('forbidden');raise RuntimeError('Runtime path forbidden')
generator.runtime_class=forbidden;generator.constructor_signatures=forbidden;generator.InProcessModuleInspect.get_package_properties=forbidden;generator.mypy.stubgen.find_module_paths_using_imports=forbidden;generator.mypy.stubgen.generate_stub_for_c_module=forbidden
try:
 try:__import__('pdg')
 except RuntimeError:report['import_guard_control']=True
 else:raise AssertionError('Import guard did not fire')
 try:exec(compile('raise AssertionError("guard failed")',str(root/'guard_control.py'),'exec'),{})
 except RuntimeError:report['execution_guard_control']=True
 else:raise AssertionError('Execution guard did not fire')
 assert len(report['vendor_execution_attempts'])==1
 for ordinal in(1,2):
  work=root/f'pass{ordinal}';work.mkdir();raw=work/'raw';raw.mkdir();staging=work/'staging';staging.mkdir();output=work/'stubs';output.mkdir();record={'ordinal':ordinal,'output':str(output),'phase':'copying_inputs'};report['passes'].append(record)
  for group,dest in(('raw_sources',raw),('staged_sources',staging)):
   for rel,v in plan[group].items():p=dest/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(v['path'],p);assert sha(p)==v['sha256']
  generator.STUBS_DIR=output;assert output.resolve().is_relative_to(root.resolve())and not list(output.iterdir());report['phase']='source_package_'+str(ordinal);actual_reexports=generator.add_reexports;deferred=[]
  def defer_reexports(arg):
   assert arg==staging;deferred.append(str(arg))
  generator.add_reexports=defer_reexports
  try:generator.package_stubs(raw,[],staging)
  finally:
   generator.add_reexports=actual_reexports;record['source_packaging_reexports_deferred_until_assembly']=len(deferred);record['source_package_files_before_combined']={str(p.relative_to(output)):sha(p)for p in output.rglob('*')if p.is_file()}
  assert len(deferred)==1
  before=record['source_package_files_before_combined'];assert all(f.startswith('pdg-stubs/')for f in before)
  compiled=output/'_pdg-stubs';compiled.mkdir();shutil.copyfile(plan['compiled_artifact']['path'],compiled/'__init__.pyi');(compiled/'py.typed').touch();assert sha(compiled/'__init__.pyi')==plan['compiled_artifact']['sha256'];record['assembled_files_before_combined_reexports']={str(p.relative_to(output)):sha(p)for p in output.rglob('*')if p.is_file()};record['reused_compiled_artifact_includes_prior_singleton_reexports']=True;report['phase']='combined_reexports_'+str(ordinal);generator.add_reexports(staging)
  files={str(p.relative_to(output)):sha(p)for p in output.rglob('*')if p.is_file()};expected={'pdg-stubs/'+str(Path(f).relative_to('pdg'))for f in plan['raw_sources']}|{'pdg-stubs/py.typed','_pdg-stubs/__init__.pyi','_pdg-stubs/py.typed'}
  for rel in list(expected):
   if rel.endswith('.pyi'):
    for parent in Path(rel).parents:
     if parent==Path('.'):break
     expected.add(str(parent/'__init__.pyi'))
  record.update(files=files,expected_files=sorted(expected),modules=sum(f.endswith('.pyi')for f in files),compiled_artifact_changed_by_combined_reexports=sha(compiled/'__init__.pyi')!=plan['compiled_artifact']['sha256']);assert set(files)==expected;record['phase']='complete'
 assert report['passes'][0]['files']==report['passes'][1]['files'];assert len(report['vendor_execution_attempts'])==1 and not report['constructor_runtime_inspection_calls'];assert not denied.intersection(sys.modules);verify_inputs();generator.stub_modules.cache_clear();assert generator.stub_modules()==catalog;report.update(complete=True,phase='complete_finite_context',byte_reproducible=True,inputs_unchanged=True,vendor_source_bodies_executed=0,full_hou_pdg_generation_complete=False,constructor_safety_cleared=False)
except BaseException as exc:report.update(error_type=type(exc).__name__,error=str(exc),traceback=traceback.format_exc());raise
finally:
 for record in report['passes']:
  output=Path(record['output']);record['actual_files_at_exit']={str(p.relative_to(output)):sha(p)for p in output.rglob('*')if p.is_file()}
 (root/'combined-result.json').write_text(json.dumps(report,indent=2)+'\n')
