"""Compare one public public log-file serializer input on owned paths."""
from pathlib import Path
import ast,hashlib,inspect,json,math,os,resource,signal,stat,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'historical_native_link_delta':0,'historical_installed_link_delta':0,'target_calls_expected':3,'target_owners_expected':1,'observations':[]}
    entry=None;values=None;output_directory=None;output_directory_owned=False;owned_paths=[]
    result.update(setup_constructor_calls=0,support_getter_calls=0,target_calls=0,owned_outputs_cleanup=[])
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_environment=None;primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Log file sequence diagnostic exceeded deadline')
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
        for row in plan['binding_methods']:
            name=row['method'];class_name=row['class']
            if row.get('binding_kind')=='final_builtin':
                actual=vars(hou)[name];native=getattr(_hou,name)
                startup=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='__finishImport')
                registration=any(isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets) and isinstance(n.value,ast.Attribute) and isinstance(n.value.value,ast.Name) and n.value.value.id=='_hou' and n.value.attr==name for n in ast.walk(startup))
                checks={'exact_final_builtin_identity':actual is native,'builtin_type':type(actual)is types.BuiltinFunctionType,'extension_module':actual.__module__=='_hou','registered_name':actual.__name__==name,'primary_startup_registration':registration}
            else:
                if class_name is None:
                    expected=class_codes[name];actual=vars(hou)[name];native_name=name
                else:
                    cls=class_codes[class_name];expected=next(x for x in cls.co_consts if type(x)is types.CodeType and x.co_name==name)
                    namespace=getattr(hou,class_name)
                    if row.get('singleton'):
                        bound=getattr(namespace,name);actual=vars(type(namespace))[name]
                        assert type(bound)is types.MethodType and bound.__self__ is namespace and bound.__func__ is actual
                    else:actual=vars(namespace)[name]
                    native_name=row.get('native_target',class_name+'_'+name)
                native=getattr(_hou,native_name)
                checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if 'expected_defaults'in row else None)and actual.__kwdefaults__ is None and (actual.__defaults__ is None or all(type(a)is type(b) for a,b in zip(actual.__defaults__,row['expected_defaults']))),'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(native)is types.BuiltinFunctionType and native.__module__=='_hou'and native.__name__==native_name}
            result['source_bindings'][(class_name+'.'if class_name else '')+name]=checks;assert all(checks.values()),name
            if name=='__init__':
                initializer=getattr(_hou,class_name+'_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==class_name+'_swiginit';result['source_bindings'][class_name+'_swiginit']={'builtin_target':valid};assert valid
            if name=='__init__':
                initializer=getattr(_hou,class_name+'_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==class_name+'_swiginit';result['source_bindings'][class_name+'_swiginit']={'builtin_target':valid};assert valid
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_environment=dict(os.environ);result['hip_dirty_before']=before_dirty
        public_alias=inspect.getattr_static(hou.logging,'LogEntry')
        cls=hou._logging_LogEntry
        alias_checks={'exact_public_class':public_alias is cls,'exact_type':type(cls)is type,'bases':cls.__bases__==(object,),'object_new':cls.__new__ is object.__new__,'object_getattribute':cls.__getattribute__ is object.__getattribute__}
        result['public_alias_guard']=alias_checks;assert all(alias_checks.values())
        destroy=vars(cls)['__swig_destroy__'];valid=destroy is _hou.delete__logging_LogEntry and type(destroy)is types.BuiltinFunctionType and destroy.__module__=='_hou'
        result['source_bindings']['_logging_LogEntry.__swig_destroy__']={'builtin_target':valid};assert valid
        fixture={'message':'bounded-sequence-entry','source':'bounded-sequence-source','time':1.25}
        result['setup_constructor_calls']+=1
        entry=public_alias(message=fixture['message'],source=fixture['source'],source_context='bounded-sequence-context',severity=None,verbosity=0,time=fixture['time'],thread_id=0,has_external_info=False,external_host_name=None,external_identifier=None,external_command_line=None,external_process_id=0)
        assert type(entry)is public_alias
        def entry_state():
            result['support_getter_calls']+=1;message=entry.message()
            result['support_getter_calls']+=1;source_value=entry.source()
            result['support_getter_calls']+=1;time_value=entry.time()
            assert type(message)is str and type(source_value)is str and type(time_value)is float and math.isfinite(time_value)
            return {'message':message,'source':source_value,'time':time_value}
        baseline=entry_state();assert baseline==fixture;result['entry_baseline']=baseline
        output_directory=root/'log-serializer-output';output_directory.mkdir(mode=0o700);output_directory_owned=True
        assert output_directory.resolve()==output_directory and stat.S_ISDIR(output_directory.lstat().st_mode)and not output_directory.is_symlink()
        owned_paths=[output_directory/(name+'.json')for name in ('list-control','tuple-control','generator')]
        assert all(path.is_absolute()and path.parent==output_directory for path in owned_paths)
        def absent(path):
            try:path.lstat()
            except FileNotFoundError:return True
            return False
        def file_state(path):
            if absent(path):return {'present':False}
            meta=path.lstat();assert stat.S_ISREG(meta.st_mode)and meta.st_nlink==1 and meta.st_uid==os.getuid()and meta.st_size<=65536 and path.resolve().parent==output_directory
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
            with os.fdopen(fd,'rb')as stream:
                actual=os.fstat(stream.fileno());assert stat.S_ISREG(actual.st_mode)and actual.st_size<=65536 and(actual.st_dev,actual.st_ino)==(meta.st_dev,meta.st_ino)
                data=stream.read(65537);assert len(data)<=65536
            parsed=json.loads(data.decode('utf-8'))
            return {'present':True,'regular_nonsymlink':True,'bounded_bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'json_parsed':True,'observed_json_top_level_type':type(parsed).__name__}
        def generator_state(value):
            frame=value.gi_frame
            return {'exact_generator':type(value)is types.GeneratorType,'frame_closed':frame is None,'suspended':value.gi_suspended,'running':value.gi_running,'frame_offset':None if frame is None else frame.f_lasti}
        owner='hou.logging.saveLogsToFile'
        for case,path in zip(['list_control','tuple_control','generator'],owned_paths):
            values=[entry]if case=='list_control'else(entry,)if case=='tuple_control'else(v for v in (entry,))
            row={'owner':owner,'case':case,'input_type':type(values).__name__,'owned_output_basename':path.name};result['observations'].append(row)
            assert absent(path);row['output_absent_before']=True
            if type(values)is types.GeneratorType:row['generator_before']=generator_state(values)
            result['target_calls']+=1
            try:value=hou.logging.saveLogsToFile(values,str(path))
            except Exception as error:row.update(observed_kind='exception',exception_type=type(error).__name__,exact_TypeError=type(error)is TypeError,exception_text=str(error))
            else:row.update(observed_kind='return',return_type=type(value).__name__,exact_None=value is None)
            if type(values)is types.GeneratorType:row['generator_after']=generator_state(values)
            # Target outcome and generator state precede every supporting read.
            row['file_after']=file_state(path)
            row['entry_after']=entry_state();row['entry_fields_preserved']=row['entry_after']==baseline
            row['input_identity_preserved']=(len(values)==1 and values[0]is entry)if type(values)in(list,tuple)else True
            row['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
            if row['observed_kind']=='return':row['result_shape_passed']=row['exact_None']and row['file_after']['present']and row['file_after']['json_parsed']
        observations=result['observations'];controls=all(x['observed_kind']=='return'and x.get('result_shape_passed',False)and x['entry_fields_preserved']and x['input_identity_preserved']and x['hip_dirty_preserved']for x in observations[:2]);g=observations[2]
        accepted=g['observed_kind']=='return'and g.get('result_shape_passed',False)and g['entry_fields_preserved']and g['hip_dirty_preserved']and g['generator_after']['frame_closed']
        exact_conversion=g['observed_kind']=='exception'and g.get('exact_TypeError',False)and all(text in g.get('exception_text','')for text in ['logging_saveLogsToFile','argument 2','std::vector','HOM_logging_LogEntry'])
        refused=exact_conversion and g['entry_fields_preserved']and g['hip_dirty_preserved']and g['generator_before']==g['generator_after']and not g['file_after']['present']
        result['owner_results']=[{'owner':owner,'sequence_controls_passed':controls,'generator_accepted':accepted,'exact_selected_conversion_TypeError':exact_conversion,'generator_refused_unconsumed':refused,'diagnostic_conclusive':controls and(accepted or refused)}]
        result['all_results_captured']=len(observations)==3
        result['diagnostic_conclusive']=result['owner_results'][0]['diagnostic_conclusive']
        result['diagnostic_limit']='One public file serializer: three save calls using list/tuple/fresh generator of one owned fixed LogEntry; one setup constructor and twelve message/source/time support getters. Three initially absent paths under one freshly owned private directory, bounded regular nonsymlink UTF8 JSON readback only, no schema or fidelity assertion. Finally remove all owned outputs/partial files and directory. Exact public alias and used wrappers guarded. No log submission/source/sink/configuration/UI mutation; only three entry fields inspected, not full identity or global logging state. Support earns no extra owner credit. At most one existing input precision, zero new166; full inventory open.'
        assert result['all_results_captured']and not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        entry=None;values=None
        for path in owned_paths:
            cleanup={'basename':path.name,'absent_after':False}
            try:
                try:meta=path.lstat()
                except FileNotFoundError:cleanup.update(existed=False,absent_after=True)
                else:
                    cleanup['existed']=True
                    assert output_directory_owned and path.parent==output_directory and stat.S_ISREG(meta.st_mode)and meta.st_nlink==1 and not path.is_symlink()
                    path.unlink()
                    try:path.lstat()
                    except FileNotFoundError:cleanup['absent_after']=True
                    else:raise RuntimeError('OwnedOutputStillPresent')
            except BaseException as error:cleanup['error_type']=type(error).__name__;errors.append('OwnedOutputCleanupError')
            result['owned_outputs_cleanup'].append(cleanup)
        if output_directory_owned:
            try:
                output_directory.rmdir();result['owned_output_directory_removed']=not output_directory.exists()
                if not result['owned_output_directory_removed']:errors.append('OwnedOutputDirectoryStillPresent')
            except BaseException as error:result['owned_output_directory_cleanup_error_type']=type(error).__name__;errors.append('OwnedOutputDirectoryCleanupError')
        if before_environment is not None:
            result['cleanup']['environment_unchanged']=dict(os.environ)==before_environment
            if not result['cleanup']['environment_unchanged']:errors.append('EnvironmentChanged')
        try:
            if before_dirty is not None:
                result['hip_dirty_after']=hou.hipFile.hasUnsavedChanges();result['hip_dirty_preserved']=result['hip_dirty_after']==before_dirty
                if not result['hip_dirty_preserved']:errors.append('HipDirtyChanged')
        except BaseException as error:errors.append(type(error).__name__)
        if before_scene is not None:
            try:result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:errors.append(type(error).__name__)
        if before_contexts is not None:
            try:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:errors.append(type(error).__name__)
        try:
            signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        except BaseException as error:errors.append(type(error).__name__)
        result['input_preservation']={}
        for path,digest in plan['input_files'].items():
            item={'expected_sha256':digest,'passed':False};result['input_preservation'][path]=item
            try:item['observed_sha256']=sha(path);item['passed']=item['observed_sha256']==digest
            except BaseException as error:item['error_type']=type(error).__name__
        for label,path,digest in [('exercise',Path(__file__),result['exercise_sha256']),('plan',planfile,result['plan_sha256'])]:
            try:result[label+'_unchanged']=sha(path)==digest
            except BaseException as error:result[label+'_unchanged']=False;result[label+'_custody_error_type']=type(error).__name__
        result['cleanup']['errors']=errors
        result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result.get('exercise_unchanged')and result.get('plan_unchanged')and all(result['cleanup'].get(k,False)for k in ('environment_unchanged','scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored')))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Log file sequence diagnostic failed: '+str(primary))
main()
