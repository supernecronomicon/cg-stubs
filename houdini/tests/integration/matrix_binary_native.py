"""Measure nine fixed matrix addition, subtraction and premultiplication results."""
from pathlib import Path
import hashlib,importlib.util,json,math,os,resource,signal,sys,traceback,types
p=Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec=importlib.util.spec_from_file_location('reviewed_rotation_helpers',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

p=Path(__file__).with_name('matrix_reset_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d72cf5e0e3dc47b406452072152753ecb119e15755783c2fe57ffaa39f556a2f'
spec=importlib.util.spec_from_file_location('reviewed_matrix_capture',p);matrix_helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(matrix_helpers)

def exercise(hou,result,cases):
    for case in cases['cases']:
        obs={'owner':case['owner'],'input_case':case,'measurement_completed':False,'fixed_result_passed':False,'phase':'setup','calls':[],'cleanup':{'needed':False,'completed':True,'reason':'Fresh owned numeric matrices only; no scene mutation.'}};result['observations'].append(obs)
        cls=getattr(hou,case['matrix']);function=vars(cls).get(case['method']);code=getattr(function,'__code__',None);binding={'function_type':type(function).__name__}
        if type(code)is types.CodeType:binding.update(function_name=function.__name__,function_module=function.__module__,code_filename=code.co_filename,code_first_line=code.co_firstlineno)
        result['public_bindings'][case['owner']]=binding
        try:
            result['setup_calls'][case['matrix']]+=1;left=cls(tuple(case['left']));obs['left_setup_type']=type(left).__name__
            result['setup_calls'][case['matrix']]+=1;right=cls(tuple(case['right']));obs['right_setup_type']=type(right).__name__
            if type(left)is not cls or type(right)is not cls:obs.update(setup_failed=True,measurement_completed=True);continue
            obs['phase']='initial_readback';obs['left_before']=matrix_helpers.capture(left,case['dimension'],result);obs['right_before']=matrix_helpers.capture(right,case['dimension'],result)
            obs['initial_contents_passed']=all(obs[key]['finite_component_shape']and obs[key]['components']==case[operand]for key,operand in(('left_before','left'),('right_before','right')))
            obs['phase']='target';row={'method':case['owner'],'attempted':True,'completed':False};obs['calls'].append(row);result['target_method_attempts']+=1
            if case['method']=='__add__':value=left+right
            elif case['method']=='__sub__':value=left-right
            else:value=left.preMult(right)
            result['target_method_invocations']+=1;row.update(completed=True,actual_type=type(value).__name__)
            if type(value)is cls:
                obs['phase']='result_readback';row['returned_matrix']=matrix_helpers.capture(value,case['dimension'],result);row['fixed_result_passed']=row['returned_matrix']['finite_component_shape']and row['returned_matrix']['components']==case['expected']
            else:row.update(contents_uninspected=True,fixed_result_passed=False)
            obs['phase']='final_readback';obs['left_after']=matrix_helpers.capture(left,case['dimension'],result);obs['right_after']=matrix_helpers.capture(right,case['dimension'],result)
            obs['inputs_preserved']=all(obs[key]['finite_component_shape']and obs[key]['components']==case[operand]for key,operand in(('left_after','left'),('right_after','right')))
            obs['fixed_result_passed']=obs['initial_contents_passed']and row['fixed_result_passed']and obs['inputs_preserved']
        except BaseException as error:
            cls_error=type(error);obs.update(error_type=cls_error.__name__,error_module=cls_error.__module__,error_qualname=cls_error.__qualname__)
            if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
            result['measured_exceptions']+=1
        obs['measurement_completed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'public_bindings':{},'target_method_attempts':0,'target_method_invocations':0,'measured_exceptions':0,'helper_readbacks':0,'setup_calls':{'Matrix2':0,'Matrix3':0,'Matrix4':0},'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numeric_semantics_limit':cases['limits'],'preservation_limit':'Immediate /obj children and named PDG contexts only, not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Finite matrix binary deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert str(actual)==expected['path']and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable()
        result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString();parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        assert len(cases['cases'])==9 and cases['target_calls']==9 and cases['absolute_tolerance']==cases['relative_tolerance']==0.
        exercise(hou,result,cases)
        assert len(result['observations'])==9 and all(x['measurement_completed']for x in result['observations'])
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
