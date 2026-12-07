"""Observe the previously unexecuted rectangle family using SDK radii semantics."""
from pathlib import Path
import hashlib,importlib.util,json,os,resource,signal,sys,traceback

helper_path=Path(__file__).with_name('oriented_bounds_native.py')
assert hashlib.sha256(helper_path.read_bytes()).hexdigest()=='76a91566eba8ce5af1773e9fe5bf1c244bbec7f3e81cc6327589c552d619fc2f'
spec=importlib.util.spec_from_file_location('reviewed_bounds_helpers',helper_path)
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
invoke=helpers.invoke
preserve=helpers.preserve

def validate_rectangle(points,center,radii,orientation,expected_center,full_lengths,tolerance):
    # SDK HOM wrapper returns UT_OBBox2D radii; never fit scale to observations.
    assert len(radii)==2 and all(type(x)is float for x in radii)
    helpers.validate(points,center,[2*x for x in radii],orientation,expected_center,full_lengths,tolerance,True)

def exercise(hou,result,case,tolerance):
    observation={'case':1,'passed':False,'raw':{},'calls':[],'cleanup':{'needed':False,'completed':True,'reason':'No Geometry or scene mutation; owned numeric values die with child process.'}}
    result['observations'].append(observation)
    vectors=[hou.Vector2(tuple(xy)) for xy in case['points2']];result['setup_calls']['Vector2']+=4
    call=lambda name,fn,expected,kind=None:invoke(result,observation,name,fn,expected,kind)
    rectangle,_=call('hou.OrientedBoundingRect.__init__',lambda:hou.OrientedBoundingRect(vectors),hou.OrientedBoundingRect)
    raw=observation['raw']
    for method,expected,length,key in [('center',hou.Vector2,2,'center'),('sizevec',hou.Vector2,2,'radii'),('orientation',hou.Matrix2,4,'orientation')]:
        _,row=call('hou.OrientedBoundingRect.'+method,getattr(rectangle,method),expected,length)
        raw[key]=row['value']
    validate_rectangle(case['points2'],raw['center'],raw['radii'],raw['orientation'],case['center2'],case['dimensions2'],tolerance)
    observation['passed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'observations':[],'target_method_invocations':0,'target_method_attempts':0,'setup_calls':{'Vector2':0},'helper_readbacks':0,'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'preservation_limit':'Only /obj immediate children and named PDG contexts; not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Oriented bounds child deadline')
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
        exercise(hou,result,cases['cases'][1],cases['tolerance'])
        assert result['target_method_invocations']==4 and result['helper_readbacks']==3 and all(x['passed'] for x in result['observations']) and len(result['observations'])==1
        result['complete']=True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        preserve(result,parent,before,contexts,pdg)
        (out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
