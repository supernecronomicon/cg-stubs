"""Measure identity and zero resets on six fresh numeric matrices."""
from pathlib import Path
import hashlib,importlib.util,json,math,os,resource,signal,sys,traceback,types
p=Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec=importlib.util.spec_from_file_location('reviewed_rotation_helpers',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

def saved_value(value):
    if type(value)is float:
        return value if math.isfinite(value) else {'nonfinite':'nan' if math.isnan(value) else 'positive_infinity' if value>0 else 'negative_infinity'}
    if type(value)in (bool,int,type(None)):
        return value
    return {'unexpected_type':type(value).__name__}

def capture(matrix,dimension,result):
    raw=matrix.asTuple();result['helper_readbacks']+=1
    snapshot={'actual_type':type(raw).__name__,'finite_component_shape':False}
    if type(raw)is tuple:
        snapshot.update(component_count=len(raw),components_truncated=len(raw)>16,component_types=[type(x).__name__ for x in raw[:16]],components=[saved_value(x)for x in raw[:16]])
        snapshot['finite_component_shape']=len(raw)==dimension**2 and all(type(x)is float and math.isfinite(x)for x in raw)
    return snapshot

def exercise(hou,result,cases):
    for case in cases['cases']:
        obs={'owner':case['owner'],'input_case':case,'measurement_completed':False,'fixed_result_passed':False,'phase':'setup','calls':[],'cleanup':{'needed':False,'completed':True,'reason':'Fresh owned numeric matrix only; no scene mutation.'}}
        result['observations'].append(obs)
        cls=getattr(hou,case['matrix']);function=vars(cls).get(case['method']);code=getattr(function,'__code__',None)
        binding={'class_type':type(cls).__name__,'function_type':type(function).__name__}
        if type(code)is types.CodeType:
            binding.update(function_name=function.__name__,function_module=function.__module__,code_filename=code.co_filename,code_first_line=code.co_firstlineno)
        result['public_bindings'][case['owner']]=binding
        try:
            result['setup_calls'][case['matrix']]+=1;matrix=cls(tuple(case['initial']));obs['setup_type']=type(matrix).__name__
            if type(matrix)is not cls:
                obs['setup_failed']=True;obs['measurement_completed']=True;continue
            obs['phase']='initial_readback';before=capture(matrix,case['dimension'],result);obs['before']=before
            obs['initial_contents_passed']=before['finite_component_shape']and before['components']==case['initial']and before['components']!=case['expected']
            obs['phase']='target';row={'method':case['owner'],'attempted':True,'completed':False};obs['calls'].append(row);result['target_method_attempts']+=1
            value=getattr(matrix,case['method'])();result['target_method_invocations']+=1
            row.update(completed=True,actual_type=type(value).__name__,actual_value=saved_value(value),none_return_passed=value is None)
            obs['phase']='final_readback';after=capture(matrix,case['dimension'],result);obs['after']=after
            obs['fixed_result_passed']=obs['initial_contents_passed']and row['none_return_passed']and after['finite_component_shape']and after['components']==case['expected']
        except BaseException as error:
            cls_error=type(error);obs.update(error_type=cls_error.__name__,error_module=cls_error.__module__,error_qualname=cls_error.__qualname__)
            if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
            result['measured_exceptions']+=1
        obs['measurement_completed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'public_bindings':{},'target_method_attempts':0,'target_method_invocations':0,'measured_exceptions':0,'helper_readbacks':0,'setup_calls':{'Matrix2':0,'Matrix3':0,'Matrix4':0},'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numeric_semantics_limit':cases['limits'],'preservation_limit':'Immediate /obj children and named PDG contexts only, not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Numeric matrix reset deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert str(actual)==expected['path']and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable()
        result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString();parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        assert len(cases['cases'])==6 and cases['target_calls']==6 and cases['absolute_tolerance']==cases['relative_tolerance']==0.
        exercise(hou,result,cases)
        assert len(result['observations'])==6 and all(x['measurement_completed']for x in result['observations'])
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
