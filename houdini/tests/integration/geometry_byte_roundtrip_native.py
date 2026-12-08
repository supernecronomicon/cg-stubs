"""Two public geometry byte serialization owners on one literal donor and one destination."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':2,'target_owners_expected':2}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned geometry transfer deadline exceeded')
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
            elif type(value)is str:item.update(value=value[:128],length=len(value))
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:16]]
            return item
        def capture(record,key,getter):
            record['stage']=key;record[key]={'observation_started':True};value=getter();record[key]=describe(value);return value
        literal=((1.,1.,1.),(2.,1.,1.),(1.,2.,1.),(5.,2.,3.),(6.,2.,3.),(5.,3.,3.))
        topology=((0,1,2),(3,4,5))
        def state(geo,points,group,row,expected):
            positions=[];row['positions']=[]
            for point in points:
                item={};row['positions'].append(item);vector=capture(item,'vector',point.position);assert type(vector)is hou.Vector3
                value=capture(item,'components',lambda:tuple(vector));positions.append(value)
            prims=capture(row,'primitives',geo.prims);assert type(prims)is tuple and len(prims)==2;observed=[];row['topology']=[]
            for prim in prims:
                item={};row['topology'].append(item);vertices=capture(item,'vertices',lambda:tuple(islice(prim.vertices(),4)));assert type(vertices)is tuple and len(vertices)==3;indices=[]
                for vertex in vertices:
                    detail={};item.setdefault('points',[]).append(detail);point=capture(detail,'point',vertex.point);number=capture(detail,'number',point.number);indices.append(number)
                observed.append(tuple(indices))
            members=capture(row,'group_members',group.prims);assert type(members)is tuple and len(members)==1;member_numbers=[];row['group_member_observations']=[]
            for member in members:
                item={};row['group_member_observations'].append(item);number=capture(item,'number',member.number);assert type(number)is int;member_numbers.append(number)
            row['actual_positions']=positions;row['actual_topology']=observed;row['actual_group_numbers']=member_numbers
            counts={};row['counts']=counts;row['count_observations']={}
            for key,getter in [('points',geo.pointCount),('primitives',geo.primCount),('vertices',geo.vertexCount)]:
                item={};row['count_observations'][key]=item;value=capture(item,'value',getter);assert type(value)is int;counts[key]=value
            assert positions==list(expected)and all(type(v)is tuple and len(v)==3 and all(type(x)is float for x in v)for v in positions)
            assert tuple(observed)==topology and member_numbers==[1]and counts=={'points':6,'primitives':2,'vertices':6}
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        donor=capture(setup,'donor_constructor',hou.Geometry);geometries.append(donor);assert isinstance(donor,hou.Geometry)
        points=capture(setup,'create_points',lambda:donor.createPoints(literal));assert type(points)is tuple and len(points)==6
        polys=[]
        for indices in topology:
            poly=donor.createPolygon();polys.append(poly)
            for i in indices:poly.addVertex(points[i])
        group=capture(setup,'create_group',lambda:donor.createPrimGroup('selected_second'));assert group.add(polys[1])is None
        setup['donor_before']={};state(donor,points,group,setup['donor_before'],literal)
        row={'historical_identity':'hou.Geometry.data','stage':'invocation_attempt'};events.append(row);owners[row['historical_identity']]['calls'].append(0)
        payload=donor.data();row['return']=describe(payload);row['stage']='return_captured';assert type(payload)is bytes
        row['byte_length']=len(payload);row['bytes_sha256']=hashlib.sha256(payload).hexdigest();assert 0<len(payload)<=1024*1024;row['stage']='passed'
        destination=capture(setup,'destination_constructor',hou.Geometry);geometries.append(destination);assert isinstance(destination,hou.Geometry)
        setup['destination_before']={}
        for key,getter in [('points',destination.pointCount),('primitives',destination.primCount),('vertices',destination.vertexCount)]:
            item={};setup['destination_before'][key]=item;value=capture(item,'count',getter);assert type(value)is int and value==0
        row={'historical_identity':'hou.Geometry.load','stage':'invocation_attempt'};events.append(row);owners[row['historical_identity']]['calls'].append(1)
        value=destination.load(payload);row['return']=describe(value);row['stage']='return_captured';assert value is None
        loaded_points=capture(row,'loaded_points',destination.points);assert type(loaded_points)is tuple and len(loaded_points)==6
        loaded_group=capture(row,'loaded_group',lambda:destination.findPrimGroup('selected_second'));assert isinstance(loaded_group,hou.PrimGroup)
        row['destination_after']={};state(destination,loaded_points,loaded_group,row['destination_after'],literal);row['stage']='passed'
        result['donor_after']={};state(donor,points,group,result['donor_after'],literal)
        assert type(payload)is bytes and hashlib.sha256(payload).hexdigest()==events[0]['bytes_sha256']
        assert len(events)==2 and len(owners)==2 and all(owner['calls']for owner in owners.values())
        for owner in owners.values():owner.update(gate_passed=True,stage='passed')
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
    if not result['complete']:raise RuntimeError('Finite geometry transfer failed: '+str(primary))
main()
