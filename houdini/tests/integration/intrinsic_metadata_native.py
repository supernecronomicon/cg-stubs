"""Eleven public geometry/primitive intrinsic and primitive-type metadata contracts."""
from pathlib import Path
import ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':17,'target_owners_expected':11}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned geometry creation deadline exceeded')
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
                initializer=getattr(_hou,'Geometry_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__=='Geometry_swiginit';result['source_bindings']['Geometry_swiginit']={'builtin_target':valid};assert valid
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        setup={};result['setup']=setup
        def describe(value,depth=0):
            item={'type':type(value).__name__}
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is str:item.update(value=value[:128],length=len(value))
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:256]]
            return item
        def capture(record,key,getter):
            record['stage']=key;value=getter();record[key]=describe(value);return value
        geometry=capture(setup,'geometry_constructor',hou.Geometry);geometries.append(geometry);assert isinstance(geometry,hou.Geometry)
        assert capture(setup,'mutable',geometry.isReadOnly)is False
        points=capture(setup,'create_points',lambda:geometry.createPoints(((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))));assert type(points)is tuple and len(points)==4
        setup['polygons']=[];polygons=[]
        for indices in ((0,1,2),(0,2,3)):
            item={'indices':indices,'vertices':[]};setup['polygons'].append(item);poly=capture(item,'create_polygon',geometry.createPolygon);assert isinstance(poly,hou.Polygon);polygons.append(poly)
            for index in indices:
                row={};item['vertices'].append(row);vertex=capture(row,'add_vertex',lambda:poly.addVertex(points[index]));assert isinstance(vertex,hou.Vertex)
        primitives=capture(setup,'primitive_collection',geometry.prims);assert type(primitives)is tuple and len(primitives)==2 and all(a==b for a,b in zip(primitives,polygons));primitive=primitives[0];assert isinstance(primitive,hou.Prim)
        setup['prim_receiver_bindings']={}
        for method in ('intrinsicNames','intrinsicValue','intrinsicSize','intrinsicReadOnly'):
            bound=getattr(primitive,method);checks={'method_type':type(bound)is types.MethodType,'owner_function':getattr(bound,'__func__',None)is vars(hou.Prim)[method],'same_receiver':getattr(bound,'__self__',None)is primitive};setup['prim_receiver_bindings'][method]=checks;assert all(checks.values())
        owners={identity:{'historical_identity':identity,'gate_passed':False,'calls':[]}for identity in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        def invoke(identity,label,getter):
            row={'historical_identity':identity,'label':label,'invocation_index':len(events)};events.append(row);owners[identity]['calls'].append(row['invocation_index']);return capture(row,'target_return',getter)
        states=[];result['independent_states']=states
        def snapshot(label):
            row={'label':label};states.append(row)
            for key,getter,expected in [('point_count',geometry.pointCount,4),('primitive_count',geometry.primCount,2),('vertex_count',geometry.vertexCount,6)]:
                count=capture(row,key,getter);assert type(count)is int and count==expected
            assert capture(row,'point_positions',lambda:tuple(tuple(point.position())for point in geometry.points()))==((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))
            assert capture(row,'primitive_vertex_point_numbers',lambda:tuple(tuple(vertex.point().number()for vertex in item.vertices())for item in geometry.prims()))==((0,1,2),(0,2,3))
        snapshot('before_metadata_reads')
        def string_tuple(value):return type(value)is tuple and len(value)<=256 and all(type(x)is str and len(x)<=128 for x in value)
        catalogs=[]
        for name in ('primTypeNames','primTypeLabels','primTypeIcons'):
            value=invoke('hou.Geometry.'+name,name,getattr(geometry,name));assert string_tuple(value);catalogs.append(value)
        result['catalog_relationships']={'aligned_lengths':len(catalogs[0])==len(catalogs[1])==len(catalogs[2])};assert result['catalog_relationships']['aligned_lengths']
        for class_name,receiver,count_name,count_expected in [('Geometry',geometry,'pointcount',4),('Prim',primitive,'vertexcount',3)]:
            names=invoke('hou.'+class_name+'.intrinsicNames',class_name,receiver.intrinsicNames);assert string_tuple(names)and count_name in names and 'bounds'in names
            for intrinsic in (count_name,'bounds'):
                value=invoke('hou.'+class_name+'.intrinsicValue',intrinsic,lambda:receiver.intrinsicValue(intrinsic))
                if intrinsic==count_name:assert type(value)is int and value==count_expected
                else:assert type(value)is tuple and len(value)==6 and all(type(x)is float for x in value)and value==(0.,1.,0.,1.,0.,0.)
                size=invoke('hou.'+class_name+'.intrinsicSize',intrinsic,lambda:receiver.intrinsicSize(intrinsic));assert type(size)is int and size==(1 if intrinsic==count_name else 6)
                readonly=invoke('hou.'+class_name+'.intrinsicReadOnly',intrinsic,lambda:receiver.intrinsicReadOnly(intrinsic));assert type(readonly)is bool
        snapshot('after_metadata_reads')
        assert len(states)==2 and len(events)==17 and len(owners)==11 and all(owner['calls']for owner in owners.values())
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
    if not result['complete']:raise RuntimeError('Finite geometry creation failed: '+str(primary))
main()
