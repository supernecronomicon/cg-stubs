"""Capture three owned AgentClip copy-name forms without assuming None acceptance."""
from pathlib import Path
import ast,hashlib,json,math,os,resource,signal,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'historical_native_link_delta':0,'historical_installed_link_delta':0,'target_calls_expected':3,'target_owners_expected':1,'observations':[]}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_environment=None;primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Agent clip copy-name capture exceeded deadline')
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
                    cls=class_codes[class_name];expected=next(x for x in cls.co_consts if type(x)is types.CodeType and x.co_name==name);actual=vars(getattr(hou,class_name))[name];native_name=row.get('native_target',class_name+'_'+name)
                native=getattr(_hou,native_name)
                checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if 'expected_defaults'in row else None)and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(native)is types.BuiltinFunctionType and native.__module__=='_hou'and native.__name__==native_name}
            result['source_bindings'][(class_name+'.'if class_name else '')+name]=checks;assert all(checks.values()),name
            if name=='__init__':
                initializer=getattr(_hou,class_name+'_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==class_name+'_swiginit';result['source_bindings'][class_name+'_swiginit']={'builtin_target':valid};assert valid
        for cls in [hou.AgentRig,hou.AgentClip]:
            assert type(cls)is type and cls.__bases__==(object,) and cls.__new__ is object.__new__ and cls.__getattribute__ is object.__getattribute__
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_environment=dict(os.environ);result['hip_dirty_before']=before_dirty
        names=['a','b','c'];hierarchy=[[1,2],[],[]];owned_inputs=(tuple(names),tuple(tuple(x)for x in hierarchy));source_name='owned_source_clip';new_name='owned_copy_clip';sample_count=2
        rig=hou.AgentRig('owned_copy_rig',names,hierarchy);source_clip=hou.AgentClip(source_name,rig,sample_count)
        assert type(rig)is hou.AgentRig and type(source_clip)is hou.AgentClip
        def source_state():
            name=source_clip.name();count=source_clip.sampleCount()
            return {'name':name,'name_type':type(name).__name__,'sample_count':count,'sample_count_type':type(count).__name__}
        expected_source={'name':source_name,'name_type':'str','sample_count':sample_count,'sample_count_type':'int'};before_source=source_state();assert before_source==expected_source
        result['constructor_setup']={'owned_rigs':1,'owned_source_clips':1,'transform_names':list(names),'hierarchy':[list(x)for x in hierarchy],'sample_count':sample_count,'source_name':source_name,'setup_owner_credit':0,'readback_owner_credit':0,'source_before':before_source}
        copies=[]
        for case,args,expected_name in [('omitted',(source_clip,rig),source_name),('None',(source_clip,rig,None),source_name),('string',(source_clip,rig,new_name),new_name)]:
            row={'owner':'hou.AgentClip.__init__','case':case,'expected_name_if_returned':expected_name,'expected_sample_count_if_returned':sample_count};result['observations'].append(row)
            try:
                copy=hou.AgentClip(*args)
            except Exception as error:row.update(observed_kind='exception',exception_type=type(error).__name__,exception_text=str(error))
            else:
                copies.append(copy);row.update(observed_kind='return',return_type=type(copy).__name__,exact_class=type(copy)is hou.AgentClip)
                if row['exact_class']:
                    returned_name=copy.name();returned_count=copy.sampleCount();row.update(returned_name=returned_name,returned_name_type=type(returned_name).__name__,returned_sample_count=returned_count,returned_sample_count_type=type(returned_count).__name__,matches_owned_name_and_sample_count=type(returned_name)is str and type(returned_count)is int and returned_name==expected_name and returned_count==sample_count)
            row['source_after']=source_state();row['source_preserved']=row['source_after']==before_source
            row['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
            if not row['hip_dirty_preserved']or not row['source_preserved']:result['stopped_after_state_change_case']=case;break
        result['all_results_captured']=len(result['observations'])==3
        result['copy_controls_passed']=result['all_results_captured']and all(x.get('matches_owned_name_and_sample_count',False)for x in result['observations']if x['case']in ['omitted','string'])
        result['explicit_None_accepted']=next((x.get('matches_owned_name_and_sample_count',False)for x in result['observations']if x['case']=='None'),False)
        result['owned_input_lists_preserved']=owned_inputs==(tuple(names),tuple(tuple(x)for x in hierarchy))
        result['owned_source_preserved']=source_state()==before_source
        result['diagnostic_limit']='Exactly three copy constructor forms on one owned three-transform rig and two-sample empty source clip. Readbacks compare names/sample counts against owned literals, not full clip identity, transform values, rig-data preservation or crowd behavior. Explicit None may be refused without diagnostic failure; capture raw return/exception first. Setup and readback calls earn no additional owner credit. No file, CHOP, USD, node, cook, mutation, malformed native argument or runtime expansion.'
        assert result['all_results_captured']and result['copy_controls_passed']and result['owned_input_lists_preserved']and result['owned_source_preserved']and all(x['source_preserved']and x['hip_dirty_preserved']for x in result['observations'])and not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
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
    if not result['complete']:raise RuntimeError('Agent clip copy-name diagnostic failed: '+str(primary))
main()
