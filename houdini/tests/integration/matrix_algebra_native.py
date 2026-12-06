"""Nine existing matrix methods, two independently specified cases per dimension."""
import hashlib,json,math,os,resource,signal,sys,traceback
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);casefile=Path(__file__).with_name('matrix-algebra-cases.json');METHODS=('determinant','transposed','inverted');r={'complete':False,'selected_records':{f'hou.Matrix{dim}.{name}':{'passed':False,'observations':[]}for dim in(2,3,4)for name in METHODS},'target_method_invocations':0,'uncredited_constructor_calls':0,'uncredited_asTuple_calls':0,'newly_typed':0,'existing_signature_improvements':0,'full_public_denominator_known':False,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numeric_comparison':{'relative_tolerance':1e-12,'absolute_tolerance':1e-12,'reason':'Explicit small tolerance for finite inversion/determinant arithmetic; exact tuple dimensions, float types and unchanged inputs are separate checks.'}}
def timeout(signum,frame):raise TimeoutError('Matrix algebra deadline')
signal.signal(signal.SIGALRM,timeout)
def capture(value):
 if type(value)in(int,float,str,bool,type(None)):return {'type':type(value).__name__,'value':value}
 if type(value)is tuple:return {'type':'tuple','length':len(value),'items':[{'type':type(x).__name__,'value':x}if type(x)in(int,float,str,bool,type(None))else{'type_name':type(x).__name__,'contents_uninspected':True}for x in value[:32]],'truncated':len(value)>32}
 return {'type_module':type(value).__module__,'type_name':type(value).__name__,'contents_uninspected':True}
def close(actual,expected):return math.isclose(actual,expected,rel_tol=1e-12,abs_tol=1e-12)
try:
 signal.alarm(90)
 r['cases_sha256']=hashlib.sha256(casefile.read_bytes()).hexdigest();assert r['cases_sha256']=='d7a3700c458b2244465e1f3e5902f03ff2d918f9a466ab4afd8ff0b717645c1f';cases=json.loads(casefile.read_text())
 import hou
 assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3];source=Path(hou.__file__);assert source.name=='hou.py'and hashlib.sha256(source.read_bytes()).hexdigest()=='7cab19b2ee847dedb02a3741460017fde89d5949d253ab084160eb38b975ee67';r['hou_source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest();r['affinity']=[2,3];r['is_ui_available']=hou.isUIAvailable();assert not r['is_ui_available'];seen={}
 for dim,ctor in((2,hou.Matrix2),(3,hou.Matrix3),(4,hou.Matrix4)):
  cls_name='Matrix'+str(dim);own=type.__dict__['__dict__'].__get__(ctor);assert own.get('__module__')=='hou'
  for name in METHODS:
   identity='hou.'+cls_name+'.'+name;row=r['selected_records'][identity];row['metadata']={'declared_on_selected_class':name in own,'class_module':own.get('__module__'),'class_qualname':own.get('__qualname__')};assert name in own;alias=seen.setdefault(id(own[name]),identity);row['metadata']['in_child_descriptor_canonical_binding']=alias;assert alias==identity
  for index,case in enumerate(cases[str(dim)]):
   expected_input=tuple(case['input']);value=ctor(expected_input);r['uncredited_constructor_calls']+=1
   for method,key in(('determinant','determinant'),('transposed','transpose'),('inverted','inverse')):
    identity='hou.'+cls_name+'.'+method;row=r['selected_records'][identity];obs={'case':index,'input':case['input'],'expected':case[key],'passed':False};row['observations'].append(obs);r['target_method_invocations']+=1
    try:actual=getattr(value,method)()
    except BaseException as error:obs['error_type']=type(error).__name__;raise
    obs['observed']=capture(actual)
    if method=='determinant':assert type(actual)is float and close(actual,case[key])
    else:
     assert type(actual)is ctor
     try:components=actual.asTuple();r['uncredited_asTuple_calls']+=1
     except BaseException as error:obs['result_components_error_type']=type(error).__name__;raise
     obs['observed_components']=capture(components);assert type(components)is tuple and len(components)==dim*dim and all(type(x)is float for x in components)and all(close(x,y)for x,y in zip(components,case[key]))
    unchanged=value.asTuple();r['uncredited_asTuple_calls']+=1;obs['input_after']=capture(unchanged);assert type(unchanged)is tuple and unchanged==expected_input;obs['passed']=True
  for method in METHODS:
   row=r['selected_records']['hou.'+cls_name+'.'+method];row['passed']=len(row['observations'])==2 and all(x['passed']for x in row['observations'])
 assert r['target_method_invocations']==18 and r['uncredited_constructor_calls']==6 and r['uncredited_asTuple_calls']==30 and all(x['passed']for x in r['selected_records'].values());r['complete']=True
except BaseException as error:r['fatal_type']=type(error).__name__;traceback.print_exc()
finally:
 signal.alarm(0);(out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
if not r['complete']:sys.exit(1)
