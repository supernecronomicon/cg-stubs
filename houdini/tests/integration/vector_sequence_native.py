"""Measure eight existing vector sequence owners with isolated mutation receivers."""
from pathlib import Path
import hashlib,importlib.util,json,math,os,resource,signal,sys,traceback,types
p=Path(__file__).with_name('hmath_rotation_orders_native.py');assert hashlib.sha256(p.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec=importlib.util.spec_from_file_location('vector_scene_lifecycle',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

p=Path(__file__).with_name('quaternion_numeric_native.py');assert hashlib.sha256(p.read_bytes()).hexdigest()=='67b3b7dceb2ec4706ef101d04de240201b8a4e20f54326919834838d60c05fca'
spec=importlib.util.spec_from_file_location('vector_saved_numeric_values',p);numeric=importlib.util.module_from_spec(spec);spec.loader.exec_module(numeric)

def capture(value,cls,dimension,result,snapshot):
    snapshot.update(actual_type=type(value).__name__,exact_type=type(value)is cls,expected_count=dimension,components=[],component_types=[],passed=False,readback_completed=False)
    if type(value)is not cls:
        snapshot.update(contents_uninspected=True);return snapshot
    try:
        result['helper_length_readbacks']+=1;count=len(value);snapshot.update(component_count=count,components_truncated=count>4);finite=True
        for index in range(min(count,4)):
            snapshot['next_index']=index;result['helper_component_readbacks']+=1;item=value[index]
            snapshot['component_types'].append(type(item).__name__);snapshot['components'].append(numeric.saved_value(item));finite=finite and type(item)is float and math.isfinite(item)
        snapshot.update(passed=count==dimension and finite,finite_float_components=finite,readback_completed=True)
    except BaseException as error:
        snapshot.update(error_type=type(error).__name__,error_module=type(error).__module__);raise
    return snapshot

def exercise(hou,result):
    for name,dimension in (('Vector2',2),('Vector4',4)):
        cls=vars(hou)[name];assert type(cls)is type;initial=list(range(1,dimension+1));reset=list(range(5,5+dimension))
        for method in ('__init__','__getitem__','__setitem__','setTo'):
            fn=vars(cls)[method];code=getattr(fn,'__code__',None);assert type(fn)is types.FunctionType and type(code)is types.CodeType
            result['public_bindings']['hou.'+name+'.'+method]={'function_module':fn.__module__,'function_qualname':fn.__qualname__,'code_filename':code.co_filename,'code_first_line':code.co_firstlineno}
        for method,case in (('__init__','default'),('__init__','tuple'),('__getitem__','last_component'),('__setitem__','fresh_component_write'),('setTo','fresh_sequence_reset')):
            r={'owner':'hou.'+name+'.'+method,'case':case,'attempted':False,'measurement_completed':False,'fixed_result_passed':False,'cleanup':{'needed':False,'completed':True,'reason':'Independent owned numeric vector only; no scene or native handles.'}};result['observations'].append(r);receiver=value=None
            try:
                if method!='__init__':
                    result['setup_constructor_calls'][name]+=1;receiver=cls(tuple(initial));r['before']={};capture(receiver,cls,dimension,result,r['before'])
                    if not(r['before']['passed']and r['before']['components']==initial):raise ValueError('Fresh numeric receiver precondition failed')
                r['attempted']=True;result['target_method_attempts']+=1
                if method=='__init__':
                    value=cls()if case=='default'else cls(tuple(initial));r['returned_normally']=True;result['target_method_invocations']+=1;r['result']={};capture(value,cls,dimension,result,r['result']);expected=[0.0]*dimension if case=='default'else initial;r['fixed_result_passed']=r['result']['passed']and r['result']['components']==expected
                elif method=='__getitem__':
                    value=receiver[-1];r['returned_normally']=True;result['target_method_invocations']+=1;r['result_exact_float']=type(value)is float;r['result_type']=type(value).__name__;r['value']=numeric.saved_value(value);r['after']={};capture(receiver,cls,dimension,result,r['after']);r['fixed_result_passed']=r['result_exact_float']and r['value']==initial[-1]and r['after']['passed']and r['after']['components']==initial
                else:
                    value=receiver.__setitem__(0,9.0)if method=='__setitem__'else receiver.setTo(tuple(reset));r['returned_normally']=True;result['target_method_invocations']+=1;r['returned_type']=type(value).__name__;r['returned_value']=numeric.saved_value(value);r['returned_none']=value is None;r['after']={};capture(receiver,cls,dimension,result,r['after']);expected=[9]+initial[1:]if method=='__setitem__'else reset;r['fixed_result_passed']=r['returned_none']and r['after']['passed']and r['after']['components']==expected
            except BaseException as error:
                r.update(error_type=type(error).__name__,error_module=type(error).__module__)
                if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
            finally:
                receiver=value=None
            r['measurement_completed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'public_bindings':{},'target_method_attempts':0,'target_method_invocations':0,'setup_constructor_calls':{'Vector2':0,'Vector4':0},'helper_component_readbacks':0,'helper_length_readbacks':0,'newly_typed_delta':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limits':['Ten selected accepted calls across eight existing owners;six separate fresh-constructor setup calls and component and length readbacks earn no extra owner credit.','Only finite default/tuple construction, one negative index and independent component/sequence resets; no invalid compiled call, arbitrary sequence/domain, alias or full public inventory claim.','Immediate obj children and named PDG contexts only, not full scene.']}
    def deadline(signum,frame):raise TimeoutError('Finite vector sequence deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];r={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=r;assert str(actual)==expected['path']and r['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result['runtime_version']=hou.applicationVersionString();result['affinity']=[2,3];parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()));exercise(hou,result)
        assert result['target_method_attempts']==result['target_method_invocations']==len(result['observations'])==10 and result['setup_constructor_calls']=={'Vector2':3,'Vector4':3}and all(x['measurement_completed']for x in result['observations']);result['finite_expected_contract_passed']=all(x['fixed_result_passed']for x in result['observations']);result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
