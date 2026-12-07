"""Check actual finite detached-attribute dispatch and cleanup without SDK."""
from pathlib import Path
import array
import ast
import builtins
import hashlib
import json
import math
import struct
import sys
import types

P=Path(__file__).parent
R=Path.cwd()
child=P/'detached_attrib_buffer_native.py'
tree=ast.parse(child.read_text())
shared=R/'houdini/tests/integration/geometry_attribute_buffer_native.py'
if not shared.exists(): shared=Path(__file__).with_name('geometry_attribute_buffer_native.py')
ns=dict(array=array,hashlib=hashlib,math=math,struct=struct,memoryview=memoryview)
functions=[x for x in ast.parse(shared.read_text()).body if isinstance(x,ast.FunctionDef)
           and x.name in ('payload_bytes','safe_value','measure_case','clear_geometry')]
assert len(functions)==4
exec(compile(ast.Module(body=functions,type_ignores=[]),str(shared),'exec'),ns)
functions=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef))
           and x.name in ('PrerequisiteUnavailable','raw_float','numeric_fixture','close_owned')]
assert len(functions)==4
exec(compile(ast.Module(body=functions,type_ignores=[]),str(child),'exec'),ns)
results=[]
def record(name, passed):
    assert passed,name
    results.append({'name':name,'passed':True})
class Opaque:
    def __repr__(self): raise AssertionError('Opaque repr')
    def __eq__(self, other): raise AssertionError('Opaque equality')
    def __iter__(self): raise AssertionError('Opaque iteration')
class RawGetter:
    def __init__(self,value): self.value=value
    def rawDetachedAttrib(self): return self.value
for name,value,passed in [('float',struct.pack('=f',2.5),True),('empty',b'',False),
    ('large',b'x'*10000,False),('list',[2.5],False),('opaque',Opaque(),False),
    ('nonfinite',struct.pack('=f',float('nan')),False)]:
    row={}
    try: answer=ns['raw_float'](RawGetter(value),row,'raw',ns['safe_value']);actual=True
    except BaseException as error: actual=False;row['error_type']=type(error).__name__
    record('actual_raw_'+name,actual is passed and row['raw']['type']==type(value).__name__)
    if type(value)is bytes:record('raw_'+name+'_bounded_prefix',len(row['raw']['prefix_hex'])<=32 and row['raw']['count']==len(value))
    json.dumps(row,allow_nan=False)

main=next(x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name=='main')
register=next(x for x in main.body if isinstance(x,ast.FunctionDef)and x.name=='register')
block=next(x for x in main.body if isinstance(x,ast.Try))
start=next(i for i,x in enumerate(block.body)if isinstance(x,ast.Assert)
           and ast.unparse(x.test).startswith('builtins.memoryview'))
fixture_code=compile(ast.Module(body=block.body[start:],type_ignores=[]),str(child),'exec')
cleanup_code=compile(ast.Module(body=block.finalbody,type_ignores=[]),str(child),'exec')

class EnumValue:
    def __init__(self,mode): self.mode=mode
    def name(self): return 7 if self.mode=='bad_storage_name' else 'Float32'
    def __eq__(self,other): return True
class ImageLayer:
    def close(self): return None
class NanoVDB(ImageLayer): pass
class Geometry: pass

class DetachedAttrib:
    handles=[]
    setters=0
    mode='normal'
    def __init__(self,frozen=False):
        self.frozen=frozen;self.raw=struct.pack('=f',0.0);self.close_calls=0
        self.index=len(self.handles);self.handles.append(self)
    def freeze(self):
        if self.mode=='missing_clone': return None
        return DetachedAttrib(True)
    def length(self): return 1
    def tupleSize(self): return 1
    def channelCount(self): return 1
    def onCPU(self): return True
    def onGPU(self): return False
    def isFrozen(self): return self.frozen
    def numericDataType(self):
        return Opaque() if self.mode=='opaque_storage' else EnumValue(self.mode)
    def rawDetachedAttrib(self):
        if self.mode=='bad_initial_raw' and not self.frozen: return b''
        return self.raw
    def setFromRawDetachedAttrib(self,value):
        type(self).setters+=1
        if self.setters==1 and self.mode=='ordinary_first': raise ValueError('ordinary fixture')
        if self.setters==1 and self.mode=='fatal_first': raise KeyboardInterrupt('fatal fixture')
        self.raw=ns['payload_bytes'](value)
    def close(self):
        self.close_calls+=1
        if self.mode=='fatal_cleanup' and self.index in (0,2): raise KeyboardInterrupt('fatal close fixture')
        self.raw=b''
class CopVerb:
    def __init__(self,mode): self.mode=mode;self.values={};self.executions=0
    def minNumInputs(self): return 1
    def setParms(self,values): self.values=dict(values)
    def parms(self): return self.values
    def execute(self,inputs):
        self.executions+=1
        assert inputs=={}
        if self.mode=='execute_rejected': raise ValueError('documented optional input rejected')
        first=DetachedAttrib()
        second=DetachedAttrib()if self.mode=='distinct_alias_handles' else first
        return {'attrib':first,'0':second}
class OpNodeTypeCategory:
    def __init__(self,verb):self.verb=verb
    def nodeVerb(self,name):assert name=='attribute';return self.verb
class FakeRoot:
    def __truediv__(self,name):return self
    def write_text(self,text):self.text=text

def exercise(mode):
    DetachedAttrib.handles=[];DetachedAttrib.setters=0;DetachedAttrib.mode=mode
    verb=CopVerb(mode);category=OpNodeTypeCategory(verb)
    hou=types.SimpleNamespace(OpNodeTypeCategory=OpNodeTypeCategory,CopVerb=CopVerb,
        DetachedAttrib=DetachedAttrib,EnumValue=EnumValue,ImageLayer=ImageLayer,
        NanoVDB=NanoVDB,Geometry=Geometry,numericData=types.SimpleNamespace(Float32=object()),
        copNodeTypeCategory=lambda:category,node=lambda path:types.SimpleNamespace(children=lambda:()))
    result={'complete':False,'observations':[],'owned_handles':[],'unowned_none_results':[],
        'cleanup':{'attempts':[],'completed':False},'fixture_execution_attempts':0,
        'target_calls_attempted':0}
    local={**ns,'hou':hou,'result':result,'owned':[],'owned_ids':set(),'views':[],
        'cleanup_errors':[],'builtins':builtins,'sys':sys,'before_scene':(),'before_contexts':(),
        'pdg':types.SimpleNamespace(GraphContext=types.SimpleNamespace(names=lambda:())),
        'signal':types.SimpleNamespace(alarm=lambda n:None),'root':FakeRoot(),'json':json}
    exec(compile(ast.Module(body=[register],type_ignores=[]),str(child),'exec'),local)
    try:exec(fixture_code,local)
    except BaseException as error:result['control_error_type']=type(error).__name__
    exec(cleanup_code,local)
    json.loads(local['root'].text)
    return result,verb,DetachedAttrib.handles[:]

normal,verb,handles=exercise('normal')
record('normal_four_forms_and_original_preserved',normal['complete']and len(normal['observations'])==4 and all(x['passed']and x['original_preserved']for x in normal['observations']))
record('one_empty_input_discriminator_min1_retained',verb.executions==1 and normal['setup']['minimum_inputs']==1 and normal['fixture_execution_attempts']==1)
record('alias_identity_dedup_and_close_once',len(handles)==5 and all(x.close_calls==1 for x in handles)and normal['owned_handle_count']==5 and len(normal['cleanup']['attempts'])==6)
record('actual_cpu_gpu_observations',normal['setup']['source']['onCPU']is True and normal['setup']['source']['onGPU']is False)
ordinary,verb,handles=exercise('ordinary_first')
record('ordinary_target_failure_continues_fresh_cases',not ordinary['complete']and len(ordinary['observations'])==4 and sum(x['passed']for x in ordinary['observations'])==3 and ordinary['target_calls_attempted']==4 and all(x.close_calls==1 for x in handles))
fatal,verb,handles=exercise('fatal_first')
record('fatal_target_stops_and_closes',not fatal['complete']and fatal['control_error_type']=='KeyboardInterrupt'and len(fatal['observations'])==1 and fatal['target_calls_attempted']==1 and all(x.close_calls==1 for x in handles))
rejected,verb,handles=exercise('execute_rejected')
record('rejected_optional_input_zero_setters_no_retry',not rejected['complete']and rejected['control_error_type']=='PrerequisiteUnavailable'and rejected['setup']['execute_error_type']=='ValueError'and rejected['target_calls_attempted']==0 and rejected['observations']==[] and verb.executions==1 and handles==[])
missing,verb,handles=exercise('missing_clone')
record('missing_clone_zero_setters_none_not_owned',not missing['complete']and missing['control_error_type']=='PrerequisiteUnavailable'and missing['target_calls_attempted']==0 and missing['unowned_none_results']==['frozen_bytes']and len(handles)==1 and handles[0].close_calls==1)
wrong,verb,handles=exercise('bad_initial_raw')
record('wrong_initial_raw_retained_before_target',not wrong['complete']and wrong['target_calls_attempted']==0 and wrong['setup']['source']['initial_raw']['count']==0 and all(x.close_calls==1 for x in handles))
opaque,verb,handles=exercise('opaque_storage')
record('opaque_storage_retained_no_equality',not opaque['complete']and opaque['target_calls_attempted']==0 and opaque['setup']['source']['numeric_storage_type']=='Opaque'and 'numeric_storage_matches'not in opaque['setup']['source'])
wrong_name,verb,handles=exercise('bad_storage_name')
record('wrong_storage_name_retained_before_assertion',not wrong_name['complete']and wrong_name['target_calls_attempted']==0 and wrong_name['setup']['source']['numeric_storage_name_value']==7)
aliases,verb,handles=exercise('distinct_alias_handles')
record('distinct_alias_wrappers_all_owned_and_closed',aliases['complete']and len(handles)==6 and all(x.close_calls==1 for x in handles)and len(aliases['cleanup']['attempts'])==7)
cleanup,verb,handles=exercise('fatal_cleanup')
record('two_fatal_close_failures_do_not_skip_remaining_cleanup',not cleanup['complete']and len(cleanup['cleanup']['attempts'])==6 and len(cleanup['cleanup_error_types'])==2 and all(x.close_calls==1 for x in handles))
report={'passed':True,'SDK_imported':False,'child_sha256':hashlib.sha256(child.read_bytes()).hexdigest(),
        'shared_helper_sha256':hashlib.sha256(shared.read_bytes()).hexdigest(),
        'controls':results,'completed':str(len(results))+'/'+str(len(results)),
        'native_usage_credit':0,'limits':['Fake SDK-free fixtures exercise actual local Python functions, dispatch, custody and cleanup. They establish no native producer availability, storage or setter result.']}
(P/'detached-attrib-buffer-controls-20261208.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'completed':report['completed'],'SDK_imported':False}))
