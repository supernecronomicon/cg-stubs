"""Nine vector methods against two independent nonzero cases per dimension."""
import hashlib,json,math,os,resource,signal,sys,traceback
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);casefile=Path(__file__).with_name('vector-length-cases.json');METHODS=('normalized','length','lengthSquared');r={'complete':False,'selected_records':{f'hou.Vector{dim}.{name}':{'passed':False,'observations':[]}for dim in(2,3,4)for name in METHODS},'target_method_invocations':0,'uncredited_constructor_calls':0,'uncredited_component_reads':0,'newly_typed':0,'existing_signature_improvements':0,'property_annotation_improvements':0,'full_public_denominator_known':False,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numeric_comparison':{'relative_tolerance':1e-12,'absolute_tolerance':1e-12,'reason':'Finite normalized arithmetic tolerance; exact input preservation, result classes and float types checked separately.'},'zero_vectors_tested':False}
def timeout(signum,frame):raise TimeoutError('Vector length deadline')
signal.signal(signal.SIGALRM,timeout)
def components(value,dim):
 items=tuple(value[i]for i in range(dim));r['uncredited_component_reads']+=dim;r['last_component_read']={'types':[type(x).__name__ for x in items],'values':[x if type(x)in(float,int,str,bool,type(None))else{'contents_uninspected':True}for x in items]};assert all(type(x)is float for x in items);return items
def close(actual,expected):return math.isclose(actual,expected,rel_tol=1e-12,abs_tol=1e-12)
try:
 signal.alarm(90)
 r['cases_sha256']=hashlib.sha256(casefile.read_bytes()).hexdigest();assert r['cases_sha256']=='2ec7059b89116519476396cc0813a80926fb1e58a67077efdb921c4ca8979327';cases=json.loads(casefile.read_text())
 import hou
 assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3];source=Path(hou.__file__);assert source.name=='hou.py'and hashlib.sha256(source.read_bytes()).hexdigest()=='7cab19b2ee847dedb02a3741460017fde89d5949d253ab084160eb38b975ee67';r['hou_source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest();r['affinity']=[2,3];assert not hou.isUIAvailable();seen={}
 for dim,ctor in((2,hou.Vector2),(3,hou.Vector3),(4,hou.Vector4)):
  cls_name='Vector'+str(dim);own=type.__dict__['__dict__'].__get__(ctor);assert own.get('__module__')=='hou'
  for name in METHODS:
   identity='hou.'+cls_name+'.'+name;row=r['selected_records'][identity];row['metadata']={'declared_on_selected_class':name in own,'class_module':own.get('__module__'),'class_qualname':own.get('__qualname__')};assert name in own;alias=seen.setdefault(id(own[name]),identity);row['metadata']['in_child_descriptor_canonical_binding']=alias;assert alias==identity
  for index,case in enumerate(cases[str(dim)]):
   assert len(case['input'])==dim and sum(x*x for x in case['input'])==case['length_squared']and case['length']>0
   value=ctor(tuple(case['input']));r['uncredited_constructor_calls']+=1;before=components(value,dim);assert before==tuple(case['input'])
   for method,key in(('normalized','normalized'),('length','length'),('lengthSquared','length_squared')):
    identity='hou.'+cls_name+'.'+method;row=r['selected_records'][identity];obs={'case':index,'input':case['input'],'expected':case[key],'passed':False};row['observations'].append(obs);r['target_method_invocations']+=1
    try:actual=getattr(value,method)()
    except BaseException as error:obs['error_type']=type(error).__name__;raise
    if method=='normalized':
     obs['result_type_module']=type(actual).__module__;obs['result_type_name']=type(actual).__name__;assert type(actual)is ctor;actual_components=components(actual,dim);obs['observed_components']=list(actual_components);assert all(close(x,y)for x,y in zip(actual_components,case[key]))
    else:obs['result_type_name']=type(actual).__name__;obs['observed']=actual if type(actual)in(float,int,str,bool,type(None))else{'contents_uninspected':True};assert type(actual)is float and close(actual,case[key])
    after=components(value,dim);obs['input_after']=list(after);assert after==before;obs['passed']=True
  for method in METHODS:
   row=r['selected_records']['hou.'+cls_name+'.'+method];row['passed']=len(row['observations'])==2 and all(x['passed']for x in row['observations'])
 assert len(seen)==9 and r['target_method_invocations']==18 and r['uncredited_constructor_calls']==6 and r['uncredited_component_reads']==90 and all(x['passed']for x in r['selected_records'].values());r['complete']=True
except BaseException as error:r['fatal_type']=type(error).__name__;traceback.print_exc()
finally:
 signal.alarm(0);(out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
if not r['complete']:sys.exit(1)
