"""Observe documented flat and nested matrix replacement inputs."""
from pathlib import Path
import hashlib,importlib.util,json,math,os,resource,signal,sys,traceback

helper_path=Path(__file__).with_name('oriented_bounds_native.py')
assert hashlib.sha256(helper_path.read_bytes()).hexdigest()=='76a91566eba8ce5af1773e9fe5bf1c244bbec7f3e81cc6327589c552d619fc2f'
spec=importlib.util.spec_from_file_location('reviewed_bounds_helpers',helper_path)
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
invoke=helpers.invoke
preserve=helpers.preserve

def exercise(hou,result,cases):
    for index,case in enumerate(cases):
        observation={'case':index,'matrix':case['name'],'passed':False,'calls':[], 'cleanup':{'needed':False,'completed':True,'reason':'Owned numeric matrix only; no scene mutation.'}}
        result['observations'].append(observation)
        expected=getattr(hou,case['name']);matrix=expected();result['setup_calls'][case['name']]+=1
        observation['setup_type']=type(matrix).__name__;assert type(matrix)is expected
        for shape in ('flat','nested'):
            value=tuple(case[shape]) if shape=='flat' else tuple(tuple(row)for row in case[shape])
            observation.setdefault('attempted_input_shapes',[]).append(shape)
            _,row=invoke(result,observation,'hou.'+case['name']+'.setTo',lambda:matrix.setTo(value),type(None))
            row['input_shape']=shape
            raw=matrix.asTuple();result['helper_readbacks']+=1
            row['readback_type']=type(raw).__name__
            if type(raw)is tuple:
                row['component_count']=len(raw)
                row['components_truncated']=len(raw)>16
                row['component_types']=[type(x).__name__ for x in raw[:16]]
                row['components']=[]
                for component in raw[:16]:
                    if type(component)is float:
                        saved=component if math.isfinite(component) else {'nonfinite': 'nan' if math.isnan(component) else 'positive_infinity' if component>0 else 'negative_infinity'}
                    elif type(component)in (bool,int,type(None)):
                        saved=component
                    else:
                        saved={'unexpected_type':type(component).__name__}
                    row['components'].append(saved)
            assert type(raw)is tuple
            assert len(raw)==case['dimension']**2 and all(type(x)is float and math.isfinite(x) for x in raw)
            assert list(raw)==case[shape+'_expected']
        observation['passed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'observations':[],'target_method_invocations':0,'target_method_attempts':0,'setup_calls':{'Matrix2':0,'Matrix3':0,'Matrix4':0},'helper_readbacks':0,'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'preservation_limit':'Only /obj immediate children and named PDG contexts; not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Nested matrix input child deadline')
    signal.signal(signal.SIGALRM,deadline);parent=None;before=None;contexts=None;pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name]
            row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row
            assert str(actual)==expected['path'] and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508) and sorted(os.sched_getaffinity(0))==[2,3] and not hou.isUIAvailable()
        result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString()
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        exercise(hou,result,cases['cases'])
        assert result['target_method_invocations']==6 and result['helper_readbacks']==6 and all(x['passed'] for x in result['observations']) and len(result['observations'])==3
        result['complete']=True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        preserve(result,parent,before,contexts,pdg)
        (out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
