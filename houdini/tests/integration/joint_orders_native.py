"""Measure owned joint rotation orders without guessing invalid-input behavior."""
from pathlib import Path
import hashlib,importlib.util,json,os,resource,signal,sys,traceback
helper_path=Path(__file__).with_name('oriented_bounds_native.py')
assert hashlib.sha256(helper_path.read_bytes()).hexdigest()=='76a91566eba8ce5af1773e9fe5bf1c244bbec7f3e81cc6327589c552d619fc2f'
spec=importlib.util.spec_from_file_location('reviewed_bounds_helpers',helper_path);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers);invoke=helpers.invoke;preserve=helpers.preserve

def exercise(hou,result,orders):
    obs={'passed':False,'calls':[],'attempted_inputs':[],'cleanup':{'needed':False,'completed':True,'reason':'Owned new skeleton and joint only; no existing objects or scene mutation.'}}
    result['observations'].append(obs)
    skeleton=joint=getter=value=None
    try:
        skeleton=hou.ik.Skeleton();result['setup_calls']['Skeleton']+=1
        result['alias_correspondence']={'Skeleton':{'actual_type':type(skeleton).__name__,'public_is_canonical':hou.ik.Skeleton is vars(hou)['_ik_Skeleton']}}
        assert type(skeleton)is hou.ik.Skeleton and hou.ik.Skeleton is vars(hou)['_ik_Skeleton']
        joint=skeleton.addJoint();result['setup_calls']['addJoint']+=1
        result['alias_correspondence']['Joint']={'actual_type':type(joint).__name__,'public_is_canonical':hou.ik.Joint is vars(hou)['_ik_Joint']}
        assert type(joint)is hou.ik.Joint and hou.ik.Joint is vars(hou)['_ik_Joint']
        def getter(stage,expected=None):
            obs['attempted_inputs'].append({'method':'rotationOrder','stage':stage})
            value,row=invoke(result,obs,'hou.ik.Joint.rotationOrder',joint.rotationOrder,str)
            row.update(stage=stage,value=value[:32],value_length=len(value),value_truncated=len(value)>32,in_documented_six_value_domain=value in orders)
            if expected is not None:assert value==expected
            return row
        getter('initial');result['validated_valid_calls']+=1
        for order in orders:
            obs['attempted_inputs'].append({'method':'setRotationOrder','stage':'valid_roundtrip','order':order})
            _,row=invoke(result,obs,'hou.ik.Joint.setRotationOrder',lambda:joint.setRotationOrder(order),type(None));row.update(stage='valid_roundtrip',input_order=order);result['validated_valid_calls']+=1
            getter('valid_roundtrip',order);result['validated_valid_calls']+=1
        obs['attempted_inputs'].append({'method':'setRotationOrder','stage':'invalid_measurement','order':'invalid'})
        row={'method':'hou.ik.Joint.setRotationOrder','stage':'invalid_measurement','attempted':True,'completed':False,'input_order':'invalid','domain_judgment':'pending_separate_review'};obs['calls'].append(row);result['target_method_attempts']+=1;result['invalid_setter_attempts']+=1
        try:value=joint.setRotationOrder('invalid')
        except BaseException as error:
            cls=type(error);row.update(error_type=cls.__name__,error_module=cls.__module__,error_qualname=cls.__qualname__,exact_builtin_ValueError=cls is ValueError,exact_builtin_TypeError=cls is TypeError,exact_hou_OperationFailed=cls is hou.OperationFailed)
            if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
            result['measured_invalid_exceptions']+=1
        else:
            row.update(completed=True,actual_type=type(value).__name__);result['target_method_invocations']+=1
            if type(value)in(bool,int,float,type(None)):row['value']=value
            elif type(value)is str:row.update(value=value[:32],value_length=len(value))
            else:row['contents_uninspected']=True
        getter('after_invalid_attempt');result['post_invalid_getter_results']+=1
        obs['passed']=True
    except BaseException as error:
        obs['primary_error_type']=type(error).__name__
        obs['primary_traceback']=traceback.format_exc()
        # Finished helper/getter frames can retain bound joint methods. Retain
        # the failure first, then clear those references while the owner lives.
        traceback.clear_frames(error.__traceback__)
        raise
    finally:
        value=None
        getter=None
        joint=None
        result['owned_joint_references_released_while_skeleton_live']=skeleton is not None
        skeleton=None


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'domain_judgment':'pending_separate_review','observations':[],'target_method_attempts':0,'target_method_invocations':0,'validated_valid_calls':0,'invalid_setter_attempts':0,'measured_invalid_exceptions':0,'post_invalid_getter_results':0,'helper_readbacks':0,'setup_calls':{'Skeleton':0,'addJoint':0},'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'preservation_limit':'Only /obj immediate children and named PDG contexts; not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Joint rotation order child deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert str(actual)==expected['path']and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString();parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        assert cases['orders']==['xyz','xzy','yxz','yzx','zxy','zyx'];exercise(hou,result,cases['orders'])
        assert result['target_method_attempts']==15 and result['validated_valid_calls']==13 and result['invalid_setter_attempts']==1 and result['post_invalid_getter_results']==1 and result['measured_invalid_exceptions']in(0,1)and result['target_method_invocations']==15-result['measured_invalid_exceptions']
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
