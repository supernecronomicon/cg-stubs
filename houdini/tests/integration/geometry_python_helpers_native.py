"""Three public geometry dictionary and point helpers."""
from pathlib import Path
import ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':3,'target_owners_expected':3}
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
        result['portion_bindings']={}
        modules={}
        for name,pin in plan['portion_modules'].items():
            module=sys.modules[name];path=Path(module.__file__).resolve();assert str(path)==pin['path']and sha(path)==pin['sha256'];modules[name]=module
        utils=modules['houpythonportion.__utils__'];helper_func=vars(utils)['_addMethod'];helper_source=Path(plan['portion_modules']['houpythonportion.__utils__']['path']);helper_code=next(x for x in compile(helper_source.read_text(),str(helper_source),'exec',dont_inherit=True,optimize=sys.flags.optimize).co_consts if type(x)is types.CodeType and x.co_name=='_addMethod')
        checks={'exact_function':type(helper_func)is types.FunctionType,'globals':helper_func.__globals__ is vars(utils),'hou':vars(utils)['hou']is hou,'source_code':snapshot(helper_func.__code__)==snapshot(helper_code),'no_closure':helper_func.__closure__ is None,'defaults':helper_func.__defaults__ is None and helper_func.__kwdefaults__ is None};result['portion_bindings']['_addMethod']=checks;assert all(checks.values())
        for row in plan['portion_methods']:
            module=modules[row['module']];source=Path(plan['portion_modules'][row['module']]['path']);expected=next(x for x in compile(source.read_text(),str(source),'exec',dont_inherit=True,optimize=sys.flags.optimize).co_consts if type(x)is types.CodeType and x.co_name==row['method']);actual=vars(getattr(hou,row['class']))[row['method']]
            checks={'exact_function':type(actual)is types.FunctionType,'defining_module_function':actual is vars(module)[row['method']],'globals':actual.__globals__ is vars(module),'hou':vars(module)['hou']is hou,'helper':vars(module)['_addMethod']is helper_func,'source_code':snapshot(actual.__code__)==snapshot(expected),'no_closure':actual.__closure__ is None,'defaults':actual.__defaults__ is None and actual.__kwdefaults__ is None};result['portion_bindings'][row['class']+'.'+row['method']]=checks;assert all(checks.values())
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
        for method in ('intrinsicValueDict','points'):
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
        for class_name,receiver,count_name,count_expected in [('Geometry',geometry,'pointcount',4),('Prim',primitive,'vertexcount',3)]:
            bound=receiver.intrinsicValueDict;checks={'method_type':type(bound)is types.MethodType,'owner_function':bound.__func__ is vars(getattr(hou,class_name))['intrinsicValueDict'],'same_receiver':bound.__self__ is receiver};setup[class_name+'_dictionary_receiver_binding']=checks;assert all(checks.values())
            names=capture(setup,class_name+'_intrinsic_names',receiver.intrinsicNames);assert type(names)is tuple and len(names)<=256 and all(type(x)is str and len(x)<=128 for x in names)
            values=invoke('hou.'+class_name+'.intrinsicValueDict',class_name,receiver.intrinsicValueDict);assert type(values)is dict and len(values)<=256 and set(values)==set(names)
            assert type(values[count_name])is int and values[count_name]==count_expected
            bounds=values['bounds'];assert type(bounds)is tuple and len(bounds)==6 and all(type(x)is float for x in bounds)and bounds==(0.,1.,0.,1.,0.,0.)
        selected_points=invoke('hou.Prim.points','triangle_points',primitive.points);assert type(selected_points)is list and len(selected_points)==3 and all(isinstance(x,hou.Point)for x in selected_points)
        result['point_order_controls']={}
        positions=capture(result['point_order_controls'],'positions',lambda:tuple(tuple(point.position())for point in selected_points));numbers=capture(result['point_order_controls'],'point_numbers',lambda:tuple(point.number()for point in selected_points));assert positions==((0.,0.,0.),(1.,0.,0.),(1.,1.,0.))and numbers==(0,1,2)and selected_points==list(points[:3])
        snapshot('after_metadata_reads')
        assert len(states)==2 and len(events)==3 and len(owners)==3 and all(owner['calls']for owner in owners.values())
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
