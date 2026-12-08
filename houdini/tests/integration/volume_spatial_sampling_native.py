"""Three public volume spatial read owners on one independent literal linear field."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':8,'target_owners_expected':3}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned volume spatial read deadline exceeded')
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
        setup={};result['setup']=setup
        def describe(value,depth=0):
            item={'type':type(value).__name__}
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:64]]
            return item
        def capture(record,key,getter):
            record['stage']=key;record[key]={'observation_started':True};value=getter();record[key]=describe(value);return value
        values=(-5.25, -4.75, -4.25, -3.75, -4.25, -3.75, -3.25, -2.75, -3.25, -2.75, -2.25, -1.75, -2.25, -1.75, -1.25, -0.75, -3.25, -2.75, -2.25, -1.75, -2.25, -1.75, -1.25, -0.75, -1.25, -0.75, -0.25, 0.25, -0.25, 0.25, 0.75, 1.25, -1.25, -0.75, -0.25, 0.25, -0.25, 0.25, 0.75, 1.25, 0.75, 1.25, 1.75, 2.25, 1.75, 2.25, 2.75, 3.25, 0.75, 1.25, 1.75, 2.25, 1.75, 2.25, 2.75, 3.25, 2.75, 3.25, 3.75, 4.25, 3.75, 4.25, 4.75, 5.25)
        geo=capture(setup,'geometry',hou.Geometry);geometries.append(geo);assert type(geo)is hou.Geometry
        volume=capture(setup,'volume',lambda:geo.createVolume(4,4,4));assert type(volume)is hou.Volume
        write=capture(setup,'write',lambda:volume.setAllVoxels(list(values)));assert write is None
        def state(record):
            owner=capture(record,'owner',volume.geometry);prims=capture(record,'primitive_collection',geo.prims);resolution=capture(record,'resolution',volume.resolution);data=capture(record,'values',volume.allVoxels)
            box=capture(record,'bounds',volume.boundingBox);assert type(box)is hou.BoundingBox
            lo=capture(record,'minimum',lambda:tuple(box.minvec()));hi=capture(record,'maximum',lambda:tuple(box.maxvec()))
            assert lo==(-1.,-1.,-1.)and hi==(1.,1.,1.)and all(type(x)is float for x in lo+hi)
            record['geometry_wrapper_equal']=owner==geo
            assert type(owner)is hou.Geometry and type(prims)is tuple and len(prims)==1 and prims[0]==volume
            assert type(resolution)is tuple and resolution==(4,4,4)and all(type(x)is int for x in resolution)
            assert type(data)is tuple and len(data)==64 and all(type(x)is float for x in data)and data==values
            record['stage']='passed'
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        def invoke(name,mode,argument):
            identity='hou.Volume.'+name;row={'historical_identity':identity,'mode':mode,'argument':argument,'stage':'invocation_attempt'};owners[identity]['calls'].append(len(events));events.append(row)
            value=getattr(volume,name)(argument);row['return']=describe(value);row['stage']='return_captured';return row,value
        def components(row,value):
            assert type(value)is hou.Vector3;row['stage']='components_started';parts=tuple(value);row['components']=describe(parts);row['stage']='components_captured'
            assert len(parts)==3 and all(type(x)is float and math.isfinite(x)for x in parts);return parts
        result['before']={};state(result['before'])
        for index,expected in (((1,1,1),(-.25,-.25,-.25)),((2,2,2),(.25,.25,.25))):
            row,value=invoke('indexToPos','literal_interior_center',index);row['expected']=expected;parts=components(row,value);assert parts==expected;row['stage']='passed'
        for position,expected in (((-.25,-.25,-.25),-1.75),((.25,.25,.25),1.75),((0.,0.,0.),0.),((.125,-.125,.125),.375)):
            row,value=invoke('sample','independent_literal_position',position);row['expected']=expected;assert type(value)is float and math.isfinite(value)and value==expected;row['stage']='passed'
        for position in ((0.,0.,0.),(.125,-.125,.125)):
            row,value=invoke('gradient','positive_literal_direction',position);row['direction_expected']=(1.,2.,4.);row['direction_only']=True;parts=components(row,value)
            row['direction_tolerance']={'relative':2**-20,'absolute':0.0};assert parts[0]>0 and math.isclose(parts[1],2*parts[0],rel_tol=2**-20,abs_tol=0.0)and math.isclose(parts[2],4*parts[0],rel_tol=2**-20,abs_tol=0.0);row['stage']='passed'
        result['after']={};state(result['after'])
        assert len(events)==8 and len(owners)==3 and all(event['stage']=='passed'for event in events)
        for identity,owner in owners.items():
            expected_calls=4 if identity=='hou.Volume.sample'else 2;assert len(owner['calls'])==expected_calls;owner.update(gate_passed=True,stage='passed')
        assert not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        result['cleanup']['geometries']=[]
        for index,geometry in enumerate(geometries):
            clear={'index':index,'stage':'clear_attempt'};result['cleanup']['geometries'].append(clear)
            try:
                geometry.clear();clear['stage']='post_clear_readback';counts={};clear['observed_counts']=counts
                for key,getter in [('points',geometry.pointCount),('primitives',geometry.primCount),('vertices',geometry.vertexCount)]:
                    clear['stage']='post_clear_'+key;count=getter();counts[key]={'type':type(count).__name__,'value':count if type(count)is int else None};assert type(count)is int and count==0
                clear['stage']='passed'
            except BaseException as error:clear['error_type']=type(error).__name__;errors.append(type(error).__name__)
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
    if not result['complete']:raise RuntimeError('Finite volume spatial read failed: '+str(primary))
main()
