"""Four public geometry selection contracts on one owned geometry."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, sys, traceback, types
from itertools import islice
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':9,'target_owners_expected':4}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned geometry selection deadline exceeded')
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
        selected_vertices=capture(setup,'selected_primitive_vertices',lambda:tuple(islice(polygons[1].vertices(),4)));assert type(selected_vertices)is tuple and len(selected_vertices)==3
        groups={};setup['groups']=[]
        for kind,selected in [('Point',(points[3],points[1])),('Prim',(polygons[1],)),('Vertex',(selected_vertices[0],selected_vertices[2]))]:
            row={'kind':kind};setup['groups'].append(row)
            group=capture(row,'create_group',lambda:getattr(geometry,'create'+kind+'Group')('audit_'+kind.lower(),is_ordered=True));groups[kind]=group
            row['adds']=[]
            for element in selected:
                add={};row['adds'].append(add);assert capture(add,'add',lambda:group.add(element))is None
        edge=capture(setup,'find_edge',lambda:geometry.findEdge(points[0],points[1]));assert isinstance(edge,hou.Edge)
        group=capture(setup,'create_edge_group',lambda:geometry.createEdgeGroup('audit_edge'));groups['Edge']=group
        assert capture(setup,'add_edge',lambda:group.add(edge))is None
        def identity(value,observed):
            observed['type']=type(value).__name__
            if isinstance(value,hou.Point)or isinstance(value,hou.Prim):
                n=capture(observed,'number',value.number);assert type(n)is int;return n
            if isinstance(value,hou.Vertex):
                prim=capture(observed,'primitive',value.prim);pn=capture(observed,'primitive_number',prim.number);vn=capture(observed,'local_number',value.number);assert type(pn)is int and type(vn)is int;return [pn,vn]
            if isinstance(value,hou.Edge):
                pts=capture(observed,'points',value.points);assert type(pts)is tuple and len(pts)==2;observed['endpoints']=[];numbers=[]
                for point in pts:
                    row={};observed['endpoints'].append(row);n=capture(row,'number',point.number);assert type(n)is int;numbers.append(n)
                return sorted(numbers)
            raise TypeError('Unexpected selection element')
        def state(key):
            observed={'positions':[],'topology':[],'groups':{}};result[key]=observed;actual={'positions':[],'topology':[],'groups':{}}
            for p in geometry.points():
                row={};observed['positions'].append(row);position=capture(row,'position',lambda:tuple(p.position()));actual['positions'].append(list(position))
            for p in geometry.prims():
                row={'vertices':[]};observed['topology'].append(row);numbers=[]
                for v in p.vertices():
                    item={};row['vertices'].append(item);point=capture(item,'point',v.point);numbers.append(capture(item,'number',point.number))
                actual['topology'].append(numbers)
            for kind,g in groups.items():
                items=[];observed['groups'][kind]=items;members=getattr(g,{'Point':'points','Prim':'prims','Vertex':'vertices','Edge':'edges'}[kind])();actual['groups'][kind]=[]
                for x in members:
                    row={};items.append(row);actual['groups'][kind].append(identity(x,row))
            observed['literal_state']=actual;return actual
        before_state=state('fixture_before')
        assert before_state=={'positions':[[0.,0.,0.],[1.,0.,0.],[1.,1.,0.],[0.,1.,0.]],'topology':[[0,1,2],[0,2,3]],'groups':{'Point':[3,1],'Prim':[1],'Vertex':[[1,0],[1,2]],'Edge':[[0,1]]}}
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        def check(method,label,getter,cls,expected,ordered=False):
            owner='hou.Geometry.'+method;row={'historical_identity':owner,'label':label,'invocation_index':len(events),'stage':'invocation_attempt','expected':expected,'ordered_comparison':ordered};events.append(row);owners[owner]['calls'].append(row['invocation_index'])
            value=getter();row['return']=describe(value);row['stage']='return_captured'
            assert type(value)is tuple and len(value)==len(expected)
            assert all(isinstance(x,cls)for x in value)
            actual=[];row['actual_members']=actual;row['member_observations']=[]
            for x in value:
                member={};row['member_observations'].append(member);actual.append(identity(x,member))
            assert actual==expected if ordered else sorted(actual)==sorted(expected)
            row['stage']='passed'
        check('globPoints','point_numbers',lambda:geometry.globPoints('0 2'),hou.Point,[0,2])
        check('globPoints','point_range',lambda:geometry.globPoints('1-3'),hou.Point,[1,2,3])
        check('globPoints','named_group_default',lambda:geometry.globPoints('audit_point'),hou.Point,[1,3])
        check('globPoints','named_group_ordered',lambda:geometry.globPoints('audit_point',ordered=True),hou.Point,[3,1],True)
        check('globPoints','out_of_range_no_match',lambda:geometry.globPoints('999'),hou.Point,[])
        check('globPrims','primitive_numbers',lambda:geometry.globPrims('0-1'),hou.Prim,[0,1])
        check('globPrims','named_group',lambda:geometry.globPrims('audit_prim'),hou.Prim,[1])
        check('globVertices','named_group',lambda:geometry.globVertices('audit_vertex'),hou.Vertex,[[1,0],[1,2]])
        check('globEdges','named_group',lambda:geometry.globEdges('audit_edge'),hou.Edge,[[0,1]])
        after_state=state('fixture_after');assert after_state==before_state
        assert len(events)==9 and len(owners)==4 and all(owner['calls']for owner in owners.values())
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
    if not result['complete']:raise RuntimeError('Finite geometry selection failed: '+str(primary))
main()
