"""Capture metadata object control and explicit None setter before support readback."""
from pathlib import Path
import ast,hashlib,json,math,os,resource,signal,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'historical_native_link_delta':0,'historical_installed_link_delta':0,'target_calls_expected':2,'target_owners_expected':1,'observations':[]}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_environment=None;primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Agent metadata setter capture exceeded deadline')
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
        for cls in [hou.AgentRig,hou.AgentShapeLibrary,hou.AgentDefinition,hou.AgentMetadata]:
            assert type(cls)is type and cls.__bases__==(object,) and cls.__new__ is object.__new__ and cls.__getattribute__ is object.__getattribute__
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_environment=dict(os.environ);result['hip_dirty_before']=before_dirty
        names=['a','b','c'];hierarchy=[[1,2],[],[]];payload={'owned_marker':17}
        rig=hou.AgentRig('owned_metadata_rig',names,hierarchy);library=hou.AgentShapeLibrary();definition=hou.AgentDefinition(rig,library);metadata=hou.AgentMetadata(payload)
        assert type(rig)is hou.AgentRig and type(library)is hou.AgentShapeLibrary and type(definition)is hou.AgentDefinition and type(metadata)is hou.AgentMetadata
        def preserved_state():
            rig_name=rig.name();count=rig.transformCount();lib_name=library.name();shapes=library.shapes();data=metadata.data()
            assert type(rig_name)is str and type(count)is int and type(lib_name)is str and type(shapes)is tuple and type(data)is dict and type(data.get('owned_marker'))is int
            return {'rig_name':rig_name,'transform_count':count,'library_name':lib_name,'shape_count':len(shapes),'source_metadata':data,'names':list(names),'hierarchy':[list(x)for x in hierarchy],'payload':dict(payload)}
        before=preserved_state();assert before=={'rig_name':'owned_metadata_rig','transform_count':3,'library_name':'','shape_count':0,'source_metadata':{'owned_marker':17},'names':['a','b','c'],'hierarchy':[[1,2],[],[]],'payload':{'owned_marker':17}}
        result['constructor_setup']={'owned_rigs':1,'owned_libraries':1,'owned_definitions':1,'owned_metadata_objects':1,'finite_support_state_before':before,'setup_owner_credit':0,'readback_owner_credit':0}
        def target(case,argument):
            row={'owner':'hou.AgentDefinition.setMetadata','case':case};result['observations'].append(row)
            try:value=definition.setMetadata(argument)
            except Exception as error:row.update(observed_kind='exception',exception_type=type(error).__name__,exception_text=str(error))
            else:row.update(observed_kind='return',return_type=type(value).__name__,returned_None=value is None)
            return row
        def readback(row):
            value=definition.metadata();row['metadata_return_is_None']=value is None;row['metadata_return_type']=type(value).__name__
            if value is not None:
                assert type(value)is hou.AgentMetadata
                data=value.data();row['metadata_data']=data;row['exact_marker_type']=type(data)is dict and type(data.get('owned_marker'))is int
            row['support_state_after']=preserved_state();row['finite_support_preserved']=row['support_state_after']==before;row['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
            assert row['finite_support_preserved']and row['hip_dirty_preserved']
        control=target('metadata_object_control',metadata);readback(control)
        result['metadata_object_control_passed']=control['observed_kind']=='return'and control['returned_None']and not control['metadata_return_is_None']and control['metadata_data']=={'owned_marker':17}and control['exact_marker_type']
        assert result['metadata_object_control_passed']
        nullable=target('explicit_None',None);readback(nullable)
        result['explicit_None_clears_metadata']=nullable['observed_kind']=='return'and nullable['returned_None']and nullable['metadata_return_is_None']
        result['explicit_None_refused_with_marker_preserved']=nullable['observed_kind']=='exception'and not nullable['metadata_return_is_None']and nullable['metadata_data']=={'owned_marker':17}and nullable['exact_marker_type']
        result['all_results_captured']=len(result['observations'])==2
        result['diagnostic_limit']='Two setter calls on one owned modifiable in-memory definition: AgentMetadata object control then explicit None. Capture return/exception before getter/data readback. Nullable annotation justified only by successful control and normal None setter return followed by exact None getter. Refusal is diagnostic evidence, not an annotation correction. Finite rig name/count, empty library name/shape count, source metadata dictionary and input lists preserved; no full state/identity/crowd claim. Constructors/getters/data/support add zero owner credit. No files, nodes, cooks, external objects, malformed pointer objects or retry/setup alteration.'
        assert result['all_results_captured']and (result['explicit_None_clears_metadata']or result['explicit_None_refused_with_marker_preserved'])and not result['forbidden_process_attempts'];result['complete']=True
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
    if not result['complete']:raise RuntimeError('Agent metadata setter diagnostic failed: '+str(primary))
main()
