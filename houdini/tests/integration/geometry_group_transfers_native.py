"""Six public group copy/merge transfers between owned geometries."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, sys, traceback, types
from itertools import islice
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':12,'target_owners_expected':6}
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
                initializer=getattr(_hou,'Geometry_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__=='Geometry_swiginit';result['source_bindings']['Geometry_swiginit']={'builtin_target':valid};assert valid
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
        geometry=capture(setup,'geometry_constructor',hou.Geometry);geometries.append(geometry);assert isinstance(geometry,hou.Geometry)
        assert capture(setup,'mutable',geometry.isReadOnly)is False
        points=capture(setup,'create_points',lambda:geometry.createPoints(((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))));assert type(points)is tuple and len(points)==4
        setup['polygons']=[];polygons=[]
        for indices in ((0,1,2),(0,2,3)):
            item={'indices':indices,'vertices':[]};setup['polygons'].append(item);poly=capture(item,'create_polygon',geometry.createPolygon);assert isinstance(poly,hou.Polygon);polygons.append(poly)
            for index in indices:
                row={};item['vertices'].append(row);vertex=capture(row,'add_vertex',lambda:poly.addVertex(points[index]));assert isinstance(vertex,hou.Vertex)
        primitives=capture(setup,'primitive_collection',geometry.prims);assert type(primitives)is tuple and len(primitives)==2 and all(a==b for a,b in zip(primitives,polygons))
        groups={};setup['groups']=[]
        for kind,selected in [('Point',(points[1],points[3])),('Prim',(polygons[1],))]:
            row={'kind':kind,'adds':[]};setup['groups'].append(row);group=capture(row,'create_group',lambda:getattr(geometry,'create'+kind+'Group')('audit_'+kind.lower()));groups[kind]=group
            for element in selected:
                item={};row['adds'].append(item);assert capture(item,'add',lambda:group.add(element))is None
        edge=capture(setup,'find_edge',lambda:geometry.findEdge(points[0],points[1]));assert isinstance(edge,hou.Edge)
        group=capture(setup,'create_edge_group',lambda:geometry.createEdgeGroup('audit_edge'));groups['Edge']=group;assert capture(setup,'add_edge',lambda:group.add(edge))is None
        donor_observations=[];result['donor_observations']=donor_observations
        def shape(geo,record,max_points=12,max_prims=6):
            actual={'positions':[],'primitives':[]};record['point_observations']=[];record['primitive_observations']=[]
            pts=capture(record,'point_collection',geo.points);assert type(pts)is tuple and len(pts)<=max_points
            for point in pts:
                row={};record['point_observations'].append(row);position=capture(row,'position',lambda:tuple(point.position()));assert type(position)is tuple and len(position)==3 and all(type(x)is float for x in position);actual['positions'].append(position)
            prims=capture(record,'primitive_collection',geo.prims);assert type(prims)is tuple and len(prims)<=max_prims
            for prim in prims:
                row={'vertex_observations':[]};record['primitive_observations'].append(row);assert isinstance(prim,hou.Prim);vertices=capture(row,'vertices',lambda:tuple(islice(prim.vertices(),4)));assert type(vertices)is tuple and len(vertices)<=3;positions=[]
                for vertex in vertices:
                    detail={};row['vertex_observations'].append(detail);assert isinstance(vertex,hou.Vertex);point=capture(detail,'point',vertex.point);position=capture(detail,'position',lambda:tuple(point.position()));assert type(position)is tuple and len(position)==3;positions.append(position)
                actual['primitives'].append(tuple(positions))
            record['literal_shape']=actual;return actual
        literal_positions=((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.));triangles=((literal_positions[0],literal_positions[1],literal_positions[2]),(literal_positions[0],literal_positions[2],literal_positions[3]));edge_pairs=tuple(tuple(sorted((literal_positions[a],literal_positions[b])))for a,b in [(0,1),(1,2),(2,0),(2,3),(3,0)])
        def donor_state(label):
            row={'label':label,'groups':{}};donor_observations.append(row);actual=shape(geometry,row,4,2);assert actual=={'positions':list(literal_positions),'primitives':list(triangles)}
            for kind,g in groups.items():
                observed={'members':[]};row['groups'][kind]=observed;members=capture(observed,'collection',getattr(g,{'Point':'points','Prim':'prims','Edge':'edges'}[kind]));assert type(members)is tuple and len(members)==(2 if kind=='Point'else 1)
                identities=[]
                for member in members:
                    item={};observed['members'].append(item)
                    if kind=='Edge':
                        endpoints=capture(item,'points',member.points);assert type(endpoints)is tuple and len(endpoints)==2;item['numbers']=[];numbers=[]
                        for point in endpoints:
                            detail={};item['numbers'].append(detail);n=capture(detail,'number',point.number);assert type(n)is int;numbers.append(n)
                        identities.append(sorted(numbers))
                    else:
                        n=capture(item,'number',member.number);assert type(n)is int;identities.append(n)
                observed['actual_members']=identities;assert sorted(identities)=={'Point':[1,3],'Prim':[1],'Edge':[[0,1]]}[kind]
            return actual
        donor_state('before')
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        for operation in ['copy','merge']:
            for kind,group_kind,keyword in [('Points','Point','points'),('Prims','Prim','prims'),('Edges','Edge','edges')]:
                for mode in ['all','selected']:
                    method=operation+kind;owner='hou.Geometry.'+method;index=len(events);row={'historical_identity':owner,'mode':mode,'stage':'destination_setup','invocation_index':index,'destination_setup':{}};events.append(row);owners[owner]['calls'].append(index)
                    setup_row=row['destination_setup'];destination=capture(setup_row,'constructor',hou.Geometry);geometries.append(destination);assert isinstance(destination,hou.Geometry)
                    marker=(90.+index,91.,92.);assert len(capture(setup_row,'create_marker',lambda:destination.createPoints((marker,))))==1
                    before={};row['destination_before']=before;assert shape(destination,before,1,0)=={'positions':[marker],'primitives':[]}
                    row['stage']='invocation_attempt'
                    value=getattr(destination,method)(geometry)if mode=='all'else getattr(destination,method)(geometry,**{keyword:groups[group_kind]})
                    row['return']=describe(value);row['stage']='return_captured';assert value is None
                    after={};row['destination_after']=after;actual=shape(destination,after)
                    marker_expected=[marker]if operation=='merge'else[]
                    if kind=='Points':
                        expected=list(literal_positions)if mode=='all'else[literal_positions[1],literal_positions[3]];assert sorted(actual['positions'])==sorted(expected+marker_expected)and actual['primitives']==[]
                    elif kind=='Prims':
                        expected=list(triangles)if mode=='all'else[triangles[1]];assert sorted(tuple(sorted(prim))for prim in actual['primitives'])==sorted(tuple(sorted(prim))for prim in expected)
                        expected_points={p for prim in expected for p in prim};assert set(actual['positions'])==expected_points.union(marker_expected)
                    else:
                        expected=list(edge_pairs)if mode=='all'else[tuple(sorted((literal_positions[0],literal_positions[1])))];assert all(len(prim)==2 for prim in actual['primitives']);assert sorted(tuple(sorted(prim))for prim in actual['primitives'])==sorted(expected)
                        expected_points={p for prim in expected for p in prim};assert set(actual['positions'])==expected_points.union(marker_expected)
                    assert actual['positions'].count(marker)==(1 if operation=='merge'else 0);row['stage']='destination_oracles_passed';donor_state('after_'+str(index));row['stage']='passed'
        assert len(events)==12 and len(owners)==6 and all(owner['calls']for owner in owners.values())and len(donor_observations)==13
        for owner in owners.values():owner.update(gate_passed=True,stage='passed')
        assert not result['forbidden_process_attempts']
        result['complete']=True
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
