"""One valid-input public write-pipe construction, with separately owned failure lifetime."""
from pathlib import Path
import asyncio,builtins,errno,gc,hashlib,importlib.util,io,json,marshal,os,resource,signal,stat,sys,traceback,types,weakref
P=Path(__file__).parent
helper_path=P/'hmath_rotation_orders_native.py';assert hashlib.sha256(helper_path.read_bytes()).hexdigest()=='69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426';spec=importlib.util.spec_from_file_location('pipe_scene_lifecycle',helper_path);helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
cleanup_path=P/'write_pipe_failed_receiver_cleanup_corrected.py';assert hashlib.sha256(cleanup_path.read_bytes()).hexdigest()=='6527b58ee0fdf16a603da603dd17e551089243cc5677aa22a2ace1e8e188019f';spec=importlib.util.spec_from_file_location('pipe_local_disposal',cleanup_path);disposal=importlib.util.module_from_spec(spec);spec.loader.exec_module(disposal)
# Exercise-owned exceptional roots, never SDK globals. A nonempty list forces failed report + process exit.
FAILED_ROOTS=[]
def selected_code(module_code,cls_name,name):
    classes=[x for x in module_code.co_consts if type(x)is types.CodeType and x.co_name==cls_name];assert len(classes)==1
    methods=[x for x in classes[0].co_consts if type(x)is types.CodeType and x.co_name==name];assert len(methods)==1;return methods[0]
def exact_code(fn,expected):
    return type(fn)is types.FunctionType and all(type(x)in(type(None),bool,int,float,str,bytes,complex)or(type(x)is tuple and all(type(item)is str for item in x))for x in fn.__code__.co_consts)and fn.__code__==expected and fn.__code__.co_filename==expected.co_filename and fn.__code__.co_firstlineno==expected.co_firstlineno

def precheck(module,source,result):
    row={'complete':False};result['constructor_preconditions']=row;compiled=compile(source.read_text(),str(source),'exec',dont_inherit=True,optimize=sys.flags.optimize)
    cls=vars(module)['WritePipeTransport'];base=vars(module)['BasePipeTransport'];assert type(cls)is type and type(base)is type
    mro=cls.__mro__;row['ordinary_MRO']=mro==(cls,base,asyncio.BaseTransport,object);row['MRO']=[x.__module__+'.'+x.__qualname__ for x in mro];assert row['ordinary_MRO'];assert cls.__module__==base.__module__=='haio'and cls.__qualname__=='WritePipeTransport'and base.__qualname__=='BasePipeTransport'
    row['partial_receiver_field_lookup_plain']=all('_f'not in vars(c)for c in mro);assert row['partial_receiver_field_lookup_plain'],'A class _f binding could override the instance cleanup field'
    fn=vars(cls)['__init__'];dtor=vars(base)['__del__'];row['constructor_source_matches']=exact_code(fn,selected_code(compiled,'WritePipeTransport','__init__'));row['destructor_source_matches']=exact_code(dtor,selected_code(compiled,'BasePipeTransport','__del__'));assert row['constructor_source_matches']and row['destructor_source_matches'];assert fn.__module__=='haio'and fn.__qualname__=='WritePipeTransport.__init__'
    row['object_allocation_inherited']=all('__new__'not in vars(c)for c in mro[:-1])and cls.__new__ is object.__new__;row['ordinary_attribute_access']=all('__getattribute__'not in vars(c)and '__getattr__'not in vars(c)for c in mro[:-1]);row['inherited_exact_destructor']=all('__del__'not in vars(c)for c in mro[:1])and cls.__del__ is dtor;assert row['object_allocation_inherited']and row['ordinary_attribute_access']and row['inherited_exact_destructor']
    row['default_optional_arguments_none']=type(fn.__defaults__)is tuple and len(fn.__defaults__)==3 and all(value is None for value in fn.__defaults__)and fn.__kwdefaults__ is None;assert row['default_optional_arguments_none']
    row['constructor_class_closure']=fn.__code__.co_freevars==('__class__',)and type(fn.__closure__)is tuple and len(fn.__closure__)==1 and type(fn.__closure__[0])is types.CellType and fn.__closure__[0].cell_contents is cls;assert row['constructor_class_closure']
    descriptor=vars(base)['__dict__'];row['builtin_dictionary_descriptor']=type(descriptor)is types.GetSetDescriptorType and descriptor.__objclass__ is base and descriptor.__name__=='__dict__'and '__dict__'not in vars(cls);assert row['builtin_dictionary_descriptor']
    g=fn.__globals__;b=fn.__builtins__;row.update(globals_exact_dict=type(g)is dict,builtins_exact_dict=type(b)is dict,globals_is_module_dict=g is vars(module));assert all(row[k]for k in('globals_exact_dict','builtins_exact_dict','globals_is_module_dict'));assert len(g)<=20000 and len(b)<=20000 and all(type(k)is str for k in g)and all(type(k)is str for k in b)
    row['global_helper_present']='AsycnioWritePipe'in g;row['builtin_helper_present']='AsycnioWritePipe'in b;row['builtin_super_binding']=(g['super']if 'super'in g else b['super'])is builtins.super;assert not row['global_helper_present']and not row['builtin_helper_present']and row['builtin_super_binding'];row['constructor_code_sha256']=hashlib.sha256(marshal.dumps(fn.__code__)).hexdigest();row['destructor_code_sha256']=hashlib.sha256(marshal.dumps(dtor.__code__)).hexdigest();row['complete']=True;return cls,base,fn,descriptor

def receiver_reference(error,fn,cls):
    cursor=vars(BaseException)['__traceback__'].__get__(error,type(error));matches=[];count=0
    while cursor is not None:
        assert type(cursor)is types.TracebackType and count<32;count+=1
        if cursor.tb_frame.f_code is fn.__code__:
            value=cursor.tb_frame.f_locals['self'];assert type(value)is cls;matches.append(value)
        cursor=cursor.tb_next
    assert len(matches)==1;return weakref.ref(matches[0])

def call_once(cls,base,fn,descriptor,loop,fileobj,protocol,row):
    reference=None;helper_ok=False;domain_ok=False;row['attempted']=True
    try:
        returned=cls(loop,fileobj,protocol)
    except BaseException as error:
        FAILED_ROOTS.append(error)  # Must precede helper, weakref, formatting or reporting operations.
        try:
            row.update(measurement_complete=True,returned_normally=False,error_type=type(error).__name__,error_module=type(error).__module__,exception_exact_NameError=type(error)is NameError)
            if type(error)is NameError:row['missing_name']=error.name
            domain_ok=type(error)is NameError and error.name=='AsycnioWritePipe'and error.__context__ is None and error.__cause__ is None;row['expected_named_failure']=domain_ok
            reference=receiver_reference(error,fn,cls);row['receiver_alive_before_disposal']=reference()is not None
            row['partial_receiver_cleanup']=disposal.dispose_failed_receiver(error,fn,cls,base,descriptor);helper_ok=row['partial_receiver_cleanup']['complete']
        except BaseException as helper_error:
            FAILED_ROOTS.append(helper_error)
            try:row.update(disposal_operation_error_type=type(helper_error).__name__,disposal_operation_failed=True)
            except BaseException:pass
    else:
        FAILED_ROOTS.append(returned);row.update(measurement_complete=True,returned_normally=True,expected_named_failure=False,unexpected_returned_receiver_retained=True)
    return reference,helper_ok,domain_ok

def pipe_case(module,result,bindings):
    cls,base,fn,descriptor=bindings;loop=fileobj=None;readfd=writefd=None;owned_loop=False;case={'complete':False,'cleanup_complete':False};result['owned_lifecycle']=case
    row={'owner':'haio.WritePipeTransport.__init__','attempted':False,'measurement_complete':False,'cleanup':{'needed':True,'completed':False}};result['observations'].append(row)
    try:
        prior=vars(module.HoudiniEventLoop).get('_HoudiniEventLoop__instance');case['virgin_singleton']=prior is None;assert prior is None;loop=module.get_event_loop();owned_loop=True;case['exact_owned_loop']=type(loop)is module.HoudiniEventLoop;assert case['exact_owned_loop']and not loop.is_running()and not loop.is_closed()
        readfd,writefd=os.pipe2(os.O_CLOEXEC);fileobj=os.fdopen(writefd,'wb',buffering=0);protocol=asyncio.Protocol();case.update(read_descriptor=readfd,write_descriptor=writefd,exact_binary_file=type(fileobj)is io.FileIO,exact_protocol=type(protocol)is asyncio.Protocol,writable=fileobj.writable(),readable=fileobj.readable(),pipe_descriptors=stat.S_ISFIFO(os.fstat(readfd).st_mode)and stat.S_ISFIFO(os.fstat(writefd).st_mode),write_descriptor_matches=fileobj.fileno()==writefd)
        assert case['exact_binary_file']and case['exact_protocol']and case['writable']and not case['readable']and case['pipe_descriptors']and case['write_descriptor_matches'];assert not asyncio.all_tasks(loop)
        reference,helper_ok,domain_ok=call_once(cls,base,fn,descriptor,loop,fileobj,protocol,row)
        # All frame/self temporaries and the exception scope have ended before this observation.
        gc.collect();released=reference is not None and reference()is None;row['receiver_released_after_scope']=released
        if helper_ok and released and not row.get('disposal_operation_failed'):FAILED_ROOTS.clear()
        row['owned_failed_roots_remaining']=len(FAILED_ROOTS);case['complete']=domain_ok and helper_ok and released and not FAILED_ROOTS;result['finite_expected_contract_passed']=case['complete']
    finally:
        errors=[]
        try:
            if fileobj is not None:fileobj.close();case['binary_file_closed']=fileobj.closed
            for fd in(readfd,writefd):
                if fd is not None:
                    try:os.close(fd)
                    except OSError as error:
                        if error.errno!=errno.EBADF:raise
            for name,fd in(('read',readfd),('write',writefd)):
                if fd is not None:
                    try:os.fstat(fd)
                    except OSError as error:case[name+'_descriptor_closed_EBADF']=error.errno==errno.EBADF
                    else:case[name+'_descriptor_closed_EBADF']=False
        except BaseException as error:FAILED_ROOTS.append(error);errors.append(type(error).__name__)
        try:
            if owned_loop and loop is not None and not loop.is_running():
                async def drain_owned_tasks():
                    current=asyncio.current_task();pending={task for task in asyncio.all_tasks()if task is not current}
                    for task in pending:task.cancel()
                    if pending:await asyncio.gather(*pending,return_exceptions=True)
                loop.run_until_complete(drain_owned_tasks());case['tasks_after_drain']=len(asyncio.all_tasks(loop));loop.close();case.update(loop_close_returned=True,loop_is_closed_after_close=loop.is_closed(),loop_not_running_after_close=not loop.is_running())
        except BaseException as error:FAILED_ROOTS.append(error);errors.append(type(error).__name__)
        case['cleanup_errors']=errors;case['cleanup_complete']=not errors and case.get('binary_file_closed',False)and case.get('read_descriptor_closed_EBADF',False)and case.get('write_descriptor_closed_EBADF',False)and case.get('tasks_after_drain')==0 and case.get('loop_close_returned',False)and case.get('loop_not_running_after_close',False)and row.get('receiver_released_after_scope',False)and not FAILED_ROOTS;row['cleanup']['completed']=case['cleanup_complete']
    assert case['complete']and case['cleanup_complete']

def finish_result(result,out,parent,before,contexts,pdg):
    try:
        helpers.preserve(result,parent,before,contexts,pdg)
    except BaseException as error:
        FAILED_ROOTS.append(error)
        try:result.update(complete=False,preservation_error_type=type(error).__name__)
        except BaseException:pass
    try:
        result['failed_roots_remaining']=len(FAILED_ROOTS);result['emergency_exit_required']=bool(FAILED_ROOTS)
        if FAILED_ROOTS:result['complete']=False
        (out/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    except BaseException as error:
        FAILED_ROOTS.append(error)
        try:result.update(complete=False,reporting_error_type=type(error).__name__)
        except BaseException:pass
    return not FAILED_ROOTS

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=Path(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text());result={'complete':False,'measurement_only':True,'observations':[],'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limits':['One real public constructor attempt with owned valid loop/binary pipe/Protocol defaults; no pipe method or arbitrary argument-domain proof.','Failed-receiver local cleanup is not initialization or method usage. Metadata and synthetic controls earn no owner credit.','Known effective loop.close may leave is_closed false; no flag repair, isolated child exit disposes remaining native internals.','Any rooted refusal/helper/retained-receiver failure forces a failed report and emergency process exit, never owner admission.','Immediate obj children and named PDG contexts only, not whole scene.']};parent=before=contexts=pdg=None
    def deadline(signum,frame):raise TimeoutError('Write-pipe constructor measurement deadline')
    signal.signal(signal.SIGALRM,deadline)
    try:
        signal.alarm(90)
        import hou,pdg
        module=hou.webServer.haio;assert type(module)is types.ModuleType and module is sys.modules['haio']
        for name,expected in plan['providers'].items():
            actual=Path(vars(sys.modules[name])['__file__']).resolve();row={'path':str(actual),'sha256':hashlib.sha256(actual.read_bytes()).hexdigest()};result.setdefault('actual_providers',{})[name]=row;assert row==expected
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]and not hou.isUIAvailable();result.update(affinity=[2,3],runtime_version=hou.applicationVersionString());parent=hou.node('/obj');before=tuple(parent.children());contexts=tuple(sorted(pdg.GraphContext.names()));bindings=precheck(module,Path(plan['providers']['haio']['path']),result);pipe_case(module,result,bindings);result['complete']=True
    except BaseException as error:
        FAILED_ROOTS.append(error)
        try:result.update(complete=False,fatal_type=type(error).__name__,failed_roots_remaining=len(FAILED_ROOTS))
        except BaseException:pass
    finally:
        signal.alarm(0)
        try:
            finish_result(result,out,parent,before,contexts,pdg)
        finally:
            if FAILED_ROOTS:os._exit(1)
    if not result['complete']:sys.exit(1)
if __name__=='__main__':main()
