"""SDK-free controls on actual finite geometry-delta capture and case boundaries."""
from pathlib import Path
import array,ast,hashlib,json,math,types
P=Path(__file__).parent;child=P/'geometry_delta_buffer_native.py';helper=Path.cwd()/'houdini/tests/integration/geometry_attribute_buffer_native.py'
if not helper.exists():helper=Path(__file__).with_name('geometry_attribute_buffer_native.py')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();tree=ast.parse(child.read_text());base=ast.parse(helper.read_text());ns={'array':array,'hashlib':hashlib,'math':math};results=[]
for source,names in [(base,{'payload_bytes','safe_value','measure_case','clear_geometry'}),(tree,{'positions','node_path','PrerequisiteUnavailable'})]:
 nodes=[n for n in source.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in names];assert len(nodes)==len(names);exec(compile(ast.Module(body=nodes,type_ignores=[]),str(child),'exec'),ns)
safe=ns['safe_value'];PrerequisiteUnavailable=ns['PrerequisiteUnavailable']
class Fatal(BaseException):pass
def case(name,fn):fn();results.append({'name':name,'passed':True})
class Geometry:
 def __init__(self,values=(0.0,0.0,0.0)):self.values=values;self.cleared=False
 def pointFloatAttribValues(self,name):assert name=='P';return self.values
 def clear(self):self.cleared=True;self.values=()
 def points(self):return []if self.cleared else[object()]
 def prims(self):return []
 def pointAttribs(self):return []
 def primAttribs(self):return []
 def vertexAttribs(self):return []
for label,value in [('valid',(0.0,0.0,0.0)),('int',(1,2,3)),('bool',(True,0.0,0.0)),('nonfinite',(float('inf'),0.0,0.0)),('list',[0.0,0.0,0.0]),('oversized',tuple(float(x)for x in range(10000)))]:
 def verify(label=label,value=value):
  observed={}
  try:r=ns['positions'](Geometry(value),observed,'input',safe)
  except AssertionError:assert label!='valid'
  else:assert label=='valid'and r==(0.0,0.0,0.0)
  if type(value)is tuple:assert len(observed['input']['prefix'])<=3
  json.dumps(observed,allow_nan=False)
 case('positions '+label,verify)
for label,path in [('valid','/obj/owned/edit'),('oversized','x'*10000),('unknown',object())]:
 def verify(label=label,path=path):
  observed={};node=types.SimpleNamespace(path=lambda:path)
  try:r=ns['node_path'](node,observed,'path')
  except AssertionError:assert label!='valid'
  else:assert label=='valid'and r==path
  if type(path)is str:assert len(observed['path'])<=256
  json.dumps(observed,allow_nan=False)
 case('path '+label,verify)
float32=object()
class GeometryDelta:
 calls=[];failure=None
 def __init__(self,edit):self.edit=edit
 def setPointPositionsFromString(self,*args):
  assert len(args)in(1,2)
  if len(args)==2:assert args[1]is float32
  GeometryDelta.calls.append(args)
  if len(GeometryDelta.calls)==1 and GeometryDelta.failure:raise GeometryDelta.failure('controlled')
  values=array.array('f');values.frombytes(ns['payload_bytes'](args[0]));self.edit.output=tuple(values)
class SopNode:
 receiver='valid'
 def __init__(self,source=False):self.output=(0.0,0.0,0.0);self.source=source
 def path(self):return '/obj/owned/edit'
 def setInput(self,*args):assert len(args)==2
 def geometry(self):return Geometry(self.output)
 def geometryDelta(self):
  if SopNode.receiver=='missing':return None
  if SopNode.receiver=='wrong':return object()
  return GeometryDelta(self)
 def cook(self,**kwargs):assert kwargs=={'force':True}
class Container:
 def __init__(self):self.destroyed=False
 def createNode(self,*args,**kwargs):assert args==('edit',);return SopNode()
 def destroy(self):self.destroyed=True
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');loop=next(n for n in ast.walk(main)if isinstance(n,ast.For)and isinstance(n.target,ast.Name)and n.target.id=='mode')
for label,failure,receiver in [('normal',None,'valid'),('ordinary',RuntimeError,'valid'),('fatal',Fatal,'valid'),('missing',None,'missing'),('wrong',None,'wrong')]:
 def verify(label=label,failure=failure,receiver=receiver):
  GeometryDelta.calls=[];GeometryDelta.failure=failure;SopNode.receiver=receiver;result={'observations':[]};views=[];container=Container();geom=Geometry();env={**ns,'hou':types.SimpleNamespace(SopNode=SopNode,Geometry=Geometry,GeometryDelta=GeometryDelta,numericData=types.SimpleNamespace(Float32=float32)),'container':container,'geometry':geom,'stash':SopNode(True),'initial':(0.0,0.0,0.0),'result':result,'views':views}
  try:
   exec(compile(ast.Module(body=[loop],type_ignores=[]),str(child),'exec'),env)
  except (Fatal,PrerequisiteUnavailable):assert label in('fatal','missing','wrong')
  else:assert label in('normal','ordinary')
  try:
   if label in('missing','wrong'):assert len(result['observations'])==1 and result['prerequisite_unavailable']and not GeometryDelta.calls and not views
   elif label=='fatal':assert len(result['observations'])==len(GeometryDelta.calls)==1 and not result['observations'][0]['passed']
   else:
    assert len(result['observations'])==len(GeometryDelta.calls)==8
    assert sum(x['passed']for x in result['observations'])==(8 if label=='normal'else 7)
    assert [len(x)for x in GeometryDelta.calls]==[1]*4+[2]*4
   json.dumps(result,allow_nan=False)
  finally:
   for v in views:v.release()
 case('actual case boundary '+label,verify)
# Exercise the three actual independent cleanup boundaries after simultaneous faults.
finally_body=next(n.finalbody for n in main.body if isinstance(n,ast.Try))
cleanup_nodes=[n for n in finally_body if isinstance(n,ast.For)or isinstance(n,ast.If)and isinstance(n.test,ast.Compare)]
assert len(cleanup_nodes)==3
class BadView:
 def release(self):raise Fatal('controlled view')
class BadContainer:
 def destroy(self):raise Fatal('controlled parent')
class BadGeometry:
 def clear(self):raise Fatal('controlled geometry')
def cleanup_faults():
 result={'cleanup':{'attempts':[]},'setup':{'container_path':'/obj/owned'}};errors=[];env={**ns,'result':result,'cleanup_errors':errors,'views':[BadView()],'container':BadContainer(),'geometry':BadGeometry(),'hou':types.SimpleNamespace(node=lambda path:None)}
 exec(compile(ast.Module(body=cleanup_nodes,type_ignores=[]),str(child),'exec'),env)
 assert len(result['cleanup']['attempts'])==len(errors)==3
 assert {x['kind']for x in result['cleanup']['attempts']}=={'memoryview_release','owned_container_destroy','geometry_clear'}
 assert all(x['error_type']=='Fatal'for x in result['cleanup']['attempts'])
 json.dumps(result,allow_nan=False)
case('three independent fatal cleanup attempts',cleanup_faults)
def wrong_container_stays_owned():
 class OwnedUnexpected:
  destroy_calls=0
  def destroy(self):self.destroy_calls+=1
 returned=OwnedUnexpected()
 class Parent:
  def createNode(self,*args,**kwargs):return returned
 parent=Parent();env={**ns,'result':{'setup':{},'cleanup':{'attempts':[]}},'container':None,'hou':types.SimpleNamespace(ObjNode=type('ExpectedObjNode',(),{}),node=lambda path:parent),'cleanup_errors':[]}
 # Slice the actual allocation/type-refusal boundary; no reconstructed factory decision.
 native_try=next(n for n in main.body if isinstance(n,ast.Try))
 setup=native_try.body
 first=next(i for i,n in enumerate(setup)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='created'for t in n.targets))
 last=next(i for i,n in enumerate(setup[first:],first)if isinstance(n,ast.If)and any(isinstance(x,ast.Raise)for x in n.body))
 try:exec(compile(ast.Module(body=setup[first:last+1],type_ignores=[]),str(child),'exec'),env)
 except PrerequisiteUnavailable:pass
 else:raise AssertionError('Unexpected container type accepted')
 assert env['container']is returned
 cleanup=next(n for n in cleanup_nodes if isinstance(n,ast.If)and isinstance(n.test.left,ast.Name)and n.test.left.id=='container')
 exec(compile(ast.Module(body=[cleanup],type_ignores=[]),str(child),'exec'),env)
 assert returned.destroy_calls==1 and len(env['result']['cleanup']['attempts'])==1
 assert env['result']['cleanup']['attempts'][0]['returned_type']=='NoneType'
 json.dumps(env['result'],allow_nan=False)
case('wrong container type remains in actual cleanup custody',wrong_container_stays_owned)
r={'passed':True,'cases':len(results),'results':results,'child_sha256':sha(child),'helper_sha256':sha(helper),'SDK_imported':False,'native_runs':0,'limits':['SDK-free fake receivers do not prove actual Edit delta availability or native mutation behavior.','Unchanged prior retention controls reused separately; no general failure-completeness claim.']};(P/'geometry-delta-buffer-controls-20261208.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'passed':True,'cases':len(results)}))
