"""Finite identity-matrix order inputs; retain actual returns and exceptions."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,math,os,resource,signal,sys,traceback
helper_path=Path(__file__).with_name('oriented_bounds_native.py')
assert hashlib.sha256(helper_path.read_bytes()).hexdigest()=='76a91566eba8ce5af1773e9fe5bf1c244bbec7f3e81cc6327589c552d619fc2f'
spec=importlib.util.spec_from_file_location('reviewed_bounds_helpers',helper_path);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
invoke=helpers.invoke;preserve=helpers.preserve

def components(value,row,hou,result):
    row['actual_type']=type(value).__name__
    if type(value)is not hou.Vector3:
        row['unexpected_value_type']=type(value).__name__
        raise AssertionError('Expected exact Vector3 component value')
    raw=tuple(value);result['helper_readbacks']+=1
    row['readback_type']=type(raw).__name__;row['component_count']=len(raw);row['components_truncated']=len(raw)>3
    row['component_types']=[type(x).__name__ for x in raw[:3]]
    row['components']=[x if type(x)in(float,int,bool,type(None))and(type(x)is not float or math.isfinite(x))else{'unexpected_type':type(x).__name__,'nonfinite':type(x)is float}for x in raw[:3]]
    assert len(raw)==3 and all(type(x)is float and math.isfinite(x)for x in raw)
    return raw

def capture(value,row,hou,result,kind):
    if kind=='vector':
        assert components(value,row,hou,result)==(0.,0.,0.)
        return
    row['key_count']=len(value);row['keys_truncated']=len(value)>4
    row['keys']=[k[:64]if type(k)is str else{'unexpected_type':type(k).__name__}for k in itertools.islice(value,4)]
    row['entries']=[]
    # Record all bounded actual entries before comparing expected key names or values.
    for key,item in itertools.islice(value.items(),4):
        saved={'key':key[:64]if type(key)is str else{'unexpected_type':type(key).__name__}}
        row['entries'].append(saved);components(item,saved,hou,result)
    assert len(value)==4 and set(value)=={'rotate','scale','translate','shear'}
    for saved in row['entries']:
        expected=(1.,1.,1.)if saved['key']=='scale'else(0.,0.,0.)
        assert tuple(saved['components'])==expected

def exercise(hou,result,cases):
    matrix=hou.Matrix4(1.0);result['setup_calls']={'Matrix4':1}
    assert type(matrix)is hou.Matrix4
    for case in cases:
        obs={'identity':case['identity'],'passed':False,'calls':[],'attempted_inputs':[],'cleanup':{'needed':False,'completed':True,'reason':'Owned numeric matrix only; no scene mutation.'}}
        result['observations'].append(obs)
        method=getattr(matrix,case['identity'].rsplit('.',1)[1]);expected=dict if case['kind']=='dict'else hou.Vector3
        for inp in case['inputs']:
            args=inp['args'];obs['attempted_inputs'].append({'args':args,'invalid_input':inp['invalid']})
            if not inp['invalid']:
                value,row=invoke(result,obs,case['identity'],lambda:method(*args),expected)
                capture(value,row,hou,result,case['kind']);result['validated_valid_calls']+=1
                continue
            row={'method':case['identity'],'attempted':True,'completed':False,'exception_domain_judgment':'pending_separate_review'}
            obs['calls'].append(row);result['target_method_attempts']+=1
            try:value=method(*args)
            except BaseException as error:
                cls=type(error);row.update(error_type=cls.__name__,error_module=cls.__module__,error_qualname=cls.__qualname__,exact_builtin_ValueError=cls is ValueError,exact_hou_OperationFailed=cls is hou.OperationFailed)
                if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
                result['measured_negative_exceptions']+=1
            else:
                row.update(completed=True,actual_type=type(value).__name__);result['target_method_invocations']+=1
                if type(value)is expected:capture(value,row,hou,result,case['kind'])
                raise AssertionError('Invalid order unexpectedly returned')
        obs['passed']=True
    raw=matrix.asTuple();result['helper_readbacks']+=1
    row={'matrix_dimension':4,'actual_type':type(raw).__name__};result['preserved_matrix_components']=[row]
    if type(raw)is tuple:
        row['component_count']=len(raw);row['types']=[type(x).__name__ for x in raw[:16]]
        row['values']=[x if type(x)is float and math.isfinite(x)else{'unexpected_type':type(x).__name__}for x in raw[:16]]
    assert type(raw)is tuple and len(raw)==16 and all(type(x)is float for x in raw)
    assert raw==tuple(float(i==j)for i in range(4)for j in range(4))

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'observations':[],'target_method_attempts':0,'target_method_invocations':0,'validated_valid_calls':0,'measured_negative_exceptions':0,'exception_domain_judgment':'pending_separate_review','original26_call_gate_passed':False,'setup_calls':{},'helper_readbacks':0,'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'preservation_limit':'Only /obj immediate children and named PDG contexts; not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Matrix4 order continuation deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert str(actual)==expected['path']and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString();parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        exercise(hou,result,cases['cases'])
        assert result['target_method_attempts']==18 and result['target_method_invocations']==14 and result['validated_valid_calls']==14 and result['measured_negative_exceptions']==4 and all(x['passed']for x in result['observations'])and len(result['observations'])==2
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
