"""Discriminate five indexed constant-port reads, without evaluating expressions."""
from pathlib import Path
import gc,hashlib,importlib.util,json,math,os,resource,signal,sys,traceback,types,uuid,zipfile

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def describe(value):
    kind=type(value)
    row=dict(type=kind.__module__+'.'+kind.__qualname__,capture_complete=kind in (bool,int,float,str,type(None)))
    if kind is str:
        row.update(length=len(value),value=value[:128]);row['capture_complete']=len(value)<=128
    elif kind is float:
        row['capture_complete']=math.isfinite(value)
        if row['capture_complete']:row['value']=value
    elif kind in (bool,int,type(None)):row['value']=value
    return row


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    out,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    r=dict(actor='root',role='pilot',complete=False,observations=[],setup=[],providers={},bindings={},cleanup={},newly_typed_delta=0,existing_signature_improvements=0)
    def persist():(out/'native.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
    def expired(signum,frame):raise TimeoutError('Owned constant-port discriminator exceeded90seconds')
    previous=signal.getsignal(signal.SIGALRM);signal.signal(signal.SIGALRM,expired);signal.alarm(90)
    network=top=wrapper=node=context=local=namespace=port=None;ports={};before_scene=before_contexts=before_libraries=before_time=before_fps=None;hou=pdg=None;primary=None
    persist()
    try:
        for path,digest in plan['input_files'].items():assert sha(path)==digest,path
        assert sha(__file__)==plan['child_sha256']
        for pin in plan['primary_document_members']:
            with zipfile.ZipFile(pin['archive']) as z:assert hashlib.sha256(z.read(pin['member'])).hexdigest()==pin['sha256']
        helper=Path(plan['code_helper']['path']);assert sha(helper)==plan['code_helper']['sha256']
        spec=importlib.util.spec_from_file_location('retained_code_comparison',helper);code=importlib.util.module_from_spec(spec);spec.loader.exec_module(code)
        import hou,_hou,pdg,_pdg,pdg.node,pdg.context
        assert sorted(os.sched_getaffinity(0))==[2,3] and hou.applicationVersion()==(22,0,508) and not hou.isUIAvailable()
        for name,pin in plan['providers'].items():
            path=Path(sys.modules[name].__file__).resolve();actual=dict(path=str(path),sha256=sha(path));r['providers'][name]=actual;persist();assert actual==pin
        assert vars(pdg)['Port'] is vars(_pdg)['Port'] and vars(pdg)['Node'] is vars(_pdg)['Node']
        assert vars(pdg)['dataType'] is vars(_pdg)['dataType']
        enum_fields=type.__dict__['__dict__'].__get__(pdg.dataType)
        enum_values={};r['enum_bindings']={}
        for name in plan['parameter_data_type_names']:
            value=enum_fields.get(name)
            row=dict(present=name in enum_fields,exact_enum_type=type(value)is pdg.dataType)
            r['enum_bindings'][name]=row;persist();assert row['present'] and row['exact_enum_type'];enum_values[name]=value
        for label,pin in plan['python_bindings'].items():
            module=sys.modules[pin['module']];receiver=vars(module)[pin['class']] if pin['class'] else module
            f=vars(receiver)[pin['name']];row=dict(type=type(f).__name__);r['bindings'][label]=row;persist();assert type(f)is types.FunctionType
            rootcode=compile(Path(pin['path']).read_text(),pin['path'],'exec',dont_inherit=True)
            def descendants(c):
                for v in c.co_consts:
                    if type(v)is types.CodeType:
                        yield v
                        yield from descendants(v)
            expected=[c for c in descendants(rootcode) if c.co_firstlineno==pin['line'] and c.co_name==pin['code_name']];assert len(expected)==1
            row.update(code_matches=code.code_snapshot(f.__code__)==code.code_snapshot(expected[0]),globals_identity=f.__globals__ is vars(sys.modules[pin['globals_module']]),defaults_match=list(f.__defaults__ or ())==pin['defaults'],closure_absent=f.__closure__ is None);persist();assert all(row[k] for k in ('code_matches','globals_identity','defaults_match','closure_absent'))
            assert f.__globals__.get('_pdg',_pdg) is _pdg
            if pin['globals_module']=='pdg.context':assert f.__globals__['pdg'] is pdg
        descriptors={}
        for label,pin in plan['compiled_bindings'].items():
            cls=vars(_pdg)[pin['class']];descriptor=vars(cls)[pin['name']]
            row=dict(type=type(descriptor).__name__,compiled=type(descriptor).__name__ in ('instancemethod','method_descriptor'),has_python_code=hasattr(descriptor,'__code__'))
            r['bindings'][label]=row;persist();assert row['compiled'] and not row['has_python_code'];descriptors[label]=descriptor
        before_scene={n:tuple(hou.node(n).children()) for n in ('/obj','/img')};before_contexts=tuple(sorted(pdg.GraphContext.names()));before_libraries=tuple(sorted(hou.hda.loadedFiles()));before_time=hou.time();before_fps=hou.fps()
        network=hou.node('/obj').createNode('topnet','typing_port_none_'+uuid.uuid4().hex)
        local=network.node('localscheduler').getPDGNode();assert not local.isCallbackServerRunning()
        top=network.createNode('pythonprocessor','owned_constants');wrapper=top.getPDGNode()
        if isinstance(wrapper,pdg.Processor):node=wrapper;r['processor_representation']='compiled'
        else:
            assert isinstance(wrapper,pdg.PyProcessor);namespace=object.__getattribute__(wrapper,'__dict__');assert type(namespace)is dict;node=namespace.get('_cpp_object');r['processor_representation']='Python wrapper with compiled backing'
        assert isinstance(node,pdg.Node);context=node.context;assert context is not None and not context.cooking
        assert len(node.workItems)==0
        for name,datatype,values in [('integer',enum_values['Integer'],[2,0]),('floating',enum_values['Float'],[1.25]),('text',enum_values['String'],['checked'])]:
            row=dict(name=name,values=values);r['setup'].append(row);persist()
            port=node.addParameter('typing_'+name,'Typing '+name,'',datatype,len(values));row['port_return_type']=type(port).__name__;persist();assert type(port)is pdg.Port
            ports[name]=port;assert port.node is node or port.node.name==node.name
            assert port.dataType==datatype and port.size==len(values)
            for index,value in enumerate(values):
                node.setValue(port.name,value,index)
                assert port.hasExpression(index) is False
            row['constant_setup_complete']=True;persist()
        selected=[('evaluateBool','integer',0),('evaluateBool','integer',1),('evaluateFloat','floating',0),('evaluateInt','integer',0),('evaluateRawString','text',0),('evaluateString','text',0)]
        for method,key,index in selected:
            port=ports[key];descriptor=vars(pdg.Port)[method];assert descriptor is descriptors['Port.'+method]
            bound=getattr(port,method);assert bound.__self__ is port and bound.__name__==method
            for route,args in [('index_only',(index,)),('none_plus_index',(None,index))]:
                row=dict(method=method,port=key,index=index,route=route);r['observations'].append(row);persist()
                try:value=bound(*args)
                except BaseException as error:
                    row.update(outcome='exception',exception=dict(type=type(error).__name__,module=type(error).__module__));persist()
                    if route=='index_only' or type(error)is not TypeError:raise
                else:
                    row.update(outcome='return',returned=describe(value));persist();assert row['returned']['capture_complete']
            control,candidate=r['observations'][-2:];assert control['outcome']=='return'
            expected=2 if method in ('evaluateBool','evaluateInt') and index==0 else 0 if method=='evaluateBool' else 1.25 if method=='evaluateFloat' else 'checked'
            assert control['returned']==describe(expected)
            if candidate['outcome']=='return':
                expected_candidate=bool(expected) if method=='evaluateBool' else expected
                candidate['matches_literal_contract']=candidate['returned']==describe(expected_candidate);persist()
            candidate['discriminator_complete']=True;persist()
        assert len(r['observations'])==12 and len(ports)==3
        assert not context.cooking and len(node.workItems)==0 and not local.isCallbackServerRunning()
        r.update(discriminator_complete=True,no_cook_workitems_or_callback_server_observed=True,live_WorkItem_control_invocations=0,limit='Five owners independently discriminated using constants. TypeError rejection is a valid observation;no automatic annotation or usage acceptance. WorkItem/no-index preservation is static baseline only.')
        persist()
    except BaseException as error:
        primary=error;r.update(error_type=type(error).__name__,traceback=traceback.format_exc());persist()
    finally:
        signal.alarm(0);c=r['cleanup'];c['errors']=[]
        try:
            bound=port=node=wrapper=namespace=context=local=top=None;ports.clear();gc.collect();c['owned_references_released']=True
            if network is not None:network.destroy();network=None
            c['owned_network_destroyed']=network is None
        except BaseException as error:c['errors'].append(dict(stage='owned_graph_cleanup',type=type(error).__name__))
        for name,prior in [('scene',before_scene),('contexts',before_contexts),('libraries',before_libraries),('time',before_time),('fps',before_fps)]:
            try:
                if prior is None:valid=False
                elif name=='scene':valid=all(tuple(hou.node(n).children())==v for n,v in prior.items())
                elif name=='contexts':valid=tuple(sorted(pdg.GraphContext.names()))==prior
                elif name=='libraries':valid=tuple(sorted(hou.hda.loadedFiles()))==prior
                elif name=='time':valid=hou.time()==prior
                else:valid=hou.fps()==prior
                c[name+'_preserved']=valid
            except BaseException as error:c[name+'_preserved']=False;c['errors'].append(dict(stage=name,type=type(error).__name__))
        c['alarm_cancelled']=signal.alarm(0)==0;signal.signal(signal.SIGALRM,previous);c['handler_restored']=signal.getsignal(signal.SIGALRM)==previous
        c['complete']=not c['errors'] and all(c.get(k)is True for k in ('owned_references_released','owned_network_destroyed','scene_preserved','contexts_preserved','libraries_preserved','time_preserved','fps_preserved','alarm_cancelled','handler_restored'))
        r['complete']=primary is None and r.get('discriminator_complete')is True and c['complete'];persist()
    if primary is not None:raise primary
    assert r['complete']
if __name__=='__main__':main()
