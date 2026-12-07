"""Measure eight remaining public deprecated comparison calls after exact source/closure admission."""
from pathlib import Path
import hashlib,importlib.util,json,os,resource,signal,sys,traceback,types

def load_capture(plan):
    p=Path(plan['capture_helper']['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==plan['capture_helper']['sha256']
    spec=importlib.util.spec_from_file_location('deprecated_numeric_capture',p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def load_provenance(plan):
    p=Path(plan['code_helper']['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==plan['code_helper']['sha256']
    spec=importlib.util.spec_from_file_location('numeric_wrapper_code',p);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    source=Path(plan['providers']['hou']['path']);assert hashlib.sha256(source.read_bytes()).hexdigest()==plan['providers']['hou']['sha256']
    compiled=compile(source.read_text(),str(source),'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)
    return helper,compiled

def unique_code(parent,name):
    values=[c for c in parent.co_consts if type(c)is types.CodeType and c.co_name==name];assert len(values)==1;return values[0]

def code_digest(helper,code):
    return hashlib.sha256(json.dumps(helper.code_snapshot(code),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def binding(fn):
    assert type(fn)is types.FunctionType and type(fn.__code__)is types.CodeType
    return {'function_module':fn.__module__,'function_qualname':fn.__qualname__,'code_filename':fn.__code__.co_filename,'code_first_line':fn.__code__.co_firstlineno}

def prove_wrapper(hou,cls,owner,plan,provenance,row):
    helper,compiled=provenance;name=owner.split('.')[1];method=owner.rsplit('.',1)[1];r={'complete':False};row['wrapper_provenance']=r
    fn=vars(cls)[method];r['wrapper_binding']=binding(fn);assert r['wrapper_binding']==plan['expected_bindings'][owner]
    r['wrapper_globals_is_hou']=fn.__globals__ is vars(hou);assert r['wrapper_globals_is_hou']
    expected=unique_code(unique_code(compiled,'__deprecated'),'wrappedFunc');r['wrapper_code_sha256']=code_digest(helper,fn.__code__);r['expected_wrapper_code_sha256']=code_digest(helper,expected);r['wrapper_code_matches_source']=helper.code_snapshot(fn.__code__)==helper.code_snapshot(expected);assert r['wrapper_code_matches_source']
    r['wrapper_defaults_plain']=fn.__defaults__ is None and fn.__kwdefaults__ is None;assert r['wrapper_defaults_plain']
    d=vars(fn);assert type(d)is dict;original=dict.get(d,'__wrapped__');r['original_is_function']=type(original)is types.FunctionType;assert r['original_is_function']
    r['original_binding']=binding(original);assert r['original_binding']==plan['assignments'][owner]['original_binding']
    r['original_globals_is_hou']=original.__globals__ is vars(hou);assert r['original_globals_is_hou']
    expected_original=unique_code(unique_code(compiled,name),method);r['original_code_sha256']=code_digest(helper,original.__code__);r['expected_original_code_sha256']=code_digest(helper,expected_original);r['original_code_matches_source']=helper.code_snapshot(original.__code__)==helper.code_snapshot(expected_original);assert r['original_code_matches_source']
    defaults=original.__defaults__;r['original_defaults_plain']=type(defaults)is tuple and len(defaults)==1 and type(defaults[0])is float and defaults[0]==0.00001 and original.__kwdefaults__ is None;assert r['original_defaults_plain']
    freevars=fn.__code__.co_freevars;closure=fn.__closure__;r['closure_freevars']=list(freevars);r['closure_is_tuple']=type(closure)is tuple;assert r['closure_is_tuple']and freevars==expected.co_freevars and set(freevars)=={'func','replace','warnings'}and len(closure)==len(freevars)
    r['closure_cells_plain']=all(type(cell)is types.CellType for cell in closure);assert r['closure_cells_plain'];values=dict(zip(freevars,[cell.cell_contents for cell in closure]));r['closure_func_is_original']=values['func']is original;assert r['closure_func_is_original']
    replacement=values['replace'];r['replacement_is_string']=type(replacement)is str;assert r['replacement_is_string'];r['replacement']=replacement;r['replacement_matches_assignment']=replacement==plan['assignments'][owner]['replacement'];assert r['replacement_matches_assignment']
    warning_module=values['warnings'];r['warnings_is_module']=type(warning_module)is types.ModuleType;assert r['warnings_is_module'];r['warnings_is_registered']=warning_module is sys.modules.get('warnings');assert r['warnings_is_registered']
    warning_vars=vars(warning_module);warning_path=dict.get(warning_vars,'__file__');assert type(warning_path)is str;actual_warning_path=Path(warning_path).resolve();r['warnings_provider']={'path':str(actual_warning_path),'sha256':hashlib.sha256(actual_warning_path.read_bytes()).hexdigest()};assert r['warnings_provider']==plan['warnings_provider']
    warning_builtin_module=sys.modules.get('_warnings');assert type(warning_builtin_module)is types.ModuleType and vars(warning_builtin_module).get('__name__')=='_warnings'
    warn=dict.get(warning_vars,'warn');r['warn_is_builtin']=type(warn)is types.BuiltinFunctionType;assert r['warn_is_builtin'];r['warn_is_builtin_module_binding']=warn is vars(warning_builtin_module).get('warn');assert r['warn_is_builtin_module_binding']
    r['warn_binding']={'module':warn.__module__,'name':warn.__name__,'qualname':warn.__qualname__,'self_is_builtin_warnings_module':warn.__self__ is warning_builtin_module};assert r['warn_binding']=={'module':'_warnings','name':'warn','qualname':'warn','self_is_builtin_warnings_module':True}
    r['complete']=True;return fn

def exercise(hou,result,plan,observer,provenance):
    for case in plan['selected_cases']:
        owner=case['owner'];method=owner.rsplit('.',1)[1];name=case['class'];dimension=case['dimension']
        r={'owner':owner,'case':case['case'],'call_mode':case['call_mode'],'class':name,'dimension':dimension,'attempted':False,'measurement_completed':False,'fixed_result_passed':False,'cleanup':{'needed':False,'completed':True,'reason':'Fresh owned numeric operands only; no scene or native handles.'}};result['observations'].append(r);receiver=other=value=None
        try:
            cls=vars(hou)[name];assert type(cls)is type and dimension=={'Vector2':2,'Vector3':3,'Vector4':4,'Quaternion':4}[name]
            fn=prove_wrapper(hou,cls,owner,plan,provenance,r);result['public_bindings'][owner]=r['wrapper_provenance']['wrapper_binding']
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
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'public_bindings':{},'target_method_attempts':0,'target_method_invocations':0,'setup_constructor_calls':0,'helper_length_readbacks':0,'helper_component_readbacks':0,'newly_typed_delta':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limits':['Eight still-unattempted finite equal/distinct cases across four deprecated wrappers; original failed gate and successful Quaternion.isAlmostEqual calls unchanged.','Exact bool returns and input preservation only; no tolerance-boundary, metric, quaternion sign-equivalence or full-domain claim.','Setup constructors and bounded readbacks earn no extra owner credit. Immediate obj children and named PDG contexts only, not whole scene.']};observer=load_capture(plan)
    def deadline(signum,frame):raise TimeoutError('Finite deprecated numeric comparison deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];record={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=record;assert str(actual)==expected['path']and record['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result['runtime_version']=hou.applicationVersionString();result['affinity']=[2,3];parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()));exercise(hou,result,plan,observer,load_provenance(plan))
        assert len(result['observations'])==8 and all(x['measurement_completed']for x in result['observations'])
        result['finite_expected_contract_passed']=result['target_method_attempts']==result['target_method_invocations']==8 and result['setup_constructor_calls']==16 and result['helper_length_readbacks']==32 and result['helper_component_readbacks']==104 and all(x['fixed_result_passed']for x in result['observations']);result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);observer.helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
