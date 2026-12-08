"""Eight public attribute lifecycle contracts on two owned mutable geometries; no SOP or UI."""
from pathlib import Path
import ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':8,'target_owners_expected':8}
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
        setup={'geometries':[]};result['setup']=setup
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
        contexts={};enum={'Point':hou.attribType.Point,'Prim':hou.attribType.Prim,'Vertex':hou.attribType.Vertex,'Global':hou.attribType.Global}
        for label in ('source','destination'):
            row={'label':label,'attributes':[]};setup['geometries'].append(row)
            geometry=capture(row,'geometry_constructor',hou.Geometry);geometries.append(geometry);assert isinstance(geometry,hou.Geometry)
            assert capture(row,'mutable',geometry.isReadOnly)is False
            points=capture(row,'create_points',lambda:geometry.createPoints(((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))));assert type(points)is tuple and len(points)==4
            row['polygons']=[];polygons=[]
            for indices in ((0,1,2),(0,2,3)):
                item={'indices':indices,'vertices':[]};row['polygons'].append(item);poly=capture(item,'create_polygon',geometry.createPolygon);assert isinstance(poly,hou.Polygon);polygons.append(poly)
                for index in indices:
                    vrow={};item['vertices'].append(vrow);vertex=capture(vrow,'add_vertex',lambda:poly.addVertex(points[index]));assert isinstance(vertex,hou.Vertex)
            primitives=capture(row,'primitive_collection',geometry.prims);assert type(primitives)is tuple and len(primitives)==2 and all(a==b for a,b in zip(primitives,polygons))
            vertices=capture(row,'vertex_collection',lambda:tuple(vertex for primitive in primitives for vertex in primitive.vertices()));assert type(vertices)is tuple and len(vertices)==6
            contexts[label]={'geometry':geometry,'elements':{'Point':points,'Prim':primitives,'Vertex':vertices,'Global':(geometry,)},'attrs':{},'expected':{},'record':row}
        attrs_spec=[('Point',0.,float,hou.attribData.Float),('Prim',0,int,hou.attribData.Int),('Vertex','',str,hou.attribData.String),('Global',0,int,hou.attribData.Int)]
        for label,ctx in contexts.items():
            for owner,default,pytype,datatype in attrs_spec:
                name=('old_'if label=='source'else'renamed_')+owner.lower();row={'owner':owner,'name':name,'writes':[]};ctx['record']['attributes'].append(row)
                attr=capture(row,'add_attribute',lambda:ctx['geometry'].addAttrib(enum[owner],name,default));assert isinstance(attr,hou.Attrib)
                values=tuple((10+i+0.5 if label=='source'else -100-i-0.5)if owner=='Point'else (200+i if label=='source'else -200-i)if owner=='Prim'else (label+'_vertex_'+str(i))if owner=='Vertex'else (300 if label=='source'else -300)for i in range(len(ctx['elements'][owner])))
                for index,element in enumerate(ctx['elements'][owner]):
                    wr={'index':index,'literal':values[index]};row['writes'].append(wr);setter=element.setGlobalAttribValue if owner=='Global'else element.setAttribValue;assert capture(wr,'set_value',lambda:setter(name,values[index]))is None
                ctx['attrs'][owner]={'name':name,'pytype':pytype,'datatype':datatype};ctx['expected'][owner]=values
        states=[];result['independent_states']=states
        def snapshot(label):
            state={'label':label,'geometries':[]};states.append(state)
            for context_name,ctx in contexts.items():
                row={'label':context_name,'attributes':[]};state['geometries'].append(row)
                geo=ctx['geometry']
                for count_name,getter,expected_count in [('points',geo.pointCount,4),('primitives',geo.primCount,2),('vertices',geo.vertexCount,6)]:
                    count=capture(row,count_name,getter);assert type(count)is int and count==expected_count
                assert capture(row,'point_positions',lambda:tuple(tuple(point.position())for point in geo.points()))==((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))
                assert capture(row,'primitive_vertex_point_numbers',lambda:tuple(tuple(vertex.point().number()for vertex in primitive.vertices())for primitive in geo.prims()))==((0,1,2),(0,2,3))
                for owner,spec in ctx['attrs'].items():
                    attr_row={'owner':owner,'name':spec['name'],'values':[]};row['attributes'].append(attr_row);find=getattr(ctx['geometry'],'find'+owner+'Attrib');attr=capture(attr_row,'lookup',lambda:find(spec['name']));assert isinstance(attr,hou.Attrib)
                    assert capture(attr_row,'name',attr.name)==spec['name'];assert capture(attr_row,'owner_matches',lambda:attr.type()==enum[owner])is True;assert capture(attr_row,'data_type_matches',lambda:attr.dataType()==spec['datatype'])is True;assert capture(attr_row,'size',attr.size)==1
                    for index,element in enumerate(ctx['elements'][owner]):
                        vr={'index':index};attr_row['values'].append(vr);getter=element.attribValue;value=capture(vr,'value',lambda:getter(spec['name']));assert type(value)is spec['pytype']and value==ctx['expected'][owner][index]
        snapshot('initial_literal_scalar_values')
        source=contexts['source'];destination=contexts['destination'];geometry=source['geometry']
        entry={'historical_identity':'hou.Geometry.addArrayAttrib','gate_passed':False};result['methods'].append(entry)
        array=capture(entry,'target_return',lambda:geometry.addArrayAttrib(hou.attribType.Point,'owned_array',hou.attribData.Int));assert isinstance(array,hou.Attrib)
        assert capture(entry,'name',array.name)=='owned_array';assert capture(entry,'owner_matches',lambda:array.type()==hou.attribType.Point)is True;assert capture(entry,'data_type_matches',lambda:array.dataType()==hou.attribData.Int)is True;assert capture(entry,'is_array',array.isArrayType)is True;assert capture(entry,'size',array.size)==1
        entry['array_values']=[]
        for index,point in enumerate(source['elements']['Point']):
            values=tuple(index*10+j for j in range(index%3));row={'index':index,'literal':values};entry['array_values'].append(row);assert capture(row,'set_value',lambda:point.setAttribValue('owned_array',values))is None;actual=capture(row,'read_value',lambda:point.attribValue('owned_array'));assert type(actual)is tuple and all(type(x)is int for x in actual)and actual==values
        snapshot('after_add_array');entry.update(stage='passed',gate_passed=True)
        for owner in ('Point','Prim','Vertex','Global'):
            old='old_'+owner.lower();new='renamed_'+owner.lower();method='rename'+owner+'Attrib';entry={'historical_identity':'hou.Geometry.'+method,'old_name':old,'new_name':new,'gate_passed':False};result['methods'].append(entry)
            assert capture(entry,'target_return',lambda:getattr(geometry,method)(old,new))is None
            find=getattr(geometry,'find'+owner+'Attrib');assert capture(entry,'old_lookup',lambda:find(old))is None;new_attr=capture(entry,'new_lookup',lambda:find(new));assert isinstance(new_attr,hou.Attrib);assert capture(entry,'new_name',new_attr.name)==new
            source['attrs'][owner]['name']=new;snapshot('after_'+method);entry.update(stage='passed',gate_passed=True)
        entry={'historical_identity':'hou.Geometry.copyAttrib','gate_passed':False};result['methods'].append(entry);attr=capture(entry,'source_attribute',lambda:geometry.findPointAttrib('renamed_point'));assert isinstance(attr,hou.Attrib)
        assert capture(entry,'target_return',lambda:destination['geometry'].copyAttrib(attr))is None;destination['expected']['Point']=source['expected']['Point'];snapshot('after_copyAttrib');entry.update(stage='passed',gate_passed=True)
        entry={'historical_identity':'hou.Geometry.copyAttribs','gate_passed':False,'source_attributes':[]};result['methods'].append(entry);attributes=[]
        for owner in ('Prim','Vertex'):
            row={'owner':owner};entry['source_attributes'].append(row);attr=capture(row,'lookup',lambda:getattr(geometry,'find'+owner+'Attrib')('renamed_'+owner.lower()));assert isinstance(attr,hou.Attrib);attributes.append(attr)
        assert capture(entry,'target_return',lambda:destination['geometry'].copyAttribs(tuple(attributes)))is None
        for owner in ('Prim','Vertex'):destination['expected'][owner]=source['expected'][owner]
        snapshot('after_copyAttribs');entry.update(stage='passed',gate_passed=True)
        entry={'historical_identity':'hou.Attrib.destroy','gate_passed':False};result['methods'].append(entry);assert capture(entry,'pre_delete_lookup_present',lambda:isinstance(geometry.findPointAttrib('owned_array'),hou.Attrib))is True
        assert capture(entry,'target_return',array.destroy)is None;assert capture(entry,'post_delete_lookup',lambda:geometry.findPointAttrib('owned_array'))is None;snapshot('after_destroy');entry.update(stage='passed',gate_passed=True)
        assert len(result['methods'])==8 and [r['historical_identity']for r in result['methods']]==plan['target_identities'];result['complete']=True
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
