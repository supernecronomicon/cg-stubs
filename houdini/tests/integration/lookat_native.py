"""Measure two supported look-at rotations; fixed signed-axis matrices."""
from pathlib import Path
import hashlib,importlib.util,json,math,os,resource,signal,sys,traceback,types
p=Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec=importlib.util.spec_from_file_location('reviewed_rotation_helpers',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

def exercise(hou,result,cases):
    builder=hou.hmath.buildRotateLookAt;function=getattr(builder,'__func__',None);code=getattr(function,'__code__',None)
    binding={'callable_type':type(builder).__name__,'namespace_type':type(hou.hmath).__name__}
    if type(code)is types.CodeType:
        binding.update(function_name=function.__name__,function_module=function.__module__,code_filename=code.co_filename,code_first_line=code.co_firstlineno,direct_owner_correspondence=function is vars(type(hou.hmath)).get('buildRotateLookAt'))
    result['public_bindings']['buildRotateLookAt']=binding
    obs={'owner':'hou.hmath.buildRotateLookAt','measurement_completed':False,'calls':[],'cleanup':{'needed':False,'completed':True,'reason':'Owned Vector3/Matrix4 values only; no scene mutation.'}}
    result['observations'].append(obs)
    for case in cases['cases']:
        row={'method':obs['owner'],'input_case':case,'attempted':True,'completed':False,'domain_judgment':'pending_separate_review','absolute_tolerance':cases['absolute_tolerance'],'relative_tolerance':0.,'expected_components':case['expected']}
        inputs=tuple(hou.Vector3(tuple(case[k]))for k in ('from','to','up'));result['setup_calls']['Vector3']+=3
        assert all(type(x)is hou.Vector3 for x in inputs)
        obs['calls'].append(row);result['target_method_attempts']+=1
        try:value=builder(*inputs)
        except BaseException as error:
            cls=type(error);row.update(error_type=cls.__name__,error_module=cls.__module__,error_qualname=cls.__qualname__)
            if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
            result['measured_exceptions']+=1
        else:
            row.update(completed=True,actual_type=type(value).__name__);result['target_method_invocations']+=1
            if type(value)is hou.Matrix4:
                row['finite_component_shape']=helpers.readback(value,row,result)
                row['fixed_result_passed']=row['finite_component_shape']and all(math.isclose(x,y,rel_tol=0.,abs_tol=cases['absolute_tolerance'])for x,y in zip(row['components'],case['expected']))
            else:row['contents_uninspected']=True
    obs['all_fixed_results_passed']=len(obs['calls'])==2 and all(r.get('fixed_result_passed')is True for r in obs['calls']);obs['measurement_completed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'public_bindings':{},'target_method_attempts':0,'target_method_invocations':0,'measured_exceptions':0,'helper_readbacks':0,'setup_calls':{'Vector3':0},'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numeric_semantics_limit':cases['limits'],'preservation_limit':'Immediate /obj children and named PDG contexts only, not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Look-at finite-form deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert str(actual)==expected['path']and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable()
        result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString();parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        assert len(cases['cases'])==2 and cases['target_calls']==2 and cases['absolute_tolerance']==1e-10 and cases['relative_tolerance']==0.
        exercise(hou,result,cases)
        assert result['target_method_attempts']==2 and result['target_method_invocations']+result['measured_exceptions']==2
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
