"""Nine nested-array bulk attribute getters on owned mutable geometry; no SOP or UI."""
from pathlib import Path
import ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':9,'target_owners_expected':9}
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
        setup={'stage':'geometry_constructor','attributes':[]};result['setup']=setup
        geometry=hou.Geometry();geometries.append(geometry)
        def describe(value,depth=0):
            item={'type':type(value).__name__}
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is str:item.update(value=value[:128],length=len(value))
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:13]]
            return item
        def capture(record,key,getter):
            record['stage']=key;value=getter();record[key]=describe(value);return value
        assert capture(setup,'mutable',geometry.isReadOnly)is False
        coordinates=((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))
        points=capture(setup,'create_points',lambda:geometry.createPoints(coordinates));assert type(points)is tuple and len(points)==4
        polygons=[];setup['polygons']=[]
        for indices in ((0,1,2),(0,2,3)):
            item={'indices':indices};setup['polygons'].append(item);poly=capture(item,'create_polygon',geometry.createPolygon);assert isinstance(poly,hou.Polygon);polygons.append(poly);item['vertices']=[]
            for index in indices:
                vrow={};item['vertices'].append(vrow);vertex=capture(vrow,'add_vertex',lambda:poly.addVertex(points[index]));assert isinstance(vertex,hou.Vertex)
        primitive_tuple=capture(setup,'primitive_collection',geometry.prims);assert type(primitive_tuple)is tuple and len(primitive_tuple)==2
        assert all(a==b for a,b in zip(primitive_tuple,polygons))
        vertices=capture(setup,'vertex_collection',lambda:tuple(vertex for primitive in primitive_tuple for vertex in primitive.vertices()));assert type(vertices)is tuple and len(vertices)==6
        elements={'Point':points,'Prim':primitive_tuple,'Vertex':vertices};enum={'Point':hou.attribType.Point,'Prim':hou.attribType.Prim,'Vertex':hou.attribType.Vertex};attrs={};expected={};states=[];result['independent_states']=states
        for owner in ('Point','Prim','Vertex'):
            for kind,pytype,datatype in [('Float',float,hou.attribData.Float),('Int',int,hou.attribData.Int),('String',str,hou.attribData.String)]:
                name='array_'+owner.lower()+'_'+kind.lower();row={'owner':owner,'kind':kind,'name':name};setup['attributes'].append(row)
                attr=capture(row,'add_array_attribute',lambda:geometry.addArrayAttrib(enum[owner],name,datatype));assert isinstance(attr,hou.Attrib)
                assert capture(row,'size',attr.size)==1
                assert capture(row,'is_array',attr.isArrayType)is True
                assert capture(row,'owner_matches',lambda:attr.type()==enum[owner])is True
                assert capture(row,'data_type_matches',lambda:attr.dataType()==datatype)is True
                attrs[name]=(owner,kind,pytype,attr);expected[name]=tuple(()for _ in elements[owner])
        def independent(label):
            snapshot={'label':label,'attributes':[]};states.append(snapshot)
            for name,(owner,kind,pytype,attr)in attrs.items():
                row={'name':name,'owner':owner,'values':[]};snapshot['attributes'].append(row)
                for index,element in enumerate(elements[owner]):
                    value_row={'element_index':index};row['values'].append(value_row);value=capture(value_row,'attrib_value',lambda:element.attribValue(attr));assert type(value)is tuple and all(type(x)is pytype for x in value)and value==expected[name][index]
        independent('all_default_empty_arrays')
        for owner_index,owner in enumerate(('Point','Prim','Vertex'),1):
            for kind in ('Float','Int','String'):
                name='array_'+owner.lower()+'_'+kind.lower();pytype=attrs[name][2];attr=attrs[name][3]
                values=tuple(tuple(owner_index*10+i+j+0.5 if kind=='Float'else owner_index*100+i*10+j if kind=='Int'else owner.lower()+'_'+str(i)+'_'+str(j)for j in range(i%3))for i in range(len(elements[owner])))
                control={'attribute':name,'literal_values':values,'element_writes':[]};setup.setdefault('array_value_writes',[]).append(control)
                for index,element in enumerate(elements[owner]):
                    row={'index':index,'literal':values[index]};control['element_writes'].append(row);assert capture(row,'set_attrib_value',lambda:element.setAttribValue(attr,values[index]))is None
                expected[name]=values;independent('after_setting_'+name)
                getter=owner.lower()+kind+'ListAttribValues';entry={'historical_identity':'hou.Geometry.'+getter,'gate_passed':False,'attribute':name,'literal_expected':values};result['methods'].append(entry)
                actual=capture(entry,'target_return',lambda:getattr(geometry,getter)(name));assert type(actual)is tuple and len(actual)==len(values)and all(type(inner)is tuple and all(type(x)is pytype for x in inner)for inner in actual)and actual==values
                entry.update(stage='passed',gate_passed=True)
        assert len(result['methods'])==9 and [r['historical_identity']for r in result['methods']]==['hou.Geometry.'+n for n in plan['target_methods']];result['complete']=True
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
