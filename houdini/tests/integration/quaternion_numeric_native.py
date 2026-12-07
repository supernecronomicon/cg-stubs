"""Measure five finite numeric quaternion results with isolated input values."""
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

def capture(value,result,snapshot):
    result['helper_readbacks']+=1
    snapshot.update(readback_attempted=True,finite_component_shape=False,components=[],component_types=[])
    try:
        count=len(value);snapshot.update(component_count=count,components_truncated=count>4)
        finite=True
        for index in range(min(count,4)):
            snapshot['next_index']=index
            component=value[index]
            snapshot['component_types'].append(type(component).__name__)
            snapshot['components'].append(saved_value(component))
            finite=finite and type(component)is float and math.isfinite(component)
        snapshot['finite_component_shape']=count==4 and finite
        snapshot['readback_completed']=True
    except BaseException as error:
        cls=type(error);snapshot.update(readback_completed=False,error_type=cls.__name__,error_module=cls.__module__,error_qualname=cls.__qualname__)
        raise
    return snapshot

def exercise(hou,result,cases):
    for case in cases['cases']:
        obs={'owner':case['owner'],'input_case':case,'measurement_completed':False,'fixed_result_passed':False,'phase':'setup','calls':[],'cleanup':{'needed':False,'completed':True,'reason':'Fresh owned numeric quaternions only; no scene mutation.'}}
        result['observations'].append(obs);function=vars(hou.Quaternion).get(case['method']);code=getattr(function,'__code__',None);binding={'function_type':type(function).__name__}
        if type(code)is types.CodeType:binding.update(function_name=function.__name__,function_module=function.__module__,code_filename=code.co_filename,code_first_line=code.co_firstlineno)
        result['public_bindings'][case['owner']]=binding
        try:
            result['setup_calls']['Quaternion']+=1;q=hou.Quaternion(tuple(cases['q']));obs['setup_type']=type(q).__name__
            if type(q)is not hou.Quaternion:obs.update(setup_failed=True,measurement_completed=True);continue
            other=None
            if case['method']=='dot':
                result['setup_calls']['Quaternion']+=1;other=hou.Quaternion(tuple(cases['other']));obs['other_setup_type']=type(other).__name__
                if type(other)is not hou.Quaternion:obs.update(setup_failed=True,measurement_completed=True);continue
            obs['phase']='initial_readback';obs['before']={};before=capture(q,result,obs['before']);obs['initial_contents_passed']=before['finite_component_shape']and before['components']==cases['q']
            if other is not None:
                obs['other_before']={};other_before=capture(other,result,obs['other_before']);obs['initial_contents_passed']=obs['initial_contents_passed']and other_before['finite_component_shape']and other_before['components']==cases['other']
            obs['phase']='target';row={'method':case['owner'],'attempted':True,'completed':False};obs['calls'].append(row);result['target_method_attempts']+=1
            value=getattr(q,case['method'])(other)if other is not None else getattr(q,case['method'])();result['target_method_invocations']+=1;row.update(completed=True,actual_type=type(value).__name__)
            if case['method']in ('length','dot'):
                row['actual_value']=saved_value(value);row['fixed_result_passed']=type(value)is float and math.isfinite(value)and value==case['expected']
            elif type(value)is hou.Quaternion:
                obs['phase']='result_readback';row['returned_quaternion']={};snapshot=capture(value,result,row['returned_quaternion']);row['fixed_result_passed']=snapshot['finite_component_shape']and all(math.isclose(x,y,rel_tol=0.,abs_tol=case['absolute_tolerance'])for x,y in zip(snapshot['components'],case['expected']))
            else:row.update(contents_uninspected=True,fixed_result_passed=False)
            obs['phase']='final_readback';obs['after']={};after=capture(q,result,obs['after']);obs['input_preserved']=after['finite_component_shape']and after['components']==cases['q']
            if other is not None:
                obs['other_after']={};other_after=capture(other,result,obs['other_after']);obs['input_preserved']=obs['input_preserved']and other_after['finite_component_shape']and other_after['components']==cases['other']
            obs['fixed_result_passed']=obs['initial_contents_passed']and row['fixed_result_passed']and obs['input_preserved']
        except BaseException as error:
            cls_error=type(error);obs.update(error_type=cls_error.__name__,error_module=cls_error.__module__,error_qualname=cls_error.__qualname__)
            if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
            result['measured_exceptions']+=1
        obs['measurement_completed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'public_bindings':{},'target_method_attempts':0,'target_method_invocations':0,'measured_exceptions':0,'helper_readbacks':0,'setup_calls':{'Quaternion':0},'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numeric_semantics_limit':cases['limits'],'preservation_limit':'Immediate /obj children and named PDG contexts only, not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Finite quaternion numeric deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert str(actual)==expected['path']and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable()
        result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString();parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        assert len(cases['cases'])==5 and cases['target_calls']==5 and cases['relative_tolerance']==0. and cases['independently_initialized_input_per_owner']is True
        exercise(hou,result,cases)
        assert len(result['observations'])==5 and all(x['measurement_completed']for x in result['observations'])
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
