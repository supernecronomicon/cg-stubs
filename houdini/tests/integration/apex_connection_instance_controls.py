"""SDK-free checks for partial Apex fixture ownership and cleanup."""
from pathlib import Path
import importlib.util,json
p=Path(__file__).with_name('apex_connection_instance_native.py')
spec=importlib.util.spec_from_file_location('apex_lifecycle_subject',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
passed=[]
class Node:
    def __init__(self,i,live,events,error=None,iderror=None):self.i=i;self.live=live;self.events=events;self.error=error;self.iderror=iderror;live[i]=self
    def sessionId(self):
        if self.iderror:raise self.iderror
        return self.i
    def destroy(self):
        self.events.append(self.i)
        if self.error:raise self.error
        self.live.pop(self.i,None)
class Parent:
    def children(self):return ('existing',)
class Context:
    @staticmethod
    def names():return ('existing',)
class PDG:GraphContext=Context

def run(count,errors=None,stale=False):
    live={};events=[];owned=[]
    unowned=Node(99,live,events)
    for i in range(count):m.remember(owned,Node(i,live,events,(errors or{}).get(i)),['root','source','sink'][i])
    def lookup(i):return object()if stale else live.get(i)
    result,fatal=m.cleanup_owned(owned,lookup,Parent(),('existing',),('existing',),PDG)
    assert events==list(reversed(range(count)))and live[99]is unowned and 99 not in events
    assert result['immediate_obj_children_preserved']and result['named_PDG_contexts_preserved']
    return result,fatal
for count in range(4):
 r,f=run(count);assert r['passed']==bool(count)and f is None and all(x['absent']for x in r['known_ids']);passed.append('partial_'+str(count))
for i in range(3):
 r,f=run(3,{i:ValueError('ordinary')});assert not r['passed']and f is None and len(r['attempts'])==3 and sum('error_type'in x for x in r['attempts'])==1;passed.append('ordinary_destroy_'+str(i))
r,f=run(3,stale=True);assert not r['passed']and all(not x['absent']for x in r['known_ids']);passed.append('known_id_still_live')
for kind in m.FATAL:
 for i in range(3):
  error=kind();r,f=run(3,{i:error});assert not r['passed']and f is error and r['fatal']['type']==kind.__name__ and len(r['attempts'])==3;passed.append(kind.__name__+'_'+str(i))
live={};events=[];owned=[];error=ValueError('id_failed');node=Node(1,live,events,iderror=error)
try:m.remember(owned,node,'root')
except ValueError as actual:assert actual is error
else:raise AssertionError('id failure swallowed')
assert owned==[{'handle':node,'role':'root','session_id':None}]
r,f=m.cleanup_owned(owned,live.get,Parent(),('existing',),('existing',),PDG);assert events==[1]and not r['passed']and r['known_ids'][0]['identity_unavailable'];passed.append('handle_retained_before_id_failure')
observer_path=Path(__file__).with_name('connection_result_precision_native.py')
observer_spec=importlib.util.spec_from_file_location('apex_existing_observer',observer_path);observer=importlib.util.module_from_spec(observer_spec);observer_spec.loader.exec_module(observer)
keys=['source_output_index','sink_input_index','source_output_names','sink_input_names']
def ports(values=None,fail=None):
    calls=[];expected=[0,0,('value',),('parm',)]
    if values is not None:expected=values
    class Ports:
        def query(self,i):
            calls.append(i)
            if fail and i==fail[0]:raise fail[1]
            return expected[i]
        def outputIndex(self,name):assert name=='value';return self.query(0)
        def inputIndex(self,name):assert name=='parm';return self.query(1)
        def outputNames(self):return self.query(2)
        def inputNames(self):return self.query(3)
    return Ports(),calls
p,calls=ports();row={};m.capture_ports(p,p,observer.snapshot,row);assert calls==[0,1,2,3]and list(row)==keys;passed.append('all_port_queries_retained')
for kind in (ValueError,)+m.FATAL:
    for position in range(4):
        error=kind();p,calls=ports(fail=(position,error));row={}
        try:m.capture_ports(p,p,observer.snapshot,row)
        except BaseException as actual:assert actual is error
        else:raise AssertionError('query error swallowed')
        assert calls==list(range(position+1))and list(row)==keys[:position]
        assert row=={keys[i]:observer.snapshot([0,0,('value',),('parm',)][i])for i in range(position)}
        passed.append('query_'+kind.__name__+'_'+str(position))
for position,value in enumerate([False,1,('wrong',),['parm']]):
    values=[0,0,('value',),('parm',)];values[position]=value;p,calls=ports(values);row={}
    try:m.capture_ports(p,p,observer.snapshot,row)
    except AssertionError:pass
    else:raise AssertionError('wrong setup accepted')
    assert calls==list(range(position+1))and list(row)==keys[:position+1]and row[keys[position]]==observer.snapshot(value)
    passed.append('wrong_port_'+str(position))
import types
# Reuse the existing code snapshot helper; it contains no SDK import at load.
local_helper=Path(__file__).with_name('hou_retained_cleanup_native.py')
code_spec=importlib.util.spec_from_file_location('apex_existing_code_helper',local_helper);code_helper=importlib.util.module_from_spec(code_spec);code_spec.loader.exec_module(code_helper)
source="class Node:\n    def probe(self, optional=False):\n        return optional\nclass ApexNode(Node):\n    pass\n"
compiled=compile(source,'apex_guard_fixture.py','exec')
def fixture():
    module=types.ModuleType('apex_guard_fixture');exec(compiled,vars(module));return module
module=fixture();assert m.prove_hou_binding(module.ApexNode,'probe','Node',module,compiled,[False],code_helper)['source_code_matches'];passed.append('binding_good')
for mutation in ['defining_class','live_binding','code','globals','positional_default','keyword_default']:
    module=fixture();fn=module.Node.probe
    if mutation=='defining_class':module.ApexNode.probe=fn
    elif mutation=='live_binding':module.Node.probe=staticmethod(fn)
    elif mutation=='code':fn.__code__=(lambda self,optional=False:not optional).__code__
    elif mutation=='globals':module.Node.probe=types.FunctionType(fn.__code__,{},fn.__name__,fn.__defaults__)
    elif mutation=='positional_default':fn.__defaults__=(0,)
    elif mutation=='keyword_default':fn.__kwdefaults__={}
    try:m.prove_hou_binding(module.ApexNode,'probe','Node',module,compiled,[False],code_helper)
    except AssertionError:pass
    else:raise AssertionError('binding mutation accepted: '+mutation)
    passed.append('binding_reject_'+mutation)
# No-default wrappers are a separate accepted shape.
source0="class Node:\n    def probe(self):\n        return 0\nclass ApexNode(Node):\n    pass\n";compiled0=compile(source0,'apex_guard_fixture0.py','exec');module=types.ModuleType('apex_guard_fixture0');exec(compiled0,vars(module));assert m.prove_hou_binding(module.ApexNode,'probe','Node',module,compiled0,[],code_helper)['source_code_matches'];passed.append('binding_no_defaults')
print(json.dumps({'passed':True,'controls':len(passed),'cases':passed,'runtime_imports':0,'native_credit':0},indent=2))
