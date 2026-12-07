"""SDK-free discriminating controls on the actual finite image-layer exercise."""
from pathlib import Path
import array,ast,hashlib,json,math,types
P=Path(__file__).parent
child=P/'image_layer_buffer_native.py'
helper=Path.cwd()/'houdini/tests/integration/geometry_attribute_buffer_native.py'
if not helper.exists(): helper=Path(__file__).with_name('geometry_attribute_buffer_native.py')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tree=ast.parse(child.read_text());base=ast.parse(helper.read_text());ns={'array':array,'hashlib':hashlib,'math':math}
for source,names in [(base,{'payload_bytes','safe_value','measure_case'}),(tree,{'setup_layer','read_float','close_layer'})]:
 nodes=[n for n in source.body if isinstance(n,ast.FunctionDef)and n.name in names];assert len(nodes)==len(names);exec(compile(ast.Module(body=nodes,type_ignores=[]),str(child),'exec'),ns)
setup,read,close,safe=[ns[n]for n in ('setup_layer','read_float','close_layer','safe_value')]
class EnumValue: pass
storage=EnumValue();hou=types.SimpleNamespace(EnumValue=EnumValue,imageLayerStorageType=types.SimpleNamespace(Float32=storage));results=[]
class Fatal(BaseException): pass
class Layer:
 def __init__(self,fail=None,exception=RuntimeError,frozen=True,channels=1,resolution=(1,1),close_result=None,storage_value=storage):self.storage_value=storage_value;self.fail=fail;self.exception=exception;self.frozen=frozen;self.channels=channels;self.resolution=resolution;self.close_result=close_result;self.calls=[]
 def __getattr__(self,name):
  def call(*args):
   self.calls.append((name,args))
   if name==self.fail:raise self.exception('controlled')
   return {'isFrozen':self.frozen,'storageType':self.storage_value,'channelCount':self.channels,'bufferResolution':self.resolution,'close':self.close_result}.get(name)
  return call

def case(name,callback):
 callback();results.append({'name':name,'passed':True})
def check_setup(layer,expected_error=None):
 observed={'setup':[]}
 try:setup(layer,hou,observed,safe)
 except BaseException as error:
  assert expected_error is not None and isinstance(error,expected_error)
  assert observed.get('stage')
 else:assert expected_error is None
 return observed
case('valid setup',lambda:check_setup(Layer()))
for method in ['setPixelScale','setStorageType','setChannelCount','setDataWindow','makeConstant','expandConstant']:
 for exc in [RuntimeError,Fatal]:
  def verify(method=method,exc=exc):
   o=check_setup(Layer(fail=method,exception=exc),exc);assert o['stage']==method and o['setup'][-1]=={'name':method,'stage':'call'}
  case(method+' '+exc.__name__,verify)
for label,kwargs,field in [('false frozen',{'frozen':False},'is_frozen_value'),('nonbool frozen',{'frozen':1},'is_frozen_value'),('bool channels',{'channels':True},'channel_count'),('wrong channels',{'channels':2},'channel_count'),('wrong resolution',{'resolution':(2,1)},'resolution'),('oversized resolution',{'resolution':tuple(range(10000))},'resolution')]:
 def verify(kwargs=kwargs,field=field):
  o=check_setup(Layer(**kwargs),AssertionError);assert field in o
  if field=='resolution':assert len(o[field])<=3
 case(label,verify)
raw=array.array('f',[1.25]).tobytes()
for label,value in [('valid',raw),('short',raw[:2]),('oversized',b'x'*10000),('bytearray',bytearray(raw)),('nonfinite',array.array('f',[float('nan')]).tobytes())]:
 def verify(value=value,label=label):
  o={}
  try:r=read(lambda *args:value,storage,o,'after')
  except AssertionError:assert label!='valid'
  else:assert label=='valid'and r==(1.25,)
  row=o['after_raw_readback'];assert row['type']==type(value).__name__
  if type(value)is bytes:assert row['count']==len(value)and len(row['prefix_hex'])<=24
 case('readback '+label,verify)
for exc in [RuntimeError,Fatal]:
 def verify(exc=exc):
  o={}
  def fail(*args):raise exc('controlled')
  try:read(fail,storage,o,'after')
  except exc:pass
  else:raise AssertionError('missing getter failure')
  assert o=={'after_raw_readback':{'stage':'call'}}
 case('getter '+exc.__name__,verify)
call=next(n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='measure_case')
for arity in ['implicit','explicit']:
 for form in ['bytes','array','memoryview','text']:
  def verify(arity=arity,form=form):
   a=array.array('f',[1.25]);value=raw if form=='bytes'else a if form=='array'else memoryview(a)if form=='memoryview'else raw.decode('utf-8','surrogateescape');observed={};calls=[]
   def setter(*args):calls.append(args)
   def getter(*args):assert args==(storage,1);return raw
   env={**ns,'arity':arity,'value':value,'observed':observed,'setter':setter,'getter':getter,'hou':hou}
   try:
    eval(compile(ast.Expression(body=call),str(child),'eval'),env)
    assert observed['passed']and calls==([(value,)]if arity=='implicit'else [(value,storage,1)])
   finally:
    if type(value)is memoryview:value.release()
  case('actual dispatch '+arity+' '+form,verify)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');block=next(n for n in ast.walk(main)if isinstance(n,ast.For)and isinstance(n.target,ast.Tuple)and any(isinstance(x,ast.Name)and x.id=='layer'for x in n.target.elts)and isinstance(n.iter,ast.Call)and isinstance(n.iter.func,ast.Name)and n.iter.func.id=='reversed')
for exc in [RuntimeError,Fatal]:
 def verify(exc=exc):
  good=Layer();bad=Layer(fail='close',exception=exc);result={'cleanup':{'attempts':[]}};errors=[];env={**ns,'layers':[good,bad],'result':result,'cleanup_errors':errors}
  exec(compile(ast.Module(body=[block],type_ignores=[]),str(child),'exec'),env)
  assert len(result['cleanup']['attempts'])==2 and result['cleanup']['attempts'][1]['completed']and len(errors)==1 and good.calls==[('close',())]
 case('independent close '+exc.__name__,verify)
def badclose():
 e={}
 try:close(Layer(close_result=1),e,safe)
 except AssertionError:pass
 else:raise AssertionError('accepted non-None close')
 assert e['returned_value']==1 and e['stage']=='close'
case('non-None close retained',badclose)
class HostileStorage:
 hooks=0
 def __eq__(self,other):
  self.hooks+=1
  return object()
def hostile_storage():
 v=HostileStorage();o=check_setup(Layer(storage_value=v),AssertionError)
 assert v.hooks==0 and o['storage_type_matches']is False
 json.dumps(o,allow_nan=False)
case('unknown storage refuses before equality',hostile_storage)
case('wrong scalar storage safely serializes',lambda:json.dumps(check_setup(Layer(storage_value=1),AssertionError),allow_nan=False))

def opaque_known_storage_comparison():
 EnumValue.__eq__=lambda self,other:object()
 try:
  o=check_setup(Layer(),AssertionError)
  assert o['storage_type_matches']is False and o['storage_match_type']=='object'
  json.dumps(o,allow_nan=False)
 finally:del EnumValue.__eq__
case('known storage opaque comparison safely refuses',opaque_known_storage_comparison)

# Execute the actual per-case loops, including their actual exception clauses.
loop=next(n for n in ast.walk(main)if isinstance(n,ast.For)and isinstance(n.target,ast.Name)and n.target.id=='arity')
class NativeLayer:
 fail=None;calls=0
 def __init__(self):self.raw=array.array('f',[0.0]).tobytes();self.closed=False
 def freeze(self):return NativeLayer()
 def isFrozen(self):return True
 def storageType(self):return storage
 def channelCount(self):return 1
 def bufferResolution(self):return (1,1)
 def setAllBufferElements(self,*args):
  NativeLayer.calls+=1
  if NativeLayer.calls==1 and NativeLayer.fail:raise NativeLayer.fail('controlled')
  self.raw=ns['payload_bytes'](args[0])
 def allBufferElements(self,*args):return self.raw
 def close(self):self.closed=True
 def setPixelScale(self,*args):pass
 def setStorageType(self,*args):pass
 def setChannelCount(self,*args):pass
 def setDataWindow(self,*args):pass
 def makeConstant(self,*args):pass
 def expandConstant(self,*args):pass
for exc in [None,RuntimeError,Fatal]:
 def verify(exc=exc):
  NativeLayer.fail=exc;NativeLayer.calls=0;objects=[];views=[];result={'observations':[],'cleanup':{'attempts':[]}};errors=[]
  env={**ns,'hou':types.SimpleNamespace(ImageLayer=NativeLayer,EnumValue=EnumValue,imageLayerStorageType=types.SimpleNamespace(Float32=storage)),'layers':objects,'views':views,'result':result,'cleanup_errors':errors}
  try:
   exec(compile(ast.Module(body=[loop],type_ignores=[]),str(child),'exec'),env)
  except Fatal:assert exc is Fatal
  else:assert exc is not Fatal
  try:
   if exc is Fatal:assert len(result['observations'])==1 and not result['observations'][0]['passed']and len(objects)==2
   else:assert len(result['observations'])==8 and sum(x['passed']for x in result['observations'])==(8 if exc is None else 7)
   exec(compile(ast.Module(body=[block],type_ignores=[]),str(child),'exec'),env)
   assert all(x.closed for x in objects)and not errors
   json.dumps(result,allow_nan=False)
  finally:
   for v in views:v.release()
 case('actual case boundary '+('success'if exc is None else exc.__name__),verify)
r={'passed':True,'cases':len(results),'results':results,'child_sha256':sha(child),'helper_sha256':sha(helper),'SDK_imported':False,'native_runs':0,'limits':['SDK-free controls do not establish native receiver feasibility or installed annotation behavior.','Unchanged previous retention controls are reused; no general failure-completeness claim.']}
(P/'image-layer-buffer-controls-20261208.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'passed':True,'cases':len(results)}))
