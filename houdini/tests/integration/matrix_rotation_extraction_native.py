"""Finite Matrix4 rotation extraction for literal scale, quarter-turn and singular cases."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, math, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':3,'target_owners_expected':1}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned rotation extraction deadline exceeded')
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
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        result['absolute_tolerance']=1e-12;result['relative_tolerance']=0
        def scalar(value):
            row={'type':type(value).__name__}
            if type(value)in (int,float):row['value']=value if math.isfinite(value)else 'nonfinite'
            return row
        fixtures=[
            {'case':'positive_diagonal_with_translation','matrix':(2.,0.,0.,0.,0.,3.,0.,0.,0.,0.,4.,0.,5.,6.,7.,1.),'expected':(1.,0.,0.,0.,1.,0.,0.,0.,1.)},
            {'case':'nontrivial_quarter_turn_with_translation','matrix':(0.,1.,0.,0.,-1.,0.,0.,0.,0.,0.,1.,0.,5.,6.,7.,1.),'expected':(0.,1.,0.,-1.,0.,0.,0.,0.,1.)},
            {'case':'singular_zero_scale_with_translation','matrix':(0.,0.,0.,0.,0.,0.,0.,0.,0.,0.,0.,0.,5.,6.,7.,1.),'expected':(1.,0.,0.,0.,1.,0.,0.,0.,1.)},
        ]
        def components(value,row,cap):
            row['type']=type(value).__name__
            if type(value)is tuple:
                row['length']=len(value);row['components']=[scalar(x)for x in value[:cap]]
        def valid(row,expected):
            return row.get('type')=='tuple'and row.get('length')==len(expected)and len(row.get('components',[]))==len(expected)and all(x['type']=='float'and type(x.get('value'))is float and math.isfinite(x['value'])and math.isclose(x['value'],v,rel_tol=0,abs_tol=1e-12)for x,v in zip(row['components'],expected))
        events=[];result['target_invocations']=events;owner={'historical_identity':'hou.Matrix4.extractRotationMatrix3','calls':[],'gate_passed':False};result['methods'].append(owner)
        for fixture in fixtures:
            matrix=hou.Matrix4(fixture['matrix']);row={'case':fixture['case'],'owner':owner['historical_identity'],'expected_matrix':list(fixture['matrix']),'expected_rotation':list(fixture['expected']),'stage':'before_state','before':{}};owner['calls'].append(len(events));events.append(row);components(matrix.asTuple(),row['before'],16)
            row['stage']='invocation_attempt';returned=matrix.extractRotationMatrix3();row['return']={'type':type(returned).__name__};row['stage']='return_attached'
            if type(returned)is hou.Matrix3:
                row['return']['components_observation']={};components(returned.asTuple(),row['return']['components_observation'],9)
            row['stage']='return_captured';row['after']={};components(matrix.asTuple(),row['after'],16);row['stage']='observed'
            row['checks']={'before_preserved':valid(row['before'],fixture['matrix']),'after_preserved':valid(row['after'],fixture['matrix']),'return_Matrix3':row['return']['type']=='Matrix3','independent_nine_components':valid(row['return'].get('components_observation',{}),fixture['expected'])};row['gate_passed']=all(row['checks'].values())
        owner['gate_passed']=len(events)==3 and all(row['gate_passed']for row in events);assert owner['gate_passed']and not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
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
        result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result.get('exercise_unchanged')and result.get('plan_unchanged')and all(result['cleanup'].get(k,False)for k in ('scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored')))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Finite matrix rotation extraction failed: '+str(primary))
main()
