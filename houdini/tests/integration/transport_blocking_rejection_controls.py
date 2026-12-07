"""SDK-free failure controls for the bounded branch observer and ownership."""
from pathlib import Path
import hashlib,importlib.util,json,types
P=Path(__file__).parent
s=importlib.util.spec_from_file_location('transport_branch_observer',P/'transport_blocking_rejection_native.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
passed=[]
def check(name,fn):fn();passed.append(name)
def observation(call,error=False):
 r={};m.measure(r,call,error);return r
def expect(name,call,error,want):
 r=observation(call,error);assert r['passed']is want and r['measurement_completed']and r['attempted'];passed.append(name)
expect('normalNone',lambda:None,False,True)
expect('normalFalseNotNone',lambda:False,False,False)
expect('normalWrongValue',lambda:7,False,False)
expect('unexpectedNormalReturn',lambda:None,True,False)
def raised(exc):
 def f():raise exc
 return f
expect('exactValueError',raised(ValueError('expected')),True,True)
expect('wrongException',raised(TypeError('wrong')),True,False)
class Derived(ValueError):pass
expect('subclassExcluded',raised(Derived('wrong')),True,False)
expect('unexpectedValueError',raised(ValueError('unexpected')),False,False)
for t in [KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError]:
 r={}
 try:m.measure(r,raised(t()),True)
 except t:assert r['measurement_completed']and r['attempted']and not r['passed'];passed.append('fatal'+t.__name__)
 else:raise AssertionError('Fatal swallowed')
class Raw:
 def __init__(self,close_error=None):self.fd=17;self.closed=False;self.close_error=close_error
 def fileno(self):return self.fd
 def getblocking(self):return True
 def gettimeout(self):return None
 def close(self):
  self.closed=True
  if self.close_error:raise self.close_error
  self.fd=-1
class SockModule:
 AF_INET=2;SOCK_DGRAM=2
 def __init__(self,raw,error=None):self.raw=raw;self.error=error
 def socket(self,*args):
  if self.error:raise self.error
  return self.raw
class OS:
 @staticmethod
 def get_inheritable(fd):return False
class Wrapper:
 def __init__(self,raw):self.raw=raw
 def fileno(self):return self.raw.fileno()
 def setblocking(self,flag):
  if flag:raise ValueError('blocking')
 def settimeout(self,value):
  if value!=0:raise ValueError('timeout')
cases=[{'method':method,'name':name,'value':value,'error':error,'keyword':keyword,'parameter':parameter}for method,name,value,error,keyword,parameter in [('setblocking','false',False,False,False,'flag'),('setblocking','true',True,True,True,'flag'),('settimeout','intzero',0,False,False,'value'),('settimeout','floatzero',0.0,False,True,'value'),('settimeout','none',None,True,True,'value'),('settimeout','positive',1.0,True,False,'value')]]
def owned_case(name,cls=Wrapper,allocation=None,close=None,fatal=None):
 raw=Raw(close);r={'observations':[]}
 try:got=m.exercise(cls,r,cases,SockModule(raw,allocation),OS)
 except BaseException as e:
  assert fatal is not None and type(e)is fatal
  if allocation is None:assert raw.closed
 else:assert fatal is None and got
 passed.append(name)
owned_case('allSixCases')
owned_case('allocationFailure',allocation=ValueError(),fatal=ValueError)
class BadWrapper(Wrapper):
 def __init__(self,raw):raise ValueError('constructor')
owned_case('wrapperConstructorFailure',cls=BadWrapper,fatal=ValueError)
owned_case('closeOrdinaryFailure',close=ValueError(),fatal=ValueError)
owned_case('closeFatalFailure',close=TimeoutError(),fatal=TimeoutError)
class FatalWrapper(Wrapper):
 def setblocking(self,flag):raise TimeoutError('target')
owned_case('targetFatal',cls=FatalWrapper,fatal=TimeoutError)
for cls,primary in [(BadWrapper,'ValueError'),(FatalWrapper,'TimeoutError')]:
 raw=Raw(ValueError('cleanup'));r={'observations':[]}
 try:m.exercise(cls,r,cases,SockModule(raw),OS)
 except ValueError:
  assert r['primary_error']['type']==primary and r['cleanup']['error_type']=='ValueError'and raw.closed
 else:raise AssertionError('Dual failure swallowed')
 passed.append('dualPrimaryCleanup'+primary)

# Pinned source-code helper on SDK-free synthetic code. Never imports SDK.
pin=P/'hou_retained_cleanup_native.py';assert hashlib.sha256(pin.read_bytes()).hexdigest()=='13821f871d2d3550d3bcf09b82605c45323e0e7d5c43d3268061a49d013df024'
s=importlib.util.spec_from_file_location('control_code_helper',pin);h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
source='class Sample:\n    def target(self, flag):\n        if flag:\n            raise ValueError("expected")\n';compiled=compile(source,'control-source','exec')
def binding(mutate=None):
 module=types.ModuleType('synthetic');exec(compiled,vars(module));cls=module.Sample
 if mutate:mutate(cls,module)
 return m.prove_method(cls,'target',module,compiled,h)
assert binding()['source_code_matches'];passed.append('bindingExact')
for name,change in [('defaults',lambda c,mod:setattr(c.target,'__defaults__',(False,))),('kwdefaults',lambda c,mod:setattr(c.target,'__kwdefaults__',{'flag':False})),('wrongCode',lambda c,mod:setattr(c,'target',lambda self,flag:None))]:
 try:binding(change)
 except AssertionError:passed.append('bindingReject'+name)
 else:raise AssertionError('Changed binding admitted')
out={'passed':True,'count':len(passed),'controls':passed,'native_runs':0,'SDK_imports':0,'observer_sha256':hashlib.sha256((P/'transport_blocking_rejection_native.py').read_bytes()).hexdigest(),'limits':'Synthetic observer/binding/lifetime controls only; no real socket allocated and no native SDK credit.'};(P/'transport-blocking-rejection-controls-20261208.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
