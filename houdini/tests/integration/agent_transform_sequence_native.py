"""Compare four exact matrix-sequence arguments with finite owned inputs."""
from pathlib import Path
import ast,hashlib,json,math,os,resource,signal,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'historical_native_link_delta':0,'historical_installed_link_delta':0,'target_calls_expected':12,'target_owners_expected':4,'observations':[]}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_environment=None;primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Agent transform sequence diagnostic exceeded deadline')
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
        for cls in [hou.AgentRig,hou.Matrix4]:
            assert type(cls)is type and cls.__bases__==(object,) and cls.__new__ is object.__new__ and cls.__getattribute__ is object.__getattribute__
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_environment=dict(os.environ);result['hip_dirty_before']=before_dirty
        names=['root'];hierarchy=[[]];identity=(1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.)
        rig=hou.AgentRig('owned_transform_sequence_rig',names,hierarchy)
        matrix=hou.Matrix4(identity);matrices=[matrix];weights=[1.]
        assert type(rig)is hou.AgentRig and type(matrix)is hou.Matrix4
        def matrix_values(value):
            assert type(value)is hou.Matrix4
            components=value.asTuple();assert type(components)is tuple and len(components)==16 and all(type(x)is float and math.isfinite(x)for x in components)
            return list(components)
        def support_state(include_rest):
            rig_name=rig.name();count=rig.transformCount()
            assert type(rig_name)is str and type(count)is int
            state={'rig_name':rig_name,'transform_count':count,'input_matrix':matrix_values(matrix),'names':list(names),'hierarchy':[list(x)for x in hierarchy],'weights':list(weights)}
            if include_rest:state.update(rest_local=matrix_values(rig.restLocalTransform(0)),rest_world=matrix_values(rig.restWorldTransform(0)))
            return state
        expected={'rig_name':'owned_transform_sequence_rig','transform_count':1,'input_matrix':list(identity),'names':['root'],'hierarchy':[[]],'weights':[1.]}
        before=support_state(False);assert before==expected
        expected_rest={**expected,'rest_local':list(identity),'rest_world':list(identity)}
        result['constructor_setup']={'owned_rigs':1,'owned_matrices':1,'finite_support_state_before':before,'setup_owner_credit':0,'readback_owner_credit':0,'rest_initialization':'First selected setter list control establishes rest transforms; initial constructor rest values are not assumed.'}
        def generator_state(value):
            frame=value.gi_frame
            return {'exact_generator':type(value)is types.GeneratorType,'frame_closed':frame is None,'suspended':value.gi_suspended,'running':value.gi_running,'frame_offset':None if frame is None else frame.f_lasti}
        targets=[('hou.AgentRig.setRestLocalTransforms',lambda x:rig.setRestLocalTransforms(x),'none'),('hou.crowds.computeLocalTransforms',lambda x:hou.crowds.computeLocalTransforms(rig,x),'tuple'),('hou.crowds.computeWorldTransforms',lambda x:hou.crowds.computeWorldTransforms(rig,x),'tuple'),('hou.hmath.slerpTransforms',lambda x:hou.hmath.slerpTransforms(x,weights),'matrix')]
        result['owner_results']=[]
        for owner,call,result_kind in targets:
            observations=[]
            for case in ['list_control','tuple_control','generator']:
                xforms=matrices if case=='list_control' else tuple(matrices) if case=='tuple_control' else (value for value in matrices)
                row={'owner':owner,'case':case,'input_type':type(xforms).__name__};result['observations'].append(row);observations.append(row)
                if type(xforms)is types.GeneratorType:row['generator_before']=generator_state(xforms)
                try:value=call(xforms)
                except Exception as error:row.update(observed_kind='exception',exception_type=type(error).__name__,exact_TypeError=type(error)is TypeError,exception_text=str(error))
                else:row.update(observed_kind='return',return_type=type(value).__name__,exact_None=value is None,exact_Matrix4=type(value)is hou.Matrix4,exact_tuple=type(value)is tuple)
                # Capture target outcome and generator state before result/support readback.
                if type(xforms)is types.GeneratorType:row['generator_after']=generator_state(xforms)
                if owner=='hou.AgentRig.setRestLocalTransforms' and case=='list_control':
                    assert row['observed_kind']=='return' and row.get('exact_None',False),'Rest initialization did not return normally; retain outcome and stop before any rest readback or further targets.'
                if row['observed_kind']=='return':
                    if result_kind=='none':row['result_shape_and_components_passed']=value is None
                    elif result_kind=='matrix':
                        row['components']=matrix_values(value) if type(value)is hou.Matrix4 else None
                        row['result_shape_and_components_passed']=row['components']==list(identity)
                    else:
                        row['components']=[matrix_values(v)for v in value] if type(value)is tuple and len(value)==1 and all(type(v)is hou.Matrix4 for v in value) else None
                        row['result_shape_and_components_passed']=row['components']==[list(identity)]
                row['support_state_after']=support_state(True);row['finite_support_preserved']=row['support_state_after']==expected_rest;row['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
                if owner=='hou.AgentRig.setRestLocalTransforms' and case=='list_control':
                    assert row['observed_kind']=='return'and row['result_shape_and_components_passed']and row['finite_support_preserved'],'Documented setter list control did not establish the fixed owned rig rest state; no fixture fitting or retry.'
            controls=all(x['observed_kind']=='return'and x.get('result_shape_and_components_passed')and x['finite_support_preserved']and x['hip_dirty_preserved']for x in observations[:2]);g=observations[2]
            accepted=g['observed_kind']=='return'and g.get('result_shape_and_components_passed',False)and g['finite_support_preserved']and g['generator_after']['frame_closed']
            refused=g['observed_kind']=='exception'and g.get('exact_TypeError',False)and g['finite_support_preserved']and g['generator_after']==g['generator_before']
            result['owner_results'].append({'owner':owner,'sequence_controls_passed':controls,'generator_accepted':accepted,'generator_refused_unconsumed':refused,'diagnostic_conclusive':controls and (accepted or refused)})
        result['all_results_captured']=len(result['observations'])==12 and len(result['owner_results'])==4
        result['diagnostic_conclusive']=all(x['diagnostic_conclusive']for x in result['owner_results'])
        result['diagnostic_limit']='Four independently judged public matrix arguments: one owned rig/root and explicit identity Matrix4, list/tuple controls/fresh generator each. Setter list control initializes rest state; no claim about constructor default rest values. Every target outcome and generator state captured before result/support readback. Exact identity component comparisons establish finite acceptance only, not nontrivial transforms/interpolation/general iterable support. At most four existing-parameter corrections require separate installed counterexamples;0new typing/166cumulative. hmath prior selector evidence remains independent/already linked; at most3first usage links. Two setup constructors/support readbacks earn0owner credit. No files/nodes/cooks/external rigs/UI/full state or identity claim.'
        assert result['all_results_captured']and not result['forbidden_process_attempts'];result['complete']=True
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
    if not result['complete']:raise RuntimeError('Agent transform sequence diagnostic failed: '+str(primary))
main()
