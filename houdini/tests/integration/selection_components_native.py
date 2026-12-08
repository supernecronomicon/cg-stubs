"""Twelve public geometry component selection contracts."""
from pathlib import Path
import ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':23,'target_owners_expected':12}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_time=before_fps=None;geometries=[];selections=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned component selection deadline exceeded')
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
        geometry=capture(setup,'geometry_constructor',hou.Geometry);geometries.append(geometry);assert isinstance(geometry,hou.Geometry)
        assert capture(setup,'mutable',geometry.isReadOnly)is False
        points=capture(setup,'create_points',lambda:geometry.createPoints(((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))));assert type(points)is tuple and len(points)==4
        setup['polygons']=[];polygons=[]
        for indices in ((0,1,2),(0,2,3)):
            item={'indices':indices,'vertices':[]};setup['polygons'].append(item);poly=capture(item,'create_polygon',geometry.createPolygon);assert isinstance(poly,hou.Polygon);polygons.append(poly)
            for index in indices:
                row={};item['vertices'].append(row);vertex=capture(row,'add_vertex',lambda:poly.addVertex(points[index]));assert isinstance(vertex,hou.Vertex)
        primitives=capture(setup,'primitive_collection',geometry.prims);assert type(primitives)is tuple and len(primitives)==2 and all(a==b for a,b in zip(primitives,polygons));primitive=primitives[0];assert isinstance(primitive,hou.Prim)
        first_vertices=capture(setup,'first_triangle_vertices',lambda:tuple(islice(primitive.vertices(),4)));assert len(first_vertices)==3
        edge=capture(setup,'literal_edge',lambda:geometry.findEdge(points[0],points[1]));assert isinstance(edge,hou.Edge)
        owners={identity:{'historical_identity':identity,'gate_passed':False,'calls':[]}for identity in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events;states=[];result['independent_states']=states
        def snapshot(label):
            row={'label':label};states.append(row)
            for key,getter,expected in [('point_count',geometry.pointCount,4),('primitive_count',geometry.primCount,2),('vertex_count',geometry.vertexCount,6)]:
                count=capture(row,key,getter);assert type(count)is int and count==expected
            assert capture(row,'point_positions',lambda:tuple(tuple(point.position())for point in geometry.points()))==((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))
            assert capture(row,'primitive_vertex_point_numbers',lambda:tuple(tuple(vertex.point().number()for vertex in item.vertices())for item in geometry.prims()))==((0,1,2),(0,2,3))
        def invoke(selection,method,label,*args):
            identity='hou.Selection.'+method;row={'historical_identity':identity,'label':label,'invocation_index':len(events)};events.append(row);owners[identity]['calls'].append(row['invocation_index']);bound=getattr(selection,method);checks={'method_type':type(bound)is types.MethodType,'owner_function':bound.__func__ is vars(hou.Selection)[method],'same_receiver':bound.__self__ is selection};row['receiver_binding']=checks;assert all(checks.values())
            try:value=bound(*args)
            except BaseException as error:
                row['exception']={'type':type(error).__name__,'module':type(error).__module__};row['outcome']='unexpected_exception';raise
            row['target_return']=describe(value);row['outcome']='return';assert row['target_return']['capture_complete'];return value,row
        def new_selection(label,component):
            row={'label':label};setup.setdefault('selections',[]).append(row);value=capture(row,'constructor',lambda:hou.Selection((component,)));assert type(value)is hou.Selection;selections.append(value);return value
        def member_ids(selection,method,label,expected):
            value,row=invoke(selection,method,label,geometry);row['component_classes']=[type(x).__name__ for x in value]if type(value)is tuple else[];assert type(value)is tuple and len(value)<=6;cls={'points':hou.Point,'prims':hou.Prim,'vertices':hou.Vertex,'edges':hou.Edge}[method];assert all(isinstance(x,cls)for x in value)
            if method in ('points','prims'):ids=tuple(sorted(x.number()for x in value))
            elif method=='vertices':ids=tuple(sorted((x.prim().number(),x.number(),x.point().number())for x in value))
            else:ids=tuple(sorted(tuple(sorted(p.number()for p in x.points()))for x in value))
            row['component_identities']=describe(ids);assert row['component_identities']['capture_complete'];assert expected is None or ids==expected
            assert all(type(n)is int for entry in ids for n in (entry if type(entry)is tuple else(entry,)));return ids
        point_selection=new_selection('point0',points[0]);primitive_selection=new_selection('primitive0',primitive);vertex_selection=new_selection('vertex0',first_vertices[0]);edge_selection=new_selection('edge01',edge);snapshot('before_selection_operations')
        member_ids(point_selection,'points','literal_point0',(0,));member_ids(primitive_selection,'prims','literal_primitive0',(0,));member_ids(vertex_selection,'vertices','literal_vertex0',((0,0,0),));member_ids(edge_selection,'edges','literal_edge01',((0,1),))
        value,row=invoke(point_selection,'selectionType','initial_point_type');row['matches_points_type']=type(value)is type(hou.geometryType.Points)and value==hou.geometryType.Points;assert row['matches_points_type']
        value,row=invoke(point_selection,'numSelected','initial_point_count');assert type(value)is int and value==1
        value,row=invoke(point_selection,'selectionString','numeric_point0_string',geometry,True,False,False);assert type(value)is str and value=='0'
        frozen,row=invoke(point_selection,'freeze','owned_modifiable_copy');assert type(frozen)is hou.Selection;selections.append(frozen);original_before_clear=member_ids(point_selection,'points','original_before_copy_clear',None);copy_before_clear=member_ids(frozen,'points','copy_before_clear',None);assert original_before_clear==(0,);assert copy_before_clear==(0,);value,row=invoke(frozen,'clear','clear_copy_only');assert value is None;original_after=member_ids(point_selection,'points','original_preserved_after_copy_clear',None);copy_after=member_ids(frozen,'points','copy_empty_after_clear',None);assert original_after==(0,);assert copy_after==();snapshot('after_copy_clear')
        inverted=new_selection('invert_point0',points[0]);value,row=invoke(inverted,'invert','point_complement',geometry);assert value is None;member_ids(inverted,'points','complement_points123',(1,2,3));snapshot('after_invert')
        converted=new_selection('convert_primitive0',primitive);value,row=invoke(converted,'convert','primitive0_to_points',geometry,hou.geometryType.Points,False);assert value is None;value,row=invoke(converted,'selectionType','converted_point_type');row['matches_points_type']=type(value)is type(hou.geometryType.Points)and value==hou.geometryType.Points;assert row['matches_points_type'];member_ids(converted,'points','converted_points012',(0,1,2));snapshot('after_convert')
        combined=new_selection('combine_point0',points[0]);other=new_selection('combine_point1',points[1]);member_ids(combined,'points','combine_left_before',(0,));other_before=member_ids(other,'points','combine_right_before',(1,));value,row=invoke(combined,'combine','point_union',geometry,other,hou.pickModifier.Add);assert value is None;combined_after=member_ids(combined,'points','union_points01',None);other_after=member_ids(other,'points','combine_right_after',None);assert combined_after==(0,1);assert other_after==other_before;snapshot('after_combine')
        assert len(states)==5 and len(events)==23 and len(owners)==12 and len(selections)==9 and all(owner['calls']for owner in owners.values())and all(row['outcome']=='return'for row in events)
        for owner in owners.values():owner.update(gate_passed=True,stage='passed')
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
        result['cleanup']['owned_local_selections']=len(selections)
        result['cleanup']['disposal_boundary']='Owned local selections discarded in isolated child; no allocation reclamation claim.'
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
    if not result['complete']:raise RuntimeError('Finite component selection checks failed: '+str(primary))
main()
