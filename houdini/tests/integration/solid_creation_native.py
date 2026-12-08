"""Four finite solid primitives on owned mutable geometry; no SOP or UI."""
from pathlib import Path
import ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':4,'target_owners_expected':4}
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
        source=Path(plan['providers']['hou']['path']);reference=compile(source.read_text(),str(source),'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize);cls=next(x for x in reference.co_consts if type(x)is types.CodeType and x.co_name=='Geometry')
        for row in plan['binding_methods']:
            name=row['method'];expected=next(x for x in cls.co_consts if type(x)is types.CodeType and x.co_name==name);actual=vars(hou.Geometry)[name];native_name=row.get('native_target','Geometry_'+name);native=getattr(_hou,native_name)
            checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if 'expected_defaults'in row else None)and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(native)is types.BuiltinFunctionType and native.__module__=='_hou'and native.__name__==native_name};result['source_bindings'][name]=checks;assert all(checks.values()),name
            if name=='__init__':
                initializer=getattr(_hou,'Geometry_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__=='Geometry_swiginit';result['source_bindings']['Geometry_swiginit']={'builtin_target':valid};assert valid
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        for name in plan['target_methods']:
            entry={'historical_identity':'hou.Geometry.'+name,'gate_passed':False,'stage':'constructor','observed':{}};result['methods'].append(entry)
            def observe(key,read):
                entry['stage']=key
                value=read();record={'type':type(value).__name__}
                if type(value)in (int,bool,type(None)):record['value']=value
                elif type(value)is str:record['value']=value[:128]
                entry['observed'][key]=record
                return value
            geometry=hou.Geometry();geometries.append(geometry)
            assert observe('initial_read_only',geometry.isReadOnly)is False
            for key,getter in [('initial_points',geometry.pointCount),('initial_primitives',geometry.primCount),('initial_vertices',geometry.vertexCount)]:
                count=observe(key,getter);assert type(count)is int and count==0
            inplace=name.endswith('InPlace');tetra='Tetrahedron'in name;expected_vertices=4 if tetra else 8
            coordinates=((0.,0.,0.),(1.,0.,0.),(0.,1.,0.),(0.,0.,1.))if tetra else ((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.),(0.,0.,1.),(1.,0.,1.),(1.,1.,1.),(0.,1.,1.))
            entry['stage']='create_points_setup'
            points=geometry.createPoints(coordinates)if inplace else ()
            if inplace:
                observe('setup_point_container',lambda:type(points).__name__)
                assert type(points)is tuple
                assert observe('setup_point_count',lambda:len(points))==expected_vertices
                entry['stage']='setup_point_positions'
                setup=[];entry['observed']['supplied_points']=setup
                for point in points:
                    row={};setup.append(row);row['number']=point.number();row['position']=tuple(islice(point.position(),4))
                expected_numbers=tuple(row['number']for row in setup)
                assert tuple(row['position']for row in setup)==coordinates
            entry['stage']='target_call';value=getattr(geometry,name)(*points)
            observe('return_type',lambda:type(value).__name__)
            assert observe('expected_public_base',lambda:isinstance(value,hou.Prim))is True
            assert observe('primitive_kind',lambda:value.type()==(hou.primType.Tetrahedron if tetra else hou.primType.Hexahedron))is True
            returned_geometry=value.geometry();observe('geometry_wrapper_equality',lambda:returned_geometry==geometry)
            assert observe('geometry_return_type',lambda:isinstance(returned_geometry,hou.Geometry))is True
            assert observe('returned_geometry_primitives',returned_geometry.primCount)==1
            assert observe('owned_primitive',lambda:geometry.prim(0)==value)is True
            for key,getter,expected in [('primitives',geometry.primCount,1),('points',geometry.pointCount,expected_vertices),('vertices',geometry.vertexCount,expected_vertices)]:
                count=observe(key,getter);assert type(count)is int and count==expected
            entry['stage']='vertices_call';raw=value.vertices();observe('vertex_container',lambda:type(raw).__name__)
            vertices=tuple(islice(raw,9));assert observe('consumed_vertices',lambda:len(vertices))==expected_vertices
            if inplace:
                actual_numbers=tuple(vertex.point().number()for vertex in vertices)
                entry['observed']['vertex_point_numbers']={'actual':actual_numbers,'supplied':expected_numbers,'iteration_order_matches_supplied':actual_numbers==expected_numbers};assert set(actual_numbers)==set(expected_numbers)
                entry['stage']='post_target_supplied_positions';positions=[];entry['observed']['post_target_supplied_positions']=positions
                for point in points:positions.append(tuple(islice(point.position(),4)))
                assert tuple(positions)==coordinates
                assert all(geometry.point(number)==point for number,point in zip(expected_numbers,points))
            entry.update(stage='passed',gate_passed=True,case='existing_nondegenerate_points'if inplace else 'new_points_default_creation')
        assert len(result['methods'])==4;result['complete']=True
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
