"""Measure three supported rand calls; documented range and same-seed relation."""
from pathlib import Path
import hashlib,importlib.util,json,math,os,resource,signal,sys,traceback,types
p=Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec=importlib.util.spec_from_file_location('reviewed_rotation_helpers',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

def exercise(hou,result,cases):
    builder=hou.hmath.rand;function=getattr(builder,'__func__',None);code=getattr(function,'__code__',None)
    binding={'callable_type':type(builder).__name__,'namespace_type':type(hou.hmath).__name__}
    if type(code)is types.CodeType:
        binding.update(function_name=function.__name__,function_module=function.__module__,code_filename=code.co_filename,code_first_line=code.co_firstlineno,direct_owner_correspondence=function is vars(type(hou.hmath)).get('rand'))
    result['public_bindings']['rand']=binding
    obs={'owner':'hou.hmath.rand','measurement_completed':False,'calls':[],'cleanup':{'needed':False,'completed':True,'reason':'Three numeric calls only; no scene mutation.'}}
    result['observations'].append(obs)
    for seed in cases['seeds']:
        row={'method':obs['owner'],'seed':seed,'attempted':True,'completed':False,'domain_judgment':'pending_separate_review'}
        obs['calls'].append(row);result['target_method_attempts']+=1
        try:value=builder(seed)
        except BaseException as error:
            cls=type(error);row.update(error_type=cls.__name__,error_module=cls.__module__,error_qualname=cls.__qualname__)
            if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
            result['measured_exceptions']+=1
        else:
            row.update(completed=True,actual_type=type(value).__name__);result['target_method_invocations']+=1
            if type(value)is float:
                row['value']=value if math.isfinite(value)else{'nonfinite':'nan'if math.isnan(value)else'positive_infinity'if value>0 else'negative_infinity'}
                row['finite_in_range']=math.isfinite(value)and 0.<=value<=1.
            elif type(value)in(bool,int,type(None)):row.update(value=value,finite_in_range=False)
            else:row.update(value={'unexpected_type':type(value).__name__},finite_in_range=False,contents_uninspected=True)
    rows=obs['calls'];obs['all_ranges_passed']=len(rows)==3 and all(r.get('finite_in_range')is True for r in rows)
    obs['same_seed_equal']=len(rows)==3 and rows[0].get('finite_in_range')is True and rows[2].get('finite_in_range')is True and rows[0]['value']==rows[2]['value']
    obs['documented_contract_passed']=obs['all_ranges_passed']and obs['same_seed_equal'];obs['measurement_completed']=True

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());cases=json.loads(Path(plan['cases_path']).read_text())
    result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'public_bindings':{},'target_method_attempts':0,'target_method_invocations':0,'measured_exceptions':0,'helper_readbacks':0,'setup_calls':{},'newly_typed':0,'existing_signature_improvements':0,'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numeric_semantics_limit':cases['limits'],'preservation_limit':'Immediate /obj children and named PDG contexts only, not whole-scene snapshot.'}
    def deadline(signum,frame):raise TimeoutError('Random-seed finite-form deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        for name in ('hou','_hou','_pdg'):
            actual=Path(vars(sys.modules[name])['__file__']).resolve();expected=plan['providers'][name];row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert str(actual)==expected['path']and row['sha256']==expected['sha256']
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable()
        result['affinity']=[2,3];result['runtime_version']=hou.applicationVersionString();parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        assert cases['seeds']==[0.125,-3.5,0.125]and cases['target_calls']==3 and cases['repeat_indices']==[0,2]and cases['inclusive_range']==[0.,1.]
        exercise(hou,result,cases)
        assert result['target_method_attempts']==3 and result['target_method_invocations']+result['measured_exceptions']==3
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
