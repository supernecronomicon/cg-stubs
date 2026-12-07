"""Measure the public constant timeout on an owned socket without network traffic."""
from pathlib import Path
import hashlib,importlib.util,inspect,json,os,resource,signal,socket,sys,traceback
p=Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec=importlib.util.spec_from_file_location('reviewed_transport_timeout_lifecycle',p);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
def public_binding(module,expected):
    cls=module.TransportSocket;method=vars(cls)['gettimeout'];code=method.__code__
    row={'class_module':cls.__module__,'class_name':cls.__qualname__,'method_module':method.__module__,'method_qualname':method.__qualname__,'code_filename':code.co_filename,'code_first_line':code.co_firstlineno,'code_positional_arguments':code.co_argcount,'method_signature':str(inspect.signature(method))}
    row['validated']=cls.__module__=='haio'and cls.__qualname__=='TransportSocket'and method.__module__=='haio'and method.__qualname__=='TransportSocket.gettimeout'and str(Path(code.co_filename).resolve())==expected['path']and code.co_firstlineno==237 and code.co_argcount==1 and not code.co_flags&12 and row['method_signature']=='(self)'
    return row

def exercise(module,result,binding,socket_module=socket,os_module=os):
    obs={'owner':'haio.TransportSocket.gettimeout','public_route':'hou.webServer.haio.TransportSocket.gettimeout','attempted':False,'measurement_completed':False,'binding':binding,'cleanup':{'needed':False,'completed':False}}
    result['observations'].append(obs);owned=None
    try:
        assert binding['validated'],'Unexpected actual public binding'
        owned=socket_module.socket(socket_module.AF_INET,socket_module.SOCK_DGRAM);obs['cleanup']['needed']=True
        wrapper=module.TransportSocket(owned);obs['wrapper_exact_type']=type(wrapper)is module.TransportSocket
        assert obs['wrapper_exact_type']
        descriptor=owned.fileno();obs['owned_descriptor_before']=descriptor;obs['wrapper_descriptor_before']=wrapper.fileno();assert descriptor>=0 and obs['wrapper_descriptor_before']==descriptor
        obs['before_flag']=os_module.get_inheritable(descriptor);assert type(obs['before_flag'])is bool
        obs['attempted']=True
        value=wrapper.gettimeout();obs.update(returned_normally=True,result_type=type(value).__name__,result_exact_int=type(value)is int)
        if type(value)in(int,float,bool,str,type(None)):obs['result_value']=value
        obs['after_flag']=os_module.get_inheritable(descriptor);obs['owned_descriptor_after']=owned.fileno();obs['wrapper_descriptor_after']=wrapper.fileno()
        obs['flag_unchanged']=type(obs['after_flag'])is bool and obs['before_flag']==obs['after_flag'];obs['handle_unchanged']=obs['owned_descriptor_after']==obs['wrapper_descriptor_after']==descriptor;obs['expected_zero']=type(value)is int and value==0;obs['measurement_completed']=True
    except BaseException as error:
        obs.update(error_type=type(error).__name__,error_module=type(error).__module__,error_message=str(error));raise
    finally:
        if owned is not None:
            try:owned.close();obs['cleanup']['owned_handle_fileno_after_close']=owned.fileno();obs['cleanup']['completed']=owned.fileno()==-1
            except BaseException as error:obs['cleanup']['error_type']=type(error).__name__;raise
        else:obs['cleanup'].update(completed=True,reason='No owned socket created')
    obs['domain_passed']=obs['measurement_completed']and obs['expected_zero']and obs['flag_unchanged']and obs['handle_unchanged']and obs['cleanup']['completed']
    return obs['domain_passed']

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());result={'complete':False,'measurement_only':True,'domain_judgment':'pending_separate_review','observations':[],'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limits':'One ordinary owned unbound UDP socket, no traffic; constructor/flag/handle reads and cleanup uncredited. Scene preservation covers immediate obj children and named PDG contexts.'}
    def deadline(signum,frame):raise TimeoutError('Transport timeout measurement deadline')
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
        binding=public_binding(module,plan['providers']['haio']);result['public_binding']=binding;result['finite_expected_contract_passed']=exercise(module,result,binding);result['complete']=True
    except BaseException as error:result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);helpers.preserve(result,parent,before,contexts,pdg);(out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
