"""Measure ten finite calls through five existing public numeric comparison methods."""
from pathlib import Path
import hashlib,importlib.util,json,os,resource,signal,sys,traceback,types

def load_capture(plan):
    p=Path(plan['capture_helper']['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==plan['capture_helper']['sha256']
    spec=importlib.util.spec_from_file_location('numeric_comparison_capture',p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def exercise(hou,result,plan,observer):
    for case in plan['selected_cases']:
        owner=case['owner'];method=owner.rsplit('.',1)[1];name=case['class'];dimension=case['dimension']
        r={'owner':owner,'case':case['case'],'call_mode':case['call_mode'],'class':name,'dimension':dimension,'attempted':False,'measurement_completed':False,'fixed_result_passed':False,'cleanup':{'needed':False,'completed':True,'reason':'Fresh owned numeric operands only; no scene or native handles.'}};result['observations'].append(r);receiver=other=value=None
        try:
            cls=vars(hou)[name];assert type(cls)is type and dimension=={'Vector2':2,'Vector3':3,'Vector4':4,'Quaternion':4}[name]
            fn=vars(cls)[method];code=getattr(fn,'__code__',None);assert type(fn)is types.FunctionType and type(code)is types.CodeType
            binding={'function_module':fn.__module__,'function_qualname':fn.__qualname__,'code_filename':code.co_filename,'code_first_line':code.co_firstlineno};result['public_bindings'][owner]=binding;assert binding==plan['expected_bindings'][owner]
            result['setup_constructor_calls']+=1;receiver=cls(tuple(case['input']));r['before']={};observer.capture(receiver,cls,dimension,result,r['before']);assert r['before']['passed']and r['before']['components']==case['input']
            result['setup_constructor_calls']+=1;other=cls(tuple(case['other']));r['other_before']={};observer.capture(other,cls,dimension,result,r['other_before']);assert r['other_before']['passed']and r['other_before']['components']==case['other']
            bound=getattr(receiver,method);assert bound.__func__ is fn;r['attempted']=True;result['target_method_attempts']+=1
            if case['call_mode']=='default':value=bound(other)
            elif case['call_mode']=='keyword_tolerance':value=bound(other,tolerance=case['tolerance'])
            else:raise AssertionError('Unreviewed call mode')
            result['target_method_invocations']+=1;r.update(returned_normally=True,returned_type=type(value).__name__,returned_module=type(value).__module__,returned_exact_bool=type(value)is bool)
            if type(value)is bool:r['returned_bool']=value
            r['result_passed']=type(value)is bool and value is case['expected_result']
            r['after']={};observer.capture(receiver,cls,dimension,result,r['after']);r['receiver_preserved']=r['after']['passed']and r['after']['components']==case['input']
            r['other_after']={};observer.capture(other,cls,dimension,result,r['other_after']);r['other_preserved']=r['other_after']['passed']and r['other_after']['components']==case['other']
            r['fixed_result_passed']=r['result_passed']and r['receiver_preserved']and r['other_preserved']
        except BaseException as error:
            r.update(error_type=type(error).__name__,error_module=type(error).__module__)
            if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
        finally:receiver=other=value=bound=None
        r['measurement_completed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'public_bindings':{},'target_method_attempts':0,'target_method_invocations':0,'setup_constructor_calls':0,'helper_length_readbacks':0,'helper_component_readbacks':0,'newly_typed_delta':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limits':['Ten finite equal/distinct cases across five public comparison wrappers; fresh independent operands per case.','Exact bool returns and input preservation only; no tolerance-boundary, metric, quaternion sign-equivalence or full-domain claim.','Setup constructors and bounded readbacks earn no extra owner credit. Immediate obj children and named PDG contexts only, not whole scene.']};observer=load_capture(plan)
    def deadline(signum,frame):raise TimeoutError('Finite numeric comparison deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];record={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=record;assert str(actual)==expected['path']and record['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result['runtime_version']=hou.applicationVersionString();result['affinity']=[2,3];parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()));exercise(hou,result,plan,observer)
        assert len(result['observations'])==10 and all(x['measurement_completed']for x in result['observations'])
        result['finite_expected_contract_passed']=result['target_method_attempts']==result['target_method_invocations']==10 and result['setup_constructor_calls']==20 and result['helper_length_readbacks']==40 and result['helper_component_readbacks']==136 and all(x['fixed_result_passed']for x in result['observations']);result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);observer.helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
