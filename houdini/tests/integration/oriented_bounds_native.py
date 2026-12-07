"""Finite owned point bounds; row axes, enclosing 3D and minimum-area 2D."""
from pathlib import Path
import hashlib,json,math,os,resource,signal,sys,traceback

def validate(points,center,size,rotation,expected_center,expected_size,tolerance,minimum):
    n=len(center)
    assert len(size)==n and len(rotation)==n*n
    assert all(type(x)is float and math.isfinite(x) for x in (*center,*size,*rotation))
    assert all(x>0 for x in size)
    close=lambda a,b:abs(a-b)<=tolerance*max(1,abs(a),abs(b))
    assert all(close(a,b) for a,b in zip(center,expected_center))
    axes=[rotation[i*n:(i+1)*n] for i in range(n)]
    dot=lambda a,b:sum(x*y for x,y in zip(a,b))
    assert all(close(dot(a,b),float(i==j)) for i,a in enumerate(axes) for j,b in enumerate(axes))
    projections=[[dot([p[j]-center[j] for j in range(n)],axis) for p in points] for axis in axes]
    assert all(abs(x)<=size[i]/2+tolerance for i,values in enumerate(projections) for x in values)
    assert all(close(min(values),-size[i]/2) and close(max(values),size[i]/2) for i,values in enumerate(projections))
    if minimum:
        assert all(close(a,b) for a,b in zip(sorted(size),sorted(expected_size)))
        # Each original corner must also be a reconstructed rectangle corner.
        assert all(all(close(abs(values[k]),size[i]/2) for i,values in enumerate(projections)) for k in range(len(points)))

def invoke(result,observation,name,call,expected,kind=None):
    row={'method':name,'attempted':True,'completed':False}
    observation.setdefault('calls',[]).append(row)
    result['target_method_attempts']+=1
    try:
        value=call()
        row.update(completed=True,actual_type=type(value).__name__)
        result['target_method_invocations']+=1
        assert type(value)is expected
        if kind:
            # Only exact SDK Vector/Matrix classes may dispatch readback helpers.
            raw=tuple(value) if kind in (2,3) else value.asTuple()
            result['helper_readbacks']+=1
            row['readback_type']=type(raw).__name__
            assert type(raw)is tuple and len(raw)==kind and all(type(x)is float for x in raw)
            row['value']=list(raw)
        elif type(value) in (bool,int,float,str,type(None)):
            row['value']=value
        else:row['contents_uninspected']=True
        return value,row
    except BaseException as error:
        row['error_type']=type(error).__name__
        raise

def exercise(hou,result,cases,tolerance):
    for index,case in enumerate(cases):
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
            vectors=[hou.Vector2(tuple(xy)) for xy in case['points2']];result['setup_calls']['Vector2']+=4
            rectangle,_=call('hou.OrientedBoundingRect.__init__',lambda:hou.OrientedBoundingRect(vectors),hou.OrientedBoundingRect)
            for method,expected,length,key in [('center',hou.Vector2,2,'rect_center'),('sizevec',hou.Vector2,2,'rect_size'),('orientation',hou.Matrix2,4,'orientation')]:
                _,row=call('hou.OrientedBoundingRect.'+method,getattr(rectangle,method),expected,length)
                raw[key]=row['value']
            # Each result was safely retained before the following target call.
            assert raw['valid'] and raw['inside'] and not raw['outside']
            validate(case['points3'],raw['center'],raw['size'],raw['rotation'],case['center3'],case['dimensions3'],tolerance,False)
            validate(case['points2'],raw['rect_center'],raw['rect_size'],raw['orientation'],case['center2'],case['dimensions2'],tolerance,True)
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

def preserve(result,parent,before,contexts,pdg):
    for key,query,expected in [('cleanup_preserved_scene',lambda:tuple(parent.children()),before),('cleanup_preserved_contexts',lambda:tuple(sorted(pdg.GraphContext.names())),contexts)]:
        result[key]=False
        if expected is None:
            result[key+'_error_type']='SnapshotUnavailable'
            continue
        try:result[key]=query()==expected
        except BaseException as error:result[key+'_error_type']=type(error).__name__
    result['complete']=result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts'] and all(x['cleanup']['completed'] for x in result['observations'])

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'observations':[],'target_method_invocations':0,'target_method_attempts':0,'setup_calls':{name:0 for name in ('Geometry','createPoint','setPosition','Vector2','clear')},'helper_readbacks':0,'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'preservation_limit':'Only /obj immediate children and named PDG contexts; not whole-scene snapshot.'}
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
        exercise(hou,result,cases['cases'],cases['tolerance'])
        assert result['target_method_invocations']==22 and result['helper_readbacks']==12 and all(x['passed'] for x in result['observations']) and len(result['observations'])==2
        result['complete']=True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        preserve(result,parent,before,contexts,pdg)
        (out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
