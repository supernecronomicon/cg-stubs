"""SDK-free tests of exact readback, forwarding and independent cleanup."""
import ast, hashlib, json, tempfile
from pathlib import Path
P=Path(__file__).parent
child=P/'image_save_flip_native.py'
tree=ast.parse(child.read_text()); names={'digest','cleanup_files','observe_resolution','observe_depth','observe_pixels','measure_case'}
ns={'hashlib':hashlib,'Path':Path,'EXPECTED':bytes((0,0,0,255,255,255,255,255)),'DEFAULT_READBACK':bytes.fromhex('ffffffff000000ff')}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),str(child),'exec'),ns)
checks=[]
def check(name,condition):
 assert condition,name
 checks.append(name)
def refusal(name,resolution,raw,flipped=False):
 observed={}
 try:ns['observe_pixels'](resolution,raw,flipped,observed)
 except AssertionError:pass
 else:raise AssertionError(name)
 check(name,observed['complete'] is False and 'data_type' in observed)
rgb_swapped=b''.join(bytes((row[2],row[1],row[0],row[3])) for row in (ns['EXPECTED'][:4],ns['EXPECTED'][4:]))
check('black-white-distinguishes-channel-swap',rgb_swapped==ns['EXPECTED'] and rgb_swapped!=ns['EXPECTED'][4:]+ns['EXPECTED'][:4])
for flip in (False,True):
 raw=ns['DEFAULT_READBACK'][4:]+ns['DEFAULT_READBACK'][:4] if flip else ns['DEFAULT_READBACK'];o={}
 ns['observe_pixels']((1,2),raw,flip,o);check('exact-'+str(flip),o['complete'] and o['bounded_hex']==raw.hex())
for name,res in [('list',[1,2]),('bool',(True,2)),('wrongdims',(2,1)),('opaque',(object(),2)),('oversize',(999999,2)),('arity',(1,2,3))]:refusal(name,res,ns['EXPECTED'])
for name,raw in [('str','data'),('bytearray',bytearray(ns['EXPECTED'])),('short',b'1234'),('long',bytes(65)),('wrongrows',bytes(8))]:refusal(name,(1,2),raw)
class Depth:
 def __init__(self,equal=True,name='Int8',error=None):self.equal=equal;self.value=name;self.error=error
 def __eq__(self,other):return self.equal
 def name(self):
  if self.error:raise self.error('test')
  return self.value
for label,depth in [('int-equality',Depth(equal=1)),('opaque-equality',Depth(equal=object())),('opaque-name',Depth(name=object())),('long-name',Depth(name='X'*100))]:
 o={'complete':False}
 try:ns['observe_depth'](depth,object(),Depth,o)
 except AssertionError:pass
 else:raise AssertionError(label)
 check(label,o['complete'] is False and bool(json.dumps(o,allow_nan=False)))
for error in (RuntimeError,KeyboardInterrupt):
 o={'complete':False}
 try:ns['observe_depth'](Depth(error=error),object(),Depth,o)
 except error:pass
 else:raise AssertionError('name should fail')
 check('enum-name-'+error.__name__,o['enum_value'] is True and o['extension_value_equal'] is True and o['complete'] is False and bool(json.dumps(o,allow_nan=False)))
o={'complete':False};ns['observe_depth'](Depth(),object(),Depth,o);check('enum-complete',o['complete'] is True)
with tempfile.TemporaryDirectory(prefix='image-flip-controls-') as tmp:
 root=Path(tmp)
 for kind,payload in [('floats',(0.,0.,0.,1.,1.,1.,1.,1.)),('bytes',ns['EXPECTED'])]:
  for mode in ('default','false','true'):
   calls=[];path=root/(kind+mode);o={}
   def writer(*args):calls.append(args);path.write_bytes(b'owned-image');return None
   raw=ns['DEFAULT_READBACK'][4:]+ns['DEFAULT_READBACK'][:4] if mode=='true' else ns['DEFAULT_READBACK']
   ns['measure_case'](writer,lambda p:(1,2),lambda p:raw,payload,path,mode,o)
   check(kind+mode,o['complete'] and o['target_attempted'] and len(calls)==1 and len(calls[0])==(4 if mode=='default' else 5) and (mode=='default' or calls[0][-1] is (mode=='true')))
   path.unlink()
 for name,returned,raw in [('non-none',7,ns['DEFAULT_READBACK']),('readback-failure',None,bytes(8))]:
  path=root/name;o={}
  def writer(*args):path.write_bytes(b'owned-image');return returned
  try:ns['measure_case'](writer,lambda p:(1,2),lambda p:raw,ns['EXPECTED'],path,'default',o)
  except AssertionError:pass
  else:raise AssertionError(name)
  check(name,o['target_attempted'] and not o['complete'] and path.exists());path.unlink()
 for error in (RuntimeError,KeyboardInterrupt):
  path=root/('loader-'+error.__name__);o={}
  def writer(*args):path.write_bytes(b'owned-image')
  def loader(p):raise error('test')
  try:ns['measure_case'](writer,lambda p:(1,2),loader,ns['EXPECTED'],path,'default',o)
  except error:pass
  else:raise AssertionError('loader should fail')
  check('loader-'+error.__name__,o['target_attempted'] and not o['complete'] and o['readback']['resolution']==[1,2] and o['readback']['complete'] is False and path.exists() and bool(json.dumps(o,allow_nan=False)))
  attempts=[];errors=ns['cleanup_files']([path],root,False,attempts)
  check('loader-cleanup-'+error.__name__,not errors and len(attempts)==1 and attempts[0]['complete'] and not path.exists())
 class Fake:
  def __init__(self,name,error=None):self.name=name;self.present=True;self.error=error
  def __str__(self):return self.name
  def exists(self):return self.present
  def unlink(self):
   if self.error:raise self.error('test')
   self.present=False
  def rmdir(self):self.unlink()
 for error in (RuntimeError,KeyboardInterrupt):
  good=Fake('good');bad=Fake('bad',error);directory=Fake('directory');attempts=[]
  errors=ns['cleanup_files']([good,bad],directory,True,attempts)
  check('cleanup-'+error.__name__,len(attempts)==3 and len(errors)==1 and not good.present and not directory.present and attempts[0]['error_type']==error.__name__)
report={'passed':True,'completed':len(checks),'checks':checks,'child_sha256':hashlib.sha256(child.read_bytes()).hexdigest(),'controls_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'sdk_imported':False,'native_runs':0}
print(json.dumps(report))
