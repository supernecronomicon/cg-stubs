"""Measure one owned descriptor's public no-flag call; no network traffic."""
from pathlib import Path
import hashlib,importlib.util,inspect,json,os,resource,signal,socket,sys,traceback,types
p=Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec=importlib.util.spec_from_file_location('reviewed_transport_lifecycle',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

def public_binding(module,expected):
    cls=module.TransportSocket;method=vars(cls)['set_inheritable'];code=method.__code__;setter=module.os.set_inheritable;signature=inspect.signature(setter);params=list(signature.parameters.values())
    row={'class_module':cls.__module__,'class_name':cls.__qualname__,'method_module':method.__module__,'method_qualname':method.__qualname__,'code_filename':code.co_filename,'code_first_line':code.co_firstlineno,'code_positional_arguments':code.co_argcount,'method_signature':str(inspect.signature(method)),'os_is_stdlib':module.os is os,'setter_is_stdlib':setter is os.set_inheritable,'setter_builtin':inspect.isbuiltin(setter),'setter_module':setter.__module__,'setter_signature':str(signature),'setter_text_signature':setter.__text_signature__}
    row['validated']=cls.__module__=='haio'and cls.__qualname__=='TransportSocket'and method.__module__=='haio'and method.__qualname__=='TransportSocket.set_inheritable'and str(Path(code.co_filename).resolve())==expected['path']and code.co_firstlineno==192 and code.co_argcount==1 and not code.co_flags&12 and row['method_signature']=='(self)'and row['os_is_stdlib']and row['setter_is_stdlib']and row['setter_builtin']and setter.__module__=='posix'and len(params)==2 and all(x.default is inspect.Parameter.empty and x.kind==inspect.Parameter.POSITIONAL_ONLY for x in params)
    return row

def exercise(module,result,binding,socket_module=socket,os_module=os):
    obs={'owner':'haio.TransportSocket.set_inheritable','public_route':'hou.webServer.haio.TransportSocket.set_inheritable','attempted':False,'measurement_completed':False,'binding':binding,'cleanup':{'needed':False,'completed':False}}
    result['observations'].append(obs);owned=None
    try:
        assert binding['validated'],'Unexpected actual public or builtin binding'
        owned=socket_module.socket(socket_module.AF_INET,socket_module.SOCK_DGRAM);obs['cleanup']['needed']=True
        wrapper=module.TransportSocket(owned);obs['wrapper_exact_type']=type(wrapper)is module.TransportSocket
        assert obs['wrapper_exact_type']
        descriptor=owned.fileno();assert descriptor>=0 and wrapper.fileno()==descriptor
        obs['owned_descriptor']=descriptor;obs['before_flag']=os_module.get_inheritable(descriptor);assert type(obs['before_flag'])is bool
        obs['attempted']=True
        try:
            value=wrapper.set_inheritable()
        except BaseException as error:
            obs.update(error_type=type(error).__name__,error_module=type(error).__module__,error_message=str(error),returned_normally=False)
            if isinstance(error,(KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):raise
        else:
            obs.update(returned_normally=True,result_type=type(value).__name__)
        obs['after_flag']=os_module.get_inheritable(descriptor);assert type(obs['after_flag'])is bool
        obs['flag_unchanged']=obs['before_flag']==obs['after_flag'];obs['expected_type_error']=obs.get('error_type')=='TypeError'and obs.get('error_module')=='builtins'and obs.get('returned_normally')is False
        obs['measurement_completed']=True
    finally:
        if owned is not None:
            try:owned.close();obs['cleanup']['owned_handle_fileno_after_close']=owned.fileno();obs['cleanup']['completed']=owned.fileno()==-1
            except BaseException as error:obs['cleanup']['error_type']=type(error).__name__;raise
        else:obs['cleanup'].update(completed=True,reason='No owned socket created')
    obs['domain_passed']=obs['measurement_completed']and obs['expected_type_error']and obs['flag_unchanged']and obs['cleanup']['completed']
    return obs['domain_passed']

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limits':'One ordinary owned UDP socket, no traffic; helper construction/flag reads/cleanup uncredited. Ordinary pinned source control flow, not arbitrary monkeypatched environments. Scene preservation covers immediate /obj children and named PDG contexts.'}
    def deadline(signum,frame):raise TimeoutError('Transport measurement deadline')
    signal.signal(signal.SIGALRM,deadline);parent=before=contexts=pdg=None
    try:
        signal.alarm(90)
        import hou,pdg
        module=hou.webServer.haio
        assert module is sys.modules['haio']
        for name,expected in plan['providers'].items():
            actual=Path(vars(sys.modules[name])['__file__']).resolve();row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert row==expected
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result.update(affinity=[2,3],runtime_version=hou.applicationVersionString())
        parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()))
        binding=public_binding(module,plan['providers']['haio']);result['public_binding']=binding
        result['finite_expected_contract_passed']=exercise(module,result,binding)
        result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
