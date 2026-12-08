"""Observe documented tuple results from one public point-normal owner."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, sys, traceback, types
from itertools import islice
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':5,'target_owners_expected':1}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned geometry normals deadline exceeded')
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
        literal_positions=((0.,0.,0.),(1.,0.,0.),(0.,1.,0.),(2.,0.,0.),(2.,1.,0.),(2.,0.,1.))
        points=capture(setup,'create_points',lambda:geometry.createPoints(literal_positions));assert type(points)is tuple and len(points)==6
        setup['polygons']=[]
        for indices in ((0,1,2),(3,4,5)):
            item={'indices':indices,'vertices':[]};setup['polygons'].append(item);poly=capture(item,'create_polygon',geometry.createPolygon);assert isinstance(poly,hou.Polygon)
            for index in indices:
                row={};item['vertices'].append(row);vertex=capture(row,'add_vertex',lambda:poly.addVertex(points[index]));assert isinstance(vertex,hou.Vertex)
        group=capture(setup,'create_group',lambda:geometry.createPointGroup('normal_points'));empty_group=capture(setup,'create_empty_group',lambda:geometry.createPointGroup('normal_empty'))
        assert isinstance(group,hou.PointGroup) and isinstance(empty_group,hou.PointGroup)
        setup['group_adds']=[]
        for index in (0,3):
            row={};setup['group_adds'].append(row);assert capture(row,'add',lambda:group.add(points[index]))is None
        observations=[];result['state_observations']=observations
        def state(label):
            record={'label':label,'positions':[],'topology':[]};observations.append(record)
            pts=capture(record,'points',geometry.points);assert type(pts)is tuple and len(pts)==6
            for point in pts:
                detail={};record['positions'].append(detail);value=capture(detail,'position',lambda:tuple(point.position()));assert value==literal_positions[len(record['positions'])-1]
            prims=capture(record,'prims',geometry.prims);assert type(prims)is tuple and len(prims)==2
            for prim in prims:
                detail={'point_numbers':[]};record['topology'].append(detail);vertices=capture(detail,'vertices',lambda:tuple(islice(prim.vertices(),4)));assert len(vertices)==3
                for vertex in vertices:
                    observed={};detail['point_numbers'].append(observed);point=capture(observed,'point',vertex.point);number=capture(observed,'number',point.number);assert type(number)is int
                assert tuple(x['number']['value']for x in detail['point_numbers'])==((0,1,2),(3,4,5))[len(record['topology'])-1]
            for name,g,expected in [('selected_group',group,(0,3)),('empty_group',empty_group,())]:
                detail={'numbers':[]};record[name]=detail;members=capture(detail,'points',g.points);assert type(members)is tuple and len(members)==len(expected)
                for member in members:
                    observed={};detail['numbers'].append(observed);capture(observed,'number',member.number)
                assert tuple(x['number']['value']for x in detail['numbers'])==expected
        state('before')
        result['target_invocations']=[];owner={'historical_identity':'hou.Geometry.pointNormals','gate_passed':False,'calls':[]};result['methods']=[owner]
        z=(0.,0.,1.);x=(1.,0.,0.)
        cases=[('list_all',list(points),[z,z,z,x,x,x]),('tuple_selected',(points[0],points[3]),[z,x]),('group_selected',group,[z,x]),('list_empty',[],[]),('group_empty',empty_group,[])]
        for mode,argument,expected in cases:
            row={'mode':mode,'stage':'invocation_attempt','expected_absolute_normals_unordered':expected};result['target_invocations'].append(row);owner['calls'].append(len(result['target_invocations'])-1)
            value=geometry.pointNormals(argument);row['return']=describe(value);row['stage']='outer_return_captured';row['components']=[]
            # Capture component observations before requiring the documented container.
            if type(value)in(tuple,list):
                row['observed_length']=len(value)
                for element in value[:8]:
                    item={'type':type(element).__name__};row['components'].append(item)
                    if isinstance(element,hou.Vector3):item['components']=list(element)
            assert type(value)is tuple and len(value)==len(expected)
            assert all(type(element)is hou.Vector3 for element in value)
            actual=[tuple(item['components'])for item in row['components']];row['actual_normals_unordered']=actual
            assert all(len(v)==3 and all(type(c)is float for c in v)for v in actual)
            row['absolute_normals_unordered']=[tuple(abs(c)for c in v)for v in actual]
            assert sorted(row['absolute_normals_unordered'])==sorted(expected)
            row['stage']='passed';state('after_'+mode)
        assert len(result['target_invocations'])==5 and len(observations)==6
        owner.update(gate_passed=True,stage='passed');result['limits']='Five finite calls, both input overload routes and empty discriminators on two disconnected perpendicular triangles. Absolute-component unit normal multiset and exact outer tuple observed; orientation and winding unproved; no input ordering, arbitrary normal algorithm, attributes, performance or full inventory claim.'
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
    if not result['complete']:raise RuntimeError('Finite geometry normal check failed: '+str(primary))
main()
