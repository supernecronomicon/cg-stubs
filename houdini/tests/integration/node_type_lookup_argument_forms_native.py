"""Observe exact node-type lookup argument forms without nodes, cooks or registry changes."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, sys, traceback, types, uuid
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':8,'target_owners_expected':1,'observations':[]}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;primary=None;errors=[];before_dirty=None;before_environment=None
    def expired(signum,frame):raise TimeoutError('Read-only node-type argument diagnostic deadline exceeded')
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
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();result['hip_dirty_before']=before_dirty
        before_environment=dict(os.environ)
        category=hou.sopNodeTypeCategory();missing='__houdini_typing_missing_'+uuid.uuid4().hex
        result['missing_lookup_name']=missing
        cases=[('known_full_name',('Sop/null',),'node_type'),('known_category_name',(category,'null'),'node_type'),('missing_full_name',('Sop/'+missing,),'none'),('missing_category_name',(category,missing),'none'),('category_without_name',(category,),'type_error'),('two_strings',('Sop','null'),'type_error'),('category_explicit_none',(category,None),'type_error'),('full_name_explicit_none',('Sop/null',None),'type_error')]
        for case,args,hypothesis in cases:
            row={'owner':'hou.nodeType','case':case,'expected_hypothesis':hypothesis};result['observations'].append(row)
            try:
                value=hou.nodeType(*args);row.update(observed_kind='return',return_type=type(value).__name__,is_node_type=isinstance(value,hou.NodeType),is_none=value is None)
                row['hypothesis_matched']=(isinstance(value,hou.NodeType) if hypothesis=='node_type' else value is None if hypothesis=='none' else False)
            except Exception as error:
                row.update(observed_kind='exception',exception_type=type(error).__name__,exception_message=str(error),hypothesis_matched=hypothesis=='type_error' and type(error)is TypeError)
        result['argument_forms_observed']=len(result['observations'])==8
        result['hypotheses_matched']=all(row['hypothesis_matched'] for row in result['observations'])
        result['diagnostic_limit']='Two known and two missing lookup forms plus four argument hypotheses observed once. Unexpected accepted forms are preserved as data and must inform any later overloads. No nodes, cooks, loads, hook calls or type registration. No automatic retry; source changes require a separate outcome decision.'
        assert result['argument_forms_observed']
        assert not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        if before_environment is not None:
            result['cleanup']['environment_unchanged']=dict(os.environ)==before_environment
            if not result['cleanup']['environment_unchanged']:errors.append('EnvironmentChanged')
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
            signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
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
        result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result.get('exercise_unchanged')and result.get('plan_unchanged')and all(result['cleanup'].get(k,False)for k in ('environment_unchanged','scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored')))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Node-type argument diagnostic failed: '+str(primary))
main()
