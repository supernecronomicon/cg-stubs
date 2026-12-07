"""Measure two public transport branch contracts on one owned socket; no traffic."""
from pathlib import Path
import ast,builtins,hashlib,importlib,importlib.util,json,os,resource,signal,socket,sys,traceback,types

FATAL=(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prove_method(cls,name,module,compiled,helper):
    fn=vars(cls)[name]
    classes=[c for c in compiled.co_consts if type(c)is types.CodeType and c.co_name==cls.__name__];assert len(classes)==1
    codes=[c for c in classes[0].co_consts if type(c)is types.CodeType and c.co_name==name];assert len(codes)==1
    assert type(fn)is types.FunctionType and fn.__globals__ is vars(module) and fn.__closure__ is None
    assert fn.__defaults__ is None and fn.__kwdefaults__ is None and fn.__builtins__ is vars(builtins)
    assert helper.code_snapshot(fn.__code__)==helper.code_snapshot(codes[0])
    return {'module':fn.__module__,'qualname':fn.__qualname__,'source_code_matches':True,'line':fn.__code__.co_firstlineno,'defaults':None,'kwdefaults':None,'globals_match':True}

def state(raw,os_module=os):
    fd=raw.fileno()
    result={'descriptor':fd,'blocking':raw.getblocking(),'timeout':raw.gettimeout(),'inheritable':os_module.get_inheritable(fd)}
    assert type(fd)is int and fd>=0 and type(result['blocking'])is bool and type(result['inheritable'])is bool
    assert result['timeout'] is None or type(result['timeout'])is float
    return result

def measure(row,call,expect_error):
    row.update(attempted=True,passed=False,measurement_completed=False)
    try:
        try:value=call()
        except BaseException as error:
            row.update(returned_normally=False,exception_type=type(error).__name__,exception_module=type(error).__module__,exception_exact_builtin_ValueError=type(error)is builtins.ValueError,exception_message=str(error)[:256])
            if isinstance(error,FATAL):raise
            row['passed']=expect_error and type(error)is builtins.ValueError
        else:
            row.update(returned_normally=True,result_exact_None=value is None,result_type=type(value).__name__,result_module=type(value).__module__)
            if type(value)in(bool,int,float,str)or value is None:row['result_value']=value if type(value)is not str else value[:256]
            row['passed']=not expect_error and value is None
    finally:row['measurement_completed']=True

def exercise(cls,result,cases,socket_module=socket,os_module=os):
    raw=None;result['cleanup']={'attempted':False,'completed':False}
    try:
        raw=socket_module.socket(socket_module.AF_INET,socket_module.SOCK_DGRAM)
        result['owned_socket_returned']=True
        result['state_before']=state(raw,os_module)
        wrapped=cls(raw);result['wrapper_exact_type']=type(wrapped)is cls;assert result['wrapper_exact_type']
        result['wrapper_descriptor_before']=wrapped.fileno();assert result['wrapper_descriptor_before']==result['state_before']['descriptor']
        for case in cases:
            row={'owner':'haio.TransportSocket.'+case['method'],'public_route':'hou.webServer.haio.TransportSocket.'+case['method'],'case':case['name'],'expected_ValueError':case['error']};result['observations'].append(row)
            fn=getattr(wrapped,case['method']);assert fn.__func__ is vars(cls)[case['method']]
            value=case['value']
            measure(row,lambda:fn(**{case['parameter']:value})if case['keyword']else fn(value),case['error'])
            row['state_after']=state(raw,os_module);row['state_preserved']=row['state_after']==result['state_before'];row['passed']=row['passed']and row['state_preserved']
        result['wrapper_descriptor_after']=wrapped.fileno();result['wrapper_handle_preserved']=result['wrapper_descriptor_after']==result['wrapper_descriptor_before']
    except BaseException as error:
        result['primary_error']={'type':type(error).__name__,'module':type(error).__module__,'message':str(error)[:256]}
        raise
    finally:
        if raw is not None:
            result['cleanup']['attempted']=True
            try:
                raw.close();result['cleanup']['descriptor_after_close']=raw.fileno();result['cleanup']['completed']=raw.fileno()==-1
            except BaseException as error:
                result['cleanup'].update(error_type=type(error).__name__,error_module=type(error).__module__);raise
        else:result['cleanup'].update(completed=True,reason='No owned socket returned')
    return len(result['observations'])==len(cases) and all(x['passed']for x in result['observations'])and result['wrapper_handle_preserved']and result['cleanup']['completed']

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());r={'complete':False,'observations':[],'public_bindings':{},'exercise_sha256':digest(__file__),'limits':['Six finite calls on one legitimately initialized owned unbound UDP wrapper; no bind/connect/listen or traffic.','No subclass/monkeypatch/other socket contract or numeric-range claim. Setup, state reads and cleanup uncredited.','Scene preservation covers immediate obj children and named PDG contexts, not all application state.']};parent=before=contexts=pdg=None
    def expired(signum,frame):raise TimeoutError('Transport branch measurement exceeded90seconds')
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
        for name in ['__init__','fileno','setblocking','settimeout']:r['public_bindings'][name]=prove_method(cls,name,module,compiled,helper)
        assert vars(module).get('ValueError',vars(builtins)['ValueError'])is builtins.ValueError and builtins.ValueError.__module__=='builtins'
        assert module.socket is socket and module.os is os and socket.socket.__module__=='socket'and socket.socket.__mro__[1]is sys.modules['_socket'].socket
        compiled_socket=compile(Path(plan['providers']['socket']['path']).read_text(),plan['providers']['socket']['path'],'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)
        for name in ['__init__','close','_real_close']:
            # Socket constructor has defaults; verify exact source code/globals/defaults separately.
            fn=vars(socket.socket)[name];classes=[c for c in compiled_socket.co_consts if type(c)is types.CodeType and c.co_name=='socket'];expected=[c for c in classes[0].co_consts if type(c)is types.CodeType and c.co_name==name]
            assert fn.__globals__ is vars(socket)and helper.code_snapshot(fn.__code__)==helper.code_snapshot(expected[0])and fn.__closure__ is None and fn.__kwdefaults__ is None
            assert fn.__defaults__==((-1,-1,-1,None)if name=='__init__'else (sys.modules['_socket'].socket,)if name=='_real_close'else None)
            r.setdefault('socket_bindings',{})[name]={'source_code_matches':True,'defaults_verified':True}
        for name in ['fileno','getblocking','gettimeout']:
            descriptor=vars(sys.modules['_socket'].socket)[name];assert getattr(socket.socket,name)is descriptor and type(descriptor)is types.MethodDescriptorType
        assert os.get_inheritable.__module__=='posix'and type(os.get_inheritable)is types.BuiltinFunctionType
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        r['finite_expected_contract_passed']=exercise(cls,r,plan['cases']);assert r['finite_expected_contract_passed'];r['complete']=True
    except BaseException as error:r.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        try:
            r['preservation']={'immediate_obj_children':parent is not None and tuple(parent.children())==before,'named_PDG_contexts':pdg is not None and tuple(sorted(pdg.GraphContext.names()))==contexts}
            r['complete']=r['complete']and all(r['preservation'].values())
        except BaseException as error:r.update(complete=False,preservation_error_type=type(error).__name__)
        (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
    if not r['complete']:sys.exit(1)
if __name__=='__main__':main()
