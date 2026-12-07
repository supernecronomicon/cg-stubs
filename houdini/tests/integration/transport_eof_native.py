"""Observe one initialized socket transport; inspect pipe lookup metadata only."""
from pathlib import Path
import asyncio,errno,hashlib,importlib.util,json,marshal,os,resource,signal,socket,sys,traceback,types
p=Path(__file__).with_name('hmath_rotation_orders_native.py');assert hashlib.sha256(p.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426';spec=importlib.util.spec_from_file_location('reviewed_eof_lifecycle',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
def selected_code(module_code,cls_name,name):
    classes=[x for x in module_code.co_consts if type(x)is types.CodeType and x.co_name==cls_name];assert len(classes)==1
    methods=[x for x in classes[0].co_consts if type(x)is types.CodeType and x.co_name==name];assert len(methods)==1;return methods[0]
def exact_code(fn,expected):
    return type(fn)is types.FunctionType and all(type(x)in(type(None),bool,int,float,str,bytes,complex)for x in fn.__code__.co_consts)and fn.__code__==expected and fn.__code__.co_filename==expected.co_filename and fn.__code__.co_firstlineno==expected.co_firstlineno

def capture_lookup(fn,module_dict,expected,result):
    row={'attempted':True,'metadata_complete':False,'hypothesis_absent_lookup_supported':False};result['pipe_constructor_lookup']=row
    if type(fn)is not types.FunctionType:row['stop_reason']='nonordinary_function';return row
    row['code_matches_pinned_compilation']=exact_code(fn,expected)
    if not row['code_matches_pinned_compilation']:row['stop_reason']='code_mismatch';return row
    g=fn.__globals__;b=fn.__builtins__;row.update(globals_exact_dict=type(g)is dict,builtins_exact_dict=type(b)is dict,globals_is_module_dict=g is module_dict)
    if type(g)is not dict or type(b)is not dict or g is not module_dict:row['stop_reason']='unknown_mapping_or_module_identity';return row
    # Exact string keys prevent an adversarial colliding key from running equality code.
    if len(g)>20000 or len(b)>20000 or not all(type(k)is str for k in g)or not all(type(k)is str for k in b):row['stop_reason']='mapping_key_bounds_or_types';return row
    row['global_name_present']='AsycnioWritePipe'in g;row['builtin_name_present']='AsycnioWritePipe'in b
    row['code_sha256']=hashlib.sha256(marshal.dumps(fn.__code__)).hexdigest();row['source_compiled_code_sha256']=hashlib.sha256(marshal.dumps(expected)).hexdigest();row['metadata_complete']=True
    row['hypothesis_absent_lookup_supported']=not row['global_name_present']and not row['builtin_name_present'];row['stop_reason']='lookup_present_no_value_inspected'if not row['hypothesis_absent_lookup_supported']else'lookup_absent_constructor_not_attempted';return row

def observe_eof(transport,result,binding):
    row={'owner':'haio.AsyncioTransport.can_write_eof','attempted':False,'measurement_complete':False,'binding':binding,'cleanup':{'needed':True,'completed':False,'owner':'socket_lifecycle'}};result['observations'].append(row)
    try:
        assert binding['validated'],'Unexpected public method binding'
        row['attempted']=True;value=transport.can_write_eof();row.update(returned_normally=True,result_type=type(value).__name__,result_exact_bool=type(value)is bool)
        if type(value)in(bool,int,float,str,type(None)):row['result_value']=value
        row['expected_true']=type(value)is bool and value is True;row['measurement_complete']=True;return row['expected_true']
    except BaseException as error:row.update(error_type=type(error).__name__,error_module=type(error).__module__);raise

def record_socket_cleanup(result,case):
    assert len(result['observations'])<=1
    for row in result['observations']:
        assert row['owner']=='haio.AsyncioTransport.can_write_eof'
        row['cleanup']={'needed':True,'completed':case['cleanup_complete'],'owner':'socket_lifecycle'}

def socket_case(module,result,binding):
    listener=client=peer=transport=loop=lost=None;owned_loop=False;case={'attempted':True,'complete':False,'cleanup_complete':False};result['socket_lifecycle']=case
    class OwnedProtocol(asyncio.Protocol):
        def connection_made(self,value):self.transport=value
        def connection_lost(self,error):
            if not lost.done():lost.set_result(error)
    try:
        prior=vars(module.HoudiniEventLoop).get('_HoudiniEventLoop__instance');case['virgin_singleton']=prior is None;assert prior is None,'Existing singleton is a prerequisite boundary'
        loop=module.get_event_loop();owned_loop=True;case['owned_loop_exact_type']=type(loop)is module.HoudiniEventLoop;assert case['owned_loop_exact_type']and not loop.is_running()and not loop.is_closed()
        listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM);listener.settimeout(3);listener.bind(('127.0.0.1',0));listener.listen(1);address=listener.getsockname();client=socket.socket(socket.AF_INET,socket.SOCK_STREAM);client.settimeout(3);client.connect(address);peer,accepted=listener.accept();client_address=client.getsockname();assert accepted==client_address and client.getpeername()==peer.getsockname()==address
        case.update(local_listener=list(address),local_client=list(client_address));listener.close();case['listener_closed_before_transport']=listener.fileno()==-1;assert case['listener_closed_before_transport'];client.setblocking(False);descriptor=client.fileno();case['owned_descriptor_before']=descriptor;lost=loop.create_future();protocol=OwnedProtocol()
        async def exercise():
            nonlocal transport
            transport,actual_protocol=await loop.create_connection(lambda:protocol,sock=client);case['initialized_exact_transport']=type(transport)is module.AsyncioTransport and actual_protocol is protocol and protocol.transport is transport;assert case['initialized_exact_transport'];metadata=transport.get_extra_info('socket');assert type(metadata)is module.TransportSocket and metadata.fileno()==descriptor
            result['finite_expected_contract_passed']=observe_eof(transport,result,binding)
            transport.close();case['connection_lost_none']=await asyncio.wait_for(lost,5)is None;case['transport_closed']=transport.is_closed();case['transport_closing']=transport.is_closing();case['python_socket_detached']=client.fileno()==-1
            try:os.fstat(descriptor)
            except OSError as error:case['descriptor_closed_EBADF']=error.errno==errno.EBADF
            else:case['descriptor_closed_EBADF']=False
            assert all(case[k]for k in('connection_lost_none','transport_closed','transport_closing','python_socket_detached','descriptor_closed_EBADF'))
        loop.run_until_complete(asyncio.wait_for(exercise(),12));case['no_owned_tasks_remain']=not asyncio.all_tasks(loop);assert case['no_owned_tasks_remain'];case['complete']=True
    finally:
        try:
            if transport is not None and not transport.is_closed():transport.close()
            if owned_loop and loop is not None and not loop.is_running():
                if lost is not None and not lost.done():loop.run_until_complete(asyncio.wait_for(lost,5))
                async def drain_owned_tasks():
                    current=asyncio.current_task();pending={task for task in asyncio.all_tasks()if task is not current}
                    for task in pending:task.cancel()
                    if pending:await asyncio.gather(*pending,return_exceptions=True)
                loop.run_until_complete(drain_owned_tasks());case['tasks_after_drain']=len(asyncio.all_tasks(loop));loop.close();case['owned_loop_close_returned']=True;case['owned_loop_is_closed_after_close']=loop.is_closed();case['owned_loop_not_running_after_close']=not loop.is_running()
        except BaseException as error:case.update(cleanup_error_type=type(error).__name__,cleanup_traceback=traceback.format_exc());case['complete']=False;raise
        finally:
            errors=[]
            for value in(listener,client,peer):
                if value is not None:
                    try:value.close()
                    except BaseException as error:errors.append(type(error).__name__)
            case['endpoint_close_errors']=errors;case['owned_python_sockets_closed']=all(value is None or value.fileno()==-1 for value in(listener,client,peer));case['cleanup_complete']=not errors and not case.get('cleanup_error_type')and case['owned_python_sockets_closed']and case.get('owned_loop_close_returned',False)and case.get('owned_loop_not_running_after_close',False)and case.get('tasks_after_drain')==0
            record_socket_cleanup(result,case)
    assert case['complete']and case['cleanup_complete']

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());result={'complete':False,'measurement_only':True,'observations':[],'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'pipe_constructor_attempted':False,'limits':['One initialized owned loopback TCP socket transport and one bound capability call; no TLS/AF_UNIX/externalpeer/generaltransport proof.','Pipe function globals/builtins lookup only; no pipe allocation, constructor call, initializer safety or pipe owner admission.','Effective owned loop close may leave is_closed false; record that flag without repair. Normal isolated child exit disposes remaining native internals.','Immediate obj children and named PDG contexts only, not whole-scene preservation.']};parent=before=contexts=pdg=None
    def deadline(signum,frame):raise TimeoutError('Transport EOF measurement deadline')
    signal.signal(signal.SIGALRM,deadline)
    try:
        signal.alarm(90)
        import hou,pdg
        module=hou.webServer.haio;assert type(module)is types.ModuleType and module is sys.modules['haio']
        for name,expected in plan['providers'].items():
            actual=Path(vars(sys.modules[name])['__file__']).resolve();row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert row==expected
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result.update(affinity=[2,3],runtime_version=hou.applicationVersionString());parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        source=Path(plan['providers']['haio']['path']);compiled=compile(source.read_text(),str(source),'exec',dont_inherit=True,optimize=sys.flags.optimize)
        cls=vars(module)['AsyncioTransport'];assert type(cls)is type;fn=vars(cls)['can_write_eof'];expected=selected_code(compiled,'AsyncioTransport','can_write_eof');binding={'class_module':cls.__module__,'class_name':cls.__qualname__,'method_module':fn.__module__,'method_name':fn.__qualname__,'code_matches_pinned_compilation':exact_code(fn,expected)};binding['validated']=binding['class_module']=='haio'and binding['class_name']=='AsyncioTransport'and binding['method_module']=='haio'and binding['method_name']=='AsyncioTransport.can_write_eof'and binding['code_matches_pinned_compilation'];result['public_binding']=binding;assert binding['validated']
        pipe_cls=vars(module)['WritePipeTransport'];assert type(pipe_cls)is type;capture_lookup(vars(pipe_cls)['__init__'],vars(module),selected_code(compiled,'WritePipeTransport','__init__'),result)
        socket_case(module,result,binding);result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
