"""SDK-free controls for value snapshots, cache judgments and independent cleanup."""
from pathlib import Path
import hashlib,importlib.util,json,sys,types
P=Path(__file__).parent;s=importlib.util.spec_from_file_location('address_observer',P/'transport_address_result_native.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);passed=[]
def value_case(name,value,kind,want):
    row={};returned,actual=m.measure(row,lambda:value,kind);assert returned and actual is value and row['passed']is want and row['measurement_completed']and row['result_snapshot']['type']==type(value).__name__;passed.append(name)
for name,value,kind,want in [('emptyUnix','', 'unix',True),('wrongUnixBytes',b'','unix',False),('wrongUnixNone',None,'unix',False),('wrongUnixText','named','unix',False),('ipv4',('0.0.0.0',0),'ipv4',True),('wrongPortBool',('0.0.0.0',False),'ipv4',False),('wrongHost',('127.0.0.1',0),'ipv4',False),('wrongTupleLength',('0.0.0.0',0,0),'ipv4',False)]:value_case(name,value,kind,want)
class Text(str):pass
value_case('subclassExcluded',Text(''),'unix',False)
for error in [ValueError,KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError]:
    row={}
    def fail():raise error('synthetic')
    try:returned,value=m.measure(row,fail,'unix')
    except BaseException as caught:assert type(caught)is error and error in m.FATAL
    else:assert error is ValueError and not returned and not row['passed']
    assert row['measurement_completed']and row['exception_type']==error.__name__;passed.append('exception'+error.__name__)

class Raw:
    def __init__(self,fd,address,close_error=None):self.fd=fd;self.address=address;self.closed=False;self.blocking=True;self.close_error=close_error
    def fileno(self):return -1 if self.closed else self.fd
    def getblocking(self):return self.blocking
    def gettimeout(self):return None
    def close(self):
        self.closed=True
        if self.close_error is not None:raise self.close_error('synthetic close')
class OS:
    @staticmethod
    def get_inheritable(fd):return False
class Wrapper:
    def __init__(self,raw):self.raw=raw;self._peername=self._sockname=None
    def fileno(self):return self.raw.fileno()
    def getpeername(self):self._peername=self.raw.address;return self._peername
    def getsockname(self):self._sockname=self.raw.address;return self._sockname

def lifecycle(name,cls=Wrapper,want=True,pair_fail=False,udp_fail=False,partial=False,close_error=None,expected_error=None):
    raws=[Raw(10,''),Raw(11,''),Raw(12,('0.0.0.0',0))];raws[2].close_error=close_error;result={'observations':[]}
    def pair():
        if pair_fail:raise ValueError('pair allocation')
        return tuple(raws[:1]if partial else raws[:2])
    def udp():
        if udp_fail:raise ValueError('udp allocation')
        return raws[2]
    try:ok=m.exercise(cls,result,pair,udp,OS,Raw)
    except BaseException as error:assert expected_error is not None and type(error)is expected_error,(name,type(error));ok=False
    else:assert expected_error is None,name
    assert ok is want,name
    count=0 if pair_fail else 1 if partial else 2 if udp_fail else 3
    assert [r.closed for r in raws]==[i<count for i in range(3)],name
    assert len(result['cleanup']['attempts'])==count and all(x['attempted']for x in result['cleanup']['attempts']),name
    if close_error is not None:assert result['cleanup']['attempts'][0]['error_type']==close_error.__name__ and len(result['cleanup']['attempts'])==3
    if expected_error in m.FATAL:assert result.get('primary_error',{}).get('type')==expected_error.__name__ or close_error is expected_error
    passed.append(name);return result

r=lifecycle('allSix');assert len(r['observations'])==6 and all(x['same_retained_cached_object']for x in r['observations']if x['phase']=='cached')
lifecycle('pairAllocationFailure',want=False,pair_fail=True,expected_error=ValueError)
lifecycle('partialPairReturned',want=False,partial=True,expected_error=AssertionError)
lifecycle('udpAllocationFailure',want=False,udp_fail=True,expected_error=ValueError)
def bad_constructor(self,raw):raise ValueError('wrapper constructor')
BadConstructor=type('BadConstructor',(Wrapper,),{'__init__':bad_constructor,'getpeername':Wrapper.getpeername,'getsockname':Wrapper.getsockname})
lifecycle('wrapperConstructorFailure',BadConstructor,False,expected_error=ValueError)
def wrong_cache(self):return self.raw.address
WrongCache=type('WrongCache',(Wrapper,),{'getpeername':wrong_cache,'getsockname':Wrapper.getsockname})
lifecycle('wrongCacheRejected',WrongCache,False)
def wrong_state(self):self.raw.blocking=False;return Wrapper.getpeername(self)
WrongState=type('WrongState',(Wrapper,),{'getpeername':wrong_state,'getsockname':Wrapper.getsockname})
lifecycle('changedDescriptorStateRejected',WrongState,False)
def different_equal(self):self._sockname=tuple(list(self.raw.address))if type(self.raw.address)is tuple else self.raw.address;return self._sockname
DifferentCache=type('DifferentCache',(Wrapper,),{'getpeername':Wrapper.getpeername,'getsockname':different_equal})
lifecycle('equalButDifferentCacheRejected',DifferentCache,False)
def fatal(self):raise TimeoutError('target')
Fatal=type('Fatal',(Wrapper,),{'getpeername':fatal,'getsockname':Wrapper.getsockname})
lifecycle('fatalTargetCleanupAll',Fatal,False,expected_error=TimeoutError)
lifecycle('ordinaryCleanupFailureAll',want=False,close_error=ValueError,expected_error=ValueError)
lifecycle('fatalCleanupFailureAll',want=False,close_error=TimeoutError,expected_error=TimeoutError)
r=lifecycle('primaryAndCleanupFailureRetained',Fatal,False,close_error=ValueError,expected_error=TimeoutError);assert r['primary_error']['type']=='TimeoutError'
r=lifecycle('constructorAndFatalCleanupRetained',BadConstructor,False,close_error=TimeoutError,expected_error=ValueError);assert r['primary_error']['type']=='ValueError'

pin=Path(sys.argv[1])if len(sys.argv)>1 else P/'hou_retained_cleanup_native.py';assert hashlib.sha256(pin.read_bytes()).hexdigest()=='13821f871d2d3550d3bcf09b82605c45323e0e7d5c43d3268061a49d013df024'
spec=importlib.util.spec_from_file_location('code_helper',pin);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
source='class socket:\n    def __init__(self, family=-1, type=-1, proto=-1, fileno=None):\n        pass\n    def detach(self):\n        return super().detach()\n';compiled=compile(source,'synthetic-socket','exec')
def socket_guard(name,mutate=None):
    module=types.ModuleType('socket');exec(compiled,vars(module))
    if mutate:mutate(module.socket)
    return m.prove_socket_method(module,name,compiled,helper)
assert socket_guard('__init__')['defaults_and_closure_verified']and socket_guard('detach')['defaults_and_closure_verified'];passed.append('socketClassClosureExact')
for name,mutate in [('wrongDefault',lambda c:setattr(c.__init__,'__defaults__',(0,0,0,None))),('wrongClosure',lambda c:setattr(c,'detach',lambda self:None)),('wrongClosureCell',lambda c:setattr(c.detach.__closure__[0],'cell_contents',object))]:
    try:socket_guard('__init__'if name=='wrongDefault'else 'detach',mutate)
    except AssertionError:passed.append(name)
    else:raise AssertionError('Bad socket binding admitted: '+name)
report={'passed':True,'count':len(passed),'controls':passed,'native_runs':0,'SDK_imports':0,'socket_allocations':0,'observer_sha256':hashlib.sha256((P/'transport_address_result_native.py').read_bytes()).hexdigest(),'limits':'Synthetic value/lifetime/code-closure controls; no socket allocated or SDK method called.'};(P/'transport-address-result-controls-20261208.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
