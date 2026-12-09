"""Two public geometry matrix transform owners on three fresh detached fixtures."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':0,'target_owners_expected':0}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned callback metadata deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(90)
    try:
        for path,digest in plan['input_files'].items():assert sha(path)==digest,path
        assert sha(__file__)==plan['child_sha256']
        assert sorted(os.sched_getaffinity(0))==[2,3]
        result['forbidden_process_attempts']=[]
        def no_process(event,args):
            if event in {'subprocess.Popen','os.system','os.fork','os.forkpty','os.posix_spawn','os.exec'}:
                result['forbidden_process_attempts'].append(event);raise RuntimeError('Nested process forbidden')
        sys.addaudithook(no_process)
        import hou,_hou,pdg,_pdg
        for name,module in [('hou',hou),('_hou',_hou),('_pdg',_pdg)]:
            path=Path(module.__file__).resolve();actual={'path':str(path),'sha256':sha(path)};result['actual_providers'][name]=actual;assert actual==plan['providers'][name]
        assert hou.applicationVersion()==(22,0,508);result['runtime_version']=hou.applicationVersionString()
        helper=Path(plan['code_helper']['path']);assert sha(helper)==plan['code_helper']['sha256'];tree=ast.parse(helper.read_text());namespace={'types':types,'struct':struct,'json':json}
        namespace['CODE_FIELDS']=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='CODE_FIELDS'for t in n.targets)))
        functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('code_value','code_snapshot')];assert len(functions)==2;exec(compile(ast.Module(body=functions,type_ignores=[]),str(helper),'exec'),namespace);snapshot=namespace['code_snapshot']
        source=Path(plan['providers']['hou']['path']);reference=compile(source.read_text(),str(source),'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize);class_codes={x.co_name:x for x in reference.co_consts if type(x)is types.CodeType}
        expected=next(x for x in reference.co_consts if type(x)is types.CodeType and x.co_name=='__extendHOMWithDSOCode');actual=vars(hou)['__extendHOMWithDSOCode'];native=vars(_hou)['__extendHOMWithDSOCode']
        checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__ is None and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(native)is types.BuiltinFunctionType and native.__module__=='_hou'and native.__name__=='__extendHOMWithDSOCode'};result['source_bindings']['__extendHOMWithDSOCode']=checks;assert all(checks.values())
        # Only inspect the already completed normal import. Never call the hook.
        import ctypes, _ctypes
        result['ctypes_provider']={'path':str(Path(ctypes.__file__).resolve()),'sha256':sha(Path(ctypes.__file__).resolve())};assert result['ctypes_provider']==plan['ctypes_provider']
        result['native_ctypes_provider']={'path':str(Path(_ctypes.__file__).resolve()),'sha256':sha(Path(_ctypes.__file__).resolve())};assert result['native_ctypes_provider']==plan['native_ctypes_provider']
        class DlInfo(ctypes.Structure):
            _fields_=[('dli_fname',ctypes.c_char_p),('dli_fbase',ctypes.c_void_p),('dli_sname',ctypes.c_char_p),('dli_saddr',ctypes.c_void_p)]
        assert ctypes.sizeof(ctypes.c_void_p)==8 and ctypes.sizeof(DlInfo)==32
        api=ctypes.CDLL(None)
        dlopen=api.dlopen;dlopen.argtypes=[ctypes.c_char_p,ctypes.c_int];dlopen.restype=ctypes.c_void_p
        dlsym=api.dlsym;dlsym.argtypes=[ctypes.c_void_p,ctypes.c_char_p];dlsym.restype=ctypes.c_void_p
        dlerror=api.dlerror;dlerror.argtypes=[];dlerror.restype=ctypes.c_char_p
        dlclose=api.dlclose;dlclose.argtypes=[ctypes.c_void_p];dlclose.restype=ctypes.c_int
        dladdr=api.dladdr;dladdr.argtypes=[ctypes.c_void_p,ctypes.POINTER(DlInfo)];dladdr.restype=ctypes.c_int
        def provider(address,row):
            row['stage']='dladdr_attempt';info=DlInfo();rc=dladdr(address,ctypes.byref(info));row.update(returncode=rc,stage='dladdr_return_captured')
            if rc:
                filename=info.dli_fname;symbol=info.dli_sname
                row.update(filename_bytes_hex=filename[:4096].hex()if filename is not None else None,filename_byte_length=len(filename)if filename is not None else None,symbol_bytes_hex=symbol[:512].hex()if symbol is not None else None,symbol_byte_length=len(symbol)if symbol is not None else None)
                try:
                    row['path']=filename.decode('utf-8')if filename is not None else None;row['symbol']=symbol.decode('utf-8')if symbol is not None else None;row['stage']='names_decoded'
                    if row['path']:
                        path=Path(row['path']).resolve();row['resolved_path']=str(path);row['stage']='path_resolved';row['sha256']=sha(path)
                    row['stage']='provider_captured'
                except BaseException as error:
                    row['error_type']=type(error).__name__;row['stage']='provider_validation_failed';raise
            return row
        result['loader_api_providers']={}
        for name,fn in [('dlopen',dlopen),('dlsym',dlsym),('dlerror',dlerror),('dlclose',dlclose),('dladdr',dladdr)]:
            row={};result['loader_api_providers'][name]=row;provider(ctypes.cast(fn,ctypes.c_void_p).value,row);assert row.get('sha256')in plan['allowed_loader_provider_hashes']
        assert os.RTLD_NOLOAD==4 and os.RTLD_LAZY==1 and os.RTLD_LOCAL==0
        mode=os.RTLD_NOLOAD|os.RTLD_LAZY;assert mode==5
        result['lookup_flags']={'NOLOAD':4,'LAZY':1,'combined':mode,'GLOBAL':False,'NOW':False,'NODELETE':False}
        def filemaps():return sorted(line for line in Path('/proc/self/maps').read_text().splitlines()if len(line.split(None,5))==6 and line.split(None,5)[5].startswith('/'))
        def error():
            value=dlerror();return value.decode('utf-8',errors='replace')if value is not None else None
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        result['file_maps_before']=filemaps();rows=[];result['callback_lookups']=rows
        try:
            for candidate in plan['candidate_files']:
                row={'path':candidate['path'],'sha256':candidate['sha256'],'stage':'no_load_attempt'};rows.append(row);handle=None
                try:
                    error();handle=dlopen(os.fsencode(candidate['path']),mode);row.update(handle_present=bool(handle),open_error=error(),stage='no_load_observed')
                    if handle:
                        error();row['stage']='symbol_lookup_attempt';address=dlsym(handle,b'HOMextendLibrary');lookup_error=error();row.update(symbol_address_nonnull=bool(address),lookup_error=lookup_error,stage='symbol_lookup_observed')
                        if address:
                            row['resolved_provider']={};provider(address,row['resolved_provider'])
                finally:
                    if handle:
                        row['close']={'stage':'attempt'};error();rc=dlclose(handle);row['close'].update(returncode=rc,error=error(),stage='observed')
            result['measurement_complete']=len(rows)==91 and all(row['stage']in ('no_load_observed','symbol_lookup_observed')and (not row['handle_present']or row.get('close',{}).get('returncode')==0)for row in rows)
        finally:
            result['file_maps_after']=filemaps();result['file_maps_preserved']=result['file_maps_before']==result['file_maps_after']
        result['loaded_handles']=sum(row.get('handle_present',False)for row in rows);result['unobserved_absent_handles']=sum(not row.get('handle_present',False)for row in rows)
        result['resolved_nonnull_callbacks']=sum(row.get('symbol_address_nonnull',False)and row.get('lookup_error')is None for row in rows)
        result['callback_invocations']=0;result['hook_invocations']=0;result['dependency_or_namespace_scans']=0
        result['lookup_limit']='dlsym may execute a GNU IFUNC resolver; HOM callback address is never called. Absent handles remain unobserved. This does not reproduce earlier cache lookup history or establish registration/owner/full-inventory closure.'
        assert result['measurement_complete']and result['file_maps_preserved']and not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        if before_scene is not None:
            try:
                result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:result['cleanup']['scene_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_contexts is not None:
            try:
                result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:result['cleanup']['contexts_error_type']=type(error).__name__;errors.append(type(error).__name__)
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(owned_geometries=len(geometries),owned_geometry_clear_errors=errors,alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        result['input_preservation']={path:sha(path)==digest for path,digest in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256']
        result['complete']=result['complete']and not errors and all(result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored'))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Finite loaded callback query failed: '+str(primary))
main()
