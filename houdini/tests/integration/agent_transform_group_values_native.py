"""Capture four owned transform-group getters against independent input literals."""
from pathlib import Path
import ast,hashlib,json,math,os,resource,signal,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'historical_native_link_delta':0,'historical_installed_link_delta':0,'target_calls_expected':4,'target_owners_expected':4,'observations':[]}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_environment=None;primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Transform-group getter capture exceeded deadline')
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
        for cls in [hou.AgentRig,hou.AgentTransformGroup]:
            assert type(cls)is type and cls.__bases__==(object,) and cls.__new__ is object.__new__ and cls.__getattribute__ is object.__getattribute__
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_environment=dict(os.environ);result['hip_dirty_before']=before_dirty
        names=['a','b','c'];hierarchy=[[1,2],[],[]];transforms=[1,2];weights=[0.25,0.75];channels=[]
        rig_name='owned_group_rig';group_name='owned_transform_group'
        def inputs():return (tuple(names),tuple(tuple(x)for x in hierarchy),tuple(transforms),tuple(weights),tuple(channels))
        before_inputs=inputs();rig=hou.AgentRig(rig_name,names,hierarchy);assert type(rig)is hou.AgentRig
        def rig_state():
            name=rig.name();count=rig.transformCount();assert type(name)is str and type(count)is int
            return {'name':name,'transform_count':count}
        before_rig=rig_state();assert before_rig=={'name':rig_name,'transform_count':3}
        group=hou.AgentTransformGroup(group_name,transforms,rig,weights,channels);assert type(group)is hou.AgentTransformGroup
        assert rig_state()==before_rig and inputs()==before_inputs
        result['constructor_setup']={'owned_rigs':1,'owned_groups':1,'rig_name':rig_name,'group_name':group_name,'transform_names':names,'hierarchy':hierarchy,'transforms':transforms,'weights':weights,'channels':channels,'rig_before':before_rig,'setup_owner_credit':0,'readback_owner_credit':0,'preservation_scope':'Owned lists and finite rig name/count only, not full rig/group state or identity.'}
        cases=[('name',group_name,str,None),('transformIndices',tuple(transforms),tuple,int),('weights',tuple(weights),tuple,float),('channelIndices',tuple(channels),tuple,int)]
        for method,expected,container,element in cases:
            row={'owner':'hou.AgentTransformGroup.'+method,'method':method,'expected_owned_value':expected,'expected_container_type':container.__name__,'expected_element_type':None if element is None else element.__name__};result['observations'].append(row)
            try:value=getattr(group,method)()
            except Exception as error:row.update(observed_kind='exception',exception_type=type(error).__name__,exception_text=str(error),matches_owned_contract=False)
            else:
                row.update(observed_kind='return',returned_value=value,return_type=type(value).__name__,exact_container_type=type(value)is container)
                row['element_types']=None if element is None else [type(x).__name__ for x in value]if type(value)is tuple else None
                row['matches_owned_contract']=type(value)is container and value==expected and (element is None or all(type(x)is element for x in value))
            row['rig_after']=rig_state();row['rig_preserved']=row['rig_after']==before_rig;row['owned_input_lists_preserved']=inputs()==before_inputs;row['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
            if not row['rig_preserved']or not row['owned_input_lists_preserved']or not row['hip_dirty_preserved']:result['stopped_after_state_change_method']=method;break
        result['all_results_captured']=len(result['observations'])==4
        result['owned_input_lists_preserved']=inputs()==before_inputs;result['owned_rig_preserved']=rig_state()==before_rig
        result['diagnostic_limit']='Four getter calls on one owned in-memory transform group: string name, two int transform indices, two exact binary float weights and an empty channel tuple. Empty channels prove only empty container, not nonempty element behavior. Owned lists and rig name/count preservation do not prove full rig/group state, identity or crowd behavior. Constructors/support readbacks add no owner credit. No files, nodes, cooks, mutators, channel creation, malformed native inputs or runtime expansion.'
        assert result['all_results_captured']and all(x['matches_owned_contract']and x['rig_preserved']and x['owned_input_lists_preserved']and x['hip_dirty_preserved']for x in result['observations'])and result['owned_input_lists_preserved']and result['owned_rig_preserved']and not result['forbidden_process_attempts'];result['complete']=True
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
    if not result['complete']:raise RuntimeError('Transform-group getter diagnostic failed: '+str(primary))
main()
