"""Observe inherited connection readers on a finite owned Apex session graph."""
from pathlib import Path
import hashlib, importlib, importlib.util, json, os, resource, signal, sys, traceback, types

FATAL=(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(pin,name):
    assert digest(pin['path'])==pin['sha256']
    spec=importlib.util.spec_from_file_location(name,pin['path']);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def remember(owned,handle,role):
    entry={'handle':handle,'role':role,'session_id':None};owned.append(entry)
    identity=handle.sessionId();assert type(identity)is int
    entry['session_id']=identity
    return handle

def cleanup_owned(owned,lookup,parent,before,contexts,pdg):
    result={'passed':False,'attempts':[],'known_ids':[],'fatal':None}
    fatal=None
    for entry in reversed(owned):
        row={'role':entry['role'],'session_id':entry['session_id'],'destroy_attempted':True};result['attempts'].append(row)
        try:entry['handle'].destroy();row['destroy_returned_normally']=True
        except BaseException as error:
            row.update(error_type=type(error).__name__,error_module=type(error).__module__)
            if isinstance(error,FATAL) and fatal is None:fatal=error
    for entry in owned:
        row={'role':entry['role'],'session_id':entry['session_id'],'absent':False};result['known_ids'].append(row)
        try:
            if entry['session_id'] is not None:row['absent']=lookup(entry['session_id'])is None
            else:row['identity_unavailable']=True
        except BaseException as error:
            row['error_type']=type(error).__name__
            if isinstance(error,FATAL) and fatal is None:fatal=error
    try:
        result['immediate_obj_children_preserved']=parent is not None and tuple(parent.children())==before
        result['named_PDG_contexts_preserved']=pdg is not None and tuple(sorted(pdg.GraphContext.names()))==contexts
    except BaseException as error:
        result['preservation_error_type']=type(error).__name__
        if isinstance(error,FATAL) and fatal is None:fatal=error
    result['passed']=bool(owned) and all(x.get('destroy_returned_normally',False)for x in result['attempts']) and all(x['absent']for x in result['known_ids']) and result.get('immediate_obj_children_preserved',False) and result.get('named_PDG_contexts_preserved',False)
    if fatal is not None:result['fatal']={'type':type(fatal).__name__,'module':type(fatal).__module__}
    return result,fatal

def capture_ports(source,sink,snapshot,row):
    # The caller attaches row before this first query; each result is stored
    # before issuing the next SDK query or judging the expected contract.
    for key,query,expected in [
        ('source_output_index',lambda:source.outputIndex('value'),0),
        ('sink_input_index',lambda:sink.inputIndex('parm'),0),
        ('source_output_names',lambda:source.outputNames(),('value',)),
        ('sink_input_names',lambda:sink.inputNames(),('parm',))]:
        value=query();row[key]=snapshot(value)
        if type(expected)is int:assert type(value)is int and value==expected
        else:assert type(value)is tuple and value==expected and all(type(x)is str for x in value)


def prove_hou_binding(public_class,name,defining_class,module,compiled,defaults,helper):
    defining=[cls for cls in public_class.__mro__ if name in vars(cls)][0]
    assert defining is vars(module)[defining_class]
    fn=vars(defining)[name];assert getattr(public_class,name)is fn and type(fn)is types.FunctionType
    classes=[x for x in compiled.co_consts if type(x)is types.CodeType and x.co_name==defining_class];assert len(classes)==1
    expected=[x for x in classes[0].co_consts if type(x)is types.CodeType and x.co_name==name];assert len(expected)==1
    assert fn.__globals__ is vars(module) and fn.__closure__ is None and fn.__kwdefaults__ is None and helper.code_snapshot(fn.__code__)==helper.code_snapshot(expected[0])
    actual=fn.__defaults__
    if not defaults:assert actual is None
    else:assert type(actual)is tuple and len(actual)==len(defaults) and all(type(a)is type(b) and a==b for a,b in zip(actual,defaults))
    return {'source_code_matches':True,'defining_class':defining_class,'defaults':list(actual)if actual is not None else None}


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text())
    result={'complete':False,'observations':[],'owned_setup':[],'public_bindings':{},'helper_bindings':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'exercise_sha256':digest(__file__),'limits':['Only two inherited Apex connection aliases on two owned Float Value nodes; no graph evaluation, UI, fanout, variadic or general graph claim.','Deletion and per-known-session-ID absence are measured; internal graph storage release and global Apex graph preservation are not observable here.','Setup and readback APIs earn no additional usage credit. Factory failures without returned handles remain contained by the owned child lifetime.']}
    owned=[];parent=before=contexts=pdg=lookup=None;primary=None;cleanup_fatal=None
    def expired(signum,frame):raise TimeoutError('Apex connection exercise exceeded 90 seconds')
    signal.signal(signal.SIGALRM,expired)
    try:
        signal.alarm(90)
        import hou,pdg
        lookup=hou.apexNodeBySessionId
        assert hou.applicationVersion()==(22,0,508) and sorted(os.sched_getaffinity(0))==[2,3] and not hou.isUIAvailable()
        result['runtime_version']=hou.applicationVersionString();result['affinity']=[2,3]
        for name,pin in plan['providers'].items():
            module=importlib.import_module(name);actual=Path(vars(module)['__file__']).resolve();assert str(actual)==pin['path'] and digest(actual)==pin['sha256'];result.setdefault('actual_providers',{})[name]={'path':str(actual),'sha256':digest(actual)}
        shared=load(plan['observer_helper'],'apex_connection_observer');codehelper=load(plan['code_helper'],'apex_connection_code')
        names=['houpythonportion.OpNode','hrecipes.api.networkitemconnection'];modules={n:sys.modules[n]for n in names};compiled={n:compile(Path(plan['providers'][n]['path']).read_text(),plan['providers'][n]['path'],'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)for n in names}
        wrapper=modules[names[0]];recipe=modules[names[1]];api=sys.modules['hrecipes.api']
        for name in ['inputsWithIndices','outputsWithIndices','_inputIndexToName','_outputIndexToName']:
            fn=vars(recipe)[name];result['helper_bindings'][name]=shared.prove_code(fn,recipe,name,plan,codehelper,compiled[recipe.__name__])
            if not name.startswith('_'):assert vars(api)[name]is fn
        houcode=compile(Path(plan['providers']['hou']['path']).read_text(),plan['providers']['hou']['path'],'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)
        for name in ['createApexRootNode','apexNodeBySessionId']:
            fn=vars(hou)[name];expected=[x for x in houcode.co_consts if type(x)is types.CodeType and x.co_name==name];assert len(expected)==1 and type(fn)is types.FunctionType and fn.__globals__ is vars(hou) and fn.__closure__ is None and fn.__defaults__ is None and fn.__kwdefaults__ is None and codehelper.code_snapshot(fn.__code__)==codehelper.code_snapshot(expected[0]);result['public_bindings']['hou.'+name]={'source_code_matches':True}
        assert vars(hou)['_hou']is sys.modules['_hou']
        for binding in plan['direct_hou_bindings']:
            cls=vars(hou)[binding['public_class']];name=binding['method']
            result['public_bindings']['hou.'+binding['public_class']+'.'+name]=prove_hou_binding(cls,name,binding['defining_class'],hou,houcode,binding['defaults'],codehelper)
        for name in ['inputsWithIndices','outputsWithIndices']:
            defining=[cls for cls in hou.ApexNode.__mro__ if name in vars(cls)][0];assert defining is hou.Node
            fn=vars(defining)[name];assert getattr(hou.ApexNode,name)is fn
            result['public_bindings']['hou.ApexNode.'+name]=shared.prove_code(fn,wrapper,name,plan,codehelper,compiled[wrapper.__name__])
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        root=remember(owned,hou.createApexRootNode(),'root');assert type(root)is hou.ApexNode
        source=remember(owned,root.createNode('Value<Float>',node_name='connection_source',run_init_scripts=False,load_contents=False,exact_type_name=True),'source')
        sink=remember(owned,root.createNode('Value<Float>',node_name='connection_sink',run_init_scripts=False,load_contents=False,exact_type_name=True),'sink')
        for entry in owned:
            node=entry['handle'];result['owned_setup'].append({'role':entry['role'],'session_id':entry['session_id'],'type':type(node).__name__})
        assert all(type(n)is hou.ApexNode and n.parent()==root and n.type().category()==hou.apexNodeTypeCategory() and n.type().name()=='Value<Float>'for n in (source,sink))
        assert sorted(n.sessionId()for n in root.children())==sorted([source.sessionId(),sink.sessionId()])
        result['setup_ports']={};capture_ports(source,sink,shared.snapshot,result['setup_ports'])
        sink.setInput(0,source,0)
        incoming=tuple(sink.inputConnections());outgoing=tuple(source.outputConnections());assert len(incoming)==len(outgoing)==1
        for connection in incoming+outgoing:
            assert type(connection)is hou.ApexNodeConnection
            assert connection.inputIndex()==0 and connection.outputIndex()==0 and connection.inputNode()==source and connection.outputNode()==sink
        result['setup']={'passed':True,'source_output_name':'value','sink_input_name':'parm','indices':[0,0],'incoming_count':1,'outgoing_count':1}
        for case in plan['cases']:
            name=case['method'];receiver,expected_item=(sink,source)if name=='inputsWithIndices'else(source,sink);fn=getattr(receiver,name);assert fn.__func__ is vars(hou.Node)[name]
            row={'owner':'hou.ApexNode.'+name,'mode':case['mode']};result['observations'].append(row)
            def call():
                if case['mode']=='default':return fn()
                if case['mode']=='false_keyword':return fn(use_names=False)
                if case['mode']=='true_keyword':return fn(use_names=True)
                if case['mode']=='true_positional':return fn(False,False,True)if name=='inputsWithIndices'else fn(False,True)
                raise AssertionError('Unreviewed mode')
            def identify(item,expected):
                same=type(item)is type(expected)
                if not same:return {'matched':False,'same_type':False}
                equal=item==expected;a=item.sessionId();b=expected.sessionId();return {'matched':equal and a==b,'same_type':True,'equal':equal,'actual_session_id':a,'expected_session_id':b}
            shared.measure(row,call,expected_item,case['mode'].startswith('true'),lambda:('value','parm'),identify)
        result['finite_expected_contract_passed']=len(result['observations'])==8 and all(x['passed']for x in result['observations']);assert result['finite_expected_contract_passed'];result['complete']=True
    except BaseException as error:
        primary=error;result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        result['cleanup'],cleanup_fatal=cleanup_owned(owned,lookup,parent,before,contexts,pdg)
        result['complete']=result['complete']and result['cleanup']['passed']
        (out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if primary is not None and isinstance(primary,FATAL):raise primary
    if cleanup_fatal is not None:raise cleanup_fatal
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
