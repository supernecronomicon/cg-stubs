"""Observe only the previously unexecuted second 3D point family."""
from pathlib import Path
import hashlib,importlib.util,json,os,resource,signal,sys,traceback

helper_path=Path(__file__).with_name('oriented_bounds_native.py')
assert hashlib.sha256(helper_path.read_bytes()).hexdigest()=='76a91566eba8ce5af1773e9fe5bf1c244bbec7f3e81cc6327589c552d619fc2f'
spec=importlib.util.spec_from_file_location('reviewed_bounds_helpers',helper_path)
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
invoke=helpers.invoke
preserve=helpers.preserve

def exercise(hou,result,case,tolerance):
    for index in (1,):
        observation={'case':index,'passed':False,'raw':{},'calls':[],'cleanup':{'attempted':False,'completed':False}}
        result['observations'].append(observation)
        geometry=hou.Geometry();result['setup_calls']['Geometry']+=1
        try:
            for xyz in case['points3']:
                point=geometry.createPoint();result['setup_calls']['createPoint']+=1
                point.setPosition(tuple(xyz));result['setup_calls']['setPosition']+=1
            call=lambda name,fn,expected,kind=None:invoke(result,observation,name,fn,expected,kind)
            box,_=call('hou.Geometry.orientedBoundingBox',geometry.orientedBoundingBox,hou.OrientedBoundingBox)
            raw=observation['raw']
            for method,expected,length,key in [('center',hou.Vector3,3,'center'),('sizevec',hou.Vector3,3,'size'),('rotation',hou.Matrix3,9,'rotation'),('isValid',bool,None,'valid')]:
                _,row=call('hou.OrientedBoundingBox.'+method,getattr(box,method),expected,length)
                raw[key]=row['value']
            _,row=call('hou.OrientedBoundingBox.contains',lambda:box.contains(tuple(case['center3'])),bool);raw['inside']=row['value']
            _,row=call('hou.OrientedBoundingBox.contains',lambda:box.contains(tuple(case['outside3'])),bool);raw['outside']=row['value']
            # Each result was safely retained before the following target call.
            assert raw['valid'] and raw['inside'] and not raw['outside']
            helpers.validate(case['points3'],raw['center'],raw['size'],raw['rotation'],case['center3'],case['dimensions3'],tolerance,False)
            observation['passed']=True
        except BaseException as error:
            observation['primary_error_type']=type(error).__name__
            raise
        finally:
            observation['cleanup']['attempted']=True
            result['setup_calls']['clear']+=1
            try:
                geometry.clear();observation['cleanup']['completed']=True
            except BaseException as error:
                observation['cleanup']['error_type']=type(error).__name__
                observation['passed']=False

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'observations':[],'target_method_invocations':0,'target_method_attempts':0,'setup_calls':{name:0 for name in ('Geometry','createPoint','setPosition','clear')},'helper_readbacks':0,'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'preservation_limit':'Only /obj immediate children and named PDG contexts; not whole-scene snapshot.'}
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
        assert result['target_method_invocations']==7 and result['helper_readbacks']==3 and all(x['passed'] for x in result['observations']) and len(result['observations'])==1
        result['complete']=True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        preserve(result,parent,before,contexts,pdg)
        (out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
