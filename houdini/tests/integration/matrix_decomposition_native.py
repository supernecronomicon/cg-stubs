"""Two public geometry matrix transform owners on three fresh detached fixtures."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, math, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':6,'target_owners_expected':3}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned matrix getter deadline exceeded')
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
        def vector(value,row):
            row['type']=type(value).__name__;row['components']=[]
            if type(value)is hou.Vector3:
                for i in range(3):
                    item={'index':i,'stage':'read_attempt'};row['components'].append(item);component=value[i];item.update(scalar(component));item['stage']='captured'
                row['length']=len(value)
            return row
        matrix=hou.Matrix4(((2.,0.,0.,0.),(0.,3.,0.,0.),(0.,0.,4.,0.),(5.,6.,7.,1.)))
        pivot=hou.Vector3((0.,0.,0.));pivot_rotate=hou.Vector3((0.,0.,0.))
        def state(row):
            row['matrix']={'stage':'read_attempt'};value=matrix.asTuple();item=row['matrix'];item['type']=type(value).__name__
            if type(value)is tuple:item.update(length=len(value),components=[scalar(x)for x in value[:16]])
            item['stage']='captured';row['pivot']={};vector(pivot,row['pivot']);row['pivot_rotate']={};vector(pivot_rotate,row['pivot_rotate'])
        events=[];result['target_invocations']=events
        for name in ('extractTranslates','extractScales','extractShears'):
            owner={'historical_identity':'hou.Matrix4.'+name,'gate_passed':False,'calls':[]};result['methods'].append(owner)
            for explicit in (False,True):
                row={'owner':owner['historical_identity'],'explicit':explicit,'stage':'before_state','before':{}};owner['calls'].append(len(events));events.append(row);state(row['before'])
                row['stage']='invocation_attempt';getter=getattr(matrix,name)
                value=getter(transform_order='srt',pivot=pivot,pivot_rotate=pivot_rotate)if explicit else getter()
                row['return']={'stage':'read_attempt'};vector(value,row['return']);row['stage']='return_captured';row['after']={};state(row['after']);row['stage']='observed'
        def valid_vector(row,expected):
            return row.get('type')=='Vector3'and row.get('length')==3 and len(row['components'])==3 and all(x['type']=='float'and type(x.get('value'))is float and math.isfinite(x['value'])and math.isclose(x['value'],e,rel_tol=0,abs_tol=1e-12)for x,e in zip(row['components'],expected))
        literal=(2.,0.,0.,0.,0.,3.,0.,0.,0.,0.,4.,0.,5.,6.,7.,1.)
        def valid_state(row):
            item=row['matrix'];return item.get('type')=='tuple'and item.get('length')==16 and len(item.get('components',[]))==16 and all(x['type']=='float'and type(x.get('value'))is float and x['value']==e for x,e in zip(item['components'],literal))and valid_vector(row['pivot'],(0.,0.,0.))and valid_vector(row['pivot_rotate'],(0.,0.,0.))
        expectations={'extractTranslates':(5.,6.,7.),'extractScales':(2.,3.,4.),'extractShears':(0.,0.,0.)}
        for owner in result['methods']:
            for index in owner['calls']:
                row=events[index];row['checks']={'before_preserved':valid_state(row['before']),'after_preserved':valid_state(row['after']),'independent_result':valid_vector(row['return'],expectations[row['owner'].rsplit('.',1)[1]])};row['gate_passed']=all(row['checks'].values())
            owner['gate_passed']=all(events[i]['gate_passed']for i in owner['calls'])
        assert len(events)==6 and len(result['methods'])==3 and all(x['gate_passed']for x in result['methods'])
        assert not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        if before_scene is not None:
            try:
                result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:result['cleanup']['scene_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_contexts is not None:
            try:
                result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:result['cleanup']['contexts_error_type']=type(error).__name__;errors.append(type(error).__name__)
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(owned_geometries=len(geometries),owned_geometry_clear_errors=errors,alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        result['input_preservation']={path:sha(path)==digest for path,digest in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256']
        result['complete']=result['complete']and not errors and all(result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored'))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Finite matrix decomposition failed: '+str(primary))
main()
