"""Capture three shape-library geometry name forms without assuming None acceptance."""
from pathlib import Path
import ast,hashlib,json,math,os,resource,signal,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'historical_native_link_delta':0,'historical_installed_link_delta':0,'target_calls_expected':3,'target_owners_expected':1,'observations':[]}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_environment=None;primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Shape library geometry-name capture exceeded deadline')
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
        for cls in [hou.AgentShapeLibrary,hou.Geometry]:
            assert type(cls)is type and cls.__bases__==(object,) and cls.__new__ is object.__new__ and cls.__getattribute__ is object.__getattribute__
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_environment=dict(os.environ);result['hip_dirty_before']=before_dirty
        source_library=hou.AgentShapeLibrary();assert type(source_library)is hou.AgentShapeLibrary
        geometry=source_library.data();assert type(geometry)is hou.Geometry
        def source_state():
            name=source_library.name();shapes=source_library.shapes();data_ids=geometry.vexAttribDataId()
            assert type(name)is str and type(shapes)is tuple and not shapes
            assert type(data_ids)is tuple and all(type(x)is int for x in data_ids)
            return {'library_name':name,'empty_shapes':True,'geometry_data_ids':list(data_ids)}
        before_source=source_state();new_name='owned_loaded_library'
        result['constructor_setup']={'owned_empty_libraries':1,'geometry_representation_readbacks':1,'source_before':before_source,'setup_owner_credit':0,'readback_owner_credit':0,'preservation_scope':'Empty source name/shapes and conservative geometry data IDs only; not full bytes or identity.'}
        loaded=[]
        for case,args in [('omitted',(geometry,)),('None',(geometry,None)),('string',(geometry,new_name))]:
            row={'owner':'hou.AgentShapeLibrary.__init__','case':case};result['observations'].append(row)
            if case=='string':row['independent_expected_name_if_returned']=new_name
            try:
                library=hou.AgentShapeLibrary(*args)
            except Exception as error:row.update(observed_kind='exception',exception_type=type(error).__name__,exception_text=str(error))
            else:
                loaded.append(library);row.update(observed_kind='return',return_type=type(library).__name__,exact_class=type(library)is hou.AgentShapeLibrary)
                if row['exact_class']:
                    name=library.name();row.update(returned_name=name,returned_name_type=type(name).__name__,name_is_string=type(name)is str)
                    if case=='string':row['matches_independent_name']=type(name)is str and name==new_name
            row['source_after']=source_state();row['source_preserved']=row['source_after']==before_source
            row['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
            if not row['hip_dirty_preserved']or not row['source_preserved']:result['stopped_after_state_change_case']=case;break
        result['all_results_captured']=len(result['observations'])==3
        result['load_controls_passed']=result['all_results_captured']and all(x.get('exact_class',False)and x.get('name_is_string',False)and (x['case']!='string'or x.get('matches_independent_name',False))for x in result['observations']if x['case']in ['omitted','string'])
        result['explicit_None_accepted']=next((x.get('exact_class',False)and x.get('name_is_string',False)for x in result['observations']if x['case']=='None'),False)
        result['owned_source_preserved']=source_state()==before_source
        result['diagnostic_limit']='Three geometry constructor forms using the documented representation of an owned empty library. Explicit string name has an independent literal oracle; omitted/None names are observations with no inherited-name assumption. Source empty name/shapes and conservative geometry data IDs preservation is not full byte/identity or crowd proof. Target refusal may complete the diagnostic; it does not justify widening. Setup/readbacks add no owner credit. No files, mutators, nodes, cooks or runtime expansion.'
        assert result['all_results_captured']and result['owned_source_preserved']and all(x['source_preserved']and x['hip_dirty_preserved']for x in result['observations'])and not result['forbidden_process_attempts'];result['complete']=True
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
    if not result['complete']:raise RuntimeError('Shape library geometry-name diagnostic failed: '+str(primary))
main()
