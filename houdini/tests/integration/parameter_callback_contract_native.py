"""Observe the exact parameter callback dispatch on one exclusively owned node."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, math, sys, traceback, types, uuid
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':1,'target_owners_expected':1,'observations':[],'callback_overflow':0}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[];owned=None;registered=False;callback=None;before_dirty=None
    def expired(signum,frame):raise TimeoutError('Owned parameter callback diagnostic deadline exceeded')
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
            name=row['method'];class_name=row['class'];cls=class_codes[class_name];expected=next(x for x in cls.co_consts if type(x)is types.CodeType and x.co_name==name);actual=vars(getattr(hou,class_name))[name];native_name=row.get('native_target',class_name+'_'+name);native=getattr(_hou,native_name)
            checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if 'expected_defaults'in row else None)and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(native)is types.BuiltinFunctionType and native.__module__=='_hou'and native.__name__==native_name};result['source_bindings'][class_name+'.'+name]=checks;assert all(checks.values()),name
            if name=='__init__':
                initializer=getattr(_hou,class_name+'_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==class_name+'_swiginit';result['source_bindings'][class_name+'_swiginit']={'builtin_target':valid};assert valid
        companion=Path(plan['companion_set']['path']);assert sha(companion)==plan['companion_set']['sha256'];source_tree=ast.parse(companion.read_text());expected_set=next(n for n in compile(companion.read_text(),str(companion),'exec',dont_inherit=True,optimize=sys.flags.optimize).co_consts if type(n)is types.CodeType and n.co_name=='set');actual_set=vars(hou.ParmTuple)['set']
        checks={'source_code':type(actual_set)is types.FunctionType and snapshot(actual_set.__code__)==snapshot(expected_set),'globals_hou':actual_set.__globals__.get('hou')is hou,'defaults':actual_set.__defaults__==(None,True)and actual_set.__kwdefaults__ is None,'closure':actual_set.__closure__ is None};result['source_bindings']['ParmTuple.set_companion']=checks;assert all(checks.values())
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();result['hip_dirty_before']=before_dirty
        parent=hou.node('/obj');name='typing_parm_callback_'+uuid.uuid4().hex;result['owned_node_name']=name
        assert all(n.name()!=name for n in before_scene)
        owned=parent.createNode('geo',node_name=name,run_init_scripts=False,load_contents=False,exact_type_name=True,force_valid_node_name=False);result['owned_node_path']=owned.path();assert owned.path()=='/obj/'+name and not owned.children()
        group=owned.parmTemplateGroup();template=hou.FloatParmTemplate('typing_callback_value','Owned callback value',1,default_value=(0.0,));group.append(template);owned.setParmTemplateGroup(group,False)
        parameter=owned.parmTuple('typing_callback_value');assert parameter is not None and parameter.name()=='typing_callback_value'and parameter.eval()==(0.0,)
        result['initial_values']=[0.0];phase='registration';capture_failures=[]
        def label(value):return (type(value).__module__+'.'+type(value).__qualname__)[:256]
        def observed(*args,**kwargs):
            if len(result['observations'])>=32:result['callback_overflow']+=1;return None
            row={'phase':phase,'positional_count':len(args),'keyword_count':len(kwargs),'keyword_names':sorted(str(k)[:128]for k in kwargs)[:16],'positional_types':[label(v)for v in args[:8]],'keyword_types':{str(k)[:128]:label(v)for k,v in list(kwargs.items())[:16]}};result['observations'].append(row)
            try:
                values=[('arg'+str(i),v)for i,v in enumerate(args[:8])]+list(kwargs.items())[:16];row['selected_values']={}
                for key,value in values:
                    entry={'type':label(value)};row['selected_values'][str(key)]=entry
                    if isinstance(value,hou.OpNode):entry.update(path=value.path(),owned_node=value.path()==result['owned_node_path'])
                    elif isinstance(value,hou.ParmTuple):entry.update(name=value.name(),path=value.node().path(),owned_parameter=value.name()=='typing_callback_value'and value.node().path()==result['owned_node_path'])
                    elif value is None:entry['is_none']=True
                    elif type(value)is hou.EnumValue:entry['is_ParmTupleChanged']=value==hou.nodeEventType.ParmTupleChanged
                row['captured']=True
            except BaseException as error:
                row['capture_error_type']=type(error).__name__;capture_failures.append(type(error).__name__)
                if not isinstance(error,Exception):raise
            return None
        callback=observed;registered=True;result['registration_return_none']=owned.addParmCallback(callback,['typing_callback_value'])is None
        phase='changed_value';result['before_update_notifications']=len(result['observations']);parameter.set((1.25,));result['updated_values']=list(parameter.eval());assert result['updated_values']==[1.25]
        result['after_update_notifications']=len(result['observations']);result['dispatch_observed']=any(x['phase']=='changed_value'for x in result['observations']);result['capture_failures']=capture_failures
        phase='removal';result['removal_return_none']=owned.removeAllEventCallbacks()is None;registered=False
        result['before_removed_update_notifications']=len(result['observations']);phase='after_removal';parameter.set((2.5,));result['after_removed_values']=list(parameter.eval());result['after_removed_update_notifications']=len(result['observations']);result['removal_verified']=result['before_removed_update_notifications']==result['after_removed_update_notifications'];assert result['after_removed_values']==[2.5]and result['removal_verified']
        result['diagnostic_limit']='One selected parameter change only; absent/different dispatch is a diagnostic negative. No typing correction or first-link credit is admitted by this packet. Full scene-content or dirty-flag restoration is not claimed; isolated child state is discarded after owned-node cleanup.'
        assert not result['forbidden_process_attempts']and not capture_failures and result['callback_overflow']==0
        result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        if owned is not None:
            if registered:
                try:owned.removeAllEventCallbacks();registered=False;result['cleanup']['callback_removal_attempted']=True
                except BaseException as error:errors.append(type(error).__name__);result['cleanup']['callback_removal_error_type']=type(error).__name__
            try:owned.destroy(False);result['cleanup']['owned_node_destroyed']=True
            except BaseException as error:errors.append(type(error).__name__);result['cleanup']['owned_node_error_type']=type(error).__name__
        try:
            if before_dirty is not None:result['hip_dirty_after']=hou.hipFile.hasUnsavedChanges();result['hip_dirty_preserved']=result['hip_dirty_after']==before_dirty
        except BaseException as error:errors.append(type(error).__name__)
        if before_scene is not None:
            try:result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:result['cleanup']['scene_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_contexts is not None:
            try:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:result['cleanup']['contexts_error_type']=type(error).__name__;errors.append(type(error).__name__)
        try:
            signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(owned_geometries=0,alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        except BaseException as error:errors.append(type(error).__name__);result['cleanup']['alarm_error_type']=type(error).__name__
        result['input_preservation']={}
        for path,digest in plan['input_files'].items():
            item={'expected_sha256':digest,'passed':False};result['input_preservation'][path]=item
            try:item['observed_sha256']=sha(path);item['passed']=item['observed_sha256']==digest
            except BaseException as error:item['error_type']=type(error).__name__
        for label,path,digest in [('exercise',Path(__file__),result['exercise_sha256']),('plan',planfile,result['plan_sha256'])]:
            try:result[label+'_unchanged']=sha(path)==digest
            except BaseException as error:result[label+'_unchanged']=False;result[label+'_custody_error_type']=type(error).__name__
        result['cleanup']['errors']=errors
        result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result.get('exercise_unchanged')and result.get('plan_unchanged')and all(result['cleanup'].get(k,False)for k in ('owned_node_destroyed','scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored')))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Parameter callback diagnostic failed: '+str(primary))
main()
