"""Observe finite Unix/IP address results without traffic or filesystem sockets."""
from pathlib import Path
import builtins,hashlib,importlib,importlib.util,json,os,resource,signal,socket,sys,traceback,types

FATAL=(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def prove_method(cls,name,module,compiled,helper):
    fn=vars(cls)[name]
    classes=[c for c in compiled.co_consts if type(c)is types.CodeType and c.co_name==cls.__name__];assert len(classes)==1
    codes=[c for c in classes[0].co_consts if type(c)is types.CodeType and c.co_name==name];assert len(codes)==1
    assert type(fn)is types.FunctionType and fn.__globals__ is vars(module) and fn.__closure__ is None
    assert fn.__defaults__ is None and fn.__kwdefaults__ is None and fn.__builtins__ is vars(builtins)
    assert helper.code_snapshot(fn.__code__)==helper.code_snapshot(codes[0])
    return {'module':fn.__module__,'qualname':fn.__qualname__,'source_code_matches':True,'defaults':None,'kwdefaults':None,'globals_match':True}

def prove_socket_method(socket,name,compiled_socket,helper):
    fn=vars(socket.socket)[name];classes=[c for c in compiled_socket.co_consts if type(c)is types.CodeType and c.co_name=='socket'];assert len(classes)==1;codes=[c for c in classes[0].co_consts if type(c)is types.CodeType and c.co_name==name];assert len(codes)==1
    assert type(fn)is types.FunctionType and fn.__globals__ is vars(socket)and fn.__builtins__ is vars(builtins)and helper.code_snapshot(fn.__code__)==helper.code_snapshot(codes[0])and fn.__kwdefaults__ is None
    assert fn.__defaults__==((-1,-1,-1,None)if name=='__init__'else None)
    if name=='detach':assert fn.__code__.co_freevars==('__class__',)and fn.__closure__ is not None and len(fn.__closure__)==1 and fn.__closure__[0].cell_contents is socket.socket
    else:assert fn.__closure__ is None
    return {'source_code_matches':True,'defaults_and_closure_verified':True}

def state(raw,os_module=os):
    fd=raw.fileno();r={'descriptor':fd,'blocking':raw.getblocking(),'timeout':raw.gettimeout(),'inheritable':os_module.get_inheritable(fd)}
    assert type(fd)is int and fd>=0 and type(r['blocking'])is bool and type(r['inheritable'])is bool
    assert r['timeout'] is None or type(r['timeout'])is float
    return r

def snapshot(value):
    r={'type':type(value).__name__,'module':type(value).__module__}
    if type(value)in (str,bytes):
        r.update(length=len(value),value=value[:256]if type(value)is str else value[:256].hex(),truncated=len(value)>256)
    elif type(value)is tuple:r.update(length=len(value),items=[snapshot(x)for x in value[:8]],truncated=len(value)>8)
    elif type(value)in (int,bool)or value is None:r['value']=value
    return r

def expected_address(value,kind):
    if kind=='unix':return type(value)is str and value==''
    assert kind=='ipv4'
    return type(value)is tuple and len(value)==2 and type(value[0])is str and value[0]=='0.0.0.0' and type(value[1])is int and value[1]==0

def measure(row,call,kind):
    row.update(attempted=True,passed=False,measurement_completed=False)
    try:
        try:value=call()
        except BaseException as error:
            row.update(returned_normally=False,exception_type=type(error).__name__,exception_module=type(error).__module__,exception_message=str(error)[:256])
            if isinstance(error,FATAL):raise
            return False,None
        else:
            row.update(returned_normally=True,result_snapshot=snapshot(value))
            row['passed']=expected_address(value,kind)
            return True,value
    finally:row['measurement_completed']=True

def exercise(cls,result,make_pair,make_udp,os_module=os,raw_type=None):
    owned=[];primary=None;cleanup_errors=[];result['cleanup']={'attempts':[],'completed':False}
    try:
        pair=make_pair();result['pair_factory_returned']=True
        assert type(pair)is tuple
        # Retain every returned handle before validating the pair's length.
        owned.extend(('unix'+str(i),raw)for i,raw in enumerate(pair))
        assert len(pair)==2
        raw_udp=make_udp();owned.append(('ipv4',raw_udp));result['udp_factory_returned']=True
        if raw_type is not None:assert all(type(raw)is raw_type for label,raw in owned)
        result['owned_types']={label:{'module':type(raw).__module__,'name':type(raw).__name__}for label,raw in owned}
        before={label:state(raw,os_module)for label,raw in owned};result['states_before']=before
        for label,raw in [('unix0',pair[0]),('ipv4',raw_udp)]:
            wrapped=cls(raw);assert type(wrapped)is cls and wrapped.fileno()==before[label]['descriptor']
            for name in (('getpeername','getsockname')if label=='unix0'else ('getsockname',)):
                cache_name='_peername'if name=='getpeername'else '_sockname';assert vars(wrapped)[cache_name] is None
                retained=None
                for phase in ('fresh','cached'):
                    row={'owner':'haio.TransportSocket.'+name,'public_route':'hou.webServer.haio.TransportSocket.'+name,'receiver':label,'phase':phase};result['observations'].append(row)
                    fn=getattr(wrapped,name);assert fn.__func__ is vars(cls)[name]
                    returned,value=measure(row,fn,'unix'if label=='unix0'else 'ipv4')
                    row['cache_identity_matches']=returned and vars(wrapped)[cache_name] is value
                    if phase=='fresh':retained=value
                    else:row['same_retained_cached_object']=returned and value is retained
                    row['states_after']={k:state(v,os_module)for k,v in owned};row['original_descriptors_and_state_preserved']=row['states_after']==before
                    row['passed']=row['passed']and row['cache_identity_matches']and row['original_descriptors_and_state_preserved']and (phase=='fresh'or row['same_retained_cached_object'])
    except BaseException as error:
        primary=error;result['primary_error']={'type':type(error).__name__,'module':type(error).__module__,'message':str(error)[:256]}
    finally:
        for label,raw in reversed(owned):
            row={'owner':label,'attempted':True,'completed':False};result['cleanup']['attempts'].append(row)
            try:
                raw.close();row['descriptor_after_close']=raw.fileno();row['completed']=row['descriptor_after_close']==-1
            except BaseException as error:
                row.update(error_type=type(error).__name__,error_module=type(error).__module__);cleanup_errors.append(error)
        result['cleanup']['completed']=all(x['completed']for x in result['cleanup']['attempts'])
    if primary is not None:raise primary
    if cleanup_errors:raise cleanup_errors[0]
    return len(result['observations'])==6 and all(x['passed']for x in result['observations'])and result['cleanup']['completed']

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());r={'complete':False,'observations':[],'public_bindings':{},'exercise_sha256':digest(__file__),'limits':['Six finite address reads on one anonymous Unix pair member and one unbound IPv4 UDP socket; no traffic or socket filesystem paths.','All returned raw sockets are independently closed. Native factory internal failures before a returned handle remain outside observable ownership; owned child lifetime is final containment.','Original descriptor survival is observed; temporary wrapper detach is established by exact source/binding and resulting original descriptor liveness, not instrumentation of the temporary object.','Cached object identity and exact source cache condition are observed; identity alone is not an independent syscall counter.','No arbitrary socket family, subclass, monkeypatch, new owner discovery or whole public denominator claim.']};parent=before=contexts=pdg=None
    def expired(signum,frame):raise TimeoutError('Address measurement exceeded 90 seconds')
    signal.signal(signal.SIGALRM,expired)
    try:
        signal.alarm(90)
        import hou,pdg
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable()
        r.update(runtime_version=hou.applicationVersionString(),affinity=[2,3])
        for name,pin in plan['providers'].items():
            module=importlib.import_module(name);actual=Path(vars(module)['__file__']).resolve();r.setdefault('actual_providers',{})[name]={'path':str(actual),'sha256':digest(actual)};assert r['actual_providers'][name]==pin
        module=hou.webServer.haio;assert module is sys.modules['haio']and hou.webServer is sys.modules['hwebserver']
        cls=vars(module)['TransportSocket'];assert cls.__module__=='haio'and cls.__qualname__=='TransportSocket'and cls.__mro__==(cls,object)
        pin=plan['code_helper'];assert digest(pin['path'])==pin['sha256'];spec=importlib.util.spec_from_file_location('transport_code_helper',pin['path']);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        compiled=compile(Path(plan['providers']['haio']['path']).read_text(),plan['providers']['haio']['path'],'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)
        for name in ['__init__','fileno','_make_sock','getpeername','getsockname']:r['public_bindings'][name]=prove_method(cls,name,module,compiled,helper)
        native=sys.modules['_socket'];assert module.socket is socket and socket._socket is native and socket.socket.__module__=='socket'and socket.socket.__mro__[1]is native.socket
        assert type(native.socketpair)is types.BuiltinFunctionType and native.socketpair.__module__=='_socket'and native.socketpair.__name__=='socketpair'
        compiled_socket=compile(Path(plan['providers']['socket']['path']).read_text(),plan['providers']['socket']['path'],'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)
        for name in ['__init__','detach']:r.setdefault('socket_bindings',{})[name]=prove_socket_method(socket,name,compiled_socket,helper)
        for name in ['fileno','getblocking','gettimeout','getpeername','getsockname','close']:
            descriptor=vars(native.socket)[name];assert type(descriptor)is types.MethodDescriptorType
            if name!='close':assert getattr(socket.socket,name)is descriptor
        assert type(vars(native.socket)['detach'])is types.MethodDescriptorType and vars(socket).get('super',builtins.super)is builtins.super
        assert os.get_inheritable.__module__=='posix'and type(os.get_inheritable)is types.BuiltinFunctionType
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        make_pair=lambda:native.socketpair(native.AF_UNIX,native.SOCK_STREAM,0)
        make_udp=lambda:native.socket(native.AF_INET,native.SOCK_DGRAM,0)
        r['allocation_bridges']={'pair':'pinned _socket.socketpair(AF_UNIX, SOCK_STREAM, 0)','udp':'pinned _socket.socket(AF_INET, SOCK_DGRAM, 0)','pair_python_conversion_avoided':True}
        r['finite_expected_contract_passed']=exercise(cls,r,make_pair,make_udp,raw_type=native.socket);assert r['finite_expected_contract_passed'];r['complete']=True
    except BaseException as error:r.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        try:
            r['preservation']={'immediate_obj_children':parent is not None and tuple(parent.children())==before,'named_PDG_contexts':pdg is not None and tuple(sorted(pdg.GraphContext.names()))==contexts};r['complete']=r['complete']and all(r['preservation'].values())
        except BaseException as error:r.update(complete=False,preservation_error_type=type(error).__name__)
        (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
    if not r['complete']:sys.exit(1)
if __name__=='__main__':main()
