"""Six public matrix tuple getters, two literal non-symmetric inputs per dimension."""
import hashlib,json,os,resource,signal,sys,traceback
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
out=Path(sys.argv[1]);r={'complete':False,'selected_records':{},'target_method_invocations':0,'setup_constructor_calls':0,'newly_typed':0,'existing_signature_improvements':0,'full_public_denominator_known':False,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
def timeout(signum,frame):raise TimeoutError('Matrix tuple child deadline')
signal.signal(signal.SIGALRM,timeout)
# Explicit expected nested tuples are independent of the getters under test.
CASES={2:[((1.0,2.0,3.0,4.0),((1.0,2.0),(3.0,4.0))),((-4.0,-3.0,-2.0,-1.0),((-4.0,-3.0),(-2.0,-1.0)))],3:[((1.0,2.0,3.0,4.0,5.0,6.0,7.0,8.0,9.0),((1.0,2.0,3.0),(4.0,5.0,6.0),(7.0,8.0,9.0))),((-9.0,-8.0,-7.0,-6.0,-5.0,-4.0,-3.0,-2.0,-1.0),((-9.0,-8.0,-7.0),(-6.0,-5.0,-4.0),(-3.0,-2.0,-1.0)))],4:[((1.0,2.0,3.0,4.0,5.0,6.0,7.0,8.0,9.0,10.0,11.0,12.0,13.0,14.0,15.0,16.0),((1.0,2.0,3.0,4.0),(5.0,6.0,7.0,8.0),(9.0,10.0,11.0,12.0),(13.0,14.0,15.0,16.0))),((-16.0,-15.0,-14.0,-13.0,-12.0,-11.0,-10.0,-9.0,-8.0,-7.0,-6.0,-5.0,-4.0,-3.0,-2.0,-1.0),((-16.0,-15.0,-14.0,-13.0),(-12.0,-11.0,-10.0,-9.0),(-8.0,-7.0,-6.0,-5.0),(-4.0,-3.0,-2.0,-1.0)))]}
def capture(value, depth=0):
 if type(value) in (int,float,str,bool,type(None)):return {'type':type(value).__name__,'value':value}
 if type(value) in (tuple,list) and depth<3:return {'type':type(value).__name__,'length':len(value),'items':[capture(x,depth+1)for x in value[:64]],'truncated':len(value)>64}
 return {'type_module':type(value).__module__,'type_name':type(value).__name__,'contents_uninspected':True}
for dim in (2,3,4):
 for method in ('asTuple','asTupleOfTuples'):r['selected_records'][f'hou.Matrix{dim}.{method}']={'passed':False,'observations':[]}
try:
 signal.alarm(90)
 import hou
 assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]
 source=Path(hou.__file__);assert source.name=='hou.py';assert hashlib.sha256(source.read_bytes()).hexdigest()=='7cab19b2ee847dedb02a3741460017fde89d5949d253ab084160eb38b975ee67';r['hou_source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest();r['affinity']=[2,3];r['is_ui_available']=hou.isUIAvailable();assert not r['is_ui_available']
 for dim,ctor in((2,hou.Matrix2),(3,hou.Matrix3),(4,hou.Matrix4)):
  for flat,nested in CASES[dim]:
   assert len(flat)==dim*dim and len(nested)==dim and all(len(row)==dim for row in nested)
   value=ctor(flat);r['setup_constructor_calls']+=1
   for method,expected in (('asTuple',flat),('asTupleOfTuples',nested)):
    owner=r['selected_records'][f'hou.Matrix{dim}.{method}'];observation={'expected':expected,'passed':False};owner['observations'].append(observation)
    r['target_method_invocations']+=1
    try:actual=value.asTuple() if method=='asTuple' else value.asTupleOfTuples()
    except BaseException as error:observation['error_type']=type(error).__name__;raise
    observation['observed']=capture(actual)
    if method=='asTuple':assert type(actual)is tuple and len(actual)==dim*dim and all(type(x)is float for x in actual)and actual==expected
    else:assert type(actual)is tuple and len(actual)==dim and all(type(row)is tuple and len(row)==dim and all(type(x)is float for x in row)for row in actual)and actual==expected
    observation['passed']=True
  for method in ('asTuple','asTupleOfTuples'):
   owner=r['selected_records'][f'hou.Matrix{dim}.{method}'];owner['passed']=len(owner['observations'])==2 and all(x['passed']for x in owner['observations'])
 assert len(r['selected_records'])==6 and r['target_method_invocations']==12 and r['setup_constructor_calls']==6;r['complete']=True
except BaseException as error:r['fatal_type']=type(error).__name__;traceback.print_exc()
finally:
 signal.alarm(0);(out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
if not r['complete']:sys.exit(1)
