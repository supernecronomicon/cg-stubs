"""Observe finite public connection index/name results on an owned node/dot chain."""
from pathlib import Path
import hashlib,importlib,importlib.util,json,math,os,resource,signal,sys,traceback,types

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def prove_code(fn,module,name,plan,helper,compiled):
    assert type(fn)is types.FunctionType and fn is vars(module)[name] and fn.__globals__ is vars(module)
    expected=[x for x in compiled.co_consts if type(x)is types.CodeType and x.co_name==name];assert len(expected)==1
    assert helper.code_snapshot(fn.__code__)==helper.code_snapshot(expected[0])
    assert fn.__closure__ is None and fn.__kwdefaults__ is None
    defaults=fn.__defaults__;expected_defaults=plan['defaults'][module.__name__+'.'+name]
    assert type(defaults)is tuple and len(defaults)==len(expected_defaults) and all(type(a)is bool and a is b for a,b in zip(defaults,expected_defaults))
    return {'module':fn.__module__,'qualname':fn.__qualname__,'code_filename':fn.__code__.co_filename,'code_line':fn.__code__.co_firstlineno,'source_code_matches':True,'defaults':list(defaults)}

def snapshot(value,depth=0):
    kind=type(value);r={'type':kind.__name__,'module':kind.__module__}
    if kind in (bool,int,str) or value is None:
        if kind is str:r['value']=value[:256];r['truncated']=len(value)>256
        else:r['value']=value
    elif kind is float:
        r['finite']=math.isfinite(value)
        if r['finite']:r['value']=value
        else:r['nonfinite']='nan'if math.isnan(value)else'positive_infinity'if value>0 else'negative_infinity'
    elif kind in (list,tuple):
        r['length']=len(value)
        if depth<3:r['items']=[snapshot(x,depth+1)for x in value[:4]];r['truncated']=len(value)>4
        else:r['depth_limit']=True
    else:r['opaque']=True
    return r

def measure(row,call,expected_item,named,expected_names,identify=None):
    row.update(attempted=True,passed=False,measurement_completed=False)
    try:
        value=call();row.update(returned_normally=True,result_snapshot=snapshot(value))
        assert type(value)is list and len(value)==1 and type(value[0])is tuple and len(value[0])==3
        item,a,b=value[0];row['identity_observation']=identify(item,expected_item)if identify is not None else{'matched':item is expected_item};row['item_identity_matches']=row['identity_observation']['matched'];assert row['item_identity_matches']
        assert type(a)is(str if named else int) and type(b)is(str if named else int)
        expected=expected_names()if named else(0,0);row['expected_port_values']=list(expected);assert(a,b)==expected
        row.update(passed=True,returned_type='list',tuple_count=1,port_values=[a,b],port_types=[type(a).__name__,type(b).__name__])
    except BaseException as error:
        row.update(error_type=type(error).__name__,error_module=type(error).__module__)
        if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
    finally:row['measurement_completed']=True

def cleanup_owned(container,parent,before,contexts,pdg):
    r={'passed':False}
    try:
        if container is not None:container.destroy()
        r.update(owned_container_destroyed=container is not None,immediate_obj_children_preserved=parent is not None and tuple(parent.children())==before,named_PDG_contexts_preserved=pdg is not None and tuple(sorted(pdg.GraphContext.names()))==contexts)
        r['passed']=all(r[x]for x in ['owned_container_destroyed','immediate_obj_children_preserved','named_PDG_contexts_preserved'])
    except BaseException as error:r['error_type']=type(error).__name__
    return r

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());r={'complete':False,'observations':[],'public_bindings':{},'helper_bindings':{},'newly_typed_delta':0,'public_owner_discoveries':0,'exercise_sha256':digest(__file__),'limits':['Finite nonempty ordinary SOP node/dot chain only. No VOP/COP labels, multi-connection fanout, subnet traversal or full-domain claim.','Source-code/default/global bindings and observed result identities/types are independently retained. Setup/helper calls earn no additional owner credit.','Scene preservation covers immediate obj children and named PDG contexts, not every hidden application state.']};parent=before=contexts=pdg=container=None
    def expired(signum,frame):raise TimeoutError('Connection result exercise exceeded 90 seconds')
    signal.signal(signal.SIGALRM,expired)
    try:
        signal.alarm(90)
        import hou,pdg
        assert hou.applicationVersion()==(22,0,508) and sorted(os.sched_getaffinity(0))==[2,3] and not hou.isUIAvailable()
        r['runtime_version']=hou.applicationVersionString();r['affinity']=[2,3]
        for name,pin in plan['providers'].items():
            module=importlib.import_module(name);actual=Path(vars(module)['__file__']).resolve();assert str(actual)==pin['path'] and digest(actual)==pin['sha256'];r.setdefault('actual_providers',{})[name]={'path':str(actual),'sha256':digest(actual)}
        codepin=plan['code_helper'];assert digest(codepin['path'])==codepin['sha256'];spec=importlib.util.spec_from_file_location('connection_code_helper',codepin['path']);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        modules={name:sys.modules[name] for name in ['houpythonportion.OpNode','hrecipes.api.networkitemconnection']};compiled={name:compile(Path(plan['providers'][name]['path']).read_text(),plan['providers'][name]['path'],'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)for name in modules}
        wrapper=modules['houpythonportion.OpNode'];recipe=modules['hrecipes.api.networkitemconnection'];api=sys.modules['hrecipes.api']
        for name in ['inputsWithIndices','outputsWithIndices','_inputIndexToName','_outputIndexToName']:
            fn=vars(recipe)[name];r['helper_bindings'][name]=prove_code(fn,recipe,name,plan,helper,compiled[recipe.__name__])
            if not name.startswith('_'):assert vars(api)[name]is fn
        for classname in ['Node','NetworkDot']:
            cls=vars(hou)[classname]
            for name in ['inputsWithIndices','outputsWithIndices']:
                fn=vars(cls)[name];r['public_bindings']['hou.'+classname+'.'+name]=prove_code(fn,wrapper,name,plan,helper,compiled[wrapper.__name__])
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        container=parent.createNode('geo',node_name='connection_precision_probe',run_init_scripts=False,load_contents=False)
        source=container.createNode('null',node_name='source',run_init_scripts=False,load_contents=False);sink=container.createNode('null',node_name='sink',run_init_scripts=False,load_contents=False);dot=container.createNetworkDot();dot.setInput(source,0);sink.setInput(0,dot,0)
        fixtures={('Node','inputsWithIndices'):(sink,dot),('Node','outputsWithIndices'):(source,dot),('NetworkDot','inputsWithIndices'):(dot,source),('NetworkDot','outputsWithIndices'):(dot,sink)}
        for case in plan['cases']:
            clsname=case['class'];name=case['method'];receiver,expected_item=fixtures[(clsname,name)];fn=getattr(receiver,name);assert fn.__func__ is vars(vars(hou)[clsname])[name];row={'owner':'hou.'+clsname+'.'+name,'mode':case['mode'],'attempted':True,'passed':False};r['observations'].append(row)
            def call():
                if case['mode']=='default':return fn()
                if case['mode']=='false_keyword':return fn(use_names=False)
                if case['mode']=='true_keyword':return fn(use_names=True)
                if case['mode']=='true_positional':return fn(False,False,True)if name=='inputsWithIndices'else fn(False,True)
                raise AssertionError('Unreviewed case')
            def expected_names():
                a='output1'if clsname=='Node'and name=='inputsWithIndices'or clsname=='NetworkDot'and name=='outputsWithIndices'else receiver.outputNames()[0]if name=='outputsWithIndices'else expected_item.outputNames()[0]
                b='input1'if clsname=='Node'and name=='outputsWithIndices'or clsname=='NetworkDot'and name=='inputsWithIndices'else receiver.inputNames()[0]if name=='inputsWithIndices'else expected_item.inputNames()[0]
                return a,b
            def identify(item,expected):
                same_type=type(item)is type(expected)
                if not same_type:return {'matched':False,'same_type':False}
                equal=item==expected;actual_id=item.sessionId();expected_id=expected.sessionId()
                return {'matched':equal and actual_id==expected_id,'same_type':True,'equal':equal,'actual_session_id':actual_id,'expected_session_id':expected_id}
            measure(row,call,expected_item,case['mode'].startswith('true'),expected_names,identify)
        r['finite_expected_contract_passed']=len(r['observations'])==16 and all(x['passed']for x in r['observations']);assert r['finite_expected_contract_passed'];r['complete']=True
    except BaseException as error:r.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        r['cleanup']=cleanup_owned(container,parent,before,contexts,pdg);r['complete']=r['complete']and r['cleanup']['passed']
        (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
    if not r['complete']:sys.exit(1)
if __name__=='__main__':main()
