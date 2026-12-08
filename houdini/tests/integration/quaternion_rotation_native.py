"""Nine public quaternion rotation construction/conversion contracts."""
from pathlib import Path
import math, ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':31,'target_owners_expected':9}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_time=before_fps=None;fixtures=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned quaternion rotation deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(90)
    try:
        for path,digest in plan['input_files'].items():assert sha(path)==digest,path
        assert sha(__file__)==plan['child_sha256']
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
                initializer_name=class_name+'_swiginit';initializer=getattr(_hou,initializer_name);valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==initializer_name;result['source_bindings'][initializer_name]={'builtin_target':valid};assert valid
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        setup={};result['setup']=setup
        def describe(value,depth=0,path='$',budget=None):
            if budget is None:budget={'remaining':2048}
            item={'type':type(value).__name__,'path':path,'capture_complete':True}
            if budget['remaining']<=0:
                item.update(capture_complete=False,limit='observation_node_budget');return item
            budget['remaining']-=1
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is str:
                item.update(value=value[:128],length=len(value))
                if len(value)>128:item.update(capture_complete=False,limit='string_length',truncated=True)
            elif type(value)in (tuple,list,dict):
                item.update(length=len(value),items=[])
                if depth>=4:
                    item.update(capture_complete=False,limit='nested_depth',truncated=True);return item
                if len(value)>256:item.update(capture_complete=False,limit='container_length',truncated=True)
                for index,entry in enumerate(islice(value.items()if type(value)is dict else value,256)):
                    if budget['remaining']<=0:
                        item.update(capture_complete=False,node_budget_exhausted=True,truncated=True);break
                    if type(value)is dict:
                        key,val=entry;parts={'key':describe(key,depth+1,path+'['+str(index)+'].key',budget),'value':describe(val,depth+1,path+'['+str(index)+'].value',budget)};item['items'].append(parts)
                        if not all(x['capture_complete']for x in parts.values()):item['capture_complete']=False
                    else:
                        child=describe(entry,depth+1,path+'['+str(index)+']',budget);item['items'].append(child)
                        if not child['capture_complete']:item['capture_complete']=False
            return item
        def capture(record,key,getter):
            record['stage']=key;value=getter();observation=describe(value);record[key]=observation
            assert observation['capture_complete'],'Incomplete bounded observation; retained result identifies exceeded limit'
            return value
        before_time=capture(setup,'initial_time',hou.time);before_fps=capture(setup,'initial_fps',hou.fps);assert type(before_time)is float and type(before_fps)is float
        owners={identity:{'historical_identity':identity,'gate_passed':False,'calls':[]}for identity in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events;cases=[];result['cases']=cases;tolerance=1e-6;result['absolute_tolerance']=tolerance
        def invoke(q,method,label,*args):
            identity='hou.Quaternion.'+method;row={'historical_identity':identity,'label':label,'invocation_index':len(events)};events.append(row);owners[identity]['calls'].append(row['invocation_index']);bound=getattr(q,method)
            checks={'method_type':type(bound)is types.MethodType,'owner_function':bound.__func__ is vars(hou.Quaternion)[method],'same_receiver':bound.__self__ is q};row['receiver_binding']=checks;assert all(checks.values())
            try:value=bound(*args)
            except BaseException as error:
                row['exception']={'type':type(error).__name__,'module':type(error).__module__};row['outcome']='unexpected_exception';raise
            row['target_return']=describe(value);row['outcome']='return';assert row['target_return']['capture_complete'];return value,row
        def fixture(record,key,factory,*args):
            value=capture(record,key,lambda:factory(*args));fixtures.append(value);return value
        def components(value,cls,count,record,key):
            row={'type':type(value).__name__,'components':[],'component_types':[]};record[key]=row;assert type(value)is cls;n=len(value);row['length']=n
            for index in range(min(n,4)):
                item=value[index];row['component_types'].append(type(item).__name__);row['components'].append(item if type(item)is float and math.isfinite(item)else{'unexpected_type_or_nonfinite':type(item).__name__})
            row['complete']=n==count and all(type(x)is float and math.isfinite(x)for x in row['components']);assert row['complete'];return tuple(row['components'])
        def close(actual,expected):return len(actual)==len(expected)and all(math.isclose(a,b,rel_tol=0.0,abs_tol=tolerance)for a,b in zip(actual,expected))
        basis=[(1.0,0.0,0.0),(0.0,1.0,0.0),(0.0,0.0,1.0)];quarter=[(0.0,1.0,0.0),(-1.0,0.0,0.0),(0.0,0.0,1.0)];vectors=[fixture(setup,'basis_'+str(i),hou.Vector3,*v)for i,v in enumerate(basis)];identity=(1.0,0.0,0.0,0.0,1.0,0.0,0.0,0.0,1.0);matrix=fixture(setup,'identity_matrix',hou.Matrix3,identity);assert type(matrix)is hou.Matrix3
        def observe_rotation(q,label,expected):
            for i,vector in enumerate(vectors):
                value,row=invoke(q,'rotate',label+'_basis_'+str(i),vector);actual=components(value,hou.Vector3,3,row,'components');row['expected_components']=expected[i];row['literal_oracle_passed']=close(actual,expected[i]);assert row['literal_oracle_passed']
        quaternions={}
        for method,args,expected,label in [('setToRotationMatrix',(matrix,),basis,'identity_matrix3'),('setToAngleAxis',(90.0,(0.0,0.0,1.0)),quarter,'positive_z_angle_axis'),('setToVectors',(vectors[0],vectors[1]),quarter,'x_to_y'),('setToEulerRotates',((0.0,0.0,90.0),'xyz'),quarter,'positive_z_euler_xyz')]:
            case={'case':label};cases.append(case);q=fixture(case,'constructor',hou.Quaternion);assert type(q)is hou.Quaternion;quaternions[label]=q;value,row=invoke(q,method,label,*args);assert value is None;observe_rotation(q,label,expected);case['gate_passed']=True
        start=fixture(setup,'slerp_identity',hou.Quaternion,0.0,0.0,0.0,1.0);end=fixture(setup,'slerp_endpoint',hou.Quaternion,0.0,0.0,math.sqrt(0.5),math.sqrt(0.5));start_before=components(start,hou.Quaternion,4,setup,'slerp_start_before');end_before=components(end,hou.Quaternion,4,setup,'slerp_end_before');assert close(start_before,(0.0,0.0,0.0,1.0))and close(end_before,(0.0,0.0,math.sqrt(0.5),math.sqrt(0.5)))
        for fraction in (0.0,0.5,1.0):
            value,row=invoke(start,'slerp','quarter_turn_fraction_'+str(fraction),end,fraction);components(value,hou.Quaternion,4,row,'quaternion_components');angle=math.radians(90.0*fraction);c=math.cos(angle);s=math.sin(angle);observe_rotation(value,'slerp_'+str(fraction),[(c,s,0.0),(-s,c,0.0),(0.0,0.0,1.0)]);start_after=components(start,hou.Quaternion,4,row,'start_after');end_after=components(end,hou.Quaternion,4,row,'end_after');row['input_quaternions_preserved']=start_after==start_before and end_after==end_before;assert row['input_quaternions_preserved']
        value,row=invoke(start,'extractRotationMatrix3','identity_matrix_extraction');assert type(value)is hou.Matrix3;raw=value.asTuple();row['matrix_components']=describe(raw);assert row['matrix_components']['capture_complete']and type(raw)is tuple and len(raw)==9 and all(type(x)is float and math.isfinite(x)for x in raw)and close(raw,identity)
        value,row=invoke(start,'extractAngleAxis','identity_angle_axis_extraction');assert type(value)is tuple and len(value)==2;angle,axis=value;row['angle_type']=type(angle).__name__;assert type(angle)is float and math.isfinite(angle);row['angle']=angle;components(axis,hou.Vector3,3,row,'axis_components');row['identity_rotation_passed']=math.isclose(math.sin(math.radians(angle)),0.0,abs_tol=tolerance)and math.isclose(math.cos(math.radians(angle)),1.0,abs_tol=tolerance);assert row['identity_rotation_passed']
        value,row=invoke(start,'extractEulerRotates','identity_euler_xyz_extraction','xyz');angles=components(value,hou.Vector3,3,row,'euler_components');row['reconstructed_basis']=[]
        for v in basis:
            x,y,z=v;rx,ry,rz=map(math.radians,angles);cx,sx=math.cos(rx),math.sin(rx);cy,sy=math.cos(ry),math.sin(ry);cz,sz=math.cos(rz),math.sin(rz);y,z=cx*y-sx*z,sx*y+cx*z;x,z=cy*x+sy*z,-sy*x+cy*z;x,y=cz*x-sz*y,sz*x+cz*y;actual=(x,y,z);row['reconstructed_basis'].append(actual);assert close(actual,v)
        for index,vector in enumerate(vectors):assert components(vector,hou.Vector3,3,setup,'basis_'+str(index)+'_after')==basis[index]
        assert len(cases)==4 and all(case['gate_passed']for case in cases)and len(events)==31 and len(owners)==9 and all(owner['calls']for owner in owners.values())and all(row['outcome']=='return'for row in events)
        for owner in owners.values():owner.update(gate_passed=True,stage='passed')
        result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        result['cleanup']['owned_local_fixtures']=len(fixtures)
        result['cleanup']['disposal_boundary']='Owned local fixtures and returned objects discarded in isolated child; no allocation reclamation proof.'
        for name,before,getter in [('time',before_time,lambda:hou.time()),('fps',before_fps,lambda:hou.fps())]:
            if before is not None:
                try:
                    value=getter();result['cleanup'][name+'_observed']={'type':type(value).__name__,'value':value if type(value)is float else None};result['cleanup'][name+'_preserved']=type(value)is float and value==before
                except BaseException as error:result['cleanup'][name+'_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_scene is not None:
            try:
                result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:result['cleanup']['scene_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_contexts is not None:
            try:
                result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:result['cleanup']['contexts_error_type']=type(error).__name__;errors.append(type(error).__name__)
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(owned_object_cleanup_errors=errors,alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        result['input_preservation']={path:sha(path)==digest for path,digest in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256']
        result['complete']=result['complete']and not errors and all(result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('scene_preserved','contexts_preserved','time_preserved','fps_preserved','alarm_cancelled','alarm_handler_restored'))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Finite quaternion rotation checks failed: '+str(primary))
main()
