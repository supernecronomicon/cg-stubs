"""Twelve public geometry change-counter/data-id contracts on one owned geometry."""
from pathlib import Path
import ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':71,'target_owners_expected':12}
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
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:16]]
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
        primitives=capture(setup,'primitive_collection',geometry.prims);assert type(primitives)is tuple and len(primitives)==2 and all(a==b for a,b in zip(primitives,polygons))
        attr=capture(setup,'add_attribute',lambda:geometry.addAttrib(hou.attribType.Point,'cache_values',0.));assert isinstance(attr,hou.Attrib)
        values=(10.5,11.5,12.5,13.5);setup['point_value_writes']=[]
        for index,point in enumerate(points):
            row={'index':index,'literal':values[index]};setup['point_value_writes'].append(row);assert capture(row,'set_value',lambda:point.setAttribValue('cache_values',values[index]))is None
        owners={identity:{'historical_identity':identity,'gate_passed':False,'calls':[]}for identity in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        def invoke(identity,label,getter):
            row={'historical_identity':identity,'label':label,'invocation_index':len(events)};events.append(row);owners[identity]['calls'].append(row['invocation_index']);return capture(row,'target_return',getter)
        def integer_tuple(value):return type(value)is tuple and all(type(x)is int for x in value)
        states=[];result['independent_states']=states
        def snapshot(label):
            row={'label':label,'point_values':[],'data_ids':[]};states.append(row)
            counter=invoke('hou.Geometry.modificationCounter',label,geometry.modificationCounter);assert type(counter)is int;row['modification_counter']=counter
            vex=invoke('hou.Geometry.vexAttribDataId',label,geometry.vexAttribDataId);assert integer_tuple(vex)and counter in vex;row['geometry_vex_tuple']=vex
            ids={}
            for key,identity,getter in [('primitive_intrinsics','hou.Geometry.primitiveIntrinsicsDataId',geometry.primitiveIntrinsicsDataId),('topology','hou.Geometry.topologyDataId',geometry.topologyDataId),('point_attribute','hou.Attrib.dataId',attr.dataId)]:
                item={'owner':key};row['data_ids'].append(item);handle=invoke(identity,label,getter);assert isinstance(handle,hou.AttribDataId)
                valid=invoke('hou.AttribDataId.isValid',label+'/'+key,handle.isValid);assert type(valid)is bool;item['valid']=valid
                representation=invoke('hou.AttribDataId.vexAttribDataId',label+'/'+key,handle.vexAttribDataId);assert integer_tuple(representation);item['vex_tuple']=representation;ids[key]=representation
            for key,getter,expected in [('point_count',geometry.pointCount,4),('primitive_count',geometry.primCount,2),('vertex_count',geometry.vertexCount,6)]:
                count=capture(row,key,getter);assert type(count)is int and count==expected
            assert capture(row,'point_positions',lambda:tuple(tuple(point.position())for point in geometry.points()))==((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))
            assert capture(row,'primitive_vertex_point_numbers',lambda:tuple(tuple(vertex.point().number()for vertex in primitive.vertices())for primitive in geometry.prims()))==((0,1,2),(0,2,3))
            for index,point in enumerate(geometry.points()):
                item={'index':index};row['point_values'].append(item);actual=capture(item,'value',lambda:point.attribValue('cache_values'));assert type(actual)is float and actual==values[index]
            return {'counter':counter,'geometry':vex,**ids}
        previous_state=snapshot('initial')
        for method in ('incrementModificationCounter','incrementAllDataIds','incrementDataIdsForAddOrRemove','incrementPrimitiveIntrinsicsDataId','incrementTopologyDataId'):
            assert invoke('hou.Geometry.'+method,method,getattr(geometry,method))is None
            current=snapshot('after_'+method);row=states[-1];row['relationships']={}
            if method in ('incrementModificationCounter','incrementAllDataIds'):
                row['relationships']['counter_increased']=current['counter']>previous_state['counter'];assert row['relationships']['counter_increased']
            if method=='incrementPrimitiveIntrinsicsDataId':
                row['relationships']['primitive_id_changed']=current['primitive_intrinsics']!=previous_state['primitive_intrinsics'];assert row['relationships']['primitive_id_changed']
            if method=='incrementTopologyDataId':
                row['relationships']['topology_id_changed']=current['topology']!=previous_state['topology'];assert row['relationships']['topology_id_changed']
            previous_state=current
        assert len(states)==6 and len(events)==71 and len(owners)==12 and all(owner['calls']for owner in owners.values())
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
