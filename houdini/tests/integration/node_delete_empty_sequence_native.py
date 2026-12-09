"""Observe three empty child-deletion container forms; no scene item is passed."""
from pathlib import Path
import ast,hashlib,json,os,resource,signal,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'historical_native_link_delta':0,'historical_installed_link_delta':0,'target_calls_maximum':3,'target_owners_expected':1,'observations':[]}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_environment=None;primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Empty child-deletion container diagnostic exceeded deadline')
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
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_environment=dict(os.environ);result['hip_dirty_before']=before_dirty
        receiver=hou.node('/obj');assert isinstance(receiver,hou.Node)
        bound=receiver.deleteItems;assert type(bound)is types.MethodType and bound.__self__ is receiver and bound.__func__ is hou.Node.deleteItems
        result['receiver_binding']={'controlled_lookup':'/obj','public_Node_instance':True,'exact_public_bound_method':True,'no_items_passed_for_deletion':True,'safety_override_supplied':False}
        generator=(x for x in ());cases=[('empty_list',[]),('empty_tuple',()),('fresh_empty_generator',generator)]
        original_frame=generator.gi_frame;original_lasti=original_frame.f_lasti;assert original_frame is not None and not generator.gi_running
        result.update(target_calls=0,setup_calls=0,owner_results=[])
        for case,data in cases:
            if case!='fresh_empty_generator':assert type(data)in(list,tuple)and len(data)==0
            row={'owner':'hou.Node.deleteItems','case':case,'input_type':type(data).__name__,'input_elements':0,'safety_override_supplied':False,'setup_owner_credit':0}
            result['observations'].append(row);result['target_calls']+=1
            if case=='fresh_empty_generator':row['generator_before']={'frame_present':generator.gi_frame is original_frame,'lasti':generator.gi_frame.f_lasti,'running':generator.gi_running}
            try:value=bound(data)
            except Exception as error:
                text=str(error);row.update(observed_kind='exception',exception_type=type(error).__name__,exact_TypeError=type(error)is TypeError,exception_text=text)
                row['exact_selected_vector_conversion_TypeError']=bool(type(error)is TypeError and 'Node_deleteItems'in text and 'argument 2'in text and 'HOM_NetworkMovableItem'in text and 'vector'in text)
            else:row.update(observed_kind='return',return_type=type(value).__name__,exact_None=value is None)
            if case=='fresh_empty_generator':
                row['generator_after']={'frame_present':generator.gi_frame is not None,'same_frame':generator.gi_frame is original_frame,'lasti':generator.gi_frame.f_lasti if generator.gi_frame is not None else None,'running':generator.gi_running}
                row['generator_unconsumed']=generator.gi_frame is original_frame and generator.gi_frame.f_lasti==original_lasti and not generator.gi_running
                row['generator_exhausted']=generator.gi_frame is None
            else:row['empty_input_preserved']=type(data)in(list,tuple)and len(data)==0
            row['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            row['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
            assert row['scene_preserved']and row['hip_dirty_preserved'],'Scene/dirty changed; no further diagnostic calls or repair'
        controls=result['observations'][:2];g=result['observations'][2]
        controls_passed=all(row['observed_kind']=='return'and row.get('exact_None',False)and row['empty_input_preserved']and row['scene_preserved']and row['hip_dirty_preserved']for row in controls)
        accepted=g['observed_kind']=='return'and g.get('exact_None',False)
        refused=g['observed_kind']=='exception'and g.get('exact_selected_vector_conversion_TypeError',False)and g['generator_unconsumed']
        result['owner_results']=[{'owner':'hou.Node.deleteItems','empty_sequence_controls_passed':controls_passed,'generator_accepted':accepted,'generator_refused_unconsumed':refused,'diagnostic_conclusive':controls_passed and(accepted or refused),'candidate_precision_improvements':int(controls_passed and refused)}]
        result['all_results_captured']=result['target_calls']==len(result['observations'])==3 and len(result['owner_results'])==1
        result['setup_records_preserved']=all(row.get('empty_input_preserved',True)for row in controls)
        result['diagnostic_conclusive']=result['owner_results'][0]['diagnostic_conclusive']
        result['diagnostic_limit']='Three empty-container calls to exact public Node.deleteItems, no item passed for deletion, no safety override, node creation/cooking/clipboard/file/asset/UI mutation. Empty list/tuple controls and fresh empty generator isolate this owner conversion; no nonempty deletion, item validity/order/foreign-child/locked-asset/cooking/safety/customSequence claim. Other exceptions/returns or state changes remain inconclusive; no input hunt or scene repair.0new166/atmost1existinginputprecision; links only after actual gates. Fulluniqueunknown/four milestonesOPEN.'
        assert result['all_results_captured']and result['setup_records_preserved']and not result['forbidden_process_attempts']
        result['complete']=True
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
    if not result['complete']:raise RuntimeError('Empty child-deletion container diagnostic failed: '+str(primary))
main()
