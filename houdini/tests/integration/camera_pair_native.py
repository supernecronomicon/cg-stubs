"""Twelve camera pair getters on owned standalone/in-memory objects."""
import hashlib,json,os,resource,signal,sys,traceback
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);METHODS=('cropMin','cropMax','windowMin','windowMax','clippingPlanes','shutter')
r={'complete':False,'selected_records':{f'hou.{cls}.{name}':{'passed':False,'observations':[]}for cls in('Camera','CameraPrim')for name in METHODS},'target_method_invocations':0,'setup_calls_uncredited':[],'newly_typed':0,'full_public_denominator_known':False,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
def timeout(signum,frame):raise TimeoutError('Camera pair deadline')
signal.signal(signal.SIGALRM,timeout)
def capture(value):
 if type(value)in(int,float,str,bool,type(None)):return {'type':type(value).__name__,'value':value}
 if type(value)in(tuple,list):return {'type':type(value).__name__,'length':len(value),'items':[{'type':type(x).__name__,'value':x}if type(x)in(int,float,str,bool,type(None))else{'type_name':type(x).__name__,'contents_uninspected':True}for x in value[:16]],'truncated':len(value)>16}
 return {'type_module':type(value).__module__,'type_name':type(value).__name__,'contents_uninspected':True}
# Expected getter values are explicit independent literals, based on documented parameter meanings.
CASES=[{'parameters':{'cropmin':(0.125,0.25),'cropmax':(0.75,0.875),'windowmin':(-1.0,-0.5),'windowmax':(1.0,1.5),'clipnear':0.25,'clipfar':128.0,'shutteropen':-0.25,'shutterclose':0.25},'expected':{'cropMin':(0.125,0.25),'cropMax':(0.75,0.875),'windowMin':(-1.0,-0.5),'windowMax':(1.0,1.5),'clippingPlanes':(0.25,128.0),'shutter':(-0.25,0.25)}},{'parameters':{'cropmin':(0.0,0.125),'cropmax':(0.5,0.75),'windowmin':(-0.75,-0.25),'windowmax':(0.75,1.25),'clipnear':0.5,'clipfar':256.0,'shutteropen':-0.125,'shutterclose':0.375},'expected':{'cropMin':(0.0,0.125),'cropMax':(0.5,0.75),'windowMin':(-0.75,-0.25),'windowMax':(0.75,1.25),'clippingPlanes':(0.5,256.0),'shutter':(-0.125,0.375)}}]
geometry=None
try:
 signal.alarm(90)
 import hou
 assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3];source=Path(hou.__file__);assert source.name=='hou.py'and hashlib.sha256(source.read_bytes()).hexdigest()=='7cab19b2ee847dedb02a3741460017fde89d5949d253ab084160eb38b975ee67';r['hou_source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest();r['affinity']=[2,3];r['is_ui_available']=hou.isUIAvailable();assert not r['is_ui_available']
 seen={}
 for cls_name,cls in(('Camera',hou.Camera),('CameraPrim',hou.CameraPrim)):
  own=type.__dict__['__dict__'].__get__(cls);assert own.get('__module__')=='hou'
  for name in METHODS:
   identity='hou.'+cls_name+'.'+name;row=r['selected_records'][identity];row['metadata']={'declared_on_selected_class':name in own,'class_module':own.get('__module__'),'class_qualname':own.get('__qualname__')};assert name in own;obj=own[name];alias=seen.setdefault(id(obj),identity);row['metadata']['in_child_descriptor_canonical_binding']=alias;assert alias==identity
 camera=hou.Camera();r['setup_calls_uncredited'].append('hou.Camera()');geometry=hou.Geometry();r['setup_calls_uncredited'].append('hou.Geometry()');prim=geometry.createCameraPrim();r['setup_calls_uncredited'].append('owned Geometry.createCameraPrim()');r['camera_primitive_created']=prim is not None;assert prim is not None and type(prim)is hou.CameraPrim and type(camera)is hou.Camera
 for cls_name,value in(('Camera',camera),('CameraPrim',prim)):
  for index,case in enumerate(CASES):
   setup={'owner':cls_name,'case':index,'parameters':case['parameters'],'passed':False};r['setup_calls_uncredited'].append(setup);returned=value.setParms(case['parameters']);setup['return']=capture(returned);assert returned is None;setup['passed']=True
   for method in METHODS:
    identity='hou.'+cls_name+'.'+method;row=r['selected_records'][identity];obs={'case':index,'expected':case['expected'][method],'passed':False};row['observations'].append(obs);r['target_method_invocations']+=1
    try:actual=getattr(value,method)()
    except BaseException as error:obs['error_type']=type(error).__name__;raise
    obs['observed']=capture(actual);assert type(actual)is tuple and len(actual)==2 and all(type(x)is float for x in actual)and actual==case['expected'][method];obs['passed']=True
  for method in METHODS:
   row=r['selected_records']['hou.'+cls_name+'.'+method];row['passed']=len(row['observations'])==2 and all(x['passed']for x in row['observations'])
 assert r['target_method_invocations']==24 and all(x['passed']for x in r['selected_records'].values());r['complete']=True
except BaseException as error:r['fatal_type']=type(error).__name__;traceback.print_exc()
finally:
 signal.alarm(0)
 if geometry is not None:
  try:geometry.clear();r['owned_geometry_cleared']=len(geometry.prims())==0;assert r['owned_geometry_cleared']
  except BaseException as error:r['cleanup_error_type']=type(error).__name__;r['complete']=False
 (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
if not r['complete']:sys.exit(1)
