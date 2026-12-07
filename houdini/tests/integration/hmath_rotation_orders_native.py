"""Finite rotation-builder input measurement; identity cases claim no order composition."""
from pathlib import Path
import hashlib,importlib.util,json,math,os,resource,signal,sys,traceback
p=Path(__file__).with_name('oriented_bounds_native.py');assert hashlib.sha256(p.read_bytes()).hexdigest()=='76a91566eba8ce5af1773e9fe5bf1c244bbec7f3e81cc6327589c552d619fc2f'
spec=importlib.util.spec_from_file_location('reviewed_bounds_helpers',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers);invoke=helpers.invoke;preserve=helpers.preserve

def readback(value,row,result):
    raw=value.asTuple();result['helper_readbacks']+=1;row['readback_type']=type(raw).__name__
    if type(raw)is not tuple:return False
    row.update(component_count=len(raw),components_truncated=len(raw)>16,component_types=[type(x).__name__ for x in raw[:16]],components=[])
    for x in raw[:16]:
        if type(x)is float:row['components'].append(x if math.isfinite(x)else{'nonfinite':'nan'if math.isnan(x)else'positive_infinity'if x>0 else'negative_infinity'})
        elif type(x)in(bool,int,type(None)):row['components'].append(x)
        else:row['components'].append({'unexpected_type':type(x).__name__})
    return len(raw)==16 and all(type(x)is float and math.isfinite(x)for x in raw)

def exercise(hou,result,cases):
    obs={'passed':False,'calls':[],'attempted_inputs':[],'cleanup':{'needed':False,'completed':True,'reason':'Owned numeric values only; no scene mutation.'}};result['observations'].append(obs)
    for case in cases['valid']:
        kind=case['kind'];args=(0.,0.,0.)
        if kind=='sequence':args=((0.,0.,0.),)
        elif kind=='vector':
            vector=hou.Vector3((0.,0.,0.));result['setup_calls']['Vector3']+=1;assert type(vector)is hou.Vector3;args=(vector,)
        if 'order'in case:args=(*args,case['order'])
        obs['attempted_inputs'].append(case)
        value,row=invoke(result,obs,'hou.hmath.buildRotate',lambda:hou.hmath.buildRotate(*args),hou.Matrix4);row.update(input_case=case)
        assert readback(value,row,result)and row['components']==cases['identity'];result['validated_valid_calls']+=1
    row={'method':'hou.hmath.buildRotate','stage':'invalid_measurement','attempted':True,'completed':False,'input_order':'invalid','domain_judgment':'pending_separate_review'};obs['calls'].append(row);obs['attempted_inputs'].append({'kind':'scalar','order':'invalid'});result['target_method_attempts']+=1;result['invalid_order_attempts']+=1
    try:value=hou.hmath.buildRotate(0.,0.,0.,'invalid')
    except BaseException as error:
        cls=type(error);row.update(error_type=cls.__name__,error_module=cls.__module__,error_qualname=cls.__qualname__,exact_builtin_ValueError=cls is ValueError,exact_builtin_TypeError=cls is TypeError,exact_hou_OperationFailed=cls is hou.OperationFailed)
        if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
        result['measured_invalid_exceptions']+=1
    else:
        row.update(completed=True,actual_type=type(value).__name__);result['target_method_invocations']+=1
        if type(value)is hou.Matrix4:row['finite16component_shape']=readback(value,row,result)
        elif type(value)in(bool,int,float,type(None)):row['value']=value if type(value)is not float or math.isfinite(value)else{'nonfinite':True}
        elif type(value)is str:row.update(value=value[:32],value_length=len(value))
        else:row['contents_uninspected']=True
    obs['passed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'domain_judgment':'pending_separate_review','observations':[],'target_method_attempts':0,'target_method_invocations':0,'validated_valid_calls':0,'invalid_order_attempts':0,'measured_invalid_exceptions':0,'helper_readbacks':0,'setup_calls':{'Vector3':0},'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numeric_semantics_limit':'Zero-angle identity results only; no order-composition semantics proof.','preservation_limit':'Only /obj immediate children and named PDG contexts; not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Rotation builder child deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert str(actual)==expected['path']and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString();parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        exercise(hou,result,cases);assert result['target_method_attempts']==10 and result['validated_valid_calls']==9 and result['invalid_order_attempts']==1 and result['measured_invalid_exceptions']in(0,1)and result['target_method_invocations']==10-result['measured_invalid_exceptions']
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
